#!/usr/bin/env python
"""Phase 3A methodological assessment: data inventory, suitability diagnostics and method matrix.

Diagnostics only - no final forecasts, regressions, optimisation runs or Monte Carlo simulations.
Read-only on all data; writes research/phase3a/*.csv and results/phase3a/diagnostics/*.csv.
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

from korea2035 import settings
from korea2035.phase3a import diagnostics, inventory, matrix


def main() -> int:
    warnings.simplefilter("ignore")
    cfg = settings.load_config()
    root = cfg["root"]
    pypsa_kr = None
    try:
        local = cfg.get("local") or {}
        p = (local.get("repositories") or {}).get("pypsa_kr") or local.get("pypsa_kr_path")
        pypsa_kr = Path(p) if p else Path(root).parent / "PyPSA-KR"
    except Exception:  # noqa: BLE001
        pypsa_kr = Path(root).parent / "PyPSA-KR"
    out = root / "research/phase3a"
    out.mkdir(parents=True, exist_ok=True)
    inv = inventory.build(root, pypsa_kr if pypsa_kr and pypsa_kr.exists() else None)
    inv.to_csv(out / "phase3_data_inventory.csv", index=False, float_format="%.6g", lineterminator="\n")
    mx = matrix.build()
    mx.to_csv(out / "phase3_method_suitability_matrix.csv", index=False, lineterminator="\n")
    paths = diagnostics.write(root, diagnostics.run_all(root))
    print(f"inventory rows={len(inv)}; matrix rows={len(mx)}; diagnostics tables={len(paths)}")
    print("decisions:", mx["decision"].value_counts().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
