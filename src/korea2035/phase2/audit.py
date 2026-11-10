"""Phase 2 coverage, verification and double-counting audit (snapshot 2026-11-audit).

Capacity concepts (never mixed):
  confirmed_mw    - resolved unique asset phases (each physical MW once)
  potential_mw    - unresolved identities (bounded where evidence supports it, else unbounded)
  excluded_mw     - records demonstrably duplicating another record
  unallocated_mw  - umbrella programme capacity not allocated to verified constituents
Partially commissioned projects carry three buckets that sum to the project total:
  operating_mw_2025_verified + commissioned_after_2025_verified_mw + commissioning_period_unresolved_mw.
Only confirmed MW enters scenarios; unresolved and unallocated MW appear only in the
``unresolved_identity_sensitivity`` table. A balanced reconciliation does not prove identities.
"""
from __future__ import annotations

import io
import json
import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .. import provenance as pv
from .common import EVIDENCE_COLUMNS, MILESTONES, p2path, read_csv
from .sources import registered

DISCOVERY_COLUMNS = ["source_id", "published_name", "technology", "capacity_mw", "date_value", "date_kind",
                     "decision", "target_keys", "basis"]
IDENTITY_COLUMNS = ["decision_id", "decision", "record_keys", "group_id", "anchor_key", "relation", "bound_low_mw",
                    "bound_high_mw", "evidence_ids", "basis", "decided_by", "decision_date", "decision_status", "supersedes"]


def active_decisions(idd: pd.DataFrame) -> pd.DataFrame:
    """Curated decisions in force (superseded rows are preserved in the file for the audit trail)."""
    st = idd["decision_status"].fillna("").astype(str) if "decision_status" in idd else pd.Series("", index=idd.index)
    return idd[st.isin(["", "active"])]
NAME_COLS = ("발전소명", "사업명", "시설명")


# ---------------------------------------------------------------- discovery datasets -> evidence
def _read_dataset(path: Path) -> pd.DataFrame:
    b = Path(path).read_bytes()
    for enc in ("utf-8-sig", "cp949"):
        try:
            return pd.read_csv(io.StringIO(b.decode(enc)), dtype=str)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"cannot decode {path}")


def _ref_date(path: Path) -> str:
    name = str(pv.read_meta(path).get("dataset_name", ""))
    m = re.search(r"(\d{8})$", name)
    return f"{m.group(1)[:4]}-{m.group(1)[4:6]}-{m.group(1)[6:]}" if m else ""


def discovery_evidence(cfg, p2) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Evidence rows from curated discovery decisions; every record is located in its archived
    dataset by published name (nth occurrence via '#n') and its capacity is checked."""
    dec = read_csv(p2path(cfg, p2, "evidence_dir").parent / "discovery_records.csv", DISCOVERY_COLUMNS)
    rows, log = [], []
    cache: dict[str, tuple[pd.DataFrame, Path]] = {}
    for d in dec.fillna("").to_dict("records"):
        sid = d["source_id"]
        if sid not in cache:
            path = registered(cfg, p2, sid)
            cache[sid] = (_read_dataset(path), path) if path is not None else (pd.DataFrame(), None)
        df, path = cache[sid]
        name, _, nth = d["published_name"].partition("#")
        ncol = next((c for c in NAME_COLS if c in df.columns), None)
        hits = df.index[df[ncol].astype(str).str.strip() == name].tolist() if ncol else []
        k = int(nth) - 1 if nth else 0
        located = len(hits) > k
        row_no = hits[k] + 1 if located else None
        cap_ok = True
        if located:
            capcol = next(c for c in df.columns if "용량" in c)
            v = pd.to_numeric(re.sub(r"[^0-9.]", "", str(df.at[hits[k], capcol])), errors="coerce")
            cap_ok = pd.notna(v) and abs(float(v) - float(d["capacity_mw"])) < 1e-6
        ref = _ref_date(path) if path is not None else ""
        log.append({"source_id": sid, "published_name": d["published_name"], "located_row": row_no,
                    "capacity_check": "ok" if cap_ok else "MISMATCH", "decision": d["decision"],
                    "target_keys": d["target_keys"], "dataset_reference_date": ref, "basis": d["basis"]})
        if not located or not cap_ok or d["decision"] in ("unit_inconsistency", "portfolio"):
            continue
        base_id = f"DISC:{sid}:{d['published_name']}"
        retrieved = str(pv.read_meta(path).get("retrieved_at_utc", ""))[:10]
        for key in [t for t in d["target_keys"].split("|") if t]:
            if d["decision"] == "evidence_only":
                key = f"GROUP:{key}"
            common = dict(project_key=key, source_id=sid, source_url="", source_class="primary_official",
                          publication_date=np.nan, publication_year=ref[:4], retrieval_date=retrieved,
                          locator=f"CSV row {row_no} (dataset reference date {ref})", quote=d["published_name"],
                          language="ko", collected_by="structured:discovery", supersedes="", notes=d["basis"])
            sfx = f"@{key}" if "|" in d["target_keys"] else ""

            def add(field, value, kind="project_attribute", unit="", date="", prec=""):
                rows.append({**common, "evidence_id": f"{base_id}:{field}{sfx}", "record_kind": kind, "field": field,
                             "value": value, "unit": unit, "date_value": date, "date_precision": prec})
            capfield = {"match": "capacity_mw", "new_project": "capacity_mw", "unresolved_member": "capacity_mw",
                        "match_project_total": "project_total_capacity_mw", "duplicate_listing": "listing_capacity_mw",
                        "evidence_only": "group_bounding_capacity_mw"}[d["decision"]]
            add(capfield, float(d["capacity_mw"]), unit="MW", date=ref, prec="day")
            if d["decision"] in ("new_project", "unresolved_member"):
                add("project_name", name.replace("ㅇㅇ", "○○"))
                add("technology", d["technology"])
                add("owner", str(pv.read_meta(path).get("dataset_name", "")).split("_")[0])
            if d["decision"] == "evidence_only":
                continue
            dk, dv = d["date_kind"], d["date_value"]
            if dk in ("cod_year", "cod_date"):
                add("cod", "completed", "milestone", date=dv[:4] if dk == "cod_year" else dv[:7],
                    prec="year" if dk == "cod_year" else "month")
            elif dk == "operating_as_of":
                add("cod", "operating_by", "milestone", date=dv, prec="day")
            elif dk == "announced_cod":
                add("announced_cod", dv[:7], "commissioning", date=dv[:7], prec="month")
            elif dk == "listed_as_of":
                add("genco_listed_status_as_of", "listed_in_genco_dataset", "status", date=dv, prec="day")
    return pd.DataFrame(rows, columns=EVIDENCE_COLUMNS), pd.DataFrame(log)


# ---------------------------------------------------------------- identity roles and buckets
def _split(s: Any) -> list[str]:
    return [x for x in str(s or "").split("|") if x and x != "nan"]


def apply_identity(cfg, p2, P: pd.DataFrame, ledger: pd.DataFrame) -> dict[str, pd.DataFrame]:
    idd_all = read_csv(p2path(cfg, p2, "evidence_dir").parent / "identity_decisions.csv", IDENTITY_COLUMNS).fillna("")
    idd = active_decisions(idd_all)
    P = P.copy()
    P["role"] = "asset_phase"
    P["canonical_group"] = P["parent_project_id"].fillna(P["project_key"])
    for c in ("confirmed_mw", "potential_mw", "excluded_mw", "unallocated_mw"):
        P[c] = 0.0
    P["confirmed_mw"] = P["capacity_mw"].fillna(0.0)
    P["decision_id"] = ""
    groups, umbrellas, partial_rows = [], [], []
    idx = P.set_index("project_key").index
    for d in idd.to_dict("records"):
        keys = [k for k in _split(d["record_keys"]) if k in idx]
        m = P["project_key"].isin(keys)
        if d["decision"] == "duplicate":
            anchor_grp = P.loc[P["project_key"] == d["anchor_key"], "canonical_group"]
            P.loc[m, "role"] = "duplicate"
            P.loc[m, "excluded_mw"] = P.loc[m, "capacity_mw"].fillna(0.0)
            P.loc[m, "confirmed_mw"] = 0.0
            if len(anchor_grp):
                P.loc[m, "canonical_group"] = anchor_grp.iloc[0]
        elif d["decision"] == "umbrella_programme":
            P.loc[m, "role"] = "umbrella"
            P.loc[m, "unallocated_mw"] = P.loc[m, "capacity_mw"].fillna(0.0)
            P.loc[m, "confirmed_mw"] = 0.0
            umbrellas.append({"programme_id": d["group_id"], "source": "GEM record(s) " + "|".join(keys),
                              "programme_mw": float(P.loc[m, "capacity_mw"].sum()), "verified_constituent_mw": 0.0,
                              "unallocated_mw": float(P.loc[m, "capacity_mw"].sum()), "evidence_ids": d["evidence_ids"],
                              "basis": d["basis"]})
        elif d["decision"] == "unresolved_group":
            P.loc[m, "role"] = "unresolved_member"
            P.loc[m, "potential_mw"] = P.loc[m, "capacity_mw"].fillna(0.0)
            P.loc[m, "confirmed_mw"] = 0.0
            mw = float(P.loc[m, "capacity_mw"].sum()) if keys else np.nan
            lo, hi = d["bound_low_mw"], d["bound_high_mw"]
            groups.append({"group_id": d["group_id"], "relation": d["relation"], "anchor_key": d["anchor_key"],
                           "unresolved_record_keys": "|".join(keys) or "(virtual: stated in evidence)",
                           "unresolved_record_mw": mw, "potential_additional_low_mw": float(lo) if lo != "" else np.nan,
                           "potential_additional_high_mw": float(hi) if hi != "" else np.nan,
                           "bounded": lo != "" and hi != "", "evidence_ids": d["evidence_ids"], "basis": d["basis"]})
        elif d["decision"] == "partial_commissioning":
            key = _split(d["record_keys"])[0]
            total = float(P.loc[P["project_key"] == key, "capacity_mw"].iloc[0])
            a = float(d["bound_low_mw"] or 0.0)        # documented minimum operating MW at end-2025
            b = 0.0                                     # verified commissioned after 2025 (none evidenced)
            c = total - a - b
            P.loc[P["project_key"] == key, "role"] = "asset_phase_partial"
            partial_rows.append({"project_key": key, "total_mw": total, "operating_mw_2025_verified": a,
                                 "commissioned_after_2025_verified_mw": b, "commissioning_period_unresolved_mw": c,
                                 "split_low_operating_2025_mw": a, "split_high_operating_2025_mw": float(d["bound_high_mw"] or a),
                                 "flag": "capacity_split_unresolved", "evidence_ids": d["evidence_ids"], "basis": d["basis"]})
        P.loc[m, "decision_id"] = d["decision_id"]
    # official programme announcements without a GEM record (cluster zones, 8.2 GW plan)
    for r in ledger[(ledger["record_kind"] == "policy_reference") & (ledger["field"] == "programme_capacity_gw")].to_dict("records"):
        umbrellas.append({"programme_id": r["project_key"], "source": r["source_id"], "programme_mw": float(r["value"]) * 1000,
                          "verified_constituent_mw": 0.0, "unallocated_mw": float(r["value"]) * 1000,
                          "evidence_ids": r["evidence_id"], "basis": "programme announcement; constituents not listed -> not added to any total"})
    return {"projects": P, "unresolved_groups": pd.DataFrame(groups), "umbrella_programmes": pd.DataFrame(umbrellas),
            "partials": pd.DataFrame(partial_rows), "decisions": idd}


def umbrella_relationships(P: pd.DataFrame, umb: pd.DataFrame) -> pd.DataFrame:
    """Documented relationship of each umbrella programme to candidate constituents (location based)."""
    rows = []
    sinan = P[P["technology"].eq("offshore_wind") & P["project_name"].astype(str).str.contains(
        "Sinan|Shinan|Jeonnam|Jaeun|Imja|Eou|Wui|Hugwang|Jeungdo|Daegwang", case=False) & ~P["role"].eq("umbrella")]
    jeonbuk = P[P["technology"].eq("offshore_wind") & P["project_name"].astype(str).str.contains(
        "Southwest|Gochang|Buan|Gunsan|Wido", case=False)]
    saem = P[P["project_name"].astype(str).str.contains("Saemangeum|Gogunsan", case=False) & P["technology"].ne("solar_utility")
             & ~P["role"].eq("umbrella")]
    fam = {"UMB-SINAN-8.2GW": sinan, "POLICY:sinan_8.2gw_programme": sinan, "POLICY:shinan_cluster_zone": sinan,
           "POLICY:jeonbuk_cluster_zone": jeonbuk, "UMB-SAEMANGEUM-1GW": saem}
    for u in umb.to_dict("records"):
        for r in fam.get(u["programme_id"], pd.DataFrame()).to_dict("records") if u["programme_id"] in fam else []:
            rows.append({"programme_id": u["programme_id"], "project_key": r["project_key"], "project_name": r["project_name"],
                         "capacity_mw": r["capacity_mw"], "relationship": "candidate",
                         "basis": "same sea area / county by name and GEM location; membership not documented"})
    return pd.DataFrame(rows, columns=["programme_id", "project_key", "project_name", "capacity_mw", "relationship", "basis"])


# ---------------------------------------------------------------- reconciliation vs baseline
def adjustment_ledger(base: pd.DataFrame, P: pd.DataFrame) -> pd.DataFrame:
    b = base.set_index("project_key")
    a = P.set_index("project_key")
    rows = []
    for key in sorted(set(b.index) | set(a.index)):
        bmw = float(b.at[key, "capacity_mw"]) if key in b.index and pd.notna(b.at[key, "capacity_mw"]) else 0.0
        if key in a.index:
            r = a.loc[key]
            conf = float(r["confirmed_mw"])
            tech, grp, role = r["technology"], r["canonical_group"], r["role"]
            ev = r.get("decision_id") or r.get("capacity_evidence_id") or ""
        else:
            conf, tech, grp, role, ev = 0.0, b.at[key, "technology"], key, "dropped", ""
        if key not in b.index:
            typ = "new_project" if role in ("asset_phase", "asset_phase_partial") else f"new_record_{role}"
        elif role == "duplicate":
            typ = "duplicate_removed"
        elif role == "umbrella":
            typ = "umbrella_to_unallocated"
        elif role == "unresolved_member":
            typ = "unresolved_to_potential"
        elif abs(conf - bmw) > 1e-9:
            typ = "capacity_revision"
        else:
            typ = "unchanged"
        rows.append({"project_key": key, "canonical_group": grp, "technology": tech, "role_after": role,
                     "adjustment_type": typ, "baseline_mw": bmw, "confirmed_mw_after": conf,
                     "effect_on_counted_mw": conf - bmw,
                     "potential_mw_after": float(a.at[key, "potential_mw"]) if key in a.index else 0.0,
                     "excluded_mw_after": float(a.at[key, "excluded_mw"]) if key in a.index else 0.0,
                     "unallocated_mw_after": float(a.at[key, "unallocated_mw"]) if key in a.index else 0.0,
                     "evidence_or_decision": ev})
    return pd.DataFrame(rows)


def status_class(df: pd.DataFrame) -> np.ndarray:
    """End-2025 status class used by every audit and register table."""
    op = df["operational_by_2025_verified"].astype(bool) | df["operational_by_2025_tracker"].astype(bool)
    term = df["terminal_state"].notna() | df["tracker_terminal"].notna()
    unknown = df["status_summary"].astype(str).str.startswith("unknown")
    return np.where(op, "operational_2025", np.where(term, "terminal", np.where(unknown, "status_unknown", "pipeline")))


def before_after(base: pd.DataFrame, P: pd.DataFrame) -> pd.DataFrame:
    status = status_class
    b = base.assign(status=status(base))
    a = P.assign(status=status(P))
    rows = []
    for (tech, st), d in b.groupby(["technology", "status"]):
        rows.append({"technology": tech, "status": st, "baseline_records": len(d), "baseline_mw": d["capacity_mw"].sum()})
    out = pd.DataFrame(rows)
    rows = []
    for (tech, st), d in a.groupby(["technology", "status"]):
        c = d[d["role"].isin(["asset_phase", "asset_phase_partial"])]
        rows.append({"technology": tech, "status": st, "audited_unique_records": len(c), "confirmed_mw": d["confirmed_mw"].sum(),
                     "potential_mw": d["potential_mw"].sum(), "excluded_duplicate_mw": d["excluded_mw"].sum(),
                     "unallocated_umbrella_mw": d["unallocated_mw"].sum()})
    out = out.merge(pd.DataFrame(rows), on=["technology", "status"], how="outer").fillna(0)
    return out.sort_values(["technology", "status"]).reset_index(drop=True)


# ---------------------------------------------------------------- auction matching / capacity revisions
def auction_matching(P: pd.DataFrame, ms: pd.DataFrame, ledger: pd.DataFrame) -> pd.DataFrame:
    award_all = ms[ms["milestone"] == "auction_award"].copy()
    failed_all = set(award_all.loc[award_all["negative"].astype(bool), "project_key"])
    award = award_all[~award_all["negative"].astype(bool)].copy()     # award year from the award itself, not later failures
    award["year"] = award["date"].astype(str).str[:4]
    amw = ledger[ledger["field"] == "auction_award_mw"].groupby("project_key")["value"].agg(lambda v: float(pd.to_numeric(v).iloc[0]))
    rounds = ledger[ledger["record_kind"] == "auction_round"]
    rows = []
    for yr in ("2022", "2023", "2024", "2025", "2026"):
        r = rounds[rounds["project_key"].astype(str).str.contains(yr) & rounds["field"].str.contains("offshore") &
                   rounds["field"].str.contains("awarded") & (rounds["source_class"] == "primary_official")]
        tot = r[r["field"].isin(["offshore_awarded_mw", "offshore_total_awarded_mw"])]
        official = pd.to_numeric(tot["value"]).max() if len(tot) else pd.to_numeric(r["value"]).sum() if len(r) else np.nan
        if yr == "2025":
            official = pd.to_numeric(r[r["field"].str.contains("fixed")]["value"]).sum()
        a = award[award["year"] == yr]
        keys = sorted(set(a["project_key"]))
        sub = P[P["project_key"].isin(keys)]
        failed = set(keys) & failed_all
        award_sum = sum(amw.get(k, np.nan) for k in keys)
        rows.append({"round_year": yr, "official_offshore_awarded_mw": official, "projects_matched": len(keys),
                     "matched_project_keys": "|".join(keys),
                     "sum_award_mw_documented": award_sum if not np.isnan(award_sum) else np.nan,
                     "sum_award_mw_documented_note": "NA if any matched project lacks a documented award MW",
                     "sum_current_db_mw": sub["capacity_mw"].sum(),
                     "gap_official_minus_db_mw": (official - sub["capacity_mw"].sum()) if pd.notna(official) else np.nan,
                     "awards_later_contradicted": "|".join(sorted(failed)) or ""})
    return pd.DataFrame(rows)


def capacity_revisions(P: pd.DataFrame, ch: pd.DataFrame, ledger: pd.DataFrame) -> pd.DataFrame:
    award = ledger[ledger["field"] == "auction_award_mw"][["project_key", "value", "date_value", "source_class", "evidence_id"]] \
        .rename(columns={"value": "capacity_mw", "date_value": "as_of"}).assign(statement="auction_award_mw")
    caps = pd.concat([ch.assign(statement="capacity_mw"), award], ignore_index=True)
    caps["capacity_mw"] = pd.to_numeric(caps["capacity_mw"], errors="coerce")
    rows = []
    for key, d in caps.groupby("project_key"):
        lo, hi = d["capacity_mw"].min(), d["capacity_mw"].max()
        cur = P.loc[P["project_key"] == key, "capacity_mw"]
        if len(cur) and hi > 0 and (hi - lo) / hi > 0.02:
            rows.append({"project_key": key, "project_name": P.loc[P["project_key"] == key, "project_name"].iloc[0],
                         "current_mw": float(cur.iloc[0]), "min_stated_mw": lo, "max_stated_mw": hi,
                         "statements": "; ".join(f"{r.statement}={r.capacity_mw:g} ({r.source_class}, {r.as_of}, {r.evidence_id})"
                                                 for r in d.itertuples()),
                         "rule": "current = latest-dated official/developer figure, else latest secondary, else tracker"})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- published-information audit
PUB_FIELDS = {"commissioning_dates": ["original_announced_cod", "announced_cod", "revised_cod"],
              "licence": ["licence"], "eia": ["eia"], "grid_connection": ["grid_connection"],
              "auction_award_offtake": ["auction_award"], "financing_fid": ["financing_fid"],
              "construction_start": ["construction_start"], "cost_budget": ["cost"], "cancellation_suspension": ["status"],
              "actual_cod": ["cod"]}


def published_info(cfg, p2, P: pd.DataFrame, ms: pd.DataFrame, ch: pd.DataFrame, costs: pd.DataFrame, ledger: pd.DataFrame,
                   searched: set[str]) -> pd.DataFrame:
    notes = read_csv(p2path(cfg, p2, "evidence_dir").parent / "published_info_notes.csv",
                     ["project_key", "field", "status", "note"]).fillna("")
    note_map = {(r["project_key"], r["field"]): r for r in notes.to_dict("records")}
    off = P["technology"].eq("offshore_wind") & P["role"].isin(["asset_phase", "asset_phase_partial"])
    has_ev = P["milestones_evidenced"].astype(str).ne("") & P["milestones_evidenced"].notna()
    big = P["capacity_mw"].ge(100) & P["stage_tracker_floor"].fillna(0).ge(2) & P["role"].isin(["asset_phase", "asset_phase_partial"]) \
        & P["terminal_state"].isna() & P["tracker_terminal"].isna()
    mat = P[(off & (has_ev | P["operational_by_2025_tracker"].astype(bool))) | big |
            (P["technology"].ne("offshore_wind") & has_ev & P["role"].ne("duplicate"))]
    rows = []
    for r in mat.to_dict("records"):
        key = r["project_key"]
        row = {"project_key": key, "project_name": r["project_name"], "technology": r["technology"], "capacity_mw": r["capacity_mw"]}
        for f, items in PUB_FIELDS.items():
            if f == "cost_budget":
                ev = costs[costs["project_key"] == key]
                classes = set(ev["source_class"])
            elif f == "cancellation_suspension":
                ev = ledger[(ledger["project_key"] == key) & (ledger["record_kind"] == "status") & (ledger["field"] == "project_status")]
                classes = set(ev["source_class"])
            elif f == "commissioning_dates":
                ev = ch[(ch["project_key"] == key) & ch["type"].isin(items) & ch["source_class"].ne("independent_tracker")]
                classes = set(ev["source_class"])
            else:
                ev = ms[(ms["project_key"] == key) & ms["milestone"].isin(items)]
                classes = set(ev["source_class"])
            neg = f not in ("cost_budget", "cancellation_suspension", "commissioning_dates") and \
                bool(ev["negative"].astype(bool).any()) if len(ev) and "negative" in ev else False
            old_genco = classes == {"primary_official"} and str(r.get("genco_reference_date") or "")[:4] in ("2019", "2022", "2023") \
                and f in ("actual_cod",)
            if (key, f) in note_map:
                st = note_map[(key, f)]["status"]
            elif neg:
                st = "conflicting"
            elif len(ev):
                st = "outdated" if old_genco else "evidenced"
            elif key in searched:
                st = "searched_not_found"
            else:
                st = "not_yet_searched"
            row[f] = st
        rows.append(row)
    return pd.DataFrame(rows)


def search_log(disc_log: pd.DataFrame, p2, register: list[dict]) -> pd.DataFrame:
    rows = []
    for sid, d in disc_log.groupby("source_id"):
        rows.append({"source": sid, "scope": "records >= named thresholds (wind >= 10 MW incl. all offshore; solar >= 20 MW)",
                     "records_in_scope": len(d), "matched_existing": int(d["decision"].isin(["match", "match_project_total"]).sum()),
                     "duplicate_listings": int((d["decision"] == "duplicate_listing").sum()),
                     "new_projects": int((d["decision"] == "new_project").sum()),
                     "unresolved": int(d["decision"].isin(["unresolved_member", "evidence_only"]).sum()),
                     "out_of_scope_or_rejected": int(d["decision"].isin(["portfolio", "unit_inconsistency"]).sum()),
                     "dataset_reference_date": d["dataset_reference_date"].iloc[0], "note": ""})
    extra = [
        ("datagokr_kospo_development_plan/other rows", "solar/BESS < thresholds", "out of scope"),
        ("datagokr_kospo_wind_operation", "national wind statistics (KOSPO compilation): 2,445.5 MW, 129 complexes at end-2025", "benchmark, not project-level"),
        ("datagokr_khnp_major_projects / khnp_operating_renewables", "no renewable project list (nuclear/pumped-storage budgets; generation totals)", "no in-scope records"),
        ("datagokr_kowepo_wind", "hourly output of one wind farm (Hwasun)", "no new identities"),
        ("datagokr_gangwon_licences / gyeongju_licences", "local licences only (max 6.8 MW; larger plants are licensed nationally)", "all out of scope"),
        ("gem.wiki project pages", "HTTP 403 to automated client", "not accessed (access control respected)"),
        ("mayor.shinan.go.kr programme document", "HTTP 400", "not archived"),
        ("KEA statistics definitions (사업용/자가용)", "KEA document pages 172/204/256/268 checked", "no definition found -> boundary unverified"),
        ("KWEIA wind farm list", "not searched in this snapshot", "outstanding"),
        ("Electricity Regulatory Commission licence decisions / EIASS / KEPCO grid / DART", "not systematically searched", "outstanding (see source assessment)"),
    ]
    for s, scope, note in extra:
        rows.append({"source": s, "scope": scope, "records_in_scope": np.nan, "matched_existing": np.nan, "duplicate_listings": np.nan,
                     "new_projects": np.nan, "unresolved": np.nan, "out_of_scope_or_rejected": np.nan,
                     "dataset_reference_date": "", "note": note})
    return pd.DataFrame(rows)


def jeju_reconciliation(disc_log: pd.DataFrame, P: pd.DataFrame) -> pd.DataFrame:
    d = disc_log[disc_log["source_id"] == "datagokr_jeju_wind_status"].copy()
    d["db_role_of_target"] = d["target_keys"].map(lambda k: ";".join(P.loc[P["project_key"].isin(_split(k)), "role"].tolist()))
    d["db_capacity_of_target"] = d["target_keys"].map(lambda k: P.loc[P["project_key"].isin(_split(k)), "capacity_mw"].sum())
    return d[["published_name", "decision", "target_keys", "db_role_of_target", "db_capacity_of_target", "basis"]]


def views(P: pd.DataFrame, partials: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(operational view, scenario view) of CONFIRMED records only.

    Operational view: partial projects carry only operating_mw_2025_verified and count as operating.
    Scenario view: partial projects carry only commissioned_after_2025 + commissioning_period_unresolved MW,
    flagged as an allocation assumption; they are not operational. Same MW is never in both."""
    conf = P[P["role"].isin(["asset_phase", "asset_phase_partial"])].copy()
    ops, scen = conf.copy(), conf.copy()
    ops["scenario_flag"] = ""
    scen["scenario_flag"] = ""
    for r in partials.to_dict("records") if len(partials) else []:
        k = r["project_key"]
        ops.loc[ops["project_key"] == k, ["capacity_mw", "operational_by_2025_verified"]] = [r["operating_mw_2025_verified"], True]
        scen.loc[scen["project_key"] == k, "capacity_mw"] = r["commissioned_after_2025_verified_mw"] + r["commissioning_period_unresolved_mw"]
        scen.loc[scen["project_key"] == k, ["operational_by_2025_verified", "operational_by_2025_tracker"]] = [False, False]
        scen.loc[scen["project_key"] == k, "scenario_flag"] = "allocation_assumption:commissioning_period_unresolved_mw"
    ops = ops[~((ops["role"] == "asset_phase_partial") & (ops["capacity_mw"] <= 0))]
    return ops, scen


def sensitivity(scen: pd.DataFrame, groups: pd.DataFrame, P: pd.DataFrame, umb: pd.DataFrame) -> pd.DataFrame:
    """unresolved_identity_sensitivity: the ONLY place unresolved/unallocated MW appears next to confirmed MW."""
    pipe = scen[~scen["operational_by_2025_verified"].astype(bool) & ~scen["operational_by_2025_tracker"].astype(bool)
                & scen["terminal_state"].isna() & scen["tracker_terminal"].isna()]
    rows = []
    for tech, d in P.groupby("technology"):
        g = groups.copy()
        g["tech"] = g["unresolved_record_keys"].map(lambda k: ";".join(sorted(set(P.loc[P["project_key"].isin(_split(k)), "technology"]))))
        anchors = P.set_index("project_key")["technology"].to_dict()
        g["tech"] = np.where(g["tech"] == "", g["anchor_key"].map(anchors), g["tech"])
        gt = g[g["tech"] == tech]
        bounded = gt[gt["bounded"].astype(bool)]
        rows.append({"technology": tech, "confirmed_pipeline_mw": pipe.loc[pipe["technology"] == tech, "capacity_mw"].sum(),
                     "unresolved_bounded_low_mw": bounded["potential_additional_low_mw"].sum(),
                     "unresolved_bounded_high_mw": bounded["potential_additional_high_mw"].sum(),
                     "unresolved_unbounded_mw": gt[~gt["bounded"].astype(bool)]["unresolved_record_mw"].sum(),
                     "unresolved_unbounded_groups": "|".join(gt[~gt["bounded"].astype(bool)]["group_id"]),
                     "unallocated_umbrella_mw_gem_records": d["unallocated_mw"].sum(),
                     "note": "never added to confirmed pipeline or any scenario; bounded ranges only where evidence supports them"})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- assembly of all audit outputs
def _kospo_benchmark(cfg, p2) -> dict[str, float]:
    path = registered(cfg, p2, "datagokr_kospo_wind_operation")
    if path is None:
        return {}
    df = _read_dataset(path)
    r = df[df["년도"].astype(str).str.startswith("2025")]
    if r.empty:
        return {}
    return {"national_wind_mw_2025": float(r["국내 누적 설비용량(MW)"].iloc[0]),
            "national_wind_complexes_2025": float(r["국내 누적 단지수(개소)"].iloc[0])}


def solar_boundary_treatment(P_ops: pd.DataFrame, cohorts: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """C4: KEA business-use/self-use definitions were not found, so the boundary is unverified and no
    named-project capacity is subtracted from any KEA cohort; the possible overlap is reported instead."""
    cohorts = cohorts.copy()
    cohorts["boundary_status"] = np.where(cohorts["basis"].isin(["official_distributed", "unreconciled", "official_statistic"]),
                                          "unverified (KEA 사업용/자가용 definitions not found)", "n/a")
    named_sol = P_ops[(P_ops["technology"] == "solar_utility") & (P_ops["operational_by_2025_verified"].astype(bool) | P_ops["operational_by_2025_tracker"].astype(bool))]
    boundary = pd.DataFrame([{"named_utility_solar_operational_mw": named_sol["capacity_mw"].sum(),
                              "kea_boundary_status": "unverified",
                              "possible_overlap_with_kea_business_use_mw": named_sol["capacity_mw"].sum(),
                              "possible_overlap_with_kea_self_use_mw": "unknown (definition not found)",
                              "treatment": "no project capacity subtracted from any KEA cohort; IRENA-KEA gap (INV-SOLAR-KEA-IRENA-2024) preserved"}])
    return cohorts, boundary


def build_outputs(cfg, p2, out, ida, disc_log, P_scen, P_ops, res, ledger) -> dict[str, Any]:
    a_cfg = p2["audit"]
    base = pd.read_csv(cfg["root"] / p2["paths"]["processed_dir"] / a_cfg["baseline_snapshot"] / "projects.csv")
    P = ida["projects"]
    adj = adjustment_ledger(base, P)
    types = ["unchanged", "capacity_revision", "duplicate_removed", "umbrella_to_unallocated", "unresolved_to_potential",
             "new_project", "new_record_unresolved_member"]
    t = adj.pivot_table(index="technology", columns="adjustment_type", values="effect_on_counted_mw", aggfunc="sum", fill_value=0.0)
    recon = pd.DataFrame({"technology": t.index})
    recon["baseline_mw"] = recon["technology"].map(adj.groupby("technology")["baseline_mw"].sum())
    for ty in types:
        recon[ty] = recon["technology"].map(t[ty]) if ty in t.columns else 0.0
    recon["audited_confirmed_mw"] = recon["technology"].map(adj.groupby("technology")["confirmed_mw_after"].sum())
    recon["identity_check"] = (recon["baseline_mw"] + recon[types].sum(axis=1) - recon["audited_confirmed_mw"]).abs() < 1e-6
    grp = adj.groupby(["technology", "canonical_group"]).agg(baseline_mw=("baseline_mw", "sum"),
                                                             effect=("effect_on_counted_mw", "sum"),
                                                             confirmed_after=("confirmed_mw_after", "sum"),
                                                             adjustments=("adjustment_type", lambda s: ";".join(sorted(set(s) - {"unchanged"})))).reset_index()
    g_tech = grp.groupby("technology")[["baseline_mw", "effect", "confirmed_after"]].sum()
    recon["group_level_agrees"] = recon["technology"].map(
        lambda x: abs(g_tech.at[x, "confirmed_after"] - recon.loc[recon["technology"] == x, "audited_confirmed_mw"].iloc[0]) < 1e-6)
    ba = before_after(base, P)
    groups, umb, partials = ida["unresolved_groups"], ida["umbrella_programmes"], ida["partials"]
    dups = P[P["role"] == "duplicate"].merge(ida["decisions"][["decision_id", "anchor_key", "evidence_ids", "basis"]], on="decision_id", how="left")
    dups = dups[["project_key", "project_name", "technology", "capacity_mw", "excluded_mw", "anchor_key", "decision_id", "evidence_ids", "basis"]]
    new = adj[adj["adjustment_type"] == "new_project"].merge(
        P[["project_key", "project_name", "technology", "capacity_mw", "evidence_level", "status_summary", "source_classes"]], on=["project_key", "technology"])
    searched = set(a_cfg.get("searched_projects", []))
    log2b = p2path(cfg, p2, "evidence_dir").parent / "phase2b_search_log.csv"
    if (p2.get("phase2b") or {}).get("enabled") and log2b.exists():
        searched |= {k for s in read_csv(log2b)["project_key"].fillna("") for k in str(s).split("|") if k.startswith(("G1", "GENCO:", "NEW:"))}
    pub = published_info(cfg, p2, P, res["milestones"], res["commissioning_history"], res["costs"], ledger, searched)
    fields = list(PUB_FIELDS)
    pub_sum = pd.DataFrame([{"field": f, **pub[f].value_counts().to_dict()} for f in fields]).fillna(0) if len(pub) else pd.DataFrame()
    conf = P[P["role"].isin(["asset_phase", "asset_phase_partial"])]
    cov = []
    for tech, d in conf.groupby("technology"):
        mw = d["capacity_mw"].sum()
        sh = lambda m: 100.0 * d.loc[m, "capacity_mw"].sum() / mw if mw else np.nan  # noqa: E731
        prim = d["source_classes"].astype(str).str.contains("primary_official|developer")
        cov.append({"technology": tech, "confirmed_records": len(d), "confirmed_mw": mw,
                    "pct_mw_existence_primary": sh(prim), "pct_mw_milestone_primary": sh(d["stage_verified_primary"].notna()),
                    "pct_mw_cod_documented_primary": sh(d["evidence_level"] == "cod_documented"),
                    "pct_mw_any_milestone_incl_press": sh(d["stage_evidenced"].notna()), "pct_mw_tracker_only": sh(~prim & d["stage_evidenced"].isna())})
    cov = pd.DataFrame(cov)
    an = out["annual"]
    an_h = an[an["year"] != "post_horizon"].copy()
    base_an = pd.read_csv(cfg["root"] / p2["paths"]["processed_dir"] / a_cfg["baseline_snapshot"] / "annual_additions_2026_2035.csv")
    base_an = base_an[base_an["year"] != "post_horizon"]
    k = ["evidence_basis", "scenario", "technology"]
    scen_chg = base_an.groupby(k)["named_project_additions_mw"].sum().rename("baseline_2026_11_named_additions_mw").to_frame().join(
        an_h.groupby(k)["named_project_additions_mw"].sum().rename("audit_named_additions_mw")).reset_index()
    scen_chg["change_mw"] = scen_chg["audit_named_additions_mw"] - scen_chg["baseline_2026_11_named_additions_mw"]
    bt = pd.read_csv(cfg["root"] / p2["paths"]["processed_dir"] / a_cfg["baseline_snapshot"] / "phase3_inputs" / "generation_inputs" / "capacity_trajectories.csv")
    nt = out["trajectories"]
    c35 = bt[bt["year"] == 2035].set_index(k)["cumulative_mw"].rename("baseline_2035_cumulative_mw").to_frame().join(
        nt[nt["year"] == 2035].set_index(k)["cumulative_mw"].rename("audit_2035_cumulative_mw")).reset_index()
    scen_chg = scen_chg.merge(c35, on=k, how="outer")
    rc = out["reconcile"].set_index("technology")
    ops = []
    for tech in ("offshore_wind", "onshore_wind", "solar_utility"):
        o = P_ops[P_ops["technology"] == tech]
        ver = o[o["operational_by_2025_verified"].astype(bool)]
        trk = o[~o["operational_by_2025_verified"].astype(bool) & o["operational_by_2025_tracker"].astype(bool)]
        row = {"technology": tech, "irena_2025_mw": rc.at[tech, "irena_2025_mw"], "named_operational_2025_verified_mw": ver["capacity_mw"].sum(),
               "named_operational_2025_tracker_only_mw": trk["capacity_mw"].sum()}
        for basis in ("primary_verified", "incl_secondary_press", "incl_tracker"):
            for sc in ("conservative", "central", "accelerated"):
                d = an_h[(an_h["evidence_basis"] == basis) & (an_h["scenario"] == sc) & (an_h["technology"] == tech)]
                row[f"add_2026_2035_{basis}_{sc}_mw"] = d["total_additions_mw"].sum()
        ops.append(row)
    sens = sensitivity(P_scen, groups, P, umb)
    rel = umbrella_relationships(P, umb)
    bench = _kospo_benchmark(cfg, p2)
    wind_ops = P_ops[P_ops["technology"].isin(["onshore_wind", "offshore_wind"]) &
                     (P_ops["operational_by_2025_verified"].astype(bool) | P_ops["operational_by_2025_tracker"].astype(bool))]
    benchmark = pd.DataFrame([{"benchmark": "KOSPO national wind statistics, end-2025 (all sizes)", **bench,
                               "db_confirmed_operational_wind_mw_ge_10mw": wind_ops["capacity_mw"].sum(),
                               "db_confirmed_operational_wind_records": len(wind_ops),
                               "irena_2025_wind_mw": rc.at["onshore_wind", "irena_2025_mw"] + rc.at["offshore_wind", "irena_2025_mw"],
                               "note": "named DB covers >= 10 MW wind only; complexes below 10 MW are outside scope"}])
    cohorts, solar_boundary = solar_boundary_treatment(P_ops, out["cohorts"])
    return {"baseline_inventory": base, "adjustment_ledger": adj, "reconciliation_by_technology": recon,
            "reconciliation_by_group": grp, "before_after": ba, "duplicates_removed": dups, "new_projects": new,
            "unresolved_identities": groups, "unresolved_identity_sensitivity": sens, "umbrella_programmes": umb,
            "umbrella_relationships": rel, "partial_commissioning": partials, "auction_matching": auction_matching(P, res["milestones"], ledger),
            "capacity_revisions": capacity_revisions(P, res["capacity_history"], ledger), "published_information_audit": pub,
            "published_information_summary": pub_sum, "verification_coverage": cov, "operational_vs_additional": pd.DataFrame(ops),
            "scenario_changes": scen_chg, "source_search_log": search_log(disc_log, p2, out["register"]),
            "discovery_log": disc_log, "jeju_official_list_reconciliation": jeju_reconciliation(disc_log, P),
            "national_wind_benchmark": benchmark, "solar_cohort_boundary": solar_boundary, "solar_cohorts_flagged": cohorts}


def checks(cfg, p2, out) -> list:
    from ..validation.integrity import Check
    A = out["audit"]
    P = out["projects"]
    led_ids = set(out["ledger"]["evidence_id"].astype(str))
    res = []
    dl = A["discovery_log"]
    bad = dl[dl["located_row"].isna() | (dl["capacity_check"] != "ok")]
    res.append(Check("audit_discovery_records_located", "pass" if bad.empty else "fail",
                     f"{len(dl)} discovery records located by name with capacity check; problems: {bad['published_name'].tolist()[:5] or 'none'}"))
    missing = []
    strict = bool(p2.get("phase2b", {}).get("enabled"))
    for d in active_decisions(read_csv(p2path(cfg, p2, "evidence_dir").parent / "identity_decisions.csv", IDENTITY_COLUMNS).fillna("")).to_dict("records"):
        if not d["basis"]:
            missing.append(f"{d['decision_id']}:no basis")
        if strict and not _split(d["evidence_ids"]):
            missing.append(f"{d['decision_id']}:no evidence id cited")
        for e in _split(d["evidence_ids"]):
            if not any(i.startswith(e) for i in led_ids):
                missing.append(f"{d['decision_id']}:{e}")
    res.append(Check("audit_decisions_have_basis_and_evidence", "pass" if not missing else "fail", "; ".join(missing[:6]) or "all decisions have a basis; cited evidence ids exist"))
    tot = (P["confirmed_mw"] + P["potential_mw"] + P["excluded_mw"] + P["unallocated_mw"] - P["capacity_mw"].fillna(0)).abs()
    res.append(Check("audit_each_mw_in_exactly_one_bucket", "pass" if (tot < 1e-6).all() else "fail",
                     "confirmed + potential + excluded + unallocated = stated capacity for every record"))
    pa = A["partial_commissioning"]
    ok = pa.empty or ((pa["operating_mw_2025_verified"] + pa["commissioned_after_2025_verified_mw"] + pa["commissioning_period_unresolved_mw"] - pa["total_mw"]).abs() < 1e-6).all()
    res.append(Check("audit_partial_buckets_sum_to_total", "pass" if ok else "fail", f"{len(pa)} partially commissioned project(s)"))
    r = A["reconciliation_by_technology"]
    res.append(Check("audit_reconciliation_identity_by_technology_and_group",
                     "pass" if r["identity_check"].all() and r["group_level_agrees"].all() else "fail",
                     "baseline + listed adjustments = audited confirmed MW, by technology and by canonical group (a balanced total does not prove identities)"))
    conf_keys = set(P.loc[P["role"].isin(["asset_phase", "asset_phase_partial"]), "project_key"])
    leak = sorted(set(out["assigned"]["project_key"]) - conf_keys)
    res.append(Check("audit_scenarios_use_confirmed_only", "pass" if not leak else "fail", f"non-confirmed in scenarios: {leak[:5] or 'none'}"))
    bh = p2path(cfg, p2, "evidence_dir").parent / "audit_baseline_hashes.csv"
    if bh.exists():
        h = pd.read_csv(bh)
        changed = [x for x, s in zip(h["path"], h["sha256"]) if not (cfg["root"] / x).exists() or pv.sha256_file(cfg["root"] / x) != s]
        res.append(Check("audit_baseline_2026_11_unchanged", "pass" if not changed else "fail", f"{len(h)} baseline files; changed: {changed[:4] or 'none'}"))
    ur = A["unresolved_identities"]
    res.append(Check("audit_unresolved_identities_open", "warn" if len(ur) else "pass",
                     f"{len(ur)} unresolved identity groups (kept out of confirmed capacity and scenarios)"))
    return res


def report(cfg, p2, out) -> str:
    from .validation import _md
    A = out["audit"]
    _cov = A["verification_coverage"].set_index("technology")
    _trk = lambda t: float(_cov.at[t, "pct_mw_tracker_only"]) if t in _cov.index else float("nan")  # noqa: E731
    P = out["projects"]
    r = A["reconciliation_by_technology"]
    dups, new, ur, umb, pa = A["duplicates_removed"], A["new_projects"], A["unresolved_identities"], A["umbrella_programmes"], A["partial_commissioning"]
    tot_base = r["baseline_mw"].sum()
    conf = r["audited_confirmed_mw"].sum()
    L = [f"# Coverage, verification and double-counting audit — snapshot {p2['snapshot']['id']}", "",
         f"_Baseline: snapshot `{p2['audit']['baseline_snapshot']}` (commit b6b67f8), preserved unchanged. Generated "
         f"{pv.utc_now()} · git {pv.git_revision(cfg['root'])}_", "",
         "## Three capacity concepts (how each is calculated)", "",
         "| Concept | Definition | MW (all technologies, all statuses) |", "|---|---|---|",
         f"| **(1) Confirmed non-overlapping capacity** | Sum of `confirmed_mw` over records with role `asset_phase` or `asset_phase_partial`: every identifiable physical phase counted once; duplicates, umbrella programmes and unresolved members contribute 0 | {conf:,.1f} |",
         f"| **(2) Unresolved potential capacity** | Identity groups that may or may not be additional. Bounded ranges are given only where evidence supports them; otherwise MW is reported as unbounded. Never added to (1) | bounded {ur['potential_additional_low_mw'].sum():,.1f} to {ur['potential_additional_high_mw'].sum():,.1f}; unbounded {ur.loc[~ur['bounded'].astype(bool), 'unresolved_record_mw'].sum():,.1f} |",
         f"| Excluded duplicates | Records demonstrably the same asset as another record | {P['excluded_mw'].sum():,.1f} |",
         f"| Unallocated umbrella capacity (GEM records) | Programme MW not allocated to verified constituents; not projects, not future capacity | {P['unallocated_mw'].sum():,.1f} |",
         "| **(3) Scenario-eligible capacity** | Subset of (1) admitted by each scenario rule and evidence basis (pipeline only; partial projects contribute only their non-operational MW, labelled `allocation_assumption`) | see §8 |", "",
         "**A balanced reconciliation total does not prove that identities are correct.** Unresolved overlaps are preserved in §3.", "",
         "## 1. Project count and MW before and after (same scope and status definitions)", "",
         "Scope: all offshore wind, onshore wind ≥ 10 MW, utility solar ≥ 20 MW. Status: `operational_2025` (verified or tracker), "
         "`terminal` (official or tracker cancellation/shelving), `status_unknown` (status last known from a dated list, e.g. "
         "`unknown_since_2019-09-30`), `pipeline` (other).", "",
         _md(A["before_after"]), "",
         f"Totals: baseline {len(A['baseline_inventory'])} records / {tot_base:,.1f} MW → confirmed unique "
         f"{int(P['role'].isin(['asset_phase', 'asset_phase_partial']).sum())} records / {conf:,.1f} MW.", "",
         "### Reconciliation by technology (baseline + adjustments = audited confirmed)", "", _md(r), "",
         "Every adjustment has a row in `adjustment_ledger.csv` (canonical group, source record, decision/evidence id, MW before/after, effect). "
         "`reconciliation_by_group.csv` reproduces the same totals at canonical-group level.", "",
         "## 2. Capacity removed as confirmed duplicates or overlapping records", "",
         _md(dups[["project_key", "project_name", "technology", "excluded_mw", "anchor_key", "decision_id", "basis"]]), "",
         f"Total duplicate MW excluded: **{dups['excluded_mw'].sum():,.1f} MW**. Umbrella programme records moved to unallocated: "
         f"**{P['unallocated_mw'].sum():,.1f} MW** (§3).", "",
         "## 3. Capacity with unresolved identity", "", _md(ur[["group_id", "relation", "anchor_key", "unresolved_record_keys", "unresolved_record_mw",
                                                                "potential_additional_low_mw", "potential_additional_high_mw", "bounded", "basis"]]), "",
         "### Umbrella programmes (preserved; residual never treated as projects or future capacity)", "",
         _md(umb[["programme_id", "source", "programme_mw", "verified_constituent_mw", "unallocated_mw", "basis"]]), "",
         f"Candidate constituents (location/name only, membership not documented): {len(A['umbrella_relationships'])} records in `umbrella_relationships.csv`.", "",
         "### Unresolved-identity sensitivity (the only table combining confirmed and unresolved MW)", "", _md(A["unresolved_identity_sensitivity"]), "",
         "## 4. Newly identified, independently verified projects", "",
         _md(new[["project_key", "project_name", "technology", "capacity_mw", "evidence_level", "status_summary"]]), "",
         f"New confirmed capacity: **{new['capacity_mw'].sum():,.1f} MW** in {len(new)} records. All come from primary official datasets "
         "(GENCO lists, official Jeju wind list); some are outdated (2019 GENCO list) and carry `unknown_since_2019-09-30` status.", "",
         "## 5. Operational 2025 versus additional 2026–2035 capacity", "", _md(A["operational_vs_additional"]), "",
         "Partial commissioning (three buckets summing to the project total):", "", _md(pa), "",
         "Nakwol: unit 1 (5.7 MW) in commercial operation from 2025-12-02 is the only verified end-2025 operating capacity; 7 units (39.9 MW) were "
         "installed by end-November 2025 with commercial status unverified (sensitivity `split_high`); 45 units in trial operation in October 2026 "
         "are not verified commissioning. The remaining 359.1 MW is `commissioning_period_unresolved`; scenarios place it only as a labelled "
         "allocation assumption and never in the 2025 base.", "",
         "## 6. Published project information recovered and still missing (material projects)", "",
         _md(A["published_information_summary"]), "",
         "Per-project statuses: `published_information_audit.csv` (evidenced / publicly_available_not_yet_captured / searched_not_found / "
         "not_yet_searched / restricted / outdated / conflicting / unresolved).", "",
         "## 7. Primary-source verification coverage (confirmed records)", "", _md(A["verification_coverage"]), "",
         "Independent benchmarks:", "", _md(A["national_wind_benchmark"]), "",
         "Official Jeju wind list (2024-12-31) — every listed farm ≥ 10 MW reconciled:", "", _md(A["jeju_official_list_reconciliation"]), "",
         "### Sources searched (coverage is relative to these sources only)", "", _md(A["source_search_log"]), "",
         "No authoritative national project register was available; **the database is not claimed to contain all publicly documented projects.**", "",
         "## 8. Scenario changes (2026-11 → 2026-11-audit)", "", _md(A["scenario_changes"]), "",
         "## 9. Remaining risks for Phase 3 optimisation and uncertainty analysis", "",
         f"- Offshore confirmed MW is {_trk('offshore_wind'):.1f}% tracker-only (GEM, discovery level; all statuses); award-to-COD lead times are assumptions.",
         "- 2023 auction round: per-project award MW is documented for Sinan Wui (390) and Nakwol (364) only; Wando Geumil 1·2 and Gochang "
         "(implied ~676 MW combined) are not documented per project.",
         "- Unresolved groups (§3): Gunsan/Southwest overlap and KOWEPO Jeju offshore vs Daejeong are unbounded; Gangwon repowering net addition "
         "is bounded only between −8 and +90 MW.",
         "- Umbrella programmes (Sinan 8.2 GW, Saemangeum 1 GW, Shinan 3.2 GW and Jeonbuk 1.4 GW zones) are not allocated to constituents; their "
         "residual is excluded from all totals.",
         "- Capacity revisions between award MW and current MW (`capacity_revisions.csv`) can shift scenario MW by up to ~7%.",
         "- Nakwol's end-2025 operating split is unresolved (5.7–39.9 MW); 2025 base vs 2026 additions sensitive by ~34 MW.",
         "- Solar: the KEA business-use/self-use boundary is unverified; named-project overlap with KEA cohorts cannot be excluded; the IRENA–KEA "
         "gap (5.3 GW in 2024) is preserved for Phase 2B.",
         "- Several new records come from a 2019 GENCO list and may describe planned rather than built assets (status outdated).",
         "- Offshore reconciliation with IRENA (INV-OFFSHORE-2025) remains unresolved even after removing the Baeksu misclassification.", ""]
    return "\n".join(L)
