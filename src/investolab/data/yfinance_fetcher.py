"""Thin wrapper around :mod:`yfinance` with retry, batching, and TTL caching.

The fetcher is deliberately stateless — it accepts a :class:`Storage` only when
the caller wants TTL-aware fundamentals caching. Price downloads always run
freshly because the upsert in :class:`Storage` is itself idempotent.
"""

from __future__ import annotations

import math
import time
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, cast

import pandas as pd
import yfinance as yf
from tenacity import (
    RetryCallState,
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from investolab.data.storage import Fundamentals, PriceDaily, Storage
from investolab.data.universe import Ticker, get_ticker
from investolab.utils.logging import get_logger

logger = get_logger(__name__)

DEFAULT_PERIOD = "1y"
DEFAULT_BATCH_DELAY_MS = 200
DEFAULT_FUNDAMENTALS_TTL_HOURS = 24


@dataclass
class PriceFetchResult:
    """Outcome of :func:`fetch_prices`.

    ``frames`` is a per-ticker dict of DataFrames (one row per trading day);
    ``failed`` lists tickers that yfinance returned no data for.
    """

    frames: dict[str, pd.DataFrame]
    failed: list[str]


def _log_retry(state: RetryCallState) -> None:
    """Tenacity callback used to surface retry attempts in the structured log."""
    if state.outcome and state.outcome.failed:
        logger.warning(
            "yfinance retry %d/3 after %s",
            state.attempt_number,
            state.outcome.exception(),
        )


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=4),
    retry=retry_if_exception_type(Exception),
    before_sleep=_log_retry,
    reraise=True,
)
def _download_batch(
    tickers: Sequence[str],
    period: str,
) -> pd.DataFrame:
    """Single yfinance batch call wrapped with exponential backoff."""
    df = yf.download(
        list(tickers),
        period=period,
        progress=False,
        auto_adjust=False,
        group_by="ticker",
        threads=False,
    )
    if df is None or df.empty:
        raise RuntimeError(f"yfinance returned empty frame for batch {list(tickers)}")
    return cast(pd.DataFrame, df)


def fetch_prices(
    tickers: Sequence[str],
    period: str = DEFAULT_PERIOD,
    batch_size: int = 20,
    batch_delay_ms: int = DEFAULT_BATCH_DELAY_MS,
) -> PriceFetchResult:
    """Download daily OHLCV data for ``tickers``.

    Tickers that fail (delisted, typo, no data) are recorded in ``failed``
    instead of raising — the caller can decide whether to abort the run.

    Parameters
    ----------
    tickers:
        List of yfinance-style symbols (``WALMEX.MX``, ``AAPL``).
    period:
        yfinance period spec; ``1y`` by default.
    batch_size:
        Maximum tickers per yfinance call. Yahoo throttles aggressively when
        more than ~25 are batched together.
    batch_delay_ms:
        Sleep between batches to avoid 429s.
    """
    if not tickers:
        return PriceFetchResult(frames={}, failed=[])

    frames: dict[str, pd.DataFrame] = {}
    failed: list[str] = []

    for start_idx in range(0, len(tickers), batch_size):
        batch = list(tickers[start_idx : start_idx + batch_size])
        logger.info(
            "Fetching prices: batch %d-%d of %d",
            start_idx + 1,
            start_idx + len(batch),
            len(tickers),
        )
        try:
            df = _download_batch(batch, period=period)
        except Exception as exc:
            logger.error("Batch %s failed after retries: %s", batch, exc)
            failed.extend(batch)
            continue

        for symbol in batch:
            sub = _slice_ticker(df, symbol)
            if sub is None or sub.empty or sub["Close"].dropna().empty:
                failed.append(symbol)
                continue
            frames[symbol] = sub

        if start_idx + batch_size < len(tickers):
            time.sleep(batch_delay_ms / 1000.0)

    logger.info("Price fetch complete: %d ok, %d failed", len(frames), len(failed))
    return PriceFetchResult(frames=frames, failed=failed)


def _slice_ticker(df: pd.DataFrame, symbol: str) -> pd.DataFrame | None:
    """Extract per-ticker OHLCV from a multi-ticker yfinance frame."""
    if isinstance(df.columns, pd.MultiIndex):
        if symbol not in df.columns.get_level_values(0):
            return None
        sub = cast(pd.DataFrame, df[symbol]).copy()
    else:
        sub = df.copy()
    return sub


def frame_to_price_rows(
    df: pd.DataFrame,
    ticker: str,
    market: str,
) -> list[PriceDaily]:
    """Convert a yfinance OHLCV DataFrame into :class:`PriceDaily` records."""
    out: list[PriceDaily] = []
    for idx, row in df.iterrows():
        ts = cast(pd.Timestamp, idx)
        bar_date = ts.date() if hasattr(ts, "date") else ts
        close_val = _maybe_float(row.get("Close"))
        adj_val = _maybe_float(row.get("Adj Close"))
        if adj_val is None:
            adj_val = close_val
        out.append(
            PriceDaily(
                ticker=ticker,
                date=bar_date,
                open=_maybe_float(row.get("Open")),
                high=_maybe_float(row.get("High")),
                low=_maybe_float(row.get("Low")),
                close=close_val,
                adj_close=adj_val,
                volume=_maybe_int(row.get("Volume")),
                market=market,
            )
        )
    return out


def _maybe_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(result):
        return None
    return result


def _maybe_int(value: Any) -> int | None:
    f = _maybe_float(value)
    if f is None:
        return None
    return int(f)


# ---------------------------------------------------------------------------
# Fundamentals
# ---------------------------------------------------------------------------
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=4),
    retry=retry_if_exception_type(Exception),
    before_sleep=_log_retry,
    reraise=True,
)
def _yf_info(ticker: str) -> dict[str, Any]:
    """Wrap :meth:`yfinance.Ticker.info` with retry."""
    info = yf.Ticker(ticker).info
    if not info:
        raise RuntimeError(f"yfinance returned empty info for {ticker}")
    return cast(dict[str, Any], info)


def fetch_fundamentals(
    ticker: str,
    *,
    storage: Storage | None = None,
    ttl_hours: int = DEFAULT_FUNDAMENTALS_TTL_HOURS,
    force_refresh: bool = False,
) -> Fundamentals:
    """Return a :class:`Fundamentals` snapshot for ``ticker``.

    If ``storage`` is provided and the cached entry is fresher than
    ``ttl_hours``, the cached value is returned without hitting yfinance.
    Missing values are reported as ``None`` (we never invent numbers).
    """
    if storage and not force_refresh:
        cached = storage.get_fundamentals(ticker)
        if cached and _is_fresh(cached.fetched_at, ttl_hours):
            logger.debug("Fundamentals cache hit for %s", ticker)
            return cached

    logger.info("Fetching fundamentals for %s", ticker)
    info = _yf_info(ticker)
    fundamentals = _info_to_fundamentals(ticker, info)
    if storage:
        storage.upsert_fundamentals(fundamentals)
    return fundamentals


def _is_fresh(fetched_at: datetime, ttl_hours: int) -> bool:
    if fetched_at.tzinfo is None:
        fetched_at = fetched_at.replace(tzinfo=UTC)
    return datetime.now(UTC) - fetched_at < timedelta(hours=ttl_hours)


def _info_to_fundamentals(ticker: str, info: dict[str, Any]) -> Fundamentals:
    """Map yfinance ``Ticker.info`` keys to our :class:`Fundamentals` model."""
    sector = info.get("sector")
    looked_up = get_ticker(ticker)
    if not sector and looked_up is not None:
        sector = looked_up.sector

    return Fundamentals(
        ticker=ticker,
        fetched_at=datetime.now(UTC),
        pe_ratio=_maybe_float(info.get("trailingPE")),
        pb_ratio=_maybe_float(info.get("priceToBook")),
        roe=_maybe_float(info.get("returnOnEquity")),
        dividend_yield=_maybe_float(info.get("dividendYield")),
        payout_ratio=_maybe_float(info.get("payoutRatio")),
        debt_equity=_maybe_float(info.get("debtToEquity")),
        current_ratio=_maybe_float(info.get("currentRatio")),
        market_cap=_maybe_float(info.get("marketCap")),
        beta=_maybe_float(info.get("beta")),
        sector=sector,
        cash_flow_negative_quarters=None,  # not exposed via Ticker.info; populated later
    )


def market_for(ticker: str) -> str:
    """Best-effort market label for ``ticker`` using the curated universe."""
    found: Ticker | None = get_ticker(ticker)
    if found is not None:
        return found.market
    return "BMV" if ticker.upper().endswith(".MX") else "NYSE"


__all__ = [
    "DEFAULT_BATCH_DELAY_MS",
    "DEFAULT_FUNDAMENTALS_TTL_HOURS",
    "DEFAULT_PERIOD",
    "PriceFetchResult",
    "fetch_fundamentals",
    "fetch_prices",
    "frame_to_price_rows",
    "market_for",
]
