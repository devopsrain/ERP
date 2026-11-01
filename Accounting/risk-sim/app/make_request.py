"""
Build a Monte-Carlo simulation request from a screener snapshot.

Turns the long-term-winners bucket of a screener snapshot (default:
<CORRELATION_OUTPUT_DIR>/screener-latest.json) into a ready-to-POST
`/api/v1/simulate` payload so the names the screener surfaces can be
stress-tested as a CFD book straight away.

Assumptions (all overridable, all written into the payload's `_notes`):
  * one position per winner, equal notional (--notional USD) → units = notional / price
  * annual volatility by theme (AI hardware 0.75, software/security 0.55,
    biotech 0.80, other 0.60) unless --vol is given
  * correlation 0.70 inside a theme, 0.30 across themes (--rho-same / --rho-other)
  * 20 % margin, 20 000 paths, 20-day horizon, seed 42

Run:
  python -m app.make_request                                 # from screener-latest.json
  python -m app.make_request --snapshot screener/2026-08-29.json --output examples/request_example.json
  docker compose run --rm correlation-job python -m app.make_request --output /data/output/request-latest.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

THEME_VOL = {
    "AI hardware supply chain": 0.75,
    "Software & security": 0.55,
    "Biotech & pharma": 0.80,
}
DEFAULT_VOL = 0.60
MAX_ASSETS = 25          # SimulationRequest cap


def winners_from_snapshot(doc: dict) -> list[dict]:
    rows = (doc.get("buckets") or {}).get("long_term_winners")
    if rows is None:
        rows = doc.get("doublers") or []
    out = []
    for r in rows:
        t, p = r.get("ticker"), r.get("price")
        if t and isinstance(p, (int, float)) and p > 0:
            out.append({"ticker": t, "price": float(p), "theme": r.get("theme") or "Unknown",
                        "ret_270d": r.get("ret_270d"), "ret_90d": r.get("ret_90d")})
    return out


def build_request(winners: list[dict], *, notional: float = 5000.0, vol: float | None = None,
                  rho_same: float = 0.70, rho_other: float = 0.30, margin_pct: float = 0.20,
                  num_simulations: int = 20_000, horizon_days: int = 20, seed: int = 42,
                  max_assets: int = MAX_ASSETS, source: str = "") -> dict:
    """Pure: winners → SimulationRequest-shaped dict (plus an informational `_notes` key)."""
    rows = winners[:max_assets]
    assets = []
    for w in rows:
        sigma = vol if vol is not None else THEME_VOL.get(w["theme"], DEFAULT_VOL)
        units = round(notional / w["price"], 4)
        assets.append({"ticker": w["ticker"], "initial_price": round(w["price"], 4),
                       "annual_volatility": sigma, "annual_drift": 0.0,
                       "position_units": units, "margin_pct": margin_pct})
    n = len(rows)
    corr = [[1.0 if i == j else (rho_same if rows[i]["theme"] == rows[j]["theme"]
                                 and rows[i]["theme"] != "Unknown" else rho_other)
             for j in range(n)] for i in range(n)]
    # keep the resource guard happy: num_simulations * horizon * n <= 60M
    sims = num_simulations
    while sims * horizon_days * max(n, 1) > 60_000_000 and sims > 100:
        sims //= 2
    return {
        "assets": assets,
        "correlation_matrix": corr,
        "num_simulations": sims,
        "horizon_days": horizon_days,
        "confidence_level": 0.95,
        "random_seed": seed,
        "_notes": {
            "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "source": source,
            "universe_rows": len(winners), "assets_used": n,
            "sizing": f"equal notional {notional:g} USD per name; units = notional / price",
            "volatility": ("fixed %.2f" % vol) if vol is not None else f"by theme {THEME_VOL}, default {DEFAULT_VOL}",
            "correlation": f"{rho_same} within theme, {rho_other} across themes (Unknown theme treated as 'other')",
            "themes": {w["ticker"]: w["theme"] for w in rows},
            "caveat": "risk simulation inputs, not forecasts; replace volatilities/correlations with "
                      "estimates from the correlation job (correlation-latest.json) for a live book",
        },
    }


def main(argv: list[str] | None = None) -> int:
    from app.daily_correlation import DEFAULT_OUTPUT_DIR
    ap = argparse.ArgumentParser(prog="python -m app.make_request", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--snapshot", default=None, help="screener snapshot JSON (default: <output>/screener-latest.json)")
    ap.add_argument("--output", default=None, help="where to write the request (default: stdout)")
    ap.add_argument("--notional", type=float, default=5000.0)
    ap.add_argument("--vol", type=float, default=None, help="single annual volatility for every asset")
    ap.add_argument("--rho-same", type=float, default=0.70)
    ap.add_argument("--rho-other", type=float, default=0.30)
    ap.add_argument("--margin", type=float, default=0.20)
    ap.add_argument("--sims", type=int, default=20_000)
    ap.add_argument("--horizon", type=int, default=20)
    ap.add_argument("--max-assets", type=int, default=MAX_ASSETS)
    args = ap.parse_args(argv)

    snap_path = Path(args.snapshot) if args.snapshot else Path(DEFAULT_OUTPUT_DIR) / "screener-latest.json"
    if not snap_path.is_file():
        print(f"snapshot not found: {snap_path}", file=sys.stderr)
        return 1
    doc = json.loads(snap_path.read_text())
    winners = winners_from_snapshot(doc)
    if not winners:
        print("snapshot has no long-term winners — nothing to build", file=sys.stderr)
        return 1
    req = build_request(winners, notional=args.notional, vol=args.vol, rho_same=args.rho_same,
                        rho_other=args.rho_other, margin_pct=args.margin, num_simulations=args.sims,
                        horizon_days=args.horizon, max_assets=args.max_assets,
                        source=f"{snap_path.name} ({doc.get('date')})")
    payload = json.dumps(req, indent=2)
    if args.output:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(payload + "\n", encoding="utf-8")
        print(f"wrote {args.output}: {len(req['assets'])} assets from {snap_path.name}")
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
