"""Evidence ledger: structured sources -> evidence rows; manual (curated) rows are loaded as-is.

Evidence classes (source_class): primary_official | developer | independent_tracker |
secondary_press | academic. Structured extraction never creates a milestone from an
independent tracker (GEM): GEM status is recorded as ``status`` evidence at level 'discovered'.
GENCO dates are used as milestone/COD evidence only if the dataset passes a date-quality check.
"""
from __future__ import annotations

import io
import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .. import provenance as pv
from .common import EVIDENCE_COLUMNS, RECORD_KINDS, SOURCE_CLASSES, load_phase2, p2path, read_csv
from .sources import registered

GEM_TECH = {"Onshore": "onshore_wind", "Offshore hard mount": "offshore_wind", "Offshore floating": "offshore_wind",
            "Offshore mount unknown": "offshore_wind", "Unknown": "wind_unknown"}
GENCO_TECH = {"풍력": "wind", "육상풍력": "onshore_wind", "해상풍력": "offshore_wind", "태양광": "solar_utility"}


def _row(**k) -> dict[str, Any]:
    r = {c: "" for c in EVIDENCE_COLUMNS}
    r.update({k_: ("" if v is None or (isinstance(v, float) and np.isnan(v)) else v) for k_, v in k.items()})
    return r


def _meta_date(path: Path) -> str:
    return str(pv.read_meta(path).get("retrieved_at_utc", ""))[:10]


def in_scope(p2: dict[str, Any], tech: str, mw: float) -> bool:
    th = p2["thresholds_mw"]
    if tech == "offshore_wind":
        return True
    if tech in ("onshore_wind", "wind_unknown"):
        return pd.notna(mw) and mw >= th["onshore_wind"]
    if tech == "solar_utility":
        return pd.notna(mw) and mw >= th["solar_utility"]
    return False


# ---------------------------------------------------------------- GEM
def gem_records(cfg, p2) -> pd.DataFrame:
    """In-scope South Korea GEM phase records (one row per GEM phase)."""
    frames = []
    for key, tech_default in (("gem_wind", None), ("gem_solar", "solar_utility")):
        src = p2["sources"][key]
        path = registered(cfg, p2, src["source_id"])
        if path is None:
            continue
        df = pd.read_excel(path, sheet_name=src["sheet"])
        df = df[df["Country/Area"] == src["country"]].copy()
        df["technology"] = df["Installation Type"].map(GEM_TECH) if tech_default is None else tech_default
        df["floating"] = df.get("Installation Type", pd.Series(index=df.index, dtype=str)).astype(str).str.contains("floating")
        df["source_id"] = src["source_id"]
        df["_path"] = str(path)
        frames.append(df)
    if not frames:
        return pd.DataFrame()
    g = pd.concat(frames, ignore_index=True)
    g = g[[in_scope(p2, t, m) for t, m in zip(g["technology"], g["Capacity (MW)"])]]
    return g.reset_index(drop=True)


def gem_evidence(cfg, p2, g: pd.DataFrame) -> list[dict[str, Any]]:
    rows = []
    for r in g.to_dict("records"):
        key = r["GEM phase ID"]
        base = dict(project_key=key, source_id=r["source_id"], source_class="independent_tracker",
                    source_url=str(r.get("Wiki URL", "") or ""), publication_year="2026",
                    retrieval_date=_meta_date(Path(r["_path"])), language="en", collected_by="structured:gem",
                    locator=f"sheet={'Data' if r['technology'] != 'solar_utility' else 'Utility-Scale (1 MW+)'}; GEM phase ID={key}")
        asof = str(r.get("Date Last Researched", "")).replace("/", "-")[:10]

        def add(kind, field, value, unit="", date_value="", precision="", quote=""):
            if value is None or (isinstance(value, float) and np.isnan(value)) or str(value).strip() in ("", "nan", "--"):
                return
            rows.append(_row(evidence_id=f"GEM:{key}:{field}", record_kind=kind, field=field, value=value, unit=unit,
                             date_value=date_value, date_precision=precision, quote=quote, **base))
        add("project_attribute", "project_name", r["Project Name"])
        add("project_attribute", "phase_name", r.get("Phase Name"))
        add("project_attribute", "local_name", r.get("Project Name in Local Language / Script"))
        add("project_attribute", "other_names", r.get("Other Name(s)"))
        add("project_attribute", "technology", r["technology"])
        if r["technology"] == "offshore_wind":
            it = str(r.get("Installation Type", ""))
            add("project_attribute", "foundation", "floating" if "floating" in it else ("fixed" if "hard mount" in it else "unknown"))
        add("project_attribute", "installation_type", r.get("Installation Type"))
        add("project_attribute", "capacity_mw", r["Capacity (MW)"], "MW", date_value=asof, precision="day")
        add("project_attribute", "capacity_rating", r.get("Capacity Rating"))
        add("project_attribute", "owner", r.get("Owner"))
        add("project_attribute", "province", r.get("State/Province"))
        add("project_attribute", "latitude", r.get("Latitude"))
        add("project_attribute", "longitude", r.get("Longitude"))
        add("project_attribute", "gem_location_id", r.get("GEM location ID"))
        add("status", "gem_status", r["Status"], date_value=asof, precision="day",
            quote="GEM status (independent tracker; not a verified milestone)")
        sy = r.get("Start year")
        if pd.notna(sy):
            kind_f = "gem_start_year_actual" if r["Status"] == "operating" else "gem_start_year_expected"
            add("commissioning", kind_f, int(sy), date_value=str(int(sy)), precision="year")
    return rows


# ---------------------------------------------------------------- GENCO (data.go.kr)
def _read_genco(path: Path) -> pd.DataFrame:
    b = Path(path).read_bytes()
    for enc in ("utf-8-sig", "cp949"):
        try:
            return pd.read_csv(io.StringIO(b.decode(enc)), dtype=str)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"cannot decode {path}")


def genco_date_quality(df: pd.DataFrame, start_col: str | None, end_col: str | None) -> tuple[bool, str]:
    """Dataset-level check: are construction/completion dates usable as milestone evidence?"""
    years = []
    bad_order = 0
    for s, e in zip(df[start_col] if start_col else [None] * len(df), df[end_col] if end_col else [None] * len(df)):
        ys = re.match(r"(\d{4})", str(s or "")); ye = re.match(r"(\d{4})", str(e or ""))
        if ye:
            years.append(int(ye.group(1)))
        if ys:
            years.append(int(ys.group(1)))
        if ys and ye and str(e)[:7] < str(s)[:7]:
            bad_order += 1
    if not years:
        return False, "no dates"
    top = pd.Series(years).value_counts(normalize=True).iloc[0]
    if top >= 0.8 and len(set(years)) <= 2:
        return False, f"dates collapsed onto one year ({pd.Series(years).mode().iloc[0]}): {top:.0%} of values"
    if bad_order:
        return False, f"{bad_order} records with completion before construction"
    return True, "plausible spread of years; completion never precedes construction"


def genco_records(cfg, p2) -> tuple[pd.DataFrame, list[dict[str, str]]]:
    out, quality = [], []
    for key, d in p2["sources"]["datagokr"]["datasets"].items():
        path = registered(cfg, p2, d["source_id"])
        if path is None:
            continue
        df = _read_genco(path)
        cap_col = next(c for c in df.columns if "용량" in c and "지분" not in c)
        tech_col = next(c for c in df.columns if c in ("에너지원", "시설구분"))
        name_col = next(c for c in df.columns if c in ("사업명", "시설명"))
        start_col = next((c for c in df.columns if "착공" in c), None)
        end_col = next((c for c in df.columns if "준공" in c), None)
        ok, why = genco_date_quality(df, start_col, end_col)
        quality.append({"source_id": d["source_id"], "dates_usable": ok, "reason": why,
                        "reference_date": d["reference_date"]})
        df = df.reset_index().rename(columns={"index": "_row"})
        df["capacity_mw"] = pd.to_numeric(df[cap_col], errors="coerce") / 1000.0
        df["technology_raw"] = df[tech_col]
        df["technology"] = df[tech_col].map(GENCO_TECH)
        df["name"] = df[name_col]
        df["location"] = df.get("위치", "")
        df["start"] = df[start_col] if start_col else ""
        df["end"] = df[end_col] if end_col else ""
        df["equity_mw"] = pd.to_numeric(df.get("지분반영용량", pd.Series(dtype=str)), errors="coerce") / 1000.0
        df["investment_type"] = df.get("투자유형", "")
        df["source_id"], df["publisher"], df["reference_date"] = d["source_id"], d["publisher"], d["reference_date"]
        df["dates_usable"], df["_path"] = ok, str(path)
        # GENCO 'wind' is not split onshore/offshore: offshore if the record says so ('해상')
        is_off = df["name"].astype(str).str.contains("해상") | df["location"].astype(str).str.contains("해상")
        df.loc[df["technology"] == "wind", "technology"] = np.where(is_off[df["technology"] == "wind"], "offshore_wind", "onshore_wind")
        df = df[df["technology"].notna()]
        df = df[[in_scope(p2, t, m) for t, m in zip(df["technology"], df["capacity_mw"])]]
        out.append(df)
    return (pd.concat(out, ignore_index=True) if out else pd.DataFrame()), quality


def genco_evidence(g: pd.DataFrame) -> list[dict[str, Any]]:
    rows = []
    for r in g.to_dict("records"):
        rid = f"{r['source_id']}:row{int(r['_row']) + 1}"
        base = dict(project_key=f"GENCO:{rid}", source_id=r["source_id"], source_class="primary_official",
                    source_url="", publication_year="", retrieval_date=_meta_date(Path(r["_path"])), language="ko",
                    collected_by="structured:genco", locator=f"CSV row {int(r['_row']) + 1} (reference date {r['reference_date']})")

        def add(kind, field, value, unit="", date_value="", precision="", quote="", notes=""):
            if value is None or (isinstance(value, float) and np.isnan(value)) or str(value).strip() in ("", "nan"):
                return
            rows.append(_row(evidence_id=f"{rid}:{field}", record_kind=kind, field=field, value=value, unit=unit,
                             date_value=date_value, date_precision=precision, quote=quote, notes=notes, **base))
        add("project_attribute", "project_name", r["name"], quote=str(r["name"]))
        add("project_attribute", "technology", r["technology"], quote=str(r["technology_raw"]))
        add("project_attribute", "capacity_mw", round(r["capacity_mw"], 6), "MW", date_value=r["reference_date"], precision="day")
        add("project_attribute", "owner", r["publisher"])
        add("project_attribute", "location_text", r["location"])
        if pd.notna(r.get("equity_mw")):
            add("project_attribute", "genco_equity_mw", round(r["equity_mw"], 6), "MW")
        add("status", "genco_listed_status_as_of", "listed_in_genco_dataset", date_value=r["reference_date"],
            precision="day", quote="listed in GENCO renewable project dataset; status valid only as of reference date")
        note = "" if r["dates_usable"] else "dataset dates failed quality check; NOT used as milestone evidence"
        for fld, val in (("construction_start", r["start"]), ("cod", r["end"])):
            m = re.match(r"(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?", str(val or ""))
            if not m:
                continue
            prec = "day" if m.group(3) else ("month" if m.group(2) else "year")
            kind = "milestone" if r["dates_usable"] else "investigation_fact"
            add(kind, fld if r["dates_usable"] else f"unusable_{fld}", m.group(0), date_value=m.group(0),
                precision=prec, notes=note)
    return rows


# ---------------------------------------------------------------- manual ledger + validation
def manual_evidence(cfg, p2) -> pd.DataFrame:
    return read_csv(p2path(cfg, p2, "manual_evidence"), EVIDENCE_COLUMNS)


def validate_ledger(ev: pd.DataFrame, register: list[dict[str, str]]) -> list[str]:
    """Structural problems (returned as messages; the validation module turns them into checks)."""
    issues = []
    if ev["evidence_id"].duplicated().any():
        issues.append(f"duplicate evidence_id: {ev.loc[ev['evidence_id'].duplicated(), 'evidence_id'].tolist()[:5]}")
    bad_kind = set(ev["record_kind"].dropna()) - RECORD_KINDS
    if bad_kind:
        issues.append(f"unknown record_kind: {sorted(bad_kind)}")
    bad_cls = set(ev["source_class"].dropna()) - SOURCE_CLASSES
    if bad_cls:
        issues.append(f"unknown source_class: {sorted(bad_cls)}")
    pd_bad = ev["publication_date"].dropna()
    pd_bad = pd_bad[~pd_bad.astype(str).str.fullmatch(r"\d{4}-\d{2}-\d{2}")]
    if len(pd_bad):
        issues.append(f"non-ISO publication_date values: {pd_bad.unique().tolist()[:5]}")
    regs = {r["source_id"] for r in register}
    missing = sorted(set(ev["source_id"].dropna()) - regs)
    if missing:
        issues.append(f"evidence cites unarchived sources: {missing[:8]}")
    if ev["retrieval_date"].isna().any():
        issues.append(f"{int(ev['retrieval_date'].isna().sum())} evidence rows lack retrieval_date")
    return issues


def build_ledger(cfg, p2) -> dict[str, Any]:
    g = gem_records(cfg, p2)
    gc, quality = genco_records(cfg, p2)
    rows = gem_evidence(cfg, p2, g) + genco_evidence(gc)
    ev = pd.concat([pd.DataFrame(rows, columns=EVIDENCE_COLUMNS), manual_evidence(cfg, p2)], ignore_index=True)
    ev = ev.replace({"": pd.NA})
    # manual rows: retrieval date defaults to the archive date of their source
    reg = pv.read_sources(p2path(cfg, p2, "phase2_register"))
    acc = {r["source_id"]: r["access_date"][:10] for r in reg}
    ev["retrieval_date"] = ev["retrieval_date"].fillna(ev["source_id"].map(acc))
    return {"ledger": ev, "gem": g, "genco": gc, "genco_quality": pd.DataFrame(quality), "register": reg}


# ---------------------------------------------------------------- quote verification
def _source_text(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        from pypdf import PdfReader
        return " ".join((p.extract_text() or "") for p in PdfReader(str(path)).pages)
    from .sources import page_text
    return page_text(path)


def verify_quotes(cfg, p2, ev: pd.DataFrame) -> pd.DataFrame:
    """For every curated row with a quote, confirm the quote occurs in the archived original
    (comparison ignores all whitespace, which PDF/HTML extraction does not preserve)."""
    cache: dict[str, str | None] = {}
    rows = []
    for r in ev[ev["collected_by"].astype(str).str.startswith("manual")].to_dict("records"):
        q = str(r.get("quote") or "")
        sid = r["source_id"]
        if sid not in cache:
            p = registered(cfg, p2, sid)
            cache[sid] = re.sub(r"\s+", "", _source_text(p)) if p is not None else None
        txt = cache[sid]
        if not q or q == "nan":
            status = "no_quote"
        elif txt is None:
            status = "source_not_archived"
        else:
            status = "found" if re.sub(r"\s+", "", q) in txt else "not_found"
        rows.append({"evidence_id": r["evidence_id"], "source_id": sid, "quote_status": status})
    return pd.DataFrame(rows, columns=["evidence_id", "source_id", "quote_status"])
