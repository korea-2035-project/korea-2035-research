# Time-series diagnostic plan (Phase 3A)

_Methodological assessment only. The statistics below come from `scripts/phase3a_assessment.py` and are
diagnostics used to judge suitability. No 2035 forecast has been produced._

The diagnostic tables are in `results/phase3a/diagnostics/`:

| File | Contents |
|---|---|
| `observation_counts.csv` | Observations per series |
| `unit_root_tests.csv` | ADF and KPSS per series and transformation |
| `residual_autocorrelation.csv` | Durbin–Watson, autocorrelation and Ljung–Box per series |
| `trend_autocorrelation_investigation.csv` | Alternative specifications for the renewable share |
| `structural_break_screen.csv` | Chow and CUSUM screens at candidate policy years |
| `growth_form_fit.csv` | In-sample comparison of linear, exponential and logistic growth |
| `deployment_rate_descriptives.csv` | Annual additions by technology and window |

## 1. Available observations

| Series | Years | n | Notes |
|---|---|---|---|
| Total generation (Ember) | 2000–2025 | 26 | Ember "demand" is identical to generation every year (net imports are 0), so it is not an independent series |
| Renewable share, renewable generation | 2000–2025 | 26 | The share is a ratio of two Ember series |
| Solar, hydro and bioenergy generation | 2000–2025 | 26 | — |
| Wind generation | 2000–2025 | 26 | Onshore and offshore are not split |
| Solar, wind and onshore capacity (IRENA, end of year) | 2000–2025 | 26 | — |
| Offshore wind capacity | 2012–2025 | 14 | A step series from 5 to 246 MW |
| Annual additions | 2001–2025 | 25 | First differences of capacity, net of retirements |
| Solar and wind capacity factors | 2001–2025 | 25 | Derived (generation ÷ average capacity), so not independent |

Only 14 observations (2012–2025) fall in the post-RPS regime. All data are **annual**: there is no
seasonality, no monthly or hourly information, and no observation frequency higher than one per year.

## 2. Trends and structural change

- **Regime change.** Every renewable series changes regime around **2012** (RPS) and again around **2017** (RE3020).
  - Chow screens reject a single linear trend at both dates (`structural_break_screen.csv`).
  - Example: solar capacity rose by 0.07 GW/yr before 2012 and by 2.34 GW/yr after.
  - The Chow p-values overstate the evidence because the residuals are serially correlated. The breaks are
    therefore treated as **documented candidates**, not estimated break dates.
- **Total generation has decelerated.** Its trend fell from about 20 TWh/yr before 2012 to about 2 TWh/yr from 2022.
  Linear extrapolation of the full sample would therefore overstate the 2035 denominator.
- **Wind capacity factor has declined** since about 2012. Solar CF is roughly flat at 15–18%.
- **Hydro is stationary around its mean** and shows no trend (ADF rejects on differences; KPSS does not reject).

## 3. Stationarity and serial correlation

**Unit roots (`unit_root_tests.csv`).**
- Levels and logs of generation and capacity are non-stationary: ADF does not reject and KPSS rejects.
- First differences or log-differences are stationary or inconclusive.
- Exceptions: hydro, which is stationary, and the CF series, which are stationary in differences.
- With n ≤ 26 both tests have **low power**, and KPSS p-values are bounded. Readings are guides, not proofs.

**Why the Phase 1 trend regression has Durbin–Watson = 0.09** (`trend_autocorrelation_investigation.csv`):

| Specification for the renewable share | DW | ACF(1) | Ljung–Box p (lag 1) |
|---|---|---|---|
| Linear trend 2000–2025 | 0.09 | 0.95 | <0.001 |
| Quadratic trend | 0.67 | 0.63 | 0.003 |
| Broken trend at 2012 | 0.63 | 0.68 | <0.001 |
| Log-linear trend | 0.33 | 0.82 | <0.001 |
| First difference with a constant | 0.60 | 0.67 | 0.002 |
| **First difference with a post-2012 regime term** | **1.39** | **0.17** | **0.43** |

The autocorrelation is a symptom of a **growth-rate regime change**, not of a missing smooth trend.

The share behaves like an integrated process whose drift changed at about 2012. Any statistical path should
therefore:
- be modelled in **first differences**;
- use a **regime-specific drift**;
- choose the start year (2012 or 2017) as a documented sensitivity.

Level regressions on time must not be used for inference.

## 4. Transformations required

| Series | Transformation for modelling |
|---|---|
| Total generation | First differences (Δ) |
| Solar capacity and generation | Δlog in the early years; Δ in levels after 2017 (log growth decays as the base grows) |
| Wind (onshore) capacity | Δlog or Δ |
| Hydro | Levels (mean-reverting) |
| Bioenergy | Δlog |
| Capacity factors | Levels or Δ; ranges taken from 2018–2025 |
| Renewable share | Not modelled directly. It is derived from modelled generation and the denominator, so it is never extrapolated as its own series |

## 5. Candidate specifications, simplest first

1. **TS-1, naive / random walk with drift.** This is the benchmark for every comparison and the MASE denominator.
2. **TS-3, regime-aware drift on differences.** The drift is estimated from 2013–2025 (or 2018–2025).
   Prediction intervals come from the variance of the differences, widened for estimation error.
3. **TS-4, damped trend (ETS A,Ad,N).** Damping prevents explosive extrapolation over 10 years.
4. **TS-5, ARIMA(p,1,0) with p ≤ 1.** A variant only. The orders are not reliably identifiable from about
   25 differenced observations.
5. **TS-6, logistic diffusion.** It is used only with an **externally fixed ceiling** (technical potential or
   plan target) as a researcher scenario. In sample the logistic fits best (`growth_form_fit.csv`), but its
   ceiling is an extrapolation of a still-growing series and is not reported.

**Rejected:**
- full-sample deterministic trends (TS-2);
- VAR/VECM and cointegration systems (TS-7);
- any statistical model of offshore wind (TS-8): 14 lumpy observations driven by individual projects.
  Offshore enters only through the project pipeline.

## 6. Out-of-sample validation

- **Method:** rolling-origin, expanding-window evaluation (TS-9).
- **Origins:** 2015–2020.
- **Horizons:** 1–5 years.
- **Metrics:** MAE and MASE against TS-1, plus the coverage of the 80% and 95% intervals.

With origins from 2015 the five-year horizon ends in 2025, so every evaluation is within the observed sample.
The design already works on history: see `cf_vs_regression_backtest.csv` for the accounting step.

A method is retained only if:
- its MASE is below 1 at horizons 3–5;
- its intervals are not systematically under-covered.

**Limit.** A 10-year horizon (2025 to 2035) cannot be validated directly. Even the longest test horizon is half
the projection horizon. Statistical paths are therefore only **historical-continuation references**, never
predictions of 2035.

## 7. What the time-series layer contributes

It supplies three things:
- a **historical-continuation path** for total generation and for solar and onshore wind deployment, as a
  reference scenario and a benchmark;
- the **empirical deployment envelopes** used in Model B;
- **uncertainty bands** for the denominator path, to set against the government projection.

It does **not** forecast offshore wind, project commissioning or the renewable share directly.
