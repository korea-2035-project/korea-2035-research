# PART B — Appendix A: Derivation of Annual Construction Limits

**Status: every number below is recalculated from archived source files and then compared with the model inputs. All values were verified (Part F gives the item-by-item audit).**

## A.1 Government capacity outlook (source data)

| Year | Solar PV (GW) | Wind, combined (GW) | Other renewables (GW) | Total (GW) |
|---|---|---|---|---|
| 2025 | 32.0 | 3.0 | 4.0 | 39.0 |
| 2030 | 55.7 | 18.3 | 4.0 | 78.0 |
| 2036 | 72.9 | 35.5 | 4.0 | 112.5 |

*Source:* MOTIE (2025), *(별첨) 제11차 전력수급기본계획 (2024~2038) 주요내용* [Annex: main contents of the 11th Basic Plan for Electricity Supply and Demand], published 21 February 2025, **p. 5**, table "11차 전기본 재생에너지 보급전망 (단위: GW)" [11th Basic Plan renewable energy deployment outlook, GW].
- **Basis:** end-of-year rated capacity.
- **Wind:** reported as one combined onshore + offshore figure.
- **"Other renewables":** 4.0 GW in every year; not used by the model.
- **Archived copy:** `data/raw/phase2/motie_11th_bp_annex_pdf/motie_11th_bp_annex_pdf__023736c53f6f.pdf`.
- **Retrieved:** 9 Nov 2026.
- **URL:** https://www.motir.go.kr/attach/down/095a2dda9c864e1d90d751f7668a1117/fcb25bf4e6a063fd16f073fb33c181d7/13055e35ba7465cb478c5b4be490c5a8
- **Context:** the same table gives 2038 as 77.2 / 40.7 / 4.0 / 121.9 GW.

## A.2 Equation and worked calculations

Average annual net capacity change of technology group *i* between years *a* and *b*:

  B_i,(a→b) = (K_i,b − K_i,a) / (b − a)            (A.1)

| Group | Period | Formula | Capacity change (GW) | Divisor (yr) | Rate (GW/yr) | Built in model over 5 yr (GW) |
|---|---|---|---|---|---|---|
| Solar PV | 2026-2030 | (K2030 - K2025) / 5 | 55.7 - 32.0 = 23.7 | 5 | 4.7400 | 23.700 |
| Solar PV | 2031-2035 | (K2036 - K2030) / 6 | 72.9 - 55.7 = 17.2 | 6 | 2.8667 | 14.333 |
| Wind (onshore + offshore combined) | 2026-2030 | (K2030 - K2025) / 5 | 18.3 - 3.0 = 15.3 | 5 | 3.0600 | 15.300 |
| Wind (onshore + offshore combined) | 2031-2035 | (K2036 - K2030) / 6 | 35.5 - 18.3 = 17.2 | 6 | 2.8667 | 14.333 |

**Verification.**
- The recomputed rates equal the model's input file `results/section3_4_model_documentation/annual_construction_limits.csv` (scenario B-e4). The maximum absolute difference is 0.0e+00 GW/yr.
- The 2031–2035 solar and wind rates are identical because both groups gain exactly 17.2 GW between 2030 and 2036.
- Display rounding: 4.74 and 3.06 are exact. 2.8667 is shown as 2.87.

**Implied totals for 2026–2035:**
- **Solar:** 5 × 4.74 + 5 × 2.8667 = **38.0333 GW**. This equals the government-plan solar addition in Table 3 (38.0 GW).
- **Wind (combined):** 5 × 3.06 + 5 × 2.8667 = **29.6333 GW** (12.24 onshore + 17.39 offshore in the LP solution).

**Limitation.** The 2030→2036 change (17.2 GW) is divided by **6** years but applied to only **5** model years (2031–2035). The model therefore builds 5 × 2.8667 = 14.33 GW in 2031–2035, not 17.2 GW. That is the plan's average pace, not its 2035 level. The plan's implied stock at end-2035 cannot be read from the source, which reports 2030 and 2036 only.

## A.3 Historical construction rates (observed)

Net additions are the year-on-year changes in IRENA end-of-year installed capacity.
- **Source:** IRENA (2026), *Renewable Capacity Statistics 2026*, statistics extract 2026 H1 (IRENASTAT "Electricity Installed Capacity (MW)").
- **Processed file:** `data/processed/korea_capacity_2000_2025.csv`.
- **Years used:** the eight annual changes 2018–2025.

| Year | Solar net additions (GW) | Onshore wind (GW) | Offshore wind (GW) |
|---|---|---|---|
| 2018 | 2.0678 | 0.1317 | 0.0275 |
| 2019 | 3.1459 | 0.1912 | 0.0000 |
| 2020 | 3.9082 | 0.0885 | 0.0630 |
| 2021 | 3.1495 | 0.0637 | 0.0000 |
| 2022 | 2.6200 | 0.2298 | 0.0070 |
| 2023 | 3.0031 | 0.2158 | 0.0030 |
| 2024 | 3.1520 | -0.0036 | 0.1000 |
| 2025 | 3.6661 | 0.1895 | 0.0000 |

| Technology | Median (sustained) GW/yr | Max 5-yr mean GW/yr | Peak GW/yr | Minimum GW/yr |
|---|---|---|---|---|
| solar | 3.1477 | 3.1666 | 3.9082 | 2.0678 |
| onshore | 0.1606 | 0.1578 | 0.2298 | -0.0036 |
| offshore | 0.0050 | 0.0346 | 0.1000 | 0.0000 |

- **Table 2 of the essay** uses the **median** (sustained) rates: solar 3.15, onshore 0.16 and offshore 0.005 GW/yr.
- **Offshore median.** Offshore additions are lumpy (0.10 GW in 2024, zero in most years), so the median of 0.005 GW/yr is a *sustained* benchmark. The peak is 0.10 GW/yr.
- **Net, not gross.** These are net changes (additions minus retirements), and they are benchmarks, not physical limits.

## A.4 Allocation of combined wind between onshore and offshore

The plan gives only a combined wind figure, so the model imposes one shared constraint for each year *t*:

  x_onshore,t + x_offshore,t + Σ_(p ∈ wind projects) z_p,t ≤ m · B_wind,t            (A.2)

**There is no separate onshore or offshore limit.** The split is chosen by the optimisation under two rules:
1. **Timing rule.** In the government-plan scenario, unnamed offshore capacity is not permitted before 2030. This is a model assumption about offshore lead times. So in 2026–2029 the whole wind allowance goes to onshore.
2. **Objective.** From 2030 the LP first minimises the shortfall and then the total GW. Offshore has the higher capacity factor (0.30 vs 0.2128) and so generates more per GW, which means the LP fills the 2030–2035 wind allowance with offshore.

LP solution by year, in GW added (government-plan m = 1 and accelerated m = m*). The m* columns are scaled by 1.3019144:

| year | plan m=1 solar (GW) | plan m=1 onshore (GW) | plan m=1 offshore (GW) | accelerated m* solar (GW) | accelerated m* onshore (GW) | accelerated m* offshore (GW) |
|---|---|---|---|---|---|---|
| 2026 | 4.7400 | 3.0600 | 0.0000 | 6.1711 | 3.9839 | 0.0000 |
| 2027 | 4.7400 | 3.0600 | 0.0000 | 6.1711 | 3.9839 | 0.0000 |
| 2028 | 4.7400 | 3.0600 | 0.0000 | 6.1711 | 3.9839 | 0.0000 |
| 2029 | 4.7400 | 3.0600 | 0.0000 | 6.1711 | 3.9839 | 0.0000 |
| 2030 | 4.7400 | 0.0000 | 3.0600 | 6.1711 | 0.0000 | 3.9839 |
| 2031 | 2.8667 | 0.0000 | 2.8667 | 3.7322 | 0.0000 | 3.7322 |
| 2032 | 2.8667 | 0.0000 | 2.8667 | 3.7322 | 0.0000 | 3.7322 |
| 2033 | 2.8667 | 0.0000 | 2.8667 | 3.7322 | 0.0000 | 3.7322 |
| 2034 | 2.8667 | 0.0000 | 2.8667 | 3.7322 | 0.0000 | 3.7322 |
| 2035 | 2.8667 | 0.0000 | 2.8667 | 3.7322 | 0.0000 | 3.7322 |

The onshore/offshore split is therefore **a modelling outcome driven by these assumptions, not a government projection**.

## A.5 Plan capacity basis vs the observed 2025 baseline

| technology | plan_2025_gw (MOTIE outlook) | observed_end_2025_gw (IRENA 2026) | difference_gw |
|---|---|---|---|
| Solar PV | 32.000 | 30.346 | -1.654 |
| Wind (onshore + offshore) | 3.000 | 2.451 | -0.549 |
|   of which onshore | – | 2.205 | – |
|   of which offshore | – | 0.246 | – |

- **Plan basis.** The 11th Basic Plan's 2025 figures (32.0 / 3.0 GW) are an *outlook* published in February 2025.
- **Model basis.** The optimisation starts from the *observed* end-2025 stock (IRENA 2026: 30.35 GW solar; 2.20 GW onshore; 0.25 GW offshore).
- **Only increments are used.** The model takes the plan's *increments*, not its levels, so the 1.65 GW solar and 0.55 GW wind differences in the 2025 starting point do not enter the construction limits. They do mean that the modelled 2035 stocks (68.4 GW solar; 32.1 GW wind under plan rates) sit below the plan's implied levels.
- **Offshore baseline.** IRENA's offshore figure (0.246 GW) is below the 0.292 GW of named operating projects in the register (Appendix B). The model uses IRENA, which is the conservative choice.

## A.6 The 30.19 % acceleration factor (λ* = 1.3019)

**Definition.** λ is a single multiplier applied to *all* plan-derived construction allowances: solar and combined wind, in every year (essay Equation 22). λ* is the smallest λ for which the LP's shortfall is zero, i.e. 2035 renewable generation reaches 207.45 TWh.

**How it was obtained.**
- The LP is solved repeatedly, with bisection on λ: `scripts/economics/phase1_investment.py: refine_m`, tolerance 1 × 10⁻⁷, shortfall test s* ≤ 1 × 10⁻⁹ TWh.
- The earlier committed value 1.30371 came from a coarser bisection (tolerance 0.005, `optimise.required_multiplier`). It is an upper bound on λ*.

**Independent closed-form check (this package).**
- Under plan rates, every construction allowance binds and no other constraint does.
- 2035 generation is therefore linear in λ: **R(λ) = C0 + λ·S**.

| quantity | value | derivation |
|---|---|---|
| Generation in 2035 that does not depend on new construction, C0 (TWh) | 60.441343 | h + 8.76*sum_t CF_t*K0_t = 15.754941 + 8.76*(0.150208*30.346364 + 0.212784*2.20463 + 0.30*0.246) |
| Generation from one 'unit' of plan-rate construction, S (TWh per multiplier unit) | 112.917299 | 8.76*[CF_solar*36.6 + CF_onshore*12.24 + CF_offshore*15.96] GW (weighted additions, 2035 additions weighted 0.5) |
| Government-plan generation R(1) = C0 + S (TWh) | 173.358642 | closed form |
| Required generation 0.30 x 691.5 (TWh) | 207.450000 | Equation (3) |
| Closed-form multiplier m* = (207.45 - C0)/S | 1.301914 | valid because every cap binds and nothing else does |
| LP bisection multiplier (Phase One record, tolerance 1e-7) | 1.301914 | phase1_investment/model_runs_record.csv |
| LP bisection multiplier re-run here | 1.301914 | bisection on s*(m) <= 1e-9, tol 1e-7 |
| Earlier committed (coarser) multiplier | 1.303710 | bisection tolerance 0.005 in optimise.required_multiplier |

- **Result.** The closed form and the LP agree to 9.1e-09.
- **Rounding.** λ* = 1.3019144, which rounds to **1.3019 (+30.19 %)**.
- **Generation check.** The government-plan generation R(1) = 173.3586 TWh equals the LP result (173.36 TWh).

**Interpretation.** λ* is a property of this model and its assumptions:
- the 0.30 offshore capacity factor;
- the 2030 offshore start;
- the half-year weight for 2035 additions;
- total generation of 691.5 TWh.

It is not a forecast. A 30.19 % uplift applies equally to solar and wind; other combinations, such as more solar and less wind, could also close the gap.

## A.7 Assumptions and limitations of treating plan averages as annual limits
1. **Averages, not ceilings.** The plan publishes capacity *levels*, not annual build ceilings. The limits are average net changes, and the essay rightly says they are not official annual ceilings.
2. **Constant within each period.** Deployment within each period is assumed to be constant, with no front- or back-loading. Real deployment is lumpy, especially offshore.
3. **Six-year divisor.** 2031–35 uses the 2030–36 average (six-year divisor) over five years (A.2).
4. **Net, not gross.** Gross construction would be higher because of retirements and repowering.
5. **Combined wind limit.** Onshore can substitute fully for offshore and vice versa. The split is a model outcome (A.4).
6. **One multiplier.** λ applies uniformly to solar and wind.
7. **Annual model.** No grid, permitting or supply-chain limits are represented, beyond what is implicit in the plan's figures.
