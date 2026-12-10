#!/usr/bin/env python
"""Re-run every calculation reported in the essay, in the order of its sections.

    python reproduce_essay.py            # full run: download data, re-run all steps, run the tests
    python reproduce_essay.py --offline  # skip the downloads (data already in place)

Each step is printed with the part of the essay it supports. The automated tests run first,
against the published results. The analysis is then re-run and the script reports which
committed result tables (CSV files) changed. If none changed, the numbers in the essay were
reproduced exactly. Text reports also record the date and code revision of each run, so those
lines are expected to differ and are not counted.

Python 3.11 with the packages in environment.yml plus SciPy is required (see README.md).
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent
PY = sys.executable

# (essay reference, command)
DATA_STEPS = [
    ("Data: Ember, IRENA and KPX statistics from the publishers", [PY, "-m", "korea2035.cli", "download"]),
    ("Data: cleaned national series used throughout Section 3", [PY, "-m", "korea2035.cli", "process"]),
    ("Data: third-party documents not stored in this repository",
     [PY, "scripts/restore_restricted_sources.py"]),
]
ANALYSIS_STEPS = [
    ("Sections 3.1-3.2, Figure 1: historical share and the 2035 requirement",
     [PY, "scripts/build_section3_1_data.py"]),
    ("Sections 3.3-3.4, Table 1, Figure 2, Appendix C: demand cases and capacity-expansion model",
     [PY, "scripts/run_integrated_assessment.py"]),
    ("Section 3.5, Table 3, Appendix D.1: generation investment",
     [PY, "scripts/economics/phase1_investment.py"]),
    ("Section 3.5, Table 4(a), Appendix D.2-D.6: LCOE, LROE, cost recovery and IRR",
     [PY, "scripts/economics/phase3_run_all.py"]),
    ("Section 3.5, Table 4(b): Moon et al. (2025) financing case",
     [PY, "scripts/economics/phase3_financing_sensitivity_moon2025.py"]),
    ("Section 3.6, Tables 5-6: adverse technological and economic conditions",
     [PY, "scripts/section3_6_combined_adverse.py"]),
]
# Run before the re-run: the tests check the published results, and a re-run stamps new dates
# and code revisions into text reports.
TEST_STEP = ("Checks: automated tests of the published data, model and results",
             [PY, "-m", "pytest", "-q", "-p", "no:cacheprovider"])


def run(label: str, cmd: list[str], env: dict) -> bool:
    print(f"\n=== {label}\n    $ {' '.join(Path(c).name if c == PY else c for c in cmd)}", flush=True)
    ok = subprocess.run(cmd, cwd=REPO, env=env).returncode == 0
    print(f"    -> {'done' if ok else 'FAILED'}", flush=True)
    return ok


def changed_tables() -> list[str]:
    out = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no", "--", "results/*.csv"],
                         cwd=REPO, capture_output=True, text=True).stdout
    return [line[3:] for line in out.splitlines() if line.strip()]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--offline", action="store_true", help="skip downloading data from the publishers")
    a = ap.parse_args()

    env = dict(os.environ, PYTHONPATH=str(REPO / "src") + os.pathsep + os.environ.get("PYTHONPATH", ""))
    failed = []
    steps = DATA_STEPS[1:2] if a.offline else DATA_STEPS  # offline: rebuild the cleaned series only
    for label, cmd in steps + [TEST_STEP] + ANALYSIS_STEPS:
        if not run(label, cmd, env):
            failed.append(label)

    changed = changed_tables()
    print("\n=== Summary")
    if failed:
        print("Steps that did not complete:\n  - " + "\n  - ".join(failed))
    if changed:
        print(f"{len(changed)} committed result table(s) differ from the published version:\n  - "
              + "\n  - ".join(changed))
        print("Inspect the differences with: git diff -- results/")
    elif failed:
        print("The steps that completed left every committed result table unchanged.")
    else:
        print("Every step completed and all committed result tables are unchanged:\n"
              "the numbers reported in the essay were reproduced exactly.")
    print("To return the repository to its published state afterwards: git checkout -- .")
    return 1 if failed or changed else 0


if __name__ == "__main__":
    sys.exit(main())
