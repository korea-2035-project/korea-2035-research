"""Installed capacity: IRENA (primary, when imported) or Ember (interim, flagged).

Net additions are *net* changes in installed capacity, ΔP_t = P_t − P_(t−1), computed only
when both years are observed for the same series. They are not gross builds; negative
values (retirements/revisions) are flagged, never zeroed. Growth % only where P_(t−1) > 0.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .. import provenance as pv
from ..download import irena as irena_dl
from ..settings import FLOAT_FMT, out_path, year_range
from .generation import _norm, classify_ember

CAP_COLUMNS = [
    "year", "country_iso3", "technology", "original_technology", "installed_capacity_mw",
    "installed_capacity_gw", "annual_net_additions_mw", "annual_net_additions_gw",
    "annual_growth_pct", "source_id", "source_dataset", "source_version",
    "record_type", "is_renewable", "capacity_basis", "is_interim_source", "review_flag",
]
EMBER_BASIS = ("Ember 'Capacity (GW)' (published to 0.01 GW; end-of-year basis not stated in file). "
               "INTERIM substitute for IRENA, which was not retrievable at build time.")
IRENA_BASIS = "IRENASTAT 'Electricity Installed Capacity (MW)' (end-of-year per IRENA methodology)"


def classify_irena(cfg: dict[str, Any], label: str) -> tuple[str, str, bool]:
    im = cfg["mapping"]["irena"]
    cats = cfg["mapping"]["standard_categories"]
    comps = {_norm(k): v for k, v in im["components"].items()}
    n = _norm(label)
    if n in comps:
        return "component", comps[n], bool(cats[comps[n]]["renewable"])
    if n in {_norm(x) for x in im.get("subcomponents", [])}:
        return "subcomponent", "subcomponent:" + n.replace(" ", "_"), False
    excl = {_norm(k): v for k, v in im.get("excluded", {}).items()}
    if n in excl:
        return "component", excl[n], False
    if n in {_norm(x) for x in im["aggregates"]}:
        return "aggregate", "aggregate:" + n.replace(" ", "_"), False
    return "component", "unclassified", False


def add_changes(df: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    """Add net additions (MW, GW) and growth % per series; consecutive observed years only."""
    df = df.sort_values([*keys, "year"], kind="stable").copy()
    g = df.groupby(keys, sort=False, dropna=False)
    prev_p = g["installed_capacity_mw"].shift(1)
    prev_y = g["year"].shift(1)
    valid = (prev_y == df["year"] - 1) & prev_p.notna() & df["installed_capacity_mw"].notna()
    net = np.where(valid, df["installed_capacity_mw"] - prev_p, np.nan)
    df["annual_net_additions_mw"] = net
    df["annual_net_additions_gw"] = net / 1000.0
    ok = valid & (prev_p > 0)
    with np.errstate(divide="ignore", invalid="ignore"):
        df["annual_growth_pct"] = np.where(ok, 100.0 * (df["installed_capacity_mw"] - prev_p) / prev_p, np.nan)
    flags = []
    for v, is_valid, p in zip(df["annual_net_additions_mw"], valid, prev_p):
        if not is_valid:
            flags.append("no_prior_year_observation")
        elif v < 0:
            flags.append("negative_net_change_review")
        elif p == 0:
            flags.append("growth_undefined_zero_base")
        else:
            flags.append("")
    df["review_flag"] = flags
    return df


def ember_capacity_long(cfg: dict[str, Any], gen_res: dict[str, Any]) -> pd.DataFrame:
    ec = cfg["sources"]["ember"]
    cap = gen_res["ember_capacity"].copy()
    cls = cap["original_source_name"].map(lambda s: classify_ember(cfg, s))
    cap["record_type"] = [c[0] for c in cls]
    cap["technology"] = [c[1] for c in cls]
    cap["is_renewable"] = [c[2] for c in cls]
    cap = cap[cap["record_type"] != "non_generation"]
    ver = gen_res["long"]["source_version"].iloc[0] if len(gen_res["long"]) else ""
    out = pd.DataFrame({
        "year": cap["year"], "country_iso3": ec["country_iso3"], "technology": cap["technology"],
        "original_technology": cap["original_source_name"],
        "installed_capacity_mw": cap["capacity_gw"] * 1000.0, "installed_capacity_gw": cap["capacity_gw"],
        "source_id": ec["source_id"], "source_dataset": ec["dataset_title"], "source_version": ver,
        "record_type": cap["record_type"], "is_renewable": cap["is_renewable"],
        "capacity_basis": EMBER_BASIS, "is_interim_source": True,
    })
    return add_changes(out, ["source_id", "original_technology"])


def irena_capacity_long(cfg: dict[str, Any], path: Path) -> pd.DataFrame:
    ic = cfg["sources"]["irena"]
    parsed = irena_dl.parse_export(cfg, path, assume_country=True)
    row = pv.current_source(out_path(cfg, "sources_register"), ic["source_id"]) or {}
    ver = f"{row.get('dataset_version') or 'version not supplied by publisher'}; accessed {row.get('access_date', '')[:10]}; sha256 {pv.sha256_file(path)[:12]}"
    label = parsed["original_technology"] + parsed["grid_connection"].map(
        lambda g: "" if g in ("", "All", "Total") else f" [{g}]")
    cls = parsed["original_technology"].map(lambda s: classify_irena(cfg, s))
    out = pd.DataFrame({
        "year": parsed["year"], "country_iso3": cfg["study"]["country"], "technology": [c[1] for c in cls],
        "original_technology": label, "installed_capacity_mw": parsed["installed_capacity_mw"],
        "installed_capacity_gw": parsed["installed_capacity_mw"] / 1000.0,
        "source_id": ic["source_id"], "source_dataset": ic["dataset_title"], "source_version": ver,
        "record_type": [c[0] for c in cls], "is_renewable": [c[2] for c in cls],
        "capacity_basis": IRENA_BASIS, "is_interim_source": False,
    })
    return add_changes(out, ["source_id", "original_technology"])


def build_capacity(cfg: dict[str, Any], gen_res: dict[str, Any]) -> dict[str, Any]:
    irena_path = irena_dl.current_file(cfg)
    if irena_path is not None:
        primary = irena_capacity_long(cfg, irena_path)
        alt = ember_capacity_long(cfg, gen_res)
        primary_id, interim = cfg["sources"]["irena"]["source_id"], False
    else:
        primary = ember_capacity_long(cfg, gen_res)
        alt = None
        primary_id, interim = cfg["sources"]["ember"]["source_id"], True
    if primary.duplicated(["year", "original_technology"]).any():
        raise ValueError("Duplicate capacity observations for year/technology")
    return {"all_years": primary, "alternative": alt, "primary_source_id": primary_id, "interim": interim}


def baseline_capacity(cfg: dict[str, Any], cap: pd.DataFrame, primary_source_id: str) -> pd.DataFrame:
    """Per-year GW for baseline columns (all available years, incl. pre-2000 for Δ)."""
    groups = cfg["mapping"]["baseline_groups"]
    pref = cfg["mapping"]["irena"].get("preferred_aggregates", {}) if primary_source_id.startswith("irena") else {}
    comp = cap[cap["record_type"] == "component"]
    agg = cap[cap["record_type"] == "aggregate"]
    years = sorted(cap["year"].unique())
    out = pd.DataFrame({"year": years})

    def series(group_cats: list[str], pref_label: str | None) -> list[float]:
        vals = []
        for y in years:
            v = np.nan
            if pref_label:
                a = agg[(agg["year"] == y) & (agg["original_technology"].map(_norm) == _norm(pref_label))]
                if len(a) and a["installed_capacity_gw"].notna().any():
                    v = float(a["installed_capacity_gw"].iloc[0])
            if np.isnan(v):
                c = comp[(comp["year"] == y) & comp["technology"].isin(group_cats)]["installed_capacity_gw"]
                # Strict: a sum with any missing component would understate capacity -> NA.
                v = float(c.sum()) if len(c) and c.notna().all() else np.nan
            vals.append(v)
        return vals

    for name in ("solar", "wind", "hydro", "bioenergy"):
        out[f"{name}_capacity_gw"] = series(groups[name], pref.get(name))
    ren_cats = [k for k, v in cfg["mapping"]["standard_categories"].items() if v["renewable"]]
    out["total_renewable_capacity_gw"] = series(ren_cats, pref.get("total_renewable"))
    for name in ("solar", "wind", "total_renewable"):
        col = f"{name}_capacity_gw"
        prev = out[col].shift(1)
        consecutive = out["year"].diff() == 1
        out[f"{name}_net_additions_gw"] = np.where(consecutive & prev.notna() & out[col].notna(), out[col] - prev, np.nan)
    prev = out["total_renewable_capacity_gw"].shift(1)
    out["total_renewable_capacity_growth_pct"] = np.where(
        (out["year"].diff() == 1) & (prev > 0), 100.0 * (out["total_renewable_capacity_gw"] - prev) / prev, np.nan)
    return out


def run(cfg: dict[str, Any], gen_res: dict[str, Any]) -> dict[str, Any]:
    res = build_capacity(cfg, gen_res)
    y0, y1 = year_range(cfg)
    allv = res["all_years"]
    main = allv[allv["year"].between(y0, y1)][CAP_COLUMNS].sort_values(["technology", "original_technology", "year"])
    path = out_path(cfg, "capacity")
    main.to_csv(path, index=False, float_format=FLOAT_FMT)
    pre = allv[allv["year"] < y0]
    pre_path = out_path(cfg, "pre2000_capacity")
    pre[CAP_COLUMNS].to_csv(pre_path, index=False, float_format=FLOAT_FMT)
    res.update({"main": main, "outputs": [path, pre_path],
                "baseline": baseline_capacity(cfg, allv, res["primary_source_id"])})
    return res
