"""Section 3.3 audit: headline scenarios reproduce from the unchanged model; outputs reconcile; history preserved."""
import hashlib
from pathlib import Path

import pandas as pd
import pytest

from korea2035.integrated import analysis as A
from korea2035.integrated import data as D
from korea2035.integrated import optimise as O

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results/section3_3_capacity_feasibility"
HEAD = {"B-e1 sustained": 102.705, "C-C1 hist rates": 104.602, "B-e4 plan-implied": 173.359, "C-C4 plan rates": 179.542}


def rd(name):
    p = OUT / name
    if not p.exists():
        pytest.skip(f"{name} missing; run scripts/audit_section3_3.py")
    return pd.read_csv(p)


@pytest.fixture(scope="module")
def I():
    return D.load(REPO)


@pytest.mark.parametrize("label,value", HEAD.items())
def test_headline_reproduces_from_model(I, label, value):
    c = A.make(I, demand="B_official", **A.DEPLOY[label])
    res, lp, sol = O.run(c)
    r = {x["objective"]: x for x in res}
    assert r["min_gw"]["re_achieved_twh"] == pytest.approx(value, abs=1e-3)
    assert r["min_gw"]["shortfall_twh"] == pytest.approx(207.45 - value, abs=1e-3)
    assert r["min_capex"]["re_achieved_twh"] == pytest.approx(r["min_gw"]["re_achieved_twh"], abs=1e-6)   # objectives agree on output


def test_full_reproduction_recorded():
    rep = rd("reproduction_check.csv")
    assert rep["reproduced"].all() and len(rep) == 42
    assert (rep[rep["kind"] == "result"]["note"] == "byte-identical").all()
    chk = rd("reproduction_check_headline.csv")
    assert chk["match"].all()


def test_scenario_table_reconciles():
    s = rd("scenario_comparison.csv").set_index("model_id")
    for mid, v in HEAD.items():
        r = s.loc[mid]
        assert r["re_2035_twh"] == pytest.approx(v, abs=1e-3)
        parts = r["existing_fleet_and_non_vre_twh"] + r["named_project_twh"] + r["unnamed_additions_twh"]
        assert parts == pytest.approx(r["re_2035_twh"], abs=1e-3)
        assert r["status"].startswith("modelled maximum")
        assert isinstance(r["offshore_annual_limit"], str) and r["offshore_annual_limit"]
    assert s.loc["C-C1 hist rates", "weak_evidence_twh"] == 0 and s.loc["C-C1 hist rates", "pipeline_commissioned_mw"] == pytest.approx(749.1, abs=0.5)
    assert s.loc["C-C2 hist rates", "role"] == "appendix" and "NO annual cap" in s.loc["C-C2 hist rates", "offshore_annual_limit"]
    assert s.loc["C-C4 peak rates", "role"] == "appendix"
    assert not s.loc[list(HEAD), "objectives_differ_materially"].any()


def test_annual_additions_respect_caps_and_stock():
    a = rd("annual_capacity_additions.csv")
    a = a[a["objective"] == "min_gw"]
    capped = a[a["cap_gw_per_yr"].notna()]
    assert (capped["group_added_gw"] <= capped["cap_gw_per_yr"] + 1e-6).all()
    s = rd("scenario_comparison.csv").set_index("model_id")
    k0 = {"solar": 30.3464, "onshore": 2.20463, "offshore": 0.246}
    for mid in HEAD:
        for t in ("solar", "onshore", "offshore"):
            tot = a[(a["model_id"] == mid) & (a["tech"] == t)]["total_added_gw"].sum()
            assert tot == pytest.approx(s.loc[mid, f"{t}_added_2026_2035_gw"], abs=1e-4)
            assert k0[t] + tot == pytest.approx(s.loc[mid, f"{t}_stock_2035_gw"], abs=1e-3)


def test_thresholds_meet_target():
    t = rd("threshold_capacity_additions.csv").set_index("model_id")
    assert t["target_met"].all()
    assert t.loc["B-e4 plan-implied", "required_multiplier"] == pytest.approx(1.304, abs=1e-3)
    assert t.loc["C-C4 plan rates", "required_multiplier"] == pytest.approx(1.240, abs=1e-3)


def test_figure_and_docs():
    fd = rd("figure_data.csv")
    assert list(fd["model_id"]) == list(HEAD)
    h = (OUT / "design_agent_handoff.md").read_text(encoding="utf-8")
    assert "not forecasts" in " ".join(h.split()) and "207.45" in h
    for n in ("model_audit.md", "constraints_and_limitations.md", "pypsa_korea_readiness.md", "assumptions_and_sources.csv"):
        assert (OUT / n).exists()


def test_validated_outputs_unchanged():
    m = pd.read_csv(REPO / "results/phase3_final_validation/integrated_outputs_sha256.csv")
    for p, h in zip(m["path"], m["sha256"]):
        assert hashlib.sha256((REPO / p).read_bytes()).hexdigest() == h, p
