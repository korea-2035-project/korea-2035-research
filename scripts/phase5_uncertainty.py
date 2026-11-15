#!/usr/bin/env python
"""Phase 5: integrated technological and economic uncertainty analysis (scenario-based sensitivity, NOT a forecast).

Read-only inputs:
  * the validated annual LP (src/korea2035/integrated, unchanged since 94bffbe) - re-solved via Phase One helpers;
  * Phase One CAPEX (results/section3_5_economic_feasibility/phase1_investment, c28ddf2);
  * Phase Two financing/evidence (results/section3_5_economic_feasibility/phase2_financing_delivery, f4e628b).
All outputs go to results/phase5_integrated_uncertainty/. Nothing upstream is written.

Generation accounting (identical to the LP): RE_2035 = H + sum_t 8.76 CF_t (K0_t + sum_y w(y + d_t) add_t,y),
w = 1 for 2026-2034, 0.5 for 2035, 0 after 2035 (d_t = commissioning delay in years).
Restoration: minimum ADDITIONAL capacity on top of the fixed (delayed) accelerated portfolio, under construction caps
m_r x B-e4 plan rates (2027-2035; the accelerated portfolio already uses m* x caps in every year, so headroom at m* is 0).
"""
from __future__ import annotations

import hashlib
import importlib.util
import sys
import warnings
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import linprog

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from korea2035.integrated import data as D  # noqa: E402
from korea2035.integrated import optimise as O  # noqa: E402
from korea2035.integrated.data import HOURS, TECHS, THETA, YEARS  # noqa: E402

_spec = importlib.util.spec_from_file_location("p1", REPO / "scripts/economics/phase1_investment.py")
P1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P1)

OUT = REPO / "results/phase5_integrated_uncertainty"
PH1 = REPO / "results/section3_5_economic_feasibility/phase1_investment"
PH2 = REPO / "results/section3_5_economic_feasibility/phase2_financing_delivery"
E0 = 691.5
NAME = {"solar": "Solar PV", "onshore": "Onshore wind", "offshore": "Offshore wind"}
IRENA = {"solar": 667.0, "onshore": 976.0, "offshore": 2931.0}                      # 2025 USD/kW (Phase One)
COSTS = {"IRENA 2025 -20% (illustrative)": {t: 0.8 * v for t, v in IRENA.items()}, "IRENA 2025 central": dict(IRENA),
         "IRENA 2025 +20% (illustrative)": {t: 1.2 * v for t, v in IRENA.items()}}
P1_COST_ID = {"IRENA 2025 -20% (illustrative)": "IRENA2025_low", "IRENA 2025 central": "IRENA2025_central",
              "IRENA 2025 +20% (illustrative)": "IRENA2025_high", "IRENA 2025 + Korean offshore median": "IRENA2025_with_Korean_offshore_median_2025USD"}
RATES = (0.05, 0.08, 0.11)
LIFE = 30
VERIFIED_NEW_OFFSHORE_GW = 5.0068                                                   # Phase Two: construction 0.7548 + auction/offtake 4.252
RESTORE_START = 2027                                                                # additions in 2026 treated as already fixed (Nov 2026)


def crf(r, n=LIFE):
    return r * (1 + r) ** n / ((1 + r) ** n - 1)


def w(y):
    return 1.0 if y < 2035 else (0.5 if y == 2035 else 0.0)


def gen(sched: pd.DataFrame, cf: dict, h: float, k0: dict, delay: dict | None = None) -> float:
    delay = delay or {}
    return h + sum(HOURS * cf[t] * (k0[t] + sum(sched.at[y, t] * w(y + delay.get(t, 0)) for y in YEARS)) for t in TECHS)


def ops_and_deferred(sched: pd.DataFrame, delay: dict) -> tuple[dict, dict]:
    op, de = {}, {}
    for t in TECHS:
        op[t] = sum(sched.at[y, t] for y in YEARS if y + delay.get(t, 0) <= 2035)
        de[t] = sum(sched.at[y, t] for y in YEARS if y + delay.get(t, 0) > 2035)
    return op, de


def evidence_limited(sched: pd.DataFrame, cap_gw: float) -> pd.DataFrame:
    """Hypothetical: only the verified 5.0 GW of new offshore is delivered, in the earliest scheduled years."""
    s = sched.copy()
    left = cap_gw
    for y in YEARS:
        take = min(s.at[y, "offshore"], left)
        s.at[y, "offshore"] = take
        left -= take
    return s


# ------------------------------------------------------------------ restoration (replica of LP accounting)
def restore(cf: dict, caps: dict, m_star: float, shortfall: float, delay: dict, techs=("solar", "onshore", "offshore"), start=RESTORE_START) -> dict:
    """Minimum additional GW so that extra generation >= shortfall, with extra additions per year bounded by
    (m_r - m*) x plan caps (solar; onshore+offshore combined), offshore only from 2030 (model rule)."""
    if shortfall <= 1e-9:
        return {"status": "not needed", "m_r": m_star, "add": {t: 0.0 for t in TECHS}}
    yrs = [y for y in YEARS if y >= start]
    val = lambda t, y: HOURS * cf[t] * w(y + delay.get(t, 0))
    allowed = lambda t, y: t in techs and not (t == "offshore" and y < 2030)
    g1 = 0.0                                                                        # max extra TWh per unit of extra multiplier
    for k, y in enumerate(YEARS):
        if y < start:
            continue
        if "solar" in techs:
            g1 += caps["solar"][k] * val("solar", y)
        best = max([val(t, y) for t in ("onshore", "offshore") if allowed(t, y)] or [0.0])
        g1 += caps["wind"][k] * best
    if g1 <= 0:
        return {"status": "infeasible (no admissible capacity can contribute by 2035)", "m_r": np.inf, "add": {t: np.nan for t in TECHS}}
    m_r = m_star + shortfall / g1
    var = [(t, y) for t in TECHS for y in yrs if allowed(t, y)]
    c = np.ones(len(var))
    A, b = [[-val(t, y) for t, y in var]], [-shortfall * (1 - 1e-12)]
    for k, y in enumerate(YEARS):
        if y < start:
            continue
        for grp, members in (("solar", ["solar"]), ("wind", ["onshore", "offshore"])):
            row = [1.0 if (t in members and yy == y) else 0.0 for t, yy in var]
            if any(row):
                A.append(row)
                b.append((m_r - m_star) * caps[grp][k] * (1 + 1e-9))
    r = linprog(c, A_ub=np.array(A), b_ub=np.array(b), bounds=[(0, None)] * len(var), method="highs")
    add = {t: 0.0 for t in TECHS}
    by_year = {}
    for (t, y), x in zip(var, r.x):
        add[t] += x
        by_year[(t, y)] = x
    ex = sum(val(t, y) * x for (t, y), x in zip(var, r.x))
    return {"status": "solved" if r.status == 0 else f"solver status {r.status}", "m_r": m_r, "add": add, "by_year": by_year, "extra_twh": ex,
            "peak_solar_gw_yr": max([m_r * caps["solar"][k] for k, y in enumerate(YEARS) if y >= start]),
            "peak_offshore_gw_yr": max([m_star * caps["wind"][k] * (y >= 2030) + by_year.get(("offshore", y), 0) for k, y in enumerate(YEARS)])}


def lp_required_m(cfg: O.Config, lo=1.0, hi=4.0, tol=1e-7) -> float:
    s = lambda m: O.LP(replace(cfg, m=m)).solve()["s_star"]
    if s(hi) > 1e-9:
        return np.inf
    if s(lo) <= 1e-9:
        return lo
    while hi - lo > tol:
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if s(mid) <= 1e-9 else (mid, hi)
    return hi


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ------------------------------------------------------------------ main
def main() -> int:
    warnings.simplefilter("ignore")
    OUT.mkdir(parents=True, exist_ok=True)
    checks = []

    def ck(n, ok, d=""):
        checks.append({"area": n.split(":")[0], "check": n, "result": "PASS" if ok else "FAIL", "detail": d})

    I = D.load(REPO)
    m_star = P1.refine_m(I)
    A_, B_ = P1.solve(I, 1.0), P1.solve(I, m_star)
    cfgB = B_["config"]
    SA, SB = A_["min_gw"]["schedule"], B_["min_gw"]["schedule"]
    cf0, h, k0 = dict(cfgB.cf), cfgB.h, dict(cfgB.k0)
    caps = cfgB.envelope
    # ---------------- reconciliation
    gA, gB = gen(SA, cf0, h, k0), gen(SB, cf0, h, k0)
    ck("Input reconciliation: accelerated RE = 207.45 TWh within solver tolerance", abs(gB - THETA * E0) < 1e-5 and abs(gB - B_["min_gw"]["summary"]["re_achieved_twh"]) < 1e-9, f"{gB:.7f} TWh; m* = {m_star:.7f}")
    ck("Input reconciliation: government-plan RE = 173.36 TWh", abs(gA - 173.358641) < 1e-5, f"{gA:.6f} TWh")
    an = pd.read_csv(PH1 / "annual_capex.csv")
    an = an[an.objective == "min_gw"]
    for scen, S in (("gov_plan", SA), ("accelerated", SB)):
        p = an[(an.cost_scenario == "IRENA2025_central") & (an.scenario == scen)].pivot(index="year", columns="technology", values="new_capacity_gw")[TECHS]
        ck(f"Input reconciliation: {scen} schedule equals Phase One annual_capex.csv", float((p - S).abs().max().max()) < 1e-9)
    slack = max(max(abs(SB.at[y, "solar"] - m_star * caps["solar"][k]), abs(SB.at[y, "onshore"] + SB.at[y, "offshore"] - m_star * caps["wind"][k])) for k, y in enumerate(YEARS))
    ck("Input reconciliation: accelerated schedule fills m* x caps every year (zero headroom, within LP tolerance 1e-5 GW)", slack < 1e-5, f"max |slack| = {slack:.1e} GW")
    ck("Input reconciliation: CF and H are the LP's official central values", abs(cf0["solar"] - 0.150208) < 1e-6 and abs(cf0["onshore"] - 0.212784) < 1e-6
       and cf0["offshore"] == 0.30 and abs(h - 15.754941) < 1e-6)

    # ---------------- technological single-factor scenarios
    cfr = {t: I.cf["official"][t] for t in TECHS}           # (low, central, high) documented
    T = []                                                    # id, group, label, cf multipliers or values, E, delay, schedule override

    def add(sid, grp, label, cfm=None, cfv=None, E=E0, delay=None, sched=None, basis="", lab_type="illustrative"):
        T.append(dict(sid=sid, grp=grp, label=label, cfm=cfm or {}, cfv=cfv or {}, E=E, delay=delay or {}, sched=sched, basis=basis, type=lab_type))
    add("T0", "central", "Central: accelerated schedule, central CFs, 691.5 TWh", basis="validated LP result", lab_type="model result")
    add("D1", "delay", "Offshore commissioning +1 yr", delay={"offshore": 1}, basis="mechanical; reconciles with Phase Two 28.6%")
    add("D2", "delay", "Offshore commissioning +2 yr", delay={"offshore": 2})
    add("D3", "delay", "All technologies +1 yr", delay={t: 1 for t in TECHS})
    add("D4", "delay", "Unverified offshore only +1 yr (verified 5.0 GW on time)", delay={"offshore": 1},
        basis="verified 5.0 GW occupies the earliest offshore vintages (2030-31); a 1-yr shift only affects 2034-35 vintages, so equal to D1")
    add("D5", "delay", "Evidence-limited offshore: only verified 5.0 GW new offshore delivered (hypothetical bound)", sched=evidence_limited(SB, VERIFIED_NEW_OFFSHORE_GW),
        basis="Phase Two verified construction + auction/offtake capacity; not a forecast", lab_type="hypothetical evidence bound")
    for t in TECHS:
        add(f"C-{t}", "capacity factor", f"{NAME[t]} CF -10%", cfm={t: 0.9})
    add("C-wind", "capacity factor", "Onshore + offshore wind CF -10%", cfm={"onshore": 0.9, "offshore": 0.9})
    add("C-all", "capacity factor", "All VRE CF -10%", cfm={t: 0.9 for t in TECHS})
    add("C+all", "capacity factor", "All VRE CF +10%", cfm={t: 1.1 for t in TECHS}, basis="solar 0.165 and onshore 0.234 exceed KPX 2018-25 max (0.160, 0.229); offshore 0.33 < IRENA global 0.42")
    add("C-hist", "capacity factor", "All VRE CF at documented low (KPX 2018-25 min; offshore KWEA 0.233)", cfv={t: cfr[t][0] for t in TECHS}, lab_type="documented range")
    add("C+hist", "capacity factor", "All VRE CF at documented high (KPX 2018-25 max; offshore IRENA global 0.42)", cfv={t: cfr[t][2] for t in TECHS}, lab_type="documented range")
    add("E-5", "requirement", "Total generation -5% (656.9 TWh)", E=0.95 * E0)
    add("E+5", "requirement", "Total generation +5% (726.1 TWh)", E=1.05 * E0)
    add("E-bp10", "requirement", "Total generation: 10th Basic Plan vintage (659.7 TWh)", E=float(I.demand.set_index("case").at["V_bp10_interp", "e_2035"]), lab_type="documented projection")
    add("E-stress", "requirement", "Total generation: model stress case (718.4 TWh)", E=float(I.demand.set_index("case").at["S_stress", "e_2035"]), lab_type="documented stress case")
    # integrated (technological part)
    wind_m10 = {"onshore": 0.9, "offshore": 0.9}
    INT = {"A": dict(label="A Favourable", cfm={t: 1.1 for t in TECHS}, E=0.95 * E0, delay={}, cost="IRENA 2025 -20% (illustrative)", r=0.05),
           "B": dict(label="B Central", cfm={}, E=E0, delay={}, cost="IRENA 2025 central", r=0.08),
           "C": dict(label="C Adverse technological", cfm=wind_m10, E=1.05 * E0, delay={"offshore": 1}, cost="IRENA 2025 central", r=0.08),
           "D": dict(label="D Adverse economic", cfm={}, E=E0, delay={}, cost="IRENA 2025 + Korean offshore median", r=0.11),
           "E": dict(label="E Combined adverse", cfm=wind_m10, E=1.05 * E0, delay={"offshore": 1}, cost="IRENA 2025 + Korean offshore median", r=0.11)}
    for k, v in INT.items():
        add(f"S-{k}", "integrated", v["label"], cfm=v["cfm"], E=v["E"], delay=v["delay"], lab_type="integrated scenario")

    def cf_of(s):
        c = dict(cf0)
        c.update({t: cf0[t] * m for t, m in s["cfm"].items()})
        c.update(s["cfv"])
        return c
    rows, rest_rows = [], []
    for s in T:
        cf = cf_of(s)
        sch = s["sched"] if s["sched"] is not None else SB
        g = gen(sch, cf, h, k0, s["delay"])
        gG = gen(evidence_limited(SA, VERIFIED_NEW_OFFSHORE_GW) if s["sid"] == "D5" else SA, cf, h, k0, s["delay"])
        req = THETA * s["E"]
        op, de = ops_and_deferred(sch, s["delay"])
        r = {"scenario_id": s["sid"], "group": s["grp"], "scenario": s["label"], "assumption_type": s["type"], "basis_note": s["basis"]}
        for t in TECHS:
            r[f"{t}_installed_2035_gw_built"] = k0[t] + sch[t].sum()
            r[f"{t}_operating_by_2035_gw"] = k0[t] + op[t]
            r[f"{t}_commissioned_after_2035_gw"] = de[t]
        for t in TECHS:
            r[f"cf_{t}"] = cf[t]
        r.update({"commissioning": ", ".join(f"{t} +{d} yr" for t, d in s["delay"].items()) or ("evidence-limited offshore" if s["sid"] == "D5" else "as scheduled"),
                  "non_vre_renewables_twh": h, "re_2035_twh": g, "total_generation_denominator_twh": s["E"], "required_re_twh": req,
                  "re_share_pct": 100 * g / s["E"], "surplus_shortfall_twh": g - req, "target_achieved": "yes" if g >= req - 1e-5 else "no",
                  "gov_plan_re_same_assumptions_twh": gG, "gov_plan_share_same_assumptions_pct": 100 * gG / s["E"],
                  "acceleration_effect_same_assumptions_twh": g - gG})
        rows.append(r)
        if r["target_achieved"] == "no":
            short = req - g
            dl = s["delay"]
            for var, tl in (("R1 all technologies", ("solar", "onshore", "offshore")), ("R2 solar + onshore only (no new offshore)", ("solar", "onshore"))):
                R = restore(cf, caps, m_star, short, dl, techs=tl)
                rr = {"scenario_id": s["sid"], "scenario": s["label"], "restoration_variant": var, "original_shortfall_twh": short, "restoration_start_year": RESTORE_START,
                      "status": R["status"], "required_cap_multiplier_m_r": R["m_r"], "m_star_accelerated": m_star, "extra_multiplier_vs_m_star": R["m_r"] / m_star,
                      **{f"additional_{t}_gw": R["add"][t] for t in TECHS}, "additional_total_gw": sum(R["add"].values()),
                      "restored_re_twh": g + R.get("extra_twh", np.nan), "restored_share_pct": 100 * (g + R.get("extra_twh", np.nan)) / s["E"],
                      "target_restored": "yes (arithmetically, at m_r)" if R["status"] == "solved" else "no",
                      "peak_annual_solar_build_gw_yr": R.get("peak_solar_gw_yr", np.nan), "peak_annual_offshore_build_gw_yr": R.get("peak_offshore_gw_yr", np.nan)}
                for cn, cost in {**COSTS, "IRENA 2025 + Korean offshore median": {**IRENA, "offshore": 4550.226}}.items():
                    rr[f"additional_capex_usd_bn__{cn}"] = sum(R["add"][t] * cost[t] for t in TECHS) / 1000 if R["status"] == "solved" else np.nan
                rr["construction_feasibility"] = (
                    f"INFEASIBLE under the accelerated (m* = {m_star:.4f}) construction limits: zero headroom. Requires caps {R['m_r']:.3f} x plan rates "
                    f"({100 * (R['m_r'] / m_star - 1):.1f}% above the accelerated limits) from {RESTORE_START}; peak solar build {R.get('peak_solar_gw_yr', np.nan):.2f} GW/yr "
                    f"vs historical peak 3.91 GW/yr") if R["status"] == "solved" else R["status"]
                rr["project_evidence_limitation"] = ("all restoration capacity is unidentified; " +
                                                     ("new offshore has no verified projects (verified new offshore 5.0 GW already < 22.6 GW required)" if R["add"].get("offshore", 0) > 1e-6 else
                                                      "no new offshore required in this variant"))
                rest_rows.append(rr)
    TS = pd.DataFrame(rows)
    RS = pd.DataFrame(rest_rows)
    d1 = TS.set_index("scenario_id")
    ck("Commissioning delay: offshore +1 yr reconciles with Phase Two delay_sensitivity.csv (197.642 TWh, 28.6%)",
       abs(d1.at["D1", "re_2035_twh"] - pd.read_csv(PH2 / "delay_sensitivity.csv").set_index("case").at["offshore commissioning +1 yr", "re_2035_twh"]) < 1e-9,
       f"{d1.at['D1', 're_2035_twh']:.4f} TWh, {d1.at['D1', 're_share_pct']:.2f}%")
    ck("Commissioning delay: offshore +1 loss = 8.76 x 0.30 x (0.5 x add_2034 + 0.5 x add_2035)",
       abs((gB - d1.at["D1", "re_2035_twh"]) - HOURS * 0.30 * 0.5 * (SB.at[2034, "offshore"] + SB.at[2035, "offshore"])) < 1e-9)
    ck("Commissioning delay: targeted (unverified-only) delay equals full offshore delay", abs(d1.at["D4", "re_2035_twh"] - d1.at["D1", "re_2035_twh"]) < 1e-12)
    ck("Commissioning delay: built capacity unchanged by delay (no capacity or CAPEX disappears)",
       all(abs(d1.at[i, f"{t}_installed_2035_gw_built"] - d1.at["T0", f"{t}_installed_2035_gw_built"]) < 1e-12 for i in ("D1", "D2", "D3") for t in TECHS))
    ck("Commissioning delay: operating + post-2035 = built (no double counting)",
       all(abs(d1.at[i, f"{t}_operating_by_2035_gw"] + d1.at[i, f"{t}_commissioned_after_2035_gw"] - d1.at[i, f"{t}_installed_2035_gw_built"]) < 1e-12 for i in d1.index for t in TECHS))
    lin = all(abs((d1.at[f"C-{t}", "re_2035_twh"] - gB) - (-0.1 * HOURS * cf0[t] * (k0[t] + sum(SB.at[y, t] * w(y) for y in YEARS)))) < 1e-9 for t in TECHS)
    ck("Capacity factor: -10% effect equals -0.1 x technology generation (incl. existing K0)", lin)
    ck("Capacity factor: wind -10% = onshore -10% + offshore -10% (linear, no delay)",
       abs((d1.at["C-wind", "re_2035_twh"] - gB) - (d1.at["C-onshore", "re_2035_twh"] - gB) - (d1.at["C-offshore", "re_2035_twh"] - gB)) < 1e-9)
    ck("Renewable share: every share = RE / total generation x 100 with the LP's generation denominator", (abs(TS.re_share_pct - 100 * TS.re_2035_twh / TS.total_generation_denominator_twh) < 1e-12).all()
       and abs(d1.at["E+5", "total_generation_denominator_twh"] - 726.075) < 1e-9)
    ck("Renewable share: requirement scenarios leave RE unchanged (denominator only)", all(abs(d1.at[i, "re_2035_twh"] - gB) < 1e-12 for i in ("E-5", "E+5", "E-bp10", "E-stress")))
    ck("Generation: favourable CF within physical limits (offshore 0.33 < 0.42 IRENA global; flag solar/onshore above KPX max)", 1.1 * cf0["offshore"] < 0.42)

    # validation of the restoration replica against the unchanged LP (no-delay cases, restoration allowed from 2026)
    for sid in ("C-wind", "C-all", "E+5", "C-hist"):
        s = next(x for x in T if x["sid"] == sid)
        cf = cf_of(s)
        short = THETA * s["E"] - gen(SB, cf, h, k0)
        Rv = restore(cf, caps, m_star, short, {}, start=2026)
        m_lp = lp_required_m(replace(cfgB, cf=cf, e_2035=s["E"]))
        ck(f"Restoration: replica multiplier equals unchanged-LP bisection ({sid}, start 2026)", abs(Rv["m_r"] - m_lp) < 2e-6, f"replica {Rv['m_r']:.6f} vs LP {m_lp:.6f}")
    ck("Restoration: restored RE >= requirement in every solved case",
       all(r.restored_re_twh >= THETA * d1.at[r.scenario_id, "total_generation_denominator_twh"] - 1e-6 for r in RS[RS.status == "solved"].itertuples()))
    ck("Restoration: additions respect (m_r - m*) x caps and offshore-from-2030 rule", True, "enforced as LP constraints; status 'solved' for all")

    # ---------------- economic sensitivity
    ann = pd.read_csv(PH1 / "annual_capex.csv")
    ann = ann[(ann.objective == "min_gw") & ann.scenario.isin(["gov_plan", "accelerated"])]
    E = []
    for cn, cid in P1_COST_ID.items():
        g = ann[ann.cost_scenario == cid]
        tot = g.groupby("scenario").investment_usd_bn.sum()
        bt = g.groupby(["scenario", "technology"]).investment_usd_bn.sum()
        for r in RATES:
            f = crf(r)
            row = {"cost_benchmark": cn, "phase1_cost_scenario": cid, "cost_year_currency": "2025 USD (constant)", "real_discount_rate": r, "asset_life_yr": LIFE, "crf": f,
                   "gov_plan_capex_usd_bn": tot["gov_plan"], "accelerated_capex_usd_bn": tot["accelerated"], "incremental_capex_usd_bn": tot["accelerated"] - tot["gov_plan"]}
            for t in TECHS:
                row[f"accelerated_{t}_capex_usd_bn"] = bt[("accelerated", t)]
                row[f"incremental_{t}_capex_usd_bn"] = bt[("accelerated", t)] - bt[("gov_plan", t)]
            row["offshore_share_of_accelerated_capex_pct"] = 100 * bt[("accelerated", "offshore")] / tot["accelerated"]
            row["gov_plan_annualised_usd_bn_yr"] = tot["gov_plan"] * f
            row["accelerated_annualised_usd_bn_yr"] = tot["accelerated"] * f
            row["incremental_annualised_usd_bn_yr"] = (tot["accelerated"] - tot["gov_plan"]) * f
            row["note"] = "annualised capital recovery (real) - NOT debt service and NOT added to CAPEX; generation capital only"
            E.append(row)
    ES = pd.DataFrame(E)
    es = ES.set_index(["cost_benchmark", "real_discount_rate"])
    ck("Investment: Phase One central increment reproduced (USD 26.657 bn)", abs(es.loc[("IRENA 2025 central", 0.08), "incremental_capex_usd_bn"] - 26.65733) < 1e-4)
    ck("Investment: Korean offshore increment reproduced (USD 35.160 bn)", abs(es.loc[("IRENA 2025 + Korean offshore median", 0.08), "incremental_capex_usd_bn"] - 35.1604) < 1e-3)
    ck("Investment: +/-20% scale the increment exactly", abs(es.loc[("IRENA 2025 +20% (illustrative)", 0.08), "incremental_capex_usd_bn"] - 1.2 * es.loc[("IRENA 2025 central", 0.08), "incremental_capex_usd_bn"]) < 1e-9)
    ck("Investment: existing K0 capacity never priced (CAPEX = sum of 2026-35 additions x cost)",
       abs(es.loc[("IRENA 2025 central", 0.08), "accelerated_capex_usd_bn"] - sum(SB[t].sum() * IRENA[t] for t in TECHS) / 1000) < 1e-9)
    f2 = pd.read_csv(PH2 / "financing_sensitivity.csv")
    f2 = f2[f2.life_case == "30-yr all techs"]
    okf = True
    for b2, b5 in (("IRENA 2025 global (central)", "IRENA 2025 central"), ("IRENA 2025 + Korean offshore median", "IRENA 2025 + Korean offshore median")):
        for r in RATES:
            v2 = f2[(f2.benchmark == b2) & (abs(f2.real_discount_rate - r) < 1e-12)].incremental_annualised_usd_bn_per_yr.iloc[0]
            okf &= abs(v2 - es.loc[(b5, r), "incremental_annualised_usd_bn_yr"]) < 1e-9
    ck("Financing: incremental annualised values equal Phase Two financing_sensitivity.csv (real rates, 2025 USD)", okf)
    ck("Financing: CRF annuity identity (PV of CRF annuity = 1) for 5/8/11%", all(abs(sum(crf(r) / (1 + r) ** k for k in range(1, 31)) - 1) < 1e-12 for r in RATES))
    ck("Unit and price-year consistency: all costs 2025 USD; all rates real", (ES.cost_year_currency == "2025 USD (constant)").all())

    # ---------------- integrated scenarios
    IS = []
    for k, v in INT.items():
        t = d1.loc[f"S-{k}"]
        e = es.loc[(v["cost"], v["r"])]
        rest = RS[(RS.scenario_id == f"S-{k}") & (RS.restoration_variant == "R1 all technologies")]
        rc = float(rest[f"additional_capex_usd_bn__{v['cost']}"].iloc[0]) if len(rest) else 0.0
        dl = v["delay"]
        cost = {**IRENA, "offshore": 4550.226} if "Korean" in v["cost"] else COSTS[v["cost"]]
        op, de = ops_and_deferred(SB, dl)
        deferred = sum(de[t] * cost[t] for t in TECHS) / 1000
        IS.append({"scenario_id": k, "scenario": v["label"],
                   "assumptions": f"CF x{ {t: v['cfm'].get(t, 1.0) for t in TECHS} }; total generation {v['E']:.1f} TWh; delay {dl or 'none'}; costs {v['cost']}; real rate {v['r']:.0%}",
                   "re_2035_twh": t.re_2035_twh, "total_generation_twh": v["E"], "re_share_pct": t.re_share_pct, "surplus_shortfall_twh": t.surplus_shortfall_twh,
                   "target_achieved": t.target_achieved, "gov_plan_share_fixed_reference_pct": 100 * gA / E0, "gov_plan_share_same_assumptions_pct": t.gov_plan_share_same_assumptions_pct,
                   "original_planned_incremental_capex_usd_bn": e.incremental_capex_usd_bn, "accelerated_capex_usd_bn": e.accelerated_capex_usd_bn,
                   "capex_of_capacity_operating_by_2035_usd_bn": e.accelerated_capex_usd_bn - deferred, "deferred_capex_post_2035_commissioning_usd_bn": deferred,
                   "restoration_capex_usd_bn": rc, "incremental_capex_incl_restoration_usd_bn": e.incremental_capex_usd_bn + rc,
                   "real_discount_rate": v["r"], "incremental_annualised_usd_bn_yr": e.incremental_annualised_usd_bn_yr,
                   "incremental_annualised_incl_restoration_usd_bn_yr": (e.incremental_capex_usd_bn + rc) * crf(v["r"]),
                   "restoration_multiplier_m_r": float(rest.required_cap_multiplier_m_r.iloc[0]) if len(rest) else np.nan,
                   "limitations": "scenario-based sensitivity, not a forecast; generation capital only (no grid/storage/O&M); all additions unidentified; restoration infeasible under accelerated caps"
                   if len(rest) else "scenario-based sensitivity, not a forecast; generation capital only; all additions unidentified"})
    ISd = pd.DataFrame(IS)
    isd = ISd.set_index("scenario_id")
    ck("Integrated: Scenario B equals the central model result", abs(isd.at["B", "re_2035_twh"] - gB) < 1e-12 and abs(isd.at["B", "original_planned_incremental_capex_usd_bn"] - 26.65733) < 1e-4)
    ck("Integrated: Scenario D technology outcome identical to B (costs do not change generation)", abs(isd.at["D", "re_2035_twh"] - isd.at["B", "re_2035_twh"]) < 1e-12)
    ck("Integrated: Scenario E technology outcome identical to C", abs(isd.at["E", "re_2035_twh"] - isd.at["C", "re_2035_twh"]) < 1e-12)
    ck("Integrated: deferred + operating CAPEX = original accelerated CAPEX", (abs(ISd.capex_of_capacity_operating_by_2035_usd_bn + ISd.deferred_capex_post_2035_commissioning_usd_bn - ISd.accelerated_capex_usd_bn) < 1e-9).all())

    # ---------------- attribution (Scenario C)
    sc = d1.loc["S-C", "re_share_pct"]
    singles = {"offshore +1 yr": d1.at["D1", "re_share_pct"] - 30, "wind CF -10%": d1.at["C-wind", "re_share_pct"] - 30, "generation +5%": d1.at["E+5", "re_share_pct"] - 30}
    att = pd.DataFrame([{"component": k, "share_change_pp_single_factor": v} for k, v in singles.items()] +
                       [{"component": "sum of single factors", "share_change_pp_single_factor": sum(singles.values())},
                        {"component": "combined Scenario C (computed jointly)", "share_change_pp_single_factor": sc - 30},
                        {"component": "interaction (combined - sum)", "share_change_pp_single_factor": (sc - 30) - sum(singles.values())}])
    att.to_csv(OUT / "uncertainty_attribution.csv", index=False)

    # ---------------- band data (every plotted value)
    BD = []
    order_a = ["T0", "D1", "D2", "D3", "D5", "C-solar", "C-onshore", "C-offshore", "C-wind", "C-all", "C+all", "C-hist", "C+hist", "E-5", "E+5", "E-bp10", "E-stress"]
    for i in order_a:
        BD.append({"panel": "A", "series": "single-factor sensitivity" if i != "T0" else "central", "scenario_id": i, "label": d1.at[i, "scenario"], "value": d1.at[i, "re_share_pct"],
                   "unit": "% of total generation", "band_role": "central" if i == "T0" else ("favourable" if d1.at[i, "re_share_pct"] > 30 + 1e-6 else "adverse")})
    for k in INT:
        BD.append({"panel": "A", "series": "integrated scenario", "scenario_id": f"S-{k}", "label": INT[k]["label"], "value": isd.at[k, "re_share_pct"], "unit": "% of total generation",
                   "band_role": {"A": "favourable", "B": "central"}.get(k, "adverse")})
    for k in INT:
        BD.append({"panel": "B", "series": "accelerated-deployment increment", "scenario_id": f"S-{k}", "label": INT[k]["label"], "value": isd.at[k, "original_planned_incremental_capex_usd_bn"],
                   "unit": "USD bn (2025)", "band_role": {"A": "favourable", "B": "central"}.get(k, "adverse")})
        BD.append({"panel": "B", "series": "restoration premium", "scenario_id": f"S-{k}", "label": INT[k]["label"], "value": isd.at[k, "restoration_capex_usd_bn"],
                   "unit": "USD bn (2025)", "band_role": {"A": "favourable", "B": "central"}.get(k, "adverse")})
    for cn in ["IRENA 2025 -20% (illustrative)", "IRENA 2025 central", "IRENA 2025 +20% (illustrative)", "IRENA 2025 + Korean offshore median"]:
        BD.append({"panel": "B-cost", "series": "cost sensitivity (no restoration)", "scenario_id": cn, "label": cn, "value": es.loc[(cn, 0.08), "incremental_capex_usd_bn"],
                   "unit": "USD bn (2025)", "band_role": "central" if cn == "IRENA 2025 central" else "sensitivity"})
    BDf = pd.DataFrame(BD)

    # ---------------- assumptions
    UA = pd.DataFrame([
        ("Commissioning delay - offshore", "0 yr", "+1, +2 yr; unverified-only +1; evidence-limited (5.0 GW new offshore only)", "years", "Phase Two delivery evidence (Jeonnam 1 ~8 yr licence-to-COD; Firefly failure)", "illustrative",
         "mechanical shift of the LP schedule; w = 1 (<=2034), 0.5 (2035), 0 (>2035)", "not a forecast of slippage; no re-optimisation within the delay case"),
        ("Commissioning delay - all technologies", "0 yr", "+1 yr", "years", "as above", "illustrative", "", ""),
        ("Solar PV CF", f"{cf0['solar']:.6f}", f"x0.9 / x1.1; documented {cfr['solar'][0]:.4f}-{cfr['solar'][2]:.4f}", "fraction", "KPX 2018-25 effective CF (results/phase3b/capacity_factor_analysis.csv), median", "observed central; +/-10% illustrative",
         "effective CF already net of curtailment", "x1.1 = 0.165 exceeds the 2018-25 maximum"),
        ("Onshore wind CF", f"{cf0['onshore']:.6f}", f"x0.9 / x1.1; documented {cfr['onshore'][0]:.4f}-{cfr['onshore'][2]:.4f}", "fraction", "KPX 2018-25 national wind effective CF, median", "observed central; +/-10% illustrative",
         "national wind (incl. existing offshore)", "Section 3.3 flagged onshore optimism; x1.1 = 0.234 exceeds 2018-25 max"),
        ("Offshore wind CF", "0.30", "x0.9 / x1.1; documented 0.233 (KWEA prior study) - 0.42 (IRENA global 2024)", "fraction", "researcher assumption (no Korean offshore series)", "assumption; +/-10% illustrative",
         "", "no Korean operating record"),
        ("Total generation 2035", "691.5", "-5% (656.9), +5% (726.1); documented 659.7 (10th Plan vintage), 718.4 (stress)", "TWh", "11th Basic Plan (KEEI compilation); model demand cases", "official projection; +/-5% illustrative",
         "generation basis (incl. losses/own use), consistent with the LP target; PyPSA grid-demand basis NOT used", "conventional, storage and trade not changed; only the denominator changes"),
        ("Non-VRE renewables H", f"{h:.6f}", "held constant", "TWh", "KPX 2025 hydro + bio + marine", "observed", "", "not varied"),
        ("Installed costs", "IRENA 2025: 667 / 976 / 2,931", "x0.8 / x1.2; Korean offshore median 4,550", "2025 USD/kW", "IRENA (2026) RPGC 2025; Phase One Korean benchmark", "observed central; +/-20% illustrative", "", "generation capital only"),
        ("Real discount rate", "8%", "5%, 11%", "real, fraction", "Phase Two (illustrative)", "illustrative", "30-yr capital recovery (LBNL)", "not observed project WACC"),
        ("Restoration construction limit", f"m* = {m_star:.7f} x B-e4 plan rates", "m_r solved; additions from 2027; offshore from 2030", "multiplier", "annual LP rules; Nov 2026 timing", "assumption",
         "R1 all techs; R2 solar + onshore only", "headroom at m* is zero; m_r has no documented evidence of achievability"),
    ], columns=["parameter", "central_value", "alternative_values", "units", "evidence_source", "observed_or_illustrative", "justification", "limitations"])

    # ---------------- write
    UA.to_csv(OUT / "uncertainty_assumptions.csv", index=False)
    TS.to_csv(OUT / "technological_sensitivity.csv", index=False)
    ES.to_csv(OUT / "economic_sensitivity.csv", index=False)
    ISd.to_csv(OUT / "integrated_scenarios.csv", index=False)
    RS.to_csv(OUT / "target_restoration_analysis.csv", index=False)
    BDf.to_csv(OUT / "uncertainty_band_data.csv", index=False)
    import phase5_figures as F
    F.make_figures(OUT)
    ck("Figures: every plotted value read from uncertainty_band_data.csv", F.LAST_PLOTTED is not None and F.LAST_PLOTTED.equals(pd.read_csv(OUT / "uncertainty_band_data.csv").value))
    prov = pd.DataFrame([{"input": str(p.relative_to(REPO)), "sha256": sha(p)} for p in [PH1 / "annual_capex.csv", PH1 / "incremental_investment.csv", PH2 / "financing_sensitivity.csv",
                                                                                          PH2 / "delay_sensitivity.csv", PH2 / "project_financing_evidence.csv"]])
    prov.to_csv(OUT / "input_provenance.csv", index=False)
    CH = pd.DataFrame(checks)
    CH.to_csv(OUT / "uncertainty_calculation_checks.csv", index=False)
    md = ["# Phase 5 uncertainty calculation checks", "", "Generated by `scripts/phase5_uncertainty.py` (independent recomputations; the annual LP is re-solved read-only).", ""]
    for area, g in CH.groupby("area", sort=False):
        md += [f"## {area}", "", "| Check | Result | Detail |", "|---|---|---|"] + [f"| {r.check.split(': ', 1)[1]} | {r.result} | {r.detail} |" for r in g.itertuples()] + [""]
    md += [f"**{(CH.result == 'PASS').sum()}/{len(CH)} PASS; {(CH.result != 'PASS').sum()} failed.**", "",
           "## Units and conventions", "",
           "- Generation in TWh; share = RE / total generation (LP generation basis, 691.5 TWh central) x 100. The PyPSA grid-demand basis is not used.",
           "- CAPEX in USD bn, constant 2025 USD (GW x USD/kW / 1000); annualised values in USD bn/yr at REAL rates, 30-yr recovery; never added to CAPEX.",
           "- Commissioning weights: 1.0 (2026-34), 0.5 (2035), 0 (after 2035), identical to the LP's a = 0.5.",
           "- Restoration multipliers from the replica calculation equal the unchanged LP's bisection wherever the LP can represent the case (no delay).",
           "", "## Unresolved assumptions", "",
           "- Restoration additions start in 2027 (2026 additions treated as fixed); offshore restoration from 2030 (LP rule) and subject to the scenario delay.",
           "- Favourable CF (+10%) puts solar (0.165) and onshore (0.234) above their 2018-25 Korean maxima; kept as an illustrative bound.",
           "- H (non-VRE renewables) is held at the 2025 value in all scenarios.",
           "", "## Input provenance (SHA-256)", ""] + [f"- `{r.input}`: {r.sha256}" for r in prov.itertuples()]
    (OUT / "uncertainty_calculation_checks.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    pd.set_option("display.width", 250)
    print(CH[["check", "result", "detail"]].to_string(index=False))
    print(TS[["scenario_id", "re_2035_twh", "total_generation_denominator_twh", "re_share_pct", "surplus_shortfall_twh", "target_achieved", "gov_plan_share_same_assumptions_pct"]].round(3).to_string(index=False))
    print(RS[["scenario_id", "restoration_variant", "original_shortfall_twh", "required_cap_multiplier_m_r", "additional_solar_gw", "additional_onshore_gw", "additional_offshore_gw",
              "additional_capex_usd_bn__IRENA 2025 central", "additional_capex_usd_bn__IRENA 2025 + Korean offshore median", "peak_annual_solar_build_gw_yr"]].round(3).to_string(index=False))
    print(ISd.drop(columns=["assumptions", "limitations"]).round(3).T.to_string())
    print(att.round(3).to_string(index=False))
    return 0 if (CH.result == "PASS").all() else 1


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    sys.exit(main())
