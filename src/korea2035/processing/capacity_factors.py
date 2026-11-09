"""Indicative annual capacity factors for solar and wind (descriptive, not model inputs).

Units: generation G in TWh, capacity C in GW, hours h_t = 8784 in leap years else 8760.

    cf_end_of_year  = G * 1000 / (C_t * h_t)
    cf_avg_capacity = G * 1000 / (((C_(t-1) + C_t) / 2) * h_t)

Results are fractions; ``*_pct`` columns are the same values x 100. The end-of-year method
understates the factor in fast-growing years (capacity commissioned during the year is
counted for the full year); the two-point average assumes uniform commissioning. Neither
corrects for commissioning dates, curtailment, or scope differences between Ember
generation and IRENA capacity (e.g. behind-the-meter PV).
"""
from __future__ import annotations

import calendar
from typing import Any

import numpy as np
import pandas as pd

from ..settings import FLOAT_FMT, out_path

CF_COLUMNS = [
    "year", "technology", "generation_twh", "capacity_gw", "capacity_previous_gw", "hours_in_year",
    "cf_end_of_year", "cf_avg_capacity", "cf_end_of_year_pct", "cf_avg_capacity_pct",
    "generation_source_id", "capacity_source_id", "capacity_is_interim", "indicative", "review_flag",
]


def hours_in_year(year: int) -> int:
    return 8784 if calendar.isleap(int(year)) else 8760


def cf_end_of_year(generation_twh: float, capacity_gw: float, hours: float) -> float:
    if pd.isna(generation_twh) or pd.isna(capacity_gw) or not capacity_gw > 0:
        return np.nan
    return generation_twh * 1000.0 / (capacity_gw * hours)


def cf_avg_capacity(generation_twh: float, capacity_previous_gw: float, capacity_gw: float, hours: float) -> float:
    if pd.isna(generation_twh) or pd.isna(capacity_previous_gw) or pd.isna(capacity_gw):
        return np.nan
    avg = (capacity_previous_gw + capacity_gw) / 2.0
    return generation_twh * 1000.0 / (avg * hours) if avg > 0 else np.nan


def build(cfg: dict[str, Any], baseline_all: pd.DataFrame) -> pd.DataFrame:
    """``baseline_all`` must include the prior year (for the average-capacity method)."""
    screen = cfg["study"].get("capacity_factor_screen", {})
    b = baseline_all.sort_values("year").set_index("year")
    rows = []
    for tech in ("solar", "wind"):
        g, c = b[f"{tech}_generation_twh"], b[f"{tech}_capacity_gw"]
        lo, hi = screen.get(tech, [np.nan, np.nan])
        for y in b.index:
            prev = c.get(y - 1, np.nan)
            h = hours_in_year(y)
            e = cf_end_of_year(g[y], c[y], h)
            a = cf_avg_capacity(g[y], prev, c[y], h)
            flags = []
            if pd.isna(prev):
                flags.append("no_prior_year_capacity_avg_method_na")
            for name, v in (("end_of_year", e), ("avg_capacity", a)):
                if pd.notna(v) and not (lo <= v <= hi):
                    flags.append(f"cf_{name}_outside_screen_{lo:g}-{hi:g}")
            rows.append({"year": int(y), "technology": tech, "generation_twh": g[y], "capacity_gw": c[y],
                         "capacity_previous_gw": prev, "hours_in_year": h, "cf_end_of_year": e,
                         "cf_avg_capacity": a, "cf_end_of_year_pct": 100.0 * e, "cf_avg_capacity_pct": 100.0 * a,
                         "generation_source_id": b.at[y, "generation_source_id"] if "generation_source_id" in b else "",
                         "capacity_source_id": b.at[y, "capacity_source_id"] if "capacity_source_id" in b else "",
                         "capacity_is_interim": b.at[y, "capacity_is_interim"] if "capacity_is_interim" in b else pd.NA,
                         "indicative": True, "review_flag": "; ".join(flags)})
    return pd.DataFrame(rows, columns=CF_COLUMNS)


def run(cfg: dict[str, Any], baseline_all: pd.DataFrame, y0: int, y1: int) -> dict[str, Any]:
    df = build(cfg, baseline_all)
    df = df[df["year"].between(y0, y1)].reset_index(drop=True)
    p = out_path(cfg, "capacity_factors")
    p.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(p, index=False, float_format=FLOAT_FMT, na_rep="NA")
    return {"capacity_factors": df, "outputs": [p]}
