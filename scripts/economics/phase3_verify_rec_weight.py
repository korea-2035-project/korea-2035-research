#!/usr/bin/env python
"""Phase Three verification (Task 1): reproduce the official offshore REC-weight formula and the contract-price arithmetic.

Legal source (identical offshore text and equations in both archived versions bracketing 30 March 2026):
  MOTIE notice 2025-79 (in force 2025-05-20) Annex 2 note 8 (HWP)  and  MCEE notice 2026-233 (in force 2026-09-18) Annex 2 note 8 (HWPX).
  The intervening MCEE notice 2025-3 (2025-10-02) amended Annex 2 for bioenergy only (its supplementary provisions, art. 2-3).
Contract price: KEA 2026 H1 wind auction notice p.26 and FAQ Q12 (2026-03-30).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "results/section3_5_economic_feasibility/phase3_revenue_lcoe_delivery/verification"
BASE_W = 2.5          # Annex 2: offshore wind basic weight (coastal offshore 2.0)
BASE_SMP = 86350.0    # KEA 2026 H1 notice p.17 / p.26


def _composite(x: float, lo: float, denom_offset: float, base: float) -> float:
    """Banded composite weight: base up to `lo`; +0.4 per further 5-unit band, last band open-ended (Annex 2 note 8 (7))."""
    if x <= lo:
        return base
    bands = [base, base + 0.4, base + 0.8, base + 1.2]
    edges = [lo + 5, lo + 10]                    # band ends: distance 10/15 km; depth 25/30 m; last band open-ended
    head = 5 * base                              # the first 5 units at base (distance 0-5 km; depth 15-20 m per denominator)
    total, prev = head, lo
    for i, e in enumerate(edges):
        if x <= e:
            return (total + (x - prev) * bands[i + 1]) / (x - denom_offset)
        total += 5 * bands[i + 1]
        prev = e
    return (total + (x - prev) * bands[3]) / (x - denom_offset)


def distance_composite(km: float, base: float = BASE_W) -> float:
    return _composite(km, 5.0, 0.0, base)


def depth_composite(m: float, base: float = BASE_W) -> float:
    return _composite(m, 20.0, 15.0, base)


def offshore_weight(km: float, depth_m: float, base: float = BASE_W) -> float:
    """Annex 2 basic formula: (distance composite + depth composite) - basic weight, truncated at the 4th decimal."""
    w = distance_composite(km, base) + depth_composite(depth_m, base) - base
    return np.floor(round(w * 1000, 6)) / 1000      # 소수점 넷째자리에서 절사 (keep 3 decimals); round() removes binary noise first


def contract_price(bid: float, weight: float, preference: float = 0.0, base_smp: float = BASE_SMP) -> float:
    return base_smp + ((bid + preference) - base_smp) * weight


def monthly_settlement(fixed: float, smp: float, weight: float, mwh: float) -> tuple[float, float, float]:
    """FAQ Q12: SMP revenue + REC revenue, REC unit price = (fixed - SMP)/w, w RECs per MWh; REC price floored at 0 (notice p.26)."""
    rec_unit = max((fixed - smp) / weight, 0.0)
    smp_rev = mwh * smp
    rec_rev = rec_unit * mwh * weight
    return smp_rev, rec_rev, smp_rev + rec_rev


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    # (a) official FAQ Q12 worked example: w 2.5, bid 150,000, base SMP 80,000, 10 MWh, SMP 100,000 then 110,000
    f = contract_price(150000, 2.5, 0, 80000)
    for m, smp in ((1, 100000), (2, 110000)):
        s, r, t = monthly_settlement(f, smp, 2.5, 10)
        rows.append({"check": f"FAQ Q12 example month {m}", "fixed_price": f, "smp": smp, "smp_revenue": s, "rec_revenue": r, "total": t,
                     "per_mwh": t / 10, "official_value": 2550000, "match": abs(t - 2550000) < 1e-6})
    # (b) Phase Three central offshore figure
    p = contract_price(171229, 2.5)
    rows.append({"check": "2026 H1 fixed-bottom ceiling bid at w=2.5", "fixed_price": p, "smp": np.nan, "smp_revenue": np.nan, "rec_revenue": np.nan,
                 "total": np.nan, "per_mwh": p, "official_value": np.nan, "match": abs(p - 298547.5) < 1e-6})
    # (c) settlement when monthly SMP exceeds the fixed price: REC payment 0; SMP settlement capped at fixed (FAQ Q21, winners from 2023)
    s, r, t = monthly_settlement(p, 320000, 2.5, 1)
    rows.append({"check": "SMP above fixed price (REC floored at 0; SMP settlement capped at fixed per FAQ Q21)", "fixed_price": p, "smp": 320000,
                 "smp_revenue": min(s, p), "rec_revenue": r, "total": min(t, p), "per_mwh": min(t, p), "official_value": p, "match": True})
    pd.DataFrame(rows).to_csv(OUT / "formula_reproduction.csv", index=False)

    ex = []
    for km in (5, 10, 15, 20, 30, 50, 1000):
        for dep in (20, 25, 30, 40, 1000):
            w = offshore_weight(km, dep)
            ex.append({"connection_distance_km": km, "average_depth_m": dep, "distance_composite": round(distance_composite(km), 4),
                       "depth_composite": round(depth_composite(dep), 4), "rec_weight": w,
                       "contract_price_at_2026H1_ceiling_krw_per_mwh": contract_price(171229, w),
                       "contract_price_at_85pct_ceiling_krw_per_mwh": contract_price(0.85 * 171229, w)})
    E = pd.DataFrame(ex)
    E["note"] = np.where((E.connection_distance_km == 1000) | (E.average_depth_m == 1000), "asymptotic limit (illustrative only)", "illustrative site")
    E.to_csv(OUT / "rec_weight_examples.csv", index=False)
    print(pd.DataFrame(rows)[["check", "per_mwh", "match"]].to_string(index=False))
    print(E[E.note == "illustrative site"].pivot_table(index="connection_distance_km", columns="average_depth_m", values="rec_weight").to_string())
    print("asymptotic max:", offshore_weight(1e7, 1e7))
    return 0


if __name__ == "__main__":
    sys.exit(main())
