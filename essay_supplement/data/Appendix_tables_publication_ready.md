# Publication-ready appendix tables (concise; for conversion to LaTeX)

Each table stands alone. Full-precision data are in `data/`, and the derivations are in Parts B–E.

## Table A.1 Projected renewable capacity in the 11th Basic Plan
| Year | Solar PV (GW) | Wind, combined (GW) |
|---|---|---|
| 2025 | 32.0 | 3.0 |
| 2030 | 55.7 | 18.3 |
| 2036 | 72.9 | 35.5 |

*Source:* MOTIE (2025), *11th Basic Plan for Electricity Supply and Demand (2024–2038)*, annex, p. 5. End-of-year rated capacity; wind = onshore + offshore.

## Table A.2 Annual construction limits derived from the plan
| Group | Period | Calculation (GW) | Limit (GW/yr) |
|---|---|---|---|
| Solar PV | 2026–2030 | (55.7 − 32.0) / 5 | 4.74 |
| Solar PV | 2031–2035 | (72.9 − 55.7) / 6 | 2.87 |
| Wind (onshore + offshore) | 2026–2030 | (18.3 − 3.0) / 5 | 3.06 |
| Wind (onshore + offshore) | 2031–2035 | (35.5 − 18.3) / 6 | 2.87 |

*Note:* the 2031–2035 limits use the 2030–2036 average (six-year divisor) and are applied to the five model years. These are average net additions, not official ceilings.

## Table A.3 Historical construction rates (2018–2025)
| Technology | Median net additions 2018–25 (GW/yr) | Peak (GW/yr) |
|---|---|---|
| Solar PV | 3.148 | 3.908 |
| Onshore | 0.161 | 0.230 |
| Offshore | 0.005 | 0.100 |

*Source:* author's calculations from IRENA (2026) *Renewable Capacity Statistics*. Annual net change in end-of-year capacity.

## Table A.4 Derivation of the acceleration factor λ*
| Quantity | Value |
|---|---|
| Fixed generation C0 (TWh) | 60.44 |
| Generation per unit of plan-rate construction S (TWh) | 112.92 |
| Government-plan generation C0 + S (TWh) | 173.36 |
| Required generation (TWh) | 207.45 |
| λ* = (207.45 − C0) / S | 1.3019 |
| Required increase in construction limits | 30.19 % |

*Note:* closed form, valid because every construction limit binds under plan rates. It agrees with repeated LP solves to within 10⁻⁷.

## Table B.1 Offshore wind projects with construction or auction milestones (status 19 Nov 2026)
| Project | MW | Stage | Award | Financing |
|---|---|---|---|---|
| Sinan Wui wind farm | 390.0 | construction confirmed | 2023-12-20 | F1 commitment documented |
| Yeonggwang Nakwol offshore wind power generation project | 359.1 | construction confirmed | 2023-12 | F2b financing not publicly verified |
| Jeonbuk Gochang Offshore wind farm | 76.0 | construction start announced | 2023-12-20 | F2a preparatory |
| Anma-Do Offshore wind farm [phase 1] | 226.0 | auction award | 2024-12-19 | F2a preparatory |
| Anma-Do Offshore wind farm [phase 2] | 306.0 | auction award | 2024-12-19 | F2a preparatory |
| Wandogeumil Offshore wind farm [phase 1] | 200.0 | auction award | 2023-12-20 | F2a preparatory |
| Wandogeumil Offshore wind farm [phase 2] | 400.0 | auction award | 2023-12-20 | F2a preparatory |
| Yeosu Geum Odo Offshore wind farm | 152.0 | auction award | 2026-06-30 | F2a preparatory |
| Aphae wind farm [phase 1] | 84.0 | auction award | 2025-09-01 | F2b financing not publicly verified |
| Dadaepo wind farm | 96.0 | auction award | 2025-09-01 | F2b financing not publicly verified |
| Haesong offshore wind farm [phase 3] | 504.0 | auction award | 2026-06-30 | F2b financing not publicly verified |
| Haeuli Floating Offshore Wind Power [phase 2] | 495.0 | auction award | 2026-06-30 | F2b financing not publicly verified |
| Handong Pyongdae Offshore wind farm | 105.0 | auction award | 2025-09-01 | F2b financing not publicly verified |
| Incheon Ongjin Offshore wind farm | 256.0 | auction award | 2026-06-30 | F2b financing not publicly verified |
| Southwest Offshore wind farm [phase 2] | 400.0 | auction award | 2025-09-01 | F2b financing not publicly verified |
| Taean wind farm | 504.0 | auction award | 2024-12-19 | F2b financing not publicly verified |
| Yeonggwang Hanbit offshore wind farm | 344.0 | auction award | 2026-06-30 | F2b financing not publicly verified |
| Yeonggwang Yawol Offshore wind farm | 104.0 | auction award | 2024-12-19 | F2b financing not publicly verified |

*Source:* author's project register (Appendix B dataset). An auction award is not evidence of financing. "Not publicly verified" does not mean unfinanced.

## Table B.2 Offshore delivery and financing evidence
| Category (as of 19 Nov 2026) | MW |
|---|---|
| Accelerated offshore additions required, 2026–2035 | 22,644.6 |
| Construction confirmed | 749.1 |
| Construction start announced | 76.0 |
| Auction award only | 4,176.0 |
| Total with construction or auction milestones | 5,001.1 |
|   Financing commitment documented (F1) | 390.0 |
|   Preparatory financing only (F2a) | 1,360.0 |
|   Financing not publicly verified (F2b) | 3,251.1 |
| Failed award, excluded (Firefly) | 750.0 |

## Table C.1 Annual optimisation results, 2035
| Scenario | RE generation (TWh) | Share (%) | New solar (GW) | New onshore (GW) | New offshore (GW) | Shortfall (TWh) |
|---|---|---|---|---|---|---|
| Historical construction rates | 102.71 | 14.85 | 31.5 | 1.6 | 0.0 | 104.74 |
| Strict project-evidence eligibility (historical rates) | 104.60 | 15.13 | 31.5 | 1.6 | 0.7 | 102.85 |
| Government-plan construction rates | 173.36 | 25.07 | 38.0 | 12.2 | 17.4 | 34.09 |
| Expanded pipeline, plan construction limits | 179.54 | 25.96 | 38.0 | 4.1 | 25.5 | 27.91 |
| Accelerated pathway (plan rates x lambda*) | 207.45 | 30.00 | 49.5 | 15.9 | 22.6 | 0.00 |

*Note:* total generation 691.5 TWh; requirement 207.45 TWh. Annual energy balance only; no hourly or network constraints.

## Table D.1 Generation capital investment (IRENA 2025 global installed costs, 2025 US$)
| Technology | Cost (US$/kW) | ΔK plan (GW) | ΔK accelerated (GW) | Plan (US$bn) | Accelerated (US$bn) | Additional (US$bn) |
|---|---|---|---|---|---|---|
| Solar PV | 667 | 38.0 | 49.5 | 25.4 | 33.0 | 7.7 |
| Onshore wind | 976 | 12.2 | 15.9 | 11.9 | 15.6 | 3.6 |
| Offshore wind | 2,931 | 17.4 | 22.6 | 51.0 | 66.4 | 15.4 |
| Total | – | 67.7 | 88.1 | 88.3 | 115.0 | 26.7 |

*Note:* annualised at 8 % real over 30 years (CRF 0.088827), this gives 7.8 (plan) and 10.2 (accelerated) US$bn/yr.

## Table D.2 LCOE, levelised revenue and cost recovery under Korean cost assumptions (8 % real, 2025 US$/MWh)
| Technology | CAPEX (US$/kW) | FOM (US$/kW-yr) | CF | LCOE | LREV | Recovery (%) | Break-even real IRR (%) |
|---|---|---|---|---|---|---|---|
| Solar PV | 896 | 26.0 | 0.150 | 80.2 | 87.4 | 109 | 9.3 |
| Onshore wind | 1,837 | 41.2 | 0.213 | 109.7 | 102.3 | 93 | 7.0 |
| Offshore wind | 4,462 | 94.0 | 0.300 | 186.6 | 156.7 | 84 | 5.4 |
| Offshore wind (Korean project median) | 4,550 | 94.0 | 0.300 | 189.6 | 156.7 | 83 | 5.1 |

*Note:* LBNL Korea costs (Moon et al., 2025) are converted from 2023 USD via 2023 KRW (1,218.36 KRW/USD), Korean CPI and the 2025 exchange rate (1,422.44 KRW/USD). Wind revenues are ceiling-implied upper bounds; solar revenue excludes the low-carbon module premium. The break-even IRR is a stylised real, pre-tax, unlevered project return.

## Table D.3 Contract-price inputs
| Technology | Price basis | Bid/ceiling (KRW/MWh) | REC weight | Contract price (KRW/MWh, nominal) |
|---|---|---|---|---|
| Solar PV | Observed award average (2026 R1) | 146,920 | 1.0 | 146,920 |
| Onshore wind | Ceiling (2025 H2), upper bound | 163,846 | 1.2 | 179,345 |
| Offshore wind | Fixed-offshore ceiling (2026 H1), upper bound | 171,229 | 2.5 | 298,548 |

*Note:* contract price = 86,350 + (bid − 86,350) × REC weight. Nominal, fixed for 20 years. Post-contract revenue uses the 2018–2025 mean real SMP.

## Table D.4 Korean offshore cost sensitivity (Section 3.6)
| Quantity (2025 US$) | IRENA global | Korean offshore median |
|---|---|---|
| Offshore installed cost (US$/kW) | 2,931 | 4,550 |
| Plan CAPEX (US$bn) | 88.3 | 116.5 |
| Accelerated CAPEX (US$bn) | 115.0 | 151.6 |
| Additional investment (US$bn) | 26.7 | 35.2 |
