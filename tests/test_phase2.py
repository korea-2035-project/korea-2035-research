"""Phase 2 rules on SYNTHETIC_TEST_ONLY data: evidence, crosswalk, milestones, stages, scenarios,
reconciliation, quote verification and importers."""
import copy

import numpy as np
import pandas as pd
import pytest

from korea2035.phase2 import evidence, projects, reconcile, scenarios, sources
from korea2035.phase2.common import EVIDENCE_COLUMNS, load_phase2, norm_name


@pytest.fixture
def p2(project):
    return load_phase2(project)


def ev(**k):
    r = {c: np.nan for c in EVIDENCE_COLUMNS}
    r.update(k)
    return r


def ms_frame(rows):
    cols = ["project_key", "milestone", "value", "date", "date_precision", "verification", "source_class",
            "publication_date", "evidence_id", "negative"]
    return pd.DataFrame([{**dict(zip(cols, [np.nan] * len(cols))), **r} for r in rows], columns=cols)


def proj(key="P1", **k):
    base = {"project_key": key, "project_name": key, "technology": "offshore_wind", "capacity_mw": 100.0,
            "gem_status": "pre-construction", "genco_reference_date": np.nan, "_off_status": [],
            "source_classes": "independent_tracker", "gem_status_as_of": "2025-06-01", "tracker_start_year": np.nan}
    base.update(k)
    return base


# ---------------------------------------------------------------- GENCO date quality
def test_genco_date_quality_rules():
    collapsed = pd.DataFrame({"s": ["2025-01-02", "2025-03-04", "2025-05-06"], "e": ["2025-02-01", "2025-06-01", "2025-07-01"]})
    assert evidence.genco_date_quality(collapsed, "s", "e")[0] is False
    backwards = pd.DataFrame({"s": ["2012-05", "2016-01", "2020-03"], "e": ["2013-01", "2015-12", "2021-01"]})
    ok, why = evidence.genco_date_quality(backwards, "s", "e")
    assert not ok and "completion before construction" in why
    spread = pd.DataFrame({"s": [None, "2016-01", None], "e": ["2012-12", "2017-12", "2020-11"]})
    assert evidence.genco_date_quality(spread, "s", "e")[0] is True


# ---------------------------------------------------------------- crosswalk
def test_crosswalk_equity_multi_target_and_portfolio():
    led = pd.DataFrame([
        ev(evidence_id="a:cap", project_key="GENCO:x:row1", field="capacity_mw", value=7.5, record_kind="project_attribute"),
        ev(evidence_id="b:cap", project_key="GENCO:x:row2", field="capacity_mw", value=98, record_kind="project_attribute"),
        ev(evidence_id="b:cod", project_key="GENCO:x:row2", field="cod", value="2023-03", record_kind="milestone"),
        ev(evidence_id="c:cap", project_key="GENCO:x:row3", field="capacity_mw", value=103.7, record_kind="project_attribute"),
    ])
    cw = pd.DataFrame([
        {"source_key": "GENCO:x:row1", "project_key": "G1", "decision": "match_equity_share", "basis": "stake"},
        {"source_key": "GENCO:x:row2", "project_key": "G2|G3", "decision": "match_project_total", "basis": "two phases"},
        {"source_key": "GENCO:x:row3", "project_key": "", "decision": "exclude_portfolio", "basis": "nationwide"},
    ])
    out, _ = projects.apply_crosswalk(led.copy(), cw)
    g1 = out[out["project_key"] == "G1"]
    assert set(g1["field"]) == {"genco_equity_mw"}                    # equity never read as capacity
    assert set(out.loc[out["project_key"].isin(["G2", "G3"]), "field"]) == {"project_total_capacity_mw", "cod"}
    assert out["evidence_id"].is_unique                                  # multi-target ids suffixed
    assert out["project_key"].astype(str).str.startswith("EXCLUDED:").sum() == 1
    assert not (out["project_key"] == "GENCO:x:row2").any()


def test_norm_name_strips_generic_words():
    assert norm_name("Sinan Wui wind farm") == norm_name("sinan wui offshore wind farm (phase 1)")
    assert norm_name("신안우이해상풍력") == "신안우이"


# ---------------------------------------------------------------- stages and milestones
def test_licence_alone_is_not_permitted(p2):
    m = ms_frame([{"project_key": "P1", "milestone": "licence", "value": "granted", "date": "2020",
                   "verification": "verified", "negative": False}])
    out = projects.classify(p2, pd.DataFrame([proj()]), m, "2026-11-30").iloc[0]
    assert out["stage_evidenced"] == 1 and out["stage_verified_primary"] == 1
    assert "construction_plan_approval" in out["milestones_missing"]


def test_award_does_not_imply_permits_or_fid(p2):
    m = ms_frame([{"project_key": "P1", "milestone": "auction_award", "value": "awarded", "date": "2024-12-19",
                   "verification": "secondary_only", "negative": False}])
    out = projects.classify(p2, pd.DataFrame([proj()]), m, "2026-11-30").iloc[0]
    assert out["milestones_evidenced"] == "auction_award"
    for missing in ("eia", "grid_connection", "financing_fid", "construction_plan_approval"):
        assert missing in out["milestones_missing"]
    assert out["evidence_level"] == "discovered"                        # press only != verified


def test_later_failure_supersedes_award(p2):
    m = ms_frame([{"project_key": "P1", "milestone": "auction_award", "value": "awarded", "date": "2024-12-19",
                   "verification": "secondary_only", "negative": False},
                  {"project_key": "P1", "milestone": "auction_award", "value": "failed", "date": "2026-01-08",
                   "verification": "secondary_only", "negative": True}])
    out = projects.classify(p2, pd.DataFrame([proj()]), m, "2026-11-30").iloc[0]
    assert pd.isna(out["stage_evidenced"]) and out["milestones_contradicted"] == "auction_award"


def test_terminal_statement_after_award_and_tracker_never_creates_milestones(p2):
    m = ms_frame([{"project_key": "P1", "milestone": "auction_award", "value": "awarded", "date": "2023-12-20",
                   "verification": "verified", "negative": False}])
    p = proj(_off_status=[{"value": "cancelled", "date_value": "2025-03-01", "evidence_id": "x"}])
    out = projects.classify(p2, pd.DataFrame([p]), m, "2026-11-30").iloc[0]
    assert out["status_summary"] == "terminal:cancelled"
    t = projects.classify(p2, pd.DataFrame([proj("P2", gem_status="construction")]), ms_frame([]), "2026-11-30").iloc[0]
    assert pd.isna(t["stage_evidenced"]) and t["stage_tracker_floor"] == 5 and t["evidence_level"] == "discovered"


def test_stale_genco_status_not_carried_forward(p2):
    p = proj(genco_reference_date="2022-12-31", source_classes="primary_official", gem_status=np.nan)
    out = projects.classify(p2, pd.DataFrame([p]), ms_frame([]), "2026-11-30").iloc[0]
    assert out["status_summary"] == "unknown_since_2022-12-31" and out["evidence_level"] == "existence_verified"


# ---------------------------------------------------------------- scenarios
def _scen_inputs(p2):
    P = projects.classify(p2, pd.DataFrame([proj("BUILD"), proj("AWARD"), proj("LIC"), proj("DEAD")]), ms_frame([
        {"project_key": "BUILD", "milestone": "construction_start", "value": "started", "date": "2026-07-16", "verification": "verified", "negative": False},
        {"project_key": "AWARD", "milestone": "auction_award", "value": "awarded", "date": "2025-09-01", "verification": "secondary_only", "negative": False},
        {"project_key": "LIC", "milestone": "licence", "value": "granted", "date": "2019", "verification": "verified", "negative": False},
        {"project_key": "LIC", "milestone": "eia", "value": "in_consultation", "date": "2021", "verification": "verified", "negative": False},
    ]), "2026-11-30")
    P["terminal_state"] = P["terminal_state"].astype(object)
    P.loc[P["project_key"] == "DEAD", "terminal_state"] = "cancelled"
    ms = ms_frame([
        {"project_key": "BUILD", "milestone": "construction_start", "value": "started", "date": "2026-07-16", "verification": "verified", "negative": False},
        {"project_key": "AWARD", "milestone": "auction_award", "value": "awarded", "date": "2025-09-01", "verification": "secondary_only", "negative": False},
        {"project_key": "LIC", "milestone": "licence", "value": "granted", "date": "2019", "verification": "verified", "negative": False},
        {"project_key": "LIC", "milestone": "eia", "value": "in_consultation", "date": "2021", "verification": "verified", "negative": False},
    ])
    ch = pd.DataFrame([{"project_key": "BUILD", "type": "announced_cod", "stated_date": "2029-01", "date_precision": "month",
                        "source_class": "primary_official", "publication_date": "2026-07-16", "retrieval_date": "2026-11-09",
                        "evidence_id": "E1"}])
    return P, ms, ch


def test_scenario_inclusion_monotonic_and_cod_basis(p2):
    P, ms, ch = _scen_inputs(p2)
    a = scenarios.assign(p2, P, ms, ch)
    assert not scenarios.monotonic_issues(a)
    pv = a[a["evidence_basis"] == "primary_verified"]
    assert set(pv[pv["scenario"] == "conservative"]["project_key"]) == {"BUILD"}
    assert "AWARD" not in set(pv["project_key"])                       # press-only award excluded from primary basis
    assert "AWARD" in set(a[(a["evidence_basis"] == "incl_secondary_press") & (a["scenario"] == "central")]["project_key"])
    assert "LIC" in set(pv[pv["scenario"] == "accelerated"]["project_key"]) and "LIC" not in set(pv[pv["scenario"] == "central"]["project_key"])
    assert "DEAD" not in set(a["project_key"])
    b = pv[(pv["project_key"] == "BUILD")].iloc[0]
    assert b["commissioning_year"] == 2029 and b["cod_basis"] == "evidence_target_year"
    aw = a[(a["project_key"] == "AWARD") & (a["scenario"] == "central")].iloc[0]
    assert aw["cod_basis"] == "scenario_lead_time_assumption" and aw["commissioning_year"] == 2025 + 5


def test_overdue_reset_and_post_horizon(p2):
    P, ms, ch = _scen_inputs(p2)
    ch = pd.concat([ch, pd.DataFrame([{"project_key": "AWARD", "type": "announced_cod", "stated_date": "2024", "date_precision": "year",
                                       "source_class": "secondary_press", "publication_date": "2023-01-01", "retrieval_date": "2026-11-09",
                                       "evidence_id": "E2"}])])
    q = copy.deepcopy(p2)
    q["lead_times_years"]["offshore_wind"]["licence"]["upper"] = 30
    a = scenarios.assign(q, P, ms, ch)
    aw = a[(a["project_key"] == "AWARD") & (a["evidence_basis"] == "incl_secondary_press")].iloc[0]
    assert aw["commissioning_year"] == 2026 and "overdue_target_2024_reset_to_2026" in aw["uncertainty_flags"]
    an = scenarios.annual(q, a, {"conservative": 0, "central": 0, "accelerated": 0}, {"offshore_wind": 100.0, "onshore_wind": 0, "solar_utility": 0})
    tr = an["trajectories"]
    first = tr[(tr["evidence_basis"] == "primary_verified") & (tr["scenario"] == "conservative") & (tr["technology"] == "offshore_wind")]
    assert first.iloc[0]["base_2025_mw"] == 100.0                      # trajectories start at IRENA 2025
    assert (an["annual_additions"]["year"] == "post_horizon").any()


# ---------------------------------------------------------------- reconciliation
def test_negative_residual_requires_investigation(project, p2, monkeypatch):
    irena = pd.DataFrame([{"technology": t, "year": 2025, "irena_mw": v} for t, v in
                          (("offshore_wind", 100.0), ("onshore_wind", 1000.0), ("solar_utility", 1000.0))])
    monkeypatch.setattr(reconcile, "irena_capacity", lambda cfg: irena)
    P = pd.DataFrame([{"technology": "offshore_wind", "capacity_mw": 150.0, "operational_by_2025_verified": True,
                       "operational_by_2025_tracker": False}])
    out = reconcile.reconcile_2025(project, p2, P)["reconcile_2025"].set_index("technology")
    assert out.loc["offshore_wind", "phase3_suitability"] == "unsuitable_pending_resolution"   # no record -> not suitable
    assert out.loc["offshore_wind", "residual_irena_minus_named_mw"] == -50.0
    inv = project["root"] / "data/phase2/investigations.csv"
    inv.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([{"investigation_id": "I1", "technology": "offshore_wind", "conclusion": "timing_difference", "gap_mw": ""}]).to_csv(inv, index=False)
    out = reconcile.reconcile_2025(project, p2, P)["reconcile_2025"].set_index("technology")
    assert out.loc["offshore_wind", "phase3_suitability"] == "suitable"
    pd.DataFrame([{"investigation_id": "I1", "technology": "offshore_wind", "conclusion": "double_counting", "gap_mw": ""}]).to_csv(inv, index=False)
    out = reconcile.reconcile_2025(project, p2, P)["reconcile_2025"].set_index("technology")
    assert out.loc["offshore_wind", "phase3_suitability"] == "blocked_double_counting"


# ---------------------------------------------------------------- ledger validation and quotes
def test_ledger_rejects_non_iso_dates_and_unarchived_sources():
    led = pd.DataFrame([ev(evidence_id="x", record_kind="milestone", source_class="primary_official",
                           publication_date="March 2026", source_id="nowhere", retrieval_date="2026-11-09")])
    issues = " ".join(evidence.validate_ledger(led, []))
    assert "non-ISO publication_date" in issues and "unarchived" in issues


def test_quote_verification_against_archive(project, p2):
    html = "<html><body><p>국내 최초   상업용 해상풍력 단지</p></body></html>".encode()
    sources.archive(project, p2, "SYNTH_src", "s.html", html, {"retrieved_at_utc": "2026-11-09T00:00:00+00:00"},
                    {"publisher": "SYNTHETIC_TEST_ONLY", "source_class": "primary_official"})
    led = pd.DataFrame([ev(evidence_id="q1", source_id="SYNTH_src", quote="국내 최초 상업용 해상풍력", collected_by="manual:test"),
                        ev(evidence_id="q2", source_id="SYNTH_src", quote="존재하지 않는 문장", collected_by="manual:test")])
    v = evidence.verify_quotes(project, p2, led).set_index("evidence_id")["quote_status"]
    assert v["q1"] == "found" and v["q2"] == "not_found"


# ---------------------------------------------------------------- importers
def test_gem_import_requires_cc_by(project, tmp_path):
    def write(path, about):
        with pd.ExcelWriter(path) as xw:
            pd.DataFrame([[about]]).to_excel(xw, sheet_name="About", index=False, header=False)
            pd.DataFrame([{"Country/Area": "South Korea", "Project Name": "SYNTHETIC_TEST_ONLY", "Phase Name": "--",
                           "Capacity (MW)": 10, "Status": "operating", "Start year": 2020, "GEM phase ID": "G1",
                           "GEM location ID": "L1", "Date Last Researched": "2026/01/01", "Installation Type": "Onshore"}]
                         ).to_excel(xw, sheet_name="Data", index=False)
        return path
    with pytest.raises(sources.ImportCheckError):
        sources.import_gem(project, "wind", write(tmp_path / "bad.xlsx", "Global Wind Power Tracker. All rights reserved."))
    path, status = sources.import_gem(project, "wind", write(tmp_path / "ok.xlsx",
                                      "Global Wind Power Tracker. Distributed under a Creative Commons Attribution 4.0 license"))
    assert status == "downloaded" and path.exists()
    dep = sources.load_dependencies(project, load_phase2(project)).set_index("dependency_id")
    assert dep.loc["gem_wind", "status"] == "received" and dep.loc["kea_2025_statistics", "status"] == "outstanding"
