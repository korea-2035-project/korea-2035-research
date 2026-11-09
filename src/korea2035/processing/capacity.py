"""Installed capacity: IRENA (primary: official statistics extract or IRENASTAT export) or
Ember (interim, flagged, only when no IRENA original is archived).

IRENA labels are classified by an explicit hierarchy (config/technology_mapping.yaml): only
non-overlapping components are summed; baseline columns use publisher-reported aggregates
when present; independently computed component sums are kept for reconciliation.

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


def irena_roles(cfg: dict[str, Any], labels) -> dict[str, tuple[str, str, bool]]:
    """Role of every IRENA label present in a dataset -> (record_type, technology, is_renewable).

    record_type: component | subcomponent | aggregate | excluded | unresolved. A subcomponent
    whose parent is absent from the dataset is promoted to component (category inherited from
    its nearest mapped ancestor), so legacy exports with a different depth still classify.
    """
    im = cfg["mapping"]["irena"]
    cats = cfg["mapping"]["standard_categories"]
    comps = {_norm(k): v for k, v in im["components"].items()}
    parent = {_norm(k): _norm(v) for k, v in (im.get("subcomponents") or {}).items()}
    excl = {_norm(k): v for k, v in (im.get("excluded") or {}).items()}
    aggs = {_norm(k) for k in (im.get("aggregates") or {})}
    present = {_norm(x) for x in labels}

    def category(n: str) -> str:
        seen = set()
        while n in parent and n not in comps and n not in seen:
            seen.add(n)
            n = parent[n]
        return comps.get(n, "unclassified")

    out: dict[str, tuple[str, str, bool]] = {}
    for lab in labels:
        n = _norm(lab)
        if n in comps:
            out[lab] = ("component", comps[n], bool(cats[comps[n]]["renewable"]))
        elif n in parent:
            cat = category(n)
            rtype = "subcomponent" if parent[n] in present else "component"
            out[lab] = (rtype, cat, bool(cats.get(cat, {}).get("renewable", False)))
        elif n in excl:
            out[lab] = ("excluded", excl[n], False)
        elif n in aggs:
            out[lab] = ("aggregate", "aggregate:" + n.replace(" ", "_"), False)
        else:
            out[lab] = ("unresolved", "unclassified", False)
    return out


def classify_irena(cfg: dict[str, Any], label: str) -> tuple[str, str, bool]:
    """Single-label convenience wrapper (label assumed to be the only one present)."""
    return irena_roles(cfg, [label])[label]


def _decimals(x: float) -> int:
    r = repr(float(x))
    return 0 if "e" in r or r.endswith(".0") else len(r.split(".")[1])


HIERARCHY_COLUMNS = [
    "year", "parent", "parent_role", "reported_mw", "children_reported", "children_missing_this_year",
    "computed_children_sum_mw", "difference_mw", "rounding_bound_mw", "status", "cause", "note",
]


def irena_hierarchy_check(cfg: dict[str, Any], parsed: pd.DataFrame, tol_mw: float = 0.5) -> pd.DataFrame:
    """Reported parent value vs independently computed sum of its DIRECT children, per year.

    Source values are never adjusted. Rows absent from the source for a year are 'not reported'
    (IRENA omits zero/non-existent technologies); an explicit NA child -> 'incomplete'.
    Differences > tol are classified: missing_observation | classification | rounding | unexplained.
    """
    im = cfg["mapping"]["irena"]
    if parsed is None or parsed.empty:
        return pd.DataFrame(columns=HIERARCHY_COLUMNS)
    d = parsed.copy()
    d["n"] = d["original_technology"].map(_norm)
    roles = irena_roles(cfg, d["original_technology"].unique())
    d["role"] = d["original_technology"].map(lambda t: roles[t][0])
    unresolved = sorted(d.loc[d["role"] == "unresolved", "original_technology"].unique())
    children: dict[str, list[str]] = {}
    for k, v in (im.get("aggregates") or {}).items():
        children.setdefault(_norm(k), []).extend(_norm(c) for c in (v or []))
    for k, v in (im.get("subcomponents") or {}).items():
        children.setdefault(_norm(v), []).append(_norm(k))
    present = set(d["n"])
    val = d.set_index(["n", "year"])["installed_capacity_mw"]
    label = dict(zip(d["n"], d["original_technology"]))
    role_n = dict(zip(d["n"], d["role"]))
    rows = []
    for p, kids in children.items():
        kids = [k for k in dict.fromkeys(kids) if k in present]
        if p not in present or not kids:
            continue
        for y in sorted(d.loc[d["n"] == p, "year"].unique()):
            rep = val.get((p, y), np.nan)
            here = [k for k in kids if (k, y) in val.index]
            gone = [k for k in kids if (k, y) not in val.index]
            vals = [val[(k, y)] for k in here]
            comp = float(np.sum(vals)) if here and all(pd.notna(v) for v in vals) else np.nan
            diff = rep - comp if pd.notna(rep) and pd.notna(comp) else np.nan
            used = [v for v in [rep, *vals] if pd.notna(v)]
            bound = 0.5 * 10 ** (-min(_decimals(v) for v in used)) * len(used) if used else np.nan
            note = ""
            if not here:
                status, cause, note = "no_children_reported", "", "parent reported without child rows this year"
            elif pd.isna(comp) or pd.isna(rep):
                status, cause = "incomplete", "missing_observation"
                note = "explicit NA in parent or a child; sum not computed (no partial totals)"
            elif abs(diff) <= tol_mw:
                status, cause = "pass", ""
            else:
                status = "difference_review"
                if gone:
                    cause, note = "missing_observation", "child rows absent this year: " + ", ".join(label[k] for k in gone)
                elif unresolved:
                    cause, note = "classification", "unresolved labels in source: " + ", ".join(unresolved)
                elif abs(diff) <= bound:
                    cause, note = "rounding", f"within published-precision bound {bound:g} MW"
                else:
                    cause, note = "unexplained", "requires publisher query"
            rows.append({"year": int(y), "parent": label[p], "parent_role": role_n[p], "reported_mw": rep,
                         "children_reported": "; ".join(label[k] for k in here),
                         "children_missing_this_year": "; ".join(label[k] for k in gone),
                         "computed_children_sum_mw": comp, "difference_mw": diff, "rounding_bound_mw": bound,
                         "status": status, "cause": cause, "note": note})
    out = pd.DataFrame(rows, columns=HIERARCHY_COLUMNS)
    return out.sort_values(["parent", "year"], kind="stable").reset_index(drop=True)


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


def irena_capacity_long(cfg: dict[str, Any], path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(capacity rows in CAP_COLUMNS form, parsed source records)."""
    ic = cfg["sources"]["irena"]
    parsed = irena_dl.parse_export(cfg, path, assume_country=True)
    row = pv.current_source(out_path(cfg, "sources_register"), ic["source_id"]) or {}
    ver = f"{row.get('dataset_version') or 'version not supplied by publisher'}; accessed {row.get('access_date', '')[:10]}; sha256 {pv.sha256_file(path)[:12]}"
    label = parsed["original_technology"] + parsed["grid_connection"].map(
        lambda g: "" if g in ("", "All", "Total") else f" [{g}]")
    roles = irena_roles(cfg, parsed["original_technology"].unique())
    cls = parsed["original_technology"].map(roles)
    out = pd.DataFrame({
        "year": parsed["year"], "country_iso3": cfg["study"]["country"], "technology": [c[1] for c in cls],
        "original_technology": label, "installed_capacity_mw": parsed["installed_capacity_mw"],
        "installed_capacity_gw": parsed["installed_capacity_mw"] / 1000.0,
        "source_id": ic["source_id"], "source_dataset": ic["dataset_title"], "source_version": ver,
        "record_type": [c[0] for c in cls], "is_renewable": [c[2] for c in cls],
        "capacity_basis": IRENA_BASIS, "is_interim_source": False,
    })
    return add_changes(out, ["source_id", "original_technology"]), parsed


def build_capacity(cfg: dict[str, Any], gen_res: dict[str, Any]) -> dict[str, Any]:
    irena_path = irena_dl.current_file(cfg)
    if irena_path is not None:
        primary, parsed = irena_capacity_long(cfg, irena_path)
        alt = ember_capacity_long(cfg, gen_res)
        primary_id, interim = cfg["sources"]["irena"]["source_id"], False
    else:
        primary = ember_capacity_long(cfg, gen_res)
        alt = parsed = None
        primary_id, interim = cfg["sources"]["ember"]["source_id"], True
    if primary.duplicated(["year", "original_technology"]).any():
        raise ValueError("Duplicate capacity observations for year/technology")
    hier = irena_hierarchy_check(cfg, parsed) if not interim else pd.DataFrame(columns=HIERARCHY_COLUMNS)
    return {"all_years": primary, "alternative": alt, "primary_source_id": primary_id, "interim": interim,
            "hierarchy": hier}


def baseline_capacity(cfg: dict[str, Any], cap: pd.DataFrame, primary_source_id: str) -> pd.DataFrame:
    """Per-year GW for baseline columns (all available years, incl. pre-2000 for Δ)."""
    groups = cfg["mapping"]["baseline_groups"]
    pref = cfg["mapping"]["irena"].get("preferred_aggregates", {}) if primary_source_id.startswith("irena") else {}
    comp = cap[cap["record_type"] == "component"]
    agg = cap[cap["record_type"] == "aggregate"]
    years = sorted(cap["year"].unique())
    out = pd.DataFrame({"year": years})

    def series(group_cats: list[str], pref_labels) -> list[float]:
        labels = [pref_labels] if isinstance(pref_labels, str) else list(pref_labels or [])
        vals = []
        for y in years:
            v = np.nan
            for lab in labels:
                a = agg[(agg["year"] == y) & (agg["original_technology"].map(_norm) == _norm(lab))]
                if len(a) and a["installed_capacity_gw"].notna().any():
                    v = float(a["installed_capacity_gw"].iloc[0])
                    break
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
    # Independently computed component sums (strict), kept for reconciliation only.
    for name in ("solar", "wind", "hydro", "bioenergy"):
        out[f"{name}_component_sum_gw"] = series(groups[name], None)
    out["total_renewable_component_sum_gw"] = series(ren_cats, None)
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
    hpath = out_path(cfg, "irena_hierarchy_check")
    hpath.parent.mkdir(parents=True, exist_ok=True)
    res["hierarchy"].to_csv(hpath, index=False, float_format=FLOAT_FMT, na_rep="NA")
    res.update({"main": main, "outputs": [path, pre_path, hpath],
                "baseline": baseline_capacity(cfg, allv, res["primary_source_id"])})
    return res
