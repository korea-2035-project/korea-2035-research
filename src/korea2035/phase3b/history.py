"""B1: historical generation decomposition, capacity additions and deployment benchmarks (Phase 1 data)."""
from __future__ import annotations

import numpy as np
import pandas as pd

TECH_GEN = {"solar": "solar_generation_twh", "wind": "wind_generation_twh", "hydro": "hydro_generation_twh",
            "bioenergy": "bioenergy_generation_twh", "other_renewables": "other_renewables_generation_twh"}
SUBPERIODS = [(2000, 2011, "pre-RPS"), (2012, 2016, "RPS early"), (2017, 2025, "RE3020 onwards"), (2012, 2025, "post-2012"),
              (2000, 2025, "full sample"), (2018, 2025, "recent (CF window)")]
FLAG_SOLAR_2025 = ("ember_2025_solar_generation: Ember 2025 solar generation +1.1% vs IRENA capacity +13.7%; "
                   "cause not established; observation retained unmodified (Phase 1 open issue)")
FLAG_BIO = "bioenergy_ember_vs_kpx: Ember bioenergy 33-54% above KPX 2018-2025 (definition/coverage); retained unmodified"


def decomposition(b: pd.DataFrame) -> pd.DataFrame:
    d = pd.DataFrame(index=b.index)
    d["total_generation_twh"] = b["total_generation_twh"]
    d["renewable_generation_twh"] = b["renewable_generation_twh"]
    d["renewable_share_pct"] = 100 * b["renewable_generation_twh"] / b["total_generation_twh"]
    for t, c in TECH_GEN.items():
        d[f"{t}_twh"] = b[c]
    d["d_total_twh"] = d["total_generation_twh"].diff()
    d["d_renewable_twh"] = d["renewable_generation_twh"].diff()
    d["d_share_pp"] = d["renewable_share_pct"].diff()
    D0, D1 = d["total_generation_twh"].shift(1), d["total_generation_twh"]
    R1 = d["renewable_generation_twh"]
    d["share_change_numerator_effect_pp"] = 100 * d["d_renewable_twh"] / D0
    d["share_change_denominator_effect_pp"] = 100 * R1 * (1 / D1 - 1 / D0)
    for t in TECH_GEN:
        d[f"contribution_{t}_twh"] = d[f"{t}_twh"].diff()
    d["flags"] = ""
    d.loc[2025, "flags"] = FLAG_SOLAR_2025
    d.loc[d.index >= 2018, "flags"] = (d.loc[d.index >= 2018, "flags"] + "; " + FLAG_BIO).str.strip("; ")
    d.insert(0, "row_type", "annual")
    d.insert(1, "period", d.index.astype(str))
    return d.reset_index()


def subperiods(b: pd.DataFrame) -> pd.DataFrame:
    rows = []
    d = decomposition(b).set_index("year")
    for a, z, label in SUBPERIODS:
        s, e = d.loc[a], d.loc[z]
        n = z - a
        dre = e["renewable_generation_twh"] - s["renewable_generation_twh"]
        r = {"row_type": "subperiod", "period": f"{a}-{z} ({label})", "year": z, "start_year": a, "years": n,
             "total_generation_twh": e["total_generation_twh"], "renewable_generation_twh": e["renewable_generation_twh"],
             "renewable_share_pct": e["renewable_share_pct"],
             "d_total_twh": e["total_generation_twh"] - s["total_generation_twh"], "d_renewable_twh": dre,
             "d_share_pp": e["renewable_share_pct"] - s["renewable_share_pct"],
             "avg_annual_d_renewable_twh": dre / n, "avg_annual_d_total_twh": (e["total_generation_twh"] - s["total_generation_twh"]) / n,
             "avg_annual_d_share_pp": (e["renewable_share_pct"] - s["renewable_share_pct"]) / n,
             "cagr_renewable_pct": 100 * ((e["renewable_generation_twh"] / s["renewable_generation_twh"]) ** (1 / n) - 1),
             "cagr_total_pct": 100 * ((e["total_generation_twh"] / s["total_generation_twh"]) ** (1 / n) - 1),
             "share_change_numerator_effect_pp": d.loc[a + 1:z, "share_change_numerator_effect_pp"].sum(),
             "share_change_denominator_effect_pp": d.loc[a + 1:z, "share_change_denominator_effect_pp"].sum()}
        for t in TECH_GEN:
            c = e[f"{t}_twh"] - s[f"{t}_twh"]
            r[f"contribution_{t}_twh"] = c
            r[f"contribution_{t}_pct_of_d_renewable"] = 100 * c / dre if dre else np.nan
        r["flags"] = FLAG_SOLAR_2025 if z == 2025 else ""
        rows.append(r)
    return pd.DataFrame(rows)


def capacity_additions(b: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame(index=b.index)
    for t, c in (("solar", "solar_capacity_gw"), ("wind", "wind_capacity_gw"), ("onshore_wind", "onshore_wind_capacity_gw"),
                 ("offshore_wind", "offshore_wind_capacity_gw")):
        out[f"{t}_capacity_gw"] = b[c]
        out[f"{t}_net_additions_gw"] = b[c].diff()
        out[f"{t}_additions_3yr_mean_gw"] = out[f"{t}_net_additions_gw"].rolling(3).mean()
        out[f"{t}_additions_5yr_mean_gw"] = out[f"{t}_net_additions_gw"].rolling(5).mean()
        out[f"{t}_capacity_growth_pct"] = 100 * b[c].pct_change().replace([np.inf, -np.inf], np.nan)
    out["source"] = "IRENA end-of-year capacity (Phase 1); net additions = first difference (net of retirements)"
    out["flags"] = ""
    out.loc[2025, "flags"] = FLAG_SOLAR_2025
    return out.reset_index()


def benchmarks(cap: pd.DataFrame) -> pd.DataFrame:
    c = cap.set_index("year")
    rows = []
    for t in ("solar", "wind", "onshore_wind", "offshore_wind"):
        a = c[f"{t}_net_additions_gw"]
        for w0, w1 in ((2010, 2025), (2012, 2025), (2018, 2025), (2021, 2025)):
            x = a[(a.index >= w0) & (a.index <= w1)].dropna()
            r3 = x.rolling(3).mean().dropna()
            r5 = x.rolling(5).mean().dropna()
            rows.append({"technology": t, "window": f"{w0}-{w1}", "n_years": len(x), "median_gw_per_yr": float(x.median()),
                         "mean_gw_per_yr": float(x.mean()), "peak_gw_per_yr": float(x.max()), "peak_year": int(x.idxmax()),
                         "max_sustained_3yr_gw_per_yr": float(r3.max()) if len(r3) else np.nan,
                         "max_sustained_3yr_end_year": int(r3.idxmax()) if len(r3) else np.nan,
                         "max_sustained_5yr_gw_per_yr": float(r5.max()) if len(r5) else np.nan,
                         "max_sustained_5yr_end_year": int(r5.idxmax()) if len(r5) else np.nan,
                         "latest_3yr_gw_per_yr": float(r3.iloc[-1]) if len(r3) else np.nan,
                         "latest_5yr_gw_per_yr": float(r5.iloc[-1]) if len(r5) else np.nan,
                         "interpretation": ("offshore additions are project-lumped; benchmark descriptive only" if t == "offshore_wind" else
                                            "historical benchmark (scenario reference), NOT a physical or technological limit")})
    return pd.DataFrame(rows)
