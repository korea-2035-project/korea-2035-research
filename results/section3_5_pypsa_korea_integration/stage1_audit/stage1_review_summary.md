# Stage One review summary: PyPSA-Korea integration (for approval)

**Scope completed:** a static audit, a static reproducibility assessment, a data-gap assessment and a proposed plan.
**No model was run, no 2035 scenario exists, and neither PyPSA repository was modified.** Stage Two has not started.

## Recommendation: **CONDITIONAL GO**, gated; default to NO-GO for the essay if the gates cannot be met
- **Proceed to Stage Two only if** all five essential gates can be met (`implementation_plan.md` §0):
  - G1 environment and solver;
  - G2 hourly weather data for a named year;
  - G3 data bundle and about 25 GB of free disk;
  - G4 a reference year reproduced against KPX statistics within approved tolerances;
  - G5 a cited 2035 conventional fleet.
- **None of the five is met today.**
- **If they cannot be met within the essay timetable:** NO-GO. Section 3.5 then uses the qualitative fallback in §9.

---

## 1. What version of PyPSA-Korea is available, and what can it do?
**The repository.**
- PyPSA-KR `5c20b27` (RogerKwak/PyPSA-KR, 2025-02-09) is an **overlay of pypsa-earth v0.3.0**: scripts with minor
  Korea-specific edits, plus Korean configs and intermediate data.
- It has no Snakefile, no environment file and no results.
- pypsa-earth is at `v0.3.0` (`6f8aa806`).

**The framework.**
- PyPSA 0.24 `linopf`: a linear least-cost model of investment and hourly dispatch, with DC power flow (Kirchhoff).
- Configured with Gurobi, hourly 2018 snapshots and 26 clusters.

**What the code implements (see `model_capabilities.md`).** None of it has been exercised here:
- hourly dispatch and nodal demand balance;
- load shedding;
- line flows and congestion;
- curtailment (as available minus dispatched);
- battery and pumped-storage operation;
- transmission-expansion limits (`ll`).

**What needs new inputs or configuration:**
- fixed 2035 renewable capacities by bus;
- the 2035 conventional fleet;
- 2035 demand;
- an explicit VoLL (the boolean `load_shedding` gives about 1,000 EUR/MWh, not the coded default);
- a defined reinforcement.

**The local code is not shown to be the published model.** Kwak et al. (2025), *Energy Reports*,
doi:10.1016/j.egyr.2025.05.018, reports validation on **2023** (per its indexed abstract). The repository's
configuration is **2018**. The configured `clusters: [26]` has no committed busmap: busmaps exist for 20–371 and are
regenerable workflow outputs. The poster shows 256 buses. **The configuration behind the published results cannot be
identified from the repository.**

## 2. Was the original baseline reproduced and validated?
**No: it was neither run nor validated.** This was a static assessment, per the user's decisions (dry-run only; no
CDS key).

**Blockers** (`baseline_blockers.csv`):

| Stage | Blockers |
|---|---|
| (a) Environment setup | stack not installed; the conda dry run did not resolve in about 35 minutes (stopped); Gurobi licence; disk (about 12 GB free) |
| (b) Workflow execution | no Snakefile (overlay needed); no weather cutout; no `2036/era5_2018` demand file in any bundle; missing `agg_p_nom_minmax.csv`; no land data; 26-cluster set-up not committed |
| (c) Scientific validation | no accessible numeric benchmark; 2018 vs 2023 vs 2025 mismatch; OSM fleet incomplete (nuclear ~48%, coal ~71%, gas ~35% of KPX 2025; no solar) |

**An exact reproduction of the published baseline is not possible from the repository.** At best a documented
re-implementation could be validated against KPX statistics.

## 3. What data and software are missing for a credible 2035 representation?
Details: `2035_data_gap_assessment.md`, `data_gap_inventory.csv`.
- **Essential:**
  - an isolated pypsa-earth v0.3.0 environment and a solver;
  - an hourly weather year;
  - the land-eligibility bundle (2.17 GB zipped);
  - the 2035 conventional fleet from the 11th Basic Plan (annex archived but not extracted) with unit locations;
  - 2035 *delivered* demand: 691.5 TWh is total generation, so loss and own-use shares must be sourced;
  - KPX hourly demand;
  - a regional distribution for unnamed and existing solar;
  - documented storage;
  - a documented reinforcement (KEPCO plan not archived);
  - curtailment data for calibration;
  - a validation year.
- **Available now:**
  - national 2035 capacities (annual LP);
  - **GEM coordinates for all 169 eligible named projects (37.88 GW)**;
  - the 2018-era network;
  - KPX 2025 fleet totals;
  - pumped storage 4.70 GW.

## 4. Can the annual capacity-expansion results be integrated reliably?
**Partly.** Details: `annual_model_integration.md`, `proposed_model_inputs.csv`.
- **Reliable:**
  - national totals per carrier;
  - named-project siting by GEM coordinates;
  - a 2035 fleet that reaches 207.45 TWh in the annual model (B-e4 × 1.304: 79.6 / 18.2 / 22.9 GW solar / onshore /
    offshore). This is a re-solve at a committed multiplier and is labelled as such.
- **Not reliable without assumptions:**
  - siting of *unnamed* capacity (49.3 GW of solar in that case), handled by an explicit rule plus a sensitivity;
  - the capacity-factor definition: the LP's factors are effective (curtailment already embedded), while PyPSA's are
    available output, so the two must be reconciled to avoid double-counting curtailment;
  - hydro and bioenergy, which must be counted once only.
- **No locations will be invented.**

## 5. Is the baseline-versus-reinforced-grid experiment scientifically defensible?
**Yes, in design; not yet, in data.**
- **Why the design holds.** A dispatch-only comparison with fixed capacities, in which only transmission differs, is
  a clean controlled experiment. Common errors largely cancel in the A–B difference.
- **What it needs to be defensible:**
  - a validated reference year;
  - a cited 2035 conventional fleet;
  - a correct demand boundary;
  - two allocation rules for unnamed capacity;
  - a Case B that is either documented projects from the KEPCO plan or explicitly labelled a stylised volume
    sensitivity.
- **Six Critical limitations** must be resolved first (`scientific_limitations.md`: L1–L5, L7).

## 6. What changes would be necessary?
- **Configurations.** New configs for validation, Case A and Case B. The `CCL` option is dropped, the solver is
  switched to HiGHS or Gurobi, VoLL is set explicitly, generators and storage are made non-extendable, and an
  existing cluster count is used (56; 100 for sensitivity).
- **New input builders** for:
  - custom power plants (2035 and the validation year);
  - 2035 delivered demand;
  - fixed renewables by bus;
  - profile calibration;
  - curtailment and congestion post-processing.
- **Original files.** No edits are needed if the configuration avoids `CCL`. The two code issues (the hard-coded
  `agg_p_nom_minmax` path and the load-shedding boolean) are listed, not changed.

## 7. Principal risks and limitations
- **Validation may fail.** The OSM-era network and fleet are unvalidated.
- **Unnamed-capacity siting drives congestion.**
- **Weather-year dependence.**
- **No unit commitment.** Nuclear inflexibility is understated, so curtailment is likely understated.
- **Installation risk.** The software stack is old (December 2023 pins on Intel macOS); the dry run did not resolve within about 35 minutes.
- **Disk.**
- **Interpretation risk.** A single stylised run in a short essay could be over-interpreted.

Classified list: `scientific_limitations.md`. Essential vs optional requirements:
`requirements_essential_vs_optional.csv`.

## 8. What would Stages Two and Three involve?
**Stage Two** (`implementation_plan.md` §1):
1. Build a working copy (pypsa-earth v0.3.0 + PyPSA-KR overlay, hash-verified).
2. Install the environment and solver.
3. Acquire the bundle and weather data.
4. Build the validation-year fleet and demand.
5. **Validate against KPX (gate G4).**
6. Build the 2035 inputs: fleet, delivered demand, fixed renewables with rules R1/R2, calibration.
7. Check the energy balance.

The exit is a validated reference year plus a built (not interpreted) 2035 Case A.

**Stage Three** (§2):
- **Fixed inputs:** B-e4 × 1.304 renewables, the 2035 fleet, storage, demand and weather.
- **Case A:** `ll: v1.0`.
- **Case B:** documented KEPCO reinforcements, or `ll: v1.25` labelled stylised.
- **Settings:** dispatch-only LP.
- **Metrics:** renewable TWh, curtailment, share, unserved demand, congestion hours, storage throughput, operating
  cost.
- **Sensitivities:** allocation rule, weather year, 56/100 buses, nuclear minimum output.
- **Outputs:** one table and one figure for Section 3.5.

## 9. Is the experiment worth including in a 2,000-word essay?
**What it would add.**
- Sections 3.1–3.4 already establish the main finding: even building capacity is not credible at planned rates,
  and 30% needs 1.24–1.46× the plan's net additions.
- The PyPSA experiment would add **one new kind of evidence**: whether capacity sized to reach 207.45 TWh *on paper*
  still delivers it once hourly balancing, network limits and curtailment are imposed, and how much reinforcement
  recovers.
- **Expected direction:** it can only add an integration loss, so it would reinforce rather than overturn the
  conclusion. Its value is in quantifying that loss.

**Cost and risk.**
- The cost is high: five gates, several unsourced datasets, validation risk, and an old software stack.
- In 2,000 words, Section 3.5 would get about 250–300 words. A partially validated model would need much of that
  space for caveats.

**Minimum credible experiment.**
- One validation year (2025, KPX data partly in the project).
- 56 buses, 3-hourly resolution with a 1-hourly check.
- One named weather year.
- Fixed B-e4 × 1.304 renewables, with allocation rules R1 and R2.
- The 11th Basic Plan 2035 fleet; fixed storage; delivered demand.
- Case A `v1.0` vs Case B (documented or stylised).
- Outputs: curtailment, unserved energy and renewable share.

**Fallback if not validated** (verified sources only):
- State the annual model's limitation explicitly.
- Cite Kwak & Woo (2025), EGU25-2122, doi:10.5194/egusphere-egu25-2122. Its abstract was retrieved; it frames
  PyPSA-KR as a tool for renewable expansion, grid reinforcement and storage scenarios.
- Cite Kwak et al. (2025), *Energy Reports*, **bibliographic only** until the full text is read: no numbers.
- Cite KPG 193 (Song & Kim, arXiv:2411.14756), an open 193-bus Korean grid validated on 2022 data, as a basis for
  future work.
- Present hourly integration as the principal open question.

## Stage One outputs
In `results/section3_5_pypsa_korea_integration/stage1_audit/`:
- Documents:
  - `repository_audit.md`
  - `baseline_reproduction.md`
  - `model_capabilities.md`
  - `2035_data_gap_assessment.md`
  - `annual_model_integration.md`
  - `scientific_limitations.md`
  - `implementation_plan.md`
  - `stage1_review_summary.md`
- Inventories:
  - `repo_state.csv`
  - `repository_inventory.csv`
  - `config_extract.csv`
  - `network_summary.csv`
  - `dependency_inventory.csv`
  - `project_location_coverage.csv`
  - `proposed_model_inputs.csv`
  - `data_gap_inventory.csv`
  - `baseline_blockers.csv`
  - `requirements_essential_vs_optional.csv`
- Generator: `scripts/stage1_pypsa_audit.py`.

**STOP. Awaiting explicit approval before any Stage Two work.**
