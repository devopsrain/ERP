# risk-sim runbook (docker compose on the R430)

risk-sim is a stateless FastAPI service: POST a portfolio + correlation
matrix to `/api/v1/simulate`, get VaR / CVaR / margin-call probabilities
back. No database. The API container makes no outbound network calls; a
sidecar compose service (`correlation-job`, same image) fetches Yahoo
Finance history once a day and writes correlation snapshots to a shared
named volume, which the API serves read-only under `/api/v1/correlations`.
It runs as its own compose project, completely separate from the EBMS stack
(own project name `risk-sim`, own bridge network, nothing shared with EBMS).
Host port **8080** (EBMS holds 80/443/8000/8001/5432/6379).

All commands below run from this directory (`risk-sim/`).

## Build + start

```bash
docker compose up -d --build
docker compose ps            # wait for state "healthy"
curl -s http://localhost:8080/healthz
curl -s http://localhost:8080/readyz
```

## Dashboard

The API serves a self-contained correlation dashboard (single HTML page,
inline CSS/JS, no CDNs — works offline) at:

- <http://localhost:8080/> (or `http://<r430-host>:8080/`)
- <http://localhost:8080/dashboard> (same page)

It reads the same `/api/v1/correlations*` endpoints: pick a snapshot date
(defaults to the latest), get the correlation heatmap (blue = positive,
red = negative, gray = uncorrelated), per-ticker stat tiles (last price,
annualized vol %, drift %), and the lookback / skipped-ticker metadata.
Below the heatmap, a "Margin account (CFD, 20% margin)" section shows the
margin-at-open/midday/close stat tiles (the peak one wears a **Peak** badge)
and a per-ticker table with prices, quantity, and the three margin figures
plus a totals row. Under that, a "Margin Required — Year to Date" line chart
plots the daily open/midday/close margin totals from the snapshot's
`margin_timeseries` section (see below; historical midday is a proxy).
Below the margin chart, a "CFD Account P&L — Year to Date" card plots the
cumulative daily P&L of the configured positions from the snapshot's
`pnl_timeseries` section (blue above / red below an emphasized zero
baseline), with Current P&L / Best day / Worst day stat tiles.
Snapshots written before these features existed have no
`margin_account` / `margin_timeseries` / `pnl_timeseries` section — the
dashboard simply hides those blocks for such dates. Before the first correlation-job run it shows an empty state
with the manual-run command instead of data — nothing to fix.

## Run the bundled example

```bash
curl -s -X POST http://localhost:8080/api/v1/simulate \
  -H 'Content-Type: application/json' \
  -d @examples/request_example.json | python3 -m json.tool
```

`examples/request_example.json` is **generated** from the screener's long-term
winners (every name in that bucket, equal 5 000 USD notional, volatility by
theme, 0.70 correlation within a theme / 0.30 across, 20 % margin). Regenerate
it from the latest snapshot whenever the winners list changes:

```bash
docker compose run --rm correlation-job python -m app.make_request --output /data/output/request-latest.json
python -m app.make_request --snapshot /path/to/screener/2026-08-29.json --output examples/request_example.json   # local
```

The JSON response is the output — there are no files written on the server.
Redirect it if you want to keep a copy, e.g. `> results/$(date +%F).json`.

## Real market data (optional, runs OUTSIDE the container)

`data/fetch_market_data.py` pulls Yahoo Finance history and builds a request
payload with your own ticker/lookback choices. Run it on your laptop
(`pip install -r requirements-data.txt`), edit the `position_units` /
`margin_pct` placeholders in the generated `live_request.json`, then POST
that file as above. For the standing daily snapshot of the configured ticker
list, see "Daily correlation snapshots" below — its `latest.json` already
contains a ready-to-POST payload.

## Daily correlation snapshots (`correlation-job`)

A second compose service, `correlation-job`, reuses the same image and runs
`python -m app.daily_correlation --loop`: it computes a snapshot immediately
on start, then sleeps until the next **07:00 UTC** and repeats (plain Python
loop inside the container — no host cron, nothing touches the EBMS stack).
A failed run (Yahoo outage, typo'd ticker file) is logged and retried at the
next 07:00 slot; `restart: unless-stopped` covers reboots.

### Config

Edit `config/tickers.json` on the host (bind-mounted read-only into the job,
no rebuild needed — picked up at the next run):

```json
{
  "tickers": ["AAPL", "MSFT", "CSCO", "MU", "SNDK", "SE", "NOBA.ST"],
  "lookback_days": 90,
  "interval": "1d",
  "positions": { "AAPL": 100, "MSFT": 100, "CSCO": 100, "MU": 100,
                 "SNDK": 100, "SE": 100, "NOBA.ST": 100 },
  "margin_rate": 0.20
}
```

Use Yahoo's symbols (non-US listings need the exchange suffix, e.g.
`NOBA.ST`). Unknown/failed tickers are skipped and listed under `skipped`
in the output; the run only fails if fewer than 2 tickers survive.

`positions` maps ticker -> CFD quantity and `margin_rate` (default 0.20) is
the margin fraction — both feed the `margin_account` section described
below. A ticker without a `positions` entry defaults to quantity 0: it stays
in the correlations but is **omitted from the margin rows entirely** (not
listed with zeros). Set every position to 0 (or drop the key) and the
snapshot is written without a `margin_account` section at all.

Each `positions` entry accepts **two forms, mixed freely** — the plain
quantity shown above, or an object with an optional `entry_price` (the
actual price the CFD position was opened at, used only as the P&L basis):

```json
"positions": {
  "AAPL":  { "qty": 100, "entry_price": 185.5 },
  "MSFT":  { "qty": 100 },
  "CSCO":  100
}
```

`entry_price` is optional: tickers without one fall back to the **first
available close of the current year** as the P&L basis (see the
`pnl_timeseries` section below — which basis was used is recorded per
ticker in the snapshot). Old configs with plain numeric positions keep
working unchanged.

### CFD margin account (`margin_account` in each snapshot)

For the latest trading day the job also records, per positioned ticker, the
open / midday / close price and the margin required at each checkpoint
(`price x quantity x margin_rate`), plus totals:

- `rows[]`: `{ticker, quantity, open, midday, close, midday_source,
  margin_open, margin_midday, margin_close}`
- `totals`: `position_value_{open,midday,close}`,
  `margin_{open,midday,close}`, and `peak_margin` (max of the three margin
  totals)
- `skipped`: positioned tickers Yahoo returned no usable daily bar for

**Midday caveat:** midday is the intraday bar (60m, falling back to 30m)
nearest the session midpoint (`midday_source: "intraday"`). Yahoo's intraday
data is best-effort — when it's missing or doesn't cover the session, the
job uses `(high+low)/2` of the daily bar instead and flags the row with
`midday_source: "hl_midpoint_proxy"` (the dashboard marks such values
with `≈`). That proxy is NOT an actual traded midday price.

Two more caveats: prices are the **unadjusted** daily bars (margin is on
traded prices, not the adjusted series used for correlations), and totals
sum each ticker's native quote currency with no FX conversion (`NOBA.ST` is
SEK, the rest USD) — treat cross-currency totals as indicative only. A
failure in this section never fails the correlation run; the snapshot is
then written without `margin_account` and the reason is in the job log.

### YTD margin time series (`margin_timeseries` in each snapshot)

With positions configured the snapshot also carries a `margin_timeseries`
section: `{margin_rate, midday_source: "hl_midpoint_proxy", points: [...]}`
where each point is `{date, open, midday, close, n_tickers}` — the **total**
margin required at that day's open / midday / close, for every trading day
from Jan 1 of the current year through today (one batched unadjusted-OHLC
download). The dashboard draws it as the "Margin Required — Year to Date"
line chart under the margin table (hidden for snapshots without the section).

- **Midday proxy caveat:** intraday history is not available months back, so
  historical midday is always the `(high+low)/2` daily-bar proxy — indicative
  only, not a traded price. Only today's point is refined with the real
  intraday midday total from `margin_account` when one exists (that point is
  then flagged `midday_source: "intraday"`).
- **History is recomputed fresh each run** from the current
  `config/tickers.json` — it is not accumulated. That means position or
  margin-rate changes apply **retroactively to the whole YTD series**: the
  chart always answers "what would this book have required all year", not
  "what did it require at the time".
- `n_tickers` records how many positioned tickers had a bar that day; a
  lower count = partial day (exchange holiday, late listing), visible in the
  chart tooltip.
- Same guarantee as `margin_account`: any failure only logs a warning and the
  snapshot is written without the section — the correlation run never fails
  because of it.

### CFD account P&L (`pnl_timeseries` in each snapshot)

From the **same single YTD OHLC download** as `margin_timeseries` (the data
is fetched once and feeds both sections), the snapshot also carries a
`pnl_timeseries` section: the cumulative daily profit/loss of the configured
positions from the start of the year through the **last completed trading
day** — a bar dated "today" (a live, partial session) is always dropped.

```json
"pnl_timeseries": {
  "basis_by_ticker": { "AAPL": { "basis": "entry_price", "value": 185.5 },
                       "MSFT": { "basis": "first_close", "value": 421.9 } },
  "points": [ { "date": "2026-01-02", "pnl": -120.5,
                "daily_change": null, "n_tickers": 7 }, ... ]
}
```

- **Basis fallback:** per ticker, P&L is measured against the configured
  `entry_price` when one is set in `config/tickers.json`; otherwise against
  the **first available close of the current year**. `basis_by_ticker`
  records which was used and its value. With the first-close basis a
  ticker's P&L is by construction 0 on its first trading day of the year.
- `pnl(t) = Σ qty × (close(t) − basis)` over the tickers that have a bar
  that day (`n_tickers` keeps partial days visible, exactly as in
  `margin_timeseries`); `daily_change` is `pnl(t) − pnl(t−1)` (`null` on
  the first point — there is no previous day).
- **Fees caveat:** the figures are pure price P&L on unadjusted closes.
  They exclude commissions, spreads, overnight financing / swap charges,
  dividend adjustments and FX conversion (each ticker is summed in its
  native quote currency) — so the real CFD account balance will differ,
  usually to the downside.
- Like the other CFD sections, history is **recomputed fresh each run** from
  the current config (position/entry-price edits apply retroactively to the
  whole YTD series), and any failure only logs a warning — the snapshot is
  then written without the section.

The dashboard renders this as the "CFD Account P&L — Year to Date" card:
a single cumulative-P&L line with an emphasized zero baseline (blue above
zero / red below, matching the heatmap's sign convention), stat tiles for
Current P&L and the Best/Worst `daily_change` days, and a footnote stating
each basis and the fees exclusion.

### Momentum screener (runs after each correlation snapshot)

After writing the correlation snapshot, the same daily job runs a momentum
screener over a ~500-ticker US large-cap universe and writes **separate**
outputs to the same volume:

- `/data/output/screener/YYYY-MM-DD.json` — one file per day, kept as history
- `/data/output/screener-latest.json` — same content, stable name
- `/data/output/screener-hits.json` — hit-days index, upserted on **every**
  snapshot write (daily, `--asof`, `--backfill`); see below

Served by the API (same guarded pattern — empty list / 404 / `{"hits": []}`
before the first run, never a 500):

```bash
curl -s http://localhost:8080/api/v1/screener             # list available dates
curl -s http://localhost:8080/api/v1/screener/latest      # newest screener run
curl -s http://localhost:8080/api/v1/screener/hits        # hit-days index
curl -s http://localhost:8080/api/v1/screener/2026-08-25  # specific day
```

**Config** — the optional `"screener"` section of `config/tickers.json`
(every key has a default; the values below ARE the defaults):

```json
"screener": {
  "enabled": true,
  "min_market_cap": 1e9,
  "min_price": 0,
  "min_return_2d": 0.10,
  "min_return_5d": 0.30,
  "min_rvol": 0,
  "min_avg_dollar_vol": 0,
  "require_above_ma20": false,
  "require_above_ma50": false,
  "est_min_return_20d": 0.20,
  "est_min_return_60d": 0.30,
  "doubler_windows_days": [90, 270],
  "doubler_min_return": 1.00
}
```

(`est_min_return_20d/60d` gate the v3 `established_momentum` bucket, see
below. The pre-v3 `score_weights` key is ignored — the score now has fixed
absolute scaling.)

**Default = loose screen: return thresholds + market cap.** The only hard
gates are 2-day return >= `min_return_2d`, 5-day return >= `min_return_5d`
and market cap >= `min_market_cap`. Everything else — `min_price`,
`min_rvol`, `min_avg_dollar_vol`, `require_above_ma20/50` — is an
**optional tightening knob shipped OFF** (`0` / `false` = gate off): RVOL,
price, average dollar volume and the MA distances are still computed, shown
on the dashboard and feed the momentum score, they just don't filter until
you re-enable them in config (e.g. `"min_price": 10, "min_rvol": 1.5,
"min_avg_dollar_vol": 20e6, "require_above_ma20": true,
"require_above_ma50": true` — the old strict defaults). The dashboard's
criteria line lists only the **active** gates and labels the switched-off
ones "info only". Market cap is looked up **only** for the few
tickers that already passed every price-based filter; a ticker whose cap
Yahoo cannot provide is **kept and flagged** `cap_unknown: true`, never
silently dropped. Every finalist row gets the absolute 0–100 v3 score
described under "Research funnel" below (same scale every day — it is no
longer min-max normalized across the day's survivors). `new_52w_high` comes
from the main ~400-day window when it holds ≥252 bars, else from a second,
finalists-only `period="1y"` fetch (`null` when that fetch fails). Set
`"enabled": false` to skip the screener entirely.

**Doublers (second list in every snapshot)** — alongside the momentum
candidates, each snapshot carries a `doublers` list: tickers up
`doubler_min_return` (default **+100%**) over *any* of the
`doubler_windows_days` calendar windows (default 90 and 270 days). Window
returns are close-to-close over the derived TRADING-day count
`round(window × 252/365)` — 90d → 62 bars, 270d → 186 bars — and are also
attached to every momentum candidate as `ret_90d` / `ret_270d` (`null` when
the ticker has too little history). A doubler's only **hard** gate is the
window return itself: the price and average-dollar-volume knobs also apply
to doublers *when enabled*, but they ship OFF (`0` = gate off) like the
momentum knobs above (a stock that doubled in a quarter usually fails the
short-term 2d/5d gates anyway — that is the point of the separate list);
the market-cap check is the same as for momentum finalists (known
small caps dropped, unknown caps kept + `cap_unknown`). Each row carries the
full v3 row contract (below) plus `window_hit` (`"90d"|"270d"|"both"`) and
the 90d/270d `pace` test, ranked by score. `new_52w_high` comes from the
main fetched window (needs ≥252 bars; `null` otherwise — no extra fetch for
doublers). **Fetch-size note:** supporting
the 270-day window pushed the daily universe fetch from ~110 to ~400
calendar days of bars per ticker (~4× the data, same one call per
100-ticker batch) — expect the screener step to take proportionally longer.
The dashboard shows the list as a second "Doublers (≥100% in 90d/270d)"
table under the momentum table, with its own empty state; the same
discovery-not-advice caveat covers both tables.

**Historical replay / backfill (CLI, scheduled path unchanged)** — the
screener is also runnable standalone to (re)create dated snapshots:

```bash
# one historical day: full screen using ONLY data <= that date
docker compose run --rm correlation-job python -m app.momentum_screener --asof 2026-08-10

# seed history: replay the last 30 trading days from ONE fetch
docker compose run --rm correlation-job python -m app.momentum_screener --backfill 30

# rewrite dates that already have files (default: skipped)
docker compose run --rm correlation-job python -m app.momentum_screener --backfill 30 --force
```

**Historical period study ("what would it have shown in H2 2025?")** — three
steps, all offline except the first fetch:

```bash
# 1. replay every trading day of the window from ONE fetch (≈1–2 min of Yahoo
#    pulls for 615 tickers × ~2 years; skips dates that already have files)
docker compose run --rm correlation-job python -m app.momentum_screener --backfill-range 2025-07-01:2025-12-31
# 2. aggregate those snapshots into a period digest
#    -> prints markdown, writes screener/digest-2025-07-01-2025-12-31.{md,json}
docker compose run --rm correlation-job python -m app.momentum_screener --summary 2025-07-01:2025-12-31
# 3. trade-level statistics for signals ENTERED in the window (costs, holding
#    periods, SPY excess, profit factor, drawdown); signals still use full look-back
docker compose run --rm correlation-job python -m app.backtest --start 2025-07-01 --end 2025-12-31 --variants --exits all
```

The digest reports per-bucket activity, hit-day share, which tickers held
queue tier A/B/C/D and for how many days, setups and regimes seen, the most
persistent names, long-term-winner themes, and each fresh-momentum signal's
return from its signal day to the last snapshot of the window. Every replayed
day is also clickable in the dashboard's hit-day history. Biases to keep in
mind: current universe (survivorship), current market caps, earnings/split
checks only from caches, forward returns without costs or exits.

Replays write `screener/<date>.json` **only** — `screener-latest.json` is
never touched, so the dashboard keeps showing the real latest live run.
`--backfill N` fetches once (window extended back to cover N extra trading
days), replays each of the last N trading days by slicing that one dataset,
and skips dates whose files already exist unless `--force`; market caps are
looked up once per ticker for the whole backfill. Every replayed snapshot is
marked `"backfilled": true` and carries an honest `note`: **market-cap
filtering uses CURRENT caps** — free data has no historical caps, the same
limitation the backtest states. Price data is strictly sliced to ≤ the
snapshot date (no look-ahead); the finalists-only 1-year 52w-high fetch is
skipped in replay mode (it would anchor to "now"), so `new_52w_high` is
`null` when the fetched window can't answer it. Backfilling is the intended
way to seed history for the **report card** below. `--config`,
`--output-dir` and `--universe` follow the daily-job conventions; the CLI
runs even when `screener.enabled` is false (invoking it is explicit enough).

**Hit-days index (`screener-hits.json` + the dashboard's "Hit days"
block)** — every snapshot write (daily, `--asof`, `--backfill`) upserts a
per-date row into `/data/output/screener-hits.json`:
`{date, n_candidates, n_doublers, n_established, top: {ticker, score}|null,
top_doubler: {ticker, ret}|null, top_tickers: {fresh_momentum: [...],
established_momentum: [...], long_term_winners: [...]} (≤10 each, score
order), backfilled}`. Entries are **deduped by date** (a re-run rewrites its
date's row), sorted newest-first and capped at ~400 entries; a missing or
unreadable index is rebuilt by scanning `screener/*.json`, so pre-index
history is never lost. Served at `GET /api/v1/screener/hits` as
`{hits, persistence, activity}` (guarded: missing index → `{"hits": []}`);
`activity` is described under "Research funnel" below.
The dashboard's screener card shows a compact "Hit days" table above the
momentum/doublers tables: the 60 most recent dates where anything hit (≈ one quarter)
(date, momentum hit count, doubler count, top ticker). Each row is
**clickable** — it loads that date's snapshot via `/api/v1/screener/{date}`
into the tables below, with a "viewing YYYY-MM-DD — back to latest"
control. Before any history exists the block reads "No hit days recorded
yet — backfill to seed history."

**Signal report card (`report_card` in the latest snapshot)** — at the end
of each daily screen the job grades its own past picks: for the snapshots
dated 5, 10 and 20 **trading** days ago (nearest existing file within ±2
days), each recorded pick's realized return = latest close ÷ recorded price
− 1. Per lookback and separately for `momentum` (candidates), `doublers`
and — from v3 snapshots — `established_momentum`, the snapshot gets `{n,
snapshot_date, win_rate, mean, median, best:{ticker,ret}, worst:{ticker,ret},
avg_winner, avg_loser, profit_factor, max_drawdown, benchmark_ret, excess}`:
`profit_factor` = Σwins / |Σlosses| (`null` without losses), `max_drawdown`
= the worst per-pick path drawdown (min close after the snapshot date ÷
recorded price − 1, ≤ 0), `benchmark_ret` = SPY close-to-close over the same
span (SPY rides along in every universe fetch), `excess` = mean −
benchmark_ret. Lookbacks with no matching file (or no gradable picks)
are simply omitted, and with nothing to grade the key is absent entirely.
A report-card failure only logs — the screen itself is never lost. The
dashboard renders it as a compact "Report card — how past picks did" block
under the two tables (hidden while absent — backfill some history to make it
appear). Mind the bias: backfilled history was selected with current market
caps, and the report card grades close-to-close without costs.

**Research funnel (v3): Discovery → Validation → Decision queue** — the
screener no longer just reports "what moved": every snapshot turns the
survivors into a research-prioritisation queue. Everything is computed
from the data already fetched (universe closes/volumes, ~400 calendar
days) plus two tiny finalists-only lookups (earnings dates, splits);
nothing unavailable is ever invented — it is `null` / `"unknown"`. All
logic is pure functions in `app/momentum_screener.py`; every threshold
below is also written into each snapshot's `analytics` block so the UI can
show it. Snapshots written before v3 lack the keys (the dashboard hides the
corresponding blocks).

*Benchmarks.* `SPY` and `QQQ` (`BENCHMARK_TICKERS`) are appended to every
universe fetch (deduped), never scanned/counted/listed, and reported as
`doc.benchmarks: {SPY: {ret_5d, ret_20d, ret_60d, ret_90d, ret_270d}, QQQ:
{...}}` (`null` entries when missing).

*Buckets* (`doc.buckets`, `doc.counts`; a ticker may sit in several, each
bucket sorted by score desc):

| bucket | gate | legacy alias |
|---|---|---|
| `fresh_momentum` | 2d ≥ `min_return_2d`, 5d ≥ `min_return_5d` (+ optional knobs) | `candidates` |
| `established_momentum` | 20d ≥ `est_min_return_20d` (0.20), 60d ≥ `est_min_return_60d` (0.30), price > MA20 > MA50 (+ the optional price/$vol knobs) | — |
| `long_term_winners` | ≥ `doubler_min_return` over any doubler window (+ optional knobs) | `doublers` |

Market cap is looked up **once per finalist across all buckets** (known
small caps dropped, unknown kept + `cap_unknown`).

*Per-row contract* (every row in every bucket): `ret_2d/5d/20d/60d`
(close/close over TRADING bars) and `ret_90d/270d` (calendar windows →
bars); `rs: {5d, 20d, 90d}` = excess return vs SPY, `rs_qqq_20d`,
`sector_rs_20d` = 20d return minus the mean of the OTHER universe tickers
sharing the row's theme (`null` below 3 peers or theme Unknown); `trend:
{state, above_ma20, above_ma50, ma20_gt_ma50, dist_ma20, dist_ma50}` with
`strong_uptrend` (price > MA20 > MA50), `uptrend` (above both, MA20 ≤
MA50), `mixed` (above exactly one average), `downtrend` (at/below both);
`high_52w`, `pct_from_52w_high` (≤ 0, `null` under 252 bars),
`days_since_52w_high`, `new_52w_high`; `rvol` + `rvol_class` (weak < 0.7 ≤
normal < 1.2 ≤ confirmed < 2.0 ≤ high < 3.0 ≤ exceptional), `rvol_trend` =
mean volume last 5 bars ÷ prior 20 bars (`rvol_trend_label` rising > 1.2 /
falling < 0.8); `avg_dollar_vol`, `median_dollar_vol_20d`, `liquidity_tier`
(A > $500M, B 100–500M, C 20–100M, D < 20M — on the MEDIAN);
`acceleration: {label, pace_5d, pace_20d, pace_60d}` with pace_N =
(1+ret_N)^(1/N) − 1: `pulling_back` (5d < 0 < 20d), `accelerating`
(pace_5d > pace_20d > pace_60d ≥ 0), `decelerating` (pace_5d < pace_20d,
20d > 0), else `steady`; the 90d/270d `pace` test stays on long-term
winners only.

*Setups* (`row.setup`, first match in this order wins): `EXHAUSTION`
((5d ≥ 25% or dist_ma20 ≥ 25%) and RVOL ≥ 2.5) → `BREAKOUT` (within 3% of
the 52w high, 5d ≥ 5%, RVOL ≥ 1.5) → `ACCELERATION` (accelerating, 20d > 0,
volume trend rising) → `PULLBACK` (60d > 0, 5d < 0, above MA50) → `TREND`
(strong_uptrend/uptrend, 20d > 0, 60d > 0) → `REVERSAL_WATCH` (60d < 0,
5d > 0, RVOL ≥ 1.2) → `NONE`.

*Risk flags / confirmations* (`row.risk_flags`, `row.confirmations`):
`extended_ma20` (> 25% above MA20), `rvol_falling` (< 0.8), `big_5d_move`
(> 40%), `low_liquidity` (tier D), `crowded_theme` (theme share within the
bucket ≥ 60%, buckets of ≥ 3 rows only), `far_from_high` (< −20%),
`weak_rs` (rs 20d < 0), `data_quality` (warning below),
`momentum_divergence` (5d < 0 while RVOL ≥ 1.5); confirmations
`new_52w_high`, `rvol_confirmed` (≥ 1.5), `ma20_gt_ma50`, `rs_positive`,
`rs_improving` (rs 5d > 0 and rs 20d > 0), `earnings_catalyst`.

*Score* (`row.score: {total 0–100, components: {name: {pts, max}}}`) —
absolute, so rows compare across days:

| component | max | scaling |
|---|---|---|
| short_momentum | 25 | clip(ret_5d / 0.30) |
| medium_momentum | 20 | clip(ret_20d / 0.30)·12 + clip(ret_60d / 0.50)·8 |
| trend | 15 | strong 15 / uptrend 11 / mixed 5 / downtrend 0 |
| volume | 10 | clip((rvol − 0.5) / 1.5) |
| high_proximity | 10 | clip(1 + pct_from_52w_high / 0.25) — 0 at −25%, `null` → 5 |
| acceleration | 10 | accelerating 10 / steady 6 / decelerating 3 / pulling_back 0 (unknown 5) |
| relative_strength | 10 | clip((rs_20d + 0.05) / 0.25) — `null` → 5 |

*Queue tier* (`row.queue: {tier, reason}`, evaluated in this order): **D**
if downtrend, liquidity D, setup EXHAUSTION or a `data_quality` flag; **A**
if score ≥ 75, rs 20d > 0, trend strong_uptrend/uptrend and no risk flag
other than `crowded_theme`; **C** if setup PULLBACK or (270d > +100% and
20d ≤ 0); **B** if score ≥ 55; else **C**. `doc.research_queue: {A: [{ticker,
bucket, score, setup, reason}], B, C, D}` lists each ticker once (its
best-scoring bucket), sorted by score. A tier is a research priority, not a
trade.

*Freshness* (`row.freshness: {first_seen, days_in_list, stage,
history_days}`) — consecutive prior `screener/<date>.json` snapshots (dates
< the run date) in which the ticker sat in the same bucket: 1 fresh, 2–5
developing, > 5 mature; `stale` appears in `activity.dropped_out` for
tickers that left a bucket since the previous snapshot. Backfills extend the
index day by day, so day N sees day N−1.

*Catalyst* (`row.catalyst: {kind "earnings"|"unknown", earnings_date,
days_since_earnings, days_to_earnings, dates_known}`) — `earnings` when the
nearest known earnings date falls within ±10 days of the snapshot date.
Source: yfinance `Ticker.get_earnings_dates(limit=12)` for **finalists
only**, cached in `/data/output/catalyst-cache.json` for 7 days; `--asof` /
`--backfill` never fetch — they use the cache as is (relative to the as-of
date) and otherwise report `unknown`.

*Fundamentals* (`row.fundamentals`) — earnings context for every finalist:
`{available, currency, eps_ttm, eps_forward, profitable, eps_growth_yoy
{value, label}, revenue_growth_yoy, quarter, quarter_compared,
net_income_annual, net_income_change_annual {value, label}, revenue_annual,
revenue_growth_annual, fiscal_year, net_margin, pe_trailing, pe_forward,
last_report {date, eps_estimate, eps_reported, surprise}, earnings_backed}`.
Growth figures are fractions. Year on year compares the latest quarter with
the quarter 330–400 days earlier. A change is a percentage only when both
periods were profitable; otherwise `value` is null and `label` says
`turned_profitable`, `turned_loss`, `loss_narrowing` or `loss_widening`.
`earnings_backed` is true when quarterly revenue grew and EPS grew or turned
profitable; it adds the `earnings_backed` confirmation. Fundamentals are
**information only**: they never gate a bucket and are not part of the score
or the queue tier. Source: yfinance `info`, `quarterly_income_stmt`,
`income_stmt` and the last reported row of `get_earnings_dates`, for
**finalists only**, cached in `/data/output/fundamentals-cache.json` for 7
days and refreshed early when a company reported in the last 14 days and the
cache predates that report.

Past snapshots get **point-in-time** fundamentals (`point_in_time: true`,
`as_of`): only figures published before the snapshot date are used.
`--backfill-range` / `--asof` attach them for the days they write; for
snapshots already on disk run

```bash
docker compose run --rm correlation-job python -m app.momentum_screener --attach-fundamentals 2026-08-07:
```

(add `--force` to recompute rows that already have figures). Nothing else in
a snapshot changes. What is and is not available for a past date:

- EPS of the latest quarter, EPS TTM, EPS year-on-year, last surprise: from
  the dated earnings-report history, typically back to 2017. "Reported EPS"
  is the headline figure of the release, often the adjusted (non-GAAP) one.
- Annual net income / revenue change: once the fiscal year was published.
- Quarterly revenue year-on-year, and therefore `earnings_backed`: only when
  Yahoo still serves BOTH quarters with a revenue figure. It serves 5-7
  quarters and the oldest are often empty, so expect this for snapshot dates
  in the last three to four months only.
- Forward EPS and forward P/E: never (nobody stored the old estimates).

About 2 seconds per ticker on the first run (cached for 7 days in
`fundamentals-cache.json`, saved every 50 tickers so an interrupted run
resumes); attached snapshots are roughly twice as large. Coverage is
patchy for small and foreign listings; missing data shows as a dash. The
first run after deployment fetches every finalist (about four Yahoo calls
each) and is noticeably slower; later runs read the cache.

*Data quality* (`row.data_quality`) — only for |ret_90d| or |ret_270d| >
200% (`{"checked": false}` otherwise): `{checked, status "ok"|"warning",
max_daily_move, jump_days [dates with |move| > 50%], splits [{date, ratio}
inside the window], notes}`. Splits come from yfinance `Ticker.splits`
(finalists only, live only, cached 30 days in `/data/output/splits-cache.json`).
A warning means **verify** — `auto_adjust` should already have handled
splits — and adds the `data_quality` flag (→ tier D).

*Regime* (`doc.regime`) over every computed universe ticker: `spy_20d`,
`qqq_20d`, `pct_above_ma20`, `pct_above_ma50`, `pct_positive_20d`,
`new_20d_highs`, `n_computed`, `label` = `risk_on` (≥ 60% above MA50 and
SPY 20d > 0), `risk_off` (≤ 40% and SPY 20d < 0), else `neutral`.

*Theme breadth* (`doc.theme_breadth`, over the long-term winners):
`{theme, n, share, cap_share, avg_270d, median_270d, pct_above_ma20,
pct_above_ma50, pct_positive_20d, pct_positive_5d, pct_new_52w_high,
breadth}` with `broadening` (≥ 60% positive 20d and ≥ 60% above MA20),
`narrowing` (≤ 40% positive 20d), else `mixed`. `doc.concentration` (the
pre-v3 crowding check: `crowded` when one theme holds ≥ 60% of the winners)
is unchanged; themes come from `config/sectors.json` (wins) or the
finalists-only yfinance sector lookup cached in `sectors-cache.json`,
mapped through `THEME_RULES`.

*Activity* (`GET /api/v1/screener/hits` → `activity`) from the hits index:
`{today_candidates, avg_5d, avg_20d, last_hit_date,
streak_days_without_hit, n_days, persistent: [{ticker, consecutive_days,
bucket}], dropped_out: [{ticker, bucket, last_seen, stage: "stale"}]}` — a
"hit" here is ≥ 1 fresh-momentum candidate; persistence is per bucket over
the per-row `top_tickers` (≤ 10 per bucket), so rows written before v3
degrade to their single `top` / `top_doubler`. The older `persistence`
block (distinct leaders over the last 6 hit-days) is still returned.

*Caveats.* Market caps are current (replays too); earnings dates and splits
are Yahoo's and can be missing or wrong — a `catalyst.kind` of `unknown`
means "no data", not "no event"; the score and tiers are heuristics for
ordering research, not signals; theme-relative strength only exists where
the sector table knows ≥ 3 peers (the table grows as finalists are looked
up, or seed it in `config/sectors.json`).

**Universe maintenance** — the market-cap floor (`min_market_cap`) is
**$1B**. The shipped `config/universe.json` is still the old hand-made list
of ~600 companies that were worth ≥ $20B, so until it is regenerated the
$1B floor has almost nothing new to admit. Rebuild it from the exchange
symbol directories with live market caps:

```bash
# first run ≈ 1 h (one Yahoo lookup per symbol, 0.6 s pause); resumable, cached 30 days
docker compose run --rm correlation-job python -m app.build_universe --min-cap 1e9
# in instalments: --limit 1500 per run, repeat until pending_lookups is 0
# preview without writing: --dry-run
# inspect the result from the host:
docker compose run --rm correlation-job python -c "import json;d=json.load(open('/data/output/universe.json'));print(d['name'],len(d['tickers']))"
```

The job container is hardened (`read_only: true`, `config/` mounted `:ro`),
so the builder writes to the **data volume**: `/data/output/universe.json`
plus `/data/output/universe-caps-cache.json`. The screener and the backtest
resolve the universe in this order: `--universe` → `$SCREENER_UNIVERSE` →
`<output>/universe.json` (generated) → `config/universe.json` (shipped), so
the generated list takes over automatically on the next run and the shipped
file stays untouched in git. `app.build_universe` downloads the
NASDAQ-listed and "other listed" directories from nasdaqtrader.com, keeps
operating companies (drops ETFs, funds/trusts, warrants, units, rights,
preferreds, notes, SPACs, test issues, Nasdaq-delinquent flags and — unless
`--keep-adrs` — ADRs), maps symbols to Yahoo notation (`BRK B` → `BRK-B`),
looks up each cap once, and writes the universe (a previous file at that
path is kept as `universe.json.bak`). Expect roughly 2,500–3,000 tickers at $1B,
i.e. ~25–30 download batches per daily screen instead of 7 (a few extra
minutes). Re-run monthly: caps drift, and the screener's live cap check
only re-verifies finalists. Unknown/delisted symbols are simply counted in
`skipped`.

**Run-time note:** this is by far the heaviest fetch of the daily run —
~500 tickers × ~400 calendar days of daily bars (chunked into batches of
100, each retried; grown from ~110 days for the doubler windows + 52w
highs) vs the handful the correlation job needs. Expect it to add minutes,
not seconds. It runs strictly **after** the correlation outputs are written and
is guarded: a screener failure only logs, it never fails the correlation run.

**Not investment advice:** an empty `candidates` list is a *normal* daily
outcome — the screen is loose by default (return thresholds + market cap
only), but +10% in 2 days AND +30% in 5 days is still a rare event. This
is a **discovery screen, not a buy signal**: a +30% week
can be accumulation, a short squeeze, or pure hype. Always do second-stage
analysis (news, filings, float/short interest, liquidity) before acting.
The dashboard shows the latest run as a "Momentum Screener" card below the
P&L chart (ranked table with score bars and MA / new-high badges; hidden
until the first screener run exists).

### Momentum-screen backtest (batch CLI, NOT part of the daily job)

`app/backtest.py` backtests the screener's core signal (2d/5d return
thresholds from the `screener` config) over the ~500-ticker universe,
mechanically and with no look-ahead: signal at close of day *t* (ret2d ≥ th2
AND ret5d ≥ th5), **entry at the next day's OPEN**, exit at the close H
trading days after the entry day, minus a flat round-trip cost in bps. Run it
manually when you want to (re-)evaluate the screen — it never runs as part of
the daily job:

```bash
# full run with grid + variants + dynamic exits (defaults: 8 years, H=1,3,5,10,20, costs 5/10/25/50 bps)
docker compose run --rm correlation-job python -m app.backtest --grid --variants --exits all

# custom horizons/costs, forced refetch
docker compose run --rm correlation-job python -m app.backtest \
  --years 8 --holding 1,3,5,10,20 --costs 5,10,25,50 --refresh-data
```

Flags: `--years N` (history depth, default 8), `--holding a,b,c` (holding
periods in trading days), `--costs a,b,c` (round-trip costs in bps; a gross
0-bps row is always included), `--grid` (th2 × th5 threshold grid of signal
counts + forward-10d returns, **plus the Deflated-Sharpe selection-bias
check**, see below), `--variants` (baseline vs +RVOL≥2 vs
+52-week-high at H=10, **plus a per-variant train/val/OOS table** — same
60/20/20 split and sign-flip warnings as the headline split, net of the
default cost level), `--exits fixed|ma10|trail2atr|all` (dynamic exit styles,
see below; default `fixed` = none), `--folds rolling|expanding|fixed`
(walk-forward scheme, default `rolling`; `fixed` = only the legacy 60/20/20
split), `--train-days 756 --test-days 252 --step-days 252` (fold geometry in
trading bars), `--impact-notional 100000` (USD clip for the market-impact
slippage model), `--no-slippage-models` (flat bps rows only),
`--refresh-data` (ignore the cache), `--config/--output-dir/--universe`
(same conventions as the daily job).

**Validation layer (`app/validation.py`, ported from the Apache-2.0
quantjourney-bt — see `NOTICE`; the upstream source sits read-only under
`quantjourney/` and is excluded from the image).** Everything below is pure
numpy; nothing in `app/` imports from `quantjourney/`. One rule governs all
of it: **every "Sharpe" in these sections is PER TRADE** — mean/std of one
trade's H-day return with T = number of trades — never daily, never
annualized. The report's limitations block leads with that caveat for a
reason: the probabilities only hold in those units, and overlapping trades
are not independent, so the real T is smaller than the trade count.

- *Slippage models* (always on unless `--no-slippage-models`): two extra
  rows appear next to the bps levels in every per-holding table and in the
  "Cost sensitivity" matrix. `vol_slip` slips both legs by
  0.1 × (high−low)/close of the **previous completed bar** (the signal bar
  for the entry at the next open, the exit bar itself for the exit at its
  close — an opening fill never reads its own bar's range). `impact_100k`
  is Almgren-style impact η·σ·√(Q/ADV) with η = 0.1, σ = std of the 20
  daily returns ending at the signal bar, ADV = mean volume of those 20
  bars, and Q = `--impact-notional` ÷ entry open; the same σ/ADV is reused
  on the exit leg so nothing after entry leaks in. Rows are NaN (and the
  trade dropped from that row) when High/Low or 20 bars of volume history
  are missing. If the mean survives 0 bps but dies in these rows, the edge
  is thinner than the spread it has to cross.
- *Selection-bias check (Deflated Sharpe, needs `--grid`)*: the grid tries
  42 threshold cells, so the best-looking cell is the maximum of 42 noisy
  draws. The report records the best cell's per-trade Sharpe, `n_trials`
  (= 42), `effective_n_trials` (1 + the number of other populated cells
  whose trade set differs from the best by more than 10% — Jaccard < 0.9 —
  a heuristic that discounts near-duplicate nested cells; cells with fewer
  than 10 trades do not enter the trial-std estimate because a 2-trade
  Sharpe is noise), `E[max SR]` under the null for that many trials, the
  **DSR** = P[best cell's true SR > E[max SR]] (≥ 0.95 robust, 0.80–0.95
  marginal, < 0.80 likely false positive — i.e. the best cell is what luck
  alone would produce across that many cells), and the plain **PSR** of the
  thresholds actually in the config (P[true SR > 0]). A best cell with a
  non-positive Sharpe is reported as "losing", never "robust".
- *Purged walk-forward (`--folds`, default rolling)*: the trading calendar
  is cut into folds of `--train-days` IS bars followed by `--test-days` OOS
  bars, sliding `--step-days` bars (defaults 756/252/252 ≈ 3y/1y/1y, so 8
  years give ~5 folds; `expanding` grows IS from the first bar instead).
  Before each OOS window the **last max(holding) IS bars are purged**
  (H=20 → 20 bars) so no in-sample trade is still open when OOS starts —
  the leak that makes naive splits look good. Trades are assigned by entry
  date. The fold table shows IS/OOS n, mean and per-trade Sharpe plus the
  OOS excess mean vs SPY, all net of the default cost level. Beneath it:
  mean IS vs mean OOS Sharpe, the **composite OOS Sharpe** over the pooled
  OOS trades (the number to trust), the **overfit ratio** (mean IS SR / mean
  OOS SR; > 1.5 caution, > 2.5 likely overfit; `inf` when OOS ≤ 0),
  **efficiency** (mean OOS mean-return / mean IS mean-return; 1 = perfect
  transfer, < 0.4 red flag) and **Sharpe decay** (slope of OOS Sharpe per
  fold; negative = the edge is fading). With `--grid` the same folds also
  yield a rank-logit **PBO**: per fold, the grid cell that is best in-sample
  is looked up out-of-sample and ranked among all cells; PBO is the share of
  folds where it lands in the bottom half (> 0.5 means picking the IS winner
  is worse than a coin flip — this is the rolling form, not the full
  combinatorial CSCV). Each metric gets an **OK / CAUTION / WARNING** line;
  overfit ratio and Sharpe decay are forced to WARNING whenever the composite
  OOS Sharpe is ≤ 0 — a losing strategy must never read as "robust" or
  "stable" — and fewer than 6 folds tags the decay verdict as indicative
  only. The legacy 60/20/20 train/val/OOS table stays in the report in every
  mode; with `--folds fixed` it is the only OOS view.
- *Review checklist*: the strategy-reviewer checklist (look-ahead, warm-up,
  missing bars, benchmark, exposure, costs, slippage, trials recorded,
  purge, OOS sample ≥ 30 trades, mode fit) is applied mechanically to the
  report and the **unmet** items are listed at the end (and logged as
  warnings). An empty list means the report *shows* what it should — it
  does not certify the edge.

**Excess vs SPY (alpha) columns:** every trade also gets an excess return =
trade return − SPY close-to-close return over the **same entry/exit dates**
(SPY aligned by date, forward-filled over benchmark gaps). `exc mean` /
`exc med` columns appear in the per-holding tables, the variants table, the
per-variant segment table and the dynamic-exits table; the continuation
curve gains a second pair of lines (mean/median cumulative excess). An
"edge" whose excess is ~0 is just beta.

**Dynamic exits (`--exits`):** evaluated for the baseline and 52w_high
variants, side by side with fixed H=10/H=20, plus the average holding days
per style. `ma10` exits at the close of the first day the close falls below
the 10-day SMA (computed on closes up to and including that day; the
entry-day close counts as day 0). `trail2atr` uses a trailing stop at
highest-close-since-entry − 2×ATR14 (ATR from daily H/L/C, causal — no
look-ahead) and exits at the close of the first day the close is below the
stop. Both are capped at 20 trading days. **All dynamic exits are checked
and filled at daily closes only** — real stops would fill intraday, usually
worse, so treat these rows as a conservative approximation.

**Runtime + cache:** the FIRST run is heavy — ~500 tickers × 8 years of daily
OHLCV, fetched in batches of 100 with the usual retries; expect several
minutes and treat Yahoo rate-limits as normal (failed batches are skipped and
recorded, not fatal). The bars are cached under
`/data/output/backtest/history/` (one `batch-NNN.csv.gz` per batch + SPY +
`manifest.json` with the fetch date); later runs reuse the cache and finish in
seconds. The cache is invalidated automatically when `--years` changes, the
universe gains tickers, or the stored field set changes — caches written
before the dynamic-exits feature lack High/Low bars (needed for ATR) and are
refetched automatically on the first run after the update. Pass
`--refresh-data` to force a refetch (do this occasionally — the cache does
not extend itself to "today").

**Outputs:** `/data/output/backtest/report-YYYYMMDD-HHMM.json` (full numbers)
and `report-YYYYMMDD-HHMM.md` (human-readable, also printed to stdout):
limitations block first, then per-holding return tables across cost levels
(incl. the excess-vs-SPY columns), the H=5 non-overlapping equity-curve max
drawdown, the day+1..+20 momentum continuation curve (raw + excess lines),
the SPY benchmark, optional grid/variants tables (variants incl. the
variant × train/val/OOS segment table), the dynamic-exits table when
`--exits` is used, and a train/validation/out-of-sample (60/20/20 by date)
comparison with an explicit **WARNING** when the out-of-sample mean flips
sign vs train — the same warning is issued per variant in the segment table.
The validation layer adds a "Cost sensitivity" matrix (bps rows + the two
slippage rows), "Selection-bias check (Deflated Sharpe)" (with `--grid`),
"Purged walk-forward" (fold table, aggregate line, PBO, OK/CAUTION/WARNING
verdicts) and a closing "Review checklist" of unmet items; in the JSON these
are `per_holding.<H>.vol_slip` / `.impact_100k`, `selection_bias`,
`walk_forward` (null with `--folds fixed`) and `review_unmet`.

**How to interpret:**

- *Continuation vs reversal:* the continuation curve is the centerpiece — if
  the mean/median cumulative return keeps rising after entry, momentum
  continues (longer holds are justified); if it humps and fades, buying
  strength gets faded and only short holds can work.
- *Median vs mean:* momentum trade distributions are right-skewed. A positive
  mean with a ~zero/negative median means most trades lose and a few huge
  winners pay for everything — the p10/p90 columns show how wide that really
  is. Judge the strategy on the median and the percentiles, not the mean.
- *Benchmark:* compare per-holding means to the same-window SPY means — an
  "edge" smaller than index drift is just beta.
- *Trust the OOS split:* thresholds that only work in-sample (grid cells with
  few signals, sign-flip warnings) are noise, not edge.

**Stated biases (the report leads with these):** survivorship (the universe is
*today's* large caps — delisted losers are absent, results biased UP), no
historical market cap (cap filter ≈ universe membership), adjusted closes
(dividends/splits folded into returns), stylized costs (flat bps plus two
textbook slippage models — no order book, no borrow). It is a **signal
study**: overlapping signals all count, no capital constraint. Additionally:
**variant/exit selection is itself a mild overfitting risk** — comparing
several variants and exit styles and keeping the best-looking one at the
n≈100 scale needs out-of-sample confirmation before acting on it. Numbers are
for hypothesis evaluation, not expected live returns.

### Paper trading — CFD simulation (DRAFT, runs after the screener)

`app/paper_engine.py` turns the screener's research queue into **simulated**
long CFD positions under the fixed rules in `config/paper_rules.json`. No
broker is connected; nothing leaves the machine except Yahoo price downloads
and, if configured, one Telegram message per run. The purpose is evidence:
do these rules make money after CFD costs, on paper and over past snapshots?

**Rules** (`config/paper_rules.json`, bind-mounted, edit on the host, no
rebuild; missing or invalid keys fall back to the defaults):

| Section | What it controls |
|---|---|
| `entry` | buckets and queue tiers traded (default tier A), ignored risk flags, liquidity tiers, minimum price, skip when earnings are within N days, optional `require_earnings_backed`, entries per day |
| `sizing` | `risk_per_trade` (1% of equity) / `stop_pct` (8%) give the share count, then caps: position 15% and theme 30% of equity, 10 positions, gross leverage 1.5 |
| `exit` | stop touched, queue tier in `exit_tiers` (C, D), or `max_holding_bars` (20) |
| `cfd` | margin 20%, close-out when equity < 50% of margin, financing 7.5%/year on the notional per calendar night, slippage 10 bps a side, commission |
| `risk_gate` | Monte-Carlo VaR of the whole book including the new position (measured 60-bar volatility and correlation) must stay under 8% of equity |
| `safety` | no new entries once equity is 20% below the start |

**Daily bar order**: financing for the nights since the last bar, fills at the
open, stops on the low (at the open if it gapped through), mark at the close,
margin close-out, time exits queued. A snapshot's orders can only fill on a
later open: a live snapshot generated before 13:00 UTC trades its own date's
open, anything else (including every backfilled snapshot) the next day.
Today's partial bar is never used.

**Live account**: starts from the newest snapshot the first time the daily
job runs with `"enabled": true` (it does not replay history). State lives in
`/data/output/paper/state.json`.

```bash
docker compose run --rm correlation-job python -m app.paper_engine --run     # run the daily step now
docker compose run --rm correlation-job python -m app.paper_engine --reset   # delete the live paper account
```

**Backtest by replay**: the same code walks stored snapshots with a fresh
account and prints a scorecard with a verdict (`too_early` under 30 trades,
`no_edge`, `unconvincing`, `promising`). Snapshots must exist first.

```bash
docker compose run --rm correlation-job python -m app.momentum_screener --backfill-range 2026-06-01:2026-11-30
docker compose run --rm correlation-job python -m app.paper_engine --replay 2026-06-01:2026-11-30
```

The result is `/data/output/paper/replay-latest.json`, shown under "Last
replay" on the dashboard. Change a rule, replay again, compare. Remember that
every extra variant tried makes a good-looking result less trustworthy.

**Dashboard and API**: the "Paper trading — CFD simulation" card shows
equity, open positions, planned orders, the scorecard, closed trades, the
decision log and the rules in force. `GET /api/v1/paper?run=live|replay`.

**Telegram alert** (optional): create a bot with @BotFather, then put both
values in `risk-sim/.env` on the server (never in git) and recreate the job
container. Without them no message is sent.

```bash
RISKSIM_TELEGRAM_BOT_TOKEN=123456:ABC...
RISKSIM_TELEGRAM_CHAT_ID=123456789
```

**Limits of this draft — read before trusting a number**

- Daily bars: the order of open, high and low inside a day is unknown. A stop
  is assumed to fill at the stop price unless the bar opened below it.
- Yahoo adjusted prices. A split while a position is open is not handled.
- Replays inherit the backfill caveats: market-cap filtering uses current
  caps, the universe is today's list (survivorship bias), and earnings dates
  and fundamentals are absent unless cached, so the earnings rules do not act.
- Financing, slippage and margin figures are placeholders. Replace them with
  your broker's real terms.
- Long only, one currency, no dividend adjustments on CFD positions.
- A replay is one period with one rule set. Treat a good result as a reason
  to test another period and keep paper trading, not as a reason to trade.

### Manual one-off run

```bash
docker compose run --rm correlation-job python -m app.daily_correlation
```

### Where outputs land

The job writes to the shared named volume `correlation-output`, mounted at
`/data/output` (read-only in the API container):

- `/data/output/correlations/YYYY-MM-DD.json` — one file per day, kept as history
- `/data/output/latest.json` — same content, stable name

Each file holds the correlation matrix, per-ticker annualized volatility /
drift / last price, skip metadata, the `margin_account` section (see above,
when positions are configured), and a `simulate_payload` section that is
a ready-to-POST `/api/v1/simulate` body (drift pinned to 0, edit
`position_units` / `margin_pct` before posting), e.g.:

```bash
curl -s http://localhost:8080/api/v1/correlations/latest \
  | python3 -c "import json,sys; print(json.dumps(json.load(sys.stdin)['simulate_payload']))" \
  | curl -s -X POST http://localhost:8080/api/v1/simulate \
      -H 'Content-Type: application/json' -d @- | python3 -m json.tool
```

### Endpoints

```bash
curl -s http://localhost:8080/api/v1/correlations             # list available dates
curl -s http://localhost:8080/api/v1/correlations/latest      # newest snapshot
curl -s http://localhost:8080/api/v1/correlations/2026-08-12  # specific day (404 if absent)
```

Before the first job run these return an empty list / 404 — never an error.

### Image size note

To keep a single image, `requirements-data.txt` (yfinance + pandas) is now
baked into the build alongside the API deps. That adds roughly 150–200 MB
to the image; acceptable on the R430, but if that ever matters, split the
job into its own Dockerfile stage. The API container still makes no
outbound calls — only `correlation-job` talks to the internet (Yahoo
Finance).

### Troubleshooting: Yahoo Finance fetch failures

Two failure signatures show up in `docker compose logs correlation-job`:

**1. `Expecting value: line 1 column 1 (char 0)` and/or
`YFTzMissingError ... possibly delisted`**

Yahoo is rate-limiting or blocking the server's IP and returning an HTML
block page instead of JSON; "possibly delisted" is almost never about the
ticker actually being delisted. The job already retries every fetch 3 times
with backoff and jitter; tickers that still fail are recorded in the
snapshot's `skipped` map with reason `yahoo_blocked_or_missing`, and the run
only fails when fewer than 2 tickers survive. If **every** ticker fails:

- Rebuild without cache so the image picks up the pinned (current) yfinance
  from `requirements-data.txt` — newer versions use curl_cffi browser
  impersonation, which gets past most of Yahoo's blocking:

  ```bash
  docker compose build --no-cache correlation-job
  docker compose up -d correlation-job
  # optional immediate one-off run instead of waiting for 07:00 UTC:
  docker compose run --rm correlation-job python -m app.daily_correlation
  ```

- If it still fails, the server IP is likely rate-limited: just wait — the
  loop retries at the next 07:00 UTC slot. Repeated daily failures usually
  mean yfinance needs bumping again (Yahoo changes its defenses; old
  yfinance versions get blocked first).

**2. `Failed to create TzCache ... [Errno 17] File exists`**

yfinance tried to create its timezone cache under `$HOME/.cache` inside the
hardened container (read-only root filesystem, tmpfs `/tmp`). Fixed in code
+ compose: `app/daily_correlation.py` relocates the tz cache to
`/tmp/yfinance-tz` at import (and falls back to `HOME=/tmp` /
`XDG_CACHE_HOME=/tmp/.cache` when `$HOME` is unwritable), and the
`correlation-job` service mounts a writable tmpfs at `/tmp` with
`read_only: true`. If you see this error, you are running an image/compose
older than that fix — rebuild:

```bash
docker compose build --no-cache correlation-job && docker compose up -d
```

## Stop / update / logs

```bash
docker compose logs -f            # request log incl. per-sim timings
docker compose down               # stop (image + nothing else remains)
docker compose up -d --build      # rebuild + restart after code changes
```

`restart: unless-stopped` means it survives reboots alongside the EBMS
stack with no extra setup.

## Nightly scheduled run (optional)

The service itself is on-demand, but if you want a nightly snapshot of the
risk numbers, cron on the R430 posting to the running service is enough —
no k8s CronJob needed:

```cron
# /etc/cron.d/risk-sim-nightly  (adjust paths; keep the service running)
15 2 * * * fde curl -s -X POST http://localhost:8080/api/v1/simulate \
  -H 'Content-Type: application/json' \
  -d @/home/fde/risk-sim/examples/request_example.json \
  > /home/fde/risk-sim-results/$(date +\%F).json 2>/dev/null
```

If you'd rather not keep the container running at all, the batch variant is:

```bash
docker compose up -d && sleep 5 && curl -s -X POST ... > out.json && docker compose down
```

## Resource envelope

Container is capped at 2 CPUs / 2 GB RAM (matches the old k8s limits) and
numpy's thread pool is pinned to 2 (`OMP_NUM_THREADS`/`OPENBLAS_NUM_THREADS`),
so even a maximum-size request (60M simulated points, ~2 GB working set,
guarded in `app/models.py`) cannot starve the EBMS containers. If risk-sim
ends up being the only heavy workload, raise `cpus` and the two thread env
vars together in `docker-compose.yml`.
