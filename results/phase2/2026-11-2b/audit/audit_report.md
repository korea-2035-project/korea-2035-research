# Coverage, verification and double-counting audit — snapshot 2026-11-2b

_Baseline: snapshot `2026-11` (commit b6b67f8), preserved unchanged. Generated 2026-11-10T10:56:32+00:00 · git fa45f85d469657dd718608bdf4b453fbbcaa566c+dirty_

## Three capacity concepts (how each is calculated)

| Concept | Definition | MW (all technologies, all statuses) |
|---|---|---|
| **(1) Confirmed non-overlapping capacity** | Sum of `confirmed_mw` over records with role `asset_phase` or `asset_phase_partial`: every identifiable physical phase counted once; duplicates, umbrella programmes and unresolved members contribute 0 | 85,920.7 |
| **(2) Unresolved potential capacity** | Identity groups that may or may not be additional. Bounded ranges are given only where evidence supports them; otherwise MW is reported as unbounded. Never added to (1) | bounded -8.0 to 135.4; unbounded 1,800.0 |
| Excluded duplicates | Records demonstrably the same asset as another record | 105.2 |
| Unallocated umbrella capacity (GEM records) | Programme MW not allocated to verified constituents; not projects, not future capacity | 9,200.0 |
| **(3) Scenario-eligible capacity** | Subset of (1) admitted by each scenario rule and evidence basis (pipeline only; partial projects contribute only their non-operational MW, labelled `allocation_assumption`) | see §8 |

**A balanced reconciliation total does not prove that identities are correct.** Unresolved overlaps are preserved in §3.

## 1. Project count and MW before and after (same scope and status definitions)

Scope: all offshore wind, onshore wind ≥ 10 MW, utility solar ≥ 20 MW. Status: `operational_2025` (verified or tracker), `terminal` (official or tracker cancellation/shelving), `status_unknown` (status last known from a dated list, e.g. `unknown_since_2019-09-30`), `pipeline` (other).

| technology | status | baseline_records | baseline_mw | audited_unique_records | confirmed_mw | potential_mw | excluded_duplicate_mw | unallocated_umbrella_mw |
|---|---|---|---|---|---|---|---|---|
| offshore_wind | operational_2025 | 5.0 | 321.1 | 4 | 286.1 | 0.0 | 35.0 | 0.0 |
| offshore_wind | pipeline | 99.0 | 43,133.9 | 95 | 40,883.9 | 0.0 | 0.0 | 0.0 |
| offshore_wind | status_unknown | 0.0 | 0.0 | 0 | 0.0 | 200.0 | 0.0 | 0.0 |
| offshore_wind | terminal | 59.0 | 36,529.0 | 59 | 27,979.0 | 1,600.0 | 0.0 | 9,200.0 |
| onshore_wind | operational_2025 | 46.0 | 1,436.5 | 48 | 1,525.6 | 0.0 | 25.0 | 0.0 |
| onshore_wind | pipeline | 75.0 | 4,320.6 | 73 | 4,170.4 | 90.0 | 0.0 | 0.0 |
| onshore_wind | status_unknown | 6.0 | 123.1 | 6 | 159.6 | 19.8 | 21.0 | 0.0 |
| onshore_wind | terminal | 20.0 | 1,023.8 | 20 | 1,024.8 | 0.0 | 0.0 | 0.0 |
| solar_utility | operational_2025 | 28.0 | 2,234.5 | 27 | 2,210.3 | 0.0 | 24.2 | 0.0 |
| solar_utility | pipeline | 20.0 | 3,275.0 | 18 | 3,183.0 | 92.0 | 0.0 | 0.0 |
| solar_utility | status_unknown | 1.0 | 30.0 | 2 | 55.0 | 0.0 | 0.0 | 0.0 |
| solar_utility | terminal | 18.0 | 2,043.0 | 18 | 2,043.0 | 0.0 | 0.0 | 0.0 |
| wind_unknown | pipeline | 1.0 | 2,000.0 | 1 | 2,000.0 | 0.0 | 0.0 | 0.0 |
| wind_unknown | terminal | 1.0 | 400.0 | 1 | 400.0 | 0.0 | 0.0 | 0.0 |

Totals: baseline 379 records / 96,870.5 MW → confirmed unique 372 records / 85,920.7 MW.

### Reconciliation by technology (baseline + adjustments = audited confirmed)

| technology | baseline_mw | unchanged | capacity_revision | duplicate_removed | umbrella_to_unallocated | unresolved_to_potential | new_project | new_record_unresolved_member | audited_confirmed_mw | identity_check | group_level_agrees |
|---|---|---|---|---|---|---|---|---|---|---|---|
| offshore_wind | 79,984.0 | 0.0 | 0.0 | -35.0 | -9,200.0 | -1,600.0 | 0.0 | 0.0 | 69,149.0 | True | True |
| onshore_wind | 6,904.0 | 0.0 | 0.7 | -46.0 | 0.0 | -109.8 | 131.5 | 0.0 | 6,880.4 | True | True |
| solar_utility | 7,582.5 | 0.0 | 0.0 | -24.2 | 0.0 | -92.0 | 25.0 | 0.0 | 7,491.3 | True | True |
| wind_unknown | 2,400.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 2,400.0 | True | True |

Every adjustment has a row in `adjustment_ledger.csv` (canonical group, source record, decision/evidence id, MW before/after, effect). `reconciliation_by_group.csv` reproduces the same totals at canonical-group level.

## 2. Capacity removed as confirmed duplicates or overlapping records

| project_key | project_name | technology | excluded_mw | anchor_key | decision_id | basis |
|---|---|---|---|---|---|---|
| G100000900971 | Jeju Special Self-Governing Province Wind Power Project | onshore_wind | 15.0 | GENCO:datagokr_jejuenergy_plants:row2 | ID-DUP-06 | GEM 'Jeju Special Self-Governing Province Wind Power Project' 15 MW (2010): the official Jeju list contains no further 15 MW farm; the provincial 15 MW Gasi-ri farm (Jeju Energy, 2012) is already counted |
| G100000901102 | Gasiri wind farm [phase 1] | onshore_wind | 10.0 | GENCO:datagokr_jejuenergy_plants:row2 | ID-DUP-05 | GEM 'Gasiri wind farm' phase 1 10 MW (exact coordinates Gasi-ri): the official Jeju list contains only two Gasi-ri farms (15 + 30 MW), both matched to other records |
| G100000927757 | Yeonggwang Wind offshore wind farm | offshore_wind | 35.0 | G100000901066 | ID-DUP-04 | GEM 'Yeonggwang Wind offshore wind farm' 35 MW carries local name 영광백수풍력발전 - the name of EWP's onshore Baeksu farm (40 MW, matched to GEM Baeksu); GENCO lists contain a single Baeksu farm |
| GENCO:datagokr_ewp_renewables:row104 | 신안자라리태양광 | solar_utility | 24.2 | G100000801791 | ID-DUP-03-R1 | Phase 2B revalidation with direct record evidence: GEM 'Zara solar farm' (other names Jarado/Zarado = 자라도) at 34.693N 126.190E, i.e. Jarado island in Anjwa-myeon, 24 MW (MWp/dc), start 2020; EWP '신안자라리태양광' located 전남 신안군 안좌면, 24.2 MW, COD 2020-12. Same island, name, capacity (within 1%) and year; no second Jarado plant of this size found -> duplicate retained. Shinan county pledge document listing Jarado 24 MW could not be archived (HTTP 400) |
| GENCO:datagokr_komipo_renewables:row39 | 제주 상명풍력 | onshore_wind | 21.0 | G100000901074 | ID-DUP-01 | KOMIPO '제주 상명풍력' 21 MW is the same asset as GEM 'Jeju Sangmyung Wind Power' 21 MW (Hallim-eup); the official Jeju list has a single 21 MW Sangmyeong farm |

Total duplicate MW excluded: **105.2 MW**. Umbrella programme records moved to unallocated: **9,200.0 MW** (§3).

## 3. Capacity with unresolved identity

| group_id | relation | anchor_key | unresolved_record_keys | unresolved_record_mw | potential_additional_low_mw | potential_additional_high_mw | bounded | basis |
|---|---|---|---|---|---|---|---|---|
| UG-SEOKMUN | same_asset_possible | G100000801554 | G100000801554/G100000834875 | 92.0 | 0.0 | 8.0 | True | GEM Seokmun Lake 72 MW and Seokmunho 20 MW may overlap; KOMIPO lists one Seokmun Lake project of 80 MW (2019) -> additional MW from the 20 MW record bounded at 80-72 = 8 MW |
| UG-GANGWON-REPOWER | repowering_possible | G100000901211 | G100000927542 | 90.0 | -8.0 | 90.0 | True | GEM 'Gangwon Wind Power' 90 MW is the repowering of the 98 MW Gangwon wind farm (financing for '강원풍력발전 리파워링' 2024-06-21); capacity retired by the repowering not verified -> net addition between 90-98 and 90 MW |
| UG-JEJU-DAEJEONG | same_asset_possible | G100000901087 | NEW:kowepo_jeju_offshore | 200.0 |  |  | False | KOWEPO 'Jeju offshore' 200 MW (2019 list) vs GEM 'Jeju Daejong wind farm' 104 MW (cancelled): KOWEPO's Jeju offshore project (Daejeong) relationship unresolved -> unbounded |
| UG-SOLASEADO | component_unverified | G100000834884 | (virtual: stated in evidence) |  | 0.0 | 17.6 | True | KOSPO Solaseado total 98 MW exceeds GEM zones A+C+D (80.4 MW) by 17.6 MW; the remaining zone is below the named threshold and its existence as a separate GEM record is not established |
| UG-YAKSU | same_asset_possible | G100000901218 | GENCO:datagokr_komipo_renewables:row57 | 19.8 | 0.0 | 19.8 | True | Phase 2B revalidation: no source identifies KOMIPO '영광약수풍력' 19.8 MW (Yeonggwang) with GEM 'Yaksoo wind farm' 20 MW (2016). GEM coordinates (34.89N 126.94E) lie outside Yeonggwang county, KOMIPO lists construction/COD dates in 2025 (date-quality unusable), and the only 'Yeonggwang Yaksu' project found is a separate 4.3 MW offshore unit -> duplicate decision withdrawn; same asset or distinct asset both possible -> additional MW bounded 0-19.8 |
| UG-JEONBUK-SW | same_asset_possible | G100000901080 | G100000901060 | 1,600.0 |  |  | False | Phase 2B revalidation: GEM places Gunsan ph2 (1,600 MW, shelved - inferred) ~5 km from Southwest ph3 (2,000 MW); the current Gunsan municipal offshore programme is sited near Eocheongdo and was designated a 1.02 GW cluster in March 2026 (M-2B-ID-GUNSAN-1), which conflicts with the GEM coordinates. Whether the GEM record is that programme (then distinct from Southwest, with a stale status) or an older plan in the Southwest area is not documented -> remains unresolved and unbounded |

### Umbrella programmes (preserved; residual never treated as projects or future capacity)

| programme_id | source | programme_mw | verified_constituent_mw | unallocated_mw | basis |
|---|---|---|---|---|---|
| UMB-SINAN-8.2GW | GEM record(s) G100000920926 | 8,200.0 | 0.0 | 8,200.0 | GEM 'Sinan Offshore wind complex' 8,200 MW is the 2021 Sinan 8.2 GW programme (multiple developers: KEPCO, SK E&S, Hanwha...); no constituent list archived -> all 8,200 MW unallocated programme capacity |
| UMB-SAEMANGEUM-1GW | GEM record(s) G100000901108/G100000901109 | 1,000.0 | 0.0 | 1,000.0 | Phase 2B revalidation: the 2018 government Saemangeum renewable-energy vision announced a 1 GW offshore wind complex outside the Saemangeum seawall with the operator still to be selected (M-2B-ID-SAEM-1); GEM 'Saemangeum 1 Gw wind farm' (600 + 400 MW, owner SDIA, shelved) matches this area-wide programme and lists no constituent projects -> umbrella programme retained; unallocated capacity |
| POLICY:sinan_8.2gw_programme | press_newsis_20210205_sinan82 | 8,200.0 | 0.0 | 8,200.0 | programme announcement; constituents not listed -> not added to any total |
| POLICY:shinan_cluster_zone | motie_pr_20250422_shinan_cluster | 3,200.0 | 0.0 | 3,200.0 | programme announcement; constituents not listed -> not added to any total |
| POLICY:jeonbuk_cluster_zone | motie_pr_20250212_jeonbuk_cluster | 1,400.0 | 0.0 | 1,400.0 | programme announcement; constituents not listed -> not added to any total |

Candidate constituents (location/name only, membership not documented): 65 records in `umbrella_relationships.csv`.

### Unresolved-identity sensitivity (the only table combining confirmed and unresolved MW)

| technology | confirmed_pipeline_mw | unresolved_bounded_low_mw | unresolved_bounded_high_mw | unresolved_unbounded_mw | unresolved_unbounded_groups | unallocated_umbrella_mw_gem_records | note |
|---|---|---|---|---|---|---|---|
| offshore_wind | 40,878.2 | 0.0 | 0.0 | 1,800.0 | UG-JEJU-DAEJEONG/UG-JEONBUK-SW | 9,200.0 | never added to confirmed pipeline or any scenario; bounded ranges only where evidence supports them |
| onshore_wind | 4,330.0 | -8.0 | 109.8 | 0.0 |  | 0.0 | never added to confirmed pipeline or any scenario; bounded ranges only where evidence supports them |
| solar_utility | 3,238.0 | 0.0 | 25.6 | 0.0 |  | 0.0 | never added to confirmed pipeline or any scenario; bounded ranges only where evidence supports them |
| wind_unknown | 2,000.0 | 0.0 | 0.0 | 0.0 |  | 0.0 | never added to confirmed pipeline or any scenario; bounded ranges only where evidence supports them |

## 4. Newly identified, independently verified projects

| project_key | project_name | technology | capacity_mw | evidence_level | status_summary |
|---|---|---|---|---|---|
| NEW:jangheung_wind | 장흥풍력 | onshore_wind | 18.0 | cod_documented | operational_verified |
| NEW:jeju_gimnyeong_11mw | 김녕○○ | onshore_wind | 11.0 | cod_documented | operational_verified |
| NEW:jeju_sumang_25mw | 수망○○ | onshore_wind | 25.2 | cod_documented | operational_verified |
| NEW:namjeong_floating_solar | 남정수상태양광 | solar_utility | 25.0 | existence_verified | unknown_since_2019-09-30 |
| NEW:suncheon_barangsan_wind | 순천바랑산풍력 | onshore_wind | 60.0 | existence_verified | unknown_since_2019-09-30 |
| NEW:wando_sinji_wind | 완도신지풍력 | onshore_wind | 17.3 | existence_verified | unknown_since_2019-09-30 |

New confirmed capacity: **156.5 MW** in 6 records. All come from primary official datasets (GENCO lists, official Jeju wind list); some are outdated (2019 GENCO list) and carry `unknown_since_2019-09-30` status.

## 5. Operational 2025 versus additional 2026–2035 capacity

| technology | irena_2025_mw | named_operational_2025_verified_mw | named_operational_2025_tracker_only_mw | add_2026_2035_primary_verified_conservative_mw | add_2026_2035_primary_verified_central_mw | add_2026_2035_primary_verified_accelerated_mw | add_2026_2035_incl_secondary_press_conservative_mw | add_2026_2035_incl_secondary_press_central_mw | add_2026_2035_incl_secondary_press_accelerated_mw | add_2026_2035_incl_tracker_conservative_mw | add_2026_2035_incl_tracker_central_mw | add_2026_2035_incl_tracker_accelerated_mw |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| offshore_wind | 246.0 | 291.8 | 0.0 | 749.1 | 749.1 | 1,874.1 | 749.1 | 5,001.1 | 7,949.1 | 1,109.1 | 5,361.1 | 32,509.2 |
| onshore_wind | 2,204.6 | 746.4 | 779.2 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 391.5 | 391.5 | 4,072.4 |
| solar_utility | 30,346.4 | 224.4 | 1,985.9 | 19,679.8 | 29,041.2 | 36,191.1 | 19,679.8 | 29,041.2 | 36,191.1 | 20,128.8 | 29,490.2 | 37,494.1 |

Partial commissioning (three buckets summing to the project total):

| project_key | total_mw | operating_mw_2025_verified | commissioned_after_2025_verified_mw | commissioning_period_unresolved_mw | split_low_operating_2025_mw | split_high_operating_2025_mw | flag | evidence_ids | basis |
|---|---|---|---|---|---|---|---|---|---|
| G100000920953 | 364.8 | 5.7 | 0.0 | 359.1 | 5.7 | 39.9 | capacity_split_unresolved | M-AUD-NW-1/M-AUD-NW-2/M-NW-2 | Nakwol: unit 1 (5.7 MW) in commercial operation from 2025-12-02; 7 units (39.9 MW) installed by end-Nov 2025 with commercial status unverified; 45 units in trial operation (Oct 2026) is not verified commissioning |

Nakwol: unit 1 (5.7 MW) in commercial operation from 2025-12-02 is the only verified end-2025 operating capacity; 7 units (39.9 MW) were installed by end-November 2025 with commercial status unverified (sensitivity `split_high`); 45 units in trial operation in October 2026 are not verified commissioning. The remaining 359.1 MW is `commissioning_period_unresolved`; scenarios place it only as a labelled allocation assumption and never in the 2025 base.

## 6. Published project information recovered and still missing (material projects)

| field | not_yet_searched | searched_not_found | evidenced | publicly_available_not_yet_captured | unresolved | outdated |
|---|---|---|---|---|---|---|
| commissioning_dates | 70 | 46 | 7.0 | 0.0 | 0.0 | 0.0 |
| licence | 70 | 48 | 5.0 | 0.0 | 0.0 | 0.0 |
| eia | 70 | 53 | 0.0 | 0.0 | 0.0 | 0.0 |
| grid_connection | 70 | 53 | 0.0 | 0.0 | 0.0 | 0.0 |
| auction_award_offtake | 70 | 35 | 18.0 | 0.0 | 0.0 | 0.0 |
| financing_fid | 70 | 50 | 2.0 | 1.0 | 0.0 | 0.0 |
| construction_start | 70 | 48 | 4.0 | 0.0 | 1.0 | 0.0 |
| cost_budget | 70 | 47 | 6.0 | 0.0 | 0.0 | 0.0 |
| cancellation_suspension | 70 | 47 | 4.0 | 2.0 | 0.0 | 0.0 |
| actual_cod | 36 | 48 | 24.0 | 1.0 | 0.0 | 14.0 |

Per-project statuses: `published_information_audit.csv` (evidenced / publicly_available_not_yet_captured / searched_not_found / not_yet_searched / restricted / outdated / conflicting / unresolved).

## 7. Primary-source verification coverage (confirmed records)

| technology | confirmed_records | confirmed_mw | pct_mw_existence_primary | pct_mw_milestone_primary | pct_mw_cod_documented_primary | pct_mw_any_milestone_incl_press | pct_mw_tracker_only |
|---|---|---|---|---|---|---|---|
| offshore_wind | 158 | 69,149.0 | 4.5 | 3.0 | 0.3 | 11.9 | 86.7 |
| onshore_wind | 147 | 6,880.4 | 15.8 | 10.8 | 10.8 | 10.8 | 84.2 |
| solar_utility | 65 | 7,491.3 | 11.0 | 3.0 | 3.0 | 3.0 | 89.0 |
| wind_unknown | 2 | 2,400.0 | 0.0 | 0.0 | 0.0 | 0.0 | 100.0 |

Independent benchmarks:

| benchmark | national_wind_mw_2025 | national_wind_complexes_2025 | db_confirmed_operational_wind_mw_ge_10mw | db_confirmed_operational_wind_records | irena_2025_wind_mw | note |
|---|---|---|---|---|---|---|
| KOSPO national wind statistics, end-2025 (all sizes) | 2,445.5 | 129.0 | 1,817.4 | 53 | 2,450.6 | named DB covers >= 10 MW wind only; complexes below 10 MW are outside scope |

Official Jeju wind list (2024-12-31) — every listed farm ≥ 10 MW reconciled:

| published_name | decision | target_keys | db_role_of_target | db_capacity_of_target | basis |
|---|---|---|---|---|---|
| 김녕ㅇㅇ | new_project | NEW:jeju_gimnyeong_11mw | asset_phase | 11.0 | Official Jeju wind list (2024-12-31): 11 MW at Gujwa-eup Gimnyeong-ri (name masked); no GEM or GENCO record of this size there |
| 가시ㅇㅇ | match | GENCO:datagokr_jejuenergy_plants:row2 | asset_phase | 15.0 | Jeju list Gasi-ri 15 MW = Jeju Energy 가시리풍력발전단지 15 MW |
| 동북ㅇㅇ | match | GENCO:datagokr_jejuenergy_plants:row1 | asset_phase | 30.0 | Jeju list Dongbok-ri 30 MW = Jeju Energy 동복북촌풍력발전단지 30 MW (distinct from GEM 'Jeju Island wind farm', which is located at Gasi-ri) |
| 한경ㅇㅇ | match_project_total | G100000900980 | asset_phase | 15.0 | Jeju list Hangyeong 21 MW = GEM Hangyeong phase 2 15 MW + phase 1 (~6 MW, below scope) |
| 성산ㅇㅇ | match_project_total | G100000900981 | asset_phase | 12.0 | Jeju list Seongsan 20 MW = GEM Seongsan phase 1 12 MW + phase 2 (~8 MW, below scope) |
| 삼달ㅇㅇ | match | G100000900935 | asset_phase | 33.0 | Jeju list Samdal 33 MW = GEM Samdal wind farm 33 MW |
| 가시ㅇㅇ#2 | match | G100000901185 | asset_phase | 30.0 | Jeju list Gasi-ri 30 MW = GEM 'Jeju Island wind farm' 30 MW (exact coordinates 33.378N 126.728E, Gasi-ri) |
| 김녕ㅇㅇ#3 | match | G100000901189 | asset_phase | 30.0 | Jeju list Gimnyeong 30 MW = GEM Gimnyeong wind farm 30 MW |
| 상명ㅇㅇ | match | G100000901074 | asset_phase | 21.0 | Jeju list Sangmyeong 21 MW (Hallim-eup Geumak-ri) = GEM Jeju Sangmyung Wind Power 21 MW |
| 수망ㅇㅇ | new_project | NEW:jeju_sumang_25mw | asset_phase | 25.2 | Official Jeju list: 25.2 MW wind at Namwon-eup Sumang-ri (name masked); no GEM wind record there (GEM 'Sumang' is a 100 MW solar project) |
| 어음00 | match | G100000920886 | asset_phase | 21.0 | Jeju list Eoeum 21 MW = GEM Jeju Eum Wind Power 21 MW |
| 탐라ㅇㅇ | match | G100000900979 | asset_phase | 30.0 | Jeju list Tamra 30 MW (Hangyeong-myeon Dumo-ri) = GEM Tamra Offshore 30 MW |
| 한림ㅇㅇ | match | G100000900858 | asset_phase | 100.1 | Jeju list Hallim 100 MW offshore (Hallim-eup Suwon-ri waters) = GEM Jeju Hanlim 100 MW; listed by 2024-12-31 |

### Sources searched (coverage is relative to these sources only)

| source | scope | records_in_scope | matched_existing | duplicate_listings | new_projects | unresolved | out_of_scope_or_rejected | dataset_reference_date | note |
|---|---|---|---|---|---|---|---|---|---|
| datagokr_jeju_wind_status | records >= named thresholds (wind >= 10 MW incl. all offshore; solar >= 20 MW) | 13.0 | 11.0 | 0.0 | 2.0 | 0.0 | 0.0 | 2024-12-31 |  |
| datagokr_koen_group_facilities | records >= named thresholds (wind >= 10 MW incl. all offshore; solar >= 20 MW) | 11.0 | 3.0 | 2.0 | 3.0 | 2.0 | 1.0 | 2019-09-30 |  |
| datagokr_kospo_development_plan | records >= named thresholds (wind >= 10 MW incl. all offshore; solar >= 20 MW) | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 | 2026-09-06 |  |
| datagokr_kospo_renewable_facilities | records >= named thresholds (wind >= 10 MW incl. all offshore; solar >= 20 MW) | 14.0 | 10.0 | 1.0 | 0.0 | 0.0 | 3.0 | 2026-03-31 |  |
| datagokr_kowepo_renewables | records >= named thresholds (wind >= 10 MW incl. all offshore; solar >= 20 MW) | 2.0 | 1.0 | 0.0 | 1.0 | 0.0 | 0.0 | 2023-12-31 |  |
| datagokr_kospo_development_plan/other rows | solar/BESS < thresholds |  |  |  |  |  |  |  | out of scope |
| datagokr_kospo_wind_operation | national wind statistics (KOSPO compilation): 2,445.5 MW, 129 complexes at end-2025 |  |  |  |  |  |  |  | benchmark, not project-level |
| datagokr_khnp_major_projects / khnp_operating_renewables | no renewable project list (nuclear/pumped-storage budgets; generation totals) |  |  |  |  |  |  |  | no in-scope records |
| datagokr_kowepo_wind | hourly output of one wind farm (Hwasun) |  |  |  |  |  |  |  | no new identities |
| datagokr_gangwon_licences / gyeongju_licences | local licences only (max 6.8 MW; larger plants are licensed nationally) |  |  |  |  |  |  |  | all out of scope |
| gem.wiki project pages | HTTP 403 to automated client |  |  |  |  |  |  |  | not accessed (access control respected) |
| mayor.shinan.go.kr programme document | HTTP 400 |  |  |  |  |  |  |  | not archived |
| KEA statistics definitions (사업용/자가용) | KEA document pages 172/204/256/268 checked |  |  |  |  |  |  |  | no definition found -> boundary unverified |
| KWEIA wind farm list | not searched in this snapshot |  |  |  |  |  |  |  | outstanding |
| Electricity Regulatory Commission licence decisions / EIASS / KEPCO grid / DART | not systematically searched |  |  |  |  |  |  |  | outstanding (see source assessment) |

No authoritative national project register was available; **the database is not claimed to contain all publicly documented projects.**

## 8. Scenario changes (2026-11 → 2026-11-audit)

| evidence_basis | scenario | technology | baseline_2026_11_named_additions_mw | audit_named_additions_mw | change_mw | baseline_2035_cumulative_mw | audit_2035_cumulative_mw |
|---|---|---|---|---|---|---|---|
| incl_secondary_press | accelerated | offshore_wind | 3,075.8 | 7,949.1 | 4,873.3 | 3,321.8 | 8,195.1 |
| incl_secondary_press | accelerated | onshore_wind | 0.0 | 0.0 | 0.0 | 2,204.6 | 2,204.6 |
| incl_secondary_press | accelerated | solar_utility | 0.0 | 0.0 | 0.0 | 66,537.5 | 66,537.5 |
| incl_secondary_press | central | offshore_wind | 3,075.8 | 5,001.1 | 1,925.3 | 3,321.8 | 5,247.1 |
| incl_secondary_press | central | onshore_wind | 0.0 | 0.0 | 0.0 | 2,204.6 | 2,204.6 |
| incl_secondary_press | central | solar_utility | 0.0 | 0.0 | 0.0 | 59,387.5 | 59,387.5 |
| incl_secondary_press | conservative | offshore_wind | 754.8 | 749.1 | -5.7 | 1,000.8 | 995.1 |
| incl_secondary_press | conservative | onshore_wind | 0.0 | 0.0 | 0.0 | 2,204.6 | 2,204.6 |
| incl_secondary_press | conservative | solar_utility | 0.0 | 0.0 | 0.0 | 50,026.2 | 50,026.2 |
| incl_tracker | accelerated | offshore_wind | 34,260.9 | 32,509.2 | -1,751.7 | 34,506.9 | 32,755.2 |
| incl_tracker | accelerated | onshore_wind | 4,222.6 | 4,072.4 | -150.2 | 6,427.2 | 6,277.0 |
| incl_tracker | accelerated | solar_utility | 1,395.0 | 1,303.0 | -92.0 | 67,932.5 | 67,840.5 |
| incl_tracker | central | offshore_wind | 3,958.8 | 5,361.1 | 1,402.3 | 4,204.8 | 5,607.1 |
| incl_tracker | central | onshore_wind | 541.7 | 391.5 | -150.2 | 2,746.3 | 2,596.1 |
| incl_tracker | central | solar_utility | 541.0 | 449.0 | -92.0 | 59,928.5 | 59,836.5 |
| incl_tracker | conservative | offshore_wind | 1,637.8 | 1,109.1 | -528.7 | 1,883.8 | 1,355.1 |
| incl_tracker | conservative | onshore_wind | 541.7 | 391.5 | -150.2 | 2,746.3 | 2,596.1 |
| incl_tracker | conservative | solar_utility | 541.0 | 449.0 | -92.0 | 50,567.2 | 50,475.2 |
| primary_verified | accelerated | offshore_wind | 754.8 | 1,874.1 | 1,119.3 | 1,000.8 | 2,120.1 |
| primary_verified | accelerated | onshore_wind | 0.0 | 0.0 | 0.0 | 2,204.6 | 2,204.6 |
| primary_verified | accelerated | solar_utility | 0.0 | 0.0 | 0.0 | 66,537.5 | 66,537.5 |
| primary_verified | central | offshore_wind | 754.8 | 749.1 | -5.7 | 1,000.8 | 995.1 |
| primary_verified | central | onshore_wind | 0.0 | 0.0 | 0.0 | 2,204.6 | 2,204.6 |
| primary_verified | central | solar_utility | 0.0 | 0.0 | 0.0 | 59,387.5 | 59,387.5 |
| primary_verified | conservative | offshore_wind | 754.8 | 749.1 | -5.7 | 1,000.8 | 995.1 |
| primary_verified | conservative | onshore_wind | 0.0 | 0.0 | 0.0 | 2,204.6 | 2,204.6 |
| primary_verified | conservative | solar_utility | 0.0 | 0.0 | 0.0 | 50,026.2 | 50,026.2 |

## 9. Remaining risks for Phase 3 optimisation and uncertainty analysis

- Offshore confirmed MW is 86.7% tracker-only (GEM, discovery level; all statuses); award-to-COD lead times are assumptions.
- 2023 auction round: per-project award MW is documented for Sinan Wui (390) and Nakwol (364) only; Wando Geumil 1·2 and Gochang (implied ~676 MW combined) are not documented per project.
- Unresolved groups (§3): Gunsan/Southwest overlap and KOWEPO Jeju offshore vs Daejeong are unbounded; Gangwon repowering net addition is bounded only between −8 and +90 MW.
- Umbrella programmes (Sinan 8.2 GW, Saemangeum 1 GW, Shinan 3.2 GW and Jeonbuk 1.4 GW zones) are not allocated to constituents; their residual is excluded from all totals.
- Capacity revisions between award MW and current MW (`capacity_revisions.csv`) can shift scenario MW by up to ~7%.
- Nakwol's end-2025 operating split is unresolved (5.7–39.9 MW); 2025 base vs 2026 additions sensitive by ~34 MW.
- Solar: the KEA business-use/self-use boundary is unverified; named-project overlap with KEA cohorts cannot be excluded; the IRENA–KEA gap (5.3 GW in 2024) is preserved for Phase 2B.
- Several new records come from a 2019 GENCO list and may describe planned rather than built assets (status outdated).
- Offshore reconciliation with IRENA (INV-OFFSHORE-2025) remains unresolved even after removing the Baeksu misclassification.
