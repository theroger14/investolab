"""Banxico SIE API client for Cetes 28d and USDMXN FIX.

The SIE service is documented at
https://www.banxico.org.mx/SieAPIRest/service/v1/. Tokens are free; set
``BANXICO_TOKEN`` in your environment (or .env file) to enable live calls.
Without a token the client falls back to a static, clearly-flagged value so
downstream development is not blocked.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any

import requests

from investolab.data.storage import MacroSeries, Storage
from investolab.utils.logging import get_logger

logger = get_logger(__name__)

SIE_BASE_URL = "https://www.banxico.org.mx/SieAPIRest/service/v1/series"
DEFAULT_TIMEOUT_S = 10
DEFAULT_TTL_HOURS = 24

# Banxico SIE series codes. Verify on the SIE catalogue if these ever stop
# returning data: https://www.banxico.org.mx/SieInternet/.
SERIES_CETES_28D = "SF43936"
SERIES_USDMXN_FIX = "SF43718"

# Static fallbacks used when BANXICO_TOKEN is missing. These are intentionally
# rounded to recent (May 2026) levels so dependent code can run; rows are
# tagged ``BANXICO_FALLBACK`` so callers can distinguish them.
FALLBACK_CETES_28D = 9.50
FALLBACK_USDMXN_FIX = 19.50
SOURCE_LIVE = "BANXICO"
SOURCE_FALLBACK = "BANXICO_FALLBACK"


class BanxicoError(RuntimeError):
    """Raised when the SIE API returns an unexpected payload."""


@dataclass
class SeriesObservation:
    """Internal pair representing a single SIE observation."""

    obs_date: date
    value: float


def _token() -> str | None:
    return os.environ.get("BANXICO_TOKEN")


def _http_get(series_code: str, token: str) -> dict[str, Any]:
    url = f"{SIE_BASE_URL}/{series_code}/datos/oportuno"
    headers = {"Bmx-Token": token, "Accept": "application/json"}
    resp = requests.get(url, headers=headers, timeout=DEFAULT_TIMEOUT_S)
    resp.raise_for_status()
    payload = resp.json()
    if not isinstance(payload, dict):
        raise BanxicoError(f"Unexpected payload type for {series_code}: {type(payload)!r}")
    return payload


def _parse_latest(payload: dict[str, Any]) -> SeriesObservation:
    """Extract the most recent observation from a SIE ``oportuno`` payload."""
    try:
        series = payload["bmx"]["series"]
        datos = series[0]["datos"]
        latest = datos[-1]
        raw_date = latest["fecha"]
        raw_value = latest["dato"]
    except (KeyError, IndexError, TypeError) as exc:
        raise BanxicoError(f"Malformed SIE payload: {exc}") from exc

    if raw_value in (None, "N/E", ""):
        raise BanxicoError("SIE returned no value for the requested series")

    try:
        obs_value = float(str(raw_value).replace(",", ""))
    except ValueError as exc:
        raise BanxicoError(f"Cannot parse SIE value {raw_value!r}") from exc

    obs_date = datetime.strptime(raw_date, "%d/%m/%Y").date()
    return SeriesObservation(obs_date=obs_date, value=obs_value)


def _cached(
    storage: Storage,
    series_code: str,
    ttl_hours: int,
) -> MacroSeries | None:
    """Return the most recent stored observation if it is within the TTL."""
    rows = storage.get_macro(series_code)
    if not rows:
        return None
    latest = rows[-1]
    age = datetime.now(UTC).date() - latest.date
    if age <= timedelta(hours=ttl_hours):
        return latest
    return None


def _fetch_or_fallback(
    series_code: str,
    fallback_value: float,
    storage: Storage | None,
    *,
    force_refresh: bool,
    ttl_hours: int,
) -> MacroSeries:
    if storage and not force_refresh:
        cached = _cached(storage, series_code, ttl_hours)
        if cached is not None:
            logger.debug("Banxico cache hit for %s", series_code)
            return cached

    token = _token()
    if not token:
        logger.warning(
            "BANXICO_TOKEN not set; using static fallback for %s = %s",
            series_code,
            fallback_value,
        )
        observation = MacroSeries(
            series_code=series_code,
            date=datetime.now(UTC).date(),
            value=fallback_value,
            source=SOURCE_FALLBACK,
        )
    else:
        try:
            payload = _http_get(series_code, token)
            parsed = _parse_latest(payload)
        except (requests.RequestException, BanxicoError) as exc:
            logger.error("SIE request failed for %s: %s — using fallback", series_code, exc)
            observation = MacroSeries(
                series_code=series_code,
                date=datetime.now(UTC).date(),
                value=fallback_value,
                source=SOURCE_FALLBACK,
            )
        else:
            observation = MacroSeries(
                series_code=series_code,
                date=parsed.obs_date,
                value=parsed.value,
                source=SOURCE_LIVE,
            )

    if storage:
        storage.upsert_macro([observation])
    return observation


def get_cetes_28d(
    *,
    storage: Storage | None = None,
    force_refresh: bool = False,
    ttl_hours: int = DEFAULT_TTL_HOURS,
) -> MacroSeries:
    """Return the latest Cetes 28-day yield (percentage)."""
    return _fetch_or_fallback(
        SERIES_CETES_28D,
        FALLBACK_CETES_28D,
        storage,
        force_refresh=force_refresh,
        ttl_hours=ttl_hours,
    )


def get_usdmxn_fix(
    *,
    storage: Storage | None = None,
    force_refresh: bool = False,
    ttl_hours: int = DEFAULT_TTL_HOURS,
) -> MacroSeries:
    """Return the latest USDMXN FIX exchange rate."""
    return _fetch_or_fallback(
        SERIES_USDMXN_FIX,
        FALLBACK_USDMXN_FIX,
        storage,
        force_refresh=force_refresh,
        ttl_hours=ttl_hours,
    )


__all__ = [
    "DEFAULT_TIMEOUT_S",
    "DEFAULT_TTL_HOURS",
    "FALLBACK_CETES_28D",
    "FALLBACK_USDMXN_FIX",
    "SERIES_CETES_28D",
    "SERIES_USDMXN_FIX",
    "SIE_BASE_URL",
    "SOURCE_FALLBACK",
    "SOURCE_LIVE",
    "BanxicoError",
    "get_cetes_28d",
    "get_usdmxn_fix",
]
