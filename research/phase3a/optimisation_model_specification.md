# Optimisation model specification (Phase 3A)

_Specification only. No optimisation has been run. The figures are inputs that already exist in the
repository, or arithmetic illustrations of scale, labelled as such._

## 1. Common core (shared by Models A–D, so that comparisons are valid)

### 1.1 Indices and capacity layers

**Indices:**
- technologies *t* ∈ {solar, onshore wind, offshore wind, hydro, bioenergy, other renewables};
- years *y* = 2026…2035.

**Capacity layers.** They are never merged, and each is tagged with its input type.

| Symbol | Layer | Source | Input type |
|---|---|---|---|
| `K0_t` | Verified operational capacity at end-2025 | IRENA 2025 (control total); named-project layer as a sensitivity (offshore 291.8 vs 246 MW) | observed |
| `R_t,y` | Retirements (default 0; repowering cases flagged) | Phase 2B | observed / researcher_scenario |
| `P_t,y^b` | Conditional commissioned capacity from the project pipeline, by evidence basis *b* | Phase 2B `annual_additions_2026_2035.csv` | researcher_scenario (conditional) |
| `x_t,y` | **Decision variable**: new additions beyond the named pipeline, GW | — | — |

**Installed capacity, end of year:**

`K_t,y = K0_t + Σ_{τ≤y} (P_t,τ^b + x_t,τ − R_t,τ)`

The definitions below are kept separate:
- **total installed capacity:** `K_t,2035`, end of year;
- **verified operational capacity:** `K0_t`;
- **conditional commissioned capacity:** `ΣP`;
- **new additions:** `Σx`.

Early-stage permits, tracker statuses and auction awards are **never** treated as guaranteed:
- they appear only in `P^b` under the bases that admit them;
- the primary results use `b = primary_verified`;
- `incl_secondary_press` and `incl_tracker` are labelled sensitivity bounds.

### 1.2 Generation accounting (TWh)

`G_t,2035 = 8.76 × CF_t × K̄_t,2035`, where 8.76 = 8,760 h ÷ 1,000 converts GW-years into TWh.

`K̄_t,2035 = K_t,2034 + a_t × (P_t,2035 + x_t,2035 − R_t,2035)` is the **average** capacity available during 2035.
- The availability factor `a_t` for capacity commissioned during 2035 is 0.5 (mid-year), with a 0–1 sensitivity.
- End-of-year `K_t,2035` is reported separately.

The CF definition is consistent with this: Phase 1 CFs are Ember generation ÷ (8.76 × average IRENA capacity).

**Curtailment.** The empirical CFs are **already net of the 2018–2025 curtailment**. Curtailment therefore enters
only as **incremental** curtailment above that level:

`CF_t^eff = CF_t × (1 − Δc_t)`, with `Δc_t ≥ 0`.

It is never applied twice. `Δc = 0` is the default; positive values are a researcher scenario. National
curtailment in 2025 was only 0.18% for solar and 0.3% for wind.

**Generation inputs by technology:**

| Technology | CF source | Input type |
|---|---|---|
| Solar | 2018–2025 min/median/max: 0.152 / 0.173 / 0.183 | empirically_estimated |
| Onshore wind | Wind 2018–2025: 0.178 / 0.213 / 0.230 (includes some offshore) | empirically_estimated |
| Offshore wind | External assumption (no Korean offshore generation series) | external_assumption |
| Hydro, bioenergy | Generation **levels**: observed 2018–2025 range, not CF × capacity | observed |

### 1.3 Target, shortfall and feasibility

**Target constraint:** `Σ_t G_t,2035 + s ≥ θ × D_2035`, where θ = 0.30 and the shortfall `s ≥ 0` is in TWh.

**Reporting.** These are kept separate:

| Output | Meaning |
|---|---|
| `solver_status` | Computational solvability |
| `target_achieved = (s* ≤ ε)` | Whether the 30% target is met. A positive `s*` means the target is **not achieved** under that model's assumptions, even if the solver reports "optimal" |
| `shortfall_twh = s*` | — |
| `shortfall_pp = 100 × s* / D_2035` | — |

**Denominator `D_2035`.** This is the same path in all four models within a comparison:
- **government projection:** 11th Basic Plan total generation, 642.6 TWh in 2030 and 704.5 TWh in 2038.
  A 2035 value of about 681 TWh is a linear **interpolation**, labelled an assumption;
- **historical-continuation sensitivities** from TS-3 and TS-4.

**Consistent basis.** The plan figures are on a different statistical basis from Ember: 2023 plan 588 TWh
against Ember 621 TWh. The numerator and denominator must therefore be on one basis. Either:
- apply plan growth rates to the Ember 2025 level; or
- use KPX/plan definitions for both.

This choice is part of the definitional sensitivity (UN-5).

**Illustration of scale (not a model result).** 30% of about 681 TWh is about 204 TWh of renewable generation,
against 65.6 TWh (Ember basis) in 2025.

### 1.4 Objective (lexicographic)

1. **Stage 1:** minimise `s`. This gives `s*_1`.
2. **Stage 2:** only where cost data suffice (Model D), minimise cost subject to `s ≤ s*_1 + ε`. The minimum
   achievable shortfall is never worsened.
3. **Tie-breaking.** Where stage 2 is not available (Models A–C), minimise total new additions `Σ x` (GW),
   giving a minimal-capacity solution. The tie-break is reported and does not change `s*_1`.

**Solver.** The problem is a small annual linear programme (about 60 variables). Use `scipy.optimize.linprog`
with HiGHS (installed), cross-checked by a second solver run or a closed-form check.

## 2. The four models

The models differ **only** in the constraints added. Accounting, target and `D_2035` are identical.

### Model A — technical feasibility benchmark

- **Constraints:** `K_t,2035 ≤ U_t^phys`, a documented **physical or resource bound** per technology.
  - Hydro: near saturation. The bound is the current level plus small identified additions (observed + external).
  - Bioenergy: a feedstock-limited generation level (external_assumption).
  - Solar, onshore and offshore wind: **technical potential from published Korean studies** (KIER renewable
    potential atlas or equivalent, plus the PyPSA-KR land/EEZ availability as a cross-check). **Not yet in the
    repository.**
  - Any bound without a documented source is tagged `assumption_scenario`, **not** physical, and reported
    separately.
- **Infinite capacity is not allowed.** Without documented bounds, Model A is reported as "unbounded by
  evidence" and is not used for conclusions.
- **Output:** whether 30% is technically attainable at all; the minimum capacity mix; the binding resource bounds.
- **Missing:** technical potential for solar, onshore and offshore (minimum additional data).

### Model B — historically constrained deployment (scenario envelopes, not limits)

- **Constraints:** `x_t,y + P_t,y ≤ E_t^e` for each envelope *e*. All envelopes are researcher scenarios
  derived from observed data (`deployment_rate_descriptives.csv`).

| Envelope | Solar | Onshore wind | Offshore |
|---|---|---|---|
| e1: sustained (median 2018–2025) | 3.15 GW/yr | 0.13 GW/yr (2013–2025) | — |
| e2: historical maximum | 3.91 GW/yr (2020) | 0.23 GW/yr | 0.10 GW/yr (2024) |
| e3: justified accelerated | Researcher scenario, e.g. rates implied by the Basic Plan targets; each justification documented | Same | Pipeline-based |

  Offshore historical additions are not meaningful, so offshore uses the pipeline layer (Model C) or e3.
- **Required acceleration.** Solve for the smallest uniform multiplier `m` with `x_t,y ≤ m × E_t^e1` such
  that `s* = 0`. Report `m` relative to e1 and to e2, the deployment acceleration needed for 30%.
- These envelopes are **not** physical or technological limits.

### Model C — project-pipeline constrained deployment

- **Constraints:**
  - offshore and named-project capacity by 2035 ≤ `ΣP^b` for the chosen evidence basis (named pipeline);
  - unnamed solar additions ≤ a small-scale rate scenario (Phase 2B rates; researcher_scenario);
  - offshore lead times enter through the pipeline commissioning years.
- **Evidence bases:**
  - primary result: `b = primary_verified`;
  - labelled sensitivity bounds: `incl_secondary_press` and `incl_tracker`.

  Tracker-only, early-stage, press-only and auction-only MW are never treated as certain.
- **Excluded:** unresolved identity MW and unallocated umbrella MW (Phase 2B). Discontinued projects (Firefly,
  Gray Whale) enter only in the sensitivity table.
- **Output:** the shortfall under documented evidence; which evidence tier would be needed to close it.

### Model D — economic and grid-constrained (deferred)

- **Objective (stage 2):** `min Σ (annualised capex + fixed O&M) × capacity + variable cost × generation`,
  subject to `s ≤ s*_1 + ε`.
- **Constraints:** regional grid or hosting limits; curtailment as a function of regional penetration; optional
  storage. An hourly representation is needed for curtailment and grid realism (PyPSA-KR).
- **Missing:**
  - Korean cost data (capex and O&M time series; auction prices are not published);
  - WACC;
  - validated transmission capacities;
  - hourly load and renewable profiles. PyPSA-KR has only a CSP profile; solar and wind profiles need the ERA5
    workflow.
- **Status:** deferred. Until then, grid risk enters Models A–C through the incremental-curtailment sensitivity.

## 3. Nesting and comparability

Monotonicity checks are applied **only where the feasible sets are genuinely nested**. Each check is stated and
verified per comparison, not assumed:

| Pair | Nested? | Check |
|---|---|---|
| B(e1) ⊆ B(e2) | Yes, if E^e1 ≤ E^e2 elementwise | s*(e1) ≥ s*(e2) |
| A ⊇ B | Only if B's envelopes also respect A's physical bounds (the bounds are carried into B) | s*(A) ≤ s*(B) |
| B ⊇ C | **Not generally**: the pipeline can exceed the historical envelope for offshore and fall short for solar. Compared only descriptively | — |
| C(primary) ⊆ C(press) ⊆ C(tracker) | Yes, by construction of the evidence bases (subset of admitted MW) | s* decreasing |
| D vs C | D adds constraints to C's feasible set, so s*_1(D) ≥ s*_1(C) | — |

## 4. Parameters and data status

| Parameter | Models | Source | Input type | Status |
|---|---|---|---|---|
| `K0_t` | All | IRENA 2025; Phase 2B layers | observed | Available (offshore and solar definition gaps open) |
| `CF_t` solar, wind | All | Phase 1 (2018–2025) | empirically_estimated | Available |
| `CF` offshore | All | Literature or PyPSA-KR | external_assumption | **Missing** |
| `a_t` | All | Documented convention | researcher_scenario | Define |
| `Δc_t` | All | 2025 MCEE plus scenarios | observed / researcher_scenario | Partial |
| `D_2035` | All | 11th Basic Plan (interpolated); TS paths | government_projection / empirically_estimated | Available (basis harmonisation needed) |
| θ = 0.30 | All | Research question | researcher_scenario (target) | — |
| `U_t^phys` | A (and B, C) | Technical potential studies | external_assumption | **Missing** for solar and wind |
| `E_t^e` | B | Phase 1 additions | observed / researcher_scenario | Available |
| `P^b` | C | Phase 2B | researcher_scenario | Available |
| Costs, WACC, grid, hourly | D | — | external_assumption | **Missing** |

## 5. Expected outputs and validation

**Outputs per model and scenario:**
- `target_achieved`;
- `s*` in TWh and pp;
- the capacity mix, end of year and average;
- the split between verified, conditional and new capacity;
- binding constraints;
- the dual value of the target constraint, i.e. the marginal shortfall reduction per GW relaxation;
- the required acceleration `m` (Model B).

**Validation:**
1. **Reproduce 2025.** With 2025 inputs, the accounting must return Ember 2025 renewable generation within the
   documented definitional gap.
2. **Identity check.** The TWh balance and the layer decomposition must add up.
3. **Nesting checks**, applied only where they hold (section 3).
4. **Sensitivity** to `D_2035`, `a_t`, CF range and `Δc`.
5. **Solver cross-check** and an infeasibility audit (the shortfall variable guarantees solvability, so
   "optimal" must never be read as "target met").
