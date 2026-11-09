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
