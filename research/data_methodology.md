# Data methodology: Phase 1 historical baseline

## 1. Outcome metric

The policy question concerns renewable electricity **generation** as a share of **total electricity
generation**, not installed-capacity share.

S_t = 100 × R_t / G_t

- **G_t** = Ember "Total generation" (national total, TWh). It excludes net imports, which Ember
  reports separately and are 0 for KOR.
- **R_t** = the sum of Ember *component* rows classified as renewable (solar, wind, hydro,
  bioenergy, and geothermal/other renewables where published).

Publisher aggregates ("Renewables", "Total generation", "Clean", "Fossil", "Wind and solar",
"Hydro, bioenergy and other renewables") are kept as separate records. They are **never added
to components**. They are used only to check the calculation. Across 2000–2025:

- R_t equals Ember's own "Renewables" aggregate to within 0.001 TWh.
- G_t equals the sum of its components to within 0.002 TWh (3-decimal rounding).

A group or total is **NA if any contributing component is NA** for that year. Partial sums
are never produced.

## 2. Source roles

| Role | Source | Coverage obtained | Notes |
|---|---|---|---|
| Primary generation | Ember yearly electricity data (wide `generation_yearly` schema, verified 2026-11-09) | KOR 1985–2025; study period 2000–2025 complete (26/26 years) | 1999 kept in `data/supplemental_pre2000/`. Used only to compute 2000 year-on-year changes from the same series. |
| Primary capacity | IRENA, *Renewable capacity statistics 2026* — official statistics extract 2026 H1 (`IRENA_statistics_extract_2026H1.xlsx`, sheet "2026 H1 extract"), retrieved automatically 2026-11-09 | KOR 2000–2025 (26/26 years; **no 1999**) | Archived byte-for-byte (SHA-256 `5c243e93659c…`). Publication **year** 2026 from the publisher citation; exact publication date not verified (left blank). HTTP Last-Modified (31 Mar 2026) and ETag are stored separately as server metadata. All KOR rows are `OnGrid`, `Electrical Capacity`, `Megawatt`. |
| Secondary capacity (comparison) | Ember `Capacity (GW)` | 2000–2025 (1999 blank) | Used as primary only if no IRENA original is archived (then flagged *interim*). Now kept as a comparison series. |
| Validation | KPX EPSIS 060101 / 060102 / 020702 | 060101: 1961–2025; 060102 and 020702: **2018–2025 only** | Never substituted for Ember or IRENA values |

## 3. Renewable inclusion and exclusion (generation-based target)

| Category / label | Publisher | Counted as renewable? | Rationale and analytical effect |
|---|---|---|---|
| Solar | Ember, KPX 태양에너지, IRENA solar PV | Yes | |
| Wind (onshore + offshore) | Ember, KPX 풍력 | Yes, as `wind_unspecified` | Neither source splits onshore and offshore, so no split is imputed |
| Hydro, conventional | Ember Hydro, KPX 수력 | Yes | Ember hydro equals KPX 수력 (general + small hydro) to within 0.0% (2018–2025). Ember therefore **excludes pumped storage**. |
| Pumped storage | KPX 양수, IRENA "Pumped hydro" (4.7 GW in 2025) | **No** | Storage, not primary renewable generation. Including it would add about 4.4 TWh (≈0.7 pp) in 2025. |
| Bioenergy | Ember Bioenergy, KPX 바이오에너지 + 매립가스 | Yes | **Unresolved.** Ember's KOR bioenergy is 33–54% above KPX's (2018–2025); see §5 |
| Waste energy | KPX 폐기물에너지 | No (reported separately) | Korean "new & renewable" law includes waste, much of it non-biogenic. Excluding it is the conservative choice. |
| Fuel cells | KPX 연료전지 | **No** | "New energy" under Korean law, mostly from natural-gas reforming. 8.4 TWh in 2025. |
| IGCC (coal gasification) | KPX 석탄액화가스 | **No** | Fossil |
| By-product gas | KPX 부생가스 | No | Fossil-derived (steel works) |
| Marine (tidal) | KPX 해양에너지 | Yes | Small. No separate Ember row for KOR. |
| KPX "신재생 계" (New & Renewable total) | KPX | **Not comparable** | Korean definition including fuel cells, IGCC and waste. Shown only as `definitional_not_comparable`. |
| Nuclear | all | **No** | Non-renewable for this metric. A test enforces this. |

Ember publishes no "Other renewables" row for KOR, so `other_renewables_generation_twh` is **NA,
not zero**.

## 4. Capacity accounting

- **Source:** IRENA statistics extract (primary). The baseline columns use IRENA's **reported
  aggregates**: "Solar energy", "Wind energy", "Bioenergy" and "Renewable energy". Hydro uses
  "Renewable hydropower" (excludes pumped hydro). Independently computed component sums are kept
  (`*_component_sum_gw` in `capacity_reconciliation.csv`) for reconciliation only.
- Net additions are ΔP_t = P_t − P_(t−1), computed only when **both consecutive years are observed**
  in the same series. They are **net** changes, not gross builds.
- **Year 2000 net additions are NA.** The extract starts in 2000, so there is no verified 1999
  value. No value is back-filled from another source.
- Growth % = 100 × ΔP_t / P_(t−1) only where P_(t−1) > 0. It is NA otherwise.
- Negative values (retirements or revisions) are kept and flagged `negative_net_change_review`.
  IRENA has 55 such rows across all hierarchy levels. The material one is **bioenergy 2021,
  −0.90 GW**: liquid biofuels −0.46 GW and solid biofuels −0.44 GW. Ember shows the same drop, so it
  is a feature of the source data, not of this pipeline. Other renewable decreases are below
  0.03 GW. Examples: hydro 2020/2022/2024 (−2 to −8 MW), onshore wind 2004 (−7 MW) and
  2024 (−4 MW), marine 2024 (−1 MW).
- KPX's capacity table does not state its reference date. IRENA reports end-of-year capacity.

### 4a. IRENA technology hierarchy (no double counting)

`config/technology_mapping.yaml → irena` gives every label exactly one role:

| Role | Labels (KOR, 2026 H1 extract) | Treatment |
|---|---|---|
| Aggregate | Renewable energy; Solar energy; Solar thermal energy; Wind energy; Bioenergy | Reported totals. Used for baseline columns; never summed with their children. |
| Component (summed) | Solar photovoltaic; Concentrated solar power; Onshore / Offshore wind energy; Renewable hydropower; Marine energy; Solid / Liquid / Gas biofuels; Renewable waste; Geothermal (none for KOR) | One non-overlapping level per branch |
| Subcomponent | On-grid solar PV; Other on-grid solar PV n.e.s.; Pure hydropower; Other solid / liquid biofuels; Gas biofuels products; Other gas biofuels products; Renewable municipal waste | Finer splits; never summed with their parent. They are promoted to component only if the parent label is absent from a dataset, for legacy exports. |
| Excluded | Pumped hydro (and legacy "Pumped storage") | Storage, not renewable generation capacity |
| Unresolved | none in the KOR extract | Any unmapped label with a non-zero value makes integrity **fail** |

Grid connection: the extract has separate `OnGrid` and `OffGrid` rows and no "All" row. They are
summed per technology and year. The sum is strict: it is NA if any grid value is NA. For KOR every
row is `OnGrid`.

`results/tables/irena_hierarchy_check.csv` compares each reported parent with the sum of its direct
children for every year. The table has 302 parent-year checks:
- all 302 pass;
- the maximum |difference| is 0.0000 MW;
- none exceeds the 0.5 MW tolerance.

The pipeline would classify any difference above 0.5 MW, without adjusting source values, as one of:
- `missing_observation`: a child row is absent that year, or a value is NA;
- `classification`: unresolved labels are present;
- `rounding`: the difference is within the bound implied by published precision, 0.5 × 10^−decimals × number of terms;
- `unexplained`.

Child rows absent in a year are treated as "not reported" rather than zero. Examples: offshore wind
before 2012, and solar thermal (0.2 MW), which appears only in 2012–2017.

A separate integrity check, `irena_total_equals_component_sum`, confirms that the strict component
sum equals the reported "Renewable energy" total in all 26 years. A test reproduces the
double-counting error that the old mapping would have caused (Solid biofuels + Other solid biofuels).

### 4b. Indicative capacity factors (`results/tables/capacity_factors.csv`)

For generation G (Ember, TWh), capacity C (IRENA, GW) and hours h_t (8,760, or 8,784 in leap
years):

    cf_end_of_year  = G × 1000 / (C_t × h_t)
    cf_avg_capacity = G × 1000 / (((C_(t−1) + C_t) / 2) × h_t)

Values are fractions. `*_pct` columns are the same values × 100. The 2000 average-capacity value is
NA because there is no 1999 capacity.

Values outside a broad screen are flagged, not removed:
- solar 5–25%;
- wind 10–45%.

Wind in 2001–2003 and 2005 is flagged; these years had tiny early fleets with commissioning during
the year.

Limitations:
- **Commissioning dates are unknown.** The end-of-year method understates the factor in
  fast-growing years. The two-point average assumes uniform commissioning during the year.
- **Coverage differs.** Ember generation may include estimated behind-the-meter PV, while IRENA
  capacity covers on-grid installations. KPX excludes self-generation from both generation and
  capacity.
- The factors are **not corrected for curtailment, degradation or weather**. They are descriptive
  and are not model inputs.

Solar, average-capacity method:
- 2018–2024: 17.0–18.3%;
- 2025: **15.2%**.

The 2025 drop reflects the open issue that Ember's 2025 solar generation growth (~1%) is
inconsistent with IRENA capacity growth (+13.7%); the cause is not established (§5).

## 5. Cross-source findings (`data/processed/cross_source_discrepancies.csv`)

| Comparison | Years | Result | Interpretation |
|---|---|---|---|
| Ember total vs KPX 060101 "Utilities + non-utility in common use" | 2000–2025 | Within ±1.1% in every year | KPX's broadest total matches Ember's national denominator. Ember's denominator is appropriate. |
| Ember total vs KPX 060101 utilities-only total | 2000–2025 | KPX 5.4% lower on average | KPX excludes self-generation and non-utility generation. **The narrower KPX total must not be used as the denominator.** |
| Nuclear | 2000–2025 | Identical (0.0%) | Same plants |
| Hydro (excl. pumped storage) | 2018–2025 | Identical | Confirms Ember excludes pumped storage |
| Wind | 2018–2025 | ≈ −0.3% (2024: −9.6%) | 2024 gap is unexplained and flagged |
| Solar | 2018–2024 | KPX 12–19% lower | KPX excludes self-generation and behind-the-meter PV; Ember includes an estimate |
| Solar | **2025** | **KPX = Ember (37.87 vs 37.86 TWh)** | **Caution:** Ember's 2025 solar grows only 1% on 2024 although IRENA capacity rose 3.7 GW (+13.7%). The cause is not established; no independent evidence shows the value to be provisional. Documented as a research limitation; re-checked against later releases. |
| Bioenergy | 2018–2025 | KPX 33–54% lower | **Unresolved.** Possible causes: co-firing, waste, fuel cells or self-generation in Ember's KOR series. Requires Ember methodology review. |
| Capacity: Ember vs IRENA (solar, wind, hydro) | 2010–2025 | Within ±0.9% (larger % only for tiny pre-2010 values, e.g. 4 MW vs 0.00 GW) | Ember's capacity equals IRENA's rounded to 0.01 GW. The former interim series was effectively IRENA at lower precision. |
| Capacity: Ember vs IRENA (bioenergy) | 2000–2025 | Ember 2–33% lower | Different bioenergy scope. Total renewable is 0.3–7.0% lower. |
| Capacity: KPX vs IRENA (solar) | 2018–2025 | −7.4% (2018) to +3.4% (2021) | Scope (utility facilities only) and reference date |
| Capacity: KPX vs IRENA (bioenergy) | 2018–2025 | KPX 77% lower (2018), narrowing to 9% lower (2025) | KPX bioenergy and landfill gas versus IRENA's solid, liquid and gas biofuels and renewable waste. Consistent with the unresolved bioenergy *generation* gap. |
| Capacity: KPX vs IRENA (total renewable) | 2018–2025 | −17% (2018) → within ±0.4% from 2022 | Converges as bioenergy scopes align |

Full year-by-year table: `results/tables/capacity_reconciliation.csv`. It has columns for IRENA,
the IRENA component sum, Ember, KPX, absolute differences and % differences. A % difference is NA
where IRENA is 0.

**Open issues** are recorded in `config/study.yaml → open_issues`:
- `ember_2025_solar_generation`
- `bioenergy_ember_vs_kpx`

While they remain open, overall readiness is **READY WITH OPEN DISCREPANCIES**, even though data
acquisition is complete.

## 6. Window statistics (`results/window_comparison.csv`)

Windows: 2000–2025, 2010–2025 and 2020–2025 (from `config/study.yaml`).

- **Average annual change** = (end − start) / (end year − start year), using observed endpoints.
- **Mean net additions** = the mean of observed annual net additions. The sample size is reported.
- **CAGR** is calculated only when both endpoints are > 0.
- **OLS trend** (`renewable_share_pct ~ year`) is estimated on observed years only. The output
  reports the slope (pp per year), standard error, HAC(1) standard error, 95% CI, R² and
  Durbin–Watson.
  - Durbin–Watson is 0.09 (2000–2025) and 0.31 (2010–2025), which indicates strong serial
    correlation.
  - Adoption is nonlinear and policy regimes shift over time.
  - These fits are **descriptive only**. They are not forecasts of 2035 outcomes or commissioning
    probabilities, and not causal policy estimates.

## 7. Never done

The pipeline never:
- interpolates or extrapolates missing values;
- combines partial-year data with annual totals;
- overwrites one source's values with another's;
- invents versions, publication dates or DOIs;
- creates placeholder CSVs as if a download had succeeded.
