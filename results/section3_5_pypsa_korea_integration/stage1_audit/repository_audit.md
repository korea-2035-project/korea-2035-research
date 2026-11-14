# Repository audit: local PyPSA-KR and pypsa-earth v0.3.0 (Stage One, static)

_This is a static, read-only inspection. No package was installed, no data was downloaded and no workflow was run.
Machine-readable evidence is in this folder:_
- _`repo_state.csv`;_
- _`repository_inventory.csv`;_
- _`config_extract.csv`;_
- _`network_summary.csv`;_
- _`dependency_inventory.csv`._

_It was produced by `scripts/stage1_pypsa_audit.py`._

## 1. Revisions inspected

| Repository | Local path key | HEAD | Date | Origin | Working tree |
|---|---|---|---|---|---|
| PyPSA-KR | `config/local.yaml: model_repositories.PyPSA-KR` | `5c20b27552475a042b2e31856d12323d77a8615e` | 2025-02-09 | https://github.com/RogerKwak/PyPSA-KR | clean |
| pypsa-earth | `config/local.yaml: model_repositories.pypsa-earth` | `6f8aa806e306f6e987095df14cde7ea6f6873d00` (tag `v0.3.0`) | 2023-12-24 | https://github.com/pypsa-meets-earth/pypsa-earth | one untracked file, `envs/environment.mac.yaml` (pre-existing; untouched) |

- **PyPSA-KR history.** 43 commits between 2024-05-28 and 2025-02-09, mostly GitHub web uploads ("Add files via
  upload") and README/poster edits.
  - The configuration was added once (`c130c82`, "/config", 2025-02-09).
  - The data folder, including `bus_regions`, was uploaded on the same day (`7ed7a27`).
  - No commit records model runs or results.
- **The published model is not the same as this code.** The local repository **cannot be assumed to match** the
  published PyPSA-Korea research: Kwak, Son, Yang & Woo (2025), *Energy Reports*, doi:10.1016/j.egyr.2025.05.018.
  The paper's abstract reports validation against **2023** data and a **2036** scenario. The repository
  configuration uses **2018** snapshots and weather, and contains no 2023 inputs or validation outputs (see
  `baseline_reproduction.md`).

## 2. Architecture

**PyPSA-KR is an overlay of pypsa-earth v0.3.0, not a stand-alone workflow.**

| Component | In PyPSA-KR | Note |
|---|---|---|
| `script/*.py` (27 scripts) | yes | Copies of pypsa-earth v0.3.0 `scripts/`, with CRLF line endings |
| Snakefile (workflow definition) | **no** | Must come from pypsa-earth v0.3.0 |
| Conda environment file | **no** | Must come from pypsa-earth `envs/environment.yaml` |
| `configs/config.default.yaml` | yes | Korea-specific configuration |
| `configs/regions_definition_config.yaml` | yes | Replaces pypsa-earth's `osm_config.yaml` (KR → `south-korea`, FEAR region) |
| `configs/powerplantmatching_config.yaml`, `bundle_config.yaml` | yes | pypsa-earth-style |
| `data/base_network/` | yes | Intermediate workflow outputs (648 buses) |
| `data/osm/clean/` | yes | Cleaned OSM generators, lines, substations |
| `data/bus_regions/` | yes | Busmaps and regions for 20/25/30/36/54/56/100/256/300/360/371 clusters |
| `data/renewable_profiles/` | `profile_csp.nc` only | No solar or wind profiles |
| `data/costs (data).csv`, `data/costs(resource).csv` | yes | DEA-based technology data, year 2030 |
| Results, solved networks, logs | **no** | — |
| `Publications/` | IAMC 2024 poster | Maps only; no numeric results |

**Code differences from pypsa-earth v0.3.0** (`repository_inventory.csv`; comparison ignores whitespace and line
endings):
- 13 scripts differ only in whitespace or line endings.
- 17 files differ substantively. The model-relevant changes are:
  - `solve_network.py`: the `agg_p_nom_minmax.csv` path is hard-coded to `../data/agg_p_nom_minmax.csv`, and the test
    defaults are `clusters="25"`, `opts="Co2L-3H"`;
  - `build_demand_profiles.py` and `_helpers.py`: GEGIS demand regions are looked up via
    `regions_definition_config.yaml`;
  - `add_electricity.py`: the cost file is read with `latin1` encoding;
  - `base_network.py`, `build_shapes.py`, `simplify_network.py`, `build_bus_regions.py`, `download_osm_data.py`:
    Korea-specific geometry and OSM handling (117–133 changed lines in some files);
  - `monte_carlo.py`.

  The optimisation formulation itself (`prepare_network`, `solve_network`) is effectively pypsa-earth v0.3.0.
- Three placeholder text files (`script/scripts`, `data/data`, `Publications/text`) exist only to create folders.

## 3. Dependencies and environment

pypsa-earth v0.3.0 `envs/environment.yaml` pins, among others:
- `pypsa>=0.24,<0.25`;
- `snakemake-minimal<8`;
- `atlite`, `powerplantmatching>=0.5.7`, `earth-osm>=0.1,<0.2`;
- `geopandas>=0.11`, `xarray>=2023.11,<2023.12`, `shapely>=2`, `pyomo`, `matplotlib<=3.5.2`;
- the `gurobi` channel.

**None of `pypsa`, `atlite`, `snakemake`, `powerplantmatching`, `earth-osm` or `highspy` is installed** in the
project environment `korea2035`, and no PyPSA conda environment exists on this machine. The dry-run resolution of the
environment, which installs nothing, **did not resolve within about 35 minutes** and was stopped; details are in `baseline_reproduction.md` §3.

**Optimisation framework.**
- PyPSA 0.24 with `pypsa.linopf` (`network_lopf` / `ilopf`), the native linear-optimal-power-flow implementation
  that predates linopy.
- **Solver configured: Gurobi** (barrier method, crossover 0). A commercial licence is required. HiGHS, CBC and GLPK
  are possible open alternatives, but this is untested here.
- `cluster_network.py` uses CBC internally for clustering, where `n_clusters` is solved by optimisation.

## 4. Configuration (`configs/config.default.yaml`; details in `config_extract.csv`)

| Item | Value |
|---|---|
| Country | KR |
| Snapshots | 2018-01-01 to 2018-12-31, hourly; `opts: Co2L-CCL-1H` |
| Clusters | **[26]** (see §5) |
| `ll` | `copt`: line expansion allowed, cost-optimal |
| Demand | GEGIS synthetic profiles: SSP2-2.6, prediction year 2036, weather year 2018, `scale: 1.7` |
| Weather cutout | `korea-2018-era5` (ERA5, 0.3°); `build_cutout: false` |
| CO₂ | `co2limit` 1.499 × 10⁸ t (2030 NDC); `co2base` 2.004 × 10⁸ t (2018) |
| Extendable | solar, onwind, offwind-ac, offwind-dc, CCGT, biomass; battery storage (max 6 h; H₂ 168 h configured but not extendable) |
| Renewable minimum capacities | IRENA statistics 2020 × `p_nom_min` 1.8 |
| Conventional fleet | powerplantmatching with `custom_powerplants: false` and the filter `DateOut >= 2023 or DateOut != DateOut` |
| Lines | `s_max_pu` 0.7, `length_factor` 1.25; Kirchhoff formulation |
| Costs | technology-data year 2030 |
| Solver | Gurobi |
| Load shedding | Enabled, `load_shedding: true`. In `prepare_network`, a boolean is treated as a scalar, so the code's 8,000 EUR/kWh default is **not** applied: the shedding generators get `marginal_cost = True` (= 1) with `sign = 1e-3` (output in kW), i.e. about 1,000 EUR/MWh. This is from reading the code; Stage Two must verify it, because it determines when shedding occurs. |
| Operational reserve | 2% of load + 1% of VRE |

## 5. Why the configuration says 26 clusters when no 26-cluster mapping exists

**Evidence.**
- The configuration was committed once (`c130c82`) with `clusters: [26]`.
- `data/bus_regions` holds busmaps for 20, 25, 30, 36, 54, 56, 100, 256, 300, 360 and 371 clusters. Each file maps
  the 371 simplified buses (`busmap_elec_s.csv`; 648 base buses) to exactly the number of distinct buses in its
  name (`network_summary.csv`).
- In pypsa-earth, `busmap_elec_s{simpl}_{clusters}.csv` is an **output** of the `cluster_network` rule (Snakefile
  lines 638/722). Any cluster count can be generated when the workflow runs; the files are not inputs.
- `solve_network.py`'s test default is `clusters="25"`. The IAMC 2024 poster shows a 256-bus, 2-hour clustered system.

**Conclusion.**
- **Most likely:** the committed intermediates are a partial set from several runs (20 to 371 buses). The 26-cluster
  intermediates were never committed, possibly because the configuration was last edited after those runs.
- **Ruled out:** this is not a structural error. The workflow would regenerate a 26-cluster busmap.
- **Consequence:**
  - the committed configuration does not correspond to any committed intermediate, nor to the poster's
    256-bus/2-hour set-up;
  - the configuration behind the published results **cannot be identified from the repository**;
  - the `Co2L-CCL-1H` option additionally requires the missing `data/agg_p_nom_minmax.csv`.

No configuration was changed.

## 6. Existing baseline and example scenarios
- Only one configuration exists (`config.default.yaml`, 2018).
- There are no scenario files and no `config.tutorial.yaml` for Korea.
- pypsa-earth's `configs/scenarios` holds non-Korean examples only.
- No 2023 validation configuration is present, even though the published paper reports one.
