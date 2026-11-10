"""Section 3.1 chart data: check every value against the archived sources and formulas."""
import hashlib
from pathlib import Path

import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results/section3_1_historical_trend"


def rd(name):
    p = OUT / name
    if not p.exists():
        pytest.skip(f"{name} missing; run scripts/build_section3_1_data.py")
    return pd.read_csv(p)


@pytest.fixture(scope="module")
def T():
    return rd("renewable_share_2000_2035.csv").set_index("year")


@pytest.fixture(scope="module")
def C():
    return rd("growth_calculations.csv").set_index("metric")["value"]


def ember():
    r = pd.read_csv(REPO / "data/raw/ember/release_generation_yearly_global__08932763076f.csv", low_memory=False,
                    usecols=["ISO 3 code", "Year", "Electricity source", "Share of generation (%)"])
    r = r[(r["ISO 3 code"] == "KOR") & (r["Electricity source"] == "Renewables") & r["Year"].between(2000, 2025)]
    return r.set_index("Year")["Share of generation (%)"]


def test_actual_equals_ember_raw(T):
    e = ember()
    assert len(e) == 26
    for y, v in e.items():
        assert T.at[y, "actual_share_pct"] == pytest.approx(v, abs=1e-9)


def test_actual_and_projection_separated(T):
    assert T.loc[2026:2035, "actual_share_pct"].isna().all()
    for c in ("historical_extrapolation_pct", "required_pathway_pct"):
        assert T.loc[2000:2024, c].isna().all() and T.loc[2025:2035, c].notna().all()
        assert T.at[2025, c] == T.at[2025, "actual_share_pct"]
    for c in ("government_plan_2035_pct", "ndc_target_2035_pct"):
        assert T[c].notna().sum() == 1 and T[c].notna().idxmax() == 2035
    assert T["government_plan_2030_optional_pct"].notna().sum() == 1 and T["government_plan_2030_optional_pct"].notna().idxmax() == 2030
    assert (T.loc[2000:2024, "data_category"] == "actual (Ember)").all()


def test_headline_calculations(T, C):
    s20, s25 = T.at[2020, "actual_share_pct"], T.at[2025, "actual_share_pct"]
    rate = (s25 - s20) / 5
    assert float(C["recent_mean_annual_change_2020_2025"]) == pytest.approx(rate, abs=1e-4) == pytest.approx(0.6908, abs=1e-4)
    assert float(C["extrapolated_share_2035"]) == pytest.approx(s25 + 10 * rate, abs=1e-3) == pytest.approx(17.362, abs=1e-3)
    assert T.at[2035, "historical_extrapolation_pct"] == pytest.approx(17.362, abs=1e-3)
    req = (30 - s25) / 10
    assert float(C["required_annual_increase_to_30pct"]) == pytest.approx(req, abs=1e-4) == pytest.approx(1.9546, abs=1e-4)
    assert float(C["acceleration_factor"]) == pytest.approx(req / rate, abs=1e-3) == pytest.approx(2.83, abs=0.005)
    assert float(C["gap_to_30pct_in_2035"]) == pytest.approx(12.638, abs=1e-3)
    assert T.at[2035, "required_pathway_pct"] == 30.0
    assert C["check_approximately_17pct_in_2035"] == "yes"


def test_government_figures():
    T = rd("renewable_share_2000_2035.csv").set_index("year")
    assert T.at[2035, "government_plan_2035_pct"] == pytest.approx(round(100 * 179.9 / 691.5, 3))
    assert T.at[2030, "government_plan_2030_optional_pct"] == pytest.approx(round(100 * 120.9 / 642.6, 3))
    assert T.at[2035, "ndc_target_2035_pct"] == 30.0


def test_sensitivities_do_not_change_conclusion(C):
    req = float(C["required_annual_increase_to_30pct"])
    for m in ("ols_slope_2020_2025", "mean_annual_change_2020_2024_excl_flat_2025"):
        assert float(C[m]) < req / 2
    assert float(C["mean_annual_change_2020_2024_excl_flat_2025"]) == pytest.approx(0.8668, abs=1e-4)
    assert float(C["kpx_basis_required_annual_increase"]) == pytest.approx(2.0348, abs=1e-4)


def test_ndc_pdf_archived():
    p = REPO / "data/section3_1/evidence/raw/korea_2035_ndc_unfccc_2025-12.pdf"
    assert hashlib.sha256(p.read_bytes()).hexdigest() == "f5f90ef5ff7050f33a821c614866bc326f7630c614ebdbe791feb00a1b6617ef"


def test_docs_match_data(C):
    h = (OUT / "design_agent_handoff.md").read_text(encoding="utf-8")
    assert "17.4% in 2035" in h and "12.6 pp short" in h and "not an official forecast" in h
    s = (OUT / "sources.md").read_text(encoding="utf-8")
    assert "Ember-based comparison against the 30% target" in s and "at least 30% by 2035" in s
