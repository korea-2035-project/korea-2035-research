# Baseline validation report: 2025 Korean hourly dispatch model (Gate G4)

## 1. What was built, and what it is not
| Claim | Status |
|---|---|
| Reproduction of the published PyPSA-Korea baseline (Kwak et al., 2025; 2023 validation) | **Not achieved and not attempted.** The configuration and inputs are not in the repository; the paper's full text is inaccessible (HTTP 403) |
| Reproduction of PyPSA-KR's committed 2018 configuration | **Not achieved.** No 2018 weather or 2036/2018 demand data; Gurobi; missing files (Stage One) |
| **Construction of a new historical (2025) Korean baseline** | **Done.** A new model on PyPSA 1.4 that reuses PyPSA-KR's network intermediates (`model_provenance.csv`) |
| **Validation of that baseline against observed 2025 data** | **Not passed** on the pre-registered primary configuration (§4) |

## 2. Configuration
**Model.** Pre-registered in `historical_baseline_configuration.yaml`, committed in `9835b7d` **before** any solve.
- **Network:** 56 clusters, 114 aggregated lines, 2 HVDC links to Jeju.
- **Time:** 2,920 three-hour snapshots (KST 2025).
- **Generators:** 227, with fixed capacities.
- **Formulation:** linear dispatch-only optimal power flow.
- **Solver:** HiGHS dual simplex.

**Inputs supplied to the model:**
- KPX hourly grid demand (565.05 TWh);
- KPX 2025 capacity by fuel;
- IRENA renewable capacity;
- ERA5 2025 profiles (uncalibrated);
- prior-year (2024) operating envelopes and fuel costs.

**Runs (all `status ok`, `condition optimal`):**

| Run | Purpose | Runtime | Objective (KRW) | Network SHA-256 (workspace) |
|---|---|---|---|---|
| PRIMARY: line ratings = OSM circuits/3 | pre-registered baseline | 2,032 s | 1.1350 × 10¹⁴ | `d31e1c06…` |
| SENSITIVITY: circuits as committed by PyPSA-KR (3× capacity) | pre-registered sensitivity | 506 s | 3.3841 × 10¹³ | `d6941258…` |
| DIAGNOSTIC: single node (no network) | separates network from dispatch errors | 33 s | 3.2071 × 10¹³ | `45bd1f65…` |

The first primary solve was run before a numerical-conditioning change (A3, `adjustments_log.csv`). Its results were
identical to within 0.005% of the objective; it is archived as superseded.

## 3. Tolerances and their basis
- **Input reconciliation (±1%).** Capacity and demand are *supplied* to the model. Passing them shows only that the
  data were handled correctly. **It is not evidence of accuracy.**
- **Independent validation.** Tolerances were set *before* results, by judgment, for a linear model with no unit
  commitment, one cost per fuel and prior-year parameters. No literature value is relied upon.

| Check | Tolerance | Why |
|---|---|---|
| Nuclear | ±10% | baseload |
| Coal | ±15% | policy caps and outages are not modelled |
| LNG | ±20% | marginal fuel, so residual errors accumulate here |
| Solar | ±15% | uncalibrated reanalysis |
| Wind | ±25% | small fleet; uncertain sites |
| Renewables in total | ±10% | — |
| Hydro + pumped storage | ±25% | — |
| Capacity factors | ±5 pp | — |
| Unserved energy | < 0.01% of demand | any material shedding means the model cannot serve observed demand |
| Hourly solar shape | r ≥ 0.85 | — |
| Numerical feasibility | ≤ 1 MW | nodal balance, line limits |

**Benchmarks are net (sent-out):**
- **Nuclear and coal:** EPSIS plant-level net generation (aux rates 4.95% and 5.69%); unlisted coal is added at the
  listed aux rate.
- **LNG and oil:** KPX gross × (1 − 2.5%). The 2.5% is an assumption.

## 4. Results (`baseline_validation_results.csv`)

| Independent check | Observed 2025 | PRIMARY | SENSITIVITY | DIAGNOSTIC (single node) |
|---|---|---|---|---|
| Net nuclear (TWh) | 175.55 | 152.42 (−13.2%) **FAIL** | 178.60 (+1.7%) PASS | 178.90 (+1.9%) PASS |
| Net coal (TWh) | 161.11 | 123.28 (−23.5%) **FAIL** | 151.61 (−5.9%) PASS | 151.89 (−5.7%) PASS |
| Net LNG (TWh) | 158.00 | 206.70 (+30.8%) **FAIL** | 161.72 (+2.4%) PASS | 160.50 (+1.6%) PASS |
| Solar, dispatched (TWh) | 37.87 | 36.93 (−2.5%) PASS | 41.99 (+10.9%) PASS | 42.83 (+13.1%) PASS |
| Wind, dispatched (TWh) | 3.67 | 2.40 (−34.5%) **FAIL** | 3.39 (−7.6%) PASS | 3.39 (−7.6%) PASS |
| Renewables, solar + wind + hydro (TWh) | 45.34 | 42.53 (−6.2%) PASS | 48.87 (+7.8%) PASS | 49.71 (+9.6%) PASS |
| Hydro + pumped storage (TWh) | 8.23 | 9.87 (+20.0%) PASS | 5.94 (−27.8%) **FAIL** | 5.25 (−36.3%) **FAIL** |
| Capacity factors (nuclear / coal / LNG / solar) | 76.9 / 46.6 / 38.7 / 14.2% | −10.1 / −10.9 / +11.9 / −0.4 pp: 3 FAIL | +1.3 / −2.7 / +0.9 / +1.6 pp: PASS | +1.5 / −2.7 / +0.6 / +1.9 pp: PASS |
| **Unserved energy** | 0 | **15.42 TWh = 2.73% FAIL** | 0.32 TWh = 0.06% **FAIL** | 0 PASS |
| Hourly solar shape, r | ≥ 0.85 | 0.950 PASS | 0.950 PASS | 0.950 PASS |
| Nodal energy balance; line limits; storage state of charge | ≤ 1 MW | PASS | PASS | PASS (no lines) |

**Reported, not validated** (no verified 2025 benchmark):
- **Solar / onshore / offshore curtailment:** primary 5.90 / 0.98 / 0.01 TWh; sensitivity 0.84 / 0.00 / 0.00 TWh;
  single node 0.
- **Pumped-storage discharge:** 6.67 vs 2.45 TWh.
- **Share of line-hours at the limit:** 10.5% vs 1.4%.

**Tally (independent checks):**
- **Primary:** 8 PASS, 8 FAIL.
- **Sensitivity:** 14 PASS, 2 FAIL (unserved energy; hydro + pumped storage).
- **Diagnostic:** 14 PASS, 1 FAIL (hydro + pumped storage), 1 n/a.

## 5. Investigation of discrepancies
1. **Unserved energy in the primary run is a network-data artefact.**
   - Shedding is concentrated in clusters joined to the grid only through thin aggregated links:
     - KR0 35: 54% of its load shed; one link of 57 MW;
     - KR0 18: 72% shed;
     - KR0 6: 18% shed.
   - Several corridors rated 344 MW sit at their limit in 64–98% of snapshots, and shedding occurs in 85.5% of
     snapshots.
   - Cheap nuclear in KR0 15 runs at only 59% of its available output, while LNG near load runs harder.
   - Real 2025 Korea had no comparable load shedding, so **the clustered OSM network with circuits/3 ratings
     under-represents transfer capacity.**
2. **The dispatch layer is adequate.** Without network limits (single node), prior-year availability and costs
   reproduce 2025 nuclear, coal and LNG output within 6% and capacity factors within 3 pp, with no fitting to 2025.
3. **The network layer is not validated.**
   - Tripling line capacity (PyPSA-KR's convention) removes 98% of the shedding and recovers fuel shares.
   - It still leaves 0.32 TWh unserved, above the pre-registered tolerance.
   - Which convention, if either, matches the real grid **cannot be determined without KEPCO line-rating data**
     (data gaps D1–D2).
   - Per the pre-registered rule A4, the better-fitting sensitivity is **not** adopted as the baseline after the
     fact.
4. **Hydro + pumped storage fails in the two better runs.** Pumped storage cycles less when congestion disappears
   (2.45 vs about 4.4 TWh observed). A linear model with near-flat fuel costs under-values arbitrage, and pumped-storage
   duration and efficiency are assumed. This is minor for energy totals but relevant to flexibility.
5. **Wind is under-predicted**, by 7.6% even without network limits. This is consistent with the ERA5 onshore bias
   (`weather_data_assessment.md`).

## 6. Verdict for G4
**PARTIAL.**
- **Achieved:**
  - an hourly baseline was executed (optimal; numerical checks pass);
  - the generation-dispatch layer is validated against independent 2025 data when network limits are removed;
  - solar shape is validated (r = 0.95).
- **Not achieved:**
  - the pre-registered baseline **fails** validation: 2.7% unserved energy and fuel-mix errors of up to 31%;
  - the network representation, which is exactly what a transmission experiment varies, is **unvalidated**, and its
    result swings with an unresolved data question (line ratings).
