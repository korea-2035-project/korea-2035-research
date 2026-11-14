"""Prepare (do NOT solve) the 2035 renewable inputs for PyPSA from the annual LP's target-reaching portfolio.

Portfolio: B-e4 plan-implied x m* (1.30371), from results/section3_3_capacity_feasibility/threshold_capacity_additions.csv
(a re-solve of the unchanged annual LP at its committed multiplier). End-2035 stock = IRENA end-2025 K0 + additions.
All B-e4 additions are UNNAMED (no project identity): solar, onshore and 22.68 GW of unidentified offshore.

Siting of additions (both rules kept as separate input files for Stage Three sensitivity):
  R1 'existing distribution': solar additions pro rata to the 2025 solar allocation (KPX traded solar by province);
      onshore pro rata to the 2025 onshore allocation; offshore pro rata to the GEM-tracked offshore pipeline MW
      (all eligible C4 projects with coordinates) mapped to the nearest cluster.
  R2 'resource-weighted': solar/onshore pro rata to (cluster onshore area x 2025 ERA5 mean capacity factor);
      offshore pro rata to (near-shore ERA5 points in the cluster's offshore region x mean offshore CF).
Existing 2025 capacity stays where the baseline puts it in both rules. No locations are invented.

Accounting reconciliation (no optimisation): potential generation = sum(p_max_pu x p_nom) with 2025 ERA5 profiles vs the
annual LP's energy (effective CFs; full-year end-2035 stock and the LP's own half-year 2035 convention).
Dispatched generation and curtailment are Stage Three outputs and are NOT computed here.
"""
from __future__ import annotations

import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from fetch_common import RAW, WORK  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "results/section3_5_pypsa_korea_integration/stage2_validation"
INP = WORK / "interim/pypsa_kr_inputs"
RD = WORK / "interim/renewables"
K0 = {"solar": 30.346364, "onwind": 2.20463, "offwind": 0.246}
LP_CF = {"solar": 0.150208, "onwind": 0.212784, "offwind": 0.30}   # annual LP central (effective) CFs
H_LP = 15.754941                                                    # annual LP hydro+bio+marine (TWh/yr)


def portfolio() -> dict:
    t = pd.read_csv(REPO / "results/section3_3_capacity_feasibility/threshold_capacity_additions.csv").set_index("model_id").loc["B-e4 plan-implied"]
    return {"m_star": float(t["required_multiplier"]), "re_2035_twh_lp": float(t["re_2035_twh"]),
            "add": {"solar": float(t["solar_added_gw"]), "onwind": float(t["onshore_added_gw"]), "offwind": float(t["offshore_added_gw"])},
            "unidentified_offshore_gw": float(t["unidentified_offshore_gw"])}


def offshore_pipeline_weights() -> pd.Series:
    sys.path.insert(0, str(REPO / "src"))
    from korea2035.integrated import data as D
    P = D.load(REPO).projects
    P = P[(P.tier == "C4") & (P.tech == "offshore")]
    led = pd.read_csv(REPO / "data/processed/phase2/2026-11-2b/evidence_ledger.csv", dtype=str, usecols=["project_key", "field", "value"])
    lat = led[led.field == "latitude"].drop_duplicates("project_key").set_index("project_key")["value"].astype(float)
    lon = led[led.field == "longitude"].drop_duplicates("project_key").set_index("project_key")["value"].astype(float)
    P = P[P.project_key.isin(lat.index)]
    g = gpd.GeoDataFrame(P, geometry=gpd.points_from_xy(P.project_key.map(lon), P.project_key.map(lat)), crs=4326).to_crs(5179)
    reg = pd.concat([gpd.read_file(INP / "regions_onshore_elec_s_56.geojson")[["name", "geometry"]],
                     gpd.read_file(INP / "regions_offshore_elec_s_56.geojson")[["name", "geometry"]]]).to_crs(5179)
    j = gpd.sjoin_nearest(g, gpd.GeoDataFrame(reg, crs=5179), how="left")
    j = j[~j.index.duplicated()]
    return j.groupby("name")["mw"].sum()


def main() -> int:
    pf = portfolio()
    cap25 = pd.read_csv(RD / "existing_capacity_2025_mw.csv", index_col=0)
    cf = {t: pd.read_csv(RD / f"cf_{t}_2025_kst.csv", index_col=0, parse_dates=True) for t in ("solar", "onwind", "offwind")}
    reg = gpd.read_file(INP / "regions_onshore_elec_s_56.geojson").set_index("name").to_crs(5179)
    area = reg.area / 1e6
    pts = pd.read_csv(RAW / "weather/openmeteo_points_2025.csv")
    offcount = pts[pts.kind == "offshore_grid"].groupby("region").size()
    w = {}
    w["R1"] = {"solar": cap25["solar"], "onwind": cap25["onwind"], "offwind": offshore_pipeline_weights().reindex(cap25.index).fillna(0.0)}
    w["R2"] = {"solar": area * cf["solar"].mean(), "onwind": area * cf["onwind"].mean(), "offwind": offcount.reindex(cap25.index).fillna(0) * cf["offwind"].mean()}
    rules, comp = {}, []
    for r, ws in w.items():
        df = pd.DataFrame(index=cap25.index)
        for t in ("solar", "onwind", "offwind"):
            wt = ws[t].reindex(cap25.index).fillna(0.0)
            df[t] = cap25[t] + pf["add"][t] * 1000 * wt / wt.sum()
        rules[r] = df
        df.to_csv(OUT / f"fixed_renewables_2035_B-e4x1.304_{r}.csv", float_format="%.3f")
    for t in ("solar", "onwind", "offwind"):
        a, b = rules["R1"][t], rules["R2"][t]
        for c in cap25.index:
            comp.append({"cluster": c, "carrier": t, "mw_2025": cap25.at[c, t], "mw_2035_R1": a[c], "mw_2035_R2": b[c], "difference_R2_minus_R1_mw": b[c] - a[c]})
    C = pd.DataFrame(comp)
    C.to_csv(OUT / "siting_rule_comparison.csv", index=False, float_format="%.3f")
    # accounting reconciliation (potential only)
    rows = []
    for t in ("solar", "onwind", "offwind"):
        gw = K0[t] + pf["add"][t]
        lp_full = gw * 8.76 * LP_CF[t]
        for r in ("R1", "R2"):
            pot = float((cf[t][rules[r].index] * rules[r][t]).sum().sum() / 1e6)
            rows.append({"item": f"{t} potential generation, 2025 weather ({r})", "carrier": t, "rule": r, "capacity_2035_gw": round(gw, 4),
                         "national_total_check_gw": round(rules[r][t].sum() / 1000, 4), "annual_lp_energy_twh_full_year": round(lp_full, 3),
                         "pypsa_potential_twh": round(pot, 3), "pypsa_potential_minus_lp_twh": round(pot - lp_full, 3),
                         "implied_pypsa_cf": round(pot / (gw * 8.76), 4), "annual_lp_cf_effective": LP_CF[t],
                         "note": "potential = sum(p_max_pu x p_nom); NOT dispatched, NOT net of curtailment"})
    R = pd.DataFrame(rows)
    rec = [
        {"item": "portfolio", "value": f"B-e4 x {pf['m_star']:.5f}; solar {K0['solar'] + pf['add']['solar']:.4f} / onshore {K0['onwind'] + pf['add']['onwind']:.4f} / offshore {K0['offwind'] + pf['add']['offwind']:.4f} GW",
         "status": "verified against threshold_capacity_additions.csv", "note": f"unidentified offshore {pf['unidentified_offshore_gw']:.2f} GW; annual LP RE 2035 = {pf['re_2035_twh_lp']:.2f} TWh"},
        {"item": "carrier mapping", "value": "solar->solar; onshore->onwind; offshore->offwind (single offshore carrier; AC/DC split not modelled)", "status": "defined", "note": ""},
        {"item": "hydro / bioenergy accounting", "value": f"annual LP adds a constant {H_LP:.3f} TWh (KPX hydro+bio+marine 2025); PyPSA dispatches hydro (1.6 GW) and holds bioenergy in 'other' must-run",
         "status": "count once", "note": "the LP constant must NOT be added on top of PyPSA hydro/bio; pumped-storage output is storage, never renewable generation"},
        {"item": "demand boundary", "value": "691.5 TWh is plan TOTAL GENERATION; PyPSA load is grid demand. 2025 observed ratio grid demand / gross generation = 565.05/593.57 = 0.9519",
         "status": "assumption for Stage Three", "note": f"2035 grid demand = 691.5 x 0.9519 = {691.5 * 565.05 / 593.571:.1f} TWh (ratio held at 2025; assumption); the 30% share keeps 691.5 TWh as denominator"},
        {"item": "renewable share definition", "value": "RE share = (dispatched solar+wind+hydro+bio+marine) / plan total generation 691.5 TWh",
         "status": "defined", "note": "potential vs dispatched vs curtailed reported separately in Stage Three"},
        {"item": "storage", "value": "PHS 5.2 GW (plan 2030) + 2.1 GW BESS (plan) held identical in all cases", "status": "from 2035_conventional_fleet.csv", "note": "BESS duration not stated in plan: assumption needed"},
        {"item": "curtailment accounting", "value": "curtailment = potential - dispatched (wind/solar); LP CFs are effective (curtailment already embedded)",
         "status": "defined", "note": "PyPSA availability is pre-curtailment; comparing PyPSA dispatched output with LP energy isolates integration losses only if CF definitions are reconciled (see rows above)"},
    ]
    I = pd.concat([pd.DataFrame(rec), R], ignore_index=True)
    I.to_csv(OUT / "annual_model_integration.csv", index=False)
    print(R[["item", "capacity_2035_gw", "national_total_check_gw", "annual_lp_energy_twh_full_year", "pypsa_potential_twh", "implied_pypsa_cf"]].to_string(index=False))
    print(C.groupby("carrier")["difference_R2_minus_R1_mw"].apply(lambda s: s.abs().sum() / 2).div(1000).round(2).to_dict(), "GW relocated between rules")
    return 0


if __name__ == "__main__":
    sys.exit(main())
