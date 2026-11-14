# Reproducing the capacity-expansion optimisation

## Revisions

| Item | Commit |
|---|---|
| Model code (`src/korea2035/integrated/`), unchanged since | `94bffbe` |
| Validation of findings | `529a360` |
| Section 3.3 capacity-feasibility audit | `2ce04c1` |
| This documentation (Section 3.4) | the commit that adds this folder (reported in the commit log; its parent is `2ce04c1`) |

The repository has **no public remote yet**. After publication, cite the permanent commit form
`https://github.com/<owner>/<repo>/tree/<full-commit-hash>`. Do not cite a branch name. No URL is given here because
none exists yet.

## 1. Architecture
- **Inputs.** `src/korea2035/integrated/data.py: load()` assembles all inputs and writes a parameter register.
- **LP.** `optimise.py` builds and solves it (SciPy HiGHS).
- **Scenarios and experiments.** `analysis.py` defines scenarios (`DEPLOY`, `make()`) and the experiment grids.
- **Runners.**
  - `scripts/run_integrated_assessment.py` writes `results/phase3_integrated_assessment/` and
    `research/phase3_integrated_assessment/` (about 4 min).
  - `scripts/audit_section3_3.py` re-runs that runner in a sandbox and byte-compares every committed output.
  - `scripts/build_section3_4_documentation.py` produces this folder.
- **Formulation.** See `optimisation_formulation.md`.

## 2. Environment
- **Python 3.11** (tested on Intel macOS 12.5).
- **Install:**
  ```bash
  conda env create -f environment.yml
  conda activate korea2035
  pip install -e ".[dev]"
  ```
- **Dependencies, from `pyproject.toml`:** pandas ≥ 2.2, < 3; numpy ≥ 1.26, < 3; requests; PyYAML; matplotlib;
  openpyxl; pypdf; statsmodels. pytest is a dev dependency.
- **SciPy** (the HiGHS solver) is required by the LP, but it is **not declared** in `pyproject.toml` or
  `environment.yml`. It is present in the tested environment only as a dependency of statsmodels. Declare
  `scipy>=1.11` before publication. **This is a gap, not a change made here.**
- **Tested versions:** recorded in `appendix_tables_validation.md`.
- **Not required:** PyPSA, GIS or Snakemake.
- **Reading the CSVs.** The CSVs in this folder store floats at full precision (shortest exact repr). Read them with
  `pd.read_csv(..., float_precision="round_trip")` to recover the exact model values.

## 3. Input data

| File | SHA-256 | Status |
|---|---|---|
| `data/raw/kpx/kpx_generation_by_source_2000_2025.csv` | `18bf439823a49d0561f7b381b4199add8f36a877ec0b348ae6976eca3d1703b5` | git-ignored (KPX redistribution not confirmed) |
| `data/raw/kpx/kpx_generation_by_energy_2000_2025.csv` | `80cd989c6d6c828cf1f21be927fbf38196637de53af58ec4905974a2bd24187c` | git-ignored (KPX redistribution not confirmed) |
| `data/processed/korea_historical_baseline_2000_2025.csv` | `6011cd0c0b222e076628a402c33fbd2fdb31ea543fe4c7d2e0ffa2743569f0f0` | tracked in git |
| `data/processed/korea_capacity_2000_2025.csv` | `6deb6424353ac89787980334001e2f7169c1a7883fd946787a5ad395153ec264` | tracked in git |
| `data/processed/cross_source_discrepancies.csv` | `980ef3c600b974d15727f8ae060b2b19f09ce2c445ff08920716bd662501f2d0` | tracked in git |
| `data/phase2/evidence/manual_evidence.csv` | `b6dd2a4818b7c5b15d7d3c7f0cfb77cb1c900de5d6f4f708675fed54e4b39d94` | tracked in git |
| `data/phase3b/evidence/evidence_phase3b.csv` | `84c9a6e28aafea7d68cdb2c99af815a39ad7ed4b1aa570ab89688e862e62a062` | tracked in git |
| `data/phase3_integrated/evidence/evidence_integrated.csv` | `d91753d79e4f84ad8f3456ac78fa31b18a6c6e0c378a4dab11111de997fcb84e` | tracked in git |
| `data/processed/phase2/2026-11-2b/scenario_project_assignments.csv` | `ad68197f36120ba20e08bda8a3f5a55616173ccf0fa3a380ab160dce0da633c6` | tracked in git |
| `data/processed/phase2/2026-11-2b/projects.csv` | `dd4902bc281b687c6aebc5986a5cca7dff3a9d7df64f769bc10420118f31b232` | tracked in git |
| `data/processed/phase2/2026-11-2b/project_costs.csv` | `a242c3429416e05ce7974ae8894d0b4c9cdaba3b2598d34b7f0b2ae518f7831c` | tracked in git |
| `results/phase2/2026-11-2b/phase2b/project_classification.csv` | `71beec58a1bd665e50d078d39e3f096eb81e0b27a494b620143ce9842f34a6f1` | tracked in git |

**Data origins and redistribution.**
- **KPX EPSIS.** Annual generation tables (menus 060101 and 060102) are public web pages. Redistribution rights have
  not been confirmed, so the consolidated CSVs are **not committed**. Recreate them with the download workflow
  (section 4).
- **Not needed by the LP, but kept locally:** the raw IRENA extract (redistribution not verified), the Ember raw
  file (CC-BY-4.0, too large) and the Phase 2 raw sources. The LP reads only processed, tracked derivatives of these.
- **Licence review before release.** Confirm KPX and IRENA terms (see the main README, "Licensing and publication
  safeguards"). `cross_source_discrepancies.csv` contains KPX values, and the processed capacity files contain
  IRENA-derived values.

## 4. Commands

```bash
python -m korea2035.cli download --source kpx      # recreates data/raw/kpx/*.csv from public KPX EPSIS pages
python scripts/run_integrated_assessment.py        # rewrites results/phase3_integrated_assessment/ (compare with git diff)
python scripts/audit_section3_3.py                 # sandbox reproduction + byte comparison (does not overwrite results)
python scripts/build_section3_4_documentation.py   # this folder
python scripts/verify_fresh_clone_reproduction.py  # fresh clone + KPX download + model run (network)
pytest
```

## 5. Fresh-clone verification (clone of `2ce04c1`)

`scripts/verify_fresh_clone_reproduction.py` performs the following steps:
1. Clones this repository (HEAD shown below) into an empty temporary directory.
2. Confirms the KPX inputs are absent.
3. Runs the KPX download inside the clone.
4. Compares the regenerated files with the local copies.
5. Runs the model in the clone and byte-compares every output.

Results are in `fresh_clone_verification.csv`:

| Step | Item | Result | Detail |
|---|---|---|---|
| clone | `HEAD` | ok | 2ce04c17abdccb8c8fcaa1909666b8a6191909ee |
| clone | `data/raw/kpx/kpx_generation_by_source_2000_2025.csv` | absent (git-ignored) |  |
| clone | `data/raw/kpx/kpx_generation_by_energy_2000_2025.csv` | absent (git-ignored) |  |
| environment | `package imported from clone` | ok | <clone>/src/korea2035/__init__.py |
| download | `python -m korea2035.cli download --source kpx` | exit 0 | korea2035 download (root=repo) |   [              downloaded] kpx_epsis_060102: 3260 records, years 2018-2025 |   [              downloaded] kpx_epsis_060101: 650 records, years 2000-2025 |   [        |
| kpx input sha256 | `data/raw/kpx/kpx_generation_by_source_2000_2025.csv` | differs | regenerated d427e9af37d1ce8765ae8bf332ced85f94300edb6e058dd13c84ecf05657ce1c; local 18bf439823a49d0561f7b381b4199add8f36a877ec0b348ae6976eca3d1703b5 |
| kpx input values | `data/raw/kpx/kpx_generation_by_source_2000_2025.csv` | identical | 650 vs 650 rows; columns compared: year,table_id,row_index,original_label_ko,label_en,column_field,column_header,value,unit |
| kpx input columns that differ | `data/raw/kpx/kpx_generation_by_source_2000_2025.csv` | source_file,source_file_sha256 | source_file: kpx_060101_generation_by_source__e67665b3e911.html -> kpx_060101_generation_by_source__d6885a26f8d6.html; source_file_sha256: e67665b3e9110d09a289c7ac845f9eb8d9fd7ea6784dfdc81f2483e0ac356 |
| kpx input in data/sources.csv | `data/raw/kpx/kpx_generation_by_source_2000_2025.csv` | listed | kpx_epsis_060101 |
| kpx input sha256 | `data/raw/kpx/kpx_generation_by_energy_2000_2025.csv` | differs | regenerated 8d019713caa1f1a57c90c298e585b1617d5f8c2bf9a8b4346cb1765e93c68a27; local 80cd989c6d6c828cf1f21be927fbf38196637de53af58ec4905974a2bd24187c |
| kpx input values | `data/raw/kpx/kpx_generation_by_energy_2000_2025.csv` | identical | 3260 vs 3260 rows; columns compared: year,table_id,row_index,original_label_ko,label_en,column_field,column_header,value,unit |
| kpx input columns that differ | `data/raw/kpx/kpx_generation_by_energy_2000_2025.csv` | source_file,source_file_sha256 | source_file: kpx_060102_generation_by_energy__0b33b5ec30e1.html -> kpx_060102_generation_by_energy__1e03226079b3.html; source_file_sha256: 0b33b5ec30e1a9024d977f5b04dc5ede1bdb5f79d07fb6d7feb8838a8de23 |
| kpx input in data/sources.csv | `data/raw/kpx/kpx_generation_by_energy_2000_2025.csv` | listed | kpx_epsis_060102 |
| model run | `scripts/run_integrated_assessment.py` | exit 0 | integrated: 21 result CSVs; 6 figures; 152 optimisation results; register 38 parameters |  |
| model outputs | `results/phase3_integrated_assessment/**` | 33 byte-identical, 0 differ |  |

**Conclusion.**
- **KPX values: reproduced.** Every value column of the regenerated KPX inputs is identical to the local copies.
- **KPX file checksums: not reproduced byte-for-byte.** The differing columns are `kpx_generation_by_source_2000_2025.csv`: source_file,source_file_sha256; `kpx_generation_by_energy_2000_2025.csv`: source_file,source_file_sha256. These columns record the provenance of each retrieval (archived HTML file and its hash), not data values. Verify the KPX inputs by value, not by file hash.
- **Model outputs from the fresh clone: 33 byte-identical, 0 differ.**
- **Remaining limitations.**
  - The test ran on the author's machine and Python environment (versions in `appendix_tables_validation.md`), not on a second machine.
  - It depends on KPX EPSIS continuing to serve the same historical values; revisions by KPX would change the inputs.
  - The clone used the local repository, not a published remote.

## 6. Expected results

**Validated outputs:**

| File | SHA-256 |
|---|---|
| `results/phase3_integrated_assessment/optimisation_scenario_results.csv` | `d316131ea0f0a4a15369de75718cfd28ab190feee2dfd6bbcc5fea4478ca901d` |
| `results/phase3_integrated_assessment/required_acceleration.csv` | `b8923ff437e7b86e59a9400a769c0fe586ff26d867d4e78bfb96df535b59e688` |
| `results/phase3_integrated_assessment/capacity_ledger.csv` | `d15f6d74244fb1d7e201d058f64db8e1707a19159ea36a2e0392f35f3b6c105e` |
| `results/phase3_integrated_assessment/technology_capacity_pathways.csv` | `5b6d0f6e006275f74e4e5a311b6a9d5d0051459118c1a27f9c0a6fc87a7e7894` |
| `results/phase3_integrated_assessment/project_delivery_constraints.csv` | `4c3dacc69b4b6f51662423c5eb57098183d384b15600c7deb530e1f3a240ddb5` |
| `results/phase3_integrated_assessment/model_parameter_register.csv` | `ca2e2d70033421d6092cfcae27eb290db6e39def41e83c902d809cc7b9a37b14` |

**Principal scenarios** (official demand, 207.45 TWh required; minimum-GW solutions):

| Scenario | Model id | 2035 renewable generation (TWh) | Shortfall (TWh) | Required multiplier |
|---|---|---|---|---|
| Historical construction rates | `B-e1 sustained` | 102.705 | 104.745 | 3.4815 |
| Strict project evidence | `C-C1 hist rates` | 104.602 | 102.848 | 3.4424 |
| Government-plan construction rates | `B-e4 plan-implied` | 173.359 | 34.091 | 1.3037 |
| Expanded pipeline, plan construction limits | `C-C4 plan rates` | 179.542 | 27.908 | 1.2402 |

## 7. Limitations
- **Accounting.** Annual national energy accounting for 2035 only. There is no hourly balance, grid, curtailment or
  storage, so the model **does not establish hourly reliability**.
- **Economics.** Capital costs are IRENA global averages; there is no Korean cost, WACC, O&M or system cost. The
  model **does not establish economic feasibility**.
- **Capacity factors.** Wind is optimistic (2025 over-predicted by 19.8%). Offshore 0.30 is an external assumption.
- **Construction limits.**
  - Plan limits are *net*.
  - Offshore is uncapped per year in C hist/peak pathways.
  - Named projects are optional within their windows, so delay effects are not identified.
- **Non-uniqueness.** Weak-evidence shares and annual timing are properties of the reported solution, not unique.
- **Detail.** See `results/section3_3_capacity_feasibility/constraints_and_limitations.md`.
