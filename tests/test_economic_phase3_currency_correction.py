"""Regression tests for the 2026-11 currency correction (audit d8b816b) and the 19 Nov 2026 offshore status overlay.

LBNL (Moon et al. 2025) Korean costs are Korean-won-derived values expressed in 2023 USD at 1,218.36 KRW/USD. They must be
re-expressed via 2023 KRW and Korean CPI, never inflated with US CPI.
"""
from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts/economics"))
import phase3_lcoe as A  # noqa: E402

P3 = REPO / "results/section3_5_economic_feasibility/phase3_revenue_lcoe_delivery"
AUD = REPO / "audit/economic_feasibility_2026-11/outputs"
CORE = lambda d: d[(d.cf_case == "central") & (d.life_case == "asset life 30 yr")]


def _raw_factor():
    k = pd.read_csv(REPO / "data/economics/raw/oecd_cpi_kor_annual.csv")
    k = dict(zip(k.TIME_PERIOD, k.OBS_VALUE))
    fx = pd.read_csv(REPO / "data/economics/raw/oecd_table4_kor_exchange_rates.csv").query("TRANSACTION == 'EXC_A'")
    fx = dict(zip(fx.TIME_PERIOD, fx.OBS_VALUE))
    return 1218.36 * k[2025] / k[2023] / fx[2025]


def test_conversion_factor_derived_from_raw_sources():
    c = A.lbnl_conversion()
    assert c["lbnl_fx_krw_per_usd"] == 1218.36 and c["price_year"] == 2023
    assert c["factor_usd2025_per_lbnl_usd"] == pytest.approx(_raw_factor(), rel=1e-12)
    assert 0.89 < c["factor_usd2025_per_lbnl_usd"] < 0.90


def test_lbnl_costs_use_korean_basis_not_us_cpi():
    L = CORE(pd.read_csv(P3 / "lcoe_results.csv"))
    f, us = _raw_factor(), A.usd2023_to_2025()
    for tech, occ, fom in (("Solar PV", 1001, 29), ("Onshore wind", 2053, 46), ("Offshore wind", 4985, 105)):
        r = L[(L.technology == tech) & (L.cost_set_short == "LBNL-Korea")].iloc[0]
        assert r.capex_usd_per_kw_2025 == pytest.approx(occ * f, rel=1e-12)
        assert r.fom_usd_per_kw_yr_2025 == pytest.approx(fom * f, rel=1e-12)
        assert abs(r.capex_usd_per_kw_2025 - occ * us) > 1.0                      # superseded method not applied
        assert r.fom_usd_per_kw_yr_2025 / r.capex_usd_per_kw_2025 == pytest.approx(fom / occ, rel=1e-12)   # single conversion


def test_fom_correction_applies_to_every_cost_set_but_capex_benchmarks_unchanged():
    L = CORE(pd.read_csv(P3 / "lcoe_results.csv"))
    f = _raw_factor()
    for tech, fom, irena in (("Solar PV", 29, 667), ("Onshore wind", 46, 976), ("Offshore wind", 105, 2931)):
        g = L[(L.technology == tech) & (L.cost_set_short == "IRENA")].iloc[0]
        assert g.capex_usd_per_kw_2025 == irena
        assert g.fom_usd_per_kw_yr_2025 == pytest.approx(fom * f, rel=1e-12)
    km = L[L.cost_set_short == "Korean-median"].iloc[0]
    assert km.capex_usd_per_kw_2025 == pytest.approx(4550.225902782783, rel=1e-12)


def test_source_values_preserved_in_inputs():
    I = A.inputs()
    for p, t, v in (("capex_LBNL_Korea_OCC", "solar", 1001), ("capex_LBNL_Korea_OCC", "offshore", 4985), ("fom_LBNL_Korea", "offshore", 105),
                    ("capex_IRENA2025", "offshore", 2931), ("lbnl_fx_krw_per_usd", "all", 1218.36)):
        assert A.val(I, p, t) == v


def test_corrected_model_matches_independent_audit():
    L = CORE(pd.read_csv(P3 / "lcoe_results.csv"))
    C = pd.read_csv(P3 / "revenue_coverage.csv")
    B = pd.read_csv(P3 / "breakeven_rate.csv")
    la = pd.read_csv(AUD / "a1_lcoe.csv").query("currency_path == 'B'")
    ca = pd.read_csv(AUD / "a1_revenue_coverage.csv").query("currency_path == 'B'")
    case = {"Solar PV": ("solar", "SOL-AWARD-W1.0"), "Onshore wind": ("onshore", "ONS-CEIL-UB"), "Offshore wind": ("offshore", "OFF-CEIL-UB")}
    n = 0
    for _, a in ca.iterrows():
        tech = next(k for k, v in case.items() if v[0] == a.technology)
        rl = f"{int(round(a.rate * 100))}% real"
        c = C[(C.technology == tech) & (C.cost_set_short == a.cost_set) & (C.revenue_case == case[tech][1]) & (C.rate_label == rl)].iloc[0]
        assert c.revenue_coverage_ratio == pytest.approx(a.coverage, rel=1e-9)
        l = L[(L.technology == tech) & (L.cost_set_short == a.cost_set) & (L.rate_label == rl)].iloc[0]
        assert l.lcoe_usd_per_mwh_2025 == pytest.approx(la[(la.technology == a.technology) & (la.cost_set == a.cost_set) & (la.rate.round(4) == a.rate)].lcoe_usd_mwh.iloc[0], rel=1e-9)
        b = B[(B.technology == tech) & (B.cost_set_short == a.cost_set) & (B.revenue_case == case[tech][1]) & B.post_contract_merchant.str.startswith("central")].iloc[0]
        assert b.breakeven_real_rate == pytest.approx(a.breakeven_real_rate, abs=1e-8)
        n += 1
    assert n == 21


def test_breakeven_equals_solved_project_irr():
    B = pd.read_csv(P3 / "breakeven_rate.csv")
    PB = pd.read_csv(P3 / "payback_periods.csv")
    B = B[B.post_contract_merchant.str.startswith("central") & B.status.eq("solved")]
    m = B.merge(PB, on=["technology", "cost_set_short", "revenue_case"])
    assert len(m) >= 20
    assert (m.breakeven_real_rate - m.project_irr_real_pretax_unlevered).abs().max() < 1e-7
    assert PB.note.str.contains("pre-tax, unlevered").all()


def test_investment_outputs_unchanged_and_independent_of_lbnl():
    assert subprocess.run(["git", "diff", "--quiet", "d8b816b", "--", "results/section3_5_economic_feasibility/phase1_investment",
                           "results/section3_5_economic_feasibility/phase2_financing_delivery"], cwd=REPO).returncode == 0
    inv = pd.read_csv(REPO / "results/section3_5_economic_feasibility/phase1_investment/incremental_investment.csv")
    t = inv[(inv.cost_scenario == "IRENA2025_central") & (inv.technology == "Total")].iloc[0]
    assert round(t.gov_plan_capex_usd_bn, 1) == 88.3 and round(t.accelerated_capex_usd_bn, 1) == 115.0 and round(t.additional_capex_usd_bn, 1) == 26.7


def test_status_overlay_counts_once_and_keeps_classes_separate():
    F = pd.read_csv(P3 / "offshore_project_evidence_flags.csv")
    assert F.project_key.is_unique
    S = pd.read_csv(P3 / "offshore_financing_status_2026-11-19.csv").set_index("category").capacity_mw
    ms = S["2 construction confirmed"] + S["3 construction start announced (not yet confirmed)"] + S["4 auction award"]
    assert ms == pytest.approx(5001.1, abs=0.05)
    assert S["F1 financing commitment documented"] == pytest.approx(390.0)
    fin = sum(S[k] for k in S.index if k.startswith(("F1 ", "F2a", "F2b")))
    assert fin == pytest.approx(ms, abs=0.05)                         # every milestone project in exactly one financing class
    assert S["2 construction confirmed"] == pytest.approx(749.1, abs=0.05)
    g = F.set_index("project_name")
    assert g.loc["Jeonbuk Gochang Offshore wind farm", "stage_2026_11_19"].startswith("3 construction start announced")
    assert g.loc["Anma-Do Offshore wind farm [phase 1]", "financing_class_2026_11_19"].startswith("F2a")
    assert "stalled" in g.loc["Anma-Do Offshore wind farm [phase 1]", "adverse_signal_2026_11_19"]
    assert g.loc["Sinan Wui wind farm", "adverse_signal_2026_11_19"] in ("", None) or pd.isna(g.loc["Sinan Wui wind farm", "adverse_signal_2026_11_19"])
    assert not F.astype(str).apply(lambda c: c.str.contains("unfinanced", case=False)).any().any()


def test_audit_and_essay_integration_untouched():
    # The audit's source-text extracts were re-added in a later commit of the public repository. They are
    # byte-identical to the originals and can be rebuilt from the archived PDFs with pypdf, so they are
    # excluded from this history comparison.
    for p in ("audit", "results/section3_5_economic_feasibility/phase3_revenue_lcoe_delivery/essay_integration"):
        cmd = ["git", "diff", "--quiet", "d8b816b", "--", p, ":(exclude)audit/economic_feasibility_2026-11/sources/text"]
        assert subprocess.run(cmd, cwd=REPO).returncode == 0, p


def test_archive_snapshot_matches_manifest():
    arch = P3 / "archive/pre_correction_d8b816b"
    m = pd.read_csv(arch / "MANIFEST.csv")
    for r in m.itertuples():
        if not (arch / r.file).exists() and r.file.endswith("_proposed.md"):
            continue  # draft essay wording, withheld from the public repository (submitted separately)
        assert hashlib.sha256((arch / r.file).read_bytes()).hexdigest() == r.sha256
