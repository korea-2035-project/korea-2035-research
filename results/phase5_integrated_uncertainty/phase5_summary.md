# Phase 5: integrated technological and economic uncertainty

## Research objective
How sensitive is South Korea's ability to reach 30% renewable electricity generation by 2035 to uncertainty in:
- deployment timing;
- generation performance;
- electricity requirements;
- investment and financing costs?

And what extra capacity and investment would restore the target under adverse conditions?

## Methods
**Approach.** Scenario-based sensitivity analysis. It is not a probability forecast, and no probabilities are
assigned.

**Fixed portfolios.** Both are taken from the validated annual LP, which was re-solved read-only (code unchanged since
`94bffbe`):
- **Accelerated:** m\* = 1.3019144. It adds 49.5 GW solar, 15.9 GW onshore and 22.6 GW offshore, and gives
  207.45 TWh.
- **Government plan:** m = 1, giving 173.36 TWh.

**Generation accounting.** This is identical to the LP:
RE = H + Σ 8.76·CF·(K0 + Σ w·additions), with w = 1 for 2026–34, 0.5 for 2035 and 0 after 2035.

**Renewable share.** RE ÷ total generation, using the LP's generation-based denominator (691.5 TWh central). The
PyPSA grid-demand basis is not used.

**Costs.** Phase One CAPEX (2025 USD) and Phase Two real-rate capital recovery (CRF, 30 years) are reused. Annualised
values are never added to CAPEX.

**Restoration.** This is the minimum additional capacity, on top of the fixed (delayed) accelerated portfolio, that
closes the shortfall. The accelerated portfolio already uses its full construction limit (m\* × plan rates) in every
year, so restoration needs a higher limit m_r. Rules:
- additions start in 2027;
- offshore additions start in 2030 and are subject to the scenario's delay;
- variant R1 allows all technologies; variant R2 allows solar and onshore only.

The restoration calculation reproduces the LP's accounting outside the model. Its multipliers equal the unchanged
LP's own bisection to within 2×10⁻⁶ wherever the LP can represent the case.

## Scenario definitions

| ID | Delay | Capacity factors | Total generation (TWh) | Costs | Real rate |
|---|---|---|---|---|---|
| A Favourable | none | all ×1.1 | 656.9 (−5%) | IRENA −20% | 5% |
| B Central | none | central | 691.5 | IRENA 2025 | 8% |
| C Adverse technological | offshore +1 yr | wind ×0.9 | 726.1 (+5%) | IRENA 2025 | 8% |
| D Adverse economic | none | central | 691.5 | IRENA + Korean offshore (4,550 USD/kW) | 11% |
| E Combined adverse | offshore +1 yr | wind ×0.9 | 726.1 | IRENA + Korean offshore | 11% |

Central capacity factors: solar 0.150 and onshore 0.213 (KPX 2018–25 medians); offshore 0.30 (researcher
assumption).

## Main quantitative findings

### Integrated scenarios

| Scenario | RE (TWh) | Share (%) | Gap vs 30% (TWh) | Target | Gov plan, same assumptions (%) | Incremental CAPEX (USD bn) | + restoration (USD bn) | Incremental annualised (USD bn/yr) |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| A Favourable | 226.6 | 34.5 | +29.5 | yes | 28.8 | 21.3 | — | 1.39 |
| B Central | 207.45 | 30.0 | 0.0 | yes | 25.1 | 26.7 | — | 2.37 |
| C Adverse technological | 189.7 | 26.1 | −28.1 | **no** | 22.0 | 26.7 | +21.6 → 48.3 | 2.37 (4.29 incl. restoration) |
| D Adverse economic | 207.45 | 30.0 | 0.0 | yes | 25.1 | 35.2 | — | 4.04 |
| E Combined adverse | 189.7 | 26.1 | −28.1 | **no** | 22.0 | 35.2 | +27.4 → 62.6 | 4.04 (7.20 incl. restoration) |

**Delayed offshore investment is deferred, not saved.** In C and E, 3.7 GW of offshore wind is commissioned after
2035. Its CAPEX (USD 10.9 bn at IRENA costs, 17.0 bn at Korean costs) is still spent; it simply delivers no 2035
generation.

### Single-factor sensitivities (accelerated portfolio; change in 2035 share)

| Factor | Share (%) | Δ (pp) |
|---|---:|---:|
| Offshore +1 yr / +2 yr | 28.6 / 27.2 | −1.4 / −2.8 |
| All technologies +1 yr | 27.9 | −2.1 |
| Only the verified 5.0 GW of new offshore delivered (hypothetical evidence bound) | 24.0 | −6.0 |
| Solar / onshore / offshore CF −10% | 28.5 / 29.5 / 29.2 | −1.5 / −0.5 / −0.8 |
| Wind CF −10% / all VRE CF −10% / +10% | 28.7 / 27.2 / 32.8 | −1.3 / −2.8 / +2.8 |
| CF at documented low / high | 26.4 / 34.6 | −3.6 / +4.6 |
| Total generation −5% / +5% | 31.6 / 28.6 | +1.6 / −1.4 |
| 10th Plan (659.7) / stress case (718.4 TWh) | 31.4 / 28.9 | +1.4 / −1.1 |

### Economic sensitivities (incremental, 2025 USD)
- **Installed costs:**
  - ±20% gives USD 21.3–32.0 bn;
  - the Korean offshore benchmark gives USD 35.2 bn (+32%), more than the +20% case (+20%);
  - offshore's share of accelerated CAPEX rises from 58% to 68%.
- **Financing:** going from 5% to 11% real raises incremental annualised recovery by 77% (central: USD 1.73 →
  3.07 bn/yr).

### Restoration (Scenario C; full table in `target_restoration_analysis.csv`)

| Variant | Additional capacity (GW) | Required limit m_r (vs m\* 1.30) | CAPEX, IRENA (USD bn) | CAPEX, Korean offshore (USD bn) | Peak solar build (GW/yr) |
|---|---|---:|---:|---:|---:|
| R1 all technologies | 10.2 solar + 4.6 onshore + 3.6 offshore = 18.3 | 1.61 (+23%) | 21.6 | 27.4 | 7.6 |
| R2 no new offshore | 11.1 solar + 8.9 onshore = 20.0 | 1.64 (+26%) | 16.1 | 16.1 | 7.8 |

**Other restoration cases:**
- a one-year offshore delay alone needs about 6.0 GW and USD 7.1 bn (m_r 1.40);
- a 5% demand increase needs about 6.2 GW and USD 8.4 bn.

**Restoration is infeasible under the accelerated construction limits in every adverse case.** It requires limits
1.34–1.77 × plan rates. For comparison:
- the peak solar build would be 6.3–8.4 GW/yr, against a historical peak of 3.9 GW/yr;
- offshore build would reach up to 5.2 GW/yr, against a historical peak of 0.1 GW/yr;
- all restoration capacity is unidentified;
- in R1, the offshore element has no verified projects.

## Uncertainty attribution (Scenario C)

| Factor (alone) | Δ share (pp) |
|---|---:|
| Offshore +1 yr | −1.42 |
| Wind CF −10% | −1.29 |
| Total generation +5% | −1.43 |
| Sum of single factors | −4.14 |
| **Combined (computed jointly)** | **−3.87** |
| Interaction | +0.26 |

The effects are not additive, for two reasons:
- delayed offshore capacity at a lower CF loses less generation;
- a larger denominator reduces each TWh's share effect.

The combined loss is therefore not attributed to any single factor.

## Integrated uncertainty interpretation

**Conditions under which the target is achieved:**
- the accelerated build is commissioned on schedule (construction limits 30% above plan rates, including 22.6 GW of
  new offshore wind);
- capacity factors are at or above central values;
- total generation is at or below 691.5 TWh.

**Higher costs or financing rates (D) do not prevent the target** in these fixed-capacity scenarios. They raise the
investment and annual capital burden (to USD 35.2 bn; 4.0 bn/yr). Whether that burden is financeable is a separate
question (Phase Two).

**Conditions under which the target fails:** any one of the following, applied to a portfolio that has no margin:
- any commissioning delay to 2034–35 vintages;
- any VRE CF shortfall;
- any increase in total generation.

The largest single modelled reduction among the standard sensitivities comes from a two-year offshore delay
(−2.8 pp), closely followed by a uniform 10% CF shortfall (−2.8 pp). The hypothetical evidence-limited offshore case
(−6.0 pp) is the largest of all.

**Risk versus uncertainty.** The quantified factors are uncertainties without empirical probability distributions.
Policy, permitting, investor appetite, revenue certainty (the RPS transition), grid connection, supply chains and
sites are unquantified. Phase Two evidence suggests these mostly act through delay and non-delivery, the very channels
that produce the largest losses here.

## Main limitations
1. **Model type.** The annual energy-balance model has no hourly dispatch, transmission congestion, storage operation
   or explicit curtailment. CF reductions are not curtailment estimates. The unvalidated PyPSA-Korea results are not
   used as grid evidence.
2. **Ranges.** ±10% CF, ±5% generation and ±20% costs are illustrative. The bands are not confidence or prediction
   intervals, and the scenario combinations are not equally likely.
3. **Fixed portfolios.** Delay cases are not re-optimised. Restoration is computed outside the LP but is validated
   against it.
4. **Restoration timing and costs.**
   - Restoration additions start in 2027 and assume no cost escalation from faster building.
   - No supply-chain or permitting constraints are applied beyond the multiplier.
   - Restoration capacity is entirely unidentified.
5. **Fixed non-VRE output.** H (hydro, bio, marine) is held constant.
6. **Favourable CFs.** The favourable case puts solar and onshore CFs above Korea's 2018–25 observed maxima.
7. **Investment scope.** Generation capital only: no grid, storage or O&M.

## Implications for the central research question
- **The target has no margin of safety.** In the model, 30% is reached only at the edge of the accelerated
  construction envelope.
- **Plausible adverse outcomes miss the target.** Each moderate adverse outcome removes 0.5–2.8 percentage points,
  and the combined adverse case gives 26.1%.
- **Restoring it is affordable but not buildable within the limits.** It would add USD 16–27 bn but would require
  building 23–36% faster than the already-accelerated limits.
- **Higher costs alone do not cause a miss.** They increase the burden (USD 35 bn; up to 4.0 bn/yr), but the target
  fails on delivery and performance, not on cost.

## Draft for Section 3.6: How robust is the 2035 target to technological and economic uncertainty? (≈180 words)

The accelerated pathway reaches 30% with no generation margin, so its outcome is sensitive to assumptions that shift
2035 output. In scenario-based sensitivities, a one-year offshore wind delay lowers the 2035 renewable share to 28.6%,
a 10% shortfall in wind capacity factors to 28.7%, and a 5% higher generation requirement to 28.6%. Combined, these
adverse technological conditions give 26.1%, a 28 TWh shortfall. Favourable conditions raise the share to 34.5%.
Higher costs do not change generation, but they raise the additional investment from US$26.7 billion to US$35.2
billion using Korean offshore costs. At an 11% real discount rate, the annual capital charge rises to US$4.0 billion.
Restoring 30% under the adverse technological case would require roughly 18–20 GW of further capacity and US$16–27
billion of extra investment. It would also require construction rates 23–26% above the already-accelerated limits,
including solar installation at about twice Korea's historical peak. The target is therefore achievable under central
assumptions, but these ranges illustrate sensitivity, not probability: modest delays or underperformance would leave
it unmet unless construction capacity expands well beyond current plans.
