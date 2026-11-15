"""Economic Feasibility Phase Two: financing sensitivity, delay sensitivity and pipeline evidence."""
import subprocess
from pathlib import Path

import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results/section3_5_economic_feasibility/phase2_financing_delivery"
P1_FILES = ["annual_capex.csv", "incremental_investment.csv", "scenario_capacity_comparison.csv", "investment_assumptions.csv", "phase1_summary.md"]


def rd(n):
    p = OUT / n
    if not p.exists():
        pytest.skip(f"{n} missing; run scripts/economics/phase2_financing.py")
    return pd.read_csv(p, keep_default_na=False)


def crf(r, n):
    return r * (1 + r) ** n / ((1 + r) ** n - 1)


def test_all_checks_pass():
    c = rd("calculation_checks.csv")
    assert len(c) >= 15 and (c.result == "PASS").all(), c[c.result != "PASS"].to_string()


@pytest.mark.parametrize("r,n,v", [(0.05, 30, 0.0650514), (0.08, 30, 0.0888274), (0.11, 30, 0.1150250), (0.08, 25, 0.0936788)])
def test_crf_values(r, n, v):
    assert crf(r, n) == pytest.approx(v, abs=1e-6)
    assert sum(crf(r, n) / (1 + r) ** k for k in range(1, n + 1)) == pytest.approx(1, abs=1e-12)


def test_annualised_equals_capex_times_crf_and_increment_identity():
    a = rd("annualised_capital_costs.csv")
    a = a[a.scenario != "incremental"].astype({"capex_usd_bn_2025": float, "crf": float, "annualised_capital_recovery_usd_bn_per_yr": float})
    assert (abs(a.capex_usd_bn_2025 * a.crf - a.annualised_capital_recovery_usd_bn_per_yr) < 1e-9).all()
    s = rd("financing_sensitivity.csv").astype({"incremental_annualised_usd_bn_per_yr": float, "accelerated_annualised_usd_bn_per_yr": float, "gov_plan_annualised_usd_bn_per_yr": float,
                                                 "incremental_capex_usd_bn_2025": float})
    assert (abs(s.accelerated_annualised_usd_bn_per_yr - s.gov_plan_annualised_usd_bn_per_yr - s.incremental_annualised_usd_bn_per_yr) < 1e-9).all()
    c = s[(s.benchmark == "IRENA 2025 global (central)") & (s.life_case == "30-yr all techs")]
    assert c.incremental_capex_usd_bn_2025.iloc[0] == pytest.approx(26.657, abs=1e-3)
    k = s[(s.benchmark == "IRENA 2025 + Korean offshore median")]
    assert k.incremental_capex_usd_bn_2025.iloc[0] == pytest.approx(35.160, abs=1e-3)


def test_labels_separate_observed_and_illustrative():
    f = rd("financing_assumptions.csv")
    assert f[f.parameter.str.contains("Illustrative")].status.eq("ILLUSTRATIVE").all()
    assert f[f.parameter.str.contains("LBNL Korean RE WACC")].status.str.contains("DOCUMENTED MODELLING ASSUMPTION").all()
    assert rd("revenue_adequacy_illustration.csv").status.str.startswith("HYPOTHETICAL").all()
    assert rd("financing_sensitivity.csv").interpretation.str.contains("NOT debt service").all()


def test_delay_uses_lp_weights():
    d = rd("delay_sensitivity.csv").set_index("case")
    assert float(d.at["no delay (accelerated, min-GW)", "re_2035_twh"]) == pytest.approx(207.45, abs=1e-4)
    # offshore +1 yr: 2034 additions drop to half weight and 2035 additions to zero -> 8.76*0.30*(0.5*3.7322+0.5*3.7322)
    assert float(d.at["offshore commissioning +1 yr", "loss_vs_base_twh"]) == pytest.approx(8.76 * 0.30 * 3.73224, abs=2e-3)


def test_pipeline_deduplicated():
    g = rd("offshore_pipeline_by_highest_milestone.csv")
    assert g.highest_milestone.is_unique
    e = rd("project_financing_evidence.csv")
    comp = e[e.evidence_type == "comparison"].iloc[0]
    assert float(comp.in_horizon_central_gw) == pytest.approx(5.007, abs=1e-3)


@pytest.mark.parametrize("f", P1_FILES)
def test_phase1_unchanged(f):
    p = f"results/section3_5_economic_feasibility/phase1_investment/{f}"
    assert subprocess.run(["git", "-C", str(REPO), "diff", "--quiet", "c28ddf2", "--", p]).returncode == 0


def test_model_unchanged():
    assert subprocess.run(["git", "-C", str(REPO), "diff", "--quiet", "94bffbe", "--", "src/korea2035/integrated"]).returncode == 0
