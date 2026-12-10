#!/usr/bin/env python
"""Financing sensitivity: replace the 8% real discount rate with the financing assumptions of Moon, Baik & Park (2025),
"Assessing the levelized cost of energy in South Korea", Energy Strategy Reviews 62, 101897 (LBNL).

Financing is the ONLY variable changed. Everything else (Korean CAPEX/FOM/VOM and the 2025-USD conversion, capacity
factors, 30-yr life, 20-yr contract + 10-yr merchant revenue, contract prices, price lags, inflation path, FX) is taken
unchanged from the existing model by calling its own functions (phase3_lcoe, phase3_revenue_benchmarks). Moon et al.'s
2035 cost reductions and CF improvements are NOT used.

Scenarios
  Baseline : real discount rate r = 8%; capital annualised with CRF(8%, 30).
  A        : real discount rate r_A = (1 + 4.5%)/(1 + 2.0%) - 1 (Fisher, Moon et al. nominal WACC and inflation);
             capital annualised with CRF(r_A, 30); revenue discounted at r_A.
  B        : capital annualised with Moon et al.'s fixed charge rate FCR = CRF_real(r_A, 30) x PFF (pre-tax revenue
             requirement incl. a tax gross-up); O&M unchanged; revenue discounted at r_A (the rate embedded in the FCR).
No scenario stacks WACC, CRF and FCR: A replaces the rate; B replaces the capital-annualisation factor only.

Read-only with respect to every existing script, input and result. Writes only to
results/section3_5_economic_feasibility/financing_sensitivity_moon2025/.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import brentq

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts/economics"))
import phase3_lcoe as A  # noqa: E402
import phase3_revenue_benchmarks as RB  # noqa: E402

P2 = A.P2
OUT = REPO / "results/section3_5_economic_feasibility/financing_sensitivity_moon2025"
PAPER = "data/economics/raw/lbnl_assessing_lcoe_south_korea_2026.pdf"

# ---------------------------------------------------------------- Moon et al. (2025) financial inputs (renewables)
# Section 3.4.1 and Table 2 (PV 1 MW, land-based WT, fixed offshore WT columns); Appendix A Table A.1 for formulas.
MOON = {
    "debt_fraction": 0.80,                 # Table 2 / sec. 3.4.1
    "rore": 0.08,                          # Table 2 / sec. 3.4.1
    "debt_rate_nominal": 0.044,            # Table 2 "Nominal interest rate", renewables
    "tax_rate": 0.19,                      # Table 2 / sec. 3.4.1 (Table A.1 prints 25.7% = NREL ATB default; see report)
    "tax_rate_tableA1": 0.257,
    "inflation": 0.02,                     # Table 2 / sec. 3.4.1 (core inflation)
    "wacc_nominal_reported": 0.045,        # Table 2
    "crf_nominal_reported": 0.061,         # Table 2 "Nominal Capital Recovery Factor"
    "crf_real_reported_range": (0.045, 0.047),  # sec. 3.4.1; 4.7% in sec. 4.4
    "pff_reported": 1.081,                 # Table 2 / sec. 3.4.1
    "fcr_reported": 0.051,                 # Tables 3-4
    "depreciation_years": 20,              # sec. 3.4.1: straight line, 5% per year over 20 years
    "recovery_period": 30,                 # Table 2
    "cff": {"solar": 1.027, "onshore": 1.045, "offshore": 1.073},  # Table 2 (supplementary only)
}

# Table 4 rows of the existing model (Appendix D, Part E table D.4): cost set x revenue case.
TABLE4 = [
    ("solar", "LBNL-Korea", "SOL-AWARD-W1.0", "Solar PV"),
    ("onshore", "LBNL-Korea", "ONS-CEIL-UB", "Onshore wind"),
    ("offshore", "LBNL-Korea", "OFF-CEIL-UB", "Offshore wind (LBNL-Korea cost basis)"),
    ("offshore", "Korean-median", "OFF-CEIL-UB", "Offshore wind (Korean project median cost basis)"),
]
# Unrounded published baseline (Appendix D, Part E, table D.4). The script halts if it cannot reproduce them.
PUBLISHED = {
    "Solar PV": (80.21, 87.38, 9.31),
    "Onshore wind": (109.65, 102.29, 7.01),
    "Offshore wind (LBNL-Korea cost basis)": (186.57, 156.68, 5.35),
    "Offshore wind (Korean project median cost basis)": (189.56, 156.68, 5.14),
}
R_BASE = 0.08
CONTRACT_TERM = 20


# ---------------------------------------------------------------- finance algebra (Moon et al. Appendix A, Table A.1)
def crf(r: float, n: int) -> float:
    return P2.crf(r, n)


def fisher_real(nominal: float, infl: float) -> float:
    return (1 + nominal) / (1 + infl) - 1


def wacc_appendix_a(df: float, rore: float, d_nom: float, tr: float, i: float, rore_is_real: bool) -> dict:
    """Table A.1: WACC_real = [1 + (1-DF)((1+RORE)(1+i)-1) + DF((1+IR)(1+i)-1)(1-TR)]/(1+i) - 1, IR = (1+d)/(1+i) - 1.
    The bracket is the nominal after-tax WACC. rore_is_real=False treats the 8% RORE as already nominal."""
    ir = fisher_real(d_nom, i)
    eq_nom = (1 + rore) * (1 + i) - 1 if rore_is_real else rore
    debt_nom = (1 + ir) * (1 + i) - 1
    nominal = (1 - df) * eq_nom + df * debt_nom * (1 - tr)
    return {"wacc_nominal": nominal, "wacc_real": (1 + nominal) / (1 + i) - 1, "equity_nominal": eq_nom, "debt_nominal": debt_nom}


def pvd_straight_line(wacc_real: float, i: float, years: int) -> float:
    """Table A.1: PVD = sum_y FD_y / [(1+WACC)(1+i)]^y, FD_y = 1/years (straight line, first deduction in year 1)."""
    y = np.arange(1, years + 1)
    return float(((1.0 / years) / ((1 + wacc_real) * (1 + i)) ** y).sum())


def pff(tr: float, pvd: float, itc: float = 0.0) -> float:
    """Table A.1: PFF = [1 - TR*PVD*(1 - ITC/2) - ITC]/(1 - TR). ITC = 0 in Moon et al."""
    return (1 - tr * pvd * (1 - itc / 2) - itc) / (1 - tr)


def moon_params() -> dict:
    m = MOON
    i, n = m["inflation"], m["recovery_period"]
    r_a = fisher_real(m["wacc_nominal_reported"], i)                    # headline Scenario A rate (user specification)
    w_nom_rore = wacc_appendix_a(m["debt_fraction"], m["rore"], m["debt_rate_nominal"], m["tax_rate"], i, rore_is_real=False)
    w_real_rore = wacc_appendix_a(m["debt_fraction"], m["rore"], m["debt_rate_nominal"], m["tax_rate"], i, rore_is_real=True)
    pvd_a = pvd_straight_line(r_a, i, m["depreciation_years"])
    pff_a = pff(m["tax_rate"], pvd_a)
    pvd_u = pvd_straight_line(w_nom_rore["wacc_real"], i, m["depreciation_years"])
    pff_u = pff(m["tax_rate"], pvd_u)
    pff_257 = pff(m["tax_rate_tableA1"], pvd_a)
    return {
        "r_A": r_a, "r_unrounded": w_nom_rore["wacc_real"], "wacc_nominal_unrounded": w_nom_rore["wacc_nominal"],
        "wacc_nominal_if_rore_real": w_real_rore["wacc_nominal"], "wacc_real_if_rore_real": w_real_rore["wacc_real"],
        "crf_base": crf(R_BASE, n), "crf_real_A": crf(r_a, n), "crf_real_unrounded": crf(w_nom_rore["wacc_real"], n),
        "crf_nominal_4p5": crf(m["wacc_nominal_reported"], n),
        "pvd_A": pvd_a, "pff_A": pff_a, "fcr_B": crf(r_a, n) * pff_a,
        "pvd_unrounded": pvd_u, "pff_unrounded": pff_u, "fcr_unrounded": crf(w_nom_rore["wacc_real"], n) * pff_u,
        "pff_if_tr_25p7": pff_257,
        "fcr_wrong_nominal_crf_x_pff": crf(m["wacc_nominal_reported"], n) * pff_a,
        # nuclear / coal cross-checks of the Table 2 "nominal CRF" row (4.0% nominal WACC)
        "crf_nominal_coal_30": crf(0.04, 30), "crf_nominal_nuclear_60": crf(0.04, 60),
        "fcr_nuclear_check": crf(fisher_real(0.04, i), 60) * 1.076,
    }


def params_table(p: dict) -> pd.DataFrame:
    m = MOON
    rows = [
        ("Nominal WACC (RE)", "4.5%", p["wacc_nominal_unrounded"], "Table A.1 bracket with RORE 8% treated as nominal; debt 4.4% x (1-19%); DF 80%", "reproduces 4.5% after rounding"),
        ("Nominal WACC if RORE 8% were real", "-", p["wacc_nominal_if_rore_real"], "Table A.1 read literally ((1+RORE)(1+i)-1)", "does NOT reproduce 4.5%: paper's 8% RORE is effectively nominal"),
        ("Real WACC (Fisher on rounded 4.5%) = Scenario A rate", "-", p["r_A"], "(1.045/1.02) - 1", "headline; equals model constant P2.LBNL_REAL"),
        ("Real WACC (unrounded)", "-", p["r_unrounded"], "(1+4.4512%)/1.02 - 1", "note-level sensitivity"),
        ("Nominal CRF, 30 yr at 4.5%", "6.1%", p["crf_nominal_4p5"], "CRF(4.5%, 30)", "Table 2 row is a NOMINAL annuity factor"),
        ("Nominal CRF coal, 30 yr at 4.0%", "5.8%", p["crf_nominal_coal_30"], "CRF(4.0%, 30)", "confirms Table 2 row is nominal"),
        ("Nominal CRF nuclear, 60 yr at 4.0%", "4.5%", p["crf_nominal_nuclear_60"], "CRF(4.0%, 60)", "confirms Table 2 row is nominal"),
        ("Real CRF, 30 yr at r_A", "4.5-4.7% (sec. 3.4.1); 4.7% (sec. 4.4)", p["crf_real_A"], "CRF(2.451%, 30)", "this, not 6.1%, enters the FCR"),
        ("Present value of depreciation (at 4.5%)", "-", p["pvd_A"], "sum_{y=1..20} 0.05/(1.045)^y", "straight line 5%/yr over 20 yr (sec. 3.4.1)"),
        ("Project finance factor (TR 19%, 4.5% WACC)", "1.081", p["pff_A"], "(1 - 0.19 x PVD)/(1 - 0.19)", "1.082: consistent with r_A; paper's 1.081 comes from the unrounded WACC"),
        ("Present value of depreciation (at unrounded 4.451%)", "-", p["pvd_unrounded"], "sum_{y=1..20} 0.05/(1.044512)^y", ""),
        ("Project finance factor (TR 19%, unrounded WACC)", "1.081", p["pff_unrounded"], "(1 - 0.19 x PVD)/(1 - 0.19)", "reproduces 1.081"),
        ("Project finance factor if TR = 25.7% (Table A.1)", "-", p["pff_if_tr_25p7"], "(1 - 0.257 x PVD)/(1 - 0.257)", "does NOT reproduce 1.081: Table A.1 25.7% is the NREL ATB default"),
        ("Fixed charge rate = Scenario B factor", "5.1%", p["fcr_B"], "CRF_real(r_A, 30) x PFF(4.5%)", "5.136%: built on the same rate as Scenario A"),
        ("Fixed charge rate (unrounded WACC)", "5.1%", p["fcr_unrounded"], "CRF_real(2.403%, 30) x PFF(4.451%)", "reproduces the paper's 5.1% exactly (5.100%)"),
        ("Nuclear FCR check", "3.1%", p["fcr_nuclear_check"], "CRF_real(1.96%, 60) x 1.076", "confirms FCR is built from the REAL CRF"),
        ("INVALID: nominal CRF x PFF", "-", p["fcr_wrong_nominal_crf_x_pff"], "6.1% x 1.081", "would double-count inflation in a real model; not used"),
        ("Baseline CRF, 30 yr at 8% real", "-", p["crf_base"], "CRF(8%, 30)", "existing model"),
    ]
    return pd.DataFrame(rows, columns=["parameter", "paper_value", "derived_value", "formula", "check"])


# ---------------------------------------------------------------- model wiring (existing functions only)
def _case_inputs(I, RC, tech, cost_short, rev_case) -> dict:
    s = next(c for c in A.cost_sets(I) if c["tech"] == tech and c["short"] == cost_short)
    rc = RC[(RC.tech == tech) & (RC.case_id == rev_case)].iloc[0]
    x = {
        "capex": s["capex"], "fom": s["fom"], "vom": s["vom"], "cf": A.cf(I, tech), "n": int(A.val(I, "asset_life", tech)),
        "lag": int(A.val(I, "contract_price_lag", tech)), "infl": float(A.val(I, "inflation_kr", "all")),
        "P": float(rc.contract_price_nominal_krw_per_mwh), "y0": int(rc.price_year_y0), "merchant": A.merchant_real_smp(),
        "cff": float(A.val(I, "construction_finance_factor", tech)), "cost_set": s["cost_set"],
    }
    if int(A.val(I, "contract_term", "all")) != CONTRACT_TERM or abs(x["cff"] - MOON["cff"][tech]) > 1e-12:
        raise SystemExit("model inputs differ from the assumed contract term / Moon et al. CFF")
    return x


def lrev_usd(x: dict, r: float) -> float:
    return A.levelised_revenue(x["P"], x["y0"], x["lag"], x["infl"], r, x["n"], CONTRACT_TERM, x["merchant"]) / A.FX_2025


def lcoe_parts(x: dict, factor: float, capex_mult: float = 1.0) -> tuple[float, float, float]:
    """(capital, O&M, total) in USD/MWh for a given capital-annualisation factor (CRF or FCR)."""
    g = 8.76 * x["cf"]
    cap = x["capex"] * capex_mult * factor / g
    om = x["fom"] / g + x["vom"]
    return cap, om, cap + om


def breakeven_irr(x: dict) -> float:
    r, flag = A.breakeven_rate(x["P"], x["y0"], x["lag"], x["infl"], x["n"], CONTRACT_TERM, x["merchant"], x["capex"], x["fom"], x["vom"], x["cf"])
    if flag != "solved":
        raise RuntimeError(flag)
    return r


def breakeven_aftertax_wacc(x: dict) -> float:
    """Real WACC r at which LREV(r) = (CAPEX x CRF(r) x PFF(r) + FOM)/(8.76 CF) + VOM, PFF(r) per Table A.1 with TR 19%.
    This is the FCR analogue of the break-even rate: an after-tax, PFF-adjusted cost-of-capital hurdle, NOT a project IRR."""
    def f(r):
        p = pff(MOON["tax_rate"], pvd_straight_line(r, MOON["inflation"], MOON["depreciation_years"]))
        return lrev_usd(x, r) - lcoe_parts(x, crf(r, x["n"]) * p)[2]
    return brentq(f, 1e-6, 0.30, xtol=1e-10)


def run() -> dict:
    I = A.inputs()
    RC = RB.revenue_cases(RB.bench())
    p = moon_params()
    scen = {
        "Baseline (8% real)": dict(r=R_BASE, factor=p["crf_base"], kind="CRF"),
        "A: Moon WACC 4.5% nominal -> 2.451% real": dict(r=p["r_A"], factor=p["crf_real_A"], kind="CRF"),
        "B: Moon FCR (CRF_real x PFF)": dict(r=p["r_A"], factor=p["fcr_B"], kind="FCR"),
        "A-note: unrounded WACC 4.451% -> 2.403% real": dict(r=p["r_unrounded"], factor=p["crf_real_unrounded"], kind="CRF"),
        "B-note: FCR rounded to 5.1%": dict(r=p["r_A"], factor=MOON["fcr_reported"], kind="FCR"),
    }
    res, dec, irr, supp = [], [], [], []
    for tech, cs, rcid, label in TABLE4:
        x = _case_inputs(I, RC, tech, cs, rcid)
        base_cap, base_om, base_L = lcoe_parts(x, p["crf_base"])
        base_R = lrev_usd(x, R_BASE)
        pub = PUBLISHED[label]
        if not (round(base_L, 2) == pub[0] and round(base_R, 2) == pub[1]):
            raise SystemExit(f"Baseline not reproduced for {label}: {base_L:.4f}/{base_R:.4f} vs {pub}")
        irr_pre = breakeven_irr(x)
        if round(irr_pre * 100, 2) != pub[2]:
            raise SystemExit(f"Break-even IRR not reproduced for {label}: {irr_pre:.6f} vs {pub[2]}")
        for sname, sc in scen.items():
            cap, om, L = lcoe_parts(x, sc["factor"])
            R = lrev_usd(x, sc["r"])
            res.append({"technology": label, "cost_set": x["cost_set"], "revenue_case": rcid, "scenario": sname,
                        "real_discount_rate": sc["r"], "capital_factor_type": sc["kind"], "capital_factor": sc["factor"],
                        "capex_usd_per_kw": x["capex"], "fom_usd_per_kw_yr": x["fom"], "capacity_factor": x["cf"],
                        "annualised_capital_usd_per_kw_yr": x["capex"] * sc["factor"],
                        "capital_usd_per_mwh": cap, "om_usd_per_mwh": om, "lcoe_usd_per_mwh": L, "lrev_usd_per_mwh": R, "recovery": R / L,
                        "d_lcoe_usd": L - base_L, "d_lcoe_pct": L / base_L - 1, "d_lrev_usd": R - base_R, "d_lrev_pct": R / base_R - 1,
                        "d_recovery_pp": (R / L - base_R / base_L) * 100,
                        "comparability": "like-for-like (one real rate on both sides)" if sc["kind"] == "CRF" else
                                         "indicative: LCOE includes PFF tax gross-up absent from baseline"})
        # decomposition (A and B against baseline)
        capA, _, LA = lcoe_parts(x, p["crf_real_A"])
        capB, _, LB = lcoe_parts(x, p["fcr_B"])
        RA = lrev_usd(x, p["r_A"])
        g = 8.76 * x["cf"]
        dec.append({
            "technology": label, "baseline_lcoe": base_L, "baseline_capital": base_cap, "baseline_om": base_om,
            "baseline_capital_share": base_cap / base_L,
            "capital_return_of_capital_usd_per_mwh": x["capex"] / x["n"] / g,
            "capital_return_on_capital_8pct_usd_per_mwh": x["capex"] * (p["crf_base"] - 1 / x["n"]) / g,
            "A_d_lcoe_rate_effect": capA - base_cap, "A_d_om": 0.0, "A_d_lcoe_pct": LA / base_L - 1,
            "A_share_of_lcoe_change_from_financing": 1.0,
            "B_d_lcoe_rate_effect": capA - base_cap, "B_d_lcoe_pff_tax_effect": capB - capA, "B_d_lcoe_total": LB - base_L, "B_d_lcoe_pct": LB / base_L - 1,
            "A_d_lrev": RA - base_R,
            "A_d_recovery_from_cost_side_pp": (base_R / LA - base_R / base_L) * 100,
            "A_d_recovery_from_revenue_side_pp": ((RA - base_R) / LA) * 100,
            "A_d_recovery_total_pp": (RA / LA - base_R / base_L) * 100,
        })
        bt = breakeven_aftertax_wacc(x)
        irr.append({"technology": label, "breakeven_project_irr_real_pretax_baseline": irr_pre,
                    "breakeven_project_irr_real_pretax_A": breakeven_irr(x), "breakeven_project_irr_real_pretax_B": breakeven_irr(x),
                    "published_table4_pct": pub[2], "hurdle_baseline": R_BASE, "hurdle_A_and_B": p["r_A"],
                    "irr_minus_hurdle_baseline_pp": (irr_pre - R_BASE) * 100, "irr_minus_hurdle_A_pp": (irr_pre - p["r_A"]) * 100,
                    "breakeven_aftertax_real_wacc_with_pff": bt, "aftertax_wacc_minus_r_A_pp": (bt - p["r_A"]) * 100,
                    "note": "IRR is a property of the unchanged cash flows; only the hurdle changes. After-tax PFF-based rate is a WACC hurdle, not a project IRR."})
        for sname, factor, r in (("A + CFF (supplementary)", p["crf_real_A"], p["r_A"]), ("B + CFF (supplementary)", p["fcr_B"], p["r_A"]),
                                 ("Baseline + CFF (supplementary)", p["crf_base"], R_BASE)):
            _, _, L = lcoe_parts(x, factor, capex_mult=x["cff"])
            R = lrev_usd(x, r)
            supp.append({"technology": label, "scenario": sname, "cff": x["cff"], "lcoe_usd_per_mwh": L, "lrev_usd_per_mwh": R, "recovery": R / L,
                         "note": "construction finance factor (Moon et al. Table 2) applied to CAPEX; NOT part of baseline or headline scenarios"})
    # cost-side context from the existing model's IRENA cost set at the baseline 8% (no new assumption)
    ctx = []
    for tech in ("solar", "onshore", "offshore"):
        rcid = {"solar": "SOL-AWARD-W1.0", "onshore": "ONS-CEIL-UB", "offshore": "OFF-CEIL-UB"}[tech]
        for cs in ("IRENA", "LBNL-Korea") + (("Korean-median",) if tech == "offshore" else ()):
            x = _case_inputs(I, RC, tech, cs, rcid)
            for rl, r, fac in (("8% real", R_BASE, p["crf_base"]), ("A 2.451% real", p["r_A"], p["crf_real_A"])):
                L = lcoe_parts(x, fac)[2]
                ctx.append({"technology": A.NAME[tech], "cost_set_short": cs, "capex_usd_per_kw": x["capex"], "rate": rl,
                            "lcoe_usd_per_mwh": L, "lrev_usd_per_mwh": lrev_usd(x, r), "recovery": lrev_usd(x, r) / L})
    return {"params": p, "results": pd.DataFrame(res), "decomposition": pd.DataFrame(dec), "irr": pd.DataFrame(irr),
            "supplementary_cff": pd.DataFrame(supp), "cost_context": pd.DataFrame(ctx)}


def cross_check_existing(out: dict) -> pd.DataFrame:
    """Scenario A must equal the existing model's 'LBNL 2.45% real (reference)' rows (lcoe_results.csv, revenue_coverage.csv)."""
    d = A.OUT
    L = pd.read_csv(d / "lcoe_results.csv")
    C = pd.read_csv(d / "revenue_coverage.csv")
    rows = []
    for tech, cs, rcid, label in TABLE4:
        a = out["results"][(out["results"].technology == label) & (out["results"].scenario.str.startswith("A:"))].iloc[0]
        l = L[(L.technology == A.NAME[tech]) & (L.cost_set_short == cs) & (L.cf_case == "central") & (L.life_case == "asset life 30 yr")
              & (L.rate_label == "LBNL 2.45% real (reference)")].lcoe_usd_per_mwh_2025.iloc[0]
        c = C[(C.technology == A.NAME[tech]) & (C.cost_set_short == cs) & (C.revenue_case == rcid) & (C.rate_label == "LBNL 2.45% real (reference)")]
        cov = float(c.revenue_coverage_ratio.iloc[0]) if len(c) else np.nan
        rows.append({"technology": label, "lcoe_A": a.lcoe_usd_per_mwh, "lcoe_existing_reference": l, "lcoe_abs_diff": abs(a.lcoe_usd_per_mwh - l),
                     "recovery_A": a.recovery, "recovery_existing_reference": cov, "recovery_abs_diff": abs(a.recovery - cov)})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- report
def _f(v, d=2):
    return f"{v:,.{d}f}"


def write_report(out: dict, xc: pd.DataFrame) -> str:
    p, R, D, IRR, S, CTX = out["params"], out["results"], out["decomposition"], out["irr"], out["supplementary_cff"], out["cost_context"]
    techs = [t[3] for t in TABLE4]
    head = ["Baseline (8% real)", "A: Moon WACC 4.5% nominal -> 2.451% real", "B: Moon FCR (CRF_real x PFF)"]
    L = []
    w = L.append
    w("# Financing sensitivity: Moon, Baik & Park (2025) assumptions applied to the Korean LCOE/LREV model\n")
    w(f"Generated by `scripts/economics/phase3_financing_sensitivity_moon2025.py`. Paper: `{PAPER}` "
      "(Energy Strategy Reviews 62 (2025) 101897). Model: `scripts/economics/phase3_lcoe.py`, `phase3_revenue_benchmarks.py`; "
      "inputs `data/economics/phase3/lcoe_inputs.csv`, `revenue_benchmarks.csv`. All values are constant (real) 2025 US$/MWh; "
      "KRW converted at 1,422.44 KRW/USD (model `FX_2025`). **Financing is the only variable changed.**\n")

    w("## 1. Verification of the paper's financial method\n")
    w("| Parameter | Paper | Derived | Formula | Check |\n|---|---|---|---|---|")
    for r in params_table(p).itertuples():
        w(f"| {r.parameter} | {r.paper_value} | {r.derived_value:.5f} | {r.formula} | {r.check} |")
    w("")
    w("Findings:\n")
    w(f"1. **WACC.** Table A.1's bracket is the nominal after-tax WACC. With DF 80%, RORE 8%, debt 4.4% nominal and TR 19% it equals "
      f"{p['wacc_nominal_unrounded']*100:.3f}%, which the paper rounds to 4.5%. This requires the 8% RORE to be treated as nominal. "
      f"Read literally, Table A.1 inflates RORE again ((1+RORE)(1+i)−1), which would give {p['wacc_nominal_if_rore_real']*100:.2f}% and does not match Table 2.")
    w(f"2. **Real rate.** Fisher on the rounded 4.5% gives r_A = 1.045/1.02 − 1 = {p['r_A']*100:.4f}% (Scenario A, as specified). "
      f"The unrounded WACC gives {p['r_unrounded']*100:.4f}%; it is reported as a note-level sensitivity.")
    w(f"3. **CRF.** Table 2's \"Nominal CRF 6.1%\" is CRF(4.5% nominal, 30) = {p['crf_nominal_4p5']*100:.3f}%. The coal (5.8%) and nuclear (4.5%) entries "
      f"confirm the row is nominal. The FCR is instead built from the **real** CRF: CRF({p['r_A']*100:.3f}%, 30) = {p['crf_real_A']*100:.3f}% "
      "(\"4.5–4.7%\", sec. 3.4.1; \"4.7%\", sec. 4.4). Nuclear confirms this: CRF_real(1.96%, 60) × 1.076 = "
      f"{p['fcr_nuclear_check']*100:.2f}% ≈ 3.1%. **The 6.1% must never enter a real model.** Multiplying it by the PFF "
      f"({p['fcr_wrong_nominal_crf_x_pff']*100:.2f}%) would double-count inflation.")
    w(f"4. **PFF.** Straight-line 5%/yr depreciation over 20 years is discounted at the nominal WACC. At the unrounded {p['wacc_nominal_unrounded']*100:.3f}% "
      f"this gives PVD = {p['pvd_unrounded']:.4f} and PFF = (1 − 0.19·PVD)/0.81 = {p['pff_unrounded']:.4f}, which reproduces 1.081. At the rounded 4.5%, PFF = {p['pff_A']:.4f}. "
      f"Table A.1 prints TR = 25.7% (the NREL ATB default); that would give PFF = {p['pff_if_tr_25p7']:.4f}, so the paper's numbers use 19%. "
      "Per sec. 3.4.1, the PFF is the paper's only tax effect: profit taxes are not costed.")
    w(f"5. **FCR** = CRF_real × PFF. With the unrounded WACC, {p['crf_real_unrounded']:.5f} × {p['pff_unrounded']:.4f} = {p['fcr_unrounded']*100:.3f}%, "
      "which is exactly the paper's 5.1%: the paper computed with unrounded inputs. "
      f"The headline Scenario B builds the FCR on the same rate as Scenario A (r_A), giving {p['crf_real_A']:.5f} × {p['pff_A']:.4f} = {p['fcr_B']*100:.3f}%, "
      "so A and B differ only by the PFF. The paper-exact 5.1% is reported as \"B-note\".")
    w("6. **Distinct concepts.** The WACC is a discount rate. The CRF is the annuity that recovers $1 of capital at that rate over the recovery period. "
      "The FCR is CRF × PFF: the annual pre-tax revenue per $ of capital, including the depreciation-tax gross-up. "
      "Scenario A changes the rate only. Scenario B swaps CRF(8%) for the FCR only. Nothing is stacked.")
    w("7. **CAPEX.** The paper's CAPEX includes its construction finance factor (for example, offshore 4,985 × 1.073 = 5,351, Table 3). "
      "The baseline model excludes the CFF, so the headline scenarios exclude it too. CFF-inclusive results are in §6 only.\n")

    w("## 2. Formulas and substitutions\n")
    w("- LCOE = (CAPEX × X + FOM)/(8.76 × CF) + VOM, where X = CRF(r, 30) (baseline, A) or FCR (B). Source: `phase3_lcoe.lcoe`.")
    w("- CRF(r, n) = r(1+r)^n/((1+r)^n − 1). Source: `phase2_financing.crf`.")
    w("- LREV(r) = Σ_t v_t·p_t / Σ_t v_t, v_t = (1+r)^−t. For t ≤ 20, p_t = P_nom/(1.02)^((y0−2025)+lag+t−1); for t = 21–30, p_t = real SMP 2018–25 mean. Source: `phase3_lcoe.levelised_revenue`.")
    w("- Recovery = LREV/LCOE = PV(revenue)/PV(cost) at the same real rate. Break-even IRR solves LREV(r) = LCOE(r). Source: `phase3_lcoe.breakeven_rate`.")
    w(f"- CRF(8%, 30) = {p['crf_base']:.6f}; CRF(r_A, 30) = {p['crf_real_A']:.6f}; FCR = {p['fcr_B']:.6f}.\n")
    w("| Technology | CAPEX US$/kW | FOM US$/kW-yr | CF | Baseline capital = CAPEX×0.08883/(8.76·CF) | A capital | B capital | O&M (all) |")
    w("|---|---|---|---|---|---|---|---|")
    for t in techs:
        rr = R[R.technology == t].set_index("scenario")
        b, a, bb = rr.loc[head[0]], rr.loc[head[1]], rr.loc[head[2]]
        w(f"| {t} | {_f(b.capex_usd_per_kw,1)} | {_f(b.fom_usd_per_kw_yr)} | {b.capacity_factor:.4f} | "
          f"{_f(b.capex_usd_per_kw,1)}×{p['crf_base']:.5f}/(8.76×{b.capacity_factor:.4f}) = {_f(b.capital_usd_per_mwh)} | "
          f"{_f(a.capital_usd_per_mwh)} | {_f(bb.capital_usd_per_mwh)} | {_f(b.om_usd_per_mwh)} |")
    w("\nInputs come from `lcoe_inputs.csv`:\n"
      "- `capex_LBNL_Korea_OCC`, converted by `lbnl_conversion()` × 0.8950\n"
      "- `capex_Korean_offshore_median`\n"
      "- `fom_LBNL_Korea` × 0.8950\n"
      "- `cf_central`, `asset_life`, `contract_price_lag`\n\n"
      "Revenue cases come from `revenue_benchmarks.csv` via `revenue_cases()`: SOL-AWARD-W1.0, ONS-CEIL-UB and OFF-CEIL-UB.\n")

    w("## 3. Results\n")
    w("### 3.1 Comparison table (US$/MWh, constant 2025)\n")
    w("| Technology | Scenario | Real rate | Capital factor | Annualised capital US$/kW-yr | LCOE | ΔLCOE | ΔLCOE % | LREV | ΔLREV | ΔLREV % | Recovery | Δ pp |")
    w("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for t in techs:
        for s in head:
            r = R[(R.technology == t) & (R.scenario == s)].iloc[0]
            w(f"| {t} | {s} | {r.real_discount_rate*100:.3f}% | {r.capital_factor_type} {r.capital_factor*100:.3f}% | {_f(r.annualised_capital_usd_per_kw_yr)} | "
              f"{_f(r.lcoe_usd_per_mwh)} | {_f(r.d_lcoe_usd)} | {r.d_lcoe_pct*100:.1f}% | {_f(r.lrev_usd_per_mwh)} | {_f(r.d_lrev_usd)} | {r.d_lrev_pct*100:.1f}% | "
              f"{r.recovery*100:.1f}% | {r.d_recovery_pp:+.1f} |")
    w("\nNote-level variants (the unrounded WACC, and the FCR rounded to 5.1%):\n")
    w("| Technology | Scenario | LCOE | LREV | Recovery |\n|---|---|---|---|---|")
    for t in techs:
        for s in ("A-note: unrounded WACC 4.451% -> 2.403% real", "B-note: FCR rounded to 5.1%"):
            r = R[(R.technology == t) & (R.scenario == s)].iloc[0]
            w(f"| {t} | {s} | {_f(r.lcoe_usd_per_mwh)} | {_f(r.lrev_usd_per_mwh)} | {r.recovery*100:.1f}% |")

    w("\n### 3.2 Scenario B comparability\n")
    w("The FCR is a pre-tax revenue requirement, and LREV is pre-tax revenue, so the B recovery ratio is internally coherent. "
      f"It is **not** like-for-like with the baseline, however. The baseline's 8% real rate carries no explicit tax treatment, whereas the FCR adds the PFF gross-up "
      f"(+{(p['pff_A']-1)*100:.1f}% on annualised capital). The B-vs-baseline difference therefore mixes a rate effect with a tax effect; §4 separates them. "
      "Revenue in B is discounted at r_A, the rate embedded in the FCR's CRF. Discounting at any other rate would mix two financing assumptions.\n")

    w("## 4. Attribution of the LCOE change\n")
    w("Only the capital-annualisation factor changes, so **100% of every ΔLCOE comes from financing**. The O&M term "
      "(FOM/(8.76·CF) + VOM) is identical across scenarios.\n")
    w("| Technology | Baseline LCOE | Capital share | Return OF capital (CAPEX/30) | Return ON capital at 8% | A: rate effect | A: Δ% | B: rate effect | B: PFF tax effect | B: total | B: Δ% |")
    w("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in D.itertuples():
        w(f"| {r.technology} | {_f(r.baseline_lcoe)} | {r.baseline_capital_share*100:.1f}% | {_f(r.capital_return_of_capital_usd_per_mwh)} | "
          f"{_f(r.capital_return_on_capital_8pct_usd_per_mwh)} | {_f(r.A_d_lcoe_rate_effect)} | {r.A_d_lcoe_pct*100:.1f}% | {_f(r.B_d_lcoe_rate_effect)} | "
          f"+{_f(r.B_d_lcoe_pff_tax_effect)} | {_f(r.B_d_lcoe_total)} | {r.B_d_lcoe_pct*100:.1f}% |")
    w("\nThe recovery-ratio change in Scenario A splits additively into a cost-side and a revenue-side effect:\n")
    w("- **Cost side:** LREV_8 ÷ LCOE_A − LREV_8 ÷ LCOE_8.")
    w("- **Revenue side:** (LREV_A − LREV_8) ÷ LCOE_A. LREV changes only because a lower rate re-weights the declining real contract price toward later contract years and the merchant tail.\n")
    w("| Technology | ΔLREV (A) | Δ recovery from cost side (pp) | Δ recovery from revenue side (pp) | Total (pp) |\n|---|---|---|---|---|")
    for r in D.itertuples():
        w(f"| {r.technology} | {_f(r.A_d_lrev)} | {r.A_d_recovery_from_cost_side_pp:+.1f} | {r.A_d_recovery_from_revenue_side_pp:+.1f} | {r.A_d_recovery_total_pp:+.1f} |")

    w("\n## 5. Break-even project IRR\n")
    w("| Technology | Break-even IRR (real, pre-tax, unlevered): baseline / A / B | Table 4 | IRR − 8% hurdle | IRR − 2.451% hurdle | After-tax break-even real WACC with PFF |")
    w("|---|---|---|---|---|---|")
    for r in IRR.itertuples():
        w(f"| {r.technology} | {r.breakeven_project_irr_real_pretax_baseline*100:.2f}% / {r.breakeven_project_irr_real_pretax_A*100:.2f}% / "
          f"{r.breakeven_project_irr_real_pretax_B*100:.2f}% | {r.published_table4_pct:.2f}% | {r.irr_minus_hurdle_baseline_pp:+.2f} pp | "
          f"{r.irr_minus_hurdle_A_pp:+.2f} pp | {r.breakeven_aftertax_real_wacc_with_pff*100:.2f}% |")
    w("\n**The break-even project IRRs do not change.** The IRR is the rate at which the PV of the project's own cash flows is zero "
      "(−CAPEX at COD, then revenue × generation − FOM). It does not depend on any assumed discount rate, and none of those cash flows change. "
      "What changes is the **hurdle** the IRR is compared against: 8% real in the baseline, 2.451% real in A and B. "
      "Recovery ≥ 100% holds exactly when IRR ≥ hurdle. "
      "The last column gives the FCR analogue: the real WACC at which revenue covers capital recovered with CRF(r) × PFF(r). "
      "Because the PFF grosses up capital for tax, this rate is below the pre-tax IRR. It is an after-tax cost-of-capital threshold "
      "under Moon et al.'s tax treatment, **not** a project IRR. The model has no tax module, so it reports no after-tax equity IRR.\n")

    w("## 6. Supplementary: construction finance factor\n")
    w("Moon et al.'s Table 2 construction finance factors (1.027, 1.045, 1.073) applied to CAPEX. This is not part of the baseline or the headline scenarios.\n")
    w("| Technology | Scenario | CFF | LCOE | LREV | Recovery |\n|---|---|---|---|---|---|")
    for r in S.itertuples():
        w(f"| {r.technology} | {r.scenario} | {r.cff} | {_f(r.lcoe_usd_per_mwh)} | {_f(r.lrev_usd_per_mwh)} | {r.recovery*100:.1f}% |")

    w("\n## 7. Cross-check against existing model outputs\n")
    w("Scenario A should reproduce the existing \"LBNL 2.45% real (reference)\" rows of `lcoe_results.csv` and `revenue_coverage.csv`.\n")
    w("| Technology | LCOE A | Existing | |Δ| | Recovery A | Existing | |Δ| |\n|---|---|---|---|---|---|---|")
    for r in xc.itertuples():
        w(f"| {r.technology} | {r.lcoe_A:.6f} | {r.lcoe_existing_reference:.6f} | {r.lcoe_abs_diff:.2e} | {r.recovery_A:.6f} | "
          f"{r.recovery_existing_reference:.6f} | {r.recovery_abs_diff:.2e} |")

    w("\n## 8. Cost-side context (existing model cost sets, no new assumptions)\n")
    w("| Technology | Cost set | CAPEX US$/kW | Rate | LCOE | LREV | Recovery |\n|---|---|---|---|---|---|---|")
    for r in CTX.itertuples():
        w(f"| {r.technology} | {r.cost_set_short} | {_f(r.capex_usd_per_kw,0)} | {r.rate} | {_f(r.lcoe_usd_per_mwh)} | {_f(r.lrev_usd_per_mwh)} | {r.recovery*100:.1f}% |")

    w("\n## 9. Missing or ambiguous inputs (identified, not invented)\n")
    w("- **RORE.** Whether the 8% RORE is nominal or real is not stated. Only the nominal reading reproduces the paper's 4.5% WACC (§1).")
    w("- **Tax rate.** Table A.1 prints TR = 25.7% (the US ATB value), but the text and Table 2 say 19%. Only 19% reproduces PFF = 1.081.")
    w("- **Depreciation timing.** The paper does not state when depreciation starts. First deduction in year 1 (ATB convention) is assumed; this reproduces 1.081.")
    w("- **Tax module.** The existing model has none, so an after-tax project or equity IRR cannot be computed without new assumptions. None is reported.")
    w("- **Revenue scope.** The paper reports no revenue-side assumptions; LREV uses the existing model's contract and merchant assumptions unchanged.\n")
    w("## 10. Interpretation\n")
    w("INTERPRETATION_PLACEHOLDER\n")
    return "\n".join(L)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    out = run()
    xc = cross_check_existing(out)
    if (xc.lcoe_abs_diff > 1e-9).any() or (xc.recovery_abs_diff > 1e-9).any():
        raise SystemExit("Scenario A does not reproduce the existing LBNL-reference rows:\n" + xc.to_string())
    params_table(out["params"]).to_csv(OUT / "moon2025_financial_parameters.csv", index=False)
    out["results"].to_csv(OUT / "financing_sensitivity_results.csv", index=False)
    out["decomposition"].to_csv(OUT / "lcoe_decomposition.csv", index=False)
    out["irr"].to_csv(OUT / "breakeven_irr_check.csv", index=False)
    out["supplementary_cff"].to_csv(OUT / "supplementary_cff.csv", index=False)
    out["cost_context"].to_csv(OUT / "cost_context_existing_sets.csv", index=False)
    xc.to_csv(OUT / "cross_check_existing_reference.csv", index=False)
    rep = write_report(out, xc)
    interp = Path(__file__).with_name("phase3_financing_sensitivity_moon2025_interpretation.md")
    rep = rep.replace("INTERPRETATION_PLACEHOLDER", interp.read_text().strip() if interp.exists() else "(interpretation file missing)")
    (OUT / "report.md").write_text(rep)
    R = out["results"]
    print(R[R.scenario.str.match(r"^(Baseline|A:|B:)")][["technology", "scenario", "lcoe_usd_per_mwh", "lrev_usd_per_mwh", "recovery", "d_lcoe_pct"]]
          .round(4).to_string(index=False))
    print(out["irr"][["technology", "breakeven_project_irr_real_pretax_baseline", "breakeven_aftertax_real_wacc_with_pff"]].round(5).to_string(index=False))
    print(pd.Series(out["params"]).round(6).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
