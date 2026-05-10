"""Tests for the SQLite storage layer."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest

from investolab.data.storage import (
    TABLE_FUNDAMENTALS,
    TABLE_MACRO,
    TABLE_PRICES,
    FibraQuarterly,
    Fundamentals,
    MacroSeries,
    PriceDaily,
    Storage,
    init_db,
)


@pytest.fixture()
def store(tmp_path: Path) -> Storage:
    return Storage(tmp_path / "test.sqlite")


def test_init_db_creates_all_tables(store: Storage) -> None:
    names = set(store.db.table_names())
    assert {TABLE_PRICES, TABLE_FUNDAMENTALS, TABLE_MACRO, "fibra_quarterly"}.issubset(names)


def test_init_db_factory_returns_storage(tmp_path: Path) -> None:
    s = init_db(tmp_path / "factory.sqlite")
    assert isinstance(s, Storage)


def test_upsert_prices_is_idempotent(store: Storage) -> None:
    rows = [
        PriceDaily(
            ticker="AAPL",
            date=date(2026, 1, 5),
            open=180.0,
            high=185.0,
            low=179.0,
            close=184.0,
            adj_close=184.0,
            volume=1_000_000,
            market="NASDAQ",
        )
    ]
    assert store.upsert_prices(rows) == 1
    assert store.upsert_prices(rows) == 1  # second time should not duplicate
    assert store.db[TABLE_PRICES].count == 1

    updated = [rows[0].model_copy(update={"close": 190.0})]
    store.upsert_prices(updated)
    fetched = store.get_prices("AAPL")
    assert fetched[0].close == 190.0


def test_upsert_prices_empty_returns_zero(store: Storage) -> None:
    assert store.upsert_prices([]) == 0


def test_get_prices_filters_by_date_range(store: Storage) -> None:
    rows = [
        PriceDaily(ticker="WALMEX.MX", date=date(2026, 1, d), close=70.0 + d, market="BMV")
        for d in (1, 2, 3, 4, 5)
    ]
    store.upsert_prices(rows)
    out = store.get_prices("WALMEX.MX", start=date(2026, 1, 2), end=date(2026, 1, 4))
    assert [r.date for r in out] == [date(2026, 1, 2), date(2026, 1, 3), date(2026, 1, 4)]


def test_upsert_fundamentals_replaces_existing(store: Storage) -> None:
    f1 = Fundamentals(
        ticker="MSFT",
        fetched_at=datetime(2026, 1, 1, tzinfo=UTC),
        pe_ratio=30.0,
        sector="Technology",
    )
    store.upsert_fundamentals(f1)
    f2 = f1.model_copy(update={"pe_ratio": 28.0, "fetched_at": datetime(2026, 1, 2, tzinfo=UTC)})
    store.upsert_fundamentals(f2)

    got = store.get_fundamentals("MSFT")
    assert got is not None
    assert got.pe_ratio == 28.0
    assert store.db[TABLE_FUNDAMENTALS].count == 1


def test_get_fundamentals_returns_none_for_missing(store: Storage) -> None:
    assert store.get_fundamentals("NOPE") is None


def test_upsert_macro_idempotent(store: Storage) -> None:
    rows = [
        MacroSeries(series_code="SF43936", date=date(2026, 5, 1), value=9.5, source="BANXICO"),
        MacroSeries(series_code="SF43936", date=date(2026, 5, 2), value=9.6, source="BANXICO"),
    ]
    assert store.upsert_macro(rows) == 2
    assert store.upsert_macro(rows) == 2
    assert store.db[TABLE_MACRO].count == 2

    fetched = store.get_macro("SF43936")
    assert [r.value for r in fetched] == [9.5, 9.6]


def test_upsert_macro_empty(store: Storage) -> None:
    assert store.upsert_macro([]) == 0


def test_upsert_fibra_quarterly(store: Storage) -> None:
    row = FibraQuarterly(
        ticker="FUNO11.MX",
        period="2025Q4",
        occupancy_pct=94.5,
        ltv_pct=42.0,
        noi=3_000_000_000.0,
        distribution_per_cbfi=0.62,
        nav_per_cbfi=30.0,
        num_properties=590,
        gla_sqm=11_500_000.0,
        source_url="https://example.com/funo11/q4-2025",
    )
    store.upsert_fibra_quarterly(row)
    store.upsert_fibra_quarterly(row)  # idempotent
    assert store.db["fibra_quarterly"].count == 1


def test_prune_stale_fundamentals(store: Storage) -> None:
    old = Fundamentals(
        ticker="OLD",
        fetched_at=datetime.now(UTC) - timedelta(hours=48),
    )
    fresh = Fundamentals(ticker="NEW", fetched_at=datetime.now(UTC))
    store.upsert_fundamentals(old)
    store.upsert_fundamentals(fresh)
    deleted = store.prune_stale(TABLE_FUNDAMENTALS, ttl_hours=24)
    assert deleted == 1
    assert store.get_fundamentals("OLD") is None
    assert store.get_fundamentals("NEW") is not None


def test_prune_stale_unknown_table_raises(store: Storage) -> None:
    with pytest.raises(ValueError, match="prune_stale"):
        store.prune_stale("not_a_table", ttl_hours=1)


def test_prune_stale_prices_and_macro(store: Storage) -> None:
    old_day = (datetime.now(UTC) - timedelta(days=10)).date()
    new_day = datetime.now(UTC).date()
    store.upsert_prices(
        [
            PriceDaily(ticker="X", date=old_day, market="NYSE"),
            PriceDaily(ticker="X", date=new_day, market="NYSE"),
        ]
    )
    store.upsert_macro(
        [
            MacroSeries(series_code="S", date=old_day, value=1.0, source="T"),
            MacroSeries(series_code="S", date=new_day, value=2.0, source="T"),
        ]
    )
    assert store.prune_stale(TABLE_PRICES, ttl_hours=24) == 1
    assert store.prune_stale(TABLE_MACRO, ttl_hours=24) == 1


def test_table_summary_shape(store: Storage) -> None:
    store.upsert_prices([PriceDaily(ticker="A", date=date(2026, 1, 1), market="NYSE")])
    summary = store.table_summary()
    tables = {row["table"]: row for row in summary}
    assert TABLE_PRICES in tables
    assert tables[TABLE_PRICES]["rows"] == 1
    assert tables[TABLE_PRICES]["earliest"] == "2026-01-01"
    assert tables[TABLE_PRICES]["latest"] == "2026-01-01"


def test_default_path_constructor(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("investolab.data.storage.DEFAULT_DB_PATH", tmp_path / "x" / "db.sqlite")
    s = Storage()
    assert isinstance(s.path, Path)
    assert s.path.parent.exists()


def test_in_memory_storage() -> None:
    s = Storage(":memory:")
    s.upsert_prices([PriceDaily(ticker="Z", date=date(2026, 1, 1), market="NYSE")])
    assert s.get_prices("Z")
