"""2025 conventional fleet by cluster, plus prior-year (2024) operating assumptions. Model works in NET (sent-out)
terms because demand is KPX grid demand (data.go.kr 15065266).

Capacities (MW, gross): KPX EPSIS installed capacity by energy, end-2025 (table 020702; project file
data/raw/kpx/kpx_capacity_by_energy_2000_2025.csv): nuclear, coal (bituminous + anthracite), LNG combined cycle,
group-energy CHP (treated as LNG), oil (combined cycle + internal combustion), general hydro, pumped storage.
Locations: EPSIS 2025 plant list (menu 060105) matched to WRI GPPD v1.3 site coordinates through the explicit table
configs/plant_site_mapping.csv; KPX coal capacity absent from the EPSIS plant list is placed on PyPSA-KR OSM coal
generator points that are > 5 km from every matched coal site, pro rata to their OSM capacity (flagged 'osm_unmatched');
LNG and oil totals are distributed pro rata over GPPD gas / oil sites; general hydro over GPPD hydro sites (non-PHS).
Prior-year operating envelope (2024, not the validation year):
  nuclear/coal/hydro p_max_pu = 2024 NET generation / (2024 capacity x 8784 h) (EPSIS 2024 plant data; KPX 2024 totals);
  marginal cost = 2024 mean KPX fuel unit cost / (calorific value x efficiency) (assumed conversion constants below);
  must-run 'other' (bioenergy, fuel cell, IGCC, other N&R, others) = 2024 KPX gross generation, flat, split by demand weights.
Pumped storage: 4.70 GW (KPX), 6 h (pypsa-earth default retained), round-trip efficiency 0.75 (assumption).
"""
from __future__ import annotations

import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from fetch_common import RAW, WORK  # noqa: E402

RESEARCH = Path(__file__).resolve().parents[2]
INP = WORK / "interim/pypsa_kr_inputs"
OUTD = WORK / "interim/fleet"
CFG = Path(__file__).resolve().parents[1] / "configs"
H2024 = 8784.0
# conversion assumptions (approximate typical values; NOT verified against a Korean statutory table in this project)
CONV = {"coal_kcal_per_kg": 5800.0, "coal_eff": 0.38, "lng_kcal_per_kg": 13000.0, "lng_eff": 0.55, "oil_kcal_per_l": 9900.0, "oil_eff": 0.38}
KJ_PER_KCAL = 4.1868


def kpx_capacity(year: int) -> dict:
    k = pd.read_csv(RESEARCH / "data/raw/kpx/kpx_capacity_by_energy_2000_2025.csv")
    x = k[(k.year == year) & (k.label_en == "Total")].set_index("column_header")["value"]
    return {"nuclear": x["Nuclear"], "coal": x["Steam > Bituminous coal"] + x["Steam > Anthracite coal"],
            "lng": x["Combined cycle > LNG"] + x["Group energy"], "oil": x["Combined cycle > Oil"] + x["Internal Combustion"],
            "hydro": x["Hydro > General"], "phs": x["Hydro > Pumped-Storage"]}


def kpx_generation(year: int) -> pd.Series:
    e = pd.read_csv(RESEARCH / "data/raw/kpx/kpx_generation_by_energy_2000_2025.csv")
    return e[(e.year == year) & (e.column_header == "Total")].set_index("label_en")["value"] / 1000.0  # TWh


def fuel_costs_2024() -> dict:
    f = pd.read_csv(RAW / "epsis/epsis_040100_fuel_unit_cost.csv")
    m = f[f["period"].astype(str) == "2024"].mean(numeric_only=True)
    coal_kwh_per_t = CONV["coal_kcal_per_kg"] * 1000 * KJ_PER_KCAL / 3600 * CONV["coal_eff"]
    lng_kwh_per_t = CONV["lng_kcal_per_kg"] * 1000 * KJ_PER_KCAL / 3600 * CONV["lng_eff"]
    oil_kwh_per_kl = CONV["oil_kcal_per_l"] * 1000 * KJ_PER_KCAL / 3600 * CONV["oil_eff"]
    return {"nuclear": m["nuclear_krw_per_kwh"] * 1000, "coal": m["bituminous_krw_per_ton"] / coal_kwh_per_t * 1000,
            "lng": m["lng_krw_per_ton"] / lng_kwh_per_t * 1000, "oil": m["heavy_oil_krw_per_kl"] / oil_kwh_per_kl * 1000,
            "hydro": 0.0, "n_months_2024": int((f["period"].astype(str) == "2024").sum())}


def sites() -> gpd.GeoDataFrame:
    g = pd.read_csv(RAW / "gppd/global_power_plant_database.csv", low_memory=False)
    g = g[g.country == "KOR"]
    return gpd.GeoDataFrame(g, geometry=gpd.points_from_xy(g.longitude, g.latitude), crs=4326)


def cluster_of(gdf: gpd.GeoDataFrame) -> pd.Series:
    reg = gpd.read_file(INP / "regions_onshore_elec_s_56.geojson")[["name", "geometry"]].to_crs(5179)
    j = gpd.sjoin_nearest(gdf.to_crs(5179), reg, how="left")
    return j.loc[~j.index.duplicated(), "name"]


def build() -> tuple[pd.DataFrame, dict]:
    cap = kpx_capacity(2025)
    cap24 = kpx_capacity(2024)
    g24 = kpx_generation(2024)
    e25 = pd.read_csv(RAW / "epsis/epsis_060105_gen_by_plant_2025.csv")
    e24 = pd.read_csv(RAW / "epsis/epsis_060105_gen_by_plant_2024.csv")
    mp = pd.read_csv(CFG / "plant_site_mapping.csv")
    allsites = sites()
    gp = allsites.drop_duplicates("name").set_index("name")          # coordinate lookup by name
    for d in (e25, e24):
        d["site"] = d["plant_ko"].astype(str).str.replace(r"\s*[#\d].*$", "", regex=True).str.strip()
    e25 = e25.merge(mp, on="site", how="left")
    units = []
    # nuclear & coal from EPSIS plant list located via mapping
    for fuel_ko, tech in (("원자력", "nuclear"), ("유연탄", "coal"), ("무연탄", "coal"), ("양수", "phs"), ("일반수력", "hydro")):
        x = e25[e25["fuel_ko"] == fuel_ko]
        for site, grp in x.groupby("site"):
            gname = grp["gppd_name"].iloc[0]
            if pd.isna(gname) or gname not in gp.index:
                units.append({"tech": tech, "site": site, "mw": grp["capacity_kw"].sum() / 1000, "lon": np.nan, "lat": np.nan, "location_basis": "unlocated"})
                continue
            units.append({"tech": tech, "site": site, "mw": grp["capacity_kw"].sum() / 1000, "lon": gp.at[gname, "longitude"],
                          "lat": gp.at[gname, "latitude"], "location_basis": f"GPPD site '{gname}'"})
    U = pd.DataFrame(units)
    # coal not in EPSIS list -> OSM coal points far from matched coal sites
    coal_gap = cap["coal"] - U.loc[U.tech == "coal", "mw"].sum()
    osm = pd.read_csv(INP / "all_clean_generators.csv")
    osm = osm[osm["tags.generator:source"] == "coal"]
    og = gpd.GeoDataFrame(osm, geometry=gpd.GeoSeries.from_wkt(osm["geometry"]), crs=4326)
    og["geometry"] = og.geometry.representative_point()
    og = og.to_crs(5179)
    matched = gpd.GeoDataFrame(U[U.tech == "coal"].dropna(subset=["lon"]), geometry=gpd.points_from_xy(U[U.tech == "coal"].dropna(subset=["lon"]).lon,
                                                                                                        U[U.tech == "coal"].dropna(subset=["lon"]).lat), crs=4326).to_crs(5179)
    far = og[og.geometry.apply(lambda p: matched.distance(p).min() > 5000)]
    far = far[far["power_output_MW"] > 0]
    far4 = far.to_crs(4326)
    if coal_gap > 1 and len(far):
        w = far["power_output_MW"] / far["power_output_MW"].sum()
        for (i, r), wi in zip(far4.iterrows(), w):
            units.append({"tech": "coal", "site": f"OSM coal {r['id']}", "mw": coal_gap * wi, "lon": r.geometry.x, "lat": r.geometry.y,
                          "location_basis": "osm_unmatched (KPX capacity not in EPSIS plant list; pro rata to OSM capacity)"})
    # LNG, oil, hydro totals over GPPD sites
    for tech, fuel, total in (("lng", "Gas", cap["lng"]), ("oil", "Oil", cap["oil"])):
        s = allsites[allsites.primary_fuel == fuel].reset_index(drop=True)
        w = s["capacity_mw"] / s["capacity_mw"].sum()
        for i, wi in w.items():
            units.append({"tech": tech, "site": s.at[i, "name"], "mw": total * wi, "lon": s.at[i, "longitude"], "lat": s.at[i, "latitude"],
                          "location_basis": f"GPPD {fuel} site; KPX total distributed pro rata to GPPD capacity"})
    U = pd.DataFrame(units)
    # unlocated EPSIS sites of a tech: spread over located sites of the same tech (flagged)
    for tech in U.tech.unique():
        un = U[(U.tech == tech) & U.lon.isna()]
        if len(un):
            loc = U[(U.tech == tech) & U.lon.notna()]
            add = un["mw"].sum()
            U.loc[loc.index, "mw"] += add * loc["mw"] / loc["mw"].sum()
            U.loc[loc.index, "location_basis"] += f"; + share of {add:.0f} MW unlocated {tech}"
            U = U.drop(un.index)
    U = U.reset_index(drop=True)
    U["cluster"] = cluster_of(gpd.GeoDataFrame(U, geometry=gpd.points_from_xy(U.lon, U.lat), crs=4326)).values
    # prior-year envelope (2024)
    n24 = e24.groupby("fuel_ko")["net_generation_mwh"].sum() / 1e6
    c24 = e24.groupby("fuel_ko")["capacity_kw"].sum() / 1e6
    pmax = {"nuclear": n24["원자력"] / (c24["원자력"] * H2024 / 1000),
            "coal": (n24.get("유연탄", 0) + n24.get("무연탄", 0)) / ((c24.get("유연탄", 0) + c24.get("무연탄", 0)) * H2024 / 1000),
            "hydro": n24["일반수력"] / (c24["일반수력"] * H2024 / 1000), "lng": 1.0, "oil": 1.0}
    other_twh = {k: g24.get(k, 0.0) for k in ("Bio Energy", "Fuel Cell", "IGCC", "Others", "New&Renewable (Others)")}
    meta = {"capacity_2025_mw": cap, "capacity_check_mw": U.groupby("tech")["mw"].sum().round(1).to_dict(), "p_max_pu_2024": pmax,
            "marginal_cost_krw_per_mwh_2024": fuel_costs_2024(), "must_run_other_twh_2024": other_twh, "coal_gap_mw_osm": coal_gap,
            "conversion_constants": CONV, "phs": {"mw": cap["phs"], "max_hours": 6.0, "round_trip": 0.75}}
    return U, meta


def main() -> int:
    OUTD.mkdir(parents=True, exist_ok=True)
    U, meta = build()
    U.to_csv(OUTD / "fleet_2025_units.csv", index=False)
    pd.Series({k: str(v) for k, v in meta.items()}).to_csv(OUTD / "fleet_2025_meta.csv", header=["value"])
    print(meta["capacity_check_mw"])
    print({k: round(v, 1) for k, v in meta["capacity_2025_mw"].items()})
    print("p_max_pu 2024:", {k: round(v, 4) for k, v in meta["p_max_pu_2024"].items()})
    print("cost KRW/MWh 2024:", {k: round(v) for k, v in meta["marginal_cost_krw_per_mwh_2024"].items()})
    print("must-run other TWh 2024:", meta["must_run_other_twh_2024"], "coal gap via OSM MW:", round(meta["coal_gap_mw_osm"]))
    print(U.groupby("location_basis").mw.sum().round(0).sort_values(ascending=False).head(8).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
