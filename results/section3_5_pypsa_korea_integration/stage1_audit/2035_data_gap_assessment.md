# 2035 data-gap assessment (Stage One)

_Machine-readable version: `data_gap_inventory.csv`. "Available" means present in this project or the local
repositories now. Nothing was downloaded in Stage One._

## A. Renewable capacity
- **National 2035 capacities: available.** They come from the validated annual LP (Section 3.3;
  `proposed_model_inputs.csv`).
  - Two reference cases are validated outputs:
    - B-e4 plan rates: solar 68.38 / onshore 14.44 / offshore 17.64 GW, 173.4 TWh in the annual model;
    - C-C4 plan rates: 68.38 / 6.35 / 25.73 GW, 179.5 TWh.
  - Two cases that reach 207.45 TWh in the annual model are re-solves of the unchanged LP at the committed
    multipliers m\*. Section 3.3 labels them as not previously committed outputs:
    - B-e4 × 1.304: 79.62 / 18.16 / 22.92 GW;
    - C-C4 × 1.240: 77.00 / 7.82 / 31.38 GW.
  - These are the only "accelerated" capacity sets the project can supply without new modelling.
- **Annual commissioning schedules: available** (`results/section3_3_capacity_feasibility/annual_capacity_additions.csv`).
  A single-year 2035 PyPSA run only needs end-2035 stocks.
- **Named-project locations: available.** All 169 eligible named projects (37.88 GW) have GEM tracker coordinates in
  `evidence_ledger.csv` (`project_location_coverage.csv`). These are tracker-reported positions, not surveyed sites.
- **Unnamed-capacity locations: missing. This is the main renewable gap.**
  - The largest block is unnamed solar (36.8–38.0 GW in the reference cases). In B-e4 there is also 17.4 GW of
    offshore with no identified project.
  - The project has no data on where these would be built. **No locations will be invented.**
  - An explicit, testable allocation rule is required (`annual_model_integration.md`).
- **The existing (2025) fleet by bus is incomplete in PyPSA-KR's OSM layer:** 0.44 GW of wind and **no solar**,
  against 30.35 GW of solar in IRENA's figures.

## B. Electricity demand
- **691.5 TWh is not a demand figure.** It is **total generation** in the 11th Basic Plan (KEEI compilation, KPX
  utility basis). PyPSA's load is demand delivered at buses: the DC formulation is lossless apart from storage.
  - Using 691.5 TWh as load would double-count transmission and distribution losses and station service.
  - It would also understate what generation is needed to reach 30%.
- **What is needed:**
  - the plan's 2035 consumption figure, or KPX/KEPCO loss and own-use shares, archived with citations;
  - an explicit rule: load = generation × (1 − loss share − own-use share).

  These shares are not in the project. They must be sourced, not assumed.
- **Hourly shape: missing.**
  - The configuration expects GEGIS `ssp2-2.6/2036/era5_2018`. The public bundle contains only
    `ssp2-2.6/2030/era5_2013`.
  - **Option 1 (more defensible):** KPX's observed hourly system demand for a recent year, scaled to the 2035 annual
    total.
  - **Option 2 (synthetic):** the GEGIS 2030/2013 profiles.
  - Either way, the spatial distribution follows pypsa-earth's GDP/population weighting, which is an assumption.

## C. Renewable availability (weather)
- **No weather cutout is available.**
  - `korea-2018-era5` requires a Copernicus CDS API key, which was not provided for Stage One.
  - The `bundle_cutouts_asia` bundle covers **2013** only and is hosted on Google Drive.
  - A further option is KPG 193 (Song & Kim, arXiv:2411.14756), which provides LDAPS-based 2022 hourly weather. It
    uses a different format, and its licence is still to be checked.
- **The years available or obtainable are:** 2013 (bundle), any ERA5 year (with a CDS key), and 2022 (KPG 193).
  **A historical weather year is a scenario, not a forecast for 2035.**
- **Calibration conflict.**
  - The annual LP's capacity factors (solar 0.150, onshore 0.213, offshore 0.30) are **effective** values. They are
    observed generation ÷ capacity, so historical curtailment and outages are already embedded.
  - atlite profiles are **available** output, before curtailment.
  - Calibrating atlite to the LP's factors would therefore remove the very curtailment the experiment is meant to
    measure. Recommended rule: calibrate atlite profiles to observed 2025 KPX generation **plus** reported
    curtailment, or report both uncalibrated and calibrated runs. Leaving the factors uncalibrated is not an option.

## D. Conventional generation in 2035
- **Missing.**
  - The OSM snapshot gives nuclear 12.6 GW, coal 28.1 GW and gas 12.4 GW.
  - KPX's installed capacity at end-2025 (`data/raw/kpx/kpx_capacity_by_energy_2000_2025.csv`, table 020702) is:
    - nuclear 26.05 GW;
    - coal 39.51 GW (bituminous 39.11 + anthracite 0.40);
    - LNG combined-cycle 35.66 GW;
    - pumped storage 4.70 GW;
    - total 156.56 GW.
  - The OSM layer therefore covers only about 48% of nuclear, 71% of coal and 35% of gas capacity. It is not
    credible as a fleet.
  - powerplantmatching was not run.
- **What is needed:**
  - **documented plan:** the 11th Basic Plan capacity outlook for 2035 (annex PDF archived locally as
    `motie_11th_bp_annex_pdf`, not yet extracted). That covers nuclear additions and lifetime extensions, coal
    retirements and LNG conversions, and LNG additions;
  - **unit locations:** a unit-level plant list from KPX or EPSIS, or from the GEM coal and gas trackers (not
    archived).
- **Modelling assumptions to state:**
  - the availability factors;
  - nuclear must-run;
  - that there is no unit commitment, because the LP is linear.

## E. Transmission and storage
- **Baseline network.**
  - PyPSA-KR's OSM-derived 2018-era grid: 648 buses, 803 lines, 765 kV route length about 685 km, 4 HVDC converter
    records.
  - It is usable as a *starting* network, but it is unvalidated against KEPCO statistics.
  - Lines under construction are kept at full capacity (`under_construction: keep`), which needs a decision.
- **Reinforcement plans: missing.** KEPCO's long-term transmission plan (10th, to 2038) is not archived. Case B must
  name specific documented projects (corridor, MW, year). If it uses an `ll` volume factor instead, it must be
  labelled a stylised sensitivity. Press figures on Honam grid capacity are secondary and are not used.
- **Storage.** Existing pumped hydro and grid batteries must be fixed at documented 2025 levels plus documented
  additions, **identically in both cases**. Battery expansion must be switched off for the controlled comparison.
- **Controlled comparison.**
  - The following are held identical between Case A and Case B: renewable p_nom per bus, conventional fleet, storage,
    demand, weather, costs, VoLL, CO₂ settings (or none) and solver tolerances.
  - Only line or link capacities differ.

## F. Validation data
- **No benchmarks in the repository.** The published PyPSA-Korea paper reports validation on 2023, but its full text
  could not be retrieved (HTTP 403; not bypassed), so its validation metrics are unknown here.
- **What a minimum validation needs:** KPX generation by source, peak demand and renewable curtailment for one recent
  year. The model must reproduce these within stated tolerances before any 2035 run.
