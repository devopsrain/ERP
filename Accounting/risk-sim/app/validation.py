"""
Validation statistics for the momentum-screen backtest (app/backtest.py).

Adapted from quantjourney-bt 0.12.5 (Apache-2.0) for risk-sim.
Copyright (c) 2026 QuantJourney.
Licensed under the Apache License 2.0.
Original modules: backtester/walkforward/statistics/{deflated_sharpe,overfit,
pbo,aggregation,interpretation}.py, backtester/walkforward/folds/{purge,
rolling,expanding,base}.py, backtester/execution/slippage.py and
skills/qj-strategy-reviewer/SKILL.md. See NOTICE at the repository root.

What is ported (pure functions, numpy + math only; scipy is used for the
normal quantile when it happens to be installed, otherwise an Acklam
rational approximation — scipy is NOT a dependency of this service):

  * Probabilistic / Deflated Sharpe ratio (Bailey & López de Prado 2014)
    with the Euler–Mascheroni expected-maximum correction for N trials.
  * Overfit ratio, efficiency, Sharpe decay + fold aggregates, and the
    traffic-light interpretation table (ok / caution / warning), gated on
    the aggregate OOS Sharpe so a losing strategy is never "robust".
  * Rank-logit probability of backtest overfitting (Bailey, Borwein, López
    de Prado & Zhu 2017) on a [splits x trials] IS/OOS objective matrix.
  * Pre-OOS purge and rolling / expanding fold generators in TRADING-BAR
    counts (our data is daily bars; the month-based source scheme is
    adapted to bar counts, purge semantics kept).
  * Fixed-bps / volatility / market-impact slippage models.
  * The strategy-reviewer checklist, reworded for a signal study, plus a
    mechanical `review_report` over a backtest report dict.

UNITS — read this before quoting a DSR: every Sharpe passed to
`probabilistic_sharpe` / `deflated_sharpe` must be expressed PER
OBSERVATION of the T returns behind it. In the signal study the
observations are TRADES (per-trade mean / std of the H-day return, T =
number of trades), not days and not years. Feeding an annualized Sharpe
with a per-trade T massively overstates significance.
"""
from __future__ import annotations

import math
from collections import namedtuple
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd

# Euler–Mascheroni constant
_GAMMA = 0.5772156649015329


# ---------------------------------------------------------------------------
# Standard normal helpers (scipy optional — not in requirements.txt)
# ---------------------------------------------------------------------------

def _norm_cdf(z: float) -> float:
    """Phi(z) via the complementary error function (exact to double precision)."""
    return 0.5 * math.erfc(-z / math.sqrt(2.0))


def _norm_ppf(p: float) -> float:
    """Phi^-¹(p). scipy.stats.norm.ppf when available, else Acklam's rational
    approximation (relative error ~1e-9) — good enough for E[max SR]."""
    if not 0.0 < p < 1.0:
        if p <= 0.0:
            return -math.inf
        return math.inf
    try:
        from scipy.stats import norm  # optional accelerator, same result to ~1e-9
        return float(norm.ppf(p))
    except Exception:  # noqa: BLE001 — scipy absent or broken: fall through
        pass
    a = (-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02,
         1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00)
    b = (-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02,
         6.680131188771972e+01, -1.328068155288572e+01)
    c = (-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00,
         -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00)
    d = (7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00,
         3.754408661907416e+00)
    plow, phigh = 0.02425, 1.0 - 0.02425
    if p < plow:
        q = math.sqrt(-2.0 * math.log(p))
        return ((((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5])
                / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0))
    if p > phigh:
        q = math.sqrt(-2.0 * math.log(1.0 - p))
        return -((((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5])
                 / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0))
    q = p - 0.5
    r = q * q
    return ((((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q
            / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1.0))


# ---------------------------------------------------------------------------
# Probabilistic / Deflated Sharpe (deflated_sharpe.py)
# ---------------------------------------------------------------------------

def expected_max_sharpe(sr_std: float, n_trials: float) -> float:
    """E[max SR] under the null for `n_trials` effectively independent
    trials whose Sharpes have cross-sectional std `sr_std`:

        E[max SR] ~= sqrtV[SR] · ((1 - gamma)·Phi^-¹(1 - 1/N) + gamma·Phi^-¹(1 - 1/(N·e)))

    (Bailey & López de Prado 2014, Euler–Mascheroni approximation).
    0.0 when N <= 1 — a single trial has no selection bias to correct."""
    if not math.isfinite(n_trials) or n_trials <= 1:
        return 0.0
    z1 = _norm_ppf(1.0 - 1.0 / n_trials)
    z2 = _norm_ppf(1.0 - 1.0 / (n_trials * math.e))
    return sr_std * ((1.0 - _GAMMA) * z1 + _GAMMA * z2)


def probabilistic_sharpe(observed_sr: float, *, benchmark_sr: float = 0.0,
                         n_obs: int, skewness: float = 0.0,
                         kurtosis: float = 3.0) -> float:
    """Probabilistic Sharpe Ratio — P[true SR > benchmark_sr].

        PSR = Phi[ (SR̂ - SR0)·sqrt(T-1) / sqrt(1 - gamma3·SR̂ + ((gamma4-1)/4)·SR̂²) ]

    `observed_sr` and `benchmark_sr` are PER-OBSERVATION Sharpes over the
    same T = `n_obs` returns; `kurtosis` is RAW (3 = normal). Fat tails
    (gamma4 > 3) widen the SR estimator's variance and LOWER the probability.
    Returns 0.0 with fewer than 2 observations (nothing can be assessed).
    A non-positive denominator (degenerate moments) falls back to the
    normal-returns denominator instead of fabricating certainty."""
    if n_obs is None or n_obs < 2 or not math.isfinite(observed_sr):
        return 0.0
    denom_sq = 1.0 - skewness * observed_sr + ((kurtosis - 1.0) / 4.0) * observed_sr ** 2
    if denom_sq <= 0.0:
        denom_sq = 1.0 + 0.5 * observed_sr ** 2
    z = (observed_sr - benchmark_sr) * math.sqrt(n_obs - 1.0) / math.sqrt(denom_sq)
    return float(_norm_cdf(z))


def deflated_sharpe(trial_sharpes: Sequence[float], n_trials: int | None = None, *,
                    effective_n_trials: float | None = None,
                    observed_sr: float | None = None, n_obs: int,
                    skewness: float = 0.0, kurtosis: float = 3.0,
                    benchmark_sr: float = 0.0) -> float:
    """Deflated Sharpe Ratio = PSR against SR0 = benchmark + E[max SR | N].

    `trial_sharpes` are the finite per-observation Sharpes of ALL trials
    (used for sqrtV[SR]); `n_trials` defaults to their count (folds are not
    trials). `effective_n_trials` (1 <= eff <= n_trials) lets the caller
    discount strongly correlated trials — leaving it unset uses the raw
    count, the conservative choice. `observed_sr` defaults to the best
    trial. With N <= 1 or zero cross-trial variance there is no selection
    bias to deflate and the result reduces to the plain PSR vs benchmark.
    >= 0.95 robust, 0.80–0.95 marginal, < 0.80 likely false positive."""
    arr = np.asarray(list(trial_sharpes), dtype=np.float64)
    arr = arr[np.isfinite(arr)]
    if observed_sr is None:
        if arr.size == 0:
            return 0.0
        observed_sr = float(arr.max())
    raw_n = int(n_trials) if n_trials is not None else int(arr.size)
    if raw_n < 0:
        raise ValueError("n_trials must be >= 0")
    if effective_n_trials is None:
        effective_n = float(raw_n)
    else:
        effective_n = float(effective_n_trials)
        if not math.isfinite(effective_n) or effective_n < 1.0:
            raise ValueError("effective_n_trials must be finite and >= 1")
        if raw_n >= 1 and effective_n > raw_n:
            raise ValueError("effective_n_trials must be <= n_trials")
    sr_std = float(arr.std(ddof=0)) if arr.size > 1 else 0.0
    if effective_n <= 1.0 or sr_std == 0.0:
        sr0 = benchmark_sr
    else:
        sr0 = benchmark_sr + expected_max_sharpe(sr_std, effective_n)
    return probabilistic_sharpe(float(observed_sr), benchmark_sr=sr0, n_obs=n_obs,
                                skewness=skewness, kurtosis=kurtosis)


def per_period_sharpe(returns) -> tuple[float, int, float, float]:
    """(sr, n, skewness, raw_kurtosis) of a return array, NaNs dropped.

    sr = mean / std(ddof=1) PER OBSERVATION — if `returns` are per-trade
    H-day returns the Sharpe is per trade and T = n trades; if they are
    daily returns it is a daily Sharpe. The units must match the `n_obs`
    you later hand to `probabilistic_sharpe` / `deflated_sharpe`. Skewness
    and kurtosis are the biased sample moments (kurtosis RAW, 3 = normal).
    sr is NaN when n < 2 or the std is zero; moments default to (0, 3)."""
    r = np.asarray(returns, dtype=float)
    r = r[np.isfinite(r)]
    n = int(r.size)
    if n < 2:
        return float("nan"), n, 0.0, 3.0
    sd = float(r.std(ddof=1))
    m = float(r.mean())
    if not math.isfinite(sd) or sd <= 1e-12 * max(1.0, abs(m)):   # constant returns
        return float("nan"), n, 0.0, 3.0
    sd0 = float(r.std(ddof=0))
    skew = float(((r - m) ** 3).mean() / sd0 ** 3)
    kurt = float(((r - m) ** 4).mean() / sd0 ** 4)
    return m / sd, n, skew, kurt


# ---------------------------------------------------------------------------
# Overfit diagnostics (overfit.py)
# ---------------------------------------------------------------------------

def overfit_ratio(is_sharpe: float, oos_sharpe: float) -> float:
    """IS Sharpe / OOS Sharpe. > 1.5 caution, > 2.5 likely overfit.
    inf when OOS <= 0 and IS > 0; 0.0 when both <= 0. NOT interpretable when
    OOS <= 0 (0.0 means "losing everywhere", not robust) or IS < 0 —
    `interpret` gates on the aggregate OOS Sharpe for exactly this reason."""
    if oos_sharpe <= 0:
        return float("inf") if is_sharpe > 0 else 0.0
    return is_sharpe / oos_sharpe


def efficiency(is_value: float, oos_value: float) -> float:
    """OOS / IS transfer of a return-like metric (the source uses CAGR; the
    signal study uses the mean per-trade return). 1.0 = perfect transfer,
    < 0.4 red flag. 0.0 when the IS value <= 0."""
    if is_value <= 0:
        return 0.0
    return oos_value / is_value


def sharpe_decay(oos_sharpes: Sequence[float]) -> float:
    """Least-squares slope of OOS Sharpe across folds (per fold). Negative
    = alpha decaying. 0.0 with fewer than 2 folds. A positive slope on an
    always-losing strategy is NOT health — `interpret` gates on the
    aggregate OOS Sharpe."""
    y = np.asarray([v for v in oos_sharpes], dtype=float)
    n = y.size
    if n < 2:
        return 0.0
    x = np.arange(n, dtype=float)
    denom = ((x - x.mean()) ** 2).sum()
    if denom == 0:
        return 0.0
    return float(((x - x.mean()) * (y - y.mean())).sum() / denom)


def aggregate_overfit_ratio(is_sharpes: Sequence[float], oos_sharpes: Sequence[float]) -> float:
    """overfit_ratio(mean IS Sharpe, mean OOS Sharpe) across folds."""
    return overfit_ratio(float(np.mean(is_sharpes)), float(np.mean(oos_sharpes)))


def aggregate_efficiency(is_values: Sequence[float], oos_values: Sequence[float]) -> float:
    """efficiency(mean IS value, mean OOS value) across folds."""
    return efficiency(float(np.mean(is_values)), float(np.mean(oos_values)))


# ---------------------------------------------------------------------------
# Interpretation (interpretation.py) — ok / caution / warning
# ---------------------------------------------------------------------------
#
# Heuristic rules of thumb from practitioner literature, not calibrated
# tests — verdicts are indicative, never formal inference.

_THRESHOLDS = {
    "overfit_ratio": (lambda v: v < 1.5, lambda v: 1.5 <= v <= 2.5,
                      "< 1.5 — robust", "1.5–2.5 — caution", "> 2.5 — likely overfit"),
    "efficiency": (lambda v: v > 0.7, lambda v: 0.4 <= v <= 0.7,
                   "> 0.7 — robust transfer", "0.4–0.7 — moderate degradation",
                   "< 0.4 — poor transfer"),
    "sharpe_decay": (lambda v: v > -0.01, lambda v: -0.05 <= v <= -0.01,
                     "> -0.01/fold — stable", "-0.01 to -0.05/fold — moderate decay",
                     "< -0.05/fold — alpha decaying"),
    "deflated_sharpe": (lambda v: v >= 0.95, lambda v: 0.80 <= v < 0.95,
                        ">= 0.95 — robust vs multiple testing", "0.80–0.95 — marginal",
                        "< 0.80 — likely false positive"),
    "pbo": (lambda v: v < 0.3, lambda v: 0.3 <= v <= 0.5,
            "< 0.3 — IS winner usually holds up OOS",
            "0.3–0.5 — IS selection only weakly predictive",
            "> 0.5 — IS winner lands in the bottom half OOS more often than not"),
    "breakeven_bps": (lambda v: v > 20, lambda v: 10 <= v <= 20,
                      "> 20 bps — cost-robust", "10–20 bps — marginal",
                      "< 10 bps — cost-fragile"),
}
# Verdicts for these are meaningless when the strategy loses OOS:
# overfit_ratio(-1.2, -0.8) = 0.0 and a rising slope on an always-losing
# strategy would otherwise render "ok".
_GATED_ON_OOS_SHARPE = ("overfit_ratio", "sharpe_decay")
MIN_FOLDS_FOR_VERDICT = 6
_LOW_FOLD_METRICS = ("sharpe_decay",)


def _classify(name: str, value: float) -> tuple[str, str]:
    ok, caution, ok_desc, caution_desc, warn_desc = _THRESHOLDS[name]
    if ok(value):
        return "ok", ok_desc
    if caution(value):
        return "caution", caution_desc
    return "warning", warn_desc


def interpret(metrics: dict) -> list[dict]:
    """[{metric, value, signal: ok|caution|warning, note}] for every metric
    in `metrics` that has a threshold (overfit_ratio, efficiency,
    sharpe_decay, deflated_sharpe, pbo, breakeven_bps). None / NaN values
    are skipped — render them as n/a. Context keys: `composite_sharpe` (or
    `oos_sharpe`) is the aggregate OOS Sharpe — when <= 0 the overfit_ratio
    and sharpe_decay verdicts are forced to "warning" (a losing strategy
    must never look robust or stable); `n_folds` < MIN_FOLDS_FOR_VERDICT
    tags sharpe_decay as indicative only."""
    oos_sr = metrics.get("composite_sharpe", metrics.get("oos_sharpe"))
    losing = (oos_sr is not None and not (isinstance(oos_sr, float) and math.isnan(oos_sr))
              and oos_sr <= 0.0)
    n_folds = metrics.get("n_folds")
    low_folds = n_folds is not None and n_folds < MIN_FOLDS_FOR_VERDICT
    out = []
    for name, value in metrics.items():
        if name not in _THRESHOLDS or value is None:
            continue
        if isinstance(value, float) and math.isnan(value):
            continue
        value = float(value)
        if name in _GATED_ON_OOS_SHARPE and losing:
            signal = "warning"
            note = ("OOS Sharpe <= 0 — the signal loses out-of-sample; "
                    f"{name} verdict suppressed (never ok on a losing strategy)")
        elif name == "overfit_ratio" and value < 0.0:
            signal, note = "caution", "ratio < 0 — IS Sharpe negative; overfit ratio not interpretable"
        else:
            signal, note = _classify(name, value)
        if low_folds and name in _LOW_FOLD_METRICS:
            note = f"{note} (low fold count — indicative only)"
        out.append({"metric": name, "value": value, "signal": signal, "note": note})
    return out


# ---------------------------------------------------------------------------
# Probability of backtest overfitting — rank-logit form (pbo.py)
# ---------------------------------------------------------------------------

def selected_trial_rank_logit(selected_value: float, candidate_values: Sequence[float]) -> float | None:
    """λ = ln(ω̄ / (1 - ω̄)), ω̄ = rank / (K + 1), where rank is the
    average-tie OOS rank of the IS-selected trial among the K candidates
    (1 = worst … K = best, higher value = better). λ <= 0 means the
    selection landed in the bottom half out-of-sample. None when not
    computable (K < 2 or a non-finite selected value)."""
    vals = np.asarray(list(candidate_values), dtype=np.float64)
    vals = vals[np.isfinite(vals)]
    if vals.size < 2 or selected_value is None or not np.isfinite(selected_value):
        return None
    rank = float((vals < selected_value).sum()) + (float((vals == selected_value).sum()) + 1.0) / 2.0
    omega = rank / (vals.size + 1.0)
    if not (0.0 < omega < 1.0):
        return None
    return float(math.log(omega / (1.0 - omega)))


def rank_failure_rate(logits: Sequence[float | None]) -> float:
    """Share of finite logits <= 0 (the IS winner ranked in the bottom half
    OOS). NaN when no logits are available."""
    finite = [float(v) for v in logits if v is not None and np.isfinite(v)]
    if not finite:
        return float("nan")
    return sum(1.0 for v in finite if v <= 0.0) / len(finite)


def pbo_logits(is_matrix, oos_matrix) -> list[float]:
    """One rank logit per split: pick the trial with the best IS objective
    in that row, look up its OOS objective and rank it among the row's OOS
    objectives. Inputs are 2-D [splits × trials]; NaN cells are skipped
    (a split whose IS row is all-NaN, or whose IS winner has no OOS value,
    yields no logit)."""
    is_m = np.asarray(is_matrix, dtype=float)
    oos_m = np.asarray(oos_matrix, dtype=float)
    if is_m.ndim != 2 or is_m.shape != oos_m.shape:
        raise ValueError("is_matrix and oos_matrix must be 2-D with identical shape")
    out: list[float] = []
    for s in range(is_m.shape[0]):
        row_is, row_oos = is_m[s], oos_m[s]
        if not np.isfinite(row_is).any():
            continue
        best = int(np.nanargmax(row_is))
        lam = selected_trial_rank_logit(row_oos[best], row_oos)
        if lam is not None:
            out.append(lam)
    return out


def probability_of_backtest_overfitting(is_matrix, oos_matrix) -> float:
    """PBO = share of splits whose IS-best trial ranks in the bottom half
    OOS (logit <= 0). Rank-logit form of Bailey et al. (2017) over an
    explicit [splits × trials] matrix — here the splits are the purged
    walk-forward folds and the trials the threshold-grid cells, so this
    is a rolling rank-stability diagnostic, not the full combinatorial
    CSCV. NaN when nothing is computable. > 0.5 is bad: the in-sample
    winner is more likely than not to underperform the median trial."""
    return rank_failure_rate(pbo_logits(is_matrix, oos_matrix))


# ---------------------------------------------------------------------------
# Purge + folds in trading-bar counts (purge.py, rolling.py, expanding.py)
# ---------------------------------------------------------------------------

def compute_pre_oos_purge(is_end: pd.Timestamp, oos_start: pd.Timestamp, purge_days: int,
                          extra_pre_oos_purge_pct: float, trading_dates: pd.DatetimeIndex,
                          is_start: pd.Timestamp,
                          max_holding_period_days: int | None = None,
                          ) -> tuple[pd.Timestamp, pd.Timestamp | None, pd.Timestamp | None]:
    """Effective IS end after removing the last max(purge_days, max_holding)
    (+ pct × IS length) TRADING days before the OOS window, so a trade
    entered at the end of IS cannot still be open — and leak its label —
    into OOS. Returns (effective_is_end, purge_start, purge_end); the purge
    bounds are None when nothing is removed. When the purge would exceed
    the IS window the IS collapses to its first bar (never empty)."""
    is_dates = trading_dates[(trading_dates >= is_start) & (trading_dates <= is_end)]
    is_length = len(is_dates)
    if is_length == 0:
        return is_end, is_end, is_end
    effective_purge = int(purge_days)
    if max_holding_period_days is not None:
        effective_purge = max(effective_purge, int(max_holding_period_days))
    total_remove = effective_purge + max(0, int(extra_pre_oos_purge_pct * is_length))
    if total_remove == 0:
        return is_dates[-1], None, None
    if total_remove >= is_length:
        effective_is_end = is_dates[0]
        purge_start = is_dates[0]
    else:
        effective_is_end = is_dates[-(total_remove + 1)]
        purge_start = is_dates[-total_remove]
    pre_oos = trading_dates[trading_dates < oos_start]
    purge_end = pre_oos[-1] if len(pre_oos) > 0 else oos_start
    return effective_is_end, purge_start, purge_end


def _folds(trading_dates, *, scheme: str, train_days: int, test_days: int,
           step_days: int | None, purge_days: int, max_holding: int | None) -> list[dict]:
    if train_days < 1 or test_days < 1:
        raise ValueError("train_days and test_days must be >= 1")
    dates = pd.DatetimeIndex(sorted(pd.to_datetime(pd.Index(trading_dates)).unique()))
    n = len(dates)
    step = int(step_days) if step_days else int(test_days)
    if step < 1:
        raise ValueError("step_days must be >= 1")
    folds: list[dict] = []
    cursor = int(train_days)                   # position of the first OOS bar
    fold_id = 0
    while cursor < n:
        is_start_pos = 0 if scheme == "expanding" else cursor - int(train_days)
        is_end_pos = cursor - 1
        oos_end_pos = min(cursor + int(test_days) - 1, n - 1)
        if is_end_pos - is_start_pos + 1 < 1:
            cursor += step
            continue
        t_start, t_end = dates[is_start_pos], dates[is_end_pos]
        o_start, o_end = dates[cursor], dates[oos_end_pos]
        eff_is_end, purge_start, purge_end = compute_pre_oos_purge(
            is_end=t_end, oos_start=o_start, purge_days=purge_days,
            extra_pre_oos_purge_pct=0.0, trading_dates=dates, is_start=t_start,
            max_holding_period_days=max_holding)
        folds.append({
            "fold_id": fold_id, "scheme": scheme,
            "is_start": t_start, "is_end": eff_is_end, "is_end_raw": t_end,
            "oos_start": o_start, "oos_end": o_end,
            "purge_start": purge_start, "purge_end": purge_end,
        })
        fold_id += 1
        cursor += step
    return folds


def rolling_folds(trading_dates, train_days: int, test_days: int, step_days: int | None = None,
                  purge_days: int = 0, max_holding: int | None = None) -> list[dict]:
    """Fixed-width IS window of `train_days` bars, OOS of `test_days` bars,
    the window sliding `step_days` bars (default = test_days, so OOS
    windows tile without overlap). Each fold: {fold_id, scheme, is_start,
    is_end (AFTER purge), is_end_raw, oos_start, oos_end, purge_start,
    purge_end}, all pd.Timestamps from `trading_dates` (inclusive). The
    last OOS window may be shorter than `test_days` when the data ends.
    Purge removes the last max(purge_days, max_holding) IS bars."""
    return _folds(trading_dates, scheme="rolling", train_days=train_days, test_days=test_days,
                  step_days=step_days, purge_days=purge_days, max_holding=max_holding)


def expanding_folds(trading_dates, train_days: int, test_days: int, step_days: int | None = None,
                    purge_days: int = 0, max_holding: int | None = None) -> list[dict]:
    """Like rolling_folds but IS always starts at the first bar and grows;
    the first OOS still begins after `train_days` bars."""
    return _folds(trading_dates, scheme="expanding", train_days=train_days, test_days=test_days,
                  step_days=step_days, purge_days=purge_days, max_holding=max_holding)


# ---------------------------------------------------------------------------
# Slippage models (slippage.py)
# ---------------------------------------------------------------------------

Bar = namedtuple("Bar", "open high low close volume")
BUY, SELL = "buy", "sell"


def _signed(price: float, spread: float, side: str) -> float:
    if side == BUY:
        return price + spread
    if side == SELL:
        return price - spread
    raise ValueError(f"side must be {BUY!r} or {SELL!r}, got {side!r}")


@dataclass(frozen=True)
class FixedBpsSlippage:
    """Constant half-spread in bps: buys pay price·(1 + bps/1e4), sells
    receive price·(1 - bps/1e4). `bar` is ignored."""
    bps: float = 5.0

    def compute(self, price: float, quantity: float, side: str, bar: Bar | None = None) -> float:
        return _signed(price, abs(price) * self.bps / 10_000, side)


@dataclass(frozen=True)
class VolatilitySlippage:
    """spread = price × vol_factor × (high - low) / close of `bar`. The
    caller supplies the PREVIOUS completed bar for an opening fill and the
    current completed bar for a closing fill, so an opening fill never
    reads the future high/low/close of its own bar. A zero close returns
    the price unchanged."""
    vol_factor: float = 0.1

    def compute(self, price: float, quantity: float, side: str, bar: Bar) -> float:
        if bar is None or bar.close == 0 or not all(
                np.isfinite(v) for v in (bar.high, bar.low, bar.close)):
            return price
        bar_range = abs(bar.high - bar.low) / abs(bar.close)
        return _signed(price, abs(price) * self.vol_factor * bar_range, side)


@dataclass(frozen=True)
class MarketImpactSlippage:
    """Almgren-style temporary impact: price × eta × sigma_daily × sqrt(Q / ADV),
    sigma_daily the daily return volatility (0.02 = 2%), ADV in shares. `bar`
    is ignored (sigma and ADV are estimated by the caller from history BEFORE
    the fill)."""
    sigma_daily: float = 0.02
    adv: float = 1_000_000.0
    eta: float = 0.1

    def compute(self, price: float, quantity: float, side: str, bar: Bar | None = None) -> float:
        participation = abs(quantity) / max(self.adv, 1.0)
        impact = abs(price) * self.eta * self.sigma_daily * math.sqrt(participation)
        return _signed(price, impact, side)


# ---------------------------------------------------------------------------
# Review checklist (skills/qj-strategy-reviewer/SKILL.md, reworded)
# ---------------------------------------------------------------------------

REVIEW_CHECKLIST = [
    # Timing / look-ahead
    "LOOK-AHEAD: the signal uses only closes up to and including the signal "
    "bar and the entry is the NEXT bar's open — no fill at the signal close, "
    "no centered windows, no shift(-1).",
    "WARM-UP: rolling indicators (ATR, SMA, RVOL, 52-week high) are NaN until "
    "their window is full and such bars can never trigger — never filled "
    "from later data.",
    # Data handling
    "MISSING BARS: trades whose exit runs past the data end are excluded, "
    "not treated as 0% — NaNs are dropped, never fillna(0).",
    "BENCHMARK: every trade carries an excess return vs SPY over the same "
    "entry/exit dates — an edge below index drift is beta, not alpha.",
    # Exposure
    "EXPOSURE: this is a signal study — overlapping signals all count and no "
    "capital constraint is applied; only the H=5 non-overlapping equity "
    "curve is portfolio-like. Do not read means as portfolio returns.",
    # Costs and realism
    "COSTS > 0: a signal that only works at zero cost does not work — the "
    "per-holding tables must include at least one positive bps level.",
    "SLIPPAGE MODELS: beyond flat bps, the volatility (bar-range) and "
    "market-impact (sqrtparticipation) models must be present so a thin-liquidity "
    "edge is not mistaken for a real one.",
    # Multiple testing / OOS
    "N_TRIALS RECORDED: when a threshold grid is scanned, the number of cells "
    "(trials) and the effective trial count must be recorded and the best "
    "cell's Sharpe deflated (DSR) — never quote the best cell raw.",
    "PURGE APPLIED: walk-forward folds must purge at least max(holding) bars "
    "before each OOS window so no in-sample trade is still open at OOS start.",
    "OOS SAMPLE: the pooled out-of-sample trade count must be >= 30 before "
    "any OOS statistic is quoted.",
    # Mode fit
    "MODE FIT: dynamic exits (ma10 / trail2atr) are checked and filled at daily "
    "closes only — a real stop fills intraday and through gaps, usually worse; "
    "treat them as a conservative approximation, not an order-level result.",
]

MIN_OOS_TRADES = 30


def review_report(report: dict) -> list[str]:
    """Mechanically check what can be checked from a backtest report dict
    (as built by app.backtest.run_backtest) and return the UNMET items as
    human-readable strings. Items that cannot be verified mechanically
    (look-ahead, warm-up, mode fit) are only re-stated in REVIEW_CHECKLIST
    for the human reviewer and are not returned here."""
    unmet: list[str] = []
    params = report.get("params", {}) or {}
    costs = [c for c in (params.get("costs_bps") or []) if c and c > 0]
    if not costs:
        unmet.append("COSTS > 0: no positive round-trip cost level in the report "
                     "— re-run with --costs including a positive bps value.")
    bench = report.get("benchmark_spy") or {}
    if not bench.get("available"):
        unmet.append("BENCHMARK: SPY benchmark unavailable — excess-return columns "
                     "are empty; refetch with --refresh-data.")
    per_h = report.get("per_holding") or {}
    has_slip = any(any(k.startswith("vol_slip") for k in (v or {})) for v in per_h.values()) and \
        any(any(k.startswith("impact_") for k in (v or {})) for v in per_h.values())
    if not has_slip:
        unmet.append("SLIPPAGE MODELS: volatility / market-impact cost rows missing "
                     "(run without --no-slippage-models and with High/Low/Volume data).")
    sb = report.get("selection_bias")
    if "grid" in report and (not sb or sb.get("n_trials") is None):
        unmet.append("N_TRIALS RECORDED: a threshold grid was scanned but no "
                     "selection-bias (DSR) block records the trial count.")
    elif "grid" not in report:
        unmet.append("N_TRIALS RECORDED: the threshold grid was not run — the "
                     "selection bias of the chosen thresholds is unquantified (--grid).")
    wf = report.get("walk_forward")
    holdings = params.get("holdings") or []
    max_h = max(holdings) if holdings else 0
    if not wf or not wf.get("folds"):
        unmet.append("PURGE APPLIED: no purged walk-forward folds in the report "
                     "(--folds rolling|expanding, enough history for --train-days).")
        oos_n = None
        legacy = (report.get("train_val_oos") or {}).get("segments", {}).get("oos", {})
        if legacy and holdings:
            oos_n = legacy.get(str(max_h), {}).get("n_trades")
    else:
        if int(wf.get("purge_days") or 0) < max_h:
            unmet.append(f"PURGE APPLIED: purge_days={wf.get('purge_days')} is shorter "
                         f"than the longest holding ({max_h}) — IS trades leak into OOS.")
        oos_n = sum(int(f.get("oos_n") or 0) for f in wf["folds"])
    if oos_n is None or oos_n < MIN_OOS_TRADES:
        unmet.append(f"OOS SAMPLE: pooled out-of-sample trades = {oos_n if oos_n is not None else 0} "
                     f"< {MIN_OOS_TRADES} — OOS statistics are anecdotal.")
    return unmet
