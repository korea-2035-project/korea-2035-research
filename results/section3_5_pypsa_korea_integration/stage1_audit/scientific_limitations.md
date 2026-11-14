# Scientific limitations of a 2035 PyPSA-Korea simulation

**Classification.**
- **Critical:** must be resolved before any 2035 scenario is run. Without a fix, results could not be interpreted.
- **Material:** can be handled by explicit assumptions plus a sensitivity test.
- **Minor:** unlikely to change the study's conclusions.

The classifications refer to the proposed experiment: does fixed accelerated renewable capacity integrate under
baseline vs reinforced transmission?

| # | Issue | Class | Basis for the classification | Required handling |
|---|---|---|---|---|
| L1 | **No validated baseline.** The model has never been run here, and the repository has no benchmarks. The published 2023 validation is in a paper whose full text is inaccessible (HTTP 403) | **Critical** | Without a reproduced and validated reference year, 2035 curtailment and congestion numbers have no credibility check. A successful solve is not validation | Run and validate a recent year (2023 or 2025) against KPX generation by source, peak demand and curtailment, with stated tolerances |
| L2 | **Missing 2035 conventional fleet.** OSM holds about 48% of nuclear, 71% of coal and 35% of gas capacity relative to KPX 2025; the 2035 plan fleet is not extracted | **Critical** | Dispatchable capacity, and especially must-run nuclear, determines when renewables are curtailed. An incomplete fleet would either produce load shedding or mis-state curtailment | Build a 2035 custom powerplants file from the 11th Basic Plan, with unit locations from KPX or GEM |
| L3 | **Weather data unavailable.** There is no cutout; ERA5 2018 needs a CDS key | **Critical** (execution blocker) | Without hourly availability profiles there is no renewable output to curtail | Obtain a CDS key (ERA5) or use the 2013 bundle or KPG 193 2022 data, stating the year |
| L4 | **Total generation ≠ demand.** 691.5 TWh is total generation | **Critical** | Using it as load mis-states both demand and the 30% denominator (by the loss and own-use share) | Define load from documented consumption and loss shares; keep 691.5 TWh as the denominator for the RE share, reported separately |
| L5 | **Location of unnamed renewable capacity unknown** (for example, 49.3 GW of unnamed solar in B-e4 × 1.304) | **Critical** for congestion results; **Material** if handled by sensitivity | Where capacity sits determines which corridors congest. An arbitrary allocation could manufacture or hide congestion | Use an explicit rule (pro rata to potential) **and** a second rule (pro rata to the existing distribution). Report the range; never invent sites |
| L6 | **Outdated or unvalidated transmission network** (2018-era OSM; completeness unknown) | **Material** (Critical for Case B's definition) | Case A vs Case B compares *differences*, which partly cancels a common network error. But missing lines would inflate congestion in both | Validate total line length and capacity by voltage against KEPCO statistics; document `under_construction` handling |
| L7 | **Unsupported reinforcement assumptions.** No KEPCO plan is archived | **Critical** for Case B | A reinforcement chosen arbitrarily (for example, `ll` v1.25) answers a stylised question, not "the planned grid" | Use named documented projects from KEPCO's plan, **or** label Case B explicitly as a stylised volume sensitivity |
| L8 | **Capacity-factor definitions differ.** The LP uses effective CFs; PyPSA uses available output | **Material** | It changes the annual energy available and so the share reached; it can be quantified | Reconcile: calibrate to observed generation plus curtailment, or report both |
| L9 | **Curtailment embedded in historical CFs** | **Material** | If profiles are calibrated to the LP's effective CFs, curtailment is counted twice | Do not calibrate to effective CFs (see L8) |
| L10 | **Storage double-counting and confounding** | **Material** | Extendable batteries would absorb curtailment differently in A and B; pumped storage is not renewable | Fix storage (pumped storage 4.70 GW, KPX; documented battery capacity) identically in both cases; no expansion |
| L11 | **Weather-year uncertainty** | **Material** | Curtailment varies with the weather year; one year is a scenario | Run at least two weather years if data allow; otherwise state the limitation |
| L12 | **Unserved demand and infeasibility** | **Material** | An incomplete fleet shows up as load shedding; the effective VoLL setting (≈ 1,000 EUR/MWh from the boolean config) affects dispatch | Set VoLL explicitly; treat any shedding as a model-adequacy diagnostic, not as a 2035 finding |
| L13 | **Hydro and bioenergy double-counting** between the LP constant and PyPSA dispatch | **Material** | Counting them twice would overstate the RE share | Count once (PyPSA); reconcile with 15.75 TWh |
| L14 | **No unit commitment** (linear DC-OPF; no minimum loads or ramping) | **Material** | It understates the inflexibility of nuclear and coal, so curtailment is likely understated | State it; optionally set nuclear `p_min_pu` as a sensitivity |
| L15 | **Lossless DC flow approximation** | **Minor** | Loss effects are small relative to curtailment and congestion at national scale | State it |
| L16 | **Network clustering resolution** (for example, 25–56 buses) | **Material** | Clustering hides intra-cluster congestion and so understates curtailment | Run two resolutions if feasible (for example, 56 and 100) |
| L17 | **Software age** (PyPSA 0.24 / pypsa-earth v0.3.0, Dec 2023) | **Minor** | The formulation is standard; the risk is to installability, not to the science | Pin the environment; document versions |
| L18 | **Solver substitution** (Gurobi → HiGHS) | **Minor** | Same LP optimum within tolerance; affects only runtime | Document it; compare objectives on the validation year |
| L19 | **Cost data not Korea-specific** (DEA 2030) | **Minor** for curtailment and congestion with fixed capacities; **Material** for operating-cost outputs | With fixed capacities, costs affect only merit order | Report operating cost only with a caveat |
| L20 | **Interpretation risk in the essay** | **Material** | A single stylised 2035 run on a partially validated model could be over-interpreted | Present it as a conditional sensitivity, not a forecast; keep it secondary to the annual-model findings |

**Count.**
- **Critical: 6** (L1–L5, L7). L5 is critical for congestion results, L7 for the definition of Case B, and L3 is
  also an execution blocker.
- **Material: 10** (L6, L8–L14, L16, L20).
- **Minor: 4** (L15, L17–L19). L19 is Material for operating-cost outputs.
