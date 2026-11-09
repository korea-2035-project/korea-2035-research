"""Ember yearly electricity data: discovery, download, archiving and schema checks."""
from __future__ import annotations

import csv
import io
import re
from pathlib import Path
from typing import Any

from .. import provenance as pv
from ..settings import out_path
from . import CACHED, DOWNLOADED, FAILED, DownloadResult, SourceUnavailable, http_request, make_session

WIDE = "wide_generation_yearly"
LONG_LEGACY = "long_legacy"
LEGACY_COLUMNS = {"Area", "Year", "Category", "Subcategory", "Variable", "Unit", "Value"}


class EmberSchemaError(ValueError):
    pass


def detect_schema(columns: list[str], expected: list[str]) -> str:
    """Identify the Ember file layout from its header. Never guesses."""
    cols = set(columns)
    if set(expected) <= cols:
        return WIDE
    if LEGACY_COLUMNS <= cols:
        return LONG_LEGACY
    raise EmberSchemaError(
        "Unrecognised Ember schema. Missing expected columns: "
        f"{sorted(set(expected) - cols)}; header was {columns[:12]}...")


def discover_download_url(session, cfg: dict[str, Any]) -> tuple[str, str]:
    """Return (url, how) where how is 'discovered' or 'configured_fallback'."""
    ec = cfg["sources"]["ember"]
    try:
        resp = http_request(session, cfg, "GET", ec["landing_page"])
        m = re.search(ec["link_regex"], resp.text)
        if m:
            return m.group(0), "discovered"
    except SourceUnavailable:
        pass
    return ec["download_url"], "configured_fallback"


def _header(content: bytes) -> list[str]:
    first = content.split(b"\n", 1)[0].decode("utf-8-sig")
    return next(csv.reader(io.StringIO(first)))


def _kor_years(path: Path, iso: str) -> tuple[int, int, int]:
    years = set()
    with open(path, newline="", encoding="utf-8-sig") as fh:
        for row in csv.DictReader(fh):
            if row.get("ISO 3 code") == iso or (row.get("Area") == "South Korea" and "ISO 3 code" not in row):
                years.add(int(row["Year"]))
    if not years:
        raise EmberSchemaError(f"No rows for {iso} in Ember file {path.name}")
    return min(years), max(years), len(years)


def _register(cfg: dict[str, Any], path: Path, meta: dict[str, Any], schema: str) -> None:
    ec = cfg["sources"]["ember"]
    root = cfg["root"]
    y0, y1, n = _kor_years(path, ec["country_iso3"])
    notes = [f"schema={schema}", f"discovery={meta.get('discovery', 'n/a')}"]
    if meta.get("last_modified"):
        notes.append(f"HTTP Last-Modified={meta['last_modified']} (server timestamp, not a publication date)")
    if meta.get("etag"):
        notes.append(f"ETag={meta['etag']}")
    pv.register_source(out_path(cfg, "sources_register"), {
        "source_id": ec["source_id"], "publisher": ec["publisher"],
        "dataset_title": ec["dataset_title"], "dataset_version": "", "publication_date": "",
        "access_date": meta.get("retrieved_at_utc", ""), "source_url": ec["landing_page"],
        "download_url": meta.get("url", ""), "original_filename": meta.get("original_filename", ""),
        "local_path": str(path.relative_to(root)), "file_format": ec["file_format"],
        "sha256": pv.sha256_file(path), "licence": ec["licence"],
        "redistribution_status": ec["redistribution_status"],
        "year_coverage": f"KOR {y0}-{y1} ({n} years)",
        "geographic_coverage": ec["geographic_coverage"], "units": ec["units"],
        "notes": "; ".join(notes),
    })


def current_file(cfg: dict[str, Any]) -> Path | None:
    ec = cfg["sources"]["ember"]
    row = pv.current_source(out_path(cfg, "sources_register"), ec["source_id"])
    if row:
        p = cfg["root"] / row["local_path"]
        if p.exists():
            return p
    return pv.latest_archive(cfg["root"] / ec["raw_dir"], "*.csv")


def download(cfg: dict[str, Any], refresh: bool = False, session=None) -> DownloadResult:
    ec = cfg["sources"]["ember"]
    sid = ec["source_id"]
    existing = current_file(cfg)
    if existing is not None and not refresh:
        if pv.current_source(out_path(cfg, "sources_register"), sid) is None:
            meta = pv.read_meta(existing)
            _register(cfg, existing, meta, meta.get("schema", WIDE))
        return DownloadResult(sid, CACHED, "Using archived original (use --refresh to re-check)",
                              [str(existing)])
    session = session or make_session(cfg)
    try:
        url, how = discover_download_url(session, cfg)
        resp = http_request(session, cfg, "GET", url)
    except SourceUnavailable as exc:
        if existing is not None:
            return DownloadResult(sid, CACHED, f"Refresh failed ({exc}); archived original retained",
                                  [str(existing)])
        return DownloadResult(sid, FAILED, str(exc))
    content = resp.content
    try:
        schema = detect_schema(_header(content), ec["expected_columns"])
    except EmberSchemaError as exc:
        return DownloadResult(sid, FAILED, f"Schema check failed; file not archived: {exc}")
    meta = {"url": url, "discovery": how, "http_status": resp.status_code,
            "content_type": resp.headers.get("Content-Type"),
            "last_modified": resp.headers.get("Last-Modified"), "etag": resp.headers.get("ETag"),
            "retrieved_at_utc": pv.utc_now(), "schema": schema,
            "note": "Body stored exactly as delivered after HTTP transfer decoding (gzip transport)."}
    original = url.rsplit("/", 1)[-1].split("?")[0]
    path, status = pv.archive_bytes(cfg["root"] / ec["raw_dir"], original, content, meta)
    _register(cfg, path, pv.read_meta(path), schema)
    return DownloadResult(sid, DOWNLOADED if status == DOWNLOADED else CACHED,
                          f"{how} URL; schema={schema}", [str(path)])


def import_file(cfg: dict[str, Any], src: Path) -> DownloadResult:
    """Import a manually downloaded official Ember CSV (copied unmodified)."""
    ec = cfg["sources"]["ember"]
    content = Path(src).read_bytes()
    schema = detect_schema(_header(content), ec["expected_columns"])
    meta = {"url": "manual import", "discovery": "manual_import", "imported_from": Path(src).name,
            "retrieved_at_utc": pv.utc_now(), "schema": schema}
    path, status = pv.archive_bytes(cfg["root"] / ec["raw_dir"], Path(src).name, content, meta)
    _register(cfg, path, pv.read_meta(path), schema)
    return DownloadResult(ec["source_id"], status, "manual import", [str(path)])


__all__ = ["download", "import_file", "detect_schema", "current_file", "EmberSchemaError",
           "WIDE", "LONG_LEGACY"]
