#!/usr/bin/env python
"""Final findings validation (read-only over the committed integrated outputs of 94bffbe).

No optimisation is re-run. Every value is read from results/phase3_integrated_assessment/*.csv or recomputed
from them by arithmetic; model inputs are read through the same loader (korea2035.integrated.data.load).
Writes results/phase3_final_validation/.
"""
from __future__ import annotations

import hashlib
import sys

import numpy as np
import pandas as pd

from korea2035 import settings
from korea2035.integrated import data as D

SRC = "results/phase3_integrated_assessment/"
YEARS = list(range(2026, 2036))

# Deployment metadata (from korea2035.integrated.analysis.DEPLOY / make(); stated explicitly for traceability)
META = {
    "B-e1 sustained": dict(model="B", envelope="e1 sustained median 2018-25 (solar 3.15, onshore 0.16 GW/yr)", tier="none",
                           offshore_limit="historical median 0.005 GW/yr; unnamed offshore permitted from 2030",
                           decisive="historical solar and onshore installation rates", cls="rate-constrained (historical)"),
    "B-e3 peak": dict(model="B", envelope="e3 peak 2018-25 (solar 3.91, onshore 0.23 GW/yr)", tier="none",
                      offshore_limit="historical peak 0.10 GW/yr; unnamed offshore permitted from 2030",
                      decisive="historical peak solar/onshore/offshore installation rates", cls="rate-constrained (historical peak)"),
    "B-e4 plan-implied": dict(model="B", envelope="e4 11th Basic Plan net additions (solar 4.74/2.87; wind on+off 3.06/2.87 GW/yr, 2026-30/2031-35)",
                              tier="none", offshore_limit="combined wind cap shared with onshore; unnamed offshore permitted from 2030",
                              decisive="plan-implied solar and combined wind rates", cls="rate-constrained (plan rates; unidentified projects)"),
    "C-C2 hist rates": dict(model="C", envelope="e1 sustained median (solar, onshore)", tier="C2 (primary + press-verified, central)",
                            offshore_limit="NONE: pipeline windows only (no annual offshore cap); no unnamed offshore",
                            decisive="historical solar/onshore rates and size of evidence-supported offshore pipeline (fully used)",
                            cls="evidence-constrained"),
    "C-C3 plan rates": dict(model="C", envelope="e4 plan-implied (solar; wind on+off combined)", tier="C3 (incl. tracker, central)",
                            offshore_limit="combined wind cap shared with onshore; pipeline offshore only (no unnamed offshore)",
                            decisive="plan-implied solar and combined wind rates; offshore pipeline fully used",
                            cls="evidence-constrained (plan rates)"),
    "C-C4 plan rates": dict(model="C", envelope="e4 plan-implied (solar; wind on+off combined)", tier="C4 (incl. tracker, accelerated)",
                            offshore_limit="combined wind cap shared with onshore; pipeline offshore only (no unnamed offshore)",
                            decisive="combined wind rate (part of the C4 offshore pipeline cannot be commissioned)",
                            cls="evidence-constrained, weakly evidenced pipeline (plan rates)"),
    "C-C4 peak rates": dict(model="C", envelope="e3 peak (solar, onshore)", tier="C4 (incl. tracker, accelerated)",
                            offshore_limit="NONE: pipeline windows only (no annual offshore cap); no unnamed offshore",
                            decisive="pipeline size and evidence quality (offshore uncapped)",
                            cls="OPTIMISTIC UPPER BOUND (no annual offshore construction limit)"),
    "A-market": dict(model="A", envelope="none (no annual installation limits)", tier="none",
                     offshore_limit="NONE (resource bound only: market potential 119 TWh/yr, secondary-reported)",
                     decisive="resource potential only (offshore market potential binds the min-GW solution)",
                     cls="UNCONSTRAINED technical bound (not a deployment pathway)"),
}
ROBUST = "C-C3 plan rates"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def w(df, p):
    p.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(p, index=False, float_format="%.6g", lineterminator="\n")


def main() -> int:
    root = settings.load_config()["root"]
    out = root / "results/phase3_final_validation"
    I = D.load(root)
    rd = lambda n: pd.read_csv(root / SRC / n)  # noqa: E731
    growth = rd("historical_vs_required_growth.csv").set_index("case")
    regs = rd("regression_diagnostics.csv")
    h3 = rd("optimisation_scenario_results.csv")
    acc = rd("required_acceleration.csv")
    rob = rd("robust_results.csv")
    rper = rd("robust_per_scenario.csv")
    inv = rd("investment_requirements.csv")
    cal = rd("calibration_2025.csv")
    fr = rd("feasibility_frontier.csv")
    uses = rd("project_delivery_constraints.csv")
    sens = rd("sensitivity_results.csv")
    exp2 = rd("experiment2_incremental_policy_gap.csv")
    dep = rd("delivery_dependency.csv")

    E = dict(zip(I.demand["case"], I.demand["e_2035"]))
    H = h3[h3["objective"] == "min_gw"].set_index(["deployment", "demand_case"])
    HC = h3[h3["objective"] == "min_capex"].set_index(["deployment", "demand_case"])
    M = acc.set_index(["deployment", "demand_case"])["required_envelope_multiplier"]
    IV = inv.set_index(["deployment", "demand_case", "objective"])
    EMAX = fr[fr["kind"].str.startswith("E_max")].set_index("deployment")
    RB = rob.set_index("role")
    r_c, r_r = RB.loc["minimum multiplier meeting official central case"], RB.loc["minimum multiplier meeting 30% in EVERY scenario (robust)"]
    cf = {t: I.cf["official"][t][1] for t in D.TECHS}
    e4 = I.envelopes["e4_plan_implied"]
    plan_wind_total = sum(e4["wind"])                     # GW net wind (on+off) additions 2026-2035 at plan rates
    off_hist_peak = I.envelopes["e3_peak"]["offshore"][0]

    # ---------------- weak-evidence breakdown (C4 peak, official, min-GW)
    u = uses[(uses["deployment"] == "C-C4 peak rates") & (uses["demand_case"] == "B_official") & (uses["objective"] == "min_gw")].copy()

    def gen(row):
        tot = 0.0
        for part in str(row["commissioning_years"]).split(";"):
            if ":" in part:
                y, mw = part.split(":")
                tot += float(mw) / 1000 * D.HOURS * cf[row["tech"]] * (1.0 if int(y) < 2035 else 0.5)
        return tot
    u["generation_2035_twh_recomputed"] = u.apply(gen, axis=1)
    u = u.sort_values(["weak_delivery_evidence", "commissioned_mw", "project_key"], ascending=[False, False, True])
    c4p = H.loc[("C-C4 peak rates", "B_official")]
    weak_twh, named_twh, re_twh, base_twh = (c4p["weak_evidence_generation_twh"], c4p["named_generation_twh"], c4p["re_achieved_twh"],
                                             c4p["base_generation_twh"])
    denoms = pd.DataFrame([
        {"denominator": "total 2035 renewable generation (as reported)", "denominator_twh": re_twh, "share_pct": 100 * weak_twh / re_twh},
        {"denominator": "new generation 2026-2035 (total minus existing fleet + hydro/bio)", "denominator_twh": re_twh - base_twh,
         "share_pct": 100 * weak_twh / (re_twh - base_twh)},
        {"denominator": "named-project generation", "denominator_twh": named_twh, "share_pct": 100 * weak_twh / named_twh},
        {"denominator": "30% requirement under official demand (207.45 TWh)", "denominator_twh": 0.3 * E["B_official"],
         "share_pct": 100 * weak_twh / (0.3 * E["B_official"])}])
    denoms.insert(0, "numerator_weak_evidence_twh", weak_twh)
    cats = (u.groupby(["tech", "delivery_verification", "weak_delivery_evidence"])
            .agg(projects=("project_key", "count"), commissioned_mw=("commissioned_mw", "sum"), generation_2035_twh=("generation_2035_twh_recomputed", "sum"))
            .reset_index())
    codb = u.groupby("cod_basis").agg(projects=("project_key", "count"), commissioned_mw=("commissioned_mw", "sum")).reset_index()
    w(u[["project_key", "project_name", "tech", "eligible_mw", "window_start", "commissioned_mw", "commissioning_years", "delivery_verification",
         "cod_basis", "weak_delivery_evidence", "generation_2035_twh_recomputed"]], out / "weak_evidence_projects_c4_peak_official.csv")
    w(pd.concat([cats.assign(table="by delivery category"), codb.assign(table="by commissioning-year basis"),
                 denoms.assign(table="alternative denominators")], ignore_index=True), out / "weak_evidence_breakdown.csv")

    # ---------------- acceleration thresholds with explicit bases
    base_rates = {"e1_sustained_median": "e1", "e3_peak": "e3", "e4_plan_implied": "e4"}
    th = []
    for (dpl, dc), m in M.items():
        if dpl.startswith("A-") or dpl not in H.index.get_level_values(0):
            continue
        if "plan" in dpl:
            base = "e4 plan-implied (11th Basic Plan net additions)"
            imp = {"solar_2026_30": m * e4["solar"][0], "solar_2031_35": m * e4["solar"][5], "wind_2026_30": m * e4["wind"][0], "wind_2031_35": m * e4["wind"][5]}
        elif "peak" in dpl:
            base = "e3 peak historical"
            imp = {"solar_2026_30": m * I.envelopes["e3_peak"]["solar"][0], "onshore": m * I.envelopes["e3_peak"]["onshore"][0]}
        elif "e2" in dpl:
            base = "e2 max 5-yr historical"
            imp = {"solar_2026_30": m * I.envelopes["e2_max_5yr"]["solar"][0], "onshore": m * I.envelopes["e2_max_5yr"]["onshore"][0]}
        else:
            base = "e1 sustained median historical"
            imp = {"solar_2026_30": m * I.envelopes["e1_sustained_median"]["solar"][0], "onshore": m * I.envelopes["e1_sustained_median"]["onshore"][0]}
        uncapped = dpl.startswith("C-") and ("hist" in dpl or "peak" in dpl)
        th.append({"deployment": dpl, "demand_case": dc, "required_multiplier": m, "multiplier_base": base,
                   "offshore_limit": ("NONE (pipeline windows only)" if uncapped else "combined wind cap" if "plan" in dpl else
                                      "historical offshore cap" if dpl.startswith("B-") else ""),
                   "tier": dpl.split()[0].replace("C-", "") if dpl.startswith("C-") else "none",
                   "unidentified_offshore_allowed": dpl.startswith("B-") or "unidentified" in dpl,
                   "weak_evidence_share_at_m1_pct": H.loc[(dpl, dc), "weak_evidence_share_of_re_pct"] if (dpl, dc) in H.index else np.nan,
                   "headline_group": ("multiple of government planned rates" if "plan" in dpl else
                                      "multiple of historical rates (not policy-comparable)" if not uncapped else
                                      "NOT comparable: offshore uncapped"),
                   **{f"implied_gw_per_yr_{k}": v for k, v in imp.items()}})
    th = pd.DataFrame(th).sort_values(["demand_case", "headline_group", "deployment"]).reset_index(drop=True)
    w(th, out / "acceleration_thresholds.csv")

    # ---------------- definitive scenario comparison
    rows = []
    for dpl, mt in META.items():
        r = H.loc[(dpl, "B_official")]
        obj = "min_gw"
        row = {"pathway": dpl, "model": mt["model"], "envelope": mt["envelope"], "evidence_tier": mt["tier"], "offshore_limit": mt["offshore_limit"],
               "envelope_multiplier": 1.0, "objective": obj,
               "re_2035_constant_twh": H.loc[(dpl, "A_constant"), "re_achieved_twh"], "meets_30_constant": bool(H.loc[(dpl, "A_constant"), "target_achieved"]),
               "re_2035_official_twh": r["re_achieved_twh"], "share_official_pct": r["re_share_pct"], "shortfall_official_twh": r["shortfall_twh"],
               "meets_30_official": bool(r["target_achieved"]),
               "re_2035_stress_twh": H.loc[(dpl, "S_stress"), "re_achieved_twh"], "meets_30_stress": bool(H.loc[(dpl, "S_stress"), "target_achieved"]),
               "required_multiplier_official": M.get((dpl, "B_official"), np.nan),
               "multiplier_base": ("plan-implied rates" if "plan" in dpl else "historical rates" if mt["model"] != "A" else "n/a"),
               "solar_added_gw": r["solar_added_gw"], "onshore_added_gw": r["onshore_added_gw"], "offshore_added_gw": r["offshore_added_gw"],
               "offshore_named_gw": r["offshore_named_gw"], "offshore_unnamed_gw": r["offshore_unnamed_gw"],
               "capex_bn_usd2024": IV.loc[(dpl, "B_official", "min_gw"), "total_capex_bn_usd2024"],
               "capex_classification": ("indicative capital of a non-attaining pathway" if not r["target_achieved"] else
                                        "indicative capital, unconstrained (min-GW)"),
               "weak_evidence_share_of_re_pct": r["weak_evidence_share_of_re_pct"], "binding_constraints_official": r["binding_constraints"],
               "decisive_constraint": mt["decisive"], "credibility_class": mt["cls"],
               "source": f"{SRC}optimisation_scenario_results.csv [deployment={dpl}; objective=min_gw]"}
        rows.append(row)
        if dpl == "A-market":
            rc = HC.loc[(dpl, "B_official")]
            rows.append({**row, "pathway": "A-market (min-CAPEX)", "objective": "min_capex",
                         "re_2035_constant_twh": HC.loc[(dpl, "A_constant"), "re_achieved_twh"],
                         "solar_added_gw": rc["solar_added_gw"], "onshore_added_gw": rc["onshore_added_gw"], "offshore_added_gw": rc["offshore_added_gw"],
                         "offshore_named_gw": 0.0, "offshore_unnamed_gw": rc["offshore_unnamed_gw"],
                         "capex_bn_usd2024": IV.loc[(dpl, "B_official", "min_capex"), "total_capex_bn_usd2024"],
                         "capex_classification": "UNCONSTRAINED LOWER-BOUND CAPEX (all solar; built in a single year; no installation limits)",
                         "binding_constraints_official": rc["binding_constraints"],
                         "source": f"{SRC}optimisation_scenario_results.csv + investment_requirements.csv [A-market; min_capex]"})
    for lab, rr in (("C3 at 1.4209x plan rates (shared schedule)", r_c), ("C3 at 1.7656x plan rates (robust shared schedule)", r_r)):
        m = rr["envelope_multiplier"]
        p = rper[(rper["envelope_multiplier"].round(4) == round(m, 4)) & (rper["pathway"] == "shared robust")].set_index("scenario")
        rows.append({"pathway": lab, "model": "C", "envelope": META[ROBUST]["envelope"] + f" x {m:.4f}", "evidence_tier": META[ROBUST]["tier"],
                     "offshore_limit": META[ROBUST]["offshore_limit"], "envelope_multiplier": m, "objective": "robust: min worst-case shortfall, then min GW",
                     "re_2035_constant_twh": np.nan, "meets_30_constant": np.nan,
                     "re_2035_official_twh": p.loc["B_official|CF central|delay 0", "re_achieved_twh"],
                     "share_official_pct": p.loc["B_official|CF central|delay 0", "re_share_pct"],
                     "shortfall_official_twh": p.loc["B_official|CF central|delay 0", "shortfall_twh"],
                     "meets_30_official": bool(p.loc["B_official|CF central|delay 0", "target_achieved"]),
                     "re_2035_stress_twh": p.loc["S_stress|CF central|delay 0", "re_achieved_twh"],
                     "meets_30_stress": bool(p.loc["S_stress|CF central|delay 0", "target_achieved"]),
                     "required_multiplier_official": m, "multiplier_base": "plan-implied rates",
                     "solar_added_gw": np.nan, "onshore_added_gw": np.nan, "offshore_added_gw": np.nan, "offshore_named_gw": np.nan, "offshore_unnamed_gw": np.nan,
                     "total_added_gw": rr["robust_total_gw"], "capex_bn_usd2024": rr["robust_capex_bn_usd"],
                     "capex_classification": "indicative capital of a specified constrained pathway (IRENA global costs; not a financing requirement)",
                     "weak_evidence_share_of_re_pct": np.nan, "binding_constraints_official": "envelope:solar; envelope:wind (scaled)",
                     "decisive_constraint": ("installation rate" if m < 1.5 else "worst case: stress demand x low CFs (S_stress|CF low)"),
                     "credibility_class": "rate-constrained at above-plan rates (C3 evidence tier)",
                     "worst_case_shortfall_twh": rr["robust_worst_case_shortfall_twh"],
                     "source": f"{SRC}robust_results.csv + robust_per_scenario.csv [multiplier={m:.4f}]"})
    dsc = pd.DataFrame(rows)
    mx = dsc["pathway"].str.replace(" (min-CAPEX)", "", regex=False).map(EMAX["re_available_twh"])
    dsc["max_achievable_re_2035_twh"] = mx.where(mx.notna(), dsc["re_2035_official_twh"].where(dsc["envelope_multiplier"] != 1.0))
    for dc in ("A_constant", "B_official", "S_stress"):
        dsc[f"max_margin_vs_30pct_{dc}_twh"] = dsc["max_achievable_re_2035_twh"] - 0.3 * E[dc]
    dsc["total_added_gw"] = dsc["total_added_gw"].fillna(dsc[["solar_added_gw", "onshore_added_gw", "offshore_added_gw"]].sum(axis=1, min_count=1)) \
        if "total_added_gw" in dsc else dsc[["solar_added_gw", "onshore_added_gw", "offshore_added_gw"]].sum(axis=1)
    w(dsc, out / "definitive_scenario_comparison.csv")

    # ---------------- reconciliation rows
    go, gb = growth.loc["official | A_constant"], growth.loc["official | B_official"]
    k18, k25 = float(I.kpx.loc[2018, "kpx_strict_renewables_twh"]), float(I.kpx.loc[2025, "kpx_strict_renewables_twh"])
    c4plan = H.loc[("C-C4 plan rates", "B_official")]
    c4plan_c = H.loc[("C-C4 plan rates", "A_constant")]
    a_cap = {d: IV.loc[("A-market", d, "min_capex")] for d in ("A_constant", "B_official")}
    wcal = cal[(cal["technology"] == "wind") & (cal["basis"] == "official (KPX)")].iloc[0]
    cf25 = wcal["observed_2025_twh"] / (D.HOURS * wcal["avg_capacity_2025_gw"])
    onshore_2035_c4plan_c = I.k0["onshore"] + c4plan_c["onshore_added_gw"]
    wind_bias_c4plan_c = onshore_2035_c4plan_c * D.HOURS * (cf["onshore"] - cf25)
    margin_c4plan_c = EMAX.loc["C-C4 plan rates", "re_available_twh"] - 0.3 * E["A_constant"]
    delay_rows = sens[sens["parameter"].str.contains("delay")]
    rp_delay = rper[rper["pathway"] == "shared robust"].copy()
    rp_delay["cond"] = rp_delay["scenario"].str.replace(r"\|delay \d", "", regex=True)
    delay_invariant = bool((rp_delay.groupby(["envelope_multiplier", "cond"])["re_achieved_twh"].nunique() == 1).all())
    c3w = uses[(uses["deployment"] == "C-C3 plan rates") & (uses["demand_case"] == "B_official") & (uses["objective"] == "min_gw")]
    c4w = uses[(uses["deployment"] == "C-C4 plan rates") & (uses["demand_case"] == "B_official") & (uses["objective"] == "min_gw")]
    late_c4_mw = c4w[c4w["window_start"] >= 2033]["eligible_mw"].sum()
    re13 = regs[(regs["basis"] == "Ember") & (regs["regime_start"] == 2013)].iloc[0]

    def R(rid, claim, val, recomp, status, files, model="", dplm="", dc="", tier="", env="", off="", cfa="", obj="", m="", den="", note="", fw=""):
        return {"result_id": rid, "claim_as_reported": claim, "validated_value": val, "recomputation": recomp, "status": status,
                "source_files": files, "model": model, "deployment": dplm, "demand_case": dc, "tier": tier, "envelope": env,
                "offshore_limit": off, "cf_assumption": cf_txt if cfa == "" else cfa, "objective": obj, "multiplier": m, "denominator": den,
                "interpretation_note": note, "future_work_flag": fw}
    cf_txt = (f"official central: solar {cf['solar']:.4f}, onshore {cf['onshore']:.4f} (KPX/IRENA 2018-25 median), offshore {cf['offshore']:.2f} "
              "(external midpoint)")
    rec = [
        R("1a", "historical renewable growth 5.26 TWh/yr", f"{go['historical_growth_twh_per_yr']:.4f}",
          f"({k25:.4f} - {k18:.4f})/7 = {(k25 - k18) / 7:.4f}", "confirmed", f"{SRC}historical_vs_required_growth.csv; KPX strict renewables (data.load)",
          model="descriptive mean (no regime regression possible, n=7)", dc="n/a", cfa="n/a",
          note="official KPX strict renewables 2018-2025; descriptive, not a statistical test"),
        R("1b", "acceleration 2.30x (constant generation)", f"{go['acceleration_ratio']:.4f}",
          f"(0.30 x {E['A_constant']:.3f} - {k25:.4f})/10 = {go['required_growth_twh_per_yr']:.4f}; / {go['historical_growth_twh_per_yr']:.4f}",
          "confirmed", f"{SRC}historical_vs_required_growth.csv [official | A_constant]", dc="A_constant", cfa="n/a",
          note="accounting requirement vs descriptive history; Ember-basis equivalent 2.78x (separate accounting)"),
        R("1c", "acceleration 2.86x (official projected generation)", f"{gb['acceleration_ratio']:.4f}",
          f"(207.45 - {k25:.4f})/10 = {gb['required_growth_twh_per_yr']:.4f}; / {gb['historical_growth_twh_per_yr']:.4f}", "confirmed",
          f"{SRC}historical_vs_required_growth.csv [official | B_official]", dc="B_official", cfa="n/a"),
        R("1d", "post-2012 acceleration statistically significant (Ember)", f"beta={re13['beta_twh']:.3f}; p_HAC={re13['beta_p_hac']:.2e}",
          "OLS with Newey-West (1 lag) SEs on first differences 2001-2025", "confirmed", f"{SRC}regression_diagnostics.csv [Ember, 2013]",
          model="Equation (1)", dc="n/a", cfa="n/a",
          note="significance establishes a regime change in growth, NOT target sufficiency; Ember basis only"),
        R("2a", "official 2035 requirement 207.45 TWh", f"{0.3 * E['B_official']:.2f}", "0.30 x 691.5", "confirmed",
          "data/phase3b/evidence (KEEI compilation of MOTIE 2025)", dc="B_official", cfa="n/a"),
        R("2b", "government-plan gap 27.55 TWh", f"{0.3 * E['B_official'] - 179.9:.2f}", "207.45 - 179.9 (plan renewables 2035)", "confirmed",
          "data/phase3b/evidence", dc="B_official", cfa="n/a",
          note="distinct from the 29.38 TWh demand-growth burden (207.45 - 178.07)"),
        R("2c", "demand-growth burden 29.38 TWh", f"{0.3 * E['B_official'] - 0.3 * E['A_constant']:.2f}", "0.30 x (691.5 - 593.571)", "confirmed",
          f"{SRC}demand_forecast_and_uncertainty.csv", dc="B_official vs A_constant", cfa="n/a"),
    ]
    for rid, dpl in (("3a", "B-e1 sustained"), ("3b", "C-C2 hist rates"), ("3c", "B-e4 plan-implied"), ("3d", "C-C4 peak rates"), ("3e", "C-C4 plan rates")):
        r = H.loc[(dpl, "B_official")]
        mt = META[dpl]
        rec.append(R(rid, f"modelled 2035 RE under {dpl}", f"{r['re_achieved_twh']:.3f}",
                     f"base {r['base_generation_twh']:.3f} + named {r['named_generation_twh']:.3f} + unnamed {r['unnamed_generation_twh']:.3f}",
                     "confirmed" if dpl != "C-C4 peak rates" else "confirmed-reframed",
                     f"{SRC}optimisation_scenario_results.csv", model=mt["model"], dplm=dpl, dc="B_official", tier=mt["tier"], env=mt["envelope"],
                     off=mt["offshore_limit"], obj="min_gw (stage 1 min shortfall)", m="1.0",
                     note=("OPTIMISTIC UPPER BOUND: 32.5 GW offshore with no annual offshore limit; same pipeline under plan wind cap gives "
                           f"{c4plan['re_achieved_twh']:.1f} TWh" if dpl == "C-C4 peak rates" else
                           "reported alongside 198.8 to show the effect of an annual offshore limit" if dpl == "C-C4 plan rates" else ""),
                     fw=("offshore annual cap absent in hist/peak C-configurations by design (off='window'); label did not state it"
                         if dpl in ("C-C4 peak rates", "C-C2 hist rates") else "")))
    rec += [
        R("4a", "minimum installation acceleration 1.30x", f"{M[('B-e4 plan-implied', 'B_official')]:.4f}",
          "bisection on uniform envelope multiplier to s*=0 (tol 0.005)", "pathway-specific", f"{SRC}required_acceleration.csv",
          model="B", dplm="B-e4 plan-implied", dc="B_official", tier="none", env=META["B-e4 plan-implied"]["envelope"],
          off=META["B-e4 plan-implied"]["offshore_limit"], m="m*",
          note=("NOT a universal requirement. Plan-rate thresholds: " + "; ".join(
              f"{d} {M[(d, 'B_official')]:.2f}x" for d in ("C-C1 plan rates", "C-C2 plan rates", "C-C3 plan rates", "C-C4 plan rates",
                                                             "C-C2 plan rates + unidentified offshore")) +
                f". C4 peak {M[('C-C4 peak rates', 'B_official')]:.2f}x is relative to PEAK HISTORICAL rates with uncapped offshore (not comparable)")),
        R("4b", "relationship between 198.8 TWh and 1.30x", "different constraint sets",
          f"198.8 = C-C4 peak at m=1 (e3 + uncapped pipeline offshore); 1.30 = B-e4 m* (e4 + unnamed offshore within combined wind cap, no named projects). "
          f"C4 offshore commissioned {c4p['offshore_named_gw']:.2f} GW > plan-implied total wind additions {plan_wind_total:.2f} GW",
          "reconciled", f"{SRC}optimisation_scenario_results.csv; required_acceleration.csv",
          note="differ in envelope base, eligibility (C4 vs none), offshore cap (none vs combined wind) and multiplier; not contradictory"),
        R("5", "44% weak-evidence dependency", f"{100 * weak_twh / re_twh:.2f}%",
          f"{weak_twh:.3f} / {re_twh:.3f}; recomputed from project schedule: {u[u['weak_delivery_evidence'] == True]['generation_2035_twh_recomputed'].sum():.3f} TWh",  # noqa: E712
          "confirmed-reframed", f"{SRC}project_delivery_constraints.csv; optimisation_scenario_results.csv", model="C", dplm="C-C4 peak rates",
          dc="B_official", tier="C4", env=META["C-C4 peak rates"]["envelope"], off=META["C-C4 peak rates"]["offshore_limit"], obj="min_gw", m="1.0",
          den="total 2035 renewable generation incl. existing fleet + hydro/bio",
          note=(f"{len(u)} projects; {u['commissioned_mw'].sum():.0f} MW commissioned, {u[u['weak_delivery_evidence'] == True]['commissioned_mw'].sum():.0f} MW weak; "  # noqa: E712
                "alternative denominators: " + "; ".join(f"{d['denominator']}: {d['share_pct']:.1f}%" for _, d in denoms.iterrows()) +
                ". weak = delivery_verification not in {construction independently documented, financing/FID documented}")),
        R("6", "robust multiplier 1.77x; eight scenarios", f"{r_r['envelope_multiplier']:.4f}",
          "shared x/z LP over {official, stress} x {CF all central, all low} x {named delay 0, +1}; bisection on worst case", "confirmed-reframed",
          f"{SRC}robust_results.csv; robust_per_scenario.csv", model="C", dplm=ROBUST, dc="B_official, S_stress", tier="C3",
          env=META[ROBUST]["envelope"], off=META[ROBUST]["offshore_limit"], cfa="central or low (2018-25 min; offshore 0.233) for all technologies",
          obj="min worst-case shortfall, then min GW", m="1.7656",
          note=f"delay dimension had no effect (identical results: {delay_invariant}); 4 effective conditions; binding = S_stress|CF low (0.30 x 718.44 = 215.53 TWh)",
          fw="delay formulated as a lag on optional, reschedulable commissioning; reformulate as eligibility-window shift"),
        R("7", "robustness premium +23 GW and USD 19.5 bn", f"{r_r['robust_total_gw'] - r_c['robust_total_gw']:.3f} GW; "
          f"{r_r['robust_capex_bn_usd'] - r_c['robust_capex_bn_usd']:.3f} bn USD",
          f"{r_r['robust_total_gw']:.3f} - {r_c['robust_total_gw']:.3f} GW; {r_r['robust_capex_bn_usd']:.3f} - {r_c['robust_capex_bn_usd']:.3f} bn",
          "confirmed-reframed", f"{SRC}robust_results.csv", model="C", dplm=ROBUST, tier="C3", m="1.7656 vs 1.4209",
          note=("difference between two shared schedules at different multipliers (all-scenario vs official-central coverage); NOT a conventional "
                f"robustness premium: the same-multiplier premium vs scenario-specific optima is {rob['robustness_gw_premium'].abs().max():.3f} GW "
                "because every schedule is the maximum build; CAPEX priced on min-GW robust schedule at IRENA 2024 USD")),
        R("8", "total indicative CAPEX USD 62-77 bn", f"{a_cap['A_constant']['total_capex_bn_usd2024']:.3f}-{a_cap['B_official']['total_capex_bn_usd2024']:.3f}",
          f"all solar: {a_cap['A_constant']['solar_capex_bn_usd2024'] / 0.691:.1f} / {a_cap['B_official']['solar_capex_bn_usd2024'] / 0.691:.1f} GW x USD 691/kW; "
          f"peak annual = total ({a_cap['B_official']['peak_annual_capex_bn_usd2024']:.3f})", "confirmed-reframed",
          f"{SRC}investment_requirements.csv [A-market, min_capex]", model="A", dplm="A-market", dc="A_constant / B_official",
          env="none", off="none", obj="min_capex", den="n/a",
          note=("UNCONSTRAINED LOWER-BOUND CAPEX (no installation limits; single-year build); constrained target-meeting schedules: "
                f"USD {r_c['robust_capex_bn_usd']:.1f} bn (C3 x1.42, official central) and {r_r['robust_capex_bn_usd']:.1f} bn (C3 x1.77, all scenarios); "
                "IRENA 2024 global costs (solar 691, onshore 1041, offshore 2852 USD/kW); excludes grid, system, financing and development costs")),
        R("9", "~20% wind calibration difference", f"{wcal['deviation_pct']:.2f}% ({wcal['deviation_twh']:.3f} TWh)",
          f"8.76 x {wcal['cf_central_2018_2025']:.4f} x {wcal['avg_capacity_2025_gw']:.4f} vs observed {wcal['observed_2025_twh']:.3f}; 2025-implied CF {cf25:.4f}",
          "confirmed; limitation-flagged", f"{SRC}calibration_2025.csv; sensitivity_results.csv", dc="2025 observed", cfa="wind central 0.2128 vs 2025-implied",
          note=(f"bias favours feasibility (negative findings conservative); wind CF low adds "
                f"{sens[(sens['parameter'].str.startswith('wind CF')) & (sens['side'] == 'low')]['delta_shortfall_twh'].iloc[0]:.2f} TWh shortfall (C3 plan, official). "
                f"Only matrix success (C4 plan rates, constant demand) has margin {margin_c4plan_c:.2f} TWh vs indicative onshore CF bias "
                f"{wind_bias_c4plan_c:.2f} TWh ({onshore_2035_c4plan_c:.2f} GW onshore x 8.76 x ({cf['onshore']:.4f}-{cf25:.4f})) -> not robust"),
          fw="no re-run with 2025-implied wind CF; status of the constant-demand C4 plan-rate success is calibration-sensitive"),
        R("V4-delay", "commissioning delay has no effect", f"delta shortfall {delay_rows['delta_shortfall_twh'].abs().max():.3f} TWh",
          f"C3 latest window_start {int(c3w['window_start'].max())} (+2 <= 2034); C4 eligible MW with window_start >= 2033: {late_c4_mw:.0f}",
          "limitation-flagged", "src/korea2035/integrated/optimise.py:73; " + f"{SRC}sensitivity_results.csv; project_delivery_constraints.csv",
          note=("delay shifts the generation year of an optional, reschedulable commissioning variable; annual limits apply in the decision year; "
                "the LP re-times named projects earlier and substitutes unnamed onshore under the same binding wind cap"),
          fw="H4 delay dimension INCONCLUSIVE; reformulate delay as eligibility-window shift with caps in the operating year"),
        R("V8-coverage", "largest sensitivity: statistical coverage (KPX / Ember CFs) -21.6 TWh",
          f"{sens[(sens['parameter'].str.startswith('statistical coverage')) & (sens['side'] == 'high')]['delta_shortfall_twh'].iloc[0]:.3f} TWh",
          f"Ember CFs (solar {I.cf['ember']['solar'][1]:.4f}) and Ember non-VRE renewables ({I.h_ember[1]:.2f} TWh) evaluated against the KPX-basis "
          "demand (691.5 TWh): korea2035.integrated.analysis.make(cf_basis='ember')", "limitation-flagged",
          "src/korea2035/integrated/analysis.py (make); " + f"{SRC}sensitivity_results.csv",
          note=("MIXED-BASIS calculation (Ember numerator inputs vs KPX denominator); reflects statistical coverage/definition, not technology "
                "performance; exclude from the ranking of performance uncertainties; next largest: demand (17.6 TWh swing), evidence tier (14.6), wind CF (12.0)"),
          fw="a consistent Ember-basis run would need an Ember-basis 2035 demand; not attempted (no new modelling)"),
        R("V7-exp2","Experiment 2 solar GW 20.9 vs 22.0", "20.94 (full year) / 22.04 (built evenly)",
          "27.55 / (8.76 x 0.1502) and / 0.95 availability", "confirmed", f"{SRC}experiment2_incremental_policy_gap.csv", note="both reported; report text used 22.0"),
        R("V7-base", "2035 existing fleet + hydro/bio 60.44 TWh vs 57.29 observed 2025", f"{base_twh:.3f}",
          f"{I.h_official[1]:.3f} + 8.76 x (0.1502 x {I.k0['solar']:.3f} + 0.2128 x {I.k0['onshore']:.3f} + 0.30 x {I.k0['offshore']:.3f})",
          "confirmed", f"{SRC}optimisation_scenario_results.csv", note="end-2025 capacity for a full year vs 2025 average capacity; offshore CF external"),
        R("V6-provenance", "documents state 'code base revision b2bbfb6...+dirty'", "generated from uncommitted tree on b2bbfb6; committed as 94bffbe",
          "two byte-identical runs before commit; no code edits between final run and commit", "explained (historical files unchanged)",
          "research/phase3_integrated_assessment/*.md", fw="none"),
    ]
    rec = pd.DataFrame(rec)
    w(rec, out / "headline_results_reconciliation.csv")

    # ---------------- evidence-to-claim matrix
    ecm = pd.DataFrame([
        {"claim": "Official-basis renewable generation grew 5.26 TWh/yr in 2018-2025", "evidence": "KPX strict renewables 20.48 -> 57.29 TWh",
         "file_keys": f"{SRC}historical_vs_required_growth.csv [official | *] historical_growth_twh_per_yr", "basis": "empirical (descriptive)",
         "caveat": "n=7 differences; descriptive only"},
        {"claim": "Renewable growth accelerated after 2012", "evidence": f"Ember beta {re13['beta_twh']:.2f} TWh/yr, HAC p {re13['beta_p_hac']:.1e}",
         "file_keys": f"{SRC}regression_diagnostics.csv [Ember, 2013]", "basis": "empirical (statistical)",
         "caveat": "Ember accounting; significance is not target sufficiency"},
        {"claim": "30% requires 2.3x (constant) to 2.9x (official) the historical growth", "evidence": "accounting: 0.30E vs 57.29 TWh",
         "file_keys": f"{SRC}historical_vs_required_growth.csv acceleration_ratio", "basis": "empirical + accounting", "caveat": "requirement depends on E_2035"},
        {"claim": "Demand growth to 691.5 TWh adds 29.38 TWh to the requirement", "evidence": "0.30 x (691.5 - 593.57)",
         "file_keys": f"{SRC}demand_forecast_and_uncertainty.csv", "basis": "accounting on published projection", "caveat": "projection, not forecast; no probabilities"},
        {"claim": "Historical installation rates deliver ~103-115 TWh in 2035 (official demand)", "evidence": "LP B-e1/B-e3",
         "file_keys": f"{SRC}optimisation_scenario_results.csv [B-e1 sustained, B-e3 peak; B_official; min_gw]", "basis": "conditional (model)",
         "caveat": "central CFs; wind CF overstated vs 2025"},
        {"claim": "Plan-implied rates deliver 173.4 TWh, 34.1 TWh short", "evidence": "LP B-e4", "file_keys": f"{SRC}optimisation_scenario_results.csv [B-e4]",
         "basis": "conditional (model)", "caveat": "net plan rates; includes 17.4 GW unidentified offshore"},
        {"claim": "Same C4 pipeline: 179.5 TWh with plan wind cap vs 198.8 TWh with no offshore cap", "evidence": "LP C-C4 plan vs C-C4 peak",
         "file_keys": f"{SRC}optimisation_scenario_results.csv [C-C4 plan rates; C-C4 peak rates]", "basis": "conditional (model)",
         "caveat": "198.8 is an optimistic upper bound (32.5 GW offshore, uncapped)"},
        {"claim": "Up to ~44% of 2035 RE in the most optimistic evidence pathway relies on weakly evidenced projects", "evidence": "88.21/198.80 TWh",
         "file_keys": "results/phase3_final_validation/weak_evidence_breakdown.csv", "basis": "empirical evidence classes x model schedule",
         "caveat": "denominator includes existing fleet; 97.8% of named generation"},
        {"claim": "30% needs 1.24-1.46x plan-implied rates (official demand), 1.30x without named projects", "evidence": "m* bisection",
         "file_keys": "results/phase3_final_validation/acceleration_thresholds.csv", "basis": "conditional (model)",
         "caveat": "uniform scaling of all envelopes; lower values rely on weak evidence or unidentified offshore"},
        {"claim": "Covering stress demand and low CFs needs 1.77x plan rates (C3)", "evidence": "robust shared-schedule LP",
         "file_keys": f"{SRC}robust_results.csv", "basis": "conditional (model)", "caveat": "4 effective scenarios; delay dimension uninformative"},
        {"claim": "Unconstrained lower-bound CAPEX USD 62-77 bn", "evidence": "Model A min-CAPEX, all solar at USD 691/kW",
         "file_keys": f"{SRC}investment_requirements.csv [A-market, min_capex]", "basis": "conditional (global cost assumption)",
         "caveat": "no installation limits; not a pathway cost"},
        {"claim": "Constrained target-meeting schedules indicate USD 90.9-110.4 bn capital", "evidence": "robust LP schedules at 1.42x / 1.77x",
         "file_keys": f"{SRC}robust_results.csv robust_capex_bn_usd", "basis": "conditional (global cost assumption)",
         "caveat": "excludes grid, system, financing, development costs; not verified financing needs"},
        {"claim": "Economic and commercial feasibility is unresolved", "evidence": "no Korean WACC, grid-cost, financing or revenue data",
         "file_keys": "research/phase3_integrated_assessment/economic_feasibility_assessment.md", "basis": "unresolved", "caveat": "evidence gap"},
        {"claim": "Commissioning delay effect is not established", "evidence": "delay formulation absorbed by window slack",
         "file_keys": "src/korea2035/integrated/optimise.py:73; sensitivity_results.csv", "basis": "unresolved (experiment limitation)",
         "caveat": "future work"},
    ])
    w(ecm, out / "evidence_to_claim_matrix.csv")

    # ---------------- preservation hashes of the 94bffbe outputs
    files = sorted(list((root / "results/phase3_integrated_assessment").rglob("*.*")) + list((root / "research/phase3_integrated_assessment").glob("*.*")))
    w(pd.DataFrame({"path": [str(p.relative_to(root)) for p in files], "sha256": [sha(p) for p in files]}), out / "integrated_outputs_sha256.csv")
    print(f"final validation: {len(rec)} reconciliation rows; {len(dsc)} scenario rows; {len(th)} thresholds; {len(u)} C4-peak projects; "
          f"{len(files)} preserved outputs hashed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
