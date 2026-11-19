#!/usr/bin/env python
"""Audit 2: auction-price evidence. Every figure is located in the archived primary text (page recorded),
the contract-price formula is re-applied (including the official FAQ worked example), and each price is classified
into one of four evidence types. Also: LBNL LCOE cross-check of the audit's LCOE engine.
"""
from __future__ import annotations

import re
import sys

import pandas as pd

import common as C

BASE = 86350.0


def page_of(name: str, needle: str) -> str:
    t = re.sub(r"[ \t]+", " ", C.text(name))
    i = t.find(needle)
    if i < 0:
        raise AssertionError(f"{needle} not in {name}")
    pages = re.findall(r"=== PAGE (\d+) ===", t[:i])
    return pages[-1] if pages else "?"


def main() -> int:
    cp = lambda bid, w, pref=0.0: BASE + ((bid + pref) - BASE) * w
    ev = [
        # id, value, unit, statistic, evidence type, file, needle, round/date, notes
        ("Solar 2026 R1 award average", 146920, "KRW/MWh nominal (SMP+1REC bid basis)", "average winning bid ('낙찰평균가'); averaging method not stated",
         "observed auction price", "knrec_2026R1_solar_results", "146,920원 (SMP+1REC 기준)", "2026 round 1; results Sept 2026; 863,110 kW / 1,557 plants selected",
         "excludes carbon-module preference (up to +16,000 KRW/MWh) and weight; 99.5% of the 147,686 ceiling; round under-subscribed 0.88:1"),
        ("Solar 2026 R1 ceiling (mainland)", 147686, "KRW/MWh", "ceiling", "ceiling", "knrec_2026R1_solar_auction_notice", "147,686", "2026 round 1 notice", ""),
        ("Solar low-carbon module preference (max)", 16000, "KRW/MWh", "preference added to bid in contract price", "contract-formula parameter", "knrec_2026R1_solar_auction_notice", "16,000", "2026 round 1 notice", "not included in the original solar revenue -> original is a lower bound for preference winners"),
        ("Onshore wind 2025 H2 ceiling (mainland)", 163846, "KRW/MWh", "ceiling", "ceiling", "knrec_2025H2_wind_auction_notice", "163,846", "2025 H2 wind notice (17 Nov 2025)", "latest onshore ceiling: the 2026 H1 and H2 notices are offshore only"),
        ("Offshore fixed 2026 H1 ceiling (mainland)", 171229, "KRW/MWh", "ceiling", "ceiling", "knrec_2026H1_wind_auction_notice", "171,229", "2026 H1 wind notice (30 Mar 2026)", ""),
        ("Offshore floating 2026 H1 ceiling (mainland)", 175100, "KRW/MWh", "ceiling", "ceiling", "knrec_2026H1_wind_auction_notice", "175,100", "2026 H1 wind notice", ""),
        ("Offshore fixed 2026 H2 ceiling (mainland)", 168937, "KRW/MWh", "ceiling", "ceiling", "knrec_2026H2_offshore_auction_notice", "168,937", "2026 H2 offshore notice (30 Oct 2026)", "1.34% below H1; results expected end-Dec 2026"),
        ("Base SMP", 86350, "KRW/MWh", "reference SMP for contract formula", "contract-formula parameter", "knrec_2026H1_wind_auction_notice", "86,350", "2026 H1 wind notice", "same value in the solar notice"),
        ("Contract formula", None, "", "P = base SMP + [(bid + preference) - base SMP] x weight", "contract-formula parameter", "knrec_2026H1_wind_auction_notice", "고정가격 = 기준 SMP + [{(입찰가격 + 우대가격) - 기준 SMP} × 가중치]", "2026 H1 wind notice", ""),
        ("Contract term", 20, "years", "20 years from contract date, or from COD if COD is later", "contract-formula parameter", "knrec_2026H1_wind_auction_notice", "계약기간은 계약일로부터 20년을 원칙으로", "2026 H1 wind notice; FAQ Q11", "may be shortened or extended 'if necessary'"),
        ("FAQ worked example", 255000, "KRW/MWh", "w=2.5, bid 150,000, base SMP 80,000", "contract-formula parameter", "knrec_2026H1_wind_auction_FAQ", "255,000원 = 80,000원 + (150,000원 - 80,000원) × 2.5", "FAQ Q12", "formula check"),
        ("Onshore / offshore award prices", None, "", "not published", "observed auction price (unavailable)", None, None, "2022-2026 wind rounds", "re-checked 19 Nov 2026: 2026 H1 results (30 Jun 2026; 5 projects, 1,786 MW) report capacity only"),
    ]
    rows = []
    for name, v, unit, stat, typ, src, needle, rnd, note in ev:
        pg = page_of(src, needle) if src else ""
        rows.append(dict(item=name, value=v, unit=unit, statistic=stat, evidence_type=typ, source_file=(src + ".pdf") if src else "",
                         page=pg, located_text=needle or "", round_or_date=rnd, limitation=note))
    E = pd.DataFrame(rows)
    E.to_csv(C.OUT / "a2_price_evidence.csv", index=False)

    rep = pd.DataFrame([
        ("FAQ example", 255000, 80000 + (150000 - 80000) * 2.5, "formula check (official)"),
        ("Onshore ceiling-implied, w=1.2", 179345.2, cp(163846, 1.2), "ceiling-implied price"),
        ("Offshore ceiling-implied, w=2.5", 298547.5, cp(171229, 2.5), "ceiling-implied price"),
        ("Offshore ceiling-implied, w=3.70 (30 km / 30 m)", None, cp(171229, 3.70), "ceiling-implied price (illustrative weight)"),
        ("Offshore 2026 H2 ceiling-implied, w=2.5", None, cp(168937, 2.5), "ceiling-implied price"),
        ("Solar contract at average bid, w=1.0, no preference (original)", 146920, cp(146920, 1.0), "observed award -> contract price (lower bound)"),
        ("Solar contract at average bid, w=1.0, +16,000 preference", None, cp(146920, 1.0, 16000), "observed award + max preference (upper bound)"),
        ("Solar contract at average bid, w=0.8 (>3 MW)", None, cp(146920, 0.8), "observed award, utility weight"),
    ], columns=["case", "original", "recalculated", "evidence_type"])
    rep["difference"] = rep.recalculated - rep.original
    rep.to_csv(C.OUT / "a2_price_reproduction.csv", index=False)

    # ---- LBNL cross-check: audit LCOE engine with LBNL Table 3 inputs (FCR from LBNL; real CRF x PFF)
    lb = []
    for t, capex, fom, aep in (("PV 1 MW", 1194, 29, 1208), ("Land-based WT", 2144, 46, 1756), ("Fixed offshore WT", 5351, 105, 2575)):
        r_real = 1.045 / 1.02 - 1
        crf = C.crf(r_real, 30)
        lb.append(dict(technology=t, capex_incl_cff=capex, fom=fom, aep_kwh_per_kw=aep, real_wacc=r_real, real_crf=crf,
                       lcoe_lbnl_fcr_5p1=(0.051 * capex + fom) / (aep / 1000),
                       lcoe_audit_engine_pretax=(capex * crf + fom) / (aep / 1000),
                       lcoe_audit_engine_x_pff_1p081=(capex * crf * 1.081 + fom) / (aep / 1000)))
    pd.DataFrame(lb).to_csv(C.OUT / "a2_lbnl_crosscheck.csv", index=False)

    pd.set_option("display.width", 220)
    print(E[["item", "value", "evidence_type", "source_file", "page"]].to_string(index=False))
    print(rep.round(1).to_string(index=False))
    print(pd.DataFrame(lb).round(2).to_string(index=False))
    ok = rep.dropna(subset=["original"]).difference.abs().max() < 0.6
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
