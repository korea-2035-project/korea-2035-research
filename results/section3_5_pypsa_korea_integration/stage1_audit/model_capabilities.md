# Model capabilities: PyPSA-KR on pypsa-earth v0.3.0 (static code reading)

_This assessment comes from reading the code at PyPSA-KR `5c20b27` and pypsa-earth `v0.3.0`
(`scripts/add_electricity.py`, `prepare_network.py`, `solve_network.py`, `add_extra_components.py`, `Snakefile`).
**None of these capabilities was exercised:** the model was not run. "Implemented" means the code path exists; it
does not mean the path works for Korea._

## 1. How the model operates
The model is a linear optimal power flow with capacity expansion over a full year of snapshots: PyPSA 0.24,
`pypsa.linopf.network_lopf`, or `ilopf` when line impedances are iterated.

**Objective.** Minimise total annualised system cost:
- Σ capital_cost × p_nom (or s_nom, e_nom) for every extendable component: generators, storage, lines, links;
- plus Σ marginal_cost × dispatch over all snapshots × snapshot weightings;
- plus, if enabled, the cost of load shedding and small random "noisy" costs.

This is a full least-cost system model, unlike the annual LP.

**Decision variables.**
- Hourly dispatch p of every generator and storage unit.
- Line flows (Kirchhoff formulation).
- Storage state of charge.
- Capacities p_nom, s_nom and e_nom of extendable components.
- Load-shedding generator output.

**Constraints.**
- **Nodal energy balance at every bus and hour.** Demand is a fixed time series per bus.
- **Kirchhoff's voltage law** (linearised DC power flow) and line limits |f| ≤ s_max_pu × s_nom, with s_max_pu = 0.7.
- **Generator availability:** p ≤ p_max_pu(t) × p_nom. For wind and solar, p_max_pu comes from atlite profiles;
  values below `clip_p_max_pu` 0.01 are set to 0.
- **Capacity bounds:** p_nom_min ≤ p_nom ≤ p_nom_max. p_nom_max is the land-eligibility potential from
  `build_renewable_profiles`.
- **Storage:** state-of-charge continuity with charge/discharge efficiencies; battery charger/discharger
  constraints (`add_battery_constraints`).
- **Global CO₂ limit** (`Co2L`).
- **Country-level carrier capacity limits** (`CCL`, from `agg_p_nom_minmax.csv`).
- **Operational reserve margin.**
- **Transmission expansion limit** from the `ll` wildcard: a volume (`v`) or cost (`c`) cap relative to the
  existing grid, or `opt`.

## 2. Capability matrix

| Capability | Status in the code | Needed for the 2035 experiment | Modification required |
|---|---|---|---|
| Hourly dispatch | **Implemented.** Hourly snapshots; `nH` averaging available (1H configured) | yes | none (choose 1H or 3H) |
| Electricity demand balance | **Implemented.** Nodal balance every snapshot | yes | demand input must be rebuilt (see data gaps) |
| Unserved demand | **Implemented** as load-shedding generators (`load_shedding`) | yes, as a diagnostic | verify the effective VoLL (boolean bug: ≈ 1,000 EUR/MWh, not 8,000 EUR/kWh) and set it explicitly in a new config |
| Transmission flows and congestion | **Implemented.** Linearised DC flow (Kirchhoff), line limits; congestion is visible as binding line limits and nodal price spreads | yes | none in code; network data must be checked (2018-era OSM) |
| Renewable curtailment | **Implicit.** Curtailment = Σ (p_max_pu × p_nom − p) for wind and solar; not a separate variable | yes | post-processing script to compute it (new file) |
| Storage charging/discharging | **Implemented** for StorageUnit (battery, extendable, 6 h; existing PHS from powerplants) and Store/Link (H₂, not enabled) | yes | fix storage capacities (non-extendable) to avoid confounding |
| Fixed renewable capacity scenarios | **Partly implemented.** Renewables get `p_nom = p_nom_min =` existing capacity from powerplants/IRENA estimates, and are extendable if listed in `extendable_carriers` | yes (essential) | a new config with renewables **not** extendable, plus a custom input giving the 2035 p_nom per bus. Existing code supports `custom_powerplants: merge/replace` for the conventional fleet; renewables need either `estimate_renewable_capacities` with custom statistics or a small new overlay script that sets p_nom per bus after `add_electricity` (new file, no edit to originals) |
| Fixed conventional fleet | **Implemented** via powerplantmatching / custom powerplants; conventional p_nom_min = existing | yes | a 2035 custom powerplants file (data gap) |
| Transmission reinforcement sensitivity | **Implemented** via the `ll` wildcard (`v1.0` = no expansion beyond existing volume; `v1.25` = +25% volume, cost-optimal placement; `copt` = unconstrained) | yes | Case A/B can be expressed as `ll` settings **or** as a documented corridor upgrade (custom lines file, new file) |
| Investment optimisation | **Implemented** (default mode) | no (the experiment fixes capacities) | disable extendability for the controlled experiment |
| System operating cost | **Implemented** (objective; marginal costs from technology data) | optional | costs must be Korea-relevant to be interpretable |
| Losses | Not modelled for AC lines in this formulation (lossless DC approximation); storage losses only | relevant to the demand boundary | treat in demand construction |
| Multi-year / pathway (2026–2035) | Not implemented in v0.3.0 (single-year, myopic not configured) | no (2035 snapshot year only) | none |

## 3. What this means for the research question
- **Already implemented.** The mechanics the experiment needs exist in v0.3.0: hourly dispatch, nodal balance with
  load shedding, DC power flow with line limits, curtailment by difference, storage, and transmission-limit
  settings.
- **What needs work.** The gaps are **inputs and configuration, not formulation**:
  - fixed 2035 renewable capacities by bus;
  - a 2035 conventional fleet;
  - 2035 hourly demand;
  - weather profiles;
  - an explicit VoLL;
  - non-extendable storage;
  - a defined reinforcement.
- **Two code-level items** can be handled with new files rather than edits to the originals:
  - setting fixed renewable p_nom per bus (an overlay script or custom input);
  - a curtailment and congestion post-processing script.
