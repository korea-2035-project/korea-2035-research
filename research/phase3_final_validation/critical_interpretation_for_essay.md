# Critical interpretation for the essay

_Working material for the essay "Can South Korea Achieve Its Target of 30% Renewable Electricity Generation by
2035? A Technological and Economic Assessment" (about 2,000 words). It is not submission-ready prose. It provides:_
- _an evidence-to-claim matrix;_
- _discussion notes;_
- _a section structure;_
- _figure explanations;_
- _phrasing guidance._

_Every claim is traced to a committed file, model configuration or documented assumption. Citations use the
reconciliation ids in `results/phase3_final_validation/` (**[REC]**, **[DSC]**, **[THR]**, **[WEB]**, **[ECM]**
= `evidence_to_claim_matrix.csv`)._

## 1. Evidence-to-claim matrix

| # | Claim the essay can make | Evidence (file / key) | Strength | Required caveat |
|---|---|---|---|---|
| C1 | Official-basis renewable generation grew by about 5.3 TWh a year in 2018–25 | `historical_vs_required_growth.csv` [REC 1a] | empirical (descriptive) | 7 annual changes; utilities only (KPX) |
| C2 | Growth accelerated significantly after 2012 | `regression_diagnostics.csv` Ember 2013 [REC 1d] | empirical (statistical) | Ember basis; acceleration ≠ sufficiency |
| C3 | 30% needs 2.3× (constant demand) to 2.9× (official projection) the historical growth rate | [REC 1b, 1c] | accounting | depends on the 2035 demand assumption |
| C4 | Projected demand growth adds 29.4 TWh to the requirement; 30% exceeds the plan's own renewable projection by 27.6 TWh | [REC 2b, 2c] | accounting on published projections | two different quantities; never add them |
| C5 | Historical installation rates would deliver roughly 103–115 TWh (15–17%) in 2035 under official demand | [DSC B-e1, B-e3] | conditional (model) | central capacity factors; wind CF overstated vs 2025 |
| C6 | The government's planned installation rates would deliver about 173 TWh (25%), 34 TWh short | [DSC B-e4] | conditional | net rates; includes 17.4 GW of unidentified offshore |
| C7 | The evidence-supported offshore pipeline is small: 0.75–5.0 GW, of which 0.75 GW has construction evidence | [WEB]; Phase 2B register | empirical (evidence classes) | evidence cutoff of the register |
| C8 | Even the largest tracked pipeline falls short under official demand: 179.5 TWh with planned wind rates; 198.8 TWh only if 32.5 GW of offshore could be built without any annual limit | [REC 3d, 3e, 4b] | conditional | 198.8 is an optimistic upper bound |
| C9 | In that upper-bound pathway, about 44% of all 2035 renewable output (98% of named-project output) relies on projects without construction or financing evidence | [REC 5; WEB] | empirical classes × model schedule | state the denominator |
| C10 | Reaching 30% under official demand needs sustained installation about 24–46% above the plan's net additions; about 77% above to cover high demand with poor performance | [THR; REC 6] | conditional | uniform scaling; the lower values rely on weak or unidentified capacity; 4 effective scenarios |
| C11 | At global costs the up-front capital is at least USD 62–77 bn (unconstrained lower bound), and about USD 91–110 bn for rate-constrained schedules that meet the target | [REC 8; DSC] | conditional (IRENA global costs) | excludes grid, system and financing costs; not a financing requirement |
| C12 | Economic and commercial feasibility cannot be established from available data | `economic_feasibility_assessment.md`; [ECM] | unresolved | name the gaps |
| C13 | The effect of commissioning delays was not identified | [REC V4-delay] | unresolved (method limitation) | do not claim delays are unimportant |

## 2. Five distinctions the essay should make explicitly

| Distinction | What the analysis shows | Where |
|---|---|---|
| Historical vs required growth | 5.3 vs 12.1–15.0 TWh/yr (2.3–2.9×) | C1, C3 |
| Resource potential vs construction feasibility | Resource potential (secondary-reported KEA figures) exceeds the requirement about 3× (market potential, 666 TWh/yr) to about 25× (technical potential). Annual installation limits bind in every rate-constrained pathway | C5, C6; [DSC A-market] |
| Announced capacity vs evidence-supported commissioning | 32.5 GW of offshore tracked (C4) vs 0.75 GW with construction evidence | C7, C9 |
| Mathematical attainment vs credible delivery | 30% is attained only (i) without installation limits (Model A), (ii) at constant demand with weak or uncapped offshore, or (iii) at 1.24–1.46× plan rates | C8, C10 |
| Indicative CAPEX vs economic feasibility | Capital orders of magnitude only; financing, grid and system costs are unresolved | C11, C12 |

## 3. Decisive constraint by scenario

| Scenario family | Decisive constraint | Implication for the essay |
|---|---|---|
| Continuing historical installation | Solar and onshore build rates (about 3.1–3.9 GW/yr solar; 0.2 GW/yr onshore) | The gap is one of speed, not of resource |
| Government's planned rates | Plan solar and wind rates; the evidence pipeline is exhausted | Even full plan delivery leaves 34–42 TWh unmet |
| Expanded (tracker) pipeline at plan rates | Combined wind installation rate; the pipeline exceeds what can be installed | Rate limits, not project announcements, cap output |
| Expanded pipeline with uncapped offshore | Evidence quality and pipeline size | Upper bound only; depends on weakly evidenced projects |
| Unconstrained technical model | Resource potential (non-binding for solar) | Shows technical, not practical, feasibility |
| Robust schedule | Stress demand combined with low capacity factors | Covering adverse conditions raises the requirement to about 1.77× plan rates |
| Demand cases | Constant → official demand turns every C4 success into a shortfall | Demand growth is decisive at the margin |

## 4. Critical discussion notes (by theme)

**Historical pace.**
- Separate the statistical result (a significant post-2012 acceleration) from the policy conclusion (insufficient
  pace).
- Possible counter-argument: growth may accelerate again, as after 2012 and 2017. Response: even the post-2017
  regime (≈ 5.4 TWh/yr, Ember) or the upper 95% bound leaves the 2035 requirement unmet [REC 1a–1c].

**Demand.**
- Present 29.38 TWh (demand burden) and 27.55 TWh (plan gap) as answers to different questions.
- The official projection is above the historical trend but within its interval. Do not call it implausible.
- Note that demand growth is what turns the near-misses into clear failures [DSC].

**Deliverability.**
- The central argument. The binding constraints are annual installation rates and pipeline maturity, not resource
  potential.
- Present the 179.5 vs 198.8 TWh contrast as the effect of a realistic offshore construction limit on the same
  project list. Never present 198.8 TWh as a central estimate.
- Present the weak-evidence share with its denominator.
- Acknowledge that weakly evidenced projects *can* proceed. The claim is about evidence, not about probability.

**Thresholds.**
- Do not write "1.3× is required". Write "between roughly a quarter and a half above planned net additions,
  depending on how much weakly evidenced or unidentified offshore capacity is admitted" [THR].
- Note that plan rates are *net*, so gross installation would be higher still.

**Economics.**
- Use the CAPEX figures as orders of magnitude.
- Explain the two classes: the unconstrained lower bound, and the capital of the constrained schedules.
- The 19.5 bn difference is the capital associated with covering the worst tested condition. Do not call it a
  robustness premium.
- Name the gaps: FID evidence (only one project), revenue certainty (REC/auction failures), grid connection
  (regional constraints), Korean WACC and Korea-specific costs.
- Conclude that economic feasibility is unresolved, not that it fails.

**Uncertainty and limitations (essential for academic credibility).**
- Wind calibration (+19.8% in 2025) makes the negative findings conservative. It also undermines the only
  plan-rate success at constant demand: margin 1.47 TWh vs an indicative bias of about 2 TWh.
- The delay experiment was uninformative.
- The coverage sensitivity mixes accounting bases.
- Annual energy accounting is not system adequacy.
- Potentials are secondary-reported.

## 5. Suggested essay structure (about 2,000 words)

| Section | Words | Content | Figures / tables |
|---|---|---|---|
| 1. Introduction and question | 200 | 30% target; official accounting (KPX strict renewables); the four-part assessment | — |
| 2. Historical performance vs requirement (H1) | 300 | C1–C3; statistical vs target distinction | Figure 1 |
| 3. Demand and the moving target (H2) | 250 | C4; demand cases; threshold shift | Table (demand cases) or Figure 4 |
| 4. Deployment and project-delivery constraints (H3) | 450 | C5–C9; the 179.5 vs 198.8 contrast; evidence classes | Figure 2; definitive table (condensed) |
| 5. Thresholds and uncertainty (H4) | 300 | C10, C13; decisive constraint by scenario; calibration | Figure 3 |
| 6. Economic assessment | 250 | C11–C12; CAPEX classes; evidence gaps | — |
| 7. Conclusion | 250 | Answer using the five distinctions; implications; further research | — |

**A condensed essay table** built from [DSC] needs:
- columns: pathway, offshore limit, maximum 2035 renewable output, margin under official demand, weak-evidence
  share, decisive constraint;
- rows: B-e1, B-e4, C3 plan, C4 plan, C4 peak (labelled upper bound), and C3 × 1.42 / × 1.77.

## 6. Figure explanations

The figures are in `results/phase3_integrated_assessment/figures/`. Corrected captions are in
`final_figure_selection.md`.

- **Figure 1** (historical vs required growth). The visual gap between the dashed trend and the required lines is the
  acceleration gap. Panel (a) is the official basis; panel (b) is Ember and must not be read on the same scale.
- **Figure 2** (required vs deliverable). The bars decompose 2035 output into the existing fleet, evidence-supported
  named projects, weakly evidenced named projects and unnamed additions. The orange (weak) segment *is* the delivery
  risk. The C4 hist bar has no annual offshore limit.
- **Figure 3** (frontier). The black line shows the multiplier needed at each demand level. At official demand,
  historical-rate pathways need more than 3×, while C3 at plan rates needs about 1.4×.

## 7. Claims to avoid and preferred phrasing

| Avoid | Prefer |
|---|---|
| "Korea cannot reach 30%" | "The available evidence does not support reaching 30% at historical or planned installation rates" |
| "1.30× the plan rate is required" | "Roughly 1.2–1.5× the plan's net additions, depending on how much weakly evidenced capacity is admitted" |
| "The best pathway reaches 198.8 TWh" | "An optimistic upper bound with no offshore construction limit reaches 198.8 TWh; with planned wind rates, 179.5 TWh" |
| "The target costs USD 62–77 bn" | "At global costs, capital of at least USD 62–77 bn (unconstrained bound), and about USD 90–110 bn for rate-constrained target-meeting schedules, excluding grid and system costs" |
| "A robustness premium of USD 19.5 bn" | "Covering high demand with poor performance adds about 23 GW and USD 19.5 bn relative to the central-case schedule" |
| "Delays do not matter" | "The effect of delays could not be identified in this model" |
| "The growth acceleration is significant, so the target is achievable" | "Growth accelerated significantly, but remains well below the required rate" |
| "44% of projects are weak" | "About 44% of 2035 renewable output in the most optimistic evidence pathway comes from projects without construction or financing evidence" |
| "The probability of reaching 30% is …" | No probabilities: the analysis is scenario-based |

## 8. Suggested further research (for the conclusion)

1. A delay formulation that shifts eligibility windows.
2. Explicit offshore construction limits in all evidence pathways.
3. Calibration with recent wind performance.
4. Korea-specific CAPEX and WACC.
5. Grid connection capacity and hourly system adequacy.
