# Environment setup (Gate G1)

## 1. Can the original pypsa-earth v0.3.0 environment be reproduced?
**It resolves on this machine. It was not installed.**

| Test | Result |
|---|---|
| Stage One: `conda env create --dry-run` on the **unpinned** `envs/environment.yaml` (conda 25.7, libmamba, osx-64) | did not resolve within about 35 min; stopped |
| Stage Two: `envs/environment.fixed.yaml` | **not usable on macOS**: a linux-64 export (`_libgcc_mutex`, `ld_impl_linux-64`, `alsa-lib`) |
| Stage Two: dry run with the fixed file's **top-level pins** on osx-64 (python 3.10.13, pypsa 0.24.0, atlite 0.2.12, linopy 0.3.2, xarray 2023.11.0, matplotlib 3.5.2, snakemake-minimal 7.32.4, powerplantmatching 0.5.8, earth-osm 0.1.0, geopandas 0.14.1, pandas 2.1.4, numpy 1.26.2, pyomo 6.7.0; conda-forge + bioconda) | **resolved in 141 s, 320 packages**. Specification and result: `~/Documents/pypsa-korea-2035-work/logs/env_hist_pinned.yaml` and `dry.json` |

**Cause of the Stage One failure.**
- `environment.yaml` leaves `python` and most packages unpinned.
- It also caps `matplotlib<=3.5.2` and `xarray<2023.12` and adds the `gurobi` channel.
- The solver therefore searches over many Python versions for which those old builds do not exist.
- With the historical top-level versions pinned, the environment resolves quickly.
- The fixed file also lists `highspy==1.5.3` (pip). **pypsa-earth v0.3.0 could already use HiGHS.**

## 2. Restore vs port: decision
| Option | Reproducibility | Scientific reliability | Effort | Decision |
|---|---|---|---|---|
| Restore pypsa-earth v0.3.0 + PyPSA-KR overlay (pinned env, Snakemake) | env resolvable; workflow still needs global bundles (GEGIS demand, Copernicus land cover, GEBCO, natura), an ERA5 cutout, and the missing `agg_p_nom_minmax.csv`; the published configuration is not reproducible anyway (Stage One) | old `pypsa.linopf` code path; synthetic GEGIS demand | high (several GB of bundles; overlay undocumented) | not chosen |
| **Port**: a new, lean Korean model on current PyPSA, reusing PyPSA-KR's network intermediates | pinned, exported lockfile; small, documented inputs | maintained PyPSA/linopy/HiGHS; observed KPX demand and plant data instead of synthetic inputs | moderate | **chosen** |

The choice means the model is **a new model**, not PyPSA-KR re-run (`model_provenance.csv`).

## 3. Installed environment
- **Name:** `pypsa-kr`. It is isolated: `/opt/miniconda3/envs/pypsa-kr` (1.7 GB). The project's `korea2035` environment is untouched.
- **Specification:** `pypsa_korea/env/environment.yaml`.
- **Exact lock:** `dependency_lockfile` (`conda list --explicit --md5`, 320 packages).

| Package | Version |
|---|---|
| python | 3.11.18 |
| pypsa | 1.4.0 |
| linopy | 0.10.1 |
| highspy (HiGHS) | 1.16.0 |
| atlite | 0.6.1 |
| xarray | 2026.9.0 |
| pandas | 3.1.1 |
| numpy | 2.4.6 |
| geopandas | 1.2.0 |

`linopy.available_solvers` = `['highs']`. No commercial solver is installed or needed.

## 4. Gurobi bypass
**In the new model.** The solver is HiGHS throughout (`n.optimize(solver_name="highs")`), so nothing references Gurobi.

**Changes the original workflow would need** (documented, **not applied**: both repositories are unmodified):
1. `configs/config.default.yaml`: `solving.solver.name: gurobi` → `highs`, and remove the Gurobi-specific options (`method`, `crossover`, `BarConvTol`, `FeasibilityTol`, `AggFill`, `PreDual`, `GURO_PAR_BARDENSETHRESH`).
2. `scenario.opts`: drop `CCL`, or supply `data/agg_p_nom_minmax.csv`. PyPSA-KR's `solve_network.py` line 156 hard-codes `../data/agg_p_nom_minmax.csv`.
3. Set `load_shedding` to a number. A boolean `true` gives an effective penalty of about 1,000 EUR/MWh (Stage One finding).
4. `cluster_network.py` uses CBC for clustering; CBC must be installed or the busmaps pre-supplied, as PyPSA-KR does.

## 5. Smoke test (`pypsa_korea/scripts/smoke_test.py`)
- **Set-up:** 3-bus radial network, 48 hours, one binding line, storage, load shedding. Optima computed by hand.

| Case | Expected objective | Model objective | Shed (MWh) | Max balance error | Max flow on limited line | SOC range | Result |
|---|---|---|---|---|---|---|---|
| 1 (no shedding) | 47,200 | 47,200.0 | 0 | 0.0 MW | 60.0 MW (limit 60) | 0–20 MWh | PASS |
| 2 (shedding) | 142,200 | 142,200.0 | 100 | 0.0 MW | 60.0 MW | 0–20 MWh | PASS |

- **What it shows:** PyPSA 1.4 + linopy + HiGHS solve correctly to the analytic optimum, including line limits, storage and load shedding.
- **Commands:**
  ```bash
  conda env create -f pypsa_korea/env/environment.yaml
  /opt/miniconda3/envs/pypsa-kr/bin/python pypsa_korea/scripts/smoke_test.py
  ```

## 6. Solver behaviour on the baseline
- The baseline LP (2,920 snapshots, 227 generators, 114 lines) solved optimally with HiGHS dual simplex in 384 s.
- One sensitivity run stalled in simplex dual clean-up (more than 15 minutes at a constant objective). It was re-run with HiGHS interior point and crossover (`--method ipm`); the method is recorded in every run's JSON record.
