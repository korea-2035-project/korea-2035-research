import pandas as pd

from korea2035.cli import run_process
from korea2035.processing.baseline import run_windows, window_comparison
from korea2035.settings import out_path
from korea2035.validation.integrity import run_checks


def _statuses(checks):
    return {c.name: c.status for c in checks}


def test_checks_pass_on_synthetic_pipeline(ember_project):
    run_process(ember_project)
    st = _statuses(run_checks(ember_project))
    for name in ("nuclear_not_renewable", "aggregates_not_counted_as_components", "share_within_0_100",
                 "unit_conversion_mw_gw", "total_equals_sum_of_components", "renewables_equal_ember_aggregate",
                 "baseline_one_row_per_year", "no_duplicate_observations", "schema:baseline"):
        assert st[name] == "pass", name
    assert st["generation_coverage_complete"] == "warn"            # gaps reported, not filled
    assert st["capacity_primary_source_irena"] == "warn"
    assert all(v == "pass" for k, v in st.items() if k.startswith("hash:"))


def test_hash_tamper_detected(ember_project):
    run_process(ember_project)
    raw = next((ember_project["root"] / "data/raw/ember").glob("*.csv"))
    raw.write_text(raw.read_text() + "\n")
    st = _statuses(run_checks(ember_project))
    assert any(k.startswith("hash:") and v == "fail" for k, v in st.items())


def test_nuclear_misclassification_detected(ember_project):
    run_process(ember_project)
    p = out_path(ember_project, "generation")
    g = pd.read_csv(p)
    g.loc[g["electricity_source"] == "nuclear", "is_renewable"] = True
    g.to_csv(p, index=False)
    assert _statuses(run_checks(ember_project))["nuclear_not_renewable"] == "fail"


def test_window_sample_sizes(ember_project):
    res = run_process(ember_project)
    wc, reg = window_comparison(ember_project, res["base"]["baseline"])
    share = wc[wc["metric"] == "renewable_share_pct__average_annual_change"].set_index("window")
    assert share.loc["long_term", "n_observations"] == 2 and share.loc["long_term", "n_expected"] == 26
    assert share.loc["recent", "n_observations"] == 0 and pd.isna(share.loc["recent", "value"])
    # 2000 -> 2001: 12% -> 10% over 1 year
    assert share.loc["long_term", "value"] == -2.0
    assert reg.set_index("window").loc["long_term", "n"] == 2   # OLS not run on <3 obs
    assert "slope_pp_per_year" not in reg.columns or pd.isna(reg.set_index("window").loc["long_term"].get("slope_pp_per_year"))
