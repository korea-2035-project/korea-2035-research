#!/usr/bin/env python
"""Integrated H1-H4 assessment (regression, demand, evidence-constrained LP, uncertainty, indicative economics).

Read-only on all earlier data; writes results/phase3_integrated_assessment/ and research/phase3_integrated_assessment/.
"""
from __future__ import annotations

import sys
import warnings

import pandas as pd

from korea2035 import provenance as pv
from korea2035 import settings
from korea2035.integrated import analysis as A
from korea2035.integrated import data as D
from korea2035.integrated import figures as F
from korea2035.integrated import regression as RG
from korea2035.integrated import report as REP


def _w(df: pd.DataFrame, p):
    p.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(p, index=False, float_format="%.6g", lineterminator="\n")


def main() -> int:
    warnings.simplefilter("ignore")
    root = settings.load_config()["root"]
    R, W = root / "results/phase3_integrated_assessment", root / "research/phase3_integrated_assessment"
    I = D.load(root)
    b = I.b
    regs = pd.DataFrame([
        RG.regime_regression(b["renewable_generation_twh"], 2013, "renewable_generation", "Ember"),
        RG.regime_regression(b["renewable_generation_twh"], 2018, "renewable_generation", "Ember"),
        RG.descriptive_growth(I.kpx["kpx_strict_renewables_twh"], "renewable_generation", "KPX strict (official)"),
        RG.regime_regression(I.kpx_total, 2013, "total_generation", "KPX utilities (official)"),
        RG.regime_regression(I.kpx_total, 2018, "total_generation", "KPX utilities (official)"),
        RG.regime_regression(b["total_generation_twh"], 2013, "total_generation", "Ember")])
    kshare = 100 * I.kpx["kpx_strict_renewables_twh"] / I.kpx["kpx_total_utilities_twh"]
    hist_off = regs[regs["basis"] == "KPX strict (official)"].iloc[0]["g_hat_twh_per_yr"]
    hist_emb = regs[(regs["basis"] == "Ember") & (regs["regime_start"] == 2013)].iloc[0]["g_hat_twh_per_yr"]
    growth = []
    E = dict(zip(I.demand["case"], I.demand["e_2035"]))
    for case in I.demand["case"]:
        g = RG.growth_table(I.kpx["kpx_strict_renewables_twh"], float(I.kpx_total.loc[2025]), E[case], f"official | {case}", hist_off,
                            "KPX strict renewables 2018-2025 mean (descriptive)")
        g["historical_share_pp_per_yr"] = (kshare.loc[2025] - kshare.loc[2018]) / 7
        g["historical_cagr_pct"] = 100 * ((I.kpx.loc[2025, "kpx_strict_renewables_twh"] / I.kpx.loc[2018, "kpx_strict_renewables_twh"]) ** (1 / 7) - 1)
        growth.append(g)
    g = RG.growth_table(b["renewable_generation_twh"], float(b.loc[2025, "total_generation_twh"]), float(b.loc[2025, "total_generation_twh"]),
                        "Ember | constant generation", hist_emb, "Ember post-2012 regression (Equation 1)")
    eshare = 100 * b["renewable_generation_twh"] / b["total_generation_twh"]
    g["historical_share_pp_per_yr"] = (eshare.loc[2025] - eshare.loc[2012]) / 13
    g["historical_cagr_pct"] = 100 * ((b.loc[2025, "renewable_generation_twh"] / b.loc[2012, "renewable_generation_twh"]) ** (1 / 13) - 1)
    growth.append(g)
    growth = pd.DataFrame(growth)
    joint = pd.DataFrame([RG.joint_q2(b["renewable_generation_twh"], b["total_generation_twh"], 2013)])
    h3, ledger, uses = A.h3_runs(I)
    acc = A.acceleration(I)
    nest = A.nesting(I)
    mono = A.monotonicity(h3, nest)
    mx = A.matrix(I)
    dep = A.delivery_dependency(I)
    fr = A.frontier(I)
    rob, rob_per = A.robust_analysis(I)
    sens = A.sensitivity(I)
    exp2 = A.experiment2(I)
    inv = A.investment(h3, ledger, I)
    calib = REP.calibration(I)
    demand_tbl = REP.demand_table(I, regs, acc, h3, inv)
    tiers = I.projects.groupby(["tier", "tech", "delivery_verification"]).agg(projects=("project_key", "count"), mw=("mw", "sum")).reset_index()
    T = {"I": I, "regs": regs, "growth": growth, "joint": joint, "h3": h3, "ledger": ledger, "uses": uses, "acc": acc, "nest": nest, "mono": mono,
         "matrix": mx, "dep": dep, "frontier": fr, "robust": rob, "robust_per": rob_per, "sens": sens, "exp2": exp2, "inv": inv, "calib": calib,
         "demand": demand_tbl, "tiers": tiers}
    _w(regs, R / "regression_diagnostics.csv")
    _w(growth, R / "historical_vs_required_growth.csv")
    _w(demand_tbl, R / "demand_forecast_and_uncertainty.csv")
    _w(joint, R / "joint_growth_uncertainty.csv")
    _w(h3.merge(acc.drop(columns=["e_2035_twh"], errors="ignore"), on=["deployment", "demand_case"], how="left"),
       R / "optimisation_scenario_results.csv")
    _w(ledger.groupby(["deployment", "demand_case", "objective", "tech"]).agg(
        named_gw=("named_pipeline_commissioned_gw", "sum"), unnamed_gw=("unnamed_additions_gw", "sum"), retired_gw=("retirements_gw", "sum"),
        stock_2035_gw=("closing_stock_gw", "last"), avg_2035_gw=("avg_2035_gw", "max")).reset_index(), R / "technology_capacity_pathways.csv")
    _w(ledger, R / "capacity_ledger.csv")
    _w(pd.concat([uses, tiers.assign(objective="eligibility_summary")], ignore_index=True), R / "project_delivery_constraints.csv")
    _w(sens, R / "sensitivity_results.csv")
    _w(fr, R / "feasibility_frontier.csv")
    _w(pd.DataFrame(I.register), R / "model_parameter_register.csv")
    _w(nest, R / "nesting_checks.csv")
    _w(mono, R / "monotonicity_checks.csv")
    _w(mx, R / "scenario_matrix.csv")
    _w(dep, R / "delivery_dependency.csv")
    _w(rob, R / "robust_results.csv")
    _w(rob_per, R / "robust_per_scenario.csv")
    _w(exp2, R / "experiment2_incremental_policy_gap.csv")
    _w(inv, R / "investment_requirements.csv")
    _w(calib, R / "calibration_2025.csv")
    _w(acc, R / "required_acceleration.csv")
    figs = F.build_all(I, T, R / "figures")
    W.mkdir(parents=True, exist_ok=True)
    for name, text in REP.documents(T, pv.git_revision(root)).items():
        (W / name).write_text(text, encoding="utf-8")
    print(f"integrated: {len(list(R.glob('*.csv')))} result CSVs; {sum(1 for p in figs.values() if str(p).endswith('.pdf'))} figures; "
          f"{len(h3)} optimisation results; register {len(I.register)} parameters")
    return 0


if __name__ == "__main__":
    sys.exit(main())
