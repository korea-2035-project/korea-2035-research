# Revenue framework for Korean renewable generation (status as of November 2026)

**Question (RQ2).** Do Korea's electricity-market arrangements give renewable investors revenue that is stable enough to
finance the additional capacity?

Evidence is kept in four separate categories:
- historical market prices;
- auction ceiling prices;
- awarded contract prices;
- realised project revenues.

A ceiling price or auction eligibility is **not** evidence of bankable revenue.

## 1. Revenue streams

| Stream | How it works | Status 2025–26 | Evidence class |
|---|---|---|---|
| **SMP** (system marginal price) | Energy price on KPX's cost-based pool, set mainly by gas/coal marginal cost | In force | Observed (KPX EPSIS) |
| **REC / RPS** | Obligated generators buy RECs; offshore wind earns weighted RECs | Being replaced. A bill to replace the RPS with an auction-based "contract market" advanced in May 2026 and was reported passed on 20 Aug (2026). New REC issuance ends for new plants; the REC spot market is retained for existing plants until about end-2029 / 1 Jan 2030 | Secondary press; dates inconsistent; official gazette **not verified** |
| **Fixed-price auctions** (SMP + REC, 20 yr) | KEA competitive bidding; winners must sign a 20-yr fixed-price contract with an obligated generator | Main route for offshore wind since 2022. Price-plus-non-price evaluation; a public-led track from 2025 | Observed volumes; awarded **prices not published** for offshore |
| **Corporate PPAs** | Direct/third-party PPAs, enabled since 2021–22 | Small. No offshore wind PPA financing evidence found | Not quantified |
| **Offshore Wind Special Act** | Government-designated sites; one-stop permitting | Promulgated March 2025; effective 26 March 2026 (decree 17 March 2026) | Primary (MOTIE) + secondary |

## 2. Historical SMP (observed, KPX EPSIS menu 040201; unweighted monthly means, KRW/kWh nominal)

| Year | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 (Jan–Sep) |
|---|---|---|---|---|---|---|---|---|---|
| Mainland SMP | 95.1 | 90.5 | 68.7 | 93.9 | 196.8 | 166.4 | 127.8 | 112.7 | 119.7 |

- **Volatility.** SMP varied almost threefold in five years (68.7 → 196.8). This exposure is why merchant-only financing
  of offshore wind is not credible.
- **Cross-check.** A generation-weighted figure quoted secondarily (Haezoom) gives 126.91 (2024) and 113.98 (2025),
  close to the unweighted means here.
- **Secondary values (Haezoom):**
  - REC spot was about 71–72 thousand KRW/REC in 2025;
  - the 2026 round-1 solar fixed-price average was 146,920 KRW/MWh (SMP+REC);
  - neither was archived from a primary source.

## 3. Auction prices: ceilings vs awards

| Item | Value | Category | Source |
|---|---|---|---|
| Offshore fixed-bottom ceiling, 2024 and 2025 H1 | 176,565 KRW/MWh (nominal, 20 yr, not indexed) | **Ceiling** | offshoreWIND.biz 2025-05-27 |
| Onshore wind ceiling, 2025 H2 | 163,846 KRW/MWh | **Ceiling** | secondary press |
| Solar fixed-price average, 2026 round 1 | 146,920 KRW/MWh | **Awarded average** | Haezoom (secondary) |
| Offshore awarded prices | **not published / not found** | Awarded | — |
| Realised offshore project revenue (e.g. Jeonnam 1) | **not disclosed** | Realised | COP (contract price withheld) |

## 4. Limited revenue-adequacy illustration (capital recovery only)

This compares the **capital-recovery requirement per MWh** with the price categories above. The calculation is
CAPEX × CRF ÷ (8.76 × CF); offshore uses the annual LP's CF of 0.30 and solar 0.150. The full table is
`revenue_adequacy_illustration.csv`.

It is **hypothetical**. It is not an NPV, IRR or LCOE of any project. It **excludes**:
- O&M (shown separately for scale);
- grid connection beyond the CAPEX scope;
- curtailment, taxes and construction-period financing.

Values are in thousand KRW/MWh (2025 money) at an 8% real rate.

| Case | 30-yr recovery | 20-yr (contract term) | + indicative FOM (LBNL, not added) | vs offshore ceiling 176.6 |
|---|---|---|---|---|
| Offshore, IRENA global 2,931 USD/kW | 140.9 | 161.6 | +56.8 | below ceiling on capital alone; capital + FOM (197.7 / 218.4) above it |
| Offshore, Korean median 4,550 USD/kW | 218.8 | 250.8 | +56.8 | **above the ceiling on capital alone** |
| Offshore, Korean median at LBNL 2.45% real | 116.9 | 157.3 | +56.8 | capital + FOM 173.7 (30 yr, marginally below) / 214.1 (20 yr, above) |
| Solar, IRENA global 667 USD/kW | 64.0 | 73.4 | +31.3 | vs solar award avg 146.9: margin remains |
| Solar, LBNL Korea PV 1,001 USD/kW (2023 USD) | 96.1 | 110.2 | +31.3 | margin remains |

**Two biases make the offshore comparison look better than it is:**
1. **Price basis.** The contract price is nominal and fixed for 20 years, while the recovery requirement is in constant
   2025 money. With about 2% inflation, the real value of a flat nominal price falls by about 18% by year 10 and
   about 31% by year 20 (1.02^-19).
2. **Ceiling vs award.** The ceiling is the most a bidder can receive, not what it is paid.

**Interpretation.**
- **Solar.** Observed solar contract prices appear to cover capital recovery with room for O&M.
- **Korean offshore costs.** At Korean offshore cost levels (4,550 USD/kW), the 2024–25 offshore ceiling does not
  cover capital recovery plus indicative FOM at any illustrative rate (5–11% real), on either recovery period. It does
  so only at the low LBNL documented rate (2.45% real), and only marginally with 30-yr recovery.
- **IRENA-level costs.** At IRENA global costs, it covers capital plus FOM only at 5% real with 30-yr recovery (about
  160) or at the LBNL rate.
- **Caveat on FOM.** The LBNL FOM is in 2023 USD and is indicative; it is not added to any total.
- **Consistency with project outcomes.** The fixed-bottom projects that reached construction (Sinan Wui, Nakwol) did
  so with domestic, policy-linked finance. The Firefly floating project, at higher cost, could not sign its REC
  contract.

The illustration is **consistent with** a revenue-adequacy gap for higher-cost offshore wind. It does not prove one,
because the actual awarded prices, the REC weights applied and the project costs are not public.

## 5. What the evidence does and does not support
- **Supported:**
  - Korea has a functioning 20-year fixed-price route that has financed and built offshore projects (Jeonnam 1
    operating; Sinan Wui and Nakwol under construction).
  - Award volumes rose from about 1.4 GW (2023) to 1.9 GW (2024), then fell to 0.7 GW (2025 H1).
- **Not supported:**
  - any statement that offshore auction prices are sufficient for the 22.6 GW required. Awarded prices are not
    disclosed, and the ceiling was not raised in 2025 despite cost inflation.
- **Transition risk:**
  - the RPS-to-contract-market reform (2026–2030) changes the revenue model during the very period when most
    additional capacity must reach FID. The detailed rules (contract form, indexation, volumes) were not verified
    from primary sources.
