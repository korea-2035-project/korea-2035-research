### 10.1 Can each technology recover its costs?

- **Solar PV.** Recovers under every financing assumption: 108.9% at 8% real, 165.0% under A, 157.0% under B (FCR). Its revenue is an observed auction award average, so this is the most robust result.
- **Onshore wind.** Moves from under-recovery (93.3%) to clear recovery: 142.5% under A, 135.0% under B. Even at the inferred 85%-of-ceiling price it recovers at the Moon et al. rate (124.7%; existing `revenue_coverage.csv`).
- **Offshore wind.** Moves from 84.0% (LBNL-Korea) and 82.7% (Korean median) to 123.0% / 121.3% under A and 116.4% / 114.7% under B. The construction finance factor (§6) lowers B to 110.6% / 109.1%. Two caveats apply:
  - The revenue case is ceiling-derived, an upper bound at REC weight 2.5. At the inferred 85%-of-ceiling price, offshore recovery under the Moon et al. rate is only 100.8% / 99.5%. That is break-even at best, even at a 2.45% real cost of capital.
  - Recovery is pre-tax under A. Under B it includes the depreciation-tax gross-up but no profit tax.

The cost-recovery ranking is unchanged in every scenario: solar > onshore > offshore. Financing moves the level of recovery, not the order.

### 10.2 Does offshore wind's weakness come from high costs or from the 8% real financing assumption?

The two drivers explain different things, and the evidence separates them cleanly.

1. **Whether offshore wind recovers its costs depends on the financing assumption.** The project's cash flows are the same in every scenario. They yield a real, pre-tax break-even IRR of 5.35% (LBNL-Korea) or 5.14% (Korean median), and that does not change (§5). Offshore wind therefore fails any real hurdle above about 5.1–5.4% and passes any hurdle below it.
   - The 8% real baseline is about 10.2% nominal at 2% inflation. It sits about 2.7–2.9 pp above the break-even rate.
   - Moon et al.'s 2.45% real (4.5% nominal) sits about 2.7–2.9 pp below it.
   - Under Moon et al.'s tax treatment, the equivalent after-tax real WACC threshold is about 4.1–4.3%.
   - Moving from 8% to 2.45% removes 70–72 US$/MWh (37.6–37.8%) from the offshore LCOE. All of this reduction is a financing effect, because 81% of offshore LCOE is capital charges and the O&M term is unchanged. About 62% of the baseline capital charge (94–96 of 151–154 US$/MWh) is the return *on* capital at 8%, rather than the return *of* capital.
2. **Offshore wind's weakness relative to solar and onshore wind comes from project costs.**
   - Korean offshore CAPEX (4,462–4,550 US$/kW in 2025 US$) is 52–55% above the IRENA 2025 global benchmark (2,931 US$/kW).
   - With IRENA CAPEX, offshore wind already recovers 116.2% at the demanding 8% rate (§8). That is the same order of improvement as switching to Moon et al.'s financing with Korean costs (123.0%).
   - Offshore wind has the lowest IRR and the lowest recovery in every scenario. It also gains the least from cheaper capital (+39 pp, against +56 pp for solar). A lower discount rate gives more weight to the post-contract merchant years, which are priced well below the contract, so offshore's levelised revenue falls by 8.7%.
3. **Conclusion.** The apparent infeasibility of Korean offshore wind in Table 4 is primarily an artefact of the 8% real financing assumption. Its projected returns (about 5.1–5.4% real pre-tax) are modest but positive, and clear a cost of capital in the range Moon et al. document for Korean renewables. However, project cost is what places offshore wind last among the three technologies. Project cost also leaves it with little margin: at the inferred lower contract price, it only breaks even even under very cheap capital.

   Neither lever alone makes offshore wind robustly viable. Moon et al.'s 4.5% nominal WACC is a utility-style corporate rate: 80% debt at 4.4%, an 8% return on equity, and close to Korea's 4.5% social discount rate. Merchant-exposed offshore project finance is unlikely to obtain it without policy de-risking. That rate should therefore be read as a social or planning lower bound, not a market hurdle. The defensible range for offshore viability lies between the two financing assumptions, and its outcome depends on cost reduction and on the realised contract price.

### 10.3 Implications for 30% renewable generation by 2035

These results leave the capacity-expansion results unchanged: no capacity, capacity factor or generation quantity was modified. What changes is the economic condition under which that capacity is financeable.

- **The cost of capital is a first-order policy lever.** A financing environment close to Moon et al.'s (long-tenor, debt-heavy, low-spread) reduces renewable LCOEs by 35–38%. It also turns the wind technologies from under-recovering to recovering at current auction price levels, without any technology cost reduction. Instruments that lower the hurdle rate therefore act directly on the feasibility of the 2035 build-out. Examples are long-term fixed-price contracts, credit enhancement or policy-bank lending, and reduced permitting and grid-connection risk.
- **Offshore wind needs both levers.** Even under favourable financing, offshore recovery at the inferred lower contract price is about 100%. The capacity-expansion results rely heavily on offshore wind. Delivering that share therefore requires both de-risked finance and Korean offshore CAPEX moving toward international benchmarks. Otherwise contract prices must stay near the auction ceilings, and the financing gap is transferred to electricity consumers through REC costs.
- **Solar PV is robust to financing,** recovering under every assumption tested. This supports front-loading solar in the 2035 pathway while offshore wind's cost and financing conditions mature.
- **Caveats.** This is a pre-tax, unlevered, single-project analysis. Its wind revenues are ceiling-derived upper bounds. Moon et al.'s financing applies a corporate or public-sector cost of capital. The baseline (8%) and Scenario A (2.45%) results should be read as bracketing, not predicting, the financing cost of the 2035 build-out.
