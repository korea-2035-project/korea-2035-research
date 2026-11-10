# Phase 1 validation report

_Generated 2026-11-10T10:53:16+00:00 · git fa45f85d469657dd718608bdf4b453fbbcaa566c+dirty_

## Readiness: **READY WITH OPEN DISCREPANCIES**

| Dimension | Status |
|---|---|
| Data acquisition (all official originals archived and verified) | **COMPLETE** |
| Integrity checks | 35 pass · 2 warn · 0 fail |
| Open cross-source / data-quality issues (`config/study.yaml: open_issues`) | 2 |

- open issue ember_2025_solar_generation: Ember 2025 solar generation growth inconsistent with IRENA capacity growth
- open issue bioenergy_ember_vs_kpx: Ember bioenergy generation 33-54% above KPX (2018-2025)
- negative_net_capacity_changes: 55 flagged for source review: Bioenergy 2003 (-0.009 GW), Bioenergy 2007 (-0.005 GW), Bioenergy 2013 (-0.005 GW), Bioenergy 2021 (-0.897 GW), Renewable energy 2004 (-0.001 GW), Wind energy 2004 (-0.007 GW), Gas biofuels 2013 (-0.009 GW), Gas biofuels 2015 (-0.008 GW), Gas biofuels 2019 (-0.001 GW), Gas biofuels products 2013 (-0.009 GW), Gas biofuels products 2015 (-0.008 GW), Gas biofuels products 2019 (-0.001 GW), Liquid biofuels 2016 (-0.001 GW), Liquid biofuels 2017 (-0.001 GW), Liquid biofuels 2018 (-0.011 GW), Liquid biofuels 2020 (-0.070 GW), Liquid biofuels 2021 (-0.464 GW), Other gas biofuels products 2013 (-0.009
- capacity_factor_screen: 4 indicative CF rows outside plausibility screen: wind 2001, wind 2002, wind 2003, wind 2005

Successful retrieval does **not** by itself make the dataset validated: open issues and integrity warnings are listed above and must be resolved or explicitly accepted (by editing `open_issues`) before the readiness state can become COMPLETE.

### Open issues

- **ember_2025_solar_generation** — Ember 2025 solar generation growth inconsistent with IRENA capacity growth. Ember 2025 solar generation growth (~1%) inconsistent with IRENA capacity growth (+13.7%, +3.7 GW); cause not established. Ember and KPX 2025 solar agree although KPX is 12-19% below Ember in 2018-2024. No independent evidence currently shows the 2025 value to be provisional; documented as a research limitation and re-checked against later releases.
- **bioenergy_ember_vs_kpx** — Ember bioenergy generation 33-54% above KPX (2018-2025). Likely differing treatment of co-firing, waste, by-product gas or self-generation; requires review of Ember's KOR bioenergy methodology. Bioenergy enters the renewable share.

## 1. Retrieval outcome per source

| Source ID | Status | Message |
|---|---|---|
| ember_yearly_electricity | `cached` | Using archived original (use --refresh to re-check) |
| irena_irenastat_capacity | `cached` | Using archived IRENA original |
| kpx_epsis_060102 | `cached` | consolidated CSV present (2018-2025) |
| kpx_epsis_060101 | `cached` | consolidated CSV present (2000-2025) |
| kpx_epsis_020702 | `cached` | consolidated CSV present (2018-2025) |

## 2. Original files (source register: `data/sources.csv`)

| Source ID | Original file | Archived as | SHA-256 (12) | Coverage | Accessed |
|---|---|---|---|---|---|
| ember_yearly_electricity | release_generation_yearly_global.csv | `data/raw/ember/release_generation_yearly_global__08932763076f.csv` | 08932763076f | KOR 1985-2025 (41 years) | 2026-11-09T14:29:08+00:00 |
| irena_irenastat_capacity | IRENA_statistics_extract_2026H1.xlsx | `data/raw/irena/IRENA_statistics_extract_2026H1__5c243e93659c.xlsx` | 5c243e93659c | KOR 2000-2025 (26 years with values) | 2026-11-09T18:29:39+00:00 |
| kpx_epsis_020702 | kpx_020702_capacity_by_energy.html | `data/raw/kpx/original_exports/kpx_020702_capacity_by_energy__64b66d0146d0.html` | 64b66d0146d0 | 2018-2025 (8 years in original) | 2026-11-09T14:33:11+00:00 |
| kpx_epsis_060101 | kpx_060101_generation_by_source.html | `data/raw/kpx/original_exports/kpx_060101_generation_by_source__e67665b3e911.html` | e67665b3e911 | 1961-2025 (65 years in original) | 2026-11-09T14:33:11+00:00 |
| kpx_epsis_060102 | kpx_060102_generation_by_energy.html | `data/raw/kpx/original_exports/kpx_060102_generation_by_energy__0b33b5ec30e1.html` | 0b33b5ec30e1 | 2018-2025 (8 years in original) | 2026-11-09T14:33:10+00:00 |

## 3. Record counts

- `data/processed/korea_generation_2000_2025.csv`: 416 rows
- `data/processed/korea_capacity_2000_2025.csv`: 529 rows
- `data/processed/korea_historical_baseline_2000_2025.csv`: 26 rows
- `data/processed/cross_source_discrepancies.csv`: 262 rows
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

## 5a. IRENA technology hierarchy (`results/tables/irena_hierarchy_check.csv`)

| Parent (reported) | Years | n | pass | max |reported − Σ children| (MW) |
|---|---|---|---|---|
| Bioenergy | 2000–2025 | 26 | 26 | 0.0000 |
| Gas biofuels | 2001–2025 | 25 | 25 | 0.0000 |
| Gas biofuels products | 2001–2025 | 25 | 25 | 0.0000 |
| Liquid biofuels | 2014–2025 | 12 | 12 | 0.0000 |
| On-grid solar photovoltaic | 2000–2025 | 26 | 26 | 0.0000 |
| Renewable energy | 2000–2025 | 26 | 26 | 0.0000 |
| Renewable hydropower | 2000–2025 | 26 | 26 | 0.0000 |
| Renewable waste | 2000–2025 | 26 | 26 | 0.0000 |
| Solar energy | 2000–2025 | 26 | 26 | 0.0000 |
| Solar photovoltaic | 2000–2025 | 26 | 26 | 0.0000 |
| Solar thermal energy | 2012–2017 | 6 | 6 | 0.0000 |
| Solid biofuels | 2000–2025 | 26 | 26 | 0.0000 |
| Wind energy | 2000–2025 | 26 | 26 | 0.0000 |

Non-pass rows: 0

## 5b. Capacity reconciliation IRENA vs Ember vs KPX (`results/tables/capacity_reconciliation.csv`)

| Technology | Ember vs IRENA mean % (years) | max abs % | KPX vs IRENA mean % (years) | max abs % |
|---|---|---|---|---|
| solar | -9.2% (2000–2025) | 100.0% | -0.1% (2018–2025) | 7.4% |
| wind | -0.9% (2000–2025) | 28.6% | +0.6% (2018–2025) | 9.0% |
| hydro | +0.0% (2000–2025) | 0.3% | -0.0% (2018–2025) | 1.1% |
| bioenergy | -11.2% (2000–2025) | 33.3% | -38.7% (2018–2025) | 77.5% |
| total_renewable | -1.8% (2000–2025) | 7.0% | -5.6% (2018–2025) | 17.2% |

## 5c. Indicative capacity factors (`results/tables/capacity_factors.csv`)

Ember generation ÷ primary capacity. End-of-year = G·1000/(C_t·h); average = G·1000/(((C_t−1 + C_t)/2)·h); h = 8760 (8784 in leap years). Indicative only (commissioning dates unknown; scope differences).

| Year | Solar CF end-of-year | Solar CF avg-capacity | Wind CF end-of-year | Wind CF avg-capacity |
|---|---|---|---|---|
| 2018 | 15.1% | 17.4% | 21.6% | 23.0% |
| 2019 | 14.9% | 17.5% | 20.5% | 21.9% |
| 2020 | 14.9% | 17.2% | 21.8% | 22.8% |
| 2021 | 15.8% | 17.3% | 21.2% | 21.6% |
| 2022 | 17.1% | 18.3% | 19.8% | 21.0% |
| 2023 | 16.1% | 17.2% | 17.9% | 18.8% |
| 2024 | 16.0% | 17.0% | 18.8% | 19.2% |
| 2025 | 14.2% | 15.2% | 17.1% | 17.8% |

## 6. Cross-source differences (`data/processed/cross_source_discrepancies.csv`)

| Metric | Tech | A | B | Years | Mean % diff (B vs A) | Max abs % diff | Status (mode) |
|---|---|---|---|---|---|---|---|
| generation_twh | bioenergy | Ember | KPX EPSIS 060102 bioenergy | 2018–2025 (n=8) | -44.0% | 54.2% | material_difference_review |
| generation_twh | hydro | Ember | KPX EPSIS 060102 hydro | 2018–2025 (n=8) | +0.0% | 0.0% | consistent_within_1pct |
| generation_twh | nuclear | Ember | KPX EPSIS 060101 Nuclear | 2000–2025 (n=26) | -0.0% | 0.0% | consistent_within_1pct |
| generation_twh | solar | Ember | KPX EPSIS 060102 solar | 2018–2025 (n=8) | -12.3% | 19.0% | material_difference_review |
| generation_twh | wind | Ember | KPX EPSIS 060102 wind | 2018–2025 (n=8) | -1.5% | 9.6% | consistent_within_1pct |
| installed_capacity_gw | bioenergy | IRENA | KPX EPSIS 020702 bioenergy | 2018–2025 (n=8) | -38.7% | 77.5% | material_difference_review |
| installed_capacity_gw | hydro | IRENA | Ember capacity | 2000–2025 (n=26) | +0.0% | 0.3% | consistent_within_1pct |
| installed_capacity_gw | hydro | IRENA | KPX EPSIS 020702 hydro | 2018–2025 (n=8) | -0.0% | 1.1% | consistent_within_1pct |
| installed_capacity_gw | solar | IRENA | Ember capacity | 2000–2025 (n=26) | -9.2% | 100.0% | consistent_within_1pct |
| installed_capacity_gw | solar | IRENA | KPX EPSIS 020702 solar | 2018–2025 (n=8) | -0.1% | 7.4% | minor_difference_explained_by_scope |
| installed_capacity_gw | total_renewable | IRENA | Ember capacity | 2000–2025 (n=26) | -1.8% | 7.0% | minor_difference_explained_by_scope |
| installed_capacity_gw | wind | IRENA | Ember capacity | 2000–2025 (n=26) | -0.9% | 28.6% | consistent_within_1pct |
| installed_capacity_gw | wind | IRENA | KPX EPSIS 020702 wind | 2018–2025 (n=8) | +0.6% | 9.0% | consistent_within_1pct |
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
| schema:irena_hierarchy_check | PASS | OK |
| schema:capacity_factors | PASS | OK |
| baseline_one_row_per_year | PASS | 26 rows, years 2000-2025 |
| year_range:generation | PASS | 2000-2025 |
| year_range:capacity | PASS | 2000-2025 |
| no_duplicate_observations | PASS | generation dups=0, capacity dups=0 |
| share_within_0_100 | PASS | range 0.786-10.467 |
| ember_shares_within_0_100 | PASS | n=416 |
| unit_conversion_mw_gw | PASS | max /MW/1000 - GW/ = 7.105427357601002e-15 |
| unit_conversion_net_additions | PASS | max diff = 8.881784197001252e-16 |
| nuclear_not_renewable | PASS | 0 nuclear rows flagged renewable |
| nuclear_not_in_renewable_sum | PASS |  |
| pumped_storage_not_renewable | PASS |  |
| aggregates_not_counted_as_components | PASS |  |
| total_equals_sum_of_components | PASS | max /total - components/ = 0.0020 TWh |
| renewables_equal_ember_aggregate | PASS | max /R - Ember Renewables/ = 0.0010 TWh |
| baseline_renewable_equals_groups | PASS | max diff 1.4210854715202004e-14 |
| share_formula | PASS | S = 100*R/G recomputed |
| no_negative_generation | PASS | 0 negative component values (review) |
| negative_net_capacity_changes | WARN | 55 flagged for source review: Bioenergy 2003 (-0.009 GW), Bioenergy 2007 (-0.005 GW), Bioenergy 2013 (-0.005 GW), Bioenergy 2021 (-0.897 GW), Renewable energy 2004 (-0.001 GW), Wind energy 2004 (-0.007 GW), Gas biofuels 2013 (-0.009 GW), Gas biofuels 2015 (-0.008 GW), Gas biofuels 2019 (-0.001 GW),  |
| generation_coverage_complete | PASS | missing years: none |
| capacity_coverage_complete | PASS | missing years: none |
| capacity_primary_source_irena | PASS | IRENA |
| irena_labels_resolved | PASS | unresolved labels: none |
| irena_pumped_hydro_excluded | PASS | 1 pumped labels, all excluded |
| irena_total_equals_component_sum | PASS | n=26 years; max /reported total - component sum/ = 0.000000 GW |
| irena_hierarchy_consistent | PASS | 302 parent-year checks; 302 pass, 0 difference>0.5 MW (causes: none), 0 incomplete; max /diff/ = 0.0000 MW |
| capacity_factor_screen | WARN | 4 indicative CF rows outside plausibility screen: wind 2001, wind 2002, wind 2003, wind 2005 |
| hash:release_generation_yearly_global__08932763076f.csv | PASS | SHA-256 matches register |
| hash:IRENA_statistics_extract_2026H1__5c243e93659c.xlsx | PASS | SHA-256 matches register |
| hash:kpx_020702_capacity_by_energy__64b66d0146d0.html | PASS | SHA-256 matches register |
| hash:kpx_060101_generation_by_source__e67665b3e911.html | PASS | SHA-256 matches register |
| hash:kpx_060102_generation_by_energy__0b33b5ec30e1.html | PASS | SHA-256 matches register |

## 8. Automated tests

```
........................................................................ [ 75%]
.......................                                                  [100%]
95 passed in 26.75s
(exit code 0)

```

## 9. Unresolved issues

1. [ember_2025_solar_generation] Ember 2025 solar generation growth inconsistent with IRENA capacity growth: Ember 2025 solar generation growth (~1%) inconsistent with IRENA capacity growth (+13.7%, +3.7 GW); cause not established. Ember and KPX 2025 solar agree although KPX is 12-19% below Ember in 2018-2024. No independent evidence currently shows the 2025 value to be provisional; documented as a research limitation and re-checked against later releases.
2. [bioenergy_ember_vs_kpx] Ember bioenergy generation 33-54% above KPX (2018-2025): Likely differing treatment of co-firing, waste, by-product gas or self-generation; requires review of Ember's KOR bioenergy methodology. Bioenergy enters the renewable share.
3. Material Ember/KPX/IRENA difference for generation_twh [bioenergy] in 2018–2025 (n=8, mean -44.0%): definitions/scope need review (see explanation column).
4. Material Ember/KPX/IRENA difference for generation_twh [solar] in 2018–2024 (n=7, mean -14.0%): definitions/scope need review (see explanation column).
5. Material Ember/KPX/IRENA difference for generation_twh [wind] in 2024–2024 (n=1, mean -9.6%): definitions/scope need review (see explanation column).
6. Material Ember/KPX/IRENA difference for installed_capacity_gw [bioenergy] in 2018–2025 (n=8, mean -38.7%): definitions/scope need review (see explanation column).
7. Material Ember/KPX/IRENA difference for installed_capacity_gw [solar] in 2000–2018 (n=8, mean -30.9%): definitions/scope need review (see explanation column).
8. Material Ember/KPX/IRENA difference for installed_capacity_gw [total_renewable] in 2013–2015 (n=3, mean -5.7%): definitions/scope need review (see explanation column).
9. Material Ember/KPX/IRENA difference for installed_capacity_gw [wind] in 2000–2018 (n=5, mean -1.6%): definitions/scope need review (see explanation column).
10. Material Ember/KPX/IRENA difference for renewable_generation_twh [renewables] in 2018–2025 (n=8, mean -20.7%): definitions/scope need review (see explanation column).
11. Material Ember/KPX/IRENA difference for total_generation_twh [all] in 2000–2025 (n=12, mean -6.9%): definitions/scope need review (see explanation column).
12. KPX capacity reference date (end-of-year) is not stated on the EPSIS page.
13. Redistribution rights for KPX/IRENA originals unverified → originals and KPX consolidated CSVs are git-ignored (kept locally for audit).
14. Ember does not publish a dataset version label; files are identified by access date and SHA-256.
