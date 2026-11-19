# Appendix C (proposed): Economic methods for Section 3.5

*Proposed appendix text for review. The essay has not been edited.*

> **Lettering.** In the essay this material belongs in **Appendix D, Economic Investment Calculations**; the essay's
> Appendix C is the optimisation model. The file name is kept for audit continuity.

## C.1 Scope and price basis
- **Price basis.** All costs are in constant 2025 US dollars. All discount rates are **real**. Korean won values use the
  OECD 2025 average of 1,422.44 KRW/USD, the rate used in the existing investment estimates.
- **Inherited inputs.** Capacity additions and the US$88.3bn, US$115.0bn, US$26.7bn and US$35.2bn investment estimates
  are taken unchanged from the existing analysis. No model, result or figure was recalibrated.

## C.2 Levelised cost of electricity

$$LCOE_i=\frac{CAPEX_i\times CRF(r,N_i)+FOM_i}{8.76\times CF_i}+VOM_i,\qquad CRF(r,N)=\frac{r(1+r)^N}{(1+r)^N-1}$$

Units: CAPEX in USD/kW, FOM in USD/kW-yr and VOM in USD/MWh; 8.76 converts kW-years to MWh.

| Input | Solar PV | Onshore wind | Offshore wind | Source |
|---|---:|---:|---:|---|
| CAPEX, international (USD/kW, 2025) | 667 | 976 | 2,931 | IRENA (2026), Fig. S1 |
| CAPEX, Korea-specific (USD/kW, 2025) | 896 | 1,837 | 4,462 | Moon, Baik and Park (2025), §3.4.3. **Corrected 2026-11:** LBNL's 2023 USD values were converted from Korean won at 1,218.36 KRW/USD (§3.4.10), so they are taken back to 2023 KRW (×1,218.36), raised to 2025 KRW with Korea CPI (122.9221/117.6354 = 1.0449), and converted at 1,422.44 KRW/USD: factor 0.8950. The earlier ×1.0566 US CPI-U method (values 1,058 / 2,169 / 5,267) is superseded; see `correction_2026-11/` |
| CAPEX, Korean offshore projects (USD/kW, 2025) | – | – | 4,550 | median of five projects (existing analysis) |
| FOM (USD/kW-yr, 2025) | 26.0 | 41.2 | 94.0 | Moon, Baik and Park (2025), Table 3, converted with the same corrected factor 0.8950 (used in every cost set, so global-cost results also change; superseded values 30.6 / 48.6 / 110.9) |
| VOM (USD/MWh) | 0 | 0 | 0 | none reported for these technologies (*ibid.*, Tables 3–4) |
| Capacity factor, central (low–high) | 0.150 (0.141–0.160) | 0.213 (0.174–0.229) | 0.30 (0.233–0.42) | annual model inputs (Table A1, B1.1–B1.3) |
| Economic asset life (years) | 30 | 30 | 30 (25 tested) | Moon, Baik and Park (2025), Table 2 |

- **FOM.** The Korea-specific FOM is applied to every cost set, because no IRENA O&M value was archived. This is stated
  wherever the international set is used.
- **Construction-period interest.** It is excluded from the base case and shown as a separate variant (×1.027, ×1.045
  and ×1.073), so that it is not double-counted with the discount rate.
- **Discount rates.** 5%, 8% and 11% real, with LBNL's documented 2.45% real WACC as a reference.
- **Validation.** With FOM = VOM = 0, the formula reproduces the earlier capital-recovery figures exactly. With LBNL's
  own inputs it reproduces their 2023 offshore LCOE (about 147 USD/MWh).

## C.3 Durations are kept separate
- **Economic asset life (N = 30 years).** Sets the cost-recovery period in the LCOE.
- **Revenue contract term (T = 20 years).** It applies to fixed-price contracts (KEA notices) and only splits revenue
  into a contract segment and a post-contract segment. It does **not** shorten the asset life.
- **Financing-tenor stress (capital recovered within 20 years).** Reported separately as the minimum revenue needed if
  lenders require repayment within the contract term (`recovery_period_stress.csv`). It raises required revenue by
  about 10–12%.

## C.4 Korean revenue: what each benchmark is
Auction ceilings, award averages, signed contracts, wholesale SMP and REC spot prices are recorded as separate
categories (`revenue_benchmarks.csv`). None is merged with another.

KEA fixed-price auctions take bids on an "SMP + 1 REC" basis. The 20-year contract price that a winner actually signs is
set by the formula in every 2023–2026 notice:

$$P_{contract}=SMP_{base}+\big[(bid+preference)-SMP_{base}\big]\times w,\qquad SMP_{base}=86{,}350\ \text{KRW/MWh}$$

- **REC weight *w*.** Set by Annex 2 of the RPS guideline in force on the auction notice date: MCEE notice 2025-3 for the
  30 March 2026 round. Its offshore provisions are identical to MOTIE 2025-79 and MCEE 2026-233.
  - **Offshore wind.** `w = distance composite + depth composite − 2.5`. Each composite rises from 2.5 by +0.4, +0.8 and
    +1.2 per 5 km beyond 5 km, or per 5 m beyond 20 m. So 2.5 is the minimum (≤5 km, ≤20 m); 30 km and 30 m gives 3.7;
    the theoretical limit is 4.9.
  - **Other technologies.** Coastal offshore 2.0, onshore 1.2, solar 0.8–1.2 by size.
- **Settlement.** The contract price is fixed in nominal terms, is not indexed, and runs for 20 years from COD. It is the
  total revenue per MWh:
  - the REC payment is `(P − monthly SMP)/w` per REC, floored at zero;
  - SMP settlement is capped at *P* for wind winners from 2023 (KEA FAQ Q12, Q21).
- **Contract adjustments not modelled.** The price can be cut for installation delays and is re-set if the weight changes
  at facility confirmation. Negative-SMP hours extend the term in regions under the renewable bidding system.
- **Consequence.** For a project whose weight is 2.5, a bid at the 2026 H1 ceiling of 171,229 KRW/MWh implies a contract
  price of 298,548 KRW/MWh. Higher-weight sites can exceed this. Comparing costs directly with the ceiling, as the earlier
  capital-only illustration did, therefore understates offshore revenue.

| Technology | Comparable revenue used | Evidence class |
|---|---|---|
| Solar PV | 2026 round-1 award average 146,920 KRW/MWh (w = 1.0; w = 0.8 tested) | official award average |
| Onshore wind | 2025 H2 ceiling 163,846 → contract ≤ 179,345 (w = 1.2) | **upper bound** (awards unpublished) |
| Offshore wind | 2026 H1 fixed-bottom ceiling 171,229 → contract 298,548 at w = 2.5 | **upper bound for w = 2.5 projects only** (awards unpublished; higher weights exceed it) |

- **Inferred lower case.** Bids below 85% of the ceiling earn no extra price score, so a bid at 85% of the ceiling is
  shown as a labelled lower case. This is an inference from the scoring rule, not evidence of actual bids.
- **Higher weights.** Offshore weights rise with distance and depth (up to a reported theoretical 4.9). Weight 3.0 is
  shown for illustration, because project weights are unpublished.

## C.5 Real–nominal consistency and the coverage ratio
A flat nominal contract price *P*, fixed in year *Y₀* with COD *L* years later, is converted to 2025 money as:

$$p_t = P/(1+i)^{(Y_0-2025)+L+t-1}$$

- **Inflation and price lag.** *i* = 2% central (1% and 3% tested). *L* = 1, 3 and 4 years for solar, onshore and
  offshore (0 tested). The offshore lag reflects Korean award-to-COD records.
- **Post-contract years 21–30.** Valued at the 2018–2025 mainland SMP mean, deflated to 129,378 KRW/MWh (2025 KRW), with
  the 2025 SMP level and zero as stresses. New-plant REC revenue is not assumed after the contract.
- **Coverage ratio.** Levelised real revenue divided by LCOE, which equals PV(revenue)/PV(cost) at the same real rate.
- **Required flat nominal contract price.** The contract price at which the ratio equals 1.
- **Break-even real discount rate.** Solved by root-finding.
- **What these are.** Screening indicators, not project NPVs. They omit tax, depreciation, debt sculpting, curtailment
  beyond the effective CF, grid reinforcement outside the bid and balancing costs.

## C.6 Offshore financing evidence
- **Dataset.** The audited register (Phase 2B snapshot) is read unchanged.
- **Counting rules.** Each project is counted once at its highest documented milestone. Evidence flags (permitting,
  award, signed offtake, financing, construction, operation) are reported side by side and never summed.
- **Exclusions.** Operating projects (0.286 GW in the register; 0.246 GW in the model's 2025 baseline) and terminal
  projects are excluded from new capacity.
- **Partly commissioned assets.** Units of a project verified as operating by end-2025 are also excluded: Nakwol unit 1,
  5.7 MW. Construction-stage new capacity is therefore 0.749 GW, the same as the model's strict-evidence tier.
- **Three similar figures, kept distinct.**
  - 0.749 GW construction-evidenced (Sinan Wui, Nakwol net);
  - 0.752 GW with preliminary financing steps only (Wandogeumil 1–2, Geumodo);
  - 0.750 GW failed award (Firefly).
- **Financing classes:**
  - **F1** documented commitment or financial close;
  - **F2a** preparatory evidence only (arranger mandate, FID target);
  - **F2b** no financing evidence identified;
  - **F3** affirmative evidence that financing or the intended revenue contract was not secured.
- **Exposure, not deficit.** Capital for capacity outside F1 is *indicative exposure with unverified financing status*,
  not a financing deficit.

## C.7 Minimum-cost test
The existing model was already solved with a minimum-CAPEX objective.
- **At the minimum multiplier (m\* = 1.3019).** Every construction limit binds, and the minimum-CAPEX mix is identical
  to the reported mix (difference < 10⁻⁶).
- **At the committed multiplier (1.30371).** It moves about 0.5 GW from offshore to solar and onshore and lowers
  investment by 0.65%.
- **Lifetime-cost objective.** Because the feasible set collapses to a single point at m\*, a lifetime-cost objective
  cannot give a different mix either.
- **Decision.** No separate optimisation was run.

## C.8 Reproduction

```bash
conda activate korea2035
python scripts/economics/phase3_run_all.py      # offline; verifies source hashes and that protected outputs are unchanged
pytest tests/test_economic_phase3.py
```
