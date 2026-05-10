"""Tests for the curated watchlists."""

from __future__ import annotations

import pytest

from investolab.data.universe import (
    MX_FIBRAS,
    MX_STOCKS,
    SIC_ETFS,
    US_ETFS,
    US_STOCKS,
    WATCHLISTS,
    Ticker,
    get_all_tickers,
    get_ticker,
    get_watchlist,
)


def test_watchlist_sizes_meet_minimums() -> None:
    assert len(MX_STOCKS) == 20
    assert len(MX_FIBRAS) >= 10
    assert len(SIC_ETFS) >= 10
    assert len(US_STOCKS) == 20
    assert len(US_ETFS) >= 5


def test_no_duplicate_symbols_within_a_list() -> None:
    for name, tickers in WATCHLISTS.items():
        symbols = [t.symbol for t in tickers]
        assert len(symbols) == len(set(symbols)), f"duplicate in {name}"


def test_mx_lists_use_mx_suffix() -> None:
    for t in MX_STOCKS + MX_FIBRAS + SIC_ETFS:
        assert t.symbol.endswith(".MX"), t.symbol
        assert t.market == "BMV"


def test_us_lists_have_no_mx_suffix() -> None:
    for t in US_STOCKS + US_ETFS:
        assert not t.symbol.endswith(".MX"), t.symbol
        assert t.market in {"NYSE", "NASDAQ"}


def test_fibras_are_real_estate() -> None:
    for t in MX_FIBRAS:
        assert t.instrument == "fibra"
        assert t.sector == "Real Estate"


def test_sic_etfs_flagged() -> None:
    for t in SIC_ETFS:
        assert t.is_sic is True
        assert t.instrument == "etf"


def test_get_watchlist_returns_copy() -> None:
    a = get_watchlist("MX_STOCKS")
    b = get_watchlist("mx_stocks")
    assert [t.symbol for t in a] == [t.symbol for t in b]
    a.pop()
    assert len(get_watchlist("MX_STOCKS")) == 20  # original unchanged


def test_get_watchlist_unknown_raises() -> None:
    with pytest.raises(KeyError, match="Unknown watchlist"):
        get_watchlist("NOPE")


def test_get_all_tickers_dedupes() -> None:
    all_t = get_all_tickers()
    symbols = [t.symbol for t in all_t]
    assert len(symbols) == len(set(symbols))
    # Ensure presence of one ticker from each list
    assert "WALMEX.MX" in symbols
    assert "FUNO11.MX" in symbols
    assert "AAPL" in symbols
    assert "SPY" in symbols


def test_get_ticker_lookup() -> None:
    t = get_ticker("aapl")
    assert isinstance(t, Ticker)
    assert t.symbol == "AAPL"
    assert get_ticker("NEVERLISTED") is None
