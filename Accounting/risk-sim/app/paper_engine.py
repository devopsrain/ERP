"""
CFD paper-trading engine (DRAFT) — turns the screener's research queue into
SIMULATED long CFD positions under fixed rules, so the rules can be judged
on evidence before anyone considers real money.

Nothing here talks to a broker. The only network calls are Yahoo price
downloads and, if configured, one Telegram message per run.

Two ways to run the SAME rules through the SAME code path:

  live    the daily job calls run_daily_paper() after the screener: it
          processes every completed daily bar since the last run (fills,
          stops, financing, exits), then plans orders from the newest
          snapshot for the next open. State: <output>/paper/state.json

  replay  python -m app.paper_engine --replay 2026-06-01:2026-11-30
          walks the snapshots already on disk (screener/<date>.json, e.g.
          from `momentum_screener --backfill-range`) through the engine with
          a fresh account. Result: <output>/paper/replay-latest.json

Order of events for one daily bar B (process_bar):
  0. financing is charged for every calendar night since the previous bar
  1. pending orders whose fill_from <= B fill at B's OPEN (+/- slippage)
  2. stops: a low <= stop exits at the stop, or at the open if it gapped
     below the stop
  4. positions are marked at B's close; a margin close-out is simulated when
     equity < margin_used x closeout_level
  5. positions held max_holding_bars get a sell order for the next open

A snapshot becomes actionable on `fill_from`: the snapshot date itself for a
live snapshot generated before the US open, otherwise the next day (a
backfilled snapshot dated D already contains bar D). Orders are sized from
the snapshot's prices and only ever fill on a LATER open — no look-ahead.

Known limits of this draft (also in RUNBOOK.md "Paper trading"):
  * daily bars only: the intraday order of open/low is unknown, a stop is
    assumed to trade at the stop price unless the bar opened below it
  * Yahoo adjusted prices; a split while a position is open is not handled
  * replays inherit the backfill caveats: CURRENT market caps, today's
    universe (survivorship), no earnings dates or fundamentals unless cached
  * long only; one currency; no dividends adjustments on CFDs
"""
from __future__ import annotations

import argparse
import json
import logging
import math
import os
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

logger = logging.getLogger("paper_engine")

PAPER_DIR_NAME = "paper"
STATE_NAME = "state.json"
REPLAY_NAME = "replay-latest.json"
RULES_NAME = "paper_rules.json"
BENCHMARK = "SPY"
US_OPEN_UTC_HOUR = 13            # a live snapshot generated before this hour precedes the US open
ORDER_TTL_DAYS = 5               # an order that cannot fill (no bar) is dropped after this
HISTORY_PAD_DAYS = 150           # calendar days of bars fetched before the first needed date
MAX_DECISIONS = 400
DEFAULT_VOL = 0.60               # annual vol / correlation when a name has too little history
DEFAULT_CORR = 0.50
MIN_OBS_FOR_STATS = 30
TIER_ORDER = {"A": 0, "B": 1, "C": 2, "D": 3}

DEFAULT_RULES: dict = {
    "enabled": True,
    "account": {"starting_equity": 50_000.0, "currency": "USD"},
    "entry": {
        "buckets": ["fresh_momentum", "established_momentum", "long_term_winners"],
        "tiers": ["A"],
        "ignore_risk_flags": ["crowded_theme"],
        "liquidity_tiers": ["A", "B"],
        "min_price": 5.0,
        "skip_if_earnings_within_days": 5,
        "require_earnings_backed": False,
        "max_new_per_day": 3,
    },
    "sizing": {
        "risk_per_trade": 0.01, "stop_pct": 0.08, "max_position_pct": 0.15,
        "max_theme_pct": 0.30, "max_positions": 10, "max_gross_leverage": 1.5,
        "min_position_fraction": 0.25,
    },
    "exit": {"exit_tiers": ["C", "D"], "exit_when_dropped": False, "max_holding_bars": 20},
    "cfd": {"margin_pct": 0.20, "closeout_level": 0.50, "financing_annual": 0.075,
            "slippage_bps": 10.0, "commission_per_trade": 0.0},
    "risk_gate": {"enabled": True, "max_var_pct": 0.08, "confidence": 0.95,
                  "horizon_days": 20, "lookback_bars": 60, "num_simulations": 4000},
    "safety": {"max_drawdown_halt": 0.20},
}


# ---------------------------------------------------------------------------
# rules
# ---------------------------------------------------------------------------

def merge_rules(raw: dict | None) -> dict:
    """DEFAULT_RULES overlaid with `raw`, section by section. Unknown keys and
    keys starting with "_" are ignored; a value of the wrong type keeps the
    default (a typo in the file must not stop the daily job)."""
    out = json.loads(json.dumps(DEFAULT_RULES))
    raw = raw if isinstance(raw, dict) else {}
    if isinstance(raw.get("enabled"), bool):
        out["enabled"] = raw["enabled"]
    for section, defaults in DEFAULT_RULES.items():
        if not isinstance(defaults, dict) or not isinstance(raw.get(section), dict):
            continue
        for key, dv in defaults.items():
            if key not in raw[section]:
                continue
            v = raw[section][key]
            if isinstance(dv, bool):
                ok = isinstance(v, bool)
            elif isinstance(dv, (int, float)):
                ok = isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v >= 0
            elif isinstance(dv, list):
                ok = isinstance(v, list) and all(isinstance(x, str) for x in v)
            else:
                ok = isinstance(v, type(dv))
            if ok:
                out[section][key] = v
            else:
                logger.warning("paper rules: %s.%s=%r ignored, keeping default %r", section, key, v, dv)
    return out


def load_rules(path: Path | None) -> dict:
    raw = None
    if path is not None and Path(path).is_file():
        try:
            raw = json.loads(Path(path).read_text())
        except (OSError, ValueError):
            logger.warning("paper rules %s unreadable; using defaults", path)
    return merge_rules(raw)


# ---------------------------------------------------------------------------
# price bars
# ---------------------------------------------------------------------------

class Bars:
    """Daily OHLC for a set of tickers: {field: DataFrame[date x ticker]}."""

    FIELDS = ("open", "high", "low", "close")

    def __init__(self, frames: dict[str, pd.DataFrame] | None = None):
        self.frames: dict[str, pd.DataFrame] = {}
        for f in self.FIELDS:
            df = (frames or {}).get(f)
            df = df.copy() if isinstance(df, pd.DataFrame) else pd.DataFrame()
            if len(df.index):
                df.index = pd.DatetimeIndex(pd.to_datetime(df.index)).tz_localize(None).normalize()
                df = df[~df.index.duplicated(keep="last")].sort_index()
            self.frames[f] = df

    def get(self, ticker: str, d: date, field: str) -> float | None:
        df = self.frames[field]
        ts = pd.Timestamp(d)
        if ticker not in df.columns or ts not in df.index:
            return None
        v = df.at[ts, ticker]
        try:
            v = float(v)
        except (TypeError, ValueError):
            return None
        return v if math.isfinite(v) and v > 0 else None

    def dates(self, after: date | None = None, upto: date | None = None) -> list[date]:
        idx = self.frames["close"].index
        out = [ts.date() for ts in idx]
        if after is not None:
            out = [d for d in out if d > after]
        if upto is not None:
            out = [d for d in out if d <= upto]
        return out

    def closes_before(self, d: date, tickers: list[str], bars: int) -> pd.DataFrame:
        df = self.frames["close"]
        cols = [t for t in tickers if t in df.columns]
        if not cols or not len(df.index):
            return pd.DataFrame()
        return df.loc[df.index < pd.Timestamp(d), cols].tail(bars + 1)

    def drop_from(self, d: date) -> "Bars":
        """Bars strictly before `d` (drops today's partial bar in live runs)."""
        return Bars({f: df.loc[df.index < pd.Timestamp(d)] if len(df.index) else df
                     for f, df in self.frames.items()})


def default_fetch_ohlc(tickers: list[str], start: date, end: date) -> Bars:
    """Adjusted daily OHLC from Yahoo for `tickers`, start..end inclusive.
    Failures come back as missing columns, never as an exception."""
    from app.daily_correlation import _import_yfinance, with_retries
    tickers = sorted(set(tickers))
    if not tickers:
        return Bars()
    try:
        yf = _import_yfinance()
        raw = with_retries(
            lambda: yf.download(tickers, start=start.isoformat(),
                                end=(end + timedelta(days=1)).isoformat(), interval="1d",
                                auto_adjust=True, progress=False, threads=False, group_by="column"),
            what=f"paper engine OHLC ({len(tickers)} tickers)")
    except Exception:  # noqa: BLE001
        logger.warning("paper engine: OHLC download failed", exc_info=True)
        return Bars()
    return bars_from_download(raw, tickers)


def bars_from_download(raw, tickers: list[str]) -> Bars:
    """yfinance download frame -> Bars (handles both column layouts)."""
    if raw is None or getattr(raw, "empty", True):
        return Bars()
    frames = {}
    for f in Bars.FIELDS:
        name = f.capitalize()
        if isinstance(raw.columns, pd.MultiIndex):
            if name in raw.columns.get_level_values(0):
                frames[f] = raw[name]
            elif name in raw.columns.get_level_values(-1):
                frames[f] = raw.xs(name, axis=1, level=-1)
        elif name in raw.columns and len(tickers) == 1:
            frames[f] = raw[[name]].rename(columns={name: tickers[0]})
    return Bars(frames)


# ---------------------------------------------------------------------------
# state
# ---------------------------------------------------------------------------

def new_state(rules: dict, mode: str, started: date) -> dict:
    eq = float(rules["account"]["starting_equity"])
    return {
        "version": 1, "mode": mode, "draft": True,
        "started": started.isoformat(), "starting_equity": eq,
        "currency": rules["account"]["currency"],
        "cash": eq, "equity": eq, "margin_used": 0.0,
        "positions": [], "pending": [], "trades": [], "equity_curve": [], "decisions": [],
        "evaluated": [], "last_bar": None, "halted": None, "next_id": 1,
        "financing_total": 0.0, "commission_total": 0.0,
    }


def _d(s) -> date:
    return s if isinstance(s, date) and not isinstance(s, datetime) else date.fromisoformat(str(s)[:10])


def _decide(state: dict, when: date, ticker: str, action: str, reason: str, **extra) -> None:
    state["decisions"].append({"date": when.isoformat(), "ticker": ticker, "action": action,
                               "reason": reason, **extra})
    counters = state.setdefault("counters", {})
    key = action
    if action == "skipped" and reason.startswith("risk gate"):
        key = "skipped_risk_gate"
    counters[key] = counters.get(key, 0) + 1
    if action == "planned_buy" and extra.get("resized"):
        counters["resized"] = counters.get("resized", 0) + 1
    del state["decisions"][:-MAX_DECISIONS]


def _equity(state: dict) -> float:
    return state["cash"] + sum(p["shares"] * (p["last_close"] - p["entry_price"]) for p in state["positions"])


def _margin_used(state: dict, rules: dict) -> float:
    return sum(p["shares"] * p["last_close"] for p in state["positions"]) * rules["cfd"]["margin_pct"]


def _close_position(state: dict, pos: dict, when: date, price: float, reason: str, rules: dict) -> dict:
    commission = float(rules["cfd"]["commission_per_trade"])
    gross = pos["shares"] * (price - pos["entry_price"])
    state["cash"] += gross - commission
    state["commission_total"] += commission
    costs = pos["financing"] + pos["commission"] + commission
    net = gross - costs
    notional = pos["shares"] * pos["entry_price"]
    trade = {
        "ticker": pos["ticker"], "shares": pos["shares"],
        "entry_date": pos["entry_date"], "entry_price": round(pos["entry_price"], 4),
        "exit_date": when.isoformat(), "exit_price": round(price, 4),
        "bars_held": pos["bars_held"], "reason": reason,
        "gross_pnl": round(gross, 2), "financing": round(pos["financing"], 2),
        "commission": round(pos["commission"] + commission, 2), "net_pnl": round(net, 2),
        "return_pct": round(net / notional, 4) if notional > 0 else None,
        "risk_amount": pos.get("risk_amount"),
        "r_multiple": round(net / pos["risk_amount"], 2) if pos.get("risk_amount") else None,
        "theme": pos.get("theme"), "bucket": pos.get("bucket"), "tier": pos.get("tier"),
        "score": pos.get("score"), "signal_date": pos.get("signal_date"),
    }
    state["trades"].append(trade)
    state["positions"] = [p for p in state["positions"] if p is not pos]
    state["pending"] = [o for o in state["pending"] if not (o["side"] == "sell" and o["ticker"] == pos["ticker"])]
    return trade


# ---------------------------------------------------------------------------
# one daily bar
# ---------------------------------------------------------------------------

def process_bar(state: dict, d: date, bars: Bars, rules: dict) -> None:
    """Advance the account over daily bar `d` (see the module docstring)."""
    cfd = rules["cfd"]
    slip = float(cfd["slippage_bps"]) / 10_000.0
    prev_bar = _d(state["last_bar"]) if state["last_bar"] else None
    opened_today: set[str] = set()

    # 0. financing for the nights since the previous bar, on everything that
    #    was held over them (charged before today's fills and exits)
    nights = min((d - prev_bar).days, 5) if prev_bar else 0
    for pos in state["positions"]:
        if nights > 0:
            cost = pos["shares"] * pos["last_close"] * float(cfd["financing_annual"]) / 360.0 * nights
            pos["financing"] += cost
            state["cash"] -= cost
            state["financing_total"] += cost

    # 1. fills at the open
    still_pending = []
    for o in state["pending"]:
        if _d(o["fill_from"]) > d:
            still_pending.append(o)
            continue
        px = bars.get(o["ticker"], d, "open")
        if px is None:
            if d > _d(o["expires"]):
                _decide(state, d, o["ticker"], "order_expired", "no price bar to fill against", side=o["side"])
                pos = next((p for p in state["positions"] if p["ticker"] == o["ticker"]), None)
                if o["side"] == "sell" and pos is not None:
                    # no bars for days (halted / delisted / data gap): do not carry the
                    # position forever at a stale price; book it out at the last close
                    _close_position(state, pos, d, pos["last_close"], "no_price_exit", rules)
            else:
                still_pending.append(o)
            continue
        if o["side"] == "buy":
            fill = px * (1 + slip)
            notional = o["shares"] * fill
            free = _equity(state) - _margin_used(state, rules)
            if notional * cfd["margin_pct"] > free:
                _decide(state, d, o["ticker"], "order_cancelled", "not enough free margin at the open")
                continue
            commission = float(cfd["commission_per_trade"])
            state["cash"] -= commission
            state["commission_total"] += commission
            stop = fill * (1 - rules["sizing"]["stop_pct"])
            state["positions"].append({
                "ticker": o["ticker"], "shares": o["shares"], "entry_date": d.isoformat(),
                "entry_price": fill, "stop": stop, "last_close": fill, "bars_held": 0,
                "financing": 0.0, "commission": commission,
                "risk_amount": round(o["shares"] * (fill - stop), 2),
                "theme": o.get("theme"), "bucket": o.get("bucket"), "tier": o.get("tier"),
                "score": o.get("score"), "signal_date": o.get("signal_date"),
            })
            opened_today.add(o["ticker"])
            _decide(state, d, o["ticker"], "filled_buy", f"{o['shares']} @ {fill:.2f}, stop {stop:.2f}")
        else:
            pos = next((p for p in state["positions"] if p["ticker"] == o["ticker"]), None)
            if pos is not None:
                _close_position(state, pos, d, px * (1 - slip), o["reason"], rules)
    state["pending"] = still_pending

    # 2. stops (intraday low)
    for pos in list(state["positions"]):
        low = bars.get(pos["ticker"], d, "low")
        if low is None or low > pos["stop"]:
            continue
        op = bars.get(pos["ticker"], d, "open")
        gapped = pos["ticker"] not in opened_today and op is not None and op < pos["stop"]
        exit_px = (op if gapped else pos["stop"]) * (1 - slip)
        _close_position(state, pos, d, exit_px, "stop_gap" if gapped else "stop", rules)

    # 4. mark to market, margin close-out, drawdown halt
    for pos in state["positions"]:
        c = bars.get(pos["ticker"], d, "close")
        if c is not None:
            pos["last_close"] = c
        pos["bars_held"] += 1
    equity, margin = _equity(state), _margin_used(state, rules)
    if state["positions"] and equity < margin * float(cfd["closeout_level"]):
        for pos in list(state["positions"]):
            _close_position(state, pos, d, pos["last_close"] * (1 - slip), "margin_closeout", rules)
        _decide(state, d, "*", "margin_closeout",
                f"equity {equity:.0f} below {cfd['closeout_level']:.0%} of margin {margin:.0f}")
        equity, margin = _equity(state), 0.0
    floor = state["starting_equity"] * (1 - float(rules["safety"]["max_drawdown_halt"]))
    if state["halted"] is None and equity < floor:
        state["halted"] = d.isoformat()
        _decide(state, d, "*", "halted", f"equity {equity:.0f} below the {floor:.0f} safety floor — no new entries")

    # 5. time exits for the next open
    selling = {o["ticker"] for o in state["pending"] if o["side"] == "sell"}
    for pos in state["positions"]:
        if pos["bars_held"] >= int(rules["exit"]["max_holding_bars"]) and pos["ticker"] not in selling:
            _add_order(state, "sell", pos["ticker"], pos["shares"], d, d + timedelta(days=1),
                       "time_exit", ref_price=pos["last_close"])

    state["equity"], state["margin_used"] = round(equity, 2), round(margin, 2)
    state["last_bar"] = d.isoformat()
    state["equity_curve"].append({"date": d.isoformat(), "equity": round(equity, 2),
                                  "margin_used": round(margin, 2), "positions": len(state["positions"])})


def _add_order(state: dict, side: str, ticker: str, shares: int, signal: date, fill_from: date,
               reason: str, *, ref_price: float | None = None, **meta) -> dict:
    order = {"id": state["next_id"], "side": side, "ticker": ticker, "shares": int(shares),
             "signal_date": signal.isoformat(), "fill_from": fill_from.isoformat(),
             "expires": (fill_from + timedelta(days=ORDER_TTL_DAYS)).isoformat(),
             "reason": reason, "ref_price": ref_price, **meta}
    state["next_id"] += 1
    state["pending"].append(order)
    return order


# ---------------------------------------------------------------------------
# snapshot -> orders
# ---------------------------------------------------------------------------

def snapshot_fill_from(snap: dict) -> date:
    """First bar date on which this snapshot's signals may trade."""
    d = _d(snap["date"])
    if snap.get("backfilled"):
        return d + timedelta(days=1)          # an as-of snapshot dated D contains bar D
    try:
        gen = datetime.fromisoformat(str(snap.get("generated_at_utc")))
        if gen.date() == d and gen.hour < US_OPEN_UTC_HOUR:
            return d                          # produced before the US open of its own date
    except (TypeError, ValueError):
        pass
    return d + timedelta(days=1)


def best_rows(snap: dict) -> dict[str, dict]:
    """One row per ticker across all buckets: best queue tier, then score."""
    out: dict[str, dict] = {}
    buckets = snap.get("buckets") if isinstance(snap.get("buckets"), dict) else {}
    for name, rows in buckets.items():
        for r in rows or []:
            if not isinstance(r, dict) or not r.get("ticker"):
                continue
            r = {**r, "bucket": r.get("bucket") or name}
            key = (TIER_ORDER.get((r.get("queue") or {}).get("tier"), 9),
                   -float((r.get("score") or {}).get("total") or 0))
            cur = out.get(r["ticker"])
            if cur is None or key < cur["_key"]:
                out[r["ticker"]] = {**r, "_key": key}
    return out


def entry_block_reason(row: dict, rules: dict) -> str | None:
    """Why a row may NOT be entered (None = eligible)."""
    e = rules["entry"]
    if row.get("bucket") not in e["buckets"]:
        return f"bucket {row.get('bucket')} not traded"
    tier = (row.get("queue") or {}).get("tier")
    if tier not in e["tiers"]:
        return f"tier {tier}"
    flags = [f for f in (row.get("risk_flags") or []) if f not in e["ignore_risk_flags"]]
    if flags:
        return "risk flags: " + ", ".join(flags)
    if e["liquidity_tiers"] and row.get("liquidity_tier") not in e["liquidity_tiers"]:
        return f"liquidity tier {row.get('liquidity_tier')}"
    price = row.get("price")
    if not isinstance(price, (int, float)) or price <= 0 or price < e["min_price"]:
        return "price missing or below the minimum"
    to_earn = (row.get("catalyst") or {}).get("days_to_earnings")
    if isinstance(to_earn, (int, float)) and 0 <= to_earn <= e["skip_if_earnings_within_days"]:
        return f"earnings in {int(to_earn)} day(s)"
    if e["require_earnings_backed"] and (row.get("fundamentals") or {}).get("earnings_backed") is not True:
        return "not earnings backed"
    return None


def measured_inputs(tickers: list[str], bars: Bars, before: date, lookback: int) -> tuple[list[float], list[list[float]]]:
    """Annual volatility per ticker and the correlation matrix, measured from
    the last `lookback` daily log returns before `before`. Names with too
    little history get DEFAULT_VOL and DEFAULT_CORR against everything."""
    closes = bars.closes_before(before, tickers, lookback)
    rets = np.log(closes / closes.shift(1)).iloc[1:] if len(closes) else pd.DataFrame()
    vols, ok = [], []
    for t in tickers:
        s = rets[t].dropna() if t in getattr(rets, "columns", []) else pd.Series(dtype=float)
        good = len(s) >= MIN_OBS_FOR_STATS and float(s.std()) > 0
        ok.append(good)
        vols.append(float(s.std()) * math.sqrt(252) if good else DEFAULT_VOL)
    n = len(tickers)
    corr = np.full((n, n), DEFAULT_CORR)
    np.fill_diagonal(corr, 1.0)
    good_names = [t for t, g in zip(tickers, ok) if g]
    if len(good_names) >= 2:
        c = rets[good_names].corr(min_periods=MIN_OBS_FOR_STATS)
        for a in good_names:
            for b in good_names:
                v = c.at[a, b]
                if a != b and pd.notna(v):
                    corr[tickers.index(a), tickers.index(b)] = float(v)
    return vols, corr.tolist()


def portfolio_var(book: list[tuple[str, float, float]], bars: Bars, before: date, rules: dict) -> float | None:
    """Monte-Carlo VaR (in account currency) of `book` = [(ticker, price,
    shares)], with measured vol/correlation and zero drift. None when the
    engine cannot run (it then does not block the trade)."""
    if not book:
        return 0.0
    g = rules["risk_gate"]
    try:
        from app.risk_engine import Asset, run_risk_assessment
        tickers = [t for t, _, _ in book]
        vols, corr = measured_inputs(tickers, bars, before, int(g["lookback_bars"]))
        assets = [Asset(ticker=t, initial_price=float(p), annual_volatility=max(v, 0.05),
                        annual_drift=0.0, position_units=float(s))
                  for (t, p, s), v in zip(book, vols)]
        res = run_risk_assessment(assets, corr, int(g["num_simulations"]), int(g["horizon_days"]),
                                  float(g["confidence"]), random_seed=42)
        return float(res["value_at_risk"])
    except Exception:  # noqa: BLE001
        logger.warning("paper engine: risk gate could not run", exc_info=True)
        return None


def evaluate_snapshot(state: dict, snap: dict, bars: Bars, rules: dict) -> None:
    """Plan exits and entries from one screener snapshot (orders fill on a
    later open). Idempotent per snapshot date."""
    snap_date = _d(snap["date"])
    if snap_date.isoformat() in state["evaluated"]:
        return
    state["evaluated"].append(snap_date.isoformat())
    del state["evaluated"][:-800]
    fill_from = snapshot_fill_from(snap)
    rows = best_rows(snap)
    sizing, ex = rules["sizing"], rules["exit"]

    # exits by signal
    selling = {o["ticker"] for o in state["pending"] if o["side"] == "sell"}
    for pos in state["positions"]:
        if pos["ticker"] in selling:
            continue
        row = rows.get(pos["ticker"])
        tier = (row.get("queue") or {}).get("tier") if row else None
        if row is not None and tier in ex["exit_tiers"]:
            reason = f"tier_{tier}"
        elif row is None and ex["exit_when_dropped"]:
            reason = "dropped_from_screen"
        else:
            continue
        _add_order(state, "sell", pos["ticker"], pos["shares"], snap_date, fill_from, reason,
                   ref_price=pos["last_close"])
        selling.add(pos["ticker"])

    if state["halted"]:
        return

    # entries
    held = {p["ticker"] for p in state["positions"]} | {o["ticker"] for o in state["pending"] if o["side"] == "buy"}
    equity = _equity(state)
    planned = 0
    candidates = sorted(rows.values(), key=lambda r: r["_key"])
    for row in candidates:
        t = row["ticker"]
        if (row.get("queue") or {}).get("tier") not in rules["entry"]["tiers"]:
            continue                               # not a signal: no decision noise
        if t in held:
            continue
        why = entry_block_reason(row, rules)
        if why:
            _decide(state, snap_date, t, "skipped", why)
            continue
        if planned >= int(rules["entry"]["max_new_per_day"]):
            _decide(state, snap_date, t, "skipped", "daily entry limit reached")
            continue
        open_slots = int(sizing["max_positions"]) - len(held) + len(selling & {p["ticker"] for p in state["positions"]})
        if open_slots <= 0:
            _decide(state, snap_date, t, "skipped", "position limit reached")
            continue

        price = float(row["price"])
        theme = row.get("theme") or "Unknown"
        book = [(p["ticker"], p["last_close"], p["shares"], p.get("theme") or "Unknown")
                for p in state["positions"] if p["ticker"] not in selling]
        book += [(o["ticker"], o["ref_price"], o["shares"], o.get("theme") or "Unknown")
                 for o in state["pending"] if o["side"] == "buy"]
        gross = sum(px * sh for _, px, sh, _ in book)
        theme_notional = sum(px * sh for _, px, sh, th in book if th == theme)

        want = math.floor(equity * sizing["risk_per_trade"] / (price * sizing["stop_pct"]))
        caps = {
            "max_position_pct": equity * sizing["max_position_pct"] / price,
            "max_theme_pct": (equity * sizing["max_theme_pct"] - theme_notional) / price,
            "max_gross_leverage": (equity * sizing["max_gross_leverage"] - gross) / price,
            "free_margin": (equity - gross * rules["cfd"]["margin_pct"]) / (price * rules["cfd"]["margin_pct"]),
        }
        shares, binding = want, None
        for name, cap in caps.items():
            if cap < shares:
                shares, binding = math.floor(cap), name
        if shares < 1:
            _decide(state, snap_date, t, "skipped", f"no room under {binding or 'the risk budget'}")
            continue
        if shares < want * float(sizing["min_position_fraction"]):
            # a cap left only a sliver (e.g. 1 share): not a position worth its costs
            _decide(state, snap_date, t, "skipped",
                    f"only {shares} of {want} sh fit under {binding}: too small to bother")
            continue

        var_pct = None
        if rules["risk_gate"]["enabled"]:
            var = portfolio_var([(b[0], b[1], b[2]) for b in book] + [(t, price, shares)],
                                bars, fill_from, rules)
            if var is not None and equity > 0:
                var_pct = var / equity
                if var_pct > rules["risk_gate"]["max_var_pct"]:
                    _decide(state, snap_date, t, "skipped",
                            f"risk gate: portfolio VaR {var_pct:.1%} > {rules['risk_gate']['max_var_pct']:.0%}",
                            var_pct=round(var_pct, 4))
                    continue

        _add_order(state, "buy", t, shares, snap_date, fill_from, "entry", ref_price=price,
                   theme=theme, bucket=row.get("bucket"), tier=(row.get("queue") or {}).get("tier"),
                   score=(row.get("score") or {}).get("total"),
                   planned_stop=round(price * (1 - sizing["stop_pct"]), 4))
        held.add(t)
        planned += 1
        _decide(state, snap_date, t, "planned_buy",
                f"{shares} sh @ ~{price:.2f}" + (f" (resized by {binding})" if binding else ""),
                resized=bool(binding), var_pct=round(var_pct, 4) if var_pct is not None else None)


# ---------------------------------------------------------------------------
# scorecard
# ---------------------------------------------------------------------------

def scorecard(state: dict, bars: Bars | None = None) -> dict:
    """Does this make sense? — the figures to judge the rules by."""
    trades = state["trades"]
    rets = [t["return_pct"] for t in trades if isinstance(t.get("return_pct"), (int, float))]
    wins = [t for t in trades if t["net_pnl"] > 0]
    losses = [t for t in trades if t["net_pnl"] <= 0]
    gross_win, gross_loss = sum(t["net_pnl"] for t in wins), -sum(t["net_pnl"] for t in losses)
    curve = state["equity_curve"]
    peak, max_dd = state["starting_equity"], 0.0
    for pt in curve:
        peak = max(peak, pt["equity"])
        if peak > 0:
            max_dd = min(max_dd, pt["equity"] / peak - 1.0)
    equity = state["equity"]
    start = state["starting_equity"]
    by_reason: dict[str, int] = {}
    for t in trades:
        by_reason[t["reason"]] = by_reason.get(t["reason"], 0) + 1
    r_mult = [t["r_multiple"] for t in trades if isinstance(t.get("r_multiple"), (int, float))]

    bench = None
    if bars is not None and curve:
        a = bars.get(BENCHMARK, _d(curve[0]["date"]), "close")
        b = bars.get(BENCHMARK, _d(curve[-1]["date"]), "close")
        if a and b:
            bench = round(b / a - 1.0, 4)

    psr = None
    if len(rets) >= 10 and float(np.std(rets, ddof=1)) > 0:
        try:
            from app.validation import probabilistic_sharpe
            arr = np.asarray(rets, dtype=float)
            sr = float(arr.mean() / arr.std(ddof=1))            # per TRADE, as validation.py requires
            m = arr - arr.mean()
            skew = float((m ** 3).mean() / (arr.std() ** 3)) if arr.std() > 0 else 0.0
            kurt = float((m ** 4).mean() / (arr.std() ** 4)) if arr.std() > 0 else 3.0
            psr = round(float(probabilistic_sharpe(sr, n_obs=len(arr), skewness=skew, kurtosis=kurt)), 3)
        except Exception:  # noqa: BLE001
            psr = None

    counters = state.get("counters") or {}
    out = {
        "trades": len(trades),
        "win_rate": round(len(wins) / len(trades), 3) if trades else None,
        "avg_win_pct": round(float(np.mean([t["return_pct"] for t in wins])), 4) if wins else None,
        "avg_loss_pct": round(float(np.mean([t["return_pct"] for t in losses])), 4) if losses else None,
        "mean_return_pct": round(float(np.mean(rets)), 4) if rets else None,
        "expectancy_r": round(float(np.mean(r_mult)), 2) if r_mult else None,
        "profit_factor": round(gross_win / gross_loss, 2) if gross_loss > 0 else None,
        "net_pnl": round(equity - start, 2),
        "return_on_equity": round(equity / start - 1.0, 4) if start > 0 else None,
        "open_pnl": round(sum(p["shares"] * (p["last_close"] - p["entry_price"]) for p in state["positions"]), 2),
        "financing_total": round(state["financing_total"], 2),
        "commission_total": round(state["commission_total"], 2),
        "max_drawdown": round(max_dd, 4),
        "benchmark": BENCHMARK, "benchmark_return": bench,
        "avg_bars_held": round(float(np.mean([t["bars_held"] for t in trades])), 1) if trades else None,
        "exits_by_reason": by_reason,
        "planned": counters.get("planned_buy", 0),
        "resized": counters.get("resized", 0),
        "skipped": counters.get("skipped", 0) + counters.get("skipped_risk_gate", 0),
        "skipped_by_risk_gate": counters.get("skipped_risk_gate", 0),
        "prob_edge_positive": psr,
        "first_bar": curve[0]["date"] if curve else None,
        "last_bar": curve[-1]["date"] if curve else None,
        "bars": len(curve),
    }
    out["verdict"] = verdict(out)
    return out


def verdict(sc: dict) -> dict:
    """A plain reading of the scorecard. Deliberately conservative."""
    n = sc["trades"]
    if n < 30:
        return {"label": "too_early", "text": f"Only {n} closed trade(s). At least 30 are needed before the "
                                              "figures mean anything; keep it running or replay a longer period."}
    notes = []
    if (sc["mean_return_pct"] or 0) <= 0:
        return {"label": "no_edge", "text": "The average trade loses money after costs. These rules do not "
                                            "justify real capital."}
    if sc["prob_edge_positive"] is not None and sc["prob_edge_positive"] < 0.95:
        notes.append(f"the chance the edge is real is only {sc['prob_edge_positive']:.0%}")
    if sc["benchmark_return"] is not None and (sc["return_on_equity"] or 0) <= sc["benchmark_return"]:
        notes.append(f"holding {sc['benchmark']} did at least as well")
    if (sc["profit_factor"] or 0) < 1.3:
        notes.append("profit factor is below 1.3")
    if sc["max_drawdown"] < -0.15:
        notes.append(f"drawdown reached {sc['max_drawdown']:.0%}")
    if notes:
        return {"label": "unconvincing", "text": "Positive so far, but " + "; ".join(notes) + "."}
    return {"label": "promising", "text": "Positive after costs, ahead of the benchmark and statistically "
                                          "plausible. Worth continuing on paper and checking on a different period."}


# ---------------------------------------------------------------------------
# runners
# ---------------------------------------------------------------------------

def _snapshot_files(output_dir: Path) -> dict[date, Path]:
    out = {}
    for p in sorted((Path(output_dir) / "screener").glob("*.json")):
        try:
            out[date.fromisoformat(p.stem)] = p
        except ValueError:
            continue
    return out


def _load_json(path: Path) -> dict | None:
    try:
        doc = json.loads(Path(path).read_text())
        return doc if isinstance(doc, dict) else None
    except (OSError, ValueError):
        return None


def _save_json(path: Path, doc: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(doc, indent=2))
    os.replace(tmp, path)


def _signal_tickers(snaps: list[dict], rules: dict) -> set[str]:
    out = set()
    for s in snaps:
        for r in best_rows(s).values():
            if (r.get("queue") or {}).get("tier") in rules["entry"]["tiers"]:
                out.add(r["ticker"])
    return out


def advance(state: dict, snaps: list[dict], bars: Bars, rules: dict, *, upto: date | None = None,
            plan_ahead: bool = True) -> None:
    """Walk every unprocessed bar (<= upto): before each bar, plan orders from
    the snapshots that have become actionable; then process the bar. With
    plan_ahead, snapshots that are not actionable yet are still planned at
    the end so tomorrow's orders are visible today."""
    todo = sorted((s for s in snaps if _d(s["date"]).isoformat() not in state["evaluated"]),
                  key=lambda s: s["date"])
    last = _d(state["last_bar"]) if state["last_bar"] else _d(state["started"]) - timedelta(days=1)
    for d in bars.dates(after=last, upto=upto):
        while todo and snapshot_fill_from(todo[0]) <= d:
            evaluate_snapshot(state, todo.pop(0), bars, rules)
        process_bar(state, d, bars, rules)
    if plan_ahead:
        for s in todo:
            evaluate_snapshot(state, s, bars, rules)


def run_daily_paper(config_path: Path, output_dir: Path, *, fetch_ohlc=None, notify=None,
                    today: date | None = None) -> dict | None:
    """Daily-job entry point. Returns the saved state, or None when disabled
    or there is no screener snapshot yet. Never raises for expected states;
    the caller wraps it in try/except anyway."""
    rules = load_rules(Path(config_path).parent / RULES_NAME)
    if not rules["enabled"]:
        logger.info("paper engine disabled (paper_rules.json enabled=false)")
        return None
    output_dir = Path(output_dir)
    files = _snapshot_files(output_dir)
    if not files:
        logger.info("paper engine: no screener snapshots yet")
        return None
    today = today or datetime.now(timezone.utc).date()
    path = output_dir / PAPER_DIR_NAME / STATE_NAME
    state = _load_json(path)
    if state is None or state.get("version") != 1:
        state = new_state(rules, "live", max(files))   # start from the newest snapshot, not from history
    started = _d(state["started"])
    snaps = [s for d, p in files.items() if d >= started and d.isoformat() not in state["evaluated"]
             and (s := _load_json(p)) is not None and "date" in s]

    tickers = ({p["ticker"] for p in state["positions"]} | {o["ticker"] for o in state["pending"]}
               | _signal_tickers(snaps, rules) | {BENCHMARK})
    first = min(started, _d(state["last_bar"]) if state["last_bar"] else started)
    fetch_ohlc = fetch_ohlc or default_fetch_ohlc
    bars = fetch_ohlc(sorted(tickers), first - timedelta(days=HISTORY_PAD_DAYS), today)
    bars = bars.drop_from(today)                       # today's bar is partial or absent at run time

    advance(state, snaps, bars, rules)
    state["scorecard"] = scorecard(state, bars)
    state["rules"] = rules
    state["updated_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    _save_json(path, state)
    logger.info("paper engine: equity %.0f, %d open, %d pending, %d closed trades",
                state["equity"], len(state["positions"]), len(state["pending"]), len(state["trades"]))

    if notify is None:
        from app.notify import send_telegram as notify
    try:
        notify(format_alert(state, snaps[-1] if snaps else None))
    except Exception:  # noqa: BLE001
        logger.warning("paper engine: alert not sent", exc_info=True)
    return state


def run_replay(config_path: Path, output_dir: Path, start: date, end: date, *, fetch_ohlc=None,
               rules: dict | None = None, today: date | None = None) -> dict:
    """Run the rules over the stored snapshots dated start..end with a fresh
    account. Bars continue after `end` only as far as needed to close what is
    open (max_holding_bars), never past today."""
    rules = rules or load_rules(Path(config_path).parent / RULES_NAME)
    output_dir = Path(output_dir)
    files = {d: p for d, p in _snapshot_files(output_dir).items() if start <= d <= end}
    snaps = [s for p in files.values() if (s := _load_json(p)) is not None and "date" in s]
    state = new_state(rules, "replay", start)
    state["replay"] = {"from": start.isoformat(), "to": end.isoformat(), "snapshots": len(snaps),
                       "backfilled_snapshots": sum(1 for s in snaps if s.get("backfilled"))}
    today = today or datetime.now(timezone.utc).date()
    if snaps:
        tail = end + timedelta(days=int(rules["exit"]["max_holding_bars"]) * 2 + 10)
        fetch_ohlc = fetch_ohlc or default_fetch_ohlc
        bars = fetch_ohlc(sorted(_signal_tickers(snaps, rules) | {BENCHMARK}),
                          start - timedelta(days=HISTORY_PAD_DAYS), min(tail, today))
        bars = bars.drop_from(today)
        advance(state, snaps, bars, rules, plan_ahead=False)
        state["pending"] = [o for o in state["pending"] if o["side"] == "sell"]   # no entries after the window
    else:
        bars = Bars()
    state["scorecard"] = scorecard(state, bars)
    state["rules"] = rules
    state["updated_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    state["caveats"] = [
        "Backfilled snapshots filter on CURRENT market caps and today's universe (survivorship bias).",
        "Upcoming earnings dates are absent from replays, so the skip-before-earnings rule does not bite; "
        "fundamentals on past snapshots are point-in-time only after --attach-fundamentals.",
        "Daily bars: a stop is assumed to fill at the stop price unless the bar opened below it.",
        "One period, one rule set. A good result here is a reason to test another period, not to trade.",
    ]
    _save_json(output_dir / PAPER_DIR_NAME / REPLAY_NAME, state)
    return state


# ---------------------------------------------------------------------------
# alert text
# ---------------------------------------------------------------------------

def format_alert(state: dict, snap: dict | None) -> str:
    sc = state.get("scorecard") or {}
    lines = [f"risk-sim paper trading (SIMULATION) · {state.get('last_bar') or 'no bar yet'}"]
    if snap:
        regime = (snap.get("regime") or {}).get("label")
        lines.append(f"Screener {snap.get('date')}" + (f" · regime {str(regime).replace('_', ' ')}" if regime else ""))
    lines.append(f"Equity {state['equity']:,.0f} {state['currency']} "
                 f"({(sc.get('return_on_equity') or 0):+.1%}) · open {len(state['positions'])} · "
                 f"margin used {state['margin_used']:,.0f}")
    buys = [o for o in state["pending"] if o["side"] == "buy"]
    sells = [o for o in state["pending"] if o["side"] == "sell"]
    if buys:
        lines.append("Planned buys at the next open:")
        for o in buys:
            lines.append(f"  {o['ticker']}  {o['shares']} sh @ ~{o['ref_price']:.2f} · stop ~{o.get('planned_stop', 0):.2f}"
                         f" · score {o.get('score')} · {o.get('theme')}")
    if sells:
        lines.append("Planned exits: " + ", ".join(f"{o['ticker']} ({o['reason'].replace('_', ' ')})" for o in sells))
    last = state.get("last_bar")
    closed = [t for t in state["trades"] if t["exit_date"] == last]
    for t in closed:
        lines.append(f"Closed {t['ticker']}: {t['net_pnl']:+,.0f} ({(t['return_pct'] or 0):+.1%}, {t['reason'].replace('_', ' ')})")
    snap_date = snap.get("date") if snap else None
    skipped = [x for x in state["decisions"] if x["action"] == "skipped" and x["date"] == snap_date][:6]
    if skipped:
        lines.append("Skipped: " + "; ".join(f"{x['ticker']} — {x['reason']}" for x in skipped))
    if not (buys or sells or closed):
        lines.append("No orders today.")
    if state.get("halted"):
        lines.append(f"HALTED since {state['halted']}: drawdown limit reached, no new entries.")
    if sc.get("trades"):
        lines.append(f"Closed trades {sc['trades']} · win rate {(sc.get('win_rate') or 0):.0%} · "
                     f"max drawdown {(sc.get('max_drawdown') or 0):.1%}")
    return "\n".join(lines)


def format_report(state: dict) -> str:
    sc = state["scorecard"]
    pct = lambda v: "n/a" if v is None else f"{v:+.1%}"   # noqa: E731
    rp = state.get("replay") or {}
    lines = [
        f"Paper-trading {state['mode']} · {rp.get('from', state['started'])} to {rp.get('to', state.get('last_bar'))}"
        + (f" · {rp['snapshots']} snapshots ({rp['backfilled_snapshots']} backfilled)" if rp else ""),
        f"Bars processed {sc['bars']} ({sc['first_bar']} .. {sc['last_bar']})",
        f"Equity {state['starting_equity']:,.0f} -> {state['equity']:,.0f} ({pct(sc['return_on_equity'])})"
        f" · {sc['benchmark']} {pct(sc['benchmark_return'])} · max drawdown {pct(sc['max_drawdown'])}",
        f"Trades {sc['trades']} · win rate {pct(sc['win_rate']).lstrip('+')} · avg win {pct(sc['avg_win_pct'])}"
        f" · avg loss {pct(sc['avg_loss_pct'])} · mean {pct(sc['mean_return_pct'])}"
        f" · profit factor {sc['profit_factor']} · expectancy {sc['expectancy_r']} R",
        f"Costs: financing {sc['financing_total']:,.0f} · commission {sc['commission_total']:,.0f}"
        f" · open P&L {sc['open_pnl']:,.0f} ({len(state['positions'])} still open)",
        f"Exits: {sc['exits_by_reason']} · planned {sc['planned']} (resized {sc['resized']})"
        f" · blocked by risk gate {sc['skipped_by_risk_gate']}",
        f"Probability the per-trade edge is positive: {sc['prob_edge_positive']}",
        f"Verdict: {sc['verdict']['label']} — {sc['verdict']['text']}",
    ]
    lines += ["Caveat: " + c for c in state.get("caveats", [])]
    return "\n".join(lines)


def main() -> None:
    from app.daily_correlation import DEFAULT_CONFIG_PATH, DEFAULT_OUTPUT_DIR
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--replay", metavar="FROM:TO", help="replay stored snapshots, e.g. 2026-06-01:2026-11-30")
    ap.add_argument("--run", action="store_true", help="run the live daily step now (same as the daily job)")
    ap.add_argument("--reset", action="store_true", help="delete the live paper account (state.json) and exit")
    ap.add_argument("--config", default=DEFAULT_CONFIG_PATH, help="path to tickers.json (paper_rules.json sits next to it)")
    ap.add_argument("--output-dir", default=DEFAULT_OUTPUT_DIR)
    args = ap.parse_args()
    logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"), format="%(asctime)s %(levelname)s %(message)s")
    out = Path(args.output_dir)
    if args.reset:
        p = out / PAPER_DIR_NAME / STATE_NAME
        if p.is_file():
            p.unlink()
            print(f"removed {p}")
        else:
            print("no live paper account to remove")
        return
    if args.replay:
        try:
            a, b = (date.fromisoformat(x) for x in args.replay.split(":"))
        except ValueError:
            sys.exit("--replay expects FROM:TO as YYYY-MM-DD:YYYY-MM-DD")
        state = run_replay(Path(args.config), out, a, b)
        if not state["replay"]["snapshots"]:
            sys.exit(f"no screener snapshots between {a} and {b}. Create them first:\n"
                     f"  python -m app.momentum_screener --backfill-range {a}:{b}")
        print(format_report(state))
        return
    if args.run:
        state = run_daily_paper(Path(args.config), out)
        print(format_alert(state, None) if state else "paper engine disabled or no snapshots yet")
        return
    ap.print_help()


if __name__ == "__main__":
    main()
