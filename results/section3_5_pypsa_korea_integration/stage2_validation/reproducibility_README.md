# Reproducing Stage Two (Korean hourly baseline, 2025; 2035 inputs prepared, not run)

## Revisions
| Item | Commit |
|---|---|
| Annual capacity-expansion LP (unchanged) | `94bffbe` |
| Stage One audit | `c73885a` |
| Stage Two pre-registered tolerances (committed **before** the baseline was solved) | `9835b7d` |
| Stage Two final | reported in the commit log; descendant of `9835b7d` |

The original repositories are read only and unmodified:
- PyPSA-KR `5c20b27552475a042b2e31856d12323d77a8615e`;
- pypsa-earth `6f8aa806e306f6e987095df14cde7ea6f6873d00` (v0.3.0).

## What this is
A **new** Korean hourly dispatch model built on current PyPSA. It reuses PyPSA-KR's committed network intermediates;
everything retained, replaced or omitted is listed in `model_provenance.csv`.

It is **not** a reproduction of the published PyPSA-Korea model (Kwak et al., 2025) or of PyPSA-KR's 2018
configuration.

## Layout
| Path | Content |
|---|---|
| `pypsa_korea/env/environment.yaml` | environment specification (`pypsa-kr`) |
| `results/.../stage2_validation/dependency_lockfile` | exact environment (`conda list --explicit --md5`) |
| `pypsa_korea/scripts/` | all code: `fetch_*.py` (downloads with SHA-256 → `data_inventory.csv`), `build_network.py`, `build_renewables.py`, `build_fleet.py`, `solve_baseline.py`, `validate_baseline.py`, `extract_bp11_fleet.py`, `prepare_2035_inputs.py`, `smoke_test.py` |
| `pypsa_korea/configs/plant_site_mapping.csv` | explicit plant-name → GPPD site mapping |
| `~/Documents/pypsa-korea-2035-work/` (env `PYPSA_KR_WORK`) | workspace for bulky data and outputs (not in git): `raw/`, `interim/`, `networks/`, `results/`, `logs/` |

## Data (all public; no login, form or paid access)
See `data_inventory.csv` for URLs, access dates, versions, licences and SHA-256 hashes.
- **KPX on data.go.kr:**
  - 15065266: hourly national demand 2025;
  - 15065269: hourly solar and wind by region 2025.
- **KPX EPSIS:**
  - 060105: generation by plant, 2023–2025 (the same request the page's search button issues);
  - 060405: electricity sales by province;
  - 040100: fuel unit costs.
- **WRI Global Power Plant Database v1.3** (CC BY 4.0).
- **geoBoundaries KOR ADM1** (public domain).
- **ERA5 2025 via Open-Meteo** (`models=era5`; CC BY 4.0; non-commercial use).
- **Reused from the project:**
  - KPX annual capacity and generation by energy (`data/raw/kpx`, git-ignored; recreate with
    `python -m korea2035.cli download --source kpx`);
  - Phase 2B project register (coordinates);
  - 11th Basic Plan annex PDF (`data/raw/phase2`, git-ignored, archived locally).
- **Redistribution.** The KPX/EPSIS raw files are kept local, because their redistribution terms are unconfirmed.

## Commands
```bash
conda env create -f pypsa_korea/env/environment.yaml              # creates 'pypsa-kr' (~1.7 GB)
P=/opt/miniconda3/envs/pypsa-kr/bin/python; cd pypsa_korea/scripts
$P smoke_test.py                                                  # G1: analytic-optimum check
/opt/miniconda3/envs/korea2035/bin/python fetch_kpx.py 15065266 15065269
/opt/miniconda3/envs/korea2035/bin/python fetch_open_data.py
/opt/miniconda3/envs/korea2035/bin/python fetch_epsis.py 2023 2024 2025 && /opt/miniconda3/envs/korea2035/bin/python fetch_epsis.py --sales
# fuel unit cost page (EPSIS 040100) is archived from the page HTML (see data_inventory.csv)
# copy PyPSA-KR intermediates into the workspace (hash-checked):  interim/pypsa_kr_inputs/SHA256SUMS
$P fetch_weather.py 2025                                          # 270 points, resumable, rate-limit aware
$P build_network.py && $P build_renewables.py && $P build_fleet.py
$P solve_baseline.py --conv circuits_div3 --hours 3               # primary (pre-registered)
$P solve_baseline.py --conv circuits_as_committed --hours 3       # pre-registered sensitivity
$P solve_baseline.py --conv circuits_div3 --hours 3 --copperplate # diagnostic only
$P validate_baseline.py baseline_2025_56_circuits_div3_3h         # etc.
$P extract_bp11_fleet.py && $P prepare_2035_inputs.py             # G5 evidence + 2035 inputs (NOT solved)
pytest tests/test_section3_5_stage2.py
```
Typical runtimes on an Intel Mac (4 cores, 16 GB): baseline solve 6–30 min each (HiGHS dual simplex).

## Expected outputs
The deliverables in `results/section3_5_pypsa_korea_integration/stage2_validation/`. Numbers and gate verdicts are in
`baseline_validation_report.md` and `stage2_gate_assessment.md`.

## Not run (Stage Three, not authorised)
2035 Case A (baseline grid) and Case B (reinforced grid). The inputs exist: `fixed_renewables_2035_*`,
`2035_conventional_fleet.csv`, `annual_model_integration.csv`. No 2035 network was solved.
