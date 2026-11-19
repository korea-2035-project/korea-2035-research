#!/usr/bin/env python
"""Audit 1: independent reproduction of LCOE, levelised revenue, coverage, break-even, IRR and payback.

Independent of scripts/economics/: every input is re-read from raw files or from the archived source text, with
literal source checks. Original outputs are read ONLY to build the reconciliation table.

Outputs (audit/economic_feasibility_2026-11/outputs/):
  a1_inputs_traced.csv, a1_currency_paths.csv, a1_lcoe.csv, a1_revenue_coverage.csv, a1_irr_equivalence.csv,
  a1_valuation_date_test.csv, a1_sensitivity.csv, a1_tornado.csv, a1_reconciliation.csv
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd
from scipy.optimize import brentq

import common as C

TECHS = ("solar", "onshore", "offshore")
RATES = (0.05, 0.08, 0.11)
N = 30
TERM = 20
INFL = 0.02
LAG = {"solar": 1, "onshore": 3, "offshore": 4}
BASE_SMP = 86350.0


# ================================================================ 1. inputs, traced to sources
def traced_inputs():
    rows = []
    ir, lb = C.text("IRENA_TEC_RPGC_2025_Executive_summary_2026"), C.text("lbnl_assessing_lcoe_south_korea_2026")
    C.require(ir, "976 667 2 931", "IRENA TIC 2025 (onshore, solar, offshore)")
    irena = {"onshore": 976.0, "solar": 667.0, "offshore": 2931.0}
    for t, v in irena.items():
        rows.append(("IRENA total installed cost 2025", t, v, "USD/kW (2025)", "IRENA (2026) exec. summary Fig. S1, p.6", "verified in text"))
    C.require(lb, "OCCs of $1001/kW for PV over 100 MW and $2053/kW for land-based WT", "LBNL OCC PV>100MW, onshore")
    C.require(lb, "$4985/ kW for fixed offshore WT", "LBNL OCC offshore")
    occ = {"solar": 1001.0, "onshore": 2053.0, "offshore": 4985.0}
    C.require(lb, "FOM ($/kW-yr) $ 29 $ 46 $ 105", "LBNL Table 3 FOM")
    fom = {"solar": 29.0, "onshore": 46.0, "offshore": 105.0}
    C.require(lb, "Construction finance factor 1.027 1.045 1.073", "LBNL Table 2 CFF")
    cff = {"solar": 1.027, "onshore": 1.045, "offshore": 1.073}
    C.require(lb, "Cost recovery period (years) 30 30 30", "LBNL Table 2 life")
    C.require(lb, "The exchange rate used is 1218.36 KRW/USD, which is the recent five-year average from 2019 to 2023", "LBNL FX")
    C.require(lb, "OCC for the baseline year (2023) is derived in this study using Korea- specific data", "LBNL Korea-specific (KRW) origin")
    for t in TECHS:
        rows.append(("LBNL OCC (overnight)", t, occ[t], "USD/kW (2023, from KRW at 1,218.36)", "Moon et al. (2025) sec. 3.4.3", "verified in text"))
        rows.append(("LBNL FOM", t, fom[t], "USD/kW-yr (2023)", "Moon et al. (2025) Table 3 (PV 1 MW column)", "verified in text"))
        rows.append(("LBNL construction finance factor", t, cff[t], "multiplier", "Moon et al. (2025) Table 2", "verified in text"))
    pr = pd.read_csv(C.REPO / "results/section3_4_model_documentation/parameter_source_register.csv")
    cf = {}
    for code, case in (("B1.1", "central"), ("B1.2", "low"), ("B1.3", "high")):
        for t in TECHS:
            s = pr[(pr.iloc[:, 0] == code) & (pr.iloc[:, 2] == t)]
            cf[(t, case)] = float(s.iloc[0, 3])
            rows.append((f"capacity factor {case}", t, cf[(t, case)], "fraction", f"Section 3.4 parameter register {code}", "model input (LP)"))
    return irena, occ, fom, cff, cf, pd.DataFrame(rows, columns=["item", "technology", "value", "unit", "source", "status"])


def korean_offshore_median(kc, fx):
    """Recompute the five-project median from the KRW amounts (Phase One table supplies amounts + evidence ids only)."""
    d = pd.read_csv(C.REPO / "results/section3_5_economic_feasibility/phase1_investment/korean_offshore_cost_observations.csv")
    py = d.price_year_assumed.astype(int)
    krw25 = d.amount / d.mw / 1000 * np.array([kc[2025] / kc[min(y, 2025)] for y in py])
    usd = krw25 / fx[2025]
    d = d.assign(audit_krw_per_kw_2025=krw25, audit_usd_per_kw_2025=usd)
    return float(np.median(usd)), d[["project", "mw", "amount", "price_year_assumed", "audit_krw_per_kw_2025", "audit_usd_per_kw_2025", "usd_per_kw_2025"]]


# ================================================================ 2. currency paths for LBNL 2023-USD values
def currency_paths(kc, uc, fx):
    us = uc[2025][0] / uc[2023][0]
    a_krw = us * fx[2025]                               # original: US CPI then 2025 FX
    b_krw = 1218.36 * kc[2025] / kc[2023]               # audit: back to 2023 KRW at LBNL's FX, Korean CPI to 2025
    c_krw = fx[2023] * kc[2025] / kc[2023]              # variant: 2023 annual FX instead of LBNL's 5-yr average
    rows = [
        ("A (original)", "2023 USD x US CPI-U(2025/2023) -> 2025 USD; x 1,422.44 -> KRW", us, a_krw, a_krw / fx[2025]),
        ("B (audit, recommended)", "2023 USD x 1,218.36 (LBNL's own FX) -> 2023 KRW; x Korea CPI(2025/2023) -> 2025 KRW", np.nan, b_krw, b_krw / fx[2025]),
        ("C (variant)", "2023 USD x 1,305.66 (OECD 2023 avg FX) -> 2023 KRW; x Korea CPI -> 2025 KRW", np.nan, c_krw, c_krw / fx[2025]),
    ]
    df = pd.DataFrame(rows, columns=["path", "method", "us_cpi_factor", "krw2025_per_usd2023", "usd2025_per_usd2023"])
    df["relative_to_A"] = df.krw2025_per_usd2023 / a_krw
    return df, {"A": a_krw / fx[2025], "B": b_krw / fx[2025], "C": c_krw / fx[2025]}


# ================================================================ 3. cost sets
def cost_sets(irena, occ, fom, k, kmed):
    """k = USD2025 per USD2023 for LBNL values (path dependent). FOM is LBNL for every set (as in the original)."""
    s = []
    for t in TECHS:
        s.append(("IRENA", t, irena[t], fom[t] * k))
        s.append(("LBNL-Korea", t, occ[t] * k, fom[t] * k))
    s.append(("Korean-median", "offshore", kmed, fom["offshore"] * k))
    return s


# ================================================================ 4. revenue cases
def revenue_cases():
    """technology, case, nominal contract price, y0. Prices rebuilt from the formula with source-checked inputs."""
    sol = C.text("knrec_2026R1_solar_results")
    w26 = C.text("knrec_2026H1_wind_auction_notice")
    w25 = C.text("knrec_2025H2_wind_auction_notice")
    C.require(w26, "171,229", "2026 H1 offshore fixed ceiling")
    C.require(w26, "86,350", "base SMP")
    C.require(w25, "163,846", "2025 H2 onshore ceiling")
    C.require(sol, "146,920", "2026 R1 solar average")
    cp = lambda bid, w: BASE_SMP + (bid - BASE_SMP) * w
    return {
        "solar": ("SOL-AWARD-W1.0 (observed award average, w=1.0)", cp(146920, 1.0), 2026),
        "onshore": ("ONS-CEIL-UB (2025 H2 ceiling, w=1.2)", cp(163846, 1.2), 2025),
        "offshore": ("OFF-CEIL-UB (2026 H1 ceiling, w=2.5)", cp(171229, 2.5), 2026),
    }


def merchant_prices(kc):
    s = C.smp_monthly_mainland()
    a = s[(s.year >= 2018) & (s.year <= 2025)].groupby("year").c1.mean()
    real = {y: v * 1000 * kc[2025] / kc[y] for y, v in a.items()}
    return {
        "mean 2018-2025 real (original central)": float(np.mean(list(real.values()))),
        "mean 2018-2025 excl. 2022-23 real": float(np.mean([v for y, v in real.items() if y not in (2022, 2023)])),
        "2025 SMP": float(real[2025]),
        "zero": 0.0,
    }, real


# ================================================================ 5. core metrics
def coverage(capex, fom_usd, cf, r, P, y0, lag, fx, infl=INFL, term=TERM, post=0.0, n=N):
    L = C.lcoe_annuity(capex, fom_usd, cf, r, n) * fx
    R = C.levelised_revenue(C.real_price_path(P, y0, lag, infl, n, term, post), r)
    return R / L, R, L


def breakeven(capex, fom_usd, cf, P, y0, lag, fx, post, infl=INFL, term=TERM):
    f = lambda r: coverage(capex, fom_usd, cf, r, P, y0, lag, fx, infl, term, post)[0] - 1
    lo, hi = 1e-6, 0.40
    if f(lo) < 0:
        return np.nan
    if f(hi) > 0:
        return np.inf
    return brentq(f, lo, hi, xtol=1e-10)


def cashflows(capex, fom_usd, cf, P, y0, lag, fx, post, infl=INFL, term=TERM, n=N):
    """Real 2025 KRW per kW; t=0 = COD (capital outlay), t=1..n end-of-year net operating cash."""
    gen = 8.76 * cf
    path = C.real_price_path(P, y0, lag, infl, n, term, post)
    return np.concatenate([[-capex * fx], path * gen - fom_usd * fx])


def paybacks(cfs, r=0.08):
    cum = np.cumsum(cfs)
    simple = next((t for t in range(1, len(cfs)) if cum[t] >= 0), None)
    dcum = np.cumsum(cfs / (1 + r) ** np.arange(len(cfs)))
    disc = next((t for t in range(1, len(cfs)) if dcum[t] >= 0), None)
    return simple, disc


# ================================================================ main
def main() -> int:
    C.OUT.mkdir(parents=True, exist_ok=True)
    kc, uc, fx_all = C.kr_cpi(), C.us_cpi(), C.fx_avg()
    FX = fx_all[2025]
    irena, occ, fom, cff, cf, inputs = traced_inputs()
    kmed, kobs = korean_offshore_median(kc, fx_all)
    inputs.loc[len(inputs)] = ("Korean offshore median CAPEX", "offshore", kmed, "USD/kW (2025)", "5 Korean projects (KRW amounts, Korean CPI, 2025 FX)", "recomputed")
    inputs.to_csv(C.OUT / "a1_inputs_traced.csv", index=False)
    kobs.to_csv(C.OUT / "a1_korean_offshore_cost_recomputed.csv", index=False)
    paths, K = currency_paths(kc, uc, fx_all)
    paths.to_csv(C.OUT / "a1_currency_paths.csv", index=False)

    # ---- LCOE: both currency paths; annuity vs explicit cash flow
    lrows = []
    for path in ("A", "B"):
        for cs, t, capex, f_usd in cost_sets(irena, occ, fom, K[path], kmed):
            for r in RATES:
                a, b = C.lcoe_annuity(capex, f_usd, cf[(t, "central")], r, N), C.lcoe_cashflow(capex, f_usd, cf[(t, "central")], r, N)
                assert abs(a - b) < 1e-9
                lrows.append(dict(currency_path=path, cost_set=cs, technology=t, rate=r, capex_usd_kw=capex, fom_usd_kw_yr=f_usd,
                                  cf=cf[(t, "central")], lcoe_usd_mwh=a, lcoe_krw_mwh=a * FX, annuity_equals_cashflow=True))
    L = pd.DataFrame(lrows)
    L.to_csv(C.OUT / "a1_lcoe.csv", index=False)

    # ---- revenue, coverage, break-even, IRR, payback
    rc = revenue_cases()
    merch, merch_by_year = merchant_prices(kc)
    post0 = merch["mean 2018-2025 real (original central)"]
    pd.DataFrame([{"year": y, "mainland_smp_real_2025_krw_mwh": v} for y, v in merch_by_year.items()]
                 + [{"year": k, "mainland_smp_real_2025_krw_mwh": v} for k, v in merch.items()]).to_csv(C.OUT / "a1_merchant_prices.csv", index=False)
    crow, irow = [], []
    for path in ("A", "B"):
        for cs, t, capex, f_usd in cost_sets(irena, occ, fom, K[path], kmed):
            lab, P, y0 = rc[t]
            c_ = cf[(t, "central")]
            be = breakeven(capex, f_usd, c_, P, y0, LAG[t], FX, post0)
            for r in RATES:
                cov, R, Lk = coverage(capex, f_usd, c_, r, P, y0, LAG[t], FX, post=post0)
                crow.append(dict(currency_path=path, cost_set=cs, technology=t, revenue_case=lab, contract_price_nominal=P, rate=r,
                                 levelised_revenue_krw=R, levelised_revenue_usd=R / FX, lcoe_krw=Lk, lcoe_usd=Lk / FX, coverage=cov, breakeven_real_rate=be))
            cfs = cashflows(capex, f_usd, c_, P, y0, LAG[t], FX, post0)
            ir = C.irr(cfs)
            sp, dp = paybacks(cfs)
            irow.append(dict(currency_path=path, cost_set=cs, technology=t, breakeven_rate=be, irr_explicit_cashflow=ir,
                             abs_difference=abs(be - ir) if np.isfinite(be) and np.isfinite(ir) else np.nan,
                             npv_at_breakeven=C.npv(be, cfs) if np.isfinite(be) else np.nan,
                             simple_payback_year_after_cod=sp, discounted_payback_year_8pct=dp))
    CV = pd.DataFrame(crow)
    CV.to_csv(C.OUT / "a1_revenue_coverage.csv", index=False)
    IR = pd.DataFrame(irow)
    IR.to_csv(C.OUT / "a1_irr_equivalence.csv", index=False)

    # ---- valuation-date test: re-base to 1 Jan 2025 (shift all flows by s = y0 - 2025 + lag years)
    vrows = []
    for cs, t, capex, f_usd in cost_sets(irena, occ, fom, K["A"], kmed):
        lab, P, y0 = rc[t]
        s = (y0 - 2025) + LAG[t]
        cfs = cashflows(capex, f_usd, cf[(t, "central")], P, y0, LAG[t], FX, post0)
        gen = 8.76 * cf[(t, "central")]
        r = 0.08
        disc_cod = (1 + r) ** -np.arange(len(cfs))
        disc_25 = (1 + r) ** -(np.arange(len(cfs)) + s)
        rev = np.concatenate([[0], cfs[1:] + f_usd * FX])
        cost = np.concatenate([[capex * FX], np.full(N, f_usd * FX)])
        g = np.concatenate([[0], np.full(N, gen)])
        cov_cod = (rev * disc_cod).sum() / (cost * disc_cod).sum()
        cov_25 = (rev * disc_25).sum() / (cost * disc_25).sum()
        vrows.append(dict(cost_set=cs, technology=t, shift_years=s, coverage_valued_at_COD=cov_cod, coverage_valued_at_2025=cov_25,
                          lcoe_cod=(cost * disc_cod).sum() / (g * disc_cod).sum() / FX, lcoe_2025=(cost * disc_25).sum() / (g * disc_25).sum() / FX))
    pd.DataFrame(vrows).to_csv(C.OUT / "a1_valuation_date_test.csv", index=False)

    # ---- sensitivities at 8% (both currency paths for LBNL sets)
    srows = []
    def add(name, path, cs, t, capex, f_usd, **kw):
        lab, P, y0 = rc[t]
        P = kw.pop("P", P)
        c_ = kw.pop("cf_", cf[(t, "central")])
        lag = kw.pop("lag", LAG[t])
        post = kw.pop("post", post0)
        infl = kw.pop("infl", INFL)
        term = kw.pop("term", TERM)
        cov = coverage(capex, f_usd, c_, 0.08, P, y0, lag, FX, infl, term, post)[0]
        be = breakeven(capex, f_usd, c_, P, y0, lag, FX, post, infl, term)
        srows.append(dict(sensitivity=name, currency_path=path, cost_set=cs, technology=t, coverage_8pct=cov, breakeven_real_rate=be))
    for path in ("A", "B"):
        for cs, t, capex, f_usd in cost_sets(irena, occ, fom, K[path], kmed):
            add("central", path, cs, t, capex, f_usd)
            add("inflation 1%", path, cs, t, capex, f_usd, infl=0.01)
            add("inflation 3%", path, cs, t, capex, f_usd, infl=0.03)
            add("lag 0", path, cs, t, capex, f_usd, lag=0)
            add("lag +2 years", path, cs, t, capex, f_usd, lag=LAG[t] + 2)
            add("contract term 15", path, cs, t, capex, f_usd, term=15)
            add("contract term 25", path, cs, t, capex, f_usd, term=25)
            for k_, v in merch.items():
                add(f"post-contract: {k_}", path, cs, t, capex, f_usd, post=v)
            add("CF low", path, cs, t, capex, f_usd, cf_=cf[(t, "low")])
            add("CF high", path, cs, t, capex, f_usd, cf_=cf[(t, "high")])
            add("CAPEX x construction-finance factor", path, cs, t, capex * cff[t], f_usd)
            if t == "offshore":
                add("REC weight 3.0", path, cs, t, capex, f_usd, P=BASE_SMP + (171229 - BASE_SMP) * 3.0)
                add("bid 85% of ceiling", path, cs, t, capex, f_usd, P=BASE_SMP + (0.85 * 171229 - BASE_SMP) * 2.5)
            if t == "solar":
                add("REC weight 0.8 (utility >3 MW)", path, cs, t, capex, f_usd, P=BASE_SMP + (146920 - BASE_SMP) * 0.8)
                add("low-carbon module preference +16,000", path, cs, t, capex, f_usd, P=146920 + 16000)
            if t == "onshore":
                add("bid 85% of ceiling", path, cs, t, capex, f_usd, P=BASE_SMP + (0.85 * 163846 - BASE_SMP) * 1.2)
    S = pd.DataFrame(srows)
    S.to_csv(C.OUT / "a1_sensitivity.csv", index=False)
    # tornado for Korean-cost cases on the recommended currency path B (+ currency itself)
    tor = []
    for (cs, t), g in S[(S.currency_path == "B") & (S.cost_set != "IRENA")].groupby(["cost_set", "technology"]):
        base = float(g[g.sensitivity == "central"].coverage_8pct.iloc[0])
        a_central = S[(S.currency_path == "A") & (S.cost_set == cs) & (S.technology == t) & (S.sensitivity == "central")].coverage_8pct.iloc[0]
        for _, r_ in g.iterrows():
            if r_.sensitivity != "central":
                tor.append(dict(cost_set=cs, technology=t, sensitivity=r_.sensitivity, base_coverage_pathB=base, coverage=r_.coverage_8pct, delta=r_.coverage_8pct - base))
        tor.append(dict(cost_set=cs, technology=t, sensitivity="currency path A (original)", base_coverage_pathB=base, coverage=a_central, delta=a_central - base))
    T = pd.DataFrame(tor)
    T["abs_delta"] = T.delta.abs()
    T.sort_values(["technology", "cost_set", "abs_delta"], ascending=[True, True, False]).to_csv(C.OUT / "a1_tornado.csv", index=False)

    # ---- reconciliation against the ORIGINAL outputs (read-only)
    ol = pd.read_csv(C.ORIG / "lcoe_results.csv")
    ol = ol[(ol.cf_case == "central") & (ol.life_case == "asset life 30 yr")]
    oc = pd.read_csv(C.ORIG / "revenue_coverage.csv")
    ob = pd.read_csv(C.ORIG / "breakeven_rate.csv")
    om = float(pd.read_csv(C.ORIG / "merchant_reference.csv").value_krw_per_mwh_2025.iloc[0])
    NAME = {"solar": "Solar PV", "onshore": "Onshore wind", "offshore": "Offshore wind"}
    CASE = {"solar": "SOL-AWARD-W1.0", "onshore": "ONS-CEIL-UB", "offshore": "OFF-CEIL-UB"}
    rec = []
    def R(metric, orig, a, b, unit, note=""):
        rec.append(dict(metric=metric, unit=unit, original=orig, recalculated_same_method=a, difference=a - orig if orig == orig else np.nan,
                        recalculated_corrected_currency=b, note=note))
    for t in TECHS:
        for cs in ("IRENA", "LBNL-Korea", "Korean-median"):
            if cs == "Korean-median" and t != "offshore":
                continue
            for r in RATES:
                o = float(ol[(ol.technology == NAME[t]) & (ol.cost_set_short == cs) & (ol.real_discount_rate.round(4) == r)].lcoe_usd_per_mwh_2025.iloc[0])
                a = float(L[(L.currency_path == "A") & (L.cost_set == cs) & (L.technology == t) & (L.rate == r)].lcoe_usd_mwh.iloc[0])
                b = float(L[(L.currency_path == "B") & (L.cost_set == cs) & (L.technology == t) & (L.rate == r)].lcoe_usd_mwh.iloc[0])
                R(f"LCOE {NAME[t]} {cs} {int(r*100)}%", o, a, b, "USD/MWh")
            o = float(oc[(oc.revenue_case == CASE[t]) & (oc.cost_set_short == cs) & (oc.rate_label == "8% real")].revenue_coverage_ratio.iloc[0])
            ca = CV[(CV.currency_path == "A") & (CV.cost_set == cs) & (CV.technology == t) & (CV.rate == 0.08)].iloc[0]
            cb = CV[(CV.currency_path == "B") & (CV.cost_set == cs) & (CV.technology == t) & (CV.rate == 0.08)].iloc[0]
            R(f"Coverage {NAME[t]} {cs} 8%", o, ca.coverage, cb.coverage, "ratio")
            ob_ = ob[(ob.revenue_case == CASE[t]) & (ob.cost_set_short == cs) & ob.post_contract_merchant.str.startswith("central")].breakeven_real_rate
            R(f"Break-even real rate {NAME[t]} {cs}", float(ob_.iloc[0]) * 100, ca.breakeven_real_rate * 100, cb.breakeven_real_rate * 100, "%")
        lv = CV[(CV.currency_path == "A") & (CV.cost_set == "IRENA") & (CV.technology == t) & (CV.rate == 0.08)].iloc[0]
        o = float(oc[(oc.revenue_case == CASE[t]) & (oc.cost_set_short == "IRENA") & (oc.rate_label == "8% real")].levelised_real_revenue_krw_per_mwh_2025.iloc[0])
        R(f"Levelised real revenue {NAME[t]} 8%", o / FX, lv.levelised_revenue_usd, lv.levelised_revenue_usd, "USD/MWh", "revenue does not depend on the currency path")
        R(f"Contract price {NAME[t]}", float(oc[oc.revenue_case == CASE[t]].contract_price_nominal_krw_per_mwh.iloc[0]), rc[t][1], rc[t][1], "KRW/MWh nominal")
    R("Post-contract merchant price (real 2025)", om, post0, post0, "KRW/MWh")
    R("Korean offshore median CAPEX", 4550.225902782783, kmed, kmed, "USD/kW")
    REC = pd.DataFrame(rec)
    REC["assessment"] = np.where(REC.difference.abs().fillna(0) < 0.051, "reproduced", "DIFFERS")
    REC.to_csv(C.OUT / "a1_reconciliation.csv", index=False)

    pd.set_option("display.width", 220)
    print(paths.to_string(index=False))
    print(REC.round(3).to_string(index=False))
    print(IR.round(5).to_string(index=False))
    print(f"\nmerchant: { {k: round(v) for k, v in merch.items()} }")
    return 0 if (REC.assessment == "reproduced").all() else 1


if __name__ == "__main__":
    sys.exit(main())
