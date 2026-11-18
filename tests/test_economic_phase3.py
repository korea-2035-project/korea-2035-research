"""Tests for Economic Feasibility Phase Three (LCOE, revenue adequacy, offshore financing evidence)."""
from __future__ import annotations

import csv
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts/economics"))
OUT = REPO / "results/section3_5_economic_feasibility/phase3_revenue_lcoe_delivery"
P2OUT = REPO / "results/section3_5_economic_feasibility/phase2_financing_delivery"

A = pytest.importorskip("phase3_lcoe")
RB = pytest.importorskip("phase3_revenue_benchmarks")
OD = pytest.importorskip("phase3_offshore_delivery")


def _need(name):
    p = OUT / name
    if not p.exists():
        pytest.skip(f"{name} missing; run scripts/economics/phase3_run_all.py")
    return pd.read_csv(p)


# ---------------------------------------------------------------- A: LCOE
def test_lcoe_formula_hand_check():
    r, n = 0.08, 30
    crf = r * (1 + r) ** n / ((1 + r) ** n - 1)
    assert A.lcoe(2931, 110, 0, 0.30, r, n) == pytest.approx((2931 * crf + 110) / (8.76 * 0.30))
    assert A.lcoe(1000, 0, 5, 0.2, r, n) == pytest.approx(1000 * crf / (8.76 * 0.2) + 5)


def test_reproduces_phase2_capital_recovery_when_fom_vom_zero():
    p2 = pd.read_csv(P2OUT / "revenue_adequacy_illustration.csv")
    for row in p2.itertuples():
        cf = row.annual_mwh_per_kw / 8.76
        got = A.lcoe(row.capex_usd_per_kw, 0, 0, cf, row.real_discount_rate, int(row.recovery_period_years))
        assert got == pytest.approx(row.capital_recovery_usd_per_mwh, rel=1e-12)


def test_reproduces_lbnl_2023_offshore_lcoe_with_their_fcr():
    # Moon et al. (2025) Table 3: FCR 5.1%, CAPEX 5351, FOM 105, CF 29.4%  -> about 147 USD/MWh (2023 USD)
    v = (5351 * 0.051 + 105) / (8.76 * 0.294)
    assert 140 < v < 152


def test_cpi_sources_consistent():
    fx = _need("fx_cpi_used.csv").set_index("item")["value"]
    assert fx["US CPI factor 2023 -> 2024 (FRED)"] == pytest.approx(fx["US CPI factor 2023 -> 2024 (OECD)"], abs=1e-4)
    assert 1.03 < fx["US CPI factor 2023 USD -> 2025 USD"] < 1.08


def test_lcoe_units_price_year_and_monotonic_in_rate():
    L = _need("lcoe_results.csv")
    assert set(L.units) == {"real 2025 USD/MWh; KRW at 1,422.44 KRW/USD"}
    assert np.allclose(L.lcoe_krw_per_mwh_2025, L.lcoe_usd_per_mwh_2025 * 1422.440833)
    core = L[(L.cf_case == "central") & (L.life_case == "asset life 30 yr")]
    for _, g in core.groupby(["technology", "cost_set"]):
        v = g.set_index("rate_label").lcoe_usd_per_mwh_2025
        assert v["5% real"] < v["8% real"] < v["11% real"]
    assert (L.vom_usd_per_mwh == 0).all()          # documented zero, not invented


def test_asset_life_not_shortened_by_contract_term():
    L = _need("lcoe_results.csv")
    assert set(L.asset_life_years) <= {25, 30}
    assert 20 not in set(L.asset_life_years)


# ---------------------------------------------------------------- A: revenue
def test_benchmark_rows_have_category_and_source():
    B = pd.read_csv(REPO / "data/economics/phase3/revenue_benchmarks.csv")
    allowed = {"auction_ceiling", "auction_award_average", "contract_formula_parameter", "rec_weight", "wholesale_SMP", "REC_spot", "market_design"}
    assert set(B.category) <= allowed
    assert B.source.notna().all() and B.evidence_status.notna().all()
    assert B.loc[B.category == "auction_award_average"].query("technology == 'Offshore wind'").value.isna().all()


def test_contract_formula_matches_kea_worked_example():
    # KEA 2026 R1 solar notice p.20: bid 145,000, weight 1.2 -> 156,730; with preference 16,000 -> 175,930
    assert RB.contract_price(145000, 1.2) == pytest.approx(156730)
    assert RB.contract_price(145000, 1.2, 16000) == pytest.approx(175930)


def test_levelised_revenue_real_nominal_consistency():
    # zero inflation, no lag, merchant = price  -> levelised real revenue equals the price
    assert A.levelised_revenue(100000, 2025, 0, 0.0, 0.08, 30, 20, 100000) == pytest.approx(100000)
    # positive inflation erodes a flat nominal price
    assert A.levelised_revenue(100000, 2025, 0, 0.02, 0.08, 30, 20, 100000) < 100000
    # required price inverts the levelised revenue
    p = A.required_flat_nominal_price(150000, 2026, 4, 0.02, 0.08, 30, 20, 120000)
    assert A.levelised_revenue(p, 2026, 4, 0.02, 0.08, 30, 20, 120000) == pytest.approx(150000)


def test_coverage_ratio_definition():
    C = _need("revenue_coverage.csv")
    assert np.allclose(C.revenue_coverage_ratio, C.levelised_real_revenue_krw_per_mwh_2025 / C.lcoe_krw_per_mwh_2025)
    off = C[C.technology == "Offshore wind"]
    assert set(off.role) <= {"upper bound", "inferred lower", "weight sensitivity", "alternative"}   # never presented as an observed award


def test_breakeven_rates_solve():
    Bk = _need("breakeven_rate.csv")
    s = Bk[Bk.status == "solved"]
    I = A.inputs()
    for row in s.head(10).itertuples():
        cs = next(c for c in A.cost_sets(I) if c["cost_set"] == row.cost_set and A.NAME[c["tech"]] == row.technology)
        rc = RB.revenue_cases(RB.bench()).set_index("case_id").loc[row.revenue_case]
        merch = A.merchant_real_smp() if row.post_contract_merchant.startswith("central") else 0.0
        lag = int(A.val(I, "contract_price_lag", cs["tech"]))
        R = A.levelised_revenue(rc.contract_price_nominal_krw_per_mwh, rc.price_year_y0, lag, 0.02, row.breakeven_real_rate, 30, 20, merch)
        L = A.lcoe(cs["capex"], cs["fom"], cs["vom"], A.cf(I, cs["tech"]), row.breakeven_real_rate, 30) * A.FX_2025
        assert R == pytest.approx(L, rel=1e-6)


# ---------------------------------------------------------------- B: offshore evidence
def test_reconciles_phase2_pipeline():
    R = _need("offshore_reconciliation.csv").set_index("item")
    assert R.loc["= milestone-supported new pipeline (counted once per project)", "capacity_gw"] == pytest.approx(5.0068, abs=1e-4)
    assert R.loc["of which financing commitment documented (F1)", "capacity_gw"] == pytest.approx(0.39, abs=1e-9)
    assert R.loc["duplicate project_key among asset rows", "projects"] == 0
    p2 = pd.read_csv(P2OUT / "offshore_pipeline_by_highest_milestone.csv")
    assert p2.loc[p2.highest_milestone.str.startswith("3"), "capacity_gw"].sum() + p2.loc[p2.highest_milestone.str.startswith("5"), "capacity_gw"].sum() == pytest.approx(5.0068, abs=1e-4)


def test_operating_and_terminal_excluded_from_new_capacity():
    F = _need("offshore_project_evidence_flags.csv")
    assert not (F.in_new_capacity_scope & (F.flag_operating_by_2025 | F.flag_terminal)).any()


def test_financing_classes_distinct_and_not_called_unfinanced():
    S = _need("offshore_financing_split.csv")
    ms = S[S.set.str.startswith("milestone")]
    assert ms.capacity_gw.sum() == pytest.approx(22.6446, abs=1e-3)       # classes + residual partition the requirement once
    E = _need("offshore_indicative_exposure.csv")
    assert E.interpretation.str.contains("unfinanced", case=False).sum() == 0
    assert E.loc[E.component.str.startswith("total"), "interpretation"].str.contains("NOT A CONFIRMED FINANCING DEFICIT").all()


# ---------------------------------------------------------------- integrity
def test_protected_outputs_unchanged():
    p = OUT / "preservation_hashes_before.csv"
    if not p.exists():
        pytest.skip("baseline hashes missing")
    for r in csv.DictReader(open(p)):
        assert hashlib.sha256((REPO / r["path"]).read_bytes()).hexdigest() == r["sha256"], r["path"]


def test_phase3_sources_archived_with_hashes():
    for r in csv.DictReader(open(REPO / "data/economics/sources_phase3.csv")):
        assert hashlib.sha256((REPO / r["local_path"]).read_bytes()).hexdigest() == r["sha256"], r["local_path"]


def test_mincost_immaterial_documented():
    M = _need("mincost_check.csv")
    assert not M.material.any()
    assert abs(M.loc[M.case.str.contains("refined"), "relative_difference"].iloc[0]) < 1e-6
