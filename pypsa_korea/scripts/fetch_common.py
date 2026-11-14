"""Shared helpers for Stage Two data acquisition: polite HTTP, SHA-256, and the data inventory.

Every downloaded file is written under the workspace (outside git) and recorded in
results/section3_5_pypsa_korea_integration/stage2_validation/data_inventory.csv with URL, access date, version,
licence, size and SHA-256. Access controls are respected: no login, form, CAPTCHA or paywall is bypassed.
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import os
from pathlib import Path

import requests

REPO = Path(__file__).resolve().parents[2]
WORK = Path(os.environ.get("PYPSA_KR_WORK", Path.home() / "Documents/pypsa-korea-2035-work"))
RAW = WORK / "raw"
INVENTORY = REPO / "results/section3_5_pypsa_korea_integration/stage2_validation/data_inventory.csv"
UA = "korea2035-research/0.1 (UCL MSc academic research; python-requests)"
FIELDS = ["dataset_id", "description", "publisher", "url", "local_path", "bytes", "sha256", "access_date_utc", "version",
          "licence", "integrity_check", "notes"]


def session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": UA})
    return s


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def free_gb() -> float:
    st = os.statvfs(str(Path.home()))
    return st.f_bavail * st.f_frsize / 1e9


def guard_disk(min_free_gb: float = 5.0, need_gb: float = 0.0) -> None:
    if free_gb() - need_gb < min_free_gb:
        raise SystemExit(f"STOP: free disk {free_gb():.1f} GB minus {need_gb:.1f} GB needed would breach the {min_free_gb} GB floor")


def record(row: dict) -> None:
    INVENTORY.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    if INVENTORY.exists():
        with open(INVENTORY, newline="", encoding="utf-8") as f:
            rows = [r for r in csv.DictReader(f) if r["dataset_id"] != row["dataset_id"]]
    rows.append({k: row.get(k, "") for k in FIELDS})
    rows.sort(key=lambda r: r["dataset_id"])
    with open(INVENTORY, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
