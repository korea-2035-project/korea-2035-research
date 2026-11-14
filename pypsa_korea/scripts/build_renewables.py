"""Hourly renewable availability (capacity factors) per cluster and the existing 2025 renewable fleet by cluster.

Weather: ERA5 2025 at 270 points via Open-Meteo (fetch_weather.py), converted with atlite's own PV and wind models
(atlite.convert.convert_pv / convert_wind) applied to point data.
  * influx_direct / influx_diffuse = ERA5 direct / diffuse horizontal (W/m2, hourly means ending at the time stamp);
    solar position computed 30 min earlier (atlite's ERA5 convention for accumulated fields);
  * influx_toa from solar geometry (1361 W/m2 x eccentricity x sin(altitude)); albedo 0.2 (assumption: not served);
  * temperature: 2 m air temperature (K); wind: 100 m speed, turbines evaluated at 100 m hub height (no extrapolation).
  * Panel 'CSi', orientation latitude-optimal; onshore turbine 'Vestas_V112_3MW', offshore 'NREL_ReferenceTurbine_5MW_offshore'
    (atlite library curves; hub heights set to 100 m). Profiles are NOT calibrated to 2025 observations.
Time: the model runs on Korean Standard Time (UTC+9), hour-beginning, 2025-01-01 00:00 .. 2025-12-31 23:00 KST, to
match KPX data. ERA5 2025 (UTC) covers KST 2025-01-01 09:00 onward; the first 9 KST hours (night) are filled from
2025-12-31 15:00-23:59 UTC (circular fill; documented).

Existing 2025 capacity (IRENA end-2025 stock, as in the annual LP): solar 30.346 GW, onshore 2.205 GW, offshore 0.246 GW.
  * solar: provinces weighted by 2025 KPX traded solar energy by province (data.go.kr 15065269); within a province,
    split across clusters by intersection area of province and cluster region (assumption);
  * onshore wind: mainland/Jeju split by KPX 2025 traded wind energy; within the mainland by PyPSA-KR OSM wind
    generator capacity per cluster (assumption);
  * offshore: to the clusters of operating offshore projects in the project register (GEM coordinates), pro rata.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import atlite
import geopandas as gpd
import numpy as np
import pandas as pd
import xarray as xr
from atlite.convert import convert_pv, convert_wind
from atlite.pv.orientation import get_orientation
from atlite.pv.solar_position import SolarPosition
from atlite.resource import get_solarpanelconfig, get_windturbineconfig

sys.path.insert(0, str(Path(__file__).parent))
from fetch_common import RAW, WORK  # noqa: E402

YEAR = 2025
INP = WORK / "interim/pypsa_kr_inputs"
OUTD = WORK / "interim/renewables"
RESEARCH = Path(__file__).resolve().parents[2]
K0 = {"solar": 30.346364, "onwind": 2.20463, "offwind": 0.246}
SNAP_KST = pd.date_range(f"{YEAR}-01-01 00:00", periods=8760, freq="h")


def load_points() -> tuple[pd.DataFrame, xr.Dataset]:
    pts = pd.read_csv(RAW / f"weather/openmeteo_points_{YEAR}.csv").set_index("point_id")
    series = {}
    for f in sorted((RAW / f"weather/openmeteo_era5_{YEAR}").glob("batch_*.json")):
        j = json.loads(f.read_text())
        for pid, d in zip(j["point_ids"], j["data"]):
            series[pid] = d["hourly"]
    missing = set(pts.index) - set(series)
    if missing:
        raise SystemExit(f"weather missing for {len(missing)} points")
    t = pd.to_datetime(series[pts.index[0]]["time"])
    def arr(k):
        a = np.array([series[p][k] for p in pts.index], dtype=float).T
        if np.isnan(a).any():
            raise SystemExit(f"NaN in {k}")
        return a
    ds = xr.Dataset({"influx_direct": (("time", "point"), arr("direct_radiation")),
                     "influx_diffuse": (("time", "point"), arr("diffuse_radiation")),
                     "temperature": (("time", "point"), arr("temperature_2m") + 273.15),
                     "wnd100m": (("time", "point"), arr("wind_speed_100m"))},
                    coords={"time": t, "point": pts.index.values, "lon": ("point", pts["lon"].values), "lat": ("point", pts["lat"].values)})
    return pts, ds


def add_geometry(ds: xr.Dataset) -> xr.Dataset:
    sp = SolarPosition(ds, time_shift="-30min")
    ds["solar_altitude"], ds["solar_azimuth"] = sp["altitude"], sp["azimuth"]
    doy = ds["time"].dt.dayofyear
    ecc = 1 + 0.033 * np.cos(2 * np.pi * doy / 365.0)
    ds["influx_toa"] = (1361.0 * ecc * np.sin(sp["altitude"])).clip(min=0).transpose("time", "point")
    ds["albedo"] = xr.full_like(ds["influx_direct"], 0.2)
    ds["roughness"] = xr.full_like(ds["wnd100m"], 0.03)
    return ds


def to_kst(da: xr.DataArray) -> pd.DataFrame:
    df = da.transpose("time", "point").to_pandas()
    df.index = df.index + pd.Timedelta(hours=9)
    tail = df.loc[df.index >= f"{YEAR + 1}-01-01"]
    tail.index = tail.index - pd.DateOffset(years=1)
    df = pd.concat([tail, df.loc[df.index < f"{YEAR + 1}-01-01"]]).sort_index()
    df = df[~df.index.duplicated()].reindex(SNAP_KST)
    if df.isna().any().any():
        raise SystemExit("time alignment produced gaps")
    return df


def profiles(pts: pd.DataFrame, ds: xr.Dataset) -> dict[str, pd.DataFrame]:
    panel = get_solarpanelconfig("CSi")
    pv = convert_pv(ds, panel, orientation=get_orientation("latitude_optimal"), tracking=None)
    on = dict(get_windturbineconfig("Vestas_V112_3MW"))
    off = dict(get_windturbineconfig("NREL_ReferenceTurbine_5MW_offshore"))
    on["hub_height"] = off["hub_height"] = 100.0
    w_on = convert_wind(ds, on, interpolation_method="logarithmic")
    w_off = convert_wind(ds, off, interpolation_method="logarithmic")
    pv_k, on_k, off_k = to_kst(pv), to_kst(w_on), to_kst(w_off)
    # point -> cluster; onshore points for solar/onwind; offshore points for offwind (nearest offshore point if none)
    reg_on = gpd.read_file(INP / "regions_onshore_elec_s_56.geojson").set_index("name")
    onpts = pts[pts["kind"] != "offshore_grid"]
    offpts = pts[pts["kind"] == "offshore_grid"]
    out = {}
    for car, src, P in (("solar", pv_k, onpts), ("onwind", on_k, onpts)):
        out[car] = pd.DataFrame({c: src[P.index[P["region"] == c]].mean(axis=1) for c in reg_on.index})
    cent = reg_on.geometry.representative_point()
    offcl = {}
    for c in reg_on.index:
        inreg = offpts.index[offpts["region"] == c]
        if len(inreg) == 0:
            d = (offpts["lon"] - cent[c].x) ** 2 + (offpts["lat"] - cent[c].y) ** 2
            inreg = [d.idxmin()]
        offcl[c] = off_k[inreg].mean(axis=1)
    out["offwind"] = pd.DataFrame(offcl)
    for k, df in out.items():
        if df.isna().any().any():
            raise SystemExit(f"NaN profile {k}")
        out[k] = df.clip(lower=0, upper=1)
    return out


def existing_capacity() -> pd.DataFrame:
    reg = gpd.read_file(INP / "regions_onshore_elec_s_56.geojson").set_index("name").to_crs(5179)
    prov = gpd.read_file(RAW / "geoboundaries/geoBoundaries-KOR-ADM1.geojson").to_crs(5179)
    k = pd.read_csv(RAW / "kpx/datagokr_15065269.csv", encoding="cp949")
    k.columns = ["date", "hour", "region", "fuel", "mwh"]
    solar_by = k[k["fuel"] == "태양광"].groupby("region")["mwh"].sum()
    ko2geo = {"강원도": "Gangwon", "경기도": "Gyeonggi", "경상남도": "South Gyeongsang", "경상북도": "North Gyeongsang", "광주시": "Gwangju",
              "대구시": "Daegu", "대전시": "Daejeon", "부산시": "Busan", "서울시": "Seoul", "세종시": "Sejong", "울산시": "Ulsan", "인천시": "Incheon",
              "전라남도": "South Jeolla", "전라북도": "North Jeolla", "제주도": "Jeju", "충청남도": "South Chungcheong", "충청북도": "North Chungcheong"}
    w_prov = solar_by.rename(index=ko2geo)
    w_prov = w_prov / w_prov.sum()
    inter = gpd.overlay(prov[["shapeName", "geometry"]], reg.reset_index()[["name", "geometry"]], how="intersection")
    inter["area"] = inter.area
    inter["share_in_prov"] = inter["area"] / inter.groupby("shapeName")["area"].transform("sum")
    inter["w"] = inter["shapeName"].map(w_prov).fillna(0) * inter["share_in_prov"]
    solar = inter.groupby("name")["w"].sum()
    solar = solar / solar.sum() * K0["solar"] * 1000
    wind_by = k[k["fuel"] == "풍력"].groupby("region")["mwh"].sum()
    jeju_share = float(wind_by.get("제주도", 0) / wind_by.sum())
    osm = pd.read_csv(INP / "all_clean_generators.csv")
    osm = osm[osm["tags.generator:source"] == "wind"]
    g = gpd.GeoDataFrame(osm, geometry=gpd.GeoSeries.from_wkt(osm["geometry"]), crs=4326).to_crs(5179)
    g["geometry"] = g.geometry.representative_point()
    j = gpd.sjoin(g, reg.reset_index()[["name", "geometry"]], predicate="within")
    wmain = j[j["name"] != "KR0 11"].groupby("name")["power_output_MW"].sum()
    onwind = wmain / wmain.sum() * K0["onwind"] * 1000 * (1 - jeju_share)
    onwind.loc["KR0 11"] = onwind.get("KR0 11", 0) + K0["onwind"] * 1000 * jeju_share
    # offshore: operating offshore projects with GEM coordinates (project register, operational by 2025 per tracker)
    led = pd.read_csv(RESEARCH / "data/processed/phase2/2026-11-2b/evidence_ledger.csv", dtype=str, usecols=["project_key", "field", "value"])
    lat = led[led.field == "latitude"].drop_duplicates("project_key").set_index("project_key")["value"].astype(float)
    lon = led[led.field == "longitude"].drop_duplicates("project_key").set_index("project_key")["value"].astype(float)
    pr = pd.read_csv(RESEARCH / "data/processed/phase2/2026-11-2b/projects.csv")
    op = pr[(pr["technology"] == "offshore_wind") & (pr["operational_by_2025_tracker"].astype(str).str.lower() == "true")]
    op = op[op["project_key"].isin(lat.index)]
    og = gpd.GeoDataFrame(op, geometry=gpd.points_from_xy(op["project_key"].map(lon), op["project_key"].map(lat)), crs=4326).to_crs(5179)
    offreg = gpd.read_file(INP / "regions_offshore_elec_s_56.geojson").to_crs(5179)
    allreg = pd.concat([reg.reset_index()[["name", "geometry"]], offreg[["name", "geometry"]]])
    jo = gpd.sjoin_nearest(og, gpd.GeoDataFrame(allreg, crs=5179), how="left")
    offw = jo.groupby("name")["capacity_mw"].sum()
    offw = offw / offw.sum() * K0["offwind"] * 1000 if offw.sum() > 0 else pd.Series(dtype=float)
    cap = pd.DataFrame({"solar": solar, "onwind": onwind, "offwind": offw}).reindex(reg.index).fillna(0.0)
    cap.attrs = {"jeju_wind_share": jeju_share, "offshore_projects_used": int(len(op))}
    return cap


def main() -> int:
    OUTD.mkdir(parents=True, exist_ok=True)
    pts, ds = load_points()
    ds = add_geometry(ds)
    prof = profiles(pts, ds)
    for k, df in prof.items():
        df.to_csv(OUTD / f"cf_{k}_{YEAR}_kst.csv")
    cap = existing_capacity()
    cap.to_csv(OUTD / f"existing_capacity_{YEAR}_mw.csv")
    nat = {k: float((prof[k] * cap[k]).sum(axis=1).sum() / 1e6) for k in prof}
    print("national mean CF (capacity-weighted):", {k: round(float((prof[k] * cap[k]).sum(axis=1).mean() / cap[k].sum()), 4) if cap[k].sum() else None for k in prof})
    print("potential generation 2025 (TWh):", {k: round(v, 3) for k, v in nat.items()}, "capacity GW:", (cap.sum() / 1000).round(3).to_dict(), cap.attrs)
    return 0


if __name__ == "__main__":
    sys.exit(main())
