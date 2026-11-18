# Phase Three evidence verification: summary (2026-11-18)

- **Baseline:** commit `6814004`.
- **Essay and protected outputs:** not modified (hash-verified).
- **Detail:**
  - `auction_rec_weight_verification.md`
  - `offshore_075gw_reconciliation.md`
  - `corrections_log.md`
  - `proposed_latex_3_4_3_5.tex`

## Q1. Is the REC-weighted 2026 offshore auction calculation legally and mathematically valid?
**Yes: VERIFIED, as a contract price implied by a ceiling bid at weight 2.5.**

- **Legal version.** The RPS guideline in force on the 30 March 2026 notice date was MCEE Notice 2025-3 (2 Oct 2025).
  Its offshore Annex 2 provisions are identical in the two archived versions on either side of it: MOTIE 2025-79 (HWP)
  and MCEE 2026-233 (HWPX). Notice 2025-3 amended bioenergy only.
- **Formula.** KEA's notice (p.26) and FAQ (Q12) set the contract price as
  `86,350 + (bid + preference − 86,350) × weight`.
  - The ceiling (171,229) and the base SMP (86,350) are both on the "SMP + 1 REC" basis.
  - KEA's own worked example (255,000 KRW/MWh at weight 2.5) is reproduced exactly. The result is **total revenue per
    MWh**: the REC payment tops SMP up to the fixed price, is floored at zero, and SMP settlement is capped at the fixed
    price.
- **Arithmetic.** 86,350 + 84,879 × 2.5 = 298,547.5 KRW/MWh.
- **What the figure is.** It is neither an award nor a signed contract. 2.5 is the **minimum** offshore weight: weights
  rise with connection distance and depth (3.7 at 30 km and 30 m; limit 4.9). So it is a bound only for weight-2.5
  projects, not an absolute ceiling.
- **Numbers.** No coverage, LCOE, required-price or break-even number changes; only labels changed.

## Q2. What does each 0.75 GW figure represent? Is Section 3.4 accurate?

| Figure | Projects | Meaning |
|---|---|---|
| **749.1 MW** | Sinan Wui 390 + Yeonggwang Nakwol 359.1 | Model tier C1, "construction independently documented" (official MCEE source, Jul 2026) |
| **752.0 MW** | Wandogeumil 1 (200), Wandogeumil 2 (400), Geumodo (152) | Awarded; only an arranger mandate or FID *target*; no construction or close |
| **750.0 MW** | Firefly / Bandibuli | Award lost after the REC contract was not signed; terminal |

- **Overlap.** None; the three groups are disjoint.
- **The "390 / 359" split in C1** is the commissioning-date basis (announced COD vs lead-time assumption), not the
  evidence class.
- **Nakwol's 359.1 MW** excludes the 5.7 MW unit operating since 2 Dec 2025.
- **Sinan Wui's undated "halted" report** (a 2025 press article) predates and is superseded by the July 2026
  construction start and financing.
- **Section 3.4** ("0.75 GW supported by verified construction evidence") is **accurate and defensible**. The suggested
  refinement only names the projects.
- **One numeric correction (Phase Three only).** Removing Nakwol's 2025-operating 5.7 MW changes the construction-stage
  capacity from 0.755 to 0.749 GW and the pipeline from 5.007 to 5.001 GW. The headline 5.0 GW is unchanged.

## Q3. Do the findings change the economic-feasibility conclusion?
**No.**
- **Investment.** US$26.7–35.2bn is unchanged.
- **Cost recovery.** The coverage numbers are unchanged. The revenue side is now verified, and is conservative for
  higher-weight sites.
- **Financing readiness.** 0.39 GW of documented financing against 22.6 GW is unchanged.
- **Delivery pace.** Unchanged.

The conditional verdict stands: **potentially financeable under specific conditions; not supported by sufficient
verified commitments.**

## Q4. Recommended wording
See `proposed_latex_3_4_3_5.tex`:
- **Section 3.4.** Name the projects behind the 0.75 GW and state that they have *officially documented construction
  evidence*.
- **Section 3.5, Option A** (minimal). Keep the existing paragraph. Add that the three other awarded projects show only
  preliminary financing steps, which are not financial close. Do not quote a third "0.75 GW".
- **Section 3.5, Option B** (three paragraphs). Use "contract prices implied by bids at the auction ceilings" and "at the
  minimum certificate weight", never "≤" or "upper bound" without the weight. Say that 2026 *offered*, not awarded, a
  volume near the required pace.

## Tests and integrity
- **Before:** 243 passed, 1 failed.
- **After:** 252 passed, 1 failed (+9 verification tests, all passing).
- **The failing test** (`test_section3_5_stage3.py::test_existing_research_unchanged[...economic_feasibility-2f20766]`)
  was introduced by commit `6814004`, which committed the Phase Three subfolder inside a folder that test protects.
  - All differences are additions; Phase One and Phase Two are byte-identical to `2f20766`.
  - The test was **not** modified. A decision is needed (see `corrections_log.md`).
- **Protected files.** `phase3_run_all.py` verifies source hashes and confirms 62 protected files are unchanged. The essay
  `main.tex` hash is unchanged.

## Unresolved
1. **Annex 2 for MCEE 2025-3 itself was not retrievable from law.go.kr.** Its content is established from the bracketing
   versions and its supplementary provisions.
2. **Enforcement Rule arts. 31-2 to 31-4** (cited by KEA) were not independently retrieved.
3. **Project-specific REC weights and award prices** are unpublished.
4. **Nakwol's 2025 operating capacity** may be up to 39.9 MW. Whether IRENA's 2025 baseline includes it is unknown
   (≤ 0.04 GW).
5. **Sinan Wui's construction evidence** is the formal start ceremony. No independent evidence of offshore installation
   works was found.
6. **The pre-existing folder-level test failure** above.
