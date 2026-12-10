#!/usr/bin/env python
"""Economic Feasibility Phase One: generation CAPEX of government-planned vs accelerated deployment.

The annual LP (src/korea2035/integrated, unchanged since 94bffbe) is used READ-ONLY as the authoritative source of
capacity additions. Nothing here modifies the model, its inputs or validated outputs.

Scenario A  B-e4 plan-implied, m = 1                      (government-planned net additions)
Scenario B  B-e4 plan-implied, m = m* (refined here)       (minimum uniform scaling of the SAME caps reaching 207.45 TWh)
            m scales every annual construction cap (solar; combined onshore+offshore wind) -- it is NOT a CAPEX multiplier.
Primary portfolio: stage-2 minimum-GW solution (the objective used for every committed result). The minimum-CAPEX
solution is reported separately; neither is described as least-cost.

CAPEX (commissioning-year attribution): GW x USD/kW = million USD; / 1000 = USD bn.
"""
from __future__ import annotations

import hashlib
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
from korea2035.integrated import analysis as A  # noqa: E402
from korea2035.integrated import data as D  # noqa: E402
from korea2035.integrated import optimise as O  # noqa: E402
from korea2035.integrated.data import HOURS, TECHS, THETA, YEARS  # noqa: E402

OUT = REPO / "results/section3_5_economic_feasibility/phase1_investment"
RAW = REPO / "data/economics/raw"
LABEL = "B-e4 plan-implied"
M_COMMITTED = 1.30371
REQ = THETA * 691.5
TECH_NAME = {"solar": "Solar PV", "onshore": "Onshore wind", "offshore": "Offshore wind"}
IRENA_2025 = {"solar": 667.0, "onshore": 976.0, "offshore": 2931.0}      # 2025 USD/kW, IRENA RPGC 2025 exec. summary, Fig. S1 p.6
IRENA_2024 = {"solar": 691.0, "onshore": 1041.0, "offshore": 2852.0}     # 2024 USD/kW, IRENA RPGC 2024 summary p.3 (INT-IRENA-TIC)
LBNL_OCC_2023 = {"solar": 1001.0, "onshore": 2053.0, "offshore": 4985.0}  # 2023 USD/kW, Moon, Baik & Park (2026) sec. 3.4.3 (incl. grid connection)
SENS = {"low": 0.8, "central": 1.0, "high": 1.2}


# ------------------------------------------------------------------ model runs (read-only use of the LP)
def config(I, m: float) -> O.Config:
    return A.make(I, demand="B_official", m=m, **A.DEPLOY[LABEL])


def solve(I, m: float) -> dict:
    c = config(I, m)
    res, lp, sol = O.run(c)
    out = {"m": m, "s_star": float(sol["s_star"]), "config": c}
    for r in res:
        L = lp.ledger(sol, r["objective"])
        L["added_gw"] = L["named_pipeline_commissioned_gw"] + L["unnamed_additions_gw"]
        out[r["objective"]] = {"summary": r, "ledger": L, "schedule": L.pivot(index="year", columns="tech", values="added_gw")[TECHS]}
    return out


def refine_m(I, lo: float = 1.29, hi: float = M_COMMITTED, tol: float = 1e-7) -> float:
    s = lambda m: O.LP(config(I, m)).solve()["s_star"]
    assert s(hi) <= 1e-9 and s(lo) > 1e-6
    while hi - lo > tol:
        mid = (lo + hi) / 2
        if s(mid) <= 1e-9:
            hi = mid
        else:
            lo = mid
    return hi


def generation_recompute(c: O.Config, sched: pd.DataFrame) -> float:
    """Independent recomputation of the LP's 2035 RE: H + sum_t 8.76 CF_t (K0_t + sum_y w_y add_t,y), w = 1 (<=2034), a (2035)."""
    w = pd.Series([1.0 if y < 2035 else c.a for y in YEARS], index=YEARS)
    return c.h + sum(HOURS * c.cf[t] * (c.k0[t] + (sched[t] * w).sum()) for t in TECHS)


# ------------------------------------------------------------------ costs
def korean_offshore_benchmark() -> tuple[pd.DataFrame, float]:
    c = pd.read_csv(REPO / "data/processed/phase2/2026-11-2b/project_costs.csv")
    p = pd.read_csv(REPO / "data/processed/phase2/2026-11-2b/projects.csv").set_index("project_key")
    c = c[c["cost_type"].isin(["announced_budget", "actual_expenditure"])].copy()
    c["project"] = c["project_key"].map(p["project_name"])
    c["technology"] = c["project_key"].map(p["technology"])
    c = c[c["technology"] == "offshore_wind"]
    c["mw"] = c["project_key"].map(p["capacity_mw"])
    cpi = pd.read_csv(RAW / "oecd_cpi_kor_annual.csv").set_index("TIME_PERIOD")["OBS_VALUE"]
    fx = pd.read_csv(RAW / "oecd_table4_kor_exchange_rates.csv")
    fx = fx[fx["TRANSACTION"] == "EXC_A"].set_index("TIME_PERIOD")["OBS_VALUE"]
    c["publication_year"] = pd.to_datetime(c["publication_date"]).dt.year
    c["price_year_assumed"] = c["publication_year"].clip(upper=2025)
    c["cpi_factor_to_2025"] = c["price_year_assumed"].map(lambda y: cpi[2025] / cpi[y])
    c["krw_per_kw_nominal"] = c["amount"] / (c["mw"] * 1000)
    c["krw_per_kw_2025"] = c["krw_per_kw_nominal"] * c["cpi_factor_to_2025"]
    c["usd_per_kw_2025"] = c["krw_per_kw_2025"] / fx[2025]
    c["fx_krw_per_usd_2025"] = fx[2025]
    c["adjustment_note"] = np.where(c["publication_year"] > 2025, "published 2026: treated as 2025 KRW (no 2026 CPI; slight overstatement)",
                                    "nominal KRW of publication year -> 2025 KRW by Korean CPI")
    cols = ["project", "mw", "cost_type", "cost_scope", "amount", "currency", "publication_date", "source_class", "evidence_id", "price_year_assumed",
            "krw_per_kw_nominal", "cpi_factor_to_2025", "krw_per_kw_2025", "fx_krw_per_usd_2025", "usd_per_kw_2025", "adjustment_note"]
    return c[cols].reset_index(drop=True), float(c["usd_per_kw_2025"].median())


def capex_table(sched: pd.DataFrame, cost: dict) -> pd.DataFrame:
    rows = []
    for y in YEARS:
        for t in TECHS:
            gw = float(sched.at[y, t])
            rows.append({"year": y, "technology": t, "new_capacity_gw": gw, "installed_cost_usd_per_kw": cost[t],
                         "investment_usd_million": gw * cost[t], "investment_usd_bn": gw * cost[t] / 1000.0})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ main
def main() -> int:
    warnings.simplefilter("ignore")
    OUT.mkdir(parents=True, exist_ok=True)
    I = D.load(REPO)
    m_star = refine_m(I)
    A_ = solve(I, 1.0)
    B_ = solve(I, m_star)
    Bc = solve(I, M_COMMITTED)                     # reconciliation with the committed multiplier
    checks = []

    def ck(name, ok, detail=""):
        checks.append({"check": name, "result": "PASS" if ok else "FAIL", "detail": detail})

    # ---- scenario verification
    led = pd.read_csv(REPO / "results/phase3_integrated_assessment/capacity_ledger.csv")
    led = led[(led.deployment == LABEL) & (led.demand_case == "B_official") & (led.objective == "min_gw")]
    led["added"] = led["named_pipeline_commissioned_gw"] + led["unnamed_additions_gw"]
    comm = led.pivot(index="year", columns="tech", values="added")[TECHS]
    rel = float(((A_["min_gw"]["schedule"] - comm).abs() / comm.abs().clip(lower=1e-9)).where(comm.abs() > 0, 0).max().max())
    ck("Scenario A re-solve equals committed annual ledger (30 cells; committed CSV stores 6 significant figures)",
       rel < 5e-6 and float((A_["min_gw"]["schedule"] - comm).abs().where(comm == 0, 0).max().max()) < 1e-9,
       f"max relative diff = {rel:.2e}; max abs diff = {float((A_['min_gw']['schedule'] - comm).abs().max().max()):.2e} GW (rounding of %.6g)")
    th = pd.read_csv(REPO / "results/section3_3_capacity_feasibility/threshold_capacity_additions.csv").set_index("model_id").loc[LABEL]
    ck("committed-multiplier re-solve equals committed threshold totals", all(abs(Bc["min_gw"]["schedule"][t].sum() - th[f"{t}_added_gw"]) < 1e-3 for t in TECHS),
       "; ".join(f"{t} {Bc['min_gw']['schedule'][t].sum():.4f} vs {th[f'{t}_added_gw']:.4f}" for t in TECHS))
    for nm, S, cfg in (("A", A_, A_["config"]), ("B", B_, B_["config"])):
        for obj in ("min_gw", "min_capex"):
            r, sch = S[obj]["summary"], S[obj]["schedule"]
            g = generation_recompute(cfg, sch)
            ck(f"Scenario {nm} ({obj}): independent generation recomputation equals model output", abs(g - r["re_achieved_twh"]) < 1e-6,
               f"{g:.6f} vs {r['re_achieved_twh']:.6f} TWh")
            ck(f"Scenario {nm} ({obj}): annual additions sum to reported additions", all(abs(sch[t].sum() - r[f"{t}_added_gw"]) < 1e-9 for t in TECHS))
            stock = S[obj]["ledger"].query("year == 2035").set_index("tech")["closing_stock_gw"]
            ck(f"Scenario {nm} ({obj}): K0 + additions = ledger 2035 stock", all(abs(cfg.k0[t] + sch[t].sum() - stock[t]) < 1e-9 for t in TECHS))
            caps_ok = True
            for k, y in enumerate(YEARS):
                caps_ok &= sch.at[y, "solar"] <= cfg.m * cfg.envelope["solar"][k] + 1e-6
                caps_ok &= sch.at[y, "onshore"] + sch.at[y, "offshore"] <= cfg.m * cfg.envelope["wind"][k] + 1e-6
            ck(f"Scenario {nm} ({obj}): additions within m x caps every year", bool(caps_ok))
    rA, rB = A_["min_gw"]["summary"], B_["min_gw"]["summary"]
    ck("Scenario B meets 207.45 TWh (stage-1 shortfall s* = 0; stage-2 tolerance 1e-6 TWh)", B_["s_star"] <= 1e-9 and rB["re_achieved_twh"] >= REQ - 1e-5,
       f"s* = {B_['s_star']:.2e}; RE = {rB['re_achieved_twh']:.7f} TWh; shortfall vs 207.45 = {max(0, REQ - rB['re_achieved_twh']) * 1e6:.2f} MWh (solver tolerance)")
    same = all(getattr(A_["config"], f) == getattr(B_["config"], f) for f in ("e_2035", "cf", "h", "k0", "a", "allow_unnamed", "groups", "envelope", "projects", "delay"))
    ck("Only the multiplier differs between A and B (K0, CF, H, E, a, caps base, unnamed rules identical)", same and A_["config"].m == 1.0 and B_["config"].m == m_star,
       f"m_A = 1.0, m_B = {m_star:.7f}")
    ck("No named projects in either scenario (all offshore unidentified)", A_["config"].projects is None and B_["config"].projects is None)

    # ---- capacity comparison
    k0 = A_["config"].k0
    cap = pd.DataFrame([{"technology": TECH_NAME[t], "tech": t, "installed_2025_gw": k0[t],
                         "gov_plan_additions_2026_2035_gw": A_["min_gw"]["schedule"][t].sum(),
                         "accelerated_additions_2026_2035_gw": B_["min_gw"]["schedule"][t].sum()} for t in TECHS])
    cap["additional_capacity_gw"] = cap["accelerated_additions_2026_2035_gw"] - cap["gov_plan_additions_2026_2035_gw"]
    cap["installed_2035_gov_plan_gw"] = cap["installed_2025_gw"] + cap["gov_plan_additions_2026_2035_gw"]
    cap["installed_2035_accelerated_gw"] = cap["installed_2025_gw"] + cap["accelerated_additions_2026_2035_gw"]
    cap["unidentified_projects_gov_plan_gw"] = cap["gov_plan_additions_2026_2035_gw"]
    cap["unidentified_projects_accelerated_gw"] = cap["accelerated_additions_2026_2035_gw"]
    tot = cap.sum(numeric_only=True)
    cap = pd.concat([cap, pd.DataFrame([{"technology": "Total", "tech": "total", **tot.to_dict()}])], ignore_index=True)
    cap["renewable_generation_2035_gov_plan_twh"] = rA["re_achieved_twh"]
    cap["renewable_generation_2035_accelerated_twh"] = rB["re_achieved_twh"]
    cap.to_csv(OUT / "scenario_capacity_comparison.csv", index=False)

    # ---- costs
    kor, kor_med = korean_offshore_benchmark()
    kor.to_csv(OUT / "korean_offshore_cost_observations.csv", index=False)
    cost_sets = {f"IRENA2025_{k}": {t: v * f for t, v in IRENA_2025.items()} for k, f in SENS.items()}
    variants = {"IRENA2024_comparison_2024USD": IRENA_2024,
                "IRENA2025_with_Korean_offshore_median_2025USD": {**IRENA_2025, "offshore": kor_med},
                "LBNL_Korea_OCC_2023USD": LBNL_OCC_2023}
    rows, ann = [], []
    portfolios = {("gov_plan", "min_gw"): A_["min_gw"]["schedule"], ("accelerated", "min_gw"): B_["min_gw"]["schedule"],
                  ("gov_plan", "min_capex"): A_["min_capex"]["schedule"], ("accelerated", "min_capex"): B_["min_capex"]["schedule"],
                  ("accelerated_m1.30371", "min_gw"): Bc["min_gw"]["schedule"], ("accelerated_m1.30371", "min_capex"): Bc["min_capex"]["schedule"]}
    for cname, cost in {**cost_sets, **variants}.items():
        for (scen, obj), sch in portfolios.items():
            t = capex_table(sch, cost)
            t.insert(0, "objective", obj)
            t.insert(0, "scenario", scen)
            t.insert(0, "cost_scenario", cname)
            ann.append(t)
    AN = pd.concat(ann, ignore_index=True)
    AN["price_year"] = AN["cost_scenario"].map(lambda c: "2024 USD" if "2024USD" in c else ("2023 USD" if "2023USD" in c else "2025 USD"))
    AN.to_csv(OUT / "annual_capex.csv", index=False)
    # ---- incremental (primary: min-GW portfolios)
    for cname in list(cost_sets) + list(variants):
        P = AN[(AN.cost_scenario == cname) & (AN.objective == "min_gw")]
        for t in TECHS + ["total"]:
            sel = P if t == "total" else P[P.technology == t]
            a = sel[sel.scenario == "gov_plan"]["investment_usd_bn"].sum()
            b = sel[sel.scenario == "accelerated"]["investment_usd_bn"].sum()
            offA = P[(P.scenario == "gov_plan") & (P.technology == "offshore")]["investment_usd_bn"].sum() / P[P.scenario == "gov_plan"]["investment_usd_bn"].sum()
            offB = P[(P.scenario == "accelerated") & (P.technology == "offshore")]["investment_usd_bn"].sum() / P[P.scenario == "accelerated"]["investment_usd_bn"].sum()
            rows.append({"cost_scenario": cname, "price_year": P["price_year"].iloc[0], "technology": TECH_NAME.get(t, "Total"),
                         "gov_plan_capex_usd_bn": a, "accelerated_capex_usd_bn": b, "additional_capex_usd_bn": b - a,
                         "share_of_additional_pct": np.nan, "offshore_share_gov_plan_pct": 100 * offA if t == "total" else np.nan,
                         "offshore_share_accelerated_pct": 100 * offB if t == "total" else np.nan})
    INC = pd.DataFrame(rows)
    for cname in INC.cost_scenario.unique():
        m = INC.cost_scenario == cname
        totadd = INC.loc[m & (INC.technology == "Total"), "additional_capex_usd_bn"].iloc[0]
        INC.loc[m, "share_of_additional_pct"] = 100 * INC.loc[m, "additional_capex_usd_bn"] / totadd
    INC.to_csv(OUT / "incremental_investment.csv", index=False)

    # ---- CAPEX checks
    C = AN[(AN.cost_scenario == "IRENA2025_central")]
    for scen in ("gov_plan", "accelerated"):
        x = C[(C.scenario == scen) & (C.objective == "min_gw")]
        by_t = x.groupby("technology")["investment_usd_bn"].sum().sum()
        by_y = x.groupby("year")["investment_usd_bn"].sum().sum()
        direct = sum(portfolios[(scen, "min_gw")][t].sum() * IRENA_2025[t] for t in TECHS) / 1000
        ck(f"{scen}: technology CAPEX sums to total; annual CAPEX sums to total; equals sum(GW x USD/kW)/1000",
           abs(by_t - direct) < 1e-9 and abs(by_y - direct) < 1e-9, f"{direct:.6f} USD bn")
    inc_c = INC[(INC.cost_scenario == "IRENA2025_central") & (INC.technology == "Total")].iloc[0]
    ck("accelerated - gov plan = incremental (central)", abs(inc_c["accelerated_capex_usd_bn"] - inc_c["gov_plan_capex_usd_bn"] - inc_c["additional_capex_usd_bn"]) < 1e-12)
    ck("unit conversion: 1 GW x 1000 USD/kW = 1 USD bn", abs(capex_table(pd.DataFrame({t: [1.0] * 10 for t in TECHS}, index=YEARS), {t: 1000.0 for t in TECHS})["investment_usd_bn"].iloc[0] - 1.0) < 1e-12)
    ck("existing 2025 capacity not priced (CAPEX uses annual additions 2026-2035 only)", set(AN["year"]) == set(YEARS))
    ck("same cost basis applied to both scenarios within each cost scenario",
       all(AN[(AN.cost_scenario == cn)].groupby("technology")["installed_cost_usd_per_kw"].nunique().max() == 1 for cn in AN.cost_scenario.unique()))
    ck("cross-check: IRENA 2024 cost set reproduces committed gov-plan CAPEX (USD 88.6287 bn)",
       abs(INC[(INC.cost_scenario == "IRENA2024_comparison_2024USD") & (INC.technology == "Total")]["gov_plan_capex_usd_bn"].iloc[0] - 88.6287) < 1e-3)
    CH = pd.DataFrame(checks)
    CH.to_csv(OUT / "investment_calculation_checks.csv", index=False)

    # ---- run record
    def obj_vals(S):
        return {o: {"re_twh": S[o]["summary"]["re_achieved_twh"], "added_gw": {t: S[o]["summary"][f"{t}_added_gw"] for t in TECHS},
                    "capex_irena2024_bn": S[o]["summary"].get("indicative_capex_bn_usd2024")} for o in ("min_gw", "min_capex")}
    rec = {"m_star_refined": m_star, "m_committed": M_COMMITTED, "solver": "scipy linprog (HiGHS), lexicographic: min s then min GW | min CAPEX (EPS 1e-6)",
           "A": {"m": 1.0, "s_star": A_["s_star"], **obj_vals(A_)}, "B": {"m": m_star, "s_star": B_["s_star"], **obj_vals(B_)},
           "B_committed_m": {"m": M_COMMITTED, "s_star": Bc["s_star"], **obj_vals(Bc)}, "korean_offshore_median_usd_per_kw_2025": kor_med}
    pd.Series({k: str(v) for k, v in rec.items()}).to_csv(OUT / "model_runs_record.csv", header=["value"])
    print(CH.to_string(index=False))
    print(cap[["technology", "installed_2025_gw", "gov_plan_additions_2026_2035_gw", "accelerated_additions_2026_2035_gw", "additional_capacity_gw"]].round(4).to_string(index=False))
    print(INC[INC.technology == "Total"][["cost_scenario", "gov_plan_capex_usd_bn", "accelerated_capex_usd_bn", "additional_capex_usd_bn", "offshore_share_gov_plan_pct", "offshore_share_accelerated_pct"]].round(3).to_string(index=False))
    print("m*", m_star, "RE A/B", rA["re_achieved_twh"], rB["re_achieved_twh"], "korean offshore median", round(kor_med, 1))
    return 0 if (CH["result"] == "PASS").all() else 1


if __name__ == "__main__":
    sys.exit(main())
