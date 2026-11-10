"""B2: historical time-series counterfactuals using only Phase 3A-approved models.

Models (Phase 3A IDs): M0 naive persistence and M1 random walk with drift (TS-1); M2 post-2012 and M3 post-2017
first-difference drift (TS-3); M4 damped-trend ETS (TS-4); M5 ARIMA(1,1,0) with drift (TS-5, benchmark only).
Rolling-origin evaluation uses expanding windows and never lets data after the origin into a fit.
Intervals are model-consistent (analytic drift-model variance incl. drift-estimation error; state-space
intervals for ETS/ARIMA). Backtest errors (h<=5) are reported separately and are NOT extended to 2035.
"""
from __future__ import annotations

import warnings
from typing import Callable

import numpy as np
import pandas as pd
from scipy import stats

Z = {80: stats.norm.ppf(0.90), 95: stats.norm.ppf(0.975)}
COMMON_ORIGINS = range(2017, 2021)       # all ranked models have >=5 post-2012 differences here
M3_ORIGINS = range(2023, 2025)           # post-2017 model needs >=6 differences (2018..origin)
HMAX = 5
LABEL = "historical-trend counterfactual (not a prediction; excludes future project commitments and policy effects)"


class LeakageError(AssertionError):
    pass


def _check(y: pd.Series, origin: int):
    if int(y.index.max()) > origin:
        raise LeakageError(f"training data extend beyond origin {origin}")


def _drift(y: pd.Series, origin: int, h: int, start: int | None):
    _check(y, origin)
    d = y.diff().dropna()
    if start is not None:
        d = d[d.index >= start]
    n = len(d)
    mu, s2 = float(d.mean()), float(d.var(ddof=1))
    steps = np.arange(1, h + 1)
    pt = float(y.iloc[-1]) + mu * steps
    var = s2 * steps + (steps ** 2) * s2 / n
    return pt, np.sqrt(var), {"drift": mu, "sigma": np.sqrt(s2), "n_diffs": n}


def m0(y, origin, h):
    _check(y, origin)
    d = y.diff().dropna()
    s = float(np.sqrt((d ** 2).mean()))  # random-walk innovation scale (no drift)
    steps = np.arange(1, h + 1)
    return np.repeat(float(y.iloc[-1]), h), s * np.sqrt(steps), {"sigma": s, "n_diffs": len(d)}


def m1(y, origin, h):
    return _drift(y, origin, h, None)


def m2(y, origin, h):
    return _drift(y, origin, h, 2013)


def m3(y, origin, h):
    return _drift(y, origin, h, 2018)


def m4(y, origin, h):
    _check(y, origin)
    from statsmodels.tsa.exponential_smoothing.ets import ETSModel
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        yy = pd.Series(y.values, index=pd.RangeIndex(len(y)))
        r = ETSModel(yy, error="add", trend="add", damped_trend=True).fit(disp=False, maxiter=2000)
        p = r.get_prediction(start=len(y), end=len(y) + h - 1)
        sf = p.summary_frame(alpha=0.05)
    pt = sf["mean"].values
    sd = (sf["pi_upper"].values - pt) / Z[95]
    par = dict(zip(r.param_names, np.asarray(r.params, dtype=float)))
    return pt, sd, {"phi": par.get("damping_trend", np.nan), "alpha": par.get("smoothing_level", np.nan),
                    "beta": par.get("smoothing_trend", np.nan), "aic": float(r.aic)}


def m5(y, origin, h):
    _check(y, origin)
    from statsmodels.tsa.arima.model import ARIMA
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        yy = pd.Series(y.values, index=pd.RangeIndex(len(y)))
        r = ARIMA(yy, order=(1, 1, 0), trend="t").fit()
        f = r.get_forecast(h)
    pt = f.predicted_mean.values
    sd = np.sqrt(f.var_pred_mean.values)
    par = dict(zip(r.param_names, np.asarray(r.params, dtype=float)))
    return pt, sd, {"ar1": par.get("ar.L1", np.nan), "drift": par.get("x1", np.nan), "aic": float(r.aic)}


MODELS: dict[str, tuple[str, Callable, str]] = {
    "M0": ("naive persistence", m0, "TS-1"), "M1": ("random walk with drift (full window)", m1, "TS-1"),
    "M2": ("first-difference drift, post-2012 regime", m2, "TS-3"), "M3": ("first-difference drift, post-2017 regime", m3, "TS-3"),
    "M4": ("damped-trend ETS (A,Ad,N)", m4, "TS-4"), "M5": ("ARIMA(1,1,0) with drift (benchmark only)", m5, "TS-5")}


def rolling_origin(series: dict[str, pd.Series]) -> pd.DataFrame:
    rows = []
    for sname, y in series.items():
        last = int(y.index.max())
        for mid, (mname, f, ts) in MODELS.items():
            origins = M3_ORIGINS if mid == "M3" else COMMON_ORIGINS
            for o in origins:
                train = y[y.index <= o]
                h = min(HMAX, last - o, 2 if mid == "M3" else HMAX)
                pt, sd, _ = f(train, o, h)
                for i in range(h):
                    tgt = o + i + 1
                    a = float(y.loc[tgt])
                    rows.append({"series": sname, "model": mid, "model_name": mname, "phase3a_id": ts,
                                 "origin_set": "post-2017 sensitivity (own eligible origins)" if mid == "M3" else "common 2017-2020",
                                 "origin": o, "horizon": i + 1, "target_year": tgt, "training_last_year": int(train.index.max()),
                                 "forecast": float(pt[i]), "actual": a, "error": float(pt[i]) - a,
                                 "pi80_low": float(pt[i] - Z[80] * sd[i]), "pi80_high": float(pt[i] + Z[80] * sd[i]),
                                 "pi95_low": float(pt[i] - Z[95] * sd[i]), "pi95_high": float(pt[i] + Z[95] * sd[i])})
    df = pd.DataFrame(rows)
    df["in_pi80"] = (df["actual"] >= df["pi80_low"]) & (df["actual"] <= df["pi80_high"])
    df["in_pi95"] = (df["actual"] >= df["pi95_low"]) & (df["actual"] <= df["pi95_high"])
    return df


def residual_diagnostics(y: pd.Series, mid: str) -> dict:
    from statsmodels.stats.diagnostic import acorr_ljungbox
    from statsmodels.stats.stattools import durbin_watson
    d = y.diff().dropna()
    if mid == "M0":
        r = d
    elif mid in ("M1", "M2", "M3"):
        st = {"M1": None, "M2": 2013, "M3": 2018}[mid]
        dd = d if st is None else d[d.index >= st]
        r = dd - dd.mean()
    else:
        _, _, _ = MODELS[mid][1](y, int(y.index.max()), 1)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            yy = pd.Series(y.values, index=pd.RangeIndex(len(y)))
            if mid == "M4":
                from statsmodels.tsa.exponential_smoothing.ets import ETSModel
                r = pd.Series(ETSModel(yy, error="add", trend="add", damped_trend=True).fit(disp=False, maxiter=2000).resid.values[2:])
            else:
                from statsmodels.tsa.arima.model import ARIMA
                r = pd.Series(ARIMA(yy, order=(1, 1, 0), trend="t").fit().resid.values[2:])
    r = pd.Series(np.asarray(r, dtype=float))
    lb = acorr_ljungbox(r, lags=[1, min(3, len(r) // 3)], return_df=True)
    return {"resid_n": len(r), "resid_dw": float(durbin_watson(r)), "resid_lb_p_lag1": float(lb["lb_pvalue"].iloc[0]),
            "resid_lb_p_lag3": float(lb["lb_pvalue"].iloc[-1])}


def comparison(ro: pd.DataFrame, series: dict[str, pd.Series]) -> pd.DataFrame:
    rows = []
    for (sname, mid), d in ro.groupby(["series", "model"]):
        base = ro[(ro["series"] == sname) & (ro["model"] == "M0")]
        for hset, lab in (([1, 2, 3, 4, 5], "h1-5"), ([1, 2], "h1-2"), ([3, 4, 5], "h3-5")):
            x = d[d["horizon"].isin(hset)]
            if x.empty:
                continue
            keys = x[["origin", "horizon"]]
            b = base.merge(keys, on=["origin", "horizon"])
            mae, b_mae = x["error"].abs().mean(), b["error"].abs().mean()
            r = {"series": sname, "model": mid, "model_name": MODELS[mid][0], "phase3a_id": MODELS[mid][2], "horizons": lab,
                 "origin_set": x["origin_set"].iloc[0], "n_forecasts": len(x), "mae_twh": mae,
                 "rmse_twh": float(np.sqrt((x["error"] ** 2).mean())), "bias_twh": x["error"].mean(),
                 "relative_mae_vs_M0": mae / b_mae if b_mae > 0 and len(b) == len(x) else np.nan,
                 "coverage_pi80": x["in_pi80"].mean(), "coverage_pi95": x["in_pi95"].mean()}
            rows.append(r)
    df = pd.DataFrame(rows)
    # stability: drift estimates across origins for drift models
    stab = {}
    for sname, y in series.items():
        for mid in ("M1", "M2", "M3"):
            origins = M3_ORIGINS if mid == "M3" else COMMON_ORIGINS
            ests = [MODELS[mid][1](y[y.index <= o], o, 1)[2]["drift"] for o in list(origins) + [int(y.index.max())]]
            stab[(sname, mid)] = (float(np.min(ests)), float(np.max(ests)))
    df["drift_range_across_origins"] = [f"{stab[(s, m)][0]:.2f} to {stab[(s, m)][1]:.2f} TWh/yr" if (s, m) in stab else ""
                                        for s, m in zip(df["series"], df["model"])]
    diag = {(s, m): residual_diagnostics(y, m) for s, y in series.items() for m in MODELS}
    for k in ("resid_dw", "resid_lb_p_lag1", "resid_lb_p_lag3"):
        df[k] = [diag[(s, m)][k] for s, m in zip(df["series"], df["model"])]
    return df


def judgement(comp: pd.DataFrame) -> pd.DataFrame:
    """Joint judgement per series x model (documented reasons; not a single automatic threshold)."""
    rows = []
    for (s, m), d in comp.groupby(["series", "model"]):
        a = d.set_index("horizons")
        h35 = a.loc["h3-5"] if "h3-5" in a.index else a.iloc[-1]
        h15 = a.loc["h1-5"] if "h1-5" in a.index else a.iloc[0]
        reasons = []
        rel = h35["relative_mae_vs_M0"]
        if m == "M0":
            use, reasons = "benchmark", ["naive persistence benchmark"]
        else:
            if pd.notna(rel):
                reasons.append(f"MAE {rel:.2f}x M0 at h3-5")
            reasons.append(f"95% PI coverage {h15['coverage_pi95']:.0%}, 80% {h15['coverage_pi80']:.0%}")
            reasons.append(f"residual Ljung-Box p(lag1)={h15['resid_lb_p_lag1']:.2f}")
            if m == "M3":
                use = "sensitivity only (short horizons, 2 origins)"
            elif m == "M5":
                use = "benchmark only (Phase 3A TS-5)"
            else:
                good_acc = pd.notna(rel) and rel < 1.0
                good_res = h15["resid_lb_p_lag1"] > 0.05
                good_cov = h15["coverage_pi80"] >= 0.6
                use = ("admitted" if good_acc and good_res and good_cov else
                       "admitted with restrictions" if good_acc else "restricted (does not beat naive at h3-5)")
                if not good_res:
                    reasons.append("residual autocorrelation remains")
                if not good_cov:
                    reasons.append("intervals under-cover")
        rows.append({"series": s, "model": m, "model_name": MODELS[m][0], "use_in_counterfactual": use, "reasons": "; ".join(reasons)})
    return pd.DataFrame(rows)


def counterfactuals(series: dict[str, pd.Series], judg: pd.DataFrame, horizon_to: int = 2035) -> pd.DataFrame:
    rows = []
    for s, y in series.items():
        last = int(y.index.max())
        h = horizon_to - last
        for m in MODELS:
            use = judg[(judg["series"] == s) & (judg["model"] == m)]["use_in_counterfactual"].iloc[0]
            pt, sd, par = MODELS[m][1](y, last, h)
            for i in range(h):
                rows.append({"series": s, "model": m, "model_name": MODELS[m][0], "use_in_counterfactual": use, "year": last + i + 1,
                             "horizon": i + 1, "point_twh": float(pt[i]), "pi80_low": float(pt[i] - Z[80] * sd[i]),
                             "pi80_high": float(pt[i] + Z[80] * sd[i]), "pi95_low": float(pt[i] - Z[95] * sd[i]),
                             "pi95_high": float(pt[i] + Z[95] * sd[i]),
                             "interval_type": "model-consistent (analytic drift variance incl. drift-estimation error)" if m in ("M0", "M1", "M2", "M3")
                                              else "model-consistent (state-space prediction interval)",
                             "validated_horizon": i + 1 <= HMAX, "label": LABEL,
                             "parameters": "; ".join(f"{k}={v:.4g}" for k, v in par.items())})
    return pd.DataFrame(rows)


def share_path(series: dict[str, pd.Series], cf: pd.DataFrame, model: str = "M2", start: int = 2013) -> pd.DataFrame:
    """Renewable share from separately modelled components. A share interval is reported only for the drift
    family, where the joint (paired) covariance of differences is estimated (n >= 10); otherwise point ratio only."""
    R, D = series["renewable_generation_twh"], series["total_generation_twh"]
    dR, dD = R.diff().dropna(), D.diff().dropna()
    pr = pd.concat([dR, dD], axis=1).dropna()
    pr = pr[pr.index >= start]
    n = len(pr)
    cov = np.cov(pr.values.T, ddof=1)
    corr = cov[0, 1] / np.sqrt(cov[0, 0] * cov[1, 1])
    rows = []
    for m in sorted(cf["model"].unique()):
        r = cf[(cf["series"] == "renewable_generation_twh") & (cf["model"] == m)].set_index("year")
        d = cf[(cf["series"] == "total_generation_twh") & (cf["model"] == m)].set_index("year")
        joint = (m == model) and n >= 10
        for y in r.index:
            pR, pD = r.at[y, "point_twh"], d.at[y, "point_twh"]
            row = {"model": m, "year": y, "renewable_point_twh": pR, "total_point_twh": pD, "share_point_pct": 100 * pR / pD,
                   "share_pi95_low": np.nan, "share_pi95_high": np.nan, "joint_uncertainty": "not supported - component intervals only"}
            if joint:
                h = int(y - R.index.max())
                k = h + h * h / n
                vR, vD, cRD = cov[0, 0] * k, cov[1, 1] * k, cov[0, 1] * k
                g = np.array([1 / pD, -pR / pD ** 2])
                sd = float(np.sqrt(g @ np.array([[vR, cRD], [cRD, vD]]) @ g))
                row.update({"share_pi95_low": 100 * (pR / pD - Z[95] * sd), "share_pi95_high": 100 * (pR / pD + Z[95] * sd),
                            "joint_uncertainty": f"paired-difference covariance {start}-2025 (n={n}, corr={corr:.2f}); delta method"})
            row["label"] = LABEL
            rows.append(row)
    return pd.DataFrame(rows)
