"""Reconciliation of named operational capacity with the IRENA 2025 baseline, investigation
records, and Phase 3 suitability flags.

* A negative residual (named > IRENA) is never auto-classified as double counting: it needs an
  investigation record (statistical scope, reporting dates, technology definitions) with a
  conclusion: double_counting | scope_difference | timing_difference | definition_difference |
  unresolved.
* A material unresolved difference (> materiality.pct_of_irena_2025 % of IRENA 2025 capacity or
  > materiality.abs_mw) flags every output of that technology ``unsuitable_pending_resolution``
  unless explicitly accepted (config ``accepted_discrepancies`` with a sensitivity treatment).
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from ..settings import out_path
from .common import p2path, read_csv

IRENA_LABEL = {"offshore_wind": "Offshore wind energy", "onshore_wind": "Onshore wind energy",
               "solar_utility": "Solar photovoltaic"}
INVESTIGATION_COLUMNS = ["investigation_id", "technology", "year", "issue", "statistical_scope", "reporting_dates",
                         "technology_definitions", "evidence_ids", "conclusion", "decided_by", "decision_date", "gap_mw"]
EXPLAINED = {"scope_difference", "timing_difference", "definition_difference"}


def irena_capacity(cfg) -> pd.DataFrame:
    """IRENA capacity by technology and year (MW) from the Phase 1 processed file."""
    cap = pd.read_csv(out_path(cfg, "capacity"))
    cap = cap[cap["source_id"].astype(str).str.startswith("irena")]
    rows = []
    for tech, lab in IRENA_LABEL.items():
        d = cap[cap["original_technology"] == lab]
        for r in d.itertuples():
            rows.append({"technology": tech, "year": int(r.year), "irena_mw": float(r.installed_capacity_mw)})
    return pd.DataFrame(rows)


def named_operational(projects: pd.DataFrame) -> pd.DataFrame:
    p = projects[projects["technology"].isin(IRENA_LABEL)].copy()
    p["op_verified"] = p["operational_by_2025_verified"].astype(bool)
    p["op_tracker"] = p["operational_by_2025_tracker"].astype(bool)
    return p[p["op_verified"] | p["op_tracker"]]


def reconcile_2025(cfg, p2, projects: pd.DataFrame) -> dict[str, pd.DataFrame]:
    ir = irena_capacity(cfg)
    ir25 = ir[ir["year"] == 2025].set_index("technology")["irena_mw"]
    inv = read_csv(p2path(cfg, p2, "investigations"), INVESTIGATION_COLUMNS)
    accepted = {a.get("technology"): a for a in (p2.get("accepted_discrepancies") or [])}
    mat = p2["materiality"]
    nop = named_operational(projects)
    rows, suit = [], []
    for tech in IRENA_LABEL:
        d = nop[nop["technology"] == tech]
        v = d[d["op_verified"]]["capacity_mw"].sum()
        t_only = d[~d["op_verified"]]["capacity_mw"].sum()
        named = v + t_only
        irena = float(ir25.get(tech, np.nan))
        resid = irena - named
        threshold = max(mat["pct_of_irena_2025"] / 100.0 * irena, 0) if pd.notna(irena) else np.nan
        tinv = inv[(inv["technology"] == tech)]
        conclusion = ";".join(tinv["conclusion"].dropna()) if len(tinv) else ""
        need_inv = resid < 0
        material_gaps = []
        for r in tinv.to_dict("records"):
            if r["conclusion"] not in EXPLAINED:
                material_gaps.append(r["investigation_id"])
        if need_inv and not len(tinv):
            material_gaps.append("missing_investigation_record")
        stated = pd.to_numeric(tinv.loc[~tinv["conclusion"].isin(EXPLAINED), "gap_mw"], errors="coerce").max() if len(tinv) else np.nan
        gap_mw = max(abs(resid) if resid < 0 else 0.0, 0.0 if pd.isna(stated) else float(stated))
        material = bool(material_gaps) and gap_mw > min(threshold, mat["abs_mw"])
        if any(r["conclusion"] == "double_counting" for r in tinv.to_dict("records")):
            status = "blocked_double_counting"
        elif material and tech in accepted:
            status = "accepted_with_sensitivity"
        elif material:
            status = "unsuitable_pending_resolution"
        else:
            status = "suitable"
        rows.append({"technology": tech, "irena_2025_mw": irena, "named_operational_verified_mw": v,
                     "named_operational_tracker_only_mw": t_only, "named_operational_total_mw": named,
                     "residual_irena_minus_named_mw": resid, "negative_residual": need_inv,
                     "materiality_threshold_mw": min(threshold, mat["abs_mw"]),
                     "investigations": ";".join(tinv["investigation_id"]), "conclusions": conclusion,
                     "unexplained_gap_mw": gap_mw, "phase3_suitability": status})
        suit.append({"technology": tech, "phase3_suitability": status, "reason": ";".join(material_gaps) or "",
                     "acceptance": accepted.get(tech, {}).get("sensitivity_treatment", "")})
    return {"reconcile_2025": pd.DataFrame(rows), "phase3_suitability": pd.DataFrame(suit), "investigations": inv,
            "irena": ir}
