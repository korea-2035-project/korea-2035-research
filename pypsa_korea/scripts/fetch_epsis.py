"""KPX EPSIS tables used by the Stage Two baseline (public pages; the same request each page's own search button issues;
no login or access control involved). Raw responses are archived byte-for-byte; parsed CSVs are derived.

Tables
  gen_by_plant  menu 060105  plant-level capacity, gross/net generation, load factor, by year
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd

from fetch_common import RAW, guard_disk, now, record, session, sha256

BASE = "https://epsis.kpx.or.kr/epsisnew"
OUT = RAW / "epsis"

_CVAL = re.compile(r'\b(c\d+)\s*=\s*textFormmat\(\s*"([^"]*)"')
_NAME = re.compile(r'\b(year|power|fuel2|comp|equip)\s*=\s*"([^"]*)"')


def parse_grid_js(text: str) -> pd.DataFrame:
    """Static parse (no JavaScript execution) of the EPSIS 060105 response.

    The response contains a dead branch (`if(""=="Y")`, never executed by the page) and the executed `else` branch.
    Only the executed branch is parsed. Each row block assigns cN = textFormmat("<value>", count), then the Korean
    names (year, power, fuel2, comp, equip) followed by English-translation chains; the FIRST assignment of each name
    in a block is the Korean original. The block ends at gridData.push(...)."""
    live = text[text.index('}else{', text.index('if(""=="Y")')):]
    rows = []
    for block in live.split("gridData.push(")[:-1]:
        c = dict(_CVAL.findall(block))
        if not c:
            continue
        names = {}
        for k, v in _NAME.findall(block):
            names.setdefault(k, v)
        rows.append({"Period": names.get("year"), "Power": names.get("power"), "Fuel2": names.get("fuel2"), "Comp": names.get("comp"),
                     "Equip": names.get("equip"), **c})
    return pd.DataFrame(rows)


def gen_by_plant(s, year: int, parse_only: bool = False) -> Path:
    raw = OUT / f"epsis_060105_gen_by_plant_{year}.js"
    if parse_only and raw.exists():
        class _R:  # re-parse the archived response without re-downloading
            text, content, status_code = raw.read_text(), raw.read_bytes(), "archived"
        r = _R()
    else:
        r = None
    if r is None:
        r = _fetch(s, year)
        raw.parent.mkdir(parents=True, exist_ok=True)
        raw.write_bytes(r.content)
    return _parse_and_record(r, raw, year)


def _fetch(s, year):
    s.get(f"{BASE}/selectEkgeGepGbpGrid.do", params={"menuId": "060105", "locale": "eng"}, timeout=60)
    r = s.post(f"{BASE}/selectEkgeAiq.ajax", timeout=180,
               data={"beginDate": str(year), "endDate": str(year), "selYear": "Y", "noOrdby": "", "noOrdby2": "", "nmPower": "",
                     "locale": "eng"})
    r.raise_for_status()
    return r


def _parse_and_record(r, raw, year):
    df = parse_grid_js(r.text)
    ren = {"Period": "year", "Power": "facility_type_ko", "Fuel2": "fuel_ko", "Comp": "company_ko", "Equip": "plant_ko", "Equip2": "plant_en",
           "c1": "capacity_kw", "c2": "gross_generation_mwh", "c3": "aux_use_mwh", "c4": "net_generation_mwh", "c5": "max_kw", "c6": "avg_kw",
           "c7": "load_factor_pct", "c8": "use_rate_pct", "c9": "aux_use_rate_pct"}
    df = df[df["Period"] == str(year)]                       # drop subtotal rows (empty type)
    df = df.rename(columns=ren)[[c for c in ren.values() if c in df.rename(columns=ren).columns]]
    for c in ("capacity_kw", "gross_generation_mwh", "aux_use_mwh", "net_generation_mwh", "max_kw", "avg_kw", "load_factor_pct", "use_rate_pct", "aux_use_rate_pct"):
        if c in df:
            df[c] = pd.to_numeric(df[c].astype(str).str.replace(",", ""), errors="coerce")
    csv = OUT / f"epsis_060105_gen_by_plant_{year}.csv"
    df.to_csv(csv, index=False, lineterminator="\n")
    record({"dataset_id": f"epsis_060105_{year}", "description": f"KPX EPSIS generation by plant (menu 060105), {year}", "publisher": "Korea Power Exchange (KPX) EPSIS",
            "url": f"{BASE}/selectEkgeGepGbpGrid.do?menuId=060105 (request: selectEkgeAiq.ajax, beginDate=endDate={year})",
            "local_path": str(raw), "bytes": raw.stat().st_size, "sha256": sha256(raw), "access_date_utc": now(), "version": f"year {year} as served on access date",
            "licence": "KPX EPSIS public statistics (redistribution terms not confirmed; raw kept local)",
            "integrity_check": f"HTTP {r.status_code}; {len(df)} rows parsed", "notes": f"parsed CSV: {csv.name} (sha256 {sha256(csv)[:12]})"})
    return csv


PROV_EN = {"서울": "Seoul", "부산": "Busan", "대구": "Daegu", "인천": "Incheon", "광주": "Gwangju", "대전": "Daejeon", "울산": "Ulsan",
           "세종": "Sejong", "경기": "Gyeonggi", "강원": "Gangwon", "충북": "Chungbuk", "충남": "Chungnam", "전북": "Jeonbuk",
           "전남": "Jeonnam", "경북": "Gyeongbuk", "경남": "Gyeongnam", "제주": "Jeju"}


def sales_by_province(s) -> Path:
    """EPSIS 060405 electricity sales by province and use (embedded in the page HTML; all years served).
    Province total = residential (c1) + commercial (c4) + agriculture/forestry/fishery (c5) + mining (c6) + manufacturing (c7);
    verified: provinces sum to the national 'total' row and to the published national total."""
    r = s.get(f"{BASE}/selectEksaAscAsaChart.do", params={"menuId": "060405", "locale": "eng"}, timeout=120)
    r.raise_for_status()
    raw = OUT / "epsis_060405_sales_by_province.html"
    raw.parent.mkdir(parents=True, exist_ok=True)
    raw.write_bytes(r.content)
    rows = []
    for b in r.text.split("gridData.push(")[:-1]:
        yr = re.findall(r'if\("(\d{4})" == endDate\)', b)
        pr = re.findall(r'if\("([^"]+)" == "서울"\)', b)
        c = dict(re.findall(r'\b(c\d+) = textFormmat\("([^"]*)"', b))
        if c and pr and yr:
            v = {k: pd.to_numeric(x, errors="coerce") for k, x in c.items()}
            rows.append({"year": int(yr[-1]), "province_ko": pr[-1], "province": PROV_EN.get(pr[-1], pr[-1]),
                         "sales_mwh": sum(v.get(k, 0) or 0 for k in ("c1", "c4", "c5", "c6", "c7")),
                         "residential_mwh": v.get("c1"), "commercial_mwh": v.get("c4"), "industrial_mwh": (v.get("c5") or 0) + (v.get("c6") or 0) + (v.get("c7") or 0)})
    d = pd.DataFrame(rows)
    tot = d[d["province_ko"] == "합계"].set_index("year")["sales_mwh"]
    prov = d[~d["province_ko"].isin(["합계", "개성"])].groupby("year")["sales_mwh"].sum()
    err = float((prov - tot).abs().max() / tot.max())
    csv = OUT / "epsis_060405_sales_by_province.csv"
    d.to_csv(csv, index=False, lineterminator="\n")
    record({"dataset_id": "epsis_060405", "description": "KPX EPSIS electricity sales by province and use (menu 060405), all years served",
            "publisher": "Korea Power Exchange (KPX) EPSIS (KEPCO sales statistics)", "url": f"{BASE}/selectEksaAscAsaChart.do?menuId=060405",
            "local_path": str(raw), "bytes": raw.stat().st_size, "sha256": sha256(raw), "access_date_utc": now(),
            "version": f"years {d['year'].min()}-{d['year'].max()} as served", "licence": "KPX EPSIS public statistics (redistribution terms not confirmed; raw kept local)",
            "integrity_check": f"HTTP {r.status_code}; provinces sum to total row (max rel. error {err:.2e}); 2025 total {tot.get(2025, float('nan')) / 1e6:.2f} TWh",
            "notes": f"parsed CSV {csv.name}"})
    return csv


def main() -> int:
    guard_disk(5.0, 0.05)
    s = session()
    if "--sales" in sys.argv:
        p = sales_by_province(s)
        d = pd.read_csv(p)
        print(d[d.year == 2025].set_index("province")["sales_mwh"].div(1e6).round(2).to_dict())
        return 0
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    for y in (int(a) for a in (args or ["2023", "2024", "2025"])):
        p = gen_by_plant(s, y, parse_only="--parse-only" in sys.argv)
        d = pd.read_csv(p)
        print(y, len(d), "rows; capacity GW", round(d["capacity_kw"].sum() / 1e6, 2), "gross TWh", round(d["gross_generation_mwh"].sum() / 1e6, 2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
