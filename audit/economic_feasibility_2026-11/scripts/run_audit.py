#!/usr/bin/env python
"""Run the full audit and prove that nothing outside audit/ changed.

    source /opt/miniconda3/etc/profile.d/conda.sh && conda activate korea2035
    python audit/economic_feasibility_2026-11/scripts/run_audit.py
"""
from __future__ import annotations

import hashlib
import subprocess
import sys

import common as C


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    base = {}
    for line in (C.AUD / "baseline/tracked_hashes_before.txt").read_text().splitlines():
        h, p = line.split(maxsplit=1)
        base[p.strip()] = h
    rc = 0
    for s in ("a1_lcoe_revenue.py", "a2_auction_prices.py", "a3_offshore_register.py"):
        r = subprocess.run([sys.executable, str(C.AUD / "scripts" / s)], cwd=C.AUD / "scripts", capture_output=True, text=True)
        print(f"{s}: exit {r.returncode}")
        rc |= r.returncode
    changed = []
    for p, h in base.items():
        path = (C.REPO / p) if not p.startswith("/") else __import__("pathlib").Path(p)
        if not path.exists() or sha(path) != h:
            changed.append(p)
    inputs = [C.RAW / f for f in ("oecd_cpi_kor_annual.csv", "oecd_table4_kor_exchange_rates.csv", "epsis_040201_smp_monthly.html",
                                  "phase3/fred_cpiaucns_monthly.csv", "lbnl_assessing_lcoe_south_korea_2026.pdf",
                                  "IRENA_TEC_RPGC_2025_Executive_summary_2026.pdf")]
    with open(C.OUT / "input_hashes.csv", "w") as f:
        f.write("file,sha256\n")
        for p in inputs:
            f.write(f"{p.relative_to(C.REPO)},{sha(p)}\n")
    print(f"files outside audit/ checked: {len(base)}; changed: {changed or 'none'}")
    return rc | (1 if changed else 0)


if __name__ == "__main__":
    sys.exit(main())
