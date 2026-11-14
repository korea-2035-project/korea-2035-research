# Baseline reproduction: static reproducibility assessment (NOT a reproduction)

## Status: the baseline was NOT run and NOT validated
This is a **static reproducibility assessment**.
- **Nothing was run.** No PyPSA environment was installed, no data bundle or weather data was downloaded, and no
  workflow rule was executed.
- **Why.** The user decided at the start of Stage One: *audit and dry-run only* (no large installs or downloads),
  and *no Copernicus CDS API key available*.
- **Consequence.** No solver status, demand or generation totals, capacities, curtailment, flows, storage operation
  or unserved demand exist for the PyPSA-Korea baseline. **No such numbers are reported here or anywhere in Stage
  One.**

## 1. The baseline as configured in the repository
| Item | Value (repository) | Evidence |
|---|---|---|
| Baseline year | 2018 (snapshots and weather year) | `config_extract.csv` |
| Demand | GEGIS SSP2-2.6, prediction year **2036**, weather year 2018, scaled ×1.7 | `load_options` |
| Network | OSM-derived base network: 648 buses, 803 lines (154 kV: 610 lines, about 9,556 km route; 345 kV: 175, about 5,274 km; 765 kV: 10, about 685 km), 139 transformers, 4 HVDC converters; simplified to 371 buses; clustered busmaps for 20–371 (none for the configured 26) | `network_summary.csv` |
| Weather / renewables | ERA5 cutout `korea-2018-era5` (absent); only a CSP profile file is committed | data inventory |
| Conventional fleet | powerplantmatching + OSM (`custom_powerplants: false`); the committed OSM layer has nuclear 12.6, coal 28.1, gas 12.4, oil 2.6, wind 0.44 GW and no solar | `network_summary.csv` |
| Storage | battery extendable (6 h); pumped storage from powerplantmatching | config |
| Costs | DEA-based technology data, year 2030 (`data/costs (data).csv`) | config |
| Transmission | `ll: copt` (cost-optimal expansion), `s_max_pu` 0.7 | config |
| Solver | Gurobi | config |
| Benchmarks | **None in the repository.** The IAMC 2024 poster shows maps of a 2020 system and an optimised 2036 system (256 buses, 2-hourly), with no numbers | `Publications/` |

**The repository is not the published configuration.**
- The published paper (Kwak et al., 2025, *Energy Reports*, doi:10.1016/j.egyr.2025.05.018) reports, according to
  its indexed abstract, validation against **2023** data and a **2036** scenario.
- The repository has no 2023 configuration or inputs, and its `clusters: [26]` matches neither the committed
  busmaps nor the poster's 256-bus system (`repository_audit.md` §5).
- The paper's full text returned HTTP 403 and was not retrieved by any other means.

## 2. Blockers, classified by the stage they block
Full list with evidence: `baseline_blockers.csv`.

| Stage blocked | Blockers |
|---|---|
| **(a) Environment setup** | B1 the Python stack is not installed (`pypsa` 0.24, `atlite`, `snakemake<8`, `powerplantmatching`, `earth-osm`, …); B2 Gurobi licence (no open solver configured); B3 disk (about 13 GB free) |
| **(b) Workflow execution** | B4 no Snakefile or environment in PyPSA-KR (overlay onto pypsa-earth v0.3.0 required; undocumented); B5 no weather cutout (ERA5 2018 needs a CDS key; the bundled Asia cutout is 2013); B6 the demand file `ssp2-2.6/2036/era5_2018` is absent from every bundle; B7 `agg_p_nom_minmax.csv` is missing (needed for `CCL`); B8 land-eligibility data are absent; B9 the configured 26-cluster set-up is not committed (regenerable) |
| **(c) Scientific validation** | B10 no accessible numeric benchmark; B11 the configured year (2018) differs from the published validation year (2023) and from the current system (2025); B12 the OSM generator layer is incomplete against KPX 2025 |

**Even if (a) and (b) were resolved,** an exact reproduction of the published baseline would remain impossible
without the authors' configuration and inputs: blockers B6, B9 and B11. The most that could be achieved is a
**re-implementation** on a documented validation year, judged against KPX statistics.

## 3. Environment dry run

### Dry-run result (recorded 2026-11-14)
- **Command:** `conda env create --dry-run -n pypsa-earth-dryrun -f <temporary copy of envs/environment.yaml> --json`.
- **Conda:** 25.7.0 with the libmamba solver, on Intel macOS 12.5 (x86_64).
- **Outcome: did not resolve.**
  - It ran from about 15:50 to 16:25, roughly **35 minutes**, without producing a solution or an error message.
  - It was **stopped by the auditor** (SIGTERM, exit 144) under a pre-set 20-minute cap that had already been
    exceeded.
  - The JSON output is empty, so no package versions could be recorded (`dependency_inventory.csv`,
    `dryrun_resolved_version` is blank).
- **Interpretation.** The unpinned v0.3.0 environment (open `python>=3.8` alongside `xarray>=2023.11,<2023.12`,
  `matplotlib<=3.5.2`, `pypsa<0.25`, `snakemake-minimal<8` and the `gurobi` channel) did not resolve in reasonable
  time on this platform. This is **evidence of installation risk (blocker B1); it does not prove the environment
  cannot be installed.** pypsa-earth also ships `envs/environment.fixed.yaml` (fully pinned), which Stage Two should
  try first, preferably in a Linux container.
- **Side effect.**
  - Nothing was installed and no environment was created.
  - Conda's package-index cache (`/opt/miniconda3/pkgs/cache`) now holds about **1.0 GB** of downloaded channel
    indexes. Free disk fell from about 13 GB to about 12 GB.
  - The cache is outside both PyPSA repositories and the research environment. It can be cleared with
    `conda clean --index-cache` if the user wishes. It was **not** deleted.
