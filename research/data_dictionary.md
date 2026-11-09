# Data dictionary

Units: TWh = GWh / 1000; GW = MW / 1000; pp = percentage points. **Empty cell or `NA` = no verified
observation.** Missing values are never zero-filled and never interpolated.

## `data/processed/korea_historical_baseline_2000_2025.csv`

One row per calendar year, 2000–2025 (26 rows).

| Column | Unit | Definition | Source |
|---|---|---|---|
| year | — | Calendar year (complete years only) | — |
| country_iso3 | — | `KOR` | — |
| total_generation_twh | TWh | G_t: Ember "Total generation" (national total, excludes net imports) | Ember |
| renewable_generation_twh | TWh | R_t: sum of renewable *components* (see methodology §3). NA if any component is NA. | Ember |
| renewable_share_pct | % | 100·R_t/G_t | Author calculation |
| solar/wind/hydro/bioenergy_generation_twh | TWh | Component generation. Wind is onshore + offshore, not split. Hydro excludes pumped storage. | Ember |
| other_renewables_generation_twh | TWh | Geothermal/other renewables. **NA for KOR**: Ember publishes no such row. | Ember |
| solar/wind/hydro/bioenergy_capacity_gw | GW | Installed capacity | IRENA when imported; **currently Ember (interim)** |
| total_renewable_capacity_gw | GW | Sum of renewable components (pumped storage excluded), or IRENA "Total renewable energy" | as above |
| solar/wind/total_renewable_net_additions_gw | GW | P_t − P_(t−1). NA in 2000 (no verified 1999 value). **Net, not gross.** | Author calculation |
| generation_source_id / capacity_source_id | — | Key into `data/sources.csv` | — |
| renewable_share_change_pp | pp | S_t − S_(t−1). For 2000, uses Ember 1999 from the same series. | Author calculation |
| renewable_generation_growth_pct | % | 100·(R_t − R_(t−1))/R_(t−1) where R_(t−1) > 0 | Author calculation |
| total_renewable_capacity_growth_pct | % | Capacity growth where P_(t−1) > 0 | Author calculation |
| generation_denominator | text | Denominator definition | — |
| capacity_basis / capacity_is_interim | text / bool | Capacity provenance flag | — |

## `data/processed/korea_generation_2000_2025.csv` (long format)

Columns required by the spec: `year, country_iso3, electricity_source, original_source_name,
generation_twh, generation_share_pct, source_id, source_dataset, source_version`. Additional columns:

| Column | Definition |
|---|---|
| `electricity_source` | Harmonised category (e.g. `solar`, `wind_unspecified`, `aggregate:renewables`, `non_generation:demand`) |
| `original_source_name` | Ember's label, verbatim |
| `record_type` | `component` / `aggregate` / `non_generation`. Only components are summed. |
| `is_renewable` | Inclusion flag for the generation-share metric |
| `generation_basis` | Scope statement |
| `source_version` | Version (none supplied by publisher), access date and SHA-256 prefix of the original file |

Audit view of national totals and reconciliation: `results/tables/generation_totals_audit.csv`.

## `data/processed/korea_capacity_2000_2025.csv` (long format)

Columns required by the spec: `year, country_iso3, technology, original_technology,
installed_capacity_mw, installed_capacity_gw, annual_net_additions_mw, annual_net_additions_gw,
annual_growth_pct, source_id, source_dataset, source_version`. Additional columns:

| Column | Definition |
|---|---|
| `record_type` | `component` / `aggregate` / `subcomponent` |
| `is_renewable` | Inclusion flag |
| `capacity_basis` | Scope and reference-date statement |
| `is_interim_source` | True while Ember substitutes for IRENA |
| `review_flag` | One of `no_prior_year_observation`, `negative_net_change_review`, `growth_undefined_zero_base` |

## `data/processed/cross_source_discrepancies.csv`

| Column | Definition |
|---|---|
| `year, metric, technology` | What is compared |
| `source_a, value_a, source_b, value_b` | The two sources' values, side by side (never overwritten) |
| `absolute_difference` | b − a |
| `percentage_difference` | 100·(b − a)/a; `NA` if a = 0 or missing |
| `potential_explanation` | Scope or definition note |
| `review_status` | `consistent_within_1pct` / `minor_difference_explained_by_scope` (≤ 5%) / `material_difference_review` / `definitional_not_comparable` |

## KPX consolidated files (`data/raw/kpx/kpx_*_2000_2025.csv`)

These are **derived from official KPX originals**, which are kept in
`data/raw/kpx/original_exports/`. They are not byte-for-byte originals.

| Column | Definition |
|---|---|
| `year` | Calendar year |
| `table_id` | EPSIS menu ID |
| `row_index` | Row order on the page |
| `original_label_ko` | Korean row label, verbatim |
| `label_normalised` | Label with whitespace removed and trailing English stripped |
| `label_en` | English label from the page / mapping |
| `kpx_category` | Harmonised category |
| `column_field` | Grid field (`c1`…`c25`) |
| `column_header` | Full English header path, e.g. `Hydro > Pumped-Storage` |
| `value` | Value as published |
| `unit` | As published: 060102 = GWh, 060101 = **MWh**, 020702 = MW |
| `retrieval_method` | How the original was obtained |
| `source_file`, `source_file_sha256` | Archived original and its hash |

Actual coverage:
- 060102 and 020702: 2018–2025.
- 060101: 2000–2025 in the main file, with 1961–1999 in `data/supplemental_pre2000/`.

## `results/window_comparison.csv`

Long format: `window, window_start, window_end, metric, unit, value, n_observations, n_expected,
completeness_pct, first_observed_year, last_observed_year, start_value, end_value, notes`.

Metric suffixes:

| Suffix | Meaning |
|---|---|
| `__absolute_change` | End value minus start value |
| `__average_annual_change` | Change ÷ years elapsed |
| `__cagr` | Compound annual growth |
| `__mean_annual` | Mean of observed annual net additions |
| `__ols_slope` | Descriptive OLS slope |

The full regression output is in `results/tables/trend_regression.csv`.

## `data/sources.csv`

The authoritative register: one row per archived publisher original, with the spec §10 columns.
Blank version or publication-date fields are marked "not supplied by publisher" in `notes`.
