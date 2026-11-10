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

## Audit snapshot `2026-11-audit`

The audit snapshot writes the same files as above under `data/processed/phase2/2026-11-audit/`
and `results/phase2/2026-11-audit/`, with three differences:
- `projects.csv` holds **all** records, including duplicates, umbrellas and unresolved members.
- `projects.csv` gains the columns `role`, `canonical_group`, `decision_id`, `confirmed_mw`, `potential_mw`, `excluded_mw` and `unallocated_mw`.
- Scenario files use confirmed records only.

The audit tables are in `results/phase2/2026-11-audit/audit/` (methodology §11).

| File | Grain | Contents |
|---|---|---|
| `baseline_inventory.csv` | Baseline record | The 379 `2026-11` project phases as built at `b6b67f8` |
| `adjustment_ledger.csv` | Record (baseline ∪ audit) | `canonical_group`, `role_after`, `adjustment_type` (`unchanged` / `capacity_revision` / `duplicate_removed` / `umbrella_to_unallocated` / `unresolved_to_potential` / `new_project`), `baseline_mw`, `confirmed_mw_after`, `effect_on_counted_mw`, `potential_mw_after`, `excluded_mw_after`, `unallocated_mw_after`, `evidence_or_decision` |
| `reconciliation_by_technology.csv` / `reconciliation_by_group.csv` | Technology / canonical group | Baseline MW, each adjustment type, audited confirmed MW, `identity_check`, `group_level_agrees` |
| `before_after.csv` | Technology × status | Status is `operational_2025` / `pipeline` / `status_unknown` / `terminal`, with the same definition before and after. Gives baseline records and MW against audited unique records and the four buckets. |
| `duplicates_removed.csv` | Duplicate record | Anchor, decision, evidence, basis |
| `new_projects.csv` | New unique project | Capacity, evidence level, source classes |
| `unresolved_identities.csv` | Unresolved group | `relation` (`same_asset_possible` / `umbrella_contains_possible` / `repowering_possible`), `unresolved_record_mw`, `potential_additional_low_mw` / `potential_additional_high_mw` (only when `bounded`), evidence |
| `unresolved_identity_sensitivity.csv` | Technology | Confirmed pipeline MW next to bounded low and high, unbounded MW and unallocated umbrella MW. **This is the only table where they appear together.** |
| `umbrella_programmes.csv` / `umbrella_relationships.csv` | Programme / programme × candidate | Programme MW, verified constituent MW, unallocated MW; relationship `verified_constituent` / `candidate` / `unrelated` |
| `partial_commissioning.csv` | Partially commissioned project | `operating_mw_2025_verified`, `commissioned_after_2025_verified_mw`, `commissioning_period_unresolved_mw` (these sum to `total_mw`), `split_low_operating_2025_mw` and `split_high_operating_2025_mw`, flag |
| `auction_matching.csv` | Official round | Official MW, matched projects, documented award MW sum, current database MW, awards later contradicted |
| `capacity_revisions.csv` | Project with a stated-capacity spread above 2% | All statements, with source class and date |
| `published_information_audit.csv` / `published_information_summary.csv` | Material project × field / field | Status per field (methodology §11.6) |
| `verification_coverage.csv` | Technology | % of confirmed MW by primary existence, primary milestone, documented COD, any milestone including press, and tracker only |
| `operational_vs_additional.csv` | Technology | IRENA 2025; named operational (verified / tracker-only); 2026–2035 additions per basis × scenario |
| `scenario_changes.csv` | Basis × scenario × technology | Named additions and 2035 cumulative, `2026-11` against `2026-11-audit` |
| `source_search_log.csv` / `discovery_log.csv` / `jeju_official_list_reconciliation.csv` | Source / discovery record | Records in scope, matches, new projects, unresolved, out of scope; located row; capacity check |
| `national_wind_benchmark.csv` | — | KOSPO national wind statistics at end-2025 against the database's confirmed operational wind |
| `solar_cohort_boundary.csv` / `solar_cohorts_flagged.csv` | — | Boundary status (`unverified`) and possible overlap; nothing is subtracted |
| `audit_report.md` | — | The three capacity concepts and mandatory outputs 1–9 |

## Project register workbook (`results/phase2/project_register_2026-11-audit.xlsx`)

The workbook is built by `python scripts/build_project_register.py` (`korea2035.cli p2-register`, module
`phase2/register.py`). It reads only the audited snapshot outputs, `data/phase2/identity_decisions.csv`
and the source registers, so it neither rebuilds nor changes any evidence. Reconciliation results are
written to `project_register_2026-11-audit.checks.csv` and repeated on the dashboard sheet. The build
fails if any figure differs from the audit tables.

**Columns shared by sheets 1–3:**

- **Assessment columns** (three separate judgements):
  - `identity` (uniqueness): `confirmed unique` / `unresolved overlap` / `duplicate excluded` / `umbrella`;
  - `evidence` (source quality): `official or developer verified` / `corroborated (press…)` / `tracker-only` / `unresolved`;
  - `delivery` (development stage): `operational` / `under construction` / `financed / FID` / `permitted / awarded` / `early development` / `unknown` / `cancelled`.

  Each delivery value comes with a `delivery_basis` stating whether the stage rests on official or developer evidence, press, or tracker status only.

- **Capacity columns.** These are an additive split of `confirmed_counted_mw`:

  `verified_operational_2025_mw` + `tracker_reported_operational_2025_mw` + `verified_post2025_mw` + `conditional_prospective_mw` + `terminal_mw`

  `of_which_commissioning_period_unresolved_mw` is a subset of `conditional_prospective_mw`. Nakwol, for example, has 5.7 MW verified operating and 359.1 MW unresolved, labelled `allocation_assumption`.

- **Observed dates.** `published_original_cod` (the earliest published statement found), `latest_published_cod` and `actual_cod_published` come only from non-tracker evidence. GEM years are kept in the `tracker_*` columns.

- **Modelled dates.** `scenario_cod_central_<basis>`, `scenario_cod_basis_central_<basis>` and `scenario_cod_reference_central_<basis>`. The reference is either an evidence ID or a `config/phase2.yaml lead_times_years.<tech>.<anchor>.<bound>` key.

- **Missing information** is written as `not documented`. This means nothing was found in the sources searched; it is not evidence of absence.

**Sheets:**

| Sheet | Grain | Contents |
|---|---|---|
| 1 Project Overview | Confirmed unique record (372) | Names (EN/KO), technology, province, developer, the three assessments, status and date, capacity split, milestones, award MW, cost, observed and modelled CODs, unresolved issues, up to 3 source links |
| 2 Full Project Database | Every record (386) | Overview columns, four buckets, decision ID and all audited `projects.csv` attributes (`db_*`) |
| 3 Top 50 Future Projects | Confirmed non-terminal pipeline | Top 50 by pipeline MW with share and cumulative share; Top 25 / Top 50 share table; largest tracker-only projects |
| 4 Further Research | Material gap | 103 unsearched material projects plus other evidence gaps, ranked by impact tier, maturity, then MW; missing items, first document to search, official sources, scenario impact |
| 5 Commissioning History | Statement / scenario row | Observed and tracker commissioning statements with source links; a separate block of modelled scenario years with their references |
| 6 Investment and Financing | Project / statement | Cost, financing commitment, FID, award, offtake (`not documented` where missing); statement-level evidence |
| 7 Duplicates Umbrellas Overlap | Record / group / programme | Original MW against counted, excluded, potential and unallocated MW; the curated decision with its evidence; unresolved groups; umbrella programmes; duplicates |
| 8 Sources and Evidence | Source / evidence row | Source register (URL, publisher, dates, licence, SHA-256); every non-tracker evidence row; GEM evidence summarised per project |
| 9 Summary Dashboard | Technology and other cuts | Separate capacity concepts (never cross-added); before/after by status; evidence quality, evidence level and delivery stage; scenario-eligible named additions; umbrella programmes; reconciliation checks |

## Phase 2B snapshot `2026-11-2b`

These tables are in `results/phase2/2026-11-2b/phase2b/` (methodology §12). `projects.csv` gains
`terminal_basis`, `terminal_evidence_id` and `tracker_floor_capped_by`.

| File | Grain | Contents |
|---|---|---|
| `evidence_recovery_log.csv` | Search | The Phase 2B search log, with the number of evidence rows added |
| `evidence_added.csv` | Evidence row | Every `M-2B-*` row, with publication and retrieval dates and its quote |
| `project_classification.csv` | Record | Identity role and buckets, status class, `project_verification`, `delivery_verification` (+ class and evidence ID), `development_status`, `developer_withdrawal`, `award_offtake_status`, `financing_status`, other delivery evidence |
| `before_after_vs_audit.csv` | Changed record | Before and after for role, status class, terminal state, project and delivery verification, buckets, tracker floor and scenario MW (per basis × scenario), with the Phase 2B evidence IDs |
| `capacity_before_after_by_status.csv` | Technology × status class | Confirmed MW and records, `2026-11-audit` against `2026-11-2b` |
| `identity_revalidation.csv` | Revised decision | Old and new decision and evidence; MW in each bucket before and after |
| `status_conflict_scan.csv` | Scenario record matching a criterion | Criteria: (a) negative milestone, (b) stale tracker status with no other evidence, (c) award later contradicted, (d) developer exit or pause reported. Gives search outcomes and the Phase 2B outcome |
| `advanced_project_verification.csv` / `early_stage_verification.csv` | P3 / P4 target | Milestone grid (`evidenced (class, id)` / `contradicted` / `searched_not_found` / `restricted` / `not_searched`), status dimensions, latest non-tracker evidence date; P4 adds active-since-2025, distinctness and the `no_current_evidence` flag |
| `scenario_evidence_breakdown.csv` | Basis × scenario × technology | Total named additions 2026–2035; `proj:*`, `deliv:*` and `cod:*` groups (each sums to the total); excluded MW (discontinued by official/developer/press basis, tracker-terminal, unresolved identity, umbrella); change against `2026-11-audit` |
| `excluded_discontinued_sensitivity.csv` | Newly terminal project | MW, terminal state and basis; scenario MW and year it had in `2026-11-audit` |
| `evidence_improvement.csv` | Prospective record | Prospective MW before and after; project and delivery verification before and after; flags `project_evidence_improved`, `delivery_evidence_improved`, `delivery_milestone_gained`, `newly_excluded` |
| `unresolved_issue_register.csv` | Open issue | Category, MW at stake, what it affects, `material_for_2035`, next action, evidence |

The register `results/phase2/project_register_2026-11-2b.xlsx` adds the delivery-verification and
status-dimension columns, and a tenth sheet, "10 Phase 2B Changes".
