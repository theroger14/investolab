"""Tests for the Banxico SIE client (requests fully mocked)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest
import requests

from investolab.data.banxico import (
    FALLBACK_CETES_28D,
    FALLBACK_USDMXN_FIX,
    SERIES_CETES_28D,
    SERIES_USDMXN_FIX,
    SOURCE_FALLBACK,
    SOURCE_LIVE,
    BanxicoError,
    _parse_latest,
    get_cetes_28d,
    get_usdmxn_fix,
)
from investolab.data.storage import MacroSeries, Storage


def _payload(series_code: str, value: str = "9.45", fecha: str = "08/05/2026") -> dict[str, Any]:
    return {
        "bmx": {
            "series": [
                {
                    "idSerie": series_code,
                    "datos": [{"fecha": fecha, "dato": value}],
                }
            ]
        }
    }


def _resp(json_data: dict[str, Any]) -> MagicMock:
    mock = MagicMock(spec=requests.Response)
    mock.json.return_value = json_data
    mock.raise_for_status.return_value = None
    return mock


# ---------------------------------------------------------------------------
# parser
# ---------------------------------------------------------------------------
def test_parse_latest_success() -> None:
    obs = _parse_latest(_payload(SERIES_CETES_28D, value="9.45", fecha="08/05/2026"))
    assert obs.value == 9.45
    assert obs.obs_date == date(2026, 5, 8)


def test_parse_latest_handles_thousands_separator() -> None:
    obs = _parse_latest(_payload(SERIES_USDMXN_FIX, value="19,500", fecha="08/05/2026"))
    assert obs.value == 19500.0


@pytest.mark.parametrize("missing", ["N/E", None, ""])
def test_parse_latest_rejects_no_value(missing: Any) -> None:
    with pytest.raises(BanxicoError, match="no value"):
        _parse_latest(_payload(SERIES_CETES_28D, value=missing))


def test_parse_latest_malformed_payload() -> None:
    with pytest.raises(BanxicoError, match="Malformed"):
        _parse_latest({"bmx": {}})


# ---------------------------------------------------------------------------
# fallback (no token)
# ---------------------------------------------------------------------------
def test_get_cetes_falls_back_when_token_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.delenv("BANXICO_TOKEN", raising=False)
    storage = Storage(tmp_path / "b.sqlite")
    out = get_cetes_28d(storage=storage)
    assert out.source == SOURCE_FALLBACK
    assert out.value == FALLBACK_CETES_28D
    # Persisted to storage
    rows = storage.get_macro(SERIES_CETES_28D)
    assert rows[-1].source == SOURCE_FALLBACK


def test_get_usdmxn_falls_back_when_token_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("BANXICO_TOKEN", raising=False)
    out = get_usdmxn_fix()
    assert out.source == SOURCE_FALLBACK
    assert out.value == FALLBACK_USDMXN_FIX


# ---------------------------------------------------------------------------
# live calls (mocked requests)
# ---------------------------------------------------------------------------
def test_get_cetes_uses_live_response(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("BANXICO_TOKEN", "secret")
    captured: dict[str, Any] = {}

    def fake_get(url: str, headers: dict[str, str], timeout: int) -> MagicMock:
        captured["url"] = url
        captured["headers"] = headers
        captured["timeout"] = timeout
        return _resp(_payload(SERIES_CETES_28D, value="9.55", fecha="07/05/2026"))

    monkeypatch.setattr("investolab.data.banxico.requests.get", fake_get)
    storage = Storage(tmp_path / "b.sqlite")
    out = get_cetes_28d(storage=storage)
    assert out.source == SOURCE_LIVE
    assert out.value == 9.55
    assert out.date == date(2026, 5, 7)
    assert captured["headers"]["Bmx-Token"] == "secret"
    assert SERIES_CETES_28D in captured["url"]


def test_request_failure_falls_back(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BANXICO_TOKEN", "secret")

    def boom(*_: Any, **__: Any) -> MagicMock:
        raise requests.ConnectionError("network down")

    monkeypatch.setattr("investolab.data.banxico.requests.get", boom)
    out = get_usdmxn_fix()
    assert out.source == SOURCE_FALLBACK
    assert out.value == FALLBACK_USDMXN_FIX


def test_malformed_response_falls_back(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BANXICO_TOKEN", "secret")
    monkeypatch.setattr("investolab.data.banxico.requests.get", lambda *a, **kw: _resp({"bmx": {}}))
    out = get_cetes_28d()
    assert out.source == SOURCE_FALLBACK


# ---------------------------------------------------------------------------
# caching / TTL
# ---------------------------------------------------------------------------
def test_cache_hit_skips_http(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("BANXICO_TOKEN", "secret")
    storage = Storage(tmp_path / "b.sqlite")
    storage.upsert_macro(
        [
            MacroSeries(
                series_code=SERIES_CETES_28D,
                date=datetime.now(UTC).date(),
                value=8.88,
                source=SOURCE_LIVE,
            )
        ]
    )

    def boom(*_: Any, **__: Any) -> MagicMock:
        raise AssertionError("cache should have prevented HTTP call")

    monkeypatch.setattr("investolab.data.banxico.requests.get", boom)
    out = get_cetes_28d(storage=storage)
    assert out.value == 8.88


def test_force_refresh_bypasses_cache(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("BANXICO_TOKEN", "secret")
    storage = Storage(tmp_path / "b.sqlite")
    storage.upsert_macro(
        [
            MacroSeries(
                series_code=SERIES_CETES_28D,
                date=datetime.now(UTC).date(),
                value=8.0,
                source=SOURCE_LIVE,
            )
        ]
    )
    monkeypatch.setattr(
        "investolab.data.banxico.requests.get",
        lambda *a, **kw: _resp(_payload(SERIES_CETES_28D, value="9.99", fecha="08/05/2026")),
    )
    out = get_cetes_28d(storage=storage, force_refresh=True)
    assert out.value == 9.99


def test_stale_cache_triggers_refresh(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("BANXICO_TOKEN", "secret")
    storage = Storage(tmp_path / "b.sqlite")
    storage.upsert_macro(
        [
            MacroSeries(
                series_code=SERIES_CETES_28D,
                date=(datetime.now(UTC) - timedelta(days=10)).date(),
                value=7.0,
                source=SOURCE_LIVE,
            )
        ]
    )
    monkeypatch.setattr(
        "investolab.data.banxico.requests.get",
        lambda *a, **kw: _resp(_payload(SERIES_CETES_28D, value="9.99", fecha="08/05/2026")),
    )
    out = get_cetes_28d(storage=storage)
    assert out.value == 9.99
