# Uncertainty analysis plan (Phase 3A)

_Design only. No Monte Carlo or sensitivity runs have been performed._

**Principle.** Parameters with an empirical basis get **empirically derived ranges**. Everything else is a
**transparent, labelled scenario assumption**. Project commissioning is **never** given probabilities: there is
no Korean reference class of delivery outcomes, so any probability would be arbitrary.

## 1. Classification

| Category | Parameter | Range type | Basis | Input type |
|---|---|---|---|---|
| Statistical estimation | Drift of regime-aware TS paths (total generation, solar, onshore) | Empirical: SE of the mean of differences, widened for estimation error; rolling-origin error bands | Phase 1; TS-3/TS-4 | empirically_estimated |
| Statistical estimation | CF central value | Empirical: 2018–2025 min/median/max; bootstrap of observed years | Phase 1 | empirically_estimated |
| Future demand and generation | `D_2035` | Scenario set: 11th Basic Plan (interpolated) plus historical-continuation paths | 11th Basic Plan; TS | government_projection / empirically_estimated |
| Future demand and generation | Hydro and bioenergy output | Empirical range of 2018–2025 levels; feedstock ceiling as a scenario | Phase 1 | observed / researcher_scenario |
| Commissioning and delivery | Named pipeline MW and timing | **Evidence-basis switching** (primary_verified → incl_secondary_press → incl_tracker) × lead-time bounds (lower/central/upper) | Phase 2B | researcher_scenario |
| Commissioning and delivery | Discontinued projects | Excluded; returned only in the sensitivity table | Phase 2B | observed |
| Commissioning and delivery | Unnamed small-scale solar | Rate scenarios (min/median/max of observed residual additions) | Phase 2B | researcher_scenario |
| Commissioning and delivery | Deployment envelopes (Model B) | e1/e2 empirical; e3 justified scenario | Phase 1 | observed / researcher_scenario |
| Technology performance | Offshore CF | External range from literature or PyPSA-KR; no Korean series | — | external_assumption |
| Technology performance | Solar degradation; repowering of old onshore | Scenario | — | external_assumption |
| Grid and curtailment | Incremental curtailment `Δc` | 0 by default; scenario values (regional Jeju/Honam experience); the 2025 national average is already in the CFs | MCEE 2025 | observed / researcher_scenario |
| Grid and curtailment | Grid availability for new offshore | Qualitative risk flag until Model D | — | researcher_scenario |
| Investment and financing | Capex, O&M, WACC | **Not quantifiable** now (8 cost statements, no auction prices); scenarios only once Model D data exist | — | external_assumption |
| Statistical definitions | Renewable definition (Ember vs Korean 신재생/재생에너지) | Alternative accounting cases | Phase 1 discrepancies | observed |
| Statistical definitions | Denominator basis (Ember vs KPX/plan) | Alternative cases | Phase 1 / plan | observed / government_projection |
| Statistical definitions | Solar base (IRENA vs KEA, 5.3 GW in 2024) | Alternative cases | INV-SOLAR-KEA-IRENA-2024 | observed |
| Statistical definitions | Offshore base (IRENA 246 vs named 291.8 MW) | Alternative cases | INV-OFFSHORE-2025 | observed |

## 2. Design

1. **Structured scenario matrix (UN-1).** The axes are:
   - evidence basis (3);
   - demand path (2–3);
   - CF case (low/central/high);
   - deployment envelope (Model B: e1/e2/e3);
   - definitional basis (2).

   Each cell reports `target_achieved`, the shortfall in TWh and pp, and the required acceleration.
   Results are shown as tables and ranges, **not** as probability distributions.
2. **One-at-a-time sensitivity / tornado (UN-2).** Each parameter moves from low to high around the central case.
   Parameters are ranked by their effect on the 2035 shortfall in TWh, which identifies the decisive assumptions.
3. **Limited Monte Carlo (UN-3), accepted with modifications.** It samples only parameters with an empirical
   basis: CF by bootstrap of the observed 2018–2025 years, jointly for solar and wind to keep their correlation,
   plus the bounded definitional gaps. It runs **conditional on each scenario cell** and never mixes scenario
   axes into a single distribution. The output is an accounting-uncertainty band per cell.
4. **Rejected: probabilistic commissioning (UN-4).** Commissioning uncertainty is expressed only through
   evidence-basis and lead-time scenarios.

## 3. What would allow empirical ranges where scenarios are now needed

| Currently a scenario | Data that would make it empirical |
|---|---|
| Commissioning timing | Milestone histories (award → FID → construction → COD) for a reference class of completed Korean or comparable offshore projects |
| Offshore CF | KPX by-plant generation for Jeju Hanlim, Southwest demo, Jeonnam 1 |
| Incremental curtailment | Regional curtailment time series (KPX/MCEE) |
| Costs | Auction prices, capex disclosures (DART), calibrated technology-cost series |
| Demand | Demand drivers (GDP, prices, electrification) for EC-7 |
