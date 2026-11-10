"""Project register (Excel): label rules on SYNTHETIC_TEST_ONLY rows, plus reconciliation of the register
built from the committed audited snapshot (read-only; the workbook is written to a temp dir)."""
import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from korea2035 import settings
from korea2035.phase2 import register
from korea2035.phase2.common import load_phase2

REPO = Path(__file__).resolve().parents[1]


def rec(**k):
    r = {"confirmed_mw": 100.0, "operational_by_2025_verified": False, "operational_by_2025_tracker": False,
         "terminal_state": np.nan, "tracker_terminal": np.nan, "status_summary": "tracker_stage_2",
         "stage_evidenced": np.nan, "stage_verified_primary": np.nan, "stage_tracker_floor": 2.0, "gem_status": "pre-construction"}
    r.update(k)
    return r


# ---------------------------------------------------------------- label rules
def test_identity_and_evidence_labels_are_separate():
    assert register.identity_label("asset_phase_partial") == "confirmed unique"
    assert register.identity_label("duplicate") == "duplicate excluded"
    assert register.identity_label("umbrella") == "umbrella"
    assert register.identity_label("unresolved_member") == "unresolved overlap"
    assert register.evidence_label("independent_tracker") == "tracker-only"
    assert register.evidence_label("independent_tracker;primary_official") == "official or developer verified"
    assert register.evidence_label("independent_tracker;secondary_press").startswith("corroborated")
    assert register.evidence_label("primary_official", "unresolved_member") == "unresolved"
    assert register.evidence_label("secondary_press", contradicted="auction_award").endswith("contradicted milestone(s)")
    assert register.is_tracker_only("independent_tracker") and not register.is_tracker_only("independent_tracker;secondary_press")
    assert not register.is_tracker_only("")


def test_delivery_label_uses_evidence_then_tracker_and_never_infers():
    assert register.delivery_label(rec())[0] == "early development"
    assert "tracker status" in register.delivery_label(rec())[1]
    assert register.delivery_label(rec(stage_evidenced=4.0, stage_verified_primary=4.0))[0] == "financed / FID"
    assert register.delivery_label(rec(stage_evidenced=5.0))[1].endswith("(press)")
    assert register.delivery_label(rec(tracker_terminal="shelved"))[0] == "cancelled"
    assert register.delivery_label(rec(operational_by_2025_tracker=True))[1].endswith("(tracker status only)")
    assert register.delivery_label(rec(status_summary="unknown_since_2019-09-30", stage_tracker_floor=np.nan))[0] == "unknown"
    assert register.delivery_label(rec(stage_tracker_floor=np.nan))[0] == "unknown"
    part = {"operating_mw_2025_verified": 5.7}
    assert register.delivery_label(rec(), part)[0] == "under construction"


def test_capacity_measures_additive_and_partial_split():
    keys = ["verified_operational_2025_mw", "tracker_reported_operational_2025_mw", "verified_post2025_mw",
            "conditional_prospective_mw", "terminal_mw"]
    for r in (rec(), rec(operational_by_2025_verified=True), rec(operational_by_2025_tracker=True),
              rec(terminal_state="cancelled"), rec(status_summary="unknown_since_2022-12-31")):
        m = register.capacity_measures(r, None, np.nan)
        assert sum(m[k] for k in keys) == pytest.approx(100.0)
    assert register.capacity_measures(rec(), None, 2027)["verified_post2025_mw"] == 100.0
    assert register.capacity_measures(rec(operational_by_2025_tracker=True), None, np.nan)["verified_operational_2025_mw"] == 0.0
    part = {"operating_mw_2025_verified": 5.7, "commissioned_after_2025_verified_mw": 0.0, "commissioning_period_unresolved_mw": 359.1}
    m = register.capacity_measures(rec(confirmed_mw=364.8), part, np.nan)
    assert m["verified_operational_2025_mw"] == 5.7 and m["verified_post2025_mw"] == 0.0
    assert m["conditional_prospective_mw"] == 359.1 and m["of_which_commissioning_period_unresolved_mw"] == 359.1
    assert sum(m[k] for k in keys) == pytest.approx(364.8)


def test_scenario_reference_points_to_evidence_or_config():
    r = {"cod_basis": "scenario_lead_time_assumption", "scenario": "conservative", "cod_evidence_id": "",
         "uncertainty_flags": "anchor_tracker_status_date;lead_time_from_gem_stage_floor"}
    ref = register.scenario_reference(r, "offshore_wind")
    assert ref.startswith("config/phase2.yaml lead_times_years.offshore_wind.gem_stage_floor.upper")
    assert "anchor_tracker_status_date" in ref
    r = {"cod_basis": "evidence_target_year", "scenario": "central", "cod_evidence_id": "M-NW-4",
         "uncertainty_flags": "target_from_secondary_press"}
    assert register.scenario_reference(r, "offshore_wind") == "evidence M-NW-4 [target_from_secondary_press]"


# ---------------------------------------------------------------- real audited snapshot (read-only)
@pytest.fixture(scope="module")
def built():
    settings.clear_config_cache()
    cfg = settings.load_config(REPO)
    p2 = load_phase2(cfg)
    if not (REPO / p2["paths"]["processed_dir"] / p2["snapshot"]["id"] / "projects.csv").exists():
        pytest.skip("audited snapshot not built")
    inp = register.load_inputs(cfg, p2)
    b = register.build(inp)
    b["checks"] = register.checks(inp, b)
    b["inp"] = inp
    yield b
    settings.clear_config_cache()


def test_register_reconciles_with_audit(built):
    ck = built["checks"]
    assert ck["matches"].all(), ck[~ck["matches"]].to_dict("records")
    ov = built["sheets"]["1 Project Overview"][0][2]
    assert len(ov) == 372 and ov["canonical_project_id"].is_unique
    assert ov["confirmed_counted_mw"].sum() == pytest.approx(built["inp"]["before_after"]["confirmed_mw"].sum(), abs=1e-6)
    assert set(ov["identity"]) == {"confirmed unique"}


def test_non_counted_records_only_in_full_db_and_accounting_sheet(built):
    sh = built["sheets"]
    excluded = set(built["inp"]["P"].loc[~built["inp"]["P"]["role"].isin(register.CONFIRMED), "project_key"])
    assert len(excluded) == 14
    assert not excluded & set(sh["1 Project Overview"][0][2]["canonical_project_id"])
    assert not excluded & set(sh["3 Top 50 Future Projects"][0][2]["canonical_project_id"])
    assert excluded <= set(sh["2 Full Project Database"][0][2]["canonical_project_id"])
    assert excluded <= set(sh["7 Duplicates Umbrellas Overlap"][0][2]["canonical_project_id"])


def test_nakwol_split_and_dates_kept_separate(built):
    ov = built["sheets"]["1 Project Overview"][0][2].set_index("canonical_project_id")
    n = ov.loc["G100000920953"]
    assert n["verified_operational_2025_mw"] == 5.7 and n["of_which_commissioning_period_unresolved_mw"] == pytest.approx(359.1)
    assert n["verified_post2025_mw"] == 0.0 and "allocation_assumption" in n["prospective_basis"]
    # modelled years never appear in published-date fields
    for f in ("published_original_cod", "latest_published_cod", "actual_cod_published"):
        assert ov[f].astype(str).map(lambda v: v == register.ND or "(" in v).all()
    assert ov["scenario_cod_reference_central_primary_verified"].astype(str).map(
        lambda v: v == "" or v.startswith(("evidence", "config/phase2.yaml"))).all()


def test_missing_financial_information_is_labelled_not_zero(built):
    fin = built["sheets"]["6 Investment and Financing"][0][2]
    for c in ("published_project_cost", "financing_commitment_reported", "auction_award_mw", "offtake_arrangement"):
        assert fin[c].notna().all()
        assert not (fin[c].astype(str).isin(["0", "0.0", ""])).any()
    assert (fin["published_project_cost"] == register.ND).any()


def test_top50_shares_and_tracker_only_list(built):
    top = built["sheets"]["3 Top 50 Future Projects"]
    t50, share, trk = top[0][2], top[1][2].set_index("measure"), top[2][2]
    assert len(t50) == 50 and t50["pipeline_mw"].is_monotonic_decreasing
    assert share.at["Top 25", "share_of_confirmed_pipeline_pct"] < share.at["Top 50", "share_of_confirmed_pipeline_pct"] <= 100
    sens = built["inp"]["unresolved_identity_sensitivity"]
    assert share.at["All confirmed non-terminal pipeline", "pipeline_mw"] == pytest.approx(sens["confirmed_pipeline_mw"].sum(), abs=1e-6)
    pipe = built["_pipe"].set_index("canonical_project_id")
    assert pipe.loc[trk["canonical_project_id"], "tracker_only"].all()
    wu = t50[t50["technology"].str.startswith("wind - type unclassified")]
    assert wu["flags"].str.contains("TECHNOLOGY UNCLASSIFIED").all()


def test_research_sheet_covers_unsearched_projects_and_ranks(built):
    res = built["_research"]
    pub = built["inp"]["published_information_audit"]
    assert int(res["material_project_not_yet_searched"].sum()) == int((pub[register.PUB_COLS] == "not_yet_searched").any(axis=1).sum())
    assert res["priority_rank"].tolist() == list(range(1, len(res) + 1))
    assert res["impact_tier"].is_monotonic_increasing
    assert res["first_document_to_search"].astype(bool).all()


def test_workbook_written_with_nine_sheets_and_reproducible(built, tmp_path):
    from openpyxl import load_workbook
    as_of = dt.datetime(2026, 11, 10)
    paths = []
    for i in range(2):
        p = tmp_path / f"r{i}.xlsx"
        register.write(p, built["sheets"], as_of, built["checks"])
        paths.append(p)
    wbs = [load_workbook(p, read_only=True) for p in paths]
    assert len(wbs[0].sheetnames) == (10 if built["inp"].get("phase2b") is not None else 9)
    for name in wbs[0].sheetnames:
        a = [tuple(r) for r in wbs[0][name].iter_rows(values_only=True)]
        b = [tuple(r) for r in wbs[1][name].iter_rows(values_only=True)]
        assert a == b, name
