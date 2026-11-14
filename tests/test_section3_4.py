"""Section 3.4 appendix tables: values re-derived from the unchanged model inputs and scenario Configs."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from korea2035.integrated import analysis as A
from korea2035.integrated import data as D
from korea2035.integrated import optimise as O

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results/section3_4_model_documentation"
MAIN = ["B-e1 sustained", "C-C1 hist rates", "B-e4 plan-implied", "C-C4 plan rates"]


def rd(n):
    p = OUT / n
    if not p.exists():
        pytest.skip(f"{n} missing; run scripts/build_section3_4_documentation.py")
    return pd.read_csv(p, float_precision="round_trip")


@pytest.fixture(scope="module")
def I():
    return D.load(REPO)


@pytest.fixture(scope="module")
def C(I):
    return {m: A.make(I, demand="B_official", **A.DEPLOY[m]) for m in MAIN}


def test_a1_values_match_model(I):
    a = rd("table_A1_technology_parameters.csv").set_index("row_id")
    for t in ("solar", "onshore", "offshore"):
        assert float(a.at["A1.1", t]) == I.k0[t]
        for rid, k in (("B1.1", 1), ("B1.2", 0), ("B1.3", 2)):
            assert float(a.at[rid, t]) == I.cf["official"][t][k]
        assert float(a.at["D1.1", t]) == I.capex_usd[t]
        assert float(a.at["C1.1", t]) == I.envelopes["e1_sustained_median"][t][0]
    assert float(a.at["A1.7", "system"]) == pytest.approx(15.7549, abs=1e-4)
    assert float(a.at["B1.6", "solar"]) == 0.5 and float(a.at["B1.5", "solar"]) == 1.0


def test_combined_wind_is_single_shared_row(I):
    a = rd("table_A1_technology_parameters.csv").set_index("row_id")
    for rid, k in (("C2.3", 0), ("C2.4", 5)):
        assert float(a.at[rid, "system"]) == I.envelopes["e4_plan_implied"]["wind"][k]
        assert str(a.at[rid, "onshore"]).startswith("shared") and str(a.at[rid, "offshore"]).startswith("shared")
    assert I.groups["e4_plan_implied"]["wind"] == ["onshore", "offshore"]
    al = rd("annual_construction_limits.csv")
    w = al[(al["model_id"] == "B-e4 plan-implied") & (al["constraint_group"] == "wind")]
    assert len(w) == 10 and w["combined_constraint"].all() and (w["technologies"] == "onshore+offshore").all()
    assert w["cap_gw_per_yr"].sum() == pytest.approx(29.6333, abs=1e-3)
    assert not ((al["model_id"] == "B-e4 plan-implied") & (al["technologies"].isin(["onshore", "offshore"]))).any()


def test_annual_limits_equal_configs(C):
    al = rd("annual_construction_limits.csv")
    for m, c in C.items():
        sub = al[(al["model_id"] == m) & (al["constraint_group"] != "none")]
        for r in sub.to_dict("records"):
            assert r["cap_gw_per_yr"] == c.envelope[r["constraint_group"]][r["year"] - 2026]
    off = al[(al["model_id"] == "C-C1 hist rates") & (al["technologies"] == "offshore")]
    assert len(off) == 10 and (off["constraint_group"] == "none").all() and off["cap_gw_per_yr"].isna().all()


def test_2035_weight_and_target(C):
    for m, c in C.items():
        lp = O.LP(c)
        g, const = lp.gen_coeffs()
        for t in ("solar", "onshore", "offshore"):
            assert g[lp.idx[("x", t, 2035)]] == pytest.approx(8.76 * c.cf[t] * 0.5)
        assert c.e_2035 * 0.30 == pytest.approx(207.45)
    a3 = rd("table_A3_scenarios_and_sensitivity.csv").set_index("row_id")
    for m in MAIN:
        assert float(a3.at["S18", m]) == pytest.approx(207.45)


def test_a2_reconciles_with_audited_pipeline(I):
    a2 = rd("table_A2_project_pipeline.csv").set_index("row_id")
    elig = pd.read_csv(REPO / "results/phase3_integrated_assessment/project_delivery_constraints.csv")
    elig = elig[elig["objective"] == "eligibility_summary"].groupby("tier")["mw"].sum()
    for t in ("C1", "C2", "C3", "C4"):
        assert float(a2.at["P5", t]) * 1000 == pytest.approx(elig[t])
        assert float(a2.at["E1", t]) == pytest.approx(0.7491)
    assert int(float(a2.at["P1", "C4"])) == 169 and float(a2.at["X1", "C1"]) == pytest.approx(2.25)


def test_a3_results_are_validated_outputs():
    a3 = rd("table_A3_scenarios_and_sensitivity.csv").set_index("row_id")
    for m, v in zip(MAIN, (102.705, 104.602, 173.359, 179.542)):
        assert float(a3.at["R2", m]) == pytest.approx(v, abs=1e-3)
    assert float(a3.at["R1-B_official", "B-e4 plan-implied"]) == pytest.approx(1.3037, abs=1e-4)
    assert a3.at["R2", "value_type"] == "optimisation output" and a3.at["S5", "value_type"] == "input"


def test_register_and_validation():
    reg = rd("parameter_source_register.csv")
    assert reg["python_location"].str.contains(r"src/korea2035/").all()
    assert reg["original_source"].notna().all()
    v = (OUT / "appendix_tables_validation.md").read_text(encoding="utf-8")
    assert "FAIL" not in v.split("## Fresh-clone")[0]
    for n in ("table_A1_technology_parameters.md", "table_A2_project_pipeline.md", "table_A3_scenarios_and_sensitivity.md",
              "optimisation_formulation.md", "reproducibility_README.md"):
        assert (OUT / n).exists()
