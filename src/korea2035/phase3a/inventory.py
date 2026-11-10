"""Phase 3A data inventory: one row per dataset x variable. Counts, years and missing values are computed
from the files; definitions, validation status and inconsistencies are curated text."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

SNAP = "2026-11-2b"
P2 = f"data/processed/phase2/{SNAP}"
R2 = f"results/phase2/{SNAP}"
COLS = ["dataset", "file", "variable", "series_filter", "unit", "source_id", "publisher", "frequency", "first_year", "last_year",
        "n_obs", "n_missing", "statistical_definition", "validation_status", "known_inconsistencies", "derived_from",
        "independence", "input_type", "phase3_use"]

EMBER = ("ember_yearly_electricity", "Ember")
IRENA = ("irena_irenastat_capacity", "IRENA")


def _years(df: pd.DataFrame, ycol: str = "year") -> tuple:
    y = pd.to_numeric(df[ycol], errors="coerce").dropna() if ycol in df else pd.Series(dtype=float)
    return (int(y.min()), int(y.max())) if len(y) else (np.nan, np.nan)


def _row(root: Path, dataset, file, variable, unit, src, freq, definition, validation, incons, derived, indep, itype, use,
         filt=None, value=None, ycol="year"):
    p = root / file
    out = dict(dataset=dataset, file=file, variable=variable, series_filter=filt or "", unit=unit, source_id=src[0], publisher=src[1],
               frequency=freq, statistical_definition=definition, validation_status=validation, known_inconsistencies=incons,
               derived_from=derived, independence=indep, input_type=itype, phase3_use=use)
    if p.exists() and p.suffix == ".csv":
        df = pd.read_csv(p, low_memory=False)
        if filt:
            for cond in filt.split("&"):
                col, val = cond.split("==")
                df = df[df[col.strip()].astype(str) == val.strip()]
        v = value or variable
        out["first_year"], out["last_year"] = _years(df, ycol)
        out["n_obs"] = int(len(df))
        out["n_missing"] = int(df[v].isna().sum()) if v in df else np.nan
    elif p.exists():
        out.update(first_year=np.nan, last_year=np.nan, n_obs=np.nan, n_missing=np.nan)
    else:
        out.update(first_year=np.nan, last_year=np.nan, n_obs=0, n_missing=np.nan,
                   validation_status=(validation + "; FILE NOT PRESENT").strip("; "))
    return out


def build(root: Path, pypsa_kr: Path | None = None) -> pd.DataFrame:
    G = "data/processed/korea_generation_2000_2025.csv"
    K = "data/processed/korea_capacity_2000_2025.csv"
    B = "data/processed/korea_historical_baseline_2000_2025.csv"
    CF = "results/tables/capacity_factors.csv"
    rows = []
    gen_def = "Ember yearly electricity generation (TWh), national total incl. autoproducers as published by Ember; calendar year"
    val1 = "Phase 1 validated (READY WITH OPEN DISCREPANCIES); IRENA hierarchy and generation totals checks pass"
    for src_name, label, incons in (
            ("aggregate:total_generation", "total generation", "KPX EPSIS totals differ (see generation_totals_audit.csv); denominator choice matters"),
            ("aggregate:renewables", "renewable generation (Ember definition)", "Ember 'renewables' excludes fuel cells, IGCC and non-renewable waste that Korean 신재생 statistics include"),
            ("solar", "solar generation", "Ember vs KPX scope (self-consumption); IRENA-KEA solar capacity gap 5.3 GW in 2024 (INV-SOLAR-KEA-IRENA-2024)"),
            ("wind_unspecified", "wind generation (onshore+offshore not split)", "no onshore/offshore split; offshore CF cannot be observed"),
            ("hydro", "hydro generation (excl. pumped storage)", "pumped storage excluded; weather driven"),
            ("bioenergy", "bioenergy generation", "Ember about 2x KPX bioenergy (co-firing / waste / by-product gas treatment) - cross_source_discrepancies.csv"),
            ("coal", "coal generation", ""), ("gas", "gas generation", ""), ("nuclear", "nuclear generation", ""),
            ("non_generation:demand", "electricity demand", "equals total generation in every year (net imports = 0); NOT an independent series")):
        rows.append(_row(root, "Phase 1 generation (long)", G, "generation_twh", "TWh", EMBER, "annual", f"{gen_def}; series: {label}", val1,
                         incons, "", "derived identity" if src_name.startswith("non_generation") else "independent observation",
                         "observed", "historical generation; target denominator; time-series diagnostics",
                         filt=f"electricity_source=={src_name}"))
    cap_def = "IRENA end-of-year installed electrical capacity (MW, on-grid + off-grid), IRENASTAT 2026 H1 extract"
    for tech, incons in (("solar", "IRENA vs KEA (2024: 26.7 vs 32.0 GW); KPX utility-only lower"),
                         ("onshore_wind", "IRENA vs KPX small differences"),
                         ("offshore_wind", "starts 2012; IRENA 246 MW 2025 vs named operational 291.8 MW (INV-OFFSHORE-2025)"),
                         ("hydro", "includes / excludes pumped storage per IRENA product"),
                         ("bioenergy", "sub-products (solid, waste, biogas)"), ("other_renewables", "starts 2010")):
        rows.append(_row(root, "Phase 1 capacity (long)", K, "installed_capacity_mw", "MW", IRENA, "annual (end of year)",
                         f"{cap_def}; technology {tech}", val1, incons, "", "independent observation", "observed",
                         "2025 base; capacity accounting; deployment-rate diagnostics", filt=f"technology=={tech}&record_type==component"))
        rows.append(_row(root, "Phase 1 capacity (long)", K, "annual_net_additions_mw", "MW/yr", IRENA, "annual",
                         f"first difference of end-of-year capacity ({tech}); net of retirements", val1, incons,
                         "installed_capacity_mw (t) - (t-1)", "derived (difference)", "observed",
                         "Model B deployment-envelope scenarios", filt=f"technology=={tech}&record_type==component"))
    for v, u, d, der, ind in (
            ("renewable_share_pct", "%", "Ember renewables / Ember total generation", "renewable_generation_twh, total_generation_twh", "derived (ratio)"),
            ("total_renewable_capacity_gw", "GW", "IRENA renewable capacity", "", "independent observation"),
            ("solar_net_additions_gw", "GW/yr", "difference of IRENA solar capacity", "solar_capacity_gw", "derived (difference)"),
            ("wind_net_additions_gw", "GW/yr", "difference of IRENA wind capacity", "wind_capacity_gw", "derived (difference)")):
        rows.append(_row(root, "Phase 1 baseline (wide)", B, v, u, ("phase1_baseline", "Ember + IRENA"), "annual", d, val1,
                         "mixes Ember generation and IRENA capacity scopes", der, ind, "observed",
                         "headline 2000-2025 history; trend diagnostics"))
    for tech in ("solar", "wind"):
        rows.append(_row(root, "Phase 1 capacity factors", CF, "cf_avg_capacity", "fraction", ("phase1_cf", "derived (Ember / IRENA)"), "annual",
                         "Ember generation / (8,760 h x mean of start- and end-of-year IRENA capacity); indicative",
                         "computed in Phase 1; flagged indicative", "scope mismatch (Ember all producers vs IRENA capacity); already net of curtailment",
                         "generation_twh / installed_capacity", "derived (ratio) - not independent of generation or capacity",
                         "empirically_estimated", "CF ranges for generation accounting (2018-2025)", filt=f"technology=={tech}"))
    for f, v, d in (("data/processed/cross_source_discrepancies.csv", "percentage_difference", "Ember/IRENA vs KPX by year, metric and technology"),
                    ("results/tables/capacity_reconciliation.csv", "ember_minus_irena_gw", "capacity reconciliation IRENA/Ember/KPX"),
                    ("results/tables/generation_totals_audit.csv", None, "total generation audit"),
                    ("results/tables/trend_regression.csv", "slope_pp_per_year", "Phase 1 descriptive trend fits (DW 0.09 long-term)")):
        r = _row(root, "Phase 1 validation tables", f, v or "", "various", ("phase1", "derived"), "annual", d, "Phase 1 output",
                 "documents discrepancies; not inputs", "Phase 1 sources", "derived", "observed",
                 "statistical-definition uncertainty; method diagnostics", value=v)
        rows.append(r)
    # ---- Phase 2B
    p2 = [
        (f"{P2}/projects.csv", "confirmed_mw", "MW", "project register (386 records; buckets confirmed/potential/excluded/unallocated)",
         "Phase 2B checks 26 pass / 0 fail; register reconciles 51/51", "88.7% of pipeline MW tracker-only; identity groups unresolved",
         "GEM + GENCO + curated evidence", "observation (per project)", "observed", "capacity layers; pipeline constraints (Model C)", None, "project_key"),
        (f"{P2}/scenario_project_assignments.csv", "commissioning_year", "year", "conditional scenario COD by basis x scenario",
         "Phase 2B", "lead-time assumptions for most MW", "projects, milestones, config lead times", "derived (rules + assumptions)",
         "researcher_scenario", "Model C pipeline bounds (by evidence basis)", None, "commissioning_year"),
        (f"{P2}/annual_additions_2026_2035.csv", "named_project_additions_mw", "MW/yr", "named additions by basis x scenario x year",
         "Phase 2B", "small-scale solar = rate assumption", "scenario assignments", "derived", "researcher_scenario",
         "Model C; comparison with Model B envelopes", None, "year"),
        (f"{P2}/phase3_inputs/generation_inputs/capacity_trajectories.csv", "cumulative_mw", "MW", "cumulative capacity paths from IRENA 2025 base",
         "Phase 2B", "base = IRENA 2025 (offshore 246 MW) while named operational = 291.8 MW", "IRENA 2025 + annual additions",
         "derived", "researcher_scenario", "Model C capacity layers", None, "year"),
        (f"{P2}/phase3_inputs/generation_inputs/cf_assumptions.csv", "central", "fraction", "CF low/central/high = 2018-2025 min/median/max",
         "Phase 2B", "indicative; wind not split on/offshore", "Phase 1 capacity factors", "derived", "empirically_estimated",
         "generation accounting; uncertainty ranges", None, None),
        (f"{P2}/phase3_inputs/generation_inputs/curtailment_assumptions.csv", "observed_2025_pct", "%", "national average curtailment 2025 (MCEE)",
         "single observation", "no time series; regional (Jeju, Honam) much higher not captured; high case not evidenced", "MCEE release",
         "independent observation (n=1)", "observed", "incremental curtailment sensitivity only", None, None),
        (f"{P2}/phase3_inputs/generation_inputs/demand_scenarios.csv", "value", "TWh", "11th Basic Plan total generation 2023/2030/2038; 2035 interpolated",
         "official plan figures verified from plan document", "plan totals vs Ember totals differ in scope; 2035 point is interpolation (assumption)",
         "11th Basic Plan", "government projection", "government_projection", "target denominator (2035) scenarios", None, "year"),
        (f"{P2}/phase3_inputs/capacity_layers.csv", "value", "MW", "verified operational / conditional layers by basis", "Phase 2B",
         "offshore IRENA vs named; solar named vs KEA", "projects, IRENA", "derived", "observed", "layer separation in all models", None, "year"),
        (f"{P2}/phase3_inputs/uncertainty_register.csv", "central", "various", "parameter ranges with evidence-vs-assumption labels", "Phase 2B",
         "", "multiple", "derived", "empirically_estimated", "uncertainty design", None, None),
        (f"{P2}/project_costs.csv", "amount", "KRW", "project cost / financing statements (8 rows)", "quote-verified",
         "nominal, mixed scopes (budget, investment, financing); 3 projects only", "curated evidence", "observation", "observed",
         "insufficient for cost curves (Model D)", None, None),
        (f"{P2}/auction_prices.csv", "price", "KRW/MWh", "awarded auction prices", "empty", "not published", "", "n/a", "observed",
         "none - absent", None, None),
        (f"{P2}/solar_small_scale_cohorts.csv", "mw", "MW", "solar segments: named, residual, KEA business/self-use", "Phase 2B",
         "KEA boundary unverified; IRENA-KEA gap", "IRENA, KEA, projects", "derived", "observed", "solar base decomposition (sensitivity)", None, "year"),
        (f"{P2}/reconcile_2025.csv", "unexplained_gap_mw", "MW", "IRENA 2025 vs named operational by technology", "Phase 2B",
         "offshore 45.8 MW, solar 5.3 GW (2024) unresolved", "IRENA, projects", "derived", "observed", "statistical-definition uncertainty", None, None),
        (f"{R2}/phase2b/scenario_evidence_breakdown.csv", "total_named_additions_2026_2035_mw", "MW", "scenario MW by project/delivery/COD evidence class",
         "Phase 2B checks", "", "scenario assignments + classification", "derived", "researcher_scenario",
         "Model C evidence tiers; uncertainty switching", None, None),
    ]
    for f, v, u, d, val, inc, der, ind, it, use, filt, yc in p2:
        rows.append(_row(root, "Phase 2B (snapshot 2026-11-2b)", f, v, u, ("phase2b", "curated / derived"), "annual or point", d, val, inc, der,
                         ind, it, use, filt=filt, ycol=yc or "year"))
    # ---- PyPSA-KR (read-only external repository)
    if pypsa_kr is not None:
        for rel, d in (("data/base_network/all_buses_build_network.csv", "network buses (PyPSA-KR base network)"),
                       ("data/base_network/all_lines_build_network.csv", "transmission lines (capacities as modelled by PyPSA-KR)"),
                       ("data/costs (data).csv", "technology cost assumptions (DEA/IEA, 2030 reference)"),
                       ("data/renewable_profiles/profile_csp.nc", "renewable profile (CSP only present; solar/wind profiles absent)")):
            p = pypsa_kr / rel
            n = (sum(1 for _ in open(p, encoding="utf-8", errors="ignore")) - 1) if p.exists() and p.suffix == ".csv" else np.nan
            rows.append(dict(dataset="PyPSA-KR (read-only, commit 5c20b27)", file=f"<PyPSA-KR>/{rel}", variable="(table)", series_filter="",
                             unit="various", source_id="pypsa_kr", publisher="RogerKwak/PyPSA-KR (MIT)", frequency="static / hourly (profiles)",
                             first_year=np.nan, last_year=np.nan, n_obs=n, n_missing=np.nan, statistical_definition=d,
                             validation_status="not validated in this project" + ("" if p.exists() else "; FILE NOT PRESENT"),
                             known_inconsistencies="external model assumptions; vintage and Korean calibration unverified",
                             derived_from="PyPSA-Earth workflow", independence="external", input_type="external_assumption",
                             phase3_use="Model D (deferred): costs, network, profiles"))
    # ---- required but absent
    for v, use, need in (
            ("hourly/monthly generation by technology", "Model D hourly balance; seasonal CF", "KPX EPSIS hourly data or ENTSO-like export"),
            ("hourly load", "Model D", "KPX hourly demand"),
            ("hourly solar/wind capacity-factor profiles", "Model D; curtailment", "PyPSA-KR/ERA5 cutouts (not built) or Renewables.ninja"),
            ("transmission/interconnection capacities (validated)", "Model D grid constraint", "KEPCO long-term transmission plan; PyPSA-KR network validation"),
            ("regional curtailment time series", "incremental curtailment ranges", "KPX/MCEE curtailment by region and year"),
            ("technology cost time series (capex, O&M, LCOE) for Korea", "Model D cost objective", "KEA/KPX cost studies, auction prices, DEA/IEA with Korean calibration"),
            ("financing terms (WACC, debt share)", "Model D annualisation", "developer/DART disclosures, literature"),
            ("demand drivers (GDP, prices, electrification)", "econometric demand model", "BOK, KESIS"),
            ("onshore/offshore wind generation split", "offshore CF", "KPX by-plant data"),
            ("weather indices (irradiance, wind speed)", "CF regression controls", "KMA / ERA5"),
            ("technical potential by technology (Korea)", "Model A physical bounds", "KIER renewable potential atlas / published potential studies"),
            ("KEA 2024 Table 2 and KEA 2025 statistics", "solar statistical boundary", "manual download (Table 2); publication Dec 2026")):
        rows.append(dict(dataset="REQUIRED BUT ABSENT", file="", variable=v, series_filter="", unit="", source_id="", publisher="",
                         frequency="", first_year=np.nan, last_year=np.nan, n_obs=0, n_missing=np.nan, statistical_definition="",
                         validation_status="absent", known_inconsistencies="", derived_from="", independence="",
                         input_type="", phase3_use=f"{use}; obtain from: {need}"))
    return pd.DataFrame(rows, columns=COLS)
