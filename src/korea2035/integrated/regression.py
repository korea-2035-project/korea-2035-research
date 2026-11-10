"""H1/H2 regressions (Phase 3A-approved first-difference regime models) and target arithmetic."""
from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.stats.stattools import durbin_watson

from .data import THETA

Z95 = stats.norm.ppf(0.975)


def regime_regression(y: pd.Series, regime_start: int, label: str, basis: str) -> dict:
    """dY_t = alpha + beta*P_t + e_t, P_t = 1 for t >= regime_start. OLS with HAC (Newey-West, lag 1) SEs."""
    d = y.diff().dropna()
    P = (d.index >= regime_start).astype(float)
    X = sm.add_constant(P)
    ols = sm.OLS(d.values, X).fit()
    hac = sm.OLS(d.values, X).fit(cov_type="HAC", cov_kwds={"maxlags": 1})
    b, se_h, se_o = hac.params[1], hac.bse[1], ols.bse[1]
    g = hac.params[0] + hac.params[1]
    post = d[d.index >= regime_start]
    n_post = len(post)
    lb = acorr_ljungbox(ols.resid, lags=[1, 3], return_df=True)
    last = float(y.iloc[-1])
    s2 = float(post.var(ddof=1))
    h = 10
    pt = last + h * g
    sd = np.sqrt(s2 * h + h * h * s2 / n_post)
    return {"series": label, "basis": basis, "regime_start": regime_start, "n_obs": len(d), "n_post": n_post,
            "alpha_twh": hac.params[0], "beta_twh": b, "beta_se_hac": se_h, "beta_se_ols": se_o,
            "beta_t_hac": b / se_h, "beta_p_hac": float(hac.pvalues[1]), "beta_ci95_low": b - Z95 * se_h, "beta_ci95_high": b + Z95 * se_h,
            "g_hat_twh_per_yr": g, "g_ci95_low": g - Z95 * float(np.sqrt(hac.cov_params()[0, 0] + hac.cov_params()[1, 1] + 2 * hac.cov_params()[0, 1])),
            "g_ci95_high": g + Z95 * float(np.sqrt(hac.cov_params()[0, 0] + hac.cov_params()[1, 1] + 2 * hac.cov_params()[0, 1])),
            "r_squared": ols.rsquared, "durbin_watson": float(durbin_watson(ols.resid)), "ljung_box_p_lag1": float(lb["lb_pvalue"].iloc[0]),
            "ljung_box_p_lag3": float(lb["lb_pvalue"].iloc[1]), "level_2025": last, "counterfactual_2035": pt,
            "counterfactual_pi95_low": pt - Z95 * sd, "counterfactual_pi95_high": pt + Z95 * sd,
            "interval_note": "model-consistent drift interval (post-regime variance, incl. drift-estimation error); 10-yr horizon UNVALIDATED (backtests h<=5)"}


def descriptive_growth(y: pd.Series, label: str, basis: str) -> dict:
    d = y.diff().dropna()
    n = len(d)
    g, sd = float(d.mean()), float(d.std(ddof=1))
    last = float(y.iloc[-1])
    pt = last + 10 * g
    v = sd ** 2 * 10 + 100 * sd ** 2 / n
    return {"series": label, "basis": basis, "regime_start": int(y.index.min()) + 1, "n_obs": n, "n_post": n, "alpha_twh": np.nan, "beta_twh": np.nan,
            "beta_se_hac": np.nan, "beta_se_ols": np.nan, "beta_t_hac": np.nan, "beta_p_hac": np.nan, "beta_ci95_low": np.nan, "beta_ci95_high": np.nan,
            "g_hat_twh_per_yr": g, "g_ci95_low": g - stats.t.ppf(0.975, n - 1) * sd / np.sqrt(n), "g_ci95_high": g + stats.t.ppf(0.975, n - 1) * sd / np.sqrt(n),
            "r_squared": np.nan, "durbin_watson": np.nan, "ljung_box_p_lag1": np.nan, "ljung_box_p_lag3": np.nan, "level_2025": last,
            "counterfactual_2035": pt, "counterfactual_pi95_low": pt - Z95 * np.sqrt(v), "counterfactual_pi95_high": pt + Z95 * np.sqrt(v),
            "interval_note": f"DESCRIPTIVE mean growth {int(y.index.min())}-{int(y.index.max())} (n={n}); no regime regression possible on this basis"}


def growth_table(series: pd.Series, e_2025: float, e_2035: float, label: str, hist_g: float, hist_label: str) -> dict:
    r25 = float(series.iloc[-1])
    tgt = THETA * e_2035
    g_req = (tgt - r25) / 10
    return {"case": label, "r_2025_twh": r25, "e_2025_twh": e_2025, "e_2035_twh": e_2035, "share_2025_pct": 100 * r25 / e_2025,
            "r_required_2035_twh": tgt, "required_increase_twh": tgt - r25, "required_growth_twh_per_yr": g_req,
            "required_cagr_pct": 100 * ((tgt / r25) ** 0.1 - 1), "required_share_pp_per_yr": (100 * THETA - 100 * r25 / e_2025) / 10,
            "historical_growth_twh_per_yr": hist_g, "historical_growth_basis": hist_label, "acceleration_ratio": g_req / hist_g,
            "note": "30% requirement is an accounting relationship (0.30 x E), not a statistical estimate"}


def joint_q2(R: pd.Series, E: pd.Series, start: int, e_case: float | None = None) -> dict:
    """Var(Q2) = 0.09 Var(E) + Var(R) - 0.6 Cov(E,R) for Q2 = 0.3E - R at h=10 under the paired drift model (Ember basis)."""
    dR, dE = R.diff().dropna(), E.diff().dropna()
    pr = pd.concat([dR, dE], axis=1).dropna()
    pr = pr[pr.index >= start]
    n = len(pr)
    cov = np.cov(pr.values.T, ddof=1)
    k = 10 + 100 / n
    vR, vE, cRE = cov[0, 0] * k, cov[1, 1] * k, cov[0, 1] * k
    Rp = float(R.iloc[-1]) + 10 * pr.iloc[:, 0].mean()
    Ep = float(E.iloc[-1]) + 10 * pr.iloc[:, 1].mean()
    q = THETA * Ep - Rp
    vq = 0.09 * vE + vR - 0.6 * cRE
    return {"basis": "Ember (paired post-regime differences)", "regime_start": start, "n_pairs": n, "corr_dR_dE": cov[0, 1] / np.sqrt(cov[0, 0] * cov[1, 1]),
            "R_2035_trend_twh": Rp, "E_2035_trend_twh": Ep, "Q2_twh": q, "var_R": vR, "var_E": vE, "cov_RE": cRE, "var_Q2": vq,
            "Q2_pi95_low": q - Z95 * np.sqrt(vq), "Q2_pi95_high": q + Z95 * np.sqrt(vq),
            "independence_var_Q2": 0.09 * vE + vR, "note": "joint uncertainty from paired differences; 10-yr horizon unvalidated"}
