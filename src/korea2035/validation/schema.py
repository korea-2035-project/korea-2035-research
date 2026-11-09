"""Column/type schemas for every processed output."""
from __future__ import annotations

import pandas as pd

from ..download.kpx import CSV_COLUMNS as KPX_COLUMNS
from ..processing.baseline import BASELINE_COLUMNS
from ..processing.capacity import CAP_COLUMNS, HIERARCHY_COLUMNS
from ..processing.capacity_factors import CF_COLUMNS
from ..processing.generation import GEN_COLUMNS
from ..provenance import SOURCES_COLUMNS

DISCREPANCY_COLUMNS = [
    "year", "metric", "technology", "source_a", "value_a", "source_b", "value_b",
    "absolute_difference", "percentage_difference", "potential_explanation", "review_status",
]

SCHEMAS: dict[str, dict] = {
    "generation": {"columns": GEN_COLUMNS, "numeric": ["year", "generation_twh", "generation_share_pct"]},
    "capacity": {"columns": CAP_COLUMNS, "numeric": ["year", "installed_capacity_mw", "installed_capacity_gw",
                                                     "annual_net_additions_mw", "annual_net_additions_gw", "annual_growth_pct"]},
    "baseline": {"columns": BASELINE_COLUMNS, "numeric": [c for c in BASELINE_COLUMNS
                                                         if c.endswith(("_twh", "_gw", "_pct")) or c == "year"]},
    "discrepancies": {"columns": DISCREPANCY_COLUMNS, "numeric": ["year", "value_a", "value_b"]},
    "kpx": {"columns": KPX_COLUMNS, "numeric": ["year", "value"]},
    "sources": {"columns": SOURCES_COLUMNS, "numeric": []},
    "irena_hierarchy_check": {"columns": HIERARCHY_COLUMNS, "numeric": ["year"]},
    "capacity_factors": {"columns": CF_COLUMNS, "numeric": ["year", "hours_in_year"]},
}


def check_schema(df: pd.DataFrame, key: str) -> list[str]:
    spec = SCHEMAS[key]
    issues = [f"{key}: missing column {c}" for c in spec["columns"] if c not in df.columns]
    for c in spec["numeric"]:
        if c in df.columns and not pd.api.types.is_numeric_dtype(df[c]) and df[c].notna().any():
            issues.append(f"{key}: column {c} is not numeric ({df[c].dtype})")
    if "year" in df.columns and df["year"].notna().any():
        if (df["year"].dropna() % 1 != 0).any():
            issues.append(f"{key}: non-integer years")
    return issues
