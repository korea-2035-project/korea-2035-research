"""Cross-source comparisons (Ember vs KPX, primary capacity vs KPX, IRENA vs Ember).

Only comparable quantities are compared; values are kept side by side and never
overwritten. Percentage difference = 100*(b - a)/a, NA when a is zero or missing.
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from ..settings import FLOAT_FMT, out_path, year_range
from .integrity import safe_pct
from .schema import DISCREPANCY_COLUMNS

EXPLAIN = {
    "total_generation_utilities": (
        "KPX 060101 'Total' covers utility (business-use) generators only; Ember is national total incl. "
        "non-utility/self-generation and behind-the-meter solar where estimated."),
    "total_generation_broad": (
        "KPX 060101 'Utilities + non-utility in common use' is KPX's broadest total; residual gaps may reflect "
        "self-consumption accounting, gross vs net measurement and Ember estimation of embedded solar."),
    "nuclear": "Same plants; differences reflect rounding, revisions or gross/net measurement.",
    "solar": ("KPX by-energy table excludes self-generation (자가용); Ember may include estimated behind-the-meter "
              "/ distributed PV. Small differences = rounding/revision."),
    "wind": "KPX utility wind vs Ember wind; onshore/offshore not split by either source.",
    "hydro": ("KPX row '수력' (conventional incl. small hydro) vs Ember hydro; pumped storage excluded from both "
              "(KPX reports it as separate row '양수')."),
    "bioenergy": ("KPX bioenergy (바이오에너지 + 매립가스) vs Ember bioenergy. Large gaps may reflect differing "
                  "treatment of co-firing, waste (폐기물), by-product gas, fuel cells or self-generation; "
                  "UNRESOLVED - requires review of Ember methodology for KOR."),
    "renewables_strict": ("KPX sum of strictly renewable rows (solar, wind, hydro, bioenergy incl. landfill gas, "
                          "marine) vs Ember renewables. Excludes Korean 'new energy' (fuel cells, IGCC) and waste."),
    "renewables_kpx_new_and_renewable": (
        "DEFINITIONAL: KPX '신재생 계' is Korean 'new & renewable' energy incl. fuel cells, IGCC and non-biogenic "
        "waste; not comparable to the international renewable definition. Shown for transparency only."),
    "capacity": ("KPX 020702 counts utility facilities only (self-generation excluded) and does not state the "
                 "reference date; primary capacity source has different scope/method."),
}


def _rows(metric: str, tech: str, a_name: str, a: pd.Series, b_name: str, b: pd.Series, explain_key: str) -> list[dict]:
    out = []
    for y in sorted(set(a.dropna().index) & set(b.dropna().index)):
        va, vb = float(a[y]), float(b[y])
        pct = safe_pct(vb - va, va)
        if pd.isna(pct):
            status = "not_assessable_zero_or_missing_denominator"
        elif abs(pct) <= 1.0:
            status = "consistent_within_1pct"
        elif abs(pct) <= 5.0:
            status = "minor_difference_explained_by_scope"
        else:
            status = "material_difference_review"
        if explain_key == "renewables_kpx_new_and_renewable":
            status = "definitional_not_comparable"
        out.append({"year": int(y), "metric": metric, "technology": tech, "source_a": a_name, "value_a": va,
                    "source_b": b_name, "value_b": vb, "absolute_difference": vb - va,
                    "percentage_difference": pct, "potential_explanation": EXPLAIN[explain_key],
                    "review_status": status})
    return out


def kpx_by_category(kpx: pd.DataFrame, total_field: str) -> pd.DataFrame:
    """Per year x category totals from a KPX by-energy table (row 'Total' column)."""
    d = kpx[kpx["column_field"] == total_field] if (kpx["column_field"].fillna("") != "").any() \
        else kpx[kpx["column_header"].fillna("").str.fullmatch("Total")]
    return d.pivot_table(index="year", columns="kpx_category", values="value", aggfunc="sum")


def build(cfg: dict[str, Any], gen_res: dict[str, Any], cap_res: dict[str, Any]) -> pd.DataFrame:
    root = cfg["root"]
    kc = cfg["sources"]["kpx"]["tables"]
    mp = cfg["mapping"]["kpx"]
    y0, y1 = year_range(cfg)
    tot = gen_res["totals"].set_index("year")
    tot = tot[(tot.index >= y0) & (tot.index <= y1)]
    long = gen_res["long"]
    comp = long[long["record_type"] == "component"]
    ember_by_cat = comp.pivot_table(index="year", columns="electricity_source", values="generation_twh", aggfunc="sum")
    E = "Ember"
    rows: list[dict] = []

    # (1) KPX 060101 one row per year (MWh)
    p = root / kc["generation_by_source"]["output"]
    if p.exists():
        k = pd.read_csv(p)
        cols = mp["generation_by_source_columns"]
        piv = k.pivot_table(index="year", columns="column_field", values="value", aggfunc="first") / 1e6  # MWh->TWh
        K = "KPX EPSIS 060101"
        rows += _rows("total_generation_twh", "all", E, tot["total_generation_twh"], K + " Total (utilities)",
                      piv.get(cols["utilities_total"], pd.Series(dtype=float)), "total_generation_utilities")
        rows += _rows("total_generation_twh", "all", E, tot["total_generation_twh"],
                      K + " Utilities + non-utility in common use",
                      piv.get(cols["total_utilities_plus_nonutility_common_use"], pd.Series(dtype=float)),
                      "total_generation_broad")
        rows += _rows("generation_twh", "nuclear", E, ember_by_cat.get("nuclear", pd.Series(dtype=float)),
                      K + " Nuclear", piv.get(cols["nuclear"], pd.Series(dtype=float)), "nuclear")

    # (2) KPX 060102 by energy (GWh)
    p = root / kc["generation_by_energy"]["output"]
    if p.exists():
        k = pd.read_csv(p)
        cat = kpx_by_category(k, mp["row_total_column"]["generation_by_energy"]) / 1000.0  # GWh->TWh
        K = "KPX EPSIS 060102"
        for tech, ecol, kcols in (("solar", "solar", ["solar"]), ("wind", "wind_unspecified", ["wind_unspecified"]),
                                  ("hydro", "hydro", ["hydro"]), ("bioenergy", "bioenergy", ["bioenergy"])):
            kv = cat[[c for c in kcols if c in cat.columns]].sum(axis=1, min_count=1) if any(c in cat.columns for c in kcols) else pd.Series(dtype=float)
            rows += _rows("generation_twh", tech, E, ember_by_cat.get(ecol, pd.Series(dtype=float)), f"{K} {tech}", kv, tech)
        ren_cats = [c for c in ("solar", "wind_unspecified", "hydro", "bioenergy", "other_renewables", "geothermal") if c in cat.columns]
        rows += _rows("renewable_generation_twh", "renewables", E, tot["renewable_generation_twh"],
                      f"{K} strict renewable rows", cat[ren_cats].sum(axis=1, min_count=1), "renewables_strict")
        nr = k[(k["label_normalised"] == "신재생계") & (k["column_field"] == mp["row_total_column"]["generation_by_energy"])]
        rows += _rows("renewable_generation_twh", "new_and_renewable_korean_definition", E, tot["renewable_generation_twh"],
                      f"{K} 신재생 계 (New&Renewable total)", nr.set_index("year")["value"] / 1000.0,
                      "renewables_kpx_new_and_renewable")

    # (3) Capacity: primary (IRENA or Ember interim) vs KPX 020702 (MW)
    p = root / kc["capacity_by_energy"]["output"]
    capb = cap_res["baseline"].set_index("year")
    pname = "IRENA" if not cap_res["interim"] else "Ember (interim capacity)"
    if p.exists():
        k = pd.read_csv(p)
        cat = kpx_by_category(k, mp["row_total_column"]["capacity_by_energy"]) / 1000.0  # MW->GW
        K = "KPX EPSIS 020702"
        for tech, bcol, kcol in (("solar", "solar_capacity_gw", "solar"), ("wind", "wind_capacity_gw", "wind_unspecified"),
                                 ("hydro", "hydro_capacity_gw", "hydro"), ("bioenergy", "bioenergy_capacity_gw", "bioenergy")):
            if kcol in cat.columns:
                rows += _rows("installed_capacity_gw", tech, pname, capb[bcol], f"{K} {tech}", cat[kcol], "capacity")

    # (4) IRENA vs Ember capacity, when both exist
    if cap_res.get("alternative") is not None:
        from ..processing.capacity import baseline_capacity
        alt = baseline_capacity(cfg, cap_res["alternative"], cfg["sources"]["ember"]["source_id"]).set_index("year")
        for col in ("solar_capacity_gw", "wind_capacity_gw", "hydro_capacity_gw", "total_renewable_capacity_gw"):
            rows += _rows("installed_capacity_gw", col.replace("_capacity_gw", ""), "IRENA", capb[col],
                          "Ember capacity", alt[col], "capacity")
    df = pd.DataFrame(rows, columns=DISCREPANCY_COLUMNS)
    df = df[df["year"].between(y0, y1)] if len(df) else df
    return df.sort_values(["metric", "technology", "source_b", "year"], kind="stable").reset_index(drop=True)


CAPACITY_RECON_COLUMNS = [
    "year", "technology", "irena_gw", "irena_component_sum_gw", "ember_gw", "kpx_gw",
    "ember_minus_irena_gw", "ember_vs_irena_pct", "kpx_minus_irena_gw", "kpx_vs_irena_pct", "note",
]
RECON_NOTES = {
    "solar": "IRENA 'Solar energy' (reported aggregate); KPX utility facilities only (self-generation excluded).",
    "wind": "IRENA 'Wind energy' = onshore + offshore; KPX wind not split.",
    "hydro": "Renewable hydropower excl. pumped storage (all sources).",
    "bioenergy": "IRENA bioenergy = solid + liquid + gas biofuels + renewable waste; KPX bioenergy + landfill gas.",
    "total_renewable": ("IRENA 'Renewable energy' (reported aggregate, excl. pumped hydro); KPX sum of strictly "
                        "renewable rows (excl. fuel cells, IGCC, waste, pumped storage)."),
}


def capacity_reconciliation(cfg: dict[str, Any], cap_res: dict[str, Any]) -> pd.DataFrame:
    """Year-by-year installed capacity: IRENA (primary) vs Ember (secondary) vs KPX (2018+).

    Differences are B - IRENA; percentages are 100*(B - IRENA)/IRENA, NA if IRENA is 0 or NA.
    No value is adjusted. When IRENA is not available all IRENA-based columns are NA.
    """
    from ..processing.capacity import baseline_capacity
    y0, y1 = year_range(cfg)
    years = list(range(y0, y1 + 1))
    if cap_res["interim"]:
        irena = pd.DataFrame(index=years)
        ember = cap_res["baseline"].set_index("year")
    else:
        irena = cap_res["baseline"].set_index("year")
        ember = baseline_capacity(cfg, cap_res["alternative"], cfg["sources"]["ember"]["source_id"]).set_index("year") \
            if cap_res.get("alternative") is not None else pd.DataFrame(index=years)
    kc = cfg["sources"]["kpx"]["tables"]["capacity_by_energy"]
    kp = cfg["root"] / kc["output"]
    kcat = pd.DataFrame()
    if kp.exists():
        kcat = kpx_by_category(pd.read_csv(kp), cfg["mapping"]["kpx"]["row_total_column"]["capacity_by_energy"]) / 1000.0
    kmap = {"solar": ["solar"], "wind": ["wind_unspecified"], "hydro": ["hydro"], "bioenergy": ["bioenergy"],
            "total_renewable": ["solar", "wind_unspecified", "hydro", "bioenergy", "other_renewables", "geothermal"]}
    rows = []
    for tech in ("solar", "wind", "hydro", "bioenergy", "total_renewable"):
        col, scol = f"{tech}_capacity_gw", f"{tech}_component_sum_gw"
        cols = [c for c in kmap[tech] if c in kcat.columns]
        ks = kcat[cols].sum(axis=1, min_count=1) if cols else pd.Series(dtype=float)
        for y in years:
            i = irena[col].get(y, np.nan) if col in irena else np.nan
            isum = irena[scol].get(y, np.nan) if scol in irena else np.nan
            e = ember[col].get(y, np.nan) if col in ember else np.nan
            k = ks.get(y, np.nan)
            rows.append({"year": y, "technology": tech, "irena_gw": i, "irena_component_sum_gw": isum,
                         "ember_gw": e, "kpx_gw": k,
                         "ember_minus_irena_gw": e - i if pd.notna(e) and pd.notna(i) else np.nan,
                         "ember_vs_irena_pct": safe_pct(e - i, i) if pd.notna(e) else np.nan,
                         "kpx_minus_irena_gw": k - i if pd.notna(k) and pd.notna(i) else np.nan,
                         "kpx_vs_irena_pct": safe_pct(k - i, i) if pd.notna(k) else np.nan,
                         "note": RECON_NOTES[tech] + (" IRENA not available (interim run)." if cap_res["interim"] else "")})
    return pd.DataFrame(rows, columns=CAPACITY_RECON_COLUMNS)


def run(cfg: dict[str, Any], gen_res: dict[str, Any], cap_res: dict[str, Any]) -> dict[str, Any]:
    df = build(cfg, gen_res, cap_res)
    p = out_path(cfg, "discrepancies")
    df.to_csv(p, index=False, float_format=FLOAT_FMT, na_rep="NA")
    cr = capacity_reconciliation(cfg, cap_res)
    p2 = out_path(cfg, "capacity_reconciliation")
    p2.parent.mkdir(parents=True, exist_ok=True)
    cr.to_csv(p2, index=False, float_format=FLOAT_FMT, na_rep="NA")
    return {"discrepancies": df, "capacity_reconciliation": cr, "outputs": [p, p2]}


__all__ = ["build", "run", "kpx_by_category", "capacity_reconciliation"]
