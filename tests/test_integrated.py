"""Integrated H1-H4 assessment: baselines, Phase 3B consistency, 8.76 accounting, capacity ledger, envelope and
project-MW constraints (named + unnamed), solver status vs target, independent secondary objectives, shared robust
vector, nesting-gated monotonicity, K3 benchmark and figure reproducibility from CSV."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from korea2035.integrated import analysis as A
from korea2035.integrated import data as D
from korea2035.integrated import figures as F
from korea2035.integrated import optimise as O
from korea2035.integrated import regression as RG

REPO = Path(__file__).resolve().parents[1]
RES = REPO / "results/phase3_integrated_assessment"
TOL = 1e-6


@pytest.fixture(scope="module")
def I():
    return D.load(REPO)


@pytest.fixture(scope="module")
def solved(I):
    out = {}
    for lab in ("B-e4 plan-implied", "C-C3 plan rates", "C-C4 hist rates", "A-market"):
        c = A.make(I, demand="B_official", **A.DEPLOY[lab])
        rows, lp, sol = O.run(c)
        out[lab] = (c, rows, lp, sol)
    return out


def _need(p):
    if not p.exists():
        pytest.skip(f"{p.name} not generated; run scripts/run_integrated_assessment.py")
    return pd.read_csv(p)


# ---------------- baselines and Phase 3B consistency
def test_official_baseline_2025(I):
    h = I.kpx_comp_2025
    assert sum(h[k] for k in ("solar", "wind", "hydro", "bioenergy", "marine")) == pytest.approx(57.29, abs=0.01)
    assert float(I.kpx.loc[2025, "kpx_strict_renewables_twh"]) == pytest.approx(57.29, abs=0.01)
    assert float(I.kpx_total.loc[2025]) == pytest.approx(593.57, abs=0.01)
    assert I.h_official[1] == pytest.approx(h["hydro"] + h["bioenergy"] + h["marine"])


def test_demand_cases_and_burden(I):
    E = dict(zip(I.demand["case"], I.demand["e_2035"]))
    assert E["B_official"] == pytest.approx(691.5)
    assert E["V_bp10_interp"] == pytest.approx(621.8 + (667.3 - 621.8) * 5 / 6)
    assert E["S_stress"] == pytest.approx(691.5 * 693.3 / 667.3)
    assert 0.3 * E["B_official"] == pytest.approx(207.45)
    assert 0.3 * E["B_official"] - 0.3 * E["A_constant"] == pytest.approx(29.38, abs=0.01)   # demand-growth burden
    assert 0.3 * E["B_official"] - 179.9 == pytest.approx(27.55, abs=1e-9)                   # plan gap (separate)


def test_ember_regime_regression_matches_phase3b(I):
    r = RG.regime_regression(I.b["renewable_generation_twh"], 2013, "renewable_generation", "Ember")
    p3b = pd.read_csv(REPO / "results/phase3b/historical_2035_counterfactuals.csv")
    m2 = p3b[(p3b["series"] == "renewable_generation_twh") & (p3b["model"] == "M2") & (p3b["year"] == 2035)].iloc[0]
    assert r["g_hat_twh_per_yr"] == pytest.approx(4.421, abs=1e-3)
    assert r["counterfactual_2035"] == pytest.approx(m2["point_twh"], abs=0.01)
    assert r["counterfactual_pi95_low"] == pytest.approx(m2["pi95_low"], abs=0.05)
    assert r["beta_p_hac"] < 0.001


def test_k3_plan_implied_period_rates(I):
    e4 = I.envelopes["e4_plan_implied"]
    assert e4["solar"][:5] == pytest.approx([(55.7 - 32.0) / 5] * 5)
    assert e4["solar"][5:] == pytest.approx([(72.9 - 55.7) / 6] * 5)
    assert e4["wind"][:5] == pytest.approx([(18.3 - 3.0) / 5] * 5)
    assert e4["wind"][5:] == pytest.approx([(35.5 - 18.3) / 6] * 5)
    assert sorted(I.groups["e4_plan_implied"]["wind"]) == ["offshore", "onshore"]


# ---------------- LP accounting
def test_876_conversion_and_half_year(I):
    c = A.make(I, demand="B_official", **A.DEPLOY["B-e1 sustained"])
    lp = O.LP(c)
    g, const = lp.gen_coeffs()
    for t in D.TECHS:
        assert g[lp.idx[("x", t, 2026)]] == pytest.approx(8.76 * c.cf[t])
        assert g[lp.idx[("x", t, 2035)]] == pytest.approx(8.76 * c.cf[t] * 0.5)
    assert const == pytest.approx(c.h + sum(8.76 * c.cf[t] * c.k0[t] for t in D.TECHS))


def test_solver_status_separate_from_target(solved):
    for lab, (c, rows, lp, sol) in solved.items():
        for r in rows:
            assert r["solver_status"] == 0
            assert r["target_achieved"] == (r["shortfall_twh"] == 0.0)
            assert r["re_achieved_twh"] + r["shortfall_twh"] == pytest.approx(0.3 * c.e_2035, abs=1e-3) or r["target_achieved"]
    assert not solved["C-C3 plan rates"][1][0]["target_achieved"]      # optimal solve, target missed
    assert solved["A-market"][1][0]["target_achieved"]


def test_envelopes_bind_named_plus_unnamed(solved):
    for lab in ("B-e4 plan-implied", "C-C3 plan rates", "C-C4 hist rates"):
        c, rows, lp, sol = solved[lab]
        for obj in ("min_gw", "min_capex"):
            x = sol["solutions"][obj][0].x
            for grp, caps in c.envelope.items():
                for k, y in enumerate(D.YEARS):
                    tot = sum(x[lp.idx[("x", t, y)]] for t in c.groups[grp])
                    tot += sum(x[lp.idx[("z", i, y)]] for i, p in lp.proj.iterrows() if p["tech"] in c.groups[grp])
                    assert tot <= c.m * caps[k] + TOL, (lab, obj, grp, y)


def test_project_mw_and_windows(solved):
    for lab in ("C-C3 plan rates", "C-C4 hist rates"):
        c, rows, lp, sol = solved[lab]
        for obj in ("min_gw", "min_capex"):
            u = lp.project_use(sol, obj)
            assert (u["commissioned_mw"] <= u["eligible_mw"] + 1e-3).all()
            x = sol["solutions"][obj][0].x
            for i, p in lp.proj.iterrows():
                for y in D.YEARS:
                    if not (p["window_start"] <= y <= p["window_end"]):
                        assert x[lp.idx[("z", i, y)]] <= TOL


def test_model_c_offshore_pipeline_only_and_potential_only_in_A(I):
    c = A.make(I, demand="B_official", **A.DEPLOY["C-C2 hist rates"])
    assert c.allow_unnamed.get("offshore") is None and c.potential is None
    u = A.make(I, demand="B_official", **A.DEPLOY["C-C2 plan rates + unidentified offshore"])
    assert u.allow_unnamed["offshore"] == 2030
    for lab, kw in A.DEPLOY.items():
        if kw["model"] != "A":
            assert A.make(I, demand="B_official", **kw).potential is None


def test_ledger_stock_flow(solved):
    c, rows, lp, sol = solved["C-C3 plan rates"]
    L = lp.ledger(sol, "min_gw")
    for t, g in L.groupby("tech"):
        g = g.sort_values("year")
        assert np.allclose(g["closing_stock_gw"], g["opening_stock_gw"] + g["named_pipeline_commissioned_gw"] + g["unnamed_additions_gw"] - g["retirements_gw"])
        assert np.allclose(g["opening_stock_gw"].values[1:], g["closing_stock_gw"].values[:-1])
        assert g["opening_stock_gw"].iloc[0] == pytest.approx(c.k0[t])
        r = rows[0]
        assert g["named_pipeline_commissioned_gw"].sum() == pytest.approx(r[f"{t}_named_gw"], abs=1e-6)
        assert g["unnamed_additions_gw"].sum() == pytest.approx(r[f"{t}_unnamed_gw"], abs=1e-6)


def test_ledger_csv_identity():
    L = _need(RES / "capacity_ledger.csv")
    assert np.allclose(L["closing_stock_gw"], L["opening_stock_gw"] + L["named_pipeline_commissioned_gw"] + L["unnamed_additions_gw"]
                       - L["retirements_gw"], atol=1e-5)


def test_secondary_objectives_independent(solved):
    for lab, (c, rows, lp, sol) in solved.items():
        r = {x["objective"]: x for x in rows}
        gw = {o: sum(r[o][f"{t}_added_gw"] for t in D.TECHS) for o in r}
        assert r["min_gw"]["shortfall_twh"] == pytest.approx(r["min_capex"]["shortfall_twh"], abs=1e-4)
        assert gw["min_gw"] <= gw["min_capex"] + 1e-6
        assert r["min_capex"]["indicative_capex_bn_usd2024"] <= r["min_gw"]["indicative_capex_bn_usd2024"] + 1e-6
    a = {x["objective"]: x for x in solved["A-market"][1]}
    assert a["min_capex"]["indicative_capex_bn_usd2024"] < a["min_gw"]["indicative_capex_bn_usd2024"] - 1.0   # genuinely different solutions


def test_capex_covers_named_and_unnamed(I, solved):
    c, rows, lp, sol = solved["C-C4 hist rates"]
    r = rows[0]
    exp = sum((r[f"{t}_named_gw"] + r[f"{t}_unnamed_gw"]) * I.capex_usd[t] for t in D.TECHS) / 1000
    assert r["indicative_capex_bn_usd2024"] == pytest.approx(exp, rel=1e-6)
    assert r["offshore_named_gw"] > 1.0


def test_robust_shared_vector(I):
    base = A.make(I, demand="B_official", m=1.5, **A.DEPLOY["C-C3 plan rates"])
    sc = [{"label": "off", "e_2035": 691.5, "cf": base.cf, "delay": 0},
          {"label": "stress", "e_2035": 718.44, "cf": {t: I.cf["official"][t][0] for t in D.TECHS}, "delay": 1}]
    rb = O.robust(base, sc)
    assert rb["shared_vector_check"] and rb["status"] == (0, 0)
    assert rb["worst_case_shortfall_twh"] == pytest.approx(max(p["shortfall_twh"] for p in rb["per_scenario"]), abs=1e-3)
    assert rb["per_scenario"][1]["shortfall_twh"] >= rb["per_scenario"][0]["shortfall_twh"] - 1e-6
    assert len(rb["x"]) == rb["n_shared_vars"]


def test_required_multiplier_is_threshold(I):
    c = A.make(I, demand="B_official", **A.DEPLOY["B-e4 plan-implied"])
    m = O.required_multiplier(c)
    assert 1.0 < m < 2.0
    assert O.LP(O.Config(**{**c.__dict__, "m": m})).solve()["s_star"] <= 1e-4
    assert O.LP(O.Config(**{**c.__dict__, "m": m - 0.02})).solve()["s_star"] > 1e-4


# ---------------- nesting and monotonicity
def test_nesting_from_constraint_data(I):
    n = A.nesting(I).set_index("pair")
    assert n.at["C1 within C2", "nested"] and n.at["C3 within C4", "nested"] and n.at["A-market within A-technical", "nested"]
    assert not n.at["C2 within C3", "nested"]
    assert not n.at["e1_sustained_median within e2_max_5yr", "nested"]


def test_monotonicity_only_on_nested_pairs(I):
    mono, nest = _need(RES / "monotonicity_checks.csv"), _need(RES / "nesting_checks.csv")
    ok = set(nest[nest["nested"]]["pair"])
    assert set(mono["nesting_basis"]) <= ok
    assert mono["monotone"].all()
    assert "C2 within C3" not in set(mono["nesting_basis"])


# ---------------- outputs
def test_result_files_and_principal_findings():
    h = _need(RES / "optimisation_scenario_results.csv")
    assert "e_2035_twh_x" not in h.columns
    g = h[(h["objective"] == "min_gw") & (h["demand_case"] == "B_official")].set_index("deployment")
    for lab in ("B-e1 sustained", "B-e4 plan-implied", "C-C2 hist rates", "C-C3 plan rates", "C-C4 peak rates"):
        assert not g.at[lab, "target_achieved"]
        assert (g.at[lab, "solver_status"]) == 0
    assert g.at["A-market", "target_achieved"]
    gr = _need(RES / "historical_vs_required_growth.csv").set_index("case")
    assert gr.at["official | A_constant", "acceleration_ratio"] == pytest.approx(12.078 / 5.258, abs=0.01)


@pytest.mark.parametrize("name,fn", [("fig1_historical_vs_required_growth", F.fig1), ("fig2_required_vs_feasible_deployment", F.fig2),
                                     ("fig3_feasibility_frontier", F.fig3), ("fig4_total_generation_uncertainty", F.fig4),
                                     ("fig5_optimisation_comparison", F.fig5), ("fig6_uncertainty_economics", F.fig6)])
def test_figures_reproducible_from_csv(tmp_path, name, fn):
    d = _need(RES / "figures" / f"{name}.csv")
    p = fn(d, tmp_path)
    assert Path(p).read_bytes() == (RES / "figures" / f"{name}.pdf").read_bytes()
