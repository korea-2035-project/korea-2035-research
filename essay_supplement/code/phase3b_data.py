"""Read-only access to the validated Phase 1 series and the documented alternative-definition series."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

HOURS = 8.76  # TWh per GW-year at capacity factor 1


def baseline(root: Path) -> pd.DataFrame:
    b = pd.read_csv(root / "data/processed/korea_historical_baseline_2000_2025.csv").set_index("year")
    k = pd.read_csv(root / "data/processed/korea_capacity_2000_2025.csv")
    comp = k[k["record_type"] == "component"]
    for t in ("onshore_wind", "offshore_wind"):
        b[f"{t}_capacity_gw"] = comp[comp["technology"] == t].groupby("year")["installed_capacity_mw"].sum() / 1000
    b["offshore_wind_capacity_gw"] = b["offshore_wind_capacity_gw"].fillna(0.0)
    comps = ["solar_generation_twh", "wind_generation_twh", "hydro_generation_twh", "bioenergy_generation_twh"]
    # Ember reports no separate 'other renewables' row for KOR; Phase 1 renewables = sum of components (exactly 0 residual)
    b["other_renewables_generation_twh"] = (b["renewable_generation_twh"] - b[comps].sum(axis=1)).round(9) + 0.0
    return b


def kpx_series(root: Path) -> pd.DataFrame:
    """KPX EPSIS series as documented in Phase 1 cross_source_discrepancies.csv (2018-2025)."""
    d = pd.read_csv(root / "data/processed/cross_source_discrepancies.csv")
    k = d[d["source_b"].astype(str).str.contains("KPX")]
    m = {("total_generation_twh", "KPX EPSIS 060101 Total (utilities)"): "kpx_total_utilities_twh",
         ("total_generation_twh", "KPX EPSIS 060101 Utilities + non-utility in common use"): "kpx_total_incl_nonutility_twh",
         ("renewable_generation_twh", "KPX EPSIS 060102 strict renewable rows"): "kpx_strict_renewables_twh",
         ("renewable_generation_twh", "KPX EPSIS 060102 신재생 계 (New&Renewable total)"): "kpx_new_and_renewable_twh",
         ("generation_twh", "KPX EPSIS 060102 solar"): "kpx_solar_generation_twh",
         ("generation_twh", "KPX EPSIS 060102 wind"): "kpx_wind_generation_twh",
         ("generation_twh", "KPX EPSIS 060102 bioenergy"): "kpx_bioenergy_generation_twh",
         ("installed_capacity_gw", "KPX EPSIS 020702 solar"): "kpx_solar_capacity_gw",
         ("installed_capacity_gw", "KPX EPSIS 020702 wind"): "kpx_wind_capacity_gw"}
    out = {}
    for (metric, src), name in m.items():
        s = k[(k["metric"] == metric) & (k["source_b"] == src)].set_index("year")["value_b"]
        if len(s):
            out[name] = s.astype(float)
    return pd.DataFrame(out).sort_index()


def plan_points(root: Path) -> pd.DataFrame:
    """11th Basic Plan figures: archived plan points (Phase 2 ledger) + KEEI annual compilation (Phase 3B evidence)."""
    rows = []
    for y, g, r, eid in ((2023, 588.0, 49.4, "M-BP-G2023 / plan table p.6"), (2030, 642.6, 120.9, "M-BP-G2030, M-BP-R2030"),
                         (2038, 704.5, 205.7, "M-BP-G2038, M-BP-R2038")):
        rows.append({"year": y, "total_generation_twh": g, "renewable_generation_twh": r, "source": "11th Basic Plan reference PDF p.6 (archived)",
                     "evidence_id": eid})
    ev = pd.read_csv(root / "data/phase3b/evidence/evidence_phase3b.csv")
    for y in sorted(ev["year"].unique()):
        e = ev[ev["year"] == y].set_index("field")
        rows.append({"year": int(y), "total_generation_twh": float(e.at["total_generation_twh", "value"]),
                     "renewable_generation_twh": float(e.at["renewable_generation_twh_jaesaeng", "value"]) if "renewable_generation_twh_jaesaeng" in e.index else float("nan"),
                     "source": "KEEI World Energy Market Insight 26-9 (2026-05-18), compiled from MOTIE (2025)",
                     "evidence_id": ";".join(e["evidence_id"])})
    return pd.DataFrame(rows).sort_values(["year", "source"]).reset_index(drop=True)
