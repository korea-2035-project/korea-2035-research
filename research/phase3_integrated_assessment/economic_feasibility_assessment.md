# Economic feasibility assessment

_Integrated assessment, generated from validated Phase 1-3B data and archived evidence; code base revision b2bbfb655ad25c40d84ab013274e30dfdbf182e2+dirty. Official/KPX and Ember accounting are kept separate. Projections are conditional counterfactuals or optimisation results under stated assumptions, not forecasts. No probabilities are assigned to commissioning._

## What can be established

- **Indicative CAPEX** `I = Σ_i c_i·K_i,new` for named and unnamed additions, IRENA 2024 global weighted-average installed costs (2024 USD/kW: solar 691, onshore 1,041, offshore 2,852). Annual investment from the pathway schedule; present values at 0/5/8% real (assumed rates, not Korean WACC).
- **Korean offshore cross-check.** Five Korean offshore project budgets imply 5.5-8.7 bn KRW/MW (nominal), reported separately in KRW.

| deployment | demand_case | target_achieved | total_capex_bn_usd2024 | avg_annual_capex_bn_usd2024 | pv_capex_5pct_bn_usd2024 | offshore_gw | offshore_capex_korean_projects_trn_krw_median |
|---|---|---|---|---|---|---|---|
| A-market | A_constant | True | 61.8 | 6.2 | 58.8 | 0.0 | 0.0 |
| B-e4 plan-implied | A_constant | False | 88.6 | 8.9 | 66.8 | 17.4 | 109.5 |
| C-C3 plan rates | A_constant | False | 66.8 | 6.7 | 51.9 | 5.4 | 33.8 |
| C-C4 hist rates | A_constant | True | 105.3 | 10.5 | 85.4 | 28.8 | 181.1 |
| A-market | V_bp10_interp | True | 72.2 | 7.2 | 68.8 | 0.0 | 0.0 |
| B-e4 plan-implied | V_bp10_interp | False | 88.6 | 8.9 | 66.8 | 17.4 | 109.5 |
| C-C3 plan rates | V_bp10_interp | False | 66.8 | 6.7 | 51.9 | 5.4 | 33.8 |
| C-C4 hist rates | V_bp10_interp | False | 116.1 | 11.6 | 94.2 | 32.5 | 204.7 |
| A-market | B_official | True | 77.2 | 7.7 | 73.5 | 0.0 | 0.0 |
| B-e4 plan-implied | B_official | False | 88.6 | 8.9 | 66.8 | 17.4 | 109.5 |
| C-C3 plan rates | B_official | False | 66.8 | 6.7 | 51.9 | 5.4 | 33.8 |
| C-C4 hist rates | B_official | False | 116.1 | 11.6 | 94.2 | 32.5 | 204.7 |
| A-market | S_stress | True | 81.4 | 8.1 | 77.6 | 0.0 | 0.0 |
| B-e4 plan-implied | S_stress | False | 88.6 | 8.9 | 66.8 | 17.4 | 109.5 |
| C-C3 plan rates | S_stress | False | 66.8 | 6.7 | 51.9 | 5.4 | 33.8 |
| C-C4 hist rates | S_stress | False | 116.1 | 11.6 | 94.2 | 32.5 | 204.7 |

- Constant vs official demand (technical minimum-CAPEX pathway): USD 61.8 bn vs 77.2 bn; stress 81.4 bn.
- Experiment 2 increment (27.55 TWh, conditional on plan delivery): USD 14.5 bn (solar) to 29.9 bn (offshore).
- Robustness premium: +USD 19.5 bn.
- Minimum-GW and minimum-CAPEX solutions differ: minimum GW favours higher-CF offshore wind; minimum CAPEX favours solar.

## What cannot be established

- LCOE with a Korean WACC; financing availability (only Sinan Wui has documented FID/financing; Wando Geumil holds an arranger mandate); revenue certainty (REC/auction failures, e.g. Firefly); grid connection and reinforcement costs (Honam designation); supply-chain capacity; full system cost; commercial viability. **Economic feasibility therefore remains unresolved.**