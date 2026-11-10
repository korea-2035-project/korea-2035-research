"""Phase 2B rules on SYNTHETIC_TEST_ONLY data: separate status dimensions (award loss is not cancellation),
terminal basis, reinstatement, stage caps, project vs delivery verification, superseded identity decisions
and the scenario evidence breakdown."""
import numpy as np
import pandas as pd
import pytest

from korea2035.phase2 import audit, phase2b, projects
from korea2035.phase2.common import load_phase2


@pytest.fixture
def p2(project):
    return load_phase2(project)


def proj(key="P1", **k):
    base = {"project_key": key, "project_name": key, "technology": "offshore_wind", "capacity_mw": 100.0,
            "gem_status": "pre-construction", "genco_reference_date": np.nan, "_off_status": [], "_stage_caps": [],
            "source_classes": "independent_tracker", "gem_status_as_of": "2025-07-01", "tracker_start_year": np.nan}
    base.update(k)
    return base


def ms_frame(rows):
    cols = ["project_key", "milestone", "value", "date", "date_precision", "verification", "source_class",
            "publication_date", "evidence_id", "negative"]
    return pd.DataFrame([{**dict(zip(cols, [np.nan] * len(cols))), **r} for r in rows], columns=cols)


def st(value, date, cls="secondary_press", eid="E", field="development_status"):
    return {"value": value, "date_value": date, "evidence_id": eid, "source_class": cls, "field": field}


def classify(p2, rows, ms=None):
    return projects.classify(p2, pd.DataFrame(rows), ms if ms is not None else ms_frame([]), "2026-11-30").set_index("project_key")


# ---------------------------------------------------------------- M1: status dimensions
def test_award_invalidation_alone_is_not_terminal(p2):
    ms = ms_frame([{"project_key": "P1", "milestone": "auction_award", "value": "awarded", "date": "2024-12-19",
                    "verification": "secondary_only", "negative": False},
                   {"project_key": "P1", "milestone": "auction_award", "value": "failed", "date": "2026-01-03",
                    "verification": "secondary_only", "negative": True}])
    r = classify(p2, [proj()], ms).loc["P1"]
    assert pd.isna(r["terminal_state"])
    assert "auction_award" in r["milestones_contradicted"] and "auction_award" not in str(r["milestones_evidenced"])


def test_press_discontinuation_is_terminal_and_reinstatement_clears(p2):
    r = classify(p2, [proj(_off_status=[st("discontinued_reported", "2026-01-14")])]).loc["P1"]
    assert r["terminal_state"] == "discontinued_reported" and r["terminal_basis"] == "secondary_press"
    r = classify(p2, [proj(_off_status=[st("discontinued_reported", "2026-01-14"), st("reinstated", "2026-06-01")])]).loc["P1"]
    assert pd.isna(r["terminal_state"])


def test_neutral_statuses_neither_set_nor_clear(p2):
    r = classify(p2, [proj(_off_status=[st("discontinued_reported", "2026-01-14"),
                                        st("continuation_under_review", "2026-04-09")])]).loc["P1"]
    assert r["terminal_state"] == "discontinued_reported"
    r = classify(p2, [proj(_off_status=[st("partner_withdrawn", "2026-04-09", field="developer_withdrawal")])]).loc["P1"]
    assert pd.isna(r["terminal_state"])


def test_terminal_basis_is_strongest_source(p2):
    r = classify(p2, [proj(_off_status=[st("withdrawn", "", cls="developer", eid="DEV", field="developer_withdrawal"),
                                        st("licence_returned", "2026", eid="PRESS1"),
                                        st("withdrawn", "2026-09-10", eid="PRESS2", field="developer_withdrawal")])]).loc["P1"]
    assert r["terminal_state"] == "withdrawn"
    assert r["terminal_basis"] == "developer" and r["terminal_evidence_id"] == "DEV"


def test_later_stage_statement_caps_tracker_floor(p2):
    rows = [proj("A", gem_status="construction", _stage_caps=[{"value": "permitting", "date_value": "2026-07-21", "evidence_id": "C"}]),
            proj("B", gem_status="construction", _stage_caps=[{"value": "permitting", "date_value": "2024-01-01", "evidence_id": "OLD"}])]
    r = classify(p2, rows)
    assert r.at["A", "stage_tracker_floor"] == 2 and r.at["A", "tracker_floor_capped_by"] == "C"
    assert r.at["B", "stage_tracker_floor"] == 5          # statement older than the tracker status date: no cap


# ---------------------------------------------------------------- M2: project vs delivery verification
def test_project_and_delivery_verification_are_separate():
    assert phase2b.project_verification("independent_tracker", "asset_phase") == "tracker-only"
    assert phase2b.project_verification("independent_tracker;developer", "asset_phase") == "official or developer verified"
    assert phase2b.project_verification("independent_tracker;secondary_press", "asset_phase") == "corroborated secondary evidence"
    assert phase2b.project_verification("primary_official", "unresolved_member") == "unresolved"
    P = pd.DataFrame([{"project_key": "A", "milestones_evidenced": "auction_award;licence", "source_classes": "secondary_press"},
                      {"project_key": "B", "milestones_evidenced": "", "source_classes": "independent_tracker;secondary_press"},
                      {"project_key": "C", "milestones_evidenced": "", "source_classes": "independent_tracker"},
                      {"project_key": "D", "milestones_evidenced": "", "source_classes": "independent_tracker;secondary_press"},
                      {"project_key": "E", "milestones_evidenced": "construction_start;financing_fid", "source_classes": "primary_official"}])
    ms = ms_frame([{"project_key": "A", "milestone": "auction_award", "date": "2024-12-01", "verification": "secondary_only",
                    "source_class": "secondary_press", "evidence_id": "AW", "negative": False},
                   {"project_key": "A", "milestone": "licence", "date": "2021", "verification": "secondary_only",
                    "source_class": "secondary_press", "evidence_id": "LI", "negative": False},
                   {"project_key": "E", "milestone": "construction_start", "date": "2026-07-16", "verification": "verified",
                    "source_class": "primary_official", "evidence_id": "CS", "negative": False}])
    led = pd.DataFrame([{"project_key": "D", "field": "public_waters_permit", "source_class": "secondary_press", "evidence_id": "PW", "value": "granted"}])
    dv = phase2b.delivery_verification(P, ms, led).set_index("project_key")
    assert dv.at["A", "delivery_verification"] == "auction/offtake documented" and dv.at["A", "delivery_evidence_id"] == "AW"
    assert dv.at["B", "delivery_verification"] == "early-stage development only"
    assert dv.at["C", "delivery_verification"] == "no sufficiently verified delivery milestones"
    assert dv.at["D", "delivery_verification"] == "permitting and grid approvals documented"
    assert dv.at["E", "delivery_verification"] == "construction independently documented"
    assert dv.at["E", "delivery_evidence_class"] == "official/developer"


def test_breakdown_groups_are_exclusive_and_sum_to_total():
    S = pd.DataFrame([{"evidence_basis": "incl_tracker", "scenario": "accelerated", "technology": "offshore_wind", "project_key": k,
                       "capacity_mw": mw, "cod_basis": b, "in_horizon": True, "commissioning_year": 2030}
                      for k, mw, b in (("A", 100.0, "evidence_target_year"), ("B", 50.0, "tracker_target_year"), ("C", 25.0, "scenario_lead_time_assumption"))])
    C = pd.DataFrame([{"project_key": k, "project_verification": pv, "delivery_verification": dv, "role": "asset_phase", "technology": "offshore_wind",
                       "confirmed_mw": 1.0, "terminal_state": np.nan, "terminal_basis": np.nan, "tracker_terminal": np.nan, "potential_mw": 0.0,
                       "unallocated_mw": 0.0}
                      for k, pv, dv in (("A", phase2b.PROJECT_VER[0], phase2b.DELIVERY[2]), ("B", phase2b.PROJECT_VER[2], phase2b.DELIVERY[5]),
                                        ("C", phase2b.PROJECT_VER[1], phase2b.DELIVERY[4]))])
    P = pd.DataFrame({"project_key": ["A", "B", "C"], "verified_cod_year": [np.nan] * 3})
    annual = pd.DataFrame(columns=["evidence_basis", "scenario", "technology", "year", "small_scale_solar_additions_mw"])
    sb = phase2b.scenario_breakdown(S, C, P, annual, None)
    r = sb[(sb["evidence_basis"] == "incl_tracker") & (sb["scenario"] == "accelerated") & (sb["technology"] == "offshore_wind")].iloc[0]
    assert r["total_named_additions_2026_2035_mw"] == 175.0
    for grp in ("proj:", "deliv:", "cod:"):
        assert sum(r[c] for c in sb.columns if c.startswith(grp)) == pytest.approx(175.0)
    assert r["cod:documented_target_cod"] == 100.0 and r["cod:tracker_target_cod"] == 50.0 and r["cod:model_assigned_year"] == 25.0


def test_superseded_identity_decisions_are_ignored(project, p2):
    d = project["root"] / p2["paths"]["evidence_dir"]
    d.mkdir(parents=True, exist_ok=True)
    rows = [{"decision_id": "D1", "decision": "duplicate", "record_keys": "B", "anchor_key": "A", "basis": "old", "evidence_ids": "",
             "decision_status": "superseded", "supersedes": ""},
            {"decision_id": "D1-R1", "decision": "unresolved_group", "record_keys": "B", "group_id": "UG", "anchor_key": "A",
             "relation": "same_asset_possible", "bound_low_mw": "0", "bound_high_mw": "35", "basis": "revalidated", "evidence_ids": "E1",
             "decision_status": "active", "supersedes": "D1"}]
    pd.DataFrame([{c: r.get(c, "") for c in audit.IDENTITY_COLUMNS} for r in rows]).to_csv(d.parent / "identity_decisions.csv", index=False)
    P = pd.DataFrame([{"project_key": k, "project_name": k, "technology": "onshore_wind", "capacity_mw": mw, "parent_project_id": np.nan}
                      for k, mw in (("A", 40.0), ("B", 35.0))])
    res = audit.apply_identity(project, p2, P, pd.DataFrame(columns=["record_kind", "field"]))
    out = res["projects"].set_index("project_key")
    assert out.at["B", "role"] == "unresolved_member" and out.at["B", "potential_mw"] == 35.0 and out.at["B", "excluded_mw"] == 0.0
    assert out.at["B", "decision_id"] == "D1-R1"
