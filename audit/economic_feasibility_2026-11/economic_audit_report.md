# Independent verification of the Section 3.5 economic analysis

- **Essay:** "Can South Korea Achieve Its Target of 30% Renewable Electricity Generation by 2035? A Technological and Economic Assessment."
- **Audit date:** 19 November 2026. The repository was at commit `5cef4cf`.
- **Scope:** Phase Three LCOE, revenue, coverage, break-even and offshore financing evidence. Phase One investment inputs
  are covered only where Phase Three uses them.
- **Method:**
  - All calculations were re-implemented from scratch in `audit/economic_feasibility_2026-11/scripts/`. No code from
    `scripts/economics/` was imported.
  - Inputs were read from the raw files and archived source documents, and each quoted figure was checked against the
    source text.
  - The original outputs were read only to compare against.
- **Files modified: none.** All 786 tracked files and both manuscripts were hash-checked before and after the audit.

---

## 1. Executive assessment

**Verdict: verified with qualifications.**

- **The arithmetic reproduces exactly.** All 46 original LCOE, revenue, coverage, break-even, contract-price and
  merchant-price results match the independent code to the printed precision. All 8 offshore register totals match too.
- **One methodological error is material and must be corrected.** The Korean (LBNL) costs are converted to 2025 money
  in a way that is inconsistent with how the source built them. LBNL's US-dollar figures were derived from **Korean-won**
  data at **1,218.36 KRW/USD**. The analysis instead inflated them with **US** CPI and converted back at 1,422.44
  KRW/USD. This overstates Korean costs in won by **18%** (1,503 vs 1,273 KRW per 2023 dollar). Correcting it moves
  every Korean-cost coverage ratio up materially.
- **The method is sound.** LCOE and levelised revenue are mathematically comparable. The break-even rate equals the
  stylised project IRR (proved in §4.3 and checked to machine precision). Valuation dates, real/nominal treatment and
  the contract-term handling are consistent.
- **Some project evidence is out of date.** Since the register snapshot:
  - Sinan Wui's PF agreement turns out to have been signed on 9 April 2026.
  - Anma (532 MW) has stalled: permit conflict, supplier contracts suspended or terminated, majority owner seeking a
    sale.
  - Gochang (76 MW) has signed its EPC contract and is starting construction.
  - The IEA cut its 2026–30 Korean offshore forecast from 2.8 to 1.7 GW.
- **The headline conclusion survives, but its emphasis changes:**
  - With corrected costs, solar recovers Korean costs at 8% real.
  - Onshore wind is close to break-even.
  - Offshore wind still does not, and breaks even at about **5% real** rather than 3–4.5%.
  - The binding constraint is offshore **delivery and financing evidence**, not unit economics alone.

---

## 2. Reconciliation table

"Original" is the result as reported. "Recalc. (same method)" is the audit's independent code using the original
method. "Recalc. (corrected)" uses currency path B (§4.1).

Full tables: `outputs/a1_reconciliation.csv` (40 rows), `a2_price_reproduction.csv` and `a3_reconciliation.csv`.

### 2.1 LCOE at 8% real (US$/MWh, 2025)

| Technology / cost basis | Original | Recalc. (same method) | Diff. | Recalc. (corrected) | Assessment |
|---|---:|---:|---:|---:|---|
| Solar, global | 68.3 | 68.3 | 0.0 | 64.8 | Reproduced; FOM correction −5% |
| Solar, Korean (LBNL) | 94.7 | 94.7 | 0.0 | **80.2** | Reproduced; **correction −15%** |
| Onshore wind, global | 72.6 | 72.6 | 0.0 | 68.6 | Reproduced; FOM correction |
| Onshore wind, Korean (LBNL) | 129.4 | 129.4 | 0.0 | **109.7** | Reproduced; **correction −15%** |
| Offshore wind, global | 141.3 | 141.3 | 0.0 | 134.8 | Reproduced; FOM correction |
| Offshore wind, Korean projects (US$4,550/kW) | 196.0 | 196.0 | 0.0 | **189.6** | Reproduced; FOM correction only (CAPEX already KRW-based) |
| Offshore wind, Korean (LBNL) | 220.2 | 220.2 | 0.0 | **186.6** | Reproduced; **correction −15%** |

All 21 LCOE cells at 5%, 8% and 11% reproduce exactly. The annuity formula and an explicit discounted cash-flow
calculation agree to 10⁻⁹.

### 2.2 Revenue, coverage and break-even

| Metric | Original | Recalc. (same method) | Diff. | Recalc. (corrected) | Assessment |
|---|---:|---:|---:|---:|---|
| Contract price, offshore (w = 2.5) | 298,547.5 KRW/MWh | 298,547.5 | 0 | 298,547.5 | Reproduced (ceiling-implied) |
| Contract price, onshore (w = 1.2) | 179,345.2 | 179,345.2 | 0 | 179,345.2 | Reproduced (ceiling-implied) |
| Contract price, solar | 146,920 | 146,920 | 0 | 146,920 | Reproduced (observed award; see §3.1) |
| Post-contract merchant price | 129,378 KRW/MWh | 129,378 | 0 | 129,378 | Reproduced from raw EPSIS data |
| Levelised revenue, solar / onshore / offshore at 8% | 87.4 / 102.3 / 156.7 US$/MWh | same | 0 | same | Reproduced; revenue does not depend on the currency path |
| Coverage, solar, Korean | 0.92 | 0.92 | 0 | **1.09** | **Correction** |
| Coverage, onshore, Korean | 0.79 | 0.79 | 0 | **0.93** | **Correction** |
| Coverage, offshore, Korean (projects / LBNL) | 0.80 / 0.71 | same | 0 | **0.83 / 0.84** | **Correction** |
| Coverage, global (solar / onshore / offshore) | 1.28 / 1.41 / 1.11 | same | 0 | 1.35 / 1.49 / 1.16 | Correction via FOM |
| Break-even real rate, solar, Korean | 6.8% | 6.8% | 0 | **9.3%** | **Correction** |
| Break-even real rate, onshore, Korean | 4.8% | 4.8% | 0 | **7.0%** | **Correction** |
| Break-even real rate, offshore, Korean (projects / LBNL) | 4.5% / 3.0% | same | 0 | **5.1% / 5.4%** | **Correction** |
| Korean offshore median CAPEX | 4,550.2 US$/kW | 4,550.2 | 0 | 4,550.2 | Reproduced from the KRW amounts |

### 2.3 Offshore register

| Metric | Original | Recalc. | Diff. | Assessment |
|---|---:|---:|---:|---|
| Construction documented (net) | 749.1 MW | 749.1 | 0 | Reproduced |
| Award without construction | 4,252.0 | 4,252.0 | 0 | Reproduced |
| Total with milestones | 5,001.1 | 5,001.1 | 0 | Reproduced. On an awarded-MW basis it is 5,025.3 (+24.2), because the tracker's capacities differ from the awarded capacities |
| F1: documented financing | 390.0 | 390.0 | 0 | Reproduced; reclassified more precisely in §6 |
| F2a: preliminary steps | 752.0 | 752.0 | 0 | Reproduced (status of 19 Nov 2026 in §6) |
| F2b: no evidence found | 3,859.1 | 3,859.1 | 0 | Reproduced |
| No milestone | 17,643.5 | 17,643.5 | 0 | Reproduced |

---

## 3. Source-evidence register (summary)

The full register is `outputs/source_register.csv` and `outputs/a2_price_evidence.csv`, with file, page and literal
text for every item. Project-level sources are in `outputs/a3_offshore_register.csv`.

### 3.1 Auction prices: four evidence types

| Price | Evidence type | Source (page) | Can it be used as a feasibility benchmark? |
|---|---|---|---|
| Solar 146,920 KRW/MWh | **Observed auction price** | KEA, 2026 round 1 solar results, p. 1. 863,110 kW from 1,557 plants; results September 2026; "average winning price, SMP + 1 REC basis" | **Yes, the strongest benchmark.** It is a lower bound for the contract price: it excludes the low-carbon-module premium of up to +16,000 KRW/MWh (notice p. 14) and the weight of 1.2 for plants under 100 kW. Plants above 3 MW (weight 0.8) would get less. The averaging method is not stated. It sits at 99.5% of the 147,686 ceiling in an undersubscribed round (0.88:1) |
| Onshore 163,846 → 179,345 | **Ceiling-implied price** | KEA, 2025 H2 wind notice, p. 16; Annex 2 weight 1.2 | Upper bound only. No onshore award price has ever been published. It is the latest onshore ceiling, since the 2026 rounds were offshore only |
| Offshore 171,229 → 298,548 | **Ceiling-implied price** | KEA, 2026 H1 notice, p. 17 (ceiling and base SMP 86,350), p. 17 formula, p. 27 term; FAQ Q11, Q12 (worked example 255,000 reproduced) | Upper bound for weight-2.5 sites. Higher-weight sites can earn more (w = 3.70 gives 400,402) and lower bids earn less (85% of the ceiling gives 0.66 coverage). The 2026 H2 ceiling is 1.3% lower |
| Signed contract prices | **None public** | — | Not available |
| Realised revenues | **None public** | — | Not available |

### 3.2 Other checks
- **Regulation.** The REC weights (solar 1.2/1.0/0.8, onshore 1.2, offshore base 2.5) were confirmed in two archived
  versions of Annex 2. **Verification gap:** the Annex 2 of Notice 2025-3, which was in force on 30 March 2026, was not
  retrieved. The offshore text is identical in the versions immediately before and after it.
- **Online re-check (19 Nov 2026).** The 2026 H1 offshore results (30 June 2026; 5 projects, 1,786 MW) were published
  **without prices**. The 2026 H2 round (2.2 GW, notice of 30 October 2026) has no results yet; they are expected in
  late December. No onshore or offshore award price has been published.

---

## 4. Methodology and assumptions audit

### 4.1 Priority: converting LBNL's costs into 2025 money

**What the source does.**
- LBNL's Korean OCC and FOM are "derived … using Korea-specific data" from a KEEI LCOE study and National Assembly cost
  data (§3.4.3), so they are originally in won.
- They are presented in 2023 US dollars at "1218.36 KRW/USD, … the recent five-year average from 2019 to 2023"
  (§3.4.10). The OECD 2019–23 average, 1,217.34, confirms this rate.

| Path | Steps | 2025 KRW per 2023 LBNL dollar | Relative to A |
|---|---|---:|---:|
| A (original) | ×1.0566 (US CPI-U) → 2025 USD, then ×1,422.44 | 1,502.9 | 1.000 |
| **B (recommended)** | ×1,218.36 → 2023 KRW, then ×1.0449 (Korea CPI) → 2025 KRW | **1,273.1** | **0.847** |
| C (variant) | ×1,305.66 (OECD 2023 average exchange rate) → 2023 KRW, then ×1.0449 | 1,364.3 | 0.908 |

**Why path B is the right one.**
- The comparison is made in **2025 Korean won**, against KRW auction revenues. A cost first measured in won should be
  carried forward with the Korean price index and then converted.
- Path A routes a won cost through US inflation and the 2023–25 fall of the won (1,218 → 1,422 KRW/USD). That adds
  about 18% that never occurred in Korean prices.
- Path B is also the method Phase One already uses for the Korean offshore project median: nominal KRW, Korean CPI,
  then the 2025 exchange rate.
- **The two Korean offshore benchmarks then converge:** LBNL offshore OCC becomes **US$4,462/kW** against the
  five-project median of **US$4,550/kW**. Under path A they were US$5,267 and US$4,550.

**Remaining uncertainty.**
- Imported equipment (turbines, cables) is priced in foreign currency, so part of the cost may have tracked the
  exchange rate. Path C (a 2023 exchange rate) gives an intermediate result.
- The Korean CPI is a general index. A construction-cost index might have risen faster.
- Neither caveat restores path A. The correction lies between −9% (C) and −15% (B) on LBNL-based LCOEs.

**Effect at 8% real (path B):**
- LCOE: solar 94.7 → 80.2; onshore 129.4 → 109.7; offshore (LBNL) 220.2 → 186.6 US$/MWh.
- Coverage: 0.92 → 1.09; 0.79 → 0.93; 0.71 → 0.84.
- Break-even rates: 6.8 → 9.3%; 4.8 → 7.0%; 3.0 → 5.4%.
- Every set uses LBNL fixed O&M, so global and Korean-project coverage also rise by 0.03–0.08.
- Investment totals (Phase One) and annualised capital recovery (Phase Two) do **not** use LBNL costs, so they are
  unaffected.

### 4.2 LCOE inputs and conventions

| Check | Finding |
|---|---|
| CAPEX in 2025 US$/kW | IRENA is 2025 US$ (verified). Korean median is 2025 US$ (recomputed). LBNL needs path B (§4.1) |
| Capacity factors | LP central values 0.150 / 0.213 / 0.300 (LBNL: 0.138 calibrated / 0.20 / 0.294). Generation = 8.76 × CF in every formula |
| CRF | Correct. The annuity and explicit cash-flow LCOE agree to 10⁻⁹ |
| Real rates | 5/8/11% are applied as real rates to real costs. Correct |
| 30-year life | The same for all technologies, as in LBNL Table 2. The 25-year offshore case is a sensitivity only |
| Construction delay and IDC | Excluded from the base case and stated. CAPEX is a single outlay at COD. LBNL's CFF variant lowers offshore coverage from 0.83 to 0.78 and break-even from 5.1% to 4.4% |
| Double-counting | None found. FOM appears once. IDC is excluded from the base case, and IRENA's total installed cost probably already includes financing costs (executive summary, p. 9), so no CFF is applied to it |
| Taxes | The LCOE is **pre-tax**. The audit engine multiplied by LBNL's project-finance factor (1.081) reproduces LBNL's own 2023 LCOEs to within 0.5% (74.7 vs 74.4; 88.8 vs 88.5; 147.4 vs 146.8 US$/MWh; `a2_lbnl_crosscheck.csv`). Including tax effects would raise LCOE by about 5% and is a qualification to state |
| Mixed plant sizes | The solar OCC is LBNL's ">100 MW" value but the FOM is the "1 MW" value. The 2026 solar round averaged 554 kW per plant, so the OCC may understate small-plant costs. This is minor and should be stated |

### 4.3 Is the break-even rate the project IRR? (proof)

**Setting up the cash flow.** Per kW, take a stylised real cash flow valued at COD:
- t = 0: outlay **CF₀ = −C** (2025 real CAPEX);
- t = 1..n: **CFₜ = Rₜ·G − F**, where:
  - G = 8.76·CF is the generation in MWh per kW-year;
  - Rₜ is the real revenue per MWh;
  - F is the fixed O&M.

With v = 1/(1+r):

- NPV(r) = −C + Σₜ (Rₜ G − F) vᵗ
- LCOE(r) = (C + F Σvᵗ)/(G Σvᵗ) = (C·CRF + F)/G, because CRF = 1/Σvᵗ
- R̄(r) = Σ Rₜ vᵗ / Σ vᵗ (levelised revenue)

**The result.** It follows that **NPV(r) = G·Σvᵗ·[R̄(r) − LCOE(r)]**. Since G·Σvᵗ > 0:

> NPV(r*) = 0 ⇔ R̄(r*) = LCOE(r*) ⇔ coverage(r*) = 1.

So the break-even rate **is** the IRR of this cash flow. The IRR is unique because CF₀ < 0 and every CFₜ > 0, giving a
single sign change.

**Numerical check.** The IRR, solved directly, equals the break-even rate in all 14 cases (difference 0.0000;
`a1_irr_equivalence.csv`).

**How each timing issue is treated:**
- **Valuation date.** Moving every flow s years earlier (to 2025) multiplies NPV, PV(revenue) and PV(cost) by vˢ > 0.
  So the IRR, LCOE and coverage are unchanged. This is confirmed numerically for s = 2, 3 and 5
  (`a1_valuation_date_test.csv`). The condition is that CAPEX is the same real amount whenever it is spent, i.e. no
  real cost escalation or learning between 2025 and COD. That is an assumption to state.
- **Inflation before COD.** It enters only through Rₜ: the nominal price, fixed in Y₀, is deflated over (Y₀ − 2025) + L
  years. This is a revenue effect and is applied consistently.
- **Construction-period spending.** The base case puts all CAPEX at COD. If CAPEX is spent in earlier years, the true
  IRR is lower. The CFF variant approximates this.
- **Timing convention.** End-of-year discounting is used, with the year's price deflated to its start. The effect is
  under 1%.

**What the break-even rate is not:**
- It is not an **equity IRR**. With about 80–85% debt at Korean policy-loan rates, equity returns can exceed the project
  IRR.
- It is not an **after-tax** return.
- It is not a **nominal** return. At 2% inflation the nominal equivalent is (1 + r*) × 1.02 − 1: 5.1% real ≈ 7.2%
  nominal.
- It is not a **payback year**.

**Payback, kept separate (path B; years after COD):**

| Case | Simple payback | Discounted payback at 8% real |
|---|---|---|
| Solar, Korean | 10 | 22 |
| Onshore wind, Korean | 12 | none within 30 years |
| Offshore wind, Korean | 13 | none within 30 years (coverage < 1) |

### 4.4 Revenue model checks

| # | Question | Finding |
|---|---|---|
| 1 | 20-year term supported? | **Yes.** It runs from the contract date, or from COD if COD is later (notice p. 27; FAQ Q11). It "may be shortened or extended if necessary" |
| 2 | Nominal or indexed? | **Nominal, not indexed.** The contract is fixed at signing. It changes only if the weight is re-set or the price is reduced for delay (FAQ Q13) |
| 3 | 2% inflation consistent? | **Yes**, applied only to the nominal contract price. Korean CPI rose 2.3% in 2024 and 2.1% in 2025. LBNL also uses 2.0% |
| 4 | Lags of 1/3/4 years? | Applied correctly. The offshore lag of 4 years is **optimistic for newer projects**. Award-to-COD: Nakwol about 3 years (full COD targeted December 2026); Jeonnam 1 about 3; Sinan Wui 5.2 (February 2029); Gochang 5.7 (August 2029); Wandogeumil 6 (December 2029). Lag +2 years lowers offshore coverage by 0.03 |
| 5 | Post-contract price | 129,378 KRW/MWh reproduced from the raw EPSIS data. It includes the 2022–23 price spike. Excluding those years gives 108,024 (2025 alone: 112,678); coverage falls by only 0.01–0.02. Zero post-contract revenue lowers coverage by 0.06–0.15 |
| 6 | Exchange rate | One 2025 rate throughout. The LBNL price-year path is wrong (§4.1) |
| 7 | 2025 real money | Yes, for both revenue and cost |
| 8 | Discounting conventions | Comparable (§4.3) |
| 9 | 20-year contract inside a 30-year life | Handled correctly. **Note:** a longer contract can *reduce* coverage (25-year term: solar 1.09 → 1.06), because by years 21–25 the inflation-eroded contract price is below the real merchant price |

---

## 5. Sensitivity and break-even audit

Offshore wind, Korean project cost, 8% real, corrected currency path: central coverage **0.83**, break-even **5.1%**.
Ranked by effect on coverage (`a1_tornado.csv`):

| Assumption | Coverage | Break-even |
|---|---:|---:|
| Capacity factor 0.42 (best sites) | 1.16 | 10.4% |
| Capacity factor 0.233 | 0.64 | 1.6% |
| Bid at 85% of ceiling | 0.66 | 2.4% |
| REC weight 3.0 | 0.94 | 6.9% |
| Inflation 1% / 3% | 0.92 / 0.75 | 6.7% / 3.7% |
| Lag 0 / +2 years | 0.89 / 0.80 | 6.2% / 4.6% |
| CAPEX × CFF (IDC) | 0.78 | 4.4% |
| No post-contract revenue | 0.77 | 2.8% |
| Contract term 15 / 25 years | 0.80 / 0.84 | 4.5% / 5.4% |
| Currency path A (original) | 0.80 (LBNL: 0.71) | 4.5% (LBNL: 3.0%) |

**Solar** (Korean, corrected): central 1.09. The range is 0.94 (no post-contract revenue) to 1.19 (with the module
premium). Weight 0.8 gives 1.01.

**Onshore wind** (Korean, corrected): central 0.93. The range is 0.76 (low capacity factor) to 1.01 (1% inflation). At
85% of the ceiling it is 0.80.

**The assumptions that matter most:**
1. Site quality: capacity factor and REC weight.
2. The actual bid price relative to the ceiling, which is unobserved.
3. The cost of capital.
4. The currency conversion of the Korean costs (this audit's correction).

Inflation and lags are second-order. The post-contract price assumption is not decisive.

---

## 6. Project financing audit (status as of 19 November 2026)

The register and status file are `outputs/a3_offshore_register.csv` and
`sources/project_status_check_2026-11-19.csv`. They give each project's developer, award date, construction and
financing stage, URL, evidence date and check date.

| Project (MW, net) | Stage on 19 Nov 2026 | Financing class (audit) | Evidence |
|---|---|---|---|
| Sinan Wui (390.0) | Construction started 16 July 2026; COD January–February 2029 | **Verified.** PF loan agreement **signed 9 April 2026**: KRW 2.89tn debt (2.50tn senior from 18 lenders including the state industry fund; 0.39tn subordinated) and 0.51tn equity, drawn down as construction progresses. No formal "financial close" notice exists, so it is described as a *signed financing commitment* | **Current.** The register's 15 July 2026 date is later than the signing; the 2025 "halted" report is superseded |
| Yeonggwang Nakwol (359.1) | 97.5% built; 61 of 64 turbines installed; full COD targeted December 2026 | **Not publicly verified.** No financing document was found, yet construction is nearly complete | Current. The clearest proof that *missing evidence ≠ missing finance* |
| Jeonbuk Gochang (76.0) | EPC contract signed; **construction start announced for November 2026**; COD August 2029 | **Under discussion** (a regional-fund support framework; no loan agreement) | Register status "delayed (undated)" is **out of date** |
| Wandogeumil 1 and 2 (600.0) | Not started; main works 2027; COD target December 2029 | **Under discussion.** Arranger appointed June 2026; PF close targeted around the turn of 2026/27 | Current |
| Yeosu Geumodo (152.0; awarded 160) | Awarded June 2026 | **Under discussion** (investment decision targeted December 2027) | Current |
| Anma 1 and 2 (532.0) | **Stalled.** Site overlaps a defence test area; supplier contracts suspended or terminated; owner seeking a sale | **Under discussion but stalled** (arrangers named April 2026) | **Adverse.** The register showed no adverse signal; that is out of date |
| Taean (504.0) | Not started; cable reservation agreement November 2026; COD 2030 | Not publicly verified | Current |
| Haeuli 2 (495.0; awarded 532), Hanbit (344.0; awarded 340) | Awarded June 2026 | Not publicly verified | Current (award only) |
| Six other 2023–25 awards (1,149.0) | Award only | Not publicly verified | Register only; no newer evidence found |
| Firefly (750.0, excluded) | Award failed (no REC contract); licence returned | **Failed or withdrawn** | Current; the only confirmed failure at award stage |

**What each total means:**
- **Documented financing coverage:** 390 / 22,644.6 = **1.7%**. This is the share of the required capacity with a
  verified financing commitment. **It is not a financing deficit:**
  - Nakwol is evidently funded;
  - 828 MW is in active financing discussions (Wandogeumil, Geumodo, Gochang), and a further 532 MW (Anma) is in
    stalled discussions;
  - most developers do not publish financing.
- **Construction started or announced:** 825 MW = 3.6% of the requirement.
- **Construction or award milestones:** 5,001 MW = 22.1%; 4,469 MW (19.7%) if the stalled Anma is excluded.

**Limits of the public evidence:**
- Most status evidence is secondary press. Developer and lender documents are rarely public.
- Tracker capacities differ from awarded capacities by up to ±37 MW per project (+24 MW net).
- "Completion" (Jeju Hanlim, December 2025) is not the same as a full year of operation.

---

## 7. Recommendations

**Keep, as reproduced:**
- Investment totals (US$88.3 / 115.0 / +26.7bn; +35.2bn at Korean offshore cost). They do not use LBNL costs.
- The annualised capital recovery.
- The contract-price formula and the 298,548 and 179,345 results, labelled as ceiling-implied.
- The solar award benchmark.
- The merchant price.
- All offshore register totals.
- The comparability of LCOE and revenue, and the break-even method.

**Correct:**
1. Convert LBNL costs via path B.
2. Update every Korean-cost LCOE, coverage and break-even figure in Section 3.5, Table 4 and Appendix D (D.3, D.5), and
   the LBNL installed-cost row in Table D.3 to 896 / 1,837 / 4,462 US$/kW.
   - Section 3.5's sentence "These revenues cover global costs but not Korean costs" no longer holds for solar.
   - "0.71–0.80 … 3–4.5%" should become about **0.83 … about 5% real**.

**Justify more strongly:**
- The offshore lag of 4 years: recent projects take 5–6 years.
- The pre-tax LCOE: state it, or apply the project-finance factor of about 1.08.
- No real CAPEX escalation between 2025 and COD.
- The mixed-size solar inputs.

**Qualify:**
- Solar revenue is a **lower bound** (no module premium).
- Wind revenue is an **upper bound** for weight-2.5 sites.
- Break-even rate = real, pre-tax, unlevered project IRR; it is not an equity or nominal return.
- "0.39 GW documented financing" should be described as a *signed project-finance agreement (April 2026)*, not
  "financial close".

**Add (delivery evidence):**
- Anma's stall.
- Gochang's construction start.
- Nakwol's near-completion.
- The IEA's 2026–30 Korean offshore outlook of 1.7 GW, from the Seoul Economic Daily report; cite the IEA report itself
  if it can be retrieved.

**Additional evidence needed before submission:**
- Wind award prices (KEA does not publish them; a freedom-of-information request is possible).
- The Notice 2025-3 Annex 2 file.
- Primary documents for Sinan Wui's PF agreement (FSC or KDB release).
- Results of the 2026 H2 offshore round, due in late December.

---

## 8. Reproducibility

```bash
cd ~/Documents/korea-2035-research
source /opt/miniconda3/etc/profile.d/conda.sh && conda activate korea2035
python audit/economic_feasibility_2026-11/scripts/run_audit.py   # runs A1-A3 and the hash check; prints "changed: none"
```

| Script | Inputs | Outputs |
|---|---|---|
| `common.py` | Raw OECD CPI and exchange rates, FRED CPI-U, raw EPSIS SMP HTML, archived source text (`sources/text/`, extracted with pypdf) | Shared parsers and finance functions |
| `a1_lcoe_revenue.py` | The above plus the LP capacity-factor register and the Phase One Korean cost amounts | `a1_inputs_traced`, `a1_currency_paths`, `a1_lcoe`, `a1_revenue_coverage`, `a1_irr_equivalence`, `a1_valuation_date_test`, `a1_sensitivity`, `a1_tornado`, `a1_merchant_prices`, `a1_korean_offshore_cost_recomputed`, `a1_reconciliation` |
| `a2_auction_prices.py` | Archived KEA notices, results and FAQ text | `a2_price_evidence` (with pages), `a2_price_reproduction`, `a2_lbnl_crosscheck` |
| `a3_offshore_register.py` | Phase 2B evidence ledger and projects, Phase Three flags (for comparison), status check of 19 Nov 2026 | `a3_reconciliation`, `a3_offshore_register`, `a3_financing_classes_audit`, `a3_coverage_shares` |
| `run_audit.py` | `baseline/tracked_hashes_before.txt` | `input_hashes.csv`, and a no-change check across 786 files |

The SHA-256 hashes of the key raw inputs are in `outputs/input_hashes.csv`.

---

## 9. Economic feasibility judgement, and the verdict for Section 3.5

**1. Can expected revenues recover costs?** At Korean costs (corrected) and 8% real:
- **Solar recovers** (1.09).
- **Onshore wind nearly recovers** (0.93; break-even 7.0% real).
- **Offshore wind does not** (0.83–0.84) **even at the auction ceiling**. At realistic bids below the ceiling it falls
  further (0.66 at 85% of the ceiling).
- Offshore recovery depends on site quality: a capacity factor of about 0.35 or more, or a REC weight of 3 or more.

**2. What financing conditions are required?** Offshore wind needs a blended real cost of capital of about **5% or less**
(about 7% nominal).
- That is achievable with high leverage (80–85%) at policy-backed debt rates, as Sinan Wui shows: state industry fund,
  domestic lenders and a public-utility sponsor.
- LBNL's own Korean assumption (4.5% nominal WACC, about 2.5% real) would clear it comfortably.
- Commercial, risk-priced capital at 8% real or more would not.
- **Conclusion:** offshore wind is financeable, but only with policy-linked finance or better-than-minimum sites.

**3. Does the pipeline support delivery by 2035?** **Not on current evidence.**
- Of the 22.6 GW required:
  - 22% has construction or award milestones;
  - 3.6% has construction started or announced;
  - 1.7% has a signed financing commitment.
- One large awarded project (Anma, 0.53 GW) has stalled.
- Observed award-to-COD intervals for recent projects are 5–6 years, so capacity awarded after about 2029–30 is unlikely
  to operate by 2035.
- The required award pace (2.5–4.4 GW a year) exceeds 2023–25 awards (0.7–1.9 GW a year). 2026 will reach about 4 GW
  only if the H2 round fills.
- The IEA's latest outlook expects just 1.7 GW of Korean offshore completions in 2026–30.
- **Delivery, not unit economics, is the binding constraint.**

**Verdict for Section 3.5.** The analysis is **sufficiently reliable to support Section 3.5 once the currency correction
is applied.**

- **Use with confidence:**
  - investment totals and annualised recovery;
  - the auction-formula results, labelled ceiling-implied;
  - the solar award benchmark;
  - the merchant price;
  - all offshore pipeline and financing totals;
  - the LCOE/coverage method and the break-even = IRR interpretation.
- **Correct before use:** all Korean-cost LCOE, coverage and break-even figures (§2, §4.1). The direction of the
  argument holds, but the magnitudes change, and the solar and onshore conclusions change.
- **Use with qualifications:**
  - wind revenues are upper bounds;
  - solar revenue is a lower bound;
  - LCOE is pre-tax;
  - the offshore lag may be optimistic;
  - financing evidence is limited to public documents;
  - Anma has stalled and Gochang has advanced since the register snapshot.
