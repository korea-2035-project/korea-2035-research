#!/usr/bin/env python
"""Re-run every calculation reported in the essay, in the order of its sections.

    python reproduce_essay.py            # download the public data, run the tests, re-run every step
    python reproduce_essay.py --offline  # the same, without downloading anything

What it does
  1. Downloads the publisher data that is not stored in this repository (Ember, IRENA and KPX
     statistics, plus a few third-party documents) and rebuilds the cleaned national series.
     The cleaned series are compared value by value with the published ones.
  2. Runs the automated tests against the published results.
  3. Re-runs each analysis step listed below. Each step starts from the published files, as it
     did originally, and the script records whether any result table (CSV) changed.

If no result table changed, the numbers in the essay were reproduced exactly. Text reports also
record the date and code revision of each run; those lines always differ and are not counted.
The repository is returned to its published state at the end, so run this on a fresh clone
without local edits.
"""
from __future__ import annotations

import argparse
import io
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parent
PY = sys.executable

DOWNLOAD = ("Data: Ember, IRENA and KPX statistics from the publishers",
            [PY, "-m", "korea2035.cli", "download"])
PROCESS = ("Data: cleaned national series used throughout Section 3",
           [PY, "-m", "korea2035.cli", "process"])
RESTORE = ("Data: third-party documents not stored in this repository",
           [PY, "scripts/restore_restricted_sources.py"])
TESTS = ("Checks: automated tests of the published data, model and results",
         [PY, "-m", "pytest", "-q", "-p", "no:cacheprovider"])
ANALYSIS = [
    ("Sections 3.1-3.2, Figure 1: historical share and the 2035 requirement",
     [PY, "scripts/build_section3_1_data.py"]),
    ("Sections 3.3-3.4, Table 1, Figure 2, Appendices A and C: demand cases and capacity-expansion model",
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


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, check=True).stdout


def run(label: str, cmd: list[str], env: dict) -> bool:
    shown = " ".join("python" if c == PY else c for c in cmd)
    print(f"\n=== {label}\n    $ {shown}", flush=True)
    ok = subprocess.run(cmd, cwd=REPO, env=env).returncode == 0
    print(f"    -> {'done' if ok else 'did not complete'}", flush=True)
    return ok


def modified(pattern: str) -> list[str]:
    out = git("status", "--porcelain", "--untracked-files=no", "--", pattern)
    return [line[3:] for line in out.splitlines() if line.strip()]


def same_values(path: str) -> bool:
    """True if a re-built CSV holds the same values as the published one, ignoring provenance text."""
    old = pd.read_csv(io.StringIO(git("show", f"HEAD:{path}")))
    new = pd.read_csv(REPO / path)
    if list(old.columns) != list(new.columns) or len(old) != len(new):
        return False
    num = old.select_dtypes("number").columns
    keys = [c for c in old.columns if c not in num and not any(k in c for k in ("version", "source", "note"))]
    vals_equal = ((old[num] - new[num]).abs().fillna(0).to_numpy() <= 1e-9).all() if len(num) else True
    return bool(vals_equal and old[keys].fillna("").equals(new[keys].fillna("")))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--offline", action="store_true", help="do not download anything")
    a = ap.parse_args()

    if modified("."):
        print("This repository has local edits. Run on a fresh clone (the script restores the published\n"
              "files between steps and would discard them).")
        return 2

    env = dict(os.environ, PYTHONPATH=str(REPO / "src") + os.pathsep + os.environ.get("PYTHONPATH", ""))
    failed, notes, changed = [], [], []

    # 1. Data
    if not a.offline:
        if not run(*DOWNLOAD, env):
            failed.append(DOWNLOAD[0])
        if not run(*RESTORE, env):
            notes.append("Some withheld third-party documents could not be restored unchanged (see above). "
                         "Steps that need them will say so.")
    if not run(*PROCESS, env):
        failed.append(PROCESS[0])
    differing = [p for p in modified("data/processed") if not same_values(p)]
    changed += differing
    print("    cleaned series: " + ("values identical to the published files" if not differing
                                    else f"{len(differing)} file(s) differ in value"), flush=True)
    git("checkout", "--", ".")

    # 2. Tests on the published results
    if not run(*TESTS, env):
        failed.append(TESTS[0])
    git("checkout", "--", ".")

    # 3. Analysis, each step from the published state
    for label, cmd in ANALYSIS:
        if not run(label, cmd, env):
            failed.append(label)
        changed += modified("results/*.csv")
        git("checkout", "--", ".")

    print("\n=== Summary")
    for n in notes:
        print("Note: " + n)
    if failed:
        print("Steps that did not complete:\n  - " + "\n  - ".join(failed))
    if changed:
        print(f"{len(set(changed))} published table(s) changed when re-run:\n  - "
              + "\n  - ".join(sorted(set(changed))))
    if not failed and not changed:
        print("Every step completed and no published result table changed:\n"
              "the numbers reported in the essay were reproduced exactly.")
    print("The repository has been returned to its published state.")
    return 1 if failed or changed else 0


if __name__ == "__main__":
    sys.exit(main())
