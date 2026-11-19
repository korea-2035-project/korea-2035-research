# Phase Three verification and essay integration: report

- **Repository:** `~/Documents/korea-2035-research`.
- **Baseline for this step:** `f0734cf` (test correction). The full state is in `baseline/state_before.txt`.
- **Original manuscript:** `~/Downloads/South_Korea_2035_Consolidated_Overleaf/main.tex`, SHA-256 `a2803418…`. It was
  **not modified**; this is checked by hash before and after.
- **Revised manuscript:** `~/Downloads/South_Korea_2035_Consolidated_Overleaf_revised/main.tex` (Overleaf-ready, with
  figures). An identical copy is in `essay_integration/manuscript/`.

## 1. Evidence verification (Step One)

### A. REC-weighted auction price: Verified (with one limitation)
- **Applicable rules.** The rules in force on the 2026 H1 auction notice (30 Mar 2026) were RPS guideline MCEE Notice
  2025-3 (2 Oct 2025), Annex 2.
  - Its offshore provisions are **verified indirectly**. The 2025-3 annex file could not be retrieved, but the offshore
    text and the six weight equations are identical in the preceding version (MOTIE 2025-79, read from the HWP) and the
    following version (MCEE 2026-233, read from the HWPX).
  - Notice 2025-3's own supplementary provisions concern bioenergy only.
- **REC weight.** Minimum 2.5 for non-coastal offshore wind (coastal 2.0). Distance and depth composites raise it,
  e.g. to 3.70 at 30 km and 30 m; the theoretical limit is 4.9. Confirmed at facility certification; not published per
  project.
- **Reference price and ceiling.** 86,350 KRW/MWh (reference SMP) and 171,229 KRW/MWh (2026 H1 fixed-bottom mainland
  ceiling) are both on the "SMP + 1 REC" bid basis (KEA notice p.17).
- **Formula.** `P = 86,350 + (bid + preference − 86,350) × w` (notice p.26; FAQ Q12).
- **Settlement.** The REC payment `(P − SMP)/w` per REC on `w` REC/MWh gives revenue per MWh equal to *P*. The REC
  payment is floored at 0, and SMP settlement is capped at *P* for wind winners from 2023 (FAQ Q21). *P* is nominal, not
  indexed, and runs 20 years from COD.
- **Reproduced.** 86,350 + 84,879 × 2.5 = **298,547.5 KRW/MWh**. This is the contract price implied by a ceiling bid
  for a weight-2.5 project. It is **not** an observed winning bid, a signed contract or realised revenue. Wind award
  prices are unpublished.
- **Use in the essay.** Only as a conditional, ceiling-implied benchmark: labelled in Table 4 and Appendix D.4, and never
  as observed profitability.

### B. Offshore project evidence: reconciled (`../verification/offshore_075gw_reconciliation.md`)

| Figure | MW | Meaning | Quotable in essay? |
|---|---:|---|---|
| C1 construction-evidenced | 749.1 | Sinan Wui 390.0 + Nakwol 359.1 (net of 5.7 MW operating since Dec 2025) | Yes, as "0.75 GW" (Section 3.4, unchanged) |
| Construction milestone, gross | 754.8 | Same two projects, including Nakwol's 5.7 MW 2025 unit | No (superseded by the net figure) |
| F2a preliminary financing | 752.0 | Wandogeumil 1–2 (arranger mandate), Geumodo (FID target) | Described in words only ("other awards…"), to avoid a third "0.75" |
| Firefly (terminal) | 750.0 | Award lost; REC contract not signed | Yes, as a named example |
| Construction/award pipeline | 5,006.8 gross / **5,001.1 net** | Each project counted once | Yes, as "approximately 5.0 GW" |
| F1 documented financing | 390.0 | Sinan Wui (MCEE release, Jul 2026) | Yes, "0.39 GW" |
| Requirement | 22,644.6 | Accelerated additions 2026–35 | Yes, "22.6 GW" |

**What each figure is.** Construction, award, preliminary financing, financial close and 2025 operation are separate
classes.
- C1 rests on dated construction records, not on modelling assumptions. The 390/359 split is the commissioning-date
  basis, not the evidence class.
- Missing financing evidence (F2b, 3,859.1 MW) is not evidence of failure.

**Sinan Wui chronology:**
1. Dec 2023: auction award (secondary).
2. 2025: undated press report, "halted (vessels)" (pre-construction).
3. 15–16 Jul 2026: financing arranged (85% debt from 18 domestic lenders) and construction-start ceremony (MCEE,
   primary).
4. COD target Jan 2029.

Latest status: construction started.

### C. Cost and currency assumptions: confirmed; one description corrected

| Item | Verified value and source | Treatment |
|---|---|---|
| IRENA installed costs | 667 / 976 / 2,931 US$/kW, 2025 (IRENA 2026, Fig. S1) | Global benchmark |
| Korean offshore cost | 4,550 US$/kW: median of five projects, nominal KRW → 2025 KRW (OECD Korea CPI) → US$ | Benchmark (n = 5, mixed scopes) |
| LBNL Korean costs | OCC 1,001 / 2,053 / 4,985 and FOM 29 / 46 / 105 (2023 US$) (Moon, Baik & Park 2025, Tables 2–3) | ×1.0566 to 2025 US$ |
| CPI-U 2023→2025 | 321.943 / 304.702 = 1.0566 (BLS CPIAUCNS via FRED) | **2025 is the mean of 11 published months** (October 2025 not published); 2023 is a 12-month mean |
| FX | 1,422.44 KRW/US$ (OECD 2025 annual average) | All KRW conversions |
| Rates | 5 / 8 / 11% real (illustrative); LBNL 2.45% real as reference | Real rates with real costs; nominal contract prices deflated at 2% |

**Correction.** `appendix_C_economic_methods.md` described the factor as "US CPI-U 2023→2025" without the 11-month
caveat; the caveat has been added (text only).
- `fx_cpi_used.csv` and `README_reproduce.md` already stated it.
- Appendix D states it.
- **No LCOE or coverage value changes.**

## 2. Reproduction (Step Two)
- **Reproduction script.** `scripts/economics/phase3_run_all.py` exits 0: source hashes are verified and 62/62
  protected files are unchanged. No new optimisation was run.
- **Number check.** `check_numbers.py` checks **55 economic claims** across Section 3.5, Tables 3–4 and Appendix D
  against the output files. All match at the printed rounding and appear in the LaTeX
  (`economic_claims_evidence_table.csv`).
- **Investment:** 88.29 / 114.95 / 26.66 bn (IRENA); 116.46 / 151.62 / 35.16 bn (Korean offshore cost). Essay rounding
  is unchanged.
- **Offshore LCOE** at the Korean project cost and 8% real: (4,550.2 × 0.08883 + 110.9) / 2.628 = **196.0 US$/MWh =
  278,819 KRW/MWh**.
- **Coverage at 8% real** (global / Korean):

  | Technology | Revenue basis | Coverage |
  |---|---|---|
  | Solar | observed award | 1.28 / 0.92 |
  | Onshore | ceiling, w = 1.2 | 1.41 / 0.79 |
  | Offshore | ceiling, w = 2.5 | 1.11 / 0.71–0.80 |

  Break-even real rates at Korean costs: 6.8% (solar), 4.8% (onshore), 3.0–4.5% (offshore).
- **Financing:** F1 0.390 GW; F2a 0.752 GW; F2b 3.859 GW; 17.644 GW without milestones. The 22.3 GW outside F1 is
  **unverified exposure** (US$65–101bn), not a deficit.
- **Award pace:** 2.5 / 2.9 / 4.4 GW per year for 2 / 3 / 5-year lead times, against 0.7–1.9 GW per year observed.

## 3. Changes to the manuscript (Steps Three to Five)
Only four regions changed; `build_revised_manuscript.py` asserts that every other byte is identical.

| Region | Change |
|---|---|
| Section 3.5 | Same heading, opening link to 30.19%, Equation `eq:investment`, investment figures and Table 3 position. Replaces the capital-recovery-only paragraph with the cost-recovery paragraph (award vs ceiling-implied revenues; Korean-cost offshore coverage 0.71–0.80; break-even 3–4.5% real; "screening estimates, not evidence of profitability"). Sharpens the financing paragraph (5.0 GW milestones; 0.39 GW documented commitment; preliminary steps ≠ financial close; Jeonnam 1 vs Firefly; "potentially financeable, but sufficient commitments are not yet demonstrated"). Tracked comparison: `section3_5_tracked_comparison.md` |
| Table 3 (`tab:summary`) | All rows kept; one row added (CAPEX with Korean offshore cost: 116.5 / 151.6). No financing row (project-level evidence) |
| Table 4 (`tab:revenue`, new) | Compact coverage table, with observed award and ceiling-implied rows labelled |
| References | 14 entries added in alphabetical order (KEA 2024–2026e, MCEE 2025/2026, Moon et al. 2025, OECD 2026, US BLS 2026). Existing entries and their order are unchanged. English titles marked "[in Korean]", because the T1/lmodern pdfLaTeX set-up cannot typeset Hangul |
| Appendix D (`app:economic`) | Retitled "Economic Investment, Revenue and Financing Calculations" (List of Appendices entry updated); `eq:investment_gap` kept. Sections D.1–D.8 cover investment, CRF, LCOE (with the worked example), auction formula and REC weights (confirmed vs conditional), real revenue and coverage, the offshore evidence table, delivery pace and limitations. New labels prefixed `tab:D_` / `eq:D_` |

**Unchanged:**
- Title page, table of contents, AI declaration (own page, Category 2 text) and lists.
- Sections 1–3.4, including the AI-assistance note in 3.4.
- Section 3.6, Section 4, and Appendices A–C.

## 4. Word count (Step Seven, item 5)
**Rules** (`wordcount.py`): prose in Sections 1–4 only. Excluded are section headings, tables, figures, captions,
display equations, inline math, references, appendices, the title page, lists and the AI declaration.

| | Original | Revised |
|---|---:|---:|
| Section 3.5 | 292 | **292** |
| Whole essay body | **2,121** | **2,121** |

> **Flag:** the essay body is about **121 words over 2,000** by this count. That was already the case in the original;
> the revision is word-neutral. Reducing it would mean editing sections outside 3.5, which needs your approval.
> Counting conventions (for example, whether in-text citations count) may move the figure by a few dozen words.

## 5. Integrity checks
- Static LaTeX lint (`lint_tex.py`) on the revised manuscript: 41 labels, **no duplicate labels, no unresolved
  references**, balanced environments, no non-ASCII characters. The brace delta (+1) is identical in the original, so
  it predates this revision.
- Compilation: see Section 6.
- Tests: full suite **255 passed** (after commit `f0734cf`).
- `phase3_run_all.py` exit 0; 62/62 protected files unchanged. The original manuscript hash is unchanged.

## 6. Compilation
**Not performed locally.** The machine has no LaTeX engine. Installing tectonic through Homebrew on macOS 12 meant
compiling LLVM, Rust and about 20 libraries from source, and after about 13 hours the build was stopped at the author's
request.
- Static checks (Section 5) found no duplicate labels and no unresolved references.
- **Action for the author:** upload `~/Downloads/South_Korea_2035_Consolidated_Overleaf_revised/` (`main.tex` and
  `figures/`) to Overleaf.
  - Compile twice.
  - Confirm there are no errors and no undefined or multiply defined references.
  - Confirm the List of Appendices shows "Economic Investment, Revenue and Financing Calculations".

## 7. Unresolved limitations (kept explicit in Appendix D.4 and D.8)
1. The REC annex for Notice 2025-3 is verified indirectly, from the bracketing versions.
2. Wind (onshore and offshore) award prices are unpublished, so wind revenues are ceiling-implied and conditional.
   Project-specific REC weights are unknown.
3. Project-specific financing evidence is limited. Only Sinan Wui has a documented commitment; private financings may be
   missing.
4. Discount rates are illustrative. The Korean offshore cost rests on five projects with mixed scopes.
5. Contract adjustments are not modelled: delay reductions, weight re-set and negative-SMP extensions.
6. Nakwol's 2025 operating share may exceed 5.7 MW (up to 39.9 MW). The effect is ≤ 0.04 GW.
7. Enforcement Rule arts. 31-2 to 31-4 were not independently retrieved.
