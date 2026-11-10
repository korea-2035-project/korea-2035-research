# Can South Korea achieve 30% renewable electricity generation by 2035? Integrated assessment

_Integrated assessment, generated from validated Phase 1-3B data and archived evidence; code base revision b2bbfb655ad25c40d84ab013274e30dfdbf182e2+dirty. Official/KPX and Ember accounting are kept separate. Projections are conditional counterfactuals or optimisation results under stated assumptions, not forecasts. No probabilities are assigned to commissioning._

## Executive summary (plain English)

- **History.** On the official basis South Korea's strict renewable generation rose from 20.5 TWh (2018) to 57.3 TWh (2025), about **5.26 TWh a year** (0.87 percentage points of share a year).
- **Required growth.** Reaching 30% with 2025 generation held constant needs 178.1 TWh in 2035: **12.08 TWh a year, 2.30x the historical rate**. With the government's 2035 generation projection (691.5 TWh) it needs 207.45 TWh: 15.02 TWh a year (2.86x).
- **Demand burden.** Projected growth in total generation adds **29.38 TWh** of required renewable output (207.45 vs 178.07 TWh). This is separate from the **27.55 TWh** by which 30% exceeds the government's own 2035 renewable projection (179.9 TWh).
- **Deliverability.** At South Korea's historical installation rates the 2035 renewable output reaches about 102.7 TWh (14.9%). With the audited evidence-supported pipeline (tier C2) and historical rates it reaches 115.8 TWh. Even the plan-implied installation rates deliver only 173.4 TWh (25.1%). No evidence-constrained configuration reaches 30% under the official demand projection at its stated rates.
- **Thresholds.** Under official demand, annual installation must be about **1.30x the plan-implied rates** (or 3.48x historical sustained rates). Meeting 30% in every tested demand/performance/delay scenario with the C3 pipeline needs 1.77x its plan-implied rates (+23.0 GW over the 1.42x central-case pathway).
- **Project evidence.** The only pathways that reach 30% at historical rates (constant demand) rely on the expanded tracker-based pipeline (tier C4), where about 49.0% of 2035 renewable output comes from projects without construction or financing evidence.
- **Economics.** Indicative CAPEX (IRENA 2024 global costs) for the minimum-CAPEX technical pathway is about USD 61.8 bn (constant demand) to USD 77.2 bn (official demand) over 2026-2035; financing, grid and system costs are not established.
- **Conclusion.** Under the evidence available, 30% by 2035 is technically attainable within resource limits but is **not supported** by South Korea's historical installation speed or by its evidence-supported project pipeline; it requires sustained installation well above both historical and plan-implied rates, and the decisive barriers are deployment speed and project maturity, amplified by demand growth.

## H1 — Historical renewable growth and target sufficiency

**Question.** Has renewable generation grown fast enough to reach 30% by 2035, even if total generation stays at its 2025 level?

**Method.** Two separate questions. (i) *Statistical*: did growth change between regimes? Equation (1) `ΔR_t = α_R + β_R·P_t + ε_t` on Ember data 2000-2025 (official KPX renewables exist only for 2018-2025, too short for a regime regression). (ii) *Target*: compare the growth implied by history with the growth required (accounting relationship `R* = 0.30·E`).

**Finding (statistical).** After 2012 annual renewable growth was 4.08 TWh/yr higher than before (HAC SE 0.79, p < 0.001); post-2012 growth 4.42 TWh/yr (95% CI 2.98-5.86). Post-2017 regime: 5.41 TWh/yr. Residuals: DW 1.23, Ljung-Box p 0.21. Significance shows that growth accelerated; it says nothing about whether it is enough.

**Finding (target, official basis).** Historical growth 5.26 TWh/yr (CAGR 15.8%, 0.87 pp/yr). Required with constant generation: 12.08 TWh/yr (CAGR 12.0%, 2.03 pp/yr). The historical-trend counterfactual reaches 109.9 TWh in 2035 (unvalidated 95% range 89.5-130.2), **68.2 TWh short** of 178.1 TWh. Required acceleration: **2.30x**.

**Ember sensitivity (separate accounting).** Required 188.35 TWh vs regression counterfactual 109.8 TWh (shortfall 78.5 TWh); post-2017 regime 119.8 TWh; damped-trend ETS (Phase 3B) 80.7 TWh.

**Meaning.** Continuing recent growth leaves roughly 60-80 TWh unbuilt in 2035 even with no demand growth.

**Uncertainty.** The upper ends of all trend intervals stay below the requirement, but 10-year intervals are not validated by the 5-year backtests; regime choice (2012 vs 2017) and model choice move the counterfactual by ~10-30 TWh, not enough to close the gap.

**Conclusion.** **Supported** under the tested assumptions.

**What this establishes about 30% by 2035.** Renewable generation must grow about 2.3 times faster than in 2018-2025 even before demand growth.

## H2 — Electricity demand growth and the renewable requirement

**Question.** Does plausible variation in 2035 electricity requirements change the renewable generation and deployment needed, and can it push otherwise feasible pathways beyond their constraints?

**Method.** Equation (8) `ΔE_t = α_E + β_E·P_t + ν_t` on KPX utility generation (official basis, 2000-2025) gives the historical-trend counterfactual; official and earlier-vintage plan projections and a labelled stress scenario complete the demand set. The 30% requirement is accounting; the LP re-solves deployment for each demand.

**Finding (regression).** Total-generation growth slowed after 2012 (β_E = -13.86 TWh/yr, HAC p < 0.001); post-2012 growth 6.62 TWh/yr gives 659.8 TWh in 2035 (unvalidated 95% 569.5-750.1); the official projection (691.5 TWh) lies above the historical trend, within its interval.

**Finding (requirement).**

| case | e_2035_twh | type | re_required_twh | additional_vs_constant_twh | required_growth_twh_per_yr |
|---|---|---|---|---|---|
| A_constant | 593.6 | control (2025 held) | 178.1 | 0.0 | 12.1 |
| B_official | 691.5 | published projection | 207.4 | 29.4 | 15.0 |
| V_bp10_interp | 659.7 | published projection (earlier vintage), linear interpolation 2030-2036 | 197.9 | 19.8 | 14.1 |
| S_stress | 718.4 | researcher stress scenario: one further upward revision equal to 10th->11th plan 2036 revision (+3.9%) | 215.5 | 37.5 | 15.8 |
| R_regression_trend | 659.8 | statistical counterfactual (KPX post-2012 drift); 95% PI 569.5-750.1 (unvalidated at 10 yr) | 197.9 | 19.9 | 14.1 |

- **Demand-growth burden: 29.38 TWh** of extra renewable output (official vs constant). In the technical model it raises the minimum new capacity from 44.8 to 60.4 GW and minimum indicative CAPEX from USD 61.8 bn to 77.2 bn.
- **Threshold shift.** Pathways that meet 30% at constant demand but fail at official demand: C-C4 hist rates, C-C4 plan rates. Required installation multipliers rise by about a quarter, e.g. plan-implied rates 1.04x → 1.30x → 1.38x (stress).
- **Joint uncertainty (Ember basis).** Q2 = 0.30E − R = 100.8 TWh (95% 72.0-129.6); positive correlation of renewable and total growth (r = 0.27) narrows the interval (Var 215.5 vs 291.9 under independence). On the official basis there is no paired series, so only scenarios are used.

**Meaning.** Demand growth turns a near-miss into a clear miss for the plan-rate and expanded-pipeline pathways and raises the installation acceleration needed by ~25-30%.

**Uncertainty.** The plan projection, earlier vintage (659.7 TWh) and trend (659.8 TWh) differ by ~32 TWh, equivalent to ~10 TWh of required renewables; no probabilities are attached.

**Conclusion.** **Supported**: plausible demand variation materially changes required generation, capacity and whether constrained pathways suffice.

**What this establishes about 30% by 2035.** Rising requirements add ~29 TWh (≈ 20-23 GW of solar-equivalent capacity) to an already large gap.

## H3 — Evidence-supported deployment gap

**Question.** Can South Korea's historically grounded installation rates and evidence-supported project pipeline deliver 207.45 TWh in 2035?

**Method.** Annual LP 2026-2035: minimise the 2035 shortfall `s` subject to `ΣG_i + s ≥ 0.30E`, with `G_i = 8.76·CF_i·K̄_i`, named projects as optional commissioning within their eligible windows, unnamed additions, and annual installation limits that apply to named + unnamed capacity together. Model A = resource limits only; Model B = historical/plan-implied rates; Model C = eligible audited projects (tiers C1-C4) + rates.

**Finding (official demand 691.5 TWh, minimum-GW pathways).**

| deployment | RE 2035 (TWh) | share % | shortfall (TWh) | meets 30% | solar GW | onshore GW | offshore GW | weak-evidence share of RE % | m required |
|---|---|---|---|---|---|---|---|---|---|
| B-e1 sustained | 102.71 | 14.85 | 104.74 | False | 31.48 | 1.61 | 0.03 | 0.00 | 3.48 |
| B-e3 peak | 114.81 | 16.60 | 92.64 | False | 39.08 | 2.30 | 0.60 | 0.00 | 2.71 |
| B-e4 plan-implied | 173.36 | 25.07 | 34.09 | False | 38.03 | 12.24 | 17.39 | 0.00 | 1.30 |
| C-C1 plan rates | 161.74 | 23.39 | 45.71 | False | 38.03 | 28.88 | 0.75 | 0.00 | 1.46 |
| C-C2 hist rates | 115.78 | 16.74 | 91.67 | False | 31.48 | 1.61 | 5.00 | 9.65 | 3.17 |
| C-C2 plan rates | 164.99 | 23.86 | 42.46 | False | 38.03 | 24.63 | 5.00 | 6.77 | 1.43 |
| C-C3 plan rates | 165.26 | 23.90 | 42.19 | False | 38.03 | 24.27 | 5.36 | 8.08 | 1.42 |
| C-C4 hist rates | 188.07 | 27.20 | 19.38 | False | 31.48 | 1.61 | 32.51 | 46.42 | 1.46 |
| C-C4 peak rates | 198.80 | 28.75 | 8.65 | False | 39.08 | 2.30 | 32.51 | 44.37 | 1.17 |
| C-C4 plan rates | 179.54 | 25.96 | 27.91 | False | 38.03 | 4.15 | 25.49 | 37.37 | 1.24 |
| A-market | 207.45 | 30.00 | 0.00 | True | 0.00 | 15.37 | 45.04 | 0.00 | n/a |

- **Experiment 1 (full transition).** Only resource-bounded Model A reaches 207.45 TWh (binding: market potential for offshore). The best evidence-constrained configuration (C-C4 peak rates) reaches 198.8 TWh (shortfall 8.7 TWh) and 44.4% of its renewable output relies on projects without construction/FID evidence.
- **Experiment 2 (conditional on the plan's 179.9 TWh).** The remaining 27.55 TWh needs about 22.0 GW of solar (2.20 GW/yr), or 15.6 GW onshore, or 11.0 GW offshore (central CFs), costing USD 14.5-29.9 bn. This assumes the plan is delivered, which the evidence does not establish.
- **Plan vs register.** The plan's capacity outlook is aggregate; project-level overlap with the register cannot be tested, so quantities are compared, not added.
- **Calibration.** The model reproduces 2025 KPX strict renewables by identity for hydro/bioenergy; with central CFs solar is -0.9% and wind 19.8% off 2025 observations (2025 wind CF was the lowest year; 2025 solar anomaly).
- **Nesting.** Proven nested: C1 within C2, C3 within C4, e2_max_5yr within e3_peak, e1_sustained_median within e3_peak, A-market within A-technical; monotonicity holds in 36/36 tested pairs. C2 is not nested in C3 (one project has a later window under the tracker basis) and e1 is not nested in e2 (onshore); these are compared descriptively.

**Meaning.** The binding constraints are annual installation limits (solar and wind) and the small size of the evidence-supported pipeline, not resource potential.

**Uncertainty.** Offshore CF is external; plan-implied rates are net additions; lead times are assumptions; named project windows come from Phase 2B rules.

**Conclusion.** **Supported** under official demand: neither historical rates nor the evidence-supported pipeline delivers 30%.

**What this establishes about 30% by 2035.** The gap between needed and credibly deliverable capacity is the central obstacle; closing it requires unprecedented installation rates or large volumes of projects that today lack delivery evidence.

## H4 — Demand, delivery and technology uncertainty

**Question.** Which assumptions decide whether 30% is reached, and how robust is any pathway?

**Method.** Scenario matrix (demand x deployment condition, plus CF and delay variants), one-at-a-time sensitivity around the C3 plan-rate pathway, (E, m) feasibility frontier, delivery-dependency accounting, and shared-decision robust optimisation. No probabilities.

**Finding (matrix, central variant).**

| demand_case | deployment_condition | re_achieved_twh | re_share_pct | surplus_or_shortfall_twh | target_achieved |
|---|---|---|---|---|---|
| A_constant | historical installation rates (B-e1) | 102.7 | 17.3 | -75.4 | False |
| A_constant | accelerated: plan-implied rates (B-e4) | 173.4 | 29.2 | -4.7 | False |
| A_constant | evidence pipeline C2 + historical rates | 115.8 | 19.5 | -62.3 | False |
| A_constant | expanded conditional pipeline C4 + plan rates | 178.1 | 30.0 | 0.0 | True |
| B_official | historical installation rates (B-e1) | 102.7 | 14.9 | -104.7 | False |
| B_official | accelerated: plan-implied rates (B-e4) | 173.4 | 25.1 | -34.1 | False |
| B_official | evidence pipeline C2 + historical rates | 115.8 | 16.7 | -91.7 | False |
| B_official | expanded conditional pipeline C4 + plan rates | 179.5 | 26.0 | -27.9 | False |
| S_stress | historical installation rates (B-e1) | 102.7 | 14.3 | -112.8 | False |
| S_stress | accelerated: plan-implied rates (B-e4) | 173.4 | 24.1 | -42.2 | False |
| S_stress | evidence pipeline C2 + historical rates | 115.8 | 16.1 | -99.8 | False |
| S_stress | expanded conditional pipeline C4 + plan rates | 179.5 | 25.0 | -36.0 | False |

**Finding (sensitivity, ranked by swing in shortfall).**

| parameter | Δshortfall low (TWh) | Δshortfall high (TWh) | swing (TWh) |
|---|---|---|---|
| statistical coverage (KPX / Ember CFs) | 0.0 | -21.6 | 21.6 |
| 2035 demand (10th-plan vintage / stress) | -9.5 | 8.1 | 17.6 |
| evidence tier (C2 / C4) | 0.3 | -14.3 | 14.6 |
| wind CF (2018-25 min/max) | 8.5 | -3.6 | 12.0 |
| solar CF (2018-25 min/max, KPX basis) | 5.4 | -5.9 | 11.3 |
| offshore CF (0.233 / 0.42 external) | 3.3 | -5.9 | 9.2 |
| 2035 commissioning availability (a=0 / a=1) | 4.6 | -4.6 | 9.1 |
| non-VRE renewables (2018-25 min/max) | 6.0 | -1.4 | 7.4 |
| retirements (25-yr life / none) | 1.4 | 0.0 | 1.4 |
| named-project commissioning delay (+2y / none) | 0.0 | 0.0 | 0.0 |

- **Robust pathway (C3 plan rates).** At the multiplier that meets the official central case (1.42x), the shared schedule fails in CF-low and stress scenarios (worst case 30.2 TWh). Meeting 30% in all 8 scenarios needs 1.77x, i.e. +23.0 GW and +USD 19.5 bn.
- **Delivery dependency.** At their required multipliers under official demand, named projects supply C-C1 plan rates: 0.9%, C-C2 hist rates: 6.3%, C-C2 plan rates: 6.3%, C-C3 plan rates: 7.4%, C-C4 hist rates: 43.5%, C-C4 plan rates: 39.5% of 2035 renewables; projects without construction/FID evidence supply C-C2 hist rates: 5.4%, C-C2 plan rates: 5.4%, C-C3 plan rates: 6.4%, C-C4 hist rates: 42.5%, C-C4 plan rates: 39.1%. Offshore attainment beyond ~5 GW requires tracker-only or early-stage projects.
- **Frontier.** See Figure 3 and `feasibility_frontier.csv`: for each pathway the maximum supportable 2035 demand is E_max = R_available/0.30.

**Meaning.** The status is decided by installation speed and pipeline depth; demand level and capacity factors shift the threshold by ~0.1-0.3x in the required multiplier. Statistical-coverage choice (KPX vs Ember CFs) is the largest single parameter effect, showing the importance of consistent definitions.

**Uncertainty classes.** Statistical: CF ranges, regression drifts. Scenario: demand, envelopes, tiers, delays, retirements, availability. Structural (not quantified): grid connection, permitting, financing, definitions, costs.

**Conclusion.** **Supported**: feasibility is materially sensitive to demand, delivery and performance; no tested evidence-constrained pathway is robust.

**What this establishes about 30% by 2035.** Attainment hinges on roughly 1.4-1.8x plan-implied installation rates sustained for a decade, which is beyond any evidence of current delivery capacity.

## Economic assessment (summary)

See `economic_feasibility_assessment.md`.

## Final answer

| Dimension | Finding |
|---|---|
| Historical trend sufficiency | Not sufficient: 2.3x acceleration needed even at constant demand |
| Technical generation feasibility | Feasible within reported resource (market) potential |
| Evidence-supported deliverability | Not supported: historical-rate, plan-rate and evidence-constrained pathways fall 8.7-104.7 TWh short under official demand |
| Indicative economic feasibility | Unresolved: indicative CAPEX ~USD 77.2 bn+ (global costs); financing, grid and system costs not established |
| Robustness | Not robust without ~1.8x plan-implied installation rates |

The most important barriers are **deployment speed** and **project maturity**, amplified by **rising electricity requirements**; grid and financing constraints are likely to add to them but could not be quantified with the available data.