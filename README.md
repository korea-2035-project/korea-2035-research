# Can South Korea reach 30% renewable electricity by 2035? Data, code and calculations

This repository holds the data, code and results behind my essay *"Can South Korea Achieve Its Target
of 30% Renewable Electricity Generation by 2035? A Technological and Economic Assessment"*.

It was written as an assignment for **BENV0090: Energy Systems (2026/27)**, part of the Energy Systems
and Data Analytics programme at UCL (University College London).

The essay is submitted separately and is not included here. This repository lets a reader check where
each number in the essay comes from and run the calculations again.

**Author:** Korea 2035 Project · **Code licence:** MIT · **Data:** each publisher's own terms (see [Licence](#licence))

---

## Contents

1. [Quick start: reproduce the essay in three commands](#1-quick-start)
2. [Where to find each figure and table in the essay](#2-where-to-find-each-figure-and-table)
3. [The `data/` and `code/` folders named in the appendices](#3-the-data-and-code-folders-named-in-the-appendices)
4. [What the reproduction script does](#4-what-the-reproduction-script-does)
5. [Sources: what is included and what is not](#5-sources-what-is-included-and-what-is-not)
6. [How the repository is organised](#6-how-the-repository-is-organised)
7. [Commit references in the essay](#7-commit-references-in-the-essay)
8. [Licence and citation](#licence)

---

## 1. Quick start

You need [Miniconda or Anaconda](https://docs.conda.io/) and Git. The analysis was run on Python 3.11
(see Table C.3 in the essay for exact versions).

```bash
git clone https://github.com/korea-2035-project/korea-2035-research.git
cd korea-2035-research
git fetch --tags                      # the essay cites commits such as 94bffbe; these are kept as tags

conda env create -f environment.yml   # creates an environment called korea2035
conda activate korea2035
pip install -e ".[dev]"

python reproduce_essay.py             # downloads public data, runs the tests, re-runs every calculation
```

If you are offline, or do not want to download anything, run `python reproduce_essay.py --offline`.
It uses the copies of the data already stored in the repository.

At the end the script prints a short summary. If it reports that **no result table changed**, every
number in the essay has been reproduced from the code. It leaves the repository as it found it.

You can also run a single part of the analysis. Each command is listed next to its section in the
table below.

> **Note on Appendix C.5.** The essay's commands were written for the original working repository.
> They work here unchanged. The only change is that SciPy, which the model needs but the original
> `environment.yml` left out, is now declared (see `essay_supplement/code/REPRODUCIBILITY_DEPENDENCY_NOTE.txt`).

---

## 2. Where to find each figure and table

The labels below are the ones used in the essay. Paths are relative to the top of this repository.

### Section 3: Original Analysis

| Essay label | What it shows | Result file(s) | Script that produces it |
|---|---|---|---|
| **Section 3.1** and **Equations 1–3** | The 2035 requirement of 207.45 TWh (30% of projected generation) | `results/section3_1_historical_trend/growth_calculations.csv`; the 207.45 TWh figure is in `results/phase3_integrated_assessment/historical_vs_required_growth.csv` | `python scripts/build_section3_1_data.py`, `python scripts/run_integrated_assessment.py` |
| **Figure 1** (Section 3.2) | Historical renewable share and the pathway to the 2035 target | `results/section3_1_historical_trend/renewable_share_2000_2035.csv`; printed version in `essay_supplement/figures/Figure_1_with_title_and_note.pdf` | `python scripts/build_section3_1_data.py` |
| **Table 1** (Section 3.3) | Impact of electricity demand on the 2035 target | `results/phase3_integrated_assessment/historical_vs_required_growth.csv`, `demand_forecast_and_uncertainty.csv` | `python scripts/run_integrated_assessment.py` |
| **Table 2** (Section 3.4) | Key parameters and construction rates in the capacity-expansion model | `results/section3_4_model_documentation/annual_construction_limits.csv`, `table_A1_technology_parameters.csv`; calculations in `essay_supplement/data/A1`–`A8` | `python scripts/run_integrated_assessment.py` |
| **Figure 2** (Section 3.4) | Renewable generation under the five capacity-expansion scenarios | `results/phase3_integrated_assessment/optimisation_scenario_results.csv`, `feasibility_frontier.csv`; `results/section3_3_capacity_feasibility/figure_data.csv`; printed version in `essay_supplement/figures/Figure_2_with_title_and_note.pdf` | `python scripts/run_integrated_assessment.py` |
| **Table 3** (Section 3.5) | Technological and economic comparison of renewable pathways | `results/section3_5_economic_feasibility/phase1_investment/incremental_investment.csv`, `scenario_capacity_comparison.csv` | `python scripts/economics/phase1_investment.py` |
| **Table 4**, 8% real rows (Section 3.5) | Project economics: LCOE, levelised revenue, cost recovery and IRR | `results/section3_5_economic_feasibility/phase3_revenue_lcoe_delivery/lcoe_results.csv`, `revenue_coverage.csv`, `breakeven_rate.csv` | `python scripts/economics/phase3_run_all.py` |
| **Table 4**, 2.45% real rows (Section 3.5) | The same measures at Moon et al.'s (2025) financing cost | `results/section3_5_economic_feasibility/financing_sensitivity_moon2025/financing_sensitivity_results.csv` | `python scripts/economics/phase3_financing_sensitivity_moon2025.py` |
| **Equations 8–9** | Definitions of LCOE and LROE | `essay_supplement/code/phase3_lcoe.py`, `phase3_revenue_benchmarks.py` | (code) |
| **Table 5** (Section 3.6) | Renewable generation under adverse conditions (one-year offshore wind delay, 10% lower wind output) | `results/section3_6_combined_adverse/scenario_generation.csv`, `restoration_summary.csv` | `python scripts/section3_6_combined_adverse.py` |
| **Table 6** (Section 3.6) | Project cost recovery under adverse economic conditions | `results/section3_6_combined_adverse/economic_viability.csv`; detail in `essay_supplement/data/D9_section3_6_economic_sensitivity.csv` | `python scripts/section3_6_combined_adverse.py` |

### Appendices

| Essay label | Content | File(s) |
|---|---|---|
| **Appendix A** (Tables A.1–A.10) | How the Table 2 figures were obtained | `essay_supplement/data/A1_…` to `A8_…` (Table A.10 lists them one by one) |
| Table A.2 | 2025 outlook compared with observed capacity | `essay_supplement/data/A6_plan_vs_observed_2025_baseline.csv` |
| Table A.4 / A.5 | Historical net additions and construction benchmarks | `essay_supplement/data/A4_…`, `A5_historical_construction_rate_statistics.csv` |
| Table A.6 / A.7 | 11th Basic Plan capacity and the two modelled build rates | `essay_supplement/data/A1_plan_capacity_outlook.csv`, `A2_construction_rate_calculations.csv` |
| Table A.8 | Total modelled additions, 2026–2035 | `essay_supplement/data/C2_annual_additions_plan_and_accelerated.csv`, `A7_wind_allocation_by_year_plan_and_accelerated.csv` |
| Table A.9 | The 30.19% acceleration factor | `essay_supplement/data/A8_acceleration_factor_derivation.csv` |
| **Appendix B** (Tables B.1–B.3) | Project register and offshore wind evidence | `essay_supplement/data/B1_project_register_full.csv` (all 386 records, 39 fields), `B2_…` (Table B.1), `B5_…` and `D10_…` (Table B.2), `B4_offshore_milestone_projects.csv` (Table B.3) |
| **Appendix C** (Tables C.1–C.3) | Optimisation model, results and software | `essay_supplement/data/C1_scenario_results_resolved.csv` (Table C.2), `C5_software_versions.csv` (Table C.3), `C3_code_manifest.csv` and `C4_input_files_and_hashes.csv` (code and input hashes); model code in `src/korea2035/integrated/` (`optimise.py`, `analysis.py`) and `essay_supplement/code/` |
| **Appendix D**, Table D.1 | Investment using IRENA 2025 costs | `essay_supplement/data/D1_investment_recomputed.csv` |
| Table D.2 | Korean costs converted to 2025 US dollars | `essay_supplement/data/D2_korean_offshore_cost_observations_recomputed.csv`, `D3_currency_conversion_trace.csv` |
| Table D.3 | Fixed-price auction revenue assumptions | `results/section3_5_economic_feasibility/phase3_revenue_lcoe_delivery/contract_revenue_cases.csv` |
| Table D.4 | Levelised revenue at 8% real | `essay_supplement/data/D5_levelised_revenue_derivation.csv`, `D11_post_contract_smp_real.csv` |
| Table D.5 / D.6 | Cost recovery and IRR; results at 5%, 8% and 11% | `essay_supplement/data/D4_lcoe_lrev_recovery_irr_recomputed.csv`, `D7_sensitivities_8pct_from_model.csv` |
| D.5 (text) | Offshore wind financing evidence | `essay_supplement/data/D10_offshore_financing_status_2026-11-19.csv` |
| D.6 (text) | Independent checks of the economic model | `essay_supplement/data/D6_independent_vs_model_comparison.csv`, `F1_numerical_consistency_audit.csv` |
| **Appendix E** (Table E.1) | Complete 386-record project register | `essay_supplement/data/B1_project_register_full.csv` |

---

## 3. The `data/` and `code/` folders named in the appendices

The appendices refer to files such as `data/B1_project_register_full.csv` and
`code/REPRODUCIBILITY_DEPENDENCY_NOTE.txt`. These came from the ZIP that accompanied the essay. In this
repository they are in **[`essay_supplement/`](essay_supplement/)**, so:

- `data/…` in the essay is `essay_supplement/data/…` here
- `code/…` in the essay is `essay_supplement/code/…` here

The files are the same as those in the ZIP. `essay_supplement/data/Appendix_tables_publication_ready.md`
shows every appendix table in readable form, and the `Part_A` to `Part_G` notes explain how each was
built and checked. `research_package_README.md` describes the package as a whole.

---

## 4. What the reproduction script does

`reproduce_essay.py` follows the order of the essay:

1. **Data.** It downloads the national statistics from Ember, IRENA and KPX and rebuilds the cleaned
   2000–2025 series. It then compares them, value by value, with the published versions.
2. **Checks.** It runs the automated test suite (286 tests). The tests check the data, the model and
   the published results.
3. **Analysis.** It re-runs the six steps listed in Section 2: Section 3.1–3.2, Sections 3.3–3.4,
   Table 3, Table 4 (both parts) and Tables 5–6. After each step it records whether any result
   table changed.

Text reports record the date and code version of each run, so those lines always differ. They are not
counted as changes.

A full run takes several minutes. Most of that time goes on the download and the test suite.

---

## 5. Sources: what is included and what is not

Almost everything needed is here:

- **National statistics.** The archived Ember yearly electricity release (CC BY 4.0) is included, so
  Figure 1 can be rebuilt offline. IRENA and KPX statistics are downloaded by the script.
- **Korean public-sector documents.** These are archived copies of auction notices from the Korea
  Energy Agency (KNREC), RPS rules, law.go.kr pages and KPX EPSIS price tables. They are in
  `data/economics/raw/` and `audit/economic_feasibility_2026-11/sources/`. They are included because
  some of the live pages have since changed. The archived copies are the versions the essay used.
- **Project register evidence.** This is in `data/phase2/` and `essay_supplement/data/B1_…`.

**Six third-party documents are not included**, because I could not confirm that they may be
redistributed. They are a Hankook Ilbo news article, reports from KWEA and KEEI, the 10th Basic Plan
document (MOTIE), and a Lawrence Berkeley National Laboratory report on Korean electricity costs, with
its text extract. All published results
already contain the figures taken from them, so the results do not depend on having them.

To fetch them from their publishers and check that they match the originals, run:

```bash
python scripts/restore_restricted_sources.py
```

Each one is listed with its web address and SHA-256 fingerprint in `data/restricted_sources.csv`.
One of them, the Hankook Ilbo page, has been edited by the publisher since it was archived. It cannot
be restored in its original form. It was used only as background evidence, not in any calculation.
Tests that need a missing document are reported as *skipped*, not failed.

---

## 6. How the repository is organised

| Folder | What is in it |
|---|---|
| [`essay_supplement/`](essay_supplement/) | The `data/`, `code/` and figure files cited in the essay's appendices |
| [`scripts/`](scripts/) | The scripts that produce each result (see Section 2) |
| [`src/korea2035/`](src/korea2035/) | The Python package: data download and cleaning, the project register, the capacity-expansion model (`integrated/optimise.py`) and the economic calculations |
| [`results/`](results/) | Every output table and report, in one folder per essay section (`section3_1_…` to `section3_6_…`), plus the earlier integrated-assessment phases |
| [`data/`](data/) | Raw sources (where they may be shared), processed national series and the project register evidence |
| [`config/`](config/) | Study settings, source addresses and technology mapping |
| [`audit/`](audit/) | Independent checks of the economic results and their source documents |
| [`research/`](research/) | Method notes and the model formulation |
| [`tests/`](tests/) | Automated tests (`pytest`) |
| [`docs/development_log.md`](docs/development_log.md) | Detailed technical notes written while the pipeline was being built |
| `reproduce_essay.py` | The one-command reproduction described above |

`pypsa_korea/` and `results/section3_5_pypsa_korea_integration/` record a PyPSA-Korea network model
that was tried and then set aside because it failed validation, as noted under Model limitations in
Appendix C. It is not used for any result in the essay.

---

## 7. Commit references in the essay

Appendix C.5 cites code revisions `94bffbe` (the optimisation model) and `c9f04a9` (the corrected
economic verification). The repository history was tidied once before publication, so these
identifiers are kept as Git tags. After `git fetch --tags`, commands such as `git show 94bffbe` work as
written in the essay.

---

<a id="licence"></a>
## Licence and citation

The code is released under the [MIT licence](LICENSE). Data from third parties (Ember, IRENA, KPX, the
Korea Energy Agency and others) remain under their publishers' terms and should be cited to them.

To cite this repository, use [`CITATION.cff`](CITATION.cff), or GitHub's "Cite this repository" button:

> Korea 2035 Project (2026). *South Korea 2035 renewable electricity assessment: data, code and calculations*.
> Assignment for BENV0090: Energy Systems (2026/27), Energy Systems and Data Analytics, UCL.
> https://github.com/korea-2035-project/korea-2035-research
