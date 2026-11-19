"""Shared, independent helpers for the economic audit. Reads RAW inputs and archived source text only.
No code from scripts/economics/ is imported.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

AUD = Path(__file__).resolve().parents[1]
REPO = AUD.parents[1]
RAW = REPO / "data/economics/raw"
TXT = AUD / "sources/text"
OUT = AUD / "outputs"
ORIG = REPO / "results/section3_5_economic_feasibility/phase3_revenue_lcoe_delivery"   # read-only, for comparison only


def text(name: str) -> str:
    return (TXT / f"{name}.txt").read_text(encoding="utf-8", errors="replace")


def require(src: str, needle: str, label: str) -> str:
    """Assert that a quoted figure literally appears in the archived source text."""
    flat = re.sub(r"\s+", " ", src)
    if needle not in flat:
        raise AssertionError(f"source check failed for {label}: '{needle}' not found")
    return needle


# ---------------------------------------------------------------- price indices and FX (raw OECD / FRED files)
def kr_cpi() -> dict[int, float]:
    d = pd.read_csv(RAW / "oecd_cpi_kor_annual.csv")
    return {int(y): float(v) for y, v in zip(d.TIME_PERIOD, d.OBS_VALUE)}


def fx_avg() -> dict[int, float]:
    d = pd.read_csv(RAW / "oecd_table4_kor_exchange_rates.csv")
    d = d[d.TRANSACTION == "EXC_A"]
    return {int(y): float(v) for y, v in zip(d.TIME_PERIOD, d.OBS_VALUE)}


def us_cpi() -> dict[int, tuple[float, int]]:
    m = pd.read_csv(RAW / "phase3/fred_cpiaucns_monthly.csv")
    m["v"] = pd.to_numeric(m.CPIAUCNS, errors="coerce")
    m["y"] = m.observation_date.str[:4].astype(int)
    g = m.dropna().groupby("y").v.agg(["mean", "count"])
    return {int(y): (float(r["mean"]), int(r["count"])) for y, r in g.iterrows()}


def smp_monthly_mainland() -> pd.DataFrame:
    """Parse KPX EPSIS menu 040201 (archived HTML): c1 = mainland SMP, KRW/kWh, by month."""
    h = (RAW / "epsis_040201_smp_monthly.html").read_text(encoding="utf-8", errors="replace")
    rows = re.findall(r'c1 = textFormmat\("([\d.]+)".*?gridData\.push\(\{"Period":"(\d{4})/(\d{2})"', h, flags=re.S)
    d = pd.DataFrame(rows, columns=["c1", "year", "month"]).astype({"c1": float, "year": int, "month": int})
    return d.drop_duplicates(["year", "month"])


# ---------------------------------------------------------------- finance
def crf(r: float, n: int) -> float:
    return r * (1 + r) ** n / ((1 + r) ** n - 1)


def lcoe_annuity(capex, fom, cf, r, n, vom=0.0):
    """USD/MWh. capex USD/kW at COD (t=0); fom USD/kW-yr end of years 1..n; generation 8.76*cf MWh/kW-yr."""
    return (capex * crf(r, n) + fom) / (8.76 * cf) + vom


def lcoe_cashflow(capex, fom, cf, r, n, vom=0.0):
    """Same quantity from explicit discounted cash flows: PV(costs) / PV(generation)."""
    t = np.arange(1, n + 1)
    d = (1 + r) ** -t
    gen = 8.76 * cf
    return (capex + (fom * d).sum() + (vom * gen * d).sum()) / (gen * d).sum()


def real_price_path(P_nom, y0, lag, infl, n, term, post_real):
    """Real 2025 KRW/MWh in operating years t = 1..n. Flat nominal price fixed in y0; COD = y0 + lag."""
    t = np.arange(1, n + 1)
    contract = P_nom / (1 + infl) ** ((y0 - 2025) + lag + (t - 1))
    return np.where(t <= term, contract, post_real)


def levelised_revenue(path, r):
    t = np.arange(1, len(path) + 1)
    d = (1 + r) ** -t
    return float((path * d).sum() / d.sum())


def npv(rate, cashflows):
    t = np.arange(len(cashflows))
    return float((np.asarray(cashflows) / (1 + rate) ** t).sum())


def irr(cashflows, lo=-0.5, hi=1.0):
    from scipy.optimize import brentq
    f = lambda x: npv(x, cashflows)
    if f(lo) * f(hi) > 0:
        return np.nan
    return brentq(f, lo, hi, xtol=1e-12)
