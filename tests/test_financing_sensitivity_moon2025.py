"""Tests for the Moon et al. (2025) financing sensitivity (scripts/economics/phase3_financing_sensitivity_moon2025.py)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts/economics"))
FS = pytest.importorskip("phase3_financing_sensitivity_moon2025")


@pytest.fixture(scope="module")
def out():
    return FS.run()


def test_fisher_conversion_matches_model_constant():
    p = FS.moon_params()
    assert p["r_A"] == pytest.approx(1.045 / 1.02 - 1, abs=1e-15)
    assert p["r_A"] == pytest.approx(FS.P2.LBNL_REAL, abs=1e-15)


def test_paper_parameters_reproduced():
    p = FS.moon_params()
    assert round(p["wacc_nominal_unrounded"], 3) == 0.045          # Table 2 nominal WACC
    assert round(p["crf_nominal_4p5"], 3) == 0.061                 # Table 2 "nominal CRF" is nominal
    assert round(p["crf_nominal_coal_30"], 3) == 0.058
    assert round(p["crf_nominal_nuclear_60"], 3) == 0.044          # printed 4.5% (rounded up in paper)
    assert 0.045 <= round(p["crf_real_A"], 3) <= 0.047             # sec. 3.4.1 real CRF range
    assert round(p["pff_unrounded"], 3) == 1.081
    assert round(p["fcr_unrounded"], 3) == 0.051
    assert round(p["fcr_nuclear_check"], 3) == 0.031
    assert round(p["pff_if_tr_25p7"], 3) != 1.081                  # Table A.1's 25.7% is not the rate used


def test_fcr_is_real_crf_times_pff_not_nominal(out):
    p = out["params"]
    assert p["fcr_B"] == pytest.approx(p["crf_real_A"] * p["pff_A"], rel=1e-12)
    assert p["fcr_B"] < p["crf_nominal_4p5"]                       # no inflation double count
    b = out["results"][out["results"].scenario.str.startswith("B:")]
    assert (b.capital_factor == p["fcr_B"]).all()


def test_baseline_reproduces_table4(out):
    r = out["results"]
    for label, (L, R, irr) in FS.PUBLISHED.items():
        b = r[(r.technology == label) & (r.scenario == "Baseline (8% real)")].iloc[0]
        assert round(b.lcoe_usd_per_mwh, 2) == L and round(b.lrev_usd_per_mwh, 2) == R


def test_om_term_unchanged_and_change_is_all_capital(out):
    r = out["results"]
    for label, g in r.groupby("technology"):
        assert g.om_usd_per_mwh.nunique() == 1, label
        base = g[g.scenario == "Baseline (8% real)"].iloc[0]
        for row in g.itertuples():
            assert row.lcoe_usd_per_mwh - base.lcoe_usd_per_mwh == pytest.approx(row.capital_usd_per_mwh - base.capital_usd_per_mwh, abs=1e-9)


def test_breakeven_irr_unchanged(out):
    for row in out["irr"].itertuples():
        assert row.breakeven_project_irr_real_pretax_A == row.breakeven_project_irr_real_pretax_baseline
        assert row.breakeven_project_irr_real_pretax_B == row.breakeven_project_irr_real_pretax_baseline
        assert round(row.breakeven_project_irr_real_pretax_baseline * 100, 2) == row.published_table4_pct


def test_recovery_consistent_with_irr_vs_hurdle(out):
    r, irr = out["results"], out["irr"].set_index("technology")
    for row in r[r.scenario.str.match(r"^(Baseline|A:)")].itertuples():
        assert (row.recovery >= 1) == (irr.loc[row.technology].breakeven_project_irr_real_pretax_baseline >= row.real_discount_rate)


def test_scenario_a_matches_existing_reference_rows(out):
    xc = FS.cross_check_existing(out)
    assert (xc.lcoe_abs_diff < 1e-9).all() and (xc.recovery_abs_diff < 1e-9).all()
