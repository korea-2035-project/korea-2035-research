"""Section 3.5 Stage One: audit inventories exist, no 2035 results were produced, PyPSA repositories untouched."""
import subprocess
from pathlib import Path

import pandas as pd
import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results/section3_5_pypsa_korea_integration/stage1_audit"
DOCS = ["repository_audit.md", "baseline_reproduction.md", "model_capabilities.md", "2035_data_gap_assessment.md",
        "annual_model_integration.md", "scientific_limitations.md", "implementation_plan.md", "stage1_review_summary.md"]


def test_stage1_documents_present():
    for d in DOCS:
        assert (OUT / d).exists(), d
    assert "NOT run" in (OUT / "baseline_reproduction.md").read_text(encoding="utf-8")


def test_no_2035_result_files():
    root = REPO / "results/section3_5_pypsa_korea_integration"
    # Stage Two (approved) adds stage2_validation; Stage Three (approved: Kwak inputs, historical 2025 validation only)
    # adds stage3_kwak_inputs; no 2035 Case A/B results may exist anywhere
    assert set(p.name for p in root.iterdir()) <= {"stage1_audit", "stage2_validation", "stage3_kwak_inputs"}
    assert not list(root.rglob("*.nc"))
    assert not [p for p in root.rglob("*") if "case_a" in p.name.lower() or "case_b" in p.name.lower()]


def test_proposed_inputs_match_section33():
    p = pd.read_csv(OUT / "proposed_model_inputs.csv")
    s = pd.read_csv(REPO / "results/section3_3_capacity_feasibility/scenario_comparison.csv").set_index("model_id")
    for r in p[p["status"].str.startswith("validated")].to_dict("records"):
        mid = r["candidate_scenario"].split(" | ")[0]
        assert r["capacity_2035_gw"] == pytest.approx(s.at[mid, f"{r['annual_model_tech']}_stock_2035_gw"])


def test_pypsa_repositories_unchanged():
    local = yaml.safe_load((REPO / "config/local.yaml").read_text()) if (REPO / "config/local.yaml").exists() else None
    if not local:
        pytest.skip("local repository paths not configured")
    st = pd.read_csv(OUT / "repo_state.csv")
    before = st[st["phase"] == "before"].set_index("repository")
    for name, path in local["model_repositories"].items():
        if not Path(path).exists():
            pytest.skip(f"{name} not present on this machine")
        head = subprocess.run(["git", "-C", path, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        status = subprocess.run(["git", "-C", path, "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
        assert head == before.at[name, "head"]
        assert (status.replace("\n", " | ") or "clean") == before.at[name, "status_porcelain"]
