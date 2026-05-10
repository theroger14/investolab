"""Smoke tests for ``investolab fetch / fetch-macro / db-status``."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from unittest.mock import MagicMock

import pandas as pd
import pytest
import requests
from click.testing import CliRunner

from investolab.cli.data_cmd import _period_from_days, _resolve_tickers
from investolab.cli.main import cli
from investolab.data import yfinance_fetcher as yfetch
from investolab.data.banxico import (
    SERIES_CETES_28D,
    SERIES_USDMXN_FIX,
)
from investolab.data.storage import PriceDaily, Storage


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def _multi_frame(symbols: list[str]) -> pd.DataFrame:
    cols = pd.MultiIndex.from_product(
        [symbols, ["Open", "High", "Low", "Close", "Adj Close", "Volume"]]
    )
    idx = pd.date_range("2026-01-02", periods=2, freq="B")
    rows = []
    for _ in range(2):
        rows.append([100.0, 101.0, 99.0, 100.5, 100.5, 1_000_000] * len(symbols))
    return pd.DataFrame(rows, index=idx, columns=cols)


def _banxico_resp(value: str = "9.45") -> MagicMock:
    mock = MagicMock(spec=requests.Response)
    mock.json.return_value = {
        "bmx": {"series": [{"idSerie": "X", "datos": [{"fecha": "08/05/2026", "dato": value}]}]}
    }
    mock.raise_for_status.return_value = None
    return mock


# ---------------------------------------------------------------------------
# pure helpers
# ---------------------------------------------------------------------------
def test_resolve_tickers_explicit_csv() -> None:
    assert _resolve_tickers("AAPL, MSFT", None) == ["AAPL", "MSFT"]


def test_resolve_tickers_watchlist() -> None:
    assert "WALMEX.MX" in _resolve_tickers(None, "MX_STOCKS")


def test_resolve_tickers_default_returns_universe() -> None:
    assert len(_resolve_tickers(None, None)) > 50


def test_resolve_tickers_conflict() -> None:
    import click

    with pytest.raises(click.UsageError):
        _resolve_tickers("AAPL", "US_STOCKS")


def test_resolve_tickers_unknown_watchlist() -> None:
    import click

    with pytest.raises(click.BadParameter):
        _resolve_tickers(None, "NOPE")


@pytest.mark.parametrize(
    ("days", "expected"),
    [
        (1, "5d"),
        (10, "1mo"),
        (60, "3mo"),
        (180, "6mo"),
        (365, "1y"),
        (1000, "5y"),
        (3000, "10y"),
    ],
)
def test_period_from_days(days: int, expected: str) -> None:
    assert _period_from_days(days) == expected


# ---------------------------------------------------------------------------
# fetch command
# ---------------------------------------------------------------------------
def test_fetch_cmd_smoke(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr("yfinance.download", lambda *a, **kw: _multi_frame(["AAPL", "MSFT"]))
    monkeypatch.setattr("time.sleep", lambda *_: None)

    runner = CliRunner()
    db = tmp_path / "cli.sqlite"
    result = runner.invoke(
        cli,
        ["fetch", "--tickers", "AAPL,MSFT", "--days", "30", "--db", str(db)],
    )
    assert result.exit_code == 0, result.output
    assert "Stored" in result.output

    storage = Storage(db)
    assert storage.get_prices("AAPL")
    assert storage.get_prices("MSFT")


def test_fetch_cmd_reports_failed(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # Only AAPL present in the frame; MSFT requested → reported failed
    monkeypatch.setattr("yfinance.download", lambda *a, **kw: _multi_frame(["AAPL"]))
    monkeypatch.setattr("time.sleep", lambda *_: None)
    runner = CliRunner()
    result = runner.invoke(
        cli,
        ["fetch", "--tickers", "AAPL,MSFT", "--days", "5", "--db", str(tmp_path / "x.sqlite")],
    )
    assert result.exit_code == 0, result.output
    assert "Failed" in result.output
    assert "MSFT" in result.output


def test_fetch_cmd_fundamentals_flag(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr("yfinance.download", lambda *a, **kw: _multi_frame(["AAPL"]))
    monkeypatch.setattr("time.sleep", lambda *_: None)
    monkeypatch.setattr(
        yfetch,
        "_yf_info",
        lambda _t: {"trailingPE": 25.0, "sector": "Information Technology"},
    )
    runner = CliRunner()
    result = runner.invoke(
        cli,
        [
            "fetch",
            "--tickers",
            "AAPL",
            "--days",
            "5",
            "--include-fundamentals",
            "--db",
            str(tmp_path / "f.sqlite"),
        ],
    )
    assert result.exit_code == 0, result.output
    assert "Fundamentals" in result.output


def test_fetch_cmd_with_watchlist(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr("yfinance.download", lambda *a, **kw: _multi_frame(["SPY"]))
    monkeypatch.setattr("time.sleep", lambda *_: None)
    runner = CliRunner()
    result = runner.invoke(
        cli,
        ["fetch", "--watchlist", "us_etfs", "--days", "5", "--db", str(tmp_path / "w.sqlite")],
    )
    assert result.exit_code == 0, result.output


def test_fetch_cmd_rejects_both_filters(tmp_path: Path) -> None:
    runner = CliRunner()
    result = runner.invoke(
        cli,
        [
            "fetch",
            "--tickers",
            "AAPL",
            "--watchlist",
            "US_STOCKS",
            "--db",
            str(tmp_path / "x.sqlite"),
        ],
    )
    assert result.exit_code != 0
    assert "not both" in result.output.lower()


# ---------------------------------------------------------------------------
# fetch-macro
# ---------------------------------------------------------------------------
def test_fetch_macro_cmd_no_token(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("BANXICO_TOKEN", raising=False)
    runner = CliRunner()
    result = runner.invoke(
        cli, ["fetch-macro", "--db", str(tmp_path / "m.sqlite"), "--force-refresh"]
    )
    assert result.exit_code == 0, result.output
    assert "BANXICO_FALLBACK" in result.output


def test_fetch_macro_cmd_live(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("BANXICO_TOKEN", "secret")
    monkeypatch.setattr(
        "investolab.data.banxico.requests.get", lambda *a, **kw: _banxico_resp("9.55")
    )
    runner = CliRunner()
    db = tmp_path / "live.sqlite"
    result = runner.invoke(cli, ["fetch-macro", "--db", str(db), "--force-refresh"])
    assert result.exit_code == 0, result.output
    storage = Storage(db)
    assert storage.get_macro(SERIES_CETES_28D)
    assert storage.get_macro(SERIES_USDMXN_FIX)


# ---------------------------------------------------------------------------
# db-status
# ---------------------------------------------------------------------------
def test_db_status_empty(tmp_path: Path) -> None:
    runner = CliRunner()
    result = runner.invoke(cli, ["db-status", "--db", str(tmp_path / "empty.sqlite")])
    assert result.exit_code == 0, result.output
    assert "prices_daily" in result.output
    assert "fundamentals" in result.output


def test_db_status_with_rows(tmp_path: Path) -> None:
    db = tmp_path / "filled.sqlite"
    storage = Storage(db)
    storage.upsert_prices(
        [PriceDaily(ticker="AAPL", date=date(2026, 1, 5), close=180.0, market="NASDAQ")]
    )
    runner = CliRunner()
    result = runner.invoke(cli, ["db-status", "--db", str(db)])
    assert result.exit_code == 0, result.output
    assert "2026-01-05" in result.output


def test_existing_cli_smoke(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Ensure existing hello / version still work alongside data commands."""
    _ = tmp_path
    _ = monkeypatch
    runner = CliRunner()
    assert runner.invoke(cli, ["hello"]).exit_code == 0
    assert runner.invoke(cli, ["--version"]).exit_code == 0
