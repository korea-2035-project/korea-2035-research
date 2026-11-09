"""Shared fixtures. All test data are SYNTHETIC (see tests/fixtures/README.md)."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from korea2035 import settings

REPO = Path(__file__).resolve().parents[1]
FIX = Path(__file__).resolve().parent / "fixtures"


@pytest.fixture
def project(tmp_path, monkeypatch):
    """An isolated throw-away project root with the real config files."""
    root = tmp_path / "proj"
    shutil.copytree(REPO / "config", root / "config", ignore=shutil.ignore_patterns("local.yaml"))
    for d in ("data/raw/ember", "data/raw/irena", "data/raw/kpx/original_exports", "data/processed",
              "data/supplemental_pre2000", "results/figures", "results/tables"):
        (root / d).mkdir(parents=True)
    monkeypatch.setenv(settings.ROOT_ENV, str(root))
    settings.clear_config_cache()
    cfg = settings.load_config(root)
    yield cfg
    settings.clear_config_cache()


@pytest.fixture
def ember_project(project):
    from korea2035.download import ember
    ember.import_file(project, FIX / "ember_wide_SYNTHETIC.csv")
    return project
