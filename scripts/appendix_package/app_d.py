"""Appendix D: investment, LCOE, LREV, cost recovery, break-even IRR, sensitivities and financing evidence.

Independent recomputation: uses the audit's helper functions (audit/economic_feasibility_2026-11/scripts/common.py and
a1_lcoe_revenue.py, which read raw source files and do not import scripts/economics/) with the CORRECTED Korean currency
basis (path B). Results are compared with the corrected model outputs (commit c9f04a9) at full precision.
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from pkg_common import AUDIT, CORR, INV, P3, PH5, REPO, crf, md_table, write_csv

sys.path.insert(0, str(AUDIT / "scripts"))
import a1_lcoe_revenue as A1  # noqa: E402
import common as AC  # noqa: E402

TECHN = {"solar": "Solar PV", "onshore": "Onshore wind", "offshore": "Offshore wind"}
IRENA = {"solar": 667.0, "onshore": 976.0, "offshore": 2931.0}


def investment(lp: dict, kmed: float) -> pd.DataFrame:
    S = lp["S"].set_index("scenario")
    plan, acc = S.loc["3 Government-plan construction rates"], S.loc["5 Accelerated pathway (plan rates x lambda*)"]
    rows = []
    for basis, cost in (("IRENA 2025 global (central)", IRENA), ("IRENA 2025 + Korean offshore median", {**IRENA, "offshore": kmed})):
        tp = ta = 0.0
        for t in ("solar", "onshore", "offshore"):
            gp, ga = float(plan[f"new_{t}_gw"]), float(acc[f"new_{t}_gw"])
            ip, ia = gp * cost[t] / 1000, ga * cost[t] / 1000
            tp, ta = tp + ip, ta + ia
            rows.append({"cost_basis": basis, "technology": TECHN[t], "installed_cost_usd_per_kw_2025": cost[t], "plan_new_gw": gp, "accelerated_new_gw": ga,
                         "additional_gw": ga - gp, "plan_capex_usd_bn": ip, "accelerated_capex_usd_bn": ia, "additional_capex_usd_bn": ia - ip})
        rows.append({"cost_basis": basis, "technology": "Total", "installed_cost_usd_per_kw_2025": np.nan,
                     "plan_new_gw": float(plan[["new_solar_gw", "new_onshore_gw", "new_offshore_gw"]].sum()),
                     "accelerated_new_gw": float(acc[["new_solar_gw", "new_onshore_gw", "new_offshore_gw"]].sum()),
                     "additional_gw": np.nan, "plan_capex_usd_bn": tp, "accelerated_capex_usd_bn": ta, "additional_capex_usd_bn": ta - tp})
    D = pd.DataFrame(rows)
    ref = pd.read_csv(INV / "incremental_investment.csv")
    ref = ref[ref.cost_scenario.isin(["IRENA2025_central", "IRENA2025_with_Korean_offshore_median_2025USD"])]
    ref = ref.assign(cost_basis=ref.cost_scenario.map({"IRENA2025_central": "IRENA 2025 global (central)",
                                                       "IRENA2025_with_Korean_offshore_median_2025USD": "IRENA 2025 + Korean offshore median"}))
    D = D.merge(ref[["cost_basis", "technology", "gov_plan_capex_usd_bn", "accelerated_capex_usd_bn"]].rename(columns={
        "gov_plan_capex_usd_bn": "model_plan_usd_bn", "accelerated_capex_usd_bn": "model_acc_usd_bn"}), on=["cost_basis", "technology"], how="left")
    D["abs_diff_vs_model_usd_bn"] = np.maximum((D.plan_capex_usd_bn - D.model_plan_usd_bn).abs(), (D.accelerated_capex_usd_bn - D.model_acc_usd_bn).abs())
    k = crf(0.08, 30)
    D["crf_8pct_30yr"] = k
    D["plan_annualised_usd_bn_yr"] = D.plan_capex_usd_bn * k
    D["accelerated_annualised_usd_bn_yr"] = D.accelerated_capex_usd_bn * k
    return D


def economics() -> dict:
    kc, fx_all = AC.kr_cpi(), AC.fx_avg()
    FX = fx_all[2025]
    irena, occ, fom, cff, cf, _ = A1.traced_inputs()
    kmed, kobs = A1.korean_offshore_median(kc, fx_all)
    k = 1218.36 * kc[2025] / kc[2023] / FX                       # corrected path B: LBNL 2023 USD -> 2023 KRW -> 2025 KRW -> 2025 USD
    rc = A1.revenue_cases()
    merch, merch_by_year = A1.merchant_prices(kc)
    post = merch["mean 2018-2025 real (original central)"]
    rows, rev = [], []
    for cs, t, capex, f_usd in A1.cost_sets(irena, occ, fom, k, kmed):
        lab, P, y0 = rc[t]
        c_ = cf[(t, "central")]
        be = A1.breakeven(capex, f_usd, c_, P, y0, A1.LAG[t], FX, post)
        cfs = A1.cashflows(capex, f_usd, c_, P, y0, A1.LAG[t], FX, post)
        irr = AC.irr(cfs)
        sp, dp = A1.paybacks(cfs, 0.08)
        r = {"cost_set": cs, "technology": TECHN[t], "capex_usd_per_kw_2025": capex, "fom_usd_per_kw_yr_2025": f_usd, "capacity_factor": c_,
             "asset_life_yr": A1.N, "revenue_case": lab, "contract_price_nominal_krw_mwh": P, "price_set_year": y0, "price_lag_yr": A1.LAG[t]}
        for rate in A1.RATES:
            cov, R, L = A1.coverage(capex, f_usd, c_, rate, P, y0, A1.LAG[t], FX, post=post)
            pct = int(round(rate * 100))
            r[f"crf_{pct}pct"] = AC.crf(rate, A1.N)
            r[f"lcoe_usd_mwh_{pct}pct"] = L / FX
            r[f"lrev_usd_mwh_{pct}pct"] = R / FX
            r[f"recovery_pct_{pct}pct"] = 100 * cov
        r.update({"breakeven_real_rate_pct": 100 * be, "irr_from_cashflow_pct": 100 * irr, "simple_payback_yr_after_cod": sp,
                  "discounted_payback_8pct_yr": dp if dp is not None else np.inf})
        rows.append(r)
    E = pd.DataFrame(rows)
    for t in ("solar", "onshore", "offshore"):
        lab, P, y0 = rc[t]
        path = AC.real_price_path(P, y0, A1.LAG[t], A1.INFL, A1.N, A1.TERM, post)
        rev.append({"technology": TECHN[t], "revenue_case": lab, "contract_price_nominal_krw_mwh": P, "price_set_year": y0, "lag_to_first_output_yr": A1.LAG[t],
                    "real_price_first_operating_year_krw_mwh_2025": path[0], "real_price_contract_year_20_krw_mwh_2025": path[19],
                    "post_contract_real_smp_krw_mwh_2025": post, "lrev_krw_mwh_8pct": AC.levelised_revenue(path, 0.08),
                    "lrev_usd_mwh_8pct": AC.levelised_revenue(path, 0.08) / FX})
    # comparison with corrected model outputs
    M = pd.read_csv(CORR / "corrected_economic_results.csv")
    cmap = {"IRENA": "IRENA 2025 global CAPEX + LBNL Korea FOM", "LBNL-Korea": "LBNL Korea OCC + LBNL Korea FOM",
            "Korean-median": "Korean offshore project median CAPEX + LBNL Korea FOM"}
    comp = []
    for _, e in E.iterrows():
        mm = M[(M.technology == e.technology) & (M.cost_basis == cmap[e.cost_set]) & M.revenue_case.isin(["SOL-AWARD-W1.0", "ONS-CEIL-UB", "OFF-CEIL-UB"])]
        if not len(mm):
            continue
        m_ = mm.iloc[0]
        for a_, b_ in (("lcoe_usd_mwh_8pct", "lcoe_usd_mwh_8%"), ("lrev_usd_mwh_8pct", "levelised_revenue_usd_mwh_8%")):
            comp.append({"cost_set": e.cost_set, "technology": e.technology, "metric": a_, "independent": e[a_], "model_c9f04a9": m_[b_],
                         "abs_diff": abs(e[a_] - m_[b_])})
        comp.append({"cost_set": e.cost_set, "technology": e.technology, "metric": "recovery (ratio)", "independent": e["recovery_pct_8pct"] / 100,
                     "model_c9f04a9": m_["coverage_8%"], "abs_diff": abs(e["recovery_pct_8pct"] / 100 - m_["coverage_8%"])})
        comp.append({"cost_set": e.cost_set, "technology": e.technology, "metric": "break-even real rate", "independent": e["breakeven_real_rate_pct"] / 100,
                     "model_c9f04a9": m_["breakeven_real_rate_project_irr"], "abs_diff": abs(e["breakeven_real_rate_pct"] / 100 - m_["breakeven_real_rate_project_irr"])})
    comp = pd.DataFrame(comp)
    return {"E": E, "rev": pd.DataFrame(rev), "comp": comp, "kmed": kmed, "kobs": kobs, "k": k, "FX": FX, "kc": kc, "post": post,
            "merch": merch, "merch_by_year": merch_by_year, "M": M, "rc": rc}


def run(lp: dict) -> dict:
    ec = economics()
    inv = investment(lp, ec["kmed"])
    ph5 = pd.read_csv(PH5 / "economic_sensitivity.csv")
    sens_cols = [c for c in ec["M"].columns if c.startswith("sens_8pct")]
    sens = ec["M"][ec["M"].revenue_case.isin(["SOL-AWARD-W1.0", "ONS-CEIL-UB", "OFF-CEIL-UB"])][["technology", "cost_basis", "coverage_8%"] + sens_cols]
    reg = pd.read_csv(CORR / "source_assumptions_register.csv")
    trace = pd.read_csv(CORR / "currency_conversion_trace.csv")
    fin = pd.read_csv(P3 / "offshore_financing_status_2026-11-19.csv")
    write_csv(inv, "D1_investment_recomputed.csv")
    write_csv(ec["kobs"], "D2_korean_offshore_cost_observations_recomputed.csv")
    write_csv(trace, "D3_currency_conversion_trace.csv")
    write_csv(ec["E"], "D4_lcoe_lrev_recovery_irr_recomputed.csv")
    write_csv(ec["rev"], "D5_levelised_revenue_derivation.csv")
    write_csv(ec["comp"], "D6_independent_vs_model_comparison.csv")
    write_csv(sens, "D7_sensitivities_8pct_from_model.csv")
    write_csv(reg, "D8_source_and_assumption_register.csv")
    write_csv(ph5, "D9_section3_6_economic_sensitivity.csv")
    write_csv(fin, "D10_offshore_financing_status_2026-11-19.csv")
    write_csv(pd.DataFrame([{"year": y, "mainland_smp_real_2025_krw_mwh": v} for y, v in ec["merch_by_year"].items()]), "D11_post_contract_smp_real.csv")
    return {**ec, "inv": inv, "ph5": ph5, "sens": sens, "reg": reg, "trace": trace, "fin": fin}


def markdown(d: dict) -> str:
    inv = d["inv"]
    g = inv[inv.cost_basis.str.startswith("IRENA 2025 global")]
    kr = inv[inv.cost_basis.str.contains("Korean")]
    tg, tk = g[g.technology == "Total"].iloc[0], kr[kr.technology == "Total"].iloc[0]
    invshow = g[["technology", "installed_cost_usd_per_kw_2025", "plan_new_gw", "accelerated_new_gw", "plan_capex_usd_bn", "accelerated_capex_usd_bn",
                 "additional_capex_usd_bn"]].rename(columns={"technology": "Technology", "installed_cost_usd_per_kw_2025": "C (2025 USD/kW)",
                 "plan_new_gw": "ΔK plan (GW)", "accelerated_new_gw": "ΔK accelerated (GW)", "plan_capex_usd_bn": "I plan (US$bn)",
                 "accelerated_capex_usd_bn": "I accelerated (US$bn)", "additional_capex_usd_bn": "Additional (US$bn)"})
    krshow = kr[["technology", "installed_cost_usd_per_kw_2025", "plan_capex_usd_bn", "accelerated_capex_usd_bn", "additional_capex_usd_bn"]].rename(columns={
        "technology": "Technology", "installed_cost_usd_per_kw_2025": "C (2025 USD/kW)", "plan_capex_usd_bn": "I plan (US$bn)",
        "accelerated_capex_usd_bn": "I accelerated (US$bn)", "additional_capex_usd_bn": "Additional (US$bn)"})
    ko = d["kobs"].rename(columns={"project": "Project", "mw": "MW", "amount": "Reported cost (KRW, nominal)", "price_year_assumed": "Price year",
                                   "audit_krw_per_kw_2025": "2025 KRW/kW", "audit_usd_per_kw_2025": "2025 USD/kW"})[["Project", "MW", "Reported cost (KRW, nominal)", "Price year", "2025 KRW/kW", "2025 USD/kW"]]
    E = d["E"]
    kor = E[E.cost_set.isin(["LBNL-Korea", "Korean-median"])].copy()
    t4 = kor[["technology", "cost_set", "capex_usd_per_kw_2025", "fom_usd_per_kw_yr_2025", "capacity_factor", "lcoe_usd_mwh_8pct", "lrev_usd_mwh_8pct",
              "recovery_pct_8pct", "breakeven_real_rate_pct"]].rename(columns={"technology": "Technology", "cost_set": "Cost basis", "capex_usd_per_kw_2025": "CAPEX (2025 USD/kW)",
              "fom_usd_per_kw_yr_2025": "FOM (2025 USD/kW-yr)", "capacity_factor": "CF", "lcoe_usd_mwh_8pct": "LCOE @8% (US$/MWh)", "lrev_usd_mwh_8pct": "LREV @8% (US$/MWh)",
              "recovery_pct_8pct": "Recovery (%)", "breakeven_real_rate_pct": "Break-even real IRR (%)"})
    glob = E[E.cost_set == "IRENA"][["technology", "capex_usd_per_kw_2025", "lcoe_usd_mwh_8pct", "lrev_usd_mwh_8pct", "recovery_pct_8pct", "breakeven_real_rate_pct"]].rename(columns={
        "technology": "Technology", "capex_usd_per_kw_2025": "CAPEX (2025 USD/kW)", "lcoe_usd_mwh_8pct": "LCOE @8%", "lrev_usd_mwh_8pct": "LREV @8%",
        "recovery_pct_8pct": "Recovery (%)", "breakeven_real_rate_pct": "Break-even IRR (%)"})
    rates = kor[["technology", "cost_set", "lcoe_usd_mwh_5pct", "lcoe_usd_mwh_8pct", "lcoe_usd_mwh_11pct", "recovery_pct_5pct", "recovery_pct_8pct", "recovery_pct_11pct",
                 "simple_payback_yr_after_cod", "discounted_payback_8pct_yr"]].rename(columns={"technology": "Technology", "cost_set": "Cost basis",
                 "lcoe_usd_mwh_5pct": "LCOE 5%", "lcoe_usd_mwh_8pct": "LCOE 8%", "lcoe_usd_mwh_11pct": "LCOE 11%", "recovery_pct_5pct": "Recovery 5%",
                 "recovery_pct_8pct": "Recovery 8%", "recovery_pct_11pct": "Recovery 11%", "simple_payback_yr_after_cod": "Simple payback (yr)",
                 "discounted_payback_8pct_yr": "Discounted payback @8% (yr)"})
    rev = d["rev"].rename(columns={"technology": "Technology", "revenue_case": "Revenue case", "contract_price_nominal_krw_mwh": "Contract price P (nominal KRW/MWh)",
                                   "price_set_year": "Price set", "lag_to_first_output_yr": "Lag (yr)", "real_price_first_operating_year_krw_mwh_2025": "Real price yr 1 (2025 KRW)",
                                   "real_price_contract_year_20_krw_mwh_2025": "Real price yr 20", "post_contract_real_smp_krw_mwh_2025": "Post-contract SMP yrs 21-30 (2025 KRW)",
                                   "lrev_krw_mwh_8pct": "LREV @8% (KRW/MWh)", "lrev_usd_mwh_8pct": "LREV @8% (US$/MWh)"})
    comp = d["comp"]
    maxd = comp.groupby("metric")["abs_diff"].max()
    sens = d["sens"].copy()
    sens = sens[sens.cost_basis.str.startswith(("LBNL", "Korean"))]
    keep = ["technology", "cost_basis", "coverage_8%", "sens_8pct: CF low (LP)", "sens_8pct: CF high (LP)", "sens_8pct: inflation 3%", "sens_8pct: no pre-COD price lag",
            "sens_8pct: price lag +2 years (construction delay)", "sens_8pct: contract term 15 years", "sens_8pct: post-contract merchant = zero"]
    sens = sens[[c for c in keep if c in sens.columns]].rename(columns=lambda c: c.replace("sens_8pct: ", "").replace("coverage_8%", "central"))
    ph5 = d["ph5"][["cost_benchmark", "real_discount_rate", "crf", "gov_plan_capex_usd_bn", "accelerated_capex_usd_bn", "incremental_capex_usd_bn",
                    "gov_plan_annualised_usd_bn_yr", "accelerated_annualised_usd_bn_yr", "incremental_annualised_usd_bn_yr"]].rename(columns={
        "cost_benchmark": "Cost benchmark", "real_discount_rate": "Real rate", "crf": "CRF", "gov_plan_capex_usd_bn": "Plan CAPEX", "accelerated_capex_usd_bn": "Accelerated CAPEX",
        "incremental_capex_usd_bn": "Additional", "gov_plan_annualised_usd_bn_yr": "Plan /yr", "accelerated_annualised_usd_bn_yr": "Accelerated /yr", "incremental_annualised_usd_bn_yr": "Additional /yr"})
    fin = d["fin"][["dimension", "category", "projects", "capacity_mw"]].rename(columns={"dimension": "Dimension", "category": "Category", "projects": "Projects", "capacity_mw": "MW"})
    trace = d["trace"][d["trace"].step.str.contains("offshore|LBNL|Korea CPI|OECD|Conversion|Superseded")].rename(columns={"step": "Step", "value": "Value", "unit": "Unit",
                                                                                                                  "source_or_formula": "Source / formula", "status": "Status"})
    k8 = crf(0.08, 30)
    return f"""
# PART E — Appendix D: Economic Investment and Financial Calculations

**Basis and scope.**
- **Price basis:** all monetary values are **constant 2025 US dollars** unless stated otherwise. Rates are **real**.
- **Two separate cost sets are used, and they are never mixed:**
  1. **Capital investment (D.1, D.5):** IRENA 2025 **global** installed costs. These are used for the pathway investment comparison.
  2. **Cost recovery (D.2–D.4):** **Korean** costs (LBNL Korea-specific study; Korean offshore project median). These are used for LCOE, LREV, recovery and IRR. Global-cost recovery results are shown only for comparison.
- **Corrections:** the calculations use the **corrected** model (commit `c9f04a9`), including the corrected conversion of LBNL Korean costs (D.2.2). Pre-correction values are not used anywhere.
- **Independent check:** every figure was recomputed with the independent audit functions (`audit/economic_feasibility_2026-11/scripts/`), which re-read the raw sources. Agreement with the model is reported for each metric.

## D.1 Capital investment

  I = Σ_i ΔK_i × C_i      (ΔK in GW × C in US$/kW gives US$ million; ÷ 1,000 gives US$bn)

**ΔK:** new capacity commissioned 2026–2035 in the annual LP (Appendix C).
- Government-plan rates: λ = 1.
- Accelerated pathway: λ* = 1.3019144.

**C:** IRENA (2026), *Renewable Power Generation Costs in 2025: Executive Summary*, **Figure S1, p. 6**, global weighted-average total installed cost in **2025 USD/kW**.

{md_table(invshow, {"C (2025 USD/kW)": 0, "ΔK plan (GW)": 3, "ΔK accelerated (GW)": 3, "I plan (US$bn)": 2, "I accelerated (US$bn)": 2, "Additional (US$bn)": 2})}

**Totals.**
- **Investment:** US${tg.plan_capex_usd_bn:.2f}bn (plan) and US${tg.accelerated_capex_usd_bn:.2f}bn (accelerated), so the **additional investment is US${tg.additional_capex_usd_bn:.2f}bn**. Rounded: 88.3 / 115.0 / 26.7.
- **Composition of the additional investment:** solar {g.iloc[0].additional_capex_usd_bn:.2f}, onshore {g.iloc[1].additional_capex_usd_bn:.2f} and offshore {g.iloc[2].additional_capex_usd_bn:.2f} US$bn. Offshore wind accounts for {100*g.iloc[2].additional_capex_usd_bn/tg.additional_capex_usd_bn:.1f} %.
- **Annualised capital charge:** I × CRF(8 % real, 30 yr), with CRF = r(1+r)ⁿ/((1+r)ⁿ−1) = **{k8:.6f}**. This gives **US${tg.plan_annualised_usd_bn_yr:.2f}bn/yr** (plan) and **US${tg.accelerated_annualised_usd_bn_yr:.2f}bn/yr** (accelerated), shown as 7.8 / 10.2.

**Agreement with the committed Phase One output** (`phase1_investment/incremental_investment.csv`): maximum difference {inv.abs_diff_vs_model_usd_bn.max():.1e} US$bn.

**Exclusions** (IRENA total installed cost):
- grid reinforcement beyond connection, storage, curtailment and balancing;
- financing during construction;
- land, permitting and development, ports and vessels, decommissioning;
- O&M and taxes.

No cost declines after 2025 are assumed.

**Price-year note.** The LP's internal "indicative capital" uses IRENA **2024** costs in 2024 USD (691 / 1,041 / 2,852 US$/kW), giving US$88.63bn (plan). That figure is **not** used in the essay; Table 3 uses the 2025-USD IRENA 2025 values above.

## D.2 LCOE methodology (Korean cost assumptions)

### D.2.1 Equation

  LCOE = [ C × CRF(r, n) + FOM ] / (8.76 × CF) + VOM      (US$/MWh; C in US$/kW, FOM in US$/kW-yr)

Equivalently, LCOE = PV(costs) / PV(generation), with:
- CAPEX paid at COD (t = 0);
- FOM and generation at the end of years 1…n;
- r real, n = 30 years.

The two forms agree to 10⁻⁹ in the audit.

### D.2.2 Korean installed costs and the currency conversion (corrected)

**Source.** Moon, Baik & Park (2025), *Energy Strategy Reviews* 62:101897 (LBNL), https://doi.org/10.1016/j.esr.2025.101897.
- **OCC:** sec. 3.4.3 (solar PV > 100 MW 1,001; onshore 2,053; fixed offshore 4,985 US$/kW).
- **FOM:** Table 3 (29 / 46 / 105 US$/kW-yr).
- **Price year:** 2023 USD.
- **Currency:** LBNL converted these values **from Korean-won data at 1,218.36 KRW/USD**, its 2019–2023 average (sec. 3.4.10).

**Corrected conversion to 2025 USD** (one conversion, Korean inflation only):
- 2023 USD × 1,218.36 = 2023 KRW;
- × Korea CPI 2025/2023 (122.9221 / 117.6354 = 1.044941; OECD) = 2025 KRW;
- ÷ 1,422.44 KRW/USD (OECD 2025 annual average) = 2025 USD.
- **Factor = {d['k']:.6f}.**
- The superseded method (US CPI, factor 1.056585) is not applied.

{md_table(trace, {"Value": 4})}

**Korean offshore project median** (alternative offshore CAPEX): {d['kmed']:,.1f} 2025 USD/kW. This is the median of five Korean project cost observations.
- **Conversion:** nominal KRW of the publication year × Korea CPI to 2025 ÷ 1,422.44.
- **Caveats:** mixed scopes (announced budgets vs actual spend); 2026 publications are treated as 2025 KRW.

{md_table(ko, {"MW": 2, "Reported cost (KRW, nominal)": 0, "2025 KRW/kW": 0, "2025 USD/kW": 1})}

### D.2.3 Other LCOE assumptions

| Parameter | Value | Unit / basis | Source |
|---|---|---|---|
| Capacity factor (solar / onshore / offshore) | 0.1502 / 0.2128 / 0.30 | fraction; same as the LP | KPX 2018–25 median effective CF; offshore researcher midpoint (Appendix C) |
| Asset life (cost-recovery period) | 30 | years | Moon et al. (2025) Table 2 |
| Discount rate | 5 / **8** / 11 | % real | illustrative; 8 % central |
| VOM, fuel | 0 | US$/MWh | none reported for PV/wind (Moon et al. 2025 Tables 3–4) |
| Construction-period finance | excluded (factors 1.027 / 1.045 / 1.073 tested separately) | multiplier on OCC | Moon et al. (2025) Table 2 |
| Taxes, degradation, decommissioning, grid reinforcement | not included | – | stylised pre-tax LCOE |
| Generation | 8.76 × CF MWh per kW-yr, constant | – | no degradation |

## D.3 Levelised revenue (LREV)

  LREV = Σ_t R_t v^t / Σ_t v^t,   v = 1/(1+r),   t = 1…30

R_t is the **real** (2025 KRW) price received per MWh in operating year t.

**Contract price (Korean fixed-price auction, SMP + REC combined).**

  P = 86,350 + (bid − 86,350) × w      (KRW/MWh, nominal, fixed for 20 years)

- **86,350 KRW/MWh** is the base SMP stated in the auction notice.
- **w** is the REC weight.

| Technology | Price basis (evidence type) | Bid / ceiling (KRW/MWh) | REC weight w | P (nominal KRW/MWh) | Source |
|---|---|---|---|---|---|
| Solar PV | **Observed** award average, 2026 round 1 | 146,920 | 1.0 | {d['rc']['solar'][1]:,.1f} | KEA/KNREC 2026 R1 solar auction results (archived PDF) |
| Onshore wind | **Ceiling-implied upper bound** (no award price published) | 163,846 (2025 H2 ceiling) | 1.2 | {d['rc']['onshore'][1]:,.1f} | KEA 2025 H2 wind auction notice |
| Offshore wind | **Ceiling-implied upper bound** | 171,229 (2026 H1 fixed-offshore ceiling) | 2.5 | {d['rc']['offshore'][1]:,.1f} | KEA 2026 H1 wind auction notice |

**Revenue assumptions.**
- **Contract term:** 20 years (KEA 2026 H1 wind notice p.27; 2026 R1 solar notice p.20). The price is **nominal and not indexed**.
- **Inflation:** Korean inflation of 2 %/yr erodes the price in real terms. The erosion starts from the price-setting year (2026 solar and offshore; 2025 onshore) and includes a lag to first output of 1 / 3 / 4 years.
- **Post-contract revenue (years 21–30):** the mean 2018–2025 mainland SMP in real 2025 KRW, **{d['post']:,.0f} KRW/MWh** (KPX EPSIS monthly SMP deflated by Korean CPI).
- **REC weights:** from the RPS guideline Annex 2 (MOTIE notice 2025-79). Solar w = 1.0 is the large ground-mounted category; w = 0.8 is tested. Offshore w = 2.5 is the central weight; w = 3.0 is tested.
- **Excluded revenue:**
  - solar low-carbon module preference (+16,000 KRW/MWh), so the solar LREV is a **lower bound**;
  - capacity payments;
  - merchant REC upside;
  - curtailment compensation;
  - tax effects.

{md_table(rev, {"Contract price P (nominal KRW/MWh)": 1, "Real price yr 1 (2025 KRW)": 0, "Real price yr 20": 0, "Post-contract SMP yrs 21-30 (2025 KRW)": 0, "LREV @8% (KRW/MWh)": 0, "LREV @8% (US$/MWh)": 2})}

US$ values are KRW ÷ 1,422.44.

**Observed vs modelled.**
- Only the solar award price is an **observed** market outcome.
- The onshore and offshore figures are **upper bounds** derived from auction ceilings. Actual awarded prices are at or below the ceiling and are not published.

## D.4 Cost recovery and break-even IRR

  Recovery (%) = 100 × LREV / LCOE      (both at the same real discount rate r)

**Table 4 (Korean costs, 8 % real), independently recomputed:**

{md_table(t4, {"CAPEX (2025 USD/kW)": 1, "FOM (2025 USD/kW-yr)": 2, "CF": 4, "LCOE @8% (US$/MWh)": 2, "LREV @8% (US$/MWh)": 2, "Recovery (%)": 1, "Break-even real IRR (%)": 2})}

**Cost bases used.**
- **LBNL-Korea** is used for solar, onshore and offshore (186.6 US$/MWh).
- **Korean-median** is the offshore alternative (189.6 US$/MWh). The offshore range 186.6–189.6 in Table 4 spans these two bases.

**Agreement with the corrected model (c9f04a9), maximum absolute difference:**
- LCOE: {maxd.get('lcoe_usd_mwh_8pct', np.nan):.1e} US$/MWh;
- LREV: {maxd.get('lrev_usd_mwh_8pct', np.nan):.1e} US$/MWh;
- recovery: {maxd.get('recovery (ratio)', np.nan):.1e} (ratio);
- break-even rate: {maxd.get('break-even real rate', np.nan):.1e}.

**Break-even IRR.**
- **Definition.** The break-even rate r* solves LREV(r*) = LCOE(r*), which means NPV(r*) = 0.
- **Proof.** NPV(r) = G·Σ v^t (LREV(r) − LCOE(r)) with G = 8.76 × CF > 0, so NPV(r*) = 0 exactly when LREV(r*) = LCOE(r*).
- **What it equals.** r* is therefore the **internal rate of return** of the stylised project cash flow: −CAPEX at COD, then (real price × generation − FOM) each year for 30 years.
- **Check.** The IRR solved directly from that cash flow agrees to < 10⁻⁷ for every case (column irr_from_cashflow_pct).

**Interpretation.** r* is a **stylised real, pre-tax, unlevered project IRR**:
- **real**, because prices are deflated to 2025 KRW;
- **pre-tax**, because no corporate tax or depreciation is modelled;
- **unlevered**, because it is a whole-project return with no debt or equity split.

It is **not** a bank interest rate, an equity return or an observed investor return.
- **Compare it with:** a project-level cost of capital (WACC) defined on the same real, pre-tax basis. For example, LBNL assumes a 4.5 % nominal WACC for Korean renewables, about **2.45 % real** at 2 % inflation. All three technologies clear that benchmark.
- **At 8 % real:** offshore wind (5.1–5.4 %) does not clear the illustrative 8 % real rate used in the tables.

**Rates and payback (Korean costs):**

{md_table(rates, {"LCOE 5%": 1, "LCOE 8%": 1, "LCOE 11%": 1, "Recovery 5%": 1, "Recovery 8%": 1, "Recovery 11%": 1})}

"inf" means no discounted payback within the 30-year life.

**For comparison only: global IRENA CAPEX with LBNL Korean FOM.** These are not the Table 4 figures.

{md_table(glob, {"CAPEX (2025 USD/kW)": 0, "LCOE @8%": 2, "LREV @8%": 2, "Recovery (%)": 1, "Break-even IRR (%)": 2})}

## D.5 Economic sensitivity (supports Section 3.6)

**Korean offshore cost sensitivity.**
- **Change:** the IRENA global offshore cost (2,931 US$/kW) is replaced with the Korean five-project median ({d['kmed']:,.1f} US$/kW, 2025 USD; D.2.2). Solar and onshore stay at IRENA.

{md_table(krshow, {"C (2025 USD/kW)": 1, "I plan (US$bn)": 2, "I accelerated (US$bn)": 2, "Additional (US$bn)": 2})}

- **Result:** the additional investment rises from **US${tg.additional_capex_usd_bn:.2f}bn** (global) to **US${tk.additional_capex_usd_bn:.2f}bn** (Korean offshore costs), shown as 26.7 and 35.2.
- **Ratio:** the Korean benchmark is {d['kmed']/2931:.2f}× IRENA's global average. The individual observations range from 4,428 to 6,129 US$/kW.
- **Interpretation:** global benchmarks probably understate Korean offshore costs (site conditions, a young supply chain, mixed fixed/floating scopes). The investment figures are capital requirements, not affordability or financing tests.

**Discount-rate and cost sensitivity of investment and annualised charges** (Section 3.6; `results/phase5_integrated_uncertainty/economic_sensitivity.csv`):

{md_table(ph5, {"Real rate": 2, "CRF": 6, "Plan CAPEX": 2, "Accelerated CAPEX": 2, "Additional": 2, "Plan /yr": 2, "Accelerated /yr": 2, "Additional /yr": 2})}

**Revenue-side sensitivities at 8 % real** (recovery ratio, Korean costs; from the corrected model):

{md_table(sens, default_d=3)}

## D.6 Financing and delivery evidence (link to Appendix B)

Five quantities need to be kept apart:
1. **Capital investment requirement.** US$115.0bn (accelerated), US$26.7–35.2bn additional (D.1, D.5). How much capital is needed.
2. **Project cost recovery.** LREV/LCOE (D.4). Whether contracted revenue covers stylised costs.
3. **Project-level expected return.** The break-even real IRR (D.4). Stylised; not an observed return.
4. **Evidence of financing commitments.** Documented in public sources (below).
5. **Uncertain financing and commissioning.** Projects whose financing is not publicly documented. Their financing status is unknown, **not** absent.

{md_table(fin, {"MW": 1})}

**As of 19 Nov 2026:**
- Of the 22.6 GW offshore requirement, **5.0 GW** has construction or auction milestones.
- **0.39 GW** (Sinan Wui) has a documented financing commitment (signed PF loan, 9 Apr 2026). No project has an announced financial close.
- **1.36 GW** has preparatory financing steps only.
- For **3.25 GW**, no public financing document was found.
- The earlier register snapshot (10 Nov 2026) gave 0.752 / 3.859 GW for these two categories. The 5.0 and 0.39 GW totals are unchanged.

**Limits of the evidence.**
- **Public sources only.** Undisclosed bank or balance-sheet financing cannot be observed.
- **Evidence coverage, not a deficit.** The 1.7 % documented-commitment share measures evidence coverage, not a financing deficit.
"""
