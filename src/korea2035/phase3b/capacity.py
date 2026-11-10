"""B3: capacity-utilisation parameters from the accepted identity G = 8.76 x K x CF (no regressions).

Historical effective CFs are already net of curtailment; no further curtailment adjustment is applied.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .data import HOURS

YEARS = range(2018, 2026)


def cf_table(b: pd.DataFrame, kpx: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for t in ("solar", "wind"):
        g = b[f"{t}_generation_twh"]
        k = b[f"{t}_capacity_gw"]
        for y in YEARS:
            ke, kp = k.loc[y], k.loc[y - 1]
            r = {"technology": t, "year": y, "generation_twh_ember": g.loc[y], "capacity_end_gw_irena": ke, "capacity_start_gw_irena": kp,
                 "cf_year_end_capacity": g.loc[y] / (HOURS * ke),
                 "cf_average_capacity": g.loc[y] / (HOURS * (ke + kp) / 2),
                 "cf_a0_start_capacity_only": g.loc[y] / (HOURS * kp),
                 "cf_a1_full_year_additions": g.loc[y] / (HOURS * ke)}
            kg = kpx.get(f"kpx_{t}_generation_twh")
            kc = kpx.get(f"kpx_{t}_capacity_gw")
            r["cf_kpx_generation_irena_avg_capacity"] = (kg.loc[y] / (HOURS * (ke + kp) / 2)) if kg is not None and y in kg.index else np.nan
            r["cf_ember_generation_kpx_end_capacity"] = (g.loc[y] / (HOURS * kc.loc[y])) if kc is not None and y in kc.index else np.nan
            flags = ["effective CF: already net of curtailment (do not apply curtailment again)"]
            if t == "wind":
                flags.append("national wind incl. offshore (no onshore/offshore generation split); not an offshore CF")
            if t == "solar" and y == 2025:
                flags.append("2025 solar generation anomaly (Phase 1 open issue) -> 2025 solar CF flagged")
            flags.append("Ember all-producer generation vs IRENA on+off-grid capacity (scope mismatch)")
            r["data_quality_flags"] = "; ".join(flags)
            rows.append(r)
    return pd.DataFrame(rows)


def cf_ranges(cf: pd.DataFrame) -> pd.DataFrame:
    rows = []
    methods = ["cf_average_capacity", "cf_year_end_capacity", "cf_a0_start_capacity_only", "cf_kpx_generation_irena_avg_capacity",
               "cf_ember_generation_kpx_end_capacity"]
    for t in ("solar", "wind"):
        d = cf[cf["technology"] == t]
        for m in methods:
            for excl, lab in ((False, "2018-2025"), (True, "2018-2024 (excl. flagged 2025)")):
                if excl and t != "solar":
                    continue
                x = d[d["year"] <= 2024][m] if excl else d[m]
                x = x.dropna()
                rows.append({"technology": t, "method": m, "window": lab, "n": len(x), "low_min": float(x.min()), "central_median": float(x.median()),
                             "high_max": float(x.max()), "mean": float(x.mean()),
                             "recommended": (m == "cf_average_capacity" and (t == "wind" or excl is False)),
                             "note": ("PRIMARY: average-capacity effective CF, Phase 3A EC-1" if m == "cf_average_capacity" else
                                      "sensitivity (capacity timing / statistical coverage)")})
    rows.append({"technology": "offshore_wind", "method": "external_assumption_required", "window": "", "n": 0, "low_min": np.nan,
                 "central_median": np.nan, "high_max": np.nan, "mean": np.nan, "recommended": False,
                 "note": "no Korean offshore generation series; national wind CF is NOT an offshore estimate; Phase 3C must source an external range"})
    return pd.DataFrame(rows)
