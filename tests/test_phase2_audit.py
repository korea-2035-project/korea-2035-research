"""Coverage / double-counting audit rules on SYNTHETIC_TEST_ONLY data: identity roles and buckets,
umbrella exclusion, duplicate single-count, partial-commissioning buckets, accounting identity,
auction-round matching, discovery locator and the solar boundary treatment."""
import numpy as np
import pandas as pd
import pytest

from korea2035.phase2 import audit
from korea2035.phase2.common import EVIDENCE_COLUMNS, load_phase2


@pytest.fixture
def p2(project):
    return load_phase2(project)


def rec(key, mw, tech="offshore_wind", **k):
    r = {"project_key": key, "project_name": key, "technology": tech, "capacity_mw": float(mw),
         "parent_project_id": np.nan, "operational_by_2025_verified": False, "operational_by_2025_tracker": False,
         "terminal_state": np.nan, "tracker_terminal": np.nan, "status_summary": "pipeline", "capacity_evidence_id": ""}
    r.update(k)
    return r


def frame(rows):
    return pd.DataFrame(rows)


def write_decisions(cfg, p2, rows):
    d = cfg["root"] / p2["paths"]["evidence_dir"]
    d.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame([{c: r.get(c, "") for c in audit.IDENTITY_COLUMNS} for r in rows], columns=audit.IDENTITY_COLUMNS)
    df.to_csv(d.parent / "identity_decisions.csv", index=False)


def empty_ledger():
    return pd.DataFrame(columns=EVIDENCE_COLUMNS)


def buckets_balance(P):
    return ((P["confirmed_mw"] + P["potential_mw"] + P["excluded_mw"] + P["unallocated_mw"] - P["capacity_mw"]).abs() < 1e-9).all()


# ---------------------------------------------------------------- identity roles
def test_duplicate_is_counted_once_and_joins_anchor_group(project, p2):
    write_decisions(project, p2, [{"decision_id": "D1", "decision": "duplicate", "record_keys": "B", "anchor_key": "A",
                                   "basis": "same farm", "evidence_ids": "E1"}])
    P = frame([rec("A", 40), rec("B", 35)])
    out = audit.apply_identity(project, p2, P, empty_ledger())["projects"].set_index("project_key")
    assert out.at["B", "role"] == "duplicate" and out.at["B", "excluded_mw"] == 35 and out.at["B", "confirmed_mw"] == 0
    assert out.at["B", "canonical_group"] == "A"
    assert out["confirmed_mw"].sum() == 40
    assert buckets_balance(out.reset_index())


def test_umbrella_goes_to_unallocated_never_confirmed(project, p2):
    write_decisions(project, p2, [{"decision_id": "U1", "decision": "umbrella_programme", "record_keys": "UMB",
                                   "group_id": "UMB-X", "basis": "programme", "evidence_ids": "E2"}])
    P = frame([rec("UMB", 8200), rec("C1", 400)])
    res = audit.apply_identity(project, p2, P, empty_ledger())
    out = res["projects"].set_index("project_key")
    assert out.at["UMB", "role"] == "umbrella" and out.at["UMB", "unallocated_mw"] == 8200
    assert out.at["UMB", "confirmed_mw"] == 0 and out["confirmed_mw"].sum() == 400
    assert res["umbrella_programmes"].iloc[0]["unallocated_mw"] == 8200
    ops, scen = audit.views(res["projects"], res["partials"])
    assert "UMB" not in set(scen["project_key"]) and "UMB" not in set(ops["project_key"])


def test_policy_programme_capacity_is_recorded_but_not_added(project, p2):
    write_decisions(project, p2, [])
    led = pd.DataFrame([{**{c: np.nan for c in EVIDENCE_COLUMNS}, "evidence_id": "Z1", "project_key": "POLICY:zone",
                         "record_kind": "policy_reference", "field": "programme_capacity_gw", "value": "1.4", "source_id": "s"}])
    res = audit.apply_identity(project, p2, frame([rec("A", 100)]), led)
    assert res["umbrella_programmes"].iloc[0]["programme_mw"] == pytest.approx(1400)
    assert res["projects"]["confirmed_mw"].sum() == 100


def test_unresolved_group_bounds_and_unbounded(project, p2):
    write_decisions(project, p2, [
        {"decision_id": "G1", "decision": "unresolved_group", "record_keys": "R1", "group_id": "UG-1", "anchor_key": "A",
         "relation": "same_asset_possible", "bound_low_mw": "0", "bound_high_mw": "8", "basis": "b", "evidence_ids": "E"},
        {"decision_id": "G2", "decision": "unresolved_group", "record_keys": "R2", "group_id": "UG-2", "anchor_key": "A",
         "relation": "umbrella_contains_possible", "basis": "b", "evidence_ids": "E"}])
    P = frame([rec("A", 80), rec("R1", 8), rec("R2", 1600)])
    res = audit.apply_identity(project, p2, P, empty_ledger())
    out = res["projects"].set_index("project_key")
    assert out.loc[["R1", "R2"], "confirmed_mw"].sum() == 0 and out.loc[["R1", "R2"], "potential_mw"].sum() == 1608
    g = res["unresolved_groups"].set_index("group_id")
    assert bool(g.at["UG-1", "bounded"]) and g.at["UG-1", "potential_additional_high_mw"] == 8
    assert not bool(g.at["UG-2", "bounded"])
    _, scen = audit.views(res["projects"], res["partials"])
    sens = audit.sensitivity(scen, res["unresolved_groups"], res["projects"], res["umbrella_programmes"]).set_index("technology")
    assert sens.at["offshore_wind", "confirmed_pipeline_mw"] == 80          # unresolved never in the confirmed pipeline
    assert sens.at["offshore_wind", "unresolved_bounded_high_mw"] == 8
    assert sens.at["offshore_wind", "unresolved_unbounded_mw"] == 1600     # not added to any bound


# ---------------------------------------------------------------- partial commissioning (F1)
def test_partial_buckets_sum_and_never_in_both_views(project, p2):
    write_decisions(project, p2, [{"decision_id": "P1", "decision": "partial_commissioning", "record_keys": "N",
                                   "bound_low_mw": "5.7", "bound_high_mw": "39.9", "basis": "unit 1 COD", "evidence_ids": "E"}])
    res = audit.apply_identity(project, p2, frame([rec("N", 364.8)]), empty_ledger())
    pa = res["partials"].iloc[0]
    assert pa["operating_mw_2025_verified"] == 5.7 and pa["commissioned_after_2025_verified_mw"] == 0
    assert pa["operating_mw_2025_verified"] + pa["commissioned_after_2025_verified_mw"] + pa["commissioning_period_unresolved_mw"] \
        == pytest.approx(364.8)
    ops, scen = audit.views(res["projects"], res["partials"])
    o, s = ops.set_index("project_key").loc["N"], scen.set_index("project_key").loc["N"]
    assert o["capacity_mw"] == 5.7 and bool(o["operational_by_2025_verified"])
    assert s["capacity_mw"] == pytest.approx(359.1) and not bool(s["operational_by_2025_verified"])
    assert s["scenario_flag"].startswith("allocation_assumption")
    assert o["capacity_mw"] + s["capacity_mw"] == pytest.approx(364.8)


# ---------------------------------------------------------------- reconciliation (S3)
def test_adjustment_ledger_identity_and_types(project, p2):
    base = frame([rec("A", 40), rec("B", 35), rec("UMB", 1000), rec("R", 90, "onshore_wind"), rec("C", 100)])
    write_decisions(project, p2, [
        {"decision_id": "D", "decision": "duplicate", "record_keys": "B", "anchor_key": "A", "basis": "x", "evidence_ids": "E"},
        {"decision_id": "U", "decision": "umbrella_programme", "record_keys": "UMB", "group_id": "U", "basis": "x", "evidence_ids": "E"},
        {"decision_id": "G", "decision": "unresolved_group", "record_keys": "R", "group_id": "G", "basis": "x", "evidence_ids": "E"}])
    after = frame([rec("A", 40), rec("B", 35), rec("UMB", 1000), rec("R", 90, "onshore_wind"), rec("C", 104),
                   rec("NEW", 18, "onshore_wind")])
    P = audit.apply_identity(project, p2, after, empty_ledger())["projects"]
    adj = audit.adjustment_ledger(base, P).set_index("project_key")
    assert adj.at["B", "adjustment_type"] == "duplicate_removed" and adj.at["B", "effect_on_counted_mw"] == -35
    assert adj.at["UMB", "adjustment_type"] == "umbrella_to_unallocated"
    assert adj.at["R", "adjustment_type"] == "unresolved_to_potential"
    assert adj.at["C", "adjustment_type"] == "capacity_revision" and adj.at["C", "effect_on_counted_mw"] == 4
    assert adj.at["NEW", "adjustment_type"] == "new_project"
    for tech, d in adj.groupby("technology"):
        assert d["baseline_mw"].sum() + d["effect_on_counted_mw"].sum() == pytest.approx(d["confirmed_mw_after"].sum())
    assert adj["confirmed_mw_after"].sum() == 40 + 104 + 18


def test_before_after_uses_same_status_definitions():
    base = frame([rec("A", 10, operational_by_2025_tracker=True), rec("B", 20, terminal_state="cancelled"),
                  rec("C", 30, status_summary="unknown (listed)"), rec("D", 40)])
    P = base.assign(role="asset_phase", confirmed_mw=base["capacity_mw"], potential_mw=0.0, excluded_mw=0.0, unallocated_mw=0.0)
    ba = audit.before_after(base, P).set_index("status")
    assert set(ba.index) == {"operational_2025", "terminal", "status_unknown", "pipeline"}
    assert (ba["baseline_mw"] == ba["confirmed_mw"]).all()


# ---------------------------------------------------------------- auction matching
def test_auction_round_excludes_later_failure_records():
    P = frame([rec("W1", 100), rec("W2", 200), rec("F", 300)])
    cols = ["project_key", "milestone", "date", "negative", "source_class", "verification"]
    ms = pd.DataFrame([["W1", "auction_award", "2024-12-20", False, "secondary_press", "secondary_only"],
                       ["W2", "auction_award", "2024-12-20", False, "secondary_press", "secondary_only"],
                       ["F", "auction_award", "2022-12-01", False, "secondary_press", "secondary_only"],
                       ["F", "auction_award", "2024-06-01", True, "secondary_press", "secondary_only"]], columns=cols)
    led = pd.DataFrame([
        {**{c: np.nan for c in EVIDENCE_COLUMNS}, "project_key": "ROUND:2024", "record_kind": "auction_round",
         "field": "offshore_awarded_mw", "value": "300", "source_class": "primary_official"},
        {**{c: np.nan for c in EVIDENCE_COLUMNS}, "project_key": "W1", "field": "auction_award_mw", "value": "100"},
        {**{c: np.nan for c in EVIDENCE_COLUMNS}, "project_key": "W2", "field": "auction_award_mw", "value": "200"}])
    am = audit.auction_matching(P, ms, led).set_index("round_year")
    assert am.at["2024", "matched_project_keys"] == "W1|W2"        # the 2024 failure record does not move F into 2024
    assert am.at["2024", "sum_award_mw_documented"] == 300 and am.at["2024", "official_offshore_awarded_mw"] == 300
    assert am.at["2022", "matched_project_keys"] == "F" and am.at["2022", "awards_later_contradicted"] == "F"


# ---------------------------------------------------------------- discovery locator
def test_discovery_locator_nth_occurrence_and_capacity_check(project, p2, tmp_path, monkeypatch):
    ds = tmp_path / "ds.csv"
    pd.DataFrame({"발전소명": ["김녕", "X", "김녕"], "설비용량(MW)": ["1.5", "20", "11"]}).to_csv(ds, index=False, encoding="utf-8")
    monkeypatch.setattr(audit, "registered", lambda cfg, p2, sid: ds)
    monkeypatch.setattr(audit.pv, "read_meta", lambda path: {"dataset_name": "SYN_20251231", "retrieved_at_utc": "2026-11-10T00:00"})
    d = project["root"] / p2["paths"]["evidence_dir"]
    d.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([["syn", "김녕#2", "onshore_wind", "11", "", "", "new_project", "NEW:a", "b"],
                  ["syn", "김녕#1", "onshore_wind", "11", "", "", "match", "K", "b"],          # wrong capacity -> MISMATCH
                  ["syn", "없음", "onshore_wind", "5", "", "", "match", "K", "b"]],
                 columns=audit.DISCOVERY_COLUMNS).to_csv(d.parent / "discovery_records.csv", index=False)
    ev, log = audit.discovery_evidence(project, p2)
    assert log["located_row"].tolist()[:2] == [3, 1] and pd.isna(log["located_row"].iloc[2])
    assert log["capacity_check"].tolist()[:2] == ["ok", "MISMATCH"]
    assert set(ev["project_key"]) == {"NEW:a"}                     # only the verified record produces evidence
    assert ev.loc[ev["field"] == "capacity_mw", "value"].iloc[0] == 11.0
    assert ev["publication_date"].isna().all()


# ---------------------------------------------------------------- solar boundary (C4)
def test_solar_boundary_unverified_means_no_subtraction():
    ops = frame([rec("S1", 50, "solar_utility", operational_by_2025_verified=True), rec("S2", 30, "solar_utility"),
                 rec("W", 99, "onshore_wind", operational_by_2025_tracker=True)])
    cohorts = pd.DataFrame({"cohort": ["kea_business_use", "named"], "basis": ["official_distributed", "named_projects"],
                            "mw": [1000.0, 50.0]})
    out, b = audit.solar_boundary_treatment(ops, cohorts)
    assert out["mw"].tolist() == [1000.0, 50.0]                 # nothing subtracted from any cohort
    assert out["boundary_status"].iloc[0].startswith("unverified") and out["boundary_status"].iloc[1] == "n/a"
    r = b.iloc[0]
    assert r["kea_boundary_status"] == "unverified" and r["possible_overlap_with_kea_business_use_mw"] == 50
