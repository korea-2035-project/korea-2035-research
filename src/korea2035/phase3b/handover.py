"""B7: documented empirical inputs for Phase 3C (with source quality and suitability flags)."""
from __future__ import annotations

import numpy as np
import pandas as pd

COLS = ["group", "parameter", "unit", "value", "low", "high", "source_file", "source_publisher", "period", "derivation", "limitations",
        "input_type", "source_quality", "suitability", "phase3a_method_id", "phase3a_approved"]


def build(b, kpx, cfr, bm, cs, cf, plan) -> pd.DataFrame:
    rows = []

    def add(group, p, unit, v, lo, hi, f, pub, per, der, lim, it, sq, suit, mid, appr):
        rows.append(dict(zip(COLS, [group, p, unit, v, lo, hi, f, pub, per, der, lim, it, sq, suit, mid, appr])))
    K = "data/processed/korea_historical_baseline_2000_2025.csv"
    for t, col in (("solar", "solar_capacity_gw"), ("onshore_wind", "onshore_wind_capacity_gw"), ("offshore_wind", "offshore_wind_capacity_gw")):
        lim = {"solar": "IRENA 30.35 GW vs KEA statistics (2024 gap 5.3 GW, INV-SOLAR-KEA-IRENA-2024) - statistical boundary unresolved",
               "onshore_wind": "IRENA vs KPX small differences", "offshore_wind": "IRENA 0.246 GW vs named operational 0.292 GW (INV-OFFSHORE-2025, incl. Nakwol 5.7 MW)"}[t]
        add("verified_historical_capacity", f"{t}_capacity_end_2025", "GW", float(b.loc[2025, col]), np.nan, np.nan, K, "IRENA (IRENASTAT 2026 H1)",
            "end-2025", "as published", lim, "observed", "official", "approved" if t != "offshore_wind" else "conditional", "OP-core K0", "yes")
    for t, col in (("hydro", "hydro_generation_twh"), ("bioenergy", "bioenergy_generation_twh"), ("other_renewables", "other_renewables_generation_twh")):
        x = b.loc[2018:2025, col]
        add("verified_historical_generation", f"{t}_generation", "TWh/yr", float(b.loc[2025, col]), float(x.min()), float(x.max()), K, "Ember",
            "2025 (range 2018-2025)", "observed level; range = 2018-2025 min/max",
            "bioenergy: Ember 33-54% above KPX (open issue)" if t == "bioenergy" else "weather-driven (hydro)" if t == "hydro" else "residual of Ember aggregate",
            "observed", "official" if t != "other_renewables" else "derived", "approved" if t != "bioenergy" else "conditional", "EC-1", "yes")
    add("conditional_future_projects", "named_pipeline_by_evidence_basis", "MW by year", np.nan, np.nan, np.nan,
        "data/processed/phase2/2026-11-2b/annual_additions_2026_2035.csv; results/phase2/2026-11-2b/phase2b/scenario_evidence_breakdown.csv",
        "Phase 2B (curated project evidence)", "2026-2035", "Phase 2B conditional commissioning rules by evidence basis",
        "conditional allocations, not guaranteed commissioning; tracker/press/award-only MW only as labelled sensitivity bounds; discontinued projects excluded",
        "researcher_scenario", "tracker/press/official mix", "conditional", "OP-C", "conditional")
    for t in ("solar", "wind"):
        r = cfr[(cfr["technology"] == t) & (cfr["method"] == "cf_average_capacity") & (cfr["window"] == "2018-2025")].iloc[0]
        lim = ("2025 solar CF depressed by the open Ember 2025 solar-generation anomaly: low end 0.152 is that single flagged year; "
               "excluding 2025 the range is 0.170-0.183" if t == "solar" else
               "national wind incl. offshore (not an offshore estimate); declining 2012-2025")
        add("technology_performance", f"{t}_effective_cf", "fraction", r["central_median"], r["low_min"], r["high_max"],
            "results/phase3b/capacity_factor_analysis.csv", "derived (Ember / IRENA)", "2018-2025",
            "G / (8.76 x mean of start- and end-of-year capacity); already net of curtailment",
            lim + "; Ember vs IRENA scope mismatch; do NOT apply curtailment again", "derived", "derived",
            "conditional" if t == "solar" else "approved", "EC-1", "yes")
    add("technology_performance", "offshore_wind_cf", "fraction", np.nan, np.nan, np.nan, "", "", "", "none",
        "no Korean offshore generation series; must be externally sourced and labelled", "external_assumption", "external",
        "not_approved (missing - external source required)", "EC-1", "no")
    add("technology_performance", "commissioning_availability_factor", "fraction", 0.5, 0.0, 1.0, "", "researcher convention", "",
        "mid-year commissioning convention", "convention, not estimated", "researcher_scenario", "assumed", "approved (as convention)", "OP-core", "yes")
    bi = bm[bm["window"] == "2018-2025"].set_index("technology")
    for t in ("solar", "wind", "onshore_wind"):
        add("deployment_benchmarks", f"{t}_annual_additions_benchmarks", "GW/yr", float(bi.at[t, "median_gw_per_yr"]),
            float(bi.at[t, "max_sustained_5yr_gw_per_yr"]), float(bi.at[t, "peak_gw_per_yr"]), "results/phase3b/historical_deployment_benchmarks.csv",
            "IRENA (derived)", "2018-2025", "value=median, low=max 5-yr sustained, high=peak", "scenario envelopes, NOT physical limits",
            "derived", "derived", "approved (as Model B scenario envelopes)", "OP-B", "yes")
    add("deployment_benchmarks", "offshore_wind_annual_additions", "GW/yr", float(bi.at["offshore_wind", "median_gw_per_yr"]), np.nan,
        float(bi.at["offshore_wind", "peak_gw_per_yr"]), "results/phase3b/historical_deployment_benchmarks.csv", "IRENA", "2018-2025",
        "descriptive", "project-lumped; not a statistical rate", "derived", "derived", "not_approved (use Phase 2B pipeline)", "TS-8", "no")
    for c in cs.to_dict("records"):
        suit = {"P-plan": "approved", "E-plan": "approved (explicitly scaled scenario)",
                "P-plan-interp (superseded)": "not_approved (superseded)"}.get(c["case"], "conditional")
        sq = "official" if c["case"] == "P-plan" else "derived"
        add("demand_target", f"denominator_2035_{c['case']}", "TWh", c["d_2035"], c["d_2035_low"], c["d_2035_high"],
            "results/phase3b/denominator_definition_reconciliation.csv", "11th Basic Plan (MOTIE 2025) / KEEI / Ember / KPX", "2035",
            c["denominator"], f"numerator must be {c['numerator']}", "government_projection" if c["case"].startswith("P") else "derived",
            sq, suit, "OP-core D_2035", "yes" if suit.startswith("approved") else "conditional")
        add("demand_target", f"re_2025_{c['case']}", "TWh", c["re_2025"], np.nan, np.nan, "results/phase3b/required_acceleration_analysis.csv",
            "Ember / KPX", "2025", c["numerator"], "", "observed", "official", suit, "OP-core", "yes" if suit.startswith("approved") else "conditional")
    add("demand_target", "government_re_projection_2035", "TWh", 179.9, np.nan, np.nan, "data/phase3b/evidence/evidence_phase3b.csv",
        "KEEI (compiled from MOTIE 2025)", "2035", "plan 재생e", "compatible only with P-plan (KPX strict renewables)", "government_projection",
        "official", "approved (P-plan only)", "OP-core", "yes")
    for m in ("M2", "M4"):
        for s in ("renewable_generation_twh", "total_generation_twh"):
            r = cf[(cf["series"] == s) & (cf["model"] == m) & (cf["year"] == 2035)].iloc[0]
            add("historical_counterfactual", f"{s}_2035_{m}", "TWh", r["point_twh"], r["pi95_low"], r["pi95_high"],
                "results/phase3b/historical_2035_counterfactuals.csv", "derived (Ember)", "2000-2025 fit",
                r["model_name"], "historical-trend counterfactual; 10-yr horizon unvalidated (backtests h<=5)", "derived", "derived",
                "conditional (benchmark/sensitivity, not a forecast)", "TS-3" if m == "M2" else "TS-4", "conditional")
    for p, why, mid in (
            ("offshore_wind_statistical_forecast", "14 project-lumped observations; Phase 3A rejected", "TS-8"),
            ("capacity_to_generation_regression_coefficients", "no information beyond CF identity; spurious-regression risk", "EC-2"),
            ("distributed_lag_coefficients", "mechanical; not identified", "EC-4"),
            ("logistic_ceiling_without_external_bound", "extrapolated saturation level", "TS-6"),
            ("full_sample_linear_trend", "DW 0.09; regime breaks", "TS-2"),
            ("probabilistic_commissioning_rates", "no reference class", "UN-4"),
            ("phase3a_interpolated_denominator_681.29", "superseded by published plan annual value 691.5 TWh", "-")):
        add("rejected", p, "", np.nan, np.nan, np.nan, "", "", "", "", why, "", "", "not_approved", mid, "no")
    return pd.DataFrame(rows, columns=COLS)
