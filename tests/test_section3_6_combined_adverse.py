"""Tests for Section 3.6: combined technological and economic adverse scenario (scripts/section3_6_combined_adverse.py)."""
from __future__ import annotations

import hashlib
import importlib.util
import re
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("section3_6_combined_adverse", REPO / "scripts/section3_6_combined_adverse.py")
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)
YEARS, TECHS = S.YEARS, S.TECHS


@pytest.fixture(scope="module")
def X():
    return S.run()


def _gen(X, sched, cf, delay):
    b = X["b"]
    return S.P5.gen(sched, cf, b["h"], b["k0"], delay)


# 1 -------------------------------------------------------------- existing outputs unchanged
def test_existing_outputs_unchanged(X):
    for man in ("results/section3_5_economic_feasibility/phase3_revenue_lcoe_delivery/preservation_hashes_before.csv",
                "results/phase3_final_validation/integrated_outputs_sha256.csv"):
        for r in pd.read_csv(REPO / man).itertuples():
            assert hashlib.sha256((REPO / r.path).read_bytes()).hexdigest() == r.sha256, r.path
    for r in X["prov"].itertuples():
        assert hashlib.sha256((REPO / r.input).read_bytes()).hexdigest() == r.sha256, r.input
    g = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=REPO, capture_output=True, text=True)
    if g.returncode != 0:
        pytest.skip("git unavailable")
    assert g.stdout.strip() == "", g.stdout


# 2 -------------------------------------------------------------- target fixed
def test_target_remains_207_45(X):
    assert S.TARGET == pytest.approx(207.45, abs=1e-12)
    assert X["b"]["cfg"].e_2035 == 691.5
    sg = X["tech"]["S"]
    assert (sg.target_twh == S.TARGET).all() and (sg.total_generation_twh == 691.5).all()
    assert sg.at["T0", "re_twh"] == pytest.approx(207.45, abs=1e-5)


# 3 -------------------------------------------------------------- delay applied consistently
def test_offshore_delay_consistent(X):
    b, sg = X["b"], X["tech"]["S"]
    SB, cf0 = b["SB"], b["cf0"]
    manual = b["h"] + sum(8.76 * cf0[t] * (b["k0"][t] + sum(SB.at[y, t] * (1.0 if y + (t == "offshore") < 2035 else 0.5 if y + (t == "offshore") == 2035 else 0.0)
                                                            for y in YEARS)) for t in TECHS)
    assert sg.at["D1", "re_twh"] == pytest.approx(manual, abs=1e-9)
    assert sg.at["D1", "offshore_new_commissioned_after_2035_gw"] == pytest.approx(SB.at[2035, "offshore"], abs=1e-12)
    assert sg.at["D1", "solar_new_commissioned_after_2035_gw"] == 0 and sg.at["D1", "onshore_new_commissioned_after_2035_gw"] == 0
    by = X["rest"]["by_year"]
    off = by[by.technology == "Offshore wind"]
    assert (off.commissioning_year == off.year_built + 1).all()                       # restoration offshore delayed too
    assert (by[by.technology != "Offshore wind"].commissioning_year == by[by.technology != "Offshore wind"].year_built).all()
    assert off[(off.year_built == 2034)].weight_in_2035.iloc[0] == 0.5 and off[(off.year_built == 2035)].weight_in_2035.iloc[0] == 0.0


# 4 -------------------------------------------------------------- relative CF reduction
def test_cf_reduction_is_relative(X):
    cf0, cfx = X["b"]["cf0"], X["tech"]["cf_x"]
    assert cfx["onshore"] == pytest.approx(0.9 * cf0["onshore"], rel=1e-15) and cfx["onshore"] == pytest.approx(0.191506, abs=1e-6)
    assert cfx["offshore"] == pytest.approx(0.27, abs=1e-15)
    assert cfx["onshore"] != pytest.approx(cf0["onshore"] - 0.10)
    assert cfx["solar"] == cf0["solar"]


# 5 -------------------------------------------------------------- combined calculated, not hard-coded
def test_combined_generation_is_calculated(X):
    b, sg, A = X["b"], X["tech"]["S"], X["tech"]["A"].set_index("component")
    direct = _gen(X, b["SB"], X["tech"]["cf_x"], S.DELAY_STRESS)
    assert sg.at["X", "re_twh"] == pytest.approx(direct, abs=1e-12)
    d_sum = (sg.at["D1", "re_twh"] - sg.at["T0", "re_twh"]) + (sg.at["C-wind", "re_twh"] - sg.at["T0", "re_twh"])
    assert abs((sg.at["X", "re_twh"] - sg.at["T0", "re_twh"]) - d_sum) > 0.5           # not additive
    assert A.twh.iloc[2] == pytest.approx(0.1 * X["tech"]["delay_loss_central"], abs=1e-9)
    # preliminary reference numbers appear only in the REFERENCE comparison list, never as inputs
    src = (REPO / "scripts/section3_6_combined_adverse.py").read_text()
    body = re.sub(r"REFERENCE = \[.*?\n\]\n", "", src, flags=re.S)
    for token in ("189.72", "197.64", "198.54", "17.73", "17.29", "1.4944", "11.53", "12.62", "10.15", "168.91", "52.45", "1.07"):
        assert token not in body, token


# 6 -------------------------------------------------------------- restoration options reach the target
def test_restoration_options_meet_target(X):
    cfx = X["tech"]["cf_x"]
    for key in ("A", "B"):
        o = X["rest"]["opt"][key]
        assert _gen(X, o["restored"], cfx, S.DELAY_STRESS) >= S.TARGET - 1e-6
        assert o["m_r"] > X["b"]["m_star"]
    assert X["rest"]["opt"]["B"]["add"].offshore.sum() == 0
    rs = X["rest"]["summary"].set_index("option")
    assert rs.target_met_mathematically.all() and (rs.restoration_capacity_identified_in_register_gw == 0).all()


# 7 -------------------------------------------------------------- construction constraints / commissioning
def test_construction_constraints_respected(X):
    b = X["b"]
    for key, o in X["rest"]["opt"].items():
        add = o["add"]
        assert float(add.loc[:S.RESTORE_START - 1].abs().max().max()) == 0
        assert float(add.loc[:2029, "offshore"].abs().max()) == 0
        for k, y in enumerate(YEARS):
            assert o["restored"].at[y, "solar"] <= o["m_r"] * b["caps"]["solar"][k] * (1 + 1e-9) + 1e-9
            assert o["restored"].at[y, "onshore"] + o["restored"].at[y, "offshore"] <= o["m_r"] * b["caps"]["wind"][k] * (1 + 1e-9) + 1e-9
        assert (o["restored"] - b["SB"] >= -1e-12).all().all()                          # accelerated programme retained
        ind = o["independent"]
        assert b["m_star"] + ind["dm"] == pytest.approx(o["m_r"], abs=1e-7)
    u = X["rest"]["util"]
    assert u.within_m_r_limit.all()


# 8 -------------------------------------------------------------- investment consistency
def test_investment_consistent_benchmarks(X):
    IV, B = X["IV"], X["B"]
    assert set(IV.price_year) == {"2025 USD"}
    for r in IV.itertuples():
        cost = B[r.benchmark]
        assert r.total_capex_usd_bn == pytest.approx(sum(getattr(r, f"{t}_new_gw") * cost[t] for t in TECHS) / 1000, rel=1e-12)
        assert all(getattr(r, f"{t}_unit_cost_usd_per_kw") == cost[t] for t in TECHS)
    assert B["I"]["offshore"] == 2931.0 and B["M"]["offshore"] == pytest.approx(4550.2259, abs=1e-3)
    assert B["M"]["solar"] == B["I"]["solar"] and B["M"]["onshore"] == B["I"]["onshore"]
    inc = pd.read_csv(REPO / "results/section3_5_economic_feasibility/phase1_investment/incremental_investment.csv").set_index(["cost_scenario", "technology"])
    m = IV[IV.benchmark == "M"].set_index("pathway")
    assert m.at["Accelerated (m*)", "total_capex_usd_bn"] == pytest.approx(inc.at[("IRENA2025_with_Korean_offshore_median_2025USD", "Total"), "accelerated_capex_usd_bn"], abs=1e-9)
    D = X["ID"].set_index("comparison")
    row = D.loc["Restored: Option A minus Accelerated (m*)"]
    assert row["1_more_capacity_at_IRENA_unit_cost_usd_bn"] + row["2_offshore_unit_cost_premium_usd_bn"] == pytest.approx(row.total_mixed_benchmark_usd_bn, abs=1e-12)


# 9 -------------------------------------------------------------- REC-weight formula for the 85% bid
def test_auction_stress_respects_rec_weight():
    RC = S.RB.revenue_cases(S.RB.bench()).set_index("case_id")
    for ub, c85 in (("ONS-CEIL-UB", "ONS-CEIL-85"), ("OFF-CEIL-UB", "OFF-CEIL-85")):
        ceil_, w = RC.at[ub, "bid_basis_krw_per_mwh"], RC.at[ub, "rec_weight"]
        assert RC.at[c85, "bid_basis_krw_per_mwh"] == pytest.approx(0.85 * ceil_)
        assert RC.at[c85, "contract_price_nominal_krw_per_mwh"] == pytest.approx(S.RB.BASE_SMP + (0.85 * ceil_ - S.RB.BASE_SMP) * w)
        assert RC.at[c85, "contract_price_nominal_krw_per_mwh"] < 0.85 * RC.at[ub, "contract_price_nominal_krw_per_mwh"]


# 10 ------------------------------------------------------------- unstressed financial benchmarks reproduced
def test_financials_reproduce_unstressed_benchmarks(X):
    E = X["E"]
    for cid, label in (("S0", "Solar PV"), ("N0", "Onshore wind"), ("F0", "Offshore wind (Korean project median cost basis)"),
                       ("F0-LBNL", "Offshore wind (LBNL-Korea cost basis)")):
        L, R, irr = S.MS.PUBLISHED[label]
        e = E[(E.case_id == cid) & (E.real_discount_rate == 0.08)].iloc[0]
        assert round(e.lcoe_usd_per_mwh, 2) == L and round(e.lrev_usd_per_mwh, 2) == R and round(e.breakeven_real_irr_pct, 2) == irr
    s = E[E.case_id == "S0"]
    assert (s.lcoe_usd_per_mwh_change_vs_baseline == 0).all() and (s.recovery_pct_change_vs_baseline == 0).all()


# 11 ------------------------------------------------------------- IRRs recomputed when cash flows change
def test_irr_recomputed_for_stressed_cash_flows(X):
    E = X["E"][X["E"].real_discount_rate == 0.08].set_index("case_id")
    assert E.at["F-X", "breakeven_real_irr_pct"] < E.at["F0", "breakeven_real_irr_pct"] - 1
    assert E.at["N-X", "breakeven_real_irr_pct"] < E.at["N0", "breakeven_real_irr_pct"] - 1
    assert E.at["F-X-Db", "breakeven_real_irr_pct"] < E.at["F-X-Da", "breakeven_real_irr_pct"] < E.at["F-X", "breakeven_real_irr_pct"]
    I = S.L.inputs()
    RC = S.RB.revenue_cases(S.RB.bench())
    for cid, tech, short, case, cfm, dl, *_ in S.ECON_CASES:
        x = S.econ_inputs(I, RC, tech, short, case, cfm, dl)
        r = E.at[cid, "breakeven_real_irr_pct"] / 100
        assert S.npv_at_cod(x, r) == pytest.approx(0, abs=1e-6 * x["capex"])
        assert S.MS.lrev_usd(x, r) == pytest.approx(S.lcoe_usd(x, r), rel=1e-6)
    # delay variant D-b carries one year of capital cost at the valuation rate; D-a does not
    xa = S.econ_inputs(I, RC, "offshore", "Korean-median", "OFF-CEIL-85", 0.9, "D-a")
    xb = S.econ_inputs(I, RC, "offshore", "Korean-median", "OFF-CEIL-85", 0.9, "D-b")
    assert xa["lag"] == xb["lag"] == int(S.L.val(I, "contract_price_lag", "offshore")) + 1
    assert S.lcoe_usd(xb, 0.08) > S.lcoe_usd(xa, 0.08) == pytest.approx(S.L.lcoe(xa["capex"], xa["fom"], xa["vom"], xa["cf"], 0.08, 30))
    # recovery >= 100% exactly when IRR >= hurdle
    for r in X["E"].itertuples():
        assert (r.recovery_pct >= 100) == (r.breakeven_real_irr_pct / 100 >= r.real_discount_rate)


# 12 ------------------------------------------------------------- generation untouched by economic stress; all checks pass
def test_physical_and_financial_effects_separate(X):
    sg = X["tech"]["S"]
    assert set(sg.stress_type) == {"technological (changes physical generation)"}
    assert not any("capex" in c.lower() or "revenue" in c.lower() for c in sg.columns)


def test_all_validation_checks_pass(X):
    fails = [c for c in S.CHECKS if c["result"] != "PASS"]
    assert not fails, fails
