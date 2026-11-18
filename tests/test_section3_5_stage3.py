"""Section 3.5 Stage Three: Kwak PyPSA-Korea inputs. Fast tests use committed deliverables. Regeneration tests skip
unless the pypsa-kr environment and the workspace are present."""
import hashlib
import subprocess
from pathlib import Path

import pandas as pd
import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
KW = REPO / "data/pypsa_korea_kwak"
OUT = REPO / "results/section3_5_pypsa_korea_integration/stage3_kwak_inputs"
SCRIPTS = REPO / "pypsa_korea/scripts"
PYKR = Path("/opt/miniconda3/envs/pypsa-kr/bin/python")
WORK = Path.home() / "Documents/pypsa-korea-2035-work"
PREREG = "9848bf0"
RAW = ["custom_powerplants.csv", "demand_profiles_KR_2023.csv", "costs(as KPX official DB).csv"]


def sums() -> dict:
    return {f: h for h, f in (l.split("  ", 1) for l in (KW / "SHA256SUMS").read_text().strip().splitlines())}


def test_readme_records_every_hash():
    s, readme = sums(), (KW / "README.md").read_text()
    assert set(s) == set(RAW)
    for f, h in s.items():
        assert h in readme and f in readme
    assert "Dr Kyuil Kwak" in readme and "does not override" in readme


def test_raw_files_unchanged():
    for f, h in sums().items():
        assert hashlib.sha256((KW / f).read_bytes()).hexdigest() == h, f


def test_raw_files_tracked_and_not_ignored():
    tracked = subprocess.run(["git", "-C", str(REPO), "ls-files", "data/pypsa_korea_kwak"], capture_output=True, text=True).stdout.splitlines()
    assert {f"data/pypsa_korea_kwak/{f}" for f in RAW} <= set(tracked)


def test_preregistration_unchanged():
    p = OUT / "kwak_validation_configuration.yaml"
    assert subprocess.run(["git", "-C", str(REPO), "diff", "--quiet", PREREG, "--", str(p)]).returncode == 0
    cfg = yaml.safe_load(p.read_text())
    assert cfg["tests"]["a_original_network_reproduction"]["status"] == "not_run"
    assert cfg["runs"]["K-PRIMARY"]["judged"] is True and cfg["runs"]["K-SENSITIVITY"]["judged"] is False
    assert set(cfg["amendments"]) == {"KA1", "KA2", "KA3", "everything_else"}


def test_audit_findings():
    a = pd.read_csv(OUT / "input_audit.csv").set_index("check")
    assert (a[a.area == "provenance"].status == "PASS").all()
    assert a.at["timestamp range", "value"].startswith("2018-01-01")
    assert int(a.at["calendar year whose weekends AND weekday holidays fit the daily load shape", "value"]) == 2020
    assert a.at["median distance plant -> PyPSA-KR bus with the same ID (km)", "status"] == "FAIL"
    assert a.at["demand: spatial mapping to the 56-cluster network", "status"] == "BLOCKED"
    assert a.at["original-network reproduction (test a)", "status"] == "BLOCKED"
    c = pd.read_csv(OUT / "cost_provenance.csv")
    assert len(c) == 206 and (c.classification.str.startswith("identical")).sum() == 157
    cap = pd.read_csv(OUT / "plant_capacity_by_fuel.csv")
    assert cap[(cap.year == 2025) & (cap.tech == "nuclear")].rel_difference.iloc[0] == 0.0


@pytest.mark.skipif(not (PYKR.exists() and WORK.exists()), reason="needs pypsa-kr env and workspace")
def test_audit_regenerates_identically():
    r = subprocess.run([str(PYKR), "-W", "ignore", "audit_kwak_inputs.py"], capture_output=True, text=True, cwd=SCRIPTS)
    assert r.returncode == 0, r.stderr[-800:]
    keep = ["kwak_validation_configuration.yaml", "validation_results.csv", "kwak_validation_report.md", "adjustments_log.csv"]
    files = [str(p) for p in OUT.glob("*.csv") if p.name not in keep]
    assert subprocess.run(["git", "-C", str(REPO), "diff", "--quiet", "--", *files]).returncode == 0


def test_validation_outcome_follows_decision_rule():
    p = OUT / "validation_results.csv"
    if not p.exists():
        pytest.skip("Stage Three runs not yet reported")
    v = pd.read_csv(p)
    prim = v[(v.run_label == "K-PRIMARY") & (v.check_type == "independent_validation")]
    assert len(prim) > 0
    verdict = (OUT / "kwak_validation_report.md").read_text()
    if (prim.result == "PASS").all():
        assert "adapted network validated with Kwak plant siting" in verdict
    else:
        assert "**Not validated.**" in verdict
    assert "Original baseline reproduced: **no**" in verdict


@pytest.mark.parametrize("path,ref", [("src/korea2035/integrated", "94bffbe"),
                                      ("results/phase5_integrated_uncertainty", "2f20766"),
                                      ("results/section3_5_pypsa_korea_integration/stage2_validation", "2f20766"),
                                      ("pypsa_korea/scripts/solve_baseline.py", "2f20766"),
                                      ("pypsa_korea/scripts/validate_baseline.py", "2f20766"),
                                      ("pypsa_korea/scripts/build_fleet.py", "2f20766")])
def test_existing_research_unchanged(path, ref):
    assert subprocess.run(["git", "-C", str(REPO), "diff", "--quiet", ref, "--", path]).returncode == 0


# --- Economic feasibility: protect the ORIGINAL files only --------------------------------------------------------
# results/section3_5_economic_feasibility/ was previously checked with `git diff ref -- <dir>`, which also fails on new
# files. Phase Three (commit 6814004) legitimately added phase3_revenue_lcoe_delivery/ inside this directory, so the
# check is narrowed to the files that existed at the reference commit (Phase One and Phase Two). Their reference hashes
# are the blob ids AT THE REFERENCE COMMIT (never recomputed from HEAD); any modification or deletion still fails.
ECON_DIR, ECON_REF = "results/section3_5_economic_feasibility", "2f20766"
ECON_MANIFEST = REPO / ECON_DIR / "phase3_revenue_lcoe_delivery/preservation_hashes_before.csv"


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


def protected_file_changes(repo: Path, ref: str, path: str) -> dict:
    """Files tracked under `path` at `ref` that are now modified or deleted. Files added after `ref` are ignored."""
    protected = [f for f in _git(repo, "ls-tree", "-r", "--name-only", ref, "--", path).splitlines() if f]
    modified, deleted = [], []
    for f in protected:
        p = repo / f
        if not p.exists():
            deleted.append(f)
        elif _git(repo, "hash-object", "--no-filters", str(p)) != _git(repo, "rev-parse", f"{ref}:{f}"):
            modified.append(f)
    return {"protected": protected, "modified": modified, "deleted": deleted}


def test_original_economic_feasibility_files_unchanged():
    r = protected_file_changes(REPO, ECON_REF, ECON_DIR)
    assert len(r["protected"]) == 24                       # 10 Phase One + 14 Phase Two files at 2f20766
    assert {f.split("/")[2] for f in r["protected"]} == {"phase1_investment", "phase2_financing_delivery"}
    assert r["modified"] == [] and r["deleted"] == []


def test_economic_feasibility_manifest_consistent_with_reference_commit():
    """The established manifest (recorded before Phase Three) covers the same Phase One/Two files, and they still match."""
    rows = [r for r in pd.read_csv(ECON_MANIFEST).itertuples() if r.path.startswith(ECON_DIR + "/phase")
            and not r.path.startswith(ECON_DIR + "/phase3")]
    ref_files = set(protected_file_changes(REPO, ECON_REF, ECON_DIR)["protected"])
    assert {r.path for r in rows} == ref_files
    for r in rows:
        assert hashlib.sha256((REPO / r.path).read_bytes()).hexdigest() == r.sha256, r.path


def test_protection_allows_new_files_but_rejects_changes(tmp_path):
    """Regression: a new Phase Three file is permitted; modifying or deleting a protected file is reported."""
    repo = tmp_path / "repo"
    d = repo / ECON_DIR / "phase1_investment"
    d.mkdir(parents=True)
    (d / "a.csv").write_text("x,1\n")
    (d / "b.csv").write_text("y,2\n")
    _git(repo, "init", "-q")
    _git(repo, "add", ".")
    _git(repo, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "ref")
    ref = _git(repo, "rev-parse", "HEAD")
    new = repo / ECON_DIR / "phase3_revenue_lcoe_delivery"
    new.mkdir()
    (new / "lcoe_results.csv").write_text("z,3\n")
    assert protected_file_changes(repo, ref, ECON_DIR) == {"protected": [f"{ECON_DIR}/phase1_investment/a.csv",
                                                                         f"{ECON_DIR}/phase1_investment/b.csv"],
                                                          "modified": [], "deleted": []}
    (d / "a.csv").write_text("x,999\n")
    (d / "b.csv").unlink()
    r = protected_file_changes(repo, ref, ECON_DIR)
    assert r["modified"] == [f"{ECON_DIR}/phase1_investment/a.csv"]
    assert r["deleted"] == [f"{ECON_DIR}/phase1_investment/b.csv"]
