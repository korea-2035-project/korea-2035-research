#!/usr/bin/env python
"""Phase Three verification (Task 2): rebuild the three ~0.75 GW offshore groups project by project from source records.

Groups (never interchangeable):
  G1  C1 'primary_verified' tier used in Section 3.3/3.4 (model project eligibility; strict evidence case)
  G2  F2a 'preliminary financing evidence only' (Phase Three financing class)
  G3  Firefly/Bandibuli (terminal; award lost after REC contract not signed)
Inputs are read-only: the annual-LP project tiers (korea2035.integrated.data), the Phase 2B register and evidence ledger.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
from korea2035.integrated import data as D  # noqa: E402

OUT = REPO / "results/section3_5_economic_feasibility/phase3_revenue_lcoe_delivery/verification"
REG = REPO / "results/phase2/2026-11-2b/phase2b/project_classification.csv"
PROJ = REPO / "data/processed/phase2/2026-11-2b/projects.csv"
MIL = REPO / "data/processed/phase2/2026-11-2b/milestones.csv"
SPA = REPO / "data/processed/phase2/2026-11-2b/scenario_project_assignments.csv"
EVID = REPO / "data/phase2/evidence/manual_evidence.csv"
UNRES = REPO / "results/phase2/2026-11-2b/phase2b/unresolved_issue_register.csv"


def _ev(E: pd.DataFrame, key: str, fields: tuple[str, ...]) -> str:
    s = E[(E.project_key == key) & E.field.isin(fields)].sort_values("publication_date")
    return "; ".join(f"{r.evidence_id} {r.field}={r.value} (pub {r.publication_date or 'undated'}, {r.source_class})" for r in s.itertuples()) or "none documented"


def build() -> pd.DataFrame:
    reg = pd.read_csv(REG)
    prj = pd.read_csv(PROJ)[["project_key", "province"]].drop_duplicates("project_key")
    E = pd.read_csv(EVID, dtype=str).fillna("")
    spa = pd.read_csv(SPA)
    tiers = D.load(REPO).projects
    c1 = tiers[(tiers.tier == "C1") & (tiers.tech == "offshore")]
    f2a_keys = reg[(reg.technology == "offshore_wind") & reg.financing_status.fillna("").str.contains("arranger_mandate|fid_target", regex=True)].project_key
    ff_keys = reg[(reg.technology == "offshore_wind") & reg.project_name.str.contains("Firefly|Bandibuli|Haeuli|반딧불", case=False, regex=True)
                  & (reg.status_class == "terminal")].project_key
    groups = [("G1 C1 strict-evidence model tier (Section 3.3/3.4)", list(c1.project_key)),
              ("G2 F2a preliminary financing evidence only (Phase Three)", list(f2a_keys)),
              ("G3 Firefly/Bandibuli terminal (award lost)", list(ff_keys))]
    rows = []
    for g, keys in groups:
        for k in keys:
            r = reg[reg.project_key == k].iloc[0]
            mw_model = float(c1.loc[c1.project_key == k, "mw"].iloc[0]) if k in set(c1.project_key) else None
            a = spa[(spa.project_key == k) & (spa.evidence_basis == "primary_verified") & (spa.scenario == "central")]
            unres = pd.read_csv(UNRES)
            u = unres[unres.iloc[:, 0].astype(str).str.contains(k)]
            rows.append({
                "group": g, "project_key": k, "project_name": r.project_name, "technology": r.technology,
                "province": prj.loc[prj.project_key == k, "province"].iloc[0] if k in set(prj.project_key) else "",
                "register_capacity_mw": float(r.confirmed_mw) + float(r.potential_mw), "capacity_in_group_mw": mw_model if mw_model is not None else float(r.confirmed_mw) + float(r.potential_mw),
                "register_status_class": r.status_class, "register_highest_delivery_evidence": r.delivery_verification,
                "construction_evidence": _ev(E, k, ("construction_start",)),
                "operation_evidence": _ev(E, k, ("partial_commercial_operation", "trial_operation_units", "units_installed")),
                "award_evidence": _ev(E, k, ("auction_award",)),
                "financing_evidence": _ev(E, k, ("financing_fid", "financing_commitment", "financing_arranger_mandate", "fid_target")),
                "cod_evidence": _ev(E, k, ("announced_cod",)),
                "status_evidence": _ev(E, k, ("project_status", "development_status", "developer_withdrawal", "licence")),
                "c1_cod_basis": a.cod_basis.iloc[0] if len(a) else "", "c1_milestones_used": a.milestones_used.iloc[0] if len(a) else "",
                "c1_model_cod_central": int(a.commissioning_year.iloc[0]) if len(a) else None,
                "unresolved_issue_note": u.iloc[0, 2] if len(u) else "",
            })
    return pd.DataFrame(rows)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    df = build()
    df.to_csv(OUT / "offshore_075gw_projects.csv", index=False)
    tot = df.groupby("group").agg(projects=("project_key", "count"), mw=("capacity_in_group_mw", "sum"))
    tot.to_csv(OUT / "offshore_075gw_group_totals.csv")
    print(tot.to_string())
    print("overlap between groups:", df.project_key.duplicated().sum())
    return 0


if __name__ == "__main__":
    sys.exit(main())
