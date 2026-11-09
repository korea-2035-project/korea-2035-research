"""Master historical baseline (one row per year) and three-window comparison.

All calculations use unrounded values. Years without verified observations are NA.
Window statistics use only observed years and always report sample sizes. The optional
OLS trend is descriptive; it is not a forecast of 2035 or a causal policy estimate.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd

from ..settings import FLOAT_FMT, out_path, year_range

BASELINE_COLUMNS = [
    "year", "country_iso3", "total_generation_twh", "renewable_generation_twh", "renewable_share_pct",
    "solar_generation_twh", "wind_generation_twh", "hydro_generation_twh", "bioenergy_generation_twh",
    "other_renewables_generation_twh", "solar_capacity_gw", "wind_capacity_gw", "hydro_capacity_gw",
    "bioenergy_capacity_gw", "total_renewable_capacity_gw", "solar_net_additions_gw",
    "wind_net_additions_gw", "total_renewable_net_additions_gw", "generation_source_id", "capacity_source_id",
]
EXTRA_COLUMNS = [
    "renewable_share_change_pp", "renewable_generation_growth_pct", "total_renewable_capacity_growth_pct",
    "generation_denominator", "capacity_basis", "capacity_is_interim",
]


def generation_by_group(cfg: dict[str, Any], long_all: pd.DataFrame) -> pd.DataFrame:
    groups = cfg["mapping"]["baseline_groups"]
    comp = long_all[long_all["record_type"] == "component"]
    out = pd.DataFrame({"year": sorted(long_all["year"].unique())})
    for name, cats in groups.items():
        # Strict: if any contributing component is NA for a year, the group is NA (no partial sums).
        s = comp[comp["electricity_source"].isin(cats)].groupby("year")["generation_twh"].agg(
            lambda v: v.sum() if v.notna().all() else np.nan)
        out[f"{name}_generation_twh"] = out["year"].map(s)  # NA when the publisher has no row
    return out


def build_baseline(cfg: dict[str, Any], gen_res: dict[str, Any], cap_res: dict[str, Any],
                   keep_prior_year: bool = False) -> pd.DataFrame:
    y0, y1 = year_range(cfg)
    totals = gen_res["totals"].set_index("year")
    years = pd.DataFrame({"year": list(range(y0 - 1, y1 + 1))})  # prior year kept for Δ, dropped later
    df = years.copy()
    df["country_iso3"] = cfg["study"]["country"]
    df["total_generation_twh"] = df["year"].map(totals["total_generation_twh"])
    df["renewable_generation_twh"] = df["year"].map(totals["renewable_generation_twh"])
    df["renewable_share_pct"] = df["year"].map(totals["renewable_share_pct"])
    df = df.merge(generation_by_group(cfg, gen_res["all_years"]), on="year", how="left")
    capb = cap_res["baseline"]
    df = df.merge(capb, on="year", how="left")
    df["generation_source_id"] = np.where(df["total_generation_twh"].notna(), cfg["sources"]["ember"]["source_id"], "")
    has_cap = df["total_renewable_capacity_gw"].notna()
    df["capacity_source_id"] = np.where(has_cap, cap_res["primary_source_id"], "")
    # Changes (consecutive calendar years by construction of the year frame)
    df["renewable_share_change_pp"] = df["renewable_share_pct"] - df["renewable_share_pct"].shift(1)
    prev_r = df["renewable_generation_twh"].shift(1)
    with np.errstate(divide="ignore", invalid="ignore"):
        df["renewable_generation_growth_pct"] = np.where(prev_r > 0, 100.0 * (df["renewable_generation_twh"] - prev_r) / prev_r, np.nan)
    df["generation_denominator"] = "Ember total national generation (TWh)"
    df["capacity_basis"] = np.where(has_cap, "IRENA end-of-year installed capacity" if not cap_res["interim"]
                                    else "Ember installed capacity - INTERIM (IRENA pending)", "")
    df["capacity_is_interim"] = np.where(has_cap, cap_res["interim"], pd.NA)
    if keep_prior_year:
        return df[BASELINE_COLUMNS + EXTRA_COLUMNS].reset_index(drop=True)
    df = df[df["year"].between(y0, y1)].reset_index(drop=True)
    if len(df) != y1 - y0 + 1 or df["year"].duplicated().any():
        raise AssertionError("Baseline must contain exactly one row per calendar year")
    return df[BASELINE_COLUMNS + EXTRA_COLUMNS]


# ------------------------------------------------------------------ window statistics
def _cagr(a: float, b: float, years: int) -> float:
    if years <= 0 or not (a > 0 and b > 0):
        return float("nan")
    return 100.0 * ((b / a) ** (1.0 / years) - 1.0)


def _endpoints(s: pd.Series) -> tuple[int | None, float, int | None, float]:
    s = s.dropna()
    if s.empty:
        return None, float("nan"), None, float("nan")
    return int(s.index[0]), float(s.iloc[0]), int(s.index[-1]), float(s.iloc[-1])


def ols_trend(years: pd.Series, values: pd.Series) -> dict[str, float]:
    d = pd.DataFrame({"x": years, "y": values}).dropna()
    n = len(d)
    if n < 3:
        return {"n": n}
    import statsmodels.api as sm
    from statsmodels.stats.stattools import durbin_watson

    X = sm.add_constant(d["x"].astype(float))
    fit = sm.OLS(d["y"].astype(float), X).fit()
    hac = sm.OLS(d["y"].astype(float), X).fit(cov_type="HAC", cov_kwds={"maxlags": 1})
    ci = fit.conf_int().loc["x"]
    return {"n": n, "slope_pp_per_year": float(fit.params["x"]), "intercept": float(fit.params["const"]),
            "slope_se": float(fit.bse["x"]), "slope_se_hac_lag1": float(hac.bse["x"]),
            "slope_ci95_low": float(ci.iloc[0]), "slope_ci95_high": float(ci.iloc[1]),
            "r_squared": float(fit.rsquared), "durbin_watson": float(durbin_watson(fit.resid))}


def window_comparison(cfg: dict[str, Any], base: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    windows = cfg["study"]["historical_analysis"]["analysis_windows"]
    b = base.set_index("year")
    rows, regs = [], []
    level_metrics = [
        ("renewable_share_pct", "%", "pp"),
        ("renewable_generation_twh", "TWh", "TWh"),
        ("total_generation_twh", "TWh", "TWh"),
        ("solar_capacity_gw", "GW", "GW"),
        ("wind_capacity_gw", "GW", "GW"),
        ("total_renewable_capacity_gw", "GW", "GW"),
    ]
    for wname, (a, z) in windows.items():
        w = b.loc[a:z]
        expected = z - a + 1
        for col, unit, dunit in level_metrics:
            s = w[col]
            n = int(s.notna().sum())
            fy, fv, ly, lv = _endpoints(s)
            span = (ly - fy) if fy is not None else 0
            common = {"window": wname, "window_start": a, "window_end": z, "n_expected": expected,
                      "n_observations": n, "completeness_pct": 100.0 * n / expected,
                      "first_observed_year": fy, "last_observed_year": ly, "start_value": fv, "end_value": lv}
            note = "" if n == expected else "incomplete window: statistics use observed endpoints only"
            rows.append({**common, "metric": f"{col}__absolute_change", "unit": dunit,
                         "value": lv - fv if n >= 2 else np.nan, "notes": note})
            avg_unit = "pp/yr" if dunit == "pp" else f"{dunit}/yr"
            rows.append({**common, "metric": f"{col}__average_annual_change", "unit": avg_unit,
                         "value": (lv - fv) / span if n >= 2 and span > 0 else np.nan,
                         "notes": ("endpoint-based: (end - start)/(end_year - start_year). " + note).strip()})
            if col != "renewable_share_pct":
                c = _cagr(fv, lv, span) if n >= 2 else float("nan")
                rows.append({**common, "metric": f"{col}__cagr", "unit": "%/yr", "value": c,
                             "notes": ("" if not math.isnan(c) else "CAGR undefined (non-positive endpoint or <2 obs). ") + note})
        for col in ("solar_net_additions_gw", "wind_net_additions_gw", "total_renewable_net_additions_gw"):
            s = w[col]
            n = int(s.notna().sum())
            rows.append({"window": wname, "window_start": a, "window_end": z, "n_expected": expected,
                         "n_observations": n, "completeness_pct": 100.0 * n / expected,
                         "first_observed_year": int(s.dropna().index[0]) if n else None,
                         "last_observed_year": int(s.dropna().index[-1]) if n else None,
                         "start_value": np.nan, "end_value": np.nan,
                         "metric": f"{col}__mean_annual", "unit": "GW/yr", "value": s.mean() if n else np.nan,
                         "notes": "mean of observed annual NET additions (not gross builds)"})
        reg = ols_trend(pd.Series(w.index, index=w.index), w["renewable_share_pct"])
        reg.update({"window": wname, "window_start": a, "window_end": z, "dependent": "renewable_share_pct",
                    "caution": ("Descriptive linear fit only. Residuals likely serially correlated (see Durbin-Watson; "
                                "HAC SE reported); adoption is nonlinear and policy regimes shift. Not a forecast of "
                                "2035 outcomes or commissioning probabilities, and not a causal policy estimate.")})
        regs.append(reg)
        if "slope_pp_per_year" in reg:
            rows.append({"window": wname, "window_start": a, "window_end": z, "n_expected": expected,
                         "n_observations": reg["n"], "completeness_pct": 100.0 * reg["n"] / expected,
                         "first_observed_year": None, "last_observed_year": None, "start_value": np.nan,
                         "end_value": np.nan, "metric": "renewable_share_pct__ols_slope", "unit": "pp/yr",
                         "value": reg["slope_pp_per_year"],
                         "notes": f"OLS on observed years; R2={reg['r_squared']:.3f}; DW={reg['durbin_watson']:.2f}; descriptive only"})
    cols = ["window", "window_start", "window_end", "metric", "unit", "value", "n_observations", "n_expected",
            "completeness_pct", "first_observed_year", "last_observed_year", "start_value", "end_value", "notes"]
    return pd.DataFrame(rows)[cols], pd.DataFrame(regs)


def run(cfg: dict[str, Any], gen_res: dict[str, Any], cap_res: dict[str, Any]) -> dict[str, Any]:
    from . import capacity_factors
    base = build_baseline(cfg, gen_res, cap_res)
    p = out_path(cfg, "baseline")
    base.to_csv(p, index=False, float_format=FLOAT_FMT)
    y0, y1 = year_range(cfg)
    cf = capacity_factors.run(cfg, build_baseline(cfg, gen_res, cap_res, keep_prior_year=True), y0, y1)
    return {"baseline": base, "capacity_factors": cf["capacity_factors"], "outputs": [p, *cf["outputs"]]}


def run_windows(cfg: dict[str, Any], base: pd.DataFrame) -> dict[str, Any]:
    wc, reg = window_comparison(cfg, base)
    p1, p2 = out_path(cfg, "window_comparison"), out_path(cfg, "trend_regression")
    wc.to_csv(p1, index=False, float_format=FLOAT_FMT)
    reg.to_csv(p2, index=False, float_format=FLOAT_FMT)
    return {"windows": wc, "regression": reg, "outputs": [p1, p2]}
