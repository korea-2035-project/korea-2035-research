"""Economic Feasibility Phase One: investment calculations reconcile with the unchanged annual LP."""
import subprocess
from pathlib import Path

import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results/section3_5_economic_feasibility/phase1_investment"
IRENA_2025 = {"solar": 667.0, "onshore": 976.0, "offshore": 2931.0}


def rd(n):
    p = OUT / n
    if not p.exists():
        pytest.skip(f"{n} missing; run scripts/economics/phase1_investment.py")
    return pd.read_csv(p)


def test_all_automated_checks_pass():
    c = rd("investment_calculation_checks.csv")
    assert len(c) >= 25 and (c["result"] == "PASS").all(), c[c["result"] != "PASS"].to_string()


def test_scenario_a_matches_committed_and_b_meets_target():
    cap = rd("scenario_capacity_comparison.csv").set_index("tech")
    assert cap.at["total", "renewable_generation_2035_gov_plan_twh"] == pytest.approx(173.358641, abs=1e-5)
    assert cap.at["total", "renewable_generation_2035_accelerated_twh"] >= 207.45 - 1e-5
    for t, v in (("solar", 38.03333), ("onshore", 12.24), ("offshore", 17.39333)):
        assert cap.at[t, "gov_plan_additions_2026_2035_gw"] == pytest.approx(v, abs=1e-4)


def test_capex_reconciles_and_units():
    an = rd("annual_capex.csv")
    c = an[(an.cost_scenario == "IRENA2025_central") & (an.objective == "min_gw")]
    cap = rd("scenario_capacity_comparison.csv").set_index("tech")
    inc = rd("incremental_investment.csv")
    tot = inc[(inc.cost_scenario == "IRENA2025_central") & (inc.technology == "Total")].iloc[0]
    for scen, col in (("gov_plan", "gov_plan_additions_2026_2035_gw"), ("accelerated", "accelerated_additions_2026_2035_gw")):
        x = c[c.scenario == scen]
        direct = sum(cap.at[t, col] * IRENA_2025[t] for t in IRENA_2025) / 1000.0          # GW x USD/kW / 1000 = USD bn
        assert x["investment_usd_bn"].sum() == pytest.approx(direct, rel=1e-12)
        assert x.groupby("year")["investment_usd_bn"].sum().sum() == pytest.approx(direct, rel=1e-12)
        assert set(x["year"]) == set(range(2026, 2036))
    assert tot["additional_capex_usd_bn"] == pytest.approx(tot["accelerated_capex_usd_bn"] - tot["gov_plan_capex_usd_bn"], abs=1e-12)
    assert tot["gov_plan_capex_usd_bn"] == pytest.approx(88.294, abs=1e-3) and tot["additional_capex_usd_bn"] == pytest.approx(26.657, abs=1e-3)


def test_sensitivity_scales_costs_only():
    inc = rd("incremental_investment.csv")
    t = inc[inc.technology == "Total"].set_index("cost_scenario")["additional_capex_usd_bn"]
    assert t["IRENA2025_low"] == pytest.approx(0.8 * t["IRENA2025_central"], rel=1e-12)
    assert t["IRENA2025_high"] == pytest.approx(1.2 * t["IRENA2025_central"], rel=1e-12)
    an = rd("annual_capex.csv")
    g = an[an.objective == "min_gw"].groupby(["cost_scenario", "scenario", "technology"])["new_capacity_gw"].sum().unstack("cost_scenario")
    assert (g.nunique(axis=1) == 1).all()                      # capacity schedules identical across cost scenarios


def test_korean_benchmark_kept_separate():
    k = rd("korean_offshore_cost_observations.csv")
    assert len(k) == 5 and k["usd_per_kw_2025"].median() == pytest.approx(4550.2, abs=1)
    a = rd("investment_assumptions.csv")
    assert (pd.to_numeric(a.loc[a.cost_scenario == "IRENA2025_central", "price_year"]) == 2025).all()


def test_model_unchanged():
    assert subprocess.run(["git", "-C", str(REPO), "diff", "--quiet", "94bffbe", "--", "src/korea2035/integrated"]).returncode == 0
