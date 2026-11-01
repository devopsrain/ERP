"""make_request: screener long-term winners -> simulate payload (offline)."""
import json

from fastapi.testclient import TestClient

import app.main as main
import app.make_request as mr
from app.models import SimulationRequest

client = TestClient(main.app)

SNAP = {"date": "2026-10-01", "buckets": {"long_term_winners": [
    {"ticker": "SNDK", "price": 1739.89, "theme": "AI hardware supply chain"},
    {"ticker": "MU", "price": 935.39, "theme": "AI hardware supply chain"},
    {"ticker": "FTNT", "price": 178.76, "theme": "Software & security"},
    {"ticker": "MRNA", "price": 142.77, "theme": "Biotech & pharma"},
    {"ticker": "BAD", "price": 0, "theme": "x"},                 # dropped: no usable price
    {"ticker": "", "price": 10.0},                               # dropped: no ticker
]}}


def test_winners_from_snapshot_and_legacy_fallback():
    w = mr.winners_from_snapshot(SNAP)
    assert [x["ticker"] for x in w] == ["SNDK", "MU", "FTNT", "MRNA"]
    legacy = {"doublers": [{"ticker": "DBL", "price": 120.0}]}
    assert mr.winners_from_snapshot(legacy)[0]["theme"] == "Unknown"
    assert mr.winners_from_snapshot({}) == []


def test_build_request_sizing_vol_and_correlation():
    req = mr.build_request(mr.winners_from_snapshot(SNAP), notional=5000.0, source="t")
    a = {x["ticker"]: x for x in req["assets"]}
    assert a["SNDK"]["position_units"] == round(5000 / 1739.89, 4)
    assert a["SNDK"]["annual_volatility"] == 0.75 and a["FTNT"]["annual_volatility"] == 0.55
    assert a["MRNA"]["annual_volatility"] == 0.80
    m = req["correlation_matrix"]
    assert m[0][0] == 1.0 and m[0][1] == 0.70            # SNDK–MU same theme
    assert m[0][2] == 0.30 and m[2][3] == 0.30           # across themes
    assert m == [list(r) for r in zip(*m)]               # symmetric
    assert req["num_simulations"] == 20_000 and req["horizon_days"] == 20
    assert req["_notes"]["assets_used"] == 4
    # the payload validates as a SimulationRequest (extra `_notes` ignored)
    SimulationRequest(**{k: v for k, v in req.items() if not k.startswith("_")})


def test_build_request_caps_assets_and_resource_guard():
    many = [{"ticker": f"T{i}", "price": 10.0, "theme": "Unknown"} for i in range(40)]
    req = mr.build_request(many, horizon_days=252, num_simulations=200_000)
    assert len(req["assets"]) == mr.MAX_ASSETS
    assert req["num_simulations"] * 252 * mr.MAX_ASSETS <= 60_000_000
    fixed = mr.build_request(many[:3], vol=0.5)
    assert {x["annual_volatility"] for x in fixed["assets"]} == {0.5}
    assert fixed["correlation_matrix"][0][1] == 0.30     # Unknown theme never counts as "same"


def test_cli_writes_file_and_endpoint_accepts_it(tmp_path):
    snap = tmp_path / "s.json"; snap.write_text(json.dumps(SNAP))
    out = tmp_path / "req.json"
    assert mr.main(["--snapshot", str(snap), "--output", str(out), "--sims", "500"]) == 0
    req = json.loads(out.read_text())
    r = client.post("/api/v1/simulate", json=req)
    assert r.status_code == 200, r.text
    assert len(r.json()["per_asset"]) == 4
    assert mr.main(["--snapshot", str(tmp_path / "missing.json")]) == 1


def test_committed_example_is_valid_and_covers_winners():
    req = json.load(open("examples/request_example.json"))
    SimulationRequest(**{k: v for k, v in req.items() if not k.startswith("_")})
    tickers = [a["ticker"] for a in req["assets"]]
    for t in ("SNDK", "MU", "MRNA", "DELL", "STX", "WDC", "MRVL", "HPE", "NBIS", "INTC",
              "AMD", "FTNT", "LRCX", "TER", "PANW", "ARM", "CRWD"):
        assert t in tickers
    assert len(req["correlation_matrix"]) == len(tickers)
