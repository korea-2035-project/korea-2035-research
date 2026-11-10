# Phase 2 methodology: renewable project pipeline and deployment feasibility (2026–2035)

Snapshot **2026-11**. Data-freeze target 2026-11-30. This is a future cut-off: every record keeps
its own retrieval date and publication date. Run the pipeline with `python scripts/run_phase2.py`.

The outputs are written to:
- `data/processed/phase2/2026-11/` (data tables);
- `results/phase2/2026-11/` (reports, matrices and checks).

A later refresh (for example `2026-12-refresh`) writes to a new snapshot directory. It never
overwrites this snapshot.

## 1. What evidence establishes and what assumptions supply

| Established from evidence (each value has an evidence row and an archived original) | Supplied by scenario assumptions (`config/phase2.yaml`) |
|---|---|
| Operational capacity at end-2025: IRENA control totals, plus named projects with commissioning evidence | Which non-operational projects commission in each scenario (deterministic inclusion rules; no probabilities) |
| Project existence, capacity, owner and location (GEM, GENCO datasets, official releases) | Lead times from the latest dated milestone to commissioning, where no target year is documented |
| Dated milestones: licence, EIA, permits, grid, auction award, financing/FID, construction start, COD | Annual additions of small-scale solar after 2025 (rates derived from observed data) |
| Official auction round totals 2022–2026 H1 and the 2026 H2 tender volume | 2035 demand: linear interpolation between the official 2030 and 2038 plan values |
| Policy targets and regulatory changes (11th Basic Plan, Offshore Wind Special Act, 2026 grid reform) | High-case curtailment (not evidenced) |
| 2025 curtailment rates (MCEE) | |

Policy targets are reference lines. They are never summed into the pipeline.

## 2. Evidence ledger

`data/phase2/evidence/manual_evidence.csv` holds the curated rows. Structured rows are generated
from GEM and the GENCO datasets. Each row records:
- `record_kind`, `field`, `value`, `unit`;
- `date_value` and `date_precision`;
- `source_id`, which points to an archived original under `data/raw/phase2/` with its SHA-256 in `data/phase2/sources_phase2.csv`;
- `source_class`: `primary_official`, `developer`, `independent_tracker`, `secondary_press` or `academic`;
- `publication_date` (verified ISO date, or blank), `publication_year` and `retrieval_date`;
- `locator` and a short verbatim `quote`.

Every curated quote is checked automatically against the archived original, ignoring whitespace.
In the 2026-11 snapshot, all 94 of 94 quotes are found.

Missing information stays missing. No milestone is inferred from another milestone. In
particular, an auction award does not imply permits, grid access or FID. Missing financing
evidence means *unknown*, not "not financed".

### Evidence levels (per project)

| Level | Meaning |
|---|---|
| `discovered` | Named only by GEM or the press |
| `existence_verified` | An official or developer record exists (for example a GENCO dataset) |
| `milestone_verified` | At least one milestone evidenced by an official or developer source |
| `cod_documented` | Commissioning evidenced by an official or developer source |

Press-reported milestones are kept and flagged `secondary_only`. They do not raise the evidence level.

## 3. Project database

- **Scope:**
  - all offshore wind;
  - onshore wind ≥ 10 MW;
  - utility solar ≥ 20 MW.

  Smaller capacity appears only in the small-scale solar accounting (§6).
- **Unit:** one row per project *phase*. `parent_project_id` is the GEM location ID, and the parent carries no capacity.
- **Matching:** GENCO records are merged into a GEM phase only on a unique strict match, or by a curated decision in `data/phase2/crosswalk.csv`, which records its basis. Ambiguous candidates are never auto-merged. The curated decision types are:

  | Decision | Effect |
  |---|---|
  | `match` | Record merged into the GEM phase |
  | `match_equity_share` | The stated MW is the GENCO's stake, not the project's capacity |
  | `match_phase_component` | The record is one phase of a larger GEM project |
  | `match_project_total` | The record spans several GEM phases |
  | `exclude_portfolio` | Nationwide portfolios of small installations go to the small-scale cohort |
  | `no_match_possible_duplicate` | Kept separate and reported (3 cases, up to 64 MW) |

  The curated crosswalk corrected one wrong automatic match: KOEN's Shinan solar phase 2 had been matched to a different developer's plant.
- **Status precedence** follows the latest evidence date. A later failure supersedes an earlier award; for example, Firefly's 2024 award is *contradicted* because the REC contract was never signed.
- **Stale sources:**
  - GENCO statuses are valid only as of their dataset reference dates (EWP 2023-06-30, KOEN 2022-12-31, KOMIPO 2025-08-30). Without newer evidence the status is `unknown_since_<date>`.
  - KOMIPO and KOEN dates fail a dataset-level quality check: every date falls in one year, and some completion dates precede construction. They are never used as milestones. See `genco_date_quality.csv`.

### Stage vocabulary (derived from milestones)

| Stage | Meaning | Evidence |
|---|---|---|
| 1 | Announced / early | Licence (발전사업허가) alone. **A licence is not a permit in Korea**: it is granted early, and many licensed projects never proceed. |
| 2 | Permitting | EIA or grid-connection steps |
| 3 | Permitted or awarded | Construction-plan approval, or an auction award |
| 4 | Financed / FID | Financing evidence |
| 5 | Under construction | Construction start |
| 6 | Operational | COD |

Terminal states are shelved, cancelled and retired. GEM statuses give a separate *tracker floor*
at the discovered level only.

## 4. Commissioning history and delivery timelines

`commissioning_history.csv` keeps every dated commissioning statement: original, announced,
revised and actual COD, partial operation and completion ceremonies. Each has its precision,
publication date and evidence ID.

- A delay is computed only when the original and actual dates are both documented to month precision.
- Status-as-of values (`operating_by`, `under_construction_as_of`) are not event dates and are excluded from durations.
- Cancelled and contradicted projects stay in all tables, so delivery statistics are not survivorship-biased.

## 5. Costs

`project_costs.csv` uses these cost types:
- `announced_budget`;
- `revised_budget`;
- `financial_close_cost`;
- `actual_expenditure`;
- `financing_commitment`;
- `independent_estimate`.

Each row records the currency, the price year as reported (blank when not stated), the scope as
worded in the source, and the evidence ID. Auction prices would go only in `auction_prices.csv`;
none were found, because round results do not publish awarded prices. Nothing is inferred.

## 6. Small-scale solar accounting

| Series | Basis | Definition |
|---|---|---|
| `irena_total` | IRENA | Total solar capacity |
| `named_utility_ge20mw` | Named projects | Operational named projects, by operation year |
| `unnamed_small_scale` | `residual` | IRENA total − named. This is *not* distributed solar. |
| `self_use_distributed` | `official_distributed` | KEA self-use (자가용) solar, 2015–2024 |
| `unreconciled_remainder` | `unreconciled` | Residual − KEA self-use, with its sign kept |

Prospective small-scale additions are **assumptions** derived from the observed residual:

| Scenario | Rule | MW/yr |
|---|---|---|
| Conservative | Minimum, 2021–2025 | 1,968 |
| Central | Median, 2021–2025 | 2,904 |
| Accelerated | Maximum, 2018–2025 | 3,619 |

## 7. IRENA 2025 reconciliation

| Technology | IRENA 2025 | Named operational | Investigation | Conclusion | Phase 3 suitability |
|---|---|---|---|---|---|
| Offshore wind | 246 MW | 321 MW (226 MW with commissioning evidence + 95 MW tracker-only) | INV-OFFSHORE-2025 | unresolved | unsuitable pending resolution |
| Onshore wind | 2,205 MW | 1,437 MW | — | — | suitable |
| Solar | 30,346 MW | 2,235 MW (≥ 20 MW) | INV-SOLAR-KEA-IRENA-2024 | unresolved | unsuitable pending resolution |

**INV-OFFSHORE-2025.** Two hypotheses:
- IRENA may lag on Jeonnam 1 (96 MW, commercial operation 2025-05-16), and attributes Jeju Hanlim to a different year than press reports do.
- GEM's 35 MW "Yeonggwang Wind offshore" record carries the local name of an onshore farm.

**INV-SOLAR-KEA-IRENA-2024.** KEA reports 32.0 GW against IRENA's 26.7 GW in 2024. KEA's
business-use figure alone (27.4 GW) is close to IRENA, which suggests that IRENA excludes
self-use; this is a hypothesis.

A material unresolved difference flags the affected outputs `unsuitable_pending_resolution`.
Material means more than 5% of IRENA 2025 capacity, or more than 100 MW. The flag is lifted only
by resolving the difference, or by an explicit entry in `config/phase2.yaml →
accepted_discrepancies` with a sensitivity treatment.

## 8. Conditional commissioning scenarios

Rules are in `config/phase2.yaml → scenarios`. Each runs under three evidence bases:

| Basis | Admissible evidence |
|---|---|
| `primary_verified` | Official or developer milestones |
| `incl_secondary_press` | Also press-reported milestones |
| `incl_tracker` | Also GEM status as a stage floor |

| Scenario | Includes projects with |
|---|---|
| Conservative | Construction start (stage ≥ 5) |
| Central | Award, construction-plan approval, FID or construction (stage ≥ 3) |
| Accelerated | Also EIA or licence (stage ≥ 2) |

How the commissioning year is set:
- If a target year is documented by an admissible source, it is used (`evidence_target_year`).
- Otherwise it is the anchor milestone year plus the lower, central or upper lead time (`scenario_lead_time_assumption`).
- Overdue targets move to 2026 and are flagged.
- Projects commissioning after 2035 go in a `post_horizon` bucket.

**Conservative is not a guaranteed minimum.** Scenarios are conditional statements, not forecasts.

## 9. Phase 3 inputs (`data/processed/phase2/2026-11/phase3_inputs/`)

| File | Contents |
|---|---|
| `historical_vs_prospective_rates.csv` | Observed IRENA annual additions, the 2018–2025 maximum and the 2021–2025 mean, against prospective additions by basis and scenario |
| `panel_technology_year.csv` | IRENA capacity and additions, Ember generation, indicative capacity factors, and official auction-round awarded MW, each flagged as observed |
| `capacity_layers.csv` | Separate `verified_operational`, `conditional_commissioning_scenarios` and `physical_constraints` layers (auction volumes, 2034 pre-reform Honam entry date, curtailment). There are no min/max columns. |
| `commissioning_windows.csv` | Per project, the accelerated, central and conservative commissioning years, with `cod_basis` and uncertainty flags |
| `uncertainty_register.csv` | Each parameter's low, central and high values, with evidence-vs-assumption labels |
| `generation_inputs/` | Capacity trajectories (starting from IRENA 2025); capacity factors (2018–2025 observed range); demand (11th Basic Plan 2023/2030/2038, plus a 2035 interpolation labelled as an assumption); curtailment (2025 observed) |

Every row carries the `phase3_suitability` flag for its technology.

## 10. Limitations

- **Coverage.** About 98% of offshore pipeline MW is known only at the `discovered` level, mostly from GEM. Only Sinan Wui and Yeonggwang Nakwol (755 MW) have primary-verified construction or financing milestones.
- **Onshore wind and utility solar.** These pipelines were not curated beyond GEM and the GENCO lists. Their verified-basis scenarios therefore add no capacity. This reflects missing curation, not evidence of no pipeline.
- **Award lists.** Project-level awards come from the press or developers. The government publishes only round totals. The 2025 H1 press-reported awards sum to 679 MW against the official 689 MW, and the 2022 round is 96 MW or 99 MW depending on the release.
- **Lead times.** These are assumptions. Too few Korean offshore projects have complete milestone histories: only Tamra (construction to COD about 2 years) and Jeonnam 1 (licence 2017 → construction 2023-03 → COD 2025-05-16) are documented.
- **Dependencies.** KEA table 2 and the KEA 2025 statistics (scheduled December 2026) are outstanding, so national completeness is not established.
- **Grid.** The Honam grid-constraint lifting (effective 2026-10-01) is officially announced, but its implementation is not independently verified. It is not applied to project timing; it is recorded in the uncertainty register.
- **Offshore Wind Special Act.** The 2026-03-26 implementation date is supported only by a press report of the ministry announcement (`secondary_only_pending_primary`). The amended text in force from 2026-09-18 is verified at law.go.kr.

## 11. Coverage, verification and double-counting audit (snapshot `2026-11-audit`)

The audit re-runs the Phase 2 build as a separate snapshot, `2026-11-audit`. The `2026-11`
baseline (commit `b6b67f8`) is preserved, and a check (`audit_baseline_2026_11_unchanged`)
compares its 32 output files with the hashes in `data/phase2/audit_baseline_hashes.csv`. Code:
`src/korea2035/phase2/audit.py`. Figures: `results/phase2/2026-11-audit/audit/audit_report.md`.

### 11.1 Inputs added by the audit
- **`data/phase2/discovery_records.csv`**: curated comparisons of 11 further data.go.kr datasets
  (KOSPO, KOWEPO, KOEN group, KHNP, Jeju wind list, Gangwon and Gyeongju licences) against the
  database. Each record is located in its archived dataset by published name (`#n` selects the
  n-th occurrence). Its capacity is re-checked against the file. Only located and
  capacity-matching records generate `structured:discovery` evidence.
- **`data/phase2/identity_decisions.csv`**: one row per decision (`duplicate`,
  `umbrella_programme`, `unresolved_group`, `partial_commissioning`), with a basis and the
  evidence IDs it cites. A check fails if any cited evidence ID is absent from the ledger.
- **`data/phase2/published_info_notes.csv`**: field statuses that cannot be derived from the ledger
  (for example, `publicly_available_not_yet_captured`).

### 11.2 Capacity concepts
Every record's stated capacity is placed in exactly one bucket. This is enforced by a check.

| Bucket | Meaning | Enters totals / scenarios? |
|---|---|---|
| `confirmed_mw` | Resolved unique asset phase (`asset_phase`, `asset_phase_partial`) | Yes |
| `excluded_mw` | Record demonstrably duplicating another (`duplicate`); joins the anchor's canonical group | No |
| `potential_mw` | Unresolved identity (`unresolved_member`) | No; only in `unresolved_identity_sensitivity` |
| `unallocated_mw` | Umbrella programme capacity not allocated to verified constituents | No; only in `umbrella_programmes` and the sensitivity table |

**Unresolved groups.**
- A group carries lower and upper bounds only where evidence supports them. Otherwise it is
  reported as `unresolved_unbounded_mw`.
- Bounds are never summed with confirmed MW into a "maximum".

**Umbrella programmes.**
- These are GEM aggregate records and official programme announcements: cluster zones and the
  Sinan 8.2 GW plan.
- Each is preserved with its source.
- Each candidate constituent's relationship is documented in `umbrella_relationships`. It is
  `candidate` where membership is not documented.

### 11.3 Partial commissioning
A partially commissioned project has three buckets that sum to its total:
- `operating_mw_2025_verified`: the documented minimum operating at 31 December 2025;
- `commissioned_after_2025_verified_mw`: dated evidence only;
- `commissioning_period_unresolved_mw`.

The operational view (used for the IRENA reconciliation and the solar accounting) carries only
the first bucket. The scenario view carries the other two. The unresolved part is flagged
`allocation_assumption:commissioning_period_unresolved_mw`, so the same MW is never in both the
2025 base and the additions.

`split_low` and `split_high` give the documented minimum and maximum operating MW at end-2025.

### 11.4 Reconciliation
- `adjustment_ledger.csv` lists every record of the baseline and the audit. Each row gives its
  canonical group, adjustment type, MW before and after, and the decision or evidence.
- `reconciliation_by_technology.csv` checks the identity at technology level:

  **baseline + Σ adjustments = audited confirmed MW**

- `reconciliation_by_group.csv` repeats the reconciliation at canonical-group level.

A balanced total does not prove the identities are correct. Unresolved overlaps remain listed
with their potential impact.

### 11.5 Solar boundary
KEA's definitions of business-use (사업용) and self-use (자가용) were not found in the KEA
documents checked. The boundary is therefore `unverified`:
- no named-project capacity is subtracted from any KEA cohort;
- the possible overlap is reported in `solar_cohort_boundary.csv`;
- the IRENA–KEA gap is kept unchanged.

### 11.6 Published-information audit
Material projects are:
- offshore projects with milestone evidence or tracker operation;
- pipeline projects of at least 100 MW at stage 2 or above;
- onshore and solar projects with milestone evidence.

Each material project gets a status for ten fields: `evidenced`, `conflicting`, `outdated`,
`searched_not_found`, `not_yet_searched`, or a curated note status. A field is
`searched_not_found` only for projects listed in `audit.searched_projects`. A field that was
never searched is never reported as absent.

### 11.7 Limits of the audit
- Discovery is limited to the sources in `source_search_log.csv`. Completeness of project
  discovery is **not** claimed.
- The following were not systematically searched:
  - Electricity Regulatory Commission licence decisions;
  - EIASS;
  - KEPCO project-level grid status;
  - DART;
  - the KWEIA list.

## 12. Phase 2B targeted evidence strengthening (snapshot `2026-11-2b`)

Phase 2B uses the project register's priorities to strengthen the evidence before Phase 3.
- **Code:** `src/korea2035/phase2/phase2b.py`.
- **Outputs:** `results/phase2/2026-11-2b/phase2b/`, which holds `phase2b_report.md` and `phase3_readiness.md`.
- **Protected snapshots:** `2026-11-audit` and its register are preserved. A check
  (`phase2b_previous_snapshots_unchanged`) compares them against `data/phase2/phase2b_baseline_hashes.csv`.

### 12.1 Evidence cutoff
- `snapshot.evidence_search_cutoff` (2026-11-10) is the actual date of the last search and retrieval.
- `data_freeze_date` (2026-11-30) is a future target, not a completed freeze.
- Every new source has its own publication date (`manual_sources.csv`) and retrieval date (source register `access_date`).
- A check fails if any new evidence is dated after the cutoff. Including later information needs an explicitly documented refresh.

### 12.2 Separate status dimensions
These are recorded as dated, sourced evidence fields:
- `development_status`: active, discontinued_reported, licence_returned, sale_sought, stalled, continuation_under_review, reinstated;
- `developer_withdrawal`: withdrawn, or partner_withdrawn;
- `development_stage_reported`;
- auction award or offtake: the existing `auction_award` milestone. A failed award is a negative milestone;
- financing: the `financing_fid` milestone, plus `financing_arranger_mandate` and `fid_target`.

**Rules:**
- A project becomes terminal, and is excluded from all standard scenarios, only through an explicit
  discontinuation, cancellation, abandonment, withdrawal or licence return.
- Statements from the press count, labelled `terminal_basis = secondary_press`.
- Only a later documented continuation clears the terminal state (`active`, `reinstated`, `sale_sought`).
- Neutral statements neither set nor clear it: partner exits, pauses, stalls, delays, "continuation under review".
- An invalidated award or REC contract only supersedes the award milestone. The project then loses its
  auction-backed eligibility, and its development status is assessed separately.
- `terminal_basis` reports the strongest class among the terminal statements in force (official > developer > press).
- A dated non-tracker statement of the current stage, made after the tracker status date, caps the tracker's
  stage floor. For example, "EIA in progress" caps a tracker "construction" status at stage 2.
- Excluded MW is reported in `excluded_discontinued_sensitivity.csv` together with the scenario MW it had in
  `2026-11-audit`.

### 12.3 Project verification and delivery verification
Both classifications are mutually exclusive per project, so MW aggregates without double counting.

**Project verification:**
- official or developer verified;
- corroborated secondary evidence;
- tracker-only;
- unresolved.

**Delivery verification** is the highest independently documented, non-contradicted step:
1. construction (or COD);
2. financing/FID;
3. auction award or signed offtake;
4. permitting and grid approvals (licence, EIA, grid connection, construction-plan approval, public-waters permit);
5. early-stage evidence only;
6. no sufficiently verified delivery milestone.

EPC contracts, joint-development agreements, financing-arranger mandates and FID targets are reported but do
not raise the category.

**Commissioning-year categories:**

| Category | Meaning |
|---|---|
| `actual_cod` | Verified COD |
| `documented_target_cod` | Non-tracker target |
| `tracker_target_cod` | GEM expected year |
| `model_assigned_year` | Lead-time assumption |

`scenario_evidence_breakdown.csv` gives all three classifications for each basis × scenario × technology. Each
group sums to the scenario total.

Scenario inclusion still follows the approved conditional rules. MW admitted only on an award or a licence is a
conditional allocation, not evidence of commissioning by 2035.

### 12.4 Revalidated identity decisions
`identity_decisions.csv` is versioned with `decision_status` and `supersedes`. Original rows are kept as
`superseded`, and only `active` rows apply.

Every active decision must cite at least one evidence ID; this is enforced when `phase2b.enabled`. The MW effect
of each revision is in `identity_revalidation.csv`.

### 12.5 Search log
`data/phase2/phase2b_search_log.csv` records, for every search:
- the question and query;
- the sources checked;
- the outcome (found / searched_not_found / conflicting / insufficient / restricted);
- the evidence IDs.

Sources refusing automated access (HTTP 403/400) are recorded as `restricted` and not used.
