"""Assemble and solve the 2025 historical baseline (dispatch-only LP, HiGHS). Usage:
    python solve_baseline.py [--clusters 56] [--conv circuits_div3] [--hours 3]
Writes networks/baseline_2025_<clusters>_<conv>_<h>h.nc and a run record (status, objective, runtime)."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pypsa

sys.path.insert(0, str(Path(__file__).parent))
import build_fleet as BF  # noqa: E402
from fetch_common import RAW, WORK, guard_disk  # noqa: E402

INP = WORK / "interim/pypsa_kr_inputs"
VOLL = 5_000_000.0           # KRW/MWh (documented diagnostic penalty)
COST_SCALE = 1e-3            # objective in thousand KRW (numerical conditioning only)
NOISE_REL = 1e-4             # deterministic per-generator cost perturbation (pypsa-earth 'noisy_costs' concept, retained)
SNAP = pd.date_range("2025-01-01 00:00", periods=8760, freq="h")


def demand_hourly() -> pd.Series:
    d = pd.read_csv(RAW / "kpx/datagokr_15065266.csv", encoding="cp949").dropna(subset=["날짜"])
    long = d.melt(id_vars="날짜", var_name="h", value_name="mw")
    long["h"] = long["h"].str.replace("시", "").astype(int)
    long["t"] = pd.to_datetime(long["날짜"]) + pd.to_timedelta(long["h"] - 1, unit="h")   # hour-ending -> hour-beginning (KST)
    s = long.set_index("t")["mw"].sort_index().reindex(SNAP)
    if s.isna().any():
        raise SystemExit("demand gaps")
    return s


def demand_weights(n_clusters: int) -> pd.Series:
    reg = gpd.read_file(INP / f"regions_onshore_elec_s_{n_clusters}.geojson")[["name", "geometry"]].to_crs(5179)
    prov = gpd.read_file(RAW / "geoboundaries/geoBoundaries-KOR-ADM1.geojson").to_crs(5179)
    sales = pd.read_csv(RAW / "epsis/epsis_060405_sales_by_province.csv")
    s25 = sales[(sales.year == 2025) & ~sales.province_ko.isin(["합계", "개성"])].set_index("province")["sales_mwh"]
    en2geo = {"Gyeonggi": "Gyeonggi", "Gangwon": "Gangwon", "Chungbuk": "North Chungcheong", "Chungnam": "South Chungcheong",
              "Jeonbuk": "North Jeolla", "Jeonnam": "South Jeolla", "Gyeongbuk": "North Gyeongsang", "Gyeongnam": "South Gyeongsang"}
    s25.index = [en2geo.get(i, i) for i in s25.index]
    b = pd.read_csv(INP / "all_buses_build_network.csv")
    b = b[b.voltage == 154000]
    bg = gpd.GeoDataFrame(b, geometry=gpd.points_from_xy(b.lon, b.lat), crs=4326).to_crs(5179)
    bg = gpd.sjoin(bg, prov[["shapeName", "geometry"]], predicate="within").drop(columns="index_right")
    bg = gpd.sjoin_nearest(bg, reg, how="left")
    cnt = bg.groupby(["shapeName", "name"]).size().rename("n").reset_index()
    cnt["w"] = cnt["shapeName"].map(s25 / s25.sum()) * cnt["n"] / cnt.groupby("shapeName")["n"].transform("sum")
    w = cnt.groupby("name")["w"].sum()
    missing = set(s25.index) - set(cnt["shapeName"])
    if missing:   # province without a 154 kV bus: assign to the cluster covering most of its area
        inter = gpd.overlay(prov[prov.shapeName.isin(missing)], reg, how="intersection")
        for p, g in inter.groupby("shapeName"):
            c = g.loc[g.area.idxmax(), "name"]
            w.loc[c] = w.get(c, 0) + s25[p] / s25.sum()
    return (w / w.sum()).reindex(reg["name"]).fillna(0.0)


def build_network(n_clusters: int, conv: str, hours: int) -> tuple[pypsa.Network, dict]:
    n = pypsa.Network(WORK / f"networks/base_clustered_{n_clusters}_{conv}.nc")
    n.set_snapshots(SNAP)
    buses = n.buses.index
    load = demand_hourly()
    w = demand_weights(n_clusters).reindex(buses).fillna(0.0)
    n.add("Load", buses, suffix=" load", bus=buses, p_set=pd.DataFrame(np.outer(load.values, w.values), index=SNAP, columns=buses + " load"))
    U, meta = BF.build()
    U["cluster"] = U["cluster"] if n_clusters == 56 else BF.cluster_of(gpd.GeoDataFrame(U, geometry=gpd.points_from_xy(U.lon, U.lat), crs=4326)).values
    cost = meta["marginal_cost_krw_per_mwh_2024"]
    pmax = meta["p_max_pu_2024"]
    carriers = ["nuclear", "coal", "lng", "oil", "hydro", "solar", "onwind", "offwind", "other", "phs", "shed"]
    n.add("Carrier", [c for c in carriers if c not in n.carriers.index])
    agg = U[U.tech.isin(["nuclear", "coal", "lng", "oil", "hydro"])].groupby(["cluster", "tech"])["mw"].sum()
    for (c, t), mw in agg.items():
        n.add("Generator", f"{c} {t}", bus=c, carrier=t, p_nom=mw, p_max_pu=pmax[t], marginal_cost=cost[t])
    for (c, mw) in U[U.tech == "phs"].groupby("cluster")["mw"].sum().items():
        eff = np.sqrt(meta["phs"]["round_trip"])
        n.add("StorageUnit", f"{c} phs", bus=c, carrier="phs", p_nom=mw, max_hours=meta["phs"]["max_hours"], efficiency_store=eff,
              efficiency_dispatch=eff, cyclic_state_of_charge=True)
    rdir = WORK / "interim/renewables"
    cap = pd.read_csv(rdir / "existing_capacity_2025_mw.csv", index_col=0)
    for t in ("solar", "onwind", "offwind"):
        cf = pd.read_csv(rdir / f"cf_{t}_2025_kst.csv", index_col=0, parse_dates=True).reindex(SNAP)
        for c in buses:
            mw = float(cap.at[c, t]) if c in cap.index else 0.0
            if mw > 0:
                n.add("Generator", f"{c} {t}", bus=c, carrier=t, p_nom=mw, p_max_pu=cf[c].values, marginal_cost=0.0)
    other_mw = sum(meta["must_run_other_twh_2024"].values()) * 1e6 / 8784.0
    for c in buses:
        if w[c] > 0:
            n.add("Generator", f"{c} other", bus=c, carrier="other", p_nom=other_mw * w[c], p_min_pu=1.0, p_max_pu=1.0, marginal_cost=0.0)
        n.add("Generator", f"{c} shed", bus=c, carrier="shed", p_nom=1e6, marginal_cost=VOLL)
    # numerical conditioning: scale costs and break exact cost ties deterministically (does not change merit order)
    n.generators["marginal_cost"] = n.generators["marginal_cost"] * COST_SCALE
    rng = np.random.default_rng(20251231)
    noise = rng.uniform(0, 1, len(n.generators)) * NOISE_REL
    n.generators["marginal_cost"] = n.generators["marginal_cost"] * (1 + noise) + noise * 1e-2
    if hours > 1:
        m = n.copy()
        n = resample(m, hours)
    return n, {"demand_twh": float(load.sum() / 1e6), "peak_gw": float(load.max() / 1e3), "must_run_other_mw": other_mw, **{k: str(v) for k, v in meta.items()}}


def resample(n: pypsa.Network, hours: int) -> pypsa.Network:
    m = n.copy(snapshots=n.snapshots[::hours])
    m.snapshot_weightings[:] = float(hours)
    for comp in ("loads_t", "generators_t", "storage_units_t"):
        src, dst = getattr(n, comp), getattr(m, comp)
        for attr in ("p_set", "p_max_pu", "p_min_pu"):
            if attr in src and not src[attr].empty:
                dst[attr] = src[attr].resample(f"{hours}h").mean()
    return m


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--clusters", type=int, default=56)
    ap.add_argument("--conv", default="circuits_div3")
    ap.add_argument("--hours", type=int, default=3)
    ap.add_argument("--copperplate", action="store_true", help="DIAGNOSTIC only: line limits x1000 to isolate network effects")
    ap.add_argument("--singlenode", action="store_true", help="DIAGNOSTIC only: all components on one bus (no network constraints)")
    ap.add_argument("--method", default="simplex", choices=["ipm", "ipm-nocross", "simplex"], help="HiGHS algorithm; ipm-nocross = interior point without crossover")
    a = ap.parse_args()
    guard_disk(5.0, 1.0)
    n, info = build_network(a.clusters, a.conv, a.hours)
    if a.copperplate:
        n.lines["s_nom"] *= 1000.0
        n.links["p_nom"] *= 1000.0
    if a.singlenode:
        hub = n.buses.index[0]
        for c in ("generators", "loads", "storage_units"):
            getattr(n, c)["bus"] = hub
        n.remove("Line", n.lines.index)
        n.remove("Link", n.links.index)
    t0 = time.time()
    opts = {"threads": 4, "time_limit": 5400.0, "solver": "ipm" if a.method.startswith("ipm") else "simplex"}
    if a.method.startswith("ipm"):
        opts["run_crossover"] = "off" if a.method == "ipm-nocross" else "on"
    status, cond = n.optimize(solver_name="highs", solver_options=opts)
    rt = time.time() - t0
    tag = f"baseline_2025_{a.clusters}_{a.conv}_{a.hours}h" + ("_copperplate_DIAGNOSTIC" if a.copperplate else "") + ("_singlenode_DIAGNOSTIC" if a.singlenode else "")
    out = WORK / f"networks/{tag}.nc"
    n.export_to_netcdf(out)
    rec = {"tag": tag, "status": status, "condition": cond, "objective_krw": float(n.objective) / COST_SCALE, "runtime_s": round(rt, 1), "highs_options": opts,
           "cost_scale": COST_SCALE, "cost_noise_rel": NOISE_REL,
           "n_snapshots": len(n.snapshots), "n_generators": len(n.generators), "n_lines": len(n.lines), **info}
    (WORK / f"results/{tag}_run.json").write_text(json.dumps(rec, indent=1, default=str))
    print(json.dumps({k: rec[k] for k in ("tag", "status", "condition", "objective_krw", "runtime_s", "n_snapshots", "n_generators", "demand_twh")}))
    return 0 if status == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
