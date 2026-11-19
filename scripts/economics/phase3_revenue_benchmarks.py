#!/usr/bin/env python
"""Economic Feasibility Phase Three (A2): Korean revenue benchmarks, contract-price construction, coverage ratios, break-even rates.

Benchmark categories are never merged: auction_ceiling, auction_award_average, signed contract (none with a public price),
wholesale_SMP, REC_spot, contract_formula_parameter, rec_weight, market_design.

Contract revenue per MWh is built from the official KEA formula (2023-2026 notices):
    fixed price = base SMP + ((bid + preference) - base SMP) x REC weight          [nominal KRW/MWh, flat for 20 years]
Where only a ceiling exists, the result is an UPPER BOUND on a contract price (bid = ceiling).  An INFERRED lower bid
(85% of ceiling, the point below which the price score no longer rises) is shown as a labelled inference, not evidence.
Wholesale SMP history is a merchant reference only: no project can secure it.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts/economics"))
import phase3_lcoe as A  # noqa: E402

OUT = A.OUT
BASE_SMP = 86350.0


def bench() -> pd.DataFrame:
    return pd.read_csv(A.IN / "revenue_benchmarks.csv")


def bval(B, bid) -> float:
    return float(B.loc[B.benchmark_id == bid, "value"].iloc[0])


def contract_price(bid: float, weight: float, preference: float = 0.0) -> float:
    return BASE_SMP + ((bid + preference) - BASE_SMP) * weight


def revenue_cases(B: pd.DataFrame) -> pd.DataFrame:
    """Comparable nominal contract revenue per MWh by technology. 'evidence_class' says what the number is."""
    floor = bval(B, "PARAM-SCORE-FLOOR")
    w_off, w_on, w_sol_u = bval(B, "PARAM-W-OFF-BASE"), bval(B, "PARAM-W-ONS"), bval(B, "PARAM-W-SOL-UTIL")
    sol26, sol25 = bval(B, "SOL-AW-2026R1"), bval(B, "SOL-AW-2025H1")
    on_c = bval(B, "ONS-CEIL-2025H2")
    off_c = bval(B, "OFF-CEIL-2026H1-FIX")
    R = [
        # technology, case_id, label, bid basis value, weight, y0, evidence_class, benchmark ids, role
        ("solar", "SOL-AWARD-W1.0", "2026 R1 award average, weight 1.0 (100 kW-3 MW plants)", sol26, 1.0, 2026, "auction award average (primary) -> contract price by formula", "SOL-AW-2026R1; PARAM-BASE-SMP", "central"),
        ("solar", "SOL-AWARD-W0.8", "2026 R1 award average, weight 0.8 (utility >3 MW)", sol26, w_sol_u, 2026, "auction award average (primary) with utility-scale weight", "SOL-AW-2026R1; PARAM-W-SOL-UTIL", "low"),
        ("solar", "SOL-AWARD-2025H1-W1.0", "2025 H1 award average, weight 1.0", sol25, 1.0, 2025, "auction award average (primary; 46 MW only)", "SOL-AW-2025H1", "alternative"),
        ("onshore", "ONS-CEIL-UB", "2025 H2 ceiling, weight 1.2 (UPPER BOUND)", on_c, w_on, 2025, "ceiling-derived upper bound (no award published)", "ONS-CEIL-2025H2; PARAM-W-ONS", "upper bound"),
        ("onshore", "ONS-CEIL-85", "85% of 2025 H2 ceiling, weight 1.2 (INFERRED)", floor * on_c, w_on, 2025, "inferred from scoring rule; not an observed price", "ONS-CEIL-2025H2; PARAM-SCORE-FLOOR", "inferred lower"),
        ("offshore", "OFF-CEIL-UB", "2026 H1 fixed-bottom ceiling, base weight 2.5 (UPPER BOUND at base weight)", off_c, w_off, 2026, "ceiling-derived upper bound for w = 2.5 projects only (awards undisclosed; higher-weight sites can exceed it)", "OFF-CEIL-2026H1-FIX; PARAM-W-OFF-BASE", "upper bound"),
        ("offshore", "OFF-CEIL-85", "85% of 2026 H1 ceiling, base weight 2.5 (INFERRED)", floor * off_c, w_off, 2026, "inferred from scoring rule; not an observed price", "OFF-CEIL-2026H1-FIX; PARAM-SCORE-FLOOR", "inferred lower"),
        ("offshore", "OFF-CEIL-UB-W3.0", "2026 H1 ceiling, weight 3.0 (illustrative distance/depth uplift)", off_c, 3.0, 2026, "ceiling-derived upper bound; weight illustrative", "OFF-CEIL-2026H1-FIX", "weight sensitivity"),
        ("offshore", "OFF-CEIL-85-W3.0", "85% of 2026 H1 ceiling, weight 3.0 (INFERRED, illustrative weight)", floor * off_c, 3.0, 2026, "inferred; weight illustrative", "OFF-CEIL-2026H1-FIX", "weight sensitivity"),
        ("offshore", "OFF-CEIL-H2-UB", "2026 H2 fixed-bottom ceiling, base weight 2.5 (UPPER BOUND at base weight)", bval(B, "OFF-CEIL-2026H2-FIX"), w_off, 2026, "ceiling-derived upper bound", "OFF-CEIL-2026H2-FIX", "alternative"),
    ]
    rows = []
    for t, cid, lab, bidv, w, y0, ev, ids, role in R:
        rows.append({"technology": A.NAME[t], "tech": t, "case_id": cid, "label": lab, "bid_basis_krw_per_mwh": bidv, "rec_weight": w,
                     "contract_price_nominal_krw_per_mwh": contract_price(bidv, w), "price_year_y0": y0, "contract_term_years": 20,
                     "evidence_class": ev, "benchmark_ids": ids, "role": role})
    return pd.DataFrame(rows)


def converted_benchmarks(B: pd.DataFrame) -> pd.DataFrame:
    """Original value plus 2025-real equivalents. Flat nominal prices also shown as a 20-yr real levelised equivalent (2% inflation, 8% real)."""
    k = A.kr_cpi_annual()
    rows = []
    for r in B.itertuples():
        v = r.value
        o = {"benchmark_id": r.benchmark_id, "technology": r.technology, "category": r.category, "original_value": v, "original_unit": r.unit,
             "price_basis": r.price_basis, "price_year": r.price_year, "evidence_status": r.evidence_status, "real_2025_krw_per_mwh_at_price_year": np.nan,
             "levelised_real_2025_krw_per_mwh_20yr_flat": np.nan, "usd_per_mwh_2025": np.nan, "conversion_note": ""}
        if pd.notna(v) and r.unit == "KRW/MWh" and str(r.price_year).isdigit():
            py = int(r.price_year)
            defl = k[2025] / k[py] if py in k else 1 / (1.02 ** (py - 2025))
            o["real_2025_krw_per_mwh_at_price_year"] = v * defl
            d = A.pv_factors(0.08, 20)
            erosion = 1 / 1.02 ** np.arange(0, 20)
            o["levelised_real_2025_krw_per_mwh_20yr_flat"] = v * defl * float((erosion * d).sum() / d.sum())
            o["usd_per_mwh_2025"] = o["real_2025_krw_per_mwh_at_price_year"] / A.FX_2025
            o["conversion_note"] = ("OECD Korea CPI to 2025" if py in k else "2026 KRW deflated at assumed 2% (no 2026 CPI)") + \
                                   "; levelised = flat nominal over 20 yr with 2% inflation, discounted at 8% real, no pre-COD lag; KRW->USD at 1,422.44"
            if r.category == "auction_ceiling" or r.category == "auction_award_average":
                o["conversion_note"] += "; value is on the SMP+1REC BID basis, before the REC-weight formula"
        elif pd.notna(v) and r.unit == "KRW/kWh":
            py = int(r.price_year)
            o["real_2025_krw_per_mwh_at_price_year"] = v * 1000 * k[2025] / k[py]
            o["usd_per_mwh_2025"] = o["real_2025_krw_per_mwh_at_price_year"] / A.FX_2025
            o["conversion_note"] = "KRW/kWh x 1000; 2025 money"
        rows.append(o)
    return pd.DataFrame(rows)


def merchant_excl_2022_23() -> float:
    """Sensitivity (correction 2026-11): 2018-2025 mainland SMP mean in real 2025 KRW, excluding the 2022-23 price spike."""
    a, k = A.P2.smp_annual(), A.kr_cpi_annual()
    a = a[(a.year >= 2018) & (a.year <= 2025) & ~a.year.isin([2022, 2023])]
    return float(np.mean([r.smp_mainland_mean_krw_per_kwh * 1000 * k[2025] / k[int(r.year)] for r in a.itertuples()]))


def coverage(I, RC: pd.DataFrame, infl=0.02, merchant="central", lag_override=None, cf_case="central", lag_add=0, term=20,
             solar_preference=0.0) -> pd.DataFrame:
    merch = {"central": A.merchant_real_smp(), "2025 level": None, "zero": 0.0, "excl 2022-23": None}
    if merchant == "excl 2022-23":
        merch["excl 2022-23"] = merchant_excl_2022_23()
    if merchant == "2025 level":
        k = A.kr_cpi_annual()
        a = A.P2.smp_annual()
        merch["2025 level"] = float(a.loc[a.year == 2025, "smp_mainland_mean_krw_per_kwh"].iloc[0]) * 1000
    S = merch[merchant]
    rows = []
    for s in A.cost_sets(I):
        if s["short"] == "LBNL-Korea+CFF":
            continue
        t = s["tech"]
        c = A.cf(I, t, cf_case)
        n = int(A.val(I, "asset_life", t))
        lag = (int(A.val(I, "contract_price_lag", t)) if lag_override is None else lag_override) + lag_add
        for rc in RC[RC.tech == t].itertuples():
            P = rc.contract_price_nominal_krw_per_mwh + (solar_preference * rc.rec_weight if t == "solar" else 0.0)
            for rl in A.MAIN_RATES + ["LBNL 2.45% real (reference)"]:
                r = A.RATES[rl]
                L = A.lcoe(s["capex"], s["fom"], s["vom"], c, r, n) * A.FX_2025
                R = A.levelised_revenue(P, rc.price_year_y0, lag, infl, r, n, term, S)
                Preq = A.required_flat_nominal_price(L, rc.price_year_y0, lag, infl, r, n, term, S)
                rows.append({"technology": A.NAME[t], "cost_set": s["cost_set"], "cost_set_short": s["short"], "revenue_case": rc.case_id,
                             "revenue_label": rc.label, "evidence_class": rc.evidence_class, "role": rc.role, "rate_label": rl, "real_discount_rate": r,
                             "capacity_factor": c, "cf_case": cf_case, "inflation": infl, "price_lag_years": lag, "post_contract_merchant": merchant,
                             "post_contract_real_krw_per_mwh": S, "lcoe_krw_per_mwh_2025": L,
                             "contract_term_years": term, "contract_price_nominal_krw_per_mwh": P,
                             "levelised_real_revenue_krw_per_mwh_2025": R, "required_flat_nominal_contract_price_krw_per_mwh": Preq,
                             "revenue_coverage_ratio": R / L})
    return pd.DataFrame(rows)


def breakevens(I, RC) -> pd.DataFrame:
    S = A.merchant_real_smp()
    rows = []
    for s in A.cost_sets(I):
        if s["short"] == "LBNL-Korea+CFF":
            continue
        t = s["tech"]
        c, n = A.cf(I, t), int(A.val(I, "asset_life", t))
        lag = int(A.val(I, "contract_price_lag", t))
        for rc in RC[RC.tech == t].itertuples():
            for merch_lab, m in (("central (real SMP 2018-25)", S), ("zero (stress)", 0.0)):
                r, flag = A.breakeven_rate(rc.contract_price_nominal_krw_per_mwh, rc.price_year_y0, lag, 0.02, n, 20, m, s["capex"], s["fom"], s["vom"], c)
                rows.append({"technology": A.NAME[t], "cost_set": s["cost_set"], "cost_set_short": s["short"], "revenue_case": rc.case_id, "evidence_class": rc.evidence_class,
                             "role": rc.role, "post_contract_merchant": merch_lab, "breakeven_real_rate": r, "status": flag,
                             "comparable_benchmark": "yes" if rc.role in ("central", "low", "alternative") and t == "solar" else
                             "bound only (ceiling-derived or inferred; not an observed price)"})
    return pd.DataFrame(rows)


def sensitivities(I, RC) -> pd.DataFrame:
    frames = []
    for lab, kw in (("inflation 1%", dict(infl=0.01)), ("inflation 3%", dict(infl=0.03)), ("post-contract merchant = 2025 SMP level", dict(merchant="2025 level")),
                    ("post-contract merchant = zero", dict(merchant="zero")), ("no pre-COD price lag", dict(lag_override=0)),
                    ("CF low (LP)", dict(cf_case="low")), ("CF high (LP)", dict(cf_case="high")),
                    # added 2026-11 (audit d8b816b): delay, contract term, post-contract price and solar preference sensitivities
                    ("price lag +2 years (construction delay)", dict(lag_add=2)), ("contract term 15 years", dict(term=15)),
                    ("contract term 25 years", dict(term=25)), ("post-contract merchant = 2018-25 mean excl. 2022-23", dict(merchant="excl 2022-23")),
                    ("solar low-carbon module preference +16,000 KRW/MWh (upper bound; solar only)", dict(solar_preference=16000.0))):
        f = coverage(I, RC, **kw)
        f.insert(0, "sensitivity", lab)
        frames.append(f)
    return pd.concat(frames, ignore_index=True)


def paybacks(I, RC) -> pd.DataFrame:
    """Simple and discounted payback (years after COD) and the directly solved project IRR, from an explicit stylised cash flow:
    t=0 (COD): -CAPEX; t=1..n: real revenue x generation - FOM (real 2025 KRW per kW; central merchant price; pre-tax; unlevered).
    The IRR of this cash flow equals the break-even real discount rate (NPV = G * sum(v^t) * (levelised revenue - LCOE))."""
    from scipy.optimize import brentq
    S = A.merchant_real_smp()
    rows = []
    for s in A.cost_sets(I):
        if s["short"] == "LBNL-Korea+CFF":
            continue
        t = s["tech"]
        c, n = A.cf(I, t), int(A.val(I, "asset_life", t))
        lag = int(A.val(I, "contract_price_lag", t))
        gen = 8.76 * c
        for rc in RC[RC.tech == t].itertuples():
            tt = np.arange(1, n + 1)
            real = rc.contract_price_nominal_krw_per_mwh / (1.02) ** ((rc.price_year_y0 - 2025) + lag + (tt - 1))
            path = np.where(tt <= 20, real, S)
            cf = np.concatenate([[-s["capex"] * A.FX_2025], path * gen - s["fom"] * A.FX_2025 - s["vom"] * gen * A.FX_2025])
            npv = lambda r: float((cf / (1 + r) ** np.arange(n + 1)).sum())
            irr = brentq(npv, -0.5, 1.0, xtol=1e-12) if npv(-0.5) * npv(1.0) < 0 else np.nan
            cum = np.cumsum(cf)
            row = {"technology": A.NAME[t], "cost_set": s["cost_set"], "cost_set_short": s["short"], "revenue_case": rc.case_id, "role": rc.role,
                   "project_irr_real_pretax_unlevered": irr,
                   "simple_payback_years_after_cod": next((k for k in range(1, n + 1) if cum[k] >= 0), np.nan)}
            for r in (0.05, 0.08, 0.11):
                dc = np.cumsum(cf / (1 + r) ** np.arange(n + 1))
                row[f"discounted_payback_years_{int(r*100)}pct_real"] = next((k for k in range(1, n + 1) if dc[k] >= 0), np.nan)
            row["note"] = "stylised real, pre-tax, unlevered project IRR (CAPEX at COD); not an equity, after-tax or nominal return; NaN payback = not within 30 years"
            rows.append(row)
    return pd.DataFrame(rows)


def main() -> int:
    I = A.inputs()
    B = bench()
    RC = revenue_cases(B)
    RC.to_csv(OUT / "contract_revenue_cases.csv", index=False)
    converted_benchmarks(B).to_csv(OUT / "revenue_benchmarks_converted.csv", index=False)
    C = coverage(I, RC)
    C.to_csv(OUT / "revenue_coverage.csv", index=False)
    breakevens(I, RC).to_csv(OUT / "breakeven_rate.csv", index=False)
    sensitivities(I, RC).to_csv(OUT / "revenue_coverage_sensitivity.csv", index=False)
    paybacks(I, RC).to_csv(OUT / "payback_periods.csv", index=False)
    show = C[C.rate_label.isin(A.MAIN_RATES) & C.role.isin(["central", "low", "upper bound", "inferred lower"])]
    print(RC[["case_id", "contract_price_nominal_krw_per_mwh"]].round(0).to_string(index=False))
    print(show.pivot_table(index=["technology", "cost_set_short", "revenue_case"], columns="rate_label", values="revenue_coverage_ratio").round(2).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
