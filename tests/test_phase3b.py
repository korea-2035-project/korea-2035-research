"""Phase 3B: reconciliation to Phase 1, decomposition identities, leakage guard, metric definitions, CF
identity, target arithmetic, figure-data reproducibility and handover suitability flags."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from korea2035.phase3b import capacity, data, figures, handover, history, target
from korea2035.phase3b import timeseries as ts

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def T():
    b, kpx, plan = data.baseline(REPO), data.kpx_series(REPO), data.plan_points(REPO)
    S = {"renewable_generation_twh": b["renewable_generation_twh"], "total_generation_twh": b["total_generation_twh"]}
    ro = ts.rolling_origin(S)
    comp = ts.comparison(ro, S)
    judg = ts.judgement(comp)
    cf = ts.counterfactuals(S, judg)
    sh = ts.share_path(S, cf)
    cap = history.capacity_additions(b)
    bm = history.benchmarks(cap)
    cfr = capacity.cf_ranges(capacity.cf_table(b, kpx))
    cs = target.cases(b, kpx, plan, cf, sh)
    acc = target.acceleration(cs, b, kpx, cfr, bm, {"solar_2025": 32.0, "wind_2025": 3.0, "solar_2036": 72.9, "wind_2036": 35.5})
    return dict(b=b, kpx=kpx, plan=plan, S=S, ro=ro, comp=comp, judg=judg, cf=cf, sh=sh, cap=cap, bm=bm, cfr=cfr, cs=cs, acc=acc)


def test_reference_year_matches_phase1(T):
    d = history.decomposition(T["b"]).set_index("year")
    assert d.at[2025, "total_generation_twh"] == pytest.approx(627.835)
    assert d.at[2025, "renewable_generation_twh"] == pytest.approx(65.634)
    assert d.at[2025, "renewable_share_pct"] == pytest.approx(10.454021, abs=1e-5)
    base = pd.read_csv(REPO / "data/processed/korea_historical_baseline_2000_2025.csv").set_index("year")
    assert (d["renewable_generation_twh"] == base["renewable_generation_twh"]).all()          # exact Phase 1 reconciliation
    g = pd.read_csv(REPO / "data/processed/korea_generation_2000_2025.csv")
    ember = g[g["electricity_source"] == "aggregate:renewables"].set_index("year")["generation_twh"]
    assert (d["renewable_generation_twh"] - ember.loc[d.index]).abs().max() <= 0.0015         # Ember aggregate rounding
    assert d["other_renewables_twh"].abs().max() < 1e-9                                       # Ember reports none for KOR


def test_decomposition_identities(T):
    d = history.decomposition(T["b"]).dropna(subset=["d_renewable_twh"])
    contrib = d[[c for c in d.columns if c.startswith("contribution_")]].sum(axis=1)
    assert np.allclose(contrib, d["d_renewable_twh"], atol=1e-9)
    assert np.allclose(d["share_change_numerator_effect_pp"] + d["share_change_denominator_effect_pp"], d["d_share_pp"], atol=1e-9)


def test_no_future_data_in_training(T):
    ro = T["ro"]
    assert (ro["training_last_year"] <= ro["origin"]).all()
    assert (ro["target_year"] > ro["origin"]).all()
    y = T["S"]["total_generation_twh"]
    with pytest.raises(ts.LeakageError):
        ts.m1(y, 2018, 1)  # full series passed with an earlier origin must be refused


def test_common_origins_and_m0_relative(T):
    ro = T["ro"]
    ranked = ro[ro["model"] != "M3"]
    assert set(ranked["origin"]) == set(ts.COMMON_ORIGINS)
    assert set(ro[ro["model"] == "M3"]["origin"]) == set(ts.M3_ORIGINS)
    c = T["comp"]
    assert (c[c["model"] == "M0"]["relative_mae_vs_M0"].dropna() == 1.0).all()


def test_drift_interval_includes_estimation_error():
    y = pd.Series(np.arange(2000, 2026, dtype=float) * 2.0 + np.sin(np.arange(26)), index=range(2000, 2026))
    pt, sd, par = ts.m1(y, 2025, 10)
    d = y.diff().dropna()
    s2, n = d.var(ddof=1), len(d)
    assert sd[-1] == pytest.approx(np.sqrt(10 * s2 + 100 * s2 / n))


def test_share_interval_only_when_joint_supported(T):
    sh = T["sh"]
    assert sh[sh["model"] == "M2"]["share_pi95_low"].notna().all()
    assert sh[sh["model"] != "M2"]["share_pi95_low"].isna().all()


def test_cf_identity_uses_8_76_and_average_capacity(T):
    cf = capacity.cf_table(T["b"], T["kpx"])
    r = cf[(cf["technology"] == "solar") & (cf["year"] == 2024)].iloc[0]
    assert r["cf_average_capacity"] == pytest.approx(r["generation_twh_ember"] / (8.76 * (r["capacity_end_gw_irena"] + r["capacity_start_gw_irena"]) / 2))
    off = T["cfr"][T["cfr"]["technology"] == "offshore_wind"].iloc[0]
    assert np.isnan(off["central_median"]) and off["method"] == "external_assumption_required"


def test_target_arithmetic(T):
    p = T["cs"].set_index("case").loc["P-plan"]
    assert p["d_2035"] == 691.5 and p["re_target_2035_twh"] == pytest.approx(207.45)
    assert p["gap_vs_government_2035_projection_twh"] == pytest.approx(207.45 - 179.9)
    assert p["required_cagr_pct"] == pytest.approx(100 * ((207.45 / p["re_2025"]) ** 0.1 - 1))
    assert p["required_share_pp_per_year"] == pytest.approx((30 - 100 * p["re_2025"] / p["d_2025"]) / 10)
    e = T["cs"].set_index("case").loc["E-plan"]
    assert np.isnan(e["gap_vs_government_2035_projection_twh"])          # not comparable definitions


def test_acceleration_accounting(T):
    a = T["acc"]
    r = a[(a["case"] == "P-plan") & (a["cf_case"] == "central") & (a["mix"] == "solar only")].iloc[0]
    assert r["new_vre_twh_required"] == pytest.approx(r["re_target_2035_twh"] - r["other_re_held_twh"] - r["existing_vre_2035_output_twh"])
    assert r["annual_additions_solar_gw"] == pytest.approx(r["new_vre_twh_required"] / (8.76 * 9.5 * r["cf_solar"]))
    assert a["omitted_factors"].str.contains("retirements").all()


def test_figure_data_reproducible_from_csv(T, tmp_path):
    dec = history.decomposition(T["b"])
    sub = history.subperiods(T["b"])
    paths = figures.build_all(dec, sub, T["cap"], T["cf"], T["cs"], T["acc"], T["bm"], tmp_path)
    for name, fn in (("fig1_renewable_generation_share", lambda: figures.fig1_data(dec)), ("fig4_growth_contributions", lambda: figures.fig4_data(sub)),
                     ("fig2_capacity_deployment", lambda: figures.fig2_data(T["cap"]))):
        pd.testing.assert_frame_equal(pd.read_csv(paths[name + "_csv"]), fn().reset_index(drop=True), check_dtype=False, rtol=1e-5, atol=1e-9)
        assert paths[name].read_bytes()[:4] == b"%PDF"


def test_handover_flags(T):
    h = handover.build(T["b"], T["kpx"], T["cfr"], T["bm"], T["cs"], T["cf"], T["plan"])
    assert list(h.columns) == handover.COLS
    rej = h[h["group"] == "rejected"]
    assert (rej["suitability"] == "not_approved").all() and len(rej) >= 6
    off = h[h["parameter"] == "offshore_wind_cf"].iloc[0]
    assert off["suitability"].startswith("not_approved")
    assert h[h["parameter"] == "solar_effective_cf"]["suitability"].iloc[0] == "conditional"
    assert h[h["parameter"].str.contains("P-plan-interp")]["suitability"].str.startswith("not_approved").all()
