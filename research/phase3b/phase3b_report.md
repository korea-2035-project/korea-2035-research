# Phase 3B — historical and statistical analysis

_Generated from Phase 1 validated data and Phase 2B/3B evidence; commit 52b1565d87cd2eb063b87dacebef17526d555bdc+dirty. Only Phase 3A-approved methods are used. Projections are **historical-trend counterfactuals**, not predictions; they exclude future project commitments and policy effects. No optimisation or Monte Carlo has been run. Historical models alone do not determine whether Korea will reach 30%._

## Reference year 2025 (verified against Phase 1)

- Total generation 627.835 TWh; renewable generation 65.634 TWh; share 10.454% (Ember; Phase 1).
- Open data issues carried unmodified: the Ember 2025 solar observation (generation +1.1% vs capacity +13.7%) and Ember bioenergy 33–54% above KPX (2018–2025).

## 1. Which historical growth patterns are supported?

- Renewable generation grew 57.5 TWh over 2012–2025 (4.42 TWh/yr) and 5.41 TWh/yr over 2017–2025; solar supplied 69.6% and bioenergy 24.7% of the 2017–2025 increase; wind only 3.5%.
- The share rose 8.92 pp over 2012–2025: renewable growth contributed 9.86 pp and growth of total generation subtracted 0.95 pp.
- Renewable generation was flat in 2025 (65.71 → 65.63 TWh), driven by the flagged solar observation.
- Growth is regime-dependent (breaks around 2012 and 2017, Phase 3A); full-sample linear trends are not used.

## 2. Which time-series benchmarks perform best?

Rolling-origin, expanding-window evaluation on common origins 2017–2020, horizons 1–5 (no data after the origin enter any fit). Relative MAE vs naive persistence (M0) at horizons 3–5:

| model | renewable_generation_twh | total_generation_twh |
|---|---|---|
| M0 | 1.00 | 1.00 |
| M1 | 0.78 | 0.88 |
| M2 | 0.46 | 0.43 |
| M4 | 0.29 | 0.50 |
| M5 | 0.35 | 0.84 |

Joint judgement (accuracy, residual diagnostics, stability, interval coverage, plausibility):

| series | model | use_in_counterfactual | reasons |
|---|---|---|---|
| renewable_generation_twh | M0 | benchmark | naive persistence benchmark |
| renewable_generation_twh | M1 | admitted with restrictions | MAE 0.78x M0 at h3-5; 95% PI coverage 0%, 80% 0%; residual Ljung-Box p(lag1)=0.00; residual autocorrelation remains; intervals under-cover |
| renewable_generation_twh | M2 | admitted with restrictions | MAE 0.46x M0 at h3-5; 95% PI coverage 20%, 80% 5%; residual Ljung-Box p(lag1)=0.28; intervals under-cover |
| renewable_generation_twh | M3 | sensitivity only (short horizons, 2 origins) | 95% PI coverage 33%, 80% 33%; residual Ljung-Box p(lag1)=0.77 |
| renewable_generation_twh | M4 | admitted | MAE 0.29x M0 at h3-5; 95% PI coverage 75%, 80% 60%; residual Ljung-Box p(lag1)=0.87 |
| renewable_generation_twh | M5 | benchmark only (Phase 3A TS-5) | MAE 0.35x M0 at h3-5; 95% PI coverage 70%, 80% 35%; residual Ljung-Box p(lag1)=0.24 |
| total_generation_twh | M0 | benchmark | naive persistence benchmark |
| total_generation_twh | M1 | admitted with restrictions | MAE 0.88x M0 at h3-5; 95% PI coverage 70%, 80% 35%; residual Ljung-Box p(lag1)=0.26; intervals under-cover |
| total_generation_twh | M2 | admitted with restrictions | MAE 0.43x M0 at h3-5; 95% PI coverage 70%, 80% 50%; residual Ljung-Box p(lag1)=0.89; intervals under-cover |
| total_generation_twh | M3 | sensitivity only (short horizons, 2 origins) | 95% PI coverage 100%, 80% 100%; residual Ljung-Box p(lag1)=0.63 |
| total_generation_twh | M4 | admitted with restrictions | MAE 0.50x M0 at h3-5; 95% PI coverage 70%, 80% 50%; residual Ljung-Box p(lag1)=0.91; intervals under-cover |
| total_generation_twh | M5 | benchmark only (Phase 3A TS-5) | MAE 0.84x M0 at h3-5; 95% PI coverage 65%, 80% 40%; residual Ljung-Box p(lag1)=0.88 |

- **Renewable generation:** all models under-predicted after 2017 (acceleration); damped-trend ETS (M4) is the most accurate and best calibrated; post-2012 drift (M2) beats naive but its intervals under-cover (the growth rate itself rose).
- **Total generation:** post-2012 drift (M2) and damped ETS (M4) beat naive; the full-window drift (M1) does not at short horizons.
- Backtests cover horizons ≤5 years only; **10-year horizons cannot be validated** with this sample. 2035 intervals are model-consistent (analytic drift variance incl. drift-estimation error; state-space intervals for ETS) and are not extended from backtest errors.

## 3. What does continuation of historical growth imply for 2035?

- Renewable generation 2035 (historical-trend counterfactual): M2 109.8 TWh (95% 89.7–130.0); M4 80.7 TWh (38.8–122.5).
- Total generation 2035: M2 702.2 TWh, M4 680.2 TWh.
- Renewable share 2035 (M2, joint paired-difference uncertainty): 15.6% (95% 12.6–18.7%). For other models only component intervals are reported (joint uncertainty not supported).
- Shortfall to 30% (E-plan basis): 106.0 TWh (M2) to 135.2 TWh (M4). Continuation of historical growth falls well short.

## 4. How much renewable electricity is needed (consistent definitions)?

Denominators were reconciled (`denominator_definition_reconciliation.csv`). The 11th Basic Plan's annual 2035 total is **691.5 TWh** (KEEI compilation of MOTIE 2025, archived under Phase 3B); the Phase 3A value 681.3 TWh was a linear interpolation and is superseded. The plan's renewable column (재생e) excludes fuel cells/IGCC and clean hydrogen/ammonia and equals KPX strict renewables (2023: 49.4 TWh), on a KPX-utility total basis (2023: 588.0 vs KPX 586.9 TWh). Ember and plan figures are not equivalent.

| case | re_2025 | d_2035 | re_target_2035_twh | gap_vs_2025_baseline_twh | required_avg_annual_increase_twh | required_cagr_pct | required_share_pp_per_year | gap_vs_government_2035_projection_twh |
|---|---|---|---|---|---|---|---|---|
| E-plan | 65.63 | 719.46 | 215.84 | 150.20 | 15.02 | 12.64 | 1.95 | n/a |
| P-plan | 57.29 | 691.50 | 207.45 | 150.16 | 15.02 | 13.73 | 2.03 | 27.55 |
| P-plan-interp (superseded) | 57.29 | 681.29 | 204.39 | 147.10 | 14.71 | 13.56 | 2.03 | 30.49 |
| K-NR (Korean 신재생 numerator; sensitivity) | 68.12 | 691.50 | 207.45 | 139.33 | 13.93 | 11.78 | 1.85 | n/a |
| E-trend-M2 | 65.63 | 702.17 | 210.65 | 145.02 | 14.50 | 12.37 | 1.95 | n/a |
| E-trend-M4 | 65.63 | 680.20 | 204.06 | 138.43 | 13.84 | 12.01 | 1.95 | n/a |

- On the official basis (P-plan) 30% means 207.4 TWh: 150.2 TWh above 2025 (gap vs 2025 baseline) and 27.5 TWh above the government's own 2035 projection (179.9 TWh, 26.0%) — the gap vs government projection is reported separately.
- Required growth: about 15.0 TWh/yr (13.7% a year), vs the observed 5.4 TWh/yr in 2017–2025 (Ember basis).

## 5. What deployment acceleration is necessary? (illustrative, not optimised)

Existing end-2025 solar and wind capacity is credited at full-year CF; hydro, bioenergy and other renewables are held at 2025 output; new capacity is added uniformly 2026–2035 with 2035 additions at availability 0.5. Omitted: retirements (0), degradation, incremental curtailment, grid constraints, offshore-specific CF.

| mix | annual_additions_solar_gw | annual_additions_wind_gw | solar_ratio_vs_median_2018_2025 | solar_ratio_vs_peak_2018_2025 | wind_ratio_vs_median_2018_2025 | wind_ratio_vs_peak_2018_2025 |
|---|---|---|---|---|---|---|
| solar only | 9.83 | 0.00 | 3.12 | 2.52 | 0.00 | 0.00 |
| wind only | 0.00 | 7.95 | 0.00 | 0.00 | 45.60 | 33.57 |
| plan-proportional (11th Plan 2025->2036 GW increments) | 4.96 | 3.94 | 1.58 | 1.27 | 22.60 | 16.64 |
| historical 2018-2025 additions mix | 9.23 | 0.49 | 2.93 | 2.36 | 2.80 | 2.06 |

Historical benchmarks 2018–2025: solar median 3.15 GW/yr, max 5-yr sustained 3.17, peak 3.91 (2020); wind median 0.17, peak 0.24 GW/yr. Ratios compare required rates with these benchmarks; past maxima are **not** physical limits.

## 6. Which capacity-factor ranges are defensible?

- Solar effective CF (average capacity, 2018–2025): median 0.173, range 0.152–0.183; the low end is the flagged 2025 observation; excluding 2025: 0.170–0.183.
- Wind effective CF: median 0.213, range 0.178–0.230 (national, mostly onshore; declining) — not an offshore estimate.
- Year-end capacity understates CF (commissioning timing); KPX generation ÷ IRENA capacity is lower for solar (KPX coverage). Curtailment is already embedded; it must not be applied again. No regression was estimated (Phase 3A EC-2 rejected).

## 7. Which empirical parameters can pass to Phase 3C?

See `phase3c_empirical_inputs.csv`: verified 2025 capacity and generation, CF ranges (solar conditional on the 2025 flag), deployment benchmarks as scenario envelopes, the P-plan and E-plan denominators, and the government 2035 renewable projection (P-plan only). Not approved: offshore statistical forecasts, an estimated offshore CF (external source required), regression/lag coefficients, the superseded 681.3 TWh interpolation, probabilistic commissioning.

## 8. Remaining uncertainty and limitations

- 26 annual observations with regime changes; 10-year counterfactual horizons are unvalidated; renewable forecasts were biased low in backtests.
- Definitions: Ember vs KPX vs Korean 신재생; E-plan is an explicitly scaled scenario; KEA Table 2 / 2025 statistics outstanding.
- Open data issues: 2025 solar generation; bioenergy coverage; offshore base (IRENA vs named).
- The 691.5 TWh value is a secondary (KEEI) compilation of the plan's annual series; plan points 2023/2030/2038 are verified from the plan itself.
- Capacity illustrations omit retirements, degradation, incremental curtailment and grid constraints; the technology mix is not optimised (Phase 3C).