# Binding constraints, sensitivity findings and model limitations (Section 3.3)

_Official demand (207.45 TWh required). All results are modelled maxima under stated limits, not forecasts._

## 1. Binding constraints and acceleration

| Scenario (model id) | Offshore annual limit | Stock 2035 solar / onshore / offshore (GW) | Added 2026-35 (GW) | RE 2035 (TWh) | Shortfall (TWh) | Binding (min-GW) | Weak evidence | Required multiplier |
|---|---|---|---|---|---|---|---|---|
| Historical deployment (`B-e1 sustained`) | historical median 0.005 GW/yr (unnamed, from 2030) | 61.82 / 3.81 / 0.28 | 33.1 | 102.7 | 104.7 | envelope:offshore; envelope:onshore; envelope:solar | 0.0% | 3.48x historical median rates (e1) |
| Strict project-evidence case (`C-C1 hist rates`) | no annual cap; limited by project MW and windows (0.75 GW in total; max 0.39 GW in 2029 vs historical peak 0.10 GW/yr) | 61.82 / 3.81 / 1.00 | 33.8 | 104.6 | 102.8 | envelope:onshore; envelope:solar; project_mw | 0.0% | 3.44x historical median rates (e1) for solar/onshore |
| Government-plan deployment (`B-e4 plan-implied`) | within plan combined wind cap 3.06 / 2.87 GW/yr (shared with onshore) | 68.38 / 14.44 / 17.64 | 67.7 | 173.4 | 34.1 | envelope:solar; envelope:wind | 0.0% | 1.30x 11th Basic Plan net additions (e4) |
| Expanded pipeline, plan construction limits (`C-C4 plan rates`) | within plan combined wind cap 3.06 / 2.87 GW/yr (shared with onshore) | 68.38 / 6.35 / 25.73 | 67.7 | 179.5 | 27.9 | envelope:solar; envelope:wind; project_mw | 37.4% | 1.24x 11th Basic Plan net additions (e4) |

- **Historical construction limits.**
  - The target is not reached: 102.7 TWh with no named projects, 104.6 TWh with the strict pipeline.
  - The binding constraints are the solar and onshore build rates, every year.
  - The gap closes only with **about 3.4–3.5× historical median build rates**.
- **Government-planned construction limits.** The target is not reached either:
  - 173.4 TWh, with 17.4 GW of offshore that has no identified project;
  - 179.5 TWh with the expanded tracker pipeline.

  The solar cap and the combined wind cap bind in every year. The gap closes at **1.30× (B-e4) or 1.24× (C-C4)** the
  plan's *net* additions, and at 1.42–1.46× with the C1–C3 pipelines (`required_acceleration.csv`).
- **The project pipeline.** It is fully commissioned in the strict (C1) and C2 historical-rate cases
  (749 of 749 MW;
  5,001 of 5,001 MW), so
  pipeline size binds there. In `C-C4 plan rates` the combined wind cap binds first:
  - 28,469 of 37,885 MW is commissioned;
  - 9,415 MW remains, including
    390 MW with construction evidence.

## 2. Capacity required at the threshold multipliers

These are re-solves of the unchanged LP at the committed m*; `threshold_capacity_additions.csv`.

| Scenario | m* | Added 2026–35 solar / onshore / offshore (GW) | GW/yr solar / onshore / offshore | Unidentified offshore (GW) | Weak evidence |
|---|---|---|---|---|---|
| Historical deployment (`B-e1 sustained`) | 3.48x historical median rates (e1) | 109.4 / 5.6 / 0.1 | 10.94 / 0.56 / 0.01 | 0.1 | 0.0% |
| Strict project-evidence case (`C-C1 hist rates`) | 3.44x historical median rates (e1) for solar/onshore | 108.1 / 5.5 / 0.7 | 10.81 / 0.55 / 0.07 | 0.0 | 0.0% |
| Government-plan deployment (`B-e4 plan-implied`) | 1.30x 11th Basic Plan net additions (e4) | 49.3 / 16.0 / 22.7 | 4.93 / 1.60 / 2.27 | 22.7 | 0.0% |
| Expanded pipeline, plan construction limits (`C-C4 plan rates`) | 1.24x 11th Basic Plan net additions (e4) | 46.7 / 5.6 / 31.1 | 4.67 / 0.56 / 3.11 | 0.0 | 39.1% |

**Solar needs the largest GW additions in every pathway. Offshore wind is decisive in the plan pathways.**
- **Historical-rate structure.** Meeting the target would need about 10.9 GW/yr of
  solar, against 3.1 GW/yr historically. Offshore is effectively absent.
- **Plan rates.** At 1.30x the plan (B-e4), the target needs 22.7 GW of offshore
  with **no identified project**.
- **Plan rates with the C4 pipeline.** At 1.24x, it needs 31.1 GW of named offshore,
  and 39.1% of 2035 renewable output comes from weakly evidenced
  projects.
- **What separates the cases.** The lower plan-rate thresholds are reachable only by relying on offshore capacity
  that is either unidentified or weakly evidenced.

## 3. min-GW vs min-CAPEX

| Model id | CAPEX of min-GW schedule (bn USD) | Min CAPEX (bn USD) | Δ RE (TWh) | Δ GW solar / onshore / offshore | Σ\|Δ annual GW\| | Material? |
|---|---|---|---|---|---|---|
| `B-e1 sustained` | 23.5 | 23.5 | 0.000 | 0.00 / 0.00 / 0.00 | 0.00 | no |
| `C-C1 hist rates` | 25.6 | 25.6 | 0.000 | 0.00 / 0.00 / 0.00 | 0.00 | no |
| `C-C2 hist rates` | 37.7 | 37.7 | 0.000 | 0.00 / 0.00 / 0.00 | 0.00 | no |
| `B-e4 plan-implied` | 88.6 | 88.6 | 0.000 | 0.00 / 0.00 / 0.00 | 0.00 | no |
| `C-C4 plan rates` | 103.3 | 103.3 | 0.000 | 0.00 / 0.00 / 0.00 | 0.00 | no |
| `C-C4 peak rates` | 122.1 | 122.1 | 0.000 | 0.00 / 0.00 / 0.00 | 0.00 | no |

**The two objectives give the same headline results.** In every scenario that misses the target, min-GW and
min-CAPEX give **identical** technology totals, 2035 generation and capital cost.
- **Why.** Stage 1 forces maximum 2035 generation, so every annual cap must be filled.
- **The onshore/offshore split is forced, not chosen.** Under the plan's combined wind cap (in GW), offshore yields
  more TWh per GW (CF 0.30 vs 0.213). Maximising generation therefore puts offshore into the cap as soon as it is
  eligible (from 2030 for unidentified offshore, or from each project's window). The split is a consequence of the
  CF assumption, not of the second-stage objective.
- **Timing.** Only `C-C3 plan rates` shows a difference: 6.9 GW of
  additions are moved between years, with the same totals and output. The annual commissioning *timing* within
  windows is therefore not unique.
- **Where the objectives do differ.** The only material difference is in `A-market`, which meets the target: min-CAPEX
  builds all solar in one year, and min-GW builds onshore and offshore.

**Project choice is not unique.** Projects of the same technology have the same CF, so the solver is
indifferent between them.
- In `C-C4 plan rates` the min-GW solution leaves 390 MW of
  construction-evidenced offshore uncommissioned while commissioning weakly evidenced projects.
- Swapping it in would lower the weak-evidence share from 37.4% to about
  36.8% (indicative arithmetic).
- Weak-evidence shares are therefore reported for the stated solution, not as a unique property of the scenario.

## 4. Sensitivity

Reused from `sensitivity_results.csv`: C-C3 plan rates, official demand. The table gives the total swing in
shortfall (TWh) across each parameter's low and high cases.

| Parameter | Swing (TWh) |
|---|---|
| statistical coverage (KPX / Ember CFs) | 21.6 |
| 2035 demand (10th-plan vintage / stress) | 17.6 |
| evidence tier (C2 / C4) | 14.6 |
| wind CF (2018-25 min/max) | 12.0 |
| solar CF (2018-25 min/max, KPX basis) | 11.3 |
| offshore CF (0.233 / 0.42 external) | 9.2 |
| 2035 commissioning availability (a=0 / a=1) | 9.1 |
| non-VRE renewables (2018-25 min/max) | 7.4 |
| retirements (25-yr life / none) | 1.4 |
| named-project commissioning delay (+2y / none) | 0.0 |

**Limitations of the sensitivity results.**
- **Statistical coverage.** The Ember-basis case mixes Ember CFs and non-VRE generation with KPX demand. It is not
  interpretable as performance uncertainty.
- **Commissioning delay.** The delay lags the generation year of an optional, reschedulable variable, so the LP
  re-times projects earlier within their windows. Its effect is **not identified**; it is not shown to be zero.
- **Status.** No single sensitivity changes the target status of the pathway.

## 5. Limitations

| Issue | Effect on the results | Direction |
|---|---|---|
| Wind CF calibration | 2025 wind modelled +19.8% above observed. The central onshore CF (0.213) is a 2018–25 median including existing offshore | Optimistic: shortfalls are understated |
| Offshore CF 0.30 | External assumption (range 0.233–0.42); no Korean series | Uncertain (±3–6 TWh, C3 plan) |
| Construction schedules | Envelopes are *net* additions (historical or plan), uniform per period, with no ramp-up dynamics. `hist`/`peak` C pathways leave offshore uncapped per year | Plan net rates understate gross build; uncapped offshore is optimistic |
| Commissioning dates | Window start = Phase 2B COD (tracker or lead-time assumption), commissioning optional thereafter; no forced delays; the delay test is uninformative | Optimistic for weakly evidenced projects |
| Project maturity | C4 output relies on weak evidence for 37–46% of renewable output; only 749 MW has construction evidence | Upper bounds depend on unproven projects |
| Curtailment and transmission | Not modelled; embedded only in historical effective CFs. No grid-connection queue (e.g. Honam), transmission build or curtailment growth at higher VRE shares | Optimistic |
| No hourly modelling | Annual energy accounting only. The model **does not establish hourly adequacy, flexibility, storage need or grid reliability** | Unknown; needs PyPSA-type analysis |
| Costs and financing | IRENA global CAPEX only; no Korean WACC, O&M, grid, storage, development or system costs. The model **does not establish economic feasibility** | Capital figures are indicative lower orders of magnitude |
| Non-uniqueness | Headline totals are unique, and identical under both objectives. The choice among projects with the same CF, and the commissioning timing within windows (C3 plan), are not unique | Weak-evidence shares and annual timing are specific to the reported solution |
| CF-driven offshore preference | Under the combined wind cap, maximising output fills the cap with offshore wherever eligible, because of the assumed 0.30 vs 0.213 CF | Plan pathways lean on offshore; the result is sensitive to the offshore CF assumption |
| Retirements | 0 by default (sensitivity 1.0 GW) | Slightly optimistic |
