#!/usr/bin/env python
"""Economic Feasibility Phase Three (A1): LCOE, minimum required revenue and a real/nominal-consistent revenue model.

Read-only inputs: Phase One/Two outputs, the annual-LP capacity factors, data/economics/phase3/lcoe_inputs.csv.
Nothing in phase1_investment/, phase2_financing_delivery/, phase5_integrated_uncertainty/ or the LP is modified.

Conventions (all documented in appendix_C_economic_methods.md):
- Costs are constant (real) 2025 USD; discount rates are REAL. KRW values use the OECD 2025 average FX (Phase One).
- LCOE_i = (CAPEX_i * CRF(r, N_i) + FOM_i) / (8.76 * CF_i) + VOM_i   [USD/MWh; CAPEX USD/kW, FOM USD/kW-yr, 8.76 MWh per kW-yr at CF=1]
- Three durations are kept distinct: N = economic asset life (cost recovery over the life, 30 yr);
  T = revenue-contract term (20 yr, used only to split revenue into a contract segment and a post-contract segment);
  a separate "recovery period" sensitivity (N_rec < N) is reported only as a stress test of financing tenor.
- Revenue from a flat NOMINAL contract price P (KRW/MWh, price-year Y0) is converted to real 2025 KRW with an inflation
  path i, eroding from Y0 through the price lag L before COD and over the contract.  Post-contract years are valued at a
  constant real merchant price S (central: deflated mainland SMP 2018-2025; stress: zero).
- Coverage ratio = levelised real revenue / LCOE = PV(revenue) / PV(cost) at the same real rate.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import brentq

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts/economics"))
import phase2_financing as P2  # noqa: E402  (reuse crf, FX_2025, LBNL_REAL, smp_annual)

IN = REPO / "data/economics/phase3"
RAW = REPO / "data/economics/raw"
OUT = REPO / "results/section3_5_economic_feasibility/phase3_revenue_lcoe_delivery"
TECHS = ["solar", "onshore", "offshore"]
NAME = {"solar": "Solar PV", "onshore": "Onshore wind", "offshore": "Offshore wind"}
RATES = {"5% real": 0.05, "8% real": 0.08, "11% real": 0.11, "LBNL 2.45% real (reference)": P2.LBNL_REAL}
MAIN_RATES = ["5% real", "8% real", "11% real"]
crf = P2.crf
FX_2025 = P2.FX_2025


# ---------------------------------------------------------------- inputs
def inputs() -> pd.DataFrame:
    return pd.read_csv(IN / "lcoe_inputs.csv")


def val(I: pd.DataFrame, parameter: str, tech: str) -> float:
    s = I[(I.parameter == parameter) & (I.technology == tech)]
    if len(s) != 1:
        raise KeyError(f"{parameter}/{tech}: {len(s)} rows")
    return float(s.value.iloc[0])


def us_cpi_annual() -> dict:
    """BLS CPI-U (CPIAUCNS) annual means from FRED monthly data; 2025 = mean of the 11 published months (Oct 2025 not published)."""
    m = pd.read_csv(RAW / "phase3/fred_cpiaucns_monthly.csv")
    m["year"] = m.observation_date.str[:4].astype(int)
    m["v"] = pd.to_numeric(m.CPIAUCNS, errors="coerce")
    g = m.dropna().groupby("year").v.agg(["mean", "count"])
    return {int(y): (float(r["mean"]), int(r["count"])) for y, r in g.iterrows()}


def kr_cpi_annual() -> dict:
    d = pd.read_csv(RAW / "oecd_cpi_kor_annual.csv")
    return {int(r.TIME_PERIOD): float(r.OBS_VALUE) for r in d.itertuples()}


def usd2023_to_2025() -> float:
    """US CPI-U 2023 -> 2025. CROSS-CHECK ONLY since the 2026-11 correction: NOT applied to LBNL costs (see lbnl_conversion)."""
    u = us_cpi_annual()
    return u[2025][0] / u[2023][0]


def lbnl_conversion(I: pd.DataFrame | None = None) -> dict:
    """Correction 2026-11 (audit d8b816b). LBNL (Moon et al. 2025) built its OCC/FOM from Korean-won data and expressed them
    in 2023 USD at its stated rate (sec. 3.4.10). Consistent re-expression in real 2025 money:
        2023 USD x LBNL rate -> 2023 KRW;  x Korea CPI(2025)/CPI(2023) -> 2025 KRW;  / OECD 2025 FX -> 2025 USD.
    US inflation is not applied and the 2025 exchange rate is applied exactly once."""
    I = inputs() if I is None else I
    k = kr_cpi_annual()
    fx_lbnl = val(I, "lbnl_fx_krw_per_usd", "all")
    y = int(val(I, "lbnl_price_year", "all"))
    cpi = k[2025] / k[y]
    krw_2025_per_usd = fx_lbnl * cpi
    return {"lbnl_fx_krw_per_usd": fx_lbnl, "price_year": y, "kr_cpi_price_year": k[y], "kr_cpi_2025": k[2025], "kr_cpi_factor": cpi,
            "krw2025_per_lbnl_usd": krw_2025_per_usd, "fx_2025": FX_2025, "factor_usd2025_per_lbnl_usd": krw_2025_per_usd / FX_2025}


def fx_cpi_table() -> pd.DataFrame:
    u, k = us_cpi_annual(), kr_cpi_annual()
    lc = lbnl_conversion()
    rows = [
        ("FX KRW per USD, 2025 annual average", FX_2025, "OECD National Accounts Table 4 (archived Phase One)", "data/economics/raw/oecd_table4_kor_exchange_rates.csv", "used for every USD->KRW conversion (2025 money)"),
        ("US CPI-U 2023 annual mean", u[2023][0], f"BLS CPI-U NSA via FRED CPIAUCNS ({u[2023][1]} months)", "data/economics/raw/phase3/fred_cpiaucns_monthly.csv", ""),
        ("US CPI-U 2025 annual mean", u[2025][0], f"BLS CPI-U NSA via FRED CPIAUCNS ({u[2025][1]} months; Oct 2025 not published)", "data/economics/raw/phase3/fred_cpiaucns_monthly.csv", "OECD US CPI ends 2024"),
        ("US CPI factor 2023 USD -> 2025 USD", usd2023_to_2025(), "derived", "", "cross-check only; NOT applied to LBNL costs since the 2026-11 correction"),
        ("LBNL exchange rate KRW per USD (2019-23 avg)", lc["lbnl_fx_krw_per_usd"], "Moon et al. (2025) sec. 3.4.10", "data/economics/phase3/lcoe_inputs.csv", "recovers 2023 KRW from LBNL 2023 USD"),
        ("Korea CPI 2023 (2015=100)", lc["kr_cpi_price_year"], "OECD (archived Phase One)", "data/economics/raw/oecd_cpi_kor_annual.csv", ""),
        ("Korea CPI factor 2023 -> 2025", lc["kr_cpi_factor"], "derived", "", ""),
        ("LBNL 2023 USD -> 2025 KRW", lc["krw2025_per_lbnl_usd"], "derived: LBNL rate x Korea CPI factor", "", ""),
        ("LBNL 2023 USD -> 2025 USD (applied to LBNL OCC and FOM)", lc["factor_usd2025_per_lbnl_usd"], "derived: / OECD 2025 FX", "", "correction 2026-11 (audit d8b816b)"),
        ("US CPI factor 2023 -> 2024 (FRED)", u[2024][0] / u[2023][0], "derived", "", "cross-check"),
        ("US CPI factor 2023 -> 2024 (OECD)", 132.3487 / 128.5569, "OECD (archived Phase One)", "data/economics/raw/oecd_cpi_usa_annual.csv", "cross-check: must equal FRED factor to 4 d.p."),
        ("Korea CPI 2025 (2015=100)", k[2025], "OECD (archived Phase One)", "data/economics/raw/oecd_cpi_kor_annual.csv", "deflator for SMP history"),
    ]
    return pd.DataFrame(rows, columns=["item", "value", "source", "local_file", "note"])


# ---------------------------------------------------------------- cost sets
def cost_sets(I: pd.DataFrame) -> list[dict]:
    """Each set: CAPEX (2025 USD/kW), FOM (2025 USD/kW-yr), VOM (USD/MWh). FOM is LBNL Korea for every set (labelled).
    LBNL values are converted with lbnl_conversion() (Korean-won basis; correction 2026-11), so the FOM of EVERY set changes."""
    k = lbnl_conversion(I)["factor_usd2025_per_lbnl_usd"]
    fom = {t: val(I, "fom_LBNL_Korea", t) * k for t in TECHS}
    vom = {t: val(I, "vom", t) for t in TECHS}
    sets = []
    for t in TECHS:
        sets.append(dict(cost_set="IRENA 2025 global CAPEX + LBNL Korea FOM", short="IRENA", tech=t, capex=val(I, "capex_IRENA2025", t), fom=fom[t], vom=vom[t], cff=1.0,
                         basis="international CAPEX benchmark (labelled); Korea-specific FOM"))
        sets.append(dict(cost_set="LBNL Korea OCC + LBNL Korea FOM", short="LBNL-Korea", tech=t, capex=val(I, "capex_LBNL_Korea_OCC", t) * k, fom=fom[t], vom=vom[t], cff=1.0,
                         basis="Korea-specific (Moon et al. 2025): 2023 USD -> 2023 KRW at 1,218.36 -> 2025 KRW by Korea CPI -> 2025 USD"))
        sets.append(dict(cost_set="LBNL Korea OCC x construction-finance factor (sensitivity)", short="LBNL-Korea+CFF", tech=t,
                         capex=val(I, "capex_LBNL_Korea_OCC", t) * k * val(I, "construction_finance_factor", t), fom=fom[t], vom=vom[t],
                         cff=val(I, "construction_finance_factor", t), basis="adds interest during construction; not in base case"))
    sets.append(dict(cost_set="Korean offshore project median CAPEX + LBNL Korea FOM", short="Korean-median", tech="offshore",
                     capex=val(I, "capex_Korean_offshore_median", "offshore"), fom=fom["offshore"], vom=vom["offshore"], cff=1.0,
                     basis="Phase One Korean benchmark (n = 5, mixed scopes)"))
    return sets


def cf(I, t, case="central") -> float:
    return val(I, f"cf_{case}", t)


def lcoe(capex: float, fom: float, vom: float, cf_: float, r: float, n: int) -> float:
    """USD/MWh (real). capex USD/kW, fom USD/kW-yr, vom USD/MWh."""
    return (capex * crf(r, n) + fom) / (8.76 * cf_) + vom


# ---------------------------------------------------------------- revenue model (real 2025 KRW, per kW)
def pv_factors(r: float, n: int) -> np.ndarray:
    return 1.0 / (1.0 + r) ** np.arange(1, n + 1)


def merchant_real_smp() -> float:
    """Mean of 2018-2025 mainland SMP (KPX EPSIS) deflated to 2025 KRW with Korean CPI, KRW/MWh."""
    a = P2.smp_annual()
    k = kr_cpi_annual()
    a = a[(a.year >= 2018) & (a.year <= 2025)]
    real = [r.smp_mainland_mean_krw_per_kwh * 1000 * k[2025] / k[int(r.year)] for r in a.itertuples()]
    return float(np.mean(real))


def levelised_revenue(P_nom: float, y0: int, lag: int, infl: float, r: float, n: int, term: int, merchant_real: float) -> float:
    """Levelised REAL (2025 KRW/MWh) revenue of a flat nominal price P_nom fixed in year y0, paid for `term` years from COD = y0+lag,
    then a constant real merchant price to the end of the asset life n. Weighted by discounted generation (generation constant)."""
    d = pv_factors(r, n)
    t = np.arange(1, n + 1)
    real_contract = P_nom / (1 + infl) ** ((y0 - 2025) + lag + (t - 1))
    rev = np.where(t <= term, real_contract, merchant_real)
    return float((rev * d).sum() / d.sum())


def required_flat_nominal_price(lcoe_krw: float, y0: int, lag: int, infl: float, r: float, n: int, term: int, merchant_real: float) -> float:
    """Flat nominal contract price (KRW/MWh in y0 money) at which levelised real revenue equals the LCOE."""
    d = pv_factors(r, n)
    t = np.arange(1, n + 1)
    contract_w = np.where(t <= term, d / (1 + infl) ** ((y0 - 2025) + lag + (t - 1)), 0.0)
    post = np.where(t > term, d * merchant_real, 0.0)
    return float((lcoe_krw * d.sum() - post.sum()) / contract_w.sum())


def breakeven_rate(P_nom, y0, lag, infl, n, term, merchant_real, capex, fom, vom, cf_, lo=1e-6, hi=0.30):
    """Real discount rate at which levelised revenue = LCOE. Returns (rate, flag)."""
    f = lambda r: levelised_revenue(P_nom, y0, lag, infl, r, n, term, merchant_real) - lcoe(capex, fom, vom, cf_, r, n) * FX_2025
    a, b = f(lo), f(hi)
    if a < 0:
        return np.nan, "revenue below cost even at ~0% real"
    if b > 0:
        return np.nan, f"revenue covers cost at every rate up to {hi:.0%}"
    return brentq(f, lo, hi, xtol=1e-8), "solved"


# ---------------------------------------------------------------- outputs
def lcoe_table(I) -> pd.DataFrame:
    rows = []
    for s in cost_sets(I):
        t = s["tech"]
        lives = [("asset life 30 yr", int(val(I, "asset_life", t)))] + ([("offshore asset life 25 yr (sensitivity)", 25)] if t == "offshore" else [])
        for case in ("low", "central", "high"):
            c = cf(I, t, case)
            for life_lab, n in lives:
                for rl, r in RATES.items():
                    cap = s["capex"] * crf(r, n) / (8.76 * c)
                    om = s["fom"] / (8.76 * c)
                    L = cap + om + s["vom"]
                    rows.append({"technology": NAME[t], "cost_set": s["cost_set"], "cost_set_short": s["short"], "cost_basis": s["basis"],
                                 "capex_usd_per_kw_2025": s["capex"], "fom_usd_per_kw_yr_2025": s["fom"], "vom_usd_per_mwh": s["vom"],
                                 "cf_case": case, "capacity_factor": c, "life_case": life_lab, "asset_life_years": n, "rate_label": rl, "real_discount_rate": r,
                                 "crf": crf(r, n), "capital_usd_per_mwh": cap, "fom_usd_per_mwh": om, "lcoe_usd_per_mwh_2025": L,
                                 "lcoe_krw_per_mwh_2025": L * FX_2025, "units": "real 2025 USD/MWh; KRW at 1,422.44 KRW/USD"})
    return pd.DataFrame(rows)


def recovery_period_stress(I) -> pd.DataFrame:
    """Financing-tenor stress: capital recovered over N_rec < asset life (e.g. 20-yr debt tenor). NOT an LCOE (asset life stays 30 yr)."""
    rows = []
    for s in cost_sets(I):
        if s["short"] not in ("IRENA", "Korean-median", "LBNL-Korea"):
            continue
        t = s["tech"]
        c = cf(I, t)
        for n_rec in (30, 20):
            for rl in MAIN_RATES:
                r = RATES[rl]
                rows.append({"technology": NAME[t], "cost_set": s["cost_set"], "recovery_period_years": n_rec, "asset_life_years": 30, "rate_label": rl,
                             "required_revenue_usd_per_mwh": lcoe(s["capex"], s["fom"], s["vom"], c, r, n_rec),
                             "required_revenue_krw_per_mwh": lcoe(s["capex"], s["fom"], s["vom"], c, r, n_rec) * FX_2025,
                             "note": "financing-tenor stress (capital recovered within N_rec); asset life is unchanged"})
    return pd.DataFrame(rows)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    I = inputs()
    fx = fx_cpi_table()
    fx.to_csv(OUT / "fx_cpi_used.csv", index=False)
    L = lcoe_table(I)
    L.to_csv(OUT / "lcoe_results.csv", index=False)
    core = L[(L.cf_case == "central") & (L.life_case == "asset life 30 yr")]
    req = core.pivot_table(index=["technology", "cost_set"], columns="rate_label", values="lcoe_krw_per_mwh_2025").reset_index()
    req.columns.name = None
    req.to_csv(OUT / "required_revenue.csv", index=False)
    recovery_period_stress(I).to_csv(OUT / "recovery_period_stress.csv", index=False)
    with open(OUT / "merchant_reference.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["item", "value_krw_per_mwh_2025", "basis"])
        w.writerow(["mainland SMP mean 2018-2025, real 2025 KRW", merchant_real_smp(), "KPX EPSIS 040201 monthly means (archived), deflated by OECD Korea CPI"])
    print(core[core.rate_label.isin(MAIN_RATES)][["technology", "cost_set_short", "rate_label", "lcoe_usd_per_mwh_2025", "lcoe_krw_per_mwh_2025"]].round(1).to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
