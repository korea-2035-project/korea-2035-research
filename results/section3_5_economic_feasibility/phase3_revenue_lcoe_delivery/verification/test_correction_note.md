# Test correction: `tests/test_section3_5_stage3.py::test_existing_research_unchanged`

## Why it failed
The test protected `results/section3_5_economic_feasibility/` with `git diff --quiet 2f20766 -- <dir>`. That command also
fails when files are **added** to the directory.
- Commit `6814004` added the Phase Three outputs (`phase3_revenue_lcoe_delivery/`) inside this directory. All 26
  differences were additions (`git diff --name-status`: `A`).
- The Phase One and Two files the test was written to protect were byte-identical to `2f20766`.

## What changed (test file only)
- **Parametrisation.** The directory entry was removed from the `git diff` parametrisation. All other protected paths
  keep their original check unchanged.
- **New helper, `protected_file_changes(repo, ref, path)`:**
  - the protected set is the files tracked under the path **at the reference commit** (`git ls-tree -r ref`), i.e. the
    24 original Phase One (10) and Phase Two (14) files;
  - each file's reference hash is its blob id **at the reference commit** (`git rev-parse ref:file`), never recomputed
    from HEAD or the working tree;
  - it reports modified files (blob mismatch) and deleted files (missing);
  - files that did not exist at the reference commit are ignored.
- **`test_original_economic_feasibility_files_unchanged`:** exactly those 24 files exist, and none is modified or
  deleted.
- **`test_economic_feasibility_manifest_consistent_with_reference_commit`:** the established manifest
  `preservation_hashes_before.csv` covers the same 24 files, and their SHA-256 values still match.
- **`test_protection_allows_new_files_but_rejects_changes`:** a regression test in a temporary git repository. Adding a
  Phase Three file is permitted; modifying or deleting a protected file is reported.

## Unchanged
- Research calculations, model code, source data, outputs, reference hashes and the essay.
- Protection of later results:
  - `phase3_run_all.py` still checks all 62 protected files against `preservation_hashes_before.csv` (62/62 unchanged);
  - Phase Three's own outputs are covered by `tests/test_economic_phase3*.py`.

## Result
- **Before:** 252 passed, 1 failed.
- **After:** 255 passed, 0 failed. This is +3 tests: the removed parameter is replaced by two tests on the real
  repository and one regression test.
