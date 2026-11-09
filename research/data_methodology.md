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
| Primary capacity | IRENA IRENASTAT | **Not retrieved.** PxWeb timed out and irena.org returned HTTP 403 | Import route implemented: `import-irena` |
| Interim capacity | Ember `Capacity (GW)` | 2000–2025 (1999 blank) | Flagged in every output (`is_interim_source`, `capacity_is_interim`, figure titles) |
| Validation | KPX EPSIS 060101 / 060102 / 020702 | 060101: 1961–2025; 060102 and 020702: **2018–2025 only** | Never substituted for Ember or IRENA values |

## 3. Renewable inclusion and exclusion (generation-based target)

| Category / label | Publisher | Counted as renewable? | Rationale and analytical effect |
|---|---|---|---|
| Solar | Ember, KPX 태양에너지, IRENA solar PV | Yes | |
| Wind (onshore + offshore) | Ember, KPX 풍력 | Yes, as `wind_unspecified` | Neither source splits onshore and offshore, so no split is imputed |
| Hydro, conventional | Ember Hydro, KPX 수력 | Yes | Ember hydro equals KPX 수력 (general + small hydro) to within 0.0% (2018–2025). Ember therefore **excludes pumped storage**. |
| Pumped storage | KPX 양수, IRENA "Pumped storage" | **No** | Storage, not primary renewable generation. Including it would add about 4.4 TWh (≈0.7 pp) in 2025. |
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

- Net additions are ΔP_t = P_t − P_(t−1), computed only when **both consecutive years are observed**
  in the same series. They are **net** changes, not gross builds.
- Negative values (retirements or revisions) are kept and flagged `negative_net_change_review`.
  There are 27 such rows in the Ember interim series; most are fossil, nuclear or aggregates.
  Five are renewable components:
  - bioenergy: 2003 (−0.02 GW), 2007 (−0.01 GW), **2021 (−0.90 GW)**
  - hydro: 2022 (−0.01 GW)
  - wind: 2004 (−0.01 GW)

  The 2021 bioenergy drop is large enough to need source review.
- Growth % = 100 × ΔP_t / P_(t−1) only where P_(t−1) > 0. It is NA otherwise.
- **Year 2000 net additions are NA.** Ember's 1999 capacity is blank, and no IRENA 1999 value has
  been obtained. Figure 4 therefore begins in 2001.
- Ember capacity is published to 0.01 GW, so small technologies such as wind before 2005 move in
  10 MW steps.
- For IRENA, publisher aggregates ("Solar energy", "Wind energy", "Bioenergy", "Total renewable
  energy") are preferred when present. Otherwise leaf technologies are summed, never together with
  their parent or sub-splits (on-grid and off-grid). Pumped storage is excluded.
- The KPX capacity table does not state its reference date (end of year).

## 5. Cross-source findings (`data/processed/cross_source_discrepancies.csv`)

| Comparison | Years | Result | Interpretation |
|---|---|---|---|
| Ember total vs KPX 060101 "Utilities + non-utility in common use" | 2000–2025 | Within ±1.1% in every year | KPX's broadest total matches Ember's national denominator. Ember's denominator is appropriate. |
| Ember total vs KPX 060101 utilities-only total | 2000–2025 | KPX 5.4% lower on average | KPX excludes self-generation and non-utility generation. **The narrower KPX total must not be used as the denominator.** |
| Nuclear | 2000–2025 | Identical (0.0%) | Same plants |
| Hydro (excl. pumped storage) | 2018–2025 | Identical | Confirms Ember excludes pumped storage |
| Wind | 2018–2025 | ≈ −0.3% (2024: −9.6%) | 2024 gap is unexplained and flagged |
| Solar | 2018–2024 | KPX 12–19% lower | KPX excludes self-generation and behind-the-meter PV; Ember includes an estimate |
| Solar | **2025** | **KPX = Ember (37.87 vs 37.86 TWh)** | **Caution:** Ember's 2025 solar grows only 1% on 2024 although capacity rose 3.7 GW. The 2025 Ember value may be provisional or narrower in scope, which would understate the 2025 share. Re-check against a later Ember release. |
| Bioenergy | 2018–2025 | KPX 33–54% lower | **Unresolved.** Possible causes: co-firing, waste, fuel cells or self-generation in Ember's KOR series. Requires Ember methodology review. |
| Capacity, solar (Ember interim vs KPX) | 2018–2025 | −7% to +3% | Differences in scope and reference date |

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
