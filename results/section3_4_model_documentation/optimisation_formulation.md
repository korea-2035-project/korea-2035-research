# Mathematical formulation of the existing capacity-expansion LP

_Implementation: `src/korea2035/integrated/optimise.py` (class `LP`), with inputs from `data.py` and scenarios from
`analysis.py`. Code revision `94bffbe`, unchanged. This document describes the implemented model exactly. It adds
nothing._

**What the model is.** An annual national energy-balance LP for one target year, 2035, with ten construction years.
It is **not a least-cost electricity-system model**. It contains:
- no dispatch, hourly balance or reserve;
- no conventional generation;
- no transmission, storage or curtailment variables;
- no O&M, fuel, financing or discounting.

## 1. Sets and indices
| Symbol | Definition | Code |
|---|---|---|
| t ∈ T = {solar, onshore, offshore} | renewable technologies | `TECHS` |
| y ∈ Y = {2026, …, 2035} | construction / commissioning years | `YEARS` |
| p ∈ P | eligible named projects of the scenario's tier (Table A2); t(p) is the project's technology | `Config.projects` |
| g ∈ G | construction-limit groups; each g is a subset of T (e.g. {solar}, {onshore}, or {onshore, offshore} for the combined plan wind limit) | `Config.groups` |

## 2. Fixed parameters (inputs)
| Symbol | Definition | Value (principal scenarios) | Code |
|---|---|---|---|
| E | total generation 2035 | 691.5 TWh (sensitivity 593.571 / 659.717 / 718.443) | `Config.e_2035` |
| θ | renewable share target | 0.30 | `THETA` |
| h | constant hydro + bioenergy + marine generation | 15.7549 TWh | `Config.h` |
| K0_t | installed capacity end-2025 | 30.3464 / 2.20463 / 0.246 GW | `Config.k0` |
| CF_t | capacity factor | 0.150208 / 0.212784 / 0.30 | `Config.cf` |
| 8.76 | TWh per GW-year at CF = 1 | 8.76 | `HOURS` |
| w_y | 2035 generation weight of additions in year y | 1 for y ≤ 2034; a = 0.5 for y = 2035 | `LP.w`, `Config.a` |
| Ret_{t,y} | retirements | 0 (sensitivity only) | `Config.retire` |
| U_{g,y} | annual construction limit of group g | Table A1 panel C; `annual_construction_limits.csv` | `Config.envelope` |
| m | uniform multiplier on all U_{g,y} | 1 (varied only to find m\*) | `Config.m` |
| MW_p, [s_p, 2035] | project capacity and commissioning window (s_p = COD year) | Table A2 | `projects.mw`, `window_start`, `window_end` |
| y⁰_t | first year unnamed additions of t are allowed (none = never) | Table A1 C3.2–C3.3 | `Config.allow_unnamed` |
| Π_t | resource potential (Model A only) | Table A1 E | `Config.potential` |
| c_t | indicative capital cost | 691 / 1041 / 2852 USD/kW | `Config.capex` |

## 3. Decision variables (chosen by the optimisation)
| Variable | Definition | Domain |
|---|---|---|
| x_{t,y} | unnamed capacity additions of technology t in year y (GW) | ≥ 0; fixed to 0 if y < y⁰_t or y⁰_t = none |
| z_{p,y} | commissioning of named project p in year y (GW) | ≥ 0; fixed to 0 outside [s_p, 2035] |
| s | renewable generation shortfall against the target in 2035 (TWh) | ≥ 0 |

## 4. Equations

**Renewable generation in 2035** (the existing fleet and h are constants):

  R = h + Σ_t 8.76·CF_t·[ K0_t − Σ_y w_y·Ret_{t,y} + Σ_y w_y·( x_{t,y} + Σ_{p: t(p)=t} z_{p,y} ) ]

The constant part, h + Σ_t 8.76·CF_t·K0_t, equals 60.4413 TWh. Existing renewable generation therefore enters only
as a fixed constant.

**Installed-capacity accounting** (reporting, `LP.ledger`):

  K_{t,y} = K_{t,y−1} + x_{t,y} + Σ_{p: t(p)=t} z_{p,y} − Ret_{t,y}, with K_{t,2025} = K0_t

K_{t,2035} is the end-2035 stock. The generation equation uses the weights w_y, so additions made in 2035 contribute
half a year.

**Target constraint with shortfall:**

  R + s ≥ θ·E (= 207.45 TWh when E = 691.5)

**Annual construction limits**, for every group g and year y. Named and unnamed additions share the limit:

  Σ_{t∈g} ( x_{t,y} + Σ_{p: t(p)=t} z_{p,y} ) ≤ m·U_{g,y}

- **Historical limit sets (e1–e3):** g ∈ {{solar}, {onshore}, {offshore}}, constant over y.
- **Government plan (e4):** g ∈ {{solar}, {onshore, offshore}}.
  - The **combined wind constraint** is: x_on,y + x_off,y + Σ_{wind projects} z_{p,y} ≤ m·U_{wind,y}, with
    U_wind = 3.06 GW/yr (2026–30) and 2.8667 GW/yr (2031–35).
  - There are no separate onshore or offshore limits.
- **C-* hist/peak rates:** groups {solar} and {onshore} only. There is **no offshore group**, so offshore is limited
  only by the project constraints.

**Project capacity and commissioning window:**

  Σ_y z_{p,y} ≤ MW_p / 1000, and z_{p,y} = 0 for y ∉ [s_p, 2035]

**Resource potential** (Model A only):

  8.76·CF_t·( K0_t + Σ_y w_y·(x_{t,y} + Σ_{p} z_{p,y}) ) ≤ Π_t

## 5. Two-stage lexicographic objective
1. **Stage 1.** min s, subject to all constraints. This gives s\*.
2. **Stage 2.** Two separate LPs, each with the added constraint s ≤ s\* + 10⁻⁶:
   - (a) **minimum capacity:** min Σ_{t,y} x_{t,y} + Σ_{p,y} z_{p,y} (the reported headline objective);
   - (b) **minimum indicative CAPEX:** min Σ_{t,y} c_t·x_{t,y} + Σ_{p,y} c_{t(p)}·z_{p,y}.

The model therefore first minimises the renewable generation shortfall, then separately finds the minimum-capacity
and minimum-CAPEX builds that achieve it.
- **When s\* > 0** (all four principal scenarios), stage 2 must reproduce the maximum achievable generation, so every
  binding limit is filled. The two stage-2 solutions coincide in totals.
- **Required multiplier:** m\* = min{m : s\*(m) = 0}, found by bisection on [0, 20] with tolerance 0.005
  (`required_multiplier`).

## 6. Solver and numerical tolerances
| Item | Value | Code |
|---|---|---|
| Solver | SciPy `linprog(method="highs")` (HiGHS, default tolerances) | `LP.solve` |
| Stage-2 shortfall bound | s ≤ s\* + 1 × 10⁻⁶ TWh | `EPS` |
| Binding-constraint test | slack < 1 × 10⁻⁷ | `LP.summarise` |
| Shortfall reported as zero | s < 1 × 10⁻⁴ TWh | `LP.summarise` |
| Multiplier bisection | tolerance 0.005, upper bound 20 (m\* = ∞ if infeasible at 20) | `required_multiplier` |

## 7. Fixed vs chosen
- **Fixed:** all of section 2, including the scenario choice of tier, limit set, unnamed eligibility, E and the CF
  case.
- **Chosen by the optimisation:**
  - x_{t,y}, z_{p,y} and s;
  - hence which eligible projects are commissioned and when;
  - and how the combined wind limit is split between onshore and offshore.

  Under that combined limit, maximising generation fills it with offshore wherever offshore is eligible, because of
  its higher assumed CF.
- **Non-unique choices:** the choice among same-technology projects and the timing within windows (Section 3.3
  audit).
