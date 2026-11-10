"""Suitability diagnostics for Phase 3A (DESCRIPTIVE ONLY).

Nothing here forecasts 2035, estimates a final econometric model, solves an optimisation or runs a Monte
Carlo. Statistics are computed on the historical sample to judge which methods the data can support:
unit-root/stationarity tests (with low-power caveats at n <= 26), residual autocorrelation, break screens,
in-sample growth-form comparison, and a historical rolling-origin comparison of capacity-factor accounting
against capacity->generation regressions.
"""
from __future__ import annotations

import warnings
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

HOURS = 8.76  # TWh per GW-year at CF = 1 (8,760 h / 1,000)
BREAK_YEARS = {2012: "RPS (Renewable Portfolio Standard) starts", 2017: "Renewable Energy 3020 plan (Dec 2017)",
               2020: "Covid demand dip / 9th Basic Plan", 2022: "policy shift (10th Basic Plan, RPS changes)"}


# ---------------------------------------------------------------- data
def load_series(root: Path) -> dict[str, pd.Series]:
    b = pd.read_csv(root / "data/processed/korea_historical_baseline_2000_2025.csv").set_index("year")
    k = pd.read_csv(root / "data/processed/korea_capacity_2000_2025.csv")
    g = pd.read_csv(root / "data/processed/korea_generation_2000_2025.csv")
    cf = pd.read_csv(root / "results/tables/capacity_factors.csv")
    comp = k[k["record_type"] == "component"]
    s: dict[str, pd.Series] = {
        "total_generation_twh": b["total_generation_twh"],
        "renewable_share_pct": b["renewable_share_pct"],
        "renewable_generation_twh": b["renewable_generation_twh"],
        "solar_generation_twh": b["solar_generation_twh"],
        "wind_generation_twh": b["wind_generation_twh"],
        "hydro_generation_twh": b["hydro_generation_twh"],
        "bioenergy_generation_twh": b["bioenergy_generation_twh"],
        "solar_capacity_gw": b["solar_capacity_gw"],
        "wind_capacity_gw": b["wind_capacity_gw"],
        "solar_net_additions_gw": b["solar_net_additions_gw"],
        "wind_net_additions_gw": b["wind_net_additions_gw"],
    }
    for t in ("onshore_wind", "offshore_wind"):
        d = comp[comp["technology"] == t].groupby("year")["installed_capacity_mw"].sum() / 1000
        s[f"{t}_capacity_gw"] = d
    dem = g[g["electricity_source"] == "non_generation:demand"].set_index("year")["generation_twh"]
    if len(dem):
        s["demand_twh"] = dem
    for t in ("solar", "wind"):
        s[f"{t}_cf_avg_capacity"] = cf[cf["technology"] == t].set_index("year")["cf_avg_capacity"]
    return {n: v.dropna().sort_index().astype(float) for n, v in s.items()}


# ---------------------------------------------------------------- tests
def _adf(x: np.ndarray, regression: str) -> tuple[float, float, int]:
    from statsmodels.tsa.stattools import adfuller
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = adfuller(x, maxlag=min(2, max(0, len(x) // 4 - 1)), regression=regression, autolag="AIC")
    return float(r[0]), float(r[1]), int(r[2])


def _kpss(x: np.ndarray, regression: str) -> tuple[float, float]:
    from statsmodels.tsa.stattools import kpss
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = kpss(x, regression=regression, nlags=min(2, len(x) // 4))
    return float(r[0]), float(r[1])


def _trend_resid(y: np.ndarray, t: np.ndarray):
    import statsmodels.api as sm
    X = sm.add_constant(t.astype(float))
    return sm.OLS(y, X).fit()


def unit_root_table(series: dict[str, pd.Series]) -> pd.DataFrame:
    rows = []
    for name, s in series.items():
        transforms = {"level": s.values}
        if (s > 0).all():
            transforms["log"] = np.log(s.values)
            transforms["log_diff"] = np.diff(np.log(s.values))
        transforms["diff"] = np.diff(s.values)
        for tr, x in transforms.items():
            n = len(x)
            row = {"series": name, "transform": tr, "n": n, "first_year": int(s.index.min()) + (1 if "diff" in tr else 0),
                   "last_year": int(s.index.max())}
            if n < 10 or np.allclose(x, x[0]):
                row["note"] = "too few observations or constant - tests not computed"
                rows.append(row)
                continue
            reg = "ct" if tr in ("level", "log") else "c"
            try:
                row["adf_stat"], row["adf_p"], row["adf_lags"] = _adf(x, reg)
            except Exception as e:  # noqa: BLE001
                row["note"] = f"ADF failed: {type(e).__name__}"
            try:
                row["kpss_stat"], row["kpss_p_bounded"] = _kpss(x, reg)
            except Exception as e:  # noqa: BLE001
                row["note"] = (row.get("note", "") + f"; KPSS failed: {type(e).__name__}").strip("; ")
            row["deterministic_terms"] = "constant+trend" if reg == "ct" else "constant"
            adf_rej = row.get("adf_p", 1) < 0.05
            kpss_rej = row.get("kpss_p_bounded", 0) < 0.05
            row["reading"] = ("stationary (ADF rejects, KPSS does not)" if adf_rej and not kpss_rej else
                              "non-stationary (ADF does not reject, KPSS rejects)" if not adf_rej and kpss_rej else
                              "inconclusive (tests disagree or both fail to reject; low power at small n)")
            row["caveat"] = "n<=26 annual observations: ADF/KPSS have low power; KPSS p-values are bounded to [0.01, 0.10]"
            rows.append(row)
    return pd.DataFrame(rows)


def autocorrelation_table(series: dict[str, pd.Series]) -> pd.DataFrame:
    """Residual autocorrelation of linear-trend fits (levels) and of the differenced series."""
    from statsmodels.stats.diagnostic import acorr_ljungbox
    from statsmodels.stats.stattools import durbin_watson
    rows = []
    for name, s in series.items():
        if len(s) < 10:
            continue
        t = s.index.values
        fit = _trend_resid(s.values, t)
        res = fit.resid
        d = np.diff(s.values)
        dres = d - d.mean()
        for label, r in (("linear_trend_residuals", res), ("first_difference_demeaned", dres)):
            lb = acorr_ljungbox(r, lags=[1, 2, 3], return_df=True)
            acf = [float(pd.Series(r).autocorr(lag=k)) for k in (1, 2, 3)]
            rows.append({"series": name, "residuals": label, "n": len(r), "durbin_watson": float(durbin_watson(r)),
                         "acf_lag1": acf[0], "acf_lag2": acf[1], "acf_lag3": acf[2],
                         "ljung_box_p_lag1": float(lb["lb_pvalue"].iloc[0]), "ljung_box_p_lag3": float(lb["lb_pvalue"].iloc[2]),
                         "serial_correlation": "strong" if lb["lb_pvalue"].iloc[0] < 0.01 else
                                               "present" if lb["lb_pvalue"].iloc[0] < 0.05 else "not detected"})
    return pd.DataFrame(rows)


def trend_autocorrelation_investigation(series: dict[str, pd.Series]) -> pd.DataFrame:
    """Why the Phase 1 trend regression of the renewable share has DW ~ 0.09: compare specifications."""
    import statsmodels.api as sm
    from statsmodels.stats.diagnostic import acorr_ljungbox
    from statsmodels.stats.stattools import durbin_watson
    s = series["renewable_share_pct"]
    t = s.index.values.astype(float)
    y = s.values
    specs = {}
    specs["linear_trend_2000_2025"] = (sm.add_constant(t), y)
    specs["quadratic_trend_2000_2025"] = (sm.add_constant(np.column_stack([t - t.mean(), (t - t.mean()) ** 2])), y)
    for by in (2012, 2017):
        specs[f"broken_trend_{by}"] = (sm.add_constant(np.column_stack([t, np.maximum(0, t - by)])), y)
    specs["log_linear_trend"] = (sm.add_constant(t), np.log(y))
    dy = np.diff(y)
    specs["first_difference_constant"] = (np.ones((len(dy), 1)), dy)
    specs["first_difference_constant_2012_regime"] = (sm.add_constant((t[1:] >= 2012).astype(float)), dy)
    rows = []
    for name, (X, yy) in specs.items():
        f = sm.OLS(yy, X).fit()
        lb = acorr_ljungbox(f.resid, lags=[1, 3], return_df=True)
        rows.append({"specification": name, "n": int(f.nobs), "durbin_watson": float(durbin_watson(f.resid)),
                     "acf_lag1": float(pd.Series(f.resid).autocorr(1)), "ljung_box_p_lag1": float(lb["lb_pvalue"].iloc[0]),
                     "ljung_box_p_lag3": float(lb["lb_pvalue"].iloc[1]), "aic": float(f.aic), "r_squared": float(f.rsquared),
                     "note": "diagnostic comparison only; AIC comparable only within the same dependent variable"})
    return pd.DataFrame(rows)


def break_screen(series: dict[str, pd.Series]) -> pd.DataFrame:
    """Chow-type F for a break in a linear trend at candidate policy years + CUSUM of OLS residuals."""
    import statsmodels.api as sm
    from scipy import stats
    from statsmodels.stats.diagnostic import breaks_cusumolsresid
    rows = []
    for name, s in series.items():
        if len(s) < 12:
            continue
        t = s.index.values.astype(float)
        y = s.values
        full = sm.OLS(y, sm.add_constant(t)).fit()
        try:
            cus_stat, cus_p, _ = breaks_cusumolsresid(full.resid, ddof=2)
        except Exception:  # noqa: BLE001
            cus_stat, cus_p = np.nan, np.nan
        for by, why in BREAK_YEARS.items():
            m1, m2 = t < by, t >= by
            if m1.sum() < 4 or m2.sum() < 4:
                continue
            r1 = sm.OLS(y[m1], sm.add_constant(t[m1])).fit()
            r2 = sm.OLS(y[m2], sm.add_constant(t[m2])).fit()
            k, n = 2, len(y)
            ssr_u = r1.ssr + r2.ssr
            F = ((full.ssr - ssr_u) / k) / (ssr_u / (n - 2 * k)) if ssr_u > 0 else np.nan
            p = float(1 - stats.f.cdf(F, k, n - 2 * k)) if np.isfinite(F) else np.nan
            rows.append({"series": name, "candidate_break": by, "event": why, "n_before": int(m1.sum()), "n_after": int(m2.sum()),
                         "chow_F": float(F), "chow_p": p, "slope_before": float(r1.params[1]), "slope_after": float(r2.params[1]),
                         "cusum_stat": float(cus_stat), "cusum_p": float(cus_p),
                         "caveat": "Chow test assumes iid errors; residuals are serially correlated -> p-values overstate evidence; screen only"})
    return pd.DataFrame(rows)


def growth_form_fit(series: dict[str, pd.Series]) -> pd.DataFrame:
    """In-sample comparison of growth forms for capacity series (description, not a projection)."""
    from scipy.optimize import curve_fit
    rows = []
    for name in ("solar_capacity_gw", "wind_capacity_gw", "onshore_wind_capacity_gw"):
        s = series.get(name)
        if s is None or len(s) < 10:
            continue
        s = s[s.index >= 2005]
        t = (s.index.values - s.index.min()).astype(float)
        y = s.values
        n = len(y)

        def aic(sse, k):
            return float(n * np.log(sse / n) + 2 * k)
        out = {"series": name, "window": f"{s.index.min()}-{s.index.max()}", "n": n}
        lin = np.polyfit(t, y, 1)
        out["aic_linear"] = aic(float(((np.polyval(lin, t) - y) ** 2).sum()), 2)
        lg = np.polyfit(t, np.log(y), 1)
        out["aic_exponential"] = aic(float(((np.exp(np.polyval(lg, t)) - y) ** 2).sum()), 2)
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                p, cov = curve_fit(lambda x, K, r, x0: K / (1 + np.exp(-r * (x - x0))), t, y,
                                   p0=[max(y) * 2, 0.3, t.mean()], maxfev=20000)
            sse = float(((p[0] / (1 + np.exp(-p[1] * (t - p[2]))) - y) ** 2).sum())
            out["aic_logistic"] = aic(sse, 3)
            se_K = float(np.sqrt(np.diag(cov))[0]) if np.all(np.isfinite(cov)) else np.nan
            out["logistic_saturation_identified"] = bool(np.isfinite(se_K) and se_K < 0.25 * abs(p[0]) and p[0] < 3 * max(y))
            out["logistic_note"] = ("saturation level not reported: it would be a long-range extrapolation; "
                                    "identified=False means the data do not pin down the ceiling")
        except Exception as e:  # noqa: BLE001
            out["aic_logistic"] = np.nan
            out["logistic_saturation_identified"] = False
            out["logistic_note"] = f"fit failed ({type(e).__name__})"
        out["preferred_in_sample"] = min((k for k in ("aic_linear", "aic_exponential", "aic_logistic") if pd.notna(out.get(k))),
                                         key=lambda k: out[k]).replace("aic_", "")
        rows.append(out)
    return pd.DataFrame(rows)


def cf_vs_regression_backtest(series: dict[str, pd.Series]) -> pd.DataFrame:
    """Historical rolling-origin comparison: does a capacity->generation regression add information beyond
    capacity-factor accounting? Both predict year t+1 generation GIVEN the observed average capacity of t+1
    (a conditional backtest of the accounting step, not a forecast)."""
    rows = []
    for tech in ("solar", "wind"):
        g = series[f"{tech}_generation_twh"]
        k = series[f"{tech}_capacity_gw"]
        kav = ((k + k.shift(1)) / 2).dropna()
        d = pd.DataFrame({"g": g, "kav": kav}).dropna()
        d = d[d.index >= 2008]
        for origin in range(2015, int(d.index.max())):
            tr, te = d[d.index <= origin], d.loc[[origin + 1]]
            cf3 = float((tr["g"] / (HOURS * tr["kav"])).tail(3).mean())
            pred_cf = HOURS * cf3 * float(te["kav"].iloc[0])
            b = np.polyfit(tr["kav"].values, tr["g"].values, 1)
            pred_lin = float(np.polyval(b, te["kav"].iloc[0]))
            bl = np.polyfit(np.log(tr["kav"].values), np.log(tr["g"].values), 1)
            pred_log = float(np.exp(np.polyval(bl, np.log(te["kav"].iloc[0]))))
            pred_naive = float(tr["g"].iloc[-1])
            act = float(te["g"].iloc[0])
            for m, p in (("cf_identity_3yr_mean", pred_cf), ("ols_linear_g_on_kavg", pred_lin), ("ols_loglog", pred_log),
                         ("naive_last_value", pred_naive)):
                rows.append({"technology": tech, "origin": origin, "target_year": origin + 1, "method": m, "prediction_twh": p,
                             "actual_twh": act, "abs_error_twh": abs(p - act), "pct_error": 100 * (p - act) / act})
    df = pd.DataFrame(rows)
    return df


def backtest_summary(bt: pd.DataFrame) -> pd.DataFrame:
    s = bt.groupby(["technology", "method"]).agg(n_origins=("origin", "count"), mae_twh=("abs_error_twh", "mean"),
                                                  mape_pct=("pct_error", lambda x: float(np.mean(np.abs(x)))),
                                                  bias_pct=("pct_error", "mean")).reset_index()
    naive = s[s["method"] == "naive_last_value"].set_index("technology")["mae_twh"]
    s["mae_relative_to_naive"] = s.apply(lambda r: r["mae_twh"] / naive[r["technology"]], axis=1)
    return s


def deployment_descriptives(series: dict[str, pd.Series]) -> pd.DataFrame:
    rows = []
    for name in ("solar_net_additions_gw", "wind_net_additions_gw"):
        s = series[name]
        for w0, w1 in ((2010, 2025), (2018, 2025), (2021, 2025)):
            x = s[(s.index >= w0) & (s.index <= w1)]
            rows.append({"series": name, "window": f"{w0}-{w1}", "n": len(x), "mean_gw": float(x.mean()), "median_gw": float(x.median()),
                         "max_gw": float(x.max()), "max_year": int(x.idxmax()), "min_gw": float(x.min()),
                         "cv": float(x.std(ddof=1) / x.mean()) if x.mean() else np.nan,
                         "use": "candidate inputs for Model B deployment-envelope SCENARIOS (not physical limits)"})
    for t in ("onshore_wind_capacity_gw", "offshore_wind_capacity_gw"):
        s = series[t]
        a = s.diff().dropna()
        a = a[a.index >= 2013]
        rows.append({"series": t.replace("capacity", "net_additions"), "window": f"{int(a.index.min())}-{int(a.index.max())}", "n": len(a),
                     "mean_gw": float(a.mean()), "median_gw": float(a.median()), "max_gw": float(a.max()), "max_year": int(a.idxmax()),
                     "min_gw": float(a.min()), "cv": float(a.std(ddof=1) / a.mean()) if a.mean() else np.nan,
                     "use": "offshore: lumpy project-driven additions; not a statistical rate" if "offshore" in t else
                            "candidate Model B scenario input"})
    return pd.DataFrame(rows)


def observation_counts(series: dict[str, pd.Series]) -> pd.DataFrame:
    rows = []
    for n, s in series.items():
        nz = s[s.abs() > 1e-9]
        rows.append({"series": n, "first_year": int(s.index.min()), "last_year": int(s.index.max()), "n": len(s),
                     "n_nonzero": len(nz), "n_since_2012": int((s.index >= 2012).sum()),
                     "frequency": "annual", "derived": n.endswith(("cf_avg_capacity", "share_pct", "net_additions_gw"))})
    return pd.DataFrame(rows)


def run_all(root: Path) -> dict[str, pd.DataFrame]:
    s = load_series(root)
    bt = cf_vs_regression_backtest(s)
    return {"observation_counts": observation_counts(s), "unit_root_tests": unit_root_table(s),
            "residual_autocorrelation": autocorrelation_table(s),
            "trend_autocorrelation_investigation": trend_autocorrelation_investigation(s),
            "structural_break_screen": break_screen(s), "growth_form_fit": growth_form_fit(s),
            "cf_vs_regression_backtest": bt, "cf_vs_regression_backtest_summary": backtest_summary(bt),
            "deployment_rate_descriptives": deployment_descriptives(s)}


def write(root: Path, tables: dict[str, Any]) -> list[Path]:
    out = root / "results/phase3a/diagnostics"
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for k, v in tables.items():
        p = out / f"{k}.csv"
        v.to_csv(p, index=False, float_format="%.6g", lineterminator="\n")
        paths.append(p)
    return paths
