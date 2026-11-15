# Economic Feasibility, Phase Two: financing, revenues and delivery

## Objective
Are South Korea's financing conditions, electricity-market arrangements and project-delivery capabilities sufficient
to support the additional renewable investment required for 30% renewable generation by 2035?

## Methods
- **Annualised capital recovery.** CAPEX (Phase One, 2025 USD; reproduced exactly) × CRF, where
  CRF = r(1+r)^n/((1+r)^n−1).
  - Real rates of 5/8/11% (illustrative) and LBNL's documented 4.5% nominal WACC (2.45% real).
  - 30-year lives; 25-yr offshore as a sensitivity.
- **Capital-recovery-per-MWh illustration.** Compared against SMP history (KPX EPSIS), auction ceilings and awarded
  prices.
- **Deduplicated offshore pipeline.** From the project register, by highest verified milestone.
- **Two case studies.** Jeonnam 1 and Firefly/Bandibuli.
- **Mechanical commissioning-delay sensitivity.** Using the annual LP's accounting.

## Essay table

| Dimension | Government plan | Accelerated (30%) | Increment / evidence |
|---|---:|---:|---:|
| Generation capital, IRENA 2025 (USD bn, 2025) | 88.3 | 115.0 | +26.7 |
| Generation capital, Korean offshore cost (USD bn) | 116.5 | 151.6 | +35.2 |
| Annualised capital recovery at 5% / 8% / 11% real (USD bn/yr, IRENA) | 5.7 / 7.8 / 10.2 | 7.5 / 10.2 / 13.2 | +1.7 / +2.4 / +3.1 |
| Annualised at 8% real, Korean offshore cost (USD bn/yr) | 10.3 | 13.5 | +3.1 |
| New offshore wind required by 2035 (GW) | 17.4 | 22.6 | — |
| Verified new offshore: construction + auction/offtake (GW) | — | — | 5.0 (22% of 22.6) |
| …of which financing documented (GW) | — | — | 0.39 (Sinan Wui) |
| RE share if offshore slips 1 / 2 years (mechanical) | — | 28.6% / 27.2% | −1.4 / −2.8 pp |

## Interpretation (about 250 words)
Reaching 30% renewable electricity by 2035 is technologically possible under the model's assumptions. It is also
affordable in aggregate.
- **Capital.** The additional generation capital of USD 27–35 bn corresponds to an annual capital charge of about
  USD 1.3–4.0 bn, depending on financing costs and Korean offshore prices.
- **Cost of capital.** Moving from a 5% to an 11% real discount rate raises that charge by 77%. Financing cost thus
  matters more than a ±20% error in installed costs.
- **Revenues.** Solar contract prices appear sufficient. Offshore evidence is weaker: awarded prices are undisclosed,
  the 20-year ceiling price is fixed in nominal terms, and an illustrative comparison suggests it does not cover
  Korean-level offshore capital and operating costs.
- **Case studies.** Jeonnam 1 shows that a fixed-price contract, an experienced sponsor and international project
  finance can deliver, though it took eight years. Equinor's 750 MW Firefly project shows that an auction award is not
  a financed project: it failed to sign its revenue contract, and Equinor has since left Korea.
- **Delivery.** This is the binding constraint. Only 5.0 GW of the 22.6 GW of new offshore wind required has reached
  construction or auction stage, and only 0.39 GW has documented financing. Delivering the rest would require
  commissioning rates roughly ten times Korea's historical record, while support shifts from the RPS to a new
  contract-market system. Each year of offshore delay lowers the 2035 share by about 1.4 percentage points.

The target is therefore financeable but not yet demonstrably deliverable.

## Lecture concepts applied
- **Time value of money.** Annuitisation via the CRF.
- **Real vs nominal rates.** The Fisher conversion.
- **Risk and the cost of capital.** Revenue certainty versus price risk under fixed nominal contracts.
- **Market design.** Marginal-price pool vs long-term contracts.
- **Sunk vs recoverable capital.**
- **Counterfactual.** The accelerated case against the government plan.

## Main limitations
- **Rates.** The discount rates are illustrative, and no Korean project loan pricing is public.
- **Prices.** Offshore awarded prices and realised revenues are undisclosed.
- **Policy dates.** RPS-reform dates come from secondary sources.
- **Exclusions.** O&M, grid, storage and construction financing are excluded.
- **Register.** It may miss private financings.
- **Delay sensitivity.** It is mechanical and does not re-optimise.

## Files
- `financing_assumptions.csv`
- `annualised_capital_costs.csv`
- `financing_sensitivity.csv`
- `revenue_framework.md`
- `revenue_adequacy_illustration.csv`
- `smp_annual_epsis.csv`
- `project_financing_evidence.csv`
- `offshore_pipeline_by_highest_milestone.csv`
- `offshore_wind_case_studies.md`
- `delay_sensitivity.csv`
- `economic_feasibility_assessment.md`
- `calculation_checks.csv` / `.md`

Sources are in `data/economics/sources_phase2.csv`.

**Citation correction.** The LBNL study is Moon, Baik & Park (2025), *Energy Strategy Reviews* 62:101897,
doi:10.1016/j.esr.2025.101897.
