# Known issues

A running log of upstream divergences we've hit and the workaround applied.
Update this file whenever you swap a ticker, change a Banxico series code, or
work around a yfinance behavioural change.

---

## yfinance / BMV listings

Curated against yfinance 1.3.0 on 2026-05-09. yfinance is community-maintained
and re-scrapes Yahoo Finance, so coverage of less-liquid Mexican names can
change without notice.

- **`LIVEPOLC-1.MX`** is used instead of `LIVEPOL.MX` because Yahoo splits the
  Liverpool series. If yfinance returns no data, fall back to `LIVEPOLB-1.MX`.
- **`PE&OLES.MX`** carries an `&` in the symbol, which yfinance accepts. If
  HTTP layers along the path strip it, double-check that the URL is
  percent-encoded.
- **FIBRA tickers ending in `.MX`** use the legacy issuance suffix encoded in
  the symbol (e.g. `FUNO11`, `FIBRAPL14`). These are the active series — if a
  FIBRA delists, replace it with a peer of similar AUM and document here.
- **`FIBRAHD15.MX`** has been thinly traded historically; if yfinance returns
  empty data on a given day, the fetcher records it under `failed` rather than
  raising.
- **`FCFE18.MX`** (Fibra CFE) is newer and may have gaps for older periods —
  shorten `--days` if you only need recent data.

## Banxico SIE

- Series codes verified against the SIE catalogue at the time of writing.
  If a series is renamed, update the constant in
  `src/investolab/data/banxico.py` and add an entry here.
- Without a `BANXICO_TOKEN` we emit a fallback row tagged
  `source="BANXICO_FALLBACK"`. Always filter on `source` if you're computing
  metrics from `macro_series` to avoid mixing real and fallback data.

## yfinance fundamentals

- `yf.Ticker(t).info` returns inconsistent fields across markets. Mexican
  emisoras frequently have `None` for `payoutRatio`, `currentRatio`, and
  `beta`. The fetcher stores `None` rather than inventing values; downstream
  consumers must handle missing keys explicitly.
- `cash_flow_negative_quarters` is **not** populated from `info` — the milestone
  4 fundamentals work will derive it from quarterly cashflow statements.
