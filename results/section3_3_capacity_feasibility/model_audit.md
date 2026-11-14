# Model audit: annual renewable capacity-expansion LP (Section 3.3)

_The existing model is inspected, reproduced and validated here. No new model was built, and no code, data or
validated output was changed. Every number comes from `scripts/audit_section3_3.py`._

## 1. Implementation

| Component | Location | Role |
|---|---|---|
| LP formulation and solver | `src/korea2035/integrated/optimise.py` (`Config`, `LP`, `run`, `max_generation`, `required_multiplier`, `robust`) | builds A·x ≤ b and solves it with scipy `linprog(method="highs")` |
| Input assembly | `src/korea2035/integrated/data.py` (`load`, `eligible_projects`) | capacity, CFs, envelopes, projects, potentials, CAPEX, demand; writes the parameter register |
| Scenario factory and experiments | `src/korea2035/integrated/analysis.py` (`make`, `DEPLOY`, `h3_runs`, `acceleration`, `sensitivity`, `robust_analysis`, `frontier`, `investment`) | maps a scenario label to a `Config`; runs the experiment grids |
| Runner | `scripts/run_integrated_assessment.py` | writes `results/phase3_integrated_assessment/` and `research/phase3_integrated_assessment/` |
| Tests | `tests/test_integrated.py` (24), `tests/test_final_validation.py` (11), `tests/test_section3_3.py` (new) | formulation, ledger, envelopes, reproducibility |

**Data flow.**
- **IRENA capacity, Ember and KPX generation** → `data/processed/korea_historical_baseline_2000_2025.csv` and
  `data/raw/kpx/*` → `data.load()`. This gives:
  - K0 (end-2025 GW);
  - CFs (KPX generation / IRENA average capacity, 2018–25);
  - non-VRE renewables H (KPX 2025);
  - historical envelopes (IRENA net additions 2018–25).
- **11th Basic Plan capacity points** (`data/phase2/evidence/manual_evidence.csv`, M-BP-*) → plan envelope e4.
- **Phase 2B project register:**
  - `data/processed/phase2/2026-11-2b/scenario_project_assignments.csv` and
    `results/phase2/2026-11-2b/phase2b/project_classification.csv` → `eligible_projects()` → tiers C1–C4, with MW,
    commissioning window and delivery-evidence class;
  - `project_costs.csv` → Korean offshore budgets (sensitivity only).
- **Demand:** KPX 2025 total; 11th Basic Plan 691.5 TWh (KEEI compilation); 10th Plan interpolation; stress case.
- **Scenario assembly:** `analysis.make()` builds the `Config`. `optimise.run()` returns one summary per objective,
  plus `ledger()` (annual stock–flow) and `project_use()` (project commissioning).
- **CSVs** in `results/phase3_integrated_assessment/`: `optimisation_scenario_results.csv`, `capacity_ledger.csv`,
  `technology_capacity_pathways.csv`, `project_delivery_constraints.csv`, `required_acceleration.csv`,
  `sensitivity_results.csv`, `robust_results.csv`, `model_parameter_register.csv`, …

## 2. Formulation (as implemented)

**Decision variables (GW).**
- x[t,y]: unnamed additions of technology t ∈ {solar, onshore, offshore} in year y = 2026…2035.
- z[p,y]: optional commissioning of eligible named project p.
- s ≥ 0: the 2035 shortfall (TWh).

**2035 generation.** G = H + Σ_t 8.76·CF_t·(K0_t − Ret_t + Σ_y w_y·(x[t,y] + Σ_{p∈t} z[p,y])), where w_y = 1 for
y ≤ 2034 and 0.5 for 2035.

**Constraints.**
1. Target: G + s ≥ 0.30·E₂₀₃₅.
2. Annual envelope, per group and year: Σ_{t∈group} (x[t,y] + Σ_p z[p,y]) ≤ m·cap[group,y]. Named and unnamed
   additions share the cap. The groups are:
   - historical envelopes: solar / onshore / offshore separately;
   - plan envelope: solar, plus a combined wind cap (onshore + offshore).
3. Project size: Σ_y z[p,y] ≤ MW_p / 1000.
4. Commissioning window: z[p,y] = 0 outside [COD year, 2035].
5. Unnamed eligibility:
   - unnamed offshore from 2030 in Model B;
   - none in Model C (unless "+ unidentified offshore");
   - solar and onshore from 2026.
6. Model A only: a resource-potential cap on 2035 generation by technology (no annual limits).

**Objective (lexicographic).**
1. Stage 1: minimise s.
2. Stage 2: with s ≤ s* + 10⁻⁶, two independent solves:
   - (a) **min total GW** (the reported headline objective);
   - (b) **min indicative CAPEX** at IRENA global USD/kW.

**What the model is.** The model minimises **renewable generation shortfall first**, then capacity (or, separately,
indicative capital cost). **It is not a least-cost electricity-system model:**
- no dispatch;
- no conventional fleet;
- no O&M, fuel, financing, storage, grid or system costs.

When the target cannot be met (s* > 0), stage 2 returns a maximum-generation build at the caps. The tie-break
between technologies is the lowest GW, which favours the highest CF.

**Chosen vs fixed.**
- The LP chooses unnamed additions by technology and year, and which eligible projects to commission in which
  year.
- It holds fixed:
  - K0, CFs, H and E₂₀₃₅;
  - envelope caps and the multiplier m;
  - project MW and windows;
  - unnamed-offshore eligibility;
  - the 0.5 availability convention;
  - CAPEX.

**Acceleration.** `required_multiplier()` bisects m (tolerance 0.005) to find the smallest uniform scaling of the
envelope with s* = 0.

## 3. Reproduction

- **Full reproduction.** The unmodified runner was executed in a sandbox root whose inputs are read-only symlinks to
  this repository: **42/42 committed files reproduced** (`reproduction_check.csv`).
  - All 27 result CSVs and 6 figure PDFs are byte-identical.
  - The 7 generated documents are identical except their "code base revision" header, because the sandbox is not a
    git checkout.
- **Headline re-solve.** The headline configurations were also re-solved in memory and matched to the committed CSVs:
  165/165 checks pass (`reproduction_check_headline.csv`).

## 4. Scenario identifiers

Official demand (691.5 TWh, requirement 207.45 TWh); min-GW solutions.

| Scenario (model id) | Offshore annual limit | Stock 2035 solar / onshore / offshore (GW) | Added 2026-35 (GW) | RE 2035 (TWh) | Shortfall (TWh) | Binding (min-GW) | Weak evidence | Required multiplier |
|---|---|---|---|---|---|---|---|---|
| Historical deployment (`B-e1 sustained`) | historical median 0.005 GW/yr (unnamed, from 2030) | 61.82 / 3.81 / 0.28 | 33.1 | 102.7 | 104.7 | envelope:offshore; envelope:onshore; envelope:solar | 0.0% | 3.48x historical median rates (e1) |
| Strict project-evidence case (`C-C1 hist rates`) | no annual cap; limited by project MW and windows (0.75 GW in total; max 0.39 GW in 2029 vs historical peak 0.10 GW/yr) | 61.82 / 3.81 / 1.00 | 33.8 | 104.6 | 102.8 | envelope:onshore; envelope:solar; project_mw | 0.0% | 3.44x historical median rates (e1) for solar/onshore |
| Government-plan deployment (`B-e4 plan-implied`) | within plan combined wind cap 3.06 / 2.87 GW/yr (shared with onshore) | 68.38 / 14.44 / 17.64 | 67.7 | 173.4 | 34.1 | envelope:solar; envelope:wind | 0.0% | 1.30x 11th Basic Plan net additions (e4) |
| Expanded pipeline, plan construction limits (`C-C4 plan rates`) | within plan combined wind cap 3.06 / 2.87 GW/yr (shared with onshore) | 68.38 / 6.35 / 25.73 | 67.7 | 179.5 | 27.9 | envelope:solar; envelope:wind; project_mw | 37.4% | 1.24x 11th Basic Plan net additions (e4) |

**Appendix cases (not in the main figure).**

| Scenario (model id) | Offshore annual limit | Stock 2035 solar / onshore / offshore (GW) | Added 2026-35 (GW) | RE 2035 (TWh) | Shortfall (TWh) | Binding (min-GW) | Weak evidence | Required multiplier |
|---|---|---|---|---|---|---|---|---|
| Less restrictive project case (C2) (`C-C2 hist rates`) | NO annual cap (project windows only): up to 1.60 GW/yr vs historical peak 0.10 GW/yr | 61.82 / 3.81 / 5.25 | 38.1 | 115.8 | 91.7 | envelope:onshore; envelope:solar; project_mw | 9.7% | 3.17x historical median rates (e1) for solar/onshore |
| Upper bound: expanded pipeline, uncapped offshore (`C-C4 peak rates`) | NO annual cap (project windows only): 14.3 GW in 2028 | 69.43 / 4.50 / 32.76 | 73.9 | 198.8 | 8.7 | envelope:onshore; envelope:solar; project_mw | 44.4% | 1.17x peak historical rates (e3) for solar/onshore |

**Labelling corrections.**
- The approximately 115.8 TWh "evidence-supported" result is `C-C2 hist rates`. It is **not** strictly evidence-supported:
  - it includes press-verified projects, with 4.25 GW of offshore carrying weak delivery evidence
    (9.7% of output);
  - its offshore is **not capped per year**.
- The strict case is `C-C1 hist rates` (104.6 TWh).
