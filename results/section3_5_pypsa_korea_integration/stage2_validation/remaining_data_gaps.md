# Remaining data gaps (after Stage Two)

| # | Gap | Effect | Severity for a 2035 grid experiment | What would close it |
|---|---|---|---|---|
| D1 | **Transmission line ratings.** OSM `circuits` semantics are ambiguous: the two conventions differ threefold in capacity, and the baseline result depends strongly on the choice (see `baseline_validation_report.md`) | Congestion and load shedding in the baseline; the core quantity of a transmission experiment | **Critical** | KEPCO/KPX transmission statistics (circuit-km and thermal ratings by voltage), or KEPCO's long-term transmission plan with corridor capacities |
| D2 | **2018-era OSM network.** Lines built 2018–2025 (incl. Jeju HVDC #3) and the 500 kV HVDC East-coast–metro links are missing or unverified | Understates 2025 transfer capacity | **Critical** for Case A/B definition | as D1; archive KEPCO's 10th long-term transmission plan |
| D3 | **Documented 2035 reinforcements.** KEPCO plan not archived; the 11th Basic Plan names corridors only qualitatively (p.9) | Case B cannot be defined from documents | **Critical** for Case B | archive the plan; select named projects with MW and endpoints |
| D4 | **Private coal units (7.45 GW)** absent from the EPSIS plant list; located on OSM points | Coal siting partly assumed | Material | KPX unit-level capacity list including private IPPs |
| D5 | **LNG plant-level data.** EPSIS 060105 omits combined-cycle LNG; LNG capacity distributed over GPPD gas sites (vintage ~2019–21) | LNG siting and generation partly assumed | Material | KPX/EPSIS LNG unit list; GEM gas tracker (form download: needs user) |
| D6 | **Grid batteries (BESS)** in 2025 not in project data | Small (Korean grid BESS mostly renewable-linked) | Minor (2025); Material (2035: plan 2.1 GW) | KPX ESS statistics |
| D7 | **Pumped-storage duration and efficiency** assumed (6 h, 75%) | Storage arbitrage | Minor–Material | KHNP plant data |
| D8 | **Onshore wind bias.** ERA5 point profiles under-predict 2025 wind | 2035 onshore potential 10–12 TWh below the annual LP's | Material | site-level wind data; calibration on a different year (KPX regional wind only splits mainland/Jeju) |
| D9 | **One weather year** (2025) | Weather-year uncertainty unsampled | Material | more ERA5 years via Open-Meteo (free) or CDS |
| D10 | **Curtailment benchmark.** No verified 2025 national curtailment statistic in the project | Curtailment cannot be validated | Material | KPX output-control statistics |
| D11 | **Unit commitment / operating constraints** (nuclear inflexibility, coal policy caps, must-run CHP) not modelled | Likely understates curtailment and overstates flexibility | Material | MILP or ramping/minimum-load constraints; policy caps (seasonal coal limits) |
| D12 | **Fuel-cost conversion constants** (calorific values, efficiencies) are typical values, not verified statutory constants | Merit order robust; absolute operating cost uncertain | Minor | the Korean Energy Act calorific-value table; KPX settlement heat rates |
| D13 | **2035 programme items not unit-listed** (LNG additions, CHP, Yongin LNG, SMR, PHS/BESS sites) | 2035 siting of these items is undetermined | Material | the full 11th Basic Plan document (unit annex) and the 12th Plan |
| D14 | **2035 demand boundary.** The grid-demand / total-generation ratio held at the 2025 value (0.952) | About ±1–2% on 2035 load | Minor | plan consumption and loss forecasts |
| D15 | **Published PyPSA-Korea paper** (2025) full text inaccessible (HTTP 403) | Cannot compare configurations or validation metrics | Minor for the new model | legitimate access to the paper |
