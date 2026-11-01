"""app.validation — ported QuantJourney statistics checked against known
values. Pure numpy/math, fully offline; no scipy required (the normal
quantile falls back to Acklam's approximation when scipy is absent)."""
import math

import numpy as np
import pandas as pd
import pytest

import app.validation as val


def _phi(z):
    return 0.5 * math.erfc(-z / math.sqrt(2.0))


# ---------------------------------------------------------------------------
# normal helpers
# ---------------------------------------------------------------------------

def test_norm_helpers_match_closed_forms():
    assert val._norm_cdf(0.0) == pytest.approx(0.5)
    assert val._norm_cdf(1.959963984540054) == pytest.approx(0.975, abs=1e-9)
    assert val._norm_ppf(0.975) == pytest.approx(1.959963984540054, abs=1e-6)
    assert val._norm_ppf(0.5) == pytest.approx(0.0, abs=1e-9)
    for p in (0.001, 0.02, 0.3, 0.7, 0.99, 0.9999):
        assert val._norm_cdf(val._norm_ppf(p)) == pytest.approx(p, abs=1e-7)
    assert val._norm_ppf(0.0) == -math.inf and val._norm_ppf(1.0) == math.inf


# ---------------------------------------------------------------------------
# PSR / DSR
# ---------------------------------------------------------------------------

def test_psr_matches_normal_formula():
    # SR=0.1 per period over T=252, normal returns: z = 0.1*sqrt(251)/sqrt(1+0.5*0.01)
    z = 0.1 * math.sqrt(251.0) / math.sqrt(1.0 + 0.5 * 0.1 ** 2)
    assert val.probabilistic_sharpe(0.1, n_obs=252) == pytest.approx(_phi(z))
    # benchmark shifts the numerator
    z_b = (0.1 - 0.05) * math.sqrt(251.0) / math.sqrt(1.0 + 0.5 * 0.01)
    assert val.probabilistic_sharpe(0.1, benchmark_sr=0.05, n_obs=252) == pytest.approx(_phi(z_b))
    # too few observations -> nothing can be said
    assert val.probabilistic_sharpe(0.1, n_obs=1) == 0.0
    assert val.probabilistic_sharpe(float("nan"), n_obs=100) == 0.0


def test_psr_fat_tails_lower_probability():
    normal = val.probabilistic_sharpe(0.1, n_obs=252, kurtosis=3.0)
    fat = val.probabilistic_sharpe(0.1, n_obs=252, kurtosis=6.0)
    assert fat < normal
    # negative skew also lowers it, positive skew raises it
    assert val.probabilistic_sharpe(0.1, n_obs=252, skewness=-1.0) < normal
    assert val.probabilistic_sharpe(0.1, n_obs=252, skewness=1.0) > normal


def test_expected_max_sharpe_edges_and_growth():
    assert val.expected_max_sharpe(1.0, 1) == 0.0
    assert val.expected_max_sharpe(1.0, 0) == 0.0
    assert val.expected_max_sharpe(0.0, 50) == 0.0           # no dispersion -> no bias
    e10, e100 = val.expected_max_sharpe(1.0, 10), val.expected_max_sharpe(1.0, 100)
    assert 0 < e10 < e100
    # closed form check for N=10
    g = 0.5772156649015329
    z1, z2 = val._norm_ppf(1 - 1 / 10), val._norm_ppf(1 - 1 / (10 * math.e))
    assert e10 == pytest.approx((1 - g) * z1 + g * z2)
    assert val.expected_max_sharpe(0.5, 10) == pytest.approx(0.5 * e10)


def test_dsr_with_single_trial_equals_psr_and_decreases_with_n():
    trials = [0.05, 0.10, 0.15, 0.20]
    psr = val.probabilistic_sharpe(0.20, n_obs=252)
    assert val.deflated_sharpe([0.20], n_obs=252) == pytest.approx(psr)
    # effective_n_trials=1 -> no selection to deflate -> PSR
    assert val.deflated_sharpe(trials, 4, effective_n_trials=1, n_obs=252) == pytest.approx(psr)
    d4 = val.deflated_sharpe(trials, n_obs=252)
    d40 = val.deflated_sharpe(trials, 40, n_obs=252)
    d400 = val.deflated_sharpe(trials, 400, n_obs=252)
    assert psr > d4 > d40 > d400
    # fat tails lower the DSR too
    assert val.deflated_sharpe(trials, n_obs=252, kurtosis=6.0) < d4
    # observed defaults to the max trial
    assert d4 == pytest.approx(val.deflated_sharpe(trials, observed_sr=0.20, n_obs=252))
    # zero cross-trial variance -> plain PSR
    assert val.deflated_sharpe([0.2, 0.2, 0.2], n_obs=252) == pytest.approx(psr)
    assert val.deflated_sharpe([], n_obs=252) == 0.0


def test_dsr_validates_effective_trials():
    with pytest.raises(ValueError):
        val.deflated_sharpe([0.1, 0.2], 2, effective_n_trials=0.5, n_obs=100)
    with pytest.raises(ValueError):
        val.deflated_sharpe([0.1, 0.2], 2, effective_n_trials=3, n_obs=100)
    with pytest.raises(ValueError):
        val.deflated_sharpe([0.1], -1, n_obs=100)


def test_per_period_sharpe_known_values():
    r = np.array([0.01, 0.02, -0.01, 0.03, np.nan])
    sr, n, skew, kurt = val.per_period_sharpe(r)
    clean = r[:4]
    assert n == 4
    assert sr == pytest.approx(clean.mean() / clean.std(ddof=1))
    m, s0 = clean.mean(), clean.std(ddof=0)
    assert skew == pytest.approx(((clean - m) ** 3).mean() / s0 ** 3)
    assert kurt == pytest.approx(((clean - m) ** 4).mean() / s0 ** 4)
    # degenerate inputs
    assert math.isnan(val.per_period_sharpe([0.1])[0])
    assert math.isnan(val.per_period_sharpe([0.1, 0.1, 0.1])[0])
    assert val.per_period_sharpe([])[1] == 0


# ---------------------------------------------------------------------------
# overfit diagnostics
# ---------------------------------------------------------------------------

def test_overfit_ratio_edge_cases():
    assert val.overfit_ratio(1.5, 1.0) == pytest.approx(1.5)
    assert val.overfit_ratio(1.0, 0.0) == math.inf          # OOS <= 0, IS > 0
    assert val.overfit_ratio(1.0, -0.5) == math.inf
    assert val.overfit_ratio(-1.0, -0.5) == 0.0             # both <= 0 -> 0, NOT robust
    assert val.overfit_ratio(0.0, 0.0) == 0.0
    assert val.overfit_ratio(-0.5, 1.0) == pytest.approx(-0.5)   # negative, uninterpretable


def test_efficiency_and_aggregates():
    assert val.efficiency(0.10, 0.05) == pytest.approx(0.5)
    assert val.efficiency(0.0, 0.05) == 0.0
    assert val.efficiency(-0.1, 0.05) == 0.0
    assert val.aggregate_overfit_ratio([2.0, 1.0], [1.0, 0.5]) == pytest.approx(2.0)
    assert val.aggregate_efficiency([0.2, 0.1], [0.1, 0.05]) == pytest.approx(0.5)


def test_sharpe_decay_slope_on_linear_series():
    assert val.sharpe_decay([1.0, 0.9, 0.8, 0.7]) == pytest.approx(-0.1)
    assert val.sharpe_decay([0.0, 0.5, 1.0]) == pytest.approx(0.5)
    assert val.sharpe_decay([0.3, 0.3, 0.3]) == pytest.approx(0.0)
    assert val.sharpe_decay([1.0]) == 0.0
    assert val.sharpe_decay([]) == 0.0


# ---------------------------------------------------------------------------
# interpretation — gated on the aggregate OOS Sharpe
# ---------------------------------------------------------------------------

def test_interpret_thresholds():
    by = {v["metric"]: v for v in val.interpret({
        "composite_sharpe": 0.5, "overfit_ratio": 1.2, "efficiency": 0.8,
        "sharpe_decay": 0.0, "deflated_sharpe": 0.97, "pbo": 0.1, "n_folds": 8})}
    assert all(v["signal"] == "ok" for v in by.values())
    by = {v["metric"]: v for v in val.interpret({
        "composite_sharpe": 0.5, "overfit_ratio": 2.0, "efficiency": 0.5,
        "sharpe_decay": -0.03, "deflated_sharpe": 0.85, "pbo": 0.4})}
    assert all(v["signal"] == "caution" for v in by.values())
    by = {v["metric"]: v for v in val.interpret({
        "composite_sharpe": 0.5, "overfit_ratio": 3.0, "efficiency": 0.2,
        "sharpe_decay": -0.1, "deflated_sharpe": 0.5, "pbo": 0.8})}
    assert all(v["signal"] == "warning" for v in by.values())
    # None / NaN skipped; unknown keys ignored
    assert val.interpret({"overfit_ratio": None, "efficiency": float("nan"), "foo": 1}) == []


def test_interpret_gates_on_negative_oos_sharpe():
    # overfit_ratio(-1.2, -0.8) = 0.0 would otherwise look "ok"; a rising slope
    # on a losing strategy would otherwise look "stable"
    out = {v["metric"]: v for v in val.interpret({
        "composite_sharpe": -0.4, "overfit_ratio": 0.0, "sharpe_decay": 0.5,
        "efficiency": 0.9, "n_folds": 3})}
    assert out["overfit_ratio"]["signal"] == "warning"
    assert "loses out-of-sample" in out["overfit_ratio"]["note"]
    assert out["sharpe_decay"]["signal"] == "warning"
    assert "low fold count" in out["sharpe_decay"]["note"]
    assert out["efficiency"]["signal"] == "ok"               # not gated in the source
    # the gate also reads the alternative key
    out2 = {v["metric"]: v for v in val.interpret({"oos_sharpe": 0.0, "overfit_ratio": 1.0})}
    assert out2["overfit_ratio"]["signal"] == "warning"
    # negative ratio with a positive OOS Sharpe is "caution", never ok
    out3 = {v["metric"]: v for v in val.interpret({"composite_sharpe": 0.3, "overfit_ratio": -0.5})}
    assert out3["overfit_ratio"]["signal"] == "caution"


# ---------------------------------------------------------------------------
# rank-logit PBO
# ---------------------------------------------------------------------------

def test_rank_logit_and_failure_rate():
    # best of 4 -> rank 4, omega = 4/5 -> logit ln(4)
    assert val.selected_trial_rank_logit(4.0, [1.0, 2.0, 3.0, 4.0]) == pytest.approx(math.log(4.0))
    # worst of 4 -> rank 1, omega = 1/5 -> -ln(4)
    assert val.selected_trial_rank_logit(1.0, [1.0, 2.0, 3.0, 4.0]) == pytest.approx(-math.log(4.0))
    # ties take the average rank; all equal -> middle -> logit 0
    assert val.selected_trial_rank_logit(2.0, [2.0, 2.0, 2.0]) == pytest.approx(0.0)
    assert val.selected_trial_rank_logit(1.0, [1.0]) is None
    assert val.selected_trial_rank_logit(float("nan"), [1.0, 2.0]) is None
    assert val.rank_failure_rate([1.0, -1.0, 0.0, None, float("nan")]) == pytest.approx(2 / 3)
    assert math.isnan(val.rank_failure_rate([]))


def test_pbo_zero_when_ranks_agree_one_when_inverted():
    is_m = np.array([[0.1, 0.2, 0.3, 0.4],
                     [0.4, 0.3, 0.2, 0.1],
                     [0.2, 0.4, 0.1, 0.3]])
    assert val.probability_of_backtest_overfitting(is_m, is_m) == 0.0          # agree
    assert val.probability_of_backtest_overfitting(is_m, -is_m) == 1.0         # inverted
    # mixed: split 0 agrees, split 1 inverted -> 0.5
    oos = np.vstack([is_m[0], -is_m[1]])
    assert val.probability_of_backtest_overfitting(is_m[:2], oos) == pytest.approx(0.5)
    # NaN handling: an all-NaN IS row and a NaN OOS value for the IS winner are skipped
    is_nan = np.array([[np.nan, np.nan], [0.1, 0.5]])
    oos_nan = np.array([[0.1, 0.2], [0.3, np.nan]])
    assert math.isnan(val.probability_of_backtest_overfitting(is_nan, oos_nan))
    with pytest.raises(ValueError):
        val.probability_of_backtest_overfitting(is_m, is_m[:2])


# ---------------------------------------------------------------------------
# purge + folds (trading-bar counts)
# ---------------------------------------------------------------------------

def test_purge_removes_exactly_max_of_purge_and_holding():
    dates = pd.bdate_range("2026-01-01", periods=30)
    is_start, is_end, oos_start = dates[0], dates[19], dates[20]
    eff, p0, p1 = val.compute_pre_oos_purge(is_end, oos_start, 3, 0.0, dates, is_start,
                                            max_holding_period_days=5)
    assert eff == dates[14]                      # 20 IS bars minus max(3,5)=5 -> last kept = idx 14
    assert p0 == dates[15] and p1 == dates[19]   # purge = [15..19], ends the bar before OOS
    eff2, _, _ = val.compute_pre_oos_purge(is_end, oos_start, 7, 0.0, dates, is_start,
                                           max_holding_period_days=5)
    assert eff2 == dates[12]                     # max(7,5)=7
    # no purge -> IS intact, bounds None (not a spurious one-bar window)
    assert val.compute_pre_oos_purge(is_end, oos_start, 0, 0.0, dates, is_start) == (dates[19], None, None)
    # purge >= IS length collapses to the first bar — never an empty IS
    eff3, p3, _ = val.compute_pre_oos_purge(is_end, oos_start, 50, 0.0, dates, is_start)
    assert eff3 == dates[0] and p3 == dates[0]
    # pct extension adds int(pct * is_len) bars
    eff4, _, _ = val.compute_pre_oos_purge(is_end, oos_start, 2, 0.10, dates, is_start)
    assert eff4 == dates[15]                     # 2 + int(0.1*20)=2 -> remove 4


def test_rolling_folds_geometry_and_purge():
    dates = pd.bdate_range("2026-01-01", periods=40)
    folds = val.rolling_folds(dates, train_days=12, test_days=6, step_days=6,
                              purge_days=2, max_holding=4)
    assert [f["fold_id"] for f in folds] == list(range(len(folds)))
    assert len(folds) == (40 - 12 + 5) // 6      # OOS starts at 12,18,24,30,36 -> 5 folds
    for f in folds:
        pos = {k: dates.get_loc(f[k]) for k in ("is_start", "is_end", "is_end_raw",
                                                "oos_start", "oos_end", "purge_start", "purge_end")}
        assert pos["is_end_raw"] - pos["is_start"] + 1 == 12           # fixed-width IS
        assert pos["oos_start"] == pos["is_end_raw"] + 1               # OOS right after raw IS
        assert pos["purge_end"] == pos["oos_start"] - 1
        assert pos["is_end"] == pos["is_end_raw"] - 4                  # max(2,4) bars purged
        assert pos["purge_start"] == pos["is_end"] + 1
        assert pos["is_end"] >= pos["is_start"]                        # never empty
        assert f["scheme"] == "rolling"
    # OOS windows tile without overlap and in order
    for a, b in zip(folds, folds[1:]):
        assert b["oos_start"] > a["oos_end"]
        assert dates.get_loc(b["oos_start"]) == dates.get_loc(a["oos_start"]) + 6
    # the last OOS window is truncated to the data end
    assert folds[-1]["oos_end"] == dates[-1]
    assert dates.get_loc(folds[-1]["oos_start"]) == 36
    # no IS trade is still open at OOS start: a trade entered on the last kept IS
    # bar and held max_holding bars exits on or before the purge end
    last_is = dates.get_loc(folds[0]["is_end"])
    assert last_is + 4 <= dates.get_loc(folds[0]["purge_end"])


def test_expanding_folds_grow_from_first_bar():
    dates = pd.bdate_range("2026-01-01", periods=30)
    folds = val.expanding_folds(dates, train_days=10, test_days=5, purge_days=2)
    assert len(folds) == 4
    assert all(f["is_start"] == dates[0] for f in folds)
    raw_lengths = [dates.get_loc(f["is_end_raw"]) + 1 for f in folds]
    assert raw_lengths == [10, 15, 20, 25]
    assert all(dates.get_loc(f["is_end"]) == dates.get_loc(f["is_end_raw"]) - 2 for f in folds)
    # step defaults to test_days; too little history -> no folds, not an error
    assert val.rolling_folds(dates, train_days=40, test_days=5) == []
    with pytest.raises(ValueError):
        val.rolling_folds(dates, train_days=0, test_days=5)


# ---------------------------------------------------------------------------
# slippage models
# ---------------------------------------------------------------------------

def test_fixed_bps_slippage_symmetric():
    m = val.FixedBpsSlippage(bps=10.0)
    assert m.compute(100.0, 1, val.BUY) == pytest.approx(100.10)
    assert m.compute(100.0, 1, val.SELL) == pytest.approx(99.90)
    with pytest.raises(ValueError):
        m.compute(100.0, 1, "hold")


def test_volatility_slippage_uses_bar_range():
    bar = val.Bar(open=100.0, high=104.0, low=98.0, close=100.0, volume=1e6)   # range 6%
    m = val.VolatilitySlippage(vol_factor=0.1)
    assert m.compute(50.0, 1, val.BUY, bar) == pytest.approx(50.0 * (1 + 0.1 * 0.06))
    assert m.compute(50.0, 1, val.SELL, bar) == pytest.approx(50.0 * (1 - 0.1 * 0.06))
    # the spread scales with the bar's range, not the fill price's own bar
    wide = val.Bar(100.0, 110.0, 90.0, 100.0, 1e6)
    assert m.compute(50.0, 1, val.BUY, wide) - 50.0 == pytest.approx(
        (m.compute(50.0, 1, val.BUY, bar) - 50.0) * (0.20 / 0.06))
    # degenerate bar -> unchanged
    assert m.compute(50.0, 1, val.BUY, val.Bar(0, 0, 0, 0.0, 0)) == 50.0
    assert m.compute(50.0, 1, val.BUY, val.Bar(1, np.nan, 1, 1.0, 1)) == 50.0


def test_market_impact_sqrt_participation():
    m = val.MarketImpactSlippage(sigma_daily=0.02, adv=1_000_000.0, eta=0.1)
    one = m.compute(100.0, 10_000, val.BUY) - 100.0          # participation 1%
    four = m.compute(100.0, 40_000, val.BUY) - 100.0         # participation 4% -> 2x
    assert one == pytest.approx(100.0 * 0.1 * 0.02 * math.sqrt(0.01))
    assert four == pytest.approx(2.0 * one)
    assert 100.0 - m.compute(100.0, 10_000, val.SELL) == pytest.approx(one)
    # proportional to sigma and eta
    assert (val.MarketImpactSlippage(0.04, 1e6, 0.1).compute(100.0, 10_000, val.BUY) - 100.0
            == pytest.approx(2.0 * one))
    assert (val.MarketImpactSlippage(0.02, 1e6, 0.2).compute(100.0, 10_000, val.BUY) - 100.0
            == pytest.approx(2.0 * one))


# ---------------------------------------------------------------------------
# review checklist
# ---------------------------------------------------------------------------

def _good_report():
    return {
        "params": {"costs_bps": [5.0, 10.0], "holdings": [1, 5, 10]},
        "benchmark_spy": {"available": True},
        "per_holding": {"10": {"0bps": {}, "5bps": {}, "vol_slip": {}, "impact_100k": {}}},
        "grid": [],
        "selection_bias": {"n_trials": 42},
        "walk_forward": {"purge_days": 10, "folds": [{"oos_n": 20}, {"oos_n": 15}]},
    }


def test_review_checklist_constant_covers_the_reviewer_sections():
    text = " ".join(val.REVIEW_CHECKLIST)
    for key in ("LOOK-AHEAD", "WARM-UP", "MISSING BARS", "BENCHMARK", "EXPOSURE",
                "COSTS > 0", "SLIPPAGE", "N_TRIALS", "PURGE", "OOS SAMPLE", "MODE FIT"):
        assert key in text


def test_review_report_flags_missing_pieces():
    assert val.review_report(_good_report()) == []
    no_costs = _good_report()
    no_costs["params"]["costs_bps"] = [0.0]
    unmet = val.review_report(no_costs)
    assert len(unmet) == 1 and unmet[0].startswith("COSTS > 0")
    bad = _good_report()
    bad["benchmark_spy"] = {"available": False}
    del bad["per_holding"]["10"]["vol_slip"]
    del bad["selection_bias"]
    bad["walk_forward"]["purge_days"] = 3                 # shorter than the longest holding
    bad["walk_forward"]["folds"] = [{"oos_n": 4}]
    keys = [u.split(":")[0] for u in val.review_report(bad)]
    assert keys == ["BENCHMARK", "SLIPPAGE MODELS", "N_TRIALS RECORDED",
                    "PURGE APPLIED", "OOS SAMPLE"]
    # no grid at all -> selection bias unquantified; no folds -> purge unmet, OOS from legacy split
    legacy = _good_report()
    del legacy["grid"], legacy["selection_bias"]
    legacy["walk_forward"] = None
    legacy["train_val_oos"] = {"segments": {"oos": {"10": {"n_trades": 50}}}}
    keys = [u.split(":")[0] for u in val.review_report(legacy)]
    assert keys == ["N_TRIALS RECORDED", "PURGE APPLIED"]
