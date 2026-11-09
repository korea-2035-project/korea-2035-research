"""IRENA installed renewable capacity (IRENASTAT, PxWeb).

Automated route: the documented PxWeb v1 API. The table, country, metric, technology and
year codes are *discovered at runtime from PxWeb metadata* (no hard-coded endpoints
beyond the documented API base). If the service is unreachable or refuses access, the
status is ``manual_download_required`` and the README describes the official manual
export, which is then loaded with ``korea2035.cli import-irena <file>``.
"""
from __future__ import annotations

import csv
import io
import json
import re
from pathlib import Path
from typing import Any

import pandas as pd

from .. import provenance as pv
from ..settings import out_path, year_range
from . import CACHED, DOWNLOADED, FAILED, MANUAL, DownloadResult, SourceUnavailable, http_request, make_session

MANUAL_INSTRUCTIONS = """IRENA manual export (official IRENASTAT PxWeb tool):
 1. Open https://pxweb.irena.org/ -> IRENASTAT -> 'Power Capacity and Generation'
    -> the electricity statistics table (country/area, technology, data type, grid connection, year).
 2. Select: Country/area = Republic of Korea; Technology = select all;
    Data Type = 'Electricity Installed Capacity (MW)'; Grid connection = All (or select all);
    Year = 1999 (if available) through 2025.
 3. Show table -> Save as 'Comma-delimited with heading' (CSV) or Excel (xlsx).
 4. Note the table title/ID and the 'last updated' date shown by PxWeb.
 5. Run: python -m korea2035.cli import-irena <path-to-export> --table-id "<table id>" --version "<last updated>"
"""


class IRENAImportError(ValueError):
    pass


# ---------------------------------------------------------------- PxWeb API client
def _get_json(session, cfg, url):
    return http_request(session, cfg, "GET", url).json()


def discover_table(session, cfg: dict[str, Any], max_depth: int = 4) -> tuple[str, dict[str, Any]]:
    """Walk the PxWeb folder tree; return (table_url, metadata) for the capacity table."""
    ic = cfg["sources"]["irena"]
    base = ic["pxweb_api_base"].rstrip("/")
    must = [m.lower() for m in ic["table_text_must_contain"]]
    queue = [(base, 0)]
    while queue:
        url, depth = queue.pop(0)
        for item in _get_json(session, cfg, url):
            child = f"{url}/{item['id']}"
            text = str(item.get("text", "")).lower()
            if item.get("type") == "l" and depth < max_depth:
                queue.append((child, depth + 1))
            elif item.get("type") == "t" and all(m in text for m in must):
                meta = _get_json(session, cfg, child)
                if _match_variables(cfg, meta, strict=False):
                    return child, meta
    raise SourceUnavailable("No PxWeb table matching capacity/country metadata was found")


def _match_variables(cfg: dict[str, Any], meta: dict[str, Any], strict: bool = True) -> dict[str, Any] | None:
    ic = cfg["sources"]["irena"]
    cpat = [re.compile(p, re.I) for p in ic["country_value_patterns"]]
    mpat = [re.compile(p, re.I) for p in ic["metric_value_patterns"]]
    y0, y1 = year_range(cfg)
    sel: dict[str, Any] = {}
    for var in meta.get("variables", []):
        code, texts, values = var["code"], var.get("valueTexts", []), var.get("values", [])
        name = (var.get("text", "") + " " + code).lower()
        if any(p.search(t) for t in texts for p in cpat):
            sel[code] = [v for v, t in zip(values, texts) if any(p.search(t) for p in cpat)]
            sel["_country"] = code
        elif any(p.search(t) for t in texts for p in mpat):
            sel[code] = [v for v, t in zip(values, texts) if any(p.search(t) for p in mpat)]
            sel["_metric"] = code
        elif var.get("time") or "year" in name:
            sel[code] = [v for v, t in zip(values, texts) if re.match(r"\d{4}", t) and y0 - 1 <= int(t[:4]) <= y1]
            sel["_year"] = code
        else:
            sel[code] = values  # e.g. technology, grid connection: take all
    ok = all(k in sel for k in ("_country", "_metric", "_year"))
    if not ok and strict:
        raise IRENAImportError(f"PxWeb metadata lacks country/metric/year match: {list(sel)}")
    return sel if ok else None


def query_table(session, cfg, table_url: str, meta: dict[str, Any]) -> tuple[bytes, dict[str, Any]]:
    sel = _match_variables(cfg, meta, strict=True)
    query = {"query": [{"code": c, "selection": {"filter": "item", "values": v}}
                       for c, v in sel.items() if not c.startswith("_")],
             "response": {"format": "csv"}}
    resp = http_request(session, cfg, "POST", table_url, data=json.dumps(query),
                        headers={"Content-Type": "application/json"})
    return resp.content, query


# ---------------------------------------------------------------- parsing (API + manual)
def _read_any(path: Path) -> pd.DataFrame:
    if path.suffix.lower() in (".xlsx", ".xls"):
        return pd.read_excel(path, header=None, dtype=str)
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    # PxWeb exports may start with a one-field title line -> tolerant csv reader, padded rows.
    best: list[list[str]] = []
    for sep in (",", ";", "\t"):
        rows = list(csv.reader(io.StringIO(text), delimiter=sep))
        if max((len(r) for r in rows), default=0) > max((len(r) for r in best), default=0):
            best = rows
    width = max((len(r) for r in best), default=0)
    return pd.DataFrame([r + [""] * (width - len(r)) for r in best if any(c.strip() for c in r)], dtype=str)


def parse_export(cfg: dict[str, Any], path: Path, assume_country: bool = False) -> pd.DataFrame:
    """Parse an IRENASTAT CSV/XLSX (API or manual). Verifies country, metric, unit, years.

    Returns long data: year, original_technology, grid_connection, metric, installed_capacity_mw.
    """
    ic = cfg["sources"]["irena"]
    raw = _read_any(Path(path))
    hdr_idx = None
    for i in range(min(10, len(raw))):
        cells = [str(c).strip().lower() for c in raw.iloc[i].tolist()]
        if sum(bool(c) for c in cells) >= 3 and any(c.startswith("technolog") for c in cells):
            hdr_idx = i
            break
    if hdr_idx is None:
        raise IRENAImportError("No header row containing 'Technology' found")
    preamble = " ".join(" ".join(map(str, raw.iloc[j].tolist())) for j in range(hdr_idx))
    header = [str(c).strip() for c in raw.iloc[hdr_idx].tolist()]
    df = raw.iloc[hdr_idx + 1:].copy()
    df.columns = header
    df = df.loc[:, [c for c in df.columns if c and c.lower() != "nan"]]
    low = {c: c.lower() for c in df.columns}
    find = lambda *keys: next((c for c, l in low.items() if any(k in l for k in keys)), None)  # noqa: E731
    tech_col = find("technolog")
    country_col = find("country", "area")
    metric_col = find("data type", "indicator")
    grid_col = find("grid")
    year_col = next((c for c, l in low.items() if l == "year"), None)
    year_cols = [c for c in df.columns if re.fullmatch(r"\d{4}", c.strip())]

    # Country verification
    cpat = [re.compile(p, re.I) for p in ic["country_value_patterns"]]
    if country_col:
        df = df[df[country_col].astype(str).map(lambda t: any(p.search(t.strip()) for p in cpat))]
        if df.empty:
            raise IRENAImportError("No Republic of Korea rows in export")
    elif not (assume_country or any(p.search(preamble) for p in cpat)):
        raise IRENAImportError("Export has no country column; pass --assume-country only if the query was KOR-only")

    # Metric + unit verification
    unit_texts = [preamble, *df.columns]
    if metric_col and metric_col != tech_col:
        df = df[df[metric_col].astype(str).str.contains("installed capacity", case=False)]
        if df.empty:
            raise IRENAImportError("No 'installed capacity' metric rows in export")
        unit_texts += df[metric_col].unique().tolist()
    elif "capacity" not in " ".join(map(str, unit_texts)).lower():
        raise IRENAImportError("Cannot verify that the export contains installed capacity")
    if not any(re.search(r"\bMW\b", str(t)) for t in unit_texts):
        raise IRENAImportError("Cannot verify unit = MW from export metadata")

    # Grid connection: prefer an 'All' total if present (avoid double counting)
    if grid_col:
        g = df[grid_col].astype(str).str.strip()
        if g.str.lower().isin(["all", "total"]).any():
            df = df[g.str.lower().isin(["all", "total"])]

    ids = [c for c in (tech_col, grid_col, metric_col) if c]
    if year_cols:
        long = df.melt(id_vars=ids, value_vars=year_cols, var_name="year", value_name="v")
    elif year_col:
        val_col = next(c for c in df.columns if c not in (*ids, year_col, country_col))
        long = df.rename(columns={year_col: "year", val_col: "v"})[[*ids, "year", "v"]]
    else:
        raise IRENAImportError("No year column(s) found")

    def num(x):
        s = str(x).replace(",", "").replace(" ", "").strip()
        return None if s in ("", "..", "-", "nan", "None", "…") else float(s)

    out = pd.DataFrame({
        "year": long["year"].astype(str).str[:4].astype(int),
        "original_technology": long[tech_col].astype(str).str.strip(),
        "grid_connection": long[grid_col].astype(str).str.strip() if grid_col else "",
        "metric": long[metric_col].astype(str).str.strip() if metric_col and metric_col != tech_col else "Installed capacity (MW)",
        "installed_capacity_mw": long["v"].map(num),
    })
    dup = out.duplicated(["year", "original_technology", "grid_connection"])
    if dup.any():
        raise IRENAImportError(f"Duplicate year/technology rows in export: {int(dup.sum())}")
    return out.sort_values(["original_technology", "grid_connection", "year"]).reset_index(drop=True)


# ---------------------------------------------------------------- register / entry points
def _register(cfg, path: Path, meta: dict[str, Any], parsed: pd.DataFrame) -> None:
    ic = cfg["sources"]["irena"]
    obs = parsed.dropna(subset=["installed_capacity_mw"])
    yrs = sorted(obs["year"].unique()) if not obs.empty else []
    pv.register_source(out_path(cfg, "sources_register"), {
        "source_id": ic["source_id"], "publisher": ic["publisher"], "dataset_title": ic["dataset_title"],
        "dataset_version": meta.get("version", ""), "publication_date": "",
        "access_date": meta.get("retrieved_at_utc", ""), "source_url": ic["landing_page"],
        "download_url": meta.get("url", ""), "original_filename": meta.get("original_filename", ""),
        "local_path": str(path.relative_to(cfg["root"])), "file_format": path.suffix.lstrip(".").upper(),
        "sha256": pv.sha256_file(path), "licence": ic["licence"],
        "redistribution_status": ic["redistribution_status"],
        "year_coverage": f"{yrs[0]}-{yrs[-1]} ({len(yrs)} years with values)" if yrs else "none",
        "geographic_coverage": ic["geographic_coverage"], "units": ic["units"],
        "notes": f"retrieval={meta.get('retrieval_method')}; table={meta.get('table_id', '')}",
    })


def current_file(cfg: dict[str, Any]) -> Path | None:
    row = pv.current_source(out_path(cfg, "sources_register"), cfg["sources"]["irena"]["source_id"])
    if row and (cfg["root"] / row["local_path"]).exists():
        return cfg["root"] / row["local_path"]
    return None


def download(cfg: dict[str, Any], refresh: bool = False, session=None) -> DownloadResult:
    ic = cfg["sources"]["irena"]
    sid = ic["source_id"]
    existing = current_file(cfg)
    if existing is not None and not refresh:
        return DownloadResult(sid, CACHED, "Using archived IRENA original", [str(existing)])
    session = session or make_session(cfg)
    # IRENA's PxWeb is often unreachable: probe once with a short connect timeout so routine
    # (non-refresh) runs stay fast; --refresh uses the full retry policy.
    if not refresh:
        cfg = {**cfg, "sources": {**cfg["sources"], "http": {**cfg["sources"]["http"], "retries": 1,
               "timeout_seconds": (float(ic.get("connect_timeout_seconds", 20)), float(cfg["sources"]["http"]["timeout_seconds"]))}}}
    try:
        table_url, meta = discover_table(session, cfg)
        content, query = query_table(session, cfg, table_url, meta)
    except (SourceUnavailable, ValueError, KeyError) as exc:
        if existing is not None:
            return DownloadResult(sid, CACHED, f"API unavailable ({exc}); archived original retained", [str(existing)])
        return DownloadResult(sid, MANUAL, f"IRENASTAT PxWeb unavailable: {exc}", [],
                              {"instructions": MANUAL_INSTRUCTIONS})
    m = {"url": table_url, "retrieval_method": "pxweb_api", "query": query,
         "table_id": table_url.rsplit("/", 1)[-1], "version": meta.get("updated", ""),
         "retrieved_at_utc": pv.utc_now()}
    path, status = pv.archive_bytes(cfg["root"] / ic["raw_dir"], "irena_capacity_KOR.csv", content, m)
    try:
        parsed = parse_export(cfg, path)
    except IRENAImportError as exc:
        return DownloadResult(sid, FAILED, f"API response failed verification: {exc}", [str(path)])
    _register(cfg, path, pv.read_meta(path), parsed)
    return DownloadResult(sid, status, "PxWeb API", [str(path)])


def import_export(cfg: dict[str, Any], src: Path, table_id: str = "", version: str = "",
                  assume_country: bool = False) -> DownloadResult:
    ic = cfg["sources"]["irena"]
    src = Path(src)
    parsed = parse_export(cfg, src, assume_country=assume_country)  # verify BEFORE archiving
    meta = {"url": ic["pxweb_portal"], "retrieval_method": "manual_export", "imported_from": src.name,
            "table_id": table_id, "version": version, "retrieved_at_utc": pv.utc_now(),
            "query_note": "Manual IRENASTAT export; see README 'IRENA manual export'"}
    path, status = pv.archive_bytes(cfg["root"] / ic["raw_dir"], src.name, src.read_bytes(), meta)
    _register(cfg, path, pv.read_meta(path), parsed)
    return DownloadResult(ic["source_id"], DOWNLOADED if status == DOWNLOADED else CACHED,
                          f"manual import: {len(parsed)} records", [str(path)])
