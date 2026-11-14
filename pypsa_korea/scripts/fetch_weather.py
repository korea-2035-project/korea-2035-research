"""G2: hourly ERA5 weather for the validation year via the Open-Meteo historical archive (models=era5; free for
non-commercial use, CC BY 4.0; source data Copernicus ERA5). No key or login. Resumable cache; polite throttling.

Points: a regular 0.25 deg grid (ERA5 native resolution) restricted to PyPSA-KR's 56-cluster onshore regions, the
centroid of any onshore region without a grid point, and 0.25 deg points inside the offshore regions within
OFFSHORE_KM of the onshore coastline. ARCO-ERA5 (Google) was assessed and rejected: its Zarr store is chunked as one
global field per hour (chunks [1, 721, 1440]), so a one-year regional extract would require downloading every global
chunk (order 100 GB+).
"""
from __future__ import annotations

import json
import sys
import time

import geopandas as gpd
import numpy as np
import pandas as pd
import requests

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from fetch_common import RAW, WORK, guard_disk, now, record, sha256  # noqa: E402

YEAR = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 2025
VARS = ["shortwave_radiation", "direct_radiation", "diffuse_radiation", "temperature_2m", "wind_speed_100m"]
OFFSHORE_KM = 40.0
BATCH = 10
PAUSE_S = 4.0
INP = WORK / "interim/pypsa_kr_inputs"
CACHE = RAW / f"weather/openmeteo_era5_{YEAR}"
URL = "https://archive-api.open-meteo.com/v1/archive"


def points() -> pd.DataFrame:
    on = gpd.read_file(INP / "regions_onshore_elec_s_56.geojson")
    off = gpd.read_file(INP / "regions_offshore_elec_s_56.geojson")
    xs, ys = np.arange(124, 132.001, 0.25), np.arange(33, 39.001, 0.25)
    gx, gy = np.meshgrid(xs, ys)
    grid = gpd.GeoDataFrame({"lon": gx.ravel(), "lat": gy.ravel()}, geometry=gpd.points_from_xy(gx.ravel(), gy.ravel()), crs=4326)
    a = gpd.sjoin(grid, on[["name", "geometry"]], predicate="within").assign(kind="onshore_grid")
    missing = set(on["name"]) - set(a["name"])
    c = on[on["name"].isin(missing)].copy()
    rp = c.geometry.representative_point()
    cen = pd.DataFrame({"lon": rp.x.round(4), "lat": rp.y.round(4), "name": c["name"], "kind": "onshore_region_centroid"})
    coast = on.to_crs(5179).union_all()
    o = gpd.sjoin(grid, off[["name", "geometry"]], predicate="within")
    o = o[o.to_crs(5179).distance(coast) <= OFFSHORE_KM * 1000].assign(kind="offshore_grid")
    cols = ["lon", "lat", "name", "kind"]
    p = pd.concat([a[cols], cen[cols], o[cols]], ignore_index=True).drop_duplicates(["lon", "lat"])
    p["point_id"] = [f"p{i:04d}" for i in range(len(p))]
    return p.rename(columns={"name": "region"})


def fetch(p: pd.DataFrame) -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    s.headers["User-Agent"] = "korea2035-research/0.1 (UCL MSc academic research; python-requests)"
    for i in range(0, len(p), BATCH):
        b = p.iloc[i:i + BATCH]
        f = CACHE / f"batch_{i // BATCH:04d}.json"
        if f.exists():
            continue
        guard_disk(5.0, 0.05)
        params = {"latitude": ",".join(map(str, b["lat"])), "longitude": ",".join(map(str, b["lon"])),
                  "start_date": f"{YEAR}-01-01", "end_date": f"{YEAR}-12-31", "hourly": ",".join(VARS), "models": "era5",
                  "wind_speed_unit": "ms", "timezone": "GMT"}
        for attempt in range(4):
            r = s.get(URL, params=params, timeout=300)
            if r.status_code == 429:
                print("rate limited (429); waiting 70 s", flush=True)
                time.sleep(70)
                continue
            r.raise_for_status()
            break
        else:
            raise SystemExit("STOP: persistent rate limiting; resume later (cache is kept)")
        j = r.json()
        j = j if isinstance(j, list) else [j]
        f.write_text(json.dumps({"point_ids": list(b["point_id"]), "data": j}))
        print(f"batch {i // BATCH + 1}/{-(-len(p) // BATCH)} ok", flush=True)
        time.sleep(PAUSE_S)


def main() -> int:
    p = points()
    p.to_csv(CACHE.parent / f"openmeteo_points_{YEAR}.csv", index=False) if CACHE.parent.exists() else None
    CACHE.mkdir(parents=True, exist_ok=True)
    p.to_csv(CACHE.parent / f"openmeteo_points_{YEAR}.csv", index=False)
    print(p["kind"].value_counts().to_dict(), "points:", len(p))
    if "--count-only" in sys.argv:
        return 0
    fetch(p)
    files = sorted(CACHE.glob("batch_*.json"))
    manifest = CACHE.parent / f"openmeteo_era5_{YEAR}_SHA256SUMS"
    manifest.write_text("".join(f"{sha256(f)}  {f.name}\n" for f in files))
    n_pts = sum(len(json.loads(f.read_text())["point_ids"]) for f in files)
    record({"dataset_id": f"openmeteo_era5_{YEAR}", "description": f"ERA5 hourly {YEAR} at {n_pts} points (GHI, direct, diffuse, 2 m temperature, 100 m wind) for Korea",
            "publisher": "Open-Meteo historical weather API (data: Copernicus ERA5, ECMWF)", "url": URL + " (models=era5)",
            "local_path": str(CACHE), "bytes": sum(f.stat().st_size for f in files), "sha256": sha256(manifest),
            "access_date_utc": now(), "version": f"ERA5 reanalysis {YEAR} as served by Open-Meteo on access date",
            "licence": "Open-Meteo: CC BY 4.0, free for non-commercial use; ERA5: Copernicus licence (attribution)",
            "integrity_check": f"{len(files)} batch files; per-file SHA-256 in {manifest.name}; completeness checked in build_weather",
            "notes": "sha256 field is the hash of the per-file manifest"})
    print("done", len(files), "batches")
    return 0


if __name__ == "__main__":
    sys.exit(main())
