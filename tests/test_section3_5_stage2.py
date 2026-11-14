"""Section 3.5 Stage Two checks. Fast tests use committed deliverables; model tests skip unless the pypsa-kr
environment and the workspace (~/Documents/pypsa-korea-2035-work) exist."""
import importlib.util
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results/section3_5_pypsa_korea_integration/stage2_validation"
SCRIPTS = REPO / "pypsa_korea/scripts"
PYKR = Path("/opt/miniconda3/envs/pypsa-kr/bin/python")


def test_tolerances_preregistered_and_unchanged():
    cfg = yaml.safe_load((OUT / "historical_baseline_configuration.yaml").read_text())
    assert cfg["model"]["is_reproduction_of_published_pypsa_korea"] is False
    t = cfg["tolerances"]["independent_validation"]
    assert t["nuclear_net_generation_rel"] == 0.10 and t["lng_net_generation_rel"] == 0.20 and t["unserved_energy_share_max"] == 0.0001
    # the configuration was committed before the baseline was solved (pre-registration commit 9835b7d)
    r = subprocess.run(["git", "-C", str(REPO), "diff", "--quiet", "9835b7d", "--", str(OUT / "historical_baseline_configuration.yaml")])
    assert r.returncode == 0, "pre-registered configuration changed after commit 9835b7d"


@pytest.mark.skipif(not PYKR.exists(), reason="pypsa-kr environment not installed")
def test_smoke_test_matches_analytic_optimum():
    r = subprocess.run([str(PYKR), str(SCRIPTS / "smoke_test.py")], capture_output=True, text=True, cwd=SCRIPTS)
    assert r.returncode == 0, r.stdout[-800:] + r.stderr[-800:]
    assert "'objective': 47200.0" in r.stdout and "'objective': 142200.0" in r.stdout


def test_2035_integration_totals_and_rules():
    s = pd.read_csv(REPO / "results/section3_3_capacity_feasibility/threshold_capacity_additions.csv").set_index("model_id").loc["B-e4 plan-implied"]
    k0 = {"solar": 30.346364, "onwind": 2.20463, "offwind": 0.246}
    add = {"solar": s["solar_added_gw"], "onwind": s["onshore_added_gw"], "offwind": s["offshore_added_gw"]}
    for rule in ("R1", "R2"):
        f = pd.read_csv(OUT / f"fixed_renewables_2035_B-e4x1.304_{rule}.csv", index_col=0)
        for t in k0:
            assert f[t].sum() / 1000 == pytest.approx(k0[t] + add[t], abs=1e-3)
            assert (f[t] >= 0).all()
    c = pd.read_csv(OUT / "siting_rule_comparison.csv")
    assert c["difference_R2_minus_R1_mw"].abs().sum() > 1000   # the two rules genuinely differ (kept for Stage Three)
    i = pd.read_csv(OUT / "annual_model_integration.csv")
    assert i["item"].str.contains("hydro / bioenergy").any() and i["item"].str.contains("demand boundary").any()


def test_2035_fleet_reconciliation():
    r = pd.read_csv(OUT / "2035_fleet_reconciliation.csv").set_index("tech")
    assert r.at["coal", "unit_level_2035_central_gw"] == pytest.approx(r.at["coal", "plan_interpolated_2035_gw"], abs=0.5)
    f = pd.read_csv(OUT / "2035_conventional_fleet.csv")
    assert set(f["status_class"]) <= {"operating_2025", "government_plan_listed_unit", "government_plan_programme_total", "model_assumption", "retired_or_zero_2025"}
    assert not f.loc[f["location_basis"].str.startswith("not located"), ["lon", "lat"]].notna().any().any()   # no invented coordinates


def test_validation_table_separates_input_reconciliation():
    v = pd.read_csv(OUT / "baseline_validation_results.csv", keep_default_na=False)
    assert {"input_reconciliation", "independent_validation"} <= set(v["check_type"])
    assert set(v["result"]) <= {"PASS", "FAIL", "n/a"}


def test_originals_unchanged():
    assert subprocess.run(["git", "-C", str(REPO), "diff", "--quiet", "94bffbe", "--", "src/korea2035/integrated"]).returncode == 0
    for path, head in (("/Users/mac/Documents/PyPSA-KR", "5c20b27552475a042b2e31856d12323d77a8615e"),
                       ("/Users/mac/Documents/pypsa-earth-v0.3.0", "6f8aa806e306f6e987095df14cde7ea6f6873d00")):
        if not Path(path).exists():
            pytest.skip("repository not present")
        assert subprocess.run(["git", "-C", path, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip() == head
        st = subprocess.run(["git", "-C", path, "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
        assert st in ("", "?? envs/environment.mac.yaml")
