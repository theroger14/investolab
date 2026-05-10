"""Tests for the yfinance fetcher (yfinance fully mocked)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import MagicMock

import pandas as pd
import pytest

from investolab.data import yfinance_fetcher as yf_mod
from investolab.data.storage import Fundamentals, Storage
from investolab.data.yfinance_fetcher import (
    PriceFetchResult,
    _info_to_fundamentals,
    fetch_fundamentals,
    fetch_prices,
    frame_to_price_rows,
    market_for,
)


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def _make_multi_frame(symbols: list[str], rows: int = 3) -> pd.DataFrame:
    """Build a multi-index OHLCV frame mimicking ``yf.download(group_by='ticker')``."""
    cols = pd.MultiIndex.from_product(
        [symbols, ["Open", "High", "Low", "Close", "Adj Close", "Volume"]]
    )
    idx = pd.date_range("2026-01-02", periods=rows, freq="B")
    data = []
    for _ in range(rows):
        row: list[float | int] = []
        for _ in symbols:
            row.extend([100.0, 102.0, 99.5, 101.5, 101.5, 1_000_000])
        data.append(row)
    return pd.DataFrame(data, index=idx, columns=cols)


# ---------------------------------------------------------------------------
# fetch_prices
# ---------------------------------------------------------------------------
def test_fetch_prices_empty_input() -> None:
    result = fetch_prices([])
    assert result == PriceFetchResult(frames={}, failed=[])


def test_fetch_prices_success(monkeypatch: pytest.MonkeyPatch) -> None:
    df = _make_multi_frame(["AAPL", "MSFT"])
    captured: dict[str, Any] = {}

    def fake_download(tickers: Any, **kwargs: Any) -> pd.DataFrame:
        captured["tickers"] = list(tickers)
        captured["kwargs"] = kwargs
        return df

    monkeypatch.setattr("yfinance.download", fake_download)
    result = fetch_prices(["AAPL", "MSFT"], period="6mo", batch_delay_ms=0)

    assert sorted(result.frames) == ["AAPL", "MSFT"]
    assert result.failed == []
    assert captured["kwargs"]["period"] == "6mo"


def test_fetch_prices_marks_missing_ticker_failed(monkeypatch: pytest.MonkeyPatch) -> None:
    # frame only contains AAPL; MSFT requested but missing → ends in failed
    df = _make_multi_frame(["AAPL"])
    monkeypatch.setattr("yfinance.download", lambda *a, **kw: df)

    result = fetch_prices(["AAPL", "MSFT"], batch_delay_ms=0)
    assert "AAPL" in result.frames
    assert result.failed == ["MSFT"]


def test_fetch_prices_retries_then_succeeds(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {"n": 0}
    df = _make_multi_frame(["AAPL"])

    def flaky_download(*_: Any, **__: Any) -> pd.DataFrame:
        calls["n"] += 1
        if calls["n"] < 2:
            raise RuntimeError("transient")
        return df

    monkeypatch.setattr("yfinance.download", flaky_download)
    monkeypatch.setattr("time.sleep", lambda *_: None)

    result = fetch_prices(["AAPL"], batch_delay_ms=0)
    assert "AAPL" in result.frames
    assert calls["n"] >= 2


def test_fetch_prices_records_failure_after_max_retries(monkeypatch: pytest.MonkeyPatch) -> None:
    def always_fail(*_: Any, **__: Any) -> pd.DataFrame:
        raise RuntimeError("api down")

    monkeypatch.setattr("yfinance.download", always_fail)
    monkeypatch.setattr("time.sleep", lambda *_: None)

    result = fetch_prices(["AAPL"], batch_delay_ms=0)
    assert result.frames == {}
    assert result.failed == ["AAPL"]


# ---------------------------------------------------------------------------
# frame_to_price_rows
# ---------------------------------------------------------------------------
def test_frame_to_price_rows_handles_nan() -> None:
    idx = pd.date_range("2026-01-02", periods=2, freq="B")
    sub = pd.DataFrame(
        {
            "Open": [100.0, float("nan")],
            "High": [101.0, 102.0],
            "Low": [99.0, 98.0],
            "Close": [100.5, 101.0],
            "Adj Close": [100.5, 101.0],
            "Volume": [1_000_000, 1_500_000],
        },
        index=idx,
    )
    rows = frame_to_price_rows(sub, ticker="AAPL", market="NASDAQ")
    assert len(rows) == 2
    assert rows[0].open == 100.0
    assert rows[1].open is None  # NaN dropped
    assert rows[1].volume == 1_500_000


def test_frame_to_price_rows_falls_back_when_adj_close_missing() -> None:
    idx = pd.date_range("2026-01-02", periods=1, freq="B")
    sub = pd.DataFrame(
        {"Open": [10.0], "High": [11.0], "Low": [9.0], "Close": [10.5], "Volume": [1]},
        index=idx,
    )
    rows = frame_to_price_rows(sub, ticker="X", market="NYSE")
    assert rows[0].adj_close == 10.5


# ---------------------------------------------------------------------------
# fundamentals + TTL caching
# ---------------------------------------------------------------------------
def _fake_info() -> dict[str, Any]:
    return {
        "trailingPE": 25.0,
        "priceToBook": 4.2,
        "returnOnEquity": 0.18,
        "dividendYield": 0.012,
        "payoutRatio": 0.30,
        "debtToEquity": 60.0,
        "currentRatio": 1.4,
        "marketCap": 2_500_000_000,
        "beta": 1.1,
        "sector": "Information Technology",
    }


def test_fetch_fundamentals_uses_cache(monkeypatch: pytest.MonkeyPatch, tmp_path: Any) -> None:
    storage = Storage(tmp_path / "f.sqlite")
    cached = Fundamentals(
        ticker="AAPL",
        fetched_at=datetime.now(UTC),
        pe_ratio=10.0,
        sector="Information Technology",
    )
    storage.upsert_fundamentals(cached)

    # If the cache works, this should never get called
    def boom(_: str) -> dict[str, Any]:
        raise AssertionError("cache should have prevented network call")

    monkeypatch.setattr(yf_mod, "_yf_info", boom)
    out = fetch_fundamentals("AAPL", storage=storage, ttl_hours=24)
    assert out.pe_ratio == 10.0


def test_fetch_fundamentals_force_refresh_bypasses_cache(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Any
) -> None:
    storage = Storage(tmp_path / "f.sqlite")
    storage.upsert_fundamentals(
        Fundamentals(ticker="AAPL", fetched_at=datetime.now(UTC), pe_ratio=10.0)
    )
    monkeypatch.setattr(yf_mod, "_yf_info", lambda _t: _fake_info())
    out = fetch_fundamentals("AAPL", storage=storage, force_refresh=True)
    assert out.pe_ratio == 25.0


def test_fetch_fundamentals_stale_cache_refetches(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Any
) -> None:
    storage = Storage(tmp_path / "f.sqlite")
    storage.upsert_fundamentals(
        Fundamentals(
            ticker="AAPL",
            fetched_at=datetime.now(UTC) - timedelta(hours=48),
            pe_ratio=99.0,
        )
    )
    monkeypatch.setattr(yf_mod, "_yf_info", lambda _t: _fake_info())
    out = fetch_fundamentals("AAPL", storage=storage, ttl_hours=24)
    assert out.pe_ratio == 25.0


def test_fetch_fundamentals_no_storage(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(yf_mod, "_yf_info", lambda _t: _fake_info())
    out = fetch_fundamentals("AAPL")
    assert out.ticker == "AAPL"
    assert out.pe_ratio == 25.0


def test_info_to_fundamentals_handles_missing_sector() -> None:
    info: dict[str, Any] = {"trailingPE": 12.0}
    f = _info_to_fundamentals("AAPL", info)
    # AAPL is in the curated universe → sector backfilled from there
    assert f.sector == "Information Technology"
    assert f.pe_ratio == 12.0
    assert f.roe is None


def test_info_to_fundamentals_unknown_ticker_keeps_none_sector() -> None:
    info: dict[str, Any] = {"trailingPE": 12.0}
    f = _info_to_fundamentals("UNLISTED.MX", info)
    assert f.sector is None


def test_yf_info_retries(monkeypatch: pytest.MonkeyPatch) -> None:
    """Retry decorator should wrap _yf_info."""
    mock_ticker = MagicMock()
    mock_ticker.info = {"trailingPE": 1.0}
    monkeypatch.setattr("yfinance.Ticker", lambda _t: mock_ticker)
    monkeypatch.setattr("time.sleep", lambda *_: None)
    info = yf_mod._yf_info("AAPL")
    assert info["trailingPE"] == 1.0


def test_yf_info_raises_on_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    mock_ticker = MagicMock()
    mock_ticker.info = {}
    monkeypatch.setattr("yfinance.Ticker", lambda _t: mock_ticker)
    monkeypatch.setattr("time.sleep", lambda *_: None)
    with pytest.raises(RuntimeError, match="empty info"):
        yf_mod._yf_info("AAPL")


def test_market_for_known_and_fallback() -> None:
    assert market_for("AAPL") == "NASDAQ"
    assert market_for("WALMEX.MX") == "BMV"
    assert market_for("UNKNOWN") == "NYSE"
    assert market_for("UNKNOWN.MX") == "BMV"
