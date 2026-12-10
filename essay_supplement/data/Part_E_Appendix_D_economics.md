# PART E — Appendix D: Economic Investment and Financial Calculations

**Basis and scope.**
- **Price basis:** all monetary values are **constant 2025 US dollars** unless stated otherwise. Rates are **real**.
- **Two separate cost sets are used, and they are never mixed:**
  1. **Capital investment (D.1, D.5):** IRENA 2025 **global** installed costs. These are used for the pathway investment comparison.
  2. **Cost recovery (D.2–D.4):** **Korean** costs (LBNL Korea-specific study; Korean offshore project median). These are used for LCOE, LREV, recovery and IRR. Global-cost recovery results are shown only for comparison.
- **Corrections:** the calculations use the **corrected** model (commit `c9f04a9`), including the corrected conversion of LBNL Korean costs (D.2.2). Pre-correction values are not used anywhere.
- **Independent check:** every figure was recomputed with the independent audit functions (`audit/economic_feasibility_2026-11/scripts/`), which re-read the raw sources. Agreement with the model is reported for each metric.

## D.1 Capital investment

  I = Σ_i ΔK_i × C_i      (ΔK in GW × C in US$/kW gives US$ million; ÷ 1,000 gives US$bn)

**ΔK:** new capacity commissioned 2026–2035 in the annual LP (Appendix C).
- Government-plan rates: λ = 1.
- Accelerated pathway: λ* = 1.3019144.

**C:** IRENA (2026), *Renewable Power Generation Costs in 2025: Executive Summary*, **Figure S1, p. 6**, global weighted-average total installed cost in **2025 USD/kW**.

| Technology | C (2025 USD/kW) | ΔK plan (GW) | ΔK accelerated (GW) | I plan (US$bn) | I accelerated (US$bn) | Additional (US$bn) |
|---|---|---|---|---|---|---|
| Solar PV | 667 | 38.033 | 49.516 | 25.37 | 33.03 | 7.66 |
| Onshore wind | 976 | 12.240 | 15.935 | 11.95 | 15.55 | 3.61 |
| Offshore wind | 2,931 | 17.393 | 22.645 | 50.98 | 66.37 | 15.39 |
| Total | – | 67.667 | 88.096 | 88.29 | 114.95 | 26.66 |

**Totals.**
- **Investment:** US$88.29bn (plan) and US$114.95bn (accelerated), so the **additional investment is US$26.66bn**. Rounded: 88.3 / 115.0 / 26.7.
- **Composition of the additional investment:** solar 7.66, onshore 3.61 and offshore 15.39 US$bn. Offshore wind accounts for 57.7 %.
- **Annualised capital charge:** I × CRF(8 % real, 30 yr), with CRF = r(1+r)ⁿ/((1+r)ⁿ−1) = **0.088827**. This gives **US$7.84bn/yr** (plan) and **US$10.21bn/yr** (accelerated), shown as 7.8 / 10.2.

**Agreement with the committed Phase One output** (`phase1_investment/incremental_investment.csv`): maximum difference 2.8e-14 US$bn.

**Exclusions** (IRENA total installed cost):
- grid reinforcement beyond connection, storage, curtailment and balancing;
- financing during construction;
- land, permitting and development, ports and vessels, decommissioning;
- O&M and taxes.

No cost declines after 2025 are assumed.

**Price-year note.** The LP's internal "indicative capital" uses IRENA **2024** costs in 2024 USD (691 / 1,041 / 2,852 US$/kW), giving US$88.63bn (plan). That figure is **not** used in the essay; Table 3 uses the 2025-USD IRENA 2025 values above.

## D.2 LCOE methodology (Korean cost assumptions)

### D.2.1 Equation

  LCOE = [ C × CRF(r, n) + FOM ] / (8.76 × CF) + VOM      (US$/MWh; C in US$/kW, FOM in US$/kW-yr)

Equivalently, LCOE = PV(costs) / PV(generation), with:
- CAPEX paid at COD (t = 0);
- FOM and generation at the end of years 1…n;
- r real, n = 30 years.

The two forms agree to 10⁻⁹ in the audit.

### D.2.2 Korean installed costs and the currency conversion (corrected)

**Source.** Moon, Baik & Park (2025), *Energy Strategy Reviews* 62:101897 (LBNL), https://doi.org/10.1016/j.esr.2025.101897.
- **OCC:** sec. 3.4.3 (solar PV > 100 MW 1,001; onshore 2,053; fixed offshore 4,985 US$/kW).
- **FOM:** Table 3 (29 / 46 / 105 US$/kW-yr).
- **Price year:** 2023 USD.
- **Currency:** LBNL converted these values **from Korean-won data at 1,218.36 KRW/USD**, its 2019–2023 average (sec. 3.4.10).

**Corrected conversion to 2025 USD** (one conversion, Korean inflation only):
- 2023 USD × 1,218.36 = 2023 KRW;
- × Korea CPI 2025/2023 (122.9221 / 117.6354 = 1.044941; OECD) = 2025 KRW;
- ÷ 1,422.44 KRW/USD (OECD 2025 annual average) = 2025 USD.
- **Factor = 0.895021.**
- The superseded method (US CPI, factor 1.056585) is not applied.

| Step | Value | Unit | Source / formula | Status |
|---|---|---|---|---|
| LBNL exchange rate | 1,218.3600 | KRW per USD (2019-23 avg) | Moon et al. (2025) sec. 3.4.10 | input (unmodified) |
| LBNL price year | 2,023.0000 | year | Moon et al. (2025) sec. 3.4.3 | input (unmodified) |
| Korea CPI 2023 (2015=100) | 117.6354 | index | data/economics/raw/oecd_cpi_kor_annual.csv | observation |
| Korea CPI 2025 (2015=100) | 122.9221 | index | data/economics/raw/oecd_cpi_kor_annual.csv | observation |
| Korea CPI factor 2023->2025 | 1.0449 | ratio | CPI2025 / CPI2023 | derived |
| 2025 KRW per LBNL 2023 USD | 1,273.1148 | KRW | 1,218.36 x CPI factor | derived |
| OECD 2025 average exchange rate | 1,422.4408 | KRW per USD | data/economics/raw/oecd_table4_kor_exchange_rates.csv (Phase One) | input (unmodified) |
| Conversion factor applied (2025 USD per LBNL 2023 USD) | 0.8950 | ratio | 2025 KRW / 2025 FX | derived; applied once |
| Superseded factor (US CPI-U 2023->2025) | 1.0566 | ratio | FRED CPIAUCNS | NOT applied (pre-correction method) |
| capex_LBNL_Korea_OCC solar: source value (2023 USD) | 1,001.0000 | USD/kW | Moon et al. (2025) | input (unmodified) |
| capex_LBNL_Korea_OCC solar: 2023 KRW | 1,219,578.3600 | KRW/kW | x 1,218.36 | derived |
| capex_LBNL_Korea_OCC solar: 2025 KRW | 1,274,387.9234 | KRW/kW | x Korea CPI factor | derived |
| capex_LBNL_Korea_OCC solar: 2025 USD (corrected) | 895.9163 | USD/kW | / 2025 FX | derived; used in model |
| capex_LBNL_Korea_OCC solar: 2025 USD (pre-correction) | 1,057.6412 | USD/kW | x US CPI (superseded) | archived value |
| capex_LBNL_Korea_OCC onshore: source value (2023 USD) | 2,053.0000 | USD/kW | Moon et al. (2025) | input (unmodified) |
| capex_LBNL_Korea_OCC onshore: 2023 KRW | 2,501,293.0800 | KRW/kW | x 1,218.36 | derived |
| capex_LBNL_Korea_OCC onshore: 2025 KRW | 2,613,704.7021 | KRW/kW | x Korea CPI factor | derived |
| capex_LBNL_Korea_OCC onshore: 2025 USD (corrected) | 1,837.4787 | USD/kW | / 2025 FX | derived; used in model |
| capex_LBNL_Korea_OCC onshore: 2025 USD (pre-correction) | 2,169.1682 | USD/kW | x US CPI (superseded) | archived value |
| capex_LBNL_Korea_OCC offshore: source value (2023 USD) | 4,985.0000 | USD/kW | Moon et al. (2025) | input (unmodified) |
| capex_LBNL_Korea_OCC offshore: 2023 KRW | 6,073,524.6000 | KRW/kW | x 1,218.36 | derived |
| capex_LBNL_Korea_OCC offshore: 2025 KRW | 6,346,477.3209 | KRW/kW | x Korea CPI factor | derived |
| capex_LBNL_Korea_OCC offshore: 2025 USD (corrected) | 4,461.6811 | USD/kW | / 2025 FX | derived; used in model |
| capex_LBNL_Korea_OCC offshore: 2025 USD (pre-correction) | 5,267.0742 | USD/kW | x US CPI (superseded) | archived value |
| fom_LBNL_Korea solar: source value (2023 USD) | 29.0000 | USD/kW-yr | Moon et al. (2025) | input (unmodified) |
| fom_LBNL_Korea solar: 2023 KRW | 35,332.4400 | KRW/kW-yr | x 1,218.36 | derived |
| fom_LBNL_Korea solar: 2025 KRW | 36,920.3294 | KRW/kW-yr | x Korea CPI factor | derived |
| fom_LBNL_Korea solar: 2025 USD (corrected) | 25.9556 | USD/kW-yr | / 2025 FX | derived; used in model |
| fom_LBNL_Korea solar: 2025 USD (pre-correction) | 30.6410 | USD/kW-yr | x US CPI (superseded) | archived value |
| fom_LBNL_Korea onshore: source value (2023 USD) | 46.0000 | USD/kW-yr | Moon et al. (2025) | input (unmodified) |
| fom_LBNL_Korea onshore: 2023 KRW | 56,044.5600 | KRW/kW-yr | x 1,218.36 | derived |
| fom_LBNL_Korea onshore: 2025 KRW | 58,563.2812 | KRW/kW-yr | x Korea CPI factor | derived |
| fom_LBNL_Korea onshore: 2025 USD (corrected) | 41.1710 | USD/kW-yr | / 2025 FX | derived; used in model |
| fom_LBNL_Korea onshore: 2025 USD (pre-correction) | 48.6029 | USD/kW-yr | x US CPI (superseded) | archived value |
| fom_LBNL_Korea offshore: source value (2023 USD) | 105.0000 | USD/kW-yr | Moon et al. (2025) | input (unmodified) |
| fom_LBNL_Korea offshore: 2023 KRW | 127,927.8000 | KRW/kW-yr | x 1,218.36 | derived |
| fom_LBNL_Korea offshore: 2025 KRW | 133,677.0549 | KRW/kW-yr | x Korea CPI factor | derived |
| fom_LBNL_Korea offshore: 2025 USD (corrected) | 93.9772 | USD/kW-yr | / 2025 FX | derived; used in model |
| fom_LBNL_Korea offshore: 2025 USD (pre-correction) | 110.9414 | USD/kW-yr | x US CPI (superseded) | archived value |

**Korean offshore project median** (alternative offshore CAPEX): 4,550.2 2025 USD/kW. This is the median of five Korean project cost observations.
- **Conversion:** nominal KRW of the publication year × Korea CPI to 2025 ÷ 1,422.44.
- **Caveats:** mixed scopes (announced budgets vs actual spend); 2026 publications are treated as 2025 KRW.

| Project | MW | Reported cost (KRW, nominal) | Price year | 2025 KRW/kW | 2025 USD/kW |
|---|---|---|---|---|---|
| Sinan Wui wind farm | 390.00 | 3400000000000 | 2025 | 8,717,949 | 6,128.9 |
| Yeonggwang Nakwol offshore wind power generation project | 364.80 | 2300000000000 | 2025 | 6,304,825 | 4,432.4 |
| Jeju Hanlim wind farm | 100.08 | 630300000000 | 2025 | 6,297,962 | 4,427.6 |
| Tamra Offshore wind farm | 30.00 | 165000000000 | 2018 | 6,472,427 | 4,550.2 |
| Southwest Offshore wind farm [phase 1 (Demonstration)] | 60.00 | 371800000000 | 2020 | 7,225,625 | 5,079.7 |

### D.2.3 Other LCOE assumptions

| Parameter | Value | Unit / basis | Source |
|---|---|---|---|
| Capacity factor (solar / onshore / offshore) | 0.1502 / 0.2128 / 0.30 | fraction; same as the LP | KPX 2018–25 median effective CF; offshore researcher midpoint (Appendix C) |
| Asset life (cost-recovery period) | 30 | years | Moon et al. (2025) Table 2 |
| Discount rate | 5 / **8** / 11 | % real | illustrative; 8 % central |
| VOM, fuel | 0 | US$/MWh | none reported for PV/wind (Moon et al. 2025 Tables 3–4) |
| Construction-period finance | excluded (factors 1.027 / 1.045 / 1.073 tested separately) | multiplier on OCC | Moon et al. (2025) Table 2 |
| Taxes, degradation, decommissioning, grid reinforcement | not included | – | stylised pre-tax LCOE |
| Generation | 8.76 × CF MWh per kW-yr, constant | – | no degradation |

## D.3 Levelised revenue (LREV)

  LREV = Σ_t R_t v^t / Σ_t v^t,   v = 1/(1+r),   t = 1…30

R_t is the **real** (2025 KRW) price received per MWh in operating year t.

**Contract price (Korean fixed-price auction, SMP + REC combined).**

  P = 86,350 + (bid − 86,350) × w      (KRW/MWh, nominal, fixed for 20 years)

- **86,350 KRW/MWh** is the base SMP stated in the auction notice.
- **w** is the REC weight.

| Technology | Price basis (evidence type) | Bid / ceiling (KRW/MWh) | REC weight w | P (nominal KRW/MWh) | Source |
|---|---|---|---|---|---|
| Solar PV | **Observed** award average, 2026 round 1 | 146,920 | 1.0 | 146,920.0 | KEA/KNREC 2026 R1 solar auction results (archived PDF) |
| Onshore wind | **Ceiling-implied upper bound** (no award price published) | 163,846 (2025 H2 ceiling) | 1.2 | 179,345.2 | KEA 2025 H2 wind auction notice |
| Offshore wind | **Ceiling-implied upper bound** | 171,229 (2026 H1 fixed-offshore ceiling) | 2.5 | 298,547.5 | KEA 2026 H1 wind auction notice |

**Revenue assumptions.**
- **Contract term:** 20 years (KEA 2026 H1 wind notice p.27; 2026 R1 solar notice p.20). The price is **nominal and not indexed**.
- **Inflation:** Korean inflation of 2 %/yr erodes the price in real terms. The erosion starts from the price-setting year (2026 solar and offshore; 2025 onshore) and includes a lag to first output of 1 / 3 / 4 years.
- **Post-contract revenue (years 21–30):** the mean 2018–2025 mainland SMP in real 2025 KRW, **129,378 KRW/MWh** (KPX EPSIS monthly SMP deflated by Korean CPI).
- **REC weights:** from the RPS guideline Annex 2 (MOTIE notice 2025-79). Solar w = 1.0 is the large ground-mounted category; w = 0.8 is tested. Offshore w = 2.5 is the central weight; w = 3.0 is tested.
- **Excluded revenue:**
  - solar low-carbon module preference (+16,000 KRW/MWh), so the solar LREV is a **lower bound**;
  - capacity payments;
  - merchant REC upside;
  - curtailment compensation;
  - tax effects.

| Technology | Revenue case | Contract price P (nominal KRW/MWh) | Price set | Lag (yr) | Real price yr 1 (2025 KRW) | Real price yr 20 | Post-contract SMP yrs 21-30 (2025 KRW) | LREV @8% (KRW/MWh) | LREV @8% (US$/MWh) |
|---|---|---|---|---|---|---|---|---|---|
| Solar PV | SOL-AWARD-W1.0 (observed award average, w=1.0) | 146,920.0 | 2026 | 1 | 141,215 | 96,934 | 129,378 | 124,294 | 87.38 |
| Onshore wind | ONS-CEIL-UB (2025 H2 ceiling, w=1.2) | 179,345.2 | 2025 | 3 | 169,001 | 116,007 | 129,378 | 145,495 | 102.29 |
| Offshore wind | OFF-CEIL-UB (2026 H1 ceiling, w=2.5) | 298,547.5 | 2026 | 4 | 270,404 | 185,613 | 129,378 | 222,866 | 156.68 |

US$ values are KRW ÷ 1,422.44.

**Observed vs modelled.**
- Only the solar award price is an **observed** market outcome.
- The onshore and offshore figures are **upper bounds** derived from auction ceilings. Actual awarded prices are at or below the ceiling and are not published.

## D.4 Cost recovery and break-even IRR

  Recovery (%) = 100 × LREV / LCOE      (both at the same real discount rate r)

**Table 4 (Korean costs, 8 % real), independently recomputed:**

| Technology | Cost basis | CAPEX (2025 USD/kW) | FOM (2025 USD/kW-yr) | CF | LCOE @8% (US$/MWh) | LREV @8% (US$/MWh) | Recovery (%) | Break-even real IRR (%) |
|---|---|---|---|---|---|---|---|---|
| Solar PV | LBNL-Korea | 895.9 | 25.96 | 0.1502 | 80.21 | 87.38 | 108.9 | 9.31 |
| Onshore wind | LBNL-Korea | 1,837.5 | 41.17 | 0.2128 | 109.65 | 102.29 | 93.3 | 7.01 |
| Offshore wind | LBNL-Korea | 4,461.7 | 93.98 | 0.3000 | 186.57 | 156.68 | 84.0 | 5.35 |
| Offshore wind | Korean-median | 4,550.2 | 93.98 | 0.3000 | 189.56 | 156.68 | 82.7 | 5.14 |

**Cost bases used.**
- **LBNL-Korea** is used for solar, onshore and offshore (186.6 US$/MWh).
- **Korean-median** is the offshore alternative (189.6 US$/MWh). The offshore range 186.6–189.6 in Table 4 spans these two bases.

**Agreement with the corrected model (c9f04a9), maximum absolute difference:**
- LCOE: 4.3e-14 US$/MWh;
- LREV: 4.3e-14 US$/MWh;
- recovery: 4.4e-16 (ratio);
- break-even rate: 1.5e-09.

**Break-even IRR.**
- **Definition.** The break-even rate r* solves LREV(r*) = LCOE(r*), which means NPV(r*) = 0.
- **Proof.** NPV(r) = G·Σ v^t (LREV(r) − LCOE(r)) with G = 8.76 × CF > 0, so NPV(r*) = 0 exactly when LREV(r*) = LCOE(r*).
- **What it equals.** r* is therefore the **internal rate of return** of the stylised project cash flow: −CAPEX at COD, then (real price × generation − FOM) each year for 30 years.
- **Check.** The IRR solved directly from that cash flow agrees to < 10⁻⁷ for every case (column irr_from_cashflow_pct).

**Interpretation.** r* is a **stylised real, pre-tax, unlevered project IRR**:
- **real**, because prices are deflated to 2025 KRW;
- **pre-tax**, because no corporate tax or depreciation is modelled;
- **unlevered**, because it is a whole-project return with no debt or equity split.

It is **not** a bank interest rate, an equity return or an observed investor return.
- **Compare it with:** a project-level cost of capital (WACC) defined on the same real, pre-tax basis. For example, LBNL assumes a 4.5 % nominal WACC for Korean renewables, about **2.45 % real** at 2 % inflation. All three technologies clear that benchmark.
- **At 8 % real:** offshore wind (5.1–5.4 %) does not clear the illustrative 8 % real rate used in the tables.

**Rates and payback (Korean costs):**

| Technology | Cost basis | LCOE 5% | LCOE 8% | LCOE 11% | Recovery 5% | Recovery 8% | Recovery 11% | Simple payback (yr) | Discounted payback @8% (yr) |
|---|---|---|---|---|---|---|---|---|---|
| Solar PV | LBNL-Korea | 64.0 | 80.2 | 98.0 | 135.1 | 108.9 | 90.2 | 10 | 22 |
| Onshore wind | LBNL-Korea | 86.2 | 109.7 | 135.5 | 116.1 | 93.3 | 77.0 | 12 | inf |
| Offshore wind | LBNL-Korea | 146.2 | 186.6 | 231.0 | 102.5 | 84.0 | 70.2 | 13 | inf |
| Offshore wind | Korean-median | 148.4 | 189.6 | 234.9 | 101.0 | 82.7 | 69.1 | 13 | inf |

"inf" means no discounted payback within the 30-year life.

**For comparison only: global IRENA CAPEX with LBNL Korean FOM.** These are not the Table 4 figures.

| Technology | CAPEX (2025 USD/kW) | LCOE @8% | LREV @8% | Recovery (%) | Break-even IRR (%) |
|---|---|---|---|---|---|
| Solar PV | 667 | 64.75 | 87.38 | 134.9 | 13.39 |
| Onshore wind | 976 | 68.60 | 102.29 | 149.1 | 16.04 |
| Offshore wind | 2,931 | 134.83 | 156.68 | 116.2 | 10.79 |

## D.5 Economic sensitivity (supports Section 3.6)

**Korean offshore cost sensitivity.**
- **Change:** the IRENA global offshore cost (2,931 US$/kW) is replaced with the Korean five-project median (4,550.2 US$/kW, 2025 USD; D.2.2). Solar and onshore stay at IRENA.

| Technology | C (2025 USD/kW) | I plan (US$bn) | I accelerated (US$bn) | Additional (US$bn) |
|---|---|---|---|---|
| Solar PV | 667.0 | 25.37 | 33.03 | 7.66 |
| Onshore wind | 976.0 | 11.95 | 15.55 | 3.61 |
| Offshore wind | 4,550.2 | 79.14 | 103.04 | 23.89 |
| Total | – | 116.46 | 151.62 | 35.16 |

- **Result:** the additional investment rises from **US$26.66bn** (global) to **US$35.16bn** (Korean offshore costs), shown as 26.7 and 35.2.
- **Ratio:** the Korean benchmark is 1.55× IRENA's global average. The individual observations range from 4,428 to 6,129 US$/kW.
- **Interpretation:** global benchmarks probably understate Korean offshore costs (site conditions, a young supply chain, mixed fixed/floating scopes). The investment figures are capital requirements, not affordability or financing tests.

**Discount-rate and cost sensitivity of investment and annualised charges** (Section 3.6; `results/phase5_integrated_uncertainty/economic_sensitivity.csv`):

| Cost benchmark | Real rate | CRF | Plan CAPEX | Accelerated CAPEX | Additional | Plan /yr | Accelerated /yr | Additional /yr |
|---|---|---|---|---|---|---|---|---|
| IRENA 2025 -20% (illustrative) | 0.05 | 0.065051 | 70.64 | 91.96 | 21.33 | 4.59 | 5.98 | 1.39 |
| IRENA 2025 -20% (illustrative) | 0.08 | 0.088827 | 70.64 | 91.96 | 21.33 | 6.27 | 8.17 | 1.89 |
| IRENA 2025 -20% (illustrative) | 0.11 | 0.115025 | 70.64 | 91.96 | 21.33 | 8.12 | 10.58 | 2.45 |
| IRENA 2025 central | 0.05 | 0.065051 | 88.29 | 114.95 | 26.66 | 5.74 | 7.48 | 1.73 |
| IRENA 2025 central | 0.08 | 0.088827 | 88.29 | 114.95 | 26.66 | 7.84 | 10.21 | 2.37 |
| IRENA 2025 central | 0.11 | 0.115025 | 88.29 | 114.95 | 26.66 | 10.16 | 13.22 | 3.07 |
| IRENA 2025 +20% (illustrative) | 0.05 | 0.065051 | 105.95 | 137.94 | 31.99 | 6.89 | 8.97 | 2.08 |
| IRENA 2025 +20% (illustrative) | 0.08 | 0.088827 | 105.95 | 137.94 | 31.99 | 9.41 | 12.25 | 2.84 |
| IRENA 2025 +20% (illustrative) | 0.11 | 0.115025 | 105.95 | 137.94 | 31.99 | 12.19 | 15.87 | 3.68 |
| IRENA 2025 + Korean offshore median | 0.05 | 0.065051 | 116.46 | 151.62 | 35.16 | 7.58 | 9.86 | 2.29 |
| IRENA 2025 + Korean offshore median | 0.08 | 0.088827 | 116.46 | 151.62 | 35.16 | 10.34 | 13.47 | 3.12 |
| IRENA 2025 + Korean offshore median | 0.11 | 0.115025 | 116.46 | 151.62 | 35.16 | 13.40 | 17.44 | 4.04 |

**Revenue-side sensitivities at 8 % real** (recovery ratio, Korean costs; from the corrected model):

| technology | cost_basis | central | CF low (LP) | CF high (LP) | inflation 3% | no pre-COD price lag | price lag +2 years (construction delay) | contract term 15 years | post-contract merchant = zero |
|---|---|---|---|---|---|---|---|---|---|
| Solar PV | LBNL Korea OCC + LBNL Korea FOM | 1.089 | 1.023 | 1.162 | 1.016 | 1.108 | 1.053 | 1.117 | 0.944 |
| Onshore wind | LBNL Korea OCC + LBNL Korea FOM | 0.933 | 0.764 | 1.004 | 0.861 | 0.983 | 0.901 | 0.939 | 0.827 |
| Offshore wind | LBNL Korea OCC + LBNL Korea FOM | 0.840 | 0.652 | 1.176 | 0.758 | 0.904 | 0.810 | 0.813 | 0.777 |
| Offshore wind | Korean offshore project median CAPEX + LBNL Korea FOM | 0.827 | 0.642 | 1.157 | 0.746 | 0.890 | 0.797 | 0.800 | 0.765 |

## D.6 Financing and delivery evidence (link to Appendix B)

Five quantities need to be kept apart:
1. **Capital investment requirement.** US$115.0bn (accelerated), US$26.7–35.2bn additional (D.1, D.5). How much capital is needed.
2. **Project cost recovery.** LREV/LCOE (D.4). Whether contracted revenue covers stylised costs.
3. **Project-level expected return.** The break-even real IRR (D.4). Stylised; not an observed return.
4. **Evidence of financing commitments.** Documented in public sources (below).
5. **Uncertain financing and commissioning.** Projects whose financing is not publicly documented. Their financing status is unknown, **not** absent.

| Dimension | Category | Projects | MW |
|---|---|---|---|
| requirement | accelerated offshore additions 2026-2035 | – | 22,644.6 |
| delivery stage | 1 operating by 2025 (baseline) | 4 | 286.1 |
| delivery stage | 2 construction confirmed | 2 | 749.1 |
| delivery stage | 3 construction start announced (not yet confirmed) | 1 | 76.0 |
| delivery stage | 4 auction award | 15 | 4,176.0 |
| delivery stage | 5 no award or construction milestone | – | 17,643.5 |
| delivery stage | 9 withdrawn / cancelled / failed award | 59 | 27,979.0 |
| financing (milestone projects; F3 = terminal) | F1 financial close confirmed | 0 | 0.0 |
| financing (milestone projects; F3 = terminal) | F1 financing commitment documented | 1 | 390.0 |
| financing (milestone projects; F3 = terminal) | F2a preparatory financing only | 6 | 1,360.0 |
| financing (milestone projects; F3 = terminal) | F2b financing not publicly verified | 11 | 3,251.1 |
| financing (milestone projects; F3 = terminal) | F3 failed or withdrawn | 1 | 750.0 |
| adverse signal (separate from financing) | milestone projects with an adverse development signal | 2 | 532.0 |
| share | documented financing coverage (F1 / requirement) | – | 390.0 |

**As of 19 Nov 2026:**
- Of the 22.6 GW offshore requirement, **5.0 GW** has construction or auction milestones.
- **0.39 GW** (Sinan Wui) has a documented financing commitment (signed PF loan, 9 Apr 2026). No project has an announced financial close.
- **1.36 GW** has preparatory financing steps only.
- For **3.25 GW**, no public financing document was found.
- The earlier register snapshot (10 Nov 2026) gave 0.752 / 3.859 GW for these two categories. The 5.0 and 0.39 GW totals are unchanged.

**Limits of the evidence.**
- **Public sources only.** Undisclosed bank or balance-sheet financing cannot be observed.
- **Evidence coverage, not a deficit.** The 1.7 % documented-commitment share measures evidence coverage, not a financing deficit.
