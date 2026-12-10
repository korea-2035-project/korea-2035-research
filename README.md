# South Korea renewable electricity 2035: Phase 1 historical data infrastructure

> **Public release (December 2026): what is and is not in this repository**
>
> - **Withheld third-party sources.** 39 publisher documents without confirmed redistribution rights (KNREC/KEA auction
>   notices, KPX EPSIS pages, law.go.kr and MOTIE/MCEE annexes, KEEI, KWEA, a Hankook Ilbo article and the LBNL/Moon et al.
>   paper), plus 15 plain-text extracts made from them, are not committed. Each is listed with its public URL, size and
>   SHA-256 hash in `data/restricted_sources.csv`. Run `python scripts/restore_restricted_sources.py` to download them and
>   verify that they are byte-identical to the files used in the analysis. Without them, the committed results remain
>   valid; tests that need a missing file report it as skipped.
> - **Publisher data excluded from the start** (Ember, IRENA, KPX originals; see `.gitignore`) are retrieved with
>   `python -m korea2035.cli download`, as described below.
> - **The essay is not included.** The manuscript and draft essay wording were removed from the repository and its history;
>   the essay is submitted separately. The analysis, results, audit and appendix evidence remain.
> - **Commit identifiers.** History was rewritten once before publication. Documents and code cite the original 7-character
>   commit ids (e.g. `94bffbe`); each is kept as a Git tag pointing to the corresponding published commit, so
>   `git show 94bffbe` and the reproducibility checks work as written. Fetch tags with `git fetch --tags`.

This is the reproducible data pipeline for the UCL MSc essay *"Can South Korea Achieve Its
Target of 30% Renewable Electricity Generation by 2035? A Technological and Economic
Assessment."* Phase 1 builds the **observed 2000–2025 historical baseline** for renewable
**generation share**, capacity and net additions, with full provenance. It contains no forecasting
and no PyPSA modelling; those belong to later phases.

**Current status: `READY WITH OPEN DISCREPANCIES`.**

| Dimension | Status |
|---|---|
| Data acquisition | **Complete.** Ember generation (2000–2025), IRENA installed capacity (official statistics extract 2026 H1, 2000–2025) and KPX validation tables (by-energy detail 2018–2025 only) are archived and verified. |
| Integrity checks | 0 fail. Warnings are listed in the report. |
| Open issues | 2, recorded in `config/study.yaml → open_issues`. They are not resolved by the data retrieval: (1) Ember 2025 solar generation growth (~1%) is inconsistent with IRENA capacity growth (+13.7%), cause not established; (2) Ember bioenergy generation is 33–54% above KPX. |

Readiness becomes `COMPLETE` only after both open issues are resolved, or explicitly accepted with
a documented reason. See `results/validation_report.md` for the full status.

## Quick start (Intel macOS, tested on macOS 12.5 x86_64)

```bash
conda create -n korea2035 python=3.11 -y      # or: conda env create -f environment.yml
conda activate korea2035
pip install -e ".[dev]"

python scripts/run_phase1.py                   # full pipeline: download → process → windows → figures → pytest → validate
python scripts/run_phase1.py --notebook        # also execute notebooks/01_historical_baseline.ipynb
```

### Individual stages

```bash
python -m korea2035.cli download [--source ember|irena|kpx] [--refresh]
python -m korea2035.cli process     # processed CSVs, cross-source discrepancies, IRENA hierarchy check,
                                    # capacity reconciliation, indicative capacity factors
python -m korea2035.cli windows     # results/window_comparison.csv (+ trend regression)
python -m korea2035.cli figures     # results/figures/*.png|svg
python -m korea2035.cli validate    # integrity checks + results/validation_report.md
pytest
```

### Behaviour of `download`

- Each source reports one status: `downloaded`, `cached`, `manual_download_required` or `failed`.
- Re-runs are offline and idempotent. They use the archived originals.
- `--refresh` re-checks the publishers. It never overwrites an original: a changed file is stored
  under a new SHA-suffixed name and registered.

### Exit codes

| Code | Meaning |
|---|---|
| `0` | Success. Missing non-mandatory sources produce an explicit `PARTIAL` banner. |
| `1` | A mandatory stage failed, e.g. Ember unavailable, an integrity failure, or a bad import. |
| `2` | Usage error |

## Manual imports

### IRENA (automated; manual import is a fallback only)

`download` retrieves IRENA's official **statistics extract** (`sources.yaml → irena.extract_url`,
currently `IRENA_statistics_extract_2026H1.xlsx`). It verifies the file's country (KOR), metric
(Electrical Capacity), unit (Megawatt) and years **before** archiving it unchanged.

- If the extract cannot be reached, `download` tries the IRENASTAT PxWeb API.
- If that also fails, it reports `manual_download_required`.

Manual import accepts either the extract or a PxWeb export:

```bash
python -m korea2035.cli import-irena ~/Downloads/<file>.xlsx --version "<release name>"
python scripts/run_phase1.py
```

When a new IRENA release is published:
1. Update `extract_url`, `extract_filename`, `extract_sheet`, `extract_version` and
   `publication_year` in `config/sources.yaml`.
2. Run `download --source irena --refresh`. The old original is kept; the new file is archived
   under a new SHA-suffixed name.

How IRENA labels are mapped:
- Every label has an explicit role in the hierarchy (`config/technology_mapping.yaml → irena`):
  aggregate, component, subcomponent or excluded.
- An unmapped label with a non-zero value makes validation fail.
- `results/tables/irena_hierarchy_check.csv` checks every parent total against the sum of its
  children.

### KPX EPSIS (only if automated retrieval stops working)

KPX pages embed the full annual table in the page. `download` archives the official HTML unchanged
and parses it. If that fails:

1. Open the page.
   - by-energy pages: select the year.
   - 060101: select the start and end years.
2. Click **CSV** or **EXCEL**, then run:

```bash
python -m korea2035.cli import-kpx generation_by_energy <file> --year 2024   # one year per export
python -m korea2035.cli import-kpx capacity_by_energy  <file> --year 2024
python -m korea2035.cli import-kpx generation_by_source <file>               # one row per year
```

| Table | Page |
|---|---|
| 060102 generation by energy | https://epsis.kpx.or.kr/epsisnew/selectEkgeGepGesGrid.do?locale=eng&menuId=060102 |
| 060101 generation by source | https://epsis.kpx.or.kr/epsisnew/selectEkgeGepTotChart.do?locale=eng&menuId=060101 |
| 020702 capacity by energy | https://epsis.kpx.or.kr/epsisnew/selectEkfaFclFesGrid.do?locale=eng&menuId=020702 |

## Phase 2: project pipeline and deployment feasibility (snapshot 2026-11)

```bash
python scripts/run_phase2.py        # p2-ingest (archive sources; offline when cached) -> p2-build
python -m korea2035.cli p2-import gem-wind ~/Downloads/Global-Wind-Power-Tracker-February-2026.xlsx
python -m korea2035.cli p2-import kea-table2 <file>    # user-downloaded files (forms/surveys are never bypassed)
```

The Phase 2 status is **PARTIAL**. Data acquisition is incomplete: KEA table 2 and the KEA 2025
statistics are outstanding. All integrity checks pass (0 fail), with warnings for possible
duplicates, material discrepancies and outstanding dependencies.

Phase 3 suitability:
- onshore wind: suitable;
- offshore wind and solar: `unsuitable_pending_resolution`, until INV-OFFSHORE-2025 and INV-SOLAR-KEA-IRENA-2024 are resolved or explicitly accepted with a sensitivity treatment.

Outputs:
- data: `data/processed/phase2/2026-11/`;
- reports, matrices and checks: `results/phase2/2026-11/`, including `phase2_validation_report.md`;
- method: `research/phase2_methodology.md`;
- definitions: `research/phase2_data_dictionary.md`;
- source access and licences: `research/phase2_source_assessment.md`.

### Audit snapshot `2026-11-audit`

`config/phase2.yaml` now builds the coverage, verification and double-counting audit as a
separate snapshot. The `2026-11` outputs are preserved and are hash-checked on every build.

Each record's capacity falls into one of four buckets:
- confirmed unique;
- unresolved potential;
- excluded duplicate;
- unallocated umbrella programme.

Only confirmed capacity enters scenarios.

The audit tables and `audit_report.md` are in `results/phase2/2026-11-audit/audit/`. Methodology
§11 explains them. The curated decisions are in `data/phase2/identity_decisions.csv` and
`data/phase2/discovery_records.csv`.

**Phase 2B (snapshot `2026-11-2b`).** Phase 2B is targeted evidence strengthening with an evidence cutoff
of 2026-11-10:
- project status is kept separate from award/offtake status;
- project verification is kept separate from delivery verification;
- identity decisions are versioned.

Outputs, including `phase3_readiness.md`, are in `results/phase2/2026-11-2b/phase2b/`. The method is in
methodology §12.

**Project register.** Running `python scripts/build_project_register.py` writes
`results/phase2/project_register_2026-11-audit.xlsx`. This nine-sheet workbook lists the projects
themselves, built from the audited snapshot. Its dashboard figures are reconciled with the audit
tables in `project_register_2026-11-audit.checks.csv`. The sheets are described in
`research/phase2_data_dictionary.md`.

Curated evidence lives in `data/phase2/evidence/`. Matching decisions are in
`data/phase2/crosswalk.csv`, and reconciliation investigations in
`data/phase2/investigations.csv`. Every curated quote is verified automatically against its
archived original.

## Phase 3A: data adequacy and integrated model design (assessment only)

```bash
python scripts/phase3a_assessment.py   # inventory, method matrix and suitability diagnostics (read-only on data)
```

Phase 3A judges which analytical methods the data can support. It produces no forecasts, final regressions,
optimisation runs or Monte Carlo simulations.

The deliverables are in `research/phase3a/`:
- `phase3_data_inventory.csv`;
- `phase3_method_suitability_matrix.csv`;
- `time_series_diagnostic_plan.md`;
- `econometric_model_assessment.md`;
- `optimisation_model_specification.md`;
- `uncertainty_analysis_plan.md`;
- `phase3_integrated_research_design.md`.

The diagnostic tables are in `results/phase3a/diagnostics/`.

## Phase 3B: historical and statistical analysis

```bash
python scripts/run_phase3b.py   # decomposition, approved time-series counterfactuals, CFs, target cases, figures, Phase 3C inputs
```

Phase 3B applies only the methods approved in Phase 3A. Its 2035 paths are **historical-trend counterfactuals**,
not predictions. There is no optimisation and no Monte Carlo.

**Outputs:**
- tables in `results/phase3b/`;
- vector PDF figures, each with its plotted data as CSV, in `results/phase3b/figures/`;
- in `research/phase3b/`: the report, the LaTeX captions, the bibliography, and `phase3c_empirical_inputs.csv`.

The 11th Basic Plan's annual 2035 value (691.5 TWh, KEEI compilation of MOTIE 2025) is archived in
`data/phase3b/evidence/`.

## Integrated H1–H4 assessment

```bash
python scripts/run_integrated_assessment.py   # ~3 min: regressions, demand cases, evidence-constrained LP, uncertainty, indicative CAPEX
```

The assessment asks how much South Korea must accelerate renewable deployment beyond its historical
performance, and whether its evidence-supported pipeline is sufficient under uncertainty in demand,
delivery and performance.

**Accounting bases.** Official/KPX accounting (2025: 57.29 TWh strict renewables / 593.57 TWh) is the
principal basis. Ember is a separate sensitivity and is never mixed with KPX.

**Annual LP (2026–2035).**
- Named projects (Phase 2B tiers C1–C4) are optional commissioning variables within their eligibility
  windows.
- Annual installation limits apply to named and unnamed additions together.
- Resource potential bounds Model A only.
- Stage 1 minimises the shortfall. Stage 2 runs two independent objectives: minimum GW and minimum
  indicative CAPEX.

**Outputs:**
- tables in `results/phase3_integrated_assessment/`, including `capacity_ledger.csv`;
- six vector PDF figures, each with its plot CSV, in `results/phase3_integrated_assessment/figures/`;
- the report, method documents and LaTeX files in `research/phase3_integrated_assessment/`.

**Evidence.** New external evidence is archived in `data/phase3_integrated/evidence/`:
- IRENA 2024 costs and capacity factors;
- the 10th Basic Plan;
- secondary-reported KEA potentials;
- the cited Korean offshore capacity-factor assumption.

**Status of the results.** They are conditional, scenario-based results, not forecasts. No
commissioning probabilities are assigned, and economic feasibility beyond indicative CAPEX is unresolved.

## Final findings validation

```bash
python scripts/validate_final_findings.py   # read-only over the committed integrated outputs; no optimisation
```

This step reconciles every headline result against the committed outputs. It runs no optimisation and changes no
earlier output.

**Outputs:**
- tables in `results/phase3_final_validation/`:
  - the reconciliation table;
  - the definitive scenario comparison;
  - acceleration thresholds by envelope;
  - the weak-evidence breakdown;
  - the evidence-to-claim matrix;
  - hashes of the preserved outputs;
- in `research/phase3_final_validation/`: the validation report, the hypothesis summary, essay interpretation notes
  and the figure selection.

**Read the validation report before citing integrated results.** It re-frames several headline figures:
- **198.8 TWh** has no annual offshore limit, so it is an upper bound.
- **1.30×** applies to one configuration only.
- **USD 62–77 bn** is an unconstrained lower bound.

It also flags two limitations:
- **Commissioning delay:** the experiment cannot identify its effect.
- **Statistical-coverage sensitivity:** it mixes Ember and KPX accounting bases.

## Section 3.1 chart data (historical renewable-share trend)

`scripts/build_section3_1_data.py` builds the data for the Section 3.1 graph in
`results/section3_1_historical_trend/`. It does no modelling: it applies arithmetic to the archived Ember series, the
11th Basic Plan figures and the 2035 NDC (archived in `data/section3_1/evidence/`).

At the 2020–25 pace (0.69 pp/yr) the Ember-basis renewable share reaches about 17.4% in 2035, against 30%. That
requires 1.95 pp/yr (about 2.8×). This is a trend extrapolation, not a forecast. The design agent's instructions are
in `design_agent_handoff.md`; definitions and limitations are in `sources.md`. Tests: `tests/test_section3_1.py`.

## Section 3.3 capacity-feasibility audit

`scripts/audit_section3_3.py` audits the existing annual capacity-expansion LP (`src/korea2035/integrated/`) without
changing it. It writes to `results/section3_3_capacity_feasibility/`.

- **Reproduction.** It first runs the unmodified integrated runner in a sandbox (`KOREA2035_ROOT`) and byte-compares
  every committed output (`reproduction_check.csv`). Reports are written only if all of them reproduce.
- **Headline results.** At official demand (207.45 TWh required):
  - historical rates: 102.7 TWh (`B-e1 sustained`);
  - strict project evidence: 104.6 TWh (`C-C1 hist rates`);
  - plan rates: 173.4 TWh (`B-e4 plan-implied`);
  - expanded pipeline at plan limits: 179.5 TWh (`C-C4 plan rates`).
- **Documents.**
  - `model_audit.md`;
  - `constraints_and_limitations.md`;
  - `pypsa_korea_readiness.md` (an assessment only; PyPSA is not run);
  - `design_agent_handoff.md`.
- **Tests.** `tests/test_section3_3.py`.

## Section 3.4 model documentation (appendix tables)

`scripts/build_section3_4_documentation.py` writes `results/section3_4_model_documentation/`. It re-derives every
value from `D.load()` and the scenario configurations, and changes no model code, data or validated output. The
folder contains:
- Tables A1–A3 (technology parameters and construction limits; project pipeline; scenarios and sensitivities), as
  Markdown and full-precision CSV;
- annual construction limits;
- a parameter source register;
- the formal LP formulation;
- `reproducibility_README.md`;
- the validation checks.

`scripts/verify_fresh_clone_reproduction.py` clones the repository, recreates the git-ignored KPX inputs with
`python -m korea2035.cli download --source kpx`, and byte-compares the model outputs. It needs network access.

Tests: `tests/test_section3_4.py`.

## Section 3.5 PyPSA-Korea integration: Stage One only

`results/section3_5_pypsa_korea_integration/stage1_audit/` contains a **static** audit of the local PyPSA-KR
(`5c20b27`) and pypsa-earth v0.3.0 repositories. It includes:
- a reproducibility assessment: the baseline was **not run or validated**;
- capability and data-gap assessments;
- a classification of the scientific limitations;
- a proposed plan for Stages Two and Three, which await approval.

The inventories are generated by `scripts/stage1_pypsa_audit.py`, which is read-only on both repositories. Neither
repository was modified, and no 2035 scenario was run. Tests: `tests/test_section3_5_stage1.py`.

## Section 3.5 PyPSA-Korea integration: Stage Two (build and validation; no 2035 runs)

`pypsa_korea/` holds the code for a **new** Korean hourly dispatch model on PyPSA 1.4 with HiGHS. It reuses PyPSA-KR's
network intermediates and does not modify either original repository. Deliverables are in
`results/section3_5_pypsa_korea_integration/stage2_validation/`; start with `stage2_gate_assessment.md`.
- **Validation tolerances:** pre-registered in commit `9835b7d`, before the baseline was solved.
- **Result:** the 2025 baseline was executed, but the pre-registered primary configuration fails validation because
  of network data.
- **2035 inputs:** prepared, not run.

Tests: `tests/test_section3_5_stage2.py`.

## Evidence chain

You can trace any result back to its official source:

**figure** (`results/figures/`) → **code** (`src/korea2035/figures.py`) → **processed CSV**
(`data/processed/`) → **original file** (`data/raw/...`, SHA-256 in `data/sources.csv`) →
**official URL** (`source_url` / `download_url` in `data/sources.csv`).

`results/output_manifest.json` records, for every stage:
- input and output SHA-256 hashes;
- the producing script;
- the Git revision;
- the run timestamp;
- the validation status.

## Repository layout

| Path | Contents |
|---|---|
| `config/` | `study.yaml` (years, windows, outputs, figures), `sources.yaml` (URLs, schema, HTTP policy), `technology_mapping.yaml` (label → category, renewable inclusion) |
| `src/korea2035/download/` | `ember.py`, `irena.py` (PxWeb discovery + manual import), `kpx.py` (page archive + parser + manual import) |
| `src/korea2035/processing/` | `generation.py`, `capacity.py` (IRENA hierarchy and hierarchy check), `baseline.py` (baseline, windows, OLS), `capacity_factors.py` (indicative solar/wind CF) |
| `src/korea2035/validation/` | `schema.py`, `integrity.py`, `reconciliation.py`, `report.py` |
| `src/korea2035/provenance.py` | Hashing, never-overwrite archive, source register, output manifest |
| `data/raw/` | Publisher originals (git-ignored) and KPX consolidated CSVs (derived; git-ignored) |
| `data/processed/` | Generation, capacity, baseline, discrepancies |
| `data/supplemental_pre2000/` | Pre-2000 observations, descriptive only |
| `results/` | Figures, window comparison, tables (`irena_hierarchy_check.csv`, `capacity_reconciliation.csv`, `capacity_factors.csv`, …), validation report, manifests |
| `research/` | Methodology, data dictionary, model-repository record |
| `references/` | `datasets.bib`, figure source notes |
| `src/korea2035/phase2/` | Phase 2: `sources` (archive/import), `evidence` (ledger, quote verification), `projects` (crosswalk, milestones, stages, matrix), `reconcile`, `solar`, `scenarios`, `phase3_inputs`, `validation`, `pipeline` |
| `config/phase2.yaml` | Phase 2 thresholds, stage and scenario rules, lead-time assumptions (each with a basis), snapshot id |
| `data/phase2/` | Curated evidence, sources list, crosswalk, investigations, dependencies, Phase 2 source register |
| `tests/` | pytest suite. Fixtures are **synthetic** (`tests/fixtures/README.md`). |

## Licensing and publication safeguards

**Code:** MIT. **Data:** remain under publisher terms.

| Source | Licence status | Handling |
|---|---|---|
| Ember | CC-BY-4.0 | Raw file (≈16 MB) kept local because of its size |
| KPX | Redistribution rights not verified | Originals and consolidated CSVs are git-ignored and kept locally for audit |
| GEM trackers | CC BY 4.0 (stated in the workbooks) | Raw workbooks are kept local because of their size. Derived records are committed with attribution. |
| data.go.kr GENCO datasets | Usage scope "제한 없음" (no restriction) | Raw files are kept local; derived records are committed |
| MCEE/MOTIE releases | Government publications; KOGL Type 1 mark on the MCEE PDFs | Raw files are kept local; facts and quotes are committed with citations |
| Press articles | Copyright of the publishers | Raw pages are kept local; only short quotes and extracted facts are committed |
| IRENA | Attribution required; redistribution of the raw extract not verified | The original `.xlsx` is git-ignored and kept locally (SHA-256 in `data/sources.csv`). Processed KOR values are derived outputs. |

Before any public release:
- Confirm KPX/IRENA terms.
- Review `cross_source_discrepancies.csv`, which contains KPX values.
- Review the IRENA-derived processed outputs (`korea_capacity_2000_2025.csv`, the baseline capacity
  columns, `capacity_reconciliation.csv`, `irena_hierarchy_check.csv`) against IRENA's terms of use.

The repository is local only. Nothing has been pushed or published, and no DOI exists yet.

## Read the limitations

See `research/data_methodology.md`, §5:
- Ember 2025 solar generation growth (~1%) is inconsistent with IRENA capacity growth (+13.7%);
  the cause is not established. The indicative solar capacity factor falls to 15.2% in 2025,
  against 17–18% in 2018–2024.
- Ember and KPX bioenergy differ materially.
- KPX-by-energy tables are utility-only (self-generation excluded).
- OLS trends and capacity factors are descriptive and are not forecasts or model inputs.
- IRENA has no 1999 value, so 2000 net capacity additions are NA.

The existing PyPSA repositories are recorded (not modified) in `research/model_repositories.md`.
