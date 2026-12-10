# PART F — Numerical Consistency Audit

**Scope and method.**
- **Scope:** 78 figures from the essay PDF of 19 Nov 2026 (`South_Korea_Essay_Acronyms_Table4.pdf`).
- **Method:** each figure was checked against values recomputed in this package from the underlying data, at full calculation precision.
- **Text check:** each figure's text was located in the PDF; 0 not found.
- **Status:** PASS = agrees at the essay's displayed precision. REVISED = correction recommended. UNVERIFIED = external statement not recomputable from archived evidence.
- **Difference type:** separates exact agreement, rounding only, legitimate definitional differences and wording issues.

**Summary: 74 PASS, 2 REVISED, 2 UNVERIFIED.**
- **No substantive numerical error was found.** Every model, investment, LCOE/LREV, IRR and offshore-evidence figure reproduces.
- **The REVISED items are wording or labelling corrections**, not changes to results.

| Report reference | Quantity | Existing figure | Verified figure | Status | Difference type | Evidence/source | Action required |
|---|---|---|---|---|---|---|---|
| Sec. 3.3 text | 'an additional 29.38 TWh annually' | 29.38 | 29.37857 | REVISED | wording (ambiguous unit) | 207.45 - 178.07 = 29.38 TWh is the extra renewable generation needed in the year 2035; 'annually' can be misread as a yearly increment (the yearly-increment difference is 15.02 - 12.08 = 2.94 TWh/yr) | Clarify: 'an additional 29.38 TWh of renewable generation in 2035'. Number unchanged. |
| Table 4 source note | 'Korean project-cost estimates' | text | text | REVISED | description | Solar and onshore costs come from the LBNL Korea-specific study (Moon et al. 2025), not project cost data; the offshore upper end uses the Korean project median | Revise the note to: 'LBNL Korea-specific cost estimates (Moon et al., 2025) and Korean offshore project costs; contract prices from KEA auction results and notices'. Add Moon et al. (2025) and KEA to the references. |
| Sec. 2 | Kwak et al. (2025): ~35% renewables by 2036 | 35 | – | UNVERIFIED | external literature | Kwak et al. (2025) Energy Reports 13:5677-5691 (not re-read for this audit) | Confirm page/figure in the paper and add a page reference. |
| Sec. 2 | Jeonnam 1 financed via 20-yr fixed-price arrangement (GWEC 2025) | – | – | UNVERIFIED | external statement | GWEC (2025) report (not archived in the repository) | Archive the GWEC report and give its page number. |
| Sec. 1 | Renewable share 2024 ('approximately 9%') | 9 | 8.969 | PASS | rounding only | 2035 NDC p.2 ('around 9% in 2024'); KPX strict renewables / utilities total 2024 = 53.30/594.27 TWh | None. The government (KPX-type) basis is used; Ember's 2024 value is 10.47 % (different coverage; see Sec. 3.2 row). |
| Sec. 2 | Plan renewable generation 2035 (TWh) | 179.9 | 179.9000 | PASS | none (exact) | KEEI (2026) WEMI 26-9 p.8 table, compiled from MOTIE (2025) 11th Basic Plan | Cite as 'MOTIE (2025), compiled in KEEI (2026, p. 8)': the 2035 value is not in the MOTIE PDFs archived here (they give 2030 and 2038). |
| Sec. 2 | Plan renewable share 2035 (~26%) | 26 | 26.016 | PASS | rounding only | 179.9 / 691.5 | None. |
| Sec. 2 | Jeonnam 1 capacity (MW) and COD year | 96 | 96.000 | PASS | none (exact) | Register G100000901113: 96 MW, COD 2025-05-16 (secondary press, M-JN-1) | None. |
| Sec. 2 | Firefly (Bandibuli) capacity (MW), 2024 award, failed contract | 750 | 750.000 | PASS | none (exact) | Register G100000920935; award 2024-12-19; overlay 2026-11-09 (licence returned) | None. |
| Sec. 3.1 Eq.(3) | Total generation 2035 (TWh) | 691.5 | 691.5000 | PASS | none (exact) | KEEI (2026) WEMI 26-9 p.8, compiled from MOTIE (2025) | Same source note as Sec. 2. |
| Sec. 3.1 Eq.(3) | Renewable requirement (TWh) | 207.45 | 207.45000 | PASS | none (exact) | 0.30 x 691.5 | None. |
| Sec. 3.2 | Renewable share 2000 (Ember, %) | 1.42 | 1.41542 | PASS | rounding only | Ember yearly electricity data (processed baseline) | None. |
| Sec. 3.2 | Renewable share 2025 (Ember, %) | 10.45 | 10.45402 | PASS | definition (vs Table 3) | Ember: all producers, incl. all bioenergy; Table 3 uses KPX strict renewables / KPX utilities total (9.65 %) | Keep both, but add a footnote: Sec. 3.2 uses Ember (international comparability; 2000-2025 series); Tables 1 and 3 use the KPX basis that matches the government target and plan. |
| Sec. 3.2 | Long-run increase 2000-2025 (pp/yr) | 0.36 | 0.36154 | PASS | rounding only | (10.454 - 1.415)/25 | None. |
| Sec. 3.2 | Share 2020 (Ember, %) | 7.00 | 7.00020 | PASS | rounding only | Ember | None. |
| Sec. 3.2 | Recent increase 2020-2025 (pp/yr) | 0.69 | 0.69076 | PASS | rounding only | (10.454 - 7.000)/5 | None. |
| Sec. 3.2 Eq.(4) | Extrapolated share 2035 (%) | 17.36 | 17.36166 | PASS | rounding only | 10.454 + 10 x 0.6908 | None. |
| Sec. 3.2 | Required increase to 30% (pp/yr) | 1.95 | 1.95460 | PASS | rounding only | (30 - 10.454)/10 | None. |
| Sec. 3.2 | Acceleration (x recent rate) | 2.83 | 2.82962 | PASS | definition (vs Table 1's 2.86x) | Sec. 3.2: share in pp/yr (Ember, 2020-25). Table 1: generation in TWh/yr (KPX, 2018-25) | Add a clause such as 'measured in share points' (Sec. 3.2) vs 'in TWh' (Table 1). Both values are correct. |
| Table 1 | Total generation 2025 (TWh) | 593.57 | 593.57143 | PASS | rounding only | KPX EPSIS 060101 utilities total 2025 | None. |
| Table 1 | Increase 2025-2035 (%) | 16.5 | 16.4982 | PASS | rounding only | 691.5/593.571 - 1 | None. |
| Table 1 | Renewable requirement, unchanged generation (TWh) | 178.07 | 178.07143 | PASS | rounding only | 0.30 x 593.571 | None. |
| Table 1 | Required annual increase, unchanged (TWh/yr) | 12.08 | 12.07828 | PASS | rounding only | (178.071 - 57.289)/10 | None. |
| Table 1 | Required annual increase, government projection (TWh/yr) | 15.02 | 15.01614 | PASS | rounding only | (207.45 - 57.289)/10 | None. |
| Table 1 | Acceleration over historical growth, unchanged (x) | 2.30 | 2.29703 | PASS | rounding only | 12.078 / 5.258 (KPX strict renewables, mean annual change 2018-2025) | Optional: state the historical rate (5.26 TWh/yr) in the table note. |
| Table 1 | Acceleration over historical growth, government (x) | 2.86 | 2.85575 | PASS | rounding only | 15.016 / 5.258 | None. |
| Table 2 | Installed solar 2025 (GW) | 30.35 | 30.34636 | PASS | rounding only | IRENA (2026) capacity statistics extract 2026 H1 | Add IRENA capacity statistics to the reference list (currently only IRENA RPGC is listed). |
| Table 2 | Installed onshore 2025 (GW) | 2.20 | 2.20463 | PASS | rounding only | IRENA (2026) | As above. |
| Table 2 | Installed offshore 2025 (GW) | 0.25 | 0.24600 | PASS | rounding only | IRENA (2026): 0.246 GW (register named operating 0.292 GW) | None. |
| Table 2 | Capacity factor solar (%) | 15.02 | 15.02084 | PASS | rounding only | KPX 2018-25 median effective CF | None. |
| Table 2 | Capacity factor onshore (%) | 21.28 | 21.27841 | PASS | rounding only | KPX 2018-25 median (national wind) | None. |
| Table 2 | Capacity factor offshore (%) | 30.00 | 30.00000 | PASS | none (exact) | researcher midpoint between KWEA 2024 (23.3%) and IRENA 2024 global (42%) | State in the note that 30% is an assumption (no Korean offshore series). |
| Table 2 | Historical rate solar (GW/yr) | 3.15 | 3.14772 | PASS | rounding only | median 2018-25 IRENA net additions | Say 'median 2018-2025 net additions' in the note. |
| Table 2 | Historical rate onshore (GW/yr) | 0.16 | 0.16062 | PASS | rounding only | as above | None. |
| Table 2 | Historical rate offshore (GW/yr) | 0.005 | 0.005000 | PASS | none (exact) | as above | None. |
| Table 2 / App. A | Plan rate solar 2026-30 (GW/yr) | 4.74 | 4.74000 | PASS | none (exact) | (55.7-32.0)/5 | None. |
| Table 2 / App. A | Plan rate wind 2026-30 (GW/yr) | 3.06 | 3.06000 | PASS | none (exact) | (18.3-3.0)/5 | None. |
| Table 2 / App. A | Plan rate solar and wind 2031-35 (GW/yr) | 2.87 | 2.86667 | PASS | rounding | 17.2/6 = 2.8667 | None. |
| App. A Table A.1 | Plan capacity 2025/2030/2036 (GW) | 32.0/55.7/72.9; 3.0/18.3/35.5 | 32.0/55.7/72.9; 3.0/18.3/35.5 | PASS | – | MOTIE (2025) annex p.5 table | Add page 5 and the table title to the source line. |
| Sec. 3.4 / Table 3 | Government-plan generation (TWh) | 173.36 | 173.35864 | PASS | rounding only | LP re-solve (B-e4) | None. |
| Sec. 3.4 | Government-plan shortfall (TWh) | 34.1 | 34.0914 | PASS | rounding only | 207.45 - 173.359 | None. |
| Sec. 3.4/3.5/4, App. C | Required acceleration (%) / lambda* | 30.19 | 30.19144 | PASS | rounding only | bisection 1.3019144; closed form 1.3019144 | None. |
| Table 3 | 2025 renewable generation (TWh) | 57.29 | 57.28861 | PASS | rounding only | KPX strict renewables 2025 | None. |
| Table 3 | 2025 renewable share (%) | 9.65 | 9.65151 | PASS | definition (vs Sec. 3.2) | 57.289/593.571 (KPX basis) | Footnote as in the Sec. 3.2 row. |
| Table 3 / Sec. 3.5 | Plan renewable share 2035 (%) | 25.07 | 25.06994 | PASS | rounding only | 173.359/691.5 | None. |
| Table 3 | Accelerated share (%) | 30.00 | 30.00000 | PASS | none (exact) | 207.45/691.5 | None. |
| Table 3 | New solar plan / accelerated (GW) | 38.0 / 49.5 | 38.0333 / 49.5161 | PASS | rounding | LP re-solve | None. |
| Table 3 | New onshore plan / accelerated (GW) | 12.2 / 15.9 | 12.2400 / 15.9354 | PASS | rounding | LP re-solve | None. |
| Table 3 | New offshore plan / accelerated (GW) | 17.4 / 22.6 | 17.3933 / 22.6446 | PASS | rounding | LP re-solve | None. |
| Table 3 / Sec. 3.5 | Generation CAPEX plan (US$bn, 2025) | 88.3 | 88.2943 | PASS | rounding only | ΔK x IRENA 2025 global TIC | None. |
| Table 3 / Sec. 3.5 | Generation CAPEX accelerated (US$bn, 2025) | 115.0 | 114.9517 | PASS | rounding only | as above | None. |
| Sec. 3.5 / App. D Eq.(24) | Additional investment (US$bn) | 26.7 | 26.6573 | PASS | rounding only | 114.952 - 88.294 = 26.657 | None. |
| Table 3 | Annualised charge plan (US$bn/yr) | 7.8 | 7.8430 | PASS | rounding only | 88.294 x CRF(8%,30) = 88.294 x 0.088827 | None. |
| Table 3 | Annualised charge accelerated (US$bn/yr) | 10.2 | 10.2109 | PASS | rounding only | 114.952 x 0.088827 | None. |
| Table 4 | Solar LCOE (US$/MWh) | 80.2 | 80.2064 | PASS | rounding only | LBNL Korea OCC/FOM (corrected currency basis), 8% real, 30 yr | None. |
| Table 4 | Solar LREV (US$/MWh) | 87.4 | 87.3805 | PASS | rounding only | observed 2026 R1 award average 146,920 KRW/MWh | Note that solar LREV is a lower bound (low-carbon module premium excluded). |
| Table 4 | Solar recovery (%) | 109 | 108.945 | PASS | rounding only | 87.38/80.21 | None. |
| Table 4 | Solar break-even IRR (%) | 9.3 | 9.3080 | PASS | rounding only | NPV = 0 | Label as 'break-even real project IRR'. |
| Table 4 | Onshore LCOE | 109.7 | 109.6517 | PASS | rounding only | LBNL Korea | None. |
| Table 4 | Onshore LREV | 102.3 | 102.2853 | PASS | rounding only | 2025 H2 ceiling 163,846, w = 1.2 (upper bound) | Table note should say wind LREVs are ceiling-implied upper bounds. |
| Table 4 | Onshore recovery (%) | 93 | 93.282 | PASS | rounding only | 102.29/109.65 | None. |
| Table 4 | Onshore break-even IRR (%) | 7.0 | 7.0059 | PASS | rounding only | NPV = 0 | None. |
| Table 4 | Offshore LCOE range | 186.6-189.6 | 186.5666-189.5594 | PASS | – | LBNL Korea / Korean five-project median | Note which cost basis gives each end of the range. |
| Table 4 | Offshore LREV | 156.7 | 156.6788 | PASS | rounding only | 2026 H1 fixed-offshore ceiling 171,229, w = 2.5 (upper bound) | As onshore. |
| Table 4 / Sec. 3.5 | Offshore recovery (%) | 83-84 | 82.65-83.98 | PASS | rounding | – | None. |
| Table 4 / Sec. 3.5 | Offshore break-even IRR (%) | 5.1-5.4 | 5.137-5.353 | PASS | rounding | – | None. |
| Sec. 3.5 | Accelerated offshore additions (GW) | 22.6 | 22.6446 | PASS | rounding only | LP accelerated pathway | None. |
| Sec. 3.5 | Offshore with construction or auction milestones (GW) | 5.0 | 5.0011 | PASS | rounding only | 5,001.1 MW = 749.1 + 76 + 4,176 (Appendix B) | Optionally add 'as of 19 November 2026'. |
| Sec. 3.5 | Offshore with verified financing commitments (GW) | 0.39 | 0.39000 | PASS | none (exact) | Sinan Wui PF agreement 9 Apr 2026 | None. |
| Sec. 3.6 | Integrated scenario range (%) | 26.1-34.5 | 26.129-34.497 | PASS | rounding | phase5 integrated_scenarios.csv (scenarios C/E and A) | Replace 'supplied integrated scenario results' with 'integrated scenario results (Appendix D)'. |
| Sec. 3.6 | Offshore delay +1 yr share (%) | 28.6 | 28.5816 | PASS | rounding only | phase5 technological_sensitivity D1 | None. |
| Sec. 3.6 | Offshore delay +2 yr share (%) | 27.2 | 27.1632 | PASS | rounding only | D2 | None. |
| Sec. 3.6 | Evidence-limited offshore (only 5.0 GW) share (%) | 24 | 24.006 | PASS | rounding only | D5 | None. |
| Sec. 3.6 / Sec. 4 | Additional investment with Korean offshore costs (US$bn) | 35.2 | 35.1604 | PASS | rounding only | offshore at 4,550.2 US$/kW | None. |
| Sec. 4 | Continuing recent growth gives (%) | 17.4 | 17.3617 | PASS | rounding only | Eq.(4) | None. |
| Sec. 4 | Government-plan generation (TWh) | 173.4 | 173.3586 | PASS | rounding only | LP | None. |
| App. A Eq.(10)/(12) | Identical 2031-35 additions (GW) | 17.2 | 17.2000 | PASS | none (exact) | 72.9-55.7 = 35.5-18.3 = 17.2 | Also state the six-year divisor applied to five model years (Appendix A.2). |
| App. C Eq.(23) | lambda* | 1.3019 | 1.3019144 | PASS | rounding only | bisection and closed form | None. |

**Definitional differences that are not errors.**
1. **Renewable share 2025: 10.45 % (Sec. 3.2) vs 9.65 % (Tables 1 and 3).**
   - Sec. 3.2 uses **Ember**: all producers, broader bioenergy coverage, 65.63 TWh / 627.84 TWh.
   - Tables 1 and 3 use **KPX**: strict renewables (solar, wind, hydro, bioenergy, marine) / utilities total, 57.29 / 593.57 TWh.
   - The government's ~9 % for 2024 (NDC) matches the KPX basis (8.97 %).
   - Both are correct for their purpose. The essay should add one footnote naming the basis of each.
2. **Acceleration: 2.83× (Sec. 3.2) vs 2.86× (Table 1).**
   - 2.83× is in **share points per year** (Ember, 2020–2025 trend).
   - 2.86× is in **TWh per year** (KPX, 2018–2025 mean annual change, 5.26 TWh/yr).
   - The metric, source and window all differ, and both values are correct.
3. **Plan 2025 capacity vs observed 2025 capacity: 32.0 / 3.0 GW (plan outlook) vs 30.35 / 2.45 GW (IRENA observed).**
   - Only the plan's *increments* are used as construction limits (Appendix A.5).
4. **KPX strict-renewable series composition: landfill gas** is a separate KPX row in 2018–2019 and part of bioenergy from 2020.
   - The processed series includes it in 2018–2019 for consistency, so the 2018–2025 growth rate is unaffected.
   - Waste energy and fuel cells are excluded, following Korea's renewable definition.
