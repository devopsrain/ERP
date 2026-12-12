"""CFD paper-trading engine: rules, fills, stops, financing, margin, sizing,
no-look-ahead timing, live step, replay and the alert text. Fully offline."""
import json
from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest

from app import notify
from app import paper_engine as pe

D0 = date(2026, 6, 1)                                  # a Monday


def _days(n, start=D0):
    return [ts.date() for ts in pd.bdate_range(start=pd.Timestamp(start), periods=n)]


def _bars(prices: dict, start=D0, pad=80):
    """prices = {ticker: [(open, high, low, close), ...]} from `start`; `pad`
    flat-ish bars of history are put in front for the vol/correlation maths."""
    n = max(len(v) for v in prices.values())
    idx = pd.bdate_range(end=pd.Timestamp(start) - pd.Timedelta(days=1), periods=pad).append(
        pd.bdate_range(start=pd.Timestamp(start), periods=n))
    rng = np.random.default_rng(7)
    frames = {f: {} for f in pe.Bars.FIELDS}
    for t, rows in prices.items():
        first = rows[0][0]
        hist = first * np.exp(np.cumsum(rng.normal(0, 0.01, pad)))
        hist = hist * first / hist[-1]
        full = [(h, h, h, h) for h in hist] + list(rows) + [rows[-1]] * (n - len(rows))
        for i, f in enumerate(pe.Bars.FIELDS):
            frames[f][t] = [r[i] for r in full]
    return pe.Bars({f: pd.DataFrame(cols, index=idx) for f, cols in frames.items()})


def _row(ticker, price=50.0, tier="A", score=80, **over):
    row = {"ticker": ticker, "price": price, "theme": "Tech", "liquidity_tier": "A",
           "risk_flags": [], "queue": {"tier": tier}, "score": {"total": score},
           "catalyst": {"days_to_earnings": None}, "fundamentals": {"available": False}}
    row.update(over)
    return row


def _snap(d, rows, bucket="established_momentum", backfilled=True):
    doc = {"date": d.isoformat(), "buckets": {bucket: rows}, "regime": {"label": "neutral"}}
    if backfilled:
        doc["backfilled"] = True
    else:
        doc["generated_at_utc"] = f"{d.isoformat()}T07:00:05+00:00"
    return doc


def _rules(**sections):
    raw = {"risk_gate": {"enabled": False}}
    raw.update(sections)
    return pe.merge_rules(raw)


FLAT = (50.0, 50.5, 49.5, 50.0)


# --- rules -----------------------------------------------------------------

def test_merge_rules_keeps_defaults_for_bad_values_and_ignores_notes():
    r = pe.merge_rules({"enabled": False, "sizing": {"stop_pct": 0.05, "max_positions": "ten", "_note": "x"},
                        "entry": {"tiers": ["A", "B"], "buckets": "all"}, "cfd": {"margin_pct": -1},
                        "unknown": {"a": 1}})
    assert r["enabled"] is False
    assert r["sizing"]["stop_pct"] == 0.05 and r["sizing"]["max_positions"] == 10
    assert r["entry"]["tiers"] == ["A", "B"] and r["entry"]["buckets"] == pe.DEFAULT_RULES["entry"]["buckets"]
    assert r["cfd"]["margin_pct"] == 0.20 and "unknown" not in r and "_note" not in r["sizing"]
    assert pe.load_rules(None) == pe.merge_rules(None)


def test_shipped_rules_file_matches_the_engine_defaults():
    from pathlib import Path
    raw = json.loads((Path(__file__).parent.parent / "config" / "paper_rules.json").read_text())
    merged = pe.merge_rules(raw)
    for section, defaults in pe.DEFAULT_RULES.items():
        if isinstance(defaults, dict):
            assert set(k for k in raw[section] if not k.startswith("_")) == set(defaults), section
    assert merged == pe.DEFAULT_RULES


# --- timing ----------------------------------------------------------------

def test_snapshot_fill_from_never_looks_ahead():
    d = date(2026, 6, 2)
    assert pe.snapshot_fill_from({"date": d.isoformat(), "backfilled": True}) == d + timedelta(days=1)
    assert pe.snapshot_fill_from({"date": d.isoformat(), "generated_at_utc": "2026-06-02T07:00:00+00:00"}) == d
    assert pe.snapshot_fill_from({"date": d.isoformat(), "generated_at_utc": "2026-06-02T16:00:00+00:00"}) == d + timedelta(days=1)
    assert pe.snapshot_fill_from({"date": d.isoformat()}) == d + timedelta(days=1)


# --- entry rules -----------------------------------------------------------

@pytest.mark.parametrize("over, expect", [
    ({}, None),
    ({"queue": {"tier": "B"}}, "tier B"),
    ({"risk_flags": ["crowded_theme"]}, None),
    ({"risk_flags": ["weak_rs"]}, "risk flags"),
    ({"liquidity_tier": "D"}, "liquidity"),
    ({"price": 2.0}, "price"),
    ({"catalyst": {"days_to_earnings": 3}}, "earnings in 3"),
    ({"catalyst": {"days_to_earnings": 30}}, None),
    ({"bucket": "other"}, "bucket"),
])
def test_entry_block_reason(over, expect):
    row = {**_row("AAA"), "bucket": "established_momentum", **over}
    why = pe.entry_block_reason(row, _rules())
    assert (why is None) if expect is None else (expect in why)


def test_require_earnings_backed():
    rules = _rules(entry={"require_earnings_backed": True})
    row = {**_row("AAA"), "bucket": "established_momentum"}
    assert "earnings backed" in pe.entry_block_reason(row, rules)
    row["fundamentals"] = {"earnings_backed": True}
    assert pe.entry_block_reason(row, rules) is None


# --- the trade lifecycle ---------------------------------------------------

def _run(snaps, bars, rules, start=D0):
    state = pe.new_state(rules, "replay", start)
    pe.advance(state, snaps, bars, rules, plan_ahead=False)
    return state


def test_sizing_fill_stop_and_cash_accounting():
    days = _days(4)
    # day0 signal bar · day1 fill at 50 · day2 low 45 hits the 46.0 stop
    bars = _bars({"AAA": [FLAT, (50.0, 51.0, 49.8, 50.5), (50.0, 50.2, 45.0, 45.5), FLAT], "SPY": [FLAT] * 4})
    rules = _rules(cfd={"slippage_bps": 0, "financing_annual": 0})
    state = _run([_snap(days[0], [_row("AAA")])], bars, rules)
    t = state["trades"][0]
    # risk 1% of 50,000 = 500; stop distance 8% of 50 = 4 -> 125 shares; cap 15% of equity = 150 shares
    assert t["shares"] == 125 and t["entry_date"] == days[1].isoformat() and t["entry_price"] == 50.0
    assert t["reason"] == "stop" and t["exit_price"] == 46.0 and t["exit_date"] == days[2].isoformat()
    assert t["net_pnl"] == -500.0 and t["r_multiple"] == -1.0
    assert state["cash"] == pytest.approx(49_500.0) and state["equity"] == pytest.approx(49_500.0)
    assert not state["positions"] and state["equity_curve"][-1]["positions"] == 0


def test_gap_below_the_stop_exits_at_the_open_not_the_stop():
    days = _days(4)
    bars = _bars({"AAA": [FLAT, FLAT, (40.0, 41.0, 39.0, 40.5), FLAT], "SPY": [FLAT] * 4})
    state = _run([_snap(days[0], [_row("AAA")])], bars, _rules(cfd={"slippage_bps": 0, "financing_annual": 0}))
    t = state["trades"][0]
    assert t["reason"] == "stop_gap" and t["exit_price"] == 40.0 and t["net_pnl"] == -1250.0


def test_financing_and_slippage_are_charged():
    days = _days(4)
    bars = _bars({"AAA": [FLAT, FLAT, FLAT, FLAT], "SPY": [FLAT] * 4})
    rules = _rules(cfd={"slippage_bps": 10, "financing_annual": 0.072}, exit={"max_holding_bars": 2})
    state = _run([_snap(days[0], [_row("AAA")])], bars, rules)
    t = state["trades"][0]
    assert t["entry_price"] == pytest.approx(50.05) and t["exit_price"] == pytest.approx(49.95)
    assert t["reason"] == "time_exit" and t["bars_held"] == 2
    # held two nights (day1->day2, day2->day3): 125 sh x 50 x 7.2%/360 x 2
    assert t["financing"] == pytest.approx(125 * 50 * 0.072 / 360 * 2, abs=0.01)
    assert t["net_pnl"] == pytest.approx(125 * (49.95 - 50.05) - t["financing"], abs=0.01)
    assert state["financing_total"] == pytest.approx(t["financing"], abs=0.01)


def test_tier_downgrade_exits_at_the_next_open():
    days = _days(5)
    up = (55.0, 56.0, 54.5, 55.5)
    bars = _bars({"AAA": [FLAT, FLAT, up, (56.0, 57.0, 55.0, 56.5), up], "SPY": [FLAT] * 5})
    snaps = [_snap(days[0], [_row("AAA")]), _snap(days[2], [_row("AAA", price=55.5, tier="C")])]
    state = _run(snaps, bars, _rules(cfd={"slippage_bps": 0, "financing_annual": 0}))
    t = state["trades"][0]
    assert t["reason"] == "tier_C" and t["exit_date"] == days[3].isoformat() and t["exit_price"] == 56.0
    assert t["net_pnl"] == 125 * 6.0


def test_theme_cap_resizes_and_position_limit_skips():
    days = _days(3)
    bars = _bars({t: [FLAT] * 3 for t in ("AAA", "BBB", "CCC", "SPY")})
    rules = _rules(sizing={"max_theme_pct": 0.20, "max_positions": 2}, entry={"max_new_per_day": 5})
    snap = _snap(days[0], [_row("AAA", score=90), _row("BBB", score=85), _row("CCC", score=80, theme="Health")])
    state = _run([snap], bars, rules)
    planned = {x["ticker"]: x for x in state["decisions"] if x["action"] == "planned_buy"}
    # AAA takes 125 sh = 6,250 of the 10,000 theme budget; BBB is cut to the 3,750 left = 75 sh
    assert planned["AAA"]["resized"] is False and planned["BBB"]["resized"] is True
    assert {p["ticker"]: p["shares"] for p in state["positions"]} == {"AAA": 125, "BBB": 75}
    skipped = [x for x in state["decisions"] if x["action"] == "skipped"]
    assert skipped and skipped[0]["ticker"] == "CCC" and "position limit" in skipped[0]["reason"]
    assert state["counters"]["resized"] == 1


def test_risk_gate_blocks_a_trade_that_breaches_the_var_limit():
    days = _days(3)
    bars = _bars({"AAA": [FLAT] * 3, "SPY": [FLAT] * 3})
    rules = pe.merge_rules({"risk_gate": {"enabled": True, "max_var_pct": 0.0001}})
    state = _run([_snap(days[0], [_row("AAA")])], bars, rules)
    assert not state["positions"] and state["counters"]["skipped_risk_gate"] == 1
    loose = pe.merge_rules({"risk_gate": {"enabled": True, "max_var_pct": 0.5}})
    assert len(_run([_snap(days[0], [_row("AAA")])], bars, loose)["positions"]) == 1


def test_measured_inputs_fall_back_for_short_history():
    bars = _bars({"AAA": [FLAT] * 3, "BBB": [FLAT] * 3})
    vols, corr = pe.measured_inputs(["AAA", "BBB", "NEW"], bars, D0, 60)
    assert 0.05 < vols[0] < 0.4 and vols[2] == pe.DEFAULT_VOL
    assert corr[0][0] == 1.0 and corr[0][2] == pe.DEFAULT_CORR and -1 <= corr[0][1] <= 1


def test_margin_closeout_and_drawdown_halt():
    days = _days(4)
    crash = (50.0, 50.0, 49.0, 30.0)                          # closes far lower without touching a wide stop
    bars = _bars({"AAA": [FLAT, FLAT, crash, FLAT], "SPY": [FLAT] * 4})
    rules = _rules(sizing={"stop_pct": 0.60, "risk_per_trade": 1.5, "max_position_pct": 5, "max_gross_leverage": 5,
                           "max_theme_pct": 5},
                   cfd={"slippage_bps": 0, "financing_annual": 0, "margin_pct": 0.20, "closeout_level": 1.5})
    state = _run([_snap(days[0], [_row("AAA")])], bars, rules)
    assert state["trades"][0]["reason"] == "margin_closeout"
    assert state["halted"] == days[2].isoformat()
    # halted: a later A-tier signal plans nothing
    pe.evaluate_snapshot(state, _snap(days[3], [_row("BBB")]), bars, rules)
    assert not state["pending"]


def test_orders_without_a_price_bar_expire():
    days = _days(9)
    bars = _bars({"SPY": [FLAT] * 9})
    state = _run([_snap(days[0], [_row("GONE")])], bars, _rules())
    assert not state["pending"] and state["counters"]["order_expired"] == 1


def test_a_position_whose_prices_stop_is_closed_at_the_last_close_not_carried_forever():
    days = _days(14)
    # AAA fills on day1, then its bars vanish (halt / delisting); max_holding_bars=2 plans a sell
    bars = _bars({"AAA": [FLAT, FLAT, (52.0, 52.5, 51.5, 52.0)], "SPY": [FLAT] * 14})
    for f in pe.Bars.FIELDS:
        bars.frames[f].loc[bars.frames[f].index > pd.Timestamp(days[2]), "AAA"] = np.nan
    rules = _rules(exit={"max_holding_bars": 2}, cfd={"slippage_bps": 0, "financing_annual": 0})
    state = _run([_snap(days[0], [_row("AAA")])], bars, rules)
    assert not state["positions"] and not state["pending"]
    t = state["trades"][0]
    assert t["reason"] == "no_price_exit" and t["exit_price"] == 52.0


def test_a_sliver_left_by_a_cap_is_skipped_not_bought():
    days = _days(3)
    bars = _bars({t: [FLAT] * 3 for t in ("AAA", "BBB", "SPY")})
    # theme budget 13% of 50,000 = 6,500; AAA takes 6,250 -> 5 sh left for BBB out of 125 wanted
    rules = _rules(sizing={"max_theme_pct": 0.13}, entry={"max_new_per_day": 5})
    state = _run([_snap(days[0], [_row("AAA", score=90), _row("BBB", score=85)])], bars, rules)
    assert [p["ticker"] for p in state["positions"]] == ["AAA"]
    skipped = [x for x in state["decisions"] if x["action"] == "skipped" and x["ticker"] == "BBB"]
    assert skipped and "too small" in skipped[0]["reason"]


# --- scorecard -------------------------------------------------------------

def test_scorecard_and_verdicts():
    days = _days(4)
    bars = _bars({"AAA": [FLAT, FLAT, (50.0, 50.2, 45.0, 45.5), FLAT], "SPY": [FLAT, FLAT, FLAT, (55.0, 55, 55, 55.0)]})
    state = _run([_snap(days[0], [_row("AAA")])], bars, _rules(cfd={"slippage_bps": 0, "financing_annual": 0}))
    sc = pe.scorecard(state, bars)
    assert sc["trades"] == 1 and sc["win_rate"] == 0.0 and sc["net_pnl"] == -500.0
    assert sc["max_drawdown"] == pytest.approx(-0.01) and sc["exits_by_reason"] == {"stop": 1}
    assert sc["benchmark_return"] == pytest.approx(0.10) and sc["verdict"]["label"] == "too_early"

    base = {"trades": 40, "mean_return_pct": 0.02, "prob_edge_positive": 0.99, "benchmark": "SPY",
            "benchmark_return": 0.01, "return_on_equity": 0.08, "profit_factor": 1.8, "max_drawdown": -0.05}
    assert pe.verdict(base)["label"] == "promising"
    assert pe.verdict({**base, "mean_return_pct": -0.01})["label"] == "no_edge"
    assert pe.verdict({**base, "prob_edge_positive": 0.7})["label"] == "unconvincing"
    assert pe.verdict({**base, "benchmark_return": 0.20})["label"] == "unconvincing"


# --- live step, replay, API, alert ----------------------------------------

def _write_snap(out, snap):
    d = out / "screener"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{snap['date']}.json").write_text(json.dumps(snap))


def _cfg(tmp_path, rules=None):
    cfg = tmp_path / "config"
    cfg.mkdir(exist_ok=True)
    (cfg / "paper_rules.json").write_text(json.dumps(rules or {"risk_gate": {"enabled": False}}))
    return cfg / "tickers.json"


def test_live_step_plans_then_fills_on_the_next_run_and_never_uses_todays_bar(tmp_path):
    days = _days(4)
    out = tmp_path / "out"
    bars = _bars({"AAA": [FLAT] * 4, "SPY": [FLAT] * 4})
    sent = []
    _write_snap(out, _snap(days[1], [_row("AAA")], backfilled=False))     # generated 07:00 UTC on day1

    s1 = pe.run_daily_paper(_cfg(tmp_path), out, fetch_ohlc=lambda t, a, b: bars, notify=sent.append, today=days[1])
    assert [o["ticker"] for o in s1["pending"]] == ["AAA"] and not s1["positions"]
    assert s1["last_bar"] is None                                         # day1's own bar is not used
    assert "Planned buys" in sent[-1] and "AAA" in sent[-1] and "SIMULATION" in sent[-1]

    s2 = pe.run_daily_paper(_cfg(tmp_path), out, fetch_ohlc=lambda t, a, b: bars, notify=sent.append, today=days[2])
    assert [p["ticker"] for p in s2["positions"]] == ["AAA"] and not s2["pending"]
    assert s2["positions"][0]["entry_date"] == days[1].isoformat() and s2["last_bar"] == days[1].isoformat()
    assert s2["scorecard"]["bars"] == 1 and (out / "paper" / "state.json").is_file()

    # same day again: nothing is processed twice
    s3 = pe.run_daily_paper(_cfg(tmp_path), out, fetch_ohlc=lambda t, a, b: bars, notify=sent.append, today=days[2])
    assert len(s3["equity_curve"]) == 1 and len(s3["positions"]) == 1


def test_live_step_disabled_or_without_snapshots(tmp_path):
    out = tmp_path / "out"
    assert pe.run_daily_paper(_cfg(tmp_path), out, fetch_ohlc=lambda *a: pe.Bars(), notify=lambda m: None) is None
    _write_snap(out, _snap(D0, [_row("AAA")]))
    assert pe.run_daily_paper(_cfg(tmp_path, {"enabled": False}), out, fetch_ohlc=lambda *a: pe.Bars(),
                              notify=lambda m: None) is None


def test_replay_runs_a_window_and_takes_no_entries_after_it(tmp_path):
    days = _days(30)
    out = tmp_path / "out"
    climb = [(50 + i, 51 + i, 49.5 + i, 50.5 + i) for i in range(30)]
    bars = _bars({"AAA": climb, "BBB": [FLAT] * 30, "SPY": [FLAT] * 30})
    _write_snap(out, _snap(days[0], [_row("AAA")]))
    _write_snap(out, _snap(days[8], [_row("BBB")]))                        # outside the replay window
    rules = {"risk_gate": {"enabled": False}, "exit": {"max_holding_bars": 5}}
    state = pe.run_replay(_cfg(tmp_path, rules), out, days[0], days[3],
                          fetch_ohlc=lambda t, a, b: bars, today=days[29] + timedelta(days=3))
    assert state["mode"] == "replay" and state["replay"]["snapshots"] == 1
    assert [t["ticker"] for t in state["trades"]] == ["AAA"] and state["trades"][0]["reason"] == "time_exit"
    assert state["trades"][0]["net_pnl"] > 0 and not state["positions"]
    assert state["scorecard"]["verdict"]["label"] == "too_early" and state["caveats"]
    assert "Verdict: too_early" in pe.format_report(state)
    assert (out / "paper" / "replay-latest.json").is_file()
    empty = pe.run_replay(_cfg(tmp_path, rules), out, date(2020, 1, 1), date(2020, 1, 31),
                          fetch_ohlc=lambda t, a, b: bars)
    assert empty["replay"]["snapshots"] == 0 and empty["scorecard"]["trades"] == 0


def test_bars_from_download_handles_the_yfinance_layout():
    idx = pd.bdate_range("2026-06-01", periods=2)
    cols = pd.MultiIndex.from_product([["Open", "High", "Low", "Close", "Volume"], ["AAA", "BBB"]])
    raw = pd.DataFrame(np.arange(20, dtype=float).reshape(2, 10) + 1, index=idx, columns=cols)
    bars = pe.bars_from_download(raw, ["AAA", "BBB"])
    assert bars.get("BBB", date(2026, 6, 1), "open") == 2.0 and bars.get("AAA", date(2026, 6, 2), "close") == 17.0
    assert bars.get("ZZZ", date(2026, 6, 1), "open") is None and pe.bars_from_download(None, ["AAA"]).dates() == []
    assert bars.drop_from(date(2026, 6, 2)).dates() == [date(2026, 6, 1)]


def test_paper_api(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from app import main
    monkeypatch.setattr(main, "CORRELATION_OUTPUT_DIR", tmp_path)
    client = TestClient(main.app)
    assert client.get("/api/v1/paper").json() == {"available": False, "run": "live"}
    (tmp_path / "paper").mkdir()
    (tmp_path / "paper" / "state.json").write_text(json.dumps(
        {"equity": 1.0, "trades": [{"n": i} for i in range(250)], "decisions": [], "evaluated": ["x"]}))
    body = client.get("/api/v1/paper").json()
    assert body["available"] is True and len(body["trades"]) == 200 and body["trades_total"] == 250
    assert "evaluated" not in body
    (tmp_path / "paper" / "replay-latest.json").write_text("not json")
    assert client.get("/api/v1/paper?run=replay").json() == {"available": False, "run": "replay"}


def test_telegram_is_off_without_credentials_and_never_leaks_the_token(monkeypatch, caplog):
    monkeypatch.delenv("RISKSIM_TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("RISKSIM_TELEGRAM_CHAT_ID", raising=False)
    assert notify.send_telegram("hi") is False and notify.telegram_configured() is False

    monkeypatch.setenv("RISKSIM_TELEGRAM_BOT_TOKEN", "SECRET-TOKEN")
    monkeypatch.setenv("RISKSIM_TELEGRAM_CHAT_ID", "42")
    seen = {}

    class Resp:
        status = 200
        def __enter__(self): return self
        def __exit__(self, *a): return False

    def opener(req, timeout):
        seen["url"], seen["body"] = req.full_url, json.loads(req.data)
        return Resp()

    assert notify.send_telegram("x" * 5000, opener=opener) is True
    assert seen["url"].endswith("/botSECRET-TOKEN/sendMessage")
    assert seen["body"]["chat_id"] == "42" and len(seen["body"]["text"]) == notify.TELEGRAM_LIMIT

    def boom(req, timeout):
        raise OSError("network down https://api.telegram.org/botSECRET-TOKEN/sendMessage")

    with caplog.at_level("WARNING"):
        assert notify.send_telegram("hi", opener=boom) is False
    assert "SECRET-TOKEN" not in caplog.text
