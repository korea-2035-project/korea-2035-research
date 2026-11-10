"""Project database built from the evidence ledger.

Rules (approved plan + corrections):
* One row per project *phase*; ``parent_project_id`` groups phases (the parent has no capacity).
* Matching across sources is deterministic and conservative: a GENCO record is merged into a
  GEM phase only on a unique, strict match (technology, name similarity, capacity within 10%), or
  by an explicit crosswalk decision. Ambiguous candidates go to ``dedup_review_queue`` and are
  never auto-merged.
* Milestones are independent: each needs its own evidence; none implies another (an auction award
  does not imply permits, grid access or FID). Independent-tracker (GEM) statuses never create
  milestones; they give a stage *floor* at evidence level 'discovered'.
* Status precedence is by evidence date (a later cancellation overrides an earlier award).
* Missing information stays missing (``not found`` / ``not publicly available``); financing that
  is not disclosed is ``unknown``, never "not financed".
"""
from __future__ import annotations

import difflib
import re
from typing import Any

import numpy as np
import pandas as pd

from .common import MILESTONES, norm_name, p2path, read_csv

VERIFYING = {"primary_official", "developer"}
SECONDARY = {"secondary_press", "academic"}
STAGE_OF_MILESTONE = {"licence": 1, "eia": 2, "construction_plan_approval": 3, "auction_award": 3,
                      "grid_connection": 2, "financing_fid": 4, "construction_start": 5, "cod": 6}
NEGATIVE_VALUES = {"failed", "contradicted", "withdrawn", "revoked", "terminated", "rejected"}
TERMINAL_VALUES = {"cancelled", "shelved", "retired", "withdrawn", "revoked",
                   # Phase 2B: explicit project discontinuation (development status / developer withdrawal)
                   "discontinued_reported", "abandoned", "licence_returned"}
# statuses that neither establish nor clear a terminal state (informational; partner exits, pauses, delays)
NEUTRAL_STATUS_VALUES = {"partner_withdrawn", "stalled", "paused_reported", "delayed", "suspended_reported",
                         "continuation_under_review"}
# evidence fields that carry project-level status (award/offtake invalidation is NOT a status: it is a
# negative auction_award milestone and never terminal by itself)
STATUS_FIELDS = ("project_status", "development_status", "developer_withdrawal")
# later dated non-tracker statements of the current development stage cap the tracker stage floor
STAGE_CAP_VALUES = {"early_development": 1, "permitting": 2}
NON_PROJECT_PREFIXES = ("ROUND:", "POLICY:", "REG:", "CONSTRAINT:", "EXCLUDED:", "GROUP:")
CROSSWALK_COLUMNS = ["source_key", "project_key", "decision", "basis", "decided_by", "decision_date"]


def _date_key(d: Any) -> str:
    if d is None or (not isinstance(d, str) and pd.isna(d)):
        return ""
    s = str(d)
    return s if s not in ("nan", "<NA>", "None") else ""


# ---------------------------------------------------------------- matching / dedup
def _gem_names(gem: pd.DataFrame) -> dict[str, list[str]]:
    out = {}
    for r in gem.to_dict("records"):
        names = [r.get("Project Name"), r.get("Project Name in Local Language / Script")]
        names += str(r.get("Other Name(s)") or "").split(",")
        out[r["GEM phase ID"]] = [n for n in (norm_name(x) for x in names if x and str(x) != "nan") if n]
    return out


def match_genco(gem: pd.DataFrame, genco: pd.DataFrame, crosswalk: pd.DataFrame) -> tuple[dict[str, str], pd.DataFrame]:
    """Return ({genco_key: project_key}, review_queue)."""
    mapping, queue = {}, []
    cw = {r["source_key"]: r for r in crosswalk.fillna("").to_dict("records")}
    names = _gem_names(gem) if len(gem) else {}
    for r in genco.to_dict("records"):
        gkey = f"GENCO:{r['source_id']}:row{int(r['_row']) + 1}"
        if gkey in cw:      # curated decision takes precedence (applied in apply_crosswalk)
            continue
        n = norm_name(r["name"])
        cands = []
        if len(gem):
            for g in gem[gem["technology"] == r["technology"]].to_dict("records"):
                sim = max((difflib.SequenceMatcher(None, n, x).ratio() for x in names[g["GEM phase ID"]]), default=0)
                contain = any(n and x and (n in x or x in n) for x in names[g["GEM phase ID"]])
                cap_ok = pd.notna(g["Capacity (MW)"]) and pd.notna(r["capacity_mw"]) and \
                    abs(g["Capacity (MW)"] - r["capacity_mw"]) <= 0.10 * max(g["Capacity (MW)"], r["capacity_mw"])
                if (sim >= 0.75 or contain) and cap_ok:
                    cands.append((g["GEM phase ID"], round(sim, 3), "strict"))
                elif sim >= 0.6 or contain:
                    cands.append((g["GEM phase ID"], round(sim, 3), "weak"))
        strict = [c for c in cands if c[2] == "strict"]
        if len(strict) == 1 and not [c for c in cands if c[2] == "weak" and c[1] >= strict[0][1]]:
            mapping[gkey] = strict[0][0]
        elif cands:
            queue.append({"source_key": gkey, "source_name": r["name"], "technology": r["technology"],
                          "capacity_mw": r["capacity_mw"], "candidates": "; ".join(f"{c[0]} ({c[2]}, sim {c[1]})" for c in cands),
                          "action": "not merged; resolve via data/phase2/crosswalk.csv"})
    return mapping, pd.DataFrame(queue, columns=["source_key", "source_name", "technology", "capacity_mw",
                                                 "candidates", "action"])


# ---------------------------------------------------------------- core build
def _pick(ev: pd.DataFrame, field: str) -> tuple[Any, str]:
    """Value of an attribute: verifying sources first, then secondary, then tracker; latest date wins."""
    d = ev[ev["field"] == field]
    if d.empty:
        return np.nan, ""
    rank = d["source_class"].map(lambda c: 0 if c in VERIFYING else (1 if c in SECONDARY else 2))
    d = d.assign(_r=rank, _d=d["date_value"].map(_date_key)).sort_values(["_r", "_d"], ascending=[True, False])
    return d.iloc[0]["value"], d.iloc[0]["evidence_id"]


CAPACITY_RENAME = {"match_equity_share": "genco_equity_mw", "match_phase_component": "component_capacity_mw",
                   "match_project_total": "project_total_capacity_mw"}


def apply_crosswalk(ev: pd.DataFrame, crosswalk: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Apply curated matching decisions. A target may list several phase keys separated by '|'
    (e.g. a GENCO record describing a whole project that GEM splits into phases); evidence rows
    are then attached to each phase and their stated capacity is renamed so it is never read as
    the phase capacity. ``exclude_portfolio`` removes nationwide portfolios of small installations
    from the named database (they belong to the small-scale cohort)."""
    cw = crosswalk.fillna("")
    dups = cw[cw["decision"] == "no_match_possible_duplicate"]
    parts = [ev]
    for r in cw.to_dict("records"):
        sel = ev["project_key"] == r["source_key"]
        if not sel.any():
            continue
        dec = r["decision"]
        if dec == "exclude_portfolio":
            ev.loc[sel, "project_key"] = "EXCLUDED:" + r["source_key"]
            continue
        if not dec.startswith("match"):
            continue
        targets = [t for t in r["project_key"].split("|") if t]
        block = ev[sel].copy()
        ev.loc[sel, "project_key"] = "EXCLUDED:remapped:" + r["source_key"]
        for t in targets:
            b = block.copy()
            b["project_key"] = t
            if len(targets) > 1:
                b["evidence_id"] = b["evidence_id"] + "@" + t
            if dec in CAPACITY_RENAME:
                b.loc[b["field"] == "capacity_mw", "field"] = CAPACITY_RENAME[dec]
            b["notes"] = (b["notes"].fillna("") + f" [crosswalk {dec}: {r['basis']}]").str.strip()
            parts.append(b)
    out = pd.concat(parts, ignore_index=True)
    out = out[~out["project_key"].astype(str).str.startswith("EXCLUDED:remapped:")]
    return out.reset_index(drop=True), dups


def build(cfg, p2, led: dict[str, Any]) -> dict[str, pd.DataFrame]:
    ev = led["ledger"].copy()
    gem, genco = led["gem"], led["genco"]
    crosswalk = read_csv(p2path(cfg, p2, "crosswalk"), CROSSWALK_COLUMNS)
    mapping, queue = match_genco(gem, genco, crosswalk)
    ev["project_key"] = ev["project_key"].map(lambda k: mapping.get(k, k) if isinstance(k, str) else k)
    ev, possible_dups = apply_crosswalk(ev, crosswalk)
    proj_ev = ev[ev["project_key"].notna() &
                 ~ev["project_key"].astype(str).str.startswith(NON_PROJECT_PREFIXES)]

    freeze = p2["snapshot"]["data_freeze_date"]
    rows, ms_rows, ch_rows, cap_rows = [], [], [], []
    for key, d in proj_ev.groupby("project_key", sort=True):
        name_en = d[(d["field"] == "project_name") & (d["source_class"] == "independent_tracker")]["value"]
        phase = d[(d["field"] == "phase_name") & (d["source_class"] == "independent_tracker")]["value"]
        name_en = (name_en.iloc[0] + (f" [phase {phase.iloc[0]}]" if len(phase) else "")) if len(name_en) else np.nan
        loc = d[d["field"].isin(["local_name"]) | ((d["field"] == "project_name") & (d["source_class"] != "independent_tracker"))]
        name_ko = loc["value"].iloc[0] if len(loc) else np.nan
        name = name_en if isinstance(name_en, str) else name_ko
        tech, _ = _pick(d, "technology")
        foundation, _ = _pick(d, "foundation")
        cap, cap_eid = _pick(d, "capacity_mw")
        owner, _ = _pick(d, "owner")
        prov, _ = _pick(d, "province")
        gem_loc, _ = _pick(d, "gem_location_id")
        classes = set(d["source_class"].dropna())
        # capacity history (every stated capacity with its date)
        for c in d[d["field"] == "capacity_mw"].to_dict("records"):
            cap_rows.append({"project_key": key, "capacity_mw": c["value"], "as_of": c["date_value"],
                             "source_class": c["source_class"], "evidence_id": c["evidence_id"]})
        # milestones: independent, each with own evidence
        m = d[(d["record_kind"] == "milestone") & d["field"].isin(MILESTONES)]
        for r in m.to_dict("records"):
            strength = "verified" if r["source_class"] in VERIFYING else (
                "secondary_only" if r["source_class"] in SECONDARY else "tracker_only")
            ms_rows.append({"project_key": key, "milestone": r["field"], "value": r["value"],
                            "date": r["date_value"], "date_precision": r["date_precision"],
                            "verification": strength, "source_class": r["source_class"],
                            "publication_date": r["publication_date"], "evidence_id": r["evidence_id"],
                            "negative": str(r["value"]).lower() in NEGATIVE_VALUES})
        # commissioning statements
        for r in d[d["record_kind"].isin(["commissioning"]) | ((d["record_kind"] == "milestone") & (d["field"] == "cod"))].to_dict("records"):
            typ = {"gem_start_year_actual": "actual_cod", "gem_start_year_expected": "announced_or_expected_cod",
                   "cod": "actual_cod"}.get(r["field"], r["field"])
            ch_rows.append({"project_key": key, "type": typ, "stated_date": r["date_value"] or r["value"],
                            "date_precision": r["date_precision"], "source_class": r["source_class"],
                            "publication_date": r["publication_date"], "retrieval_date": r["retrieval_date"],
                            "evidence_id": r["evidence_id"]})
        # statuses (non-tracker terminal statements and GEM status)
        st = d[d["record_kind"] == "status"]
        gem_status = st.loc[st["field"] == "gem_status", "value"]
        gem_status = gem_status.iloc[0] if len(gem_status) else np.nan
        gem_asof = st.loc[st["field"] == "gem_status", "date_value"]
        genco_asof = st.loc[st["field"] == "genco_listed_status_as_of", "date_value"]
        off_status = st[st["field"].isin(STATUS_FIELDS) & st["source_class"].isin(VERIFYING | SECONDARY)]
        stage_caps = st[(st["field"] == "development_stage_reported") & st["source_class"].isin(VERIFYING | SECONDARY)]
        gsa = pd.to_numeric(d.loc[d["field"] == "gem_start_year_actual", "value"], errors="coerce")
        gse = pd.to_numeric(d.loc[d["field"] == "gem_start_year_expected", "value"], errors="coerce")
        rows.append({"project_key": key, "project_name": name, "name_local": name_ko, "technology": tech,
                     "foundation": foundation,
                     "capacity_mw": pd.to_numeric(cap, errors="coerce"), "capacity_evidence_id": cap_eid,
                     "owner": owner, "province": prov, "parent_project_id": gem_loc if isinstance(gem_loc, str) else key,
                     "gem_status": gem_status, "gem_status_as_of": gem_asof.iloc[0] if len(gem_asof) else np.nan,
                     "genco_reference_date": genco_asof.max() if len(genco_asof) else np.nan,
                     "official_status_statements": "; ".join(f"{r['value']} ({r['date_value']}, {r['evidence_id']})"
                                                             for r in off_status.to_dict("records")),
                     "_off_status": off_status[["value", "date_value", "evidence_id", "source_class", "field"]].to_dict("records"),
                     "_stage_caps": stage_caps[["value", "date_value", "evidence_id"]].to_dict("records"),
                     "tracker_start_year": gsa.iloc[0] if len(gsa) else np.nan,
                     "tracker_expected_year": gse.iloc[0] if len(gse) else np.nan,
                     "source_classes": ";".join(sorted(classes)), "n_evidence": len(d)})
    projects = pd.DataFrame(rows)
    milestones = pd.DataFrame(ms_rows, columns=["project_key", "milestone", "value", "date", "date_precision",
                                                "verification", "source_class", "publication_date", "evidence_id", "negative"])
    commissioning = pd.DataFrame(ch_rows, columns=["project_key", "type", "stated_date", "date_precision", "source_class",
                                                   "publication_date", "retrieval_date", "evidence_id"])
    capacity_history = pd.DataFrame(cap_rows, columns=["project_key", "capacity_mw", "as_of", "source_class", "evidence_id"])
    projects = classify(p2, projects, milestones, freeze)
    commissioning = commissioning.merge(projects[["project_key", "status_summary"]], on="project_key", how="left")
    return {"projects": projects, "milestones": milestones, "commissioning_history": commissioning,
            "capacity_history": capacity_history, "dedup_review_queue": queue, "possible_duplicates": possible_dups,
            "ledger_resolved": ev,
            "costs": _costs(ev), "auction_prices": _auction_prices(ev)}


# ---------------------------------------------------------------- stage / evidence level / status
def classify(p2, projects: pd.DataFrame, milestones: pd.DataFrame, freeze: str) -> pd.DataFrame:
    if projects.empty:
        return projects
    gmap = p2["gem_status_map"]
    out = []
    for r in projects.to_dict("records"):
        key = r["project_key"]
        ms = milestones[(milestones["project_key"] == key)]
        pos = ms[~ms["negative"].astype(bool) & ms["verification"].isin(["verified", "secondary_only"])]
        neg = ms[ms["negative"].astype(bool)]
        # a positive milestone is superseded by a negative record for the same milestone dated on/after it
        if len(neg):
            last_neg = neg.groupby("milestone")["date"].agg(lambda d: max(_date_key(x) for x in d))
            keep = [not (m in last_neg.index and last_neg[m] >= _date_key(dt)) for m, dt in zip(pos["milestone"], pos["date"])]
            pos = pos[keep]
        stage_v = max((STAGE_OF_MILESTONE[m] for m in pos["milestone"]), default=0)
        verified_only = pos[pos["verification"] == "verified"]
        stage_strict = max((STAGE_OF_MILESTONE[m] for m in verified_only["milestone"]), default=0)
        g = gmap.get(str(r["gem_status"]), {})
        stage_floor = g.get("stage", 0)
        terminal = g.get("terminal", "")
        # official/secondary terminal statements override if dated after the latest positive milestone
        last_pos = max((_date_key(x) for x in pos["date"]), default="")
        off_terminal, run = "", []  # run: terminal statements since the last clearing statement
        for s in sorted(r["_off_status"], key=lambda x: _date_key(x["date_value"])):
            v = str(s["value"]).lower()
            if v in NEUTRAL_STATUS_VALUES:
                continue
            if v in TERMINAL_VALUES and _date_key(s["date_value"]) >= last_pos:
                off_terminal = v
                run.append(s)
            elif v not in TERMINAL_VALUES and _date_key(s["date_value"]) >= last_pos:
                off_terminal, run = "", []
        # basis = strongest source class among the terminal statements in force (official > developer > press)
        rank = {"primary_official": 0, "developer": 1, "secondary_press": 2, "academic": 3}
        best = min(run, key=lambda x: rank.get(str(x.get("source_class", "")), 9)) if off_terminal and run else None
        term_basis = str(best.get("source_class", "")) if best else ""
        term_eid = str(best.get("evidence_id", "")) if best else ""
        # dated non-tracker stage statements made after the tracker status date cap the tracker floor
        cap_eid = ""
        gem_key = _date_key(r.get("gem_status_as_of") or "")
        for c in sorted(r.get("_stage_caps", []), key=lambda x: _date_key(x["date_value"])):
            cap = STAGE_CAP_VALUES.get(str(c["value"]).lower())
            if cap is not None and _date_key(c["date_value"]) >= gem_key and stage_floor and stage_floor > cap:
                stage_floor, cap_eid = cap, str(c["evidence_id"])
        cod = pos[pos["milestone"] == "cod"]
        cod_date = max((_date_key(x) for x in cod["date"]), default="")
        operational_verified = bool(cod_date) and cod_date[:4] <= "2025"
        if cod_date and not ms[(ms["milestone"] == "cod") & (ms["verification"] == "verified")].empty:
            level = "cod_documented"
        elif not verified_only.empty:
            level = "milestone_verified"
        elif "primary_official" in r["source_classes"] or "developer" in r["source_classes"]:
            level = "existence_verified"
        else:
            level = "discovered"
        if off_terminal:
            status = f"terminal:{off_terminal}"
        elif operational_verified:
            status = "operational_verified"
        elif stage_v:
            status = f"stage_{stage_v}_evidenced"
        elif isinstance(r.get("genco_reference_date"), str) and r["genco_reference_date"]:
            status = f"unknown_since_{r['genco_reference_date']}"
        elif terminal:
            status = f"tracker_reports_{terminal}"
        elif stage_floor:
            status = f"tracker_stage_{stage_floor}"
        else:
            status = "unknown"
        out.append({**r, "verified_cod_year": int(cod_date[:4]) if cod_date else np.nan,
                    "stage_evidenced": stage_v or np.nan, "stage_verified_primary": stage_strict or np.nan,
                    "stage_tracker_floor": stage_floor or np.nan, "tracker_terminal": terminal or np.nan,
                    "terminal_state": off_terminal or np.nan, "terminal_basis": term_basis or np.nan,
                    "terminal_evidence_id": term_eid or np.nan, "tracker_floor_capped_by": cap_eid or np.nan,
                    "operational_by_2025_verified": operational_verified,
                    "operational_by_2025_tracker": str(r["gem_status"]) == "operating",
                    "evidence_level": level, "status_summary": status,
                    "milestones_evidenced": ";".join(sorted(set(pos["milestone"]))),
                    "milestones_contradicted": ";".join(sorted(set(neg["milestone"]))),
                    "milestones_missing": ";".join(m for m in MILESTONES if m not in set(pos["milestone"]))})
    df = pd.DataFrame(out).drop(columns=["_off_status", "_stage_caps"], errors="ignore")
    return df


def _costs(ev: pd.DataFrame) -> pd.DataFrame:
    d = ev[ev["record_kind"] == "cost"]
    cols = ["project_key", "cost_type", "amount", "currency", "price_year", "cost_scope", "publication_date",
            "source_class", "evidence_id", "notes"]
    if d.empty:
        return pd.DataFrame(columns=cols)
    unit = d["unit"].fillna("").str.split("|", expand=True).reindex(columns=[0, 1, 2])
    return pd.DataFrame({"project_key": d["project_key"], "cost_type": d["field"], "amount": d["value"],
                         "currency": unit[0], "price_year": unit[1], "cost_scope": unit[2],
                         "publication_date": d["publication_date"], "source_class": d["source_class"],
                         "evidence_id": d["evidence_id"], "notes": d["notes"]})[cols]


def _auction_prices(ev: pd.DataFrame) -> pd.DataFrame:
    d = ev[ev["record_kind"] == "auction_price"]
    return d[["project_key", "field", "value", "unit", "date_value", "publication_date", "source_class",
              "evidence_id", "notes"]].rename(columns={"field": "price_type", "date_value": "auction_date"})


# ---------------------------------------------------------------- delivery evidence matrix & coverage
MATRIX = {"permitting": ["licence", "eia", "construction_plan_approval"], "grid_access": ["grid_connection"],
          "offtake_award": ["auction_award"], "financing_fid": ["financing_fid"],
          "construction_status": ["construction_start"], "commissioning": ["cod"]}


def delivery_matrix(projects: pd.DataFrame, milestones: pd.DataFrame, ledger: pd.DataFrame) -> pd.DataFrame:
    npa = ledger[(ledger["record_kind"] == "milestone") & (ledger["value"].astype(str) == "not_publicly_available")]
    rows = []
    for r in projects.to_dict("records"):
        ms = milestones[milestones["project_key"] == r["project_key"]]
        row = {"project_key": r["project_key"], "project_name": r["project_name"], "technology": r["technology"],
               "capacity_mw": r["capacity_mw"], "evidence_level": r["evidence_level"], "status_summary": r["status_summary"]}
        for col, mlist in MATRIX.items():
            m = ms[ms["milestone"].isin(mlist)]
            neg = m[m["negative"].astype(bool)]
            pos = m[~m["negative"].astype(bool) & (m["value"].astype(str) != "not_publicly_available")]
            if len(neg):
                x = neg.iloc[-1]
                row[col] = f"contradicted ({x['date']}, {x['evidence_id']})"
            elif len(pos):
                x = pos.sort_values("date").iloc[-1]
                tag = "" if x["verification"] == "verified" else f" [{x['verification']}]"
                row[col] = f"evidenced{tag} ({x['milestone']} {x['date']}, {x['evidence_id']})"
            elif (npa["project_key"] == r["project_key"]).any() and npa[npa["project_key"] == r["project_key"]]["field"].isin(mlist).any():
                row[col] = "not publicly available"
            else:
                row[col] = "not found"
        rows.append(row)
    return pd.DataFrame(rows)


def coverage(projects: pd.DataFrame, commissioning: pd.DataFrame, costs: pd.DataFrame) -> pd.DataFrame:
    if projects.empty:
        return pd.DataFrame()
    p = projects.copy()
    p["pipeline"] = ~p["operational_by_2025_verified"].astype(bool) & ~p["operational_by_2025_tracker"].astype(bool) \
        & p["terminal_state"].isna() & p["tracker_terminal"].isna()
    cod_doc = set(commissioning.loc[commissioning["source_class"].isin(VERIFYING | SECONDARY), "project_key"])
    cost_doc = set(costs["project_key"].dropna())
    rows = []
    for tech, d in p.groupby("technology"):
        pl = d[d["pipeline"]]
        mw = pl["capacity_mw"].sum()
        share = lambda mask: (100.0 * pl.loc[mask, "capacity_mw"].sum() / mw) if mw > 0 else np.nan  # noqa: E731
        row = {"technology": tech, "projects_total": len(d), "mw_total": d["capacity_mw"].sum(),
               "pipeline_projects": len(pl), "pipeline_mw": mw,
               "pct_pipeline_mw_verified_status": share(pl["stage_verified_primary"].notna()),
               "pct_pipeline_mw_any_milestone_evidence": share(pl["stage_evidenced"].notna()),
               "pct_pipeline_mw_documented_cod": share(pl["project_key"].isin(cod_doc)),
               "pct_pipeline_mw_cost_evidence": share(pl["project_key"].isin(cost_doc))}
        for lvl in ("discovered", "existence_verified", "milestone_verified", "cod_documented"):
            row[f"pct_pipeline_mw_level_{lvl}"] = share(pl["evidence_level"] == lvl)
        rows.append(row)
    return pd.DataFrame(rows)
