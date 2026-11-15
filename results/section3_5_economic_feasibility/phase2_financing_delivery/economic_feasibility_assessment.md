# Economic feasibility assessment: financing, revenues and delivery (Phase Two)

**Central question.** Are South Korea's financing conditions, market arrangements and project-delivery capabilities
sufficient to support the additional renewable investment needed for 30% renewable generation by 2035?

## Inputs carried from Phase One (reproduced, unchanged)
- **Generation CAPEX, IRENA 2025 central (2025 USD):**
  - government plan USD 88.29 bn;
  - accelerated (m\* = 1.3019) USD 114.95 bn;
  - **increment USD 26.66 bn**.
- **With the Korean offshore median (4,550 USD/kW):** 116.46 / 151.62 / **35.16 bn**.
- **Generation:** 173.36 TWh (25.1%) vs 207.45 TWh (30.0%).
- **Reproduction:** to 1e-9 USD bn from `phase1_investment/annual_capex.csv`.

## 1. Four distinct questions

| Dimension | Question | Evidence type | Finding |
|---|---|---|---|
| **Technological possibility** | Can the system physically reach 207.45 TWh? | Annual LP (Section 3.3) | Yes, under the model's assumptions, if construction rates rise ~30% above plan |
| **Capital requirement** | How much generation capital? | Phase One | USD 26.7–35.2 bn extra (115–152 bn total), 2026–35 |
| **Commercial attractiveness** | Do revenues recover that capital at plausible financing costs? | Annualised costs; price evidence | **Solar:** yes on available evidence. **Offshore:** doubtful at Korean costs; awarded prices undisclosed |
| **Delivery feasibility** | Can projects reach financing and COD by 2035? | Register; case studies | **Weakest link.** Verified new offshore is 5.0 GW of the 22.6 GW required |

These are kept separate. A positive answer on one does not imply the next.

## 2. Financing costs (RQ1)

**Price basis.** Phase One CAPEX is in constant 2025 USD, so all discount rates are **real**. LBNL's 4.5% nominal WACC
(2% inflation) gives 2.45% real by the Fisher relation. It is a documented modelling assumption of Moon, Baik & Park
(2025), not an observed project rate.

Annualised capital recovery = CAPEX × CRF, with 30-yr lives (USD bn/yr, real 2025):

| Rate (real) | CRF (30 yr) | Gov plan | Accelerated | **Increment** | Increment, Korean offshore |
|---|---|---|---|---|---|
| 2.45% (LBNL, documented) | 0.0475 | 4.19 | 5.46 | **1.27** | 1.67 |
| 5% (illustrative) | 0.0651 | 5.74 | 7.48 | **1.73** | 2.29 |
| 8% (illustrative) | 0.0888 | 7.84 | 10.21 | **2.37** | 3.12 |
| 11% (illustrative) | 0.1150 | 10.16 | 13.22 | **3.07** | 4.04 |

- **Size of the financing effect.** Moving from 5% to 11% raises the annual capital charge by **77%** (CRF ratio
  0.1150 / 0.0651).
  - That is a larger effect than the ±20% CAPEX range of Phase One.
  - It is comparable to the switch from global to Korean offshore costs (+32%).
  - The cost of capital is therefore a first-order driver of the economic burden.
- **25-yr offshore life.** Raises the increment by 2–6%; this is second-order.
- **What these figures are not.** They are not debt-service schedules, cash flows or tariffs. They exclude O&M
  (offshore FOM about USD 105/kW-yr in LBNL), network, storage and construction-period financing (LBNL factors
  1.027–1.073 × OCC).
- **Observed financing context:**
  - **Policy rate.** The Bank of Korea base rate was 2.50% until mid-2026, then raised to 2.75% (16 Jul) and 3.00%
    (27 Aug); held in October. The rising-rate environment works against the low-WACC case.
  - **Sinan Wui.** Financed at 85% debt (KRW 2.89 tn) by 18 domestic institutions, including the state-linked
    National Growth Fund.
  - **Jeonnam 1.** Raised KRW 615 bn of non-recourse debt from 9 lenders.
  - **Undisclosed.** No loan pricing is disclosed for either project.

## 3. Revenues (RQ2)
See `revenue_framework.md`.

- **Price history.**
  - Historical SMP is volatile: 68.7–196.8 KRW/kWh (2020–22).
  - The offshore auction ceiling is 176,565 KRW/MWh (nominal, 20 yr, not indexed).
  - Offshore awarded prices are not published.
- **Capital recovery at 8% real** (illustrative, capital only):
  - offshore requires about 141 (IRENA costs) to 219 (Korean costs) thousand KRW/MWh with 30-yr recovery, and 162–251
    with recovery inside the 20-yr contract;
  - indicative FOM adds about 57.
- **Comparison with the ceiling.** At Korean costs the ceiling is below capital-plus-FOM at every illustrative rate.
  This is consistent with Firefly's failure and with the reliance on policy-linked finance, but not proof of a gap.
- **Solar.** Solar's 2026 average fixed price (146,920 KRW/MWh) exceeds capital recovery plus FOM at all tested rates
  using IRENA costs.
- **Policy transition.** The RPS is being replaced by an auction-based contract market (reported law passage August
  2026; transition to about 2030). That is policy-transition risk exactly when the additional capacity must reach FID.

## 4. Delivery pipeline (RQ3)

The register is deduplicated: asset-phase rows only (umbrella and duplicate rows dropped), with each project counted
once at its highest verified milestone.

| Highest milestone | Projects | GW | GW with COD ≤ 2035 (central dates) | GW with COD ≤ 2035 (accelerated dates) |
|---|---|---|---|---|
| Operating by 2025 (already in K0) | 4 | 0.29 | — | — |
| Construction | 2 | 0.75 | 0.75 | 0.75 |
| FID only | 0 | 0 | 0 | 0 |
| Auction/offtake (not financing) | 16 | 4.25 | 4.25 | 4.25 |
| Permitting/grid approvals | 4 | 4.45 | 0 | 4.45 |
| Early-stage only | 8 | 3.91 | 0 | 3.91 |
| No verified milestone | 65 | 27.52 | 0.36 | 19.15 |
| Terminal (cancelled/withdrawn) | 59 | 27.98 | — | — |

- **Requirement vs evidence:**
  - the accelerated case needs **22.6 GW** of new offshore by 2035 (gov plan 17.4 GW), commissioned at 3.7–4.0 GW/yr
    from 2030;
  - verified new capacity (construction + auction/offtake) is **5.0 GW (22%)**;
  - of that, only 0.39 GW (Sinan Wui) has documented financing.
- **Even the verified 5.0 GW is fragile.**
  - The 2024 award cohort originally included Firefly (0.75 GW), which failed after award and is now classed terminal.
  - Among the remaining 2024 awards, only Taean has a reported signed offtake contract, and none has a reported
    financial close.
- **Pace.** Korea has commissioned about 0.3 GW of offshore wind in total to date. The required rate is more than ten
  times any annual rate achieved.
- **Lead times.** Jeonnam 1 took about 8 years from licence to COD. Capacity commissioned by 2035 must therefore
  already be in permitting or early development; much of the register's in-horizon capacity under accelerated dates
  (19.2 GW) has no verified milestone.
- **Policy measures.** The Offshore Wind Special Act (in force March 2026) and the 1.8 GW 2026 tender may shorten
  permitting, but no project has yet been delivered under them.

## 5. Delay sensitivity (mechanical; not a forecast)

The schedule is the accelerated min-GW schedule. The LP's CFs and weights are used (2026–34 = 1.0, 2035 = 0.5, after
2035 = 0); the whole annual generation of delayed projects is not subtracted.

| Case | RE 2035 (TWh) | Loss (TWh) | RE share (%) |
|---|---|---|---|
| No delay | 207.45 | 0 | 30.0 |
| Offshore +1 yr | 197.64 | 9.81 | 28.6 |
| Offshore +2 yr | 187.83 | 19.62 | 27.2 |
| Offshore +3 yr | 178.03 | 29.42 | 25.7 |
| All technologies +1 yr | 192.73 | 14.72 | 27.9 |
| All technologies +2 yr | 178.01 | 29.44 | 25.7 |

A single year of offshore slippage, which is common internationally and in Korea, removes 1.4 percentage points; three
years would bring the outcome close to the government-plan level (25.1%).

## 6. Sensitivities summary

| Factor | Effect | Source file |
|---|---|---|
| Global vs Korean offshore CAPEX | Increment 26.7 → 35.2 bn (+32%); offshore share 58 → 68% | Phase One |
| Financing cost 5 → 11% real | Annual increment 1.73 → 3.07 bn/yr (IRENA); +77% | financing_sensitivity.csv |
| Offshore life 30 → 25 yr | +2–6% | financing_sensitivity.csv |
| Offshore share | Offshore is 58–70% of incremental annualised cost | financing_sensitivity.csv |
| Delayed commissioning | −9.8 TWh per year of offshore delay | delay_sensitivity.csv |
| Modelled vs verified investment | 22.6 GW modelled vs 5.0 GW verified new offshore | project_financing_evidence.csv |

## 7. Conclusion

**Established:**
- The incremental capital (USD 27–35 bn, about USD 3 bn/yr) is modest relative to the Korean financial system.
- A single domestic project (Sinan Wui) raised about USD 2.4 bn in 2026.
- A working 20-yr fixed-price contract route exists and has delivered fixed-bottom offshore projects.
- Solar economics appear adequate.

**Uncertain or adverse:**
- **Offshore revenue adequacy at Korean costs.** Awarded prices are undisclosed, the ceiling is non-indexed, and the
  illustration suggests a gap.
- **The RPS transition.** The revenue model is changing during 2026–30.
- **The cost of capital.** It is rising.
- **Above all, delivery.** Verified new offshore capacity covers 22% of the requirement, financing covers 2%, and the
  required build rate has never been approached.

**Overall.** The 30% target is **technologically possible and financeable in aggregate, but not demonstrably
deliverable**. The binding constraint is not the quantity of capital. It is the conversion of offshore wind awards
into financed, constructed projects at a pace roughly ten times historical experience, under revenue rules that are in
transition.

## Limitations
1. **Discount rates.** The 5/8/11% rates are illustrative. No observed Korean project WACC or loan pricing is public.
2. **Revenue evidence.** Offshore awarded prices, REC weights and realised revenues are not public. The
   revenue-adequacy illustration is capital-only and hypothetical, with no NPV/IRR.
3. **Policy dates.** The RPS-reform dates rest on secondary press with inconsistent dates; the official gazette was not
   verified.
4. **REC and solar prices.** These are from a secondary industry source (Haezoom), not archived primary data.
5. **The register.** Status as of November 2026; milestone classes depend on public evidence, and private financings
   may be missed. In-horizon capacity uses register COD windows (Section 3.3 tiers C3/C4), not forecasts.
6. **Mixed price bases.** The Korean offshore median has mixed scopes (n = 5). LBNL FOM and OCC are 2023 USD,
   unconverted.
7. **Exclusions.** O&M, grid and network reinforcement, storage, curtailment, construction-period financing, taxes and
   subsidies are all excluded.
8. **Delay sensitivity.** It is mechanical and applied outside the LP; no re-optimisation (for example, substituting
   solar for delayed offshore) is performed.
9. **Citation correction.** The LBNL study is Moon, Baik & Park (2025), *Energy Strategy Reviews* 62:101897. Phase One
   files cite it as "(2026)" and are left unchanged by instruction.
