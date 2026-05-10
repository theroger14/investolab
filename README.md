# investolab

```
 ___                  _        _      _
|_ _|_ ____   _____ ___| |_ ___ | |    __ _| |__
 | || '_ \ \ / / _ \ __| __/ _ \| |   / _` | '_ \
 | || | | \ V /  __\__ \ || (_) | |__| (_| | |_) |
|___|_| |_|\_/ \___|___/\__\___/|_____\__,_|_.__/
```

Quantitative analysis CLI for US and Mexican (BMV) stocks, ETFs, and FIBRAs.
Built for personal research: technicals, fundamentals, signals, backtests, and reports — all from the terminal.

> **Disclaimer:** investolab is a research and educational tool. It does **not** provide financial advice and is not a recommendation to buy or sell any security. Markets carry risk; past performance does not guarantee future results. Use at your own risk.

---

## Roadmap

- [x] **M1 — Project scaffolding** — package layout, CLI skeleton, tooling, CI ✅
- [x] **M2 — Data ingestion** — yfinance + Banxico SIE clients, curated watchlists, local SQLite cache ✅
- [ ] **M3 — Technical indicators** — moving averages, RSI, MACD, Bollinger, ATR, ADX
- [ ] **M4 — Fundamental analysis** — ratios, growth, valuation snapshots
- [ ] **M5 — FIBRAs module** — Mexican REIT-specific metrics (NOI, FFO, AFFO, distribution yield)
- [ ] **M6 — Signal engine** — composable rules combining technicals + fundamentals
- [ ] **M7 — Backtester** — vectorized event loop with risk metrics
- [ ] **M8 — Reports** — Rich-rendered terminal reports + Markdown/HTML export

---

## Quickstart

```bash
# clone & enter
git clone https://github.com/rogelio-rdz/investolab.git
cd investolab

# create env and install (uv)
uv venv
uv sync --extra dev

# verify
uv run investolab --version
uv run investolab hello
```

Run with module syntax:

```bash
uv run python -m investolab hello
```

Pull a year of SIC ETF prices into your local SQLite cache:

```bash
uv run investolab fetch --watchlist SIC_ETFS --days 365
uv run investolab db-status
```

Refresh Banxico macro series (Cetes 28d, USDMXN FIX):

```bash
cp .env.example .env  # then add your BANXICO_TOKEN
uv run investolab fetch-macro
```

Run the test & quality suite:

```bash
uv run pytest
uv run ruff check src/ tests/
uv run mypy --strict src/
```

---

## Data sources

| Source       | Coverage                                    | Latency     | TTL cache | Credentials                   |
| ------------ | ------------------------------------------- | ----------- | --------- | ----------------------------- |
| yfinance     | US equities & ETFs, BMV (`.MX`), SIC ETFs   | EOD prices  | n/a       | none                          |
| yfinance.info | US/MX fundamentals (PE, PB, ROE, etc.)     | daily-ish   | 24h       | none                          |
| Banxico SIE  | Cetes 28d (SF43936), USDMXN FIX (SF43718)   | end of day  | 24h       | `BANXICO_TOKEN` (free, optional) |

Without `BANXICO_TOKEN`, the macro fetcher returns clearly-flagged static
fallback values (`source=BANXICO_FALLBACK`) so dependent code keeps working.
Get a free token at <https://www.banxico.org.mx/SieAPIRest/service/v1/token>.

---

## Watchlists

Five curated, hand-picked lists (see `src/investolab/data/universe.py`):

| Name        | Count | Notes                                                              |
| ----------- | ----- | ------------------------------------------------------------------ |
| `MX_STOCKS` | 20    | BMV blue chips (WALMEX, GFNORTEO, FEMSAUBD, AMXB, GMEXICOB, …)     |
| `MX_FIBRAS` | 11    | Active Mexican REITs (FUNO11, FIBRAPL14, FMTY14, TERRA13, …)       |
| `SIC_ETFS`  | 14    | Foreign ETFs cross-listed on the BMV's SIC (IVV, VOO, QQQ, …)      |
| `US_STOCKS` | 20    | Large-cap US (AAPL, MSFT, GOOGL, AMZN, NVDA, BRK-B, …)             |
| `US_ETFS`   | 8     | Broad US ETFs (SPY, QQQ, VTI, VEA, VWO, AGG, BND, GLD)             |

Use any list with `investolab fetch --watchlist <NAME>`. Names are
case-insensitive. Known yfinance/listing divergences are tracked in
[`docs/known-issues.md`](docs/known-issues.md).

---

## Architecture

```
                         ┌──────────────────────┐
                         │      CLI (click)     │
                         │  src/investolab/cli  │
                         └──────────┬───────────┘
                                    │
        ┌───────────────────────────┼───────────────────────────┐
        │                           │                           │
   ┌────▼─────┐              ┌──────▼──────┐             ┌──────▼─────┐
   │   data   │              │ indicators  │             │ fundamental│
   │ ingestion│              │  technicals │             │   ratios   │
   └────┬─────┘              └──────┬──────┘             └──────┬─────┘
        │                           │                           │
        │     ┌─────────────────────┼─────────────────────┐     │
        │     │                     │                     │     │
        │  ┌──▼───┐            ┌────▼────┐           ┌────▼─────▼─┐
        │  │fibras│            │ signals │           │  backtest  │
        │  │ REITs│            │ rules   │           │  engine    │
        │  └──┬───┘            └────┬────┘           └─────┬──────┘
        │     │                     │                      │
        │     └─────────────────────┼──────────────────────┘
        │                           │
   ┌────▼───────────────────────────▼────┐
   │     SQLite cache (sqlite-utils)     │
   └─────────────────┬───────────────────┘
                     │
              ┌──────▼──────┐
              │   reports   │
              │ Rich + MD   │
              └─────────────┘
```

Each layer is an independent Python sub-package under `src/investolab/`. The CLI is the only consumer that wires them together.

---

## Why

Existing retail tools either lock the Mexican market behind paywalls or ignore it entirely (especially FIBRAs). investolab is a personal lab to:

- Treat US and BMV symbols as first-class peers.
- Keep all data, indicators, and signals reproducible and offline-friendly (SQLite cache).
- Combine technical + fundamental + REIT-specific analysis in a single composable signal engine.
- Stay terminal-native, scriptable, and free.

---

## License

MIT — see [LICENSE](LICENSE).
