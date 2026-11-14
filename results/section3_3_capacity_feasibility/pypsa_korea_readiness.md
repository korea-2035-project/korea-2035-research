# PyPSA-Korea readiness (assessment only; nothing implemented or run)

## 1. Outputs from the annual LP usable as PyPSA inputs

| Output | File | Use in PyPSA |
|---|---|---|
| 2035 installed capacity by technology and scenario | `scenario_comparison.csv` (`*_stock_2035_gw`) | Fixed `p_nom` (or `p_nom_min`) for solar, onwind and offwind carriers in a 2035 snapshot year |
| Annual commissioning 2026–35 by technology | `annual_capacity_additions.csv` | Brownfield or myopic pathway inputs; build years |
| Named project list with MW, COD window, evidence class | `results/phase3_integrated_assessment/project_delivery_constraints.csv` | Site-specific offshore allocation (projects carry names but **no coordinates or bus**) |
| Threshold capacities (target-meeting) | `threshold_capacity_additions.csv` | Stress test: can the 30% mix be integrated hourly? |
| 2035 demand cases | `model_parameter_register.csv` (591–718 TWh) | Annual load to scale hourly profiles |

**Recommended scenarios to pass on:** B-e1, C-C1 hist, B-e4 and C-C4 plan (the main four), plus a threshold case.
Use the min-GW schedules. They are identical to min-CAPEX in these scenarios. Record that the project choice and
the timing within windows are not unique.

## 2. Compatibility of the existing PyPSA-KR model

Inspected read-only:
- PyPSA-KR `5c20b27`: config `configs/config.default.yaml` and directory listing;
- pypsa-earth `v0.3.0`.

| Area | PyPSA-KR as found | Needed for the 2035 scenarios | Change class |
|---|---|---|---|
| Workflow | Scripts and configs only. **No Snakefile**; relies on the pypsa-earth v0.3.0 workflow | Run inside pypsa-earth v0.3.0 with the PyPSA-KR scripts and configs overlaid | Substantial setup |
| Software | `pypsa`, `atlite`, `snakemake`, `powerplantmatching` and `highspy` are **not installed** in `korea2035`; no PyPSA conda environment exists. pypsa-earth pins `pypsa>=0.24,<0.25`, `snakemake-minimal<8` | A dedicated environment from `pypsa-earth-v0.3.0/envs/environment.yaml` (do not modify the repositories), plus a solver (HiGHS/Gurobi) | Moderate (installation) |
| Baseline year | Snapshots 2018-01-01 to 2018-12-31; weather year 2018; `estimate_renewable_capacities` uses IRENA 2020 stats (`p_nom_min: 1.8`) | 2035 capacities from this LP replace the IRENA-2020-scaled minimums; the weather year can stay 2018 (stated as an assumption) | Configuration + custom input |
| Weather / renewable profiles | `data/renewable_profiles/` holds only `profile_csp.nc`; cutout `korea-2018-era5` is **not present** (`build_cutout: false`) | Build the ERA5 2018 cutout (Copernicus CDS key) or obtain a bundle; solar, onwind and offwind profiles | Substantial data |
| Network | Base network CSVs (649 buses), OSM clean data, bus-region shapes for several cluster sizes; default 26 clusters; `ll: copt` | No 2035 transmission plan is included. The grid expansion in the 11th Basic Plan / KEPCO plans would need to be added | Substantial (data not in this project) |
| Demand | `load_options`: SSP2-2.6, prediction year 2036, `scale: 1.7`, on GEGIS-type synthetic profiles | Rescale to 691.5 TWh (official 2035) and the alternative cases; check the KPX hourly shape | Configuration (scale) + validation |
| Generation fleet | `powerplantmatching` (`DateOut >= 2023` filter), `custom_powerplants: false`; conventional carriers nuclear, CCGT, coal, biomass | A 2035 conventional fleet (nuclear additions, coal phase-down, LNG, clean H₂/NH₃ co-firing) per the 11th Basic Plan: **not in this project's data** | Substantial |
| Renewable siting | Capacities are distributed by land eligibility and potentials | Named offshore projects need coordinates; the LP gives national totals only | Substantial (new spatial data) |
| Costs | `costs: year: 2030` (DEA-based `costs (data).csv`, 194 rows, all 2030) | 2035 Korean costs and WACC; consistency with the IRENA CAPEX used here | Moderate |
| Policy | `co2limit: 1.499e8` (2030 NDC), `Co2L-CCL-1H` | 2035 NDC (53–61% below 2018) and 30% RE constraint | Configuration |
| Hydro, bioenergy, marine | Hydro via runoff (2013 statistics); biomass as conventional | Must equal the KPX-basis 15.75 TWh held in the LP, for accounting consistency | Validation |

**Conclusion.** The existing PyPSA-KR model **cannot run the proposed 2035 scenarios without substantial changes**
to its baseline year, demand scaling, generation fleet, network, renewable profiles and environment. The LP outputs
are ready as national capacity inputs, but spatial allocation, hourly profiles, a 2035 conventional fleet and a
transmission plan are missing.

## 3. Outstanding requirements before a reproducible PyPSA-Korea run

1. **Environment.** A separate conda environment pinned to pypsa-earth v0.3.0, plus a solver. Neither PyPSA
   repository is modified.
2. **Data.**
   - ERA5 2018 cutout;
   - pypsa-earth data bundle;
   - 2035 conventional fleet;
   - 2035 transmission projects;
   - offshore project coordinates;
   - Korean costs and WACC.
3. **Assumptions to fix and document:**
   - weather year;
   - demand profile shape and scale;
   - capacity treatment (fixed `p_nom` vs `p_nom_min`);
   - curtailment accounting;
   - definition alignment (KPX strict renewables vs PyPSA carriers; exclude fuel cells and H₂).
4. **Validation.**
   - Reproduce 2025 KPX generation by carrier before running 2035.
   - Check that annual RE in PyPSA matches the LP's 2035 energy before interpreting hourly results.
