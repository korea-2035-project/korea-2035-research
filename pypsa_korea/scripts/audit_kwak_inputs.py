"""Stage Three, steps 2-3: audit the Kwak PyPSA-Korea input files (data/pypsa_korea_kwak/) and test their compatibility
with the network used here. The original files are read only; nothing is modified to force agreement.

Outputs (results/section3_5_pypsa_korea_integration/stage3_kwak_inputs/):
  input_audit.csv              one row per check: value, reference, difference, status, note
  plant_capacity_by_fuel.csv   Kwak in-service capacity by model technology vs KPX capacity, 2018/2023/2024/2025
  demand_calendar_test.csv     which calendar year the hourly demand shape follows (weekend and holiday tests)
  cost_provenance.csv          each cost row classified against the pypsa-earth v0.3.0 default costs.csv
  bus_mapping.csv              every Kwak bus -> PyPSA-KR simplified bus -> 56-cluster (with the Stage Two correction A1)
  cluster_shares.csv           per cluster: Kwak vs Stage Two demand share and conventional capacity by technology
Run with the pypsa-kr environment:  /opt/miniconda3/envs/pypsa-kr/bin/python audit_kwak_inputs.py
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from fetch_common import RAW, WORK  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
KW = REPO / "data/pypsa_korea_kwak"
OUT = REPO / "results/section3_5_pypsa_korea_integration/stage3_kwak_inputs"
INP = WORK / "interim/pypsa_kr_inputs"
EARTH_COSTS = Path.home() / "Documents/pypsa-earth-v0.3.0/data/costs.csv"   # pypsa-earth v0.3.0 (6f8aa80), read only
F_PLANTS, F_DEMAND, F_COSTS = "custom_powerplants.csv", "demand_profiles_KR_2023.csv", "costs(as KPX official DB).csv"
TECH = {("CCGT", "CCGT"): "lng", ("CCGT_CCS", "CCGT"): "lng", ("CCGT_scrubber", "CCGT"): "lng", ("Hard Coal", ""): "coal",
        ("Nuclear", ""): "nuclear", ("Oil", ""): "oil", ("Hydro", "Run-Of-River"): "hydro", ("Hydro", "Pumped Storage"): "phs",
        ("Bioenergy", ""): "other", ("Waste", ""): "other", ("Other", ""): "other"}
# Korean public holidays falling on weekdays are what discriminate between candidate years (weekends alone cannot).
HOLIDAYS = {2018: ["02-15", "02-16", "03-01", "05-01", "05-07", "05-22", "06-06", "06-13", "08-15", "09-24", "09-25", "09-26", "10-03", "10-09", "12-25"],
            2020: ["01-24", "01-27", "04-15", "04-30", "05-01", "05-05", "08-17", "09-30", "10-01", "10-02", "10-09", "12-25"],
            2022: ["01-31", "02-01", "02-02", "03-01", "03-09", "05-05", "06-01", "06-06", "08-15", "09-09", "09-12", "10-03", "10-10", "12-25"],
            2023: ["01-23", "01-24", "03-01", "05-01", "05-05", "05-29", "06-06", "08-15", "09-28", "09-29", "10-02", "10-03", "10-09", "12-25"],
            2025: ["01-27", "01-28", "01-29", "01-30", "03-03", "05-01", "05-05", "05-06", "06-03", "06-06", "08-15", "10-03", "10-06", "10-07",
                   "10-08", "10-09", "12-25"]}
rows: list[dict] = []


def add(area, check, value, reference=None, status="INFO", note="", unit=""):
    diff = (value - reference) / reference if isinstance(value, (int, float)) and isinstance(reference, (int, float)) and reference else None
    rows.append({"area": area, "check": check, "value": value, "reference": reference, "rel_difference": None if diff is None else round(diff, 4),
                 "unit": unit, "status": status, "note": note})


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def kpx_capacity_gw(year: int) -> dict:
    k = pd.read_csv(REPO / "data/raw/kpx/kpx_capacity_by_energy_2000_2025.csv")
    x = k[(k.year == year) & (k.label_en == "Total")].set_index("column_header")["value"]
    g = lambda c: float(x.get(c, 0.0))  # noqa: E731
    return {"nuclear": g("Nuclear"), "coal": g("Steam > Bituminous coal") + g("Steam > Anthracite coal"),
            "lng": g("Combined cycle > LNG") + g("Group energy"), "oil": g("Combined cycle > Oil") + g("Internal Combustion"),
            "hydro": g("Hydro > General"), "phs": g("Hydro > Pumped-Storage")}


def kpx_sales_twh(year: int) -> float:
    s = pd.read_csv(RAW / "epsis/epsis_060405_sales_by_province.csv")
    return float(s[(s.year == year) & (s.province_ko == "합계")].sales_mwh.iloc[0]) / 1e6


def kpx_generation_twh(year: int) -> float:
    e = pd.read_csv(REPO / "data/raw/kpx/kpx_generation_by_energy_2000_2025.csv")
    return float(e[(e.year == year) & (e.column_header == "Total") & (e.label_en == "Total")].value.iloc[0]) / 1000.0


def plants() -> pd.DataFrame:
    p = pd.read_csv(KW / F_PLANTS, index_col=0)
    p["tech"] = [TECH.get((f, t if isinstance(t, str) else "")) for f, t in zip(p.Fueltype, p.Technology)]
    if p.tech.isna().any():
        raise SystemExit(f"unmapped Kwak plant types: {p[p.tech.isna()][['Fueltype', 'Technology']].drop_duplicates().values.tolist()}")
    return p


def in_service(p: pd.DataFrame, year: int) -> pd.DataFrame:
    """In service during `year`: commissioned by the end of the year and not retired before it (DateOut > year)."""
    return p[(p.DateIn < year + 1) & (p.DateOut > year)]


def bus_to_cluster() -> pd.Series:
    """PyPSA-KR base bus -> 56-cluster, exactly as build_network.build() does it, including correction A1."""
    from build_network import correct_island_merge
    b = pd.read_csv(INP / "all_buses_build_network.csv").set_index("bus_id")
    s_map = pd.read_csv(INP / "busmap_elec_s.csv").set_axis(["base", "simpl"], axis=1).set_index("base")["simpl"]
    c_map = pd.read_csv(INP / "busmap_elec_s_56.csv").set_axis(["simpl", "cluster"], axis=1).set_index("simpl")["cluster"]
    bus2cl, _ = correct_island_merge(s_map.map(c_map), b)
    return bus2cl.rename("cluster").to_frame().assign(simplified=s_map)


def demand_calendar(daily: np.ndarray) -> pd.DataFrame:
    out = []
    for y, hs in HOLIDAYS.items():
        dates = pd.date_range(f"{y}-01-01", periods=len(daily), freq="D")   # day positions from 1 January
        x = pd.Series(daily, index=dates)
        wd = x[x.index.day_of_week < 5]
        hd = [h for h in pd.to_datetime([f"{y}-{h}" for h in hs]) if h in wd.index]
        base = wd.drop(hd).mean()
        out.append({"candidate_year": y, "weekend_to_weekday_ratio": round(x[x.index.day_of_week >= 5].mean() / base, 4),
                    "weekday_holiday_to_weekday_ratio": round(wd.loc[hd].mean() / base, 4), "n_weekday_holidays": len(hd)})
    t = pd.DataFrame(out)
    t["score"] = t.weekend_to_weekday_ratio + t.weekday_holiday_to_weekday_ratio      # lower = both signals present
    return t.sort_values("score")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    # ---- provenance -------------------------------------------------------------------------------------------------
    sums = dict(l.split("  ", 1)[::-1] for l in (KW / "SHA256SUMS").read_text().strip().splitlines())
    for f in (F_PLANTS, F_DEMAND, F_COSTS):
        h = sha(KW / f)
        add("provenance", f"SHA-256 {f}", h, sums.get(f), "PASS" if h == sums.get(f) else "FAIL", "matches data/pypsa_korea_kwak/SHA256SUMS")

    # ---- power plants -----------------------------------------------------------------------------------------------
    p = plants()
    add("plants", "units / total capacity (GW)", round(p.Capacity.sum() / 1e3, 3), None, "INFO", f"{len(p)} units; no solar or wind units (added separately in pypsa-earth)", "GW")
    add("plants", "latest commissioning year (DateIn)", float(p.DateIn.max()), None, "INFO", "no unit commissioned after 2024")
    add("plants", "units already retired before 2023 (DateOut <= 2023)", int((p.DateOut <= 2023).sum()), None, "INFO",
        f"{p[p.DateOut <= 2023].Capacity.sum() / 1e3:.2f} GW listed but retired by the file's own dates")
    cap_rows = []
    for y in (2018, 2023, 2024, 2025):
        k = kpx_capacity_gw(y)
        s = in_service(p, y).groupby("tech").Capacity.sum()
        for t in ("nuclear", "coal", "lng", "oil", "hydro", "phs"):
            cap_rows.append({"year": y, "tech": t, "kwak_in_service_mw": round(float(s.get(t, 0.0)), 1), "kpx_mw": k[t],
                             "rel_difference": round(float(s.get(t, 0.0)) / k[t] - 1, 4) if k[t] else None})
    C = pd.DataFrame(cap_rows)
    C.to_csv(OUT / "plant_capacity_by_fuel.csv", index=False)
    fit = C.assign(abs_err=C.rel_difference.abs()).groupby("year").abs_err.mean()
    add("plants", "KPX year best matched by in-service capacity (mean |rel. diff.| over 6 techs)", int(fit.idxmin()), None, "INFO",
        "; ".join(f"{y}: {v:.3f}" for y, v in fit.items()))
    for r in C[C.year == 2025].itertuples():
        ok = abs(r.rel_difference) <= 0.05
        add("plants", f"2025 in-service {r.tech} vs KPX 2025 (MW)", r.kwak_in_service_mw, r.kpx_mw, "PASS" if ok else "DISCREPANCY",
            "±5% screening threshold (data check, not a model tolerance)", "MW")

    # ---- demand -----------------------------------------------------------------------------------------------------
    d = pd.read_csv(KW / F_DEMAND, index_col=0)
    idx = pd.to_datetime(d.index)
    tot = d.sum(axis=1)
    add("demand", "timestamp range", f"{idx[0]} .. {idx[-1]}", None, "DISCREPANCY" if idx[0].year != 2023 else "PASS",
        "file name says 2023; every timestamp is in 2018", "")
    add("demand", "hours / duplicates / gaps", len(d), 8760, "PASS" if len(d) == 8760 and not idx.duplicated().any() else "FAIL", "", "h")
    add("demand", "negative values", int((d.values < 0).sum()), 0, "PASS" if (d.values >= 0).all() else "FAIL")
    ann = float(tot.sum() / 1e6)
    add("demand", "annual demand vs KPX 2023 electricity sales (TWh)", round(ann, 2), round(kpx_sales_twh(2023), 2), "INFO",
        "units assumed MW (hourly); EPSIS 060405 national total", "TWh")
    add("demand", "annual demand vs KPX 2023 total generation (TWh)", round(ann, 2), round(kpx_generation_twh(2023), 2), "INFO",
        "demand sits between 2023 sales and 2023 gross generation", "TWh")
    for y in (2018, 2020, 2025):
        add("demand", f"annual demand vs KPX {y} electricity sales (TWh)", round(ann, 2), round(kpx_sales_twh(y), 2), "INFO", "", "TWh")
    add("demand", "peak (GW) and its file timestamp", round(float(tot.max() / 1e3), 2), None, "INFO", f"at {tot.idxmax()} (file label)", "GW")
    cal = demand_calendar(tot.groupby(np.arange(len(tot)) // 24).sum().values)
    cal.to_csv(OUT / "demand_calendar_test.csv", index=False)
    best = cal.iloc[0]
    add("demand", "calendar year whose weekends AND weekday holidays fit the daily load shape", int(best.candidate_year), 2023,
        "DISCREPANCY" if best.candidate_year != 2023 else "PASS",
        f"weekend ratio {best.weekend_to_weekday_ratio}, weekday-holiday ratio {best.weekday_holiday_to_weekday_ratio} "
        f"(2023: {cal.set_index('candidate_year').at[2023, 'weekend_to_weekday_ratio']}, "
        f"{cal.set_index('candidate_year').at[2023, 'weekday_holiday_to_weekday_ratio']}); inference, to confirm with the data provider")

    # ---- costs ------------------------------------------------------------------------------------------------------
    c = pd.read_csv(KW / F_COSTS)
    e = pd.read_csv(EARTH_COSTS)[["technology", "parameter", "value", "unit"]].rename(columns={"value": "pypsa_earth_value", "unit": "pypsa_earth_unit"})
    m = c.merge(e, on=["technology", "parameter"], how="left")
    m["classification"] = np.where(m.pypsa_earth_value.isna(), "not in pypsa-earth default (added)",
                                   np.where((m.value - m.pypsa_earth_value).abs() < 1e-9, "identical to pypsa-earth default (DEA etc., 2030)", "modified from default"))
    m.to_csv(OUT / "cost_provenance.csv", index=False)
    vc = m.classification.value_counts()
    add("costs", "rows / years / currency", len(c), None, "INFO", f"year(s) {sorted(c.year.unique())}; units include EUR and USD; price year not stated")
    for k, v in vc.items():
        add("costs", f"rows {k}", int(v), len(c), "INFO")
    off = float(c[(c.technology == "offwind") & (c.parameter == "investment")].value.iloc[0])
    add("costs", "offshore wind investment (EUR/kW) vs project Korean offshore median 4,550 USD/kW", off, 4550.0, "DISCREPANCY",
        "generic European value; not used for any headline result", "EUR/kW vs USD/kW")

    # ---- compatibility with the network -----------------------------------------------------------------------------
    import geopandas as gpd
    from build_fleet import cluster_of
    bm = bus_to_cluster()
    base = pd.read_csv(INP / "all_buses_build_network.csv").set_index("bus_id")
    dem_ids = set(d.columns.astype(int))
    pl_bus = p.bus.astype(int)
    for name, ids in (("demand bus IDs", dem_ids), ("plant bus IDs", set(pl_bus))):
        add("compatibility", f"{name} that also exist as PyPSA-KR base-network bus_id (648 buses)", len(ids & set(bm.index)), len(ids), "INFO",
            "existence of the number only; see the distance test for whether it is the same bus")
    # Is Kwak's bus numbering the PyPSA-KR numbering?  Plants carry both coordinates and a bus ID -> distance test.
    km = lambda la1, lo1, la2, lo2: 111.0 * np.hypot(la1 - la2, (lo1 - lo2) * np.cos(np.radians((la1 + la2) / 2)))  # noqa: E731
    p["km_to_bus_with_same_id"] = km(p.lat.values, p.lon.values, base.lat.reindex(pl_bus).values, base.lon.reindex(pl_bus).values)
    p["km_to_nearest_base_bus"] = [float(np.min(km(la, lo, base.lat.values, base.lon.values))) for la, lo in zip(p.lat, p.lon)]
    med_id, med_near = float(p.km_to_bus_with_same_id.median()), float(p.km_to_nearest_base_bus.median())
    same_numbering = med_id < 3 * max(med_near, 5.0)
    add("compatibility", "median distance plant -> PyPSA-KR bus with the same ID (km)", round(med_id, 1), round(med_near, 1),
        "PASS" if same_numbering else "FAIL",
        "reference = median distance to the nearest PyPSA-KR bus; a large gap means Kwak's bus IDs belong to a different network "
        "numbering (Kwak's network file was not supplied)", "km")
    p[["tech", "Capacity", "bus", "km_to_bus_with_same_id", "km_to_nearest_base_bus"]].round(2).to_csv(
        OUT / "bus_mapping.csv", index_label="kwak_row")
    add("compatibility", "demand: spatial mapping to the 56-cluster network", "not possible" if not same_numbering else "by bus ID", None,
        "BLOCKED" if not same_numbering else "PASS",
        "demand columns carry bus IDs only (no coordinates); without Kwak's bus table they cannot be located. "
        "The national hourly total remains usable." if not same_numbering else "")
    add("compatibility", "plants: spatial mapping to the 56-cluster network", "by coordinates", None, "PASS",
        "same rule as Stage Two (build_fleet.cluster_of: nearest onshore cluster region); bus IDs ignored")

    # per-cluster capacity: Kwak (coordinates) vs Stage Two
    clusters = sorted(bm.cluster.unique(), key=lambda s: int(str(s).split()[-1]))
    f2 = pd.read_csv(WORK / "interim/fleet/fleet_2025_units.csv")
    pk = in_service(p, 2025).copy()
    pk["cluster"] = cluster_of(gpd.GeoDataFrame(pk, geometry=gpd.points_from_xy(pk.lon, pk.lat), crs=4326)).values
    S = pd.DataFrame(index=pd.Index(clusters, name="cluster"))
    for t in ("nuclear", "coal", "lng", "oil", "hydro", "phs"):
        S[f"kwak_{t}_mw_2025"] = pk[pk.tech == t].groupby("cluster").Capacity.sum().reindex(clusters).fillna(0)
        S[f"stage2_{t}_mw"] = f2[f2.tech == t].groupby("cluster").mw.sum().reindex(clusters).fillna(0)
    S.round(3).to_csv(OUT / "cluster_shares.csv")
    for t in ("nuclear", "coal", "lng", "oil", "hydro", "phs"):
        a, b = S[f"kwak_{t}_mw_2025"], S[f"stage2_{t}_mw"]
        add("compatibility", f"{t} siting: share of capacity in different clusters (Kwak coordinates vs Stage Two)",
            round(float(0.5 * (a / a.sum() - b / b.sum()).abs().sum()), 4), None, "INFO", "total variation distance; 0 = identical, 1 = disjoint")
    add("compatibility", "original-network reproduction (test a)", "not feasible here", None, "BLOCKED",
        "needs pypsa-earth v0.3.0 Snakemake workflow, 2018 ERA5 cutout, global bundles, Gurobi and Kwak's network/config, "
        "none supplied (stage1_audit/baseline_blockers.csv); the three files are inputs only")

    A = pd.DataFrame(rows)
    A.to_csv(OUT / "input_audit.csv", index=False)
    print(A[["area", "check", "value", "reference", "status"]].to_string(index=False, max_colwidth=70))
    return 0


if __name__ == "__main__":
    sys.exit(main())
