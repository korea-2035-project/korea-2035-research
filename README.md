# South Korea 2035

This repository tests whether South Korea can generate 30% of its electricity from renewables by 2035. It holds the data, code and results behind the essay *Can South Korea Achieve Its Target of 30% Renewable Electricity Generation by 2035? A Technological and Economic Assessment*. The essay was written for **BENV0090: Energy Systems (2026/27)**, part of the Energy Systems and Data Analytics programme at UCL, and is submitted separately.

The analysis compares historical growth with the 207.45 TWh that the target requires. It runs a capacity-expansion model under five construction scenarios, then checks whether project revenues would recover costs at two financing rates and under adverse conditions.

## Reproducing the essay

```bash
git clone https://github.com/korea-2035-project/korea-2035-research.git
cd korea-2035-research
git fetch --tags
conda env create -f environment.yml
conda activate korea2035
pip install -e ".[dev]"
python reproduce_essay.py
```

Tested on Python 3.11.13 with NumPy 2.4.6, pandas 2.3.3 and SciPy 1.17.1 on macOS (essay Table C.3).

`reproduce_essay.py` downloads the Ember, IRENA and KPX statistics, runs the 286 tests and re-runs every calculation in essay order. It reports whether any result table changed, then leaves the repository as it found it. A full run takes about six minutes. Add `--offline` to skip the download and use the copies stored here.

The essay cites code revisions `94bffbe` and `c9f04a9`. They are kept as Git tags, which is why `git fetch --tags` is needed.

## Where each result comes from

| Essay | Result file | Script |
|---|---|---|
| Sections 3.1–3.2, Figure 1 | `results/section3_1_historical_trend/renewable_share_2000_2035.csv`, `growth_calculations.csv` | `scripts/build_section3_1_data.py` |
| Table 1 | `results/phase3_integrated_assessment/historical_vs_required_growth.csv` | `scripts/run_integrated_assessment.py` |
| Table 2 | `results/section3_4_model_documentation/annual_construction_limits.csv` | `scripts/run_integrated_assessment.py` |
| Figure 2 | `results/phase3_integrated_assessment/optimisation_scenario_results.csv` | `scripts/run_integrated_assessment.py` |
| Table 3 | `results/section3_5_economic_feasibility/phase1_investment/incremental_investment.csv` | `scripts/economics/phase1_investment.py` |
| Table 4(a), 8% real | `results/section3_5_economic_feasibility/phase3_revenue_lcoe_delivery/lcoe_results.csv` | `scripts/economics/phase3_run_all.py` |
| Table 4(b), 2.45% real | `results/section3_5_economic_feasibility/financing_sensitivity_moon2025/financing_sensitivity_results.csv` | `scripts/economics/phase3_financing_sensitivity_moon2025.py` |
| Table 5 | `results/section3_6_combined_adverse/scenario_generation.csv`, `restoration_summary.csv` | `scripts/section3_6_combined_adverse.py` |
| Table 6 | `results/section3_6_combined_adverse/economic_viability.csv` | `scripts/section3_6_combined_adverse.py` |

Run any script on its own with `python <script>`.

## Appendix files

The appendices cite files such as `data/B1_project_register_full.csv` and `code/REPRODUCIBILITY_DEPENDENCY_NOTE.txt`. In this repository they are in `essay_supplement/`: `data/…` in the essay is `essay_supplement/data/…`, and `code/…` is `essay_supplement/code/…`.

| Appendix | Files in `essay_supplement/data/` |
|---|---|
| A, construction limits (Tables A.1–A.10) | `A1`–`A8`. Table A.10 lists them one by one |
| B, project register (Tables B.1–B.3) | `B1`–`B8`, `D10` |
| C, optimisation model (Tables C.1–C.3) | `C1`–`C7` |
| D, economics (Tables D.1–D.6) | `D1`–`D11`, `F1` |
| E, full register (Table E.1) | `B1_project_register_full.csv`: all 386 records, 39 fields |

`Appendix_tables_publication_ready.md` shows every appendix table in readable form. Figures 1 and 2 as printed are in `essay_supplement/figures/`.

## Data

| Source | Used for | In this repository |
|---|---|---|
| Ember yearly electricity data (CC BY 4.0) | Figure 1, historical share | Archived copy in `data/raw/ember/` |
| IRENA Renewable Capacity Statistics 2026 | Installed capacity, build rates | Downloaded by the script |
| KPX EPSIS | Generation, capacity factors, SMP prices | Downloaded; price pages archived in `data/economics/raw/` |
| MOTIE 11th Basic Plan | 2035 generation, plan capacity | Values in `essay_supplement/data/A1` |
| Korea Energy Agency auction notices, RPS rules, law.go.kr | Auction prices, REC weights | Archived in `data/economics/raw/phase3/` |
| Project register (386 records) | Appendices B and E, model eligibility | `essay_supplement/data/B1`, evidence in `data/phase2/` |

Six third-party documents are not included because their licences do not clearly allow redistribution: a Hankook Ilbo article, KWEA and KEEI reports, the MOTIE 10th Basic Plan and an LBNL cost report. The published results already contain the figures taken from them. `python scripts/restore_restricted_sources.py` fetches them and checks them against the SHA-256 hashes in `data/restricted_sources.csv`. The Hankook Ilbo page has since been edited and no longer matches, but it was background evidence only.

## Limits

- The model works in annual energy. It does not simulate hourly balancing, grid flows, storage or curtailment.
- The 30% offshore wind capacity factor is an assumption. The onshore factor uses national wind data as a proxy.
- Wind revenues use auction price ceilings, so they are upper bounds rather than awarded prices.
- The 8% discount rate is illustrative, not an observed cost of capital.
- The Section 3.6 cases are chosen scenarios, not probability ranges.
- Financing classes reflect public evidence as of 19 November 2026. A project without published financing is not necessarily unfinanced.

## Code

- `src/korea2035/integrated/optimise.py`: the linear capacity-expansion model (SciPy `linprog`, HiGHS).
- `src/korea2035/integrated/analysis.py`, `data.py`: scenarios and model inputs.
- `scripts/economics/`: investment (`phase1_investment.py`), LCOE (`phase3_lcoe.py`), levelised revenue (`phase3_revenue_benchmarks.py`), cost recovery and IRR.
- `src/korea2035/download/`, `processing/`: data download and cleaning.
- `scripts/`: the scripts that produce each result (see the table above).
- `results/`: every output table, one folder per section.
- `tests/`: run with `python -m pytest tests`.
- `docs/development_log.md`: detailed notes written while the pipeline was being built.

Code is MIT licensed (`LICENSE`). Data stay under their publishers' terms. To cite, use `CITATION.cff`.
