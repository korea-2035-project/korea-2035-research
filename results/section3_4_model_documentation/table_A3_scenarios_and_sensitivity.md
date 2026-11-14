# Table A3. Capacity-Expansion Scenarios and Sensitivity Assumptions

_Panel 1 contains scenario inputs. Panel 2 contains calculated optimisation results and must not be read as assumptions. Panel 3 lists only sensitivities already implemented in the validated model._

**1. Scenario inputs**

| Row | Item | Unit | Historical construction rates (`B-e1 sustained`) | Strict project evidence (`C-C1 hist rates`) | Government-plan construction rates (`B-e4 plan-implied`) | Expanded pipeline, plan construction limits (`C-C4 plan rates`) | Note |
|---|---|---|---:|---:|---:|---:|---|
| S1 | Scenario | - | Historical construction rates | Strict project evidence | Government-plan construction rates | Expanded pipeline, plan construction limits | 20 |
| S2 | Model family | - | B | C | B | C | 20 |
| S3 | Project-evidence tier | - | none | C1 | none | C4 | 14 |
| S4 | Construction-limit set | - | e1_sustained_median | e1_sustained_median | e4_plan_implied | e4_plan_implied | 7 |
| S5 | Solar limit 2026-2030 | GW/yr | 3.147724 | 3.147724 | 4.74 | 4.74 | 7, 8 |
| S6 | Solar limit 2031-2035 | GW/yr | 3.147724 | 3.147724 | 2.866667 | 2.866667 | 7, 8 |
| S7 | Onshore-only limit (per year) | GW/yr | 0.160617 | 0.160617 | N/A | N/A | 7 |
| S8 | Combined onshore + offshore wind limit 2026-2030 | GW/yr | N/A | N/A | 3.06 | 3.06 | 9 |
| S9 | Combined onshore + offshore wind limit 2031-2035 | GW/yr | N/A | N/A | 2.866667 | 2.866667 | 9 |
| S10 | Offshore-only annual limit | GW/yr | 0.005 | none | N/A | N/A | 10 |
| S11 | Offshore construction capped per year | yes/no | yes | no | yes | yes | 10 |
| S12 | Unnamed solar/onshore permitted from | year | 2026 | 2026 | 2026 | 2026 | 11 |
| S13 | Unnamed (unidentified) offshore permitted from | year | 2030 | not permitted | 2030 | not permitted | 11 |
| S14 | Eligible named capacity | GW | 0 | 0.7491 | 0 | 37.8846 | 15 |
| S15 | Named commissioning window | years | N/A | 2028-2035 | N/A | 2026-2035 | 18 |
| S16 | Total generation 2035 (central case) | TWh | 691.5 | 691.5 | 691.5 | 691.5 | 21 |
| S17 | Renewable share target | fraction | 0.3 | 0.3 | 0.3 | 0.3 | 21 |
| S18 | Renewable generation requirement (0.30 x 691.5) | TWh | 207.45 | 207.45 | 207.45 | 207.45 | 21 |
| S19 | Capacity-factor basis | - | official (KPX), central | official (KPX), central | official (KPX), central | official (KPX), central | 4 |

**2. Calculated optimisation results (outputs, not inputs)**

| Row | Item | Unit | Historical construction rates (`B-e1 sustained`) | Strict project evidence (`C-C1 hist rates`) | Government-plan construction rates (`B-e4 plan-implied`) | Expanded pipeline, plan construction limits (`C-C4 plan rates`) | Note |
|---|---|---|---:|---:|---:|---:|---|
| R1-B_official | Minimum uniform multiplier of the scenario's limits to reach 30% (B_official, E = 691.5 TWh) | x | 3.4815 | 3.4424 | 1.3037 | 1.2402 | 22 |
| R1-A_constant | Minimum uniform multiplier of the scenario's limits to reach 30% (A_constant, E = 593.571 TWh) | x | 2.7881 | 2.7441 | 1.0449 | 0.9912 | 22 |
| R1-V_bp10_interp | Minimum uniform multiplier of the scenario's limits to reach 30% (V_bp10_interp, E = 659.717 TWh) | x | 3.2568 | 3.2129 | 1.2207 | 1.1572 | 22 |
| R1-S_stress | Minimum uniform multiplier of the scenario's limits to reach 30% (S_stress, E = 718.443 TWh) | x | 3.6719 | 3.6328 | 1.3769 | 1.3086 | 22 |
| R2 | Maximum renewable generation 2035 at unscaled limits | TWh | 102.705 | 104.602 | 173.359 | 179.542 | 23 |
| R3-B_official | Shortfall against 30% (B_official) | TWh | 104.745 | 102.848 | 34.0914 | 27.9081 | 23 |
| R3-A_constant | Shortfall against 30% (A_constant) | TWh | 75.366 | 73.4697 | 4.71279 | 0 | 23 |
| R3-V_bp10_interp | Shortfall against 30% (V_bp10_interp) | TWh | 95.2096 | 93.3132 | 24.5564 | 18.3731 | 23 |
| R3-S_stress | Shortfall against 30% (S_stress) | TWh | 112.827 | 110.931 | 42.1742 | 35.991 | 23 |
| R4 | Share of 2035 renewable output from weakly evidenced projects | % | 0 | 0 | 0 | 37.3654 | 16 |

**3. Implemented sensitivity assumptions**

| Row | Assumption | Unit | Low | Central | High | Applied to | Shortfall swing (TWh, C-C3 plan, official) | Note |
|---|---|---|---:|---:|---:|---|---:|---|
| Z1-solar | Capacity factor, Solar PV | fraction | 0.1411 | 0.1502 | 0.1603 | C-C3 plan rates (one-at-a-time); scenario matrix (all three jointly) | 11.2573 | 4 |
| Z1-onshore | Capacity factor, Onshore wind | fraction | 0.1742 | 0.2128 | 0.2291 | C-C3 plan rates (one-at-a-time); scenario matrix (all three jointly) | 12.0313 | 4 |
| Z1-offshore | Capacity factor, Offshore wind | fraction | 0.233 | 0.3 | 0.42 | C-C3 plan rates (one-at-a-time); scenario matrix (all three jointly) | 9.1851 | 4 |
| Z2 | 2035 total generation: constant 2025 (KPX utilities) | TWh | N/A | 593.5714 | N/A | all scenarios (h3 grid) | N/A | 21 |
| Z3 | 2035 total generation: 11th Basic Plan (central) | TWh | N/A | 691.5 | N/A | all scenarios | N/A | 21 |
| Z4 | 2035 total generation: 10th Basic Plan interpolation / stress (+3.9% revision) | TWh | 659.7167 | 691.5 | 718.4429 | all scenarios (h3 grid); C-C3 plan rates sensitivity | 17.6179 | 21 |
| Z5 | Non-VRE renewables held constant | TWh/yr | 9.7877 | 15.7549 | 17.1946 | C-C3 plan rates | 7.4069 | 3 |
| Z6 | Historical solar construction limit: e1 (used in principal scenarios) / e2 / e3 | GW/yr | 3.1477 | 3.1666 | 3.9082 | B-e1 / B-e2 / B-e3; C hist / peak rates | N/A | 7 |
| Z7 | Construction-limit multiplier m (uniform scaling of the scenario's limits) | x | 0.5 | 1 | 20 | frontier grid 0.5-5.0 (step 0.25); bisection to 20 | N/A | 22 |
| Z8 | Project-evidence tier (C2 / C3 / C4) | tier | C2 | C3 | C4 | C-C3 plan rates | 14.5559 | 14 |
| Z9 | Named-project commissioning delay | years | 0 | 0 | 2 | C-C3 plan rates; scenario matrix (+1, +2) | 0 | 24 |
| Z10 | 2035 commissioning availability a | fraction | 0 | 0.5 | 1 | C-C3 plan rates | 9.1155 | 5 |
| Z11 | Retirements (25-year life) | GW | 0 | 0 | 1.007 | C-C3 plan rates | 1.4071 | 6 |
| Z12 | Statistical coverage of CFs (KPX / Ember) | basis | KPX | KPX | Ember | C-C3 plan rates | 21.6361 | 25 |
| Z13 | Objective: minimum GW vs minimum indicative CAPEX | - | min GW | min GW | min CAPEX | all scenarios | N/A | 26 |
| Z14 | Discount rates applied to the CAPEX schedule: 0, 0.05 and 0.08 (present value, post-processing; no central value) | fraction | 0 | N/A | 0.08 | investment table (all solved scenarios) | N/A | 27 |
| Z15 | Korean offshore project budgets (recorded; not used in the LP) | bn KRW/MW (nominal) | 5.5 | 6.298 | 8.7179 | investment table (offshore GW x KRW/MW) | N/A | 27 |

**Sources.**
- **Scenario inputs:** Tables A1 and A2 (`analysis.make()` with `analysis.DEPLOY`).
- **Demand:** KPX (2026); MOTIE (2025) 11th Basic Plan, as compiled by KEEI (2026); MOTIE (2023) 10th Basic Plan.
- **Panel 2:** validated outputs `results/phase3_integrated_assessment/required_acceleration.csv` and
  `optimisation_scenario_results.csv` (code revision `94bffbe`), reproduced byte-for-byte in the Section 3.3 audit
  (`2ce04c1`).

**Notes.**

20. **Model families.**
    - **Model B:** unnamed additions only, within annual limits.
    - **Model C:** named eligible projects (Table A2) plus unnamed solar/onshore, within annual limits.
    - **Model A** (no annual limits; potential caps only) is a technical bound and is not a principal scenario.
21. **Demand and target.**
    - The target is 30% of total 2035 generation on the KPX utilities basis. Under the 11th Basic Plan central case
      (691.5 TWh, KEEI's compilation of the plan's annual series) this gives 207.45 TWh.
    - Alternative cases:
      - constant 2025 generation: 593.571 TWh (requirement 178.07 TWh);
      - 10th Basic Plan, interpolated to 2035: 659.717 TWh (197.92 TWh);
      - stress, 691.5 × 693.3 / 667.3 (one further upward plan revision): 718.443 TWh (215.53 TWh).
    - Demand is exogenous.
22. **Required multiplier m\*.**
    - m\* is the smallest uniform scaling of *that scenario's* annual limits at which the shortfall is zero
      (bisection, tolerance 0.005).
    - Its base differs by scenario: historical median rates (B-e1; C-C1 solar/onshore) or the plan's net additions
      (B-e4, C-C4).
    - Multipliers are therefore comparable within a base, not across bases.
    - It is a calculated result, not an input.
23. **Maximum renewable generation.** With the target unattainable, the LP returns the maximum 2035 renewable
    generation under the limits. That value is the same in every demand case, because demand does not affect supply;
    only the shortfall changes.
24. **Delay sensitivity.** Delay shifts only the generation year of an optional commissioning variable. The LP
    re-times projects earlier within their windows, so the effect of delay is **not identified** (it is not shown to
    be zero).
25. **Coverage sensitivity.** The Ember case mixes Ember capacity factors and non-VRE generation with KPX demand. It
    is not a performance-uncertainty test.
26. **Objectives.** In every target-missing principal scenario, the minimum-GW and minimum-CAPEX solutions are
    identical in technology totals, output and capital (Section 3.3 audit).
27. **Cost sensitivities.** Only post-processing of the capital schedule is implemented:
    - present value at 0%, 5% and 8%;
    - Korean offshore budget range in bn KRW/MW (not converted to USD, not used in the LP).

    No WACC, O&M or financing model exists.
