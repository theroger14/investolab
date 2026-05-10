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
- [ ] **M2 — Data ingestion** — providers for US & BMV (yfinance, BMV public data), local SQLite cache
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

Run the test & quality suite:

```bash
uv run pytest
uv run ruff check src/ tests/
uv run mypy --strict src/
```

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
