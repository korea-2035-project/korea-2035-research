#!/usr/bin/env python
"""Economic Feasibility Phase Three (C, optional): is a cheaper technology mix available under the same constraints?

Decision rule (approved): run a new optimisation only if it could reveal a trade-off not already established.  Phase One
already solved the unchanged annual LP with BOTH objectives (min GW and min CAPEX, lexicographic after min shortfall) at the
refined multiplier m* and at the committed m = 1.30371 (phase1_investment/model_runs_record.csv).  This script reads those
solutions (no re-solve, no change to the LP) and reports whether the min-CAPEX mix differs materially.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[2]
P1 = REPO / "results/section3_5_economic_feasibility/phase1_investment"
OUT = REPO / "results/section3_5_economic_feasibility/phase3_revenue_lcoe_delivery"
MATERIAL = 0.01        # a CAPEX difference below 1% is treated as immaterial for the essay


def parse(run: str) -> dict:
    out = {}
    for obj in ("min_gw", "min_capex"):
        seg = run.split(f"'{obj}':")[1]
        g = dict(re.findall(r"'(solar|onshore|offshore)': np\.float64\(([0-9.eE+-]+)\)", seg)[:3])
        cap = float(re.search(r"'capex_irena2024_bn': ([0-9.eE+-]+)", seg).group(1))
        out[obj] = {**{k: float(v) for k, v in g.items()}, "capex": cap}
    out["m"] = float(re.search(r"'m': ([0-9.]+)", run).group(1))
    return out


def main() -> int:
    r = pd.read_csv(P1 / "model_runs_record.csv", index_col=0)["value"]
    rows = []
    for key, lab in (("B", "accelerated at refined m*"), ("B_committed_m", "accelerated at committed m = 1.30371")):
        p = parse(r[key])
        a, b = p["min_gw"], p["min_capex"]
        d = (b["capex"] - a["capex"]) / a["capex"]
        rows.append({"case": lab, "multiplier": p["m"], "mingw_solar_gw": a["solar"], "mingw_onshore_gw": a["onshore"], "mingw_offshore_gw": a["offshore"],
                     "mincapex_solar_gw": b["solar"], "mincapex_onshore_gw": b["onshore"], "mincapex_offshore_gw": b["offshore"],
                     "capex_mingw_usd_bn_2024": a["capex"], "capex_mincapex_usd_bn_2024": b["capex"], "relative_difference": d,
                     "material": abs(d) >= MATERIAL,
                     "interpretation": "mix uniquely determined: every construction cap binds at m*" if abs(d) < 1e-6 else
                                       "small slack above m*: min-CAPEX shifts ~0.5 GW offshore to solar/onshore within the same caps"})
    df = pd.DataFrame(rows)
    df["decision"] = "no new optimisation; document in Appendix C; omit from essay" if not df.material.any() else "material: run separate min-cost LP"
    df.to_csv(OUT / "mincost_check.csv", index=False)
    print(df.round(4).to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
