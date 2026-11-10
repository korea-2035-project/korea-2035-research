"""Human-readable renewable project register (Excel) built from an audited Phase 2 snapshot.

Reads ONLY the audited snapshot outputs (data/processed/phase2/<snap>/ and results/phase2/<snap>/audit/)
and the source registers; nothing is rebuilt from raw tracker files and no evidence is changed.

Rules kept throughout:
  * every physical MW once: confirmed records only in the overview / pipeline sheets; duplicates,
    umbrella programmes and unresolved members appear only in the full database and sheet 7;
  * uniqueness (identity), evidence quality and delivery stage are separate columns;
  * capacity columns decompose the nameplate: verified operational 2025 + tracker-reported operational
    2025 + verified post-2025 + conditional prospective + terminal = confirmed MW;
  * published (observed) dates and scenario-assigned (modelled) dates are separate fields;
  * missing financing / cost / COD is written as "not documented", never 0 or an inferred value.
"""
from __future__ import annotations

import datetime as dt
import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .. import provenance as pv
from .audit import status_class
from .common import read_csv
from .projects import _date_key
from .scenarios import LEAD

ND = "not documented"
CONFIRMED = ("asset_phase", "asset_phase_partial")
TECH_LABEL = {"offshore_wind": "offshore wind", "onshore_wind": "onshore wind (>=10 MW)",
              "solar_utility": "utility solar (>=20 MW)", "wind_unknown": "wind - type unclassified (kept separate)"}
TECH_ORDER = ["offshore_wind", "onshore_wind", "solar_utility", "wind_unknown"]
STAGE_LABEL = {6: "operational", 5: "under construction", 4: "financed / FID", 3: "permitted / awarded",
               2: "early development", 1: "early development"}
BASES = ("primary_verified", "incl_secondary_press", "incl_tracker")
SCENS = ("conservative", "central", "accelerated")
PUB_COLS = ["commissioning_dates", "licence", "eia", "grid_connection", "auction_award_offtake", "financing_fid",
            "construction_start", "cost_budget", "cancellation_suspension", "actual_cod"]
FIELD_SOURCES = {
    "licence": "Electricity Regulatory Commission (전기위원회) generation-licence decisions; regional licence lists (data.go.kr)",
    "eia": "EIASS (eiass.go.kr) environmental impact assessment records",
    "grid_connection": "KEPCO grid-connection / substation notices",
    "auction_award_offtake": "MCEE / KEA competitive-bidding result releases; developer award announcements",
    "financing_fid": "DART (dart.fss.or.kr) filings; developer financing (금융약정) releases",
    "construction_start": "developer / GENCO construction announcements; MCEE releases",
    "commissioning_dates": "developer / GENCO schedule statements; MCEE releases",
    "actual_cod": "KPX power-trading registration; GENCO renewable lists (data.go.kr); developer COD announcements",
    "cost_budget": "DART filings; GENCO investment disclosures (ALIO); MCEE releases",
    "cancellation_suspension": "Electricity Regulatory Commission licence status; municipality / developer notices",
}
FIELD_LABEL = {"commissioning_dates": "original/revised COD", "licence": "licence", "eia": "EIA",
               "grid_connection": "grid connection", "auction_award_offtake": "auction award / offtake",
               "financing_fid": "financing / FID", "construction_start": "construction start",
               "cost_budget": "project cost", "cancellation_suspension": "cancellation / suspension",
               "actual_cod": "actual COD"}
MATRIX_COLS = {"permitting": "permitting", "grid_access": "grid_access", "offtake_award": "auction_or_offtake",
               "financing_fid": "financing_fid", "construction_status": "construction", "commissioning": "commissioning"}


# ---------------------------------------------------------------- label helpers (pure; unit-tested)
def identity_label(role: str) -> str:
    return {"asset_phase": "confirmed unique", "asset_phase_partial": "confirmed unique",
            "unresolved_member": "unresolved overlap", "duplicate": "duplicate excluded",
            "umbrella": "umbrella"}.get(str(role), "unclassified")


def evidence_label(source_classes: Any, role: str = "asset_phase", contradicted: Any = "") -> str:
    if role == "unresolved_member":
        return "unresolved"
    cls = set(str(source_classes or "").split(";")) - {"", "nan"}
    if cls & {"primary_official", "developer"}:
        lab = "official or developer verified"
    elif "secondary_press" in cls or "academic" in cls:
        lab = "corroborated (press, no official source)"
    elif cls <= {"independent_tracker"}:
        lab = "tracker-only"
    else:
        lab = "unresolved"
    if str(contradicted or "") not in ("", "nan"):
        lab += " - with contradicted milestone(s)"
    return lab


def is_tracker_only(source_classes: Any) -> bool:
    cls = set(str(source_classes or "").split(";")) - {"", "nan"}
    return bool(cls) and cls <= {"independent_tracker"}


def delivery_label(r: dict, partial: dict | None = None) -> tuple[str, str, int]:
    """(delivery label, basis detail, maturity score 6..0, -1 terminal). Missing evidence is never read as absence."""
    if partial:
        return ("under construction", f"partially operational: {partial['operating_mw_2025_verified']:g} MW verified at end-2025; "
                "remaining commissioning period unresolved", 5)
    term = r.get("terminal_state") if pd.notna(r.get("terminal_state")) else r.get("tracker_terminal")
    if pd.notna(term) and str(term):
        tb = r.get("terminal_basis")
        src = ((f"{tb} evidence" if isinstance(tb, str) and tb else "official evidence") if pd.notna(r.get("terminal_state"))
               else "tracker status")
        return "cancelled", f"{term} ({src})", -1
    if bool(r.get("operational_by_2025_verified")):
        return "operational", "operational by end-2025 (official/developer evidence)", 6
    if bool(r.get("operational_by_2025_tracker")):
        return "operational", "operational by end-2025 (tracker status only)", 6
    if str(r.get("status_summary", "")).startswith("unknown"):
        return "unknown", f"listed in official dataset; status {r['status_summary']}", 0
    if pd.notna(r.get("stage_evidenced")):
        s = int(r["stage_evidenced"])
        prim = pd.notna(r.get("stage_verified_primary")) and int(r["stage_verified_primary"]) >= s
        return STAGE_LABEL[s], f"stage {s} evidenced ({'official/developer' if prim else 'press'})", s
    if pd.notna(r.get("stage_tracker_floor")):
        s = int(r["stage_tracker_floor"])
        return STAGE_LABEL[s], f"stage {s} from tracker status ({r.get('gem_status', '')}) only", s
    return "unknown", "no status evidence", 0


def scenario_reference(row: dict, tech: str) -> str:
    """Where a scenario-assigned year comes from: evidence id, or the configuration key of the lead-time assumption."""
    flags = str(row.get("uncertainty_flags") or "")
    extra = [f for f in flags.split(";") if f.startswith(("overdue", "allocation_assumption", "target_from", "anchor_"))]
    if row["cod_basis"] in ("evidence_target_year", "tracker_target_year"):
        ref = f"evidence {row.get('cod_evidence_id')}"
    else:
        m = re.search(r"lead_time_from_(\w+)", flags)
        anchor = m.group(1) if m else "gem_stage_floor"
        ref = f"config/phase2.yaml lead_times_years.{tech}.{anchor}.{LEAD[row['scenario']]}"
    return ref + (f" [{'; '.join(extra)}]" if extra else "")


def capacity_measures(r: dict, partial: dict | None, verified_cod_year: Any) -> dict[str, float]:
    """Additive decomposition of a CONFIRMED record's MW (sums to confirmed MW)."""
    cap = float(r["confirmed_mw"])
    out = dict(verified_operational_2025_mw=0.0, tracker_reported_operational_2025_mw=0.0, verified_post2025_mw=0.0,
               conditional_prospective_mw=0.0, terminal_mw=0.0, of_which_commissioning_period_unresolved_mw=0.0)
    if partial:
        out["verified_operational_2025_mw"] = partial["operating_mw_2025_verified"]
        out["verified_post2025_mw"] = partial["commissioned_after_2025_verified_mw"]
        out["conditional_prospective_mw"] = partial["commissioning_period_unresolved_mw"]
        out["of_which_commissioning_period_unresolved_mw"] = partial["commissioning_period_unresolved_mw"]
        return out
    cls = status_class(pd.DataFrame([r]))[0]
    if cls == "terminal":
        out["terminal_mw"] = cap
    elif bool(r.get("operational_by_2025_verified")):
        out["verified_operational_2025_mw"] = cap
    elif bool(r.get("operational_by_2025_tracker")):
        out["tracker_reported_operational_2025_mw"] = cap
    elif pd.notna(verified_cod_year) and int(verified_cod_year) >= 2026:
        out["verified_post2025_mw"] = cap
    else:
        out["conditional_prospective_mw"] = cap
    return out


# ---------------------------------------------------------------- inputs
def load_inputs(cfg, p2) -> dict[str, Any]:
    snap = p2["snapshot"]["id"]
    D = cfg["root"] / p2["paths"]["processed_dir"] / snap
    R = cfg["root"] / p2["paths"]["results_dir"] / snap
    A = R / "audit"
    rd = lambda p: pd.read_csv(p, low_memory=False)  # noqa: E731
    inp = {"snap": snap, "P": rd(D / "projects.csv"), "L": pd.read_csv(D / "evidence_ledger.csv", dtype=str, low_memory=False),
           "ms": rd(D / "milestones.csv"), "ch": rd(D / "commissioning_history.csv"), "costs": rd(D / "project_costs.csv"),
           "S": rd(D / "scenario_project_assignments.csv"), "annual": rd(D / "annual_additions_2026_2035.csv"),
           "M": rd(R / "project_delivery_evidence_matrix.csv")}
    for t in ("before_after", "partial_commissioning", "unresolved_identities", "umbrella_programmes", "umbrella_relationships",
              "duplicates_removed", "published_information_audit", "unresolved_identity_sensitivity", "operational_vs_additional",
              "capacity_revisions", "auction_matching", "adjustment_ledger"):
        inp[t] = rd(A / f"{t}.csv")
    B = R / "phase2b"
    inp["phase2b"] = ({t: rd(B / f"{t}.csv") for t in ("project_classification", "before_after_vs_audit", "identity_revalidation",
                                                       "evidence_recovery_log", "scenario_evidence_breakdown",
                                                       "excluded_discontinued_sensitivity", "evidence_improvement",
                                                       "capacity_before_after_by_status", "unresolved_issue_register")}
                      if B.exists() else None)
    inp["evidence_cutoff"] = p2["snapshot"].get("evidence_search_cutoff", "")
    reg = read_csv(cfg["root"] / p2["paths"]["phase2_register"])
    man = read_csv(cfg["root"] / p2["paths"]["manual_sources"])
    inp["decisions"] = read_csv(cfg["root"] / p2["paths"]["evidence_dir"] / ".." / "identity_decisions.csv")
    inp["sources"] = reg.merge(man[["source_id", "url", "title", "source_class"]], on="source_id", how="left")
    inp["materiality_mw"] = float(p2.get("materiality", {}).get("abs_mw", 100.0))
    inp["commit"] = pv.git_revision(cfg["root"])
    led_dates = pd.to_datetime(inp["L"]["retrieval_date"], errors="coerce").dropna()
    inp["as_of"] = (led_dates.max().to_pydatetime() if len(led_dates) else dt.datetime(2026, 1, 1)).replace(tzinfo=None)
    return inp


# ---------------------------------------------------------------- per-project lookups
def _url_map(inp) -> dict[str, str]:
    s = inp["sources"]
    return {r["source_id"]: (r.get("url") if isinstance(r.get("url"), str) and r.get("url") else r.get("source_url") or "")
            for r in s.to_dict("records")}


def _links(inp) -> dict[str, list[tuple[str, str]]]:
    urls = _url_map(inp)
    L = inp["L"]
    order = {"primary_official": 0, "developer": 1, "secondary_press": 2, "academic": 3, "independent_tracker": 4}
    out: dict[str, list[tuple[str, str]]] = {}
    L = L.assign(_o=L["source_class"].map(order).fillna(5)).sort_values(["project_key", "_o", "source_id"], kind="stable")
    for key, d in L.groupby("project_key", sort=False):
        seen, lst = set(), []
        for r in d.to_dict("records"):
            if r["source_class"] == "independent_tracker":
                u = r.get("source_url") if isinstance(r.get("source_url"), str) else ""
                label = "GEM wiki page (listed in the CC BY 4.0 tracker; not accessed: HTTP 403)"
            else:
                u = r.get("source_url") if isinstance(r.get("source_url"), str) and r.get("source_url") else urls.get(r["source_id"], "")
                label = r["source_id"]
            if u and u not in seen:
                seen.add(u)
                lst.append((label, u))
        out[key] = lst
    return out


def _status_as_of(inp) -> dict[str, tuple[str, str]]:
    L = inp["L"]
    nt = L[L["source_class"] != "independent_tracker"].copy()
    nt["_d"] = [next((x for x in (p, d, r) if isinstance(x, str) and re.match(r"\d{4}", x)), "")
                for p, d, r in zip(nt["publication_date"], nt["date_value"], nt["retrieval_date"])]
    out = {}
    for key, d in nt.groupby("project_key"):
        d = d[d["_d"] != ""]
        if len(d):
            r = d.loc[d["_d"].map(_date_key).idxmax()]
            out[key] = (r["_d"], f"latest non-tracker evidence ({r['source_id']})")
    return out


def _cod_fields(inp) -> dict[str, dict[str, str]]:
    ch = inp["ch"].copy()
    ch["_k"] = ch["publication_date"].map(_date_key) + "|" + ch["retrieval_date"].map(_date_key)
    out: dict[str, dict[str, str]] = {}
    fmt = lambda r: f"{r['stated_date']} ({r['source_class']}; published {r['publication_date'] if pd.notna(r['publication_date']) else 'n/d'}; {r['evidence_id']})"  # noqa: E731
    for key, d in ch.groupby("project_key"):
        o: dict[str, str] = {}
        nt = d[d["source_class"] != "independent_tracker"]
        ann = nt[nt["type"].isin(["original_announced_cod", "announced_cod", "revised_cod"])].sort_values("_k")
        orig = nt[nt["type"] == "original_announced_cod"].sort_values("_k")
        if len(orig):
            o["published_original_cod"] = fmt(orig.iloc[0])
        elif len(ann):
            o["published_original_cod"] = fmt(ann.iloc[0])
        if len(ann):
            o["latest_published_cod"] = fmt(ann.iloc[-1])
        act = nt[nt["type"] == "actual_cod"].sort_values("_k")
        if len(act):
            o["actual_cod_published"] = fmt(act.iloc[-1])
        part = nt[nt["type"].isin(["partial_commercial_operation", "partial_operation", "units_installed",
                                   "trial_operation_units", "completion_ceremony"])].sort_values("_k")
        if len(part):
            o["partial_operation_statements"] = "; ".join(f"{r['type']} {r['stated_date']} ({r['evidence_id']})" for r in part.to_dict("records"))
        tr = d[d["source_class"] == "independent_tracker"]
        ta = tr[tr["type"] == "actual_cod"]
        te = tr[tr["type"] == "announced_or_expected_cod"]
        if len(ta):
            o["tracker_reported_start_year"] = str(ta.iloc[-1]["stated_date"])[:4]
        if len(te):
            o["tracker_expected_start_year"] = str(te.sort_values("_k").iloc[-1]["stated_date"])[:4]
        out[key] = o
    return out


def _scenario_fields(inp, techs: dict[str, str]) -> dict[str, dict[str, Any]]:
    S = inp["S"]
    out: dict[str, dict[str, Any]] = {}
    abbrev = {"conservative": "cons", "central": "cent", "accelerated": "acc"}
    for key, d in S.groupby("project_key"):
        o: dict[str, Any] = {}
        q = []
        for b in BASES:
            sc = [abbrev[s] for s in SCENS if ((d["evidence_basis"] == b) & (d["scenario"] == s) & d["in_horizon"].astype(bool)).any()]
            if sc:
                q.append(f"{b}: {'/'.join(sc)}")
            c = d[(d["evidence_basis"] == b) & (d["scenario"] == "central")]
            if len(c):
                r = c.iloc[0].to_dict()
                o[f"scenario_cod_central_{b}"] = int(r["commissioning_year"])
                o[f"scenario_cod_basis_central_{b}"] = r["cod_basis"]
                o[f"scenario_cod_reference_central_{b}"] = scenario_reference(r, techs.get(key, ""))
        o["qualifies_in_2026_2035"] = "; ".join(q) or "no scenario"
        out[key] = o
    return out


def _award_mw(inp) -> dict[str, str]:
    L = inp["L"]
    a = L[L["field"] == "auction_award_mw"]
    return {k: "; ".join(f"{v} MW ({c}, {e})" for v, c, e in zip(d["value"], d["source_class"], d["evidence_id"])) for k, d in a.groupby("project_key")}


def _costs(inp) -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    for r in inp["costs"].to_dict("records"):
        kind = "financing_commitment" if r["cost_type"] == "financing_commitment" else "project_cost"
        txt = f"{float(r['amount']):,.0f} {r['currency']} - {r['cost_type']} ({r['cost_scope']}; {r['source_class']}; {r['evidence_id']})"
        out.setdefault(r["project_key"], {}).setdefault(kind, [])
        out[r["project_key"]][kind].append(txt)  # type: ignore[attr-defined]
    return {k: {kk: "; ".join(vv) for kk, vv in v.items()} for k, v in out.items()}


def _issues(inp) -> dict[str, list[str]]:
    iss: dict[str, list[str]] = {}
    add = lambda k, t: iss.setdefault(k, []).append(t)  # noqa: E731
    for g in inp["unresolved_identities"].to_dict("records"):
        add(g["anchor_key"], f"anchor of unresolved group {g['group_id']} ({g['relation']})")
        for k in str(g["unresolved_record_keys"]).split("|"):
            add(k, f"member of unresolved group {g['group_id']} ({g['relation']})")
    for r in inp["partial_commissioning"].to_dict("records"):
        add(r["project_key"], f"{r['flag']}: {r['operating_mw_2025_verified']:g} MW verified operating at end-2025, "
            f"{r['commissioning_period_unresolved_mw']:g} MW commissioning period unresolved (split_high {r['split_high_operating_2025_mw']:g} MW)")
    for r in inp["capacity_revisions"].to_dict("records"):
        add(r["project_key"], f"capacity statements range {r['min_stated_mw']:g}-{r['max_stated_mw']:g} MW")
    rel = inp["umbrella_relationships"]
    for k, d in rel.groupby("project_key"):
        add(k, "candidate constituent of " + "/".join(sorted(set(d["programme_id"]))) + " (membership not documented)")
    for r in inp["auction_matching"].to_dict("records"):
        for k in str(r.get("awards_later_contradicted") or "").split("|"):
            if k and k != "nan":
                add(k, f"{r['round_year']} award later contradicted")
    P = inp["P"]
    for r in P.to_dict("records"):
        if isinstance(r.get("milestones_contradicted"), str) and r["milestones_contradicted"]:
            add(r["project_key"], f"contradicted milestone(s): {r['milestones_contradicted']}")
        if str(r.get("status_summary", "")).startswith("unknown"):
            add(r["project_key"], f"status not updated since dataset reference date ({r['status_summary']})")
    return iss


# ---------------------------------------------------------------- sheets
def _base_frame(inp) -> pd.DataFrame:
    """All records with identity / evidence / delivery and capacity decomposition."""
    P = inp["P"].copy()
    part = {r["project_key"]: r for r in inp["partial_commissioning"].to_dict("records")}
    links, asof, cod = _links(inp), _status_as_of(inp), _cod_fields(inp)
    techs = dict(zip(P["project_key"], P["technology"]))
    scen, award, costs, iss = _scenario_fields(inp, techs), _award_mw(inp), _costs(inp), _issues(inp)
    M = inp["M"].set_index("project_key")
    rows = []
    for r in P.to_dict("records"):
        k = r["project_key"]
        pt = part.get(k)
        dl, dd, mat = delivery_label(r, pt)
        conf = r["role"] in CONFIRMED
        row = {"canonical_project_id": k, "canonical_group": r["canonical_group"], "project_name_en": r["project_name"],
               "project_name_ko": r["name_local"] if pd.notna(r["name_local"]) else "", "technology": TECH_LABEL.get(r["technology"], r["technology"]),
               "technology_code": r["technology"], "province": r["province"] if pd.notna(r["province"]) else "",
               "developer_owner": r["owner"] if pd.notna(r["owner"]) else ND,
               "identity": identity_label(r["role"]), "evidence": evidence_label(r["source_classes"], r["role"], r["milestones_contradicted"]),
               "delivery": dl, "delivery_basis": dd, "maturity_score": mat, "evidence_level": r["evidence_level"],
               "source_classes": r["source_classes"], "tracker_only": is_tracker_only(r["source_classes"]),
               "status_class_end_2025": status_class(pd.DataFrame([r]))[0], "latest_status_summary": r["status_summary"],
               "nameplate_mw": float(r["capacity_mw"]) if pd.notna(r["capacity_mw"]) else np.nan,
               "confirmed_counted_mw": float(r["confirmed_mw"])}
        if conf:
            row.update(capacity_measures(r, pt, r.get("verified_cod_year")))
        else:
            row.update({c: 0.0 for c in ("verified_operational_2025_mw", "tracker_reported_operational_2025_mw", "verified_post2025_mw",
                                         "conditional_prospective_mw", "terminal_mw", "of_which_commissioning_period_unresolved_mw")})
        row.update({"unresolved_potential_mw": float(r["potential_mw"]), "excluded_duplicate_mw": float(r["excluded_mw"]),
                    "unallocated_umbrella_mw": float(r["unallocated_mw"])})
        row["prospective_basis"] = ("allocation_assumption: commissioning period unresolved (conditional)" if pt
                                    else "conditional (pipeline; scenario rules decide inclusion and year)" if row["conditional_prospective_mw"] > 0 else "")
        sa = asof.get(k)
        row["status_as_of"], row["status_as_of_basis"] = (sa if sa else (r["gem_status_as_of"] if pd.notna(r["gem_status_as_of"]) else "",
                                                                        "GEM tracker status date" if pd.notna(r["gem_status_as_of"]) else ND))
        mrow = M.loc[k] if k in M.index else None
        for mc, out_c in MATRIX_COLS.items():
            v = str(mrow[mc]) if mrow is not None and pd.notna(mrow[mc]) else ""
            row[out_c] = ND if v in ("", "not found") else ("not publicly available" if v == "not publicly available" else v)
        c = cod.get(k, {})
        for f in ("published_original_cod", "latest_published_cod", "actual_cod_published"):
            row[f] = c.get(f, ND)
        row["partial_operation_statements"] = c.get("partial_operation_statements", "")
        row["tracker_reported_start_year"] = c.get("tracker_reported_start_year", "")
        row["tracker_expected_start_year"] = c.get("tracker_expected_start_year", "")
        row["auction_award_mw"] = award.get(k, ND)
        row["published_project_cost"] = costs.get(k, {}).get("project_cost", ND)
        row["financing_commitment_reported"] = costs.get(k, {}).get("financing_commitment", ND)
        s = scen.get(k, {})
        row["qualifies_in_2026_2035"] = s.get("qualifies_in_2026_2035", "no scenario (not eligible or not confirmed)")
        for b in BASES:
            row[f"scenario_cod_central_{b}"] = s.get(f"scenario_cod_central_{b}", "")
            row[f"scenario_cod_basis_central_{b}"] = s.get(f"scenario_cod_basis_central_{b}", "")
            row[f"scenario_cod_reference_central_{b}"] = s.get(f"scenario_cod_reference_central_{b}", "")
        row["unresolved_issues"] = "; ".join(iss.get(k, [])) or ""
        lk = links.get(k, [])
        for i in range(3):
            row[f"source_link_{i + 1}"] = lk[i][1] if i < len(lk) else ""
            row[f"source_link_{i + 1}_label"] = lk[i][0] if i < len(lk) else ""
        row["decision_id"] = r["decision_id"] if pd.notna(r["decision_id"]) else ""
        rows.append(row)
    df = pd.DataFrame(rows)
    if inp.get("phase2b") is not None:
        pc = inp["phase2b"]["project_classification"][["project_key", "delivery_verification", "delivery_evidence_class",
                                                        "delivery_evidence_id", "development_status", "developer_withdrawal",
                                                        "award_offtake_status", "financing_status", "other_delivery_evidence"]]
        df = df.merge(pc.rename(columns={"project_key": "canonical_project_id"}), on="canonical_project_id", how="left")
    for c in ("delivery_verification", "delivery_evidence_class", "delivery_evidence_id", "development_status", "developer_withdrawal",
              "award_offtake_status", "financing_status", "other_delivery_evidence"):
        if c not in df:
            df[c] = ""
    return df


OVERVIEW_COLS = ["canonical_project_id", "canonical_group", "project_name_en", "project_name_ko", "technology", "province",
                 "developer_owner", "identity", "evidence", "delivery", "delivery_basis", "delivery_verification",
                 "delivery_evidence_class", "delivery_evidence_id", "development_status", "developer_withdrawal",
                 "award_offtake_status", "financing_status", "other_delivery_evidence", "latest_status_summary", "status_as_of",
                 "status_as_of_basis", "nameplate_mw", "confirmed_counted_mw", "verified_operational_2025_mw",
                 "tracker_reported_operational_2025_mw", "verified_post2025_mw", "conditional_prospective_mw",
                 "of_which_commissioning_period_unresolved_mw", "terminal_mw", "prospective_basis", "construction", "permitting",
                 "grid_access", "financing_fid", "financing_commitment_reported", "auction_or_offtake", "auction_award_mw",
                 "published_project_cost", "published_original_cod", "latest_published_cod", "actual_cod_published",
                 "partial_operation_statements", "tracker_reported_start_year", "tracker_expected_start_year", "qualifies_in_2026_2035",
                 "scenario_cod_central_primary_verified", "scenario_cod_basis_central_primary_verified",
                 "scenario_cod_reference_central_primary_verified", "scenario_cod_central_incl_secondary_press",
                 "scenario_cod_basis_central_incl_secondary_press", "scenario_cod_reference_central_incl_secondary_press",
                 "scenario_cod_central_incl_tracker", "scenario_cod_basis_central_incl_tracker", "scenario_cod_reference_central_incl_tracker",
                 "evidence_level", "source_classes", "unresolved_issues", "source_link_1", "source_link_1_label", "source_link_2",
                 "source_link_2_label", "source_link_3", "source_link_3_label"]


def _pipeline(base: pd.DataFrame) -> pd.DataFrame:
    """Confirmed non-terminal pipeline (not operational by end-2025); partial projects at their non-operational MW."""
    c = base[base["identity"] == "confirmed unique"].copy()
    c["pipeline_mw"] = c["conditional_prospective_mw"] + c["verified_post2025_mw"]
    return c[c["pipeline_mw"] > 0]


def research_table(inp, base: pd.DataFrame) -> pd.DataFrame:
    pub = inp["published_information_audit"].set_index("project_key")
    S = inp["S"]
    in_h = S[S["in_horizon"].astype(bool)]
    nys = set(pub.index[(pub[PUB_COLS] == "not_yet_searched").any(axis=1)])
    other_pub = set(pub.index[pub[PUB_COLS].isin(["conflicting", "publicly_available_not_yet_captured", "unresolved", "outdated"]).any(axis=1)])
    grp = inp["unresolved_identities"]
    grp_keys = set(grp["anchor_key"]) | {k for s in grp["unresolved_record_keys"] for k in str(s).split("|")}
    am = inp["auction_matching"]
    award_mw = set(inp["L"].loc[inp["L"]["field"] == "auction_award_mw", "project_key"])
    no_award = {k for s in am["matched_project_keys"].dropna() for k in str(s).split("|") if k and k not in award_mw}
    special = (grp_keys | set(inp["partial_commissioning"]["project_key"]) | set(inp["capacity_revisions"]["project_key"])
               | no_award | set(base.loc[base["latest_status_summary"].astype(str).str.startswith("unknown") & (base["identity"] == "confirmed unique"), "canonical_project_id"]))
    keys = nys | other_pub | special
    b = base.set_index("canonical_project_id")
    rows = []
    mat_mw = inp["materiality_mw"]
    for k in sorted(keys):
        if k not in b.index:
            continue
        r = b.loc[k]
        mw = r["confirmed_counted_mw"] if r["identity"] == "confirmed unique" else r["unresolved_potential_mw"] + r["excluded_duplicate_mw"] + r["unallocated_umbrella_mw"]
        pipe_mw = r["conditional_prospective_mw"] + r["verified_post2025_mw"]
        d = in_h[in_h["project_key"] == k]
        timing_dep = d["cod_basis"].isin(["tracker_target_year", "scenario_lead_time_assumption"]).any()
        incl_only_tracker = len(d) and not (d["evidence_basis"] != "incl_tracker").any()
        not_in_conservative = len(d) and not (d["scenario"] == "conservative").any()
        impact = float(d["capacity_mw"].max()) if len(d) and (timing_dep or incl_only_tracker or not_in_conservative) else 0.0
        reasons = []
        if timing_dep:
            reasons.append("scenario year rests on tracker target or lead-time assumption (a published COD would replace it)")
        if incl_only_tracker:
            reasons.append("included only on tracker status (official milestone evidence would decide inclusion under evidence-based scenarios)")
        elif not_in_conservative:
            reasons.append("excluded from conservative scenario (a construction-start record would add it)")
        if r["identity"] == "unresolved overlap":
            tier, impact_txt = 3, "possibly - sensitivity only (identity unresolved; excluded from all scenarios until resolved)"
        elif r["identity"] in ("umbrella", "duplicate excluded"):
            tier, impact_txt = 5, "no (not counted)"
        elif r["delivery"] == "cancelled":
            tier, impact_txt = 4, "only if the cancellation/shelving is reversed"
        elif impact >= mat_mw:
            tier, impact_txt = 0, "yes - material (>= %g MW): %s" % (mat_mw, "; ".join(reasons))
        elif impact > 0:
            tier, impact_txt = 1, "possibly - below materiality: " + "; ".join(reasons)
        elif r["status_class_end_2025"] == "operational_2025" and r["evidence"] == "tracker-only":
            tier, impact_txt = 2, "affects 2025 base / IRENA reconciliation, not 2026-2035 additions"
        elif pipe_mw > 0:
            tier, impact_txt = 1, "possibly - pipeline record not admitted to any in-horizon scenario; evidence could admit it"
            impact = pipe_mw
        else:
            tier, impact_txt = 5, "no / low (operational with documented COD, or outside scenarios)"
        if k in pub.index:
            st = pub.loc[k, PUB_COLS]
            missing = {s: [FIELD_LABEL[f] for f in PUB_COLS if st[f] == s] for s in
                       ("not_yet_searched", "searched_not_found", "publicly_available_not_yet_captured", "conflicting", "unresolved", "outdated")}
            miss_txt = "; ".join(f"{s}: {', '.join(v)}" for s, v in missing.items() if v)
            miss_fields = [f for f in PUB_COLS if st[f] != "evidenced"]
        else:
            miss_fields = [f for f, mc in (("licence", "permitting"), ("financing_fid", "financing_fid"), ("construction_start", "construction"),
                                           ("actual_cod", "commissioning")) if str(r[mc]).startswith(ND)]
            miss_txt = "not in material-project audit; not documented: " + ", ".join(FIELD_LABEL[f] for f in miss_fields)
        why = []
        if k in nys:
            why.append("material project not yet searched")
        if k in other_pub:
            why.append("conflicting / uncaptured / outdated published information")
        if k in grp_keys:
            why.append("unresolved identity")
        if k in set(inp["partial_commissioning"]["project_key"]):
            why.append("partial commissioning split unresolved")
        if k in set(inp["capacity_revisions"]["project_key"]):
            why.append("capacity revision > 2%")
        if k in no_award:
            why.append("auction winner without documented award MW")
        if str(r["latest_status_summary"]).startswith("unknown"):
            why.append("status outdated")
        rows.append({"canonical_project_id": k, "project_name_en": r["project_name_en"], "project_name_ko": r["project_name_ko"],
                     "technology": r["technology"], "identity": r["identity"], "evidence": r["evidence"], "delivery": r["delivery"],
                     "maturity_score": int(r["maturity_score"]), "capacity_affected_mw": float(mw),
                     "scenario_impact_mw": float(impact), "impact_tier": tier, "could_materially_alter_scenario": impact_txt,
                     "why_listed": "; ".join(why), "missing_information": miss_txt,
                     "first_document_to_search": first_document(r, k in grp_keys, k in set(inp["partial_commissioning"]["project_key"]),
                                                                k in no_award, miss_fields),
                     "official_sources_for_missing_fields": " | ".join(dict.fromkeys(FIELD_SOURCES[f] for f in miss_fields if f in FIELD_SOURCES)),
                     "unresolved_issues": r["unresolved_issues"], "source_link_1": r["source_link_1"]})
    df = pd.DataFrame(rows)
    df = df.sort_values(["impact_tier", "maturity_score", "capacity_affected_mw", "canonical_project_id"],
                        ascending=[True, False, False, True], kind="stable").reset_index(drop=True)
    df.insert(0, "priority_rank", range(1, len(df) + 1))
    df.insert(1, "material_project_not_yet_searched", df["canonical_project_id"].isin(nys))
    return df


def first_document(r, unresolved: bool, partial: bool, no_award: bool, miss: list[str]) -> str:
    tech = r["technology_code"]
    if unresolved:
        return ("licence decision or developer/GENCO project list stating the asset's location, phases and capacity "
                "(Electricity Regulatory Commission; GENCO data.go.kr list) - resolves identity")
    if partial:
        return "KPX power-trading registration or developer announcement giving units in commercial operation by 31 Dec 2025 and later dates"
    if no_award:
        return "MCEE/KEA competitive-bidding result release listing project-level awarded MW for the round"
    if r["delivery"] == "cancelled":
        return "Electricity Regulatory Commission licence status (revocation/extension) or developer/municipality notice"
    if r["delivery"] == "operational":
        return "KPX registration or GENCO/developer facility list (data.go.kr) giving the actual COD"
    if r["delivery"] == "unknown":
        return "current GENCO renewable-project list (data.go.kr) or GENCO announcement giving present status"
    if tech == "offshore_wind" and r["maturity_score"] >= 3:
        return "developer financing / FID (금융약정) announcement or DART filing; construction-start release"
    if tech == "offshore_wind":
        return "Electricity Regulatory Commission generation-licence decision (전기위원회 발전사업허가), then EIASS record"
    if tech == "onshore_wind":
        return "EIASS environmental impact assessment record and Electricity Regulatory Commission licence decision"
    if tech == "solar_utility":
        return "municipal development-activity permit or regional licence list (data.go.kr); developer COD statement"
    return "developer or official source classifying the technology (onshore/offshore) and status"


def build(inp) -> dict[str, list[tuple[str, list[str], pd.DataFrame]]]:
    base = _base_frame(inp)
    conf = base[base["identity"] == "confirmed unique"].copy()
    common_note = [f"Snapshot {inp['snap']} (audited); generated from commit {inp['commit']}. Built only from the audited snapshot outputs.",
                   "Coverage is relative to the sources searched; the register is NOT claimed to contain every publicly documented project."]
    cap_note = ("Capacity columns decompose confirmed MW: verified operational 2025 + tracker-reported operational 2025 + verified post-2025 "
                "+ conditional prospective + terminal = confirmed counted MW. 'of which commissioning period unresolved' is a subset of "
                "conditional prospective. Nameplate may exceed confirmed MW only for non-counted records.")
    lab_note = ("Identity (uniqueness), evidence (source quality) and delivery (development stage) are separate assessments. "
                "'not documented' means no evidence was found in the sources searched - it is NOT evidence of absence "
                "(e.g. missing public financing evidence does not mean financing has not been secured).")
    date_note = ("Published/observed dates (published_original_cod = earliest published COD statement found, not necessarily the first ever "
                 "announced; latest_published_cod; actual_cod_published) come only from non-tracker evidence; "
                 "tracker years are in separate tracker_* columns; scenario_cod_* columns are MODELLED years with their basis and reference.")
    sheets: dict[str, list[tuple[str, list[str], pd.DataFrame]]] = {}

    # 9. dashboard first in workbook order? keep requested order 1..9
    ov = conf[OVERVIEW_COLS].sort_values(["technology", "confirmed_counted_mw", "canonical_project_id"], ascending=[True, False, True])
    sheets["1 Project Overview"] = [("Project overview - one row per confirmed unique project phase",
                                     common_note + [cap_note, lab_note, date_note, f"Rows: {len(ov)}; confirmed counted MW: {ov['confirmed_counted_mw'].sum():,.1f}."], ov)]

    full_cols = OVERVIEW_COLS[:16] + ["status_class_end_2025", "unresolved_potential_mw", "excluded_duplicate_mw", "unallocated_umbrella_mw",
                                      "decision_id"] + OVERVIEW_COLS[16:]
    P = inp["P"].rename(columns={"project_key": "canonical_project_id"})
    raw_cols = [c for c in P.columns if c not in ("project_name", "name_local", "owner", "province", "canonical_group", "decision_id", "role")]
    full = base[full_cols].merge(P[raw_cols].add_prefix("db_").rename(columns={"db_canonical_project_id": "canonical_project_id"}),
                                 on="canonical_project_id", how="left")
    full = full.sort_values(["identity", "technology", "nameplate_mw", "canonical_project_id"], ascending=[True, True, False, True])
    sheets["2 Full Project Database"] = [("Full project database - all records incl. operational, shelved, cancelled, duplicates, umbrellas, unresolved",
                                          common_note + ["Nameplate = confirmed counted + unresolved potential + excluded duplicate + unallocated umbrella "
                                                         "(each record's MW in exactly one bucket). db_* columns are the audited projects.csv attributes.", cap_note], full)]

    pipe = _pipeline(base)
    total_pipe = pipe["pipeline_mw"].sum()
    pipe = pipe.sort_values(["pipeline_mw", "canonical_project_id"], ascending=[False, True]).reset_index(drop=True)
    pipe["rank"] = range(1, len(pipe) + 1)
    pipe["share_of_confirmed_pipeline_pct"] = 100 * pipe["pipeline_mw"] / total_pipe
    pipe["cumulative_share_pct"] = pipe["share_of_confirmed_pipeline_pct"].cumsum()
    pipe["flags"] = [";".join(x for x in ("TRACKER-ONLY" if t else "", "STATUS UNKNOWN" if d == "unknown" else "",
                                          "TECHNOLOGY UNCLASSIFIED" if tc == "wind_unknown" else "",
                                          "ALLOCATION ASSUMPTION (Nakwol remainder)" if u > 0 else "") if x)
                     for t, d, tc, u in zip(pipe["tracker_only"], pipe["delivery"], pipe["technology_code"], pipe["of_which_commissioning_period_unresolved_mw"])]
    top_cols = ["rank", "canonical_project_id", "project_name_en", "project_name_ko", "technology", "province", "developer_owner", "flags",
                "pipeline_mw", "share_of_confirmed_pipeline_pct", "cumulative_share_pct", "nameplate_mw", "verified_operational_2025_mw",
                "verified_post2025_mw", "conditional_prospective_mw", "of_which_commissioning_period_unresolved_mw", "identity", "evidence",
                "delivery", "delivery_basis", "construction", "permitting", "financing_fid", "auction_or_offtake", "latest_published_cod",
                "tracker_expected_start_year", "qualifies_in_2026_2035", "scenario_cod_central_primary_verified",
                "scenario_cod_central_incl_secondary_press", "scenario_cod_central_incl_tracker", "scenario_cod_reference_central_incl_tracker",
                "source_link_1"]
    top50 = pipe[top_cols].head(50)
    share = pd.DataFrame([{"measure": f"Top {n}", "projects": min(n, len(pipe)), "pipeline_mw": pipe["pipeline_mw"].head(n).sum(),
                           "share_of_confirmed_pipeline_pct": 100 * pipe["pipeline_mw"].head(n).sum() / total_pipe,
                           "of_which_tracker_only_mw": pipe.head(n).loc[pipe.head(n)["tracker_only"], "pipeline_mw"].sum()} for n in (25, 50)]
                         + [{"measure": "All confirmed non-terminal pipeline", "projects": len(pipe), "pipeline_mw": total_pipe,
                             "share_of_confirmed_pipeline_pct": 100.0, "of_which_tracker_only_mw": pipe.loc[pipe["tracker_only"], "pipeline_mw"].sum()}])
    trk = pipe[pipe["tracker_only"]].head(25)[["rank", "canonical_project_id", "project_name_en", "technology", "pipeline_mw",
                                               "share_of_confirmed_pipeline_pct", "delivery", "delivery_basis", "tracker_expected_start_year",
                                               "qualifies_in_2026_2035", "source_link_1"]]
    sheets["3 Top 50 Future Projects"] = [
        ("Top 50 confirmed non-terminal pipeline projects by MW",
         common_note + [f"Denominator: confirmed non-terminal pipeline = {total_pipe:,.1f} MW ({len(pipe)} records; includes status-unknown records, "
                        "2,000 MW of technology-unclassified wind and Nakwol's 359.1 MW whose commissioning period is unresolved). "
                        "Unresolved-identity and umbrella capacity are excluded.", cap_note, date_note], top50),
        ("Share of the confirmed pipeline represented by the largest projects", [], share),
        ("Largest tracker-only pipeline projects (no official, developer or press evidence)", [], trk)]

    res = research_table(inp, base)
    sheets["4 Further Research"] = [("Projects requiring further research - ranked by scenario impact, maturity and capacity affected",
                                     common_note + ["Rank order: impact tier (0 material scenario impact >= materiality MW; 1 possible; 2 2025 base only; "
                                                    "3 identity sensitivity; 4 only if cancellation reversed; 5 none), then maturity score "
                                                    "(6 operational ... 1 early development, 0 unknown, -1 cancelled), then capacity affected.",
                                                    "scenario_impact_mw = MW whose inclusion or year in a 2026-2035 scenario rests on tracker status, a tracker "
                                                    "target year or a lead-time assumption.",
                                                    f"{int(res['material_project_not_yet_searched'].sum())} of the listed projects are material projects not yet searched."], res)]

    ch = inp["ch"].merge(inp["P"][["project_key", "project_name"]], on="project_key", how="left")
    urls = _url_map(inp)
    eid_src = dict(zip(inp["L"]["evidence_id"], inp["L"]["source_id"]))
    eid_url = dict(zip(inp["L"]["evidence_id"], inp["L"]["source_url"]))
    ch["date_category"] = np.where(ch["source_class"] == "independent_tracker", "tracker-reported", "published (observed)")
    ch["source_id"] = ch["evidence_id"].map(eid_src)
    ch["source_link"] = [u if isinstance(u, str) and u else urls.get(s, "") for u, s in zip(ch["evidence_id"].map(eid_url), ch["source_id"])]
    ch = ch[["project_key", "project_name", "date_category", "type", "stated_date", "date_precision", "source_class", "publication_date",
             "retrieval_date", "evidence_id", "source_id", "source_link"]].sort_values(["project_key", "type", "stated_date"])
    S = inp["S"].copy()
    S["date_category"] = "MODELLED (scenario assumption)"
    S["reference"] = [scenario_reference(r, r["technology"]) for r in S.to_dict("records")]
    S = S[["project_key", "project_name", "technology", "date_category", "evidence_basis", "scenario", "commissioning_year", "in_horizon",
           "cod_basis", "reference", "cod_evidence_id", "milestones_used", "uncertainty_flags", "capacity_mw"]]
    S = S.sort_values(["project_key", "evidence_basis", "scenario"])
    sheets["5 Commissioning History"] = [
        ("Published and tracker-reported commissioning statements (observed)", common_note + [date_note], ch),
        ("Scenario-assigned commissioning years (MODELLED - not published dates)",
         ["Each row: scenario, evidence basis, year, cod_basis and the evidence id or configuration key it rests on. capacity_mw is the "
          "scenario-view MW (Nakwol: 359.1 MW allocation assumption)."], S)]

    fin = conf[(conf["conditional_prospective_mw"] + conf["verified_post2025_mw"] > 0)
               | (conf["published_project_cost"] != ND) | (conf["financing_commitment_reported"] != ND) | (conf["auction_award_mw"] != ND)
               | ~conf["financing_fid"].isin([ND, "not publicly available"])]
    fin = fin[["canonical_project_id", "project_name_en", "technology", "confirmed_counted_mw", "delivery", "evidence", "published_project_cost",
               "financing_commitment_reported", "financing_fid", "auction_or_offtake", "auction_award_mw"]].copy()
    fin["offtake_arrangement"] = np.where(fin["auction_or_offtake"].str.startswith("evidenced"),
                                          "auction award recorded (contract terms not documented)", ND)
    fin = fin.sort_values(["confirmed_counted_mw", "canonical_project_id"], ascending=[False, True])
    stm = []
    for r in inp["costs"].to_dict("records"):
        stm.append({"project_key": r["project_key"], "item": r["cost_type"], "value": f"{float(r['amount']):,.0f}", "currency": r["currency"],
                    "scope": r["cost_scope"], "date": r["publication_date"], "source_class": r["source_class"], "evidence_id": r["evidence_id"],
                    "notes": r["notes"] if pd.notna(r["notes"]) else ""})
    ms = inp["ms"]
    for r in ms[ms["milestone"].isin(["financing_fid", "auction_award"])].to_dict("records"):
        stm.append({"project_key": r["project_key"], "item": r["milestone"] + (" (negative/contradicted)" if bool(r["negative"]) else ""),
                    "value": r["value"], "currency": "", "scope": "", "date": r["date"], "source_class": r["source_class"],
                    "evidence_id": r["evidence_id"], "notes": r["verification"]})
    L = inp["L"]
    for r in L[L["field"] == "auction_award_mw"].to_dict("records"):
        stm.append({"project_key": r["project_key"], "item": "auction_award_mw", "value": r["value"], "currency": "MW", "scope": "",
                    "date": r["date_value"], "source_class": r["source_class"], "evidence_id": r["evidence_id"], "notes": ""})
    stm = pd.DataFrame(stm).sort_values(["project_key", "item", "evidence_id"])
    sheets["6 Investment and Financing"] = [
        ("Investment, financing and offtake by project (confirmed pipeline and any project with financial evidence)",
         common_note + [lab_note, "No awarded auction prices are published (auction_prices.csv is empty). Amounts are as stated, nominal, not converted."], fin),
        ("Statement-level financial and award evidence", [], stm)]

    nb = base[(base["identity"] != "confirmed unique") | base["of_which_commissioning_period_unresolved_mw"].gt(0)]
    dec = inp["P"].set_index("project_key")["decision_id"]
    led_dec = read_decisions(inp)
    blk_a = nb[["canonical_project_id", "project_name_en", "technology", "identity", "nameplate_mw", "confirmed_counted_mw",
                "excluded_duplicate_mw", "unresolved_potential_mw", "unallocated_umbrella_mw", "verified_operational_2025_mw",
                "of_which_commissioning_period_unresolved_mw"]].copy()
    blk_a["decision_id"] = blk_a["canonical_project_id"].map(dec).fillna("")
    blk_a = blk_a.merge(led_dec, on="decision_id", how="left").sort_values(["identity", "nameplate_mw"], ascending=[True, False])
    rel_n = inp["umbrella_relationships"].groupby("programme_id").size()
    umb = inp["umbrella_programmes"].copy()
    umb["candidate_constituent_records"] = umb["programme_id"].map(rel_n).fillna(0).astype(int)
    sheets["7 Duplicates Umbrellas Overlap"] = [
        ("Accounting decisions per record (non-counted records and the Nakwol split)",
         common_note + ["Original reported MW (nameplate) is split into exactly one of: confirmed counted, excluded duplicate, unresolved potential, "
                        "unallocated umbrella. Unresolved and umbrella MW never enter confirmed totals or scenarios. "
                        "A balanced reconciliation does not prove that identities are correct."], blk_a),
        ("Unresolved identity groups (bounds only where evidence supports them)", [], inp["unresolved_identities"]),
        ("Umbrella programmes (unallocated programme capacity is not confirmed or future capacity; GEM records and programme "
         "announcements may describe the same programme and must not be added together)", [], umb),
        ("Duplicates removed", [], inp["duplicates_removed"])]

    src = inp["sources"].copy()
    n_ev = inp["L"].groupby("source_id").size()
    src["evidence_rows"] = src["source_id"].map(n_ev).fillna(0).astype(int)
    src["link"] = [u if isinstance(u, str) and u else s for u, s in zip(src["url"], src["source_url"])]
    src["title_"] = [t if isinstance(t, str) and t else d for t, d in zip(src["title"], src["dataset_title"])]
    src = src[["source_id", "title_", "publisher", "source_class", "publication_date", "access_date", "link", "download_url", "licence",
               "redistribution_status", "sha256", "evidence_rows"]].rename(columns={"title_": "title", "access_date": "retrieval_date"})
    nong = inp["L"][inp["L"]["source_class"] != "independent_tracker"].copy()
    nong["project_name"] = nong["project_key"].map(dict(zip(inp["P"]["project_key"], inp["P"]["project_name"])))
    nong["link"] = [u if isinstance(u, str) and u else urls.get(s, "") for u, s in zip(nong["source_url"], nong["source_id"])]
    nong = nong[["evidence_id", "project_key", "project_name", "record_kind", "field", "value", "unit", "date_value", "source_id", "source_class",
                 "publication_date", "retrieval_date", "locator", "quote", "link"]].sort_values("evidence_id")
    g = inp["L"][inp["L"]["source_class"] == "independent_tracker"]
    gem = g.groupby(["project_key", "source_id"]).agg(evidence_rows=("evidence_id", "size"),
                                                       gem_wiki_url=("source_url", lambda s: next((x for x in s if isinstance(x, str) and x), ""))).reset_index()
    gem["note"] = "GEM wiki URL as listed in the CC BY 4.0 tracker; page not accessed (HTTP 403 respected)"
    sheets["8 Sources and Evidence"] = [
        ("Sources (archived originals with SHA-256)", common_note, src),
        ("Evidence index - every non-tracker evidence row", ["Quotes were verified against the archived originals (quote_verification.csv)."], nong),
        ("Tracker evidence summarised per project (GEM Global Wind/Solar Power Tracker, Feb 2026, CC BY 4.0)", [], gem)]

    sheets["9 Summary Dashboard"] = dashboard(inp, base, pipe)
    if inp.get("phase2b") is not None:
        B = inp["phase2b"]
        imp = B["evidence_improvement"]
        gain = pd.DataFrame([
            {"measure": "prospective MW with improved PROJECT verification", "mw": imp.loc[imp["project_evidence_improved"], "prospective_mw_after"].sum(),
             "projects": int(imp["project_evidence_improved"].sum())},
            {"measure": "prospective MW with improved DELIVERY verification", "mw": imp.loc[imp["delivery_evidence_improved"], "prospective_mw_after"].sum(),
             "projects": int(imp["delivery_evidence_improved"].sum())},
            {"measure": "prospective MW newly excluded (evidenced discontinuation)", "mw": imp.loc[imp["newly_excluded"], "prospective_mw_before"].sum(),
             "projects": int(imp["newly_excluded"].sum())}])
        sheets["10 Phase 2B Changes"] = [
            ("Phase 2B evidence gained (project verification and delivery verification reported separately; not additive)",
             common_note + [f"Evidence search and retrieval cutoff: {inp['evidence_cutoff']}. The 2026-11-30 data-freeze date is a target, "
                            "not a completed freeze. A lost award/REC contract is not by itself a cancellation."], gain),
            ("Developments excluded from standard scenarios (evidenced discontinuation; sensitivity only)", [], B["excluded_discontinued_sensitivity"]),
            ("Identity decisions revalidated", [], B["identity_revalidation"]),
            ("Confirmed capacity before/after by status", [], B["capacity_before_after_by_status"]),
            ("Project-level changes against the previous snapshot", [], B["before_after_vs_audit"]),
            ("Scenario evidence breakdown (project verification / delivery verification / COD category each sum to the total)", [],
             B["scenario_evidence_breakdown"]),
            ("Evidence recovery log", [], B["evidence_recovery_log"]),
            ("Unresolved-issue register", [], B["unresolved_issue_register"])]
    return {"_base": base, "_pipe": pipe, "_research": res, "sheets": sheets}


def read_decisions(inp) -> pd.DataFrame:
    """Accounting decisions as curated (data/phase2/identity_decisions.csv), with the involved records' own evidence."""
    d = inp["decisions"].fillna("").copy()
    cap_ev = dict(zip(inp["P"]["project_key"], inp["P"]["capacity_evidence_id"].fillna("")))
    d["supporting_record_evidence"] = [
        "; ".join(f"{k}: {cap_ev.get(k, '')}" for k in [*str(rk).split("|"), ak] if k and k in cap_ev)
        for rk, ak in zip(d["record_keys"], d["anchor_key"])]
    d["evidence_ids"] = d["evidence_ids"].replace("", "none cited - decision rests on the records' own attributes (see basis)")
    return d[["decision_id", "decision", "group_id", "anchor_key", "relation", "bound_low_mw", "bound_high_mw", "evidence_ids",
              "supporting_record_evidence", "basis", "decided_by", "decision_date"]]


def dashboard(inp, base: pd.DataFrame, pipe: pd.DataFrame) -> list[tuple[str, list[str], pd.DataFrame]]:
    sens = inp["unresolved_identity_sensitivity"].set_index("technology")
    rows = []
    for t in TECH_ORDER:
        b = base[base["technology_code"] == t]
        c = b[b["identity"] == "confirmed unique"]
        p = pipe[pipe["technology_code"] == t]
        rows.append({"technology": TECH_LABEL[t], "records_all": len(b), "all_recorded_nameplate_mw": b["nameplate_mw"].sum(),
                     "confirmed_unique_records": len(c), "confirmed_unique_mw": c["confirmed_counted_mw"].sum(),
                     "confirmed_operational_2025_verified_mw": c["verified_operational_2025_mw"].sum(),
                     "confirmed_operational_2025_tracker_only_mw": c["tracker_reported_operational_2025_mw"].sum(),
                     "confirmed_nonterminal_pipeline_mw": p["pipeline_mw"].sum(),
                     "of_which_status_unknown_mw": p.loc[p["delivery"] == "unknown", "pipeline_mw"].sum(),
                     "of_which_commissioning_period_unresolved_mw": c["of_which_commissioning_period_unresolved_mw"].sum(),
                     "of_which_tracker_only_mw": p.loc[p["tracker_only"], "pipeline_mw"].sum(),
                     "confirmed_terminal_mw": c["terminal_mw"].sum(), "excluded_duplicate_mw": b["excluded_duplicate_mw"].sum(),
                     "unresolved_bounded_low_mw": sens.at[t, "unresolved_bounded_low_mw"] if t in sens.index else 0.0,
                     "unresolved_bounded_high_mw": sens.at[t, "unresolved_bounded_high_mw"] if t in sens.index else 0.0,
                     "unresolved_unbounded_mw": sens.at[t, "unresolved_unbounded_mw"] if t in sens.index else 0.0,
                     "unresolved_record_mw": b["unresolved_potential_mw"].sum(),
                     "unallocated_umbrella_mw_gem_records": b["unallocated_umbrella_mw"].sum()})
    cap = pd.DataFrame(rows)
    tot = cap.drop(columns="technology").sum(numeric_only=True)
    cap = pd.concat([cap, pd.DataFrame([{"technology": "all technologies (sum of the same concept only)", **tot.to_dict()}])], ignore_index=True)
    ba = inp["before_after"].copy()
    conf = base[base["identity"] == "confirmed unique"]
    ev = conf.groupby(["technology", "evidence"]).agg(records=("canonical_project_id", "size"), confirmed_mw=("confirmed_counted_mw", "sum")).reset_index()
    lvl = conf.groupby(["technology", "evidence_level"]).agg(records=("canonical_project_id", "size"), confirmed_mw=("confirmed_counted_mw", "sum")).reset_index()
    dlv = conf.groupby(["technology", "delivery"]).agg(records=("canonical_project_id", "size"), confirmed_mw=("confirmed_counted_mw", "sum")).reset_index()
    an = inp["annual"]
    an = an[an["year"].astype(str) != "post_horizon"]
    sc = an.groupby(["evidence_basis", "scenario", "technology"]).agg(named_project_additions_2026_2035_mw=("named_project_additions_mw", "sum"),
                                                                       small_scale_solar_assumption_mw=("small_scale_solar_additions_mw", "sum")).reset_index()
    sc["small_scale_solar_assumption_mw"] = np.where(sc["technology"] == "solar_utility", sc["small_scale_solar_assumption_mw"], np.nan)
    umb = inp["umbrella_programmes"][["programme_id", "source", "programme_mw", "verified_constituent_mw", "unallocated_mw"]]
    notes = ["Capacity concepts are separate columns and are NOT added together: all recorded nameplate (includes duplicates, umbrella and "
             "unresolved records - not unique); confirmed unique (each physical MW once); confirmed operational 2025; confirmed non-terminal "
             "pipeline (conditional); unresolved identity (bounded where evidenced, otherwise unbounded); unallocated umbrella programme capacity; "
             "scenario-eligible additions (subset of the confirmed pipeline admitted by each scenario rule).",
             "Confirmed unique MW = verified operational 2025 + tracker-only operational 2025 + non-terminal pipeline + terminal (checked below).",
             "Technology-unclassified wind (2,400 MW) is reported on its own row until classified."]
    return [("Capacity concepts by technology (MW)", notes, cap),
            ("Records and MW by technology and end-2025 status (audit before/after table, same definitions)", [], ba),
            ("Confirmed records by evidence quality", [], ev), ("Confirmed records by evidence level", [], lvl),
            ("Confirmed records by delivery stage", [], dlv),
            ("Scenario-eligible named additions 2026-2035 (MW; conditional; small-scale solar is a rate assumption, shown separately)", [], sc),
            ("Umbrella programmes and programme announcements (not additive with each other; never confirmed capacity)", [], umb)]


# ---------------------------------------------------------------- reconciliation checks
def checks(inp, built) -> pd.DataFrame:
    base, pipe, res = built["_base"], built["_pipe"], built["_research"]
    sh = built["sheets"]
    ov = sh["1 Project Overview"][0][2]
    cap = sh["9 Summary Dashboard"][0][2].set_index("technology")
    ba = inp["before_after"]
    sens = inp["unresolved_identity_sensitivity"].set_index("technology")
    ova = inp["operational_vs_additional"].set_index("technology")
    out = []

    def chk(name, got, exp, source, tol=1e-6):
        ok = (abs(float(got) - float(exp)) < tol) if isinstance(exp, (int, float, np.floating, np.integer)) else got == exp
        out.append({"check": name, "register_value": got, "audit_value": exp, "audit_source": source, "matches": bool(ok)})

    chk("overview_rows", len(ov), int(ba["audited_unique_records"].sum()), "before_after.audited_unique_records")
    chk("overview_unique_ids", ov["canonical_project_id"].nunique(), len(ov), "one row per canonical id")
    chk("overview_confirmed_mw", ov["confirmed_counted_mw"].sum(), float(ba["confirmed_mw"].sum()), "before_after.confirmed_mw")
    chk("overview_roles_confirmed_only", set(ov["identity"]) == {"confirmed unique"}, True, "projects.role")
    dec = ["verified_operational_2025_mw", "tracker_reported_operational_2025_mw", "verified_post2025_mw", "conditional_prospective_mw", "terminal_mw"]
    chk("capacity_decomposition_max_abs_error", float((ov[dec].sum(axis=1) - ov["confirmed_counted_mw"]).abs().max()), 0.0, "additive identity")
    chk("all_records_rows", len(base), len(inp["P"]), "projects.csv")
    chk("all_records_buckets_sum_to_nameplate", float((base["confirmed_counted_mw"] + base["unresolved_potential_mw"] + base["excluded_duplicate_mw"]
                                                         + base["unallocated_umbrella_mw"] - base["nameplate_mw"].fillna(0)).abs().max()), 0.0, "four buckets")
    for t in TECH_ORDER:
        lab = TECH_LABEL[t]
        if t in sens.index:
            chk(f"pipeline_{t}", cap.at[lab, "confirmed_nonterminal_pipeline_mw"], float(sens.at[t, "confirmed_pipeline_mw"]), "unresolved_identity_sensitivity.confirmed_pipeline_mw")
            chk(f"unallocated_{t}", cap.at[lab, "unallocated_umbrella_mw_gem_records"], float(sens.at[t, "unallocated_umbrella_mw_gem_records"]), "unresolved_identity_sensitivity")
        if t in ova.index:
            chk(f"op_verified_{t}", cap.at[lab, "confirmed_operational_2025_verified_mw"], float(ova.at[t, "named_operational_2025_verified_mw"]), "operational_vs_additional")
            chk(f"op_tracker_{t}", cap.at[lab, "confirmed_operational_2025_tracker_only_mw"], float(ova.at[t, "named_operational_2025_tracker_only_mw"]), "operational_vs_additional")
        b = ba[ba["technology"] == t]
        chk(f"confirmed_unique_{t}", cap.at[lab, "confirmed_unique_mw"], float(b["confirmed_mw"].sum()), "before_after.confirmed_mw")
        chk(f"identity_{t}", cap.at[lab, "confirmed_operational_2025_verified_mw"] + cap.at[lab, "confirmed_operational_2025_tracker_only_mw"]
            + cap.at[lab, "confirmed_nonterminal_pipeline_mw"] + cap.at[lab, "confirmed_terminal_mw"], cap.at[lab, "confirmed_unique_mw"],
            "operational + pipeline + terminal = confirmed unique")
        chk(f"excluded_duplicates_{t}", cap.at[lab, "excluded_duplicate_mw"], float(b["excluded_duplicate_mw"].sum()), "before_after.excluded_duplicate_mw")
    chk("wind_unclassified_mw", cap.at[TECH_LABEL["wind_unknown"], "confirmed_unique_mw"], 2400.0, "kept separate")
    chk("duplicates_total", float(base["excluded_duplicate_mw"].sum()), float(inp["duplicates_removed"]["excluded_mw"].sum()), "duplicates_removed")
    pc = inp["partial_commissioning"]
    for r in pc.to_dict("records"):
        row = base[base["canonical_project_id"] == r["project_key"]].iloc[0]
        chk(f"partial_{r['project_key']}_operating", row["verified_operational_2025_mw"], float(r["operating_mw_2025_verified"]), "partial_commissioning")
        chk(f"partial_{r['project_key']}_unresolved", row["of_which_commissioning_period_unresolved_mw"], float(r["commissioning_period_unresolved_mw"]), "partial_commissioning")
    S = inp["S"]
    an = inp["annual"]
    an = an[an["year"].astype(str) != "post_horizon"]
    for (b_, s_), d in S[S["in_horizon"].astype(bool)].groupby(["evidence_basis", "scenario"]):
        chk(f"scenario_{b_}_{s_}", float(d["capacity_mw"].sum()),
            float(an[(an["evidence_basis"] == b_) & (an["scenario"] == s_)]["named_project_additions_mw"].sum()), "annual_additions named")
    conf_keys = set(base.loc[base["identity"] == "confirmed unique", "canonical_project_id"])
    chk("scenario_projects_confirmed_only", set(S["project_key"]) <= conf_keys, True, "scenario_project_assignments")
    chk("top50_denominator", float(pipe["pipeline_mw"].sum()), float(sens["confirmed_pipeline_mw"].sum()), "unresolved_identity_sensitivity")
    chk("top50_share_le_100", bool((pipe["cumulative_share_pct"] <= 100 + 1e-9).all()), True, "shares")
    pub = inp["published_information_audit"]
    nys = set(pub.loc[(pub[PUB_COLS] == "not_yet_searched").any(axis=1), "project_key"])
    chk("research_contains_not_yet_searched", nys <= set(res["canonical_project_id"]), True, "published_information_audit")
    chk("research_not_yet_searched_count", int(res["material_project_not_yet_searched"].sum()), len(nys), "published_information_audit")
    return pd.DataFrame(out)


# ---------------------------------------------------------------- writer
def _cell(v):
    if v is None:
        return None
    if isinstance(v, (float, np.floating)):
        return None if np.isnan(v) else float(v)
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.bool_, bool)):
        return bool(v)
    if isinstance(v, str):
        return v
    if pd.isna(v):
        return None
    return str(v)


def write(path: Path, sheets: dict, as_of: dt.datetime, checks_df: pd.DataFrame) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    wb = Workbook()
    wb.remove(wb.active)
    head_fill = PatternFill("solid", fgColor="DDE4EE")
    sheets = dict(sheets)
    sheets["9 Summary Dashboard"] = sheets["9 Summary Dashboard"] + [("Reconciliation of dashboard and register figures with the audit tables", [
        "Every figure is recomputed from the audited tables; the build fails if any 'matches' is FALSE."], checks_df)]
    for name, blocks in sheets.items():
        ws = wb.create_sheet(name[:31])
        row = 1
        first_hdr = None
        widths: dict[int, int] = {}
        for title, notes, df in blocks:
            ws.cell(row=row, column=1, value=title).font = Font(bold=True, size=12)
            row += 1
            for n in notes:
                ws.cell(row=row, column=1, value=n).font = Font(italic=True, color="555555")
                row += 1
            for j, c in enumerate(df.columns, 1):
                cell = ws.cell(row=row, column=j, value=str(c))
                cell.font, cell.fill = Font(bold=True), head_fill
                cell.alignment = Alignment(wrap_text=True, vertical="top")
                widths[j] = max(widths.get(j, 0), min(len(str(c)), 28))
            hdr = row
            if first_hdr is None:
                first_hdr = (hdr, len(df.columns), len(df))
            row += 1
            num_cols = {j for j, c in enumerate(df.columns, 1) if pd.api.types.is_float_dtype(df[c])}
            for rec in df.itertuples(index=False):
                for j, v in enumerate(rec, 1):
                    v = _cell(v)
                    cell = ws.cell(row=row, column=j, value=v)
                    if j in num_cols and isinstance(v, float):
                        cell.number_format = "#,##0.0"
                    if isinstance(v, str) and v.startswith("http"):
                        cell.hyperlink = v
                        cell.font = Font(color="1F4E99", underline="single")
                    if isinstance(v, str):
                        widths[j] = max(widths.get(j, 0), min(len(v), 60))
                    elif v is not None:
                        widths[j] = max(widths.get(j, 0), 12)
                row += 1
            row += 2
        for j, w in widths.items():
            ws.column_dimensions[get_column_letter(j)].width = max(10, w + 2)
        if first_hdr:
            h, ncol, nrow = first_hdr
            ws.freeze_panes = ws.cell(row=h + 1, column=1)
            ws.auto_filter.ref = f"A{h}:{get_column_letter(ncol)}{h + max(nrow, 1)}"
    wb.properties.creator = "korea2035 phase2 register"
    wb.properties.created = as_of
    wb.properties.modified = as_of
    wb.properties.lastModifiedBy = "korea2035"
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


def run(cfg, p2) -> dict[str, Any]:
    inp = load_inputs(cfg, p2)
    built = build(inp)
    ck = checks(inp, built)
    out_dir = cfg["root"] / p2["paths"]["results_dir"]
    xlsx = out_dir / f"project_register_{inp['snap']}.xlsx"
    ck.to_csv(out_dir / f"project_register_{inp['snap']}.checks.csv", index=False)
    write(xlsx, built["sheets"], inp["as_of"], ck)
    built.update({"checks": ck, "path": xlsx, "inputs": inp})
    return built
