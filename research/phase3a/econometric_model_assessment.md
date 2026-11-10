# Econometric model assessment (Phase 3A)

_Assessment only. No final regressions have been estimated. The diagnostic backtests below compare methods on
the historical sample; they are not used for inference about 2035. **No causal claims are made.**_

## 1. Data constraints that bind every specification

- **Sample size.** n ≤ 26 annual observations, of which 13–14 fall in the current policy regime.
- **Non-stationarity.** Generation and capacity are trending I(1)-like series, so regressions in levels risk
  spurious fit.
- **Structural breaks.** Breaks around 2012 and 2017 coincide with policy changes, cost declines and market
  growth. They cannot be separated.
- **Missing controls:**
  - weather (irradiance, wind speed);
  - curtailment by year;
  - self-consumption;
  - prices, GDP and electrification;
  - cost and auction data.
- **Scope mismatch.** Ember generation (all producers) is divided by IRENA capacity (on-grid and off-grid), so
  the derived capacity factors carry the definitional discrepancy.
- **Derived variables.** Capacity factors, additions and the renewable share are functions of other variables.
  Regressing one on its own components is mechanically biased.

## 2. Relationships assessed

### 2.1 Installed capacity → generation (solar, wind)

**Question:** does a regression add information beyond capacity-factor accounting,
`G = 8.76 × CF × K̄`, where K̄ is the mean of start- and end-of-year capacity?

**Diagnostic** (`cf_vs_regression_backtest_summary.csv`): rolling-origin, one-step-ahead predictions over
2016–2025, each conditional on the observed K̄ of the target year.

| Technology | CF identity (3-year mean CF) MAE | OLS G~K̄ MAE | Log-log MAE | Naive MAE |
|---|---|---|---|---|
| Solar | 1.15 TWh (4.8%) | 1.08 TWh (4.0%) | 1.39 TWh | 3.36 TWh |
| Wind | 0.21 TWh (7.1%) | 0.22 TWh (7.1%) | 0.22 TWh | 0.25 TWh |

**Finding:** the regression is **not materially better** than the accounting identity. The 0.07 TWh solar
difference is within one year's weather noise.

The regression also adds risks:
- spurious trend correlation;
- an intercept with no physical meaning;
- slope instability across regimes.

**Decision:**
- **EC-1, accept.** The CF identity, with CF bounded by observed 2018–2025 values.
- **EC-2, reject.** Capacity→generation regressions.

### 2.2 Annual additions → subsequent generation (distributed lag)

The effect is mechanical: capacity commissioned during year *t* produces only part of a year's output in *t*.
Average capacity K̄ captures it exactly. Estimating lag coefficients from about 25 observations would not
identify the shape of the lags.

**Decision:** EC-4 is rejected. It is replaced by a documented **availability factor** `a_t` in the generation
accounting: 0.5 for mid-year commissioning, with a 0–1 sensitivity.

### 2.3 Capacity utilisation and commissioning timing

- **Solar CF** is roughly flat (15–18%).
- **Wind CF declines after 2012.** The possible causes cannot be separated without controls:
  - siting of newer farms;
  - curtailment;
  - offshore projects starting part-way through the year;
  - weather;
  - scope.

**Decision:** EC-3 (CF variation with controls) is **deferred** until there are:
- annual irradiance and wind indices;
- curtailment by year;
- the onshore/offshore generation split.

Until then CF enters as an **empirical range** (2018–2025 min/median/max), not an estimated function.

### 2.4 Technology deployment and generation growth

- **Policy-regime effects (EC-5): rejected as a causal analysis.** This is a single country, policy changes
  coincide with global cost declines, and there is no counterfactual. Breaks are reported descriptively only.
- **Technology panel (EC-6): rejected.** There are 3–5 heterogeneous technologies with unbalanced histories
  (offshore has 14 years).
- **Demand model (EC-7): deferred.** There are no demand drivers in the repository. Demand enters as a
  government projection plus scenario variation.

## 3. Risks of spurious regression

- Every level-on-level regression of two trending series (capacity–generation, share–time) shows residual
  autocorrelation with Durbin–Watson below 0.7.
- Cointegration tests (Engle–Granger, Johansen) have very low power at n = 26 with breaks. They are not a
  reliable route to valid level regressions.
- If any regression is reported for description, it must:
  - be in differences;
  - use HAC (Newey–West) standard errors with a small lag;
  - be estimated on the post-break window;
  - be labelled descriptive.

## 4. Recommended specification by technology

| Technology | Recommended approach | Regression? |
|---|---|---|
| Solar | Accounting identity with an empirical CF range | No; the identity is equivalent and safer |
| Onshore wind | Accounting identity; CF range from total wind 2018–2025, flagged as including offshore | No |
| Offshore wind | Accounting identity with an **external** CF assumption (the observed national wind CF is mostly onshore) | No (no data) |
| Hydro | Mean of the generation levels plus their observed range (stationary) | No |
| Bioenergy | Recent level plus observed range; feedstock limit as a scenario | No |
| Total generation (denominator) | Government projection, with TS-3 and TS-4 as historical-continuation sensitivities | No (EC-7 deferred) |

## 5. Conclusion

The data support **accounting relationships with empirically bounded parameters**, not estimated behavioural
relationships.

Where a regression would only reproduce an identity, it adds no information and introduces spurious-regression
risk. It is therefore rejected.

Where a regression would be informative (CF drivers, demand), the controls are missing, so it is deferred.

**No specification in this repository supports causal identification.**
