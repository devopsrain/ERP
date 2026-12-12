# Changelog — risk-sim

Format follows [Semantic Versioning](https://semver.org/): MAJOR.MINOR.PATCH.
The version lives in one place, `app/VERSION`. To release: edit `app/VERSION`,
add an entry at the top of this file, run `python -m pytest tests` (a test
fails if the two disagree), then commit and tag `risk-sim-vX.Y.Z`.

- MAJOR: a breaking change to the API or to the snapshot / state file format.
- MINOR: a new feature (endpoint, dashboard section, job step).
- PATCH: a fix or a wording change with no new behaviour.

---

## [1.4.0] — 2026-12-09

### Fundamentals for past snapshots (point-in-time)
- `fundamentals_asof`: rebuilds the fundamentals block as it was public on a past date,
  from the dated earnings-report history (EPS, EPS TTM, EPS year-on-year, last surprise:
  years back) and the income statements (revenue / income year-on-year: only where the
  source still serves both quarters, in practice the last few months).
- `python -m app.momentum_screener --attach-fundamentals FROM:TO` fills stored snapshots
  in place (scores, tiers and buckets untouched); `--backfill-range` and `--asof` now run
  it automatically for the days they write.
- Forward EPS and forward P/E are never filled for past dates.

## [1.3.0] — 2026-12-09

### Paper trading — CFD simulation (draft, simulation only)
- `config/paper_rules.json` and `app/paper_engine.py`: daily paper account in the
  daily job, plus `--replay FROM:TO` backtest over stored snapshots with a scorecard.
- `GET /api/v1/paper?run=live|replay` and a dashboard card.
- Optional Telegram alert (`app/notify.py`), off unless both variables are set in `.env`.

### Fixes found on the first real replays
- A position reduced by a cap to less than `sizing.min_position_fraction` (default 25%)
  of its intended size is now skipped; before, 1-share positions were opened.
- A position whose price bars stop (halt, delisting, data gap) is closed at its last
  close when its sell order expires, instead of being carried forever.

### Versioning
- Version moved from a constant in `app/main.py` to `app/VERSION`; shown in the
  dashboard footer and by `deploy/update-risksim.sh` after a deploy.
- Compose image tag is now `risk-sim:latest`; the version is no longer in the tag.

## [1.2.0] — 2026-11-13

### Fundamentals
- EPS, EPS / revenue / net-income year-on-year change for screener finalists
  (information only: not part of the score, gate or queue; live runs only).

## [1.1.0] — 2026-11-01

### Screener v3
- Research funnel: buckets, score, setups, research queue, market regime, breadth.
- Validation layer adapted from the quantjourney backtesting reference (see NOTICE).

## [1.0.0] — 2026-10

- Monte Carlo risk simulator API, daily correlation job and dashboard.
