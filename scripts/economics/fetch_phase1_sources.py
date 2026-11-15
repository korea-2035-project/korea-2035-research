#!/usr/bin/env python
"""Archive the external sources used by Economic Phase One (public; no login, key or form). Records SHA-256.

  IRENA (2026) Renewable Power Generation Costs in 2025 - Executive summary (Figure S1: 2025 USD total installed costs)
  OECD SDMX: Korea and US annual CPI (2015 = 100) and annual average exchange rate (KRW per USD)
  LBNL (2026) Assessing the levelized cost of energy in South Korea (read for Korea-specific CAPEX context)
Writes data/economics/raw/* and data/economics/sources_economics.csv.
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

REPO = Path(__file__).resolve().parents[2]
RAW = REPO / "data/economics/raw"
SRC = REPO / "data/economics/sources_economics.csv"
UA = "korea2035-research/0.1 (UCL MSc academic research; python-requests)"
SOURCES = [
    ("irena_rpgc_2025_exec_summary", "https://www.irena.org/-/media/Files/IRENA/Agency/Publication/2026/Jul/IRENA_TEC_RPGC_2025_Executive_summary_2026.pdf",
     "IRENA_TEC_RPGC_2025_Executive_summary_2026.pdf", "IRENA", "Renewable Power Generation Costs in 2025 - Executive summary", "2026-07",
     "IRENA terms of use (attribution)"),
    ("oecd_cpi_kor_annual", "https://sdmx.oecd.org/public/rest/data/OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL,1.0/KOR.A.N.CPI.IX._T.N._Z"
     "?startPeriod=2015&endPeriod=2025&format=csvfilewithlabels", "oecd_cpi_kor_annual.csv", "OECD", "Consumer price index, Korea, annual (2015=100)",
     "as served", "OECD terms (attribution)"),
    ("oecd_fx_kor_annual", "https://sdmx.oecd.org/public/rest/data/OECD.SDD.NAD,DSD_NAMAIN10@DF_TABLE4,2.0/A.KOR.........."
     "?startPeriod=2015&endPeriod=2025&format=csvfilewithlabels", "oecd_table4_kor_exchange_rates.csv", "OECD",
     "National accounts Table 4: exchange rates (EXC_A = annual average, KRW per USD), Korea", "as served", "OECD terms (attribution)"),
    ("oecd_cpi_usa_annual", "https://sdmx.oecd.org/public/rest/data/OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL,1.0/USA.A.N.CPI.IX._T.N._Z"
     "?startPeriod=2015&endPeriod=2025&format=csvfilewithlabels", "oecd_cpi_usa_annual.csv", "OECD", "Consumer price index, United States, annual (2015=100)",
     "as served", "OECD terms (attribution)"),
    ("lbnl_2026_lcoe_korea", "https://eta-publications.lbl.gov/sites/default/files/2026-08/assessing_the_levelized_cost_of_energy_in_south_korea.pdf",
     "lbnl_assessing_lcoe_south_korea_2026.pdf", "Lawrence Berkeley National Laboratory", "Assessing the levelized cost of energy in South Korea",
     "2026-08", "LBNL publication (attribution)"),
]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    s.headers["User-Agent"] = UA
    rows = []
    for sid, url, fname, pub, title, pubdate, lic in SOURCES:
        out = RAW / fname
        status = "cached"
        if not out.exists():
            r = s.get(url, timeout=300)
            if r.status_code != 200:
                rows.append({"source_id": sid, "status": f"HTTP {r.status_code} (not retrieved; no workaround attempted)", "url": url})
                continue
            out.write_bytes(r.content)
            status = f"HTTP {r.status_code}"
        rows.append({"source_id": sid, "publisher": pub, "title": title, "publication_date": pubdate, "url": url, "local_path": str(out.relative_to(REPO)),
                     "bytes": out.stat().st_size, "sha256": sha(out), "retrieved_utc": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
                     "licence": lic, "status": status})
        print(sid, status, out.stat().st_size)
    fields = ["source_id", "publisher", "title", "publication_date", "url", "local_path", "bytes", "sha256", "retrieved_utc", "licence", "status"]
    with open(SRC, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})
    return 0


if __name__ == "__main__":
    sys.exit(main())
