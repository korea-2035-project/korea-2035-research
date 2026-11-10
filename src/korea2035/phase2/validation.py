"""Phase 2 validation checks and report. Software checks are reported separately from research-data
coverage: zero failed checks does NOT mean the dataset is nationally complete."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .. import provenance as pv
from ..settings import out_path
from ..validation.integrity import Check
from .common import p2path
from .projects import STAGE_OF_MILESTONE, _date_key


def _c(name, ok, detail="", warn=False):
    return Check(name, "pass" if ok else ("warn" if warn else "fail"), detail)


def phase1_unchanged(cfg) -> Check:
    mp = out_path(cfg, "output_manifest")
    if not mp.exists():
        return Check("phase1_outputs_unchanged", "warn", "no Phase 1 manifest")
    m = json.loads(mp.read_text())
    bad, n = [], 0
    for st in ("process", "windows", "figures"):
        for o in m.get("stages", {}).get(st, {}).get("outputs", []):
            p = cfg["root"] / o["path"]
            n += 1
            if not p.exists() or pv.sha256_file(p) != o["sha256"]:
                bad.append(o["path"])
    return _c("phase1_outputs_unchanged", not bad, f"{n} Phase 1 outputs checked; changed: {bad[:5] or 'none'}")


def run_checks(cfg, p2, out: dict[str, Any]) -> list[Check]:
    from .evidence import validate_ledger
    ch: list[Check] = []
    led = out["ledger"]
    issues = validate_ledger(led, out["register"])
    ch.append(_c("ledger_structure", not issues, "; ".join(issues) or "evidence ids unique; kinds, classes, dates valid; all sources archived"))
    q = out["quote_verification"]
    nf = q[q["quote_status"] != "found"]
    ch.append(_c("curated_quotes_found_in_archived_originals", nf.empty,
                 f"{len(q)} curated rows; {int((q['quote_status'] == 'found').sum())} quotes found verbatim; problems: {nf['evidence_id'].tolist()[:8] or 'none'}"))
    P = out["projects"]
    ch.append(_c("unique_project_ids", not P["project_key"].duplicated().any(), f"{len(P)} project phases"))
    missing_cap = P[P["capacity_mw"].notna() & P["capacity_evidence_id"].isna()]
    ch.append(_c("every_capacity_has_evidence", missing_cap.empty, f"{len(missing_cap)} capacities without evidence id"))
    q2 = out["dedup_review_queue"]
    ch.append(_c("dedup_review_queue_resolved", q2.empty, f"{len(q2)} unresolved candidate matches", warn=True))
    pdup = out["possible_duplicates"]
    ch.append(Check("possible_duplicates_flagged", "warn" if len(pdup) else "pass",
                    f"{len(pdup)} unmerged possible duplicates (kept separate; see possible_duplicates.csv)"))
    rc = out["reconcile"]
    no_inv = rc[rc["negative_residual"] & (rc["investigations"] == "")]
    ch.append(_c("negative_residual_investigated", no_inv.empty, f"{no_inv['technology'].tolist() or 'all negative residuals have investigation records'}"))
    ch.append(_c("no_confirmed_double_counting", not rc["phase3_suitability"].eq("blocked_double_counting").any(),
                 "no investigation concluded double_counting"))
    uns = rc[rc["phase3_suitability"] == "unsuitable_pending_resolution"]
    ch.append(Check("material_discrepancies_resolved", "warn" if len(uns) else "pass",
                    f"unsuitable pending resolution: {uns['technology'].tolist() or 'none'}"))
    mono = out["monotonic_issues"]
    ch.append(_c("scenario_monotonicity", not mono, "; ".join(mono) or "conservative ⊆ central ⊆ accelerated for every evidence basis"))
    a = out["assigned"]
    ms = out["milestones"]
    early = []
    for r in a.to_dict("records"):
        d = ms[(ms["project_key"] == r["project_key"]) & (ms["milestone"] != "cod")]
        last = max((_date_key(x) for x in d["date"]), default="")
        if last and int(last[:4]) > int(r["commissioning_year"]):
            early.append(r["project_key"])
    ch.append(_c("no_commissioning_before_milestone_dates", not early, f"{sorted(set(early))[:5] or 'none'}"))
    term = a.merge(P[["project_key", "terminal_state"]], on="project_key")
    ch.append(_c("terminal_projects_excluded", term["terminal_state"].isna().all(), "no terminal project in any scenario"))
    lt_ok = bool(p2["lead_times_years"].get("basis")) and bool(p2["small_scale_solar"].get("basis"))
    ch.append(_c("assumptions_have_basis", lt_ok, "lead times and small-scale rates carry a stated basis"))
    gq = out["genco_quality"]
    bad_dates = led[(led["collected_by"] == "structured:genco") & (led["record_kind"] == "milestone")
                    & led["source_id"].isin(gq.loc[~gq["dates_usable"], "source_id"])]
    ch.append(_c("unusable_genco_dates_not_used_as_milestones", bad_dates.empty, f"{len(bad_dates)} rows"))
    # hashes of Phase 2 originals
    bad_hash = [r["source_id"] for r in out["register"] if not (cfg["root"] / r["local_path"]).exists()
                or pv.sha256_file(cfg["root"] / r["local_path"]) != r["sha256"]]
    ch.append(_c("phase2_raw_hashes", not bad_hash, f"{len(out['register'])} originals; mismatches: {bad_hash or 'none'}"))
    ch.append(phase1_unchanged(cfg))
    if "audit" in out:
        from . import audit as _audit
        ch.extend(_audit.checks(cfg, p2, out))
    if "phase2b" in out:
        from . import phase2b as _p2b
        ch.extend(_p2b.checks(cfg, p2, out))
    dep = out["dependencies"]
    outst = dep[dep["status"] != "received"]
    ch.append(Check("manual_dependencies", "warn" if len(outst) else "pass",
                    f"outstanding: {outst['dependency_id'].tolist() or 'none'}"))
    return ch


def readiness(checks: list[Check], dependencies: pd.DataFrame) -> tuple[str, str]:
    if any(c.status == "fail" for c in checks):
        return "BLOCKED", "integrity checks failed"
    acq = "COMPLETE" if (dependencies["status"] == "received").all() else "PARTIAL"
    if acq == "PARTIAL":
        return "PARTIAL", acq
    return ("READY WITH OPEN DISCREPANCIES" if any(c.status == "warn" for c in checks) else "COMPLETE"), acq


def _md(df: pd.DataFrame, floatfmt: str = "{:,.1f}") -> str:
    if df is None or df.empty:
        return "_none_"
    d = df.copy()
    for c in d.columns:
        if pd.api.types.is_float_dtype(d[c]):
            d[c] = d[c].map(lambda v: "" if pd.isna(v) else floatfmt.format(v))
    head = "| " + " | ".join(map(str, d.columns)) + " |"
    sep = "|" + "---|" * len(d.columns)
    body = ["| " + " | ".join("" if str(v) in ("nan", "<NA>", "None") else str(v).replace("|", "/") for v in r) + " |"
            for r in d.astype(str).values]
    return "\n".join([head, sep, *body])


def build_report(cfg, p2, out: dict[str, Any], checks: list[Check]) -> str:
    state, acq = readiness(checks, out["dependencies"])
    snap = p2["snapshot"]
    P, cov = out["projects"], out["coverage"]
    L = [f"# Phase 2 validation report — snapshot {snap['id']}", "",
         f"_Generated {pv.utc_now()} · git {pv.git_revision(cfg['root'])} · data-freeze target {snap['data_freeze_date']} "
         f"(future cut-off; every record carries its own retrieval and publication dates)_", "",
         f"## Readiness: **{state}**", "",
         "| Dimension | Status |", "|---|---|",
         f"| Data acquisition (manual dependencies) | **{acq}** |",
         f"| Software / integrity checks | {sum(c.status == 'pass' for c in checks)} pass · {sum(c.status == 'warn' for c in checks)} warn · {sum(c.status == 'fail' for c in checks)} fail |",
         f"| Phase 3 suitability by technology | " + "; ".join(f"{r.technology}: {r.phase3_suitability}" for r in out["suitability"].itertuples()) + " |", "",
         "**Zero failed checks does not mean complete research-data coverage.** Coverage is reported separately "
         "below; national completeness is **not established** while dependencies are outstanding and while most "
         "pipeline capacity is known only from an independent tracker (GEM).", "",
         "## 1. Dependencies", "", _md(out["dependencies"][["dependency_id", "dataset", "status", "status_date", "notes"]].fillna("")), "",
         "## 2. Coverage by technology (pipeline = not operational, not terminal)", "",
         _md(cov), "",
         "## 3. Verified capacity by development stage", "",
         "MW by stage (0 = no milestone evidence; 1 announced/licence, 2 permitting/EIA, 3 permitted or awarded, "
         "4 financed/FID, 5 under construction, 6 operational). `mw_primary_verified`: official/developer milestones only; "
         "`mw_incl_press`: also press-reported milestones; `mw_tracker_floor_only`: projects with no milestone evidence, "
         "by GEM status (discovery level).", "",
         _md(out["stage_table"]), "",
         "## 4. Project delivery evidence matrix (offshore wind, projects with any milestone evidence)", "",
         _md(out["matrix_summary"]), "",
         "Full matrix for all material projects: `project_delivery_evidence_matrix.csv` (cells: evidenced / contradicted / "
         "not publicly available / not found).", "",
         "## 5. Documented delivery timelines", "", _md(out["timelines"]), "",
         "## 6. Cost evidence (no inference; auction prices kept separately)", "", _md(out["costs"][["project_key", "cost_type", "amount", "currency", "cost_scope", "publication_date", "source_class", "evidence_id"]], "{:,.0f}"), "",
         "## 7. Auction rounds (official) vs. project-level awards found", "", _md(out["round_check"]), "",
         "## 8. IRENA 2025 reconciliation and investigations", "", _md(out["reconcile"]), "",
         _md(out["investigations"][["investigation_id", "technology", "issue", "conclusion"]]), "",
         "## 9. Conditional commissioning scenarios — cumulative capacity 2035 (MW)", "",
         "Scenarios are conditional on the stated rules; **conservative is not a guaranteed minimum**. Evidence bases: "
         "`primary_verified` (official/developer milestones), `incl_secondary_press`, `incl_tracker` (adds GEM statuses).", "",
         _md(out["traj2035"], "{:,.0f}"), "",
         "## 10. Integrity checks", "", "| Check | Status | Detail |", "|---|---|---|"]
    L += [f"| {c.name} | {c.status.upper()} | {c.detail.replace('|', '/')[:400]} |" for c in checks]
    L += ["", "## 11. Limitations", "",
          "- Project-level awards for 2023–2026 come mainly from press and developer reports; the government publishes round totals only (secondary-reported 2025 H1 awards sum to 679 MW vs the official 689 MW).",
          "- Licence, EIA, grid-connection and financing milestones are rarely public; their absence is recorded as `not found`, never as a negative fact.",
          "- Onshore wind and utility solar pipelines rely on GEM (discovery level) and stale GENCO lists (EWP 2023-06-30, KOEN 2022-12-31); KOMIPO and KOEN dates failed the date-quality check and are not used.",
          "- Lead times are stated assumptions (too few completed Korean offshore projects with full milestone histories).",
          "- KEA 2025 statistics (Dec 2026) and 2026 H2 auction results are outside the 2026-11 snapshot; a separate refresh snapshot will add them.", ""]
    return "\n".join(L)
