"""Project-root discovery and configuration loading (no absolute user paths)."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

ROOT_ENV = "KOREA2035_ROOT"
# 12 significant digits: removes binary float artefacts (e.g. 1.6600000000000001)
# while exceeding the precision published by every source (<= 6-12 digits).
FLOAT_FMT = "%.12g"


def project_root() -> Path:
    """Resolve the project root dynamically.

    Order: $KOREA2035_ROOT, then the directory tree above this package, then the
    current working directory tree. The root is the first directory that contains
    ``config/study.yaml``.
    """
    env = os.environ.get(ROOT_ENV)
    if env:
        root = Path(env).expanduser().resolve()
        if not (root / "config" / "study.yaml").exists():
            raise FileNotFoundError(f"{ROOT_ENV}={root} has no config/study.yaml")
        return root
    here = Path(__file__).resolve()
    for cand in [*here.parents, Path.cwd(), *Path.cwd().parents]:
        if (cand / "config" / "study.yaml").exists():
            return cand
    raise FileNotFoundError("Could not locate project root (config/study.yaml)")


def _load_yaml(path: Path) -> dict[str, Any]:
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


@lru_cache(maxsize=8)
def _load_all(root_str: str) -> dict[str, Any]:
    root = Path(root_str)
    cfg = {
        "study": _load_yaml(root / "config" / "study.yaml"),
        "sources": _load_yaml(root / "config" / "sources.yaml"),
        "mapping": _load_yaml(root / "config" / "technology_mapping.yaml"),
    }
    local = root / "config" / "local.yaml"
    cfg["local"] = _load_yaml(local) if local.exists() else {}
    return cfg


def load_config(root: Path | None = None) -> dict[str, Any]:
    root = root or project_root()
    cfg = dict(_load_all(str(root)))
    cfg["root"] = root
    return cfg


def clear_config_cache() -> None:
    _load_all.cache_clear()


def out_path(cfg: dict[str, Any], key: str) -> Path:
    """Absolute path for an output declared in study.yaml ``outputs``."""
    return cfg["root"] / cfg["study"]["outputs"][key]


def year_range(cfg: dict[str, Any]) -> tuple[int, int]:
    h = cfg["study"]["historical_analysis"]
    return int(h["start_year"]), int(h["end_year"])
