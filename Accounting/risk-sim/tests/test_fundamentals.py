"""Fundamentals block (EPS, growth, annual income change, last surprise):
pure maths, cache behaviour and the run_screen wiring. Fully offline."""
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pandas as pd
import pytest

from app import momentum_screener as ms


def _raw(**over):
    raw = {
        "eps_ttm": 4.0, "eps_forward": 5.0, "pe_trailing": 25.0, "pe_forward": 20.0,
        "net_margin": None, "currency": "USD",
        "quarterly": [
            {"period": "2026-09-30", "revenue": 130.0, "net_income": 26.0, "eps": 1.30},
            {"period": "2026-06-30", "revenue": 120.0, "net_income": 22.0, "eps": 1.10},
            {"period": "2026-03-31", "revenue": 110.0, "net_income": 18.0, "eps": 0.90},
            {"period": "2025-12-31", "revenue": 105.0, "net_income": 14.0, "eps": 0.70},
            {"period": "2025-09-30", "revenue": 100.0, "net_income": 20.0, "eps": 1.00},
        ],
        "annual": [
            {"period": "2025-12-31", "revenue": 400.0, "net_income": 60.0, "eps": 3.0},
            {"period": "2024-12-31", "revenue": 320.0, "net_income": 40.0, "eps": 2.0},
        ],
        "last_report": {"date": "2026-10-28", "eps_estimate": 1.2, "eps_reported": 1.3, "surprise_pct": 8.33},
    }
    raw.update(over)
    return raw


@pytest.mark.parametrize("new, old, value, label", [
    (1.3, 1.0, 0.3, "growth"),
    (0.8, 1.0, -0.2, "decline"),
    (1.0, 1.0, 0.0, "flat"),
    (0.5, -0.2, None, "turned_profitable"),
    (-0.5, 0.2, None, "turned_loss"),
    (-0.1, -0.4, None, "loss_narrowing"),
    (-0.9, -0.4, None, "loss_widening"),
    (0.5, 0.0, None, "turned_profitable"),
    (None, 1.0, None, None),
    (float("nan"), 1.0, None, None),
])
def test_signed_change(new, old, value, label):
    out = ms.signed_change(new, old)
    assert out["label"] == label
    assert out["value"] == (pytest.approx(value) if value is not None else None)


def test_build_fundamentals_growing_company():
    f = ms.build_fundamentals(_raw())
    assert f["available"] is True and f["profitable"] is True
    assert f["eps_ttm"] == 4.0
    assert f["quarter"] == "2026-09-30" and f["quarter_compared"] == "2025-09-30"
    assert f["eps_growth_yoy"] == {"value": pytest.approx(0.3), "label": "growth"}
    assert f["revenue_growth_yoy"] == pytest.approx(0.3)
    assert f["net_income_annual"] == 60.0
    assert f["net_income_change_annual"] == {"value": pytest.approx(0.5), "label": "growth"}
    assert f["revenue_growth_annual"] == pytest.approx(0.25)
    assert f["net_margin"] == pytest.approx(0.15)          # derived: 60 / 400
    assert f["last_report"]["surprise"] == pytest.approx(0.0833)
    assert f["earnings_backed"] is True


def test_build_fundamentals_loss_maker_uses_labels_not_percentages():
    raw = _raw(eps_ttm=None)
    for q, eps, ni in zip(raw["quarterly"], (-0.2, -0.3, -0.4, -0.5, -0.6), (-4, -6, -8, -10, -12)):
        q["eps"], q["net_income"] = eps, ni
    raw["annual"][0]["net_income"], raw["annual"][1]["net_income"] = -30.0, -50.0
    f = ms.build_fundamentals(raw)
    assert f["eps_ttm"] == pytest.approx(-1.4)             # summed from four quarters
    assert f["profitable"] is False
    assert f["eps_growth_yoy"] == {"value": None, "label": "loss_narrowing"}
    assert f["net_income_change_annual"] == {"value": None, "label": "loss_narrowing"}
    assert f["earnings_backed"] is False                   # revenue grew, EPS still a loss


def test_build_fundamentals_needs_a_year_old_quarter():
    raw = _raw()
    raw["quarterly"] = raw["quarterly"][:4]                # Yahoo served only four quarters
    f = ms.build_fundamentals(raw)
    assert f["quarter_compared"] is None
    assert f["eps_growth_yoy"] == {"value": None, "label": None}
    assert f["revenue_growth_yoy"] is None and f["earnings_backed"] is None
    assert f["net_income_change_annual"]["label"] == "growth"   # annual part still works


def test_build_fundamentals_surprise_from_estimate_and_garbage_input():
    raw = _raw()
    raw["last_report"] = {"date": "2026-10-28", "eps_estimate": 1.0, "eps_reported": 1.5, "surprise_pct": None}
    assert ms.build_fundamentals(raw)["last_report"]["surprise"] == pytest.approx(0.5)
    assert ms.build_fundamentals(None) == {"available": False, "reason": "not_available"}
    empty = ms.build_fundamentals({"quarterly": "x", "annual": [{"period": "nope"}], "eps_ttm": "abc"})
    assert empty == {"available": False, "reason": "no_data_from_source"}


def test_earnings_backed_confirmation():
    assert "earnings_backed" in ms.confirmations_for({"fundamentals": {"earnings_backed": True}})
    assert "earnings_backed" not in ms.confirmations_for({"fundamentals": {"earnings_backed": False}})
    assert "earnings_backed" not in ms.confirmations_for({})


def test_fundamentals_ttl_refreshes_after_a_new_report():
    today = date(2026, 11, 4)
    cache = {"AAA": {"fetched": "2026-11-01", "raw": {"last_report": {"date": "2026-07-30"}}}}
    reported_yesterday = {"days_since_earnings": 1}
    assert ms.fundamentals_ttl(cache, "AAA", reported_yesterday, today) == 0
    cache["AAA"]["raw"]["last_report"]["date"] = "2026-11-03"
    assert ms.fundamentals_ttl(cache, "AAA", reported_yesterday, today) == ms.FUNDAMENTALS_CACHE_TTL_DAYS
    # an old report, an unknown catalyst and an uncached ticker keep the normal TTL
    assert ms.fundamentals_ttl(cache, "AAA", {"days_since_earnings": 40}, today) == ms.FUNDAMENTALS_CACHE_TTL_DAYS
    assert ms.fundamentals_ttl(cache, "AAA", {}, today) == ms.FUNDAMENTALS_CACHE_TTL_DAYS
    assert ms.fundamentals_ttl(cache, "ZZZ", reported_yesterday, today) == ms.FUNDAMENTALS_CACHE_TTL_DAYS


def test_statement_periods_reads_a_yfinance_shaped_frame():
    cols = [pd.Timestamp("2026-09-30"), pd.Timestamp("2025-09-30")]
    frame = pd.DataFrame({cols[0]: [130.0, 26.0, 1.3], cols[1]: [100.0, 20.0, np.nan]},
                         index=["Total Revenue", "Net Income", "Diluted EPS"])
    rows = ms._periods(ms._statement_periods(frame))
    assert rows[0] == {"period": "2026-09-30", "revenue": 130.0, "net_income": 26.0, "eps": 1.3}
    assert rows[1]["eps"] is None
    assert ms._statement_periods(None) == [] and ms._statement_periods(pd.DataFrame()) == []


def _winner_frame(end: date):
    """One long-term winner (steady compounding climb, about +140% over 270 days) on business days up to `end`."""
    idx = pd.bdate_range(end=pd.Timestamp(end), periods=420)
    close = pd.Series(np.geomspace(8.0, 60.0, len(idx)), index=idx)
    spy = pd.Series(np.linspace(400.0, 420.0, len(idx)), index=idx)
    closes = pd.DataFrame({"WIN": close, "SPY": spy, "QQQ": spy})
    volumes = pd.DataFrame({c: pd.Series(5_000_000.0, index=idx) for c in closes.columns})
    return closes, volumes


def _screen(**kw):
    today = datetime.now(timezone.utc).date()
    return ms.run_screen(ms.load_screener_config({}), {"name": "u", "tickers": ["WIN"]},
                         history=_winner_frame(today), fetch_market_cap=lambda t: 5e9, **kw)


def _rows(doc):
    return [r for rows in doc["buckets"].values() for r in rows if r["ticker"] == "WIN"]


def test_run_screen_attaches_fundamentals_and_fills_the_cache():
    calls, cache = [], {}

    def fetch(t):
        calls.append(t)
        return _raw()

    doc = _screen(fetch_fundamentals=fetch, fundamentals_cache=cache)
    rows = _rows(doc)
    assert rows, "the fixture must land WIN in at least one bucket"
    assert calls == ["WIN"]                                  # once, even across buckets
    for r in rows:
        assert r["fundamentals"]["eps_growth_yoy"]["label"] == "growth"
        assert "earnings_backed" in r["confirmations"]
    assert cache["WIN"]["raw"]["quarterly"][0]["period"] == "2026-09-30"
    assert "fundamentals" in doc["analytics"]

    # second run inside the TTL reads the cache and does not fetch again
    doc2 = _screen(fetch_fundamentals=fetch, fundamentals_cache=cache)
    assert calls == ["WIN"] and _rows(doc2)[0]["fundamentals"]["available"] is True


def test_run_screen_score_and_queue_do_not_depend_on_fundamentals():
    with_f = _rows(_screen(fetch_fundamentals=lambda t: _raw(), fundamentals_cache={}))[0]
    without = _rows(_screen())[0]
    assert without["fundamentals"] == {"available": False, "reason": "not_available"}
    assert with_f["score"] == without["score"] and with_f["queue"] == without["queue"]


def test_run_screen_survives_a_failing_fetch_and_skips_replays():
    def boom(t):
        raise RuntimeError("yahoo down")

    assert _rows(_screen(fetch_fundamentals=boom))[0]["fundamentals"]["available"] is False

    asof = datetime.now(timezone.utc).date() - timedelta(days=30)
    called = []
    doc = ms.run_screen(ms.load_screener_config({}), {"name": "u", "tickers": ["WIN"]},
                        history=_winner_frame(datetime.now(timezone.utc).date()),
                        fetch_market_cap=lambda t: 5e9, asof=asof,
                        fetch_fundamentals=lambda t: called.append(t) or _raw(),
                        fundamentals_cache={"WIN": {"fetched": "2026-01-01", "raw": _raw()}})
    assert called == []
    for r in _rows(doc):
        assert r["fundamentals"] == {"available": False, "reason": "not_attached_to_replays"}


# --- point-in-time fundamentals for past snapshots ---------------------------

from datetime import date as _date            # noqa: E402
import json as _json                           # noqa: E402

from app import momentum_screener as _ms       # noqa: E402

_PIT_RAW = {
    "currency": "USD",
    # published dates and the EPS in each release, newest first
    "reports": [
        {"date": "2026-11-24", "eps_estimate": 6.59, "eps_reported": 9.45, "surprise_pct": 43.46},
        {"date": "2026-09-01", "eps_estimate": 4.92, "eps_reported": 7.04, "surprise_pct": 43.14},
        {"date": "2026-05-28", "eps_estimate": 2.97, "eps_reported": 4.86, "surprise_pct": 63.82},
        {"date": "2026-02-26", "eps_estimate": 3.51, "eps_reported": 3.89, "surprise_pct": 10.74},
        {"date": "2025-11-25", "eps_estimate": 2.48, "eps_reported": 2.59, "surprise_pct": 4.55},
        {"date": "2025-08-28", "eps_estimate": 2.29, "eps_reported": 2.32, "surprise_pct": 1.24},
        {"date": "2025-05-29", "eps_estimate": 1.69, "eps_reported": 1.55, "surprise_pct": -8.38},
        {"date": "2025-02-27", "eps_estimate": 2.52, "eps_reported": 2.68, "surprise_pct": 6.42},
        {"date": "2024-11-26", "eps_estimate": 2.06, "eps_reported": 2.15, "surprise_pct": 4.25},
    ],
    "quarterly": [
        {"period": "2026-07-31", "revenue": 46971e6, "net_income": 4133e6},
        {"period": "2026-04-30", "revenue": 43842e6, "net_income": 3438e6},
        {"period": "2026-01-31", "revenue": 33379e6, "net_income": 2259e6},
        {"period": "2025-10-31", "revenue": 27005e6, "net_income": 1548e6},
        {"period": "2025-07-31", "revenue": 29776e6, "net_income": 1164e6},
    ],
    "annual": [
        {"period": "2026-01-31", "revenue": 120e9, "net_income": 5936e6},
        {"period": "2025-01-31", "revenue": 96e9, "net_income": 4592e6},
        {"period": "2024-01-31", "revenue": 88e9, "net_income": 3388e6},
    ],
}


def test_asof_uses_only_reports_published_before_the_date():
    # the day of the 1 Sep report itself: that report is NOT known yet
    f = _ms.fundamentals_asof(_PIT_RAW, _date(2026, 9, 1), price=120.0)
    assert f["available"] and f["point_in_time"] and f["as_of"] == "2026-09-01"
    assert f["last_report"]["date"] == "2026-05-28" and f["eps_latest_quarter"] == 4.86
    assert f["eps_ttm"] == round(4.86 + 3.89 + 2.59 + 2.32, 4)
    assert f["eps_growth_yoy"] == {"value": round(4.86 / 1.55 - 1, 4), "label": "growth"}
    assert f["pe_trailing"] == round(120.0 / (4.86 + 3.89 + 2.59 + 2.32), 2)
    assert f["eps_forward"] is None and f["pe_forward"] is None        # never point-in-time
    # the July quarter was published on 1 Sep -> not usable; April quarter is, but its
    # year-ago quarter is older than what the source serves -> no revenue comparison
    assert f["quarter"] == "2026-04-30" and f["revenue_growth_yoy"] is None
    assert f["earnings_backed"] is None

    nxt = _ms.fundamentals_asof(_PIT_RAW, _date(2026, 9, 2), price=120.0)
    assert nxt["last_report"]["date"] == "2026-09-01" and nxt["quarter"] == "2026-07-31"
    assert nxt["revenue_growth_yoy"] == round(46971 / 29776 - 1, 4) and nxt["earnings_backed"] is True
    # the fiscal year to Jan 2026 was published on 26 Feb 2026
    assert nxt["fiscal_year"] == "2026-01-31" and nxt["net_income_change_annual"]["label"] == "growth"


def test_asof_far_back_keeps_eps_but_has_no_revenue_and_never_looks_ahead():
    f = _ms.fundamentals_asof(_PIT_RAW, _date(2025, 6, 2))
    assert f["last_report"]["date"] == "2025-05-29" and f["eps_latest_quarter"] == 1.55
    assert f["eps_ttm"] is None                         # only 3 reports known: no trailing year
    assert f["revenue_growth_yoy"] is None and f["quarter"] is None
    assert f["fiscal_year"] == "2025-01-31"             # published 27 Feb 2025
    # Nov 2024: no report is out yet, but the fiscal year to Jan 2024 is (assumed 90-day lag)
    assert _ms.fundamentals_asof(_PIT_RAW, _date(2024, 11, 26))["fiscal_year"] == "2024-01-31"
    before_anything = _ms.fundamentals_asof(_PIT_RAW, _date(2024, 3, 1))
    assert before_anything == {"available": False, "reason": "no_history_before_date"}
    assert _ms.fundamentals_asof(None, _date(2026, 1, 1))["available"] is False


def test_statement_without_a_report_date_waits_for_the_assumed_lag():
    raw = {"quarterly": [{"period": "2026-03-31", "revenue": 12.0, "net_income": 2.0},
                         {"period": "2025-03-31", "revenue": 10.0, "net_income": 1.0}], "reports": []}
    early = _ms.fundamentals_asof(raw, _date(2026, 6, 1))        # 62 days after the quarter: too early
    assert not early.get("quarter") or early["quarter"] == "2025-03-31"
    late = _ms.fundamentals_asof(raw, _date(2026, 6, 20))        # 81 days: past the assumed 75
    assert late["quarter"] == "2026-03-31" and late["revenue_growth_yoy"] == 0.2


def test_attach_fills_stored_snapshots_without_touching_anything_else(tmp_path):
    sdir = tmp_path / "screener"
    sdir.mkdir()
    live = {"available": True, "eps_ttm": 1.0}
    for day, extra in (("2026-06-01", {}), ("2026-09-02", {"fundamentals": live})):
        doc = {"date": day, "regime": {"label": "neutral"}, "buckets": {"long_term_winners": [
            {"ticker": "DELL", "price": 120.0, "score": {"total": 80}, "confirmations": ["rs_positive"], **extra},
            {"ticker": "GONE", "price": 5.0, "score": {"total": 60}}]}}
        (sdir / f"{day}.json").write_text(_json.dumps(doc))
    (sdir / "notes.json").write_text("{}")                # not a dated snapshot
    calls = []

    def fetch(t):
        calls.append(t)
        return _PIT_RAW if t == "DELL" else None

    stats = _ms.attach_fundamentals(tmp_path, _date(2026, 1, 1), _date(2026, 12, 31), fetch=fetch,
                                    today=_date(2026, 12, 9))
    assert sorted(calls) == ["DELL", "GONE"]             # one fetch per ticker, failures not retried
    assert stats["snapshots"] == 2 and stats["tickers_fetched"] == 1 and stats["tickers_failed"] == 1
    june = _json.loads((sdir / "2026-06-01.json").read_text())
    row = june["buckets"]["long_term_winners"][0]
    assert row["fundamentals"]["last_report"]["date"] == "2026-05-28" and row["score"] == {"total": 80}
    assert june["buckets"]["long_term_winners"][1]["fundamentals"]["available"] is False
    assert june["fundamentals_attached"]["mode"] == "point_in_time" and june["regime"] == {"label": "neutral"}
    sept = _json.loads((sdir / "2026-09-02.json").read_text())
    assert sept["buckets"]["long_term_winners"][0]["fundamentals"] == live          # live figures kept

    # a second run reads the cache: no new fetch for DELL; --force recomputes the live row too
    calls.clear()
    _ms.attach_fundamentals(tmp_path, _date(2026, 1, 1), _date(2026, 12, 31), fetch=fetch,
                            force=True, today=_date(2026, 12, 10))
    assert "DELL" not in calls
    sept = _json.loads((sdir / "2026-09-02.json").read_text())
    f = sept["buckets"]["long_term_winners"][0]
    assert f["fundamentals"]["earnings_backed"] is True and "earnings_backed" in f["confirmations"]
