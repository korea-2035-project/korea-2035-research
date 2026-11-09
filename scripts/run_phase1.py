#!/usr/bin/env python
"""Run the full Phase 1 pipeline (restartable and idempotent).

download -> process -> windows -> figures -> pytest -> validate

Exit status is nonzero if a mandatory stage fails. A PARTIAL build (non-mandatory
sources missing) exits 0 and says so explicitly.
Options: --refresh (re-check publishers), --skip-tests, --notebook (execute notebook).
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from korea2035.cli import main as cli
from korea2035.settings import project_root


def run_tests(root: Path) -> str:
    proc = subprocess.run([sys.executable, "-m", "pytest", "-o", "addopts=", "-q", "-p", "no:cacheprovider"], cwd=root,
                          capture_output=True, text=True)
    lines = [l for l in proc.stdout.strip().splitlines() if l.strip()]
    summary = "\n".join(lines[-3:]) + f"\n(exit code {proc.returncode})"
    (root / "results" / "tests_last_run.txt").write_text(summary + "\n", encoding="utf-8")
    print(summary)
    return summary


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--skip-tests", action="store_true")
    ap.add_argument("--notebook", action="store_true")
    a = ap.parse_args()
    root = project_root()
    stages = [["download"] + (["--refresh"] if a.refresh else []), ["process"], ["windows"], ["figures"]]
    for st in stages:
        rc = cli(st)
        if rc != 0:
            print(f"Stage {st[0]} failed (exit {rc}); stopping.")
            return rc
    if not a.skip_tests:
        run_tests(root)
    if a.notebook:
        nb = root / "notebooks" / "01_historical_baseline.ipynb"
        rc = subprocess.run([sys.executable, "-m", "jupyter", "nbconvert", "--to", "notebook", "--execute",
                             "--inplace", str(nb)], cwd=root).returncode
        if rc != 0:
            print("Notebook execution failed")
            return rc
    vargs = ["validate"]
    if (root / "results" / "tests_last_run.txt").exists() and not a.skip_tests:
        vargs += ["--tests-summary", str(root / "results" / "tests_last_run.txt")]
    return cli(vargs)


if __name__ == "__main__":
    sys.exit(main())
