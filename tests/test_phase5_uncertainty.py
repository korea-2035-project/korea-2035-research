"""Phase 5: integrated uncertainty analysis reconciles with the unchanged annual LP and Phase One/Two outputs."""
import subprocess
from pathlib import Path

import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results/phase5_integrated_uncertainty"


def rd(n):
    p = OUT / n
    if not p.exists():
        pytest.skip(f"{n} missing; run scripts/phase5_uncertainty.py")
    return pd.read_csv(p, keep_default_na=False)


def test_all_checks_pass():
    c = rd("uncertainty_calculation_checks.csv")
    assert len(c) >= 30 and (c.result == "PASS").all(), c[c.result != "PASS"].to_string()


def test_central_and_reference_reproduced():
    t = rd("technological_sensitivity.csv").set_index("scenario_id")
    assert float(t.at["T0", "re_2035_twh"]) == pytest.approx(207.45, abs=1e-5)
    assert float(t.at["T0", "gov_plan_re_same_assumptions_twh"]) == pytest.approx(173.358641, abs=1e-5)
    assert float(t.at["D1", "re_share_pct"]) == pytest.approx(28.582, abs=1e-3)


def test_share_denominators_and_requirement():
    t = rd("technological_sensitivity.csv").astype({"re_2035_twh": float, "total_generation_denominator_twh": float, "re_share_pct": float, "required_re_twh": float})
    assert ((t.re_share_pct - 100 * t.re_2035_twh / t.total_generation_denominator_twh).abs() < 1e-9).all()
    assert ((t.required_re_twh - 0.3 * t.total_generation_denominator_twh).abs() < 1e-9).all()
    assert ((t.target_achieved == "yes") == (t.re_2035_twh >= t.required_re_twh - 1e-5)).all()


def test_capacity_factor_linearity():
    t = rd("technological_sensitivity.csv").set_index("scenario_id")
    g = lambda i: float(t.at[i, "re_2035_twh"])
    assert g("C-all") - g("T0") == pytest.approx((g("C-solar") - g("T0")) + (g("C-onshore") - g("T0")) + (g("C-offshore") - g("T0")), abs=1e-9)
    assert g("C+all") - g("T0") == pytest.approx(-(g("C-all") - g("T0")), abs=1e-9)


def test_delay_does_not_remove_capex_or_capacity():
    i = rd("integrated_scenarios.csv").set_index("scenario_id")
    for k in "CE":
        assert float(i.at[k, "capex_of_capacity_operating_by_2035_usd_bn"]) + float(i.at[k, "deferred_capex_post_2035_commissioning_usd_bn"]) == pytest.approx(
            float(i.at[k, "accelerated_capex_usd_bn"]), abs=1e-9)
    assert float(i.at["B", "original_planned_incremental_capex_usd_bn"]) == pytest.approx(26.657, abs=1e-3)
    assert float(i.at["D", "original_planned_incremental_capex_usd_bn"]) == pytest.approx(35.160, abs=1e-3)


def test_restoration_restores_target_and_exceeds_accelerated_limits():
    r = rd("target_restoration_analysis.csv")
    r = r[r.status == "solved"]
    t = rd("technological_sensitivity.csv").set_index("scenario_id")
    for x in r.itertuples():
        assert float(x.restored_re_twh) >= 0.3 * float(t.at[x.scenario_id, "total_generation_denominator_twh"]) - 1e-6
        assert float(x.extra_multiplier_vs_m_star) > 1.0
        assert x.construction_feasibility.startswith("INFEASIBLE under the accelerated")


def test_economic_sensitivity_matches_phase_one_and_two():
    e = rd("economic_sensitivity.csv").astype({"real_discount_rate": float, "incremental_capex_usd_bn": float, "incremental_annualised_usd_bn_yr": float, "crf": float})
    c = e[(e.cost_benchmark == "IRENA 2025 central") & (e.real_discount_rate == 0.08)].iloc[0]
    assert c.incremental_capex_usd_bn == pytest.approx(26.657, abs=1e-3) and c.incremental_annualised_usd_bn_yr == pytest.approx(2.368, abs=1e-3)
    assert ((e.incremental_annualised_usd_bn_yr - e.incremental_capex_usd_bn * e.crf).abs() < 1e-9).all()


def test_band_data_complete():
    b = rd("uncertainty_band_data.csv")
    assert set(b.band_role) >= {"central", "favourable", "adverse"}
    assert {"S-A", "S-B", "S-C", "S-D", "S-E"} <= set(b.scenario_id)
    for f in ("figure3_integrated_uncertainty.png", "figure3_integrated_uncertainty.pdf", "figure3a_renewable_share.png", "figure3b_investment.png"):
        assert (OUT / f).stat().st_size > 10_000


@pytest.mark.parametrize("path,ref", [("src/korea2035/integrated", "94bffbe"), ("results/section3_5_economic_feasibility/phase1_investment", "c28ddf2"),
                                      ("results/section3_5_economic_feasibility/phase2_financing_delivery", "f4e628b"), ("pypsa_korea", "f4e628b"),
                                      ("results/section3_5_pypsa_korea_integration", "f4e628b")])
def test_upstream_unchanged(path, ref):
    # The PyPSA folders may gain approved Stage Three files (Kwak inputs, commit 9848bf0 onward); every file that
    # existed at `ref` must still be unmodified, undeleted and unrenamed. All other paths: no change at all.
    additive = path in ("pypsa_korea", "results/section3_5_pypsa_korea_integration")
    cmd = ["git", "-C", str(REPO), "diff", "--quiet"] + (["--diff-filter=MDRTCU"] if additive else []) + [ref, "--", path]
    assert subprocess.run(cmd).returncode == 0
