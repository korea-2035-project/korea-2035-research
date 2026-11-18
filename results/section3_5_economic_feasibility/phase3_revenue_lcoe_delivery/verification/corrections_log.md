# Correction log: Phase Three evidence verification (2026-11-18)

- **Baseline:** commit `6814004`.
- **Protected outputs:** unchanged (`hashes_pre_verification.csv`; `preservation_hashes_after.csv`).
- **Numeric differences:** listed in `output_diff.csv`.

| # | Original statement or calculation | Verified evidence | Correction | Effect on interpretation | Result changes? |
|---|---|---|---|---|---|
| 1 | Annex 2 PDF archived in Phase Three described as the REC-weight annex, edition unknown | law.go.kr: that file is MCEE 2026-233 (18 Sep 2026). Version in force on 30 Mar 2026 = MCEE 2025-3. The offshore equations are identical in 2025-79 (HWP) and 2026-233 (HWPX); 2025-3 amended bioenergy only | Provenance corrected in `revenue_benchmarks.csv` (PARAM-W-OFF-BASE) and the proposals. Both bracketing versions archived and hashed | None: the weight rules used are the applicable ones | No |
| 2 | 298,548 KRW/MWh and offshore coverage presented as "≤" (an upper bound) in `table3_proposed.md` / `report.md` | Annex 2 note 8: 2.5 is the **minimum** offshore weight; weights rise to a 4.9 limit. KEA notice: the price applies the confirmed project weight | Relabelled "contract price implied by a ceiling bid at w = 2.5; higher-weight sites can exceed it" in the table, report, appendix, revenue-case labels and draft text | Base-weight results are conservative on revenue for a given bid. They are not an absolute bound | No (labels only) |
| 3 | Revenue model assumes the contract price is the total revenue per MWh with no upside | KEA FAQ Q12 worked example (255,000 per MWh at weight 2.5); notice p.26 REC floor at 0; FAQ Q21 SMP settlement capped at the fixed price (wind winners from 2023) | Settlement rules documented and reproduced (`formula_reproduction.csv`). Delay-related price reduction, weight re-set and negative-SMP term extension added as limitations | The assumption is confirmed | No |
| 4 | Theoretical max offshore weight 4.9 sourced to secondary press | It is the limit of the official formula (3.7 + 3.7 − 2.5) | Evidence status upgraded to primary-derived | – | No |
| 5 | Phase Three counted Nakwol at 364.8 MW as new construction-stage capacity (as Phase Two did) | Phase 2B unresolved-issue register: 5.7 MW verified operating at end-2025 (unit 1, COD 2 Dec 2025, M-AUD-NW-1); the model's C1 tier uses 359.1 MW | New column `new_capacity_mw`, used in the financing split, exposure and award pace. The gross Phase Two reproduction row is kept for audit | Construction-stage new capacity is 0.749 GW, the same group as the Section 3.4 figure | Yes, marginally: pipeline 5.007 → 5.001 GW; F2b 3.865 → 3.859 GW; residual 17.638 → 17.644 GW; component exposures shift by ≤ US$0.03bn; total unverified exposure unchanged; award pace unchanged to 2 d.p. |
| 6 | Phase Three flags marked Sinan Wui with an adverse signal (`suspended_reported`) | Source: M Economy News (2025, undated) "선박 문제로 사업이 멈춘 상태다". Superseded by the MCEE release of 16 Jul 2026 (construction-start ceremony, financing arranged) | `adverse_signal_note` column records the supersession. The register and model classification are unchanged | Latest verified status is construction started and financing arranged | No |
| 7 | Three similar "0.75 GW" figures could be confused | Project-level rebuild: 749.1 MW (C1: Sinan Wui + Nakwol net), 752.0 MW (F2a: Wandogeumil 1–2, Geumodo), 750.0 MW (Firefly, terminal); no overlap | Explicit labels in the reconciliation, appendix and proposals. Option A essay wording names the F2a projects instead of quoting a third 0.75 GW figure | Section 3.4 wording is defensible | No |
| 8 | Draft 3.5 said the required award pace was "reached only in 2026" | 2026 H1 awarded 1.79 GW; 2026 H2 ≈2.2 GW **offered**, not awarded; annual awards so far 0.7–1.9 GW | Reworded: "Annual awards have so far ranged from 0.7 to 1.9 GW, and only in 2026 did the volume offered approach this pace" | More precise: offered is not awarded | No |
| 9 | Proposals cite "Appendix C" for the economic methods | The essay's Appendix C is the optimisation model; economics is Appendix D (`app:economic`) | References changed to Appendix D. File name kept for audit continuity | – | No |
| 10 | Guideline citation "MCEE (2026a)" | The applicable edition is MCEE Notice 2025-3 (2 Oct 2025) | Reference changed to MCEE (2025); Sinan Wui release relabelled MCEE (2026) | – | No |
| 11 | Jeonnam 1 described as 99 MW in Phase Two `offshore_wind_case_studies.md` | Essay and register: 96 MW (register nominal); 99 MW appears in developer material | **Not changed.** Phase Two is protected. Flagged for the essay: keep 96 MW, as the essay does | – | No |

## Unchanged by verification
- LCOE values.
- Revenue benchmarks (values).
- Coverage ratios.
- Required contract prices.
- Break-even rates.
- The minimum-cost check.
- The conditional feasibility judgement.

## Integrity issue found, needing a decision (not fixed)
- **What fails.** `tests/test_section3_5_stage3.py::test_existing_research_unchanged[results/section3_5_economic_feasibility-2f20766]`
  fails at the baseline (`tests_before.txt`: 1 failed, 243 passed).
- **Cause.** The test diffs the whole `results/section3_5_economic_feasibility/` folder against commit `2f20766`. Commit
  `6814004` added the Phase Three subfolder inside it. The suite had passed before that commit only because the folder
  was untracked.
- **Scope.** All differences are file additions (`git diff --name-status`: 26 × `A`). `phase1_investment/` and
  `phase2_financing_delivery/` are byte-identical to `2f20766`.
- **Not altered.** Per the instructions, the test was not changed to force a pass.
- **Options for the author:**
  - (a) narrow the test to the Phase One and Two subfolders;
  - (b) move Phase Three outputs to a sibling folder outside the protected path.
