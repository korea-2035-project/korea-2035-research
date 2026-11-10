# Phase 3 integrated research design (Phase 3A recommendation)

**Research question.** Can South Korea reach **30% renewable electricity generation by 2035**?

**Status.** This is a methodological design. No final forecasts, regressions, optimisation runs or Monte Carlo
simulations have been performed. It is based on:
- `phase3_data_inventory.csv` (62 rows, of which 12 record required data that are absent);
- `phase3_method_suitability_matrix.csv` (26 methods);
- the diagnostics in `results/phase3a/diagnostics/`.

## 1. Answer architecture

The 2035 test is a **TWh balance**:

renewable generation in 2035 (numerator) **≥** 30% × total generation in 2035 (denominator)

The four method families each supply one part of that balance. None is asked to do what the data cannot support.

```
 Phase 1 history (annual 2000-2025)        Phase 2B project evidence (2026-11-2b)
          |                                            |
   [Time series] TS-1/3/4/9                    capacity layers by evidence basis
   - denominator continuation paths            - verified operational K0
   - deployment envelopes e1/e2 (Model B)       - conditional pipeline P^b
          |                                            |
   [Econometric layer] EC-1 accounting identity: G = 8.76 x CF x K-avg
   - CF ranges from 2018-2025 (already net of curtailment)
   - regressions rejected: no information beyond the identity (backtest)
          |                                            |
          +--------------->  [Optimisation] shared core  <-------------+
                             min shortfall s (TWh), then (D only) cost
                 A: physical bounds | B: deployment envelopes | C: pipeline | D: cost+grid (deferred)
                                         |
                             outputs: target_achieved, s* (TWh, pp),
                             required acceleration, binding constraints
                                         |
                    [Uncertainty] scenario matrix + tornado + limited Monte Carlo (CF only)
                    commissioning = evidence-basis switching, never probabilities
```

**How the methods triangulate:**
1. **Model C** (documented pipeline) gives the **evidence-constrained answer**: the shortfall that remains if
   only the evidenced projects, plus an explicit small-scale solar scenario, are built.
2. **Model B** answers how much **faster than history** deployment must be to close that shortfall, expressed as
   the acceleration multiple *m*.
3. **Model A** checks whether 30% is **physically attainable** at all within documented resource bounds.
4. **The time-series layer** shows where the **historical-continuation** path lands. It is a benchmark that
   frames the realism of *m*, not a forecast.
5. **The uncertainty layer** shows which assumptions decide the verdict: denominator, CF, evidence basis,
   definitions.

**The conclusion is stated per scenario cell.** For example: "Under primary-verified pipeline evidence and the
Basic Plan demand path, the 2035 shortfall is X TWh (Y pp); closing it needs solar additions m times the
2018–2025 median." It is not stated as a single probability.

## 2. Decisions (summary of the matrix)

| Decision | Methods |
|---|---|
| **Accept** (supported by the data) | TS-1 naive/drift benchmark; TS-9 rolling-origin validation; EC-1 CF accounting identity; OP-B historically constrained envelopes; OP-X shortfall formulation with lexicographic objective; UN-1 scenario matrix; UN-2 tornado; UN-5 definitional sensitivity |
| **Accept with modifications** (partially supported) | TS-3 regime-aware drift on differences (post-2012/2017 window, wide intervals); TS-4 damped trend; TS-5 ARIMA(≤1,1,0) as a benchmark only; TS-6 logistic diffusion **only with an external ceiling**; OP-A technical benchmark (needs documented potential bounds); OP-C pipeline model (tracker, press and award MW only as labelled sensitivity bounds); UN-3 Monte Carlo restricted to CF bootstrap and definitional gaps |
| **Defer** (need additional data) | EC-3 CF-driver model (weather, curtailment, wind split); EC-7 demand econometrics (GDP, prices); OP-D cost- and grid-constrained model (Korean costs, WACC, grid capacities, hourly profiles and load) |
| **Reject** (not supported) | TS-2 full-sample deterministic trends (DW 0.09, regime breaks); TS-7 VAR/VECM/cointegration (n = 26); TS-8 offshore statistical forecasting (14 lumpy obs); EC-2 capacity→generation regression (no gain over the identity); EC-4 distributed lags; EC-5 causal policy effects; EC-6 technology panel; UN-4 probabilistic commissioning |

## 3. Key diagnostic findings behind the decisions

- **Regime change, not a bad trend.** The renewable share is integrated with a drift that changed around 2012.
  - Only a first-difference model with a regime term removes the residual autocorrelation
    (DW 1.39, Ljung–Box p = 0.43, against DW 0.09 for the linear trend).
  - Total generation growth has slowed sharply (about 20 TWh/yr before 2012, about 2 TWh/yr since 2022).
- **The identity is enough.** For solar and wind, capacity-factor accounting predicts historical generation as
  well as a regression on the backtest (solar MAE 1.15 vs 1.08 TWh; wind 0.21 vs 0.22 TWh). The regression adds
  no information and carries spurious-regression risk.
- **Deployment benchmarks for the Model B scenarios:**
  - solar: 3.15 GW/yr median (2018–2025), 3.91 GW/yr maximum (2020);
  - onshore wind: about 0.13 GW/yr median, 0.23 GW/yr maximum;
  - offshore additions are project-lumped (coefficient of variation 1.65), so offshore must come from the pipeline.
- **Ember "demand" is identical to generation.** It is not an independent variable.
- **Solar capacity shape.** The logistic form fits best in sample, but its ceiling is an extrapolation and must
  be fixed externally.

## 4. Statistical definitions (fixed before modelling)

- **Primary basis:**
  - numerator: Ember renewables (solar, wind, hydro excluding pumped storage, bioenergy, other renewables);
  - denominator: Ember total generation.
- **Alternative cases (UN-5):**
  - the Korean official 신재생 / 재생에너지 definitions, which treat fuel cells, IGCC and non-renewable waste
    differently;
  - KPX totals;
  - the IRENA-vs-KEA solar base;
  - the IRENA-vs-named offshore base.
- **The 11th Basic Plan demand path** must be put on the same basis as the numerator (plan 2023 = 588 TWh;
  Ember 2023 = 621 TWh). The 2035 value is an interpolation between the 2030 and 2038 plan points.

## 5. Minimum additional data, by method

| Method | Minimum additional data |
|---|---|
| OP-A (physical bounds) | Published technical potential for solar, onshore and offshore wind in Korea |
| OP-C offshore generation | Offshore CF: KPX by-plant generation for existing offshore farms, or a documented literature range |
| OP-D | Korean capex/O&M (or a calibrated DEA/IEA series), WACC, validated regional grid capacities, hourly load and solar/wind profiles (PyPSA-KR ERA5 workflow) |
| EC-3 | Annual irradiance and wind indices, curtailment by year, onshore/offshore generation split |
| EC-7 | GDP, electricity prices, sectoral consumption |
| UN-5 (solar case) | KEA Table 2 (manual download) and the KEA 2025 statistics (published December 2026) |
| UN-4 (if ever) | A reference class of completed projects with milestone histories |

## 6. What Phase 3B would run (only after approval)

1. **Fix the definitions and denominator basis** (section 4).
2. **Source the Model A physical bounds and the offshore CF.** Undocumented bounds are tagged `assumption_scenario`.
3. **Time-series layer.** Fit TS-1/3/4 to the denominator and to solar and onshore deployment, validated by
   rolling-origin (TS-9). Paths are produced only as continuation benchmarks.
4. **Optimisation.** Run Models A, B and C on the shared core and report:
   - `target_achieved`;
   - the shortfall in TWh and pp;
   - the required acceleration;
   - nesting checks only where they hold.
5. **Uncertainty.** Scenario matrix, tornado, and CF bootstrap within each cell.
6. **Model D** only once the deferred data exist. Until then grid risk enters as incremental-curtailment scenarios.

## 7. Safeguards carried forward

- Early-stage permits, tracker statuses and auction awards are never treated as guaranteed commissioning.
- No commissioning probabilities.
- No causal claims.
- Curtailment is never applied twice.
- End-of-year and average capacity are kept separate.
- A positive shortfall is reported as "target not achieved under these assumptions", whatever the solver status.
