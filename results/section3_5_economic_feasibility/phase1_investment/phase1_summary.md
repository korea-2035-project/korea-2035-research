# Economic Feasibility, Phase One: generation investment required for 30% renewables by 2035

## Objective
How much additional generation capital investment is required, beyond government-planned renewable deployment, to
reach 207.45 TWh of renewable electricity in 2035?

## Methods and data
**Capacity additions.**
- Source: the validated annual capacity-expansion LP, re-solved read-only (code unchanged since `94bffbe`).
- **Scenario A:** the 11th Basic Plan's net construction rates (B-e4, m = 1).
- **Scenario B:** the *same* caps scaled by the minimum uniform multiplier at which the target is met:
  - m\* = **1.3019**, refined from the committed bisection bound of 1.304;
  - the multiplier changes construction limits, not costs.
- All other assumptions are identical across the two scenarios. The portfolio is the model's minimum-capacity
  solution, which at the refined m\* equals the minimum-CAPEX solution.

**Costs.**
- **Central:** IRENA's 2025 global weighted-average total installed costs, in 2025 USD: solar PV 667, onshore wind 976,
  offshore wind 2,931 USD/kW.
- **Sensitivity:** ±20% (illustrative).
- **Separate benchmarks:**
  - IRENA 2024, in 2024 USD;
  - the median of five Korean offshore project costs, CPI-adjusted to 2025 KRW and converted at the OECD 2025 average
    of 1,422.44 KRW/USD: 4,550 USD/kW;
  - LBNL's Korea-specific overnight costs, in 2023 USD.
- **Method:** investment = new capacity × installed cost, attributed to the commissioning year.

## Essay-ready comparison (central costs, 2025 USD)

| Measure | Government plan | Accelerated deployment | Difference |
|---|---:|---:|---:|
| Renewable generation in 2035 (TWh) | 173.4 | 207.45 | +34.1 |
| Solar additions, 2026–2035 (GW) | 38.0 | 49.5 | +11.5 |
| Onshore wind additions (GW) | 12.2 | 15.9 | +3.7 |
| Offshore wind additions (GW) | 17.4 | 22.6 | +5.3 |
| Total capital investment (USD bn, 2025 prices) | 88.3 | 115.0 | **+26.7** |
| Offshore wind share of investment (%) | 57.7 | 57.7 | — |

**Investment results.**
- **Increment by technology:** offshore wind USD 15.4 bn (58%), solar USD 7.7 bn (29%), onshore wind USD 3.6 bn (14%).
- **Annual attribution:** the accelerated case rises from USD 8.0 bn a year (2026–29) to USD 15.8 bn in 2030 and
  USD 13.4 bn a year from 2031. These are commissioning-year attributions, not cash flows.

**Cost sensitivity.**

| Cost basis | Gov. plan (USD bn) | Accelerated (USD bn) | Additional (USD bn) | Offshore share (%) |
|---|---:|---:|---:|---:|
| IRENA 2025 −20% (illustrative) | 70.6 | 92.0 | 21.3 | 57.7 |
| **IRENA 2025 central** | **88.3** | **115.0** | **26.7** | **57.7** |
| IRENA 2025 +20% (illustrative) | 106.0 | 137.9 | 32.0 | 57.7 |
| IRENA 2025 with Korean offshore median (4,550 USD/kW) | 116.5 | 151.6 | 35.2 | 68.0 |
| IRENA 2024 (2024 USD; comparison) | 88.6 | 115.4 | 26.8 | 56.0 |
| LBNL Korea OCC (2023 USD; comparison) | 149.9 | 195.2 | 45.3 | 57.8 |

## Interpretation (about 180 words)
Meeting 30% under the model's assumptions needs construction limits about 30% above the government's planned rates.
That means an extra 20.4 GW of renewable capacity by 2035: 11.5 GW of solar, 3.7 GW of onshore wind and 5.3 GW of
offshore wind.

At IRENA's 2025 global installed costs, this adds about USD 26.7 bn (2025 prices) to the USD 88.3 bn implied by the
government plan, for a total of about USD 115 bn of generation investment between 2026 and 2035.

Offshore wind accounts for nearly 58% of the investment while providing only about a quarter of the added capacity,
because it costs about four times as much per kilowatt as solar.

The estimate is sensitive to costs. An illustrative ±20% range gives USD 21–32 bn. Korean offshore projects report
costs about 55% above IRENA's global average; on that basis the increment rises to about USD 35 bn, and Korea-specific
overnight costs imply about USD 45 bn.

These figures cover generation capital only. They exclude grid, storage, financing and operating costs, and they rely
on offshore capacity with no identified projects. Calculating the investment therefore does not show that the target
is economically feasible.

## Lecture 5 concepts applied
- **Capital investment.** Upfront, commissioning-year CAPEX of new generation.
- **Fixed vs variable costs.** CAPEX is a fixed, upfront cost. Fixed O&M and variable costs, including curtailment
  effects, are not yet included.
- **Opportunity cost.** The extra USD 27–45 bn competes with other uses of capital, such as grid, storage and
  efficiency. No numerical opportunity cost is assigned, because no evidence was assembled for one.
- **Counterfactual.** The comparison is accelerated deployment against the government plan. The increment is the
  additional generation investment associated with the target under the model's assumptions.

## Main limitations
1. **Global costs.** IRENA's costs are global averages. Korean offshore evidence (n = 5, mixed scopes) is 1.5–2.1×
   higher.
2. **Scope.** Generation CAPEX only: no grid, storage, financing, land, permitting or O&M.
3. **Timing.** Commissioning-year attribution is not a cash-flow forecast; offshore spending occurs years earlier.
4. **Unidentified projects.** All additions in both scenarios are unnamed. All offshore capacity (17.4 → 22.6 GW) lacks
   identified projects.
5. **Not a forecast.** The multiplier is the minimum *modelled* acceleration, not evidence that the construction or
   financing can be delivered.
6. **Model inheritance.** The annual model's effective capacity factors (including the onshore-wind optimism documented
   in Section 3.3) carry through to the capacity requirement.

## Implications for the 2035 target
- **Investment.** The government plan already implies about USD 88 bn of generation investment. Reaching 30% needs
  roughly USD 27 bn more (2025 prices, global costs), and plausibly USD 35–45 bn more at Korean cost levels.
- **Concentration.** Most of the additional investment depends on offshore wind, whose delivery evidence is weakest.
- **What is still unknown.** Whether this investment is financially attractive, and therefore likely to happen,
  depends on revenues, the cost of capital and the policy support examined in Phase Two (not yet authorised).

## Sources
- **IRENA (2026),** *Renewable Power Generation Costs in 2025*, Executive summary, Fig. S1.
- **IRENA (2025),** *Renewable Power Generation Costs in 2024*, Summary.
- **Moon, Baik & Park (2026),** *Assessing the levelized cost of energy in South Korea* (LBNL).
- **OECD,** Korea CPI and annual exchange rates (SDMX).
- **Korean offshore project cost evidence** from the project register: MOTIE/MCEE releases and press, evidence ids
  M-SW-4, M-NW-5, M-HL-4, M-TM-2, M-SWD-1.
- **Archive:** hashes are in `data/economics/sources_economics.csv`.
