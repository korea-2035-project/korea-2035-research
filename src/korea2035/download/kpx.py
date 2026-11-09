"""KPX EPSIS retrieval: official table pages -> archived originals -> three consolidated CSVs.

EPSIS table pages are served as HTML in which the full annual table is embedded as
JavaScript (``gridData.push({...})`` inside per-year blocks). The page's own CSV/EXCEL
buttons export that same embedded data client-side. This module therefore:

1. fetches each official page once (polite throttling, identified User-Agent, no
   hidden endpoints, no circumvention of any access control);
2. archives the HTML response byte-for-byte with SHA-256 under
   ``data/raw/kpx/original_exports/``;
3. parses the embedded rows into a long, UTF-8 consolidated CSV at the required name.

The consolidated CSVs are *derived from official KPX originals*; they are not raw
byte-for-byte originals. A manual import route accepts the CSV/XLSX files produced
by the EPSIS export buttons.
"""
from __future__ import annotations

import html as htmllib
import re
import time
from pathlib import Path
from typing import Any

import pandas as pd

from .. import provenance as pv
from ..settings import out_path, year_range
from . import CACHED, DOWNLOADED, FAILED, MANUAL, DownloadResult, SourceUnavailable, http_request, make_session

TABLE_KEYS = ("generation_by_energy", "generation_by_source", "capacity_by_energy")
REQUIRED_FILENAMES = {
    "generation_by_energy": "kpx_generation_by_energy_2000_2025.csv",
    "generation_by_source": "kpx_generation_by_source_2000_2025.csv",
    "capacity_by_energy": "kpx_capacity_by_energy_2000_2025.csv",
}
CSV_COLUMNS = [
    "year", "table_id", "source_id", "row_index", "original_label_ko", "label_normalised",
    "label_en", "kpx_category", "column_field", "column_header", "value", "unit",
    "retrieval_method", "source_file", "source_file_sha256",
]

_TOKEN = re.compile(
    r'val\(\)\s*==\s*"(?P<year_a>\d{4})"'                       # by-energy pages: year selector block
    r'|if\(\s*"(?P<year_b>\d{4})"\s*>=\s*beginDate'                 # by-source page: one row per year
    r'|idx\s*=\s*"(?P<idx>\d+)";\s*genName\s*=\s*"(?P<gen>[^"]*)";'  # row label (first assignment only)
    r'|\b(?P<cfield>c\d+)\s*=\s*(?:textFormmat\(\s*)?"(?P<cval>[^"]*)"'
    r'|(?P<push>gridData\.push\()'
)
_LAYOUT = re.compile(
    r'<DataGridColumnGroup\s+headerText="(?P<group>[^"]*)"'
    r'|(?P<close></DataGridColumnGroup>)'
    r'|<DataGridColumn\s+dataField="(?P<field>c\d+)"[^>]*?headerText="(?P<header>[^"]*)"'
)
_UNIT = re.compile(r'class="unit">\s*\(\s*Unit\s*:\s*([^)<]+?)\s*\)', re.I)


class KPXParseError(ValueError):
    pass


def clean_header(text: str) -> str:
    t = text.replace("\\", "")
    t = re.sub(r"&lt;\s*br\s*&gt;|<br\s*/?>", " ", t, flags=re.I)
    t = htmllib.unescape(htmllib.unescape(t))
    return re.sub(r"\s+", " ", t).strip()


def normalise_label(label: str) -> str:
    """'총      계' -> '총계'; '풍력Wind' -> '풍력'. Original is always retained separately."""
    t = re.sub(r"\s+", "", label)
    if re.search(r"[가-힣]", t):
        t = re.sub(r"[A-Za-z]+$", "", t)
    return t


def parse_columns(page: str) -> dict[str, str]:
    """Map dataField (c1..cN) -> full header path, from the first grid layout found."""
    cols: dict[str, str] = {}
    stack: list[str] = []
    for m in _LAYOUT.finditer(page):
        if m.group("group") is not None:
            stack.append(clean_header(m.group("group")))
        elif m.group("close"):
            if stack:
                stack.pop()
        else:
            f = m.group("field")
            if f not in cols:
                cols[f] = " > ".join([*stack, clean_header(m.group("header"))])
    return cols


def parse_unit(page: str) -> str | None:
    m = _UNIT.search(page)
    return m.group(1).strip() if m else None


def parse_page(page: str) -> list[dict[str, Any]]:
    """Parse embedded annual rows. Returns one record per (year, row, column)."""
    records: list[dict[str, Any]] = []
    year: int | None = None
    idx: str | None = None
    label: str | None = None
    vals: dict[str, str] = {}
    for m in _TOKEN.finditer(page):
        if m.group("year_a") or m.group("year_b"):
            year = int(m.group("year_a") or m.group("year_b"))
            idx, label, vals = None, None, {}
            if m.group("year_b"):
                label = ""  # one-row-per-year layout
        elif m.group("idx"):
            idx, label, vals = m.group("idx"), m.group("gen"), {}
        elif m.group("cfield"):
            vals[m.group("cfield")] = m.group("cval")
        elif m.group("push"):
            if year is None or label is None or not vals:
                continue
            for field, raw in vals.items():
                raw = raw.replace(",", "").strip()
                value = float(raw) if raw not in ("", "-") else None
                records.append({"year": year, "row_index": idx or "", "original_label_ko": label,
                                "column_field": field, "value": value})
            vals = {}
    return records


def _label_info(cfg: dict[str, Any], label: str) -> tuple[str, str, str]:
    norm = normalise_label(label)
    rows = cfg["mapping"]["kpx"]["rows"]
    info = rows.get(norm)
    if info is None:
        return norm, "", "unclassified"
    return norm, info.get("label_en", ""), info["category"]


def to_frame(cfg: dict[str, Any], key: str, page: str, source_file: str, sha: str,
             method: str = "official_page_embedded_data") -> pd.DataFrame:
    tcfg = cfg["sources"]["kpx"]["tables"][key]
    recs = parse_page(page)
    if not recs:
        raise KPXParseError(f"No embedded data rows found for KPX {tcfg['menu_id']}")
    cols = parse_columns(page)
    unit = parse_unit(page) or tcfg["unit"]
    if unit != tcfg["unit"]:
        raise KPXParseError(f"KPX {tcfg['menu_id']} unit changed: page says {unit!r}, config {tcfg['unit']!r}")
    df = pd.DataFrame.from_records(recs)
    info = df["original_label_ko"].map(lambda s: _label_info(cfg, s) if s else ("", "", "year_row"))
    df["label_normalised"] = [i[0] for i in info]
    df["label_en"] = [i[1] for i in info]
    df["kpx_category"] = [i[2] for i in info]
    df["column_header"] = df["column_field"].map(cols).fillna("")
    df["table_id"] = tcfg["menu_id"]
    df["source_id"] = tcfg["source_id"]
    df["unit"] = unit
    df["retrieval_method"] = method
    df["source_file"] = source_file
    df["source_file_sha256"] = sha
    df = df.drop_duplicates(subset=["year", "row_index", "original_label_ko", "column_field"], keep="first")
    return df[CSV_COLUMNS].sort_values(["year", "row_index", "column_field"], kind="stable").reset_index(drop=True)


def _split_years(cfg: dict[str, Any], df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    y0, y1 = year_range(cfg)
    main = df[(df["year"] >= y0) & (df["year"] <= y1)]
    pre = df[df["year"] < y0]
    return main, pre


def _data_signature(df: pd.DataFrame) -> str:
    cols = ["year", "original_label_ko", "column_field", "value"]
    return pv.sha256_bytes(df[cols].to_csv(index=False).encode())


def _write_outputs(cfg: dict[str, Any], key: str, df: pd.DataFrame) -> tuple[Path, int, tuple[int, int]]:
    root = cfg["root"]
    tcfg = cfg["sources"]["kpx"]["tables"][key]
    main, pre = _split_years(cfg, df)
    if main.empty:
        raise KPXParseError(f"KPX {tcfg['menu_id']}: no rows in the study period")
    out = root / tcfg["output"]
    out.parent.mkdir(parents=True, exist_ok=True)
    main.to_csv(out, index=False, encoding="utf-8")
    if not pre.empty:
        pre_path = root / "data" / "supplemental_pre2000" / f"kpx_{key}_pre2000.csv"
        pre.to_csv(pre_path, index=False, encoding="utf-8")
    return out, len(main), (int(main["year"].min()), int(main["year"].max()))


def _register(cfg: dict[str, Any], key: str, path: Path, meta: dict[str, Any], df: pd.DataFrame) -> None:
    kc = cfg["sources"]["kpx"]
    tcfg = kc["tables"][key]
    years = sorted(df["year"].unique())
    pv.register_source(out_path(cfg, "sources_register"), {
        "source_id": tcfg["source_id"], "publisher": kc["publisher"],
        "dataset_title": tcfg["dataset_title"], "dataset_version": "", "publication_date": "",
        "access_date": meta.get("retrieved_at_utc", ""), "source_url": tcfg["url"],
        "download_url": meta.get("url", tcfg["url"]),
        "original_filename": meta.get("original_filename", ""),
        "local_path": str(path.relative_to(cfg["root"])),
        "file_format": "HTML (embedded table data)" if path.suffix == ".html" else path.suffix.lstrip(".").upper(),
        "sha256": pv.sha256_file(path), "licence": kc["licence"],
        "redistribution_status": kc["redistribution_status"],
        "year_coverage": f"{years[0]}-{years[-1]} ({len(years)} years in original)",
        "geographic_coverage": kc["geographic_coverage"], "units": tcfg["unit"],
        "notes": tcfg["scope_note"] + f" Consolidated CSV: {tcfg['output']} (derived).",
    })


def current_original(cfg: dict[str, Any], key: str) -> Path | None:
    tcfg = cfg["sources"]["kpx"]["tables"][key]
    row = pv.current_source(out_path(cfg, "sources_register"), tcfg["source_id"])
    if row and (cfg["root"] / row["local_path"]).exists():
        return cfg["root"] / row["local_path"]
    return pv.latest_archive(cfg["root"] / cfg["sources"]["kpx"]["raw_dir"], f"kpx_{tcfg['menu_id']}_*")


def rebuild_from_original(cfg: dict[str, Any], key: str) -> DownloadResult:
    """Re-derive the consolidated CSV from the archived original (offline, idempotent)."""
    tcfg = cfg["sources"]["kpx"]["tables"][key]
    orig = current_original(cfg, key)
    if orig is None or orig.suffix != ".html":
        return DownloadResult(tcfg["source_id"], MANUAL, "No archived official page to rebuild from")
    page = orig.read_text(encoding="utf-8", errors="replace")
    df = to_frame(cfg, key, page, orig.name, pv.sha256_file(orig))
    out, n, cov = _write_outputs(cfg, key, df)
    return DownloadResult(tcfg["source_id"], CACHED, f"rebuilt from archived original; {n} records {cov[0]}-{cov[1]}",
                          [str(orig), str(out)], {"coverage": cov, "records": n})


def download_table(cfg: dict[str, Any], key: str, refresh: bool = False, session=None) -> DownloadResult:
    root = cfg["root"]
    kc = cfg["sources"]["kpx"]
    tcfg = kc["tables"][key]
    sid = tcfg["source_id"]
    out = root / tcfg["output"]
    if not refresh and out.exists() and current_original(cfg, key) is not None:
        prev = pd.read_csv(out)
        cov = (int(prev["year"].min()), int(prev["year"].max()))
        return DownloadResult(sid, CACHED, f"consolidated CSV present ({cov[0]}-{cov[1]})",
                              [str(out)], {"coverage": cov, "records": len(prev)})
    session = session or make_session(cfg)
    try:
        resp = http_request(session, cfg, "GET", tcfg["url"])
    except SourceUnavailable as exc:
        return DownloadResult(sid, MANUAL, f"Official page unavailable ({exc}); use manual export + import-kpx")
    content = resp.content
    page = content.decode(resp.encoding or "utf-8", errors="replace")
    sha = pv.sha256_bytes(content)
    try:
        df = to_frame(cfg, key, page, "", sha)
    except KPXParseError as exc:
        return DownloadResult(sid, MANUAL, f"Page retrieved but no parseable table ({exc}); use manual export")
    # Idempotence: if data are unchanged vs the current consolidated CSV, keep the existing archive.
    if out.exists() and current_original(cfg, key) is not None:
        prev = pd.read_csv(out)
        main, _ = _split_years(cfg, df)
        if _data_signature(prev) == _data_signature(main.reset_index(drop=True)):
            return DownloadResult(sid, CACHED, "re-checked: embedded data unchanged", [str(out)],
                                  {"coverage": (int(prev["year"].min()), int(prev["year"].max())), "records": len(prev)})
    meta = {"url": tcfg["url"], "http_status": resp.status_code, "content_type": resp.headers.get("Content-Type"),
            "retrieved_at_utc": pv.utc_now(), "menu_id": tcfg["menu_id"],
            "note": "Official EPSIS page HTML stored unmodified; table data are embedded in page script."}
    path, _ = pv.archive_bytes(root / kc["raw_dir"], f"kpx_{tcfg['menu_id']}_{key}.html", content, meta)
    df["source_file"] = path.name
    _register(cfg, key, path, pv.read_meta(path), df)
    out, n, cov = _write_outputs(cfg, key, df)
    return DownloadResult(sid, DOWNLOADED, f"{n} records, years {cov[0]}-{cov[1]}", [str(path), str(out)],
                          {"coverage": cov, "records": n})


def download(cfg: dict[str, Any], refresh: bool = False, session=None) -> list[DownloadResult]:
    session = session or make_session(cfg)
    results = []
    for i, key in enumerate(TABLE_KEYS):
        if i and refresh:
            time.sleep(float(cfg["sources"]["http"]["throttle_seconds"]))
        try:
            results.append(download_table(cfg, key, refresh=refresh, session=session))
        except Exception as exc:  # noqa: BLE001 - report, never crash the whole stage
            results.append(DownloadResult(cfg["sources"]["kpx"]["tables"][key]["source_id"], FAILED, repr(exc)))
    return results


# ------------------------------------------------------------------ manual import
def _read_export(path: Path) -> pd.DataFrame:
    if path.suffix.lower() in (".xlsx", ".xls"):
        return pd.read_excel(path, header=0, dtype=str)
    for enc in ("utf-8-sig", "cp949", "euc-kr"):
        try:
            return pd.read_csv(path, dtype=str, encoding=enc)
        except UnicodeDecodeError:
            continue
    raise KPXParseError(f"Cannot decode {path.name} (tried utf-8, cp949, euc-kr)")


def import_export(cfg: dict[str, Any], key: str, src: Path, year: int | None = None) -> DownloadResult:
    """Import a file produced by the EPSIS CSV/EXCEL buttons.

    by-energy tables export one selected year per file -> ``year`` is required.
    The original is preserved unmodified; rows are appended to the consolidated CSV.
    Existing rows for the same year are never silently replaced.
    """
    if key not in TABLE_KEYS:
        raise ValueError(f"table must be one of {TABLE_KEYS}")
    root = cfg["root"]
    kc = cfg["sources"]["kpx"]
    tcfg = kc["tables"][key]
    src = Path(src)
    raw = _read_export(src)
    if raw.empty or raw.shape[1] < 2:
        raise KPXParseError(f"{src.name}: no table data found")
    content = src.read_bytes()
    meta = {"url": tcfg["url"], "retrieval_method": "manual_export_button", "imported_from": src.name,
            "retrieved_at_utc": pv.utc_now(), "menu_id": tcfg["menu_id"], "declared_year": year}
    path, _ = pv.archive_bytes(root / kc["raw_dir"], f"kpx_{tcfg['menu_id']}_{src.name}", content, meta)
    first = raw.columns[0]
    recs = []
    for _, r in raw.iterrows():
        label = str(r[first]).strip()
        if tcfg["layout"] == "one_row_per_year":
            if not re.fullmatch(r"\d{4}", label):
                continue
            yr, lab = int(label), ""
        else:
            if year is None:
                raise KPXParseError("--year is required for by-energy exports (one year per export)")
            yr, lab = int(year), label
        for col in raw.columns[1:]:
            v = str(r[col]).replace(",", "").strip()
            val = None if v in ("", "-", "nan", "None") else float(v)
            recs.append({"year": yr, "row_index": "", "original_label_ko": lab, "column_field": "",
                         "column_header": clean_header(str(col)), "value": val})
    if not recs:
        raise KPXParseError(f"{src.name}: no data rows recognised")
    df = pd.DataFrame.from_records(recs)
    info = df["original_label_ko"].map(lambda s: _label_info(cfg, s) if s else ("", "", "year_row"))
    df["label_normalised"] = [i[0] for i in info]
    df["label_en"] = [i[1] for i in info]
    df["kpx_category"] = [i[2] for i in info]
    df["table_id"], df["source_id"], df["unit"] = tcfg["menu_id"], tcfg["source_id"], tcfg["unit"]
    df["retrieval_method"] = "manual_export_button"
    df["source_file"], df["source_file_sha256"] = path.name, pv.sha256_file(path)
    df = df[CSV_COLUMNS]
    out = root / tcfg["output"]
    if out.exists():
        prev = pd.read_csv(out)
        clash = set(prev["year"]) & set(df["year"])
        if clash:
            raise KPXParseError(f"Consolidated CSV already has years {sorted(clash)}; remove them explicitly first")
        df = pd.concat([prev, df], ignore_index=True)
    main, _ = _split_years(cfg, df)
    _register(cfg, key, path, pv.read_meta(path), df)
    out.parent.mkdir(parents=True, exist_ok=True)
    main.sort_values(["year", "original_label_ko", "column_header"], kind="stable").to_csv(out, index=False)
    return DownloadResult(tcfg["source_id"], DOWNLOADED, f"manual import of {src.name}", [str(path), str(out)])
