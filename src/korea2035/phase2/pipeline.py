"""Phase 2 orchestration: build -> scenarios -> Phase 3 inputs -> validate. Writes snapshot outputs."""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from .. import provenance as pv
from ..settings import out_path
from . import audit, evidence, phase3_inputs as p3, projects, reconcile, scenarios, solar, validation
from .common import load_phase2, p2path, snap_dir, write_csv
from .sources import load_dependencies


def _timelines(P: pd.DataFrame, ms: pd.DataFrame, ch: pd.DataFrame) -> pd.DataFrame:
    rows = []
    # status-as-of values ('under_construction_as_of', 'operating_by') are not event dates: excluded
    pos = ms[~ms["negative"].astype(bool) & ~ms["value"].astype(str).str.contains("as_of|operating_by")]
    for key, d in pos.groupby("project_key"):
        first = {m: min(x for x in d.loc[d["milestone"] == m, "date"].map(projects._date_key) if x) for m in set(d["milestone"])
                 if any(d.loc[d["milestone"] == m, "date"].map(projects._date_key))}
        meta = P[P["project_key"] == key].iloc[0]
        c = ch[(ch["project_key"] == key)]
        orig = c[c["type"] == "original_announced_cod"]["stated_date"]
        actual = first.get("cod", "")
        delay = np.nan
        if len(orig) and actual and len(str(orig.iloc[0])) >= 7 and len(actual) >= 7 and actual[:4].isdigit():
            o, a = str(orig.iloc[0]), actual
            delay = round((int(a[:4]) - int(o[:4])) + (int(a[5:7]) - int(o[5:7])) / 12, 2)
        def gap(a_, b_):
            if a_ in first and b_ in first:
                return int(first[b_][:4]) - int(first[a_][:4])
            return np.nan
        rows.append({"project_key": key, "project_name": meta["project_name"], "technology": meta["technology"],
                     "capacity_mw": meta["capacity_mw"], "status": meta["status_summary"],
                     **{f"first_{m}": first.get(m, "") for m in ("licence", "auction_award", "construction_start", "financing_fid", "cod")},
                     "years_licence_to_cod": gap("licence", "cod"), "years_construction_to_cod": gap("construction_start", "cod"),
                     "years_award_to_construction": gap("auction_award", "construction_start"),
                     "original_cod": orig.iloc[0] if len(orig) else "", "delay_years_vs_original": delay,
                     "note": "delay computed only with month-precision original and actual dates"})
    return pd.DataFrame(rows)


def run(cfg, write: bool = True) -> dict[str, Any]:
    p2 = load_phase2(cfg)
    led = evidence.build_ledger(cfg, p2)
    audit_on = bool((p2.get("audit") or {}).get("enabled"))
    disc_log = None
    if audit_on:
        disc_ev, disc_log = audit.discovery_evidence(cfg, p2)
        led["ledger"] = pd.concat([led["ledger"], disc_ev], ignore_index=True)
    res = projects.build(cfg, p2, led)
    P_all, ms, ch = res["projects"], res["milestones"], res["commissioning_history"]
    ida = None
    if audit_on:
        ida = audit.apply_identity(cfg, p2, P_all, res["ledger_resolved"])
        P_all = ida["projects"]
        P_ops, P = audit.views(P_all, ida["partials"])
    else:
        P_ops = P = P_all
    rc = reconcile.reconcile_2025(cfg, p2, P_ops)
    sc = solar.cohorts(cfg, p2, P_ops, rc["irena"])
    assigned = scenarios.assign(p2, P, ms, ch)
    base = {t: float(rc["irena"].query("year == 2025 and technology == @t")["irena_mw"].iloc[0]) for t in scenarios.TECHS}
    an = scenarios.annual(p2, assigned, sc["rates"], base)
    ledger = res["ledger_resolved"]
    gen = p3.generation_inputs(cfg, p2, ledger)
    matrix = projects.delivery_matrix(P, ms, ledger)
    cov = projects.coverage(P, ch, res["costs"])
    qv = evidence.verify_quotes(cfg, p2, led["ledger"])
    rows_st = []
    for tech, d in P.groupby("technology"):
        for stg in range(0, 7):
            rows_st.append({"technology": tech, "stage": stg,
                            "mw_primary_verified": d.loc[d["stage_verified_primary"].fillna(0) == stg, "capacity_mw"].sum(),
                            "mw_incl_press": d.loc[d["stage_evidenced"].fillna(0) == stg, "capacity_mw"].sum(),
                            "mw_tracker_floor_only": d.loc[d["stage_evidenced"].isna() & (d["stage_tracker_floor"].fillna(0) == stg), "capacity_mw"].sum()})
    stage_table = pd.DataFrame(rows_st)
    stage_table = stage_table[(stage_table[["mw_primary_verified", "mw_incl_press", "mw_tracker_floor_only"]] > 0).any(axis=1)]
    off = matrix[(matrix["technology"] == "offshore_wind")]
    off = off[(off[list(projects.MATRIX)] != "not found").any(axis=1)]
    rounds = ledger[(ledger["record_kind"] == "auction_round")][["project_key", "field", "value", "unit", "source_class", "evidence_id"]]
    awards = ms[(ms["milestone"] == "auction_award") & ~ms["negative"].astype(bool)].merge(P[["project_key", "capacity_mw"]], on="project_key")
    awards["round"] = awards["date"].astype(str).str[:4]
    rc_rows = []
    for yr, d in awards.groupby("round"):
        off_tot = rounds[(rounds["project_key"].str.contains(yr)) & rounds["field"].str.contains("offshore") & rounds["field"].str.contains("awarded")]
        rc_rows.append({"award_year": yr, "projects_with_award_evidence": len(d), "their_db_capacity_mw": d["capacity_mw"].sum(),
                        "official_round_figures": "; ".join(f"{r.project_key}:{r.field}={r.value}" for r in off_tot.itertuples())})
    traj = an["trajectories"]
    traj2035 = traj[traj["year"] == 2035].pivot_table(index=["evidence_basis", "scenario"], columns="technology",
                                                       values="cumulative_mw").reset_index()
    out = {"ledger": led["ledger"], "register": led["register"], "genco_quality": led["genco_quality"], "projects": P_all,
           "milestones": ms, "commissioning_history": ch, "capacity_history": res["capacity_history"],
           "dedup_review_queue": res["dedup_review_queue"], "possible_duplicates": res["possible_duplicates"],
           "costs": res["costs"], "auction_prices": res["auction_prices"], "reconcile": rc["reconcile_2025"],
           "suitability": rc["phase3_suitability"], "investigations": rc["investigations"], "cohorts": sc["cohorts"],
           "assigned": assigned, "annual": an["annual_additions"], "trajectories": traj, "traj2035": traj2035,
           "monotonic_issues": scenarios.monotonic_issues(assigned), "coverage": cov, "matrix": matrix,
           "matrix_summary": off.drop(columns=["project_key"]), "quote_verification": qv,
           "stage_table": stage_table,
           "timelines": _timelines(P_all, ms, ch), "round_check": pd.DataFrame(rc_rows),
           "dependencies": load_dependencies(cfg, p2)}
    out["phase3"] = {
        "historical_vs_prospective_rates": p3.historical_vs_prospective(cfg, rc["irena"], an["annual_additions"], rc["phase3_suitability"]),
        "panel_technology_year": p3.panel(cfg, rc["irena"], ledger),
        "capacity_layers": p3.capacity_layers(p2, rc["reconcile_2025"], traj, ledger, rc["phase3_suitability"]),
        "commissioning_windows": p3.commissioning_windows(assigned),
        "uncertainty_register": p3.uncertainty_register(p2, gen, sc["rates"], rc["reconcile_2025"], ledger),
        "generation_inputs/capacity_trajectories": traj, **{f"generation_inputs/{k}": v for k, v in gen.items()}}
    out["ledger_resolved"] = ledger
    if audit_on:
        out["audit"] = audit.build_outputs(cfg, p2, out, ida, disc_log, P, P_ops, res, ledger)
        if bool((p2.get("phase2b") or {}).get("enabled")):
            from . import phase2b
            out["phase2b"] = phase2b.build(cfg, p2, out)
    checks = validation.run_checks(cfg, p2, out)
    out["checks"] = checks
    out["readiness"] = validation.readiness(checks, out["dependencies"])
    if write:
        out["written"] = _write(cfg, p2, out, ledger)
    return out


def _write(cfg, p2, out: dict[str, Any], ledger: pd.DataFrame) -> list:
    report_text = validation.build_report(cfg, p2, out, out["checks"])  # git revision read before any write
    d = snap_dir(cfg, p2, "processed_dir")
    r = snap_dir(cfg, p2, "results_dir")
    paths = []
    tables = {
        d / "evidence_ledger.csv": out["ledger"], d / "projects.csv": out["projects"], d / "milestones.csv": out["milestones"],
        d / "commissioning_history.csv": out["commissioning_history"], d / "capacity_history.csv": out["capacity_history"],
        d / "project_costs.csv": out["costs"], d / "auction_prices.csv": out["auction_prices"],
        d / "dedup_review_queue.csv": out["dedup_review_queue"], d / "possible_duplicates.csv": out["possible_duplicates"],
        d / "solar_small_scale_cohorts.csv": out["cohorts"], d / "scenario_project_assignments.csv": out["assigned"],
        d / "annual_additions_2026_2035.csv": out["annual"], d / "reconcile_2025.csv": out["reconcile"],
        d / "policy_references.csv": ledger[ledger["record_kind"] == "policy_reference"].assign(
            secondary_only=lambda x: x["source_class"] != "primary_official"),
        d / "regulatory_versions.csv": ledger[ledger["record_kind"] == "regulatory_version"],
        d / "auction_rounds.csv": ledger[ledger["record_kind"] == "auction_round"],
        r / "project_delivery_evidence_matrix.csv": out["matrix"], r / "coverage_by_technology.csv": out["coverage"],
        r / "delivery_timelines.csv": out["timelines"], r / "quote_verification.csv": out["quote_verification"],
        r / "phase3_suitability.csv": out["suitability"], r / "genco_date_quality.csv": out["genco_quality"],
    }
    for k, v in out["phase3"].items():
        tables[d / "phase3_inputs" / f"{k}.csv"] = v
    audit_report = None
    if "audit" in out:
        from . import audit as _audit
        for k, v in out["audit"].items():
            tables[r / "audit" / f"{k}.csv"] = v
        audit_report = _audit.report(cfg, p2, out)
    b_reports = {}
    if "phase2b" in out:
        from . import phase2b as _p2b
        for k, v in out["phase2b"].items():
            tables[r / "phase2b" / f"{k}.csv"] = v
        b_reports = {r / "phase2b" / "phase2b_report.md": _p2b.report(cfg, p2, out),
                     r / "phase2b" / "phase3_readiness.md": _p2b.readiness_report(cfg, p2, out)}
    for p, df in tables.items():
        paths.append(write_csv(df, p))
    rp = r / "phase2_validation_report.md"
    reg = p2path(cfg, p2, "phase2_register")
    pv.update_output_manifest(cfg["root"], out_path(cfg, "output_manifest").parent / "phase2_output_manifest.json",
                              f"phase2:{p2['snapshot']['id']}", [p for p in paths if p != rp], [reg] +
                              [cfg["root"] / x["local_path"] for x in pv.read_sources(reg)],
                              "src/korea2035/phase2/pipeline.py", out["readiness"][0])
    rp.write_text(report_text, encoding="utf-8")
    paths.append(rp)
    for bp, txt in b_reports.items():
        bp.write_text(txt, encoding="utf-8")
        paths.append(bp)
    if audit_report is not None:
        ap = r / "audit" / "audit_report.md"
        ap.write_text(audit_report, encoding="utf-8")
        paths.append(ap)
    return paths
