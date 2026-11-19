#!/usr/bin/env python
"""Run Economic Feasibility Phase Three end to end (offline; all sources archived), then verify that protected outputs are unchanged.

    conda activate korea2035
    python scripts/economics/phase3_run_all.py
"""
from __future__ import annotations

import csv
import hashlib
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts/economics"))
import phase3_lcoe  # noqa: E402
import phase3_mincost_test  # noqa: E402
import phase3_offshore_delivery  # noqa: E402
import phase3_revenue_benchmarks  # noqa: E402
import phase3_verify_075gw  # noqa: E402
import phase3_verify_rec_weight  # noqa: E402

OUT = phase3_lcoe.OUT


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verify_sources() -> list[str]:
    bad = []
    for r in csv.DictReader(open(REPO / "data/economics/sources_phase3.csv")):
        p = REPO / r["local_path"]
        if not p.exists() or sha(p) != r["sha256"]:
            bad.append(r["local_path"])
    return bad


def verify_preservation() -> list[str]:
    before = {r["path"]: r["sha256"] for r in csv.DictReader(open(OUT / "preservation_hashes_before.csv"))}
    rows, changed = [], []
    for path, h in before.items():
        p = REPO / path
        now = sha(p) if p.exists() else "MISSING"
        rows.append((path, h, now, now == h))
        if now != h:
            changed.append(path)
    with open(OUT / "preservation_hashes_after.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["path", "sha256_before", "sha256_after", "unchanged"])
        w.writerows(rows)
    return changed


def main() -> int:
    bad = verify_sources()
    if bad:
        print("SOURCE HASH MISMATCH:", bad)
        return 1
    for m in (phase3_lcoe, phase3_revenue_benchmarks, phase3_offshore_delivery, phase3_mincost_test, phase3_verify_rec_weight, phase3_verify_075gw):
        print(f"== {m.__name__}")
        if m.main() != 0:
            return 1
    changed = verify_preservation()
    print("protected outputs unchanged" if not changed else f"PROTECTED OUTPUTS CHANGED: {changed}")
    return 0 if not changed else 1


if __name__ == "__main__":
    sys.exit(main())
