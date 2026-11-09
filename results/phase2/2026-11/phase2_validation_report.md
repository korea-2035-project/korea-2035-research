# Phase 2 validation report — snapshot 2026-11

_Generated 2026-11-09T20:43:48+00:00 · git 2ead5d6490af100ca9aa68bc99cdcd5e0d6a372c+dirty · data-freeze target 2026-11-30 (future cut-off; every record carries its own retrieval and publication dates)_

## Readiness: **PARTIAL**

| Dimension | Status |
|---|---|
| Data acquisition (manual dependencies) | **PARTIAL** |
| Software / integrity checks | 14 pass · 3 warn · 0 fail |
| Phase 3 suitability by technology | offshore_wind: unsuitable_pending_resolution; onshore_wind: suitable; solar_utility: unsuitable_pending_resolution |

**Zero failed checks does not mean complete research-data coverage.** Coverage is reported separately below; national completeness is **not established** while dependencies are outstanding and while most pipeline capacity is known only from an independent tracker (GEM).

## 1. Dependencies

| dependency_id | dataset | status | status_date | notes |
|---|---|---|---|---|
| gem_wind | GEM Global Wind Power Tracker (Feb 2026) | received | 2026-11-09 | licence CC BY 4.0 verified in About sheet |
| gem_solar | GEM Global Solar Power Tracker (Feb 2026) | received | 2026-11-09 | licence CC BY 4.0 verified in About sheet |
| kea_table1 | KEA 2024 deployment statistics, table 1 (national/regional by year) | received | 2026-11-09 |  |
| kea_table2 | KEA 2024 deployment statistics, table 2 (detailed by sub-source) | outstanding |  |  |
| kea_table3 | KEA 2024 deployment statistics, table 3 (municipal) | received | 2026-11-09 |  |
| kea_summary_pdf | KEA 2024 deployment statistics summary PDF | received | 2026-11-09 |  |
| kea_2025_statistics | KEA 2025 deployment statistics (scheduled Dec 2026) | outstanding |  |  |

## 2. Coverage by technology (pipeline = not operational, not terminal)

| technology | projects_total | mw_total | pipeline_projects | pipeline_mw | pct_pipeline_mw_verified_status | pct_pipeline_mw_any_milestone_evidence | pct_pipeline_mw_documented_cod | pct_pipeline_mw_cost_evidence | pct_pipeline_mw_level_discovered | pct_pipeline_mw_level_existence_verified | pct_pipeline_mw_level_milestone_verified | pct_pipeline_mw_level_cod_documented |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| offshore_wind | 163 | 79,984.0 | 99 | 43,133.9 | 1.7 | 7.1 | 3.3 | 1.7 | 98.3 | 0.0 | 1.7 | 0.0 |
| onshore_wind | 147 | 6,904.0 | 81 | 4,443.7 | 0.0 | 0.0 | 0.0 | 0.0 | 97.2 | 2.8 | 0.0 | 0.0 |
| solar_utility | 67 | 7,582.5 | 21 | 3,305.0 | 0.0 | 0.0 | 0.0 | 0.0 | 99.1 | 0.9 | 0.0 | 0.0 |
| wind_unknown | 2 | 2,400.0 | 1 | 2,000.0 | 0.0 | 0.0 | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 | 0.0 |

## 3. Verified capacity by development stage

MW by stage (0 = no milestone evidence; 1 announced/licence, 2 permitting/EIA, 3 permitted or awarded, 4 financed/FID, 5 under construction, 6 operational). `mw_primary_verified`: official/developer milestones only; `mw_incl_press`: also press-reported milestones; `mw_tracker_floor_only`: projects with no milestone evidence, by GEM status (discovery level).

| technology | stage | mw_primary_verified | mw_incl_press | mw_tracker_floor_only |
|---|---|---|---|---|
| offshore_wind | 0 | 79,199.2 | 76,682.1 | 36,529.0 |
| offshore_wind | 1 | 0.0 | 0.0 | 8,873.0 |
| offshore_wind | 2 | 0.0 | 0.0 | 30,302.1 |
| offshore_wind | 3 | 0.0 | 2,321.0 | 0.0 |
| offshore_wind | 5 | 754.8 | 754.8 | 883.0 |
| offshore_wind | 6 | 30.0 | 226.1 | 95.0 |
| onshore_wind | 0 | 6,617.7 | 6,617.7 | 1,118.9 |
| onshore_wind | 1 | 0.0 | 0.0 | 126.0 |
| onshore_wind | 2 | 0.0 | 0.0 | 3,680.9 |
| onshore_wind | 5 | 0.0 | 0.0 | 541.7 |
| onshore_wind | 6 | 286.3 | 286.3 | 1,150.2 |
| solar_utility | 0 | 7,414.3 | 7,414.3 | 2,073.0 |
| solar_utility | 1 | 0.0 | 0.0 | 1,880.0 |
| solar_utility | 2 | 0.0 | 0.0 | 854.0 |
| solar_utility | 5 | 0.0 | 0.0 | 541.0 |
| solar_utility | 6 | 168.2 | 168.2 | 2,066.3 |
| wind_unknown | 0 | 2,400.0 | 2,400.0 | 400.0 |
| wind_unknown | 1 | 0.0 | 0.0 | 2,000.0 |

## 4. Project delivery evidence matrix (offshore wind, projects with any milestone evidence)

| project_name | technology | capacity_mw | evidence_level | status_summary | permitting | grid_access | offtake_award | financing_fid | construction_status | commissioning |
|---|---|---|---|---|---|---|---|---|---|---|
| Jeju Hanlim wind farm | offshore_wind | 100.1 | existence_verified | operational_verified | not found | not found | not found | not found | not found | evidenced [secondary_only] (cod 2025-12, M-HL-1) |
| Handong Pyongdae Offshore wind farm | offshore_wind | 105.0 | discovered | stage_3_evidenced | not found | not found | evidenced [secondary_only] (auction_award 2025-09-01, M-A25-2) | not found | not found | not found |
| Taean wind farm | offshore_wind | 504.0 | discovered | stage_3_evidenced | not found | not found | evidenced [secondary_only] (auction_award 2024-12-19, M-A24-3) | not found | not found | not found |
| Anma-Do Offshore wind farm [phase 1] | offshore_wind | 226.0 | discovered | stage_3_evidenced | not found | not found | evidenced [secondary_only] (auction_award 2024-12-19, M-A24-1) | not found | not found | not found |
| Anma-Do Offshore wind farm [phase 2] | offshore_wind | 306.0 | discovered | stage_3_evidenced | not found | not found | evidenced [secondary_only] (auction_award 2024-12-19, M-A24-2) | not found | not found | not found |
| Tamra Offshore wind farm | offshore_wind | 30.0 | cod_documented | operational_verified | not found | not found | not found | not found | evidenced [secondary_only] (construction_start 2016-04, M-TM-3) | evidenced (cod 2018-07-18, M-TM-1) |
| Aphae wind farm [phase 1] | offshore_wind | 84.0 | discovered | stage_3_evidenced | not found | not found | evidenced [secondary_only] (auction_award 2025-09-01, M-A25-4) | not found | not found | not found |
| Dadaepo wind farm | offshore_wind | 96.0 | discovered | stage_3_evidenced | not found | not found | evidenced [secondary_only] (auction_award 2025-09-01, M-A25-3) | not found | not found | not found |
| Sinan Wui wind farm | offshore_wind | 390.0 | milestone_verified | stage_5_evidenced | not found | not found | evidenced [secondary_only] (auction_award 2023-12-20, M-SW-8) | evidenced (financing_fid 2026-07-15, M-SW-3) | evidenced (construction_start 2026-07-16, M-SW-1) | not found |
| Southwest Offshore wind farm [phase 2] | offshore_wind | 400.0 | discovered | stage_3_evidenced | not found | not found | evidenced [secondary_only] (auction_award 2025-09-01, M-A25-1) | not found | not found | not found |
| Jeonnam (SK E&C) wind farm [phase 1] | offshore_wind | 96.0 | discovered | operational_verified | evidenced [secondary_only] (construction_plan_approval 2022, M-JN-4) | not found | not found | not found | evidenced [secondary_only] (construction_start 2023-03, M-JN-2) | evidenced [secondary_only] (cod 2025-05-16, M-JN-1) |
| Firefly (Bandibuli) floating offshore wind farm | offshore_wind | 750.0 | discovered | tracker_stage_2 | not found | not found | contradicted (2026-01-08, M-FF-1) | not found | not found | not found |
| Yeonggwang Nakwol offshore wind power generation project | offshore_wind | 364.8 | milestone_verified | stage_5_evidenced | not found | not found | not found | not found | evidenced (construction_start 2026-07-15, M-NW-1) | not found |
| Yeonggwang Yawol Offshore wind farm | offshore_wind | 104.0 | discovered | stage_3_evidenced | not found | not found | evidenced [secondary_only] (auction_award 2024-12-19, M-A24-4) | not found | not found | not found |
| Yeosu Geum Odo Offshore wind farm | offshore_wind | 152.0 | discovered | stage_3_evidenced | not found | not found | evidenced [secondary_only] (auction_award 2026-06-30, M-A26-1) | not found | not found | not found |
| Yeonggwang Hanbit offshore wind farm | offshore_wind | 344.0 | discovered | stage_3_evidenced | not found | not found | evidenced [secondary_only] (auction_award 2026-06-30, M-A26-3) | not found | not found | not found |

Full matrix for all material projects: `project_delivery_evidence_matrix.csv` (cells: evidenced / contradicted / not publicly available / not found).

## 5. Documented delivery timelines

| project_key | project_name | technology | capacity_mw | status | first_licence | first_auction_award | first_construction_start | first_financing_fid | first_cod | years_licence_to_cod | years_construction_to_cod | years_award_to_construction | original_cod | delay_years_vs_original | note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G100000811014 | Dangjin 1 Ash Treatment Facility solar farm | solar_utility | 25.0 | operational_verified |  |  |  |  | 2020-07 |  |  |  |  |  | delay computed only with month-precision original and actual dates |
| G100000811020 | Haechang Bay Floating Solar Power Plant [phase 1] | solar_utility | 49.0 | operational_verified |  |  |  |  | 2023-03 |  |  |  |  |  | delay computed only with month-precision original and actual dates |
| G100000811021 | Haechang Bay Floating Solar Power Plant [phase 2] | solar_utility | 50.0 | operational_verified |  |  |  |  | 2023-03 |  |  |  |  |  | delay computed only with month-precision original and actual dates |
| G100000900858 | Jeju Hanlim wind farm | offshore_wind | 100.1 | operational_verified |  |  |  |  | 2025-12 |  |  |  |  |  | delay computed only with month-precision original and actual dates |
| G100000900970 | Handong Pyongdae Offshore wind farm | offshore_wind | 105.0 | stage_3_evidenced |  | 2025-09-01 |  |  |  |  |  |  |  |  | delay computed only with month-precision original and actual dates |
| G100000900973 | Taean wind farm | offshore_wind | 504.0 | stage_3_evidenced |  | 2024-12-19 |  |  |  |  |  |  |  |  | delay computed only with month-precision original and actual dates |
| G100000900975 | Anma-Do Offshore wind farm [phase 1] | offshore_wind | 226.0 | stage_3_evidenced |  | 2024-12-19 |  |  |  |  |  |  |  |  | delay computed only with month-precision original and actual dates |
| G100000900976 | Anma-Do Offshore wind farm [phase 2] | offshore_wind | 306.0 | stage_3_evidenced |  | 2024-12-19 |  |  |  |  |  |  |  |  | delay computed only with month-precision original and actual dates |
| G100000900979 | Tamra Offshore wind farm | offshore_wind | 30.0 | operational_verified |  |  | 2016-04 |  |  |  |  |  | 2017-09 |  | delay computed only with month-precision original and actual dates |
| G100000901017 | Aphae wind farm [phase 1] | offshore_wind | 84.0 | stage_3_evidenced |  | 2025-09-01 |  |  |  |  |  |  |  |  | delay computed only with month-precision original and actual dates |
| G100000901019 | Dadaepo wind farm | offshore_wind | 96.0 | stage_3_evidenced |  | 2025-09-01 |  |  |  |  |  |  |  |  | delay computed only with month-precision original and actual dates |
| G100000901055 | Sinan Wui wind farm | offshore_wind | 390.0 | stage_5_evidenced |  | 2023-12-20 | 2026-07-16 | 2026-07-15 |  |  |  | 3.0 |  |  | delay computed only with month-precision original and actual dates |
| G100000901066 | Baeksu wind farm | onshore_wind | 40.0 | operational_verified |  |  |  |  | 2015-05 |  |  |  |  |  | delay computed only with month-precision original and actual dates |
| G100000901067 | Gyeongju wind farm [phase 1] | onshore_wind | 16.8 | operational_verified |  |  |  |  | 2012-01 |  |  |  |  |  | delay computed only with month-precision original and actual dates |
| G100000901068 | Gyeongju wind farm [phase 2] | onshore_wind | 20.7 | operational_verified |  |  |  |  | 2017-12 |  |  |  |  |  | delay computed only with month-precision original and actual dates |
| G100000901069 | Honam wind farm | onshore_wind | 20.0 | operational_verified |  |  |  |  | 2014-03 |  |  |  |  |  | delay computed only with month-precision original and actual dates |
| G100000901070 | Yeonggwang wind farm | onshore_wind | 79.6 | operational_verified |  |  |  |  | 2018-12 |  |  |  |  |  | delay computed only with month-precision original and actual dates |
| G100000901079 | Southwest Offshore wind farm [phase 2] | offshore_wind | 400.0 | stage_3_evidenced |  | 2025-09-01 |  |  |  |  |  |  |  |  | delay computed only with month-precision original and actual dates |
| G100000901113 | Jeonnam (SK E&C) wind farm [phase 1] | offshore_wind | 96.0 | operational_verified | 2017 |  | 2023-03 |  | 2025-05-16 | 8.0 | 2.0 |  |  |  | delay computed only with month-precision original and actual dates |
| G100000920935 | Firefly (Bandibuli) floating offshore wind farm | offshore_wind | 750.0 | tracker_stage_2 |  | 2024-12-19 |  |  |  |  |  |  |  |  | delay computed only with month-precision original and actual dates |
| G100000920955 | Yeonggwang Yawol Offshore wind farm | offshore_wind | 104.0 | stage_3_evidenced |  | 2024-12-19 |  |  |  |  |  |  |  |  | delay computed only with month-precision original and actual dates |
| G100000920962 | Yeosu Geum Odo Offshore wind farm | offshore_wind | 152.0 | stage_3_evidenced |  | 2026-06-30 |  |  |  |  |  |  |  |  | delay computed only with month-precision original and actual dates |
| G100001055596 | Yeonggwang Hanbit offshore wind farm | offshore_wind | 344.0 | stage_3_evidenced |  | 2026-06-30 |  |  |  |  |  |  |  |  | delay computed only with month-precision original and actual dates |
| GENCO:datagokr_ewp_renewables:row102 | 부산신호태양광 | solar_utility | 20.0 | operational_verified |  |  |  |  | 2013-03 |  |  |  |  |  | delay computed only with month-precision original and actual dates |
| GENCO:datagokr_ewp_renewables:row104 | 신안자라리태양광 | solar_utility | 24.2 | operational_verified |  |  |  |  | 2020-12 |  |  |  |  |  | delay computed only with month-precision original and actual dates |
| GENCO:datagokr_ewp_renewables:row112 | 태백가덕산풍력 1단계 | onshore_wind | 43.2 | operational_verified |  |  |  |  | 2020-11 |  |  |  |  |  | delay computed only with month-precision original and actual dates |
| GENCO:datagokr_ewp_renewables:row113 | 태백가덕산풍력 2단계 | onshore_wind | 21.0 | operational_verified |  |  |  |  | 2022-12 |  |  |  |  |  | delay computed only with month-precision original and actual dates |
| GENCO:datagokr_jejuenergy_plants:row1 | 동복북촌풍력발전단지 | onshore_wind | 30.0 | operational_verified |  |  |  |  | 2015 |  |  |  |  |  | delay computed only with month-precision original and actual dates |
| GENCO:datagokr_jejuenergy_plants:row2 | 가시리풍력발전단지 | onshore_wind | 15.0 | operational_verified |  |  |  |  | 2012 |  |  |  |  |  | delay computed only with month-precision original and actual dates |

## 6. Cost evidence (no inference; auction prices kept separately)

| project_key | cost_type | amount | currency | cost_scope | publication_date | source_class | evidence_id |
|---|---|---|---|---|---|---|---|
| G100000901055 | announced_budget | 3400000000000 | KRW | total project cost (총사업비) | 2026-07-16 | primary_official | M-SW-4 |
| G100000901055 | financing_commitment | 2890000000000 | KRW | debt (대출) | 2026-07-16 | primary_official | M-SW-5 |
| G100000901055 | financing_commitment | 510000000000 | KRW | equity (자기자본) | 2026-07-16 | primary_official | M-SW-6 |
| G100000920953 | announced_budget | 2300000000000 | KRW | total project cost (총사업비) | 2026-10-01 | secondary_press | M-NW-5 |
| G100000900858 | announced_budget | 630300000000 | KRW | total project cost (총사업비) | 2025-11-13 | secondary_press | M-HL-4 |
| G100000900979 | actual_expenditure | 165000000000 | KRW | investment (투자액), basis not stated | 2018-07-19 | primary_official | M-TM-2 |
| G100000900856 | actual_expenditure | 371800000000 | KRW | project cost (사업비) invested | 2020-10-25 | secondary_press | M-SWD-1 |

## 7. Auction rounds (official) vs. project-level awards found

| award_year | projects_with_award_evidence | their_db_capacity_mw | official_round_figures |
|---|---|---|---|
| 2023 | 1 | 390.0 | ROUND:2023:offshore_awarded_mw=1431 |
| 2024 | 5 | 1,890.0 | ROUND:2024:offshore_fixed_awarded_mw=1136; ROUND:2024:offshore_floating_awarded_mw=750 |
| 2025 | 4 | 685.0 | ROUND:2025H1:offshore_fixed_public_awarded_mw=689; ROUND:2025H1:offshore_fixed_general_awarded_mw=0 |
| 2026 | 2 | 496.0 | ROUND:2026H1:offshore_total_awarded_mw=1786; ROUND:2026H1:offshore_fixed_public_awarded_mw=160; ROUND:2026H1:offshore_fixed_general_awarded_mw=1094; ROUND:2026H1:offshore_floating_awarded_mw=532 |

## 8. IRENA 2025 reconciliation and investigations

| technology | irena_2025_mw | named_operational_verified_mw | named_operational_tracker_only_mw | named_operational_total_mw | residual_irena_minus_named_mw | negative_residual | materiality_threshold_mw | investigations | conclusions | unexplained_gap_mw | phase3_suitability |
|---|---|---|---|---|---|---|---|---|---|---|---|
| offshore_wind | 246.0 | 226.1 | 95.0 | 321.1 | -75.1 | True | 12.3 | INV-OFFSHORE-2025 | unresolved | 75.1 | unsuitable_pending_resolution |
| onshore_wind | 2,204.6 | 286.3 | 1,150.2 | 1,436.5 | 768.1 | False | 100.0 |  |  | 0.0 | suitable |
| solar_utility | 30,346.4 | 168.2 | 2,066.3 | 2,234.5 | 28,111.9 | False | 100.0 | INV-SOLAR-KEA-IRENA-2024 | unresolved | 5,323.0 | unsuitable_pending_resolution |

| investigation_id | technology | issue | conclusion |
|---|---|---|---|
| INV-OFFSHORE-2025 | offshore_wind | Named operational offshore capacity (incl. tracker-only records) exceeds IRENA 2025 offshore capacity (246 MW) | unresolved |
| INV-SOLAR-KEA-IRENA-2024 | solar_utility | KEA 2024 cumulative solar (32,003 MW) exceeds IRENA 2024 solar (26,680 MW) by 5.3 GW | unresolved |

## 9. Conditional commissioning scenarios — cumulative capacity 2035 (MW)

Scenarios are conditional on the stated rules; **conservative is not a guaranteed minimum**. Evidence bases: `primary_verified` (official/developer milestones), `incl_secondary_press`, `incl_tracker` (adds GEM statuses).

| evidence_basis | scenario | offshore_wind | onshore_wind | solar_utility |
|---|---|---|---|---|
| incl_secondary_press | accelerated | 3,322 | 2,205 | 66,537 |
| incl_secondary_press | central | 3,322 | 2,205 | 59,388 |
| incl_secondary_press | conservative | 1,001 | 2,205 | 50,026 |
| incl_tracker | accelerated | 34,507 | 6,427 | 67,932 |
| incl_tracker | central | 4,205 | 2,746 | 59,929 |
| incl_tracker | conservative | 1,884 | 2,746 | 50,567 |
| primary_verified | accelerated | 1,001 | 2,205 | 66,537 |
| primary_verified | central | 1,001 | 2,205 | 59,388 |
| primary_verified | conservative | 1,001 | 2,205 | 50,026 |

## 10. Integrity checks

| Check | Status | Detail |
|---|---|---|
| ledger_structure | PASS | evidence ids unique; kinds, classes, dates valid; all sources archived |
| curated_quotes_found_in_archived_originals | PASS | 94 curated rows; 94 quotes found verbatim; problems: none |
| unique_project_ids | PASS | 379 project phases |
| every_capacity_has_evidence | PASS | 0 capacities without evidence id |
| dedup_review_queue_resolved | PASS | 0 unresolved candidate matches |
| possible_duplicates_flagged | WARN | 3 unmerged possible duplicates (kept separate; see possible_duplicates.csv) |
| negative_residual_investigated | PASS | all negative residuals have investigation records |
| no_confirmed_double_counting | PASS | no investigation concluded double_counting |
| material_discrepancies_resolved | WARN | unsuitable pending resolution: ['offshore_wind', 'solar_utility'] |
| scenario_monotonicity | PASS | conservative ⊆ central ⊆ accelerated for every evidence basis |
| no_commissioning_before_milestone_dates | PASS | none |
| terminal_projects_excluded | PASS | no terminal project in any scenario |
| assumptions_have_basis | PASS | lead times and small-scale rates carry a stated basis |
| unusable_genco_dates_not_used_as_milestones | PASS | 0 rows |
| phase2_raw_hashes | PASS | 40 originals; mismatches: none |
| phase1_outputs_unchanged | PASS | 22 Phase 1 outputs checked; changed: none |
| manual_dependencies | WARN | outstanding: ['kea_table2', 'kea_2025_statistics'] |

## 11. Limitations

- Project-level awards for 2023–2026 come mainly from press and developer reports; the government publishes round totals only (secondary-reported 2025 H1 awards sum to 679 MW vs the official 689 MW).
- Licence, EIA, grid-connection and financing milestones are rarely public; their absence is recorded as `not found`, never as a negative fact.
- Onshore wind and utility solar pipelines rely on GEM (discovery level) and stale GENCO lists (EWP 2023-06-30, KOEN 2022-12-31); KOMIPO and KOEN dates failed the date-quality check and are not used.
- Lead times are stated assumptions (too few completed Korean offshore projects with full milestone histories).
- KEA 2025 statistics (Dec 2026) and 2026 H2 auction results are outside the 2026-11 snapshot; a separate refresh snapshot will add them.
