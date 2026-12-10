#!/usr/bin/env python
"""Section 3.6: combined technological and economic adverse scenario for the 30% renewable target in 2035.

How robust is the accelerated construction pathway (30% of 691.5 TWh = 207.45 TWh in 2035) when the following happen together?
  TECHNOLOGICAL stress (changes physical 2035 generation in the fixed-capacity annual model):
    * new offshore wind commissioned one year late (every new offshore vintage, incl. restoration offshore);
    * onshore and offshore wind capacity factors 10% lower in RELATIVE terms (x 0.9), applied to all wind capacity
      operating in 2035 (existing K0 and new).
  ECONOMIC stress (changes costs and revenues only; it does NOT change generation in this model):
    * offshore CAPEX at the Korean project median (about 4,550 US$/kW, 2025 USD) instead of the IRENA 2025 benchmark;
    * wind auction bids at 85% of the ceiling, applied to the BID before the REC-weight contract formula.

Read-only use of the existing, validated code:
  src/korea2035/integrated (annual LP), scripts/economics/phase1_investment.py (precise m*, schedules, CAPEX),
  scripts/phase5_uncertainty.py (generation accounting gen(), w(), ops_and_deferred(), restore()),
  scripts/economics/phase3_lcoe.py + phase3_revenue_benchmarks.py (LCOE, levelised revenue, IRR, REC-weight formula),
  scripts/economics/phase3_financing_sensitivity_moon2025.py (Table 4 case wiring, Moon et al. real rate).
Writes ONLY to results/section3_6_combined_adverse/. No preliminary reference value is used in any calculation; they
appear only in reference_comparison.csv.
"""
from __future__ import annotations

import hashlib
import importlib.util
import re
import subprocess
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import brentq, linprog

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts/economics"))
from korea2035.integrated import data as D  # noqa: E402
from korea2035.integrated.data import HOURS, TECHS, THETA, YEARS  # noqa: E402


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, REPO / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


P5 = _load("phase5_uncertainty_ro", "scripts/phase5_uncertainty.py")
P1 = P5.P1
import phase3_lcoe as L  # noqa: E402
import phase3_revenue_benchmarks as RB  # noqa: E402
import phase3_financing_sensitivity_moon2025 as MS  # noqa: E402

OUT = REPO / "results/section3_6_combined_adverse"
REL = "results/section3_6_combined_adverse"
E0 = 691.5
TARGET = THETA * E0
NAME = {"solar": "Solar PV", "onshore": "Onshore wind", "offshore": "Offshore wind"}
GROUP_OF = {"solar": "solar", "onshore": "wind", "offshore": "wind"}

# ---- stress definitions (the only scenario parameters introduced here)
DELAY_STRESS = {"offshore": 1}                       # years, new offshore only
CF_STRESS = {"onshore": 0.9, "offshore": 0.9}        # relative multipliers
RESTORE_START = P5.RESTORE_START                     # 2027 (2026 additions treated as fixed)

# ---- validated baseline (user-supplied, Section 3.3/3.5): used ONLY as reproduction assertions
BASELINE_VALIDATED = {"m_star": 1.3019144, "solar_gw": 49.516, "onshore_gw": 15.935, "offshore_gw": 22.645,
                      "cf_solar": 0.150208, "cf_onshore": 0.212784, "cf_offshore": 0.30}

# ---- preliminary reference values (user-supplied). NOT used in any calculation; compared in reference_comparison.csv
REFERENCE = [
    ("technological", "One-year offshore delay: RE 2035 (TWh)", 197.64, "D1", "re_twh"),
    ("technological", "One-year offshore delay: share (%)", 28.58, "D1", "share_pct"),
    ("technological", "10% lower wind output: RE 2035 (TWh)", 198.54, "C-wind", "re_twh"),
    ("technological", "10% lower wind output: share (%)", 28.71, "C-wind", "share_pct"),
    ("technological", "Combined technological stress: RE 2035 (TWh)", 189.72, "X", "re_twh"),
    ("technological", "Combined technological stress: share (%)", 27.44, "X", "share_pct"),
    ("technological", "Combined technological stress: shortfall (TWh)", 17.73, "X", "shortfall_twh"),
    ("restoration", "Option A: additional solar (GW)", 6.41, "A", "add_solar_gw"),
    ("restoration", "Option A: additional onshore (GW)", 2.87, "A", "add_onshore_gw"),
    ("restoration", "Option A: additional offshore (GW)", 2.24, "A", "add_offshore_gw"),
    ("restoration", "Option A: total additional (GW)", 11.53, "A", "add_total_gw"),
    ("restoration", "Option A: additional investment, mixed benchmark (US$ bn)", 17.29, "A", "capex_M"),
    ("restoration", "Option A: further acceleration above accelerated pathway (%)", 14.8, "A", "further_pct"),
    ("restoration", "Option A: total multiplier vs government plan", 1.4944, "A", "m_r"),
    ("restoration", "Option B: total additional (GW)", 12.62, "B", "add_total_gw"),
    ("restoration", "Option B: additional investment, mixed benchmark (US$ bn)", 10.15, "B", "capex_M"),
    ("restoration", "Option B: further acceleration above accelerated pathway (%)", 16.2, "B", "further_pct"),
    ("investment", "Accelerated pathway, mixed benchmark (US$ bn)", 151.62, "Accelerated (m*)", "M"),
    ("investment", "Restored pathway Option A, mixed benchmark (US$ bn)", 168.91, "Restored: Option A", "M"),
    ("investment", "Restored Option A above government plan, mixed benchmark (US$ bn)", 52.45, "Restored: Option A", "M_vs_plan"),
    ("economics", "Solar PV recovery at 8% real (%)", 109, "S0", 0.08),
    ("economics", "Solar PV recovery at 2.45% real (%)", 165, "S0", "rA"),
    ("economics", "Onshore stressed recovery at 8% real (%)", 72, "N-X", 0.08),
    ("economics", "Onshore stressed recovery at 2.45% real (%)", 112, "N-X", "rA"),
    ("economics", "Offshore stressed recovery at 8% real (%)", 60, "F-X", 0.08),
    ("economics", "Offshore stressed recovery at 2.45% real (%)", 90, "F-X", "rA"),
    ("economics", "Offshore stressed break-even real IRR (%)", 1.07, "F-X", "irr"),
    ("economics", "Offshore unstressed (Korean median) break-even real IRR (%)", 5.14, "F0", "irr"),
]

CHECKS: list[dict] = []


def ck(area: str, name: str, ok: bool, detail: str = "") -> bool:
    CHECKS.append({"area": area, "check": name, "result": "PASS" if ok else "FAIL", "detail": detail})
    return bool(ok)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ===================================================================== 1. baseline (authoritative LP, re-solved)
def baseline() -> dict:
    I = D.load(REPO)
    m_star = P1.refine_m(I)
    A_, B_ = P1.solve(I, 1.0), P1.solve(I, m_star)
    cfg = B_["config"]
    b = dict(I=I, m_star=m_star, SA=A_["min_gw"]["schedule"].copy(), SB=B_["min_gw"]["schedule"].copy(), cfg=cfg,
             cf0=dict(cfg.cf), h=cfg.h, k0=dict(cfg.k0), caps=cfg.envelope, groups=cfg.groups, plan_cfg=A_["config"],
             re_lp=float(B_["min_gw"]["summary"]["re_achieved_twh"]), re_plan_lp=float(A_["min_gw"]["summary"]["re_achieved_twh"]))
    SB, cf0, h, k0 = b["SB"], b["cf0"], b["h"], b["k0"]
    g = P5.gen(SB, cf0, h, k0)
    V = BASELINE_VALIDATED
    ck("baseline", "Total 2035 generation fixed at 691.5 TWh; target = 30% = 207.45 TWh", abs(cfg.e_2035 - E0) < 1e-9 and abs(TARGET - 207.45) < 1e-9,
       f"e_2035 = {cfg.e_2035}; target = {TARGET:.6f}")
    ck("baseline", "Accelerated pathway delivers 207.45 TWh (LP and independent recomputation)", abs(g - TARGET) < 1e-5 and abs(g - b["re_lp"]) < 1e-9
       and abs(P1.generation_recompute(cfg, SB) - g) < 1e-9, f"recomputed {g:.7f} TWh; LP {b['re_lp']:.7f}")
    ck("baseline", "Construction multiplier m* = 1.3019144 (30.19% above government-plan rates)", abs(m_star - V["m_star"]) < 5e-7,
       f"m* = {m_star:.9f} ({100 * (m_star - 1):.2f}%)")
    for t in TECHS:
        ck("baseline", f"Additional {NAME[t]} 2026-2035 = {V[t + '_gw']} GW", abs(SB[t].sum() - V[t + "_gw"]) < 5e-4, f"{SB[t].sum():.4f} GW")
        ck("baseline", f"{NAME[t]} capacity factor = {V['cf_' + t]}", abs(cf0[t] - V["cf_" + t]) < 5e-7, f"{cf0[t]:.7f}")
    an = pd.read_csv(P5.PH1 / "annual_capex.csv")
    an = an[(an.objective == "min_gw") & (an.cost_scenario == "IRENA2025_central") & (an.scenario == "accelerated")]
    p = an.pivot(index="year", columns="technology", values="new_capacity_gw")[TECHS]
    ck("baseline", "Re-solved accelerated schedule equals committed Phase One annual_capex.csv", float((p - SB).abs().max().max()) < 1e-9)
    slack = max(max(abs(SB.at[y, "solar"] - m_star * b["caps"]["solar"][k]), abs(SB.at[y, "onshore"] + SB.at[y, "offshore"] - m_star * b["caps"]["wind"][k]))
                for k, y in enumerate(YEARS))
    ck("baseline", "Accelerated schedule fills m* x caps in every year (zero construction headroom)", slack < 1e-5, f"max |slack| = {slack:.1e} GW")
    ck("baseline", "Unnamed offshore admissible only from 2030 (model rule)", cfg.allow_unnamed["offshore"] == 2030 and float(SB.loc[:2029, "offshore"].abs().max()) < 1e-12)
    ck("baseline", "2035 additions weighted 0.5 (half-year), 2026-2034 weighted 1", P5.w(2035) == 0.5 and P5.w(2034) == 1.0 and P5.w(2036) == 0.0 and cfg.a == 0.5)
    return b


# ===================================================================== 2. technological stress
def cf_with(cf0: dict, mult: dict) -> dict:
    return {t: cf0[t] * mult.get(t, 1.0) for t in TECHS}


def gen_by_tech(sched: pd.DataFrame, cf: dict, k0: dict, delay: dict) -> dict:
    """TWh by technology, using the Phase 5 (= LP) weight function w(y + delay)."""
    out = {}
    for t in TECHS:
        new = sum(sched.at[y, t] * P5.w(y + delay.get(t, 0)) for y in YEARS)
        out[t] = {"existing_twh": HOURS * cf[t] * k0[t], "new_twh": HOURS * cf[t] * new, "total_twh": HOURS * cf[t] * (k0[t] + new)}
    return out


TECH_SCEN = [
    ("T0", "Accelerated central pathway", {}, {}),
    ("D1", "One-year offshore commissioning delay", DELAY_STRESS, {}),
    ("C-wind", "10% lower wind output (relative, onshore and offshore)", {}, CF_STRESS),
    ("X", "Combined technological stress (delay + lower wind output)", DELAY_STRESS, CF_STRESS),
]


def technological(b: dict) -> dict:
    SB, cf0, h, k0 = b["SB"], b["cf0"], b["h"], b["k0"]
    rows, trows = [], []
    gt = {}
    for sid, lab, dl, cm in TECH_SCEN:
        cf = cf_with(cf0, cm)
        g = P5.gen(SB, cf, h, k0, dl)
        bt = gen_by_tech(SB, cf, k0, dl)
        gt[sid] = bt
        op, de = P5.ops_and_deferred(SB, dl)
        r = {"scenario_id": sid, "scenario": lab, "stress_type": "technological (changes physical generation)",
             "offshore_commissioning_delay_yr": dl.get("offshore", 0), **{f"cf_{t}": cf[t] for t in TECHS},
             "fixed_renewables_twh": h, **{f"{t}_twh": bt[t]["total_twh"] for t in TECHS},
             "re_twh": g, "total_generation_twh": E0, "share_pct": 100 * g / E0, "target_twh": TARGET,
             "shortfall_twh": max(TARGET - g, 0.0), "shortfall_pp": max(30.0 - 100 * g / E0, 0.0), "target_met": g >= TARGET - 1e-6,
             **{f"{t}_built_new_gw": SB[t].sum() for t in TECHS}, **{f"{t}_new_operating_by_2035_gw": op[t] for t in TECHS},
             **{f"{t}_new_commissioned_after_2035_gw": de[t] for t in TECHS},
             "result_class": "original model output" if sid == "T0" else "independent reconstruction (LP accounting, mechanical stress on fixed schedule)"}
        rows.append(r)
        ck("technological", f"{sid}: sum of technology generation + fixed renewables equals P5.gen", abs(h + sum(bt[t]["total_twh"] for t in TECHS) - g) < 1e-9)
        for t in TECHS:
            trows.append({"scenario_id": sid, "technology": NAME[t], "capacity_factor": cf[t], "existing_k0_gw": k0[t],
                          "new_built_gw": SB[t].sum(), "new_operating_by_2035_gw": op[t], "existing_twh": bt[t]["existing_twh"],
                          "new_twh": bt[t]["new_twh"], "total_twh": bt[t]["total_twh"]})
        trows.append({"scenario_id": sid, "technology": "Fixed renewables (hydro, bio, marine)", "total_twh": h})
    S = pd.DataFrame(rows).set_index("scenario_id")
    T = pd.DataFrame(trows)
    base = T[T.scenario_id == "T0"].set_index("technology").total_twh
    T["change_vs_central_twh"] = T.apply(lambda r: r.total_twh - base[r.technology], axis=1)

    # ---- attribution (direct calculation; interaction = combined - single effects)
    g0, gD, gC, gX = (S.at[i, "re_twh"] for i in ("T0", "D1", "C-wind", "X"))
    dD, dC, dX = gD - g0, gC - g0, gX - g0
    inter = dX - dD - dC
    # analytic interaction: delayed offshore output would have been produced at the lower CF -> loss smaller by (1 - 0.9) x delay loss
    delay_loss_central = HOURS * cf0["offshore"] * sum(SB.at[y, "offshore"] * (P5.w(y) - P5.w(y + 1)) for y in YEARS)
    inter_analytic = (1 - CF_STRESS["offshore"]) * delay_loss_central
    A = pd.DataFrame([
        {"component": "Offshore commissioning delay alone (central CFs)", "twh": dD, "method": "D1 - T0"},
        {"component": "Lower wind output alone (no delay)", "twh": dC, "method": "C-wind - T0"},
        {"component": "Interaction (delayed offshore would have run at the lower CF)", "twh": inter, "method": "X - T0 - (D1 - T0) - (C-wind - T0)"},
        {"component": "Combined technological stress (calculated directly)", "twh": dX, "method": "X - T0"},
        {"component": "Sequential: delay first (central CF), then CF on delayed schedule", "twh": gX - gD, "method": "X - D1 (CF step after delay)"},
        {"component": "Sequential: CF first, then delay at stressed CF", "twh": gX - gC, "method": "X - C-wind (delay step after CF)"},
    ])
    A["pct_of_combined"] = 100 * A.twh / dX
    ck("technological", "Combined stress calculated directly; interaction equals analytic +(1 - 0.9) x delay loss", abs(inter - inter_analytic) < 1e-9,
       f"interaction {inter:+.4f} TWh = 0.1 x {delay_loss_central:.4f}")
    ck("technological", "Combined stress is NOT the sum of single effects (interaction non-zero)", abs(inter) > 1e-6, f"sum of singles {dD + dC:.4f} vs combined {dX:.4f}")
    ck("technological", "Delay loss = 8.76 x CF_off x 0.5 x (add_2034 + add_2035)",
       abs(-dD - HOURS * cf0["offshore"] * 0.5 * (SB.at[2034, "offshore"] + SB.at[2035, "offshore"])) < 1e-9)
    ck("technological", "Delay shifts only offshore; built capacity unchanged; operating + deferred = built",
       all(abs(S.at["X", f"{t}_new_operating_by_2035_gw"] + S.at["X", f"{t}_new_commissioned_after_2035_gw"] - SB[t].sum()) < 1e-12 for t in TECHS)
       and S.at["X", "solar_new_commissioned_after_2035_gw"] == 0 and S.at["X", "onshore_new_commissioned_after_2035_gw"] == 0)
    ck("technological", "CF reduction is relative (x 0.9): onshore 0.191506, offshore 0.27", abs(S.at["X", "cf_onshore"] - 0.9 * cf0["onshore"]) < 1e-15
       and abs(S.at["X", "cf_offshore"] - 0.27) < 1e-15 and S.at["X", "cf_solar"] == cf0["solar"])
    ck("technological", "Phase Two/Phase Five D1 reconciles (delay_sensitivity.csv)",
       abs(gD - pd.read_csv(P5.PH2 / "delay_sensitivity.csv").set_index("case").at["offshore commissioning +1 yr", "re_2035_twh"]) < 1e-9)
    ck("technological", "Phase Five C-wind reconciles (technological_sensitivity.csv)",
       abs(gC - pd.read_csv(P5.OUT / "technological_sensitivity.csv").set_index("scenario_id").at["C-wind", "re_2035_twh"]) < 1e-9)
    return {"S": S, "T": T, "A": A, "cf_x": cf_with(cf0, CF_STRESS), "short": TARGET - gX, "delay_loss_central": delay_loss_central}


# ===================================================================== 3. restoration
OBJECTIVE = ("Lexicographic, identical to Phase Five restore(): (1) minimise the UNIFORM increase in every annual construction allowance "
             "(solar group; combined onshore+offshore wind group) above the accelerated multiplier m*, from 2027, such that 2035 RE >= 207.45 TWh "
             "under the stressed CFs and offshore delay; (2) at that multiplier, minimise total additional GW. CAPEX is NOT in the objective: "
             "this is a minimum-acceleration rule, not a least-cost optimisation.")
OPTIONS = {"A": ("Option A: solar, onshore and offshore wind", ("solar", "onshore", "offshore")),
           "B": ("Option B: solar and onshore wind only (alternative scenario)", ("solar", "onshore"))}


def independent_restoration_lp(cf: dict, caps: dict, short: float, delay: dict, techs, cost: dict, start=RESTORE_START) -> dict:
    """Independent formulation with the multiplier increment dm as a DECISION VARIABLE:
       stage 1: min dm  s.t. sum val*x >= short, sum_{t in grp} x_{t,y} <= dm * cap_{grp,y};
       stage 2: dm fixed; (a) min sum x [GW], (b) min sum cost*x [CAPEX] (diagnostic)."""
    val = lambda t, y: HOURS * cf[t] * P5.w(y + delay.get(t, 0))
    var = [(t, y) for t in TECHS for y in YEARS if y >= start and t in techs and not (t == "offshore" and y < 2030)]
    n = len(var)
    rows, rhs = [[-val(t, y) for t, y in var] + [0.0]], [-short]
    for k, y in enumerate(YEARS):
        if y < start:
            continue
        for grp, members in (("solar", ["solar"]), ("wind", ["onshore", "offshore"])):
            r = [1.0 if (t in members and yy == y) else 0.0 for t, yy in var]
            if any(r):
                rows.append(r + [-caps[grp][k]])
                rhs.append(0.0)
    A, bvec = np.array(rows), np.array(rhs)
    s1 = linprog(np.r_[np.zeros(n), 1.0], A_ub=A, b_ub=bvec, bounds=[(0, None)] * (n + 1), method="highs")
    dm = float(s1.x[-1])
    out = {"dm": dm, "status": s1.status}
    bnd = [(0, None)] * n + [(0, dm * (1 + 1e-9) + 1e-12)]
    b2 = bvec.copy()
    b2[0] = -short * (1 - 1e-12)
    for lab, c in (("min_gw", np.r_[np.ones(n), 0.0]), ("min_capex", np.r_[[cost[t] for t, _ in var], 0.0])):
        s2 = linprog(c, A_ub=A, b_ub=b2, bounds=bnd, method="highs")
        out[lab] = {(t, y): float(x) for (t, y), x in zip(var, s2.x[:-1])}
        out[lab + "_status"] = s2.status
    return out


def restoration(b: dict, tech: dict, cost_M: dict) -> dict:
    SB, cf0, h, k0, caps, m_star = b["SB"], b["cf0"], b["h"], b["k0"], b["caps"], b["m_star"]
    cfx, short = tech["cf_x"], tech["short"]
    g_stressed = P5.gen(SB, cfx, h, k0, DELAY_STRESS)
    res, by_year_rows, util_rows = {}, [], []
    hist = historical_peaks()
    for key, (lab, techs) in OPTIONS.items():
        R = P5.restore(cfx, caps, m_star, short, DELAY_STRESS, techs=techs, start=RESTORE_START)
        ind = independent_restoration_lp(cfx, caps, short, DELAY_STRESS, techs, cost_M)
        add = pd.DataFrame(0.0, index=YEARS, columns=TECHS)
        for (t, y), x in R["by_year"].items():
            add.at[y, t] = x
        restored = SB + add
        g_r = P5.gen(restored, cfx, h, k0, DELAY_STRESS)
        m_r = R["m_r"]
        ck("restoration", f"{key}: P5.restore solved", R["status"] == "solved", R["status"])
        ck("restoration", f"{key}: independent LP (dm as decision variable) reproduces m_r", abs(m_star + ind["dm"] - m_r) < 1e-7,
           f"restore {m_r:.8f}; independent {m_star + ind['dm']:.8f}")
        ck("restoration", f"{key}: independent min-GW allocation equals restore() allocation",
           max(abs(ind["min_gw"].get((t, y), 0.0) - add.at[y, t]) for t in TECHS for y in YEARS) < 1e-5)
        dcap = max(abs(ind["min_capex"].get((t, y), 0.0) - add.at[y, t]) for t in TECHS for y in YEARS)
        ck("restoration", f"{key}: min-CAPEX at the same multiplier gives the same allocation (allocation forced at minimum acceleration)", dcap < 1e-5,
           f"max |difference| = {dcap:.2e} GW")
        ck("restoration", f"{key}: restored 2035 RE >= 207.45 TWh (independent recomputation with P5.gen, stressed CF + delay)", g_r >= TARGET - 1e-6, f"{g_r:.6f} TWh")
        ck("restoration", f"{key}: no restoration additions before {RESTORE_START}; no offshore before 2030; only permitted technologies",
           float(add.loc[:RESTORE_START - 1].abs().max().max()) == 0 and float(add.loc[:2029, "offshore"].abs().max()) == 0
           and all(add[t].sum() == 0 for t in TECHS if t not in techs))
        viol = 0
        for k, y in enumerate(YEARS):
            for grp, members in b["groups"].items():
                plan_cap = caps[grp][k]
                built_acc = float(sum(SB.at[y, t] for t in members))
                built_res = float(sum(restored.at[y, t] for t in members))
                ok_r = built_res <= m_r * plan_cap * (1 + 1e-9) + 1e-9
                exceeds = built_res > m_star * plan_cap + 1e-6
                viol += int(exceeds)
                util_rows.append({"option": key, "year": y, "construction_group": grp, "plan_cap_gw_yr": plan_cap, "accelerated_cap_m_star_gw_yr": m_star * plan_cap,
                                  "restoration_cap_m_r_gw_yr": m_r * plan_cap, "accelerated_build_gw": built_acc, "restored_build_gw": built_res,
                                  "utilisation_of_plan_cap": built_res / plan_cap, "utilisation_of_m_star_cap": built_res / (m_star * plan_cap),
                                  "utilisation_of_m_r_cap": built_res / (m_r * plan_cap), "exceeds_accelerated_limit": exceeds, "within_m_r_limit": ok_r})
                if not ok_r:
                    ck("restoration", f"{key}: {grp} {y} within m_r x cap", False)
            for t in TECHS:
                d = DELAY_STRESS.get(t, 0)
                by_year_rows.append({"option": key, "year_built": y, "technology": NAME[t], "accelerated_build_gw": SB.at[y, t], "restoration_build_gw": add.at[y, t],
                                     "total_build_gw": restored.at[y, t], "commissioning_year": y + d, "weight_in_2035": P5.w(y + d),
                                     "restoration_twh_2035": HOURS * cfx[t] * P5.w(y + d) * add.at[y, t]})
        ck("restoration", f"{key}: every year within m_r x plan caps", all(r["within_m_r_limit"] for r in util_rows if r["option"] == key))
        res[key] = {"label": lab, "techs": techs, "m_r": m_r, "add": add, "restored": restored, "g_r": g_r, "g_stressed": g_stressed,
                    "years_exceeding_m_star": viol, "peak_solar": float(restored.loc[RESTORE_START:, "solar"].max()),
                    "peak_wind": float((restored.onshore + restored.offshore).loc[RESTORE_START:].max()),
                    "peak_offshore": float(restored.offshore.max()), "hist": hist, "independent": ind}
    return {"opt": res, "by_year": pd.DataFrame(by_year_rows), "util": pd.DataFrame(util_rows)}


def historical_peaks() -> dict:
    d = pd.read_csv(REPO / "data/processed/korea_capacity_2000_2025.csv")
    out = {}
    for lab, tech in (("solar", "solar"), ("wind", "aggregate:wind_energy"), ("offshore", "offshore_wind"), ("onshore", "onshore_wind")):
        s = d[d.technology == tech].dropna(subset=["annual_net_additions_gw"])
        i = s.annual_net_additions_gw.idxmax()
        out[lab] = (float(s.at[i, "annual_net_additions_gw"]), int(s.at[i, "year"]))
    return out


# ===================================================================== 4. delivery evidence (register reconciliation)
def delivery_evidence(b: dict, rest: dict, tech: dict) -> pd.DataFrame:
    rec = pd.read_csv(REPO / "results/section3_5_economic_feasibility/phase3_revenue_lcoe_delivery/offshore_reconciliation.csv").set_index("item")
    pipe = pd.read_csv(P5.PH2 / "offshore_pipeline_by_highest_milestone.csv").set_index("highest_milestone")
    reg = pd.read_csv(REPO / "results/phase2/2026-11-2b/phase2b/project_classification.csv")
    reg = reg[(reg.role == "asset_phase") & reg.status_class.isin(["pipeline", "status_unknown"])]
    ver = float(rec.at["= milestone-supported new pipeline (counted once per project)", "capacity_gw"])
    cons = float(rec.at["construction documented (highest milestone)", "capacity_gw"])
    fin = float(rec.at["of which financing commitment documented (F1)", "capacity_gw"])
    SB = b["SB"]
    rows = []
    op_x = P5.ops_and_deferred(SB, DELAY_STRESS)[0]
    for t, regtech in (("solar", "solar_utility"), ("onshore", "onshore_wind"), ("offshore", "offshore_wind")):
        r = reg[reg.technology == regtech]
        tiers = r.groupby("delivery_rank").confirmed_mw.sum() / 1000
        for key in ("A", "B"):
            o = rest["opt"][key]
            req = SB[t].sum() + o["add"][t].sum()
            if t == "offshore":
                supported = ver
                note = (f"milestone-supported new offshore (construction {cons:.4f} GW + auction/offtake {ver - cons:.4f} GW; financing documented {fin:.2f} GW), "
                        "offshore_reconciliation.csv; permitting-only 4.448 GW and early-stage 3.909 GW are not counted as delivery evidence")
            else:
                supported = float(tiers.loc[tiers.index <= 2].sum()) if len(tiers) else 0.0
                note = ("register covers large/utility projects only (distributed solar is not registered); pipeline rows with construction or auction/offtake "
                        "milestones (delivery_rank <= 2), project_classification.csv")
            rows.append({"option": key, "technology": NAME[t], "accelerated_new_gw": SB[t].sum(), "restoration_new_gw": o["add"][t].sum(),
                         "required_new_gw_2026_2035": req, "operating_by_2035_under_delay_gw": op_x[t] + o["add"][t].sum(),
                         "register_pipeline_any_status_gw": float(tiers.sum()) if len(tiers) else 0.0,
                         "register_permitting_or_earlier_gw": float(tiers.loc[tiers.index >= 3].sum()) if len(tiers) else 0.0,
                         "evidence_supported_gw": supported, "unidentified_or_unverified_gw": max(req - supported, 0.0),
                         "unverified_share_pct": 100 * max(req - supported, 0.0) / req if req > 0 else np.nan,
                         "restoration_capacity_identified_gw": 0.0, "evidence_basis": note})
    E = pd.DataFrame(rows)
    ck("delivery", "Offshore milestone-supported pipeline read from register reconciliation (5.0068 GW)", abs(ver - P5.VERIFIED_NEW_OFFSHORE_GW) < 1e-9, f"{ver:.4f} GW")
    ck("delivery", "Model B portfolio contains no named projects (all restoration capacity unidentified)", b["cfg"].projects is None or len(b["cfg"].projects) == 0)
    return E


# ===================================================================== 5. investment
def benchmarks(b: dict) -> dict:
    I_e = L.inputs()
    k_med = float(L.val(I_e, "capex_Korean_offshore_median", "offshore"))
    k_p1 = P1.korean_offshore_benchmark()[1]
    ck("investment", "Korean offshore median: model input equals Phase One derivation (2025 USD/kW)", abs(k_med - k_p1) < 1e-6, f"{k_med:.4f} vs {k_p1:.4f}")
    ck("investment", "IRENA 2025 unit costs identical in Phase One and LCOE inputs (2025 USD/kW)",
       all(abs(P1.IRENA_2025[t] - L.val(I_e, "capex_IRENA2025", t)) < 1e-12 for t in TECHS))
    return {"M": {**P1.IRENA_2025, "offshore": k_med}, "I": dict(P1.IRENA_2025)}


BENCH_LABEL = {"M": "Mixed: IRENA 2025 solar/onshore + Korean offshore median (2025 USD)", "I": "IRENA 2025 central, all technologies (2025 USD)"}


def investment(b: dict, rest: dict, B: dict, r_a: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    paths = {"Government plan (m = 1)": b["SA"], "Accelerated (m*)": b["SB"],
             "Restored: Option A": rest["opt"]["A"]["restored"], "Restored: Option B": rest["opt"]["B"]["restored"]}
    capex = lambda S, c: sum(float(S[t].sum()) * c[t] for t in TECHS) / 1000
    rows = []
    for bk, cost in B.items():
        gov, acc = capex(paths["Government plan (m = 1)"], cost), capex(paths["Accelerated (m*)"], cost)
        for pn, S in paths.items():
            tot = capex(S, cost)
            de = P5.ops_and_deferred(S, DELAY_STRESS)[1]
            rows.append({"benchmark": bk, "benchmark_label": BENCH_LABEL[bk], "price_year": "2025 USD", "pathway": pn,
                         **{f"{t}_new_gw": float(S[t].sum()) for t in TECHS}, **{f"{t}_unit_cost_usd_per_kw": cost[t] for t in TECHS},
                         **{f"{t}_capex_usd_bn": float(S[t].sum()) * cost[t] / 1000 for t in TECHS},
                         "total_capex_usd_bn": tot, "vs_government_plan_usd_bn": tot - gov, "vs_accelerated_usd_bn": tot - acc,
                         "capex_commissioned_after_2035_under_delay_usd_bn": sum(de[t] * cost[t] for t in TECHS) / 1000,
                         "annual_capital_charge_8pct_usd_bn_yr": tot * L.P2.crf(0.08, 30), "annual_capital_charge_2p45pct_usd_bn_yr": tot * L.P2.crf(r_a, 30),
                         "note": "CAPEX = sum GW x USD/kW / 1000, undiscounted constant 2025 USD; annual capital charges are 30-yr real annuities of the SAME CAPEX "
                                 "(financing cost view), NOT additional upfront investment"})
    IV = pd.DataFrame(rows)
    inc = pd.read_csv(P5.PH1 / "incremental_investment.csv").set_index(["cost_scenario", "technology"])
    for bk, pid in (("M", "IRENA2025_with_Korean_offshore_median_2025USD"), ("I", "IRENA2025_central")):
        x = IV[IV.benchmark == bk].set_index("pathway")
        ck("investment", f"Benchmark {bk}: government-plan and accelerated CAPEX reconcile with Phase One incremental_investment.csv",
           abs(x.at["Government plan (m = 1)", "total_capex_usd_bn"] - inc.at[(pid, "Total"), "gov_plan_capex_usd_bn"]) < 1e-6
           and abs(x.at["Accelerated (m*)", "total_capex_usd_bn"] - inc.at[(pid, "Total"), "accelerated_capex_usd_bn"]) < 1e-6,
           f"{x.at['Government plan (m = 1)', 'total_capex_usd_bn']:.3f} / {x.at['Accelerated (m*)', 'total_capex_usd_bn']:.3f} US$ bn")
    ck("investment", "Every investment row uses a single benchmark and one price year (2025 USD)", IV.groupby("pathway").benchmark.nunique().eq(2).all()
       and set(IV.price_year) == {"2025 USD"})
    # ---- decomposition: capacity at IRENA prices + offshore unit-cost premium (sums to the mixed-benchmark difference)
    prem = B["M"]["offshore"] - B["I"]["offshore"]
    comps = [("Restored: Option A", "Accelerated (m*)"), ("Restored: Option B", "Accelerated (m*)"), ("Accelerated (m*)", "Government plan (m = 1)"),
             ("Restored: Option A", "Government plan (m = 1)"), ("Restored: Option B", "Government plan (m = 1)")]
    drow = []
    for a, z in comps:
        dGW = {t: float(paths[a][t].sum() - paths[z][t].sum()) for t in TECHS}
        cap_eff = sum(dGW[t] * B["I"][t] for t in TECHS) / 1000
        prem_eff = dGW["offshore"] * prem / 1000
        dM = capex(paths[a], B["M"]) - capex(paths[z], B["M"])
        ck("investment", f"Decomposition closes: {a} - {z}", abs(cap_eff + prem_eff - dM) < 1e-9)
        drow.append({"comparison": f"{a} minus {z}", **{f"delta_{t}_gw": dGW[t] for t in TECHS},
                     "1_more_capacity_at_IRENA_unit_cost_usd_bn": cap_eff, "2_offshore_unit_cost_premium_usd_bn": prem_eff,
                     "total_mixed_benchmark_usd_bn": dM, "total_IRENA_benchmark_usd_bn": cap_eff,
                     "3a_annual_capital_charge_8pct_real_usd_bn_yr": dM * L.P2.crf(0.08, 30),
                     "3b_annual_capital_charge_2p45pct_real_usd_bn_yr": dM * L.P2.crf(r_a, 30),
                     "note": "component 3 is the 30-yr real annuity of the mixed-benchmark CAPEX difference: a financing-cost view, not added to components 1-2"})
    for pn in paths:
        drow.append({"comparison": f"Level: offshore unit-cost premium embedded in {pn}", "delta_offshore_gw": float(paths[pn]["offshore"].sum()),
                     "2_offshore_unit_cost_premium_usd_bn": float(paths[pn]["offshore"].sum()) * prem / 1000,
                     "note": f"offshore GW x ({B['M']['offshore']:.2f} - {B['I']['offshore']:.0f}) US$/kW"})
    return IV, pd.DataFrame(drow)


# ===================================================================== 6. project economics
ECON_CASES = [
    # id, technology, cost set, revenue case, CF multiplier, delay variant, group, description
    ("S0", "solar", "LBNL-Korea", "SOL-AWARD-W1.0", 1.0, None, "baseline (Table 4) = stressed: no solar stress", "Solar: 2026 R1 award average, weight 1.0"),
    ("S-IRENA", "solar", "IRENA", "SOL-AWARD-W1.0", 1.0, None, "cost-basis sensitivity", "Solar with IRENA 2025 CAPEX (investment benchmark)"),
    ("N0", "onshore", "LBNL-Korea", "ONS-CEIL-UB", 1.0, None, "baseline (Table 4)", "Onshore: ceiling bid, central CF"),
    ("N-cf", "onshore", "LBNL-Korea", "ONS-CEIL-UB", CF_STRESS["onshore"], None, "one factor: CF", "Onshore: CF x 0.9 only"),
    ("N-bid", "onshore", "LBNL-Korea", "ONS-CEIL-85", 1.0, None, "one factor: bid", "Onshore: bid at 85% of ceiling only"),
    ("N-X", "onshore", "LBNL-Korea", "ONS-CEIL-85", CF_STRESS["onshore"], None, "STRESSED (primary)", "Onshore: CF x 0.9 + bid at 85% of ceiling"),
    ("N0-IRENA", "onshore", "IRENA", "ONS-CEIL-UB", 1.0, None, "cost-basis sensitivity", "Onshore with IRENA 2025 CAPEX, unstressed"),
    ("N-X-IRENA", "onshore", "IRENA", "ONS-CEIL-85", CF_STRESS["onshore"], None, "cost-basis sensitivity", "Onshore with IRENA 2025 CAPEX, stressed"),
    ("F0", "offshore", "Korean-median", "OFF-CEIL-UB", 1.0, None, "baseline (Table 4, Korean median CAPEX)", "Offshore: ceiling bid, CF 0.30, Korean median CAPEX"),
    ("F0-LBNL", "offshore", "LBNL-Korea", "OFF-CEIL-UB", 1.0, None, "baseline (Table 4, LBNL-Korea CAPEX)", "Offshore: ceiling bid, LBNL-Korea CAPEX"),
    ("F0-IRENA", "offshore", "IRENA", "OFF-CEIL-UB", 1.0, None, "central CAPEX benchmark (scenario table)", "Offshore: ceiling bid, IRENA 2025 CAPEX"),
    ("F-cf", "offshore", "Korean-median", "OFF-CEIL-UB", CF_STRESS["offshore"], None, "one factor: CF", "Offshore: CF 0.27 only"),
    ("F-bid", "offshore", "Korean-median", "OFF-CEIL-85", 1.0, None, "one factor: bid", "Offshore: bid at 85% of ceiling only"),
    ("F-X", "offshore", "Korean-median", "OFF-CEIL-85", CF_STRESS["offshore"], None, "STRESSED (primary)", "Offshore: Korean median CAPEX + CF 0.27 + bid at 85% of ceiling"),
    ("F-X-LBNL", "offshore", "LBNL-Korea", "OFF-CEIL-85", CF_STRESS["offshore"], None, "cost-basis sensitivity", "Offshore stressed, LBNL-Korea CAPEX"),
    ("F-X-IRENA", "offshore", "IRENA", "OFF-CEIL-85", CF_STRESS["offshore"], None, "cost-basis sensitivity", "Offshore stressed CF and bid with IRENA CAPEX (isolates CAPEX stress)"),
    ("F-X-Da", "offshore", "Korean-median", "OFF-CEIL-85", CF_STRESS["offshore"], "D-a", "STRESSED + delay sensitivity", "Stressed offshore + 1-yr delay, whole project shifts"),
    ("F-X-Db", "offshore", "Korean-median", "OFF-CEIL-85", CF_STRESS["offshore"], "D-b", "STRESSED + delay sensitivity", "Stressed offshore + 1-yr delay, CAPEX on original schedule"),
]
BASE_OF = {"solar": "S0", "onshore": "N0", "offshore": "F0"}
DELAY_TIMING = {
    None: "Award/price-setting year y0; COD = y0 + lag (offshore lag 4: award 2026 -> COD 2030). CAPEX overnight at COD (no IDC; CFF excluded as in Table 4); "
          "O&M from COD; flat nominal contract price for 20 yr from COD; real merchant SMP yr 21-30; 30-yr life from COD; values in real 2025 USD at COD.",
    "D-a": "Whole project shifts one year: award unchanged (2026), CAPEX, COD (2031), O&M, 20-yr contract and 30-yr life all start one year later. "
           "Only financial effect: the flat NOMINAL contract price fixed at award erodes one more year in real terms before COD (lag 4 -> 5). "
           "Real CAPEX/O&M at COD unchanged.",
    "D-b": "CAPEX spent on the ORIGINAL schedule (as for COD 2030) but COD slips to 2031: capital is idle one year and carries one year of return "
           "(CAPEX x (1 + r) at COD; at the IRR in the IRR solve). O&M, the 20-yr contract and the 30-yr life start at the actual COD 2031 (lag 5). "
           "No pre-COD O&M, penalties, or lost revenue beyond the shifted start are modelled (no data).",
}


def econ_inputs(I, RC, tech, short, case, cf_mult, delay) -> dict:
    x = dict(MS._case_inputs(I, RC, tech, short, case))
    x["cf"] = x["cf"] * cf_mult
    x["lag"] = x["lag"] + (1 if delay in ("D-a", "D-b") else 0)
    x["carry"] = 1 if delay == "D-b" else 0
    return x


def lcoe_usd(x: dict, r: float) -> float:
    return L.lcoe(x["capex"] * (1 + r) ** x["carry"], x["fom"], x["vom"], x["cf"], r, x["n"])


def project_irr(x: dict) -> tuple[float, str]:
    """Real pre-tax break-even project IRR recomputed from the (possibly stressed) cash flows."""
    if x["carry"] == 0:
        return L.breakeven_rate(x["P"], x["y0"], x["lag"], x["infl"], x["n"], MS.CONTRACT_TERM, x["merchant"], x["capex"], x["fom"], x["vom"], x["cf"])
    f = lambda r: MS.lrev_usd(x, r) - lcoe_usd(x, r)
    if f(1e-6) < 0:
        return np.nan, "revenue below cost even at ~0% real"
    return brentq(f, 1e-6, 0.30, xtol=1e-10), "solved"


def npv_at_cod(x: dict, r: float) -> float:
    """Explicit annual real cash flows per kW (2025 USD), timeline relative to COD, as an independent IRR check:
       year -carry: -CAPEX; years 1..n: 8.76 CF (price_t - VOM) - FOM, price_t = flat nominal contract deflated (t <= 20) or real merchant SMP."""
    t = np.arange(1, x["n"] + 1)
    contract = x["P"] / (1 + x["infl"]) ** ((x["y0"] - 2025) + x["lag"] + (t - 1)) / L.FX_2025
    price = np.where(t <= MS.CONTRACT_TERM, contract, x["merchant"] / L.FX_2025)
    op = 8.76 * x["cf"] * (price - x["vom"]) - x["fom"]
    return float((op / (1 + r) ** t).sum() - x["capex"] * (1 + r) ** x["carry"])


def economics(r_a: float) -> pd.DataFrame:
    I = L.inputs()
    RC = RB.revenue_cases(RB.bench())
    rcx = RC.set_index("case_id")
    rows, irr = [], {}
    for cid, tech, short, case, cfm, dl, grp, desc in ECON_CASES:
        x = econ_inputs(I, RC, tech, short, case, cfm, dl)
        ir, flag = project_irr(x)
        irr[cid] = ir
        if flag == "solved":
            ck("economics", f"{cid}: NPV of explicit cash flows = 0 at the recomputed IRR", abs(npv_at_cod(x, ir)) < 1e-6 * x["capex"], f"IRR {100 * ir:.3f}%")
        for rl, r in (("8% real (illustrative)", 0.08), ("2.45% real (Moon et al. 4.5% nominal, Fisher)", r_a)):
            Lc, Rv = lcoe_usd(x, r), MS.lrev_usd(x, r)
            rows.append({"case_id": cid, "technology": NAME[tech], "group": grp, "description": desc, "cost_set": short, "capex_usd_per_kw_2025": x["capex"],
                         "fom_usd_per_kw_yr": x["fom"], "capacity_factor": x["cf"], "cf_multiplier": cfm, "revenue_case": case,
                         "bid_basis_krw_per_mwh": float(rcx.at[case, "bid_basis_krw_per_mwh"]), "rec_weight": float(rcx.at[case, "rec_weight"]),
                         "contract_price_nominal_krw_per_mwh": x["P"], "price_year_y0": x["y0"], "price_lag_to_cod_yr": x["lag"], "capex_carry_years": x["carry"],
                         "delay_variant": dl or "none", "cash_flow_timing": DELAY_TIMING[dl], "rate_label": rl, "real_discount_rate": r,
                         "lcoe_usd_per_mwh": Lc, "lrev_usd_per_mwh": Rv, "recovery_pct": 100 * Rv / Lc,
                         "breakeven_real_irr_pct": 100 * ir if flag == "solved" else np.nan, "irr_status": flag,
                         "hurdle_met": (ir >= r) if flag == "solved" else False,
                         "financing_assumption": "real discount rate on real cash flows; FCR not used as a discount rate",
                         "revenue_assumption": rcx.at[case, "label"] + "; 20-yr flat nominal contract deflated at 2%; real merchant SMP yr 21-30"})
    E = pd.DataFrame(rows)
    for col in ("lcoe_usd_per_mwh", "lrev_usd_per_mwh", "recovery_pct", "breakeven_real_irr_pct"):
        E[f"{col}_change_vs_baseline"] = E.apply(lambda r: r[col] - E[(E.case_id == BASE_OF[next(t for t in TECHS if NAME[t] == r.technology)]) & (E.rate_label == r.rate_label)][col].iloc[0], axis=1)
    # ---- checks
    for cid, label in (("S0", "Solar PV"), ("N0", "Onshore wind"), ("F0-LBNL", "Offshore wind (LBNL-Korea cost basis)"), ("F0", "Offshore wind (Korean project median cost basis)")):
        Lp, Rp, Ip = MS.PUBLISHED[label]
        e = E[(E.case_id == cid) & (E.real_discount_rate == 0.08)].iloc[0]
        ck("economics", f"Unstressed {cid} reproduces Table 4 at 8% (LCOE {Lp}, LREV {Rp}, IRR {Ip}%)",
           round(e.lcoe_usd_per_mwh, 2) == Lp and round(e.lrev_usd_per_mwh, 2) == Rp and round(e.breakeven_real_irr_pct, 2) == Ip,
           f"{e.lcoe_usd_per_mwh:.2f} / {e.lrev_usd_per_mwh:.2f} / {e.breakeven_real_irr_pct:.2f}%")
    mr = pd.read_csv(REPO / "results/section3_5_economic_feasibility/financing_sensitivity_moon2025/financing_sensitivity_results.csv")
    mr = mr[mr.scenario.str.startswith("A:")].set_index("technology")
    for cid, label in (("S0", "Solar PV"), ("N0", "Onshore wind"), ("F0", "Offshore wind (Korean project median cost basis)")):
        e = E[(E.case_id == cid) & (E.real_discount_rate == r_a)].iloc[0]
        ck("economics", f"Unstressed {cid} at 2.45% reproduces the Moon et al. Scenario A output", abs(e.lcoe_usd_per_mwh - mr.at[label, "lcoe_usd_per_mwh"]) < 1e-9
           and abs(e.lrev_usd_per_mwh - mr.at[label, "lrev_usd_per_mwh"]) < 1e-9)
    floor = RB.bval(RB.bench(), "PARAM-SCORE-FLOOR")
    for t, ub, c85 in (("onshore", "ONS-CEIL-UB", "ONS-CEIL-85"), ("offshore", "OFF-CEIL-UB", "OFF-CEIL-85")):
        ceil_, w = rcx.at[ub, "bid_basis_krw_per_mwh"], rcx.at[ub, "rec_weight"]
        p85 = rcx.at[c85, "contract_price_nominal_krw_per_mwh"]
        ck("economics", f"{t}: 85% applied to the bid BEFORE the REC-weight formula (SMP + (0.85 x ceiling - SMP) x w)",
           abs(floor - 0.85) < 1e-12 and abs(p85 - RB.contract_price(0.85 * ceil_, w)) < 1e-6 and abs(p85 - 0.85 * RB.contract_price(ceil_, w)) > 1.0,
           f"contract {p85:,.0f} KRW/MWh vs naive 0.85 x {RB.contract_price(ceil_, w):,.0f} = {0.85 * RB.contract_price(ceil_, w):,.0f}")
    for cid in ("N-X", "F-X", "F-X-Da", "F-X-Db"):
        base = BASE_OF[next(t for t in TECHS if E[E.case_id == cid].technology.iloc[0] == NAME[t])]
        ck("economics", f"{cid}: break-even IRR recomputed from stressed cash flows (differs from baseline)", abs(irr[cid] - irr[base]) > 1e-4,
           f"{100 * irr[base]:.3f}% -> {100 * irr[cid]:.3f}%")
    ok = all((r.recovery_pct >= 100 - 1e-9) == bool(r.hurdle_met) for r in E[E.irr_status == "solved"].itertuples())
    ck("economics", "Recovery >= 100% exactly when IRR >= valuation rate (every case)", ok)
    s0 = E[E.case_id == "S0"]
    ck("economics", "Solar revenue and cost unchanged by the wind stress", (s0.lcoe_usd_per_mwh_change_vs_baseline == 0).all())
    return E


# ===================================================================== 7. preservation, provenance, references
def protected_files() -> list[Path]:
    ps = []
    for man in ("results/section3_5_economic_feasibility/phase3_revenue_lcoe_delivery/preservation_hashes_before.csv",
                "results/phase3_final_validation/integrated_outputs_sha256.csv"):
        ps += [REPO / p for p in pd.read_csv(REPO / man).path]
    return ps


INPUTS = ["src/korea2035/integrated/optimise.py", "src/korea2035/integrated/data.py", "src/korea2035/integrated/analysis.py",
          "scripts/economics/phase1_investment.py", "scripts/phase5_uncertainty.py", "scripts/economics/phase3_lcoe.py",
          "scripts/economics/phase3_revenue_benchmarks.py", "scripts/economics/phase3_financing_sensitivity_moon2025.py",
          "data/phase2/evidence/manual_evidence.csv", "data/processed/korea_capacity_2000_2025.csv",
          "data/economics/phase3/lcoe_inputs.csv", "data/economics/phase3/revenue_benchmarks.csv",
          "results/section3_5_economic_feasibility/phase1_investment/annual_capex.csv",
          "results/section3_5_economic_feasibility/phase1_investment/incremental_investment.csv",
          "results/section3_5_economic_feasibility/phase2_financing_delivery/delay_sensitivity.csv",
          "results/section3_5_economic_feasibility/phase2_financing_delivery/offshore_pipeline_by_highest_milestone.csv",
          "results/section3_5_economic_feasibility/phase3_revenue_lcoe_delivery/offshore_reconciliation.csv",
          "results/phase2/2026-11-2b/phase2b/project_classification.csv",
          "results/phase5_integrated_uncertainty/technological_sensitivity.csv",
          "results/section3_5_economic_feasibility/financing_sensitivity_moon2025/financing_sensitivity_results.csv"]


def assumptions_table(r_a: float, B: dict) -> pd.DataFrame:
    rows = [
        ("Total 2035 generation", "691.5 TWh", "fixed in all scenarios", "11th Basic Plan (B_official); LP Config.e_2035", "model input"),
        ("Renewable target", "30% = 207.45 TWh", "fixed", "THETA = 0.30", "model input"),
        ("Accelerated pathway", "m* re-solved by bisection on the unchanged LP (phase1_investment.refine_m)","starting schedule for every stress and restoration", "phase1_investment.solve (min-GW)", "original model output"),
        ("Offshore commissioning delay", "+1 yr, all new offshore (incl. restoration offshore)", "w(y + 1): 2034 vintage -> 0.5, 2035 vintage -> 0", "Phase 5 gen()", "illustrative stress"),
        ("Wind capacity factors", "onshore x 0.9 (0.191506), offshore x 0.9 (0.27)", "relative, applied to existing and new wind", "Phase 5 cf multiplier convention", "illustrative stress"),
        ("Solar capacity factor", "unchanged (0.150208)", "", "LP official central", "model input"),
        ("Restoration start / rules", f"additions from {RESTORE_START}; offshore from 2030; caps scale uniformly", OBJECTIVE, "Phase 5 restore()", "method"),
        ("Unit costs (investment)", "; ".join(f"{t} {B['M'][t]:.2f}" for t in TECHS) + " (mixed); IRENA offshore 2931", "2025 USD/kW", "IRENA 2025 exec. summary Fig. S1; Phase One Korean median (n = 5)", "documented / derived"),
        ("Unit costs (project economics)", "Table 4 basis: LBNL-Korea solar/onshore, Korean median offshore; IRENA as sensitivity", "2025 USD/kW",
         "lcoe_inputs.csv via phase3_lcoe.cost_sets", "documented / derived; deliberately NOT the investment benchmark"),
        ("Wind auction bid", "85% of ceiling applied to the bid, then REC-weight formula (onshore w 1.2, offshore w 2.5)", "SMP + (bid - SMP) x w",
         "revenue_benchmarks.csv PARAM-SCORE-FLOOR; RB.revenue_cases ONS-CEIL-85 / OFF-CEIL-85", "inferred lower bound, illustrative"),
        ("Real discount rates", f"8% (illustrative); {100 * r_a:.4f}% = 1.045/1.02 - 1", "real rates on real cash flows; FCR (5.1%) not used as a discount rate",
         "Phase Two; Moon et al. (2025) Table 2", "illustrative / documented"),
        ("Offshore delay in project cash flows", "D-a and D-b variants", DELAY_TIMING["D-a"] + " | " + DELAY_TIMING["D-b"], "this analysis", "illustrative sensitivity"),
        ("Physical vs financial effects", "CAPEX and revenue stresses never change generation", "generation depends only on schedule, CF, delay", "model structure", "method"),
    ]
    return pd.DataFrame(rows, columns=["item", "value", "detail", "source", "classification"])


def reference_comparison(tech, rest, IV, E, r_a) -> pd.DataFrame:
    S = tech["S"]
    iv = IV[IV.benchmark == "M"].set_index("pathway")
    rows = []
    for area, item, ref, key, field in REFERENCE:
        if area == "technological":
            v = S.at[key, field]
        elif area == "restoration":
            o = rest["opt"][key]
            v = {"add_solar_gw": o["add"].solar.sum(), "add_onshore_gw": o["add"].onshore.sum(), "add_offshore_gw": o["add"].offshore.sum(),
                 "add_total_gw": o["add"].values.sum(), "capex_M": iv.at["Restored: Option " + key, "vs_accelerated_usd_bn"],
                 "further_pct": 100 * (o["m_r"] / rest["m_star"] - 1), "m_r": o["m_r"]}[field]
        elif area == "investment":
            v = iv.at[key, "vs_government_plan_usd_bn"] if field == "M_vs_plan" else iv.at[key, "total_capex_usd_bn"]
        else:
            e = E[E.case_id == key]
            if field == "irr":
                v = e.breakeven_real_irr_pct.iloc[0]
            else:
                rr = 0.08 if field == 0.08 else r_a
                v = e[e.real_discount_rate == rr].recovery_pct.iloc[0]
        dec = len(str(ref).split(".")[1]) if "." in str(ref) else 0
        tol = 0.5 * 10 ** (-dec) + 1e-9
        agree = abs(v - ref) <= tol
        rows.append({"area": area, "item": item, "preliminary_reference": ref, "recomputed": v, "difference": v - ref,
                     "agrees_to_reference_rounding": agree,
                     "explanation": "agrees within the rounding of the reference value" if agree else "DIFFERS - see report section 'Reference comparison'"})
    return pd.DataFrame(rows)


# ===================================================================== 8. report + essay
def fmt(v, d=2):
    return f"{v:,.{d}f}"


def mdtable(df: pd.DataFrame, cols: list, names: list | None = None, d: dict | None = None) -> str:
    d = d or {}
    names = names or cols
    out = ["| " + " | ".join(names) + " |", "|" + "|".join("---" if i == 0 else "---:" for i in range(len(cols))) + "|"]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            if "year" in str(c) and isinstance(v, (int, float, np.integer, np.floating)) and not pd.isna(v):
                cells.append(str(int(v)))
            elif isinstance(v, (float, np.floating)):
                cells.append("–" if pd.isna(v) else fmt(v, d.get(c, 2)))
            else:
                cells.append(str(v))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def summary_numbers(b, tech, rest, IV, E, DV, r_a) -> dict:
    S = tech["S"]
    iv = IV.set_index(["benchmark", "pathway"])
    e = lambda cid, r: E[(E.case_id == cid) & (E.real_discount_rate == r)].iloc[0]
    oA, oB = rest["opt"]["A"], rest["opt"]["B"]
    dv = DV[(DV.option == "A") & (DV.technology == "Offshore wind")].iloc[0]
    return dict(
        m_star=b["m_star"], re_x=S.at["X", "re_twh"], share_x=S.at["X", "share_pct"], short=S.at["X", "shortfall_twh"], short_pp=S.at["X", "shortfall_pp"],
        re_d=S.at["D1", "re_twh"], share_d=S.at["D1", "share_pct"], re_c=S.at["C-wind", "re_twh"], share_c=S.at["C-wind", "share_pct"],
        inter=float(tech["A"].set_index("component").twh.iloc[2]),
        gwA=oA["add"].values.sum(), sA=oA["add"].solar.sum(), nA=oA["add"].onshore.sum(), fA=oA["add"].offshore.sum(),
        gwB=oB["add"].values.sum(), sB=oB["add"].solar.sum(), nB=oB["add"].onshore.sum(),
        mA=oA["m_r"], mB=oB["m_r"], furA=100 * (oA["m_r"] / b["m_star"] - 1), furB=100 * (oB["m_r"] / b["m_star"] - 1),
        invA_M=iv.at[("M", "Restored: Option A"), "vs_accelerated_usd_bn"], invB_M=iv.at[("M", "Restored: Option B"), "vs_accelerated_usd_bn"],
        invA_I=iv.at[("I", "Restored: Option A"), "vs_accelerated_usd_bn"], invB_I=iv.at[("I", "Restored: Option B"), "vs_accelerated_usd_bn"],
        acc_M=iv.at[("M", "Accelerated (m*)"), "total_capex_usd_bn"], acc_I=iv.at[("I", "Accelerated (m*)"), "total_capex_usd_bn"],
        resA_M=iv.at[("M", "Restored: Option A"), "total_capex_usd_bn"], resA_I=iv.at[("I", "Restored: Option A"), "total_capex_usd_bn"],
        resA_plan_M=iv.at[("M", "Restored: Option A"), "vs_government_plan_usd_bn"], resA_plan_I=iv.at[("I", "Restored: Option A"), "vs_government_plan_usd_bn"],
        gov_M=iv.at[("M", "Government plan (m = 1)"), "total_capex_usd_bn"], gov_I=iv.at[("I", "Government plan (m = 1)"), "total_capex_usd_bn"],
        peakA_solar=oA["peak_solar"], peakB_solar=oB["peak_solar"], peakA_wind=oA["peak_wind"], peakB_wind=oB["peak_wind"], hist=oA["hist"],
        off_req=dv.required_new_gw_2026_2035, off_ver=dv.evidence_supported_gw, off_unver_pct=dv.unverified_share_pct,
        sol8=e("S0", 0.08).recovery_pct, solA=e("S0", r_a).recovery_pct,
        on8=e("N-X", 0.08).recovery_pct, onA=e("N-X", r_a).recovery_pct, on0_8=e("N0", 0.08).recovery_pct, on0_A=e("N0", r_a).recovery_pct,
        off8=e("F-X", 0.08).recovery_pct, offA=e("F-X", r_a).recovery_pct, off0_8=e("F0", 0.08).recovery_pct, off0_A=e("F0", r_a).recovery_pct,
        offDb_A=e("F-X-Db", r_a).recovery_pct, offDa_A=e("F-X-Da", r_a).recovery_pct,
        irr_off0=e("F0", 0.08).breakeven_real_irr_pct, irr_offX=e("F-X", 0.08).breakeven_real_irr_pct,
        irr_offDa=e("F-X-Da", 0.08).breakeven_real_irr_pct, irr_offDb=e("F-X-Db", 0.08).breakeven_real_irr_pct,
        irr_on0=e("N0", 0.08).breakeven_real_irr_pct, irr_onX=e("N-X", 0.08).breakeven_real_irr_pct, irr_sol=e("S0", 0.08).breakeven_real_irr_pct,
        offIRENA_A=e("F-X-IRENA", r_a).recovery_pct, offIRENA_8=e("F-X-IRENA", 0.08).recovery_pct, onIRENA_8=e("N-X-IRENA", 0.08).recovery_pct,
        r_a=r_a, k_med=rest["bench"]["M"]["offshore"], re_0=S.at["T0", "re_twh"], share_0=S.at["T0", "share_pct"],
        re_A=oA["g_r"], share_A=100 * oA["g_r"] / E0, re_B=oB["g_r"], share_B=100 * oB["g_r"] / E0)


def essay(n: dict) -> tuple[str, str, int]:
    off_clause = (f"recovers only {n['off8']:.0f}% of its levelised cost at an 8% real discount rate and {n['offA']:.0f}% even at the 2.45% real "
                  f"cost of capital implied by Moon et al. (2025); its real project IRR falls from {n['irr_off0']:.1f}% to {n['irr_offX']:.1f}%")
    verdict = ("so favourable financing alone does not restore offshore viability" if n["offA"] < 100 else
               "so offshore viability then depends entirely on low-cost finance")
    text = (
        f"The combined adverse scenario delays new offshore wind by one year and lowers wind capacity factors by 10%. Together these reduce 2035 "
        f"renewable generation to {n['re_x']:.1f} TWh ({n['share_x']:.1f}%), a shortfall of {n['short']:.1f} TWh "
        f"({n['short_pp']:.2f} percentage points) against the 207.45 TWh target. Because the accelerated programme already uses every "
        f"construction allowance, restoring 30% requires a further {n['gwA']:.1f} GW: {n['sA']:.1f} GW solar, {n['nA']:.1f} GW onshore and "
        f"{n['fA']:.1f} GW offshore wind. That capacity costs about US${n['invA_M']:.1f} billion and requires annual construction allowances "
        f"{n['furA']:.1f}% above the accelerated pathway, or {n['mA']:.2f} times government-plan rates. Excluding new offshore capacity "
        f"requires {n['gwB']:.1f} GW at {n['mB']:.2f} times plan rates. These quantities are mathematically sufficient, not identified "
        f"projects: only {n['off_ver']:.1f} GW of the {n['off_req']:.1f} GW of new offshore wind has verified auction or construction "
        f"milestones. Economic stress compounds the risk. With Korean costs and bids at 85% of the auction ceiling, offshore wind "
        f"{off_clause}, {verdict}. The 30% target therefore remains attainable only through faster construction and stronger offshore revenues.")
    words = len(re.findall(r"[A-Za-z0-9][A-Za-z0-9.,%$'\-]*", text))
    esc = lambda s: s.replace("%", r"\%").replace("US$", r"US\$")
    latex = rf"""% ---- Section 3.6 (Overleaf-ready; requires \usepackage{{booktabs}}) ----
\subsection{{How robust is the target to technological and economic uncertainty?}}
{esc(text)}

\begin{{table}}[htbp]
\centering
\small
\caption{{Combined adverse scenario and restoration of the 30\% target in 2035 (691.5~TWh total generation).}}
\label{{tab:combined-adverse}}
\begin{{tabular}}{{lrrrrr}}
\toprule
Pathway & RE 2035 (TWh) & Share (\%) & Additional GW & Additional investment (US\$bn) & Construction rate (\(\times\) plan) \\
\midrule
Accelerated, central & {n['re_0']:.2f} & {n['share_0']:.2f} & -- & -- & {n['m_star']:.3f} \\
Combined adverse, no restoration & {n['re_x']:.2f} & {n['share_x']:.2f} & -- & -- & {n['m_star']:.3f} \\
Option A: solar, onshore, offshore & {n['re_A']:.2f} & {n['share_A']:.2f} & {n['gwA']:.2f} & {n['invA_M']:.2f} & {n['mA']:.3f} \\
Option B: solar and onshore only & {n['re_B']:.2f} & {n['share_B']:.2f} & {n['gwB']:.2f} & {n['invB_M']:.2f} & {n['mB']:.3f} \\
\bottomrule
\end{{tabular}}

\vspace{{2pt}}
\footnotesize\raggedright Notes: offshore commissioning +1 year; onshore and offshore capacity factors $-10\%$ (relative).
Additional capacity and investment are relative to the accelerated pathway, in constant 2025 US\$ (IRENA 2025 solar and onshore costs,
Korean median offshore cost of US\${n['k_med']:,.0f}/kW). Restoration minimises the uniform increase in annual construction allowances from 2027;
it is not a least-cost solution. Project-level cost-recovery results are reported in Appendix~X.
\end{{table}}
"""
    return text, latex, words


def write_outputs(b, tech, rest, DV, IV, ID, E, AS, RF, prov, n):
    OUT.mkdir(parents=True, exist_ok=True)
    tech["S"].reset_index().to_csv(OUT / "scenario_generation.csv", index=False)
    tech["T"].to_csv(OUT / "generation_by_technology.csv", index=False)
    tech["A"].to_csv(OUT / "effect_attribution.csv", index=False)
    rest["by_year"].to_csv(OUT / "restoration_capacity_by_year.csv", index=False)
    rest["util"].to_csv(OUT / "construction_limit_utilisation.csv", index=False)
    rest["summary"].to_csv(OUT / "restoration_summary.csv", index=False)
    DV.to_csv(OUT / "delivery_evidence_reconciliation.csv", index=False)
    IV.to_csv(OUT / "investment_comparison.csv", index=False)
    ID.to_csv(OUT / "investment_decomposition.csv", index=False)
    E.to_csv(OUT / "economic_viability.csv", index=False)
    AS.to_csv(OUT / "assumptions.csv", index=False)
    prov.to_csv(OUT / "input_provenance.csv", index=False)
    RF.to_csv(OUT / "reference_comparison.csv", index=False)
    text, latex, words = essay(n)
    ck("essay", "Section 3.6 interpretation is 180-220 words", 180 <= words <= 220, f"{words} words")
    (OUT / "section3_6_essay_draft.md").write_text(essay_md(text, latex, words, n))
    (OUT / "section3_6_overleaf.tex").write_text(latex)
    (OUT / "report.md").write_text(report(b, tech, rest, DV, IV, ID, E, RF, n))
    pd.DataFrame(CHECKS).to_csv(OUT / "validation_checks.csv", index=False)


def essay_md(text, latex, words, n) -> str:
    return f"""# Section 3.6 draft: robustness to technological and economic uncertainty

Interpretation ({words} words; generated from the model outputs in this folder, no value typed by hand):

{text}

## Recommended main-essay table

Use one compact table, Table 3.6 below: the technological restoration. Report project-level cost recovery (LCOE, LROE, IRR) in the appendix
(`economic_viability.csv`; report section 9), and cite only the stressed offshore recovery in the text.

## Overleaf-ready LaTeX

```latex
{latex}```

Replace `Appendix~X` with the appendix label. This file does not modify the existing essay or Overleaf project.
"""


def restoration_summary(b, tech, rest, IV, DV) -> pd.DataFrame:
    iv = IV.set_index(["benchmark", "pathway"])
    rows = []
    for key, o in rest["opt"].items():
        pn = "Restored: Option " + key
        dv = DV[DV.option == key].set_index("technology")
        rows.append({"option": key, "label": o["label"], "technologies_allowed": ", ".join(o["techs"]), "objective": OBJECTIVE,
                     "restoration_start_year": RESTORE_START, "shortfall_to_recover_twh": tech["short"],
                     **{f"add_{t}_gw": o["add"][t].sum() for t in TECHS}, "add_total_gw": o["add"].values.sum(),
                     "incremental_2035_twh": o["g_r"] - o["g_stressed"], "restored_re_twh": o["g_r"], "restored_share_pct": 100 * o["g_r"] / E0,
                     "target_met_mathematically": o["g_r"] >= TARGET - 1e-6,
                     "m_star_accelerated": b["m_star"], "m_r_required": o["m_r"], "further_acceleration_vs_accelerated_pct": 100 * (o["m_r"] / b["m_star"] - 1),
                     "total_acceleration_vs_plan_pct": 100 * (o["m_r"] - 1),
                     "years_exceeding_accelerated_limits": o["years_exceeding_m_star"], "original_accelerated_limits_violated": o["years_exceeding_m_star"] > 0,
                     "peak_solar_build_gw_yr": o["peak_solar"], "peak_wind_build_gw_yr": o["peak_wind"], "peak_offshore_build_gw_yr": o["peak_offshore"],
                     "historical_peak_solar_gw_yr": o["hist"]["solar"][0], "historical_peak_wind_gw_yr": o["hist"]["wind"][0],
                     "additional_capex_mixed_usd_bn": iv.at[("M", pn), "vs_accelerated_usd_bn"], "additional_capex_irena_usd_bn": iv.at[("I", pn), "vs_accelerated_usd_bn"],
                     "restoration_capacity_identified_in_register_gw": 0.0,
                     "offshore_unverified_share_pct": dv.at["Offshore wind", "unverified_share_pct"],
                     "result_class": "independent reconstruction (Phase 5 restore() + independent LP); mathematically sufficient, not evidence of deliverable projects"})
    return pd.DataFrame(rows)


def report(b, tech, rest, DV, IV, ID, E, RF, n) -> str:
    S, T, A = tech["S"], tech["T"], tech["A"]
    RSm = rest["summary"]
    fails = [c for c in CHECKS if c["result"] != "PASS"]
    ra = n["r_a"]
    Ssel = S.reset_index()
    Ssel["share"] = Ssel.share_pct
    gtab = T[T.technology != "Fixed renewables (hydro, bio, marine)"].pivot(index="technology", columns="scenario_id", values="total_twh")[["T0", "D1", "C-wind", "X"]].reset_index()
    gtab["change_X"] = gtab.X - gtab.T0
    util = rest["util"]
    ua = util[(util.option == "A")]
    uyr = ua.pivot(index="year", columns="construction_group", values=["plan_cap_gw_yr", "accelerated_build_gw", "restored_build_gw", "utilisation_of_m_star_cap"])
    uyr.columns = [f"{a}_{c}" for a, c in uyr.columns]
    uyr = uyr.reset_index()
    ub = util[util.option == "B"].pivot(index="year", columns="construction_group", values="restored_build_gw").reset_index().rename(columns={"solar": "B_solar", "wind": "B_wind"})
    uyr = uyr.merge(ub, on="year")
    by = rest["by_year"]
    rA = by[(by.option == "A") & (by.restoration_build_gw > 1e-9)].copy()
    rB = by[(by.option == "B") & (by.restoration_build_gw > 1e-9)].copy()
    ivt = IV[["benchmark", "pathway", "solar_new_gw", "onshore_new_gw", "offshore_new_gw", "total_capex_usd_bn", "vs_government_plan_usd_bn", "vs_accelerated_usd_bn",
              "capex_commissioned_after_2035_under_delay_usd_bn", "annual_capital_charge_8pct_usd_bn_yr", "annual_capital_charge_2p45pct_usd_bn_yr"]]
    idt = ID[~ID.comparison.str.startswith("Level")]
    E8 = E.copy()
    E8["rate"] = np.where(E8.real_discount_rate == 0.08, "8%", "2.45%")
    ew = E8.pivot_table(index=["case_id", "technology", "description"], columns="rate", values=["lcoe_usd_per_mwh", "lrev_usd_per_mwh", "recovery_pct"], aggfunc="first")
    ew.columns = [f"{a}_{c}" for a, c in ew.columns]
    ew = ew.reset_index()
    irrs = E8[E8.rate == "8%"].set_index("case_id")[["breakeven_real_irr_pct", "breakeven_real_irr_pct_change_vs_baseline", "contract_price_nominal_krw_per_mwh", "capacity_factor"]]
    ew = ew.join(irrs, on="case_id")
    ew["order"] = ew.case_id.map({c[0]: i for i, c in enumerate(ECON_CASES)})
    ew = ew.sort_values("order")
    rfd = RF[~RF.agrees_to_reference_rounding]
    dvt = DV[["option", "technology", "required_new_gw_2026_2035", "restoration_new_gw", "register_pipeline_any_status_gw", "evidence_supported_gw",
              "unidentified_or_unverified_gw", "unverified_share_pct"]]
    hist = n["hist"]
    fx = E[(E.case_id == "F-X") & (E.real_discount_rate == 0.08)].iloc[0]
    f0 = E[(E.case_id == "F0") & (E.real_discount_rate == 0.08)].iloc[0]
    # recovery attribution, offshore & onshore (multiplicative: recovery = LREV / LCOE; CF scales LCOE by 1/0.9)
    att = []
    for tech_, base, cfc, bidc, xc in (("Onshore wind", "N0", "N-cf", "N-bid", "N-X"), ("Offshore wind", "F0", "F-cf", "F-bid", "F-X")):
        for rl, rr in (("8%", 0.08), ("2.45%", ra)):
            g = lambda c: E[(E.case_id == c) & (E.real_discount_rate == rr)].recovery_pct.iloc[0]
            att.append({"technology": tech_, "rate": rl, "baseline": g(base), "CF only": g(cfc) - g(base), "bid only": g(bidc) - g(base),
                        "interaction": g(xc) - g(cfc) - g(bidc) + g(base), "stressed": g(xc)})
    att = pd.DataFrame(att)
    if "F-X-IRENA" in set(E.case_id):
        capex_eff = {rl: E[(E.case_id == "F-X") & (E.real_discount_rate == rr)].recovery_pct.iloc[0] - E[(E.case_id == "F-X-IRENA") & (E.real_discount_rate == rr)].recovery_pct.iloc[0]
                     for rl, rr in (("8%", 0.08), ("2.45%", ra))}
    return f"""# Section 3.6: Combined technological and economic adverse scenario

Generated by `scripts/section3_6_combined_adverse.py`; every number below is computed by that script from the repository model and inputs.
Validation: {len(CHECKS) - len(fails)} of {len(CHECKS)} checks pass{'' if not fails else ' — FAILURES: ' + '; '.join(f['check'] for f in fails)} (`validation_checks.csv`).

**Result classes used below:** **[M]** original model output, unchanged from the validated LP or Section 3.5. **[R]** independent
reconstruction in this analysis, using existing model functions. **[I]** illustrative assumption or stress, not a forecast.

## 1. Research objective
This section tests whether the 30% target (207.45 TWh of 691.5 TWh in 2035) survives four adverse changes at once:
- offshore wind commissioning delays;
- lower wind generation;
- higher offshore investment cost;
- weaker auction revenues.

It answers four questions:
1. Does the accelerated pathway still reach 30%?
2. If not, how much extra capacity is needed?
3. What investment and construction acceleration does that capacity require?
4. Do the projects still recover their costs?

## 2. Model and data sources
- **Capacity and generation:** the annual capacity-expansion LP (`src/korea2035/integrated`), model B with the e4 plan-implied construction envelope.
  - The precise accelerated multiplier is re-solved with `phase1_investment.refine_m` / `solve`.
  - Generation accounting uses the LP's rule, reused from `scripts/phase5_uncertainty.py`: RE₂₀₃₅ = H + Σₜ 8.76·CFₜ·(K0ₜ + Σᵧ w(y + dₜ)·addₜ,ᵧ). The weight w is 1 for 2026–2034, 0.5 for 2035 and 0 after 2035; dₜ is the commissioning delay.
  - Fixed renewables H = {b['h']:.4f} TWh.
- **Construction caps:** the plan rates are solar 4.74 / 2.867 GW/yr (2026–30 / 2031–35) and wind 3.06 / 2.867 GW/yr, with onshore and offshore sharing one cap. Every cap scales with the multiplier m.
- **Investment:** constant 2025 US$, GW × US$/kW.
  - IRENA 2025: solar 667, onshore 976, offshore 2,931 US$/kW.
  - Korean offshore median: {n['k_med']:,.2f} US$/kW, from the Phase One derivation, n = 5.
- **Project economics:** `phase3_lcoe` and `phase3_revenue_benchmarks`, with the Table 4 cost and revenue cases, as wired in `phase3_financing_sensitivity_moon2025`.
- **Delivery evidence:** the audited project register (`project_classification.csv`) and the offshore milestone reconciliation (`offshore_reconciliation.csv`).
- Every input file is listed with its SHA-256 in `input_provenance.csv`.

## 3. Baseline validation [M]
The baseline was reproduced independently before any stress was applied. See the "baseline" rows of `validation_checks.csv`.
- **Generation:** total 691.5 TWh; target 207.45 TWh. The accelerated pathway delivers {P5.gen(b['SB'], b['cf0'], b['h'], b['k0']):.6f} TWh.
- **Construction:** m* = {b['m_star']:.7f}, which is {100 * (b['m_star'] - 1):.2f}% above plan rates.
- **Additions 2026–2035:** solar {b['SB'].solar.sum():.3f} GW, onshore {b['SB'].onshore.sum():.3f} GW, offshore {b['SB'].offshore.sum():.3f} GW.
- **Capacity factors:** solar {100 * b['cf0']['solar']:.4f}%, onshore {100 * b['cf0']['onshore']:.4f}%, offshore {100 * b['cf0']['offshore']:.0f}%.
- **Schedule:** identical to the committed `phase1_investment/annual_capex.csv`. Every annual cap binds at m*, so the accelerated programme has **zero construction headroom**.

No discrepancy was found.

## 4. Combined adverse scenario assumptions [I]
| Dimension | Central | Adverse | Type | Changes generation? |
|---|---|---|---|---|
| Offshore commissioning | LP schedule | all new offshore +1 yr; restoration offshore delayed too | technological | **yes** |
| Onshore CF | 21.2784% | × 0.9 = {100 * tech['cf_x']['onshore']:.4f}% (relative) | technological | **yes** |
| Offshore CF | 30% | × 0.9 = {100 * tech['cf_x']['offshore']:.0f}% (relative) | technological | **yes** |
| Offshore CAPEX | IRENA 2,931 US$/kW | Korean median {rest['bench']['M']['offshore']:,.0f} US$/kW | economic | no |
| Solar / onshore CAPEX | IRENA 2025 | unchanged | economic | no |
| Wind auction revenue | ceiling bid | bid = 85% × ceiling, then REC weight: SMP + (bid − SMP)·w | economic | no |

The capacity-factor and bid stresses are illustrative, not forecasts.
- **Fixed capacity:** the model holds capacity fixed, so higher CAPEX or lower revenue cannot reduce physical generation here. Those effects are reported separately as financing and delivery risk (sections 6–8).
- **Wind stress scope:** the CF stress applies to all wind operating in 2035, both the existing K0 stock and new capacity.
- **Delay:** the 2034 offshore vintage drops to half-year weight and the 2035 vintage commissions in 2036.

## 5. Technological stress results [R]
{mdtable(Ssel, ['scenario_id', 'scenario', 're_twh', 'share', 'shortfall_twh', 'shortfall_pp', 'offshore_new_commissioned_after_2035_gw'],
         ['ID', 'Scenario', 'RE 2035 (TWh)', 'Share (%)', 'Shortfall (TWh)', 'Shortfall (pp)', 'Offshore commissioned after 2035 (GW)'], {'re_twh': 3, 'share': 3, 'shortfall_twh': 3, 'shortfall_pp': 3, 'offshore_new_commissioned_after_2035_gw': 3})}

**Generation by technology (TWh)**

{mdtable(gtab, ['technology', 'T0', 'D1', 'C-wind', 'X', 'change_X'], ['Technology', 'Central', 'Delay', 'Lower CF', 'Combined', 'Combined − central'], {c: 3 for c in ['T0', 'D1', 'C-wind', 'X', 'change_X']})}

Fixed renewables are unchanged at {b['h']:.3f} TWh.

**Attribution (TWh)**

{mdtable(A, ['component', 'twh', 'pct_of_combined', 'method'], ['Component', 'TWh', '% of combined', 'Calculation'], {'twh': 4, 'pct_of_combined': 1})}

The combined loss is calculated directly. It is **smaller** than the sum of the two single effects by {n['inter']:.3f} TWh.
- **Why:** the offshore output lost to the delay would have been produced at the reduced CF.
- **Check:** the interaction equals (1 − 0.9) × the central-CF delay loss of {tech['delay_loss_central']:.3f} TWh exactly.
- **Order matters:** in a sequential split, attribution depends on which stress is applied first (rows 5–6 of the table). For this reason the report shows the single effects plus an explicit interaction term rather than a single ordering.

## 6. Restoration optimisation [R]
**Objective.** {OBJECTIVE}
- **Constraints:** additions start in 2027, with 2026 already fixed. Offshore is allowed only from 2030, under the model rule.
- **Delay:** restoration offshore is also commissioned one year late.
- **Starting point:** the original accelerated programme is kept fixed and restoration is added on top.
- **Why m_r is uniform:** a single multiplier m_r scales the plan caps of both construction groups. Once m_r is at its minimum, the allocation is effectively **forced**: each group-year is filled with the technology that delivers the most 2035 TWh per GW. In practice:
  - solar fills the solar group;
  - onshore fills the wind group in 2027–29 and 2034–35, when delayed offshore contributes half or nothing;
  - offshore fills the wind group in 2030–33.
- **Independent check:** a separate LP that treats Δm as a decision variable reproduces m_r and the allocation. A minimum-CAPEX solve at the same m_r returns the same allocation, so the result is a **minimum-acceleration solution, not an unrestricted least-cost one**. An unconstrained least-cost portfolio would need a different, investment-weighted objective, which was not specified for the base model.
- **Option B** is an alternative scenario that excludes new offshore from restoration, not a second optimum.

{mdtable(RSm, ['option', 'add_solar_gw', 'add_onshore_gw', 'add_offshore_gw', 'add_total_gw', 'incremental_2035_twh', 'restored_re_twh', 'restored_share_pct',
               'm_r_required', 'further_acceleration_vs_accelerated_pct', 'total_acceleration_vs_plan_pct', 'additional_capex_mixed_usd_bn', 'additional_capex_irena_usd_bn'],
         ['Option', 'Solar GW', 'Onshore GW', 'Offshore GW', 'Total GW', '+TWh 2035', 'RE TWh', 'Share %', 'm_r (× plan)', '% above m*', '% above plan', 'US$bn mixed', 'US$bn IRENA'],
         {'m_r_required': 5, 'restored_share_pct': 3, 'restored_re_twh': 3, 'incremental_2035_twh': 3, 'add_total_gw': 3, 'add_solar_gw': 3, 'add_onshore_gw': 3, 'add_offshore_gw': 3})}

**Restoration schedule, Option A** (build year → commissioning year)

{mdtable(rA, ['technology', 'year_built', 'commissioning_year', 'restoration_build_gw', 'weight_in_2035', 'restoration_twh_2035'],
         ['Technology', 'Built', 'Commissioned', 'GW', 'Weight 2035', 'TWh 2035'], {'restoration_build_gw': 4, 'weight_in_2035': 1, 'restoration_twh_2035': 3})}

**Restoration schedule, Option B**

{mdtable(rB, ['technology', 'year_built', 'commissioning_year', 'restoration_build_gw', 'weight_in_2035', 'restoration_twh_2035'],
         ['Technology', 'Built', 'Commissioned', 'GW', 'Weight 2035', 'TWh 2035'], {'restoration_build_gw': 4, 'weight_in_2035': 1, 'restoration_twh_2035': 3})}

**Construction limits (GW/yr): plan cap, accelerated build at m*, restored builds**

{mdtable(uyr, ['year', 'plan_cap_gw_yr_solar', 'accelerated_build_gw_solar', 'restored_build_gw_solar', 'B_solar', 'plan_cap_gw_yr_wind', 'accelerated_build_gw_wind', 'restored_build_gw_wind', 'B_wind', 'utilisation_of_m_star_cap_wind'],
         ['Year', 'Solar plan cap', 'Solar accel.', 'Solar A', 'Solar B', 'Wind plan cap', 'Wind accel.', 'Wind A', 'Wind B', 'Wind A / m* cap'], {'utilisation_of_m_star_cap_wind': 3})}

- **Option A** exceeds the accelerated limits in {RSm.set_index('option').at['A', 'years_exceeding_accelerated_limits']} group-years, and **Option B** in {RSm.set_index('option').at['B', 'years_exceeding_accelerated_limits']}. The original accelerated limits are therefore **violated in every restoration year**; restoring the target is impossible without lifting them.
- **Solar build rate:** the peak is {n['peakA_solar']:.2f} GW/yr under Option A and {n['peakB_solar']:.2f} GW/yr under Option B. The historical peak is {hist['solar'][0]:.2f} GW/yr ({hist['solar'][1]}).
- **Wind build rate:** the peak is {n['peakA_wind']:.2f} GW/yr under Option A and {n['peakB_wind']:.2f} GW/yr under Option B. The historical peak, onshore and offshore combined, is {hist['wind'][0]:.2f} GW/yr ({hist['wind'][1]}).

## 7. Capacity, investment and financing requirements [R]
Each benchmark is applied to every pathway in its comparison. The two benchmarks are never mixed within a row.

{mdtable(ivt, list(ivt.columns), ['Benchmark', 'Pathway', 'Solar GW', 'Onshore GW', 'Offshore GW', 'CAPEX US$bn', 'vs plan', 'vs accelerated', 'CAPEX commissioned after 2035 (delay)', 'Annual charge 8% (US$bn/yr)', 'Annual charge 2.45% (US$bn/yr)'],
         {c: 3 for c in ivt.columns if c not in ('benchmark', 'pathway')})}

**Decomposition (US$ bn)**
- (1) More installed capacity, valued at IRENA unit costs.
- (2) The higher offshore unit cost, Korean median minus IRENA, applied to the additional offshore GW.
- (3) Financing, shown as the real 30-year annual capital charge on the same CAPEX difference.

Component (3) is a financing-cost view of (1) + (2) and is **not** additional upfront investment.

{mdtable(idt, ['comparison', '1_more_capacity_at_IRENA_unit_cost_usd_bn', '2_offshore_unit_cost_premium_usd_bn', 'total_mixed_benchmark_usd_bn', '3a_annual_capital_charge_8pct_real_usd_bn_yr', '3b_annual_capital_charge_2p45pct_real_usd_bn_yr'],
         ['Comparison', '(1) capacity', '(2) offshore cost premium', 'Total, mixed', '(3) US$bn/yr at 8%', '(3) US$bn/yr at 2.45%'], {c: 3 for c in idt.columns if c != 'comparison'})}

How to read these results:
- **Restoration investment:** Option B is cheaper in CAPEX (US${n['invB_M']:.2f} bn against US${n['invA_M']:.2f} bn, mixed benchmark) but needs **more** GW and **faster** construction. The minimum-acceleration rule does not minimise investment.
- **Plan comparison:** the restored pathway's US${n['resA_plan_M']:.2f} bn above the government plan uses the **same** mixed benchmark on both sides; the IRENA-only equivalent is US${n['resA_plan_I']:.2f} bn. Comparing an IRENA-only plan with a Korean-offshore accelerated pathway would wrongly attribute the offshore cost premium to acceleration.
- **Delay:** the delay does not remove CAPEX. Capacity built in 2035 is still paid for but commissions in 2036 (column "CAPEX commissioned after 2035").

## 8. Delivery evidence: mathematically sufficient vs deliverable
{mdtable(dvt, list(dvt.columns), ['Option', 'Technology', 'Required new GW', 'of which restoration', 'Register pipeline (any status)', 'Evidence-supported GW', 'Unidentified/unverified GW', 'Unverified %'],
         {c: 2 for c in dvt.columns if c not in ('option', 'technology')})}

- **Offshore:** only {n['off_ver']:.4f} GW of new offshore has auction or construction milestones, against {n['off_req']:.3f} GW required under Option A ({n['off_unver_pct']:.1f}% unverified).
- **Restoration capacity:** none of it is identified in the register, and model B contains no named projects.
- **Register coverage:** the register covers utility-scale projects only, so its solar coverage is not a measure of distributed-solar potential.

Four levels must therefore be kept distinct:
1. **Mathematically sufficient:** both options reach 207.45 TWh.
2. **Permitted by the optimisation constraints:** only if the construction caps are raised to m_r. The current accelerated limits are already fully used.
3. **Supported by identifiable development evidence:** no for the restoration capacity, and only about {100 - n['off_unver_pct']:.0f}% of the required offshore.
4. **Financially viable under the modelled revenues:** see section 9.

## 9. Economic viability [R] on [I] assumptions
**Cost basis.** Project economics use the **Table 4 cost basis**: LBNL-Korea CAPEX for solar and onshore, and the Korean median for offshore. This deliberately differs from the system-wide investment benchmark in section 7.
- **Purpose:** the economics answer whether a Korean project recovers its costs. The investment estimates are system-level totals.
- **Onshore sensitivity:** IRENA-cost rows are shown. With IRENA CAPEX, stressed onshore recovers {n['onIRENA_8']:.0f}% at 8%.
- **Revenue:** the solar revenue and cost assumptions are unchanged.

**Real discount rates.** The two valuation rates are 8% real and r_A = {100 * ra:.4f}% real (1.045/1.02 − 1). Moon et al.'s 5.1% FCR, which includes a tax gross-up, is **not** used as a discount rate.

**Cash-flow timing.**
- **Baseline:** {DELAY_TIMING[None]}
- **D-a:** {DELAY_TIMING['D-a']}
- **D-b:** {DELAY_TIMING['D-b']}

{mdtable(ew, ['case_id', 'description', 'capacity_factor', 'contract_price_nominal_krw_per_mwh', 'lcoe_usd_per_mwh_8%', 'lrev_usd_per_mwh_8%', 'recovery_pct_8%', 'lcoe_usd_per_mwh_2.45%', 'lrev_usd_per_mwh_2.45%', 'recovery_pct_2.45%', 'breakeven_real_irr_pct', 'breakeven_real_irr_pct_change_vs_baseline'],
         ['Case', 'Description', 'CF', 'Contract price (nominal KRW/MWh)', 'LCOE 8%', 'LROE 8%', 'Recovery 8% (%)', 'LCOE 2.45%', 'LROE 2.45%', 'Recovery 2.45% (%)', 'Real IRR (%)', 'ΔIRR vs baseline (pp)'],
         {'capacity_factor': 4, 'contract_price_nominal_krw_per_mwh': 0, 'breakeven_real_irr_pct': 2, 'breakeven_real_irr_pct_change_vs_baseline': 2, 'recovery_pct_8%': 1, 'recovery_pct_2.45%': 1})}

LCOE and LROE are in US$/MWh, real 2025. The full detail is in `economic_viability.csv`, including the change from baseline at each rate and the financing and revenue assumptions for each row.

**Attribution of the recovery change (percentage points)**

Recovery = LROE/LCOE. The CF stress multiplies recovery by exactly 0.9, because LROE per MWh does not depend on CF while LCOE scales with 1/CF. The interaction column is therefore the cross term.

{mdtable(att, ['technology', 'rate', 'baseline', 'CF only', 'bid only', 'interaction', 'stressed'], ['Technology', 'Rate', 'Baseline %', 'CF only (pp)', 'Bid only (pp)', 'Interaction (pp)', 'Stressed %'], {c: 1 for c in ['baseline', 'CF only', 'bid only', 'interaction', 'stressed']})}

**Offshore CAPEX stress.** Replacing IRENA CAPEX with the Korean median lowers stressed offshore recovery by {abs(capex_eff['8%']):.1f} pp at 8% and {abs(capex_eff['2.45%']):.1f} pp at 2.45% (F-X-IRENA against F-X). Even at IRENA costs, stressed offshore recovers {n['offIRENA_8']:.0f}% at 8% and {n['offIRENA_A']:.0f}% at 2.45%.

**Project IRRs are recomputed.** The stress changes cash flows, so the break-even real pre-tax IRRs change; unlike in the financing-only sensitivity, they cannot be carried over.
- **Offshore:** the IRR falls from {n['irr_off0']:.2f}% (Table 4, Korean median) to {n['irr_offX']:.2f}%, then to {n['irr_offDa']:.2f}% (D-a) and {n['irr_offDb']:.2f}% (D-b).
- **Onshore:** {n['irr_on0']:.2f}% → {n['irr_onX']:.2f}%.
- **Solar:** {n['irr_sol']:.2f}%, unchanged.
- **Check:** each IRR is confirmed by NPV = 0 on explicit annual cash flows.

**Verdicts**
- **Solar** recovers its costs at both rates ({n['sol8']:.0f}% and {n['solA']:.0f}%).
- **Stressed onshore** recovers {n['on8']:.0f}% at 8% and {n['onA']:.0f}% at 2.45%. It therefore needs favourable finance.
- **Stressed offshore** recovers {n['off8']:.0f}% at 8% and {n['offA']:.0f}% at 2.45%, falling to {n['offDa_A']:.0f}% (D-a) or {n['offDb_A']:.0f}% (D-b) once the delay is included. **Stressed offshore {'does not recover its costs even with favourable financing' if n['offA'] < 100 else 'recovers only with favourable financing'}.** Its real IRR of {n['irr_offX']:.2f}% is below both hurdles.

## 10. Reference comparison
{mdtable(RF, ['area', 'item', 'preliminary_reference', 'recomputed', 'difference', 'agrees_to_reference_rounding'], ['Area', 'Item', 'Preliminary', 'Recomputed', 'Difference', 'Agrees to rounding'], {'recomputed': 4, 'difference': 4, 'preliminary_reference': 4})}

{'Every preliminary reference value is reproduced within its stated rounding, and none was used as an input.' if rfd.empty else 'Differences: ' + '; '.join(f'{r.item}: preliminary {r.preliminary_reference}, recomputed {r.recomputed:.4f}' for r in rfd.itertuples()) + '. See the notes in the next section.'}

How the preliminary values arise:
- **Restoration figures:** Phase Five's `restore()` rule (minimum uniform acceleration, then minimum GW, from 2027) applied at 691.5 TWh. Phase Five's own integrated "S-C/S-E" scenarios add a +5% demand case (726.1 TWh), so they are **not** these values.
- **Economics figures:** the wind CF and 85%-bid stresses on the Table 4 cost basis, **without** the offshore delay. The delay variants D-a and D-b lower offshore recovery further.

## 11. Uncertainty and limitations
- **Illustrative stresses:** the CF stress (−10%), the one-year delay and the 85% bid are illustrative. The 85% bid is a scoring-rule inference, not an observed award, and the ceiling cases themselves are upper bounds.
- **Annual model:** it does not establish hourly adequacy, transmission feasibility, storage needs or curtailment, so higher VRE shares could raise curtailment and lower effective CFs further.
- **Restoration rule:** restoration uses a uniform-acceleration rule. Other rules, such as technology-specific limits, earlier offshore eligibility or least-cost allocation, would change the mix.
- **Project economics:** pre-tax, unlevered, single-project, real-terms analysis with no tax module. Moon et al.'s financing is a utility or planning-level cost of capital and is best read as a lower bound for merchant-exposed offshore finance.
- **Korean offshore cost:** the median comes from n = 5 projects with mixed scopes. The register covers utility-scale projects only.
- **Investment:** CAPEX totals are undiscounted constant-2025 sums of overnight costs. They exclude interest during construction, grid and storage investment, and any cost escalation from faster construction.

## 12. Implications for the 30% target in 2035
- **Technological robustness:** low. The accelerated programme has zero construction headroom, so a one-year offshore slip combined with 10% weaker wind takes the 2035 share to {n['share_x']:.2f}%. Recovering it means raising every annual construction allowance a further {n['furA']:.1f}% (Option A) or {n['furB']:.1f}% (Option B).
  - Under Option A, solar must be built at {n['peakA_solar']:.2f} GW/yr, about {n['peakA_solar'] / hist['solar'][0]:.1f} times the historical peak.
  - Wind must be built at {n['peakA_wind']:.2f} GW/yr, about {n['peakA_wind'] / hist['wind'][0]:.0f} times the historical peak.
- **Economic robustness:** weak for wind. Under the adverse revenue and generation assumptions, onshore recovers its costs only at the low Moon et al. rate. Offshore does not recover its costs even at that rate ({n['offA']:.0f}%), with a real IRR of {n['irr_offX']:.2f}%.
- **Integrated feasibility:** both options restore 207.45 TWh **mathematically**, at US${n['invA_M']:.1f} bn (A) or US${n['invB_M']:.1f} bn (B) of extra CAPEX. But neither is supported by identified projects, both require construction limits beyond the already-binding accelerated programme, and the offshore capacity on which Option A and the base pathway rely is not commercially viable under the stressed revenues.
  - Restoring 30% is therefore not credible on construction capacity alone. It also requires measures that raise offshore revenue certainty or lower its cost: higher contract prices or REC weights, de-risked finance, or Korean offshore CAPEX converging towards international benchmarks.
  - Shifting restoration towards solar and onshore (Option B) avoids additional offshore exposure. It still needs higher build rates, and the existing offshore programme remains exposed.
"""


# ===================================================================== main
def run() -> dict:
    warnings.simplefilter("ignore")
    CHECKS.clear()
    pre = {p: sha(p) for p in protected_files() + [REPO / x for x in INPUTS] if p.exists()}
    b = baseline()
    tech = technological(b)
    B = benchmarks(b)
    rest = restoration(b, tech, B["M"])
    rest["m_star"], rest["bench"] = b["m_star"], B
    r_a = MS.moon_params()["r_A"]
    ck("economics", "Moon et al. real rate = Fisher(4.5% nominal, 2% inflation) = model constant LBNL_REAL", abs(r_a - (1.045 / 1.02 - 1)) < 1e-15 and abs(r_a - L.P2.LBNL_REAL) < 1e-15)
    DV = delivery_evidence(b, rest, tech)
    IV, ID = investment(b, rest, B, r_a)
    rest["summary"] = restoration_summary(b, tech, rest, IV, DV)
    E = economics(r_a)
    AS = assumptions_table(r_a, B)
    RF = reference_comparison(tech, rest, IV, E, r_a)
    n = summary_numbers(b, tech, rest, IV, E, DV, r_a)
    post = {p: sha(p) for p in pre}
    changed = [str(p.relative_to(REPO)) for p in pre if pre[p] != post[p]]
    ck("preservation", "No protected output or input file changed during the run", not changed, "; ".join(changed))
    man_ok = all(sha(REPO / r.path) == r.sha256 for man in ("results/section3_5_economic_feasibility/phase3_revenue_lcoe_delivery/preservation_hashes_before.csv",
                                                            "results/phase3_final_validation/integrated_outputs_sha256.csv")
                 for r in pd.read_csv(REPO / man).itertuples() if (REPO / r.path).exists())
    ck("preservation", "Protected files match their recorded SHA-256 manifests", man_ok)
    prov = pd.DataFrame([{"input": x, "sha256": post.get(REPO / x, "missing")} for x in INPUTS])
    return dict(b=b, tech=tech, rest=rest, B=B, DV=DV, IV=IV, ID=ID, E=E, AS=AS, RF=RF, n=n, prov=prov, r_a=r_a)


def git_tracked_clean() -> tuple[bool, str]:
    try:
        r = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=REPO, capture_output=True, text=True, timeout=60)
        return r.returncode == 0 and r.stdout.strip() == "", r.stdout.strip()
    except Exception as e:  # noqa: BLE001
        return False, f"git unavailable: {e}"


def main() -> int:
    out = run()
    ok, det = git_tracked_clean()
    ck("preservation", "No git-tracked file modified (git status --untracked-files=no is empty)", ok, det[:300])
    write_outputs(out["b"], out["tech"], out["rest"], out["DV"], out["IV"], out["ID"], out["E"], out["AS"], out["RF"], out["prov"], out["n"])
    fails = [c for c in CHECKS if c["result"] != "PASS"]
    print(f"{len(CHECKS) - len(fails)}/{len(CHECKS)} checks pass; outputs in {REL}")
    for f in fails:
        print("FAIL:", f["check"], f["detail"])
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
