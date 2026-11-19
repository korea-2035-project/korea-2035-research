#!/usr/bin/env python
"""Economic Feasibility Phase Three (B): offshore wind financing evidence and delivery readiness.

Primary dataset: the audited register (results/phase2/2026-11-2b/phase2b/project_classification.csv), read-only, via
phase2_financing.pipeline() so the deduplication and highest-milestone rules are exactly those that produced 5.0 / 0.39 GW.

Rules enforced here:
- Evidence flags are reported side by side per project and never summed across flags.
- Each project is counted once, at its highest documented milestone.
- Projects operating by end-2025 are in the LP's 2025 baseline (K0) and are excluded from "new" capacity.
- Financing evidence has three distinct classes: (F1) documented commitment / financial close; (F2) no financing commitment
  evidence identified (F2a: preparatory evidence only, e.g. arranger mandate or FID target; F2b: none); (F3) affirmative
  evidence that financing or the intended revenue contract was not secured.  The gap between 22.645 GW and F1 is NOT an
  "unfinanced" quantity: it is capacity whose financing status is unverified, and its capital is indicative exposure.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts/economics"))
import phase2_financing as P2  # noqa: E402
import phase3_lcoe as A  # noqa: E402

OUT = A.OUT
REG = REPO / "results/phase2/2026-11-2b/phase2b/project_classification.csv"
UNRES = REPO / "results/phase2/2026-11-2b/phase2b/unresolved_issue_register.csv"
EVID = REPO / "data/phase2/evidence/manual_evidence.csv"
P1 = REPO / "results/section3_5_economic_feasibility/phase1_investment"
VERIFIED_ON = "register snapshot 2026-11-2b (verification dates per evidence id)"

# Case-study evidence not held in register columns (documented in phase2_financing_delivery/offshore_wind_case_studies.md)
SIGNED_OFFTAKE = {"G100000900973": "fixed-price offtake contract announced Jan 2025 (ocean-energyresources 2025-01-24; register M-A24-3) - secondary"}


def _date(s: str) -> str:
    m = re.search(r"\((\d{4}-\d{2}(?:-\d{2})?)", str(s))
    return m.group(1) if m else ""


def _eid(s: str) -> str:
    m = re.search(r";\s*([A-Z0-9][A-Z0-9-]+)\)\s*$", str(s))
    return m.group(1) if m else ""


def requirement() -> dict:
    s = pd.read_csv(P1 / "scenario_capacity_comparison.csv").set_index("tech")
    return {"accelerated_gw": float(s.loc["offshore", "accelerated_additions_2026_2035_gw"]),
            "gov_plan_gw": float(s.loc["offshore", "gov_plan_additions_2026_2035_gw"]),
            "k0_offshore_gw": float(s.loc["offshore", "installed_2025_gw"])}


def project_flags() -> pd.DataFrame:
    _, o = P2.pipeline()                                 # asset_phase rows, highest milestone, C3/C4 in-horizon flags
    reg = pd.read_csv(REG)
    o = o.merge(reg[["project_key", "development_stage_reported", "other_delivery_evidence"]], on="project_key", how="left", suffixes=("", "_r"))
    f = pd.DataFrame({
        "project_key": o.project_key, "project_name": o.project_name, "role": o.role, "technology": "offshore_wind",
        "capacity_mw": o.capacity_mw, "status_class": o.status_class, "highest_milestone": o.highest_milestone,
        "flag_announced_or_registered": True,
        "flag_permitting_or_approvals": o.delivery_verification.eq("permitting and grid approvals documented")
                                       | o.development_stage_reported.fillna("").str.startswith("permitting")
                                       | o.other_delivery_evidence.fillna("").str.contains("permit"),
        "flag_auction_award": o.award_offtake_status.fillna("").str.startswith("awarded"),
        "award_date": o.award_offtake_status.map(_date), "award_evidence_id": o.award_offtake_status.map(_eid),
        "flag_signed_offtake_documented": o.project_key.isin(SIGNED_OFFTAKE),
        "flag_financing_commitment_or_close": o.financing_status.fillna("").str.startswith("financing_arranged"),
        "flag_financing_preparation_only": o.financing_status.fillna("").str.contains("arranger_mandate|fid_target", regex=True),
        "financing_evidence": o.financing_status, "flag_construction": o.delivery_verification.eq("construction independently documented"),
        "flag_operating_by_2025": o.status_class.eq("operational_2025"),
        "flag_terminal": o.status_class.eq("terminal"),
        "adverse_delivery_signal": o.development_status.fillna("").str.contains("stalled|suspended|delayed|sale_sought|continuation_under_review", regex=True)
                                   | o.developer_withdrawal.fillna("").str.contains("withdrawn"),
        "development_status": o.development_status, "developer_withdrawal": o.developer_withdrawal,
        "cod_by_2035_documented_central": o.cod_by_2035_central_dates, "cod_by_2035_documented_accelerated": o.cod_by_2035_accelerated_dates,
        "delivery_evidence_id": o.delivery_evidence_id, "verification": VERIFIED_ON,
    })
    f["signed_offtake_note"] = f.project_key.map(SIGNED_OFFTAKE).fillna("")
    # Verification correction (2026-11-18): capacity of partially commissioned assets that Phase 2B verified as operating by
    # end-2025 belongs to the 2025 baseline, not to 2026-35 additions (Phase 2B unresolved_issue_register 'PART:' rows;
    # the annual LP's C1 tier already uses the net value, e.g. Nakwol 359.1 of 364.8 MW).
    op = {}
    for r in pd.read_csv(UNRES).itertuples(index=False):
        key, note = str(r[0]), str(r[2])
        m = re.search(r"([\d.]+) MW verified operating end-2025", note)
        if key.startswith("PART:") and m:
            op[key.split(":", 1)[1]] = float(m.group(1))
    f["operating_by_2025_mw_partial"] = f.project_key.map(op).fillna(0.0)
    f["new_capacity_mw"] = f.capacity_mw - f.operating_by_2025_mw_partial
    ev = pd.read_csv(EVID, dtype=str).fillna("")
    sup = {r.evidence_id: r.notes for r in ev.itertuples() if "superseded" in r.notes}
    f["adverse_signal_note"] = [next((f"{e}: {n}" for e, n in sup.items() if e in str(ds)), "") for ds in f.development_status]
    f["financing_class"] = np.select(
        [f.flag_financing_commitment_or_close, f.flag_terminal & (f.flag_auction_award | f.developer_withdrawal.fillna("").str.contains("withdrawn")),
         f.flag_financing_preparation_only],
        ["F1 documented financing commitment / close", "F3 affirmative evidence financing or revenue contract not secured",
         "F2a no commitment evidence; preparatory evidence only"], "F2b no financing evidence identified")
    f["in_new_capacity_scope"] = ~f.flag_operating_by_2025 & ~f.flag_terminal
    f["exclusion_reason"] = np.select([f.flag_operating_by_2025, f.flag_terminal], ["operating by 2025: already in K0 baseline", "terminal: cancelled/withdrawn/shelved"], "")
    return f


def reconciliation(F: pd.DataFrame, req: dict) -> pd.DataFrame:
    new = F[F.in_new_capacity_scope]
    con = new[new.highest_milestone.str.startswith("3")]
    auc = new[new.highest_milestone.str.startswith("5")]
    rows = [
        ("construction documented (highest milestone)", len(con), con.capacity_mw.sum() / 1e3, "Sinan Wui + Yeonggwang Nakwol"),
        ("auction/offtake documented, not construction (highest milestone)", len(auc), auc.capacity_mw.sum() / 1e3, "16 projects"),
        ("= milestone-supported new pipeline (counted once per project)", len(con) + len(auc), (con.capacity_mw.sum() + auc.capacity_mw.sum()) / 1e3, "Phase Two reported 5.0 GW"),
        ("of which financing commitment documented (F1)", int(new.flag_financing_commitment_or_close.sum()), new.loc[new.flag_financing_commitment_or_close, "capacity_mw"].sum() / 1e3, "Phase Two reported 0.39 GW"),
        ("check: projects with BOTH award and construction flags (overlap, not added twice)", int((new.flag_auction_award & new.flag_construction).sum()),
         new.loc[new.flag_auction_award & new.flag_construction, "capacity_mw"].sum() / 1e3, "overlap handled by highest-milestone rule"),
        ("excluded: operating by 2025 (in K0)", int(F.flag_operating_by_2025.sum()), F.loc[F.flag_operating_by_2025, "capacity_mw"].sum() / 1e3,
         f"LP K0 offshore = {req['k0_offshore_gw']:.3f} GW (IRENA); register operating rows differ by "
         f"{F.loc[F.flag_operating_by_2025, 'capacity_mw'].sum() / 1e3 - req['k0_offshore_gw']:+.3f} GW (source difference; not resolved here)"),
        ("excluded: terminal", int(F.flag_terminal.sum()), F.loc[F.flag_terminal, "capacity_mw"].sum() / 1e3, ""),
        ("duplicate / umbrella / unresolved rows", int(pd.read_csv(REG).query("technology == 'offshore_wind' and role in ['duplicate','umbrella','unresolved_member']").shape[0]),
         0.0, "excluded upstream by pipeline() (asset_phase rows only)"),
        ("duplicate project_key among asset rows", int(F.project_key.duplicated().sum()), 0.0, "must be 0"),
        ("verification: units of new-pipeline projects verified operating by end-2025 (2025 baseline)",
         int((new.operating_by_2025_mw_partial > 0).sum()), new.operating_by_2025_mw_partial.sum() / 1e3,
         "Nakwol unit 1, 5.7 MW, commercial operation 2025-12-02 (M-AUD-NW-1); Phase 2B PART register; C1 tier uses 359.1 MW"),
        ("verification: milestone-supported new pipeline NET of capacity operating by end-2025", len(con) + len(auc),
         (con.new_capacity_mw.sum() + auc.new_capacity_mw.sum()) / 1e3, "used for financing split, exposure and award pace"),
        ("verification: construction documented, NET of capacity operating by end-2025", len(con), con.new_capacity_mw.sum() / 1e3,
         "= tier C1 offshore (749.1 MW) used in Section 3.3/3.4"),
    ]
    return pd.DataFrame(rows, columns=["item", "projects", "capacity_gw", "note"])


def financing_split(F: pd.DataFrame, req: dict) -> pd.DataFrame:
    """Capacity by financing class, for (i) milestone-supported new pipeline and (ii) all identified in-scope projects with documented COD <= 2035 (C4)."""
    new = F[F.in_new_capacity_scope]
    sets = {"milestone-supported (construction or award)": new[new.highest_milestone.str[0].isin(["3", "5"])],
            "identified, documented COD <= 2035 (accelerated dates, C4)": new[new.cod_by_2035_documented_accelerated]}
    rows = []
    for lab, s in sets.items():
        for cls, g in s.groupby("financing_class"):
            rows.append({"set": lab, "financing_class": cls, "projects": len(g), "capacity_gw": g.new_capacity_mw.sum() / 1e3,
                         "share_of_22645_gw_requirement_pct": g.new_capacity_mw.sum() / 1e3 / req["accelerated_gw"] * 100})
        ident = s.new_capacity_mw.sum() / 1e3
        gap = req["accelerated_gw"] - ident
        if gap >= 0:
            rows.append({"set": lab, "financing_class": "residual: required capacity not matched to identified projects in this set",
                         "projects": np.nan, "capacity_gw": gap, "share_of_22645_gw_requirement_pct": gap / req["accelerated_gw"] * 100})
        else:
            nm = s[~s.highest_milestone.str[0].isin(["3", "5"])].new_capacity_mw.sum() / 1e3
            rows.append({"set": lab, "financing_class": f"no residual: identified capacity exceeds the requirement by {-gap:.2f} GW, "
                                                        f"but {nm:.2f} GW of it has no construction or award evidence",
                         "projects": np.nan, "capacity_gw": 0.0, "share_of_22645_gw_requirement_pct": 0.0})
    f3 = F[F.financing_class.str.startswith("F3")]
    rows.append({"set": "context: outside the requirement (terminal)", "financing_class": "F3 affirmative evidence financing or revenue contract not secured",
                 "projects": len(f3), "capacity_gw": f3.capacity_mw.sum() / 1e3, "share_of_22645_gw_requirement_pct": np.nan})
    return pd.DataFrame(rows)


def exposure(F: pd.DataFrame, req: dict) -> pd.DataFrame:
    """Indicative capital exposure (NOT a financing deficit) using the Phase One offshore costs."""
    costs = {"IRENA 2025 global (2,931 USD/kW)": 2931.0, "Korean project median (4,550 USD/kW)": 4550.225902782783}
    new = F[F.in_new_capacity_scope]
    f1 = new.loc[new.flag_financing_commitment_or_close, "new_capacity_mw"].sum() / 1e3
    ms = new[new.highest_milestone.str[0].isin(["3", "5"])]
    ms_unverified = ms.loc[~ms.flag_financing_commitment_or_close, "new_capacity_mw"].sum() / 1e3
    pieces = [("F1 documented financing commitment", f1, "capital with documented financing (Sinan Wui disclosed KRW 3.4 tn, above this benchmark-based figure)"),
              ("milestone-supported, financing status unverified", ms_unverified, "indicative exposure: award or construction documented, financing not documented (includes Nakwol, under construction)"),
              ("required but not yet milestone-supported", req["accelerated_gw"] - ms.new_capacity_mw.sum() / 1e3, "indicative exposure: no construction or award evidence yet"),
              ("total financing status unverified (22.645 GW - F1)", req["accelerated_gw"] - f1, "INDICATIVE EXPOSURE, NOT A CONFIRMED FINANCING DEFICIT")]
    rows = []
    for lab, gw, note in pieces:
        for cl, c in costs.items():
            rows.append({"component": lab, "capacity_gw": gw, "cost_basis": cl, "capex_usd_bn_2025": gw * c / 1e3, "interpretation": note})
    return pd.DataFrame(rows)


def timing(F: pd.DataFrame, req: dict) -> pd.DataFrame:
    """Award volumes by year (register) vs the award pace implied by the requirement. Indicative, not a forecast."""
    new = F[F.in_new_capacity_scope | F.flag_terminal]
    aw = new[new.flag_auction_award].copy()
    aw["award_year"] = aw.award_date.str[:4]
    by = aw.groupby("award_year").agg(projects=("project_key", "count"), awarded_gw_in_register=("capacity_mw", lambda s: s.sum() / 1e3)).reset_index()
    by["basis"] = ("register award dates on asset rows (incl. terminal); official 2024 total 1.886 GW includes Firefly 0.75 GW "
                   "(terminal; award not held in its register row)")
    ms = F[F.in_new_capacity_scope & F.highest_milestone.str[0].isin(["3", "5"])].new_capacity_mw.sum() / 1e3
    remaining = req["accelerated_gw"] - ms
    lead = {"Jeonnam 1 (award 2022 -> COD 2025-05)": 3, "Yeonggwang Nakwol (award 2023-12 -> unit 1 COD 2025-12)": 2,
            "Sinan Wui (award 2023-12 -> target COD 2029-01)": 5}
    extra = []
    for lab, L in lead.items():
        last_award = 2035 - L
        years = max(last_award - 2026, 1)                    # award rounds from 2027 to last_award
        extra.append({"award_year": f"required pace if award-to-COD = {L} yr", "projects": np.nan,
                      "awarded_gw_in_register": remaining / years, "basis": f"{remaining:.2f} GW not yet milestone-supported, awarded 2027-{last_award}; lead time from {lab}"})
    extra.append({"award_year": "2026 offered (H1 1.8 GW awarded 1.786; H2 ~2.2 GW offered)", "projects": np.nan, "awarded_gw_in_register": np.nan,
                  "basis": "MCEE/KEA 2026; H2 is the last RPS offshore auction; later volumes move to the contract market (no published volumes or prices)"})
    return pd.concat([by, pd.DataFrame(extra)], ignore_index=True)


STATUS_UPDATE = REPO / "data/economics/phase3/offshore_status_update_2026-11-19.csv"
STAGE_DEF = {
    "1 operating by 2025 (baseline)": "commercial operation (fully or partly) by end-2025; excluded from 2026-35 additions",
    "2 construction confirmed": "construction start documented by an official source or dated construction reports",
    "3 construction start announced (not yet confirmed)": "EPC signed and start announced, without a confirmed start",
    "4 auction award": "fixed-price auction award; NOT evidence of financing",
    "5 no award or construction milestone": "in the requirement but not matched to a milestone project",
    "9 withdrawn / cancelled / failed award": "terminal; excluded from new capacity",
}
FIN_DEF = {
    "F1 financial close confirmed": "formal financial close announced (none found)",
    "F1 financing commitment documented": "signed loan / PF agreement or equivalent commitment",
    "F2a preparatory financing only": "arranger appointed, financing talks, FID target or support framework; no commitment",
    "F2b financing not publicly verified": "no public financing document found; NOT evidence that financing is missing",
    "F3 failed or withdrawn": "affirmative evidence that financing or the revenue contract was not secured",
}


def apply_status_update(F: pd.DataFrame) -> pd.DataFrame:
    """Overlay of verified evidence to 19 Nov 2026 (audit d8b816b). Adds NEW columns only; the register-snapshot
    columns (highest_milestone, financing_class) are kept unchanged for reproducibility of earlier verification.
    Construction confirmed vs announced, financing class and adverse signals are three separate dimensions."""
    U = pd.read_csv(STATUS_UPDATE, dtype=str).fillna("")
    assert U.project_key.is_unique and set(U.project_key) <= set(F.project_key)
    F = F.merge(U.drop(columns=["project_name"]).add_suffix("_2026_11_19").rename(columns={"project_key_2026_11_19": "project_key"}),
                on="project_key", how="left")
    get = lambda c: F[f"{c}_2026_11_19"].fillna("")
    fs = get("financing_status")
    stage = np.select(
        [F.flag_operating_by_2025, F.flag_terminal | get("withdrawn_or_cancelled").ne(""),
         F.flag_construction | get("construction_confirmed").ne(""), get("construction_start_announced").ne(""), F.flag_auction_award],
        list(STAGE_DEF)[:1] + [list(STAGE_DEF)[5], list(STAGE_DEF)[1], list(STAGE_DEF)[2], list(STAGE_DEF)[3]], list(STAGE_DEF)[4])
    fin = np.select(
        [get("financial_close_date").str.match(r"\d{4}"), fs.str.startswith("financing commitment") | F.financing_class.str.startswith("F1"),
         fs.str.startswith("failed") | F.financing_class.str.startswith("F3"),
         fs.str.startswith("preparatory") | (fs.eq("") & F.financing_class.str.startswith("F2a"))],
        ["F1 financial close confirmed", "F1 financing commitment documented", "F3 failed or withdrawn", "F2a preparatory financing only"],
        "F2b financing not publicly verified")
    F["stage_2026_11_19"] = stage
    F["financing_class_2026_11_19"] = np.where(F.flag_operating_by_2025, "n/a (operating by 2025)", fin)
    in_overlay = get("verified_on").ne("")              # overlay rows carry the current signal (blank = none current)
    F["adverse_signal_2026_11_19"] = np.where(in_overlay, get("adverse_signal"),
                                              np.where(F.adverse_delivery_signal, "register: " + F.development_status.fillna(""), ""))
    F["status_evidence_basis"] = np.where(in_overlay, "status check 2026-11-19 (data/economics/phase3/offshore_status_update_2026-11-19.csv)",
                                          "register snapshot 2026-11-2b")
    return F


def status_summary(F: pd.DataFrame, req: dict) -> pd.DataFrame:
    """Current (19 Nov 2026) offshore evidence summary; each project counted once (new_capacity_mw, net of 2025 operation)."""
    rows = [{"dimension": "requirement", "category": "accelerated offshore additions 2026-2035", "projects": np.nan,
             "capacity_mw": req["accelerated_gw"] * 1e3, "definition": "annual LP accelerated pathway"}]
    scope = F[F.in_new_capacity_scope]
    for k, d in STAGE_DEF.items():
        g = (F if k.startswith(("1", "9")) else scope)
        g = g[g.stage_2026_11_19 == k]
        cap = g.capacity_mw.sum() if k.startswith(("1", "9")) else g.new_capacity_mw.sum()
        if k.startswith("5"):
            matched = scope[scope.stage_2026_11_19.str[0].isin(["2", "3", "4"])].new_capacity_mw.sum()
            cap, g = req["accelerated_gw"] * 1e3 - matched, g.iloc[0:0]
        rows.append({"dimension": "delivery stage", "category": k, "projects": len(g) if not k.startswith("5") else np.nan, "capacity_mw": cap, "definition": d})
    ms = scope[scope.stage_2026_11_19.str[0].isin(["2", "3", "4"])]
    for k, d in FIN_DEF.items():
        g = ms[ms.financing_class_2026_11_19 == k] if not k.startswith("F3") else F[F.financing_class_2026_11_19 == k]
        rows.append({"dimension": "financing (milestone projects; F3 = terminal)", "category": k, "projects": len(g),
                     "capacity_mw": g.capacity_mw.sum() if k.startswith("F3") else g.new_capacity_mw.sum(), "definition": d})
    adv = ms[ms.adverse_signal_2026_11_19.ne("")]
    rows.append({"dimension": "adverse signal (separate from financing)", "category": "milestone projects with an adverse development signal",
                 "projects": len(adv), "capacity_mw": adv.new_capacity_mw.sum(), "definition": "; ".join(adv.project_name)})
    f1 = ms[ms.financing_class_2026_11_19.str.startswith("F1")].new_capacity_mw.sum()
    rows.append({"dimension": "share", "category": "documented financing coverage (F1 / requirement)", "projects": np.nan,
                 "capacity_mw": f1, "definition": f"{f1 / (req['accelerated_gw'] * 1e3):.4f} of the requirement; evidence coverage, NOT a financing deficit"})
    out = pd.DataFrame(rows)
    out["verified_on"] = "2026-11-19"
    return out


def main() -> int:
    req = requirement()
    F = apply_status_update(project_flags())
    F.to_csv(OUT / "offshore_project_evidence_flags.csv", index=False)
    R = reconciliation(F, req)
    R.to_csv(OUT / "offshore_reconciliation.csv", index=False)
    S = financing_split(F, req)
    S.to_csv(OUT / "offshore_financing_split.csv", index=False)
    E = exposure(F, req)
    E.to_csv(OUT / "offshore_indicative_exposure.csv", index=False)
    T = timing(F, req)
    T.to_csv(OUT / "offshore_award_pace.csv", index=False)
    U = status_summary(F, req)
    U.to_csv(OUT / "offshore_financing_status_2026-11-19.csv", index=False)
    print(U.round(1).to_string(index=False))
    print(R.round(3).to_string(index=False)); print(S.round(3).to_string(index=False)); print(E.round(2).to_string(index=False)); print(T.round(2).to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
