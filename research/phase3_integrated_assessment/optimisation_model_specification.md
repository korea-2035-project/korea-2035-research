# Optimisation model specification

_Integrated assessment, generated from validated Phase 1-3B data and archived evidence; code base revision b2bbfb655ad25c40d84ab013274e30dfdbf182e2+dirty. Official/KPX and Ember accounting are kept separate. Projections are conditional counterfactuals or optimisation results under stated assumptions, not forecasts. No probabilities are assigned to commissioning._

**Sets.** Technologies i ∈ {solar, onshore wind, offshore wind}; years y = 2026-2035; eligible named projects p (Phase 2B tiers).

**Variables.** x_{i,y} ≥ 0 unnamed additions (GW); z_{p,y} ≥ 0 commissioning of eligible project p (optional; Σ_y z_{p,y} ≤ MW_p; z = 0 outside [window_start_p, 2035]); s ≥ 0 shortfall (TWh).

**Generation.** G_2035 = H + Σ_i 8.76·CF_i·(K0_i − Ret_i + Σ_y w_y·(x_{i,y} + Σ_{p∈i} z_{p,y})), w_y = 1 (y ≤ 2034), a = 0.5 (2035). CFs are effective (curtailment embedded; no further curtailment applied). Existing capacity K0 = IRENA end-2025; H = KPX hydro + bioenergy + marine 2025.

**Constraints.** Target G_2035 + s ≥ 0.30·E_2035. Annual installation: Σ_{i∈g}(x_{i,y} + Σ_p z_{p,y}) ≤ m·cap_{g,y} for each envelope group (named and unnamed together). Model A: 8.76·CF_i·K̄_i ≤ potential_i (resource upper bound only). Unnamed offshore only from 2030 (lead time); none in Model C except the labelled unidentified-offshore sensitivity.

**Objectives.** Stage 1 min s. Stage 2, independently: (i) min Σ(x + z) GW; (ii) min Σ c_i·(x + z) indicative CAPEX (IRENA 2024 USD/kW); each subject to s ≤ s* + 1e-6. (ii) is not a least-cost system optimisation.

**Envelopes (GW/yr).** e1 sustained median 2018-25 (solar 3.15, onshore 0.16, offshore 0.005); e2 max 5-yr; e3 peak (solar 3.91, onshore 0.23, offshore 0.10); e4 11th Plan net additions: solar 4.74 (2026-30) / 2.87 (2031-35), wind (on+off) 3.06 / 2.87 — net stock changes on the plan's capacity basis.

**Robust model.** One shared (x, z) for scenarios {official, stress} x {CF central, low} x {named delay 0, +1}; min max_k s_k, then min GW.

**Validation.** Solver status recorded separately from target achievement; ledger stock-flow identity; 8.76 conversion; nesting proven from constraint data before monotonicity tests; robust decisions verified as one shared vector.

Nesting checks:

| pair | dimension | nested | detail |
|---|---|---|---|
| C1 within C2 | eligible project set + MW + windows | True |  |
| C2 within C3 | eligible project set + MW + windows | False | G100000901079: window 2030 vs 2031 |
| C3 within C4 | eligible project set + MW + windows | True |  |
| e1_sustained_median within e2_max_5yr | annual caps elementwise | False | onshore: 0.161 > 0.158 |
| e2_max_5yr within e3_peak | annual caps elementwise | True |  |
| e1_sustained_median within e3_peak | annual caps elementwise | True |  |
| A-market within A-technical | potential bounds | True |  |
| B-e3 vs B-e4 | different groups (wind combined in e4) | False | not comparable elementwise; descriptive comparison only |