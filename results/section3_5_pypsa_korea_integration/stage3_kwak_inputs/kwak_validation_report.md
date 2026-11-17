# Stage Three: validation of the adapted PyPSA-Korea model using Kwak's inputs

- **Pre-registration:** `kwak_validation_configuration.yaml`, committed in `9848bf0` before any solve.
- **Source data:** `data/pypsa_korea_kwak/`, committed in `12c0181`.
- **Collected by:** `pypsa_korea/scripts/report_kwak_validation.py`.

## 1. Outcome

| Possible outcome | Result |
|---|---|
| 1. Reproduction of Kwak's original baseline | Original baseline reproduced: **no**. The test is **blocked**: Kwak's network/bus table, configuration and workflow were not supplied, and his bus IDs do not follow PyPSA-KR numbering |
| 2. Validation of the adapted 56-cluster network | **Not achieved** |
| 3. Partial validation or failure | **This is the outcome.** **Not validated.** K-PRIMARY fails 8 of 16 independent checks, the same count as Stage Two |

Every run solved to optimality. **That is solver success, not model validation.**

## 2. What was run

The only change from Stage Two is amendment KA1: conventional-plant **siting** comes from the coordinates of Kwak's
2025 in-service units.
- KPX 2025 capacity totals by technology are unchanged. Input reconciliation passes 10 of 10 checks in every run.
- Everything else is as in Stage Two: demand (KPX hourly 2025, 565.05 TWh, 95.95 GW peak), renewables, operating
  envelope, costs, network files, busmap correction A1, the HVDC rule, VOLL, 3-hour resolution and HiGHS simplex.
- Kwak's demand (KA2) and costs (KA3) were not used, for the reasons recorded in the pre-registration.

| Run | Network (line ratings) | Judged | Status | Runtime (s) | Generators |
|---|---|---|---|---:|---:|
| S2-PRIMARY (Stage Two) | OSM circuits / 3 | yes (Stage Two) | ok / optimal | 2,032 | 227 |
| S2-SENSITIVITY (Stage Two) | circuits as committed (3×) | no | ok / optimal | 506 | 227 |
| **K-PRIMARY** | OSM circuits / 3 | **yes** | ok / optimal | 2,058 | 246 |
| K-SENSITIVITY | circuits as committed (3×) | no (rule A4) | ok / optimal | 578 | 246 |

K runs have more generators because Kwak's units occupy 45 clusters, against 36 in Stage Two.

## 3. Results (independent checks; full table in `validation_comparison.csv`)

| Check (tolerance) | Observed 2025 | S2-PRIMARY | **K-PRIMARY** | S2-SENSITIVITY | K-SENSITIVITY |
|---|---:|---:|---:|---:|---:|
| Net nuclear, TWh (±10%) | 175.55 | 152.42 (−13.2%) FAIL | **153.20 (−12.7%) FAIL** | 178.60 PASS | 178.59 PASS |
| Net coal, TWh (±15%) | 161.11 | 123.28 (−23.5%) FAIL | **117.32 (−27.2%) FAIL** | 151.61 PASS | 151.11 PASS |
| Net LNG, TWh (±20%) | 158.00 | 206.70 (+30.8%) FAIL | **222.65 (+40.9%) FAIL** | 161.72 PASS | 162.70 PASS |
| Solar, TWh (±15%) | 37.87 | 36.93 PASS | **37.02 PASS** | 41.99 PASS | 41.93 PASS |
| Wind, TWh (±25%) | 3.67 | 2.40 (−34.5%) FAIL | **2.59 (−29.3%) FAIL** | 3.39 PASS | 3.39 PASS |
| Renewables total (±10%) | 45.34 | 42.53 PASS | **43.01 PASS** | 48.87 PASS | 48.81 PASS |
| Hydro + pumped storage (±25%) | 8.23 | 9.87 PASS | **10.04 PASS** | 5.94 FAIL | 6.02 FAIL |
| Capacity factors: nuclear / coal / LNG / solar (±5 pp) | 76.9 / 46.6 / 38.7 / 14.2 | 3 FAIL | **3 FAIL** (67.1 / 33.9 / 54.5 / 13.9) | PASS | PASS |
| **Unserved energy** (< 0.01% of demand) | 0 | 15.42 TWh (2.73%) FAIL | **6.25 TWh (1.11%) FAIL** | 0.32 TWh (0.057%) FAIL | 0.042 TWh (0.0074%) PASS |
| Hourly solar shape r (≥ 0.85) | — | 0.950 PASS | **0.950 PASS** | 0.950 PASS | 0.950 PASS |
| Nodal balance / line limits / storage SOC (≤ 1 MW) | — | PASS | **PASS** | PASS | PASS |
| **Tally (PASS / FAIL)** | | 8 / 8 | **8 / 8** | 14 / 2 | 15 / 1 |

**Reported, not validated** (no 2025 benchmark exists):

| Run | Line-hours at the limit | Curtailment, solar / onshore (TWh) | Pumped-storage discharge (TWh) |
|---|---:|---|---:|
| S2-PRIMARY | 10.5% | 5.90 / 0.98 | 6.67 |
| K-PRIMARY | 10.1% | 5.81 / 0.80 | 6.64 |
| S2-SENSITIVITY | 1.4% | 0.83 / 0.00 | 2.45 |
| K-SENSITIVITY | 1.9% | 0.89 / 0.00 | 2.53 |

## 4. Effect of the power-plant siting (K minus Stage Two on the same network)

Siting is the only change, so these differences come from siting. The deterministic cost perturbation (A3) differs
because the generator count differs, but it is at least four orders of magnitude smaller than the gaps between fuel
costs.

**Primary network:**
- **Unserved energy falls by 59%,** from 15.42 to 6.25 TWh. Shedding falls most in KR0 6 (3.11 → 0.53 TWh) and KR0 18
  (2.11 → 0.53). It stays concentrated in KR0 35 (2.59 TWh), the weakly connected cluster identified in Stage Two.
- **The fuel mix gets worse.** Coal error goes from −23.5% to −27.2% and LNG from +30.8% to +40.9%. With more LNG
  units placed near load, the model replaces congested coal with local LNG instead of shedding load.
- **The result is still 8 PASS / 8 FAIL,** an unchanged tally.

**Sensitivity network:**
- Unserved energy falls from 0.32 to 0.042 TWh and **now passes** the 0.01% tolerance.
- Only the hydro + pumped storage check still fails.
- Under rule A4, this run is **not** substituted for the primary after viewing results.

## 5. Interpretation
- **The dispatch layer remains sound.** With adequate transfer capacity, both siting sources reproduce 2025 nuclear,
  coal and LNG output within about 6%.
- **The binding problem is still the network data, not plant siting.** The results depend on the line-rating
  convention:
  - circuits/3 sheds 1.1–2.7% of demand;
  - circuits ×1 sheds 0.007–0.06%.
- **Kwak's siting helps but does not resolve the line-rating question.** It needs KEPCO line ratings (data gaps D1–D2),
  which Kwak's three files do not contain.
- **Hydro + pumped storage remains under-predicted whenever congestion is low.** This is a known limitation of a linear
  model with near-flat fuel costs.

## 6. Unresolved issues
1. **Line ratings.** These are unknown, and the validation verdict depends on them.
2. **Kwak's network/bus table.** This is needed for:
   - test (a), reproducing his baseline;
   - mapping his demand spatially.
3. **Demand year.** The file name says 2023, the timestamps are 2018, and the pattern fits the 2020 calendar. The
   source and year should be confirmed with Dr Kwak.
4. **Cost values.** The origin of the 49 non-default cost rows is unverified.
5. **Licence terms.** These are not verified for KPX and GEO content (see `data/pypsa_korea_kwak/README.md`).

## 7. Use in the essay
- **Not for Section 3.6.** The judged configuration is not validated, so no hourly result (curtailment, storage,
  balancing or transmission) is a credible finding for the main text. No 2035 grid-adequacy claim is made.
- **Appendix C / reproducibility supplement.** Report:
  - the data provenance;
  - the audit findings;
  - this validation, as **partial**: the dispatch layer is validated, the network layer is not, and Kwak's siting
    reduces load shedding by 59% but does not achieve validation.
- **Primary evidence is unchanged.** The annual capacity-expansion LP and the economic assessment remain the primary
  evidence. Their results are unchanged.
