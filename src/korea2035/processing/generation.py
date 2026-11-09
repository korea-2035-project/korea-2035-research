"""Ember generation -> harmonised long table, auditable national totals, pre-2000 supplement.

Renewable generation R_t = sum of *component* rows whose standard category is renewable
(solar, wind, hydro, bioenergy, geothermal, other renewables). Publisher aggregates
('Renewables', 'Total generation', ...) are never added to components; they are kept
as separate records and used only for cross-checks. Nuclear is non-renewable.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from .. import provenance as pv
from ..download import ember as ember_dl
from ..settings import FLOAT_FMT, out_path, year_range

GEN_COLUMNS = [
    "year", "country_iso3", "electricity_source", "original_source_name", "generation_twh",
    "generation_share_pct", "source_id", "source_dataset", "source_version",
    "record_type", "is_renewable", "generation_basis",
]
BASIS = "Ember national total electricity generation (all producers, as published by Ember)"
RECONCILE_TOL_TWH = 0.0105  # Ember values are rounded to 3 dp; sums of up to ~10 items


def _norm(s: str) -> str:
    return " ".join(str(s).split()).lower()


def classify_ember(cfg: dict[str, Any], label: str) -> tuple[str, str, bool]:
    """Return (record_type, standard_category, is_renewable) for an Ember source label."""
    m = cfg["mapping"]
    em = m["ember"]
    cats = m["standard_categories"]
    comps = {_norm(k): v for k, v in em["components"].items()}
    if _norm(label) in comps:
        cat = comps[_norm(label)]
        return "component", cat, bool(cats[cat]["renewable"])
    if _norm(label) in {_norm(a) for a in em["aggregates"]}:
        return "aggregate", "aggregate:" + _norm(label).replace(" ", "_").replace(",", ""), False
    if _norm(label) in {_norm(a) for a in em["non_generation"]}:
        return "non_generation", "non_generation:" + _norm(label).replace(" ", "_"), False
    return "component", "unclassified", False


def read_ember(cfg: dict[str, Any], path: Path) -> pd.DataFrame:
    """Read an archived Ember file and return KOR rows in the wide schema (all years)."""
    ec = cfg["sources"]["ember"]
    df = pd.read_csv(path, dtype={"Year": int}, low_memory=False)
    schema = ember_dl.detect_schema(list(df.columns), ec["expected_columns"])
    iso = ec["country_iso3"]
    if schema == ember_dl.LONG_LEGACY:
        df = legacy_to_wide(df, iso)
    out = df[df["ISO 3 code"] == iso].copy()
    if out.empty:
        raise ValueError(f"No {iso} rows in {path.name}")
    if out["Area"].nunique() != 1:
        raise ValueError(f"Ambiguous area names for {iso}: {out['Area'].unique()}")
    return out


def legacy_to_wide(df: pd.DataFrame, iso: str) -> pd.DataFrame:
    """Convert the older long Ember layout (Category/Subcategory/Variable/Unit/Value)."""
    code_col = "Country code" if "Country code" in df.columns else "ISO 3 code"
    d = df[df[code_col] == iso]
    gen = d[(d["Category"] == "Electricity generation") & (d["Unit"] == "TWh")]
    share = d[(d["Category"] == "Electricity generation") & (d["Unit"] == "%")]
    cap = d[(d["Category"] == "Capacity") & (d["Unit"] == "GW")]
    key = ["Area", "Year", "Variable"]
    w = gen[key + ["Subcategory", "Value"]].rename(columns={"Value": "Generation (TWh)"})
    w = w.merge(share[key + ["Value"]].rename(columns={"Value": "Share of generation (%)"}), on=key, how="left")
    w = w.merge(cap[key + ["Value"]].rename(columns={"Value": "Capacity (GW)"}), on=key, how="left")
    w["ISO 3 code"] = iso
    w["Area type"] = "Country or economy"
    w["Is aggregated source"] = w["Subcategory"].ne("Fuel")
    return w.rename(columns={"Variable": "Electricity source"}).drop(columns=["Subcategory"])


def source_version_label(cfg: dict[str, Any], path: Path) -> str:
    row = pv.current_source(out_path(cfg, "sources_register"), cfg["sources"]["ember"]["source_id"])
    sha = pv.sha256_file(path)[:12]
    acc = (row or {}).get("access_date", "")[:10]
    ver = (row or {}).get("dataset_version") or "version not supplied by publisher"
    return f"{ver}; accessed {acc}; sha256 {sha}"


def build_generation(cfg: dict[str, Any], path: Path | None = None) -> dict[str, pd.DataFrame]:
    ec = cfg["sources"]["ember"]
    path = path or ember_dl.current_file(cfg)
    if path is None:
        raise FileNotFoundError("No Ember original available; run `download` first")
    kor = read_ember(cfg, path)
    y0, y1 = year_range(cfg)
    cls = kor["Electricity source"].map(lambda s: classify_ember(cfg, s))
    long = pd.DataFrame({
        "year": kor["Year"].astype(int),
        "country_iso3": ec["country_iso3"],
        "electricity_source": [c[1] for c in cls],
        "original_source_name": kor["Electricity source"],
        "generation_twh": pd.to_numeric(kor["Generation (TWh)"], errors="coerce"),
        "generation_share_pct": pd.to_numeric(kor["Share of generation (%)"], errors="coerce"),
        "source_id": ec["source_id"],
        "source_dataset": ec["dataset_title"],
        "source_version": source_version_label(cfg, path),
        "record_type": [c[0] for c in cls],
        "is_renewable": [c[2] for c in cls],
        "generation_basis": BASIS,
    })
    # Ember flag must agree with our component/aggregate split (no double counting).
    flag = kor["Is aggregated source"].astype(str).str.lower().isin(["true", "1"])
    clash = long[(long["record_type"] == "component") & flag.values]
    if not clash.empty:
        raise ValueError(f"Ember marks these as aggregates but mapping says component: "
                         f"{sorted(clash['original_source_name'].unique())}")
    long = long.sort_values(["year", "record_type", "electricity_source"], kind="stable").reset_index(drop=True)
    if long.duplicated(["year", "original_source_name"]).any():
        raise ValueError("Duplicate Ember observations for year/source")
    capacity = pd.DataFrame({
        "year": kor["Year"].astype(int), "original_source_name": kor["Electricity source"],
        "capacity_gw": pd.to_numeric(kor["Capacity (GW)"], errors="coerce"),
    })
    main = long[(long["year"] >= y0) & (long["year"] <= y1)].reset_index(drop=True)
    pre = long[long["year"] < y0].reset_index(drop=True)
    return {"long": main, "pre2000": pre, "all_years": long, "ember_capacity": capacity, "path": path}


def national_totals(cfg: dict[str, Any], long: pd.DataFrame) -> pd.DataFrame:
    """Auditable per-year totals: total G_t, renewable R_t, cross-checks vs Ember aggregates."""
    rows = []
    for year, g in long.groupby("year"):
        comp = g[(g["record_type"] == "component")]
        agg = g[g["record_type"] == "aggregate"].set_index("original_source_name")["generation_twh"]
        agg.index = agg.index.map(_norm)
        total = agg.get("total generation")
        ren_comp = comp[comp["is_renewable"]]
        # Strict: R_t is NA if any renewable component is missing that year (no partial sums).
        r = ren_comp["generation_twh"].sum() if len(ren_comp) and ren_comp["generation_twh"].notna().all() else None
        comp_sum = comp["generation_twh"].sum(min_count=1)
        rows.append({
            "year": int(year),
            "total_generation_twh": total,
            "sum_of_component_generation_twh": comp_sum,
            "total_minus_components_twh": (total - comp_sum) if pd.notna(total) else None,
            "renewable_generation_twh": r,
            "renewable_components_used": ";".join(sorted(ren_comp.dropna(subset=["generation_twh"])["original_source_name"])),
            "ember_renewables_aggregate_twh": agg.get("renewables"),
            "renewable_minus_ember_aggregate_twh": (r - agg.get("renewables")) if r is not None and pd.notna(agg.get("renewables")) else None,
            "renewable_share_pct": (100.0 * r / total) if (r is not None and pd.notna(total) and total > 0) else None,
            "nuclear_generation_twh": comp.loc[comp["electricity_source"] == "nuclear", "generation_twh"].sum(min_count=1),
            "denominator_definition": "Ember 'Total generation' (national total; excludes net imports)",
        })
    out = pd.DataFrame(rows)
    out["components_reconcile"] = out["total_minus_components_twh"].abs() <= RECONCILE_TOL_TWH
    out["renewables_reconcile"] = out["renewable_minus_ember_aggregate_twh"].abs() <= RECONCILE_TOL_TWH
    return out


def run(cfg: dict[str, Any]) -> dict[str, Any]:
    res = build_generation(cfg)
    gen_path = out_path(cfg, "generation")
    gen_path.parent.mkdir(parents=True, exist_ok=True)
    res["long"][GEN_COLUMNS].to_csv(gen_path, index=False, float_format=FLOAT_FMT)
    # Totals for all available years (pre-2000 kept only to compute year-2000 changes).
    totals = national_totals(cfg, res["all_years"])
    y0, y1 = year_range(cfg)
    totals["in_study_period"] = totals["year"].between(y0, y1)
    tpath = out_path(cfg, "generation_totals_audit")
    tpath.parent.mkdir(parents=True, exist_ok=True)
    totals.to_csv(tpath, index=False, float_format=FLOAT_FMT)
    pre_path = out_path(cfg, "pre2000_generation")
    pre = res["pre2000"][GEN_COLUMNS].copy()
    pre["note"] = "Descriptive only; pre-2000 definitions/completeness not verified for analysis"
    pre.to_csv(pre_path, index=False, float_format=FLOAT_FMT)
    res.update({"totals": totals, "outputs": [gen_path, tpath, pre_path]})
    return res
