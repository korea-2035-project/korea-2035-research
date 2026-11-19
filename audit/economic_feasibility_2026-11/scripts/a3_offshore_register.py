#!/usr/bin/env python
"""Audit 3: reproduce the offshore milestone and financing totals, rebuild them on an award-MW basis from the raw
evidence ledger, and apply the audit's 19 Nov 2026 status check (sources/project_status_check_2026-11-19.csv).
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

import common as C

REG = C.REPO / "data/processed/phase2/2026-11-2b"
FLAGS = C.ORIG / "offshore_project_evidence_flags.csv"          # original classification (read-only)
REQ = 22644.6


def main() -> int:
    f = pd.read_csv(FLAGS)
    led = pd.read_csv(REG / "evidence_ledger.csv")
    proj = pd.read_csv(REG / "projects.csv")
    upd = pd.read_csv(C.AUD / "sources/project_status_check_2026-11-19.csv")

    # ---- 1. reproduce the original totals from the flags file
    m = f.highest_milestone.str[0]
    new = f.new_capacity_mw
    constr = new[m == "3"].sum()
    award = new[m == "5"].sum()
    rows = [("construction documented (net)", 749.1, constr), ("award only", 4252.0, award), ("milestone total", 5001.1, constr + award)]
    ms = f[m.isin(["3", "5"])]
    fcol = [c for c in f.columns if "financing" in c and "class" in c]
    if fcol:
        g = ms.groupby(ms[fcol[0]].str[:3]).new_capacity_mw.sum()
        for k, orig in (("F1", 390.0), ("F2a", 752.0), ("F2b", 3859.1)):
            rows.append((f"financing {k}", orig, float(g.get(k, g.get(k + " ", np.nan)))))
    rows.append(("no milestone (residual)", 17643.5, REQ - (constr + award)))
    rec = pd.DataFrame(rows, columns=["metric", "original_mw", "recomputed_mw"])
    rec["difference"] = rec.recomputed_mw - rec.original_mw
    rec["assessment"] = np.where(rec.difference.abs() < 0.05, "reproduced", "DIFFERS")

    # ---- 2. award-MW basis from the ledger (awarded capacity rather than tracker capacity)
    amw = led[led.field == "auction_award_mw"].assign(award_mw=lambda d: pd.to_numeric(d.value, errors="coerce"))[["project_key", "award_mw", "evidence_id", "publication_date"]]
    ms = ms.merge(amw, on="project_key", how="left")
    ms["award_mw_net"] = ms.award_mw.fillna(ms.capacity_mw) - ms.operating_by_2025_mw_partial.fillna(0)
    alt_total = ms.award_mw_net.sum()
    rec.loc[len(rec)] = ("milestone total on awarded-MW basis (ledger)", 5001.1, alt_total, alt_total - 5001.1,
                         "basis difference (tracker vs awarded MW)")

    # ---- 3. per-project register with the 19-Nov-2026 status check
    owner = dict(zip(proj.project_key, proj.owner))
    keep = f[m.isin(["1", "3", "5"]) | f.project_name.str.contains("Firefly|Gray Whale \\[phase 1\\]", regex=True)].copy()
    keep = keep.merge(amw, on="project_key", how="left")
    keep["developer_owner"] = keep.project_key.map(owner)
    keep = keep.merge(upd, on="project_name", how="left")
    cols = ["project_name", "capacity_mw", "award_mw", "new_capacity_mw", "developer_owner", "highest_milestone", "award_date",
            "financing_evidence", "development_status", "latest_status", "construction_stage", "financing_stage", "financing_class_audit",
            "evidence_currency", "latest_evidence_date", "source_url", "check_date"]
    keep = keep[[c for c in cols if c in keep.columns]]
    op = keep.highest_milestone.str.startswith("1")
    keep["financing_class_audit"] = keep.financing_class_audit.fillna(
        pd.Series(np.where(op, "n/a (operating by 2025)", "not publicly verified (no newer evidence found)"), index=keep.index))
    keep["evidence_currency"] = keep.evidence_currency.fillna(
        pd.Series(np.where(op, "register", "register only (award evidence; not re-checked in detail 2026-11-19)"), index=keep.index))
    keep.to_csv(C.OUT / "a3_offshore_register.csv", index=False)

    # ---- 4. audit classification totals (net new MW, register capacity basis)
    k = keep[keep.highest_milestone.str[0].isin(["3", "5"])]
    cls = k.groupby("financing_class_audit").new_capacity_mw.agg(["sum", "count"]).reset_index()
    cls.to_csv(C.OUT / "a3_financing_classes_audit.csv", index=False)
    verified = float(k[k.financing_class_audit.str.startswith("verified")].new_capacity_mw.sum())
    constr_now = float(k[k.construction_stage.fillna("").str.contains("construction")].new_capacity_mw.sum())
    cov = pd.DataFrame([
        ("documented financing coverage (verified commitment) / requirement", verified, REQ, verified / REQ),
        ("construction started or announced / requirement (19 Nov 2026)", constr_now, REQ, constr_now / REQ),
        ("construction or award milestones / requirement", 5001.1, REQ, 5001.1 / REQ),
        ("milestones excluding stalled Anma (532 MW) / requirement", 5001.1 - 532.0, REQ, (5001.1 - 532.0) / REQ),
    ], columns=["measure", "mw", "requirement_mw", "share"])
    cov.to_csv(C.OUT / "a3_coverage_shares.csv", index=False)
    rec.to_csv(C.OUT / "a3_reconciliation.csv", index=False)

    pd.set_option("display.width", 220)
    print(rec.to_string(index=False))
    print(cls.to_string(index=False))
    print(cov.round(4).to_string(index=False))
    return 0 if (rec.assessment.isin(["reproduced", "basis difference (tracker vs awarded MW)"])).all() else 1


if __name__ == "__main__":
    sys.exit(main())
