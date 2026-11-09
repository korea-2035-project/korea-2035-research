"""IRENA statistics-extract ingestion, technology hierarchy, double counting, capacity factors,
capacity reconciliation and readiness logic. All data SYNTHETIC_TEST_ONLY."""
import copy
import json

import numpy as np
import pandas as pd
import pytest
import requests

from conftest import extract_base, write_extract
from korea2035 import provenance as pv
from korea2035.cli import run_process
from korea2035.download import CACHED, DOWNLOADED, irena
from korea2035.processing import capacity, capacity_factors as cfm
from korea2035.settings import out_path
from korea2035.validation import report
from korea2035.validation.integrity import Check, run_checks


def _st(checks):
    return {c.name: c.status for c in checks}


# ---------------------------------------------------------------- parsing
def test_extract_parse_country_grid_sum_and_metric(project, tmp_path):
    p = write_extract(tmp_path / "extract.xlsx")
    parsed = irena.parse_export(project, p)
    assert "SYNTHETIC_OTHER" not in parsed.to_string() and 999.0 not in parsed["installed_capacity_mw"].tolist()
    on = parsed[(parsed["original_technology"] == "Onshore wind energy") & (parsed["year"] == 2000)]
    assert len(on) == 1 and on["installed_capacity_mw"].iloc[0] == 12.0 and on["grid_connection"].iloc[0] == "All"
    assert parsed.attrs["grid_types"] == ["OffGrid", "OnGrid"]
    assert (parsed["metric"] == "Electrical Capacity").all()
    assert "Solid biofuels" in set(parsed["original_technology"])          # whitespace normalised
    assert set(parsed["year"]) == {2000, 2001}


def test_extract_wrong_unit_rejected(project, tmp_path):
    p = write_extract(tmp_path / "gw.xlsx", unit="Gigawatt")
    with pytest.raises(irena.IRENAImportError, match="unit"):
        irena.parse_export(project, p)


def test_extract_grid_sum_strict_on_missing_value(project, tmp_path):
    base = extract_base()
    base[("Onshore wind energy", "OffGrid")][2001] = np.nan                # explicit missing value
    parsed = irena.parse_export(project, write_extract(tmp_path / "na.xlsx", base))
    v = parsed[(parsed["original_technology"] == "Onshore wind energy") & (parsed["year"] == 2001)]
    assert v["installed_capacity_mw"].isna().all()                         # no partial grid sum


# ---------------------------------------------------------------- hierarchy roles
def test_roles_nested_categories(project):
    labels = ["Renewable energy", "Solar energy", "Solar photovoltaic", "On-grid solar photovoltaic",
              "Solar thermal energy", "Concentrated solar power", "Solid biofuels", "Other solid biofuels",
              "Renewable waste", "Renewable municipal waste", "Pumped hydro", "Mystery energy"]
    r = capacity.irena_roles(project, labels)
    assert r["Solar photovoltaic"][:2] == ("component", "solar")
    assert r["Concentrated solar power"][:2] == ("component", "solar")
    assert r["Solar thermal energy"][0] == "aggregate"                     # parent of CSP, never summed
    assert r["On-grid solar photovoltaic"] == ("subcomponent", "solar", True)
    assert r["Other solid biofuels"][0] == "subcomponent"
    assert r["Renewable municipal waste"][0] == "subcomponent"
    assert r["Pumped hydro"] == ("excluded", "other_nonrenewable", False)
    assert r["Mystery energy"][0] == "unresolved"


def test_subcomponent_promoted_only_when_parent_absent(project):
    assert capacity.irena_roles(project, ["Renewable municipal waste"])["Renewable municipal waste"][:2] == \
        ("component", "bioenergy")
    assert capacity.irena_roles(project, ["Renewable municipal waste", "Renewable waste"])[
        "Renewable municipal waste"][0] == "subcomponent"


# ---------------------------------------------------------------- end-to-end with Ember
def _with_extract(cfg, tmp_path, base=None):
    irena.import_export(cfg, write_extract(tmp_path / "extract.xlsx", base))
    return run_process(cfg)


def test_extract_primary_no_double_counting(ember_project, tmp_path):
    res = _with_extract(ember_project, tmp_path)
    cap = res["cap"]
    assert not cap["interim"] and cap["primary_source_id"].startswith("irena")
    b = cap["baseline"].set_index("year")
    assert b.loc[2000, "total_renewable_capacity_gw"] == pytest.approx(0.194)   # reported 'Renewable energy'
    assert b.loc[2000, "total_renewable_component_sum_gw"] == pytest.approx(0.194)
    assert b.loc[2000, "solar_capacity_gw"] == pytest.approx(0.105)
    assert b.loc[2000, "wind_capacity_gw"] == pytest.approx(0.015)              # OffGrid included once
    assert b.loc[2000, "bioenergy_capacity_gw"] == pytest.approx(0.024)          # not 0.048
    assert b.loc[2001, "solar_net_additions_gw"] == pytest.approx(0.05)
    assert np.isnan(b.loc[2000, "solar_net_additions_gw"])                       # no 1999 in extract
    h = cap["hierarchy"]
    assert len(h) > 0 and (h["status"] == "pass").all()
    st = _st(run_checks(ember_project))
    for name in ("irena_labels_resolved", "irena_pumped_hydro_excluded", "irena_total_equals_component_sum",
                 "irena_hierarchy_consistent", "capacity_primary_source_irena", "schema:irena_hierarchy_check"):
        assert st[name] == "pass", name


def test_double_counting_detected_by_integrity(ember_project, tmp_path):
    bad = copy.deepcopy(ember_project["mapping"])
    bad["irena"]["components"]["Other solid biofuels"] = "bioenergy"          # wrong: child also summed
    del bad["irena"]["subcomponents"]["Other solid biofuels"]
    cfg = {**ember_project, "mapping": bad}
    _with_extract(cfg, tmp_path)
    assert _st(run_checks(cfg))["irena_total_equals_component_sum"] == "fail"


def test_unresolved_label_with_value_fails(ember_project, tmp_path):
    base = extract_base()
    base[("Mystery energy", "OnGrid")] = {2000: 7.0, 2001: 7.0}
    _with_extract(ember_project, tmp_path, base)
    st = _st(run_checks(ember_project))
    assert st["irena_labels_resolved"] == "fail"


def test_hierarchy_missing_observation_and_incomplete(project):
    parsed = pd.DataFrame({
        "year": [2000, 2000, 2000, 2001, 2001, 2002, 2002, 2002],
        "original_technology": ["Wind energy", "Onshore wind energy", "Offshore wind energy",
                                "Wind energy", "Onshore wind energy",                 # offshore row absent
                                "Wind energy", "Onshore wind energy", "Offshore wind energy"],
        "grid_connection": "All", "metric": "Electrical Capacity",
        "installed_capacity_mw": [15.0, 12.0, 3.0, 25.0, 20.0, 30.0, 25.0, np.nan],
    })
    h = capacity.irena_hierarchy_check(project, parsed).set_index("year")
    assert h.loc[2000, "status"] == "pass"
    assert h.loc[2001, "status"] == "difference_review" and h.loc[2001, "cause"] == "missing_observation"
    assert h.loc[2001, "difference_mw"] == 5.0                                  # source values untouched
    assert h.loc[2002, "status"] == "incomplete" and np.isnan(h.loc[2002, "computed_children_sum_mw"])


def test_hierarchy_rounding_classification(project):
    parsed = pd.DataFrame({"year": [2000] * 3, "grid_connection": "All", "metric": "Electrical Capacity",
                           "original_technology": ["Wind energy", "Onshore wind energy", "Offshore wind energy"],
                           "installed_capacity_mw": [16.0, 12.0, 3.0]})            # integers -> bound 1.5 MW
    r = capacity.irena_hierarchy_check(project, parsed).iloc[0]
    assert r["status"] == "difference_review" and r["cause"] == "rounding"


# ---------------------------------------------------------------- capacity factors
def test_capacity_factor_formulas():
    assert cfm.hours_in_year(2023) == 8760 and cfm.hours_in_year(2024) == 8784 and cfm.hours_in_year(2000) == 8784
    assert cfm.cf_end_of_year(8.76, 10.0, 8760) == pytest.approx(0.1)          # 8.76 TWh*1000/(10 GW*8760 h)
    assert cfm.cf_avg_capacity(8.784, 5.0, 15.0, 8784) == pytest.approx(0.1)   # avg capacity 10 GW, leap year
    assert cfm.cf_end_of_year(8.784, 10.0, 8784) == pytest.approx(0.1)
    assert np.isnan(cfm.cf_end_of_year(1.0, 0.0, 8760))
    assert np.isnan(cfm.cf_avg_capacity(1.0, np.nan, 10.0, 8760))


def test_capacity_factor_table(project):
    b = pd.DataFrame({"year": [2023, 2024], "solar_generation_twh": [8.76, 13.176], "solar_capacity_gw": [10.0, 20.0],
                      "wind_generation_twh": [np.nan, 5.0], "wind_capacity_gw": [1.0, 1.0],
                      "generation_source_id": "e", "capacity_source_id": "i", "capacity_is_interim": False})
    t = cfm.build(project, b).set_index(["technology", "year"])
    assert t.loc[("solar", 2023), "cf_end_of_year"] == pytest.approx(0.1)
    assert np.isnan(t.loc[("solar", 2023), "cf_avg_capacity"])                  # no prior year
    assert "no_prior_year" in t.loc[("solar", 2023), "review_flag"]
    assert t.loc[("solar", 2024), "hours_in_year"] == 8784
    assert t.loc[("solar", 2024), "cf_avg_capacity"] == pytest.approx(13.176e3 / (15.0 * 8784))
    assert t.loc[("solar", 2024), "cf_end_of_year_pct"] == pytest.approx(100 * 13.176e3 / (20.0 * 8784))
    assert "outside_screen" in t.loc[("wind", 2024), "review_flag"]             # 5 TWh/1 GW = 57% > 45%
    assert np.isnan(t.loc[("wind", 2023), "cf_end_of_year"])                    # missing generation -> NA


# ---------------------------------------------------------------- capacity reconciliation
def test_capacity_reconciliation_zero_denominator(project, monkeypatch):
    from korea2035.validation import reconciliation
    years = list(range(2000, 2026))
    irena_b = pd.DataFrame({"year": years, **{f"{t}_capacity_gw": 1.0 for t in ("solar", "wind", "hydro", "bioenergy", "total_renewable")},
                            **{f"{t}_component_sum_gw": 1.0 for t in ("solar", "wind", "hydro", "bioenergy", "total_renewable")}})
    irena_b.loc[irena_b["year"] == 2005, "solar_capacity_gw"] = 0.0
    ember_b = irena_b.copy()
    ember_b[[c for c in ember_b if c.endswith("_capacity_gw")]] = 1.1
    monkeypatch.setattr(capacity, "baseline_capacity", lambda *a, **k: ember_b)
    cr = reconciliation.capacity_reconciliation(project, {"interim": False, "baseline": irena_b, "alternative": object()})
    s = cr[cr["technology"] == "solar"].set_index("year")
    assert np.isnan(s.loc[2005, "ember_vs_irena_pct"]) and s.loc[2005, "ember_minus_irena_gw"] == pytest.approx(1.1)
    assert s.loc[2006, "ember_vs_irena_pct"] == pytest.approx(10.0)
    assert s["kpx_gw"].isna().all()                                            # no KPX file in this project


# ---------------------------------------------------------------- download + provenance
class _Resp:
    def __init__(self, content):
        self.status_code, self.content = 200, content
        self.headers = {"Last-Modified": "Tue, 31 Mar 2026 17:21:12 GMT", "ETag": "synthetic-etag",
                        "Content-Type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}


def test_extract_download_archive_cached_and_dates(project, tmp_path):
    content = write_extract(tmp_path / "x.xlsx").read_bytes()
    calls = []

    class S:
        def request(self, method, url, **k):
            calls.append(url)
            return _Resp(content)

    r1 = irena.download(project, session=S())
    assert r1.status == DOWNLOADED and calls == [project["sources"]["irena"]["extract_url"]]
    r2 = irena.download(project, session=S())
    assert r2.status == CACHED and len(calls) == 1                              # offline re-run
    r3 = irena.download(project, refresh=True, session=S())
    assert r3.status == CACHED                                                  # identical bytes, no overwrite
    path = irena.current_file(project)
    assert path.read_bytes() == content                                         # archived unchanged
    row = pv.current_source(out_path(project, "sources_register"), "irena_irenastat_capacity")
    assert row["publication_date"] == "" and row["publication_year"] == "2026"
    assert row["sha256"] == pv.sha256_file(path)
    meta = pv.read_meta(path)
    assert meta["http_last_modified"] == "Tue, 31 Mar 2026 17:21:12 GMT" and meta["http_etag"] == "synthetic-etag"
    assert "publication_date" not in meta


def test_extract_unreachable_falls_back_to_manual(project):
    class S:
        def request(self, *a, **k):
            raise requests.ConnectTimeout("synthetic")
    project["sources"]["http"].update({"retries": 1, "backoff_seconds": 0})
    r = irena.download(project, session=S())
    assert r.status == "manual_download_required" and "extract unavailable" in r.message


def test_register_rejects_non_date_publication_date(tmp_path):
    with pytest.raises(ValueError):
        pv.register_source(tmp_path / "s.csv", {"source_id": "x", "local_path": "a", "sha256": "0",
                                                "publication_date": "2026 (year only)"})


# ---------------------------------------------------------------- readiness
def test_readiness_states():
    ok = {s: {"status": "cached"} for s in ("ember_yearly_electricity", "irena_irenastat_capacity", "kpx_a")}
    exp = list(ok)
    passing = [Check("a", "pass")]
    issue = [{"id": "solar_2025", "title": "t", "status": "open"}]
    assert report.readiness(ok, passing, [], exp)[0] == "COMPLETE"
    assert report.readiness(ok, passing, issue, exp)[0] == report.READY_OPEN
    assert report.readiness(ok, passing + [Check("w", "warn")], [], exp)[0] == report.READY_OPEN
    assert report.readiness(ok, passing + [Check("f", "fail")], [], exp)[0] == "BLOCKED"
    partial = {**ok, "irena_irenastat_capacity": {"status": "manual_download_required"}}
    assert report.readiness(partial, passing, [], exp)[0] == "PARTIAL"
    assert report.readiness({"ember_yearly_electricity": {"status": "cached"}}, passing, [], exp)[0] == "PARTIAL"


def test_open_issues_configured(project):
    ids = {i["id"] for i in report.open_issues(project)}
    assert {"ember_2025_solar_generation", "bioenergy_ember_vs_kpx"} <= ids
