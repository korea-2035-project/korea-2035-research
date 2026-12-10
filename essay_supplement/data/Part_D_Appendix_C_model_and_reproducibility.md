# PART D — Appendix C: Python Optimisation Model and Reproducibility

## C.1 What the model is (and is not)
- **What it is:** an **annual national energy-balance linear programme** for one target year (2035), with ten construction years (2026–2035). It is implemented in Python and solved with **HiGHS** through `scipy.optimize.linprog`.
- **What it leaves out:** dispatch, hourly balance, transmission, storage, curtailment variables, conventional plant, and costs in the objective.
- **What it can show:** whether enough renewable **energy (TWh/yr)** could be *built* under construction and eligibility limits.
- **What it cannot show:** hourly or network feasibility.
- **PyPSA-Korea is separate.** The adapted PyPSA-Korea baseline (Kwak et al., 2025) is a separate hourly network model. It **did not pass network validation**, so no result in the essay depends on it (`results/section3_5_pypsa_korea_integration/stage2_validation/`).

## C.2 Mathematical formulation

**Sets:**
- technologies i ∈ {solar, onshore, offshore};
- years t ∈ {2026,…,2035};
- named projects p ∈ P (tier-dependent; Appendix B).

**Decision variables:**

| Symbol | Meaning | Unit | Domain |
|---|---|---|---|
| x_i,t | unnamed capacity of technology i commissioned in year t | GW | ≥ 0; x_offshore,t = 0 for t < 2030 (Model B) and for all t (Model C) |
| z_p,t | capacity of named project p commissioned in year t | GW | 0 ≤ z_p,t ≤ P_p·a_p,t |
| s | renewable generation shortfall in 2035 | TWh | ≥ 0 |

**Objective (lexicographic):**
- Stage 1: min s.
- Stage 2: min Σ(x + z) subject to s ≤ s* + 10⁻⁶.
- Both stages use HiGHS; the reported capacities are from stage 2.

**Constraints:**
- **Target:** R2035 + s ≥ 0.30 × 691.5 = 207.45 TWh.
- **Construction:** Σ_(i∈g) (x_i,t + Σ_(p∈P_i) z_p,t) ≤ λ·B_g,t for each construction group g and year t.
  - Plan scenarios: g ∈ {solar}, {onshore, offshore}.
  - Historical scenario: g ∈ {solar}, {onshore}, {offshore}.
  - Strict-evidence scenario: solar and onshore only (offshore bounded only by projects).
- **Project capacity:** Σ_t z_p,t ≤ P_p.
- **Commissioning window:** a_p,t = 1 if COD_p ≤ t ≤ 2035, else 0.

**Generation:**

  R2035 = h + Σ_i 8.76·CF_i·[ K0_i + Σ_t w_t ( x_i,t + Σ_(p∈P_i) z_p,t ) ],   with w_t = 1 (t ≤ 2034) and 0.5 (t = 2035)

**Parameters (central):**

| Parameter | Value | Unit | Source |
|---|---|---|---|
| h (hydro + bioenergy + marine, held at 2025) | 15.7549 | TWh/yr | KPX EPSIS 2025 |
| K0 solar / onshore / offshore (end-2025) | 30.3464 / 2.2046 / 0.246 | GW | IRENA (2026) capacity statistics |
| CF solar / onshore / offshore | 0.150208 / 0.212784 / 0.30 | fraction | KPX 2018–25 median effective CF (solar, wind); offshore 0.30 researcher midpoint between KWEA 2024 (0.233) and IRENA 2024 global (0.42) |
| Fixed generation h + Σ 8.76 CF K0 | 60.4413 | TWh | derived |
| Total generation 2035, E | 691.5 | TWh | MOTIE (2025) 11th Basic Plan, as compiled by KEEI (2026) WEMI 26-9 p.8 |
| Construction limits B | Appendix A | GW/yr | MOTIE (2025); IRENA (2026) |
| λ (accelerated) | 1.3019144 | – | bisection; closed form in Appendix A.6 |

**Essay formulation vs code (checked line by line):**

| Essay equation | Code | Check | Suggested wording change |
|---|---|---|---|
| (14) min s | Stage 1: linprog minimises s (optimise.py LP.solve) | Matches. NOT stated in the essay: stage 2 minimises total GW subject to s ≤ s* + 10⁻⁶ (lexicographic). Stage 2 picks the cheapest-in-GW build among equal-shortfall solutions; reported capacities come from stage 2. | Add one sentence on the lexicographic second stage. |
| (15) R2035 + s ≥ 207.45, s ≥ 0 | Row 'target_30pct': −g·x − s ≤ −(θE − const) | Matches (θ = 0.30, E = 691.5). | None. |
| (16) solar limit | envelope rows per group and year, with named + unnamed together | Matches. The limit B is scenario-specific: historical median (B-e1), plan (B-e4), or plan × λ. | State that B depends on the scenario. |
| (17) combined wind limit | group 'wind' = {onshore, offshore} in e4_plan_implied | Matches for plan scenarios (3, 4, accelerated). In scenario 1 offshore has its own limit of 0.005 GW/yr. In scenario 2 there is NO annual offshore limit: offshore is bounded only by project MW and windows. | Add a note that (17) applies to plan-rate scenarios only. |
| (18) Σ_t z_p,t ≤ P_p | row 'project_mw:<key>' | Matches. | None. |
| (19) 0 ≤ z_p,t ≤ P_p a_p,t | variable bounds fixed to 0 outside [COD year, 2035] | Matches (a_p,t = 1 for t ≥ evidenced or assumed COD year). | None. |
| x_i,t ≥ 0 | bounds | Matches. NOT stated: unnamed offshore x_offshore,t = 0 for t < 2030 (Model B), and for all t in Model C (offshore only from named projects). | Add the timing restriction; it drives the onshore/offshore split (Appendix A.4). |
| (20) generation | LP.gen_coeffs: h + Σ 8.76 CF_t (K0_t − Ret + Σ w_y add) | Matches. R_base = 60.4413 TWh = 15.7549 (hydro + bio + marine, KPX 2025) + existing fleet. Retirements are zero in all reported scenarios. | Optionally give R_base = 60.44 TWh. |
| (21) w = 1 (t<2035), 0.5 (t=2035) | LP.w; Config.a = 0.5 | Matches. | None. |
| (22) B_acc = λ B_plan | Config.m multiplies every envelope row | Matches. | None. |
| (23) λ* ≈ 1.3019 | phase1_investment.refine_m (bisection, tol 1e-7) | Matches: 1.3019144. Confirmed by closed form (Appendix A.6). | None. |

## C.3 Implementation (verified source code)
- The reported results were produced by `src/korea2035/integrated/` (code revision **`94bffbe`**, unchanged since).
- λ* was refined by `scripts/economics/phase1_investment.py`.
- **Full source code** is preserved verbatim in `code/`, with SHA-256 hashes in `data/C3_code_manifest.csv`. **No code was reconstructed or edited for this package.**
- **Key functions:**
  - `optimise.py: LP.build()`: constraint matrix. Target row, construction rows by group and year, project-capacity rows, variable bounds for windows and the offshore timing rule.
  - `LP.solve()`: two-stage lexicographic HiGHS solve.
  - `LP.gen_coeffs()`: Equation (20).
  - `data.py: load()`: all inputs (K0, CF, h, limits, eligible projects).
  - `analysis.py: make()` and `DEPLOY`: scenario definitions.

| role | path | last_commit | lines | sha256 |
|---|---|---|---|---|
| LP model | src/korea2035/integrated/optimise.py | 94bffbe | 312 | adaf890c50fb8b48… |
| LP inputs | src/korea2035/integrated/data.py | 94bffbe | 205 | 3fd3084eee5eb570… |
| LP scenarios | src/korea2035/integrated/analysis.py | 94bffbe | 347 | de3010770d59f622… |
| LP inputs (baseline helpers) | src/korea2035/phase3b/data.py | b2bbfb6 | 59 | faea1e2250c28cda… |
| LP runner | scripts/run_integrated_assessment.py | 94bffbe | 110 | 7d025203470d566b… |
| lambda* refinement + investment | scripts/economics/phase1_investment.py | c28ddf2 | 255 | 029bbf4bf022af57… |
| LCOE (corrected) | scripts/economics/phase3_lcoe.py | c9f04a9 | 245 | c09b655cacf681fb… |
| Revenue, coverage, IRR (corrected) | scripts/economics/phase3_revenue_benchmarks.py | c9f04a9 | 226 | c90cda468e20ad31… |
| Offshore delivery register | scripts/economics/phase3_offshore_delivery.py | c9f04a9 | 301 | 77621124bda7e840… |
| Phase Three runner | scripts/economics/phase3_run_all.py | 82a8d7a | 70 | 0e28046893fa5fbf… |
| Correction reconciliation | scripts/economics/phase3_correction_reconcile.py | c9f04a9 | 240 | fdd0d8129038bd72… |
| Uncertainty analysis (Section 3.6) | scripts/phase5_uncertainty.py | 2f20766 | 450 | 48457a047b36a32a… |
| Independent audit helpers | audit/economic_feasibility_2026-11/scripts/common.py | d8b816b | 101 | 27b8054224fce9f7… |
| Independent audit LCOE/LREV | audit/economic_feasibility_2026-11/scripts/a1_lcoe_revenue.py | d8b816b | 329 | 453f7c8697b2ed96… |
| Environment | pyproject.toml | b6b67f8 | 34 | dda6ff821002c75d… |
| Environment | environment.yml | b6b67f8 | 23 | a2a64570ba8fbee1… |
| this appendix package (verification only) | scripts/appendix_package/pkg_common.py | this commit | 99 | aad4eca0512e0492… |
| this appendix package (verification only) | scripts/appendix_package/app_a.py | this commit | 252 | 50621665dd46d8d8… |
| this appendix package (verification only) | scripts/appendix_package/app_b.py | this commit | 339 | 340daa172adaab79… |
| this appendix package (verification only) | scripts/appendix_package/app_c.py | this commit | 318 | 70dc508003e877b0… |
| this appendix package (verification only) | scripts/appendix_package/app_d.py | this commit | 394 | 6c8b147b29b2ebb1… |
| this appendix package (verification only) | scripts/appendix_package/audit_f.py | this commit | 254 | 34b6fc47b970f3da… |
| this appendix package (verification only) | scripts/appendix_package/parts_aeg.py | this commit | 324 | a1dd839014756818… |
| this appendix package (verification only) | scripts/appendix_package/build_appendix_package.py | this commit | 91 | 8892c10b1c137aea… |

## C.4 Input data

| input | path | status | sha256 |
|---|---|---|---|
| KPX generation by source 2000-2025 (total generation) | data/raw/kpx/kpx_generation_by_source_2000_2025.csv | git-ignored; recreate with `python -m korea2035.cli download --source kpx` | 18bf439823a49d05… |
| KPX generation by energy 2000-2025 (renewable components) | data/raw/kpx/kpx_generation_by_energy_2000_2025.csv | git-ignored; as above | 80cd989c6d6c828c… |
| Historical baseline (Ember generation + IRENA capacity) | data/processed/korea_historical_baseline_2000_2025.csv | tracked | 6011cd0c0b222e07… |
| IRENA installed capacity by technology | data/processed/korea_capacity_2000_2025.csv | tracked | 6deb6424353ac897… |
| Cross-source discrepancies (KPX series for CFs) | data/processed/cross_source_discrepancies.csv | tracked | 980ef3c600b974d1… |
| Government plan points (11th Basic Plan capacity outlook) | data/phase2/evidence/manual_evidence.csv | tracked | b6dd2a4818b7c5b1… |
| Demand / total-generation cases | data/phase3b/evidence/evidence_phase3b.csv | tracked | 84c9a6e28aafea7d… |
| Integrated evidence (CF offshore, costs, potentials) | data/phase3_integrated/evidence/evidence_integrated.csv | tracked | d91753d79e4f84ad… |
| Project eligibility and commissioning years | data/processed/phase2/2026-11-2b/scenario_project_assignments.csv | tracked | ad68197f36120ba2… |
| Project register | data/processed/phase2/2026-11-2b/projects.csv | tracked | dd4902bc281b687c… |
| Project delivery classification | results/phase2/2026-11-2b/phase2b/project_classification.csv | tracked | 71beec58a1bd665e… |
| Project costs (Korean offshore) | data/processed/phase2/2026-11-2b/project_costs.csv | tracked | a242c3429416e05c… |

**Eligible named projects by evidence tier** (C1 strict … C4 expanded; Appendix B gives the project list). The essay uses C1 (scenario 2) and C4 (scenario 4):

| Tier | Technology | Projects | MW |
|---|---|---|---|
| C1 | offshore | 2 | 749.1 |
| C2 | offshore | 18 | 5,001.1 |
| C3 | offshore | 19 | 5,361.1 |
| C3 | onshore | 9 | 391.5 |
| C3 | solar | 6 | 449.0 |
| C4 | offshore | 80 | 32,509.2 |
| C4 | onshore | 73 | 4,072.4 |
| C4 | solar | 16 | 1,303.0 |

## C.5 Results (re-solved in this package, read-only)

| Scenario | Model ID | RE generation 2035 (TWh) | RE share (%) | New solar (GW) | New onshore (GW) | New offshore (GW) | of which named offshore projects (GW) | Shortfall vs 207.45 (TWh) |
|---|---|---|---|---|---|---|---|---|
| 1 Historical construction rates | B-e1 sustained | 102.71 | 14.85 | 31.48 | 1.61 | 0.03 | 0.00 | 104.74 |
| 2 Strict project-evidence eligibility (historical rates) | C-C1 hist rates | 104.60 | 15.13 | 31.48 | 1.61 | 0.75 | 0.75 | 102.85 |
| 3 Government-plan construction rates | B-e4 plan-implied | 173.36 | 25.07 | 38.03 | 12.24 | 17.39 | 0.00 | 34.09 |
| 4 Expanded pipeline, plan construction limits | C-C4 plan rates | 179.54 | 25.96 | 38.03 | 4.15 | 25.49 | 25.49 | 27.91 |
| 5 Accelerated pathway (plan rates x lambda*) | B-e4 plan-implied | 207.45 | 30.00 | 49.52 | 15.94 | 22.64 | 0.00 | 0.00 |

- **Shares** use total generation of 691.5 TWh.
- **Accelerated pathway:** it reaches 207.45 TWh (shortfall 0 within 10⁻⁶ TWh). New capacity is solar 49.52, onshore 15.94 and offshore 22.64 GW.
- **Government plan:** 173.36 TWh, a shortfall of 34.09 TWh.

**Numerical validation:**
- **Re-solve vs committed outputs.** Re-solved generation equals the committed outputs (`results/section3_3_capacity_feasibility/scenario_comparison.csv`) to within **4.0e-04 TWh**. That file stores six significant figures, so the difference is storage rounding only.
- **Full-precision check.** The full-precision Phase One record (`phase1_investment/model_runs_record.csv`: 173.35864116612223 TWh plan; m* = 1.301914401283264) is reproduced exactly.
- **Independent recompute.** Generation recomputed from the solved annual additions with the generation equation (code written for this package) agrees to **2.8e-14 TWh**.
- **λ* re-run.** λ* re-run by bisection: **1.3019144**. Recorded value: **1.3019144**. Closed form: **1.3019144**.
- **Investment table.** The Phase One investment table uses exactly these capacities (Appendix D).

## C.6 Reproduction

**Software:**

| component | version |
|---|---|
| Python | 3.11.13 |
| Platform | macOS-10.16-x86_64-i386-64bit |
| numpy | 2.4.6 |
| pandas | 2.3.3 |
| scipy | 1.17.1 |
| statsmodels | 0.15.0 |
| matplotlib | 3.11.2 |
| openpyxl | 3.1.5 |
| pypdf | 7.0.0 |
| PyYAML | 6.0.3 |
| requests | 2.34.2 |
| pytest | 8.4.2 |
| Solver | HiGHS via scipy.optimize.linprog(method='highs') |

**Dependency gap.** SciPy is required (HiGHS) but is not declared in `pyproject.toml` or `environment.yml`. It is installed only as a dependency of statsmodels. Add `scipy>=1.11` before publication.

```bash
conda env create -f environment.yml && conda activate korea2035 && pip install -e ".[dev]"
python -m korea2035.cli download --source kpx          # recreates the git-ignored KPX inputs from public EPSIS pages
python scripts/run_integrated_assessment.py            # LP scenarios -> results/phase3_integrated_assessment/
python scripts/economics/phase1_investment.py          # lambda* refinement + investment (Appendix D.1)
python scripts/economics/phase3_run_all.py             # corrected LCOE / LREV / IRR / offshore register (Appendix D.2-D.6)
python scripts/phase5_uncertainty.py                   # Section 3.6 scenarios
python scripts/appendix_package/build_appendix_package.py   # this package (read-only verification)
pytest                                                 # 265 tests at the time of writing
```

**Earlier reproducibility evidence:**
- A fresh-clone run reproduced all 33 LP outputs byte-for-byte (`results/section3_4_model_documentation/fresh_clone_verification.csv`).
- KPX inputs reproduce by value but not by file hash, because the provenance columns change with each retrieval.
- **Limitation:** tested on one machine (Intel macOS 12.5, Python 3.11).
