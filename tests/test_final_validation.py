"""Final findings validation: recompute every headline reconciliation directly from the committed integrated
outputs (no optimisation), and check that those outputs are preserved unchanged."""
import hashlib
from pathlib import Path

import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "results/phase3_integrated_assessment"
VAL = REPO / "results/phase3_final_validation"


def rd(p):
    if not p.exists():
        pytest.skip(f"{p.name} missing; run scripts/validate_final_findings.py")
    return pd.read_csv(p)


@pytest.fixture(scope="module")
def H():
    h = rd(SRC / "optimisation_scenario_results.csv")
    return h[h["objective"] == "min_gw"].set_index(["deployment", "demand_case"])


@pytest.fixture(scope="module")
def M():
    return rd(SRC / "required_acceleration.csv").set_index(["deployment", "demand_case"])["required_envelope_multiplier"]


def test_growth_and_acceleration():
    g = rd(SRC / "historical_vs_required_growth.csv").set_index("case")
    assert g.at["official | A_constant", "historical_growth_twh_per_yr"] == pytest.approx(5.258, abs=1e-3)
    assert g.at["official | A_constant", "acceleration_ratio"] == pytest.approx(2.297, abs=1e-3)
    assert g.at["official | B_official", "acceleration_ratio"] == pytest.approx(2.856, abs=1e-3)
    assert 0.3 * 691.5 == pytest.approx(207.45)
    assert 0.3 * 691.5 - 179.9 == pytest.approx(27.55)
    assert 0.3 * (691.5 - g.at["official | A_constant", "e_2035_twh"]) == pytest.approx(29.38, abs=0.01)


def test_headline_pathways(H):
    exp = {"B-e1 sustained": 102.705, "C-C2 hist rates": 115.776, "B-e4 plan-implied": 173.359, "C-C4 peak rates": 198.800, "C-C4 plan rates": 179.542}
    for d, v in exp.items():
        r = H.loc[(d, "B_official")]
        assert r["re_achieved_twh"] == pytest.approx(v, abs=1e-3)
        assert r["base_generation_twh"] + r["named_generation_twh"] + r["unnamed_generation_twh"] == pytest.approx(v, abs=1e-3)
        assert not r["target_achieved"] and r["solver_status"] == 0


def test_198_is_uncapped_offshore_upper_bound(H):
    peak, plan = H.loc[("C-C4 peak rates", "B_official")], H.loc[("C-C4 plan rates", "B_official")]
    assert "envelope:offshore" not in peak["binding_constraints"] and "envelope:wind" not in peak["binding_constraints"]
    plan_wind_total = 5 * 3.06 + 5 * (35.5 - 18.3) / 6
    assert peak["offshore_named_gw"] > plan_wind_total > plan["offshore_named_gw"]
    assert peak["re_achieved_twh"] - plan["re_achieved_twh"] == pytest.approx(19.26, abs=0.01)


def test_thresholds_pathway_specific(M):
    assert M[("B-e4 plan-implied", "B_official")] == pytest.approx(1.304, abs=1e-3)
    plan = {d: M[(d, "B_official")] for d in ("C-C1 plan rates", "C-C2 plan rates", "C-C3 plan rates", "C-C4 plan rates")}
    assert min(plan.values()) == pytest.approx(1.240, abs=1e-3) and max(plan.values()) == pytest.approx(1.455, abs=1e-3)
    t = rd(VAL / "acceleration_thresholds.csv")
    peak = t[(t["deployment"] == "C-C4 peak rates") & (t["demand_case"] == "B_official")].iloc[0]
    assert peak["headline_group"].startswith("NOT comparable")


def test_weak_evidence_share_and_denominators(H):
    r = H.loc[("C-C4 peak rates", "B_official")]
    assert 100 * r["weak_evidence_generation_twh"] / r["re_achieved_twh"] == pytest.approx(44.37, abs=0.01)
    p = rd(VAL / "weak_evidence_projects_c4_peak_official.csv")
    assert len(p) == 169
    assert p[p["weak_delivery_evidence"]]["generation_2035_twh_recomputed"].sum() == pytest.approx(r["weak_evidence_generation_twh"], abs=0.01)
    strong = p[~p["weak_delivery_evidence"]]
    assert strong["commissioned_mw"].sum() == pytest.approx(749.1, abs=0.5)
    b = rd(VAL / "weak_evidence_breakdown.csv")
    d = b[b["table"] == "alternative denominators"].set_index("denominator")["share_pct"]
    assert sorted(round(x, 1) for x in d) == [42.5, 44.4, 63.8, 97.8]


def test_robust_multiplier_and_effective_scenarios():
    rob = rd(SRC / "robust_results.csv").set_index("role")
    rr = rob.loc["minimum multiplier meeting 30% in EVERY scenario (robust)"]
    rc = rob.loc["minimum multiplier meeting official central case"]
    assert rr["envelope_multiplier"] == pytest.approx(1.7656, abs=1e-4)
    assert rr["robust_total_gw"] - rc["robust_total_gw"] == pytest.approx(23.006, abs=1e-3)
    assert rr["robust_capex_bn_usd"] - rc["robust_capex_bn_usd"] == pytest.approx(19.472, abs=1e-3)
    assert rob["robustness_gw_premium"].abs().max() < 1e-6          # same-multiplier premium is zero
    p = rd(SRC / "robust_per_scenario.csv")
    p = p[p["pathway"] == "shared robust"].copy()
    assert p["scenario"].nunique() == 8
    p["cond"] = p["scenario"].str.replace(r"\|delay \d", "", regex=True)
    assert (p.groupby(["envelope_multiplier", "cond"])["re_achieved_twh"].nunique() == 1).all()   # delay has no effect
    q = p[p["envelope_multiplier"].round(4) == round(rr["envelope_multiplier"], 4)].copy()
    q["margin"] = q["re_achieved_twh"] - 0.3 * q["e_2035_twh"]
    worst = q.sort_values(["margin", "scenario"]).iloc[0]
    assert worst["margin"] == pytest.approx(0.0, abs=0.01)
    assert worst["scenario"].startswith("S_stress|CF low") and worst["re_achieved_twh"] == pytest.approx(0.3 * 718.443, abs=0.01)


def test_delay_invariance_cause():
    u = rd(SRC / "project_delivery_constraints.csv")
    c3 = u[(u["deployment"] == "C-C3 plan rates") & (u["demand_case"] == "B_official") & (u["objective"] == "min_gw")]
    assert c3["window_start"].max() + 2 <= 2034
    s = rd(SRC / "sensitivity_results.csv")
    assert s[s["parameter"].str.contains("delay")]["delta_shortfall_twh"].abs().max() == 0.0


def test_capex_classes():
    iv = rd(SRC / "investment_requirements.csv").set_index(["deployment", "demand_case", "objective"])
    for d, v, gw in (("A_constant", 61.773, 89.4), ("B_official", 77.201, 111.7)):
        r = iv.loc[("A-market", d, "min_capex")]
        assert r["total_capex_bn_usd2024"] == pytest.approx(v, abs=1e-3)
        assert r["peak_annual_capex_bn_usd2024"] == pytest.approx(r["total_capex_bn_usd2024"])      # single-year, unconstrained build
        assert r["solar_capex_bn_usd2024"] / 0.691 == pytest.approx(gw, abs=0.1) and r["offshore_gw"] == 0
    d = rd(VAL / "definitive_scenario_comparison.csv").set_index("pathway")
    assert d.at["A-market (min-CAPEX)", "capex_classification"].startswith("UNCONSTRAINED LOWER-BOUND")


def test_wind_calibration_and_fragile_success():
    c = rd(SRC / "calibration_2025.csv")
    w = c[(c["technology"] == "wind") & (c["basis"] == "official (KPX)")].iloc[0]
    assert w["deviation_pct"] == pytest.approx(19.82, abs=0.01)
    fr = rd(SRC / "feasibility_frontier.csv").set_index("deployment")
    margin = fr.loc["C-C4 plan rates", "re_available_twh"] - 0.3 * 593.571
    assert margin == pytest.approx(1.47, abs=0.01)
    d = rd(VAL / "definitive_scenario_comparison.csv").set_index("pathway")
    assert d.at["C-C4 plan rates", "max_margin_vs_30pct_A_constant_twh"] == pytest.approx(margin, abs=1e-3)
    rec = rd(VAL / "headline_results_reconciliation.csv").set_index("result_id")
    assert "not robust" in rec.at["9", "interpretation_note"]


def test_reconciliation_complete_and_flags():
    rec = rd(VAL / "headline_results_reconciliation.csv").set_index("result_id")
    for rid in ("1a", "1b", "1c", "2a", "2b", "2c", "3a", "3b", "3c", "3d", "4a", "4b", "5", "6", "7", "8", "9", "V4-delay", "V8-coverage", "V6-provenance"):
        assert rid in rec.index
    assert rec.at["4a", "status"] == "pathway-specific"
    assert rec.at["V8-coverage", "status"] == "limitation-flagged" and "MIXED-BASIS" in rec.at["V8-coverage", "interpretation_note"]
    assert set(rec["status"]) <= {"confirmed", "confirmed-reframed", "pathway-specific", "reconciled", "confirmed; limitation-flagged",
                                  "limitation-flagged", "explained (historical files unchanged)"}
    d = rd(VAL / "definitive_scenario_comparison.csv")
    assert d["offshore_limit"].notna().all() and (d["offshore_limit"].str.len() > 0).all()


def test_integrated_outputs_preserved():
    m = rd(VAL / "integrated_outputs_sha256.csv")
    assert len(m) == 42
    for p, h in zip(m["path"], m["sha256"]):
        assert hashlib.sha256((REPO / p).read_bytes()).hexdigest() == h, p
