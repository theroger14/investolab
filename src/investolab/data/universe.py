"""Curated investable universes for investolab.

The watchlists below are hand-picked to give M2 a working dataset for both
Mexican (BMV) and US markets, plus the SIC ETF subset that retail Mexican
investors actually buy. They are intentionally small and biased toward liquid,
investable names — not exhaustive index reconstructions.

If yfinance ever stops returning data for a ticker (delisting, ticker rename,
exchange migration), document the swap in ``docs/known-issues.md`` and update
the constant here. Sector mapping uses GICS-style top-level sectors and is
needed by the upcoming fundamental-analysis milestone.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Market = Literal["BMV", "NYSE", "NASDAQ"]
Instrument = Literal["stock", "etf", "fibra"]
WatchlistName = Literal["MX_STOCKS", "MX_FIBRAS", "SIC_ETFS", "US_STOCKS", "US_ETFS"]


class Ticker(BaseModel):
    """A single tradable instrument in one of investolab's curated lists."""

    symbol: str
    market: Market
    instrument: Instrument
    sector: str | None = None
    is_sic: bool = Field(
        default=False,
        description="True for foreign instruments cross-listed on the BMV's SIC.",
    )
    name: str


# ---------------------------------------------------------------------------
# Mexican equities (BMV)
# ---------------------------------------------------------------------------
# Series codes follow yfinance conventions; tickers carry the ``.MX`` suffix.
# Sector mapping is GICS top-level (Consumer Staples, Financials, etc.).
MX_STOCKS: list[Ticker] = [
    Ticker(
        symbol="WALMEX.MX",
        market="BMV",
        instrument="stock",
        sector="Consumer Staples",
        name="Walmart de México",
    ),
    Ticker(
        symbol="GFNORTEO.MX",
        market="BMV",
        instrument="stock",
        sector="Financials",
        name="Grupo Financiero Banorte",
    ),
    Ticker(
        symbol="FEMSAUBD.MX",
        market="BMV",
        instrument="stock",
        sector="Consumer Staples",
        name="FEMSA",
    ),
    Ticker(
        symbol="AMXB.MX",
        market="BMV",
        instrument="stock",
        sector="Communication Services",
        name="América Móvil",
    ),
    Ticker(
        symbol="GMEXICOB.MX",
        market="BMV",
        instrument="stock",
        sector="Materials",
        name="Grupo México",
    ),
    Ticker(
        symbol="CEMEXCPO.MX", market="BMV", instrument="stock", sector="Materials", name="Cemex"
    ),
    Ticker(
        symbol="KOFUBL.MX",
        market="BMV",
        instrument="stock",
        sector="Consumer Staples",
        name="Coca-Cola FEMSA",
    ),
    Ticker(
        symbol="BIMBOA.MX",
        market="BMV",
        instrument="stock",
        sector="Consumer Staples",
        name="Grupo Bimbo",
    ),
    Ticker(symbol="ALFAA.MX", market="BMV", instrument="stock", sector="Industrials", name="Alfa"),
    Ticker(
        symbol="GRUMAB.MX",
        market="BMV",
        instrument="stock",
        sector="Consumer Staples",
        name="Gruma",
    ),
    Ticker(
        symbol="TLEVISACPO.MX",
        market="BMV",
        instrument="stock",
        sector="Communication Services",
        name="Grupo Televisa",
    ),
    Ticker(
        symbol="ALSEA.MX",
        market="BMV",
        instrument="stock",
        sector="Consumer Discretionary",
        name="Alsea",
    ),
    Ticker(
        symbol="GAPB.MX",
        market="BMV",
        instrument="stock",
        sector="Industrials",
        name="Grupo Aeroportuario del Pacífico",
    ),
    Ticker(
        symbol="ASURB.MX",
        market="BMV",
        instrument="stock",
        sector="Industrials",
        name="Grupo Aeroportuario del Sureste",
    ),
    Ticker(
        symbol="BBAJIOO.MX",
        market="BMV",
        instrument="stock",
        sector="Financials",
        name="Banco del Bajío",
    ),
    Ticker(
        symbol="ORBIA.MX",
        market="BMV",
        instrument="stock",
        sector="Materials",
        name="Orbia Advance Corporation",
    ),
    Ticker(
        symbol="KIMBERA.MX",
        market="BMV",
        instrument="stock",
        sector="Consumer Staples",
        name="Kimberly-Clark de México",
    ),
    Ticker(
        symbol="ELEKTRA.MX",
        market="BMV",
        instrument="stock",
        sector="Consumer Discretionary",
        name="Grupo Elektra",
    ),
    Ticker(
        symbol="LIVEPOLC-1.MX",
        market="BMV",
        instrument="stock",
        sector="Consumer Discretionary",
        name="El Puerto de Liverpool",
    ),
    Ticker(
        symbol="PE&OLES.MX",
        market="BMV",
        instrument="stock",
        sector="Materials",
        name="Industrias Peñoles",
    ),
]


# ---------------------------------------------------------------------------
# Mexican FIBRAs
# ---------------------------------------------------------------------------
MX_FIBRAS: list[Ticker] = [
    Ticker(
        symbol="FUNO11.MX", market="BMV", instrument="fibra", sector="Real Estate", name="Fibra Uno"
    ),
    Ticker(
        symbol="FIBRAPL14.MX",
        market="BMV",
        instrument="fibra",
        sector="Real Estate",
        name="Fibra Prologis",
    ),
    Ticker(
        symbol="FMTY14.MX",
        market="BMV",
        instrument="fibra",
        sector="Real Estate",
        name="Fibra Monterrey",
    ),
    Ticker(
        symbol="TERRA13.MX",
        market="BMV",
        instrument="fibra",
        sector="Real Estate",
        name="Terrafina",
    ),
    Ticker(
        symbol="DANHOS13.MX",
        market="BMV",
        instrument="fibra",
        sector="Real Estate",
        name="Fibra Danhos",
    ),
    Ticker(
        symbol="FIHO12.MX",
        market="BMV",
        instrument="fibra",
        sector="Real Estate",
        name="Fibra Hotel",
    ),
    Ticker(
        symbol="FIBRAMQ12.MX",
        market="BMV",
        instrument="fibra",
        sector="Real Estate",
        name="Fibra Macquarie",
    ),
    Ticker(
        symbol="FSHOP13.MX",
        market="BMV",
        instrument="fibra",
        sector="Real Estate",
        name="Fibra Shop",
    ),
    Ticker(
        symbol="FIBRAHD15.MX",
        market="BMV",
        instrument="fibra",
        sector="Real Estate",
        name="Fibra HD",
    ),
    Ticker(
        symbol="FNOVA17.MX",
        market="BMV",
        instrument="fibra",
        sector="Real Estate",
        name="Fibra Nova",
    ),
    Ticker(
        symbol="FCFE18.MX", market="BMV", instrument="fibra", sector="Real Estate", name="Fibra CFE"
    ),
]


# ---------------------------------------------------------------------------
# SIC ETFs — foreign ETFs cross-listed on the Mexican exchange
# ---------------------------------------------------------------------------
SIC_ETFS: list[Ticker] = [
    Ticker(
        symbol="IVV.MX",
        market="BMV",
        instrument="etf",
        sector="Equity-US",
        is_sic=True,
        name="iShares Core S&P 500",
    ),
    Ticker(
        symbol="VOO.MX",
        market="BMV",
        instrument="etf",
        sector="Equity-US",
        is_sic=True,
        name="Vanguard S&P 500",
    ),
    Ticker(
        symbol="QQQ.MX",
        market="BMV",
        instrument="etf",
        sector="Equity-US",
        is_sic=True,
        name="Invesco QQQ",
    ),
    Ticker(
        symbol="VTI.MX",
        market="BMV",
        instrument="etf",
        sector="Equity-US",
        is_sic=True,
        name="Vanguard Total Stock Market",
    ),
    Ticker(
        symbol="VEA.MX",
        market="BMV",
        instrument="etf",
        sector="Equity-DM",
        is_sic=True,
        name="Vanguard FTSE Developed Markets",
    ),
    Ticker(
        symbol="VWO.MX",
        market="BMV",
        instrument="etf",
        sector="Equity-EM",
        is_sic=True,
        name="Vanguard FTSE Emerging Markets",
    ),
    Ticker(
        symbol="AGG.MX",
        market="BMV",
        instrument="etf",
        sector="Fixed Income",
        is_sic=True,
        name="iShares Core US Aggregate Bond",
    ),
    Ticker(
        symbol="BND.MX",
        market="BMV",
        instrument="etf",
        sector="Fixed Income",
        is_sic=True,
        name="Vanguard Total Bond Market",
    ),
    Ticker(
        symbol="GLD.MX",
        market="BMV",
        instrument="etf",
        sector="Commodities",
        is_sic=True,
        name="SPDR Gold Shares",
    ),
    Ticker(
        symbol="XLK.MX",
        market="BMV",
        instrument="etf",
        sector="Equity-US-Tech",
        is_sic=True,
        name="Tech Select Sector SPDR",
    ),
    Ticker(
        symbol="XLF.MX",
        market="BMV",
        instrument="etf",
        sector="Equity-US-Financials",
        is_sic=True,
        name="Financial Select Sector SPDR",
    ),
    Ticker(
        symbol="XLE.MX",
        market="BMV",
        instrument="etf",
        sector="Equity-US-Energy",
        is_sic=True,
        name="Energy Select Sector SPDR",
    ),
    Ticker(
        symbol="XLV.MX",
        market="BMV",
        instrument="etf",
        sector="Equity-US-Health",
        is_sic=True,
        name="Health Care Select Sector SPDR",
    ),
    Ticker(
        symbol="IBIT.MX",
        market="BMV",
        instrument="etf",
        sector="Crypto",
        is_sic=True,
        name="iShares Bitcoin Trust",
    ),
]


# ---------------------------------------------------------------------------
# US single-name equities
# ---------------------------------------------------------------------------
US_STOCKS: list[Ticker] = [
    Ticker(
        symbol="AAPL",
        market="NASDAQ",
        instrument="stock",
        sector="Information Technology",
        name="Apple",
    ),
    Ticker(
        symbol="MSFT",
        market="NASDAQ",
        instrument="stock",
        sector="Information Technology",
        name="Microsoft",
    ),
    Ticker(
        symbol="GOOGL",
        market="NASDAQ",
        instrument="stock",
        sector="Communication Services",
        name="Alphabet (Class A)",
    ),
    Ticker(
        symbol="AMZN",
        market="NASDAQ",
        instrument="stock",
        sector="Consumer Discretionary",
        name="Amazon",
    ),
    Ticker(
        symbol="META",
        market="NASDAQ",
        instrument="stock",
        sector="Communication Services",
        name="Meta Platforms",
    ),
    Ticker(
        symbol="NVDA",
        market="NASDAQ",
        instrument="stock",
        sector="Information Technology",
        name="NVIDIA",
    ),
    Ticker(
        symbol="BRK-B",
        market="NYSE",
        instrument="stock",
        sector="Financials",
        name="Berkshire Hathaway (Class B)",
    ),
    Ticker(
        symbol="JPM", market="NYSE", instrument="stock", sector="Financials", name="JPMorgan Chase"
    ),
    Ticker(symbol="V", market="NYSE", instrument="stock", sector="Financials", name="Visa"),
    Ticker(symbol="MA", market="NYSE", instrument="stock", sector="Financials", name="Mastercard"),
    Ticker(
        symbol="JNJ",
        market="NYSE",
        instrument="stock",
        sector="Health Care",
        name="Johnson & Johnson",
    ),
    Ticker(
        symbol="UNH",
        market="NYSE",
        instrument="stock",
        sector="Health Care",
        name="UnitedHealth Group",
    ),
    Ticker(
        symbol="PG",
        market="NYSE",
        instrument="stock",
        sector="Consumer Staples",
        name="Procter & Gamble",
    ),
    Ticker(
        symbol="KO",
        market="NYSE",
        instrument="stock",
        sector="Consumer Staples",
        name="The Coca-Cola Company",
    ),
    Ticker(
        symbol="PEP", market="NASDAQ", instrument="stock", sector="Consumer Staples", name="PepsiCo"
    ),
    Ticker(
        symbol="HD",
        market="NYSE",
        instrument="stock",
        sector="Consumer Discretionary",
        name="The Home Depot",
    ),
    Ticker(
        symbol="COST",
        market="NASDAQ",
        instrument="stock",
        sector="Consumer Staples",
        name="Costco Wholesale",
    ),
    Ticker(
        symbol="WMT", market="NYSE", instrument="stock", sector="Consumer Staples", name="Walmart"
    ),
    Ticker(symbol="XOM", market="NYSE", instrument="stock", sector="Energy", name="Exxon Mobil"),
    Ticker(symbol="CVX", market="NYSE", instrument="stock", sector="Energy", name="Chevron"),
]


# ---------------------------------------------------------------------------
# US ETFs (broad, liquid)
# ---------------------------------------------------------------------------
US_ETFS: list[Ticker] = [
    Ticker(symbol="SPY", market="NYSE", instrument="etf", sector="Equity-US", name="SPDR S&P 500"),
    Ticker(symbol="QQQ", market="NASDAQ", instrument="etf", sector="Equity-US", name="Invesco QQQ"),
    Ticker(
        symbol="VTI",
        market="NYSE",
        instrument="etf",
        sector="Equity-US",
        name="Vanguard Total Stock Market",
    ),
    Ticker(
        symbol="VEA",
        market="NYSE",
        instrument="etf",
        sector="Equity-DM",
        name="Vanguard FTSE Developed Markets",
    ),
    Ticker(
        symbol="VWO",
        market="NYSE",
        instrument="etf",
        sector="Equity-EM",
        name="Vanguard FTSE Emerging Markets",
    ),
    Ticker(
        symbol="AGG",
        market="NYSE",
        instrument="etf",
        sector="Fixed Income",
        name="iShares Core US Aggregate Bond",
    ),
    Ticker(
        symbol="BND",
        market="NASDAQ",
        instrument="etf",
        sector="Fixed Income",
        name="Vanguard Total Bond Market",
    ),
    Ticker(
        symbol="GLD", market="NYSE", instrument="etf", sector="Commodities", name="SPDR Gold Shares"
    ),
]


WATCHLISTS: dict[WatchlistName, list[Ticker]] = {
    "MX_STOCKS": MX_STOCKS,
    "MX_FIBRAS": MX_FIBRAS,
    "SIC_ETFS": SIC_ETFS,
    "US_STOCKS": US_STOCKS,
    "US_ETFS": US_ETFS,
}


def get_watchlist(name: str) -> list[Ticker]:
    """Return the watchlist registered under ``name`` (case-insensitive).

    Raises
    ------
    KeyError
        If ``name`` is not one of the five registered watchlists.
    """
    key = name.upper()
    for registered, tickers in WATCHLISTS.items():
        if registered == key:
            return list(tickers)
    valid = ", ".join(WATCHLISTS)
    raise KeyError(f"Unknown watchlist {name!r}. Choose one of: {valid}")


def get_all_tickers() -> list[Ticker]:
    """Return every ticker across every watchlist, de-duplicated by symbol."""
    seen: dict[str, Ticker] = {}
    for tickers in WATCHLISTS.values():
        for t in tickers:
            seen.setdefault(t.symbol, t)
    return list(seen.values())


def get_ticker(symbol: str) -> Ticker | None:
    """Return the :class:`Ticker` matching ``symbol`` or ``None``."""
    target = symbol.upper()
    for t in get_all_tickers():
        if t.symbol.upper() == target:
            return t
    return None


__all__ = [
    "MX_FIBRAS",
    "MX_STOCKS",
    "SIC_ETFS",
    "US_ETFS",
    "US_STOCKS",
    "WATCHLISTS",
    "Instrument",
    "Market",
    "Ticker",
    "WatchlistName",
    "get_all_tickers",
    "get_ticker",
    "get_watchlist",
]
