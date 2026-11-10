# Final findings validation

_Validation of the integrated H1–H4 assessment committed as `94bffbe`. This document re-reads the committed
outputs and recomputes the headline results arithmetically. No optimisation was re-run, no model was changed and
no earlier output was modified._

_Generated tables are in `results/phase3_final_validation/`. In this document they are cited as
**[REC id]** (`headline_results_reconciliation.csv`), **[DSC]** (`definitive_scenario_comparison.csv`),
**[THR]** (`acceleration_thresholds.csv`) and **[WEB]** (`weak_evidence_breakdown.csv`). Source paths are
relative to `results/phase3_integrated_assessment/`._

## 1. Summary of the validation

- **Every headline number reproduces exactly from the committed outputs.** There are no arithmetic or
  transcription errors.
- **Six headline statements need re-framing.** In each case the number is right, but the configuration behind it
  was not stated clearly enough:
  1. **198.8 TWh** comes from a pathway with **no annual offshore construction limit**. It is an optimistic upper
     bound, not a delivery pathway. With the plan's wind installation rate as the cap, the same pipeline yields
     **179.5 TWh**.
  2. **1.30×** is the threshold for one configuration only (plan-implied rates, no named projects, unidentified
     offshore allowed). Plan-rate thresholds across configurations range from 1.24× to 1.46×.
  3. **The 44% weak-evidence share** uses total 2035 renewable generation as the denominator, including the existing
     fleet. Relative to new generation it is 64%; relative to named-project generation it is 98%.
  4. **The USD 62–77 bn CAPEX** is an *unconstrained lower bound*: all-solar, built in one year with no
     installation limit. It is not the cost of a deliverable pathway.
  5. **The "+23 GW / +USD 19.5 bn robustness premium"** is a difference between two schedules at different
     installation multipliers. It is not a conventional robustness premium.
  6. **The "eight robust scenarios"** are four effective conditions, because the commissioning-delay dimension had
     no effect.
- **Two limitations are flagged for future work** rather than corrected:
  - **The commissioning-delay experiment is uninformative by construction.** Section 5.
  - **The largest-ranked sensitivity (statistical coverage) is a mixed-basis calculation.** Section 6.
- **One success is fragile.** The only scenario-matrix success outside Model A (C4 pipeline at plan rates, constant
  demand) has a margin of 1.47 TWh. That is smaller than the indicative wind calibration bias in that pathway
  (≈ 1.96 TWh), so it is not a robust attainment.

## 2. Task 1: validation of each headline result

Unless stated otherwise:
- capacity factors are the official central values (solar 0.1502 and onshore 0.2128, KPX/IRENA 2018–25 median;
  offshore 0.30, an external midpoint);
- results are minimum-GW solutions after a first stage that minimises the shortfall;
- the multiplier is m = 1.

| # | Reported | Validated | Recomputation | Configuration | Status |
|---|---|---|---|---|---|
| 1a | Historical growth 5.26 TWh/yr | 5.2582 | (57.2886 − 20.4811)/7 | KPX strict renewables 2018–25; descriptive mean (n = 7) | confirmed [REC 1a] |
| 1b | Acceleration 2.30× (constant generation) | 2.2970 | (0.30 × 593.571 − 57.2886)/10 = 12.078; ÷ 5.258 | demand A_constant; accounting | confirmed [REC 1b] |
| 1c | Acceleration 2.86× (official) | 2.8558 | (207.45 − 57.2886)/10 = 15.016; ÷ 5.258 | demand B_official | confirmed [REC 1c] |
| 2a | Requirement 207.45 TWh | 207.45 | 0.30 × 691.5 | KEEI compilation of the 11th Basic Plan | confirmed |
| 2b | Plan gap 27.55 TWh | 27.55 | 207.45 − 179.9 | plan renewables 2035 | confirmed; distinct from the 29.38 TWh demand burden [REC 2c] |
| 3a | 102.7 TWh | 102.705 | base 60.441 + unnamed 42.264 | Model B, envelope e1 (solar 3.15, onshore 0.16 GW/yr), offshore 0.005 GW/yr | confirmed |
| 3b | 115.8 TWh | 115.776 | 60.441 + named 13.143 + unnamed 42.192 | Model C, tier C2, envelope e1 (solar/onshore), **no annual offshore cap** | confirmed |
| 3c | 173.4 TWh | 173.359 | 60.441 + unnamed 112.917 | Model B, e4 plan-implied rates; unnamed offshore allowed from 2030 within the combined wind cap | confirmed |
| 3d | 198.8 TWh | 198.800 | 60.441 + named 90.183 + unnamed 48.175 | Model C, tier C4, e3 peak (solar/onshore), **no annual offshore cap** | confirmed, **re-framed** (§3) |
| 4 | 1.30× minimum acceleration | 1.3037 | bisection to s* = 0 | B-e4 only | **pathway-specific** (§3) |
| 5 | 44% weak evidence | 44.37% | 88.215/198.800 (project-level recomputation 88.214) | C4 peak, official | confirmed, **re-framed** (§4) |
| 6 | Robust 1.77×, eight scenarios | 1.7656 | shared-schedule LP, bisection on the worst case | C3, plan rates | confirmed; **4 effective scenarios** (§5) |
| 7 | +23 GW, +USD 19.5 bn | 23.006 GW; 19.472 bn | 119.153 − 96.147; 110.356 − 90.884 | C3 at ×1.7656 vs ×1.4209 | confirmed, **re-framed** (§7) |
| 8 | CAPEX USD 62–77 bn | 61.773–77.201 | 89.4 / 111.7 GW solar × USD 691/kW | Model A-market, min-CAPEX, A_constant / B_official | confirmed, **re-framed** (§7) |
| 9 | ~20% wind calibration | +19.82% (+0.726 TWh) | 8.76 × 0.2128 × 2.356 GW vs 3.665 TWh observed | 2025 calibration | confirmed; limitation flagged (§6) |

**Inputs common to all rows:**
- Demand cases `A_constant` 593.571, `B_official` 691.5, `V_bp10_interp` 659.717 and `S_stress` 718.443 TWh. Model
  parameters are in `model_parameter_register.csv`.
- **Evidence tiers** come from the Phase 2B register `2026-11-2b`:
  - C1: primary-verified, central;
  - C2: plus press-verified;
  - C3: plus tracker, central;
  - C4: plus tracker, accelerated windows.
- **Envelopes:**

  | Envelope | Solar (GW/yr) | Onshore (GW/yr) | Offshore (GW/yr) |
  |---|---|---|---|
  | e1 sustained median 2018–25 | 3.148 | 0.161 | 0.005 |
  | e3 peak | 3.908 | 0.230 | 0.10 |
  | e4 11th-Plan net additions, 2026–30 | 4.74 | 3.06 (onshore + offshore combined) | — |
  | e4 11th-Plan net additions, 2031–35 | 2.867 | 2.867 (onshore + offshore combined) | — |

## 3. Task 2: why 198.8 TWh and 1.30× are not contradictory

The two results come from **different constraint sets**. They are not two readings of the same model.

| Dimension | 198.8 TWh (C-C4 peak rates) | 1.30× (B-e4 plan-implied) |
|---|---|---|
| Model | C (named projects as optional variables) | B (no named projects) |
| Evidence tier / eligibility | C4: 169 eligible projects, 32.5 GW offshore | none |
| Solar and onshore envelope | e3 peak historical (3.91 / 0.23 GW/yr) | e4 plan-implied (solar 4.74 / 2.87; wind combined 3.06 / 2.87) |
| Offshore annual limit | **none**: pipeline windows only | combined wind cap shared with onshore |
| Unnamed offshore | not allowed | allowed from 2030 |
| Multiplier | 1.0 | 1.30 (minimum giving zero shortfall) |
| Result | 8.65 TWh short | 207.45 TWh just met |

**Why 198.8 TWh is an upper bound:**
- It commissions **32.5 GW of offshore wind** by 2035, with no annual limit.
- That exceeds the 11th Basic Plan's **entire combined onshore + offshore net wind addition** for 2026–35 (29.6 GW).
- It compares with 0.25 GW installed at end-2025 and a historical peak of 0.10 GW/yr.
- **The same C4 pipeline under the plan's wind rate (C-C4 plan rates) yields 179.5 TWh.** 7.0 GW of eligible
  offshore (9.4 GW in total) cannot be commissioned within the annual limit [REC 3e].
- The 19.3 TWh gap between the two results is the measured effect of an annual offshore delivery constraint on the
  same project list.

**The absent limit was by design but not labelled.** The hist/peak C-configurations were specified with the
offshore option "window only, no annual offshore limit", to isolate the pipeline effect. The deployment labels did
not say so. Every row of [DSC] now carries an explicit `offshore_limit` field.

**The threshold depends on the configuration.** With the multiple of the government's planned rates as the base,
under official demand [THR]:

| Configuration (plan-rate base) | m* | Implied solar 2026–30 (GW/yr) | Implied wind 2026–30 (GW/yr) | Weak-evidence share at m = 1 |
|---|---|---|---|---|
| B-e4 (no named projects; unidentified offshore allowed) | 1.30 | 6.18 | 3.99 | 0% |
| C2 plan + unidentified offshore | 1.29 | 6.11 | 3.94 | 5.0% |
| C4 plan (tracker, accelerated) | 1.24 | 5.88 | 3.80 | 37.4% |
| C3 plan (tracker, central) | 1.42 | 6.74 | 4.35 | 8.1% |
| C2 plan (press-verified) | 1.43 | 6.76 | 4.36 | 6.8% |
| C1 plan (primary-verified only) | 1.46 | 6.90 | 4.45 | 0% |
| C3, robust across 4 effective scenarios | 1.77 | 8.37 | 5.40 | — |

- **The policy-relevant finding** is that 30% under official demand needs sustained installation **24–46% above the
  government's own planned net additions**. Which value applies depends on how much weakly evidenced or
  unidentified capacity is admitted.
- **The lowest plan-rate thresholds are the least supported by evidence.** C4 relies on weakly evidenced projects.
  B-e4 and the unidentified-offshore case rely on offshore wind for which no project has been identified.
- **Not plan-rate based:**
  - historical-base thresholds (e1: 3.2–3.5×) describe the gap to past performance;
  - C4 peak's 1.17× is relative to *peak historical* solar/onshore rates with uncapped offshore. It is not comparable
    and is not a headline.

## 4. The weak-evidence share (Task 1 item 5)

Pathway: **C-C4 peak rates, official demand, min-GW, m = 1** [WEB].

- **Numerator:** 2035 generation from commissioned named projects classed as weak, 88.21 TWh. A project is weak if
  `delivery_verification` is not "construction independently documented" or "financing/FID documented".
- **Denominator as reported:** total 2035 renewable generation, 198.80 TWh. This includes the existing fleet plus
  hydro and bioenergy, 60.44 TWh.

| Denominator | TWh | Weak share |
|---|---|---|
| Total 2035 renewable generation (as reported) | 198.80 | **44.4%** |
| New generation 2026–35 | 138.36 | 63.8% |
| Named-project generation | 90.18 | 97.8% |
| 30% requirement (official) | 207.45 | 42.5% |

**Contributing projects:**
- 169 projects with 35.56 GW commissioned, of which 34.81 GW is weak.
- Only **749 MW** has independent construction evidence: Sinan Wui (390 MW) and Yeonggwang Nakwol (359 MW).
- Offshore commissioned MW by delivery category:

  | Delivery category | MW |
  |---|---|
  | No verified milestones | 19,151 |
  | Permitting and grid approvals | 4,448 |
  | Auction/offtake | 4,252 |
  | Early-stage | 3,909 |
  | Construction evidence | 749 |

- Onshore and solar together add 3,051 MW, all weak.
- Commissioning-year basis:

  | Basis | MW |
  |---|---|
  | Tracker target years | 18,937 |
  | Phase 2B lead-time assumptions | 16,367 |
  | Documented evidence years | 256 |

- The full project list is in `weak_evidence_projects_c4_peak_official.csv`.

**Under a looser definition** that treats auction/offtake and permitting as adequate, the weak offshore MW falls
from 31.76 GW to about 23.06 GW. The category table lets readers apply that definition.

**Other figures quoted earlier refer to different pathways:**

| Pathway | Weak-evidence share |
|---|---|
| C4 hist, official | 46.4% |
| C4 hist, constant | 49.0% |
| C4 peak, constant | 49.4% |
| C4 plan, official | 37.4% |
| C4 hist, official / stress, at the required multiplier: share from *all* named projects, any evidence class (`delivery_dependency.csv`) | 43.5% / 42.0% |
| C4 plan, at the required multiplier: share from all named projects | 39.5–39.8% |

## 5. Sensitivity interpretation (amendment 4)

### Why commissioning delay produces identical results

**The delay dimension is uninformative because of how the experiment was built.** It does not show that timing is
unimportant.

- **Mechanism.** In `src/korea2035/integrated/optimise.py:73`, `delay` lags the *generation* year of an optional,
  reschedulable commissioning variable z[p,y]. The annual installation limit applies in the decision year y.
- **Why the LP is unaffected.** The LP simply schedules named projects earlier within their windows. Under the
  binding combined wind limit, this swaps named offshore against unnamed onshore in those years, so the 2035 output
  does not change.
- **Window slack.** All C3 project windows open by 2031, so even a +2-year delay leaves full 2035 output. Only C4
  windows opening in 2033–34 (1.41 GW) could be affected.
- **Where the zero result appears:**
  - the one-at-a-time sensitivity (Δ = 0.000 TWh);
  - the robust analysis, where delay 0 and delay +1 give identical results in every condition. The "eight
    scenarios" are therefore four effective conditions: {official, stress} × {all capacity factors central,
    all low}.
  - The binding condition is **stress demand with low capacity factors**: 215.53 TWh = 0.30 × 718.44.
- **H4 status.** The effect of commissioning delay is **inconclusive**.
- **Future work.** Model a delay as a shift of the eligibility window (earliest year + d), with installation limits
  applied in the operating year. This is not done here because it would be a model change.

### Wind calibration and the constant-demand success

**The calibration bias.**
- With the central capacity factor (0.2128), the model gives 4.39 TWh of wind in 2025 against 3.67 TWh observed
  (+19.8%).
- The capacity factor implied by 2025 itself is 0.178, the lowest of 2018–25.
- **Effect on the negative findings.** The bias favours feasibility, so they are conservative. The low-wind
  capacity-factor sensitivity (0.174) adds 8.46 TWh to the C3 shortfall and raises m* by 0.14.

**The constant-demand successes.** The only scenario-matrix success outside the unconstrained Model A is the C4
pipeline at plan rates under constant demand.

| Measure | Value |
|---|---|
| Maximum achievable 2035 renewable output | 179.54 TWh |
| Requirement (constant demand) | 178.07 TWh |
| **Margin** | **1.47 TWh** |
| Onshore fleet by 2035 in this pathway | 6.35 GW |
| Indicative onshore bias (6.35 GW × 8.76 × (0.2128 − 0.1776)) | ≈ 1.96 TWh |

- The indicative bias **exceeds** the margin. If the 2025 wind performance persisted, this success would plausibly
  turn into a small shortfall (not re-run).
- This success also draws 37.7% of its output from weakly evidenced projects.
- **It is therefore not reported as robust attainment.**
- The other constant-demand successes (C4 hist, margin 10.0 TWh; C4 peak, 20.7 TWh) both rely on uncapped offshore
  and on 49% weak-evidence output.
- No re-run with the 2025-implied capacity factor was made, so the status of the C4 plan-rate success under that
  value is **unresolved** and flagged.

## 6. Mixed-basis coverage sensitivity (new flag)

**The issue.** The sensitivity labelled "statistical coverage (KPX / Ember CFs)" had the largest single effect
(−21.6 TWh shortfall). However, `analysis.make(cf_basis="ember")` switches both the capacity factors (solar 0.173)
and the non-VRE renewables (Ember 24.11 TWh) to the Ember basis. It evaluates them against the **KPX-basis**
demand (691.5 TWh).

**Consequence.** This mixes Ember numerator inputs with a KPX denominator, contrary to the rule that the two bases
are kept separate. It measures a statistical coverage difference, not a technology-performance uncertainty.

**Ranking without it.** The performance and scenario uncertainties ranked by swing are:

| Uncertainty | Swing (TWh) |
|---|---|
| 2035 demand | 17.6 |
| Evidence tier | 14.6 |
| Wind capacity factor | 12.0 |
| Solar capacity factor | 11.3 |
| Offshore capacity factor | 9.2 |
| 2035 commissioning availability | 9.1 |

**Flag.** The statement in the 94bffbe report that coverage choice is "the largest single parameter effect" should
be read as a warning about definitions, not as a result. A consistent Ember-basis run would need an Ember-basis 2035
demand and was not attempted.

## 7. Economics (amendment 3; Task 4)

| Estimate | Value (bn 2024 USD) | Schedule | Classification |
|---|---|---|---|
| Model A-market, min-CAPEX, constant / official | 61.8 / 77.2 | 89.4 / 111.7 GW solar; no installation limits; built in a single year (peak annual = total) | **unconstrained lower-bound CAPEX**, not a pathway cost |
| C3 × 1.4209 plan rates, shared schedule | 90.9 | 96.1 GW; meets official central case (207.66 TWh) | indicative capital of a specified constrained pathway |
| C3 × 1.7656 plan rates, robust shared schedule | 110.4 | 119.2 GW; meets all 4 effective conditions | indicative capital of a specified constrained pathway |
| C4 peak, constant demand, min-CAPEX / min-GW | 99.6 / 109.8 | uncapped offshore pathway | indicative capital of an optimistic upper-bound pathway |
| Non-attaining pathways (e.g. B-e4 88.6, C3 66.8, C4 peak 122.1) | — | — | capital of pathways that fall short; not costs of reaching 30% |

**Treatment of named and unnamed capacity.**
- CAPEX is applied to all new capacity: named (z) plus unnamed (x).
- It uses IRENA 2024 global weighted-average installed costs: solar 691, onshore 1,041 and offshore 2,852 USD/kW.
- Existing capacity carries no cost.
- Korean offshore project budgets (5.5–8.7 bn KRW/MW, nominal) are reported separately in KRW and not converted.
  They indicate offshore costs above the IRENA global average.

**The USD 19.5 bn / 23.0 GW difference** compares two specified schedules of the same shared-decision LP:
- (a) the minimum uniform scaling of plan rates (×1.7656) at which one schedule meets 30% under stress demand with
  low capacity factors;
- (b) the scaling (×1.4209) at which it meets the official central case.

It is the extra capital implied by covering the worst tested condition. It is **not a conventional robustness
premium**. The same-multiplier comparison of a shared schedule with scenario-specific optima gives a premium of 0,
because at every multiplier tested the binding scenarios require the maximum build.

**What the CAPEX figures establish:**
- the order of magnitude of up-front capital at global costs (roughly USD 60–120 bn over 2026–35);
- that capital rises with demand growth and with installation-rate-constrained, robust pathways.

**What they do not establish:**
- financing availability, cost of capital (no Korean WACC), LCOE or revenue adequacy;
- grid connection and reinforcement (e.g. the Honam grid-constraint designation), transmission, storage and
  flexibility;
- curtailment management and system balancing;
- development, permitting and land costs, O&M, and decommissioning;
- supply-chain and port capacity;
- commercial viability.

Economic and commercial feasibility therefore remains **unresolved**.

**The most important evidence gaps:**
1. **Project finance.** Financial close (FID) is documented only for Sinan Wui; Wando Geumil has an arranger mandate.
2. **Revenue certainty.** REC/auction outcomes, including failed bids (Firefly), and developer exits.
3. **Grid connection.** Regional connection capacity and reinforcement costs.
4. **Korea-specific costs.** Onshore and solar CAPEX and a Korean WACC.

## 8. Definitive scenario comparison

Official demand (691.5 TWh, requirement 207.45 TWh), central capacity factors, min-GW, m = 1 unless stated. The
full table, with GW by technology, binding constraints and source keys, is in `definitive_scenario_comparison.csv`.

| Pathway | Envelope / tier | Offshore limit | Max 2035 RE (TWh) | Margin vs 30%: constant / official / stress | m* (base) | Weak-evidence share | Indicative CAPEX bn USD | Decisive constraint | Class |
|---|---|---|---|---|---|---|---|---|---|
| B-e1 | historical sustained / none | 0.005 GW/yr; unnamed from 2030 | 102.7 | −75.4 / −104.7 / −112.8 | 3.48 (hist) | 0% | 23.5 | historical solar/onshore rates | rate-constrained (historical) |
| B-e3 | historical peak / none | 0.10 GW/yr | 114.8 | −63.3 / −92.6 / −100.7 | 2.71 (hist) | 0% | 31.1 | historical peak rates | rate-constrained (historical) |
| B-e4 | plan-implied / none | combined wind cap; unnamed from 2030 | 173.4 | −4.7 / −34.1 / −42.2 | **1.30 (plan)** | 0% (17.4 GW unidentified offshore) | 88.6 | plan solar and wind rates | rate-constrained (plan) |
| C2 hist | historical sustained / C2 | **none** (pipeline only) | 115.8 | −62.3 / −91.7 / −99.8 | 3.17 (hist) | 9.7% | 37.7 | rates + pipeline size | evidence-constrained |
| C3 plan | plan-implied / C3 | combined wind cap; pipeline only | 165.3 | −12.8 / −42.2 / −50.3 | **1.42 (plan)** | 8.1% | 66.8 | plan rates; pipeline fully used | evidence-constrained |
| C4 plan | plan-implied / C4 | combined wind cap; pipeline only | 179.5 | **+1.5** / −27.9 / −36.0 | **1.24 (plan)** | 37.4% | 103.3 | combined wind rate | weakly evidenced pipeline |
| C4 peak | historical peak / C4 | **none** (pipeline only) | 198.8 | +20.7 / −8.7 / −16.7 | 1.17 (peak hist; not comparable) | 44.4% | 122.1 | pipeline size and evidence quality | **optimistic upper bound** |
| A-market (min-GW / min-CAPEX) | none / none | none (resource bound only) | 681.8 | attains in all | — | 0% | 144.4 / **77.2** | offshore market potential (min-GW) | **unconstrained technical bound** |
| C3 × 1.42 (shared) | plan × 1.4209 / C3 | combined wind cap | 207.7 | — / +0.2 / −7.9 | 1.42 | — | 90.9 | installation rate | above-plan rates |
| C3 × 1.77 (robust) | plan × 1.7656 / C3 | combined wind cap | 242.2 | — / +34.7 / +26.6 (0 at low capacity factors) | 1.77 | — | 110.4 | stress demand × low capacity factors | above-plan rates |

## 9. Decisive constraint by scenario (amendment 5)

| Case | Decisive constraint (from `binding_constraints` and the shortfall) |
|---|---|
| Historical rates (B-e1, B-e3) | Solar and onshore installation rates. Even unlimited time-shifting cannot overcome about 3 GW/yr of solar |
| Plan-implied rates (B-e4, C1–C3 plan) | Plan solar and combined wind rates. Where named projects are eligible, the evidence-supported pipeline is fully used (`project_mw` binding) and is small (0.7–5.4 GW offshore) |
| Expanded pipeline at plan rates (C4 plan) | The combined wind rate. The pipeline is larger than can be installed |
| Expanded pipeline with uncapped offshore (C4 hist/peak) | Pipeline size and, decisively, evidence quality: 97.8% of named generation is weakly evidenced |
| Technical bound (Model A) | Resource potential only, binding for offshore in the min-GW solution. Potential is not limiting for a solar-led mix |
| Robust schedule | The worst tested condition, stress demand with low capacity factors |
| Across demand cases | Demand growth turns near-misses into clear misses. The C4 pathways meet 30% under constant demand but none does under official demand |

## 10. Provenance note

The 94bffbe research documents state "code base revision `b2bbfb655ad25c40d84ab013274e30dfdbf182e2+dirty`".

**What happened:**
- The outputs were generated from an uncommitted working tree on top of commit `b2bbfb6` (Phase 3B).
- Two consecutive full runs produced byte-identical outputs (42 files).
- The code was then committed unchanged as `94bffbe`.

**Resolution:**
- The correct revision for those outputs is `94bffbe`.
- The historical files are not altered. This note records the explanation.
- Their SHA-256 hashes are recorded in `results/phase3_final_validation/integrated_outputs_sha256.csv`.

## 11. Limitations flagged for future investigation (not corrected here)

1. **Commissioning delay.** Reformulate it as an eligibility-window shift with installation limits in the operating
   year (§5).
2. **Offshore installation limits.** Run the hist/peak C-configurations with an explicit offshore annual limit, and
   label all offshore options (§3).
3. **Wind capacity factor.** Run a calibration case with the 2025-implied wind capacity factor (0.178), especially
   for the C4 plan-rate constant-demand case (§5).
4. **Coverage sensitivity.** Run a consistent Ember-basis sensitivity with an Ember-basis demand (§6).
5. **Korea-specific economics.** Gather Korean CAPEX, WACC and grid-connection costs; a system-cost model is needed
   for economic feasibility (§7).
6. **Gross vs net installation.** Plan-implied rates are net additions; gross installation (including
   retirements) is higher.
