# Validated hypothesis summary

_Based on the committed integrated outputs (`94bffbe`) and the reconciliation in `final_findings_validation.md`.
Evidence references are in `results/phase3_final_validation/` (**[REC id]**, **[DSC]**, **[THR]**, **[WEB]**) and
`results/phase3_integrated_assessment/`. Official/KPX accounting is used throughout. Ember is a separate statistical
basis._

Three distinctions run through every hypothesis:
- **Statistical significance vs target attainment.** A significant regime coefficient shows that growth changed. It
  does not show the target can be met.
- **Mathematical feasibility vs credible delivery.** A linear programme that meets 30% under resource bounds or
  uncapped offshore commissioning is not evidence of deliverability.
- **Indicative CAPEX vs economic feasibility.** A capital estimate is not an assessment of financing, system cost
  or commercial viability.

---

## H1: The historical renewable growth rate is insufficient for 30% by 2035, even at constant total generation

**What the evidence establishes (empirical).**
- Official strict-renewable generation rose from 20.48 TWh (2018) to 57.29 TWh (2025): 5.26 TWh/yr, or
  0.87 percentage points of share per year [REC 1a].
- On the Ember basis, growth accelerated significantly after 2012 [REC 1d]:
  - β_R = 4.08 TWh/yr, HAC p = 2.4 × 10⁻⁷;
  - post-2012 drift 4.42 TWh/yr (95% CI 2.98–5.86).
- Residual diagnostics are acceptable: DW 1.23; Ljung–Box p = 0.21.

**What is conditional.**
- The requirement is accounting (0.30 × E). With E held at 593.57 TWh it is 178.07 TWh, needing 12.08 TWh/yr:
  **2.30× the historical rate** [REC 1b].
- The trend counterfactual (≈ 110 TWh in 2035; unvalidated 95% range 89.5–130.2) assumes the 2018–25 mean
  continues.
- Ten-year intervals are beyond the 5-year backtest horizon.

**What is unresolved.**
- The official series (n = 7) is too short for a regime test on that basis.
- Future policy effects are excluded by construction. The counterfactual is not a forecast.

**Verdict: supported.**
- The upper end of every trend interval (≤ 130 TWh, official) lies below the requirement.
- The result is robust to the regime choice (2012 vs 2017) and to the Ember basis (2.78×).
- The significance of the acceleration is *not* evidence of sufficiency.

**Contribution to the research question.** Thirty per cent requires a break from, not a continuation of, the
historical growth path.

---

## H2: Plausible 2035 electricity demand materially changes the renewable requirement and the feasibility of constrained pathways

**What the evidence establishes.**
- Under the official projection of 691.5 TWh, the requirement is 207.45 TWh [REC 2a]:
  - **demand-growth burden: 29.38 TWh** [REC 2c];
  - plan gap: a separate **27.55 TWh** [REC 2b].
- KPX total-generation growth slowed after 2012 (β_E = −13.86 TWh/yr). The trend counterfactual (659.8 TWh) lies
  below the official projection but within its interval.

**What is conditional.**
- **Thresholds rise with demand.** The plan-rate thresholds increase by about a quarter from constant to official
  demand [THR]:
  - B-e4: 1.05× → 1.30× (stress: 1.38×);
  - C3: 1.13× → 1.42×.
- **Pathways that flip.** All three C4 pathways meet 30% at constant demand and fail at official demand [DSC].
- **The constant-demand successes are themselves fragile:**
  - C4 plan: margin 1.47 TWh, which is smaller than the indicative wind calibration bias;
  - C4 hist and C4 peak: rely on uncapped offshore.

**What is unresolved.**
- No probabilities can be attached to the demand cases. They are published projections, a regression
  counterfactual and a labelled stress case.
- Demand-side policy (efficiency, electrification pace) is not modelled.

**Verdict: supported.** Demand variation changes the requirement by about 10 TWh across the published vintages and
by 29 TWh relative to constant demand. It also changes whether constrained pathways succeed.

**Contribution to the research question.** Rising requirements move the target further from reach. Under official
demand no evidence-constrained pathway attains 30%, even the optimistic upper-bound one.

---

## H3: South Korea's historically grounded installation rates and evidence-supported pipeline cannot deliver 207.45 TWh by 2035

**What the evidence establishes.**
- **Historical installation rates** deliver 102.7 TWh (sustained) to 114.8 TWh (peak) [REC 3a; DSC].
- **The evidence-supported offshore pipeline is small:**
  - C1: 0.75 GW;
  - C2: 5.0 GW, including press-verified projects;
  - only 749 MW has construction evidence [WEB].
- **Under plan-implied rates the pipeline is fully used** (`project_mw` binding), and the pathways fall 42.2–45.7 TWh
  short (C1–C3).

**What is conditional (model assumptions).**
- **Central capacity factors.** Offshore 0.30 is external; wind is overstated against 2025.
- **The meaning of the envelopes:**
  - historical rates are medians or peaks of 2018–25;
  - plan rates are *net* additions from the 11th Basic Plan annex.
- **The windows** come from Phase 2B rules; 16.4 GW of the C4 commissioning years are lead-time assumptions.
- **Mathematical attainment is not credible delivery:**
  - Model A meets 30% only because it has no installation limits (all solar in a single year, or 45 GW of
    offshore);
  - C4 peak reaches 198.8 TWh only by commissioning 32.5 GW of offshore with no annual offshore limit [REC 3d, 4b];
  - with the plan's wind rate, the same pipeline gives 179.5 TWh [REC 3e].

**What is unresolved.**
- Whether weakly evidenced projects will reach FID.
- Grid-connection timing.
- Supply-chain and port capacity.
- The gross (rather than net) installation that the plan rates imply.

**Verdict: supported (official demand).**
- No configuration constrained by historical rates or the evidence-supported pipeline reaches 207.45 TWh.
- The only configurations that come close (C4) draw 37–46% of total renewable output from weakly evidenced projects.
  For C4 peak, that is 98% of named-project output.

**Contribution to the research question.** Deliverability, not resource, is the binding obstacle. The decisive
constraints are:
- annual installation rates (all historical and plan-rate pathways);
- the size and maturity of the project pipeline (all evidence-constrained pathways).

---

## H4: Target attainment is materially sensitive to demand, delivery and technology-performance uncertainty

**What the evidence establishes.** These are model results, not empirical facts.

- **Required multiplier.** Thirty per cent needs **1.24–1.46× the plan-implied installation rates** under official
  demand. The value depends on the evidence tier and whether unidentified offshore is admitted [THR].
- **What the lowest thresholds rely on:**
  - 1.24×: the weakly evidenced C4 pipeline;
  - 1.29–1.30×: unidentified offshore.
- **Robust schedule.** Meeting 30% in every tested condition needs 1.77× (C3).

**What is conditional.**
- **Sensitivity ranking.** Excluding the mixed-basis coverage case [REC V8-coverage], the largest swings in shortfall
  (C3 plan, official) are:

  | Uncertainty | Swing (TWh) |
  |---|---|
  | Demand | 17.6 |
  | Evidence tier | 14.6 |
  | Wind capacity factor | 12.0 |
  | Solar capacity factor | 11.3 |
  | Offshore capacity factor | 9.2 |

  None of these changes the target status of that pathway.
- **Robust result.** The robust result covers four effective conditions; the binding one is stress demand with low
  capacity factors.

**What is unresolved.**
- **Commissioning delay is inconclusive.** As implemented, the delay is absorbed by rescheduling within project
  windows, so its effect is not identified [REC V4-delay]. Delivery-timing risk is therefore not tested, not shown to
  be absent.
- **The Ember-coverage sensitivity mixes bases** and is not interpretable as performance uncertainty.
- **Structural uncertainties are not quantified:** grid, permitting, financing, supply chain.

**Verdict.**
- **Supported** for demand, performance (capacity factors) and evidence tier.
- **Inconclusive** for commissioning delay.
- No tested pathway constrained by evidence or by plan rates attains 30% robustly. The only constant-demand success at
  plan rates is within calibration error.

**Contribution to the research question.** The status of the target does not hinge on any single uncertain
parameter. It hinges on whether installation can run about 25–45% above the government's own planned rates for a
decade. Covering adverse demand and performance raises that to about 75%.

---

## Overall answer to the research question

| Dimension | Finding | Basis |
|---|---|---|
| Historical vs required growth | Required growth is 2.3× (constant) to 2.9× (official) historical growth | empirical + accounting |
| Resource potential vs construction feasibility | Resource potential is not limiting; annual installation is | conditional (model; secondary-reported potentials) |
| Announced capacity vs evidence-supported commissioning | Evidence-supported offshore is 0.75–5.0 GW; 32.5 GW is announced or tracked | empirical (Phase 2B evidence classes) |
| Mathematical attainment vs credible delivery | Attainment is possible only without installation limits, with uncapped offshore (constant demand), or at 1.24–1.46× plan rates | conditional |
| Indicative CAPEX vs economic feasibility | USD 62–77 bn unconstrained lower bound; USD 91–110 bn for constrained target-meeting schedules; financing, grid and system costs unresolved | conditional / unresolved |

**Answer.** Under the evidence available, South Korea's 30% target for 2035 is **technically possible but not
supported as a credible delivery outcome**:
- it requires sustained installation well above both historical performance and the government's planned rates;
- it relies on large volumes of offshore wind that lack delivery evidence;
- its economic feasibility cannot be established from current data.
