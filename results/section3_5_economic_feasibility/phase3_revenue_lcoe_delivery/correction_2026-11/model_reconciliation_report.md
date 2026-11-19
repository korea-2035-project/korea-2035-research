# Phase Three model correction (November 2026): reconciliation report and Section 3.5 readiness

- **Baseline:** commit `d8b816b`, the independent audit.
- **Pre-correction outputs:** archived in `../archive/pre_correction_d8b816b/` (SHA-256 manifest).
- **Status evidence:** dated 19 November 2026.
- **Not modified:** the essay, `main.tex`, Section 3.5, Table 4, Appendix D, `essay_integration/` and the audit.

## 1. The error

LBNL's Korean costs (Moon, Baik and Park 2025) are Korean-won-derived. §3.4.3 says the OCC is "derived … using
Korea-specific data", and §3.4.10 states that the costs are "expressed in USD at 1218.36 KRW/USD (2019–23 average)".

The model treated those dollar values as if they were US costs:
- it inflated them with **US CPI-U** (×1.0566);
- it then converted them to won at the 2025 exchange rate (1,422.44).

The cost was therefore carried through US inflation and the 2023–25 depreciation of the won, which never occurred in
Korean prices. One LBNL dollar became 1,503 KRW (2025) instead of 1,273 KRW: **+18%**.

## 2. The correction (`phase3_lcoe.lbnl_conversion()`; nothing hard-coded)

| Step | Value | Source |
|---|---:|---|
| LBNL 2023 USD × LBNL exchange rate → 2023 KRW | ×1,218.36 | Moon et al. (2025) §3.4.10; new input row `lbnl_fx_krw_per_usd` |
| × Korea CPI 2025 / 2023 → 2025 KRW | 122.9221 / 117.6354 = 1.044941 | `data/economics/raw/oecd_cpi_kor_annual.csv` |
| ÷ OECD 2025 exchange rate → 2025 USD | 1,422.4408 | Phase One exchange-rate file |
| **Factor applied** | **0.895021** (previously 1.056585) | derived |

**Where the factor is applied:**
- LBNL OCC: 1,001 / 2,053 / 4,985 → **895.9 / 1,837.5 / 4,461.7** US$/kW.
- LBNL FOM: 29 / 46 / 105 → **25.96 / 41.17 / 93.98** US$/kW-yr.

**Checks on the conversion:**
- The FOM/OCC ratios are preserved, showing that only one conversion is applied.
- No US CPI is applied, and the 2025 exchange rate is applied once.
- The source values are unchanged in `lcoe_inputs.csv`; only the notes and two new input rows were added.
- The full trace is in `currency_conversion_trace.csv`.

**What it applies to.** The LBNL FOM is used in **every** cost set, so global-cost results change too (refinement 1).
Unchanged:
- IRENA CAPEX (667 / 976 / 2,931);
- the Korean five-project offshore median (4,550.23);
- VOM, the capacity factors, revenues and all investment totals.

## 3. Changes: original vs corrected (all reconcile with the independent audit)

Every figure below matches the audit's path-B result to within 10⁻⁹; the break-even rates match to within 10⁻⁹.
`reconciliation.csv` contains 68 rows: 64 "matches audit" and 4 "investment unchanged". Full-precision values are in
`corrected_economic_results.csv`.

### LCOE (2025 US$/MWh; original → corrected)

| Technology / cost basis | 5% | 8% | 11% |
|---|---|---|---|
| Solar, global | 56.26 → 52.70 | 68.31 → **64.75** | 81.59 → 78.03 |
| Solar, Korean (LBNL) | 75.57 → 64.02 | 94.68 → **80.21** | 115.74 → 98.04 |
| Onshore wind, global | 60.14 → 56.15 | 72.59 → **68.60** | 86.30 → 82.32 |
| Onshore wind, Korean (LBNL) | 101.78 → 86.21 | 129.45 → **109.65** | 159.93 → 135.48 |
| Offshore wind, global | 114.77 → 108.31 | 141.28 → **134.83** | 170.50 → 164.05 |
| Offshore wind, Korean projects (US$4,550/kW) | 154.85 → 148.39 | 196.01 → **189.56** | 241.37 → 234.92 |
| Offshore wind, Korean (LBNL) | 172.59 → 146.20 | 220.24 → **186.57** | 272.75 → 231.04 |

### Revenue coverage and break-even rate

The break-even rate is a stylised **real, pre-tax, unlevered project IRR**, with CAPEX at COD. It equals the IRR solved
directly from the cash flow (to within 10⁻⁷).

| Technology / cost basis | Coverage 5% | Coverage 8% | Coverage 11% | Break-even real rate |
|---|---|---|---|---|
| Solar, global | 1.537 → 1.641 | 1.279 → **1.349** | 1.083 → 1.133 | 12.58% → **13.39%** |
| Solar, Korean | 1.144 → 1.351 | 0.923 → **1.089** | 0.764 → 0.902 | 6.84% → **9.31%** |
| Onshore wind, global | 1.664 → 1.783 | 1.409 → **1.491** | 1.208 → 1.267 | 15.16% → **16.04%** |
| Onshore wind, Korean | 0.983 → 1.161 | 0.790 → **0.933** | 0.652 → 0.770 | 4.78% → **7.01%** |
| Offshore wind, global | 1.305 → 1.383 | 1.109 → **1.162** | 0.952 → 0.989 | 10.00% → **10.79%** |
| Offshore wind, Korean projects | 0.967 → 1.010 | 0.799 → **0.827** | 0.672 → 0.691 | 4.50% → **5.14%** |
| Offshore wind, Korean (LBNL) | 0.868 → 1.025 | 0.711 → **0.840** | 0.595 → 0.702 | 3.01% → **5.35%** |

Levelised real revenue is unchanged at 8%: **87.38 / 102.29 / 156.68 US$/MWh** (124,293 / 145,496 / 222,866 KRW/MWh).

### Payback (new output: `payback_periods.csv`; central revenue case; years after COD)

| Case | Simple | Discounted at 5% | Discounted at 8% | Discounted at 11% |
|---|---:|---:|---:|---:|
| Solar, global / Korean | 7 / 10 | 9 / 14 | 11 / 22 | 16 / none |
| Onshore wind, global / Korean | 6 / 12 | 8 / 20 | 9 / none | 11 / none |
| Offshore wind, global / Korean projects / LBNL | 8 / 13 / 13 | 11 / 29 / 26 | 14 / none / none | none |

"None" means the investment is not paid back within 30 years. Payback is reported separately from the IRR and from the
break-even rate.

### Sensitivities: coverage at 8% real, Korean costs (corrected)

| Change | Solar | Onshore | Offshore (projects / LBNL) |
|---|---:|---:|---:|
| Central | 1.089 | 0.933 | 0.827 / 0.840 |
| Inflation 1% / 3% | 1.173 / 1.016 | 1.015 / 0.861 | 0.919 / 0.746 |
| Price lag 0 / +2 years (construction delay) | 1.108 / 1.053 | 0.983 / 0.901 | 0.890 / 0.797 |
| Contract term 15 / 25 years | 1.117 / 1.064 | 0.939 / 0.923 | 0.800 / 0.840 |
| Post-contract price: 2025 SMP / 2018–25 excluding 2022–23 / zero | 1.071 / 1.066 / 0.944 | 0.919 / 0.915 / 0.827 | 0.819 / 0.816 / 0.765 |
| Capacity factor low / high | 1.023 / 1.162 | 0.764 / 1.004 | 0.642 / 1.157 |
| REC weight: solar 0.8; offshore 3.0 | 1.012 | – | 0.935 / 0.950 |
| Bid at 85% of the ceiling | – | 0.797 | 0.662 / 0.673 |
| Solar low-carbon module premium (+16,000; upper bound) | 1.192 | – | – |

### Which outputs changed and which did not

**Changed:**
- `lcoe_results.csv`, `required_revenue.csv`, `recovery_period_stress.csv`, `revenue_coverage.csv`,
  `breakeven_rate.csv` and `revenue_coverage_sensitivity.csv`: the currency correction, plus new sensitivity rows.
- `fx_cpi_used.csv`: new trace rows.
- `offshore_project_evidence_flags.csv`: new 19 November 2026 columns only.

**Added:**
- `payback_periods.csv`
- `offshore_financing_status_2026-11-19.csv`

**Unchanged:**
- `contract_revenue_cases.csv`, `merchant_reference.csv` and `revenue_benchmarks_converted.csv`;
- `offshore_financing_split.csv`, `offshore_reconciliation.csv`, `offshore_indicative_exposure.csv` and
  `offshore_award_pace.csv` (the register-snapshot basis, kept for the 0.75 GW verification);
- `mincost_check.csv`;
- all Phase One and Two, Phase Five, Section 3.3/3.4 and LP outputs, the Phase 2 register and ledger, and the raw
  sources (all identical to `d8b816b`; `regression_checks.csv`).

**Investment is unchanged and does not use LBNL costs:**
- US$88.29bn (plan) and US$114.95bn (accelerated);
- +US$26.66bn at IRENA costs;
- +US$35.16bn with Korean offshore costs.

## 4. Offshore evidence update (19 November 2026)

Sources: `offshore_financing_summary_2026-11-19.csv` and the overlay `data/economics/phase3/offshore_status_update_2026-11-19.csv`.

| Category | MW (net of 2025 operation) | Meaning |
|---|---:|---|
| Required 2026–35 (accelerated) | 22,644.6 | Annual LP |
| Construction confirmed | 749.1 | Sinan Wui (390; construction started 16 July 2026) and Nakwol (359.1; 97.5% built, full COD targeted December 2026) |
| Construction start announced, not yet confirmed | 76.0 | Gochang (EPC contract signed; start announced for November 2026; COD August 2029) |
| Auction award only | 4,176.0 | 15 projects. An award is **not** evidence of financing |
| **Total with construction or award milestones** | **5,001.1** | Unchanged; each project counted once |
| No award or construction milestone | 17,643.5 | Needs future awards |
| F1: financial close confirmed | 0 | No formal financial close has been announced |
| F1: financing commitment documented | **390.0** | Sinan Wui's signed PF agreement, 9 April 2026 (KRW 2.89tn debt; 0.51tn equity) |
| F2a: preparatory financing only | **1,360.0** (was 752.0) | Wandogeumil 1 and 2 (arranger); Geumodo (FID target 2027); **added:** Anma 1 and 2 (arrangers named) and Gochang (support framework) |
| F2b: financing not publicly verified | **3,251.1** (was 3,859.1) | Includes Nakwol, which is evidently funded; this is **not** "unfinanced" |
| F3: failed or withdrawn | 750.0 | Firefly (REC contract not signed; licence returned); terminal, outside the 5.0 GW |
| Adverse signal (a separate dimension) | 532.0 | Anma 1 and 2: defence test-area permit conflict, supplier contracts suspended or terminated, owner seeking a sale |
| **Documented financing coverage** | **1.72%** (390 / 22,644.6) | Evidence coverage, **not** a financing deficit |

**What changed and why:**
- **F2a +608 MW and F2b −608 MW:** current evidence shows preparatory financing steps for Anma and Gochang.
- **Gochang** moved from award-only to "construction announced".
- **Sinan Wui's** commitment date is now 9 April 2026, not 15 July. The 2025 "halted" report is superseded.

**Unchanged:** the 5,001.1 MW milestone total, the 390 MW F1 total and the 22,644.6 MW requirement.

The register-snapshot classes stay in the original columns, so the earlier verification remains reproducible.

## 5. Does the corrected model reproduce the audit?

**Yes.**
- All 21 LCOE cells, 21 coverage cells and 7 break-even rates match the audit's independent path-B code to within
  10⁻⁹.
- The paybacks match too: Korean solar has a simple payback of 10 years and a discounted payback of 22 years at 8%.
- No discrepancy needed investigating.

**Regression checks (`regression_checks.csv`):**
- 0 files changed outside the correction scope;
- the essay integration and the audit are untouched;
- the 207.45 TWh target and λ* = 1.3019 (30.19%) appear in unchanged files;
- all 62 protected files are unchanged (`phase3_run_all.py`).

**Tests:** the full suite passes (see the commit message). It includes 10 new tests in
`tests/test_economic_phase3_currency_correction.py`.

**Known downstream effect (intended).** 23 of the 55 numbers in the *unrevised* essay draft
(`essay_integration/check_numbers.py`) are now stale; they are listed in `essay_claims_now_stale.csv`. They are all
LCOE, coverage or break-even figures in Section 3.5, Table 4 and Appendix D.

Still valid in the draft:
- the investment, contract-price, revenue, merchant-price and register totals;
- the F2a/F2b figures in Appendix D.6, which are the *snapshot* basis (752 / 3,859.1). The current basis is 1,360 /
  3,251.1, and Appendix D.6 should state which basis it uses.

## 6. Section 3.5 readiness

**Verdict: ready for integration.** The corrected results are verified, reproducible and internally consistent:
- they are derived from documented inputs;
- an independent implementation reproduces them exactly;
- the regression checks are clean;
- the pre-correction state is archived.

**Results suitable for inclusion (8% real, unless stated):**
- **Investment:** US$88.3bn → US$115.0bn (+US$26.7bn), or about +US$35.2bn with Korean offshore costs. Unchanged.
- **Korean-cost coverage:**
  - solar **1.09**, break-even **9.3%**;
  - onshore wind **0.93**, break-even **7.0%**;
  - offshore wind **0.83–0.84**, break-even **about 5.1–5.4%**.
- **Global-cost coverage:** 1.35 / 1.49 / 1.16.
- **Revenue bases:** solar 146,920 KRW/MWh (observed award average); onshore 179,345 and offshore 298,548 KRW/MWh
  (ceiling-implied; weights 1.2 and 2.5).
- **Offshore delivery:** 22.6 GW required; about 5.0 GW with milestones, of which 0.75 GW is under confirmed
  construction and 0.08 GW has construction announced; 0.39 GW with a signed financing commitment (1.7%); 1.36 GW with
  preparatory steps only; 0.53 GW (Anma) stalled.

**Qualifications to state:**
1. The break-even rate is a stylised real, pre-tax, unlevered project IRR. It is not an equity, after-tax or nominal
   return.
   - Financing comparisons should use a **project-level WACC**. One example is LBNL's assumed Korean renewable WACC:
     4.5% nominal ≈ **2.45% real** (80% debt at 4.4%, 8% return on equity, 19% tax).
   - All corrected Korean break-even rates exceed it: offshore 5.1–5.4%, onshore 7.0%, solar 9.3%. So all three would
     recover costs at a WACC like LBNL's, and offshore would not at 8% real.
   - Sinan Wui's actual WACC is not public and must not be inferred from its debt rate.
2. Wind revenues are ceiling-implied **upper bounds** (award prices are unpublished). Solar revenue is a **lower bound**
   (the module premium of up to +16,000 KRW/MWh is excluded).
3. The LCOE is pre-tax. LBNL's project-finance factor (about 1.08) would raise LCOE by about 5%.
4. The offshore price lag of 4 years may be optimistic for newer projects, which take 5–6 years from award to COD.
   With a 2-year delay, offshore coverage falls to 0.80–0.81.
5. Korea CPI is a general price index. Path C of the audit (the 2023 exchange rate) would give a smaller correction
   (−9% rather than −15%). Path B is used because it follows LBNL's stated method.
6. Financing evidence is public evidence only. Missing evidence is not a financing failure.
7. The REC annex in force on 30 March 2026 is verified indirectly, from the versions immediately before and after it.

**For the next step (essay revision, not done here):** update the 23 stale numbers. Revise the sentence "revenues cover
global costs but not Korean costs": with corrected costs, solar recovers Korean costs at 8%, onshore wind nearly does,
and offshore wind does not. Add the stage and financing distinctions above to Appendix D.6.
