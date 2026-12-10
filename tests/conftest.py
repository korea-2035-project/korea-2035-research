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


# ---------------------------------------------------------------- synthetic IRENA extract
# SYNTHETIC_TEST_ONLY: mimics the layout of IRENA's statistics extract (long format,
# 'Product Name', 'Grid Type', 'Unit' columns). Values are invented. Built in code so no
# binary fixture is committed. Hierarchy (2000): PV 100 + CSP 5 = Solar 105; onshore
# 10 (OnGrid) + 2 (OffGrid) + offshore 3 = Wind 15; hydro 50; solid 20 + waste 4 = Bio 24;
# Renewable energy = 194; Pumped hydro 400 (excluded).
EXTRACT_COLUMNS = ["Region/area (ISO 3)", "Region/area", "Year", "Data Type", "Product Name",
                   "Grid Type", "Unit", "Value"]


def extract_base() -> dict[tuple[str, str], dict[int, float]]:
    return {
        ("Renewable energy", "OnGrid"): {2000: 192.0, 2001: 262.0}, ("Renewable energy", "OffGrid"): {2000: 2.0, 2001: 2.0},
        ("Solar energy", "OnGrid"): {2000: 105.0, 2001: 155.0},
        ("Solar photovoltaic", "OnGrid"): {2000: 100.0, 2001: 150.0},
        ("On-grid solar photovoltaic", "OnGrid"): {2000: 100.0, 2001: 150.0},
        ("Solar thermal energy", "OnGrid"): {2000: 5.0, 2001: 5.0},
        ("Concentrated solar power", "OnGrid"): {2000: 5.0, 2001: 5.0},
        ("Wind energy", "OnGrid"): {2000: 13.0, 2001: 23.0}, ("Wind energy", "OffGrid"): {2000: 2.0, 2001: 2.0},
        ("Onshore wind energy", "OnGrid"): {2000: 10.0, 2001: 18.0},
        ("Onshore wind energy", "OffGrid"): {2000: 2.0, 2001: 2.0},
        ("Offshore wind energy", "OnGrid"): {2000: 3.0, 2001: 5.0},
        ("Renewable hydropower", "OnGrid"): {2000: 50.0, 2001: 50.0},
        ("Pure hydropower", "OnGrid"): {2000: 50.0, 2001: 50.0},
        ("Bioenergy", "OnGrid"): {2000: 24.0, 2001: 34.0},
        ("Solid biofuels ", "OnGrid"): {2000: 20.0, 2001: 28.0},           # trailing space as published
        ("Other solid biofuels", "OnGrid"): {2000: 20.0, 2001: 28.0},
        ("Renewable waste", "OnGrid"): {2000: 4.0, 2001: 6.0},
        ("Renewable municipal waste", "OnGrid"): {2000: 4.0, 2001: 6.0},
        ("Pumped hydro", "OnGrid"): {2000: 400.0, 2001: 400.0},
    }


def write_extract(path: Path, base=None, unit: str = "Megawatt", other_country: bool = True) -> Path:
    import pandas as pd
    rows = []
    for (prod, grid), vals in (base or extract_base()).items():
        for y, v in vals.items():
            rows.append(["KOR", "Korea Rep", y, "Electrical Capacity", prod, grid, unit, v])
    if other_country:
        rows.append(["SYN", "SYNTHETIC_OTHER", 2000, "Electrical Capacity", "Solar photovoltaic", "OnGrid", "Megawatt", 999.0])
    with pd.ExcelWriter(path) as xw:
        pd.DataFrame(rows, columns=EXTRACT_COLUMNS).to_excel(xw, sheet_name="2026 H1 extract", index=False)
        pd.DataFrame([["SYNTHETIC_TEST_ONLY: not IRENA data"]]).to_excel(xw, sheet_name="Source", index=False, header=False)
    return path


# ---------------------------------------------------------------- withheld third-party sources
# Publisher documents without confirmed redistribution rights are not in the public repository
# (data/restricted_sources.csv; restore with scripts/restore_restricted_sources.py). A test that fails
# ONLY because one of those listed files is absent is reported as skipped, with the restore command.
# Any other error, including a missing file that is not on the list, still fails.
def _restricted_paths() -> set[str]:
    import csv

    p = REPO / "data/restricted_sources.csv"
    return {str(REPO / r["path"]) for r in csv.DictReader(open(p, encoding="utf-8"))} if p.exists() else set()


_RESTRICTED = _restricted_paths()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    exc = call.excinfo
    if rep.failed and exc is not None and isinstance(exc.value, FileNotFoundError):
        missing = str(getattr(exc.value, "filename", "") or "")
        if missing in _RESTRICTED:
            rep.outcome = "skipped"
            rel = Path(missing).relative_to(REPO)
            rep.longrepr = (str(item.path), item.location[1] or 0,
                            f"Skipped: withheld source {rel} not present; run python scripts/restore_restricted_sources.py")
