"""Phase 3A assessment: diagnostics run deterministically on SYNTHETIC_TEST_ONLY series; the method matrix and
inventory have the required structure; no forecasting/optimisation artefacts are produced."""
from pathlib import Path

import numpy as np
import pandas as pd

from korea2035.phase3a import diagnostics, inventory, matrix

REPO = Path(__file__).resolve().parents[1]


def synthetic():
    years = np.arange(2000, 2026)
    rng = np.random.default_rng(0)
    rw = np.cumsum(rng.normal(1.0, 0.5, len(years)))
    cap = np.where(years < 2012, 0.05 * (years - 1999), 0.6 + 2.0 * (years - 2011)) + 0.01
    s = {"renewable_share_pct": pd.Series(1 + np.cumsum(np.where(years < 2012, 0.02, 0.7)) + rng.normal(0, 0.05, len(years)), index=years),
         "total_generation_twh": pd.Series(300 + 10 * rw, index=years),
         "solar_capacity_gw": pd.Series(cap, index=years),
         "wind_capacity_gw": pd.Series(0.02 + 0.09 * (years - 1999), index=years),
         "onshore_wind_capacity_gw": pd.Series(0.02 + 0.08 * (years - 1999), index=years)}
    s["solar_generation_twh"] = 8.76 * 0.16 * s["solar_capacity_gw"] * (1 + rng.normal(0, 0.03, len(years)))
    s["wind_generation_twh"] = 8.76 * 0.21 * s["wind_capacity_gw"] * (1 + rng.normal(0, 0.05, len(years)))
    return s


def test_diagnostics_deterministic_and_complete():
    s = synthetic()
    a = diagnostics.unit_root_table(s)
    b = diagnostics.unit_root_table(s)
    pd.testing.assert_frame_equal(a, b)
    assert {"adf_p", "kpss_p_bounded", "reading", "caveat"} <= set(a.columns)
    inv = diagnostics.trend_autocorrelation_investigation(s)
    assert {"linear_trend_2000_2025", "first_difference_constant_2012_regime"} <= set(inv["specification"])
    lin = inv.set_index("specification").loc["linear_trend_2000_2025", "durbin_watson"]
    reg = inv.set_index("specification").loc["first_difference_constant_2012_regime", "durbin_watson"]
    assert lin < reg                       # regime-aware differences remove the trend-residual autocorrelation
    br = diagnostics.break_screen(s)
    assert set(br["candidate_break"]) <= set(diagnostics.BREAK_YEARS)


def test_cf_identity_backtest_uses_8_76_and_average_capacity():
    s = synthetic()
    bt = diagnostics.cf_vs_regression_backtest(s)
    summ = diagnostics.backtest_summary(bt)
    assert set(bt["method"]) == {"cf_identity_3yr_mean", "ols_linear_g_on_kavg", "ols_loglog", "naive_last_value"}
    cf_mae = summ.set_index(["technology", "method"]).loc[("solar", "cf_identity_3yr_mean"), "mae_twh"]
    naive_mae = summ.set_index(["technology", "method"]).loc[("solar", "naive_last_value"), "mae_twh"]
    assert cf_mae < naive_mae
    assert diagnostics.HOURS == 8.76


def test_matrix_structure_and_decisions():
    m = matrix.build()
    assert list(m.columns) == matrix.COLS
    assert m["method_id"].is_unique
    assert set(m["decision"]) == matrix.DECISIONS
    assert set(m["supported_by_available_data"]) <= {"yes", "partial", "no"}
    ids = set(m["method_id"])
    assert {"OP-A", "OP-B", "OP-C", "OP-D", "UN-4", "EC-2", "TS-8"} <= ids
    d = m.set_index("method_id")["decision"]
    assert d["UN-4"] == "reject" and d["OP-D"] == "defer" and d["EC-1"] == "accept"
    assert (m.loc[m["decision"].isin(["defer"]), "minimum_additional_data"].str.len() > 5).all()


def test_inventory_counts_match_files():
    inv = inventory.build(REPO)
    assert list(inv.columns) == inventory.COLS
    assert (inv["dataset"] == "REQUIRED BUT ABSENT").sum() >= 10
    g = pd.read_csv(REPO / "data/processed/korea_generation_2000_2025.csv")
    r = inv[(inv["series_filter"] == "electricity_source==solar") & (inv["variable"] == "generation_twh")].iloc[0]
    assert r["n_obs"] == int((g["electricity_source"] == "solar").sum())
    dem = inv[inv["series_filter"] == "electricity_source==non_generation:demand"].iloc[0]
    assert dem["independence"] == "derived identity"
