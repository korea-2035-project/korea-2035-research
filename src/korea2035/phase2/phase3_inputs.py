"""Machine-readable inputs for Phase 3 (no regression, optimisation or Monte Carlo is run here).

Every table keeps the three layers apart (approved correction 3):
  verified_operational                 - evidence of operation by end-2025; IRENA control totals
  conditional_commissioning_scenarios  - scenario outputs (conditional; conservative != minimum)
  physical_constraints                 - evidence-based limits (auction volumes, grid entry dates, curtailment)
and carries ``phase3_suitability`` per technology from the reconciliation.
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from ..settings import out_path


def _suit(suit: pd.DataFrame) -> dict[str, str]:
    return dict(zip(suit["technology"], suit["phase3_suitability"]))


def historical_vs_prospective(cfg, irena: pd.DataFrame, annual: pd.DataFrame, suit: pd.DataFrame) -> pd.DataFrame:
    s = _suit(suit)
    rows = []
    for tech, d in irena.groupby("technology"):
        d = d.sort_values("year").set_index("year")["irena_mw"]
        add = d.diff()
        for y, v in add.items():
            if pd.isna(v):
                continue
            rows.append({"technology": tech, "year": y, "period": "historical", "evidence_basis": "observed",
                         "scenario": "observed", "additions_mw": v, "source": "IRENA 2026 H1 extract (Phase 1)",
                         "phase3_suitability": s.get(tech, "")})
        hist = add.loc[2018:2025]
        for label, val in (("max_2018_2025", hist.max()), ("mean_2021_2025", add.loc[2021:2025].mean())):
            rows.append({"technology": tech, "year": label, "period": "historical_summary", "evidence_basis": "observed",
                         "scenario": "observed", "additions_mw": val, "source": "derived from IRENA", "phase3_suitability": s.get(tech, "")})
    a = annual[annual["year"] != "post_horizon"]
    for r in a.to_dict("records"):
        rows.append({"technology": r["technology"], "year": r["year"], "period": "prospective",
                     "evidence_basis": r["evidence_basis"], "scenario": r["scenario"],
                     "additions_mw": r["total_additions_mw"], "source": "Phase 2 conditional scenarios",
                     "phase3_suitability": s.get(r["technology"], "")})
    return pd.DataFrame(rows)


def panel(cfg, irena: pd.DataFrame, ledger: pd.DataFrame) -> pd.DataFrame:
    """Technology x year panel: observed capacity/additions (IRENA), Ember generation and indicative
    CF (Phase 1), and auction-awarded offshore MW by auction year (dated official evidence only)."""
    base = pd.read_csv(out_path(cfg, "baseline")).set_index("year")
    cf = pd.read_csv(out_path(cfg, "capacity_factors"))
    rows = []
    for tech, d in irena.groupby("technology"):
        d = d.sort_values("year").set_index("year")["irena_mw"]
        gen_col = {"solar_utility": "solar_generation_twh"}.get(tech, "wind_generation_twh")
        cft = cf[cf["technology"] == ("solar" if tech == "solar_utility" else "wind")].set_index("year")
        for y, v in d.items():
            rows.append({"technology": tech, "year": y, "capacity_mw": v, "additions_mw": v - d.get(y - 1, np.nan),
                         "generation_twh": base[gen_col].get(y, np.nan),
                         "generation_scope": "Ember solar (all)" if tech == "solar_utility" else "Ember wind (onshore+offshore, not split)",
                         "cf_avg_capacity": cft["cf_avg_capacity"].get(y, np.nan) if tech == "solar_utility" else np.nan,
                         "auction_awarded_mw": np.nan, "value_type": "observed"})
    rounds = ledger[(ledger["record_kind"] == "auction_round") & (ledger["source_class"] == "primary_official")
                    & ledger["field"].isin(["offshore_awarded_mw", "offshore_fixed_awarded_mw", "offshore_floating_awarded_mw",
                                            "offshore_total_awarded_mw", "offshore_fixed_public_awarded_mw"])]
    for key, d in rounds.groupby("project_key"):
        yr = int(str(key).split(":")[1][:4])
        tot = d[d["field"].isin(["offshore_total_awarded_mw", "offshore_awarded_mw"])]
        val = pd.to_numeric(tot["value"]).max() if len(tot) else pd.to_numeric(d["value"]).sum()
        rows.append({"technology": "offshore_wind", "year": yr, "capacity_mw": np.nan, "additions_mw": np.nan,
                     "generation_twh": np.nan, "generation_scope": "", "cf_avg_capacity": np.nan,
                     "auction_awarded_mw": val, "value_type": f"official auction round {key} ({';'.join(d['evidence_id'])})"})
    return pd.DataFrame(rows).sort_values(["technology", "year"]).reset_index(drop=True)


def capacity_layers(p2, recon: pd.DataFrame, traj: pd.DataFrame, ledger: pd.DataFrame, suit: pd.DataFrame) -> pd.DataFrame:
    s = _suit(suit)
    rows = []
    for r in recon.to_dict("records"):
        for key, val, note in (("irena_2025_mw", r["irena_2025_mw"], "IRENA control total"),
                               ("named_operational_verified_mw", r["named_operational_verified_mw"], "named projects with COD evidence (incl. press-reported)"),
                               ("named_operational_tracker_only_mw", r["named_operational_tracker_only_mw"], "operating per GEM only")):
            rows.append({"layer": "verified_operational", "technology": r["technology"], "year": 2025, "measure": key,
                         "value": val, "unit": "MW", "evidence_basis": "", "scenario": "", "basis": note,
                         "phase3_suitability": s.get(r["technology"], "")})
    for t in traj.to_dict("records"):
        rows.append({"layer": "conditional_commissioning_scenarios", "technology": t["technology"], "year": t["year"],
                     "measure": "cumulative_capacity_mw", "value": t["cumulative_mw"], "unit": "MW",
                     "evidence_basis": t["evidence_basis"], "scenario": t["scenario"],
                     "basis": "conditional scenario; NOT a forecast or guaranteed bound",
                     "phase3_suitability": s.get(t["technology"], "")})
    cons = ledger[ledger["record_kind"].isin(["auction_round", "constraint"])]
    for r in cons.to_dict("records"):
        tech = "offshore_wind" if "offshore" in str(r["field"]) else ("solar_utility" if "solar" in str(r["field"]) else "wind/all")
        rows.append({"layer": "physical_constraints", "technology": tech, "year": r["date_value"], "measure": r["field"],
                     "value": r["value"], "unit": r["unit"], "evidence_basis": r["source_class"], "scenario": "",
                     "basis": f"{r['project_key']} ({r['evidence_id']})", "phase3_suitability": s.get(tech, "")})
    return pd.DataFrame(rows)


def commissioning_windows(assigned: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (basis, key), d in assigned.groupby(["evidence_basis", "project_key"]):
        by = d.set_index("scenario")
        rows.append({"evidence_basis": basis, "project_key": key, "project_name": d["project_name"].iloc[0],
                     "technology": d["technology"].iloc[0], "capacity_mw": d["capacity_mw"].iloc[0],
                     "earliest_year_accelerated": by["commissioning_year"].get("accelerated", np.nan),
                     "central_year": by["commissioning_year"].get("central", np.nan),
                     "latest_year_conservative": by["commissioning_year"].get("conservative", np.nan),
                     "included_in": ";".join(sorted(d["scenario"])),
                     "cod_basis": ";".join(sorted(set(d["cod_basis"]))), "evidence_level": d["evidence_level"].iloc[0],
                     "uncertainty_flags": ";".join(sorted(set(";".join(d["uncertainty_flags"].fillna("")).split(";")) - {""}))})
    return pd.DataFrame(rows)


def generation_inputs(cfg, p2, ledger: pd.DataFrame) -> dict[str, pd.DataFrame]:
    cf = pd.read_csv(out_path(cfg, "capacity_factors"))
    w0, w1 = p2["capacity_factor_assumptions"]["window"]
    cfa = []
    for tech, d in cf[cf["year"].between(w0, w1)].groupby("technology"):
        v = d["cf_avg_capacity"].dropna()
        cfa.append({"technology": tech, "low": v.min(), "central": v.median(), "high": v.max(), "n_years": len(v),
                    "window": f"{w0}-{w1}", "unit": "fraction", "basis": p2["capacity_factor_assumptions"]["basis"],
                    "caveat": "indicative; Ember generation vs IRENA capacity scope differs (INV-SOLAR-KEA-IRENA-2024); wind not split on/offshore"})
    pol = ledger[ledger["record_kind"] == "policy_reference"]
    dem = []
    for f in ("total_generation_twh", "renewable_generation_twh"):
        d = pol[pol["field"] == f]
        for r in d.to_dict("records"):
            dem.append({"series": f"11th_basic_plan_{f}", "year": int(r["date_value"]), "value": float(r["value"]), "unit": "TWh",
                        "basis": "official plan figure (policy reference)", "evidence_id": r["evidence_id"]})
    tg = {x["year"]: x["value"] for x in dem if x["series"] == "11th_basic_plan_total_generation_twh"}
    if 2030 in tg and 2038 in tg:
        dem.append({"series": "11th_basic_plan_total_generation_twh", "year": 2035,
                    "value": tg[2030] + (tg[2038] - tg[2030]) * 5 / 8, "unit": "TWh",
                    "basis": "ASSUMPTION: linear interpolation between official 2030 and 2038 plan values", "evidence_id": ""})
    cur = []
    for r in ledger[ledger["field"].isin(["curtailment_rate_solar_pct", "curtailment_rate_wind_pct"])].to_dict("records"):
        cur.append({"technology": "solar" if "solar" in r["field"] else "wind", "observed_2025_pct": float(r["value"]),
                    "low_pct": 0.0, "central_pct": float(r["value"]), "high_pct": np.nan,
                    "basis": "observed national average 2025 (MCEE); high case not evidenced - to be set in Phase 3 sensitivity",
                    "evidence_id": r["evidence_id"]})
    return {"cf_assumptions": pd.DataFrame(cfa), "demand_scenarios": pd.DataFrame(dem),
            "curtailment_assumptions": pd.DataFrame(cur)}


def uncertainty_register(p2, gen: dict[str, pd.DataFrame], rates: dict[str, float], recon: pd.DataFrame,
                         ledger: pd.DataFrame) -> pd.DataFrame:
    rows = []
    def add(param, tech, low, central, high, unit, kind, basis, eids=""):
        rows.append({"parameter": param, "technology": tech, "low": low, "central": central, "high": high, "unit": unit,
                     "evidence_or_assumption": kind, "basis": basis, "evidence_ids": eids})
    for r in gen["cf_assumptions"].to_dict("records"):
        add("capacity_factor", r["technology"], r["low"], r["central"], r["high"], "fraction", "evidence (observed range)", r["basis"])
    for r in gen["curtailment_assumptions"].to_dict("records"):
        add("curtailment_rate", r["technology"], r["low_pct"], r["central_pct"], r["high_pct"], "%", "evidence (2025) + assumption", r["basis"], r["evidence_id"])
    add("small_scale_solar_additions", "solar_utility", rates["conservative"], rates["central"], rates["accelerated"], "MW/yr",
        "assumption derived from observed data", p2["small_scale_solar"]["basis"])
    for tech, lt in p2["lead_times_years"].items():
        if tech == "basis":
            continue
        for m, v in lt.items():
            add(f"lead_time_{m}_to_cod", tech, v["lower"], v["central"], v["upper"], "years", "assumption", p2["lead_times_years"]["basis"])
    for r in recon.to_dict("records"):
        add("base_2025_capacity", r["technology"], r["irena_2025_mw"], r["irena_2025_mw"],
            max(r["irena_2025_mw"], r["named_operational_total_mw"]), "MW", "evidence (reconciliation range)",
            f"IRENA vs named operational; suitability={r['phase3_suitability']}", r.get("investigations", ""))
    add("honam_grid_designation_lifted", "all", "not lifted", "lifted 2026-10-01 (announced)", "lifted", "status",
        "evidence (announcement) + uncertainty", "MCEE announced lifting effective 2026-10-01; implementation after that date not independently verified", "M-REG-GRID-1")
    add("demand_2035_total_generation", "all", np.nan,
        float(gen["demand_scenarios"].query("year == 2035")["value"].iloc[0]) if (gen["demand_scenarios"]["year"] == 2035).any() else np.nan,
        np.nan, "TWh", "assumption (interpolated official plan)", "11th Basic Plan 2030/2038 values interpolated; alternatives to be defined in Phase 3")
    return pd.DataFrame(rows)
