# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.2.0] - 2026-05-09

### Added

- `investolab.data.storage` — SQLite-backed persistence wrapping `sqlite-utils`
  with pydantic models (`PriceDaily`, `Fundamentals`, `MacroSeries`,
  `FibraQuarterly`), idempotent upserts, `prune_stale`, and `table_summary`.
- `investolab.data.universe` — curated watchlists (`MX_STOCKS`, `MX_FIBRAS`,
  `SIC_ETFS`, `US_STOCKS`, `US_ETFS`) with sector-tagged `Ticker` records.
- `investolab.data.yfinance_fetcher` — batched price downloads with tenacity
  retry, per-batch backoff, and TTL-cached fundamentals via `yf.Ticker.info`.
- `investolab.data.banxico` — SIE client for Cetes 28d (SF43936) and USDMXN FIX
  (SF43718) with environment-driven token, 24h cache, and clearly-flagged
  static fallbacks when `BANXICO_TOKEN` is absent.
- `investolab.utils.logging` — centralised rich-backed logger.
- CLI commands: `investolab fetch [--tickers|--watchlist] [--days N]
  [--include-fundamentals] [--db PATH]`, `investolab fetch-macro`, and
  `investolab db-status` — all with rich tables, panels, and progress bars.
- `.env.example` documenting `BANXICO_TOKEN` and `INVESTOLAB_LOG_LEVEL`.
- README sections: Data sources, Watchlists, updated Quickstart.
- `docs/known-issues.md` — tracker for yfinance/listing divergences.

### Changed

- Pre-commit ruff version bumped to `v0.13.0` to match local CLI on rule PT001.
- Pre-commit mypy now installs `sqlite-utils`, `pandas-stubs`, `types-requests`,
  `tenacity`, and `pytest` so strict type-checking runs against the same
  signatures as the local `uv run mypy` invocation.

## [0.1.0] - 2026-05-09

### Added

- Project scaffolding: `src/investolab/` package layout with stubs for `data`, `indicators`,
  `fundamental`, `fibras`, `signals`, `backtest`, and `reports` sub-packages.
- CLI skeleton built on `click` with a `hello` command and `--version` flag, rendered with `rich`.
- `python -m investolab` entry point.
- Tooling: `ruff` (strict lint + format), `mypy --strict`, `pytest` with coverage, `pre-commit` hooks.
- GitHub Actions CI: lint, types, and tests on Python 3.12 and 3.13.
- `pyproject.toml` with `hatchling` build backend and console script entry point
  `investolab = "investolab.cli.main:cli"`.
- README, MIT License, and this changelog.

[Unreleased]: https://github.com/rogelio-rdz/investolab/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/rogelio-rdz/investolab/releases/tag/v0.2.0
[0.1.0]: https://github.com/rogelio-rdz/investolab/releases/tag/v0.1.0
