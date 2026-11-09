# Phase 2 data dictionary (snapshot 2026-11)

Paths are relative to `data/processed/phase2/2026-11/` unless they start with `results/`. Missing
values are written as `NA`. Dates are ISO `YYYY-MM-DD`, or shorter when `*_precision` is `month`
or `year`.

## Evidence

| File | Grain | Key columns |
|---|---|---|
| `evidence_ledger.csv` | One evidence statement | `evidence_id`, `project_key` (GEM phase ID / `GENCO:<source>:row<n>` / `ROUND:` / `POLICY:` / `REG:` / `CONSTRAINT:`), `record_kind`, `field`, `value`, `unit`, `date_value`, `date_precision`, `source_id`, `source_class`, `publication_date`, `publication_year`, `retrieval_date`, `locator`, `quote`, `notes` |
| `results/phase2/2026-11/quote_verification.csv` | Curated row | `quote_status`: `found` / `not_found` / `no_quote` / `source_not_archived` |
| `data/phase2/sources_phase2.csv` | Archived original | Same columns as the Phase 1 source register, including `publication_year` and SHA-256 |

## Projects

| File | Grain | Key columns |
|---|---|---|
| `projects.csv` | Project phase | `project_key`, `project_name` (GEM English, with phase), `name_local`, `technology`, `foundation`, `capacity_mw` with `capacity_evidence_id`, `owner`, `province`, `parent_project_id`, `gem_status`, `gem_status_as_of`, `genco_reference_date`, `stage_evidenced` (including press), `stage_verified_primary`, `stage_tracker_floor`, `terminal_state`, `tracker_terminal`, `operational_by_2025_verified`, `operational_by_2025_tracker`, `evidence_level`, `status_summary`, `milestones_evidenced`, `milestones_contradicted`, `milestones_missing`, `verified_cod_year`, `tracker_start_year`, `tracker_expected_year` |
| `milestones.csv` | Project × milestone statement | `milestone` (`licence` / `eia` / `construction_plan_approval` / `grid_connection` / `auction_award` / `financing_fid` / `construction_start` / `cod`), `value`, `date`, `verification` (`verified` / `secondary_only` / `tracker_only`), `negative` (failure or contradiction) |
| `commissioning_history.csv` | Dated commissioning statement | `type` (`original_announced_cod` / `announced_cod` / `revised_cod` / `actual_cod` / `announced_or_expected_cod` [tracker] / `partial_operation` / `completion_ceremony`), `stated_date`, `date_precision`, `publication_date`, `evidence_id`, `status_summary` |
| `capacity_history.csv` | Stated capacity | `capacity_mw`, `as_of`, `source_class` |
| `project_costs.csv` | Cost statement | `cost_type`, `amount`, `currency`, `price_year`, `cost_scope`, `publication_date`, `evidence_id` |
| `auction_prices.csv` | Price statement | Empty in this snapshot: no awarded prices are published |
| `dedup_review_queue.csv`, `possible_duplicates.csv` | Match candidate | Unresolved or flagged matches |
| `auction_rounds.csv`, `policy_references.csv` (with `secondary_only`), `regulatory_versions.csv` | Ledger subsets | — |

## Scenarios and reconciliation

| File | Grain | Key columns |
|---|---|---|
| `scenario_project_assignments.csv` | Basis × scenario × project | `commissioning_year`, `in_horizon`, `cod_basis`, `cod_evidence_id`, `milestones_used`, `uncertainty_flags`, `conditional` |
| `annual_additions_2026_2035.csv` | Basis × scenario × technology × year (and `post_horizon`) | `named_project_additions_mw`, `small_scale_solar_additions_mw` (assumption), `mw_cod_evidence_target`, `mw_cod_lead_time_assumption` |
| `solar_small_scale_cohorts.csv` | Year × segment | `basis`: `irena_total` / `named_projects` / `residual` / `official_distributed` / `unreconciled` / `official_statistic` |
| `reconcile_2025.csv` | Technology | IRENA vs named operational, residual, investigations, `unexplained_gap_mw`, `phase3_suitability` |

## Results

All of these are in `results/phase2/2026-11/`.

| File | Contents |
|---|---|
| `project_delivery_evidence_matrix.csv` | Per project: permitting, grid access, offtake/award, financing/FID, construction, commissioning. Each cell is `evidenced (…)` / `evidenced [secondary_only] (…)` / `contradicted (…)` / `not publicly available` / `not found`. |
| `coverage_by_technology.csv` | Pipeline MW and % with verified status, documented COD, cost evidence, and each evidence level |
| `delivery_timelines.csv` | Documented milestone dates and durations |
| `phase3_suitability.csv` | Suitability per technology |
| `genco_date_quality.csv` | GENCO date-quality results |
| `phase2_validation_report.md` | Readiness, coverage, checks and limitations |

## Phase 3 inputs

These are in `phase3_inputs/` and are described in methodology §9. Every file carries
`phase3_suitability`, and every scenario row carries `layer` and `evidence_basis`.
