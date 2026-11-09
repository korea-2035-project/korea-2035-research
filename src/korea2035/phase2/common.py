"""Shared helpers for Phase 2: config, snapshot paths, CSV IO and the ledger schema."""
from __future__ import annotations

import csv
import re
import unicodedata
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from ..settings import FLOAT_FMT

EVIDENCE_COLUMNS = [
    "evidence_id", "project_key", "record_kind", "field", "value", "unit", "date_value", "date_precision",
    "source_id", "source_url", "source_class", "publication_date", "publication_year", "retrieval_date",
    "locator", "quote", "language", "collected_by", "supersedes", "notes",
]
RECORD_KINDS = {
    "project_attribute", "milestone", "commissioning", "cost", "auction_price", "auction_round",
    "policy_reference", "regulatory_version", "status", "constraint", "investigation_fact",
}
SOURCE_CLASSES = {"primary_official", "developer", "independent_tracker", "secondary_press", "academic"}
MILESTONES = ["licence", "eia", "construction_plan_approval", "grid_connection", "auction_award",
              "financing_fid", "construction_start", "cod"]
MANUAL_SOURCE_COLUMNS = ["source_id", "url", "publisher", "title", "publication_date", "publication_year",
                         "source_class", "language", "licence_note", "notes"]


def load_phase2(cfg: dict[str, Any]) -> dict[str, Any]:
    """Phase 2 config (kept separate so Phase 1 config loading is untouched)."""
    with open(cfg["root"] / "config" / "phase2.yaml", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def p2path(cfg: dict[str, Any], p2: dict[str, Any], key: str) -> Path:
    return cfg["root"] / p2["paths"][key]


def snap_dir(cfg: dict[str, Any], p2: dict[str, Any], kind: str = "processed_dir") -> Path:
    d = cfg["root"] / p2["paths"][kind] / p2["snapshot"]["id"]
    d.mkdir(parents=True, exist_ok=True)
    return d


def read_csv(path: Path, columns: list[str] | None = None) -> pd.DataFrame:
    if not Path(path).exists():
        return pd.DataFrame(columns=columns or [])
    df = pd.read_csv(path, dtype=str, keep_default_na=False, na_values=["", "NA"], encoding="utf-8")
    if columns:
        for c in columns:
            if c not in df.columns:
                df[c] = pd.NA
        df = df[columns + [c for c in df.columns if c not in columns]]
    return df


def write_csv(df: pd.DataFrame, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, float_format=FLOAT_FMT, na_rep="NA", quoting=csv.QUOTE_MINIMAL,
              lineterminator="\n")
    return path


def norm_name(s: Any) -> str:
    """Normalise a project name for matching: NFKC, lower, drop generic words/punctuation."""
    s = unicodedata.normalize("NFKC", str(s)).lower()
    s = re.sub(r"\(.*?\)|\[.*?\]", " ", s)
    for w in ("offshore", "onshore", "wind farm", "wind power", "windfarm", "wind", "farm", "project",
              "power plant", "power generation", "generation", "solar", "photovoltaic", "pv", "plant",
              "해상풍력", "육상풍력", "풍력발전", "풍력", "태양광", "발전소", "발전", "단지", "사업"):
        s = s.replace(w, " ")
    s = re.sub(r"[^0-9a-z가-힣]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def is_iso_date(s: Any) -> bool:
    return bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(s or "")))
