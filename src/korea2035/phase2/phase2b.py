"""Phase 2B targeted evidence strengthening (snapshot 2026-11-2b).

Two evidence dimensions are kept apart and are each mutually exclusive per project, so MW aggregates
without double counting:

  project verification  - does the project exist as described? (official/developer verified /
                          corroborated secondary evidence / tracker-only / unresolved)
  delivery verification - how far is delivery independently documented? (highest non-tracker,
                          non-contradicted milestone: construction > financing/FID > auction/offtake >
                          permitting & grid approvals > early-stage only > none)

A lost auction award or REC/offtake contract is an award-status fact (negative auction_award milestone);
it removes auction-backed eligibility but is never a project cancellation by itself. Only explicit
development-status / developer-withdrawal statements (discontinued, cancelled, abandoned, withdrawn,
licence returned) make a project terminal, and only a later documented reinstatement/continuation clears it.
No single early-stage licence or award is treated as evidence that a project will commission by 2035.
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from .. import provenance as pv
from .audit import IDENTITY_COLUMNS, status_class
from .common import p2path, read_csv
from .projects import NEUTRAL_STATUS_VALUES, STATUS_FIELDS, TERMINAL_VALUES, _date_key

PROJECT_VER = ["official or developer verified", "corroborated secondary evidence", "tracker-only", "unresolved"]
DELIVERY = ["construction independently documented", "financing/FID documented", "auction/offtake documented",
            "permitting and grid approvals documented", "early-stage development only",
            "no sufficiently verified delivery milestones"]
COD_CAT = {"evidence_target_year": "documented_target_cod", "tracker_target_year": "tracker_target_cod",
           "scenario_lead_time_assumption": "model_assigned_year"}
COD_CATS = ["actual_cod", "documented_target_cod", "tracker_target_cod", "model_assigned_year"]
MS_DELIVERY = {"cod": 0, "construction_start": 0, "financing_fid": 1, "auction_award": 2,
               "licence": 3, "eia": 3, "grid_connection": 3, "construction_plan_approval": 3}
ATTR_DELIVERY = {"offtake_contract": 2, "public_waters_permit": 3}
OTHER_DELIVERY_ATTRS = ["epc_contract", "financing_arranger_mandate", "joint_development_agreement", "fid_target"]
GRID_MS = ["licence", "eia", "grid_connection", "construction_plan_approval", "auction_award", "financing_fid",
           "construction_start", "cod"]
TECHS = ["offshore_wind", "onshore_wind", "solar_utility"]
CONFIRMED = ("asset_phase", "asset_phase_partial")


# ---------------------------------------------------------------- classifications (pure)
def project_verification(source_classes: Any, role: str) -> str:
    if role == "unresolved_member":
        return "unresolved"
    cls = set(str(source_classes or "").split(";")) - {"", "nan"}
    if cls & {"primary_official", "developer"}:
        return PROJECT_VER[0]
    if cls & {"secondary_press", "academic"}:
        return PROJECT_VER[1]
    if cls and cls <= {"independent_tracker"}:
        return PROJECT_VER[2]
    return PROJECT_VER[3]


def delivery_verification(P: pd.DataFrame, ms: pd.DataFrame, ledger: pd.DataFrame) -> pd.DataFrame:
    """Highest independently documented delivery step per project (tracker statuses never count)."""
    pos = ms[~ms["negative"].astype(bool) & ms["verification"].isin(["verified", "secondary_only"])]
    attrs = ledger[ledger["field"].isin(list(ATTR_DELIVERY)) & (ledger["source_class"] != "independent_tracker")]
    rows = []
    for r in P[["project_key", "milestones_evidenced", "source_classes"]].to_dict("records"):
        k = r["project_key"]
        present = set(str(r["milestones_evidenced"] or "").split(";")) - {"", "nan"}
        best, cls, eid = None, "", ""
        for m in sorted(present):  # deterministic tie-break between milestones of the same level
            lvl = MS_DELIVERY.get(m)
            if lvl is None:
                continue
            if best is None or lvl < best:
                d = pos[(pos["project_key"] == k) & (pos["milestone"] == m)]
                best = lvl
                if len(d):
                    d = d.assign(_k=d["date"].map(_date_key)).sort_values("_k")
                    cls, eid = str(d.iloc[-1]["source_class"]), str(d.iloc[-1]["evidence_id"])
        for a in attrs[attrs["project_key"] == k].sort_values("evidence_id").to_dict("records"):
            lvl = ATTR_DELIVERY[a["field"]]
            if best is None or lvl < best:
                best, cls, eid = lvl, str(a["source_class"]), str(a["evidence_id"])
        if best is None:
            nontracker = set(str(r["source_classes"] or "").split(";")) - {"", "nan", "independent_tracker"}
            best = 4 if nontracker else 5
        rows.append({"project_key": k, "delivery_verification": DELIVERY[best], "delivery_rank": best,
                     "delivery_evidence_class": ("official/developer" if cls in ("primary_official", "developer")
                                                 else "press" if cls else ""), "delivery_evidence_id": eid})
    return pd.DataFrame(rows, columns=["project_key", "delivery_verification", "delivery_rank", "delivery_evidence_class",
                                       "delivery_evidence_id"])


def status_dimensions(P: pd.DataFrame, ms: pd.DataFrame, ledger: pd.DataFrame) -> pd.DataFrame:
    """Separate, evidence-backed status dimensions (latest dated statement of each)."""
    st = ledger[ledger["field"].isin(list(STATUS_FIELDS) + ["development_stage_reported"]) & (ledger["source_class"] != "independent_tracker")]
    other = ledger[ledger["field"].isin(OTHER_DELIVERY_ATTRS + list(ATTR_DELIVERY))]
    aw = ms[ms["milestone"] == "auction_award"]
    fin = ms[ms["milestone"] == "financing_fid"]
    rows = []
    for k in P["project_key"]:
        o: dict[str, Any] = {"project_key": k}

        def latest(d, fmt):
            if d.empty:
                return ""
            d = d.copy()
            d["_k"] = [_date_key(x) for x in d[fmt[0]]]
            r = d.sort_values(["_k", fmt[2]]).iloc[-1]
            return f"{r[fmt[1]]} ({r[fmt[0]] if isinstance(r[fmt[0]], str) and r[fmt[0]] else 'undated'}; {r['source_class']}; {r[fmt[2]]})"
        s = st[st["project_key"] == k]
        o["development_status"] = latest(s[s["field"].isin(["project_status", "development_status"])], ("date_value", "value", "evidence_id"))
        o["developer_withdrawal"] = latest(s[s["field"] == "developer_withdrawal"], ("date_value", "value", "evidence_id"))
        o["development_stage_reported"] = latest(s[s["field"] == "development_stage_reported"], ("date_value", "value", "evidence_id"))
        a = aw[aw["project_key"] == k].copy()
        if len(a):
            a["value"] = np.where(a["negative"].astype(bool), "invalidated/failed: " + a["value"].astype(str), "awarded")
        o["award_offtake_status"] = latest(a, ("date", "value", "evidence_id"))
        f = fin[fin["project_key"] == k]
        fo = other[(other["project_key"] == k) & other["field"].isin(["financing_arranger_mandate", "fid_target"])]
        parts = [x for x in (latest(f, ("date", "value", "evidence_id")),
                             latest(fo.assign(value=fo["field"] + "=" + fo["value"].astype(str)), ("date_value", "value", "evidence_id"))) if x]
        o["financing_status"] = "; ".join(parts)
        od = other[(other["project_key"] == k) & other["field"].isin(["epc_contract", "joint_development_agreement", "offtake_contract",
                                                                      "public_waters_permit"])]
        o["other_delivery_evidence"] = "; ".join(f"{r['field']}={r['value']} ({r['date_value']}; {r['evidence_id']})" for r in od.to_dict("records"))
        for c in ("development_status", "developer_withdrawal", "award_offtake_status", "financing_status"):
            o[c] = o[c] or "not documented"
        rows.append(o)
    return pd.DataFrame(rows)


def classify_projects(P: pd.DataFrame, ms: pd.DataFrame, ledger: pd.DataFrame) -> pd.DataFrame:
    """Per-record identity, project verification, delivery verification and status class."""
    dv = delivery_verification(P, ms, ledger)
    out = P[["project_key", "project_name", "technology", "role", "confirmed_mw", "potential_mw", "excluded_mw", "unallocated_mw",
             "source_classes"]].copy()
    out["status_class"] = status_class(P)
    out["terminal_state"] = P["terminal_state"]
    out["terminal_basis"] = P["terminal_basis"] if "terminal_basis" in P else np.nan
    out["tracker_terminal"] = P["tracker_terminal"]
    out["project_verification"] = [project_verification(s, r) for s, r in zip(P["source_classes"], P["role"])]
    out["project_rank"] = out["project_verification"].map({v: i for i, v in enumerate(PROJECT_VER)})
    return out.merge(dv, on="project_key", how="left")


def prospective_mw(P: pd.DataFrame, partials: pd.DataFrame) -> pd.Series:
    """Confirmed, non-terminal, not-operational MW per record (partial projects at their non-operational MW)."""
    c = P[P["role"].isin(CONFIRMED)].copy()
    cls = status_class(c)
    mw = c["confirmed_mw"].where(np.isin(cls, ["pipeline", "status_unknown"]), 0.0)
    for r in partials.to_dict("records") if len(partials) else []:
        m = c["project_key"] == r["project_key"]
        mw[m] = r["commissioned_after_2025_verified_mw"] + r["commissioning_period_unresolved_mw"]
    return pd.Series(mw.values, index=c["project_key"].values)


# ---------------------------------------------------------------- tables
def scenario_breakdown(S: pd.DataFrame, C: pd.DataFrame, P: pd.DataFrame, annual: pd.DataFrame,
                       S_cmp: pd.DataFrame | None) -> pd.DataFrame:
    s = S[S["in_horizon"].astype(bool)].merge(C[["project_key", "project_verification", "delivery_verification"]], on="project_key", how="left")
    vcy = P.set_index("project_key")["verified_cod_year"]
    s["cod_category"] = [("actual_cod" if pd.notna(vcy.get(k)) and vcy.get(k) >= 2026 else COD_CAT.get(b, "model_assigned_year"))
                         for k, b in zip(s["project_key"], s["cod_basis"])]
    an = annual[annual["year"].astype(str) != "post_horizon"]
    conf = C[C["role"].isin(CONFIRMED)]
    rows = []
    for basis in ("primary_verified", "incl_secondary_press", "incl_tracker"):
        for scen in ("conservative", "central", "accelerated"):
            for tech in TECHS:
                d = s[(s["evidence_basis"] == basis) & (s["scenario"] == scen) & (s["technology"] == tech)]
                tot = float(d["capacity_mw"].sum())
                row = {"evidence_basis": basis, "scenario": scen, "technology": tech, "total_named_additions_2026_2035_mw": tot,
                       "small_scale_solar_assumption_mw": float(an[(an["evidence_basis"] == basis) & (an["scenario"] == scen)
                                                                   & (an["technology"] == tech)]["small_scale_solar_additions_mw"].sum())
                       if tech == "solar_utility" else np.nan, "n_projects": int(d["project_key"].nunique())}
                for v in PROJECT_VER:
                    row[f"proj:{v}"] = float(d.loc[d["project_verification"] == v, "capacity_mw"].sum())
                for v in DELIVERY:
                    row[f"deliv:{v}"] = float(d.loc[d["delivery_verification"] == v, "capacity_mw"].sum())
                for v in COD_CATS:
                    row[f"cod:{v}"] = float(d.loc[d["cod_category"] == v, "capacity_mw"].sum())
                t = conf[conf["technology"] == tech]
                term = t[t["terminal_state"].notna()]
                for b, lab in (("primary_official", "official"), ("developer", "developer"), ("secondary_press", "press")):
                    row[f"excluded:discontinued_or_cancelled_{lab}_mw"] = float(term.loc[term["terminal_basis"] == b, "confirmed_mw"].sum())
                row["excluded:tracker_reports_shelved_or_cancelled_mw"] = float(t.loc[t["terminal_state"].isna() & t["tracker_terminal"].notna(), "confirmed_mw"].sum())
                tt = C[C["technology"] == tech]
                row["excluded:unresolved_identity_mw"] = float(tt["potential_mw"].sum())
                row["excluded:umbrella_unallocated_mw"] = float(tt["unallocated_mw"].sum())
                if S_cmp is not None:
                    dc = S_cmp[S_cmp["in_horizon"].astype(bool) & (S_cmp["evidence_basis"] == basis) & (S_cmp["scenario"] == scen)
                               & (S_cmp["technology"] == tech)]
                    row["compare_snapshot_total_mw"] = float(dc["capacity_mw"].sum())
                    row["change_vs_compare_mw"] = tot - row["compare_snapshot_total_mw"]
                rows.append(row)
    return pd.DataFrame(rows)


def before_after_projects(C: pd.DataFrame, C_cmp: pd.DataFrame, S: pd.DataFrame, S_cmp: pd.DataFrame,
                          P: pd.DataFrame, P_cmp: pd.DataFrame, ledger: pd.DataFrame) -> pd.DataFrame:
    def scen_mw(SS, basis, scen):
        d = SS[SS["in_horizon"].astype(bool) & (SS["evidence_basis"] == basis) & (SS["scenario"] == scen)]
        return d.groupby("project_key")["capacity_mw"].sum()
    keys = sorted(set(C["project_key"]) | set(C_cmp["project_key"]))
    a, b = C.set_index("project_key"), C_cmp.set_index("project_key")
    pa, pb = P.set_index("project_key"), P_cmp.set_index("project_key")
    new_ev = ledger[ledger["evidence_id"].astype(str).str.startswith("M-2B")].groupby("project_key")["evidence_id"].agg(lambda x: "|".join(sorted(x)))
    sm = {f"{bs}_{sc}": (scen_mw(S, bs, sc), scen_mw(S_cmp, bs, sc)) for bs in ("primary_verified", "incl_secondary_press", "incl_tracker")
          for sc in ("conservative", "central", "accelerated")}
    rows = []
    for k in keys:
        r = {"project_key": k, "project_name": (a if k in a.index else b).at[k, "project_name"],
             "technology": (a if k in a.index else b).at[k, "technology"]}
        changes = []
        for col in ("role", "status_class", "terminal_state", "project_verification", "delivery_verification"):
            va = a.at[k, col] if k in a.index else "(absent)"
            vb = b.at[k, col] if k in b.index else "(absent)"
            r[f"{col}_before"], r[f"{col}_after"] = vb, va
            if not (pd.isna(va) and pd.isna(vb)) and str(va) != str(vb):
                changes.append(col)
        for col in ("confirmed_mw", "potential_mw", "excluded_mw"):
            va = float(a.at[k, col]) if k in a.index else 0.0
            vb = float(b.at[k, col]) if k in b.index else 0.0
            r[f"{col}_before"], r[f"{col}_after"] = vb, va
            if abs(va - vb) > 1e-9:
                changes.append(col)
        fa = pa.at[k, "stage_tracker_floor"] if k in pa.index else np.nan
        fb = pb.at[k, "stage_tracker_floor"] if k in pb.index else np.nan
        r["tracker_floor_before"], r["tracker_floor_after"] = fb, fa
        if not (pd.isna(fa) and pd.isna(fb)) and str(fa) != str(fb):
            changes.append("tracker_floor_capped")
        for name, (sa, sb) in sm.items():
            va, vb = float(sa.get(k, 0.0)), float(sb.get(k, 0.0))
            if abs(va - vb) > 1e-9:
                r[f"scen_{name}_before_mw"], r[f"scen_{name}_after_mw"] = vb, va
                changes.append(f"scenario:{name}")
        if not changes:
            continue
        r["changes"] = ";".join(changes)
        r["phase2b_evidence"] = new_ev.get(k, "")
        rows.append(r)
    df = pd.DataFrame(rows)
    return df


def identity_revalidation(idd: pd.DataFrame, C: pd.DataFrame, C_cmp: pd.DataFrame) -> pd.DataFrame:
    rows = []
    a, b = C.set_index("project_key"), C_cmp.set_index("project_key")
    for new in idd[idd["supersedes"].astype(str) != ""].to_dict("records"):
        old = idd[idd["decision_id"] == new["supersedes"]].iloc[0].to_dict()
        keys = [k for k in str(new["record_keys"]).split("|") if k]
        eff = {}
        for col in ("confirmed_mw", "excluded_mw", "potential_mw", "unallocated_mw"):
            eff[f"{col}_before"] = float(sum(b.at[k, col] for k in keys if k in b.index))
            eff[f"{col}_after"] = float(sum(a.at[k, col] for k in keys if k in a.index))
        outcome = ("retained with direct evidence" if old["decision"] == new["decision"]
                   else f"reclassified {old['decision']} -> {new['decision']}")
        rows.append({"old_decision_id": old["decision_id"], "new_decision_id": new["decision_id"], "record_keys": new["record_keys"],
                     "old_decision": old["decision"], "new_decision": new["decision"], "outcome": outcome,
                     "old_evidence_ids": old["evidence_ids"] or "(none cited)", "new_evidence_ids": new["evidence_ids"],
                     "new_bounds_mw": f"{new['bound_low_mw']}-{new['bound_high_mw']}" if new["bound_low_mw"] != "" else "unbounded/n.a.",
                     **eff, "confirmed_mw_effect": eff["confirmed_mw_after"] - eff["confirmed_mw_before"],
                     "basis": new["basis"]})
    return pd.DataFrame(rows)


def status_conflict_scan(p2, C: pd.DataFrame, P: pd.DataFrame, ms: pd.DataFrame, S_cmp: pd.DataFrame,
                         log: pd.DataFrame, freeze: str) -> pd.DataFrame:
    in_scen = set(S_cmp.loc[S_cmp["in_horizon"].astype(bool), "project_key"])
    neg = set(ms.loc[ms["negative"].astype(bool), "project_key"])
    cutoff = str(int(freeze[:4]) - 2) + freeze[4:]  # 18 months approximated conservatively as 2 years -> flags more
    devs = [d.lower() for d in p2.get("phase2b", {}).get("developer_exit_reported", [])]
    pi = P.set_index("project_key")
    rows = []
    for k in sorted(in_scen):
        if k not in pi.index:
            continue
        r = pi.loc[k]
        crit = []
        if k in neg:
            crit.append("a:negative_milestone")
        gs = str(r.get("gem_status_as_of") or "")
        nontr = set(str(r["source_classes"]).split(";")) - {"independent_tracker", "", "nan"}
        if gs and gs < cutoff and not nontr:
            crit.append("b:stale_tracker_status_no_other_evidence")
        if "auction_award" in str(r.get("milestones_contradicted") or ""):
            crit.append("c:award_later_contradicted")
        owner = str(r.get("owner") or "").lower()
        hit = [d for d in devs if d and d in owner]
        if hit:
            crit.append("d:developer_exit_or_pause_reported:" + "/".join(hit))
        if not crit:
            continue
        lg = log[log["project_key"].astype(str).str.contains(k, regex=False)]
        c = C.set_index("project_key").loc[k]
        outcome = ("excluded: " + str(c["terminal_state"]) + f" ({c['terminal_basis']})" if pd.notna(c["terminal_state"])
                   else "retained (no evidenced discontinuation)")
        rows.append({"project_key": k, "project_name": r["project_name"], "technology": r["technology"], "capacity_mw": r["capacity_mw"],
                     "owner": r.get("owner"), "criteria": ";".join(crit), "searched": bool(len(lg)),
                     "search_outcomes": "; ".join(f"{x['search_id']}:{x['outcome']}" for x in lg.to_dict("records")),
                     "phase2b_outcome": outcome})
    return pd.DataFrame(rows)


def target_verification(keys: list[str], P: pd.DataFrame, C: pd.DataFrame, ms: pd.DataFrame, ledger: pd.DataFrame,
                        dims: pd.DataFrame, log: pd.DataFrame, early: bool) -> pd.DataFrame:
    pi, ci, di = P.set_index("project_key"), C.set_index("project_key"), dims.set_index("project_key")
    rows = []
    for k in keys:
        if k not in pi.index:
            continue
        r = pi.loc[k]
        lg = log[log["project_key"].astype(str).str.contains(k, regex=False)]
        outs = set(lg["outcome"])
        absent = ("restricted" if outs == {"restricted"} else "searched_not_found" if len(lg) else "not_searched")
        row = {"project_key": k, "project_name": r["project_name"], "technology": r["technology"], "capacity_mw": r["capacity_mw"],
               "tracker_status": r.get("gem_status"), "identity": ci.at[k, "role"], "project_verification": ci.at[k, "project_verification"],
               "delivery_verification": ci.at[k, "delivery_verification"]}
        m = ms[ms["project_key"] == k]
        for g in GRID_MS:
            d = m[m["milestone"] == g]
            dn = d[d["negative"].astype(bool)]
            dp = d[~d["negative"].astype(bool) & d["verification"].isin(["verified", "secondary_only"])]
            if len(dn) and (not len(dp) or max(map(_date_key, dn["date"])) >= max(map(_date_key, dp["date"]))):
                row[g] = "contradicted (" + "|".join(dn["evidence_id"]) + ")"
            elif len(dp):
                x = dp.iloc[-1]
                row[g] = f"evidenced ({x['source_class']}, {x['evidence_id']})"
            else:
                row[g] = absent
        for f in ("development_status", "developer_withdrawal", "award_offtake_status", "financing_status", "other_delivery_evidence"):
            row[f] = di.at[k, f]
        nt = ledger[(ledger["project_key"] == k) & (ledger["source_class"] != "independent_tracker")]
        dates = [x for x in list(nt["publication_date"].dropna()) + list(nt["date_value"].dropna()) if isinstance(x, str) and x[:2] == "20"]
        last = max(dates, key=_date_key) if dates else ""
        row["latest_non_tracker_evidence_date"] = last
        row["searches"] = "; ".join(f"{x['search_id']}:{x['outcome']}" for x in lg.to_dict("records")) or "not searched"
        if early:
            row["active_evidence_since_2025"] = bool(last and last >= "2025")
            row["physically_distinct"] = ("unresolved overlap" if ci.at[k, "role"] == "unresolved_member" else
                                          "distinct record (no overlap decision)" if ci.at[k, "role"] in CONFIRMED else ci.at[k, "role"])
            row["flag"] = "" if row["active_evidence_since_2025"] else "no_current_evidence"
        row["terminal_state"] = r.get("terminal_state")
        rows.append(row)
    return pd.DataFrame(rows)


def excluded_sensitivity(C: pd.DataFrame, C_cmp: pd.DataFrame, S_cmp: pd.DataFrame) -> pd.DataFrame:
    a, b = C.set_index("project_key"), C_cmp.set_index("project_key")
    newly = [k for k in a.index if pd.notna(a.at[k, "terminal_state"]) and (k not in b.index or pd.isna(b.at[k, "terminal_state"]))]
    rows = []
    for k in newly:
        d = S_cmp[(S_cmp["project_key"] == k) & S_cmp["in_horizon"].astype(bool)]
        row = {"project_key": k, "project_name": a.at[k, "project_name"], "technology": a.at[k, "technology"],
               "confirmed_mw": a.at[k, "confirmed_mw"], "terminal_state": a.at[k, "terminal_state"], "terminal_basis": a.at[k, "terminal_basis"],
               "note": "excluded from all standard scenarios; returns only on documented reinstatement"}
        for bs in ("primary_verified", "incl_secondary_press", "incl_tracker"):
            for sc in ("conservative", "central", "accelerated"):
                x = d[(d["evidence_basis"] == bs) & (d["scenario"] == sc)]
                row[f"{bs}_{sc}_mw_in_compare_snapshot"] = float(x["capacity_mw"].sum())
                row[f"{bs}_{sc}_year_in_compare_snapshot"] = int(x["commissioning_year"].iloc[0]) if len(x) else np.nan
        rows.append(row)
    return pd.DataFrame(rows)


def improvement(C: pd.DataFrame, C_cmp: pd.DataFrame, pm: pd.Series, pm_cmp: pd.Series) -> pd.DataFrame:
    a, b = C.set_index("project_key"), C_cmp.set_index("project_key")
    keys = sorted(set(pm_cmp.index[pm_cmp > 0]) | set(pm.index[pm > 0]))
    rows = []
    for k in keys:
        mw_b, mw_a = float(pm_cmp.get(k, 0.0)), float(pm.get(k, 0.0))
        pr_b = b.at[k, "project_rank"] if k in b.index else np.nan
        pr_a = a.at[k, "project_rank"] if k in a.index else np.nan
        dr_b = b.at[k, "delivery_rank"] if k in b.index else np.nan
        dr_a = a.at[k, "delivery_rank"] if k in a.index else np.nan
        rows.append({"project_key": k, "project_name": (a if k in a.index else b).at[k, "project_name"],
                     "technology": (a if k in a.index else b).at[k, "technology"], "prospective_mw_before": mw_b, "prospective_mw_after": mw_a,
                     "project_verification_before": b.at[k, "project_verification"] if k in b.index else "", "project_verification_after": a.at[k, "project_verification"] if k in a.index else "",
                     "delivery_verification_before": b.at[k, "delivery_verification"] if k in b.index else "", "delivery_verification_after": a.at[k, "delivery_verification"] if k in a.index else "",
                     "project_evidence_improved": bool(pd.notna(pr_a) and pd.notna(pr_b) and pr_a < pr_b),
                     "delivery_evidence_improved": bool(pd.notna(dr_a) and pd.notna(dr_b) and dr_a < dr_b),
                     "delivery_milestone_gained": bool(pd.notna(dr_a) and dr_a <= 3 and (pd.isna(dr_b) or dr_b > 3)),
                     "newly_excluded": bool(mw_b > 0 and mw_a == 0)})
    return pd.DataFrame(rows)


def unresolved_issue_register(cfg, p2, out, C: pd.DataFrame, scan: pd.DataFrame, adv: pd.DataFrame, early: pd.DataFrame) -> pd.DataFrame:
    A = out["audit"]
    mat = float(p2.get("materiality", {}).get("abs_mw", 100.0))
    S = out["assigned"]
    in_h = S[S["in_horizon"].astype(bool)]
    rows = []

    def add(iid, cat, desc, mw, affects, nxt, ev=""):
        rows.append({"issue_id": iid, "category": cat, "description": desc, "mw_at_stake": mw,
                     "affects": affects, "material_for_2035": ("yes" if pd.notna(mw) and float(mw) >= mat else
                                                              "unquantified" if pd.isna(mw) else "no"),
                     "next_action": nxt, "evidence_or_reference": ev})
    for g in A["unresolved_identities"].to_dict("records"):
        mw = g["potential_additional_high_mw"] if g["bounded"] else g["unresolved_record_mw"]
        add(f"ID:{g['group_id']}", "identity", f"{g['relation']}: {g['basis'][:220]}", mw,
            "unresolved_identity_sensitivity only (never in scenarios)", "obtain licence / project-list document stating location, phases and capacity", g["evidence_ids"])
    for u in A["umbrella_programmes"].to_dict("records"):
        add(f"UMB:{u['programme_id']}", "umbrella programme", f"programme capacity not allocated to verified constituents ({u['source']})",
            u["unallocated_mw"], "outside confirmed totals and scenarios", "archive a constituent list if one is published", u["evidence_ids"])
    for r in A["partial_commissioning"].to_dict("records"):
        add(f"PART:{r['project_key']}", "commissioning split", f"Nakwol: {r['operating_mw_2025_verified']:g} MW verified operating end-2025; "
            f"{r['commissioning_period_unresolved_mw']:g} MW commissioning period unresolved (split_high {r['split_high_operating_2025_mw']:g} MW)",
            r["commissioning_period_unresolved_mw"], "2025 base vs 2026 additions (all scenarios)", "KPX trading registration by unit", r["evidence_ids"])
    for r in scan.to_dict("records"):
        if "conflicting" in str(r["search_outcomes"]) or ("retained" in r["phase2b_outcome"] and "d:" in r["criteria"]):
            mw = float(in_h.loc[in_h["project_key"] == r["project_key"], "capacity_mw"].max()) if (in_h["project_key"] == r["project_key"]).any() else 0.0
            add(f"STATUS:{r['project_key']}", "development status", f"{r['project_name']}: {r['criteria']}; {r['phase2b_outcome']}", mw,
                "incl_tracker / incl_secondary_press scenarios", "developer or licence-status confirmation", r["search_outcomes"])
    lic = out["milestones"]
    part = lic[(lic["milestone"] == "licence") & lic["value"].astype(str).str.contains("partial")]
    for r in part.to_dict("records"):
        mw = float(in_h.loc[in_h["project_key"] == r["project_key"], "capacity_mw"].max()) if (in_h["project_key"] == r["project_key"]).any() else 0.0
        add(f"LICENCE:{r['project_key']}", "partial licence", f"licence covers only part of the project ({r['value']}); full project MW enters "
            "scenarios that admit a licence", mw, "incl_secondary_press / incl_tracker accelerated", "evidence of licences for the remaining capacity",
            r["evidence_id"])
    for t in ("offshore_wind", "onshore_wind", "solar_utility"):
        d = in_h[(in_h["evidence_basis"] == "incl_tracker") & (in_h["scenario"] == "accelerated") & (in_h["technology"] == t)]
        d = d.merge(C[["project_key", "project_verification"]], on="project_key")
        mw = float(d.loc[d["project_verification"] == "tracker-only", "capacity_mw"].sum())
        add(f"TRACKER:{t}", "tracker-only pipeline", f"{t}: MW in incl_tracker accelerated resting on GEM status only", mw,
            "incl_tracker scenarios", "licence / EIA / developer evidence per project (see early_stage_verification)")
    for r in out["investigations"].to_dict("records") if isinstance(out.get("investigations"), pd.DataFrame) else []:
        add(f"STAT:{r['investigation_id']}", "statistical reconciliation", str(r["issue"])[:240], r.get("gap_mw", np.nan),
            "2025 base / solar cohorts", "see investigations.csv; do not force series to match", r.get("evidence_ids", ""))
    for r in out["dependencies"].to_dict("records") if isinstance(out.get("dependencies"), pd.DataFrame) else []:
        if str(r.get("status")) not in ("received", "not_needed"):
            add(f"DEP:{r['dependency_id']}", "outstanding dataset", f"{r['dataset']} ({r['status']})", np.nan, str(r.get("needed_for", "")),
                str(r.get("how_obtained", "")), str(r.get("notes", "")))
    return pd.DataFrame(rows)


def build(cfg, p2, out) -> dict[str, Any]:
    cmp_id = p2["phase2b"]["compare_snapshot"]
    D0 = cfg["root"] / p2["paths"]["processed_dir"] / cmp_id
    R0 = cfg["root"] / p2["paths"]["results_dir"] / cmp_id
    P, ms, ledger = out["projects"], out["milestones"], out["ledger_resolved"]
    P_cmp = pd.read_csv(D0 / "projects.csv", low_memory=False)
    ms_cmp = pd.read_csv(D0 / "milestones.csv")
    led_cmp = pd.read_csv(D0 / "evidence_ledger.csv", dtype=str, low_memory=False)
    S_cmp = pd.read_csv(D0 / "scenario_project_assignments.csv")
    part_cmp = pd.read_csv(R0 / "audit" / "partial_commissioning.csv")
    for c in ("terminal_basis",):
        if c not in P_cmp:
            P_cmp[c] = np.nan
    C = classify_projects(P, ms, ledger)
    C_cmp = classify_projects(P_cmp, ms_cmp, led_cmp)
    dims = status_dimensions(P, ms, ledger)
    log = read_csv(p2path(cfg, p2, "evidence_dir").parent / "phase2b_search_log.csv").fillna("")
    idd = read_csv(p2path(cfg, p2, "evidence_dir").parent / "identity_decisions.csv", IDENTITY_COLUMNS).fillna("")
    S = out["assigned"]
    pm = prospective_mw(P, out["audit"]["partial_commissioning"])
    pm_cmp = prospective_mw(P_cmp, part_cmp)
    scan = status_conflict_scan(p2, C, P, ms, S_cmp, log, p2["snapshot"]["data_freeze_date"])
    adv = target_verification(p2["phase2b"]["p3_targets"], P, C, ms, ledger, dims, log, early=False)
    early = target_verification(p2["phase2b"]["p4_targets"], P, C, ms, ledger, dims, log, early=True)
    new_ev = ledger[ledger["evidence_id"].astype(str).str.startswith("M-2B")]
    rec = log.copy()
    rec["evidence_rows_added"] = [len([e for e in str(x).split("|") if e.startswith("M-2B")]) for x in rec["evidence_ids"]]
    tables = {
        "evidence_recovery_log": rec,
        "evidence_added": new_ev[["evidence_id", "project_key", "record_kind", "field", "value", "date_value", "source_id", "source_class",
                                  "publication_date", "retrieval_date", "quote", "notes"]],
        "project_classification": C.merge(dims, on="project_key", how="left"),
        "before_after_vs_audit": before_after_projects(C, C_cmp, S, S_cmp, P, P_cmp, ledger),
        "identity_revalidation": identity_revalidation(idd, C, C_cmp),
        "status_conflict_scan": scan,
        "advanced_project_verification": adv,
        "early_stage_verification": early,
        "scenario_evidence_breakdown": scenario_breakdown(S, C, P, out["annual"], S_cmp),
        "excluded_discontinued_sensitivity": excluded_sensitivity(C, C_cmp, S_cmp),
        "evidence_improvement": improvement(C, C_cmp, pm, pm_cmp),
    }
    summ = []
    a = pd.DataFrame({"cls": status_class(P), "tech": P["technology"], "mw": P["confirmed_mw"], "role": P["role"]})
    b = pd.DataFrame({"cls": status_class(P_cmp), "tech": P_cmp["technology"], "mw": P_cmp["confirmed_mw"], "role": P_cmp["role"]})
    for (t, c), d in a.groupby(["tech", "cls"]):
        e = b[(b["tech"] == t) & (b["cls"] == c)]
        summ.append({"technology": t, "status_class": c, "confirmed_mw_before": float(e["mw"].sum()), "confirmed_mw_after": float(d["mw"].sum()),
                     "records_before": int(e["role"].isin(CONFIRMED).sum()), "records_after": int(d["role"].isin(CONFIRMED).sum())})
    for (t, c), e in b.groupby(["tech", "cls"]):
        if not ((a["tech"] == t) & (a["cls"] == c)).any():
            summ.append({"technology": t, "status_class": c, "confirmed_mw_before": float(e["mw"].sum()), "confirmed_mw_after": 0.0,
                         "records_before": int(e["role"].isin(CONFIRMED).sum()), "records_after": 0})
    sm = pd.DataFrame(summ).sort_values(["technology", "status_class"]).reset_index(drop=True)
    sm["change_mw"] = sm["confirmed_mw_after"] - sm["confirmed_mw_before"]
    tables["capacity_before_after_by_status"] = sm
    tables["unresolved_issue_register"] = unresolved_issue_register(cfg, p2, out, C, scan, adv, early)
    return tables


# ---------------------------------------------------------------- checks and reports
def checks(cfg, p2, out) -> list:
    from ..validation.integrity import Check
    B = out["phase2b"]
    res = []
    cut = p2["snapshot"].get("evidence_search_cutoff", "")
    ev = B["evidence_added"]
    late = ev[[(_date_key(p) > cut) or (_date_key(r) > cut) for p, r in zip(ev["publication_date"].fillna(""), ev["retrieval_date"].fillna(""))]]
    res.append(Check("phase2b_no_evidence_after_cutoff", "pass" if cut and late.empty else "fail",
                     f"evidence search cutoff {cut}; new rows dated after it: {late['evidence_id'].tolist()[:5] or 'none'}"))
    reg = {r["source_id"]: r for r in pv.read_sources(p2path(cfg, p2, "phase2_register"))}
    nodate = sorted({s for s in ev["source_id"] if not str(reg.get(s, {}).get("access_date", ""))})
    res.append(Check("phase2b_sources_have_retrieval_date", "pass" if not nodate else "fail",
                     f"{ev['source_id'].nunique()} new sources; missing retrieval date: {nodate[:5] or 'none'}"))
    bh = p2path(cfg, p2, "evidence_dir").parent / "phase2b_baseline_hashes.csv"
    if bh.exists():
        h = pd.read_csv(bh)
        changed = [x for x, s in zip(h["path"], h["sha256"]) if not (cfg["root"] / x).exists() or pv.sha256_file(cfg["root"] / x) != s]
        res.append(Check("phase2b_previous_snapshots_unchanged", "pass" if not changed else "fail",
                         f"{len(h)} files of {p2['phase2b']['compare_snapshot']} and its register; changed: {changed[:4] or 'none'}"))
    sb = B["scenario_evidence_breakdown"]
    bad = []
    for grp in ("proj:", "deliv:", "cod:"):
        cols = [c for c in sb.columns if c.startswith(grp)]
        diff = (sb[cols].sum(axis=1) - sb["total_named_additions_2026_2035_mw"]).abs()
        if (diff > 1e-6).any():
            bad.append(grp)
    res.append(Check("phase2b_breakdown_groups_sum_to_total", "pass" if not bad else "fail",
                     f"project-verification, delivery-verification and COD-category groups each sum to total MW; failing: {bad or 'none'}"))
    S = out["assigned"]
    term = set(out["projects"].loc[out["projects"]["terminal_state"].notna(), "project_key"])
    leak = sorted(set(S["project_key"]) & term)
    res.append(Check("phase2b_discontinued_excluded_from_scenarios", "pass" if not leak else "fail", f"terminal projects in scenarios: {leak[:5] or 'none'}"))
    return res


def _md(df: pd.DataFrame, cols: list[str] | None = None, n: int | None = None) -> str:
    from .validation import _md as md
    d = df[cols] if cols else df
    return md(d.head(n) if n else d)


def report(cfg, p2, out) -> str:
    B, A = out["phase2b"], out["audit"]
    cut = p2["snapshot"].get("evidence_search_cutoff", "")
    imp = B["evidence_improvement"]
    pmw = imp["prospective_mw_after"]
    L = [f"# Phase 2B evidence strengthening — snapshot {p2['snapshot']['id']}", "",
         f"_Compared with `{p2['phase2b']['compare_snapshot']}` (preserved, hash-checked). Evidence search and retrieval cutoff: "
         f"**{cut}**. The data-freeze date {p2['snapshot']['data_freeze_date']} is a future target, not a completed freeze; nothing "
         f"published after the cutoff is included. Generated {pv.utc_now()} · git {pv.git_revision(cfg['root'])}_", "",
         "Project verification (does the project exist as described?) and delivery verification (how far is delivery independently "
         "documented?) are reported separately. A lost auction award or REC contract removes auction-backed eligibility but is not a "
         "project cancellation by itself. **No single early-stage licence or award is treated as evidence that a project will "
         "commission by 2035.**", "",
         "## 1. Evidence gained (prospective MW, confirmed non-terminal pipeline)", "",
         f"- Prospective MW whose **project verification** improved: **{imp.loc[imp['project_evidence_improved'], 'prospective_mw_after'].sum():,.1f} MW** "
         f"({int(imp['project_evidence_improved'].sum())} projects).",
         f"- Prospective MW whose **delivery verification** improved: **{imp.loc[imp['delivery_evidence_improved'], 'prospective_mw_after'].sum():,.1f} MW** "
         f"({int(imp['delivery_evidence_improved'].sum())} projects), of which **{imp.loc[imp['delivery_evidence_improved'] & imp['delivery_milestone_gained'], 'prospective_mw_after'].sum():,.1f} MW** "
         f"gained a documented delivery milestone (permitting or higher) and the rest moved only from tracker-only to early-stage evidence.",
         f"- Prospective MW newly **excluded** (evidenced discontinuation): **{imp.loc[imp['newly_excluded'], 'prospective_mw_before'].sum():,.1f} MW**.",
         f"- Remaining confirmed prospective MW: {pmw.sum():,.1f} MW.", "",
         "## 2. Discontinued developments excluded from standard scenarios", "", _md(B["excluded_discontinued_sensitivity"],
         ["project_key", "project_name", "confirmed_mw", "terminal_state", "terminal_basis", "incl_tracker_accelerated_mw_in_compare_snapshot"]), "",
         "## 3. Identity decisions revalidated", "", _md(B["identity_revalidation"], ["old_decision_id", "new_decision_id", "outcome",
         "confirmed_mw_effect", "excluded_mw_before", "excluded_mw_after", "potential_mw_before", "potential_mw_after", "new_bounds_mw"]), "",
         "## 4. Status-conflict scan", "", _md(B["status_conflict_scan"], ["project_name", "capacity_mw", "criteria", "phase2b_outcome"]), "",
         "## 5. Advanced projects (P3)", "", _md(B["advanced_project_verification"], ["project_name", "capacity_mw", "tracker_status",
         "delivery_verification", "licence", "auction_award", "financing_fid", "construction_start", "development_status"]), "",
         "## 6. Major early-stage tracker-only projects (P4)", "", _md(B["early_stage_verification"], ["project_name", "capacity_mw",
         "project_verification", "delivery_verification", "licence", "development_status", "active_evidence_since_2025", "flag"]), "",
         "## 7. Scenario evidence breakdown (named additions 2026–2035, MW)", ""]
    sb = B["scenario_evidence_breakdown"]
    L += [_md(sb, ["evidence_basis", "scenario", "technology", "total_named_additions_2026_2035_mw", "proj:official or developer verified",
                   "proj:corroborated secondary evidence", "proj:tracker-only", "cod:documented_target_cod", "cod:tracker_target_cod",
                   "cod:model_assigned_year", "change_vs_compare_mw"]), "",
          "Scenario inclusion follows the approved conditional rules (central admits an auction award; accelerated also admits a "
          "licence or EIA). MW whose delivery evidence is only an award or a licence is shown below as 'auction/offtake documented' "
          "or 'permitting and grid approvals documented'; such MW is a conditional scenario allocation, not evidence of "
          "commissioning by 2035.", "",
          "Delivery verification of the same MW:", "",
          _md(sb, ["evidence_basis", "scenario", "technology"] + [c for c in sb.columns if c.startswith("deliv:")]), "",
          "Excluded (not scenario-specific; per technology):", "",
          _md(sb[(sb["evidence_basis"] == "primary_verified") & (sb["scenario"] == "central")],
              ["technology"] + [c for c in sb.columns if c.startswith("excluded:")]), "",
          "## 8. Capacity before/after by status (confirmed MW)", "", _md(B["capacity_before_after_by_status"]), "",
          "## 9. Unresolved-issue register (material for 2035 marked)", "",
          _md(B["unresolved_issue_register"], ["issue_id", "category", "mw_at_stake", "material_for_2035", "next_action"]), ""]
    return "\n".join(L)


def _offshore_composition(out) -> pd.DataFrame:
    P = out["projects"]
    part = out["audit"]["partial_commissioning"]
    o = P[(P["technology"] == "offshore_wind") & P["role"].isin(CONFIRMED)
          & (P["operational_by_2025_verified"].astype(bool) | P["operational_by_2025_tracker"].astype(bool))]
    rows = [{"project": r["project_name"], "operational_2025_mw": r["confirmed_mw"], "verified_cod_year": r["verified_cod_year"]}
            for r in o.to_dict("records")]
    for r in part.to_dict("records"):
        nm = P.loc[P["project_key"] == r["project_key"], "project_name"].iloc[0]
        rows.append({"project": nm + " (unit operating end-2025)", "operational_2025_mw": r["operating_mw_2025_verified"],
                     "verified_cod_year": 2025})
    df = pd.DataFrame(rows)
    df["verified_cod_year"] = df["verified_cod_year"].map(lambda y: str(int(y)) if pd.notna(y) else "")
    return pd.concat([df, pd.DataFrame([{"project": "total named operational offshore", "operational_2025_mw": df["operational_2025_mw"].sum(),
                                         "verified_cod_year": ""}])], ignore_index=True)


def readiness_report(cfg, p2, out) -> str:
    B = out["phase2b"]
    sb = B["scenario_evidence_breakdown"]
    ur = B["unresolved_issue_register"]
    cut = p2["snapshot"].get("evidence_search_cutoff", "")

    def share(t, col):
        d = sb[(sb["evidence_basis"] == "incl_tracker") & (sb["scenario"] == "accelerated") & (sb["technology"] == t)]
        tot = float(d["total_named_additions_2026_2035_mw"].sum())
        return (100 * float(d[col].sum()) / tot) if tot else float("nan"), tot
    rows = []
    for t in TECHS:
        trk, tot = share(t, "proj:tracker-only")
        nodel, _ = share(t, "deliv:no sufficiently verified delivery milestones")
        model, _ = share(t, "cod:model_assigned_year")
        rows.append({"technology": t, "incl_tracker_accelerated_mw": tot, "pct_tracker_only": trk,
                     "pct_no_verified_delivery_milestone": nodel, "pct_model_assigned_year": model})
    tab = pd.DataFrame(rows)
    mat = ur[ur["material_for_2035"] == "yes"]
    L = [f"# Phase 3 readiness assessment — snapshot {p2['snapshot']['id']}", "",
         f"_Evidence cutoff {cut}. Assessment only; no Phase 3 modelling has been performed._", "",
         "| Input | Status | Reason |", "|---|---|---|",
         "| 2025 operational base (named projects) | ready with sensitivity | onshore wind reconciles; offshore named operational exceeds IRENA (INV-OFFSHORE-2025 open); Nakwol split 5.7–39.9 MW |",
         "| 2025 solar base / small-scale cohorts | not ready (sensitivity only) | KEA business/self-use boundary unverified; KEA Table 2 outstanding; IRENA–KEA gap (INV-SOLAR-KEA-IRENA-2024) open |",
         "| Offshore pipeline 2026–2035 (evidence bases) | ready with sensitivity | primary/press bases are small and documented; must be run as conditional scenarios, not forecasts |",
         "| Offshore pipeline (tracker basis) | sensitivity only | dominated by tracker-only MW with model-assigned years; developer exits documented for several projects |",
         "| Onshore wind / utility solar pipeline | sensitivity only | almost no non-tracker delivery evidence for named projects |",
         "| Commissioning timing | sensitivity only | lead times are assumptions; few documented target CODs |", "",
         "## Evidence composition of the widest scenario (incl_tracker, accelerated)", "", _md(tab), "",
         "## Evidence gaps that materially affect the 2035 assessment", "",
         _md(mat, ["issue_id", "category", "description", "mw_at_stake", "next_action"]), "",
         "## Statistical reconciliation (P6; series are not forced to match)", "",
         _md(_offshore_composition(out)), "",
         _md(out["reconcile"][["technology", "irena_2025_mw", "named_operational_total_mw", "residual_irena_minus_named_mw",
                               "unexplained_gap_mw", "conclusions", "phase3_suitability"]]), "",
         "- INV-OFFSHORE-2025: documented candidate explanations remain Jeonnam 1 COD timing (2025-05-16) and the year attribution "
         "of Jeju Hanlim; no source attributes the gap; unresolved.",
         "- INV-SOLAR-KEA-IRENA-2024: unchanged; KEA Table 2 outstanding (one attempt via the direct-attachment pattern returned "
         "HTTP 404 on 2026-11-10; manual download required); KEA 2025 statistics not yet published.", "",
         "Gaps not listed are below the materiality threshold "
         f"({p2.get('materiality', {}).get('abs_mw', 100)} MW) or unquantified (see unresolved_issue_register.csv)."]
    return "\n".join(L)
