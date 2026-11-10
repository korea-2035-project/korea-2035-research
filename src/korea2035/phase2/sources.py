"""Phase 2 source acquisition.

* Every original is archived byte-for-byte with ``provenance.archive_bytes`` (never overwritten,
  SHA-256 in the filename) under ``data/raw/phase2/<source_id>/`` and registered in the Phase 2
  source register (``data/phase2/sources_phase2.csv``; Phase 1's ``data/sources.csv`` is not touched).
* Access controls are respected: HTTP 4xx (other than 429) are not retried; data.go.kr's
  ``check-limit`` is honoured (a CAPTCHA request stops the download and is recorded as a
  manual dependency); GEM and KEA files that sit behind forms/surveys are imported from files the
  user downloaded.
* Re-runs are offline: an already-registered source is not fetched again unless ``refresh``.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any

import pandas as pd

from .. import provenance as pv
from ..download import SourceUnavailable, http_request, make_session
from .common import MANUAL_SOURCE_COLUMNS, is_iso_date, load_phase2, p2path, read_csv, write_csv

DEPENDENCY_COLUMNS = ["dependency_id", "dataset", "needed_for", "how_obtained", "status", "status_date",
                      "archived_path", "notes"]
DEFAULT_DEPENDENCIES = [
    ("gem_wind", "GEM Global Wind Power Tracker (Feb 2026)", "wind project discovery and status cross-check",
     "user download via GEM form"),
    ("gem_solar", "GEM Global Solar Power Tracker (Feb 2026)", "utility solar project discovery",
     "user download via GEM form"),
    ("kea_table1", "KEA 2024 deployment statistics, table 1 (national/regional by year)",
     "official self-use (distributed) solar; national control totals", "user-supplied direct link / download"),
    ("kea_table2", "KEA 2024 deployment statistics, table 2 (detailed by sub-source)",
     "solar detail by sub-source (possible size/segment split)", "user download (survey pop-up)"),
    ("kea_table3", "KEA 2024 deployment statistics, table 3 (municipal)", "regional controls",
     "user-supplied direct link / download"),
    ("kea_summary_pdf", "KEA 2024 deployment statistics summary PDF", "headline controls",
     "user download"),
    ("kea_2025_statistics", "KEA 2025 deployment statistics (scheduled Dec 2026)",
     "official 2025 small-scale/self-use solar", "not yet published"),
]


class ImportCheckError(ValueError):
    pass


# ---------------------------------------------------------------- register + archive helpers
def _register(cfg, p2, path: Path, meta: dict[str, Any], src: dict[str, Any], coverage: str = "") -> None:
    root = cfg["root"]
    notes = [f"retrieval={meta.get('retrieval_method', '')}", f"source_class={src.get('source_class', '')}"]
    if meta.get("http_last_modified"):
        notes.append(f"HTTP Last-Modified={meta['http_last_modified']} (server timestamp, not a publication date)")
    if meta.get("http_etag"):
        notes.append(f"ETag={meta['http_etag']}")
    pub = src.get("publication_date", "") or ""
    pv.register_source(p2path(cfg, p2, "phase2_register"), {
        "source_id": src["source_id"], "publisher": src.get("publisher", ""),
        "dataset_title": src.get("title", ""), "dataset_version": src.get("version", ""),
        "publication_date": pub if is_iso_date(pub) else "",
        "publication_year": str(src.get("publication_year", "") or ""),
        "access_date": meta.get("retrieved_at_utc", ""), "source_url": src.get("landing_page", src.get("url", "")),
        "download_url": meta.get("url", ""), "original_filename": meta.get("original_filename", ""),
        "local_path": str(path.relative_to(root)), "file_format": path.suffix.lstrip(".").upper(),
        "sha256": pv.sha256_file(path), "licence": src.get("licence", src.get("licence_note", "")),
        "redistribution_status": src.get("redistribution_status", "Unverified - raw kept local"),
        "year_coverage": coverage, "geographic_coverage": "Republic of Korea", "units": src.get("units", ""),
        "notes": "; ".join(n for n in notes if n),
    })


def archive(cfg, p2, source_id: str, filename: str, content: bytes, meta: dict[str, Any],
            src: dict[str, Any], coverage: str = "") -> tuple[Path, str]:
    raw = cfg["root"] / p2["paths"]["raw_dir"] / source_id
    path, status = pv.archive_bytes(raw, filename, content, meta)
    _register(cfg, p2, path, pv.read_meta(path), {**src, "source_id": source_id}, coverage)
    return path, status


def registered(cfg, p2, source_id: str) -> Path | None:
    row = pv.current_source(p2path(cfg, p2, "phase2_register"), source_id)
    if row and (cfg["root"] / row["local_path"]).exists():
        return cfg["root"] / row["local_path"]
    return None


# ---------------------------------------------------------------- dependencies
def load_dependencies(cfg, p2) -> pd.DataFrame:
    p = p2path(cfg, p2, "dependencies")
    df = read_csv(p, DEPENDENCY_COLUMNS)
    have = set(df["dependency_id"]) if len(df) else set()
    add = [{"dependency_id": d, "dataset": n, "needed_for": f, "how_obtained": h, "status": "outstanding",
            "status_date": "", "archived_path": "", "notes": ""}
           for d, n, f, h in DEFAULT_DEPENDENCIES if d not in have]
    if add:
        df = pd.concat([df, pd.DataFrame(add)], ignore_index=True)
    return df


def set_dependency(cfg, p2, dep_id: str, status: str, path: Path | None = None, notes: str = "") -> None:
    df = load_dependencies(cfg, p2)
    m = df["dependency_id"] == dep_id
    df.loc[m, "status"] = status
    df.loc[m, "status_date"] = pv.utc_now()[:10]
    if path is not None:
        df.loc[m, "archived_path"] = str(Path(path).relative_to(cfg["root"]))
    if notes:
        df.loc[m, "notes"] = notes
    write_csv(df[DEPENDENCY_COLUMNS], p2path(cfg, p2, "dependencies"))


# ---------------------------------------------------------------- GEM (user-downloaded)
def import_gem(cfg, kind: str, file: Path) -> tuple[Path, str]:
    """kind: 'wind' | 'solar'. Verifies the workbook (About sheet licence, data sheet, columns)."""
    p2 = load_phase2(cfg)
    src = p2["sources"]["gem_wind" if kind == "wind" else "gem_solar"]
    file = Path(file)
    with pd.ExcelFile(file) as xl:
        if "About" not in xl.sheet_names or src["sheet"] not in xl.sheet_names:
            raise ImportCheckError(f"GEM workbook lacks 'About' or '{src['sheet']}' sheet: {xl.sheet_names}")
        about = " ".join(map(str, pd.read_excel(xl, "About", header=None).iloc[:, 0].tolist()))
        if "Creative Commons Attribution 4.0" not in about:
            raise ImportCheckError("GEM 'About' sheet does not state CC BY 4.0; refusing to import")
        head = pd.read_excel(xl, src["sheet"], nrows=1)
    need = {"Country/Area", "Project Name", "Phase Name", "Capacity (MW)", "Status", "Start year", "GEM phase ID",
            "GEM location ID", "Date Last Researched"}
    if missing := need - set(head.columns):
        raise ImportCheckError(f"GEM sheet missing columns: {sorted(missing)}")
    title = about.split(" Copyright")[0].strip()
    meta = {"retrieval_method": src["retrieval"], "imported_from": file.name, "retrieved_at_utc": pv.utc_now(),
            "about_sheet_text": about[:600], "workbook_title": title}
    path, status = archive(cfg, p2, src["source_id"], file.name, file.read_bytes(), meta,
                           {**src, "version": "February 2026", "publication_year": 2026})
    set_dependency(cfg, p2, f"gem_{kind}", "received", path, "licence CC BY 4.0 verified in About sheet")
    return path, status


# ---------------------------------------------------------------- KEA (user-supplied)
def import_kea(cfg, table: str, file: Path) -> tuple[Path, str]:
    """table: table1 | table2 | table3 | summary_pdf. Light content checks before archiving."""
    p2 = load_phase2(cfg)
    src = p2["sources"]["kea_stats_2024"]
    file = Path(file)
    data = file.read_bytes()
    if table == "summary_pdf":
        if not data.startswith(b"%PDF"):
            raise ImportCheckError("KEA summary is not a PDF")
    else:
        with pd.ExcelFile(file) as xl:
            names = " ".join(xl.sheet_names)
        expect = {"table1": "보급용량(발전-누적)", "table3": "보급용량(발전_누적)", "table2": ""}[table]
        if expect and expect not in names:
            raise ImportCheckError(f"KEA {table}: expected a sheet containing '{expect}'")
    meta = {"retrieval_method": "user-supplied KEA attachment (survey pop-up not bypassed by the pipeline)",
            "imported_from": file.name, "retrieved_at_utc": pv.utc_now(), "kea_table": table,
            "url": f"{src['landing_page']} (attachment gubun={src['tables'][table]['gubun']})"}
    path, status = archive(cfg, p2, f"{src['source_id']}_{table}", f"kea_2024_{table}{file.suffix.lower()}",
                           data, meta, {**src, "version": "2024 statistics (2025 publication; corrected 2026-04-22)",
                                        "publication_year": 2025})
    dep = {"table1": "kea_table1", "table2": "kea_table2", "table3": "kea_table3", "summary_pdf": "kea_summary_pdf"}[table]
    set_dependency(cfg, p2, dep, "received", path)
    return path, status


# ---------------------------------------------------------------- data.go.kr (public file datasets)
def fetch_datagokr(cfg, refresh: bool = False, session=None, group: str = "datasets") -> list[dict[str, str]]:
    p2 = load_phase2(cfg)
    dsets = p2["sources"]["datagokr"].get(group) or {}
    session = session or make_session(cfg)
    out = []
    for key, d in dsets.items():
        sid = d["source_id"]
        if registered(cfg, p2, sid) and not refresh:
            out.append({"source_id": sid, "status": "cached"})
            continue
        try:
            page = http_request(session, cfg, "GET", f"https://www.data.go.kr/data/{d['pk']}/fileData.do").text
            m = re.search(r"fn_fileDataDown\('(\d+)',\s*'([^']+)',\s*'([^']*)',\s*'(\d+)',\s*'(\d+)'\)", page)
            if not m:
                raise SourceUnavailable("download descriptor not found on dataset page")
            r = http_request(session, cfg, "POST", "https://www.data.go.kr/tcs/dss/selectFileDataDownload.do",
                             data={"publicDataDetailPk": m.group(2), "publicDataPk": d["pk"], "atchFileId": m.group(3),
                                   "fileDetailSn": m.group(4), "publicDataTyCode": "PR0051"})
            j = json.loads(r.text)
            if not j.get("status"):
                raise SourceUnavailable(f"portal refused: {j.get('error', 'unknown')}")
            lim = http_request(session, cfg, "POST", "https://www.data.go.kr/cmm/cmm/check-limit.json",
                               data={"atchFileId": j["atchFileId"], "fileDetailSn": j["fileDetailSn"]}).json()
            if lim.get("needCaptcha"):
                out.append({"source_id": sid, "status": "manual_download_required", "message": "portal requested CAPTCHA"})
                continue
            name = j["dataSetFileDetailInfo"]["dataNm"]
            f = http_request(session, cfg, "GET", "https://www.data.go.kr/cmm/cmm/fileDownload.do",
                             params={"atchFileId": j["atchFileId"], "fileDetailSn": j["fileDetailSn"], "dataNm": name})
            content = f.content
            text = None
            for enc in ("utf-8-sig", "cp949"):
                try:
                    text = content.decode(enc)
                    break
                except UnicodeDecodeError:
                    continue
            ext = "csv"
            if content[:2] == b"PK" or content[:4] == b"\xd0\xcf\x11\xe0":
                ext, enc = "xlsx" if content[:2] == b"PK" else "xls", "binary"
            elif text is None or "," not in text.splitlines()[0]:
                raise SourceUnavailable("downloaded file is not a CSV/XLSX")
            meta = {"retrieval_method": "data.go.kr public file download (no login; check-limit honoured)",
                    "url": f"https://www.data.go.kr/data/{d['pk']}/fileData.do", "dataset_name": name,
                    "reference_date": d["reference_date"], "retrieved_at_utc": pv.utc_now(),
                    "http_status": f.status_code, "encoding_detected": enc}
            src = {"source_id": sid, "publisher": d["publisher"], "title": name,
                   "landing_page": f"https://www.data.go.kr/data/{d['pk']}/fileData.do",
                   "licence": "data.go.kr usage scope: 제한 없음 (no restriction)",
                   "redistribution_status": "Permitted (no restriction stated by portal)",
                   "version": f"reference date {d['reference_date']}", "source_class": "primary_official"}
            path, status = archive(cfg, p2, sid, f"{sid}.{ext}", content, meta, src, f"reference {d['reference_date'] or name[-8:]}")
            out.append({"source_id": sid, "status": status, "path": str(path)})
        except (SourceUnavailable, ValueError, KeyError) as exc:
            out.append({"source_id": sid, "status": "failed", "message": str(exc)[:200]})
    return out


# ---------------------------------------------------------------- manually listed web sources
def fetch_manual_sources(cfg, refresh: bool = False, session=None) -> list[dict[str, str]]:
    """Archive every URL listed in data/phase2/evidence/manual_sources.csv (official releases,
    statute pages, developer/press pages). Offline when already archived."""
    p2 = load_phase2(cfg)
    ms = read_csv(p2path(cfg, p2, "manual_sources"), MANUAL_SOURCE_COLUMNS)
    session = session or make_session(cfg)
    out = []
    for r in ms.fillna("").to_dict("records"):
        sid = r["source_id"]
        if registered(cfg, p2, sid) and not refresh:
            out.append({"source_id": sid, "status": "cached"})
            continue
        if not r["url"]:
            out.append({"source_id": sid, "status": "failed", "message": "no URL"})
            continue
        try:
            resp = http_request(session, cfg, "GET", r["url"])
        except SourceUnavailable as exc:
            out.append({"source_id": sid, "status": "failed", "message": str(exc)[:200]})
            continue
        ctype = (resp.headers.get("Content-Type") or "").lower()
        ext = "pdf" if "pdf" in ctype or resp.content[:4] == b"%PDF" else "html"
        meta = {"retrieval_method": "HTTP GET of listed source URL", "url": r["url"], "http_status": resp.status_code,
                "content_type": resp.headers.get("Content-Type"), "http_last_modified": resp.headers.get("Last-Modified"),
                "http_etag": resp.headers.get("ETag"), "retrieved_at_utc": pv.utc_now()}
        path, status = archive(cfg, p2, sid, f"{sid}.{ext}", resp.content, meta,
                               {**r, "landing_page": r["url"], "redistribution_status":
                                "Unverified - raw kept local" if r["source_class"] != "primary_official"
                                else "Government publication - raw kept local pending KOGL check"})
        out.append({"source_id": sid, "status": status, "path": str(path)})
    return out


def page_text(path: Path) -> str:
    """Plain text of an archived HTML page (for reading/locating quotes; never modifies the original)."""
    s = Path(path).read_bytes().decode("utf-8", errors="ignore")
    s = re.sub(r"<script.*?</script>|<style.*?</style>", " ", s, flags=re.S)
    t = html.unescape(re.sub(r"<[^>]+>", "\n", s))
    return "\n".join(line.strip() for line in t.splitlines() if line.strip())
