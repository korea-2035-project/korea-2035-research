# Verified appendix package for the essay (as of 2026-11-19)

*Can South Korea Achieve Its Target of 30% Renewable Electricity Generation by 2035? A Technological and Economic Assessment.*

## Contents
- `Part_A_evidence_inventory.md` lists the authoritative files, the superseded files and the external sources.
- `Part_B_Appendix_A_construction_limits.md` covers the plan rates, historical rates, wind allocation and λ\*.
- `Part_C_Appendix_B_project_register.md` gives the register summary, the offshore milestones, the 22.6 / 5.0 / 0.39 GW reconciliation and the financing evidence.
- `Part_D_Appendix_C_model_and_reproducibility.md` covers the formulation, the code, the inputs, the re-solved scenarios and the reproduction steps.
- `Part_E_Appendix_D_economics.md` covers investment, LCOE, LREV, recovery, IRR, sensitivity and financing.
- `Part_F_numerical_consistency_audit.md` records 78 figures: 74 PASS, 2 REVISED and 2 UNVERIFIED.
- `Part_G_missing_evidence.md` lists the evidence that is missing.
- `Appendix_tables_publication_ready.md` holds concise tables ready for LaTeX conversion.
- `data/` holds the complete CSV datasets (A*, B*, C*, D*, F*, G*).
- `code/` holds verbatim copies of the model and analysis code, plus this package's scripts. SHA-256 hashes are in `data/C3_code_manifest.csv`.
- `MANIFEST.csv` gives the SHA-256 of every file in the package.

## How to rebuild
```bash
conda activate korea2035
python scripts/appendix_package/build_appendix_package.py
```
The builder is read-only with respect to the research files. It writes only to `results/appendix_package_2026-11-19/` and makes the ZIP archive.

## Rules followed
- No essay, model, dataset or audited calculation was modified.
- No values were invented. Gaps are listed in Part G.
- The corrected economic model (`c9f04a9`) is used; superseded values are not.
- Ceilings are not treated as awards, and arranger mandates are not treated as financial close.
- Missing public financing evidence is never read as absent financing.
