"""Stage Three run (pre-registered: results/.../stage3_kwak_inputs/kwak_validation_configuration.yaml, amendment KA1).

Identical to solve_baseline.py except that conventional-plant SITING comes from Kwak's custom_powerplants.csv
(coordinates of units in service in 2025 -> 56-cluster with build_fleet.cluster_of). KPX 2025 capacity totals per
technology are kept and distributed pro rata to Kwak unit capacity.
Usage:  python solve_kwak_siting.py [--conv circuits_div3|circuits_as_committed]
Writes networks/baseline_2025_56_<conv>_3h_kwaksiting.nc and results/<tag>_run.json in the workspace.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import geopandas as gpd
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import audit_kwak_inputs as AK  # noqa: E402
import build_fleet as BF  # noqa: E402
import solve_baseline as SB  # noqa: E402
from fetch_common import WORK, guard_disk  # noqa: E402

TECHS = ("nuclear", "coal", "lng", "oil", "hydro", "phs")


def kwak_units(stage2: pd.DataFrame) -> pd.DataFrame:
    p = AK.in_service(AK.plants(), 2025)
    p = p[p.tech.isin(TECHS) & (p.Capacity > 0)].copy()
    p["cluster"] = BF.cluster_of(gpd.GeoDataFrame(p, geometry=gpd.points_from_xy(p.lon, p.lat), crs=4326)).values
    total = stage2.groupby("tech")["mw"].sum()                       # Stage Two KPX 2025 totals (unchanged inputs)
    p["mw"] = p.Capacity / p.groupby("tech").Capacity.transform("sum") * p.tech.map(total)
    out = p.rename(columns={"Name": "site"})[["tech", "site", "mw", "lon", "lat", "cluster"]]
    out["location_basis"] = "Kwak custom_powerplants.csv coordinates (KA1)"
    rest = stage2[~stage2.tech.isin(TECHS)]
    return pd.concat([out, rest], ignore_index=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--conv", default="circuits_div3", choices=["circuits_div3", "circuits_as_committed"])
    a = ap.parse_args()
    guard_disk(5.0, 1.0)
    orig = BF.build

    def patched():
        U, meta = orig()
        K = kwak_units(U)
        chk = (K.groupby("tech").mw.sum() - U.groupby("tech").mw.sum()).abs().max()
        if chk > 1e-6:
            raise SystemExit(f"capacity totals changed by {chk} MW")
        meta["capacity_check_mw"] = K.groupby("tech")["mw"].sum().round(1).to_dict()
        meta["siting"] = "Kwak coordinates (KA1)"
        return K, meta

    BF.build = patched
    n, info = SB.build_network(56, a.conv, 3)
    t0 = time.time()
    opts = {"threads": 4, "time_limit": 5400.0, "solver": "simplex"}
    status, cond = n.optimize(solver_name="highs", solver_options=opts)
    rt = time.time() - t0
    tag = f"baseline_2025_56_{a.conv}_3h_kwaksiting"
    n.export_to_netcdf(WORK / f"networks/{tag}.nc")
    rec = {"tag": tag, "status": status, "condition": cond, "objective_krw": float(n.objective) / SB.COST_SCALE, "runtime_s": round(rt, 1),
           "highs_options": opts, "cost_scale": SB.COST_SCALE, "cost_noise_rel": SB.NOISE_REL, "n_snapshots": len(n.snapshots),
           "n_generators": len(n.generators), "n_lines": len(n.lines), **info}
    (WORK / f"results/{tag}_run.json").write_text(json.dumps(rec, indent=1, default=str))
    print(json.dumps({k: rec[k] for k in ("tag", "status", "condition", "objective_krw", "runtime_s", "demand_twh")}))
    return 0 if status == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
