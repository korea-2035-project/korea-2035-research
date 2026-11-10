"""B4: denominator reconciliation, 30% target cases and required deployment acceleration (arithmetic only;
the technology mix is illustrative, not optimised)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .data import HOURS

THETA = 0.30
YEARS = 10  # 2025 -> 2035
OMITTED = ("retirements/repowering (assumed 0); module and turbine degradation; incremental curtailment beyond the 2018-2025 "
           "level; grid and connection constraints; offshore-specific CF (national wind CF used); hydro/bioenergy/other held at 2025 level")


def reconciliation(b: pd.DataFrame, kpx: pd.DataFrame, plan: pd.DataFrame) -> pd.DataFrame:
    rows = []

    def add(name, year, value, definition, origin, vintage, calculation, evidence, status):
        rows.append({"figure": name, "year": year, "value_twh": value, "statistical_definition": definition, "origin": origin,
                     "projection_vintage": vintage, "calculation": calculation, "evidence": evidence, "status": status})
    add("Ember total generation", 2025, float(b.loc[2025, "total_generation_twh"]), "Ember 'Total generation': national, all producers incl. autoproducers, excl. net imports",
        "Ember yearly electricity data (Phase 1)", "observed", "as published", "ember_yearly_electricity", "observed")
    add("Ember renewables", 2025, float(b.loc[2025, "renewable_generation_twh"]), "Ember renewables: solar, wind, hydro (excl. pumped), bioenergy, other renewables",
        "Ember (Phase 1)", "observed", "as published", "ember_yearly_electricity", "observed")
    for col, lab, d in (("kpx_total_utilities_twh", "KPX total (utilities)", "KPX EPSIS 060101 electric utilities only"),
                        ("kpx_total_incl_nonutility_twh", "KPX total (utilities + non-utility in common use)", "KPX EPSIS 060101 incl. non-utility generators"),
                        ("kpx_strict_renewables_twh", "KPX strict renewables (재생에너지)", "KPX 060102 renewable rows only (excl. fuel cells, IGCC, non-renewable waste)"),
                        ("kpx_new_and_renewable_twh", "KPX 신재생 (new & renewable, Korean definition)", "KPX 060102 신재생 계 incl. new energy (fuel cells, IGCC) and waste")):
        for y in (2023, 2024, 2025):
            add(lab, y, float(kpx.loc[y, col]), d, "KPX EPSIS (Phase 1 archives)", "observed", "as published", "kpx_epsis_0601xx", "observed")
    for r in plan.to_dict("records"):
        add("11th Basic Plan total generation", r["year"], r["total_generation_twh"], "Plan total generation (KPX-utility basis; 2023 plan 588.0 vs KPX utilities 586.9)",
            r["source"], "11th Basic Plan (finalised 2025-02-21)", "as published", r["evidence_id"], "official projection" if r["year"] > 2025 else "plan base-year value")
        if pd.notna(r["renewable_generation_twh"]):
            add("11th Basic Plan renewables (재생e)", r["year"], r["renewable_generation_twh"],
                "Plan column '재생e' = renewable energy; excludes 신e (fuel cells, IGCC) and clean hydrogen/ammonia (verified on plan p.6; 2023 49.4 = KPX strict renewables 49.401)",
                r["source"], "11th Basic Plan", "as published", r["evidence_id"], "official projection" if r["year"] > 2025 else "plan base-year value")
    add("Phase 3A interpolated plan total", 2035, 642.6 + (704.5 - 642.6) * 5 / 8, "Plan basis", "Phase 3A assumption",
        "derived from 11th Basic Plan points", "linear interpolation 2030 (642.6) -> 2038 (704.5)", "M-BP-G2030; M-BP-G2038",
        "SUPERSEDED: the plan's own annual 2035 value (691.5 TWh, KEEI compilation of MOTIE 2025) is now archived; the plan path is not linear")
    add("691.5 TWh (cited)", 2035, 691.5, "Plan total generation, annual 2035 value", "KEEI World Energy Market Insight 26-9 (2026-05-18), table compiled from MOTIE (2025)",
        "11th Basic Plan", "as published (plan annual series)", "P3B-KEEI-G2035", "VERIFIED (secondary compilation of official plan data; consistent with archived plan points 2023/2030/2038)")
    pg = plan.drop_duplicates("year").set_index("year")["total_generation_twh"]
    p2025 = pg.loc[2024] + (pg.loc[2030] - pg.loc[2024]) / 6
    add("Plan total generation 2025 (interpolated)", 2025, float(p2025), "Plan basis", "derived", "11th Basic Plan",
        "linear 2024 (595.6) -> 2030 (642.6)", "P3B-KEEI-G2024; M-BP-G2030", "derived (needed only for the E-plan scaling)")
    add("E-plan scaled denominator", 2035, float(b.loc[2025, "total_generation_twh"] * pg.loc[2035] / p2025),
        "Ember level x plan growth 2025->2035", "researcher scaling", "derived", f"627.835 x 691.5 / {p2025:.2f}", "see above",
        "EXPLICITLY SCALED SCENARIO - not a reconciled statistical series")
    return pd.DataFrame(rows)


def cases(b: pd.DataFrame, kpx: pd.DataFrame, plan: pd.DataFrame, cf_cnt: pd.DataFrame, shares: pd.DataFrame) -> pd.DataFrame:
    """Internally consistent accounting cases: numerator and denominator on the same basis."""
    pg = plan.drop_duplicates("year").set_index("year")
    p2025 = pg.loc[2024, "total_generation_twh"] + (pg.loc[2030, "total_generation_twh"] - pg.loc[2024, "total_generation_twh"]) / 6
    E_R, E_D = float(b.loc[2025, "renewable_generation_twh"]), float(b.loc[2025, "total_generation_twh"])
    K_R, K_D = float(kpx.loc[2025, "kpx_strict_renewables_twh"]), float(kpx.loc[2025, "kpx_total_utilities_twh"])
    K_NR = float(kpx.loc[2025, "kpx_new_and_renewable_twh"])
    gov_R = float(pg.loc[2035, "renewable_generation_twh"])
    rows = [
        dict(case="E-plan", numerator="Ember renewables", denominator="Ember 2025 x 11th Plan growth 2025->2035 (EXPLICITLY SCALED SCENARIO)",
             re_2025=E_R, d_2025=E_D, d_2035=E_D * pg.loc[2035, "total_generation_twh"] / p2025, d_2035_low=np.nan, d_2035_high=np.nan,
             gov_re_2035=np.nan, gov_note="not comparable (Ember vs plan definitions)", approved="approved (scaled scenario)"),
        dict(case="P-plan", numerator="KPX strict renewables (= plan 재생e, verified)", denominator="11th Basic Plan 2035 total (691.5 TWh)",
             re_2025=K_R, d_2025=K_D, d_2035=float(pg.loc[2035, "total_generation_twh"]), d_2035_low=np.nan, d_2035_high=np.nan,
             gov_re_2035=gov_R, gov_note="plan 재생e 2035 = 179.9 TWh (KEEI compilation of MOTIE 2025); definitions compatible",
             approved="approved (official basis)"),
        dict(case="P-plan-interp (superseded)", numerator="KPX strict renewables", denominator="Phase 3A linear interpolation (681.29 TWh)",
             re_2025=K_R, d_2025=K_D, d_2035=642.6 + (704.5 - 642.6) * 5 / 8, d_2035_low=np.nan, d_2035_high=np.nan, gov_re_2035=120.9 + (205.7 - 120.9) * 5 / 8,
             gov_note="interpolated plan 재생e (superseded by published annual values)", approved="not approved (superseded sensitivity)"),
        dict(case="K-NR (Korean 신재생 numerator; sensitivity)", numerator="KPX 신재생 (incl. fuel cells, IGCC, waste)", denominator="11th Basic Plan 2035 total",
             re_2025=K_NR, d_2025=K_D, d_2035=float(pg.loc[2035, "total_generation_twh"]), d_2035_low=np.nan, d_2035_high=np.nan, gov_re_2035=np.nan,
             gov_note="no compatible 2035 projection for 재생+신e (KEEI gives 재생 + clean H2/NH3)", approved="conditional (definition differs from research target)"),
    ]
    for m in ("M2", "M4"):
        d = cf_cnt[(cf_cnt["series"] == "total_generation_twh") & (cf_cnt["model"] == m) & (cf_cnt["year"] == 2035)].iloc[0]
        rows.append(dict(case=f"E-trend-{m}", numerator="Ember renewables", denominator=f"historical-trend counterfactual of Ember total ({d['model_name']})",
                         re_2025=E_R, d_2025=E_D, d_2035=d["point_twh"], d_2035_low=d["pi95_low"], d_2035_high=d["pi95_high"],
                         gov_re_2035=np.nan, gov_note="not comparable", approved="conditional (counterfactual denominator)"))
    out = []
    for r in rows:
        tgt = THETA * r["d_2035"]
        s25 = 100 * r["re_2025"] / r["d_2025"]
        x = {**r, "target_share_pct": 100 * THETA, "re_target_2035_twh": tgt, "share_2025_pct": s25,
             "gap_vs_2025_baseline_twh": tgt - r["re_2025"], "required_avg_annual_increase_twh": (tgt - r["re_2025"]) / YEARS,
             "required_cagr_pct": 100 * ((tgt / r["re_2025"]) ** (1 / YEARS) - 1), "required_share_pp_per_year": (100 * THETA - s25) / YEARS,
             "gap_vs_government_2035_projection_twh": (tgt - r["gov_re_2035"]) if pd.notna(r["gov_re_2035"]) else np.nan,
             "government_projection_share_2035_pct": (100 * r["gov_re_2035"] / r["d_2035"]) if pd.notna(r["gov_re_2035"]) else np.nan}
        if r["case"].startswith("E-"):
            for m in ("M2", "M4"):
                c = cf_cnt[(cf_cnt["series"] == "renewable_generation_twh") & (cf_cnt["model"] == m) & (cf_cnt["year"] == 2035)].iloc[0]
                x[f"historical_trend_re_2035_{m}_twh"] = c["point_twh"]
                x[f"historical_trend_shortfall_{m}_twh"] = tgt - c["point_twh"]
                x[f"historical_trend_shortfall_{m}_pi95"] = f"{tgt - c['pi95_high']:.1f} to {tgt - c['pi95_low']:.1f} (RE interval only; denominator fixed)"
        out.append(x)
    return pd.DataFrame(out)


def acceleration(cs: pd.DataFrame, b: pd.DataFrame, kpx: pd.DataFrame, cfr: pd.DataFrame, bm: pd.DataFrame, plan_caps: dict) -> pd.DataFrame:
    """Illustrative capacity and annual deployment (not optimised).

    2035 RE = other RE held at 2025 level + 8.76 x CF x end-2025 VRE capacity (existing fleet, full year)
              + 8.76 x CF x (9 + 0.5) x annual additions (uniform additions 2026-2035; 2035 additions at a = 0.5).
    """
    cfc = cfr[(cfr["method"] == "cf_average_capacity") & (cfr["window"] == "2018-2025")].set_index("technology")
    ks, kw = float(b.loc[2025, "solar_capacity_gw"]), float(b.loc[2025, "wind_capacity_gw"])
    bmi = bm[bm["window"] == "2018-2025"].set_index("technology")
    inc_s = plan_caps["solar_2036"] - plan_caps["solar_2025"]
    inc_w = plan_caps["wind_2036"] - plan_caps["wind_2025"]
    mixes = {"solar only": 1.0, "wind only": 0.0, "plan-proportional (11th Plan 2025->2036 GW increments)": inc_s / (inc_s + inc_w),
             "historical 2018-2025 additions mix": float(bmi.at["solar", "mean_gw_per_yr"] / (bmi.at["solar", "mean_gw_per_yr"] + bmi.at["wind", "mean_gw_per_yr"]))}
    rows = []
    for c in cs.to_dict("records"):
        if c["case"].startswith("P-plan-interp"):
            continue
        if c["case"].startswith(("P-", "K-")):
            other = c["re_2025"] - float(kpx.loc[2025, "kpx_solar_generation_twh"]) - float(kpx.loc[2025, "kpx_wind_generation_twh"])
            basis_note = "other RE = KPX numerator minus KPX solar and wind 2025; VRE capacity = IRENA (mixed coverage)"
        else:
            other = c["re_2025"] - float(b.loc[2025, "solar_generation_twh"]) - float(b.loc[2025, "wind_generation_twh"])
            basis_note = "other RE = Ember hydro + bioenergy + other 2025"
        for case in ("low", "central", "high"):
            col = {"low": "low_min", "central": "central_median", "high": "high_max"}[case]
            cs_, cw_ = float(cfc.at["solar", col]), float(cfc.at["wind", col])
            existing = HOURS * (cs_ * ks + cw_ * kw)
            residual = c["re_target_2035_twh"] - other - existing
            for mname, f in mixes.items():
                cf_mix = f * cs_ + (1 - f) * cw_
                x = max(residual, 0.0) / (HOURS * 9.5 * cf_mix)
                xs, xw = f * x, (1 - f) * x
                r = {"case": c["case"], "cf_case": case, "cf_solar": cs_, "cf_wind": cw_, "mix": mname, "solar_share_of_new_gw": f,
                     "re_target_2035_twh": c["re_target_2035_twh"], "re_2025_twh": c["re_2025"],
                     "gap_vs_2025_baseline_twh": c["gap_vs_2025_baseline_twh"],
                     "gap_vs_government_projection_twh": c["gap_vs_government_2035_projection_twh"],
                     "other_re_held_twh": other, "existing_vre_2035_output_twh": existing, "new_vre_twh_required": residual,
                     "annual_additions_total_gw": x, "annual_additions_solar_gw": xs, "annual_additions_wind_gw": xw,
                     "cumulative_new_gw_by_2035": 10 * x, "solar_capacity_2035_gw": ks + 10 * xs, "wind_capacity_2035_gw": kw + 10 * xw,
                     "commissioning_convention": "uniform additions 2026-2035; 2035 additions at availability 0.5 (9.5 effective years)",
                     "existing_capacity_credit": "end-2025 IRENA solar and wind capacity at full-year CF (replaces 2025 observed VRE output)",
                     "basis_note": basis_note, "omitted_factors": OMITTED}
                for t, xv in (("solar", xs), ("wind", xw)):
                    for k, lab in (("median_gw_per_yr", "median"), ("max_sustained_3yr_gw_per_yr", "max3yr"),
                                   ("max_sustained_5yr_gw_per_yr", "max5yr"), ("peak_gw_per_yr", "peak")):
                        bv = float(bmi.at[t, k])
                        r[f"{t}_ratio_vs_{lab}_2018_2025"] = xv / bv if bv > 0 else np.nan
                rows.append(r)
    return pd.DataFrame(rows)
