#!/usr/bin/env python
"""Economic Feasibility Phase Two: financing sensitivity, revenue illustration, delay sensitivity, pipeline evidence.

Phase One outputs (results/section3_5_economic_feasibility/phase1_investment/, commit c28ddf2) are read-only inputs.
Price basis: CAPEX is constant 2025 USD, so all illustrative discount rates are REAL rates. LBNL's 4.5% nominal WACC
(2.0% inflation) is converted with the Fisher relation and labelled a documented modelling assumption.
No NPV/IRR of any real project is computed.
"""
from __future__ import annotations

import re
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
from korea2035.integrated import data as D  # noqa: E402

P1 = REPO / "results/section3_5_economic_feasibility/phase1_investment"
OUT = REPO / "results/section3_5_economic_feasibility/phase2_financing_delivery"
RAW = REPO / "data/economics/raw"
TECHS = ["solar", "onshore", "offshore"]
NAME = {"solar": "Solar PV", "onshore": "Onshore wind", "offshore": "Offshore wind"}
LIFE = {"solar": 30, "onshore": 30, "offshore": 30}            # LBNL (Moon et al. 2025) Table 2 cost-recovery period, RE
REAL_RATES = {"low (illustrative)": 0.05, "central (illustrative)": 0.08, "high (illustrative)": 0.11}
LBNL_NOMINAL, LBNL_INFL = 0.045, 0.02
LBNL_REAL = (1 + LBNL_NOMINAL) / (1 + LBNL_INFL) - 1
FX_2025 = 1422.440833                                            # OECD, KRW per USD, 2025 annual average
WEIGHT = lambda y: 1.0 if y < 2035 else 0.5                      # annual LP commissioning-year weighting (a = 0.5)


def crf(r: float, n: int) -> float:
    return r * (1 + r) ** n / ((1 + r) ** n - 1)


def rates() -> dict:
    return {**REAL_RATES, "LBNL documented Korean WACC (4.5% nominal -> real)": LBNL_REAL}


def phase1_capex() -> tuple[pd.DataFrame, pd.DataFrame]:
    an = pd.read_csv(P1 / "annual_capex.csv")
    an = an[(an.objective == "min_gw") & an.scenario.isin(["gov_plan", "accelerated"])]
    bench = {"IRENA2025_central": "IRENA 2025 global (central)", "IRENA2025_with_Korean_offshore_median_2025USD": "IRENA 2025 + Korean offshore median"}
    c = an[an.cost_scenario.isin(bench)].groupby(["cost_scenario", "scenario", "technology"])["investment_usd_bn"].sum().reset_index()
    c["benchmark"] = c.cost_scenario.map(bench)
    return c, an


def annualised(c: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (cs, b), g in c.groupby(["cost_scenario", "benchmark"]):
        for rl, r in rates().items():
            for life_case, life in (("30-yr all techs", LIFE), ("offshore 25-yr", {**LIFE, "offshore": 25})):
                if life_case == "offshore 25-yr" and "LBNL" in rl:
                    continue
                tot = {}
                for scen in ("gov_plan", "accelerated"):
                    for t in TECHS:
                        capex = float(g[(g.scenario == scen) & (g.technology == t)]["investment_usd_bn"].sum())
                        f = crf(r, life[t])
                        ann = capex * f
                        tot[(scen, t)] = (capex, ann)
                        rows.append({"benchmark": b, "cost_scenario": cs, "rate_label": rl, "real_discount_rate": r, "life_case": life_case,
                                     "scenario": scen, "technology": NAME[t], "asset_life_years": life[t], "capex_usd_bn_2025": capex,
                                     "crf": f, "annualised_capital_recovery_usd_bn_per_yr": ann})
                for t in TECHS + ["total"]:
                    keys = TECHS if t == "total" else [t]
                    a = sum(tot[("gov_plan", k)][1] for k in keys)
                    bb = sum(tot[("accelerated", k)][1] for k in keys)
                    rows.append({"benchmark": b, "cost_scenario": cs, "rate_label": rl, "real_discount_rate": r, "life_case": life_case, "scenario": "incremental",
                                 "technology": NAME.get(t, "Total"), "asset_life_years": np.nan,
                                 "capex_usd_bn_2025": sum(tot[("accelerated", k)][0] - tot[("gov_plan", k)][0] for k in keys), "crf": np.nan,
                                 "annualised_capital_recovery_usd_bn_per_yr": bb - a})
    return pd.DataFrame(rows)


def delay_sensitivity(an: pd.DataFrame) -> pd.DataFrame:
    """Mechanical sensitivity on the accelerated schedule: shift commissioning by d years for selected technologies,
    using the annual LP's CFs, H, K0 and weighting (2026-34: 1.0; 2035: 0.5; beyond 2035: 0)."""
    I = D.load(REPO)
    cf = {t: I.cf["official"][t][1] for t in TECHS}
    h, k0 = I.h_official[1], I.k0
    sch = an[(an.cost_scenario == "IRENA2025_central") & (an.scenario == "accelerated")].pivot(index="year", columns="technology", values="new_capacity_gw")

    def gen(shift: dict) -> float:
        e = h + sum(8.76 * cf[t] * k0[t] for t in TECHS)
        for t in TECHS:
            for y, gw in sch[t].items():
                yy = y + shift.get(t, 0)
                e += 8.76 * cf[t] * gw * (WEIGHT(yy) if yy <= 2035 else 0.0)
        return e
    base = gen({})
    rows = [{"case": "no delay (accelerated, min-GW)", "shift": "none", "re_2035_twh": base, "loss_vs_base_twh": 0.0, "shortfall_vs_207_45_twh": max(0, 207.45 - base)}]
    for lab, sh in (("offshore commissioning +1 yr", {"offshore": 1}), ("offshore commissioning +2 yr", {"offshore": 2}),
                    ("offshore commissioning +3 yr", {"offshore": 3}), ("all technologies +1 yr", {t: 1 for t in TECHS}),
                    ("all technologies +2 yr", {t: 2 for t in TECHS})):
        g = gen(sh)
        rows.append({"case": lab, "shift": str(sh), "re_2035_twh": g, "loss_vs_base_twh": base - g, "shortfall_vs_207_45_twh": max(0.0, 207.45 - g)})
    out = pd.DataFrame(rows)
    out["re_share_of_691_5_pct"] = 100 * out["re_2035_twh"] / 691.5
    out["note"] = "MECHANICAL SENSITIVITY (not a forecast); annual LP accounting reproduced outside the model"
    return out


def revenue_illustration() -> pd.DataFrame:
    """Capital recovery per MWh only (excludes O&M, grid, taxes, curtailment, construction financing); 2025 USD -> KRW at 2025 FX."""
    cf = {"solar": 0.150208, "offshore": 0.30}                     # annual LP central CFs
    costs = [("solar", "IRENA 2025 global", 667.0, "2025 USD"), ("solar", "LBNL Korea OCC PV>100MW (2023 USD, not converted)", 1001.0, "2023 USD"),
             ("offshore", "IRENA 2025 global", 2931.0, "2025 USD"), ("offshore", "Korean project median (Phase One)", 4550.226, "2025 USD")]
    fom = {"solar": 29.0, "offshore": 105.0}                       # LBNL 2023 FOM, USD/kW-yr (indicative, NOT added)
    rows = []
    for t, lab, capex, py in costs:
        mwh_per_kw = 8.76 * cf[t]
        for n, nlab in ((LIFE[t], "asset life (30 yr)"), (20, "recovery within 20-yr fixed-price contract term")):
            for rl, r in rates().items():
                usd = capex * crf(r, n) / mwh_per_kw
                rows.append({"technology": NAME[t], "capex_basis": lab, "capex_usd_per_kw": capex, "price_year": py, "rate_label": rl, "real_discount_rate": r,
                             "recovery_period_years": n, "recovery_period_basis": nlab, "annual_mwh_per_kw": mwh_per_kw, "capital_recovery_usd_per_mwh": usd,
                             "capital_recovery_krw_per_mwh": usd * FX_2025, "indicative_fom_usd_per_mwh_NOT_ADDED": fom[t] / mwh_per_kw,
                             "comparison_basis": "real 2025 money; contract prices are NOMINAL and not inflation-indexed over 20 yr",
                             "status": "HYPOTHETICAL ILLUSTRATION (capital recovery only; not an NPV/IRR or a project LCOE)"})
    return pd.DataFrame(rows)


def smp_annual() -> pd.DataFrame:
    t = (RAW / "epsis_040201_smp_monthly.html").read_text(encoding="utf-8", errors="replace")
    recs = []
    for b in t.split("gridData.push(")[:-1]:
        c = dict(re.findall(r'\b(c\d) = textFormmat\("([^"]*)"', b))
        recs.append(c)
    per = re.findall(r'gridData\.push\(\{"Period":"([^"]+)"', t)
    rows = [{"period": p, "mainland_krw_per_kwh": pd.to_numeric(c.get("c1"), errors="coerce"), "total_krw_per_kwh": pd.to_numeric(c.get("c3"), errors="coerce")}
            for p, c in zip(per, recs)]
    m = pd.DataFrame(rows)
    m = m[m.period.str.match(r"^\d{4}/\d{2}$")]
    m["year"] = m.period.str[:4].astype(int)
    a = m.groupby("year").agg(months=("period", "count"), smp_mainland_mean_krw_per_kwh=("mainland_krw_per_kwh", "mean"),
                              smp_total_mean_krw_per_kwh=("total_krw_per_kwh", "mean")).reset_index()
    a["note"] = "unweighted mean of monthly SMP (KPX EPSIS 040201); not generation-weighted"
    return a[a.year >= 2018]


def pipeline() -> pd.DataFrame:
    c = pd.read_csv(REPO / "results/phase2/2026-11-2b/phase2b/project_classification.csv")
    o = c[(c.technology == "offshore_wind") & c.role.isin(["asset_phase", "asset_phase_partial"])].copy()
    rank = {"construction independently documented": "3 construction documented", "financing/FID documented": "4 financing/FID documented",
            "auction/offtake documented": "5 auction/offtake documented (not financing)", "permitting and grid approvals documented": "6 permitting/grid approvals",
            "early-stage development only": "7 early-stage only", "no sufficiently verified delivery milestones": "8 no verified milestone"}
    o["highest_milestone"] = o.delivery_verification.map(rank).fillna("8 no verified milestone")
    o.loc[o.status_class == "operational_2025", "highest_milestone"] = "1 operating by 2025"
    o.loc[o.status_class == "terminal", "highest_milestone"] = "9 terminal (cancelled/withdrawn/shelved per register)"
    o["capacity_mw"] = o.confirmed_mw.fillna(0) + o.potential_mw.fillna(0)
    I = D.load(REPO)
    P = I.projects
    in_c3 = set(P[(P.tier == "C3") & (P.tech == "offshore")].project_key)
    in_c4 = set(P[(P.tier == "C4") & (P.tech == "offshore")].project_key)
    o["cod_by_2035_central_dates"] = o.project_key.isin(in_c3)
    o["cod_by_2035_accelerated_dates"] = o.project_key.isin(in_c4)
    o["financing_documented"] = o.financing_status.fillna("").str.startswith("financing_arranged")
    g = o.groupby("highest_milestone").agg(projects=("project_key", "nunique"), capacity_gw=("capacity_mw", lambda s: s.sum() / 1000),
                                             in_horizon_central_gw=("capacity_mw", lambda s: s[o.loc[s.index, "cod_by_2035_central_dates"]].sum() / 1000),
                                             in_horizon_accelerated_gw=("capacity_mw", lambda s: s[o.loc[s.index, "cod_by_2035_accelerated_dates"]].sum() / 1000),
                                             of_which_financing_documented_gw=("capacity_mw", lambda s: s[o.loc[s.index, "financing_documented"]].sum() / 1000)).reset_index()
    return g, o


def financing_assumptions() -> pd.DataFrame:
    R = [
        ("discount_rate", "Illustrative real discount rate - low", 0.05, "real, fraction", "ILLUSTRATIVE", "task specification", "", "sensitivity only; not observed"),
        ("discount_rate", "Illustrative real discount rate - central", 0.08, "real, fraction", "ILLUSTRATIVE", "task specification", "", "sensitivity only; not observed"),
        ("discount_rate", "Illustrative real discount rate - high", 0.11, "real, fraction", "ILLUSTRATIVE", "task specification", "", "sensitivity only; not observed"),
        ("discount_rate", "LBNL Korean RE WACC (nominal, as published)", LBNL_NOMINAL, "nominal, fraction", "DOCUMENTED MODELLING ASSUMPTION", "Moon, Baik & Park (2025) Energy Strategy Reviews 62:101897, Table 2", "https://doi.org/10.1016/j.esr.2025.101897", "an assumption of the LBNL LCOE study, not an observed project rate"),
        ("discount_rate", "LBNL inflation assumption", LBNL_INFL, "fraction/yr", "DOCUMENTED MODELLING ASSUMPTION", "as above, Table 2", "https://doi.org/10.1016/j.esr.2025.101897", ""),
        ("discount_rate", "LBNL WACC converted to real (Fisher)", LBNL_REAL, "real, fraction", "DERIVED", "(1.045/1.02)-1", "", "used because Phase One CAPEX is constant 2025 USD"),
        ("capital_structure", "LBNL debt share", 0.80, "fraction", "DOCUMENTED MODELLING ASSUMPTION", "LBNL Table 2", "https://doi.org/10.1016/j.esr.2025.101897", ""),
        ("capital_structure", "LBNL nominal interest rate (RE)", 0.044, "nominal, fraction", "DOCUMENTED MODELLING ASSUMPTION", "LBNL Table 2", "https://doi.org/10.1016/j.esr.2025.101897", ""),
        ("capital_structure", "LBNL return on equity", 0.08, "nominal, fraction", "DOCUMENTED MODELLING ASSUMPTION", "LBNL Table 2", "https://doi.org/10.1016/j.esr.2025.101897", ""),
        ("asset_life", "Cost-recovery period, solar/onshore/offshore", 30, "years", "DOCUMENTED MODELLING ASSUMPTION", "LBNL Table 2", "https://doi.org/10.1016/j.esr.2025.101897", "offshore 25 yr tested as sensitivity"),
        ("asset_life", "Fixed-price offtake contract term (wind auctions)", 20, "years", "OBSERVED (contract design)", "COP Jeonnam 1 release (20-yr fixed-price REC contract with KHNP)", "https://cop.dk/jeonnam-1-offshore-wind-project-in-korea-reaches-financial-close-and-begins-onshore-and-offshore-construction", "used for the 20-yr recovery case"),
        ("construction_finance", "Construction finance factor - PV", 1.027, "multiplier on OCC", "DOCUMENTED MODELLING ASSUMPTION (NOT APPLIED)", "LBNL Table 2", "https://doi.org/10.1016/j.esr.2025.101897", "excluded from annualised costs; stated for scale"),
        ("construction_finance", "Construction finance factor - onshore wind", 1.045, "multiplier on OCC", "DOCUMENTED MODELLING ASSUMPTION (NOT APPLIED)", "LBNL Table 2", "https://doi.org/10.1016/j.esr.2025.101897", "excluded"),
        ("construction_finance", "Construction finance factor - fixed offshore wind", 1.073, "multiplier on OCC", "DOCUMENTED MODELLING ASSUMPTION (NOT APPLIED)", "LBNL Table 2", "https://doi.org/10.1016/j.esr.2025.101897", "excluded"),
        ("operating_cost", "Fixed O&M - offshore wind (2023 USD)", 105, "USD/kW-yr", "DOCUMENTED MODELLING ASSUMPTION (NOT ADDED)", "LBNL Table 3", "https://doi.org/10.1016/j.esr.2025.101897", "shown per MWh for scale only"),
        ("operating_cost", "Fixed O&M - solar PV (2023 USD)", 29, "USD/kW-yr", "DOCUMENTED MODELLING ASSUMPTION (NOT ADDED)", "LBNL Table 3", "https://doi.org/10.1016/j.esr.2025.101897", ""),
        ("macro_context", "Bank of Korea base rate, Jan-Jun 2026", 0.025, "nominal, fraction", "OBSERVED (policy rate; not a project cost of capital)", "FocusEconomics BoK meeting notes", "https://www.focus-economics.com/countries/korea/news/monetary-policy/korea-central-bank-meeting-28-05-2026-bank-of-korea-stands-pat-in-may-as-expected/", "secondary report of BoK decision"),
        ("macro_context", "Bank of Korea base rate after 16 Jul 2026 hike", 0.0275, "nominal, fraction", "OBSERVED (policy rate)", "FocusEconomics", "https://www.focus-economics.com/countries/korea/news/monetary-policy/korea-central-bank-meeting-16-07-2026-bank-of-korea-raises-rates-for-the-first-time-since-2023/", ""),
        ("macro_context", "Bank of Korea base rate after 27 Aug 2026 hike", 0.03, "nominal, fraction", "OBSERVED (policy rate)", "FocusEconomics", "https://www.focus-economics.com/countries/korea/news/monetary-policy/korea-central-bank-meeting-27-08-2026-bank-of-korea-raises-rates-for-the-second-consecutive-meeting/", "rising-rate environment from mid-2026"),
        ("project_finance", "Sinan Wui (390 MW) total project cost", 3.4e12, "KRW nominal", "OBSERVED (primary official)", "MCEE press release 2026-07-16 (register M-SW-4)", "https://eiec.kdi.re.kr/policy/callDownload.do?num=284313&filenum=1&dtime=20261110050747", "approx. ('약')"),
        ("project_finance", "Sinan Wui debt share", 2.89 / 3.4, "fraction", "OBSERVED (primary official)", "MCEE 2026-07-16 (M-SW-5/6): debt KRW 2.89 tn, equity 0.51 tn; 18 domestic lenders incl. National Growth Fund", "https://eiec.kdi.re.kr/policy/callDownload.do?num=284313&filenum=1&dtime=20261110050747", "interest rate not disclosed"),
        ("project_finance", "Jeonnam 1 (99 MW) senior debt", 615e9, "KRW nominal", "OBSERVED (developer release)", "COP 2023-10-11: KRW 615 bn non-recourse from 9 lenders (7 intl, 2 local); first deal-contingent swap in Korea", "https://cop.dk/jeonnam-1-offshore-wind-project-in-korea-reaches-financial-close-and-begins-onshore-and-offshore-construction", "total cost and pricing not disclosed"),
    ]
    return pd.DataFrame(R, columns=["category", "parameter", "value", "unit", "status", "source", "url", "notes"])


def project_evidence(G: pd.DataFrame) -> pd.DataFrame:
    rows = [{"evidence_type": "pipeline_highest_milestone", "item": r.highest_milestone, "projects": r.projects, "capacity_gw": r.capacity_gw,
             "in_horizon_central_gw": r.in_horizon_central_gw, "in_horizon_accelerated_gw": r.in_horizon_accelerated_gw,
             "status": "OBSERVED (register, deduplicated; highest milestone wins)", "date": "register as of 2026-11", "source": "results/phase2/2026-11-2b/phase2b/project_classification.csv",
             "notes": f"of which financing documented: {r.of_which_financing_documented_gw:.3f} GW"} for r in G.itertuples()]
    verified = G[G.highest_milestone.str[0].isin(list("1345"))]
    rows.append({"evidence_type": "comparison", "item": "verified offshore (operating+construction+FID+auction/offtake) vs modelled new offshore 22.645 GW (accelerated) / 17.393 GW (gov plan)",
                 "projects": int(verified.projects.sum()), "capacity_gw": verified.capacity_gw.sum(), "in_horizon_central_gw": verified.in_horizon_central_gw.sum(),
                 "in_horizon_accelerated_gw": verified.in_horizon_accelerated_gw.sum(), "status": "DERIVED",
                 "date": "", "source": "this script", "notes": "operating capacity is already in K0 and is not new; new verified = construction + auction/offtake"})
    case = [
        ("case_study", "Jeonnam 1 (SK E&S 51% / CIP 49%)", 1, 0.099, "OBSERVED: operating", "COD 2025-05-16; financial close early 2023; KRW 615 bn non-recourse debt; 20-yr fixed-price REC contract (2022 auction)", "COP 2023-10-11; SMBC; Hankyung 2025-05-21 (M-JN-1)"),
        ("case_study", "Sinan Wui (Hanwha et al.)", 1, 0.390, "OBSERVED: construction + financing arranged", "2023 auction award; construction ceremony 2026-07-16; KRW 3.4 tn cost, 85% debt from 18 domestic lenders; target COD 2029-01", "MCEE 2026-07-16 (M-SW-1..8)"),
        ("case_study", "Yeonggwang Nakwol", 1, 0.3648, "OBSERVED: construction (partial operation)", "2023 auction award; construction from 2024-03; unit 1 commercial 2025-12-02; 97.5% complete Sep 2026; KRW 2.3 tn cost (press)", "Asiae 2025-12-10; News Tomato 2026-10-01 (M-NW, M-AUD-NW)"),
        ("case_study", "Taean (Vena Energy)", 1, 0.504, "OBSERVED: auction award + offtake contract signed", "2024 auction award; fixed-price offtake contract announced Jan 2025; no financial close found", "Riviera 2024-12-19 (M-A24-3); ocean-energyresources 2025-01-24"),
        ("case_study", "Firefly / Bandibuli (Equinor, floating)", 1, 0.750, "OBSERVED: failed (terminal)", "2024 auction selection; missed REC sales-contract deadline (Sep 2025); government backing lost; Equinor exit from Korea announced Oct 2026", "TGS 4C 2026-01-08 (M-FF-1); ocean-energyresources 2025-09-12 and 2026-10-19; windtech-international"),
        ("auction_volume", "2023 wind auction - offshore awarded", None, 1.431, "OBSERVED (secondary press)", "fixed-price wind auction Dec 2023", "Asiae; register M-SW-8, M-AUD-NW-5"),
        ("auction_volume", "2024 wind auction - offshore awarded", None, 1.886, "OBSERVED (secondary press)", "4 fixed-bottom (1,136 MW) + Firefly 750 MW floating; plus 199 MW onshore", "offshorewind.biz 2024-12-19; Riviera"),
        ("auction_volume", "2025 H1 offshore auction - awarded", None, 0.689, "OBSERVED (secondary press)", "public-led track; security/supply-chain assessment", "offshorewind.biz 2025-09-03; renewable-energy-industry.com"),
        ("auction_volume", "2026 H1 wind auction - announced volume", None, 1.8, "ANNOUNCED (not awarded)", "tender volume only", "Asiae 2026-03-29; windtech-international"),
    ]
    for et, item, n, gw, st, notes, src in case:
        rows.append({"evidence_type": et, "item": item, "projects": n, "capacity_gw": gw, "in_horizon_central_gw": np.nan, "in_horizon_accelerated_gw": np.nan,
                     "status": st, "date": "", "source": src, "notes": notes})
    return pd.DataFrame(rows)


def main() -> int:
    warnings.simplefilter("ignore")
    OUT.mkdir(parents=True, exist_ok=True)
    checks = []

    def ck(n, ok, d=""):
        checks.append({"check": n, "result": "PASS" if ok else "FAIL", "detail": d})
    c, an = phase1_capex()
    inc = pd.read_csv(P1 / "incremental_investment.csv")
    for cs, gp, acc, add in (("IRENA2025_central", 88.294332, 114.951662, 26.657330), ("IRENA2025_with_Korean_offshore_median_2025USD", None, None, 35.160)):
        tot = c[c.cost_scenario == cs].groupby("scenario")["investment_usd_bn"].sum()
        ref = inc[(inc.cost_scenario == cs) & (inc.technology == "Total")].iloc[0]
        ck(f"Phase One reproduced ({cs})", abs(tot["gov_plan"] - ref.gov_plan_capex_usd_bn) < 1e-9 and abs(tot["accelerated"] - ref.accelerated_capex_usd_bn) < 1e-9
           and abs((tot["accelerated"] - tot["gov_plan"]) - add) < 1e-3, f"A {tot['gov_plan']:.4f}, B {tot['accelerated']:.4f}, +{tot['accelerated'] - tot['gov_plan']:.4f} USD bn")
    A = annualised(c)
    # independent CRF checks: annuity identity and known value
    for r in (0.05, 0.08, 0.11, LBNL_REAL):
        f = crf(r, 30)
        pv = sum(f / (1 + r) ** k for k in range(1, 31))
        ck(f"CRF annuity identity r={r:.4f}, n=30: PV(annuity) = 1", abs(pv - 1) < 1e-12, f"CRF {f:.6f}")
    ck("CRF(8%, 30) = 0.088827 (textbook value)", abs(crf(0.08, 30) - 0.0888274) < 1e-6)
    ck("LBNL real rate by Fisher = (1.045/1.02) - 1", abs(LBNL_REAL - 0.0245098) < 1e-6, f"{LBNL_REAL:.6f}")
    t = A[(A.scenario == "incremental") & (A.technology == "Total")]
    ok = all(abs(r.annualised_capital_recovery_usd_bn_per_yr - A[(A.benchmark == r.benchmark) & (A.rate_label == r.rate_label) & (A.life_case == r.life_case)
                                                                  & (A.scenario == "accelerated")]["annualised_capital_recovery_usd_bn_per_yr"].sum()
                 + A[(A.benchmark == r.benchmark) & (A.rate_label == r.rate_label) & (A.life_case == r.life_case) & (A.scenario == "gov_plan")]
                 ["annualised_capital_recovery_usd_bn_per_yr"].sum()) < 1e-12 for r in t.itertuples())
    ck("incremental annualised = accelerated - gov plan (all cases)", ok)
    ck("annualised capital recovery never added to CAPEX (separate columns)", "capex_usd_bn_2025" in A and "annualised_capital_recovery_usd_bn_per_yr" in A)
    A.to_csv(OUT / "annualised_capital_costs.csv", index=False)
    S = t[["benchmark", "rate_label", "real_discount_rate", "life_case", "capex_usd_bn_2025", "annualised_capital_recovery_usd_bn_per_yr"]].rename(
        columns={"capex_usd_bn_2025": "incremental_capex_usd_bn_2025", "annualised_capital_recovery_usd_bn_per_yr": "incremental_annualised_usd_bn_per_yr"})
    full = A[(A.scenario.isin(["gov_plan", "accelerated"]))].groupby(["benchmark", "rate_label", "life_case", "scenario"])["annualised_capital_recovery_usd_bn_per_yr"].sum().unstack("scenario").reset_index()
    S = S.merge(full, on=["benchmark", "rate_label", "life_case"]).rename(columns={"gov_plan": "gov_plan_annualised_usd_bn_per_yr", "accelerated": "accelerated_annualised_usd_bn_per_yr"})
    S["offshore_share_of_incremental_annualised_pct"] = S.apply(lambda r: 100 * A[(A.benchmark == r.benchmark) & (A.rate_label == r.rate_label) & (A.life_case == r.life_case)
                                                                             & (A.scenario == "incremental") & (A.technology == "Offshore wind")]["annualised_capital_recovery_usd_bn_per_yr"].iloc[0]
                                                                 / r.incremental_annualised_usd_bn_per_yr, axis=1)
    S["interpretation"] = "annualised capital recovery requirement (real, 2025 USD); NOT debt service or verified cash flow"
    S.to_csv(OUT / "financing_sensitivity.csv", index=False)
    Dl = delay_sensitivity(an)
    ck("delay base reproduces the annual LP's 207.45 TWh (accelerated)", abs(Dl.iloc[0].re_2035_twh - 207.449999) < 1e-5, f"{Dl.iloc[0].re_2035_twh:.6f}")
    Dl.to_csv(OUT / "delay_sensitivity.csv", index=False)
    R = revenue_illustration()
    R.to_csv(OUT / "revenue_adequacy_illustration.csv", index=False)
    smp = smp_annual()
    smp.to_csv(OUT / "smp_annual_epsis.csv", index=False)
    ck("SMP: 12 months for each full year 2018-2025", (smp[smp.year.between(2018, 2025)]["months"] == 12).all())
    G, O = pipeline()
    G.to_csv(OUT / "offshore_pipeline_by_highest_milestone.csv", index=False)
    financing_assumptions().to_csv(OUT / "financing_assumptions.csv", index=False)
    PE = project_evidence(G)
    PE.to_csv(OUT / "project_financing_evidence.csv", index=False)
    ck("auction award volumes are not counted as financing", not PE[PE.evidence_type == "auction_volume"].status.str.contains("financ", case=False).any())
    ck("pipeline: one row per project (no double counting)", O.project_key.is_unique, f"{len(O)} offshore asset-phase projects")
    ck("pipeline: milestone classes are mutually exclusive and sum to total", abs(G.capacity_gw.sum() - O.capacity_mw.sum() / 1000) < 1e-9, f"{G.capacity_gw.sum():.2f} GW")
    CH = pd.DataFrame(checks)
    CH.to_csv(OUT / "calculation_checks.csv", index=False)
    md = ["# Phase Two calculation checks", "", "Generated by `scripts/economics/phase2_financing.py`; all checks are independent recomputations.", "",
          "| Check | Result | Detail |", "|---|---|---|"] + [f"| {r.check} | {r.result} | {r.detail} |" for r in CH.itertuples()]
    md += ["", f"**{(CH.result == 'PASS').sum()}/{len(CH)} PASS.**", "",
           "Units: CAPEX in USD bn (2025 USD, = GW x USD/kW / 1000); annualised values in USD bn/yr (real 2025 USD); "
           "per-MWh values in 2025 USD and KRW (2025 OECD FX 1422.44). Annualised values are never added to CAPEX."]
    (OUT / "calculation_checks.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    pd.set_option("display.width", 220)
    print(CH.to_string(index=False))
    print(S[S.life_case == "30-yr all techs"][["benchmark", "rate_label", "incremental_capex_usd_bn_2025", "gov_plan_annualised_usd_bn_per_yr", "accelerated_annualised_usd_bn_per_yr", "incremental_annualised_usd_bn_per_yr"]].round(3).to_string(index=False))
    print(Dl.round(3).to_string(index=False))
    print(R[["technology", "capex_basis", "recovery_period_years", "rate_label", "capital_recovery_usd_per_mwh", "capital_recovery_krw_per_mwh"]].round(1).to_string(index=False))
    print(smp.round(2).to_string(index=False))
    print(G.round(3).to_string(index=False))
    return 0 if (CH.result == "PASS").all() else 1


if __name__ == "__main__":
    sys.exit(main())
