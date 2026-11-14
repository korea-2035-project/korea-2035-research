# Implementation plan for Stages Two and Three (PROPOSED: not authorised, not implemented)

_Stage One ends with this plan. **Nothing below may start without explicit approval.** All work would use new
files in a separate working copy. Neither PyPSA repository and nothing in the annual model would be modified._

## 0. Gates (essential prerequisites before Stage Two)

| Gate | Requirement | Why it is essential | Fallback if not met |
|---|---|---|---|
| G1 Software | An isolated conda env from pypsa-earth v0.3.0 `envs/environment.yaml` (dry-run result in `baseline_reproduction.md`), plus a solver: a Gurobi academic licence **or** HiGHS (`highspy`) set in a new config | Without it nothing runs | Stop (NO-GO) |
| G2 Weather | Hourly weather for ≥ 1 named year: ERA5 via a CDS API key (user credential), **or** the bundled 2013 Asia cutout, **or** KPG 193's LDAPS 2022 data (licence to check) | Renewable availability | Stop (NO-GO) |
| G3 Data bundle and disk | `bundle_data_earth` (2.17 GB zip; several GB unpacked) and land-eligibility data. **About 13 GB free disk today; ≥ 25 GB recommended** | Potentials, offshore depth, shapes | Free disk space or use an external drive |
| G4 Validation year | Reproduce a recent year (2023 or 2025) against KPX generation by source (±10% per major carrier), annual demand (±3%), peak demand (±5%) and renewable curtailment (order of magnitude). These tolerances are proposed and must be approved | Credibility of every 2035 number | NO-GO for 2035; report the validation attempt only |
| G5 2035 fleet | A conventional fleet for 2035 extracted from the 11th Basic Plan with cited unit lists | Must-run and dispatchable capacity drive curtailment | NO-GO |

## 1. Stage Two: construct and validate a 2035 PyPSA-Korea scenario

### 1.1 Working copy (new; no edits to originals)
- **Directory:** `~/Documents/pypsa-korea-2035-work/`, a new folder outside both repositories.
  1. `git clone --branch v0.3.0 <local pypsa-earth path> pypsa-earth`. This clones from the local repository and does
     not alter it.
  2. Overlay PyPSA-KR: copy `script/*.py` → `scripts/`, plus `configs/*` and `data/*`. The CRLF line endings are
     preserved.
  3. Record the SHA-256 of every overlaid file against `repository_inventory.csv`.
- **Research repository, new files under `pypsa_korea/`:**
  - `setup_working_copy.py` (performs the clone and overlay and verifies the hashes);
  - `configs/` and `scripts/` (below);
  - `tests/`.

### 1.2 Configuration (new files only)
- **`pypsa_korea/configs/config.kr_validation_<year>.yaml`.** Overrides the default:
  - snapshots for the validation year;
  - the cutout for that year;
  - the solver (HiGHS or Gurobi);
  - `opts: Co2L-1H` or `-3H`, dropping `CCL` because `agg_p_nom_minmax.csv` is missing;
  - explicit `load_shedding` VoLL (number to be approved);
  - `custom_powerplants: replace`;
  - `clusters` chosen from the existing busmaps (56 recommended, 100 for sensitivity). This avoids the
    unexplained 26.
- **`config.kr2035_caseA.yaml` and `config.kr2035_caseB.yaml`.** Identical except for the transmission setting
  (§2.2):
  - all generators and storage non-extendable (`extendable_carriers: {Generator: [], StorageUnit: []}`);
  - `ll: v1.0`.
- **Edits to original files.** Two items cannot be overridden by configuration and are **listed, not applied**:
  - `solve_network.py` hard-codes `../data/agg_p_nom_minmax.csv`. This is avoided by dropping `CCL`; otherwise the
    working copy needs a one-line change.
  - The load-shedding boolean in `prepare_network`. This is avoided by setting a numeric `load_shedding` in the
    config.

### 1.3 Data acquisition and processing (scripts in `pypsa_korea/scripts/`, new)

| Script | Output | Source |
|---|---|---|
| `build_custom_powerplants_2035.py` | `custom_powerplants.csv` (unit, carrier, MW, lat/lon, DateIn/DateOut) | 11th Basic Plan annex (archived) for fleet totals; KPX/EPSIS or GEM unit lists for locations. **Totals must match the plan; units must be cited** |
| `build_custom_powerplants_<validation year>.py` | the same for the validation year | KPX 020702 capacity, which is already in the project, plus unit lists |
| `build_demand_2035.py` | hourly national load series, then the pypsa-earth spatial split | KPX hourly demand for the validation year, scaled to 2035 *delivered demand* = plan generation − losses − own use (shares sourced and archived) |
| `build_fixed_renewables_2035.py` | `fixed_renewables_2035.csv` (bus, carrier, MW, basis) | `proposed_model_inputs.csv`; GEM coordinates for named projects; allocation rule R1 (pro rata to `p_nom_max`) and R2 (pro rata to the existing distribution) for unnamed capacity |
| `calibrate_profiles.py` | scaling factors per carrier | 2025 KPX generation **plus** documented curtailment; uncalibrated profiles kept as an alternative |
| `set_fixed_renewables.py` (overlay rule after `add_electricity`) | network with fixed renewable p_nom | the CSV above |
| `postprocess_integration_metrics.py` | metrics table (§2.4) | solved networks |

### 1.4 Validation and energy-balance checks (Stage Two exit criteria)
1. Validation-year run meets the Gate G4 tolerances.
2. **Energy balance:** Σ generation + storage discharge − storage charge + load shedding = Σ load, for every hour,
   to within solver tolerance.
3. National renewable p_nom per carrier = the annual-LP totals (±0.1 MW).
4. Hydro, bioenergy and marine are counted once; renewable-share accounting is documented: share = renewable
   generation ÷ total generation, with the 691.5 TWh denominator reported separately.
5. Load shedding is zero in the validation year; if not, Stage Three does not start.
6. All outputs are deterministic (re-run gives the same objective to 1e-6 relative).

### 1.5 Expected outputs of Stage Two
- A validated reference-year network and its validation report.
- A **2035 Case A network that has been built but not interpreted.**
- No 2035 findings.

### 1.6 Risks and fallbacks

| Risk | Likelihood | Fallback |
|---|---|---|
| Environment fails to install (old pins, macOS x86, `matplotlib<=3.5.2`) | medium | Use pypsa-earth's `environment.fixed.yaml`, or a Linux container |
| No CDS key | high (none today) | Use the 2013 bundle cutout or KPG 193 2022, stating the year |
| Disk space | high (13 GB free) | External storage; delete intermediates |
| Validation fails | medium–high | Stop; report as a limitation; essay uses the fallback (§3) |
| 2035 fleet incomplete | medium | Stop |
| Runtime too long at 1H/100 buses | medium | 3H resolution and 56 buses, with a 1H check on one month |

## 2. Stage Three: controlled transmission experiment

### 2.1 Fixed inputs (identical in A and B)
- The renewable fleet: B-e4 × 1.304, which reaches 207.45 TWh in the annual model, with allocation rule R1.
- The conventional fleet for 2035.
- Storage: pumped storage 4.70 GW plus documented batteries, non-extendable.
- Hourly demand (2035 delivered demand) and the weather year.
- Calibration factors, costs, VoLL, solver and tolerances, clustering, snapshots, and the CO₂ setting (none:
  dispatch only).

### 2.2 The single varied parameter
- **Case A (baseline network):** the clustered existing network with `ll: v1.0`, i.e. no expansion. Line capacities
  are s_nom × `s_max_pu` 0.7.
- **Case B (reinforced network), preferred form:** add **named documented reinforcements** from KEPCO's long-term
  transmission plan. Examples are HVDC corridors from the west and east coasts to the capital region, if documented,
  added as Links with MW and endpoints taken from the plan (a new file, `reinforcements_2035.csv`, with citations).
- **Case B, fallback form:** `ll: v1.25`, i.e. +25% transmission volume, placed cost-optimally. This must be labelled
  a **stylised** reinforcement. The difference from Case A is then the value of 25% more transmission, not of the
  planned grid.

### 2.3 Optimisation settings
- Dispatch-only LP: all capacities fixed. In the stylised Case B, line expansion is allowed only within the volume
  cap.
- One full year, 1H if tractable, otherwise 3H with a 1H check.
- HiGHS or Gurobi.
- Load shedding allowed at the explicit VoLL.

### 2.4 Metrics (one table, A vs B)
- Renewable generation (TWh).
- Renewable curtailment (TWh, and % of available).
- Renewable share (% of total generation, and % of load).
- Demand served and unserved (TWh).
- Congestion: hours each line is at its limit; the top 10 congested corridors; nodal price spread.
- Storage throughput (TWh) and cycles.
- System operating cost (with a caveat).
- Difference between A and B in each metric.

### 2.5 Validation checks
- Energy balance closes in every hour.
- Fixed inputs are identical between A and B (hash of input tables).
- Load shedding: report it; if above 0.1% of load in Case A, report the result as **inadequate fleet**, not as a
  grid finding.
- Results are compared with the annual LP's 207.45 TWh: the gap is the integration loss.

### 2.6 Sensitivities (minimum)
1. Allocation rule R1 vs R2.
2. Second weather year (if data allow).
3. Clustering 56 vs 100 buses.
4. Nuclear minimum output (`p_min_pu`) 0 vs a documented value.

### 2.7 Tables and figures for the essay
- **One table:** A vs B metrics, plus the sensitivity range.
- **One figure:** curtailment and unserved energy for A vs B, with ranges from the sensitivities. An optional map of
  congested corridors goes in the appendix.

### 2.8 Contribution to Section 3.5
- It would test whether capacity that reaches 30% *on paper* (annual energy accounting) delivers 30% once hourly
  balancing, network limits and curtailment are imposed.
- It would show how much a defined transmission reinforcement changes that.
- **The result is conditional** on the validated reference year, the allocation rule and the weather year.

## 3. Fallback for the essay (if any gate fails)
Section 3.5 becomes a short, qualitative section, cited only to verified sources:
- **The annual model's limitation** (no hourly, grid or curtailment representation), stated explicitly
  (`results/section3_3_capacity_feasibility/constraints_and_limitations.md`).
- **Published PyPSA-Korea work:** Kwak, Son, Yang & Woo (2025), *Energy Reports*, doi:10.1016/j.egyr.2025.05.018, and
  Kwak & Woo (2025), EGU25-2122, doi:10.5194/egusphere-egu25-2122.
  - The EGU abstract was retrieved and frames the model as a scenario tool covering renewable expansion, grid
    reinforcement and storage.
  - The paper's full text was **not** retrievable (HTTP 403), so no numerical results may be cited from it until the
    paper is read.
- **KPG 193** (Song & Kim, arXiv:2411.14756): an open 193-bus Korean test system validated with 2022 data. It is
  evidence that open Korean grid models exist and could support future work.
- **Next step:** state that hourly integration is the principal next step, and name the Stage Two gates.
