# Reproducing Economic Feasibility Phase Three

```bash
conda activate korea2035
python scripts/economics/phase3_run_all.py     # offline: checks source hashes, runs A, B and C, writes preservation_hashes_after.csv
pytest tests/test_economic_phase3.py           # 17 tests
pytest                                         # full suite
```

## What runs, and in what order

| Script | Writes |
|---|---|
| `scripts/economics/phase3_lcoe.py` | `lcoe_results.csv`, `required_revenue.csv`, `recovery_period_stress.csv`, `merchant_reference.csv`, `fx_cpi_used.csv` |
| `scripts/economics/phase3_revenue_benchmarks.py` | `contract_revenue_cases.csv`, `revenue_benchmarks_converted.csv`, `revenue_coverage.csv`, `revenue_coverage_sensitivity.csv`, `breakeven_rate.csv` |
| `scripts/economics/phase3_offshore_delivery.py` | `offshore_project_evidence_flags.csv`, `offshore_reconciliation.csv`, `offshore_financing_split.csv`, `offshore_indicative_exposure.csv`, `offshore_award_pace.csv` |
| `scripts/economics/phase3_mincost_test.py` | `mincost_check.csv` (reads Phase One's existing min-CAPEX solutions; no re-solve) |

## Inputs
- **Curated inputs.** `data/economics/phase3/lcoe_inputs.csv` and `data/economics/phase3/revenue_benchmarks.csv`. Every
  row carries its source, page and evidence status.
- **Raw sources.** Archived unchanged in `data/economics/raw/phase3/`, registered with SHA-256 in
  `data/economics/sources_phase3.csv` (retrieved 2026-11-18).
- **Read-only upstream outputs.**
  - Phase One: `scenario_capacity_comparison.csv`, `korean_offshore_cost_observations.csv`, `model_runs_record.csv`.
  - Phase Two: `revenue_adequacy_illustration.csv`, `offshore_pipeline_by_highest_milestone.csv`, plus the functions
    `crf`, `smp_annual` and `pipeline`.
  - Phase 2B register: `project_classification.csv`.
  - Archived OECD CPI/FX and KPX SMP.

## Currency and price-year conversions
- **USD to KRW.** 1,422.44 KRW/USD (OECD 2025 average; same as Phase One).
- **2023 USD to 2025 USD.** ×1.0566, from BLS CPI-U (FRED CPIAUCNS) 2025 and 2023 annual means. The 2025 mean uses 11
  months, because October 2025 was not published. The 2023→2024 factor matches OECD to 4 d.p.
- **Nominal KRW to 2025 KRW.** OECD Korea CPI. 2026 prices are deflated at the assumed 2%, because no 2026 annual CPI
  exists yet.

## Integrity
- **Protected outputs.** `preservation_hashes_before.csv` (taken before any new work) and
  `preservation_hashes_after.csv` show that all 62 protected files (Phase One, Two and Five, Section 3.3, LP source,
  register) are unchanged.
- **Test results.** Baseline suite: `tests_baseline.txt`. After this work: `tests_phase3.txt`.
