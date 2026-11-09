# Phase 1 validation report

_Generated 2026-11-09T16:44:02+00:00 · git 8c2ad967cfcadb494707996dfcf87c1d989d5a52+dirty_

## Readiness: **PARTIAL — official data retrieval outstanding**

- irena_irenastat_capacity: manual_download_required
- negative_net_capacity_changes: 27 flagged for source review: Fossil 2004 (-0.490 GW), Fossil 2015 (-0.320 GW), Fossil 2020 (-0.640 GW), Hydro, bioenergy and other renewables 2003 (-0.020 GW), Hydro, bioenergy and other renewables 2021 (-0.890 GW), Hydro, bioenergy and other renewables 2022 (-0.010 GW), Wind and solar 2004 (-0.010 GW), Bioenergy 2003 (-0.020 GW), Bioenergy 2007 (-0.010 GW), Bioenergy 2021 (-0.900 GW), Coal 2020 (-1.200 GW), Hydro 2022 (-0.010 GW), Nuclear 2017 (-0.590 GW), Nuclear 2018 (-0.680 GW), Other fossil 2002 (-0.700 GW), Other fossil 2004 (-2.460 GW), Other fossil 2005 (-0.280 GW), Other fossil 2006 (-0.130 GW), Other fossil 2008
- capacity_primary_source_irena: capacity uses Ember INTERIM values; IRENA import outstanding

**Pipeline/code status** is reported separately from **data completeness**: the code paths for every source (automated + manual import) are implemented and tested; data completeness depends on publisher availability (above).

## 1. Retrieval outcome per source

| Source ID | Status | Message |
|---|---|---|
| ember_yearly_electricity | `cached` | Using archived original (use --refresh to re-check) |
| irena_irenastat_capacity | `manual_download_required` | IRENASTAT PxWeb unavailable: https://pxweb.irena.org/api/v1/en/IRENASTAT: HTTPSConnectionPool(host='pxweb.irena.org', port=443): Max retries exceeded with url: /api/v1/en/IRENASTAT (Caused by ConnectTimeoutError(<HTTPSCo |
| kpx_epsis_060102 | `cached` | consolidated CSV present (2018-2025) |
| kpx_epsis_060101 | `cached` | consolidated CSV present (2000-2025) |
| kpx_epsis_020702 | `cached` | consolidated CSV present (2018-2025) |

## 2. Original files (source register: `data/sources.csv`)

| Source ID | Original file | Archived as | SHA-256 (12) | Coverage | Accessed |
|---|---|---|---|---|---|
| ember_yearly_electricity | release_generation_yearly_global.csv | `data/raw/ember/release_generation_yearly_global__08932763076f.csv` | 08932763076f | KOR 1985-2025 (41 years) | 2026-11-09T14:29:08+00:00 |
| kpx_epsis_020702 | kpx_020702_capacity_by_energy.html | `data/raw/kpx/original_exports/kpx_020702_capacity_by_energy__64b66d0146d0.html` | 64b66d0146d0 | 2018-2025 (8 years in original) | 2026-11-09T14:33:11+00:00 |
| kpx_epsis_060101 | kpx_060101_generation_by_source.html | `data/raw/kpx/original_exports/kpx_060101_generation_by_source__e67665b3e911.html` | e67665b3e911 | 1961-2025 (65 years in original) | 2026-11-09T14:33:11+00:00 |
| kpx_epsis_060102 | kpx_060102_generation_by_energy.html | `data/raw/kpx/original_exports/kpx_060102_generation_by_energy__0b33b5ec30e1.html` | 0b33b5ec30e1 | 2018-2025 (8 years in original) | 2026-11-09T14:33:10+00:00 |

## 3. Record counts

- `data/processed/korea_generation_2000_2025.csv`: 416 rows
- `data/processed/korea_capacity_2000_2025.csv`: 364 rows
- `data/processed/korea_historical_baseline_2000_2025.csv`: 26 rows
- `data/processed/cross_source_discrepancies.csv`: 158 rows
- `data/raw/kpx/kpx_generation_by_energy_2000_2025.csv`: 3260 rows; years 2018–2025 (8 years) — **derived from official KPX original**
- `data/raw/kpx/kpx_generation_by_source_2000_2025.csv`: 650 rows; years 2000–2025 (26 years) — **derived from official KPX original**
- `data/raw/kpx/kpx_capacity_by_energy_2000_2025.csv`: 2592 rows; years 2018–2025 (8 years) — **derived from official KPX original**

## 4. Coverage 2000–2025 (baseline)

| Field | Observed years | n | Missing years |
|---|---|---|---|
| `total_generation_twh` | 2000–2025 | 26 | none |
| `renewable_generation_twh` | 2000–2025 | 26 | none |
| `renewable_share_pct` | 2000–2025 | 26 | none |
| `solar_generation_twh` | 2000–2025 | 26 | none |
| `wind_generation_twh` | 2000–2025 | 26 | none |
| `hydro_generation_twh` | 2000–2025 | 26 | none |
| `bioenergy_generation_twh` | 2000–2025 | 26 | none |
| `other_renewables_generation_twh` | none | 0 | [2000, 2001, 2002, 2003, 2004, 2005, 2006, 2007, 2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025] |
| `solar_capacity_gw` | 2000–2025 | 26 | none |
| `wind_capacity_gw` | 2000–2025 | 26 | none |
| `total_renewable_capacity_gw` | 2000–2025 | 26 | none |
| `solar_net_additions_gw` | 2001–2025 | 25 | [2000] |
| `total_renewable_net_additions_gw` | 2001–2025 | 25 | [2000] |

KPX coverage note: EPSIS tables 060102 (generation by energy) and 020702 (capacity by energy) publish only 2018–2025; 060101 (generation by source) covers 1961–2025 but reports renewables as a single 'New & Renewable' aggregate. Required filenames retain '2000_2025' as specified; actual coverage is recorded above and in `data/sources.csv`.

## 5. Definitions and classification decisions

- **Outcome metric**: renewable *generation* share = 100 × R / G, G = Ember total national generation.
- **Renewables**: solar, wind, hydro (excluding pumped storage), bioenergy, geothermal/other renewables. **Nuclear excluded.** Korean 'new energy' (fuel cells, IGCC) and waste excluded from KPX renewable sums.
- Ember reports no separate 'Other renewables' row for KOR → `other_renewables_generation_twh` is NA (not 0).
- Wind is not split into onshore/offshore (neither Ember nor KPX tables provide it).
- Full inclusion table: `research/data_methodology.md`.

## 6. Cross-source differences (`data/processed/cross_source_discrepancies.csv`)

| Metric | Tech | A | B | Years | Mean % diff (B vs A) | Max abs % diff | Status (mode) |
|---|---|---|---|---|---|---|---|
| generation_twh | bioenergy | Ember | KPX EPSIS 060102 bioenergy | 2018–2025 (n=8) | -44.0% | 54.2% | material_difference_review |
| generation_twh | hydro | Ember | KPX EPSIS 060102 hydro | 2018–2025 (n=8) | +0.0% | 0.0% | consistent_within_1pct |
| generation_twh | nuclear | Ember | KPX EPSIS 060101 Nuclear | 2000–2025 (n=26) | -0.0% | 0.0% | consistent_within_1pct |
| generation_twh | solar | Ember | KPX EPSIS 060102 solar | 2018–2025 (n=8) | -12.3% | 19.0% | material_difference_review |
| generation_twh | wind | Ember | KPX EPSIS 060102 wind | 2018–2025 (n=8) | -1.5% | 9.6% | consistent_within_1pct |
| installed_capacity_gw | bioenergy | Ember (interim capacity) | KPX EPSIS 020702 bioenergy | 2018–2025 (n=8) | -36.7% | 76.8% | material_difference_review |
| installed_capacity_gw | hydro | Ember (interim capacity) | KPX EPSIS 020702 hydro | 2018–2025 (n=8) | -0.1% | 1.2% | consistent_within_1pct |
| installed_capacity_gw | solar | Ember (interim capacity) | KPX EPSIS 020702 solar | 2018–2025 (n=8) | -0.1% | 7.4% | minor_difference_explained_by_scope |
| installed_capacity_gw | wind | Ember (interim capacity) | KPX EPSIS 020702 wind | 2018–2025 (n=8) | +0.7% | 9.3% | consistent_within_1pct |
| renewable_generation_twh | new_and_renewable_korean_definition | Ember | KPX EPSIS 060102 신재생 계 (New&Renewable total) | 2018–2025 (n=8) | +0.8% | 26.0% | definitional_not_comparable |
| renewable_generation_twh | renewables | Ember | KPX EPSIS 060102 strict renewable rows | 2018–2025 (n=8) | -20.7% | 26.3% | material_difference_review |
| total_generation_twh | all | Ember | KPX EPSIS 060101 Total (utilities) | 2000–2025 (n=26) | -5.4% | 9.9% | minor_difference_explained_by_scope |
| total_generation_twh | all | Ember | KPX EPSIS 060101 Utilities + non-utility in common use | 2000–2025 (n=26) | -0.0% | 1.1% | consistent_within_1pct |

## 7. Integrity checks

| Check | Status | Detail |
|---|---|---|
| schema:generation | PASS | columns and types OK |
| schema:capacity | PASS | columns and types OK |
| schema:baseline | PASS | columns and types OK |
| schema:discrepancies | PASS | OK |
| baseline_one_row_per_year | PASS | 26 rows, years 2000-2025 |
| year_range:generation | PASS | 2000-2025 |
| year_range:capacity | PASS | 2000-2025 |
| no_duplicate_observations | PASS | generation dups=0, capacity dups=0 |
| share_within_0_100 | PASS | range 0.786-10.467 |
| ember_shares_within_0_100 | PASS | n=416 |
| unit_conversion_mw_gw | PASS | max /MW/1000 - GW/ = 0.0 |
| unit_conversion_net_additions | PASS | max diff = 0.0 |
| nuclear_not_renewable | PASS | 0 nuclear rows flagged renewable |
| nuclear_not_in_renewable_sum | PASS |  |
| pumped_storage_not_renewable | PASS |  |
| aggregates_not_counted_as_components | PASS |  |
| total_equals_sum_of_components | PASS | max /total - components/ = 0.0020 TWh |
| renewables_equal_ember_aggregate | PASS | max /R - Ember Renewables/ = 0.0010 TWh |
| baseline_renewable_equals_groups | PASS | max diff 1.4210854715202004e-14 |
| share_formula | PASS | S = 100*R/G recomputed |
| no_negative_generation | PASS | 0 negative component values (review) |
| negative_net_capacity_changes | WARN | 27 flagged for source review: Fossil 2004 (-0.490 GW), Fossil 2015 (-0.320 GW), Fossil 2020 (-0.640 GW), Hydro, bioenergy and other renewables 2003 (-0.020 GW), Hydro, bioenergy and other renewables 2021 (-0.890 GW), Hydro, bioenergy and other renewables 2022 (-0.010 GW), Wind and solar 2004 (-0.010 |
| generation_coverage_complete | PASS | missing years: none |
| capacity_coverage_complete | PASS | missing years: none |
| capacity_primary_source_irena | WARN | capacity uses Ember INTERIM values; IRENA import outstanding |
| hash:release_generation_yearly_global__08932763076f.csv | PASS | SHA-256 matches register |
| hash:kpx_020702_capacity_by_energy__64b66d0146d0.html | PASS | SHA-256 matches register |
| hash:kpx_060101_generation_by_source__e67665b3e911.html | PASS | SHA-256 matches register |
| hash:kpx_060102_generation_by_energy__0b33b5ec30e1.html | PASS | SHA-256 matches register |

## 8. Automated tests

```
.................................                                        [100%]
33 passed in 14.03s
(exit code 0)

```

## 9. Unresolved issues

1. IRENA IRENASTAT not retrieved (IRENASTAT PxWeb unavailable: https://pxweb.irena.org/api/v1/en/IRENASTAT: HTTPSConnectionPool(host='pxweb.irena.org', port=443): Max retries exceeded with url: ). Capacity currently uses Ember capacity as a flagged interim substitute. Action: official manual export + `python -m korea2035.cli import-irena <file>`.
2. Material Ember/KPX/IRENA difference for generation_twh [bioenergy] in 2018–2025 (n=8, mean -44.0%): definitions/scope need review (see explanation column).
3. Material Ember/KPX/IRENA difference for generation_twh [solar] in 2018–2024 (n=7, mean -14.0%): definitions/scope need review (see explanation column).
4. Material Ember/KPX/IRENA difference for generation_twh [wind] in 2024–2024 (n=1, mean -9.6%): definitions/scope need review (see explanation column).
5. Material Ember/KPX/IRENA difference for installed_capacity_gw [bioenergy] in 2018–2025 (n=8, mean -36.7%): definitions/scope need review (see explanation column).
6. Material Ember/KPX/IRENA difference for installed_capacity_gw [solar] in 2018–2018 (n=1, mean -7.4%): definitions/scope need review (see explanation column).
7. Material Ember/KPX/IRENA difference for installed_capacity_gw [wind] in 2018–2018 (n=1, mean +9.3%): definitions/scope need review (see explanation column).
8. Material Ember/KPX/IRENA difference for renewable_generation_twh [renewables] in 2018–2025 (n=8, mean -20.7%): definitions/scope need review (see explanation column).
9. Material Ember/KPX/IRENA difference for total_generation_twh [all] in 2000–2025 (n=12, mean -6.9%): definitions/scope need review (see explanation column).
10. KPX capacity reference date (end-of-year) is not stated on the EPSIS page.
11. Redistribution rights for KPX/IRENA originals unverified → originals and KPX consolidated CSVs are git-ignored (kept locally for audit).
12. Ember does not publish a dataset version label; files are identified by access date and SHA-256.
