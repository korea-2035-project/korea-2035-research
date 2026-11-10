# Regression equations and results

_Integrated assessment, generated from validated Phase 1-3B data and archived evidence; code base revision b2bbfb655ad25c40d84ab013274e30dfdbf182e2+dirty. Official/KPX and Ember accounting are kept separate. Projections are conditional counterfactuals or optimisation results under stated assumptions, not forecasts. No probabilities are assigned to commissioning._

Equation (1): `ΔR_t = α_R + β_R·P_t + ε_t`; Equation (8): `ΔE_t = α_E + β_E·P_t + ν_t`; P_t = 1 from the regime start year. OLS with HAC (Newey-West, 1 lag) standard errors; counterfactual `X_2035 = X_2025 + 10·ĝ` with model-consistent interval `Var = σ²_post·h + h²·σ²_post/n_post` (h = 10; unvalidated beyond the 5-year backtests of Phase 3B).

| series | basis | regime_start | n_obs | n_post | alpha_twh | beta_twh | beta_se_hac | beta_p_hac | g_hat_twh_per_yr | g_ci95_low | g_ci95_high | durbin_watson | ljung_box_p_lag1 | counterfactual_2035 | counterfactual_pi95_low | counterfactual_pi95_high |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| renewable_generation | Ember | 2013 | 25 | 13 | 0.338 | 4.083 | 0.791 | 0.000 | 4.421 | 2.985 | 5.857 | 1.233 | 0.211 | 109.841 | 89.728 | 129.953 |
| renewable_generation | Ember | 2018 | 25 | 8 | 1.072 | 4.342 | 0.932 | 0.000 | 5.413 | 3.787 | 7.039 | 1.232 | 0.400 | 119.766 | 95.385 | 144.148 |
| renewable_generation | KPX strict (official) | 2001 | 7 | 7 | n/a | n/a | n/a | n/a | 5.258 | 3.307 | 7.209 | n/a | n/a | 109.871 | 89.494 | 130.247 |
| total_generation | KPX utilities (official) | 2013 | 25 | 13 | 20.484 | -13.861 | 3.378 | 0.000 | 6.622 | 1.057 | 12.187 | 2.240 | 0.481 | 659.795 | 569.471 | 750.120 |
| total_generation | KPX utilities (official) | 2018 | 25 | 8 | 17.150 | -12.107 | 4.819 | 0.012 | 5.043 | -3.216 | 13.303 | 1.935 | 0.894 | 644.004 | 515.363 | 772.645 |
| total_generation | Ember | 2013 | 25 | 13 | 20.063 | -12.630 | 3.440 | 0.000 | 7.433 | 1.880 | 12.987 | 2.192 | 0.564 | 702.168 | 612.921 | 791.415 |

Notes: the official KPX strict-renewables series (2018-2025, n = 7 differences) supports only a descriptive mean; Phase 3A-rejected specifications (full-sample trends, capacity-to-generation regressions, VAR/cointegration) are not estimated. Ember regime estimates equal the Phase 3B M2/M3 drifts.

Joint uncertainty (Ember, paired differences 2013-2025):

| basis | regime_start | n_pairs | corr_dR_dE | R_2035_trend_twh | E_2035_trend_twh | Q2_twh | var_R | var_E | cov_RE | var_Q2 | Q2_pi95_low | Q2_pi95_high | independence_var_Q2 | note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Ember (paired post-regime differences) | 2013 | 13 | 0.273 | 109.841 | 702.168 | 100.810 | 105.302 | 2,073.431 | 127.414 | 215.462 | 72.040 | 129.579 | 291.911 | joint uncertainty from paired differences; 10-yr horizon unvalidated |