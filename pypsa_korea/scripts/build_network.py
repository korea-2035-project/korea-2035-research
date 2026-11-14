"""Build the clustered Korean transmission network (new model on modern PyPSA, reusing PyPSA-KR intermediates).

Retained from PyPSA-KR (5c20b27, hash-verified copies in the workspace):
  base network (648 buses, 803 lines, 139 transformers, 4 converters; OSM-derived), busmap base->simplified (371) and
  the committed busmap simplified->56 clusters, cluster region polygons.
Method (this script):
  * line ratings: pypsa-earth convention s_nom = sqrt(3) * I_nom(type by voltage) * V * num_parallel, with the line
    types of PyPSA-KR's config (ac_types). num_parallel = circuits / 3 (OSM 'circuits' in this dataset behaves as a
    cable count: 6/12 dominate) -- PRIMARY; num_parallel = circuits (PyPSA-KR as committed) -- SENSITIVITY.
  * s_max_pu 0.7 (PyPSA-KR config).
  * clustering with the COMMITTED busmaps (no re-clustering); lines between clusters are aggregated per cluster pair:
    s_nom summed, reactance combined in parallel after conversion to a common 380 kV base (linearised power flow).
  * HVDC (Jeju): DC lines become Links with p_nom = V * I_nom of the PyPSA-KR dc type.
Outputs: networks/base_clustered_<n>_<conv>.nc
"""
from __future__ import annotations

import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pypsa

sys.path.insert(0, str(Path(__file__).parent))
from fetch_common import WORK  # noqa: E402

INP = WORK / "interim/pypsa_kr_inputs"
OUT = WORK / "networks"
AC_TYPES = {132.: "243-AL1/39-ST1A 20.0", 220.: "Al/St 240/40 2-bundle 220.0", 300.: "Al/St 240/40 3-bundle 300.0",
            380.: "Al/St 240/40 4-bundle 380.0", 500.: "Al/St 240/40 4-bundle 380.0", 750.: "Al/St 560/50 4-bundle 750.0"}
DC_TYPES = {500.: "HVDC XLPE 1000"}
S_MAX_PU, V_BASE, TRAFO_X_PU, TRAFO_S = 0.7, 380.0, 0.1, 2000.0


def linetype(v_kv: float, table: dict) -> str:
    return table[min(table, key=lambda k: abs(k - v_kv))]


def correct_island_merge(bus2cl: pd.Series, b: pd.DataFrame, jeju_lat: float = 34.0):
    """The committed busmaps merge mainland HVDC-terminal buses into the Jeju cluster, creating a spurious AC tie.
    Mainland buses (lat >= 34) assigned to a cluster whose majority is on Jeju are moved to the nearest cluster made
    only of mainland buses (centroid distance). Logged as a documented correction."""
    lat = b.loc[bus2cl.index, "lat"]
    jeju_cl = bus2cl[lat < jeju_lat].value_counts().index.tolist()
    moved = []
    main_cent = b.loc[bus2cl.index].assign(cl=bus2cl.values).loc[lambda d: ~d["cl"].isin(jeju_cl)].groupby("cl")[["lon", "lat"]].mean()
    for i in bus2cl.index[(bus2cl.isin(jeju_cl)) & (lat >= jeju_lat)]:
        d = ((main_cent["lon"] - b.at[i, "lon"]) ** 2 + (main_cent["lat"] - b.at[i, "lat"]) ** 2) ** 0.5
        new = d.idxmin()
        moved.append(f"bus {i} ({b.at[i, 'lat']:.2f}N): {bus2cl[i]} -> {new}")
        bus2cl.loc[i] = new
    return bus2cl, "; ".join(moved)


def build(n_clusters: int = 56, conv: str = "circuits_div3") -> pypsa.Network:
    lt = pypsa.Network().line_types
    b = pd.read_csv(INP / "all_buses_build_network.csv").set_index("bus_id")
    lines = pd.read_csv(INP / "all_lines_build_network.csv")
    tr = pd.read_csv(INP / "all_transformers_build_network.csv")
    s_map = pd.read_csv(INP / "busmap_elec_s.csv").set_axis(["base", "simpl"], axis=1).set_index("base")["simpl"]
    c_map = pd.read_csv(INP / f"busmap_elec_s_{n_clusters}.csv").set_axis(["simpl", "cluster"], axis=1).set_index("simpl")["cluster"]
    bus2cl = s_map.map(c_map)
    if bus2cl.isna().any():
        raise SystemExit(f"{bus2cl.isna().sum()} base buses not mapped to a cluster")
    bus2cl, corrections = correct_island_merge(bus2cl, b)
    reg = gpd.read_file(INP / f"regions_onshore_elec_s_{n_clusters}.geojson").set_index("name")

    n = pypsa.Network()
    n.add("Carrier", ["AC", "DC"])
    cl = sorted(bus2cl.unique(), key=lambda s: int(str(s).split()[-1]))
    xy = pd.DataFrame({"x": [reg.at[c, "x"] if c in reg.index else b.loc[bus2cl[bus2cl == c].index, "lon"].mean() for c in cl],
                       "y": [reg.at[c, "y"] if c in reg.index else b.loc[bus2cl[bus2cl == c].index, "lat"].mean() for c in cl]}, index=cl)
    n.add("Bus", cl, x=xy["x"].values, y=xy["y"].values, v_nom=V_BASE, carrier="AC")

    # AC lines and DC lines
    lines["v_kv"] = lines["voltage"] / 1000.0
    lines["n_par"] = lines["circuits"] / 3.0 if conv == "circuits_div3" else lines["circuits"]
    ac, dc = lines[~lines["dc"]].copy(), lines[lines["dc"]].copy()
    ac["type"] = ac["v_kv"].map(lambda v: linetype(v, AC_TYPES))
    ac["s_nom"] = np.sqrt(3) * ac["type"].map(lt.i_nom) * ac["v_kv"] * ac["n_par"]
    ac["x_ohm"] = ac["type"].map(lt.x_per_length) * ac["length"] / 1000.0 / ac["n_par"]
    ac["x_pu"] = ac["x_ohm"] / ac["v_kv"] ** 2
    ac["c0"], ac["c1"] = ac["bus0"].map(bus2cl), ac["bus1"].map(bus2cl)
    if ac[["c0", "c1"]].isna().any().any():
        raise SystemExit("AC line endpoint not in busmap")
    # transformers crossing clusters behave as series reactances
    tr["c0"], tr["c1"] = tr["bus0"].map(bus2cl), tr["bus1"].map(bus2cl)
    trx = tr[tr["c0"] != tr["c1"]].assign(s_nom=TRAFO_S, x_pu=TRAFO_X_PU / TRAFO_S)
    branches = pd.concat([ac[["c0", "c1", "s_nom", "x_pu", "length"]], trx[["c0", "c1", "s_nom", "x_pu"]].assign(length=0.0)])
    branches = branches[branches["c0"] != branches["c1"]].copy()
    key = branches.apply(lambda r: tuple(sorted((r["c0"], r["c1"]))), axis=1)
    branches["pair"] = key
    agg = branches.groupby("pair").agg(s_nom=("s_nom", "sum"), b_pu=("x_pu", lambda x: (1.0 / x).sum()), n=("s_nom", "size"),
                                       length=("length", "max"))
    for (c0, c1), r in agg.iterrows():
        n.add("Line", f"{c0}-{c1}", bus0=c0, bus1=c1, s_nom=r["s_nom"], s_max_pu=S_MAX_PU, x=V_BASE ** 2 / r["b_pu"], r=0.0,
              length=r["length"] / 1000.0, carrier="AC")
    # HVDC links
    dc["c0"], dc["c1"] = dc["bus0"].map(bus2cl), dc["bus1"].map(bus2cl)
    # DC: OSM circuits=1 is a genuine circuit count (2 cables per DC circuit), so it is NOT divided by 3 in any convention
    dc["p_nom"] = dc["v_kv"].map(lambda v: lt.i_nom[linetype(v, DC_TYPES)]) * dc["v_kv"] * dc["circuits"]
    for i, r in dc[dc["c0"] != dc["c1"]].iterrows():
        n.add("Link", f"HVDC {r['line_id']}", bus0=r["c0"], bus1=r["c1"], p_nom=r["p_nom"], p_min_pu=-1.0, efficiency=1.0, carrier="DC")
    n.meta = {"n_clusters": n_clusters, "line_convention": conv, "source": "PyPSA-KR 5c20b27 base network + committed busmaps",
              "busmap_corrections": corrections}
    return n


def summary(n: pypsa.Network) -> dict:
    sub = n.determine_network_topology() or n.sub_networks
    return {"buses": len(n.buses), "lines": len(n.lines), "links": len(n.links), "sub_networks": len(n.sub_networks),
            "corrections": n.meta.get("busmap_corrections"),
            "total_line_s_nom_gw": round(n.lines.s_nom.sum() / 1000, 1), "hvdc_links_mw": n.links.p_nom.round(0).tolist()}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    for nc in (56, 100):
        for conv in ("circuits_div3", "circuits_as_committed"):
            n = build(nc, conv)
            n.export_to_netcdf(OUT / f"base_clustered_{nc}_{conv}.nc")
            print(nc, conv, summary(n))
    return 0


if __name__ == "__main__":
    sys.exit(main())
