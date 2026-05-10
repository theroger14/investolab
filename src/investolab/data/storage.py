"""SQLite-backed persistence for market data, fundamentals, and macro series.

Wraps :mod:`sqlite_utils` with strongly-typed pydantic models and idempotent
upserts. The database lives at ``~/.investolab/db.sqlite`` by default and is
created on first use; the :class:`Storage` class is the only object the rest of
the package interacts with.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any, cast

from pydantic import BaseModel, Field
from sqlite_utils import Database
from sqlite_utils.db import NotFoundError, Table

from investolab.utils.logging import get_logger

logger = get_logger(__name__)

DEFAULT_DB_PATH = Path.home() / ".investolab" / "db.sqlite"

# Table names — exposed as constants so tests and CLI can reference them.
TABLE_PRICES = "prices_daily"
TABLE_FUNDAMENTALS = "fundamentals"
TABLE_MACRO = "macro_series"
TABLE_FIBRA = "fibra_quarterly"


# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------
class PriceDaily(BaseModel):
    """One daily OHLCV bar for a single ticker."""

    ticker: str
    date: date
    open: float | None = None
    high: float | None = None
    low: float | None = None
    close: float | None = None
    adj_close: float | None = None
    volume: int | None = None
    market: str  # e.g. "BMV", "NYSE", "NASDAQ"


class Fundamentals(BaseModel):
    """Snapshot of fundamental ratios for a ticker at a point in time."""

    ticker: str
    fetched_at: datetime
    pe_ratio: float | None = None
    pb_ratio: float | None = None
    roe: float | None = None
    dividend_yield: float | None = None
    payout_ratio: float | None = None
    debt_equity: float | None = None
    current_ratio: float | None = None
    market_cap: float | None = None
    beta: float | None = None
    sector: str | None = None
    cash_flow_negative_quarters: int | None = None


class MacroSeries(BaseModel):
    """Single observation of a macro series (e.g. Cetes 28d, USDMXN FIX)."""

    series_code: str
    date: date
    value: float
    source: str  # e.g. "BANXICO", "BANXICO_FALLBACK"


class FibraQuarterly(BaseModel):
    """Quarterly operating metrics for a Mexican FIBRA."""

    ticker: str
    period: str  # e.g. "2025Q4"
    occupancy_pct: float | None = None
    ltv_pct: float | None = None
    noi: float | None = None
    distribution_per_cbfi: float | None = None
    nav_per_cbfi: float | None = None
    num_properties: int | None = None
    gla_sqm: float | None = None
    source_url: str | None = None
    notes: str | None = Field(default=None)


# ---------------------------------------------------------------------------
# Storage class
# ---------------------------------------------------------------------------
class Storage:
    """Idempotent SQLite store for the data layer.

    Parameters
    ----------
    path:
        Filesystem location of the SQLite database. The parent directory is
        created if it does not exist. Pass ``":memory:"`` for an ephemeral
        database (used by tests).
    """

    def __init__(self, path: Path | str | None = None) -> None:
        self.path: Path | str
        if path is None:
            self.path = DEFAULT_DB_PATH
            DEFAULT_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        elif path == ":memory:":
            self.path = ":memory:"
        else:
            self.path = Path(path)
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)

        self.db = Database(self.path)
        self.init_db()

    def _t(self, name: str) -> Table:
        """Return ``self.db[name]`` typed as a :class:`Table` (never a view)."""
        return cast(Table, self.db[name])

    # -- schema ---------------------------------------------------------
    def init_db(self) -> None:
        """Create all tables and indexes if they do not exist."""
        self._t(TABLE_PRICES).create(
            {
                "ticker": str,
                "date": str,
                "open": float,
                "high": float,
                "low": float,
                "close": float,
                "adj_close": float,
                "volume": int,
                "market": str,
            },
            pk=("ticker", "date"),
            if_not_exists=True,
        )
        self._t(TABLE_FUNDAMENTALS).create(
            {
                "ticker": str,
                "fetched_at": str,
                "pe_ratio": float,
                "pb_ratio": float,
                "roe": float,
                "dividend_yield": float,
                "payout_ratio": float,
                "debt_equity": float,
                "current_ratio": float,
                "market_cap": float,
                "beta": float,
                "sector": str,
                "cash_flow_negative_quarters": int,
            },
            pk="ticker",
            if_not_exists=True,
        )
        self._t(TABLE_MACRO).create(
            {
                "series_code": str,
                "date": str,
                "value": float,
                "source": str,
            },
            pk=("series_code", "date"),
            if_not_exists=True,
        )
        self._t(TABLE_FIBRA).create(
            {
                "ticker": str,
                "period": str,
                "occupancy_pct": float,
                "ltv_pct": float,
                "noi": float,
                "distribution_per_cbfi": float,
                "nav_per_cbfi": float,
                "num_properties": int,
                "gla_sqm": float,
                "source_url": str,
                "notes": str,
            },
            pk=("ticker", "period"),
            if_not_exists=True,
        )

    # -- upserts --------------------------------------------------------
    def upsert_prices(self, rows: Iterable[PriceDaily]) -> int:
        """Insert or replace daily price rows. Returns the count written."""
        records = [_serialise(row) for row in rows]
        if not records:
            return 0
        self._t(TABLE_PRICES).upsert_all(records, pk=("ticker", "date"))
        logger.debug("Upserted %d price rows", len(records))
        return len(records)

    def upsert_fundamentals(self, row: Fundamentals) -> None:
        """Insert or replace a single fundamentals snapshot."""
        self._t(TABLE_FUNDAMENTALS).upsert(_serialise(row), pk="ticker")
        logger.debug("Upserted fundamentals for %s", row.ticker)

    def upsert_macro(self, rows: Iterable[MacroSeries]) -> int:
        """Insert or replace macro observations."""
        records = [_serialise(row) for row in rows]
        if not records:
            return 0
        self._t(TABLE_MACRO).upsert_all(records, pk=("series_code", "date"))
        logger.debug("Upserted %d macro rows", len(records))
        return len(records)

    def upsert_fibra_quarterly(self, row: FibraQuarterly) -> None:
        """Insert or replace a quarterly FIBRA snapshot."""
        self._t(TABLE_FIBRA).upsert(_serialise(row), pk=("ticker", "period"))
        logger.debug("Upserted FIBRA %s %s", row.ticker, row.period)

    # -- reads ----------------------------------------------------------
    def get_prices(
        self,
        ticker: str,
        start: date | None = None,
        end: date | None = None,
    ) -> list[PriceDaily]:
        """Return price rows for ``ticker`` ordered by date ascending."""
        clauses = ["ticker = :ticker"]
        params: dict[str, Any] = {"ticker": ticker}
        if start is not None:
            clauses.append("date >= :start")
            params["start"] = start.isoformat()
        if end is not None:
            clauses.append("date <= :end")
            params["end"] = end.isoformat()
        where = " AND ".join(clauses)
        sql = f"SELECT * FROM {TABLE_PRICES} WHERE {where} ORDER BY date ASC"
        rows = list(self.db.query(sql, params))
        return [PriceDaily.model_validate(_deserialise_price(r)) for r in rows]

    def get_fundamentals(self, ticker: str) -> Fundamentals | None:
        """Return the latest fundamentals snapshot for ``ticker`` or ``None``."""
        try:
            row = self._t(TABLE_FUNDAMENTALS).get(ticker)
        except NotFoundError:
            return None
        return Fundamentals.model_validate(_deserialise_fundamentals(row))

    def get_macro(
        self,
        series_code: str,
        start: date | None = None,
        end: date | None = None,
    ) -> list[MacroSeries]:
        """Return macro rows for ``series_code`` ordered by date ascending."""
        clauses = ["series_code = :code"]
        params: dict[str, Any] = {"code": series_code}
        if start is not None:
            clauses.append("date >= :start")
            params["start"] = start.isoformat()
        if end is not None:
            clauses.append("date <= :end")
            params["end"] = end.isoformat()
        where = " AND ".join(clauses)
        sql = f"SELECT * FROM {TABLE_MACRO} WHERE {where} ORDER BY date ASC"
        rows = list(self.db.query(sql, params))
        return [MacroSeries.model_validate(_deserialise_macro(r)) for r in rows]

    # -- maintenance ----------------------------------------------------
    def prune_stale(self, table: str, ttl_hours: int) -> int:
        """Delete rows from ``table`` whose timestamp column is older than ``ttl_hours``.

        Only tables with a recognised timestamp column are supported:
        ``fundamentals.fetched_at`` and ``prices_daily.date``. Returns the
        number of rows deleted.
        """
        cutoff = datetime.now(UTC) - timedelta(hours=ttl_hours)
        if table == TABLE_FUNDAMENTALS:
            sql = f"DELETE FROM {TABLE_FUNDAMENTALS} WHERE fetched_at < :cutoff"
            params = {"cutoff": cutoff.isoformat()}
        elif table == TABLE_PRICES:
            sql = f"DELETE FROM {TABLE_PRICES} WHERE date < :cutoff"
            params = {"cutoff": cutoff.date().isoformat()}
        elif table == TABLE_MACRO:
            sql = f"DELETE FROM {TABLE_MACRO} WHERE date < :cutoff"
            params = {"cutoff": cutoff.date().isoformat()}
        else:
            raise ValueError(f"prune_stale not supported for table {table!r}")

        before: int = self._t(table).count
        self.db.execute(sql, params)
        after: int = self._t(table).count
        deleted = before - after
        logger.info("Pruned %d stale rows from %s", deleted, table)
        return deleted

    # -- introspection --------------------------------------------------
    def table_summary(self) -> list[dict[str, Any]]:
        """Return a list of dicts describing each known table for ``db-status``."""
        out: list[dict[str, Any]] = []
        for table, date_col in (
            (TABLE_PRICES, "date"),
            (TABLE_FUNDAMENTALS, "fetched_at"),
            (TABLE_MACRO, "date"),
            (TABLE_FIBRA, None),
        ):
            row_count: int = self._t(table).count
            entry: dict[str, Any] = {"table": table, "rows": row_count}
            if date_col and row_count > 0:
                min_max = next(
                    iter(
                        self.db.query(
                            f"SELECT MIN({date_col}) AS lo, MAX({date_col}) AS hi FROM {table}"
                        )
                    )
                )
                entry["earliest"] = min_max["lo"]
                entry["latest"] = min_max["hi"]
            out.append(entry)
        return out


# ---------------------------------------------------------------------------
# Serialisation helpers
# ---------------------------------------------------------------------------
def _serialise(model: BaseModel) -> dict[str, Any]:
    """Convert a pydantic model into a sqlite-friendly dict (dates → ISO)."""
    data = model.model_dump()
    for key, value in list(data.items()):
        if isinstance(value, datetime | date):
            data[key] = value.isoformat()
    return data


def _deserialise_price(row: dict[str, Any]) -> dict[str, Any]:
    out = dict(row)
    if isinstance(out.get("date"), str):
        out["date"] = date.fromisoformat(out["date"])
    return out


def _deserialise_fundamentals(row: dict[str, Any]) -> dict[str, Any]:
    out = dict(row)
    if isinstance(out.get("fetched_at"), str):
        out["fetched_at"] = datetime.fromisoformat(out["fetched_at"])
    return out


def _deserialise_macro(row: dict[str, Any]) -> dict[str, Any]:
    out = dict(row)
    if isinstance(out.get("date"), str):
        out["date"] = date.fromisoformat(out["date"])
    return out


def init_db(path: Path | str | None = None) -> Storage:
    """Convenience constructor returning a ready-to-use :class:`Storage`."""
    return Storage(path)


__all__: Sequence[str] = (
    "DEFAULT_DB_PATH",
    "TABLE_FIBRA",
    "TABLE_FUNDAMENTALS",
    "TABLE_MACRO",
    "TABLE_PRICES",
    "FibraQuarterly",
    "Fundamentals",
    "MacroSeries",
    "PriceDaily",
    "Storage",
    "init_db",
)
