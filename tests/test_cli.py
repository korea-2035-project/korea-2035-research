import os
import subprocess
import sys

from conftest import FIX


def _cli(root, *args):
    env = {**os.environ, "KOREA2035_ROOT": str(root)}
    return subprocess.run([sys.executable, "-m", "korea2035.cli", *args], env=env, capture_output=True, text=True)


def test_process_without_ember_fails(project):
    r = _cli(project["root"], "process")
    assert r.returncode == 1 and "FAILED" in r.stdout


def test_bad_manual_import_nonzero(project, tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("nothing,useful\n1,2\n")
    r = _cli(project["root"], "import-irena", str(bad))
    assert r.returncode == 1 and "IRENAImportError" in r.stderr


def test_full_offline_cli_sequence(project):
    root = project["root"]
    assert _cli(root, "import-ember", str(FIX / "ember_wide_SYNTHETIC.csv")).returncode == 0
    r = _cli(root, "download", "--source", "ember")
    assert r.returncode == 0 and "cached" in r.stdout                # idempotent, no network
    for stage in ("process", "windows", "figures"):
        r = _cli(root, stage)
        assert r.returncode == 0, r.stdout + r.stderr
    r = _cli(root, "validate")
    assert r.returncode == 0 and "READINESS: PARTIAL" in r.stdout
    assert (root / "results/validation_report.md").exists()
    assert (root / "results/figures/fig2_renewable_generation_share.png").exists()
    assert (root / "data/processed/korea_historical_baseline_2000_2025.csv").exists()


def test_usage_error_exit_code(project):
    assert _cli(project["root"], "nonsense").returncode == 2
