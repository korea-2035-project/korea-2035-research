#!/usr/bin/env python
"""Section 3.4 appendix documentation for the existing capacity-expansion LP (no model changes, no new assumptions).

Every value is re-derived from korea2035.integrated.data.load() and the scenario Configs built by analysis.make();
calculated results are read from the committed, validated outputs. Python locations are located by searching the
(unchanged) source files. Writes only results/section3_4_model_documentation/.
"""
from __future__ import annotations

import hashlib
import subprocess
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from korea2035.integrated import analysis as A
from korea2035.integrated import data as D
from korea2035.integrated import optimise as O
from korea2035.integrated.data import HOURS, TECHS, THETA, YEARS

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results/section3_4_model_documentation"
INT = REPO / "results/phase3_integrated_assessment"
S33 = REPO / "results/section3_3_capacity_feasibility"
P2B = REPO / "results/phase2/2026-11-2b/phase2b"
MAIN = ["B-e1 sustained", "C-C1 hist rates", "B-e4 plan-implied", "C-C4 plan rates"]
MAIN_LABEL = {"B-e1 sustained": "Historical construction rates", "C-C1 hist rates": "Strict project evidence",
              "B-e4 plan-implied": "Government-plan construction rates", "C-C4 plan rates": "Expanded pipeline, plan construction limits"}
SRC_FILES = ["src/korea2035/integrated/data.py", "src/korea2035/integrated/optimise.py", "src/korea2035/integrated/analysis.py"]
TECH_NAME = {"solar": "Solar PV", "onshore": "Onshore wind", "offshore": "Offshore wind"}

# original published sources (citations used in the notes and the register)
SRC = {
    "IRENA_CAP": "IRENA (2026) Renewable Capacity Statistics 2026 - statistics extract 2026 H1 (IRENASTAT), accessed 2026-11-09",
    "KPX_GEN": "KPX EPSIS (2026) Generation by energy source, menu 060102, and by generation source, menu 060101, annual; accessed 2026-11-09",
    "BP11_ANNEX": "MOTIE (2025) (별첨) 제11차 전력수급기본계획 (2024~2038) 주요내용, 21 Feb 2025, table '11차 전기본 재생에너지 보급전망'",
    "BP11_KEEI": "KEEI (2026) World Energy Market Insight 26-9, p.8 table (compilation of MOTIE 2025 11th Basic Plan data)",
    "BP10": "MOTIE (2023) 제10차 전력수급기본계획 (2022~2036), p.47 table",
    "IRENA_COST": "IRENA (2025) Renewable Power Generation Costs in 2024 - Summary, Table S1 / text p.4",
    "KWEA": "Korea Wind Energy Association (2024) Journal of Wind Energy 15(3), offshore economics study, p.30",
    "KEA_POT": "KEA New & Renewable Energy White Paper 2020, as reported by Hankook Ilbo (2024-07-22)",
    "P2B": "Author's independently compiled project register, Phase 2B snapshot 2026-11-2b (GEM trackers, MCEE/MOTIE, GENCO data.go.kr, press)",
    "MODEL": "Model assumption implemented in the Python LP",
}


def loc(pattern: str) -> str:
    for f in SRC_FILES:
        for i, line in enumerate((REPO / f).read_text(encoding="utf-8").splitlines(), 1):
            if pattern in line:
                return f"{f}:{i}"
    raise KeyError(f"pattern not found in source: {pattern}")


def cfgs(I):
    return {m: A.make(I, demand="B_official", **A.DEPLOY[m]) for m in A.DEPLOY if A.DEPLOY[m]["model"] != "A"}


def fmt(v, d=4):
    if isinstance(v, str):
        return v
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "N/A"
    v = round(float(v), d) + 0.0
    s = f"{v:,.{d}f}".rstrip("0").rstrip(".") if d else f"{v:,.0f}"
    return s


TEXT_HEADS = {"Row", "Parameter", "Item", "Assumption", "Unit", "Type", "Note", "Check", "Result", "Detail", "Step", "Applied to"}


def md_table(df: pd.DataFrame, cols: list[str], heads: list[str]) -> str:
    out = ["| " + " | ".join(heads) + " |", "|" + "|".join("---" if h in TEXT_HEADS else "---:" for h in heads) + "|"]
    for r in df[cols].itertuples(index=False):
        out.append("| " + " | ".join(str(x) for x in r) + " |")
    return "\n".join(out)


# ------------------------------------------------------------------------------------------------ Table A1
def table_a1(I):
    e = I.envelopes
    e4 = e["e4_plan_implied"]
    R = []

    def row(panel, rid, par, unit, vals, vtype, src, py, scen, note, sys_=np.nan):
        d = {"table": "A1", "panel": panel, "row_id": rid, "parameter": par, "unit": unit, "solar": vals.get("solar", np.nan),
             "onshore": vals.get("onshore", np.nan), "offshore": vals.get("offshore", np.nan), "system": sys_,
             "value_type": vtype, "original_source": src, "python_location": py, "applies_to_scenarios": scen, "notes": note}
        R.append(d)
    allsc = "all"
    row("A. Installed capacity and existing generation", "A1.1", "Installed capacity, end-2025 (stock)", "GW", I.k0, "observed", SRC["IRENA_CAP"],
        loc('I.k0 = {"solar"'), allsc, "1")
    row("A. Installed capacity and existing generation", "A1.2", "Generation 2025, solar (KPX)", "TWh", {"solar": I.kpx_comp_2025["solar"]}, "observed",
        SRC["KPX_GEN"], loc('def kpx_components_2025'), allsc, "2")
    row("A. Installed capacity and existing generation", "A1.3", "Generation 2025, wind (onshore + offshore, not separated by KPX)", "TWh", {},
        "observed", SRC["KPX_GEN"], loc('def kpx_components_2025'), allsc, "2", sys_=I.kpx_comp_2025["wind"])
    for rid, k, nm in (("A1.4", "hydro", "hydro"), ("A1.5", "bioenergy", "bioenergy"), ("A1.6", "marine", "marine")):
        row("A. Installed capacity and existing generation", rid, f"Generation 2025, {nm} (KPX)", "TWh", {}, "observed", SRC["KPX_GEN"],
            loc('def kpx_components_2025'), allsc, "3", sys_=I.kpx_comp_2025[k])
    row("A. Installed capacity and existing generation", "A1.7", "Non-VRE renewables held constant to 2035 (hydro + bioenergy + marine), central", "TWh/yr", {},
        "observed (held constant: model assumption)", SRC["KPX_GEN"], loc("I.h_official = ("), allsc, "3", sys_=I.h_official[1])
    row("A. Installed capacity and existing generation", "A1.8", "Non-VRE renewables, sensitivity range (2018-25 min-max)", "TWh/yr", {}, "observed range",
        SRC["KPX_GEN"], loc("I.h_official = ("), "sensitivity", "3", sys_=f"{fmt(I.h_official[0])}-{fmt(I.h_official[2])}")
    for rid, k, nm in (("B1.1", 1, "central"), ("B1.2", 0, "lower"), ("B1.3", 2, "upper")):
        row("B. Capacity factors and generation accounting", rid, f"Capacity factor, {nm}", "fraction", {t: I.cf["official"][t][k] for t in TECHS},
            "estimated from observed data (solar, onshore); external assumption (offshore)", f"{SRC['KPX_GEN']}; {SRC['IRENA_CAP']}; offshore: {SRC['KWEA']} / {SRC['IRENA_COST']}",
            loc("cf_kpx[t] = (") + "; " + loc("off = (0.233, 0.30, 0.42)"), "central: all; lower/upper: sensitivity", "4")
    row("B. Capacity factors and generation accounting", "B1.4", "Energy conversion at capacity factor 1", "TWh per GW-year", {}, "model constant", SRC["MODEL"],
        loc("HOURS = 8.76"), allsc, "5", sys_=HOURS)
    row("B. Capacity factors and generation accounting", "B1.5", "Generation weight in 2035 of additions commissioned 2026-2034", "fraction", {t: 1.0 for t in TECHS},
        "model assumption", SRC["MODEL"], loc("return 1.0 if y < 2035 else self.c.a"), allsc, "5")
    row("B. Capacity factors and generation accounting", "B1.6", "Generation weight in 2035 of additions commissioned in 2035", "fraction", {t: 0.5 for t in TECHS},
        "model assumption", SRC["MODEL"], loc("a: float = 0.5"), "all (sensitivity 0 and 1)", "5")
    row("B. Capacity factors and generation accounting", "B1.7", "Retirements 2026-2035 (default)", "GW", {t: 0.0 for t in TECHS}, "model assumption",
        SRC["MODEL"], loc("retire: dict | None = None"), allsc, "6")
    row("B. Capacity factors and generation accounting", "B1.8", "Retirements 2026-2035 (sensitivity, 25-year life)", "GW",
        {t: float(sum(I.retire[t])) for t in TECHS}, "model assumption (sensitivity)", SRC["IRENA_CAP"], loc("I.retire[t] = [float(a.loc[y - 25])"), "sensitivity", "6")
    for rid, en, nm in (("C1.1", "e1_sustained_median", "Historical sustained limit (2018-25 median net additions)"),
                        ("C1.2", "e2_max_5yr", "Historical limit, maximum 5-year mean (2018-25)"),
                        ("C1.3", "e3_peak", "Historical peak limit (2018-25 maximum)")):
        row("C. Annual construction limits (flows)", rid, nm, "GW/yr", {t: e[en][t][0] for t in TECHS}, "model assumption (from observed data)",
            SRC["IRENA_CAP"], loc('hist = {"e1_sustained_median"'), {"e1_sustained_median": "B-e1 sustained; C-* hist rates (solar, onshore only)",
                                                                       "e2_max_5yr": "B-e2 max 5-yr", "e3_peak": "B-e3 peak; C-* peak rates (solar, onshore only)"}[en], "7")
    row("C. Annual construction limits (flows)", "C2.1", "Government-plan solar limit, 2026-2030", "GW/yr", {"solar": e4["solar"][0]}, "government projection (net)",
        SRC["BP11_ANNEX"], loc('I.envelopes["e4_plan_implied"] ='), "B-e4 plan-implied; C-* plan rates", "8")
    row("C. Annual construction limits (flows)", "C2.2", "Government-plan solar limit, 2031-2035", "GW/yr", {"solar": e4["solar"][5]}, "government projection (net)",
        SRC["BP11_ANNEX"], loc('I.envelopes["e4_plan_implied"] ='), "B-e4 plan-implied; C-* plan rates", "8")
    for rid, k, per in (("C2.3", 0, "2026-2030"), ("C2.4", 5, "2031-2035")):
        row("C. Annual construction limits (flows)", rid, f"Government-plan COMBINED onshore + offshore wind limit, {per} (one shared constraint)", "GW/yr",
            {"onshore": "shared (row " + rid + ")", "offshore": "shared (row " + rid + ")"}, "government projection (net)", SRC["BP11_ANNEX"],
            loc('I.groups["e4_plan_implied"]'), "B-e4 plan-implied; C-* plan rates", "9", sys_=e4["wind"][k])
    row("C. Annual construction limits (flows)", "C3.1", "Offshore annual limit in C-* hist and peak rates pathways", "GW/yr", {"offshore": "None"},
        "model assumption", SRC["MODEL"], loc('envd = {t: I.envelopes[env][t] for t in ("solar", "onshore")}'), "C-C1..C4 hist/peak rates", "10")
    row("C. Annual construction limits (flows)", "C3.2", "First year unnamed additions permitted, Model B", "year", {"solar": 2026, "onshore": 2026, "offshore": 2030},
        "model assumption", SRC["MODEL"], loc("allow, proj = None, None, {"), "B-*", "11")
    row("C. Annual construction limits (flows)", "C3.3", "First year unnamed additions permitted, Model C", "year", {"solar": 2026, "onshore": 2026, "offshore": "None"},
        "model assumption", SRC["MODEL"], loc("NO_OFFSHORE_UNNAMED = {"), "C-* (except '+ unidentified offshore')", "11")
    row("C. Annual construction limits (flows)", "C3.4", "Last year of construction / commissioning", "year", {t: 2035 for t in TECHS}, "model assumption", SRC["MODEL"],
        loc("YEARS = list(range(2026, 2036))"), allsc, "5")
    for rid, t in (("D1.1", "solar"), ):
        pass
    row("D. Indicative capital costs", "D1.1", "Capital cost (total installed cost, global weighted average)", "2024 USD/kW", I.capex_usd, "external assumption",
        SRC["IRENA_COST"], loc("I.capex_usd = {"), "all (min-CAPEX objective and indicative CAPEX)", "12")
    for rid, k in (("E1.1", "technical"), ("E1.2", "market")):
        row("E. Resource-potential limits", rid, f"Resource potential, {k} (cap on 2035 generation)", "TWh/yr", I.potential[k], "external assumption (secondary-reported)",
            SRC["KEA_POT"], loc('I.potential = {"technical"'), f"A-{k} only (not used in the four principal scenarios)", "13")
    return pd.DataFrame(R)


# ------------------------------------------------------------------------------------------------ Table A2
def table_a2(I):
    P = I.projects
    ex = pd.read_csv(P2B / "excluded_discontinued_sensitivity.csv")
    R = []

    def row(panel, rid, item, unit, f_, vtype, note, src=SRC["P2B"], py=""):
        d = {"table": "A2", "panel": panel, "row_id": rid, "item": item, "unit": unit, "value_type": vtype, "notes": note,
             "original_source": src, "python_location": py or loc("def eligible_projects")}
        for tier in ("C1", "C2", "C3", "C4"):
            d[tier] = f_(P[P["tier"] == tier], tier)
        R.append(d)
    row("Tier definition", "T1", "Project-verification basis admitted", "-", lambda d, t: {"C1": "primary_verified", "C2": "incl_secondary_press",
        "C3": "incl_tracker", "C4": "incl_tracker"}[t], "model assumption", "14", py=loc("TIERS = {"))
    row("Tier definition", "T2", "Commissioning-date scenario", "-", lambda d, t: {"C1": "central", "C2": "central", "C3": "central", "C4": "accelerated"}[t],
        "model assumption", "14", py=loc("TIERS = {"))
    row("Eligible capacity", "P1", "Eligible projects (count)", "projects", lambda d, t: int(len(d)), "register (observed classification)", "15")
    for i, t_ in enumerate(TECHS):
        row("Eligible capacity", f"P{2 + i}", f"Eligible capacity, {TECH_NAME[t_]}", "GW", lambda d, t, t_=t_: float(d[d["tech"] == t_]["mw"].sum()) / 1000,
            "register", "15")
        row("Eligible capacity", f"P{2 + i}n", f"Eligible projects, {TECH_NAME[t_]}", "projects", lambda d, t, t_=t_: int((d["tech"] == t_).sum()), "register", "15")
    row("Eligible capacity", "P5", "Eligible capacity, total", "GW", lambda d, t: float(d["mw"].sum()) / 1000, "register", "15")
    classes = [("construction independently documented", "Construction evidence"), ("financing/FID documented", "Financing / FID evidence"),
               ("auction/offtake documented", "Auction or offtake evidence"), ("permitting and grid approvals documented", "Permitting / grid-approval evidence"),
               ("early-stage development only", "Early-stage development only"), ("no sufficiently verified delivery milestones", "No verified delivery milestones")]
    for j, (k, nm) in enumerate(classes):
        row("Delivery evidence (not a probability)", f"E{j + 1}", f"{nm}: capacity", "GW", lambda d, t, k=k: float(d[d["delivery_verification"] == k]["mw"].sum()) / 1000,
            "register (evidence class)", "16")
        row("Delivery evidence (not a probability)", f"E{j + 1}n", f"{nm}: projects", "projects", lambda d, t, k=k: int((d["delivery_verification"] == k).sum()),
            "register (evidence class)", "16")
    row("Delivery evidence (not a probability)", "E7", "Capacity flagged 'weak delivery evidence' in the model", "GW",
        lambda d, t: float(d[d["weak_delivery_evidence"]]["mw"].sum()) / 1000, "model classification", "16", py=loc('"weak_delivery_evidence": r["delivery_verification"] not in'))
    for j, (k, nm) in enumerate([("official or developer verified", "Project verified by official or developer source"),
                                 ("corroborated secondary evidence", "Project verified by corroborated press / secondary evidence"),
                                 ("tracker-only", "Project known from tracker only")]):
        row("Project verification (existence, not delivery)", f"V{j + 1}", f"{nm}: capacity", "GW",
            lambda d, t, k=k: float(d[d["project_verification"] == k]["mw"].sum()) / 1000, "register", "17")
    for j, (k, nm) in enumerate([("tracker_target_year", "COD from tracker target year"), ("evidence_target_year", "COD from documented target year"),
                                 ("scenario_lead_time_assumption", "COD from lead-time assumption")]):
        row("Commissioning dates", f"D{j + 1}", f"{nm}: capacity", "GW", lambda d, t, k=k: float(d[d["cod_basis"] == k]["mw"].sum()) / 1000,
            "register / model assumption", "18")
    row("Commissioning dates", "D4", "Earliest commissioning-window start", "year", lambda d, t: int(d["window_start"].min()), "register / model assumption", "18")
    row("Commissioning dates", "D5", "Latest commissioning-window start", "year", lambda d, t: int(d["window_start"].max()), "register / model assumption", "18")
    row("Commissioning dates", "D6", "Commissioning-window end", "year", lambda d, t: int(d["window_end"].max()), "model assumption", "18")
    row("Exclusions", "X1", "Cancelled or withdrawn capacity excluded before tiering", "GW", lambda d, t: float(ex["confirmed_mw"].sum()) / 1000,
        "register (evidenced terminal status)", "19", src=SRC["P2B"] + "; results/phase2/2026-11-2b/phase2b/excluded_discontinued_sensitivity.csv",
        py="src/korea2035/phase2/phase2b.py (terminal-status exclusion)")
    row("Exclusions", "X2", "Cancelled or withdrawn projects excluded", "projects", lambda d, t: int(len(ex)), "register", "19",
        src="results/phase2/2026-11-2b/phase2b/excluded_discontinued_sensitivity.csv", py="src/korea2035/phase2/phase2b.py (terminal-status exclusion)")
    return pd.DataFrame(R)


# ------------------------------------------------------------------------------------------------ Table A3
def table_a3(I, C):
    acc = pd.read_csv(INT / "required_acceleration.csv").set_index(["deployment", "demand_case"])["required_envelope_multiplier"]
    h = pd.read_csv(INT / "optimisation_scenario_results.csv")
    h = h[h["objective"] == "min_gw"].set_index(["deployment", "demand_case"])
    E = dict(zip(I.demand["case"], I.demand["e_2035"]))
    R = []

    def row(panel, rid, item, unit, f_, vtype, note, py=""):
        d = {"table": "A3", "panel": panel, "row_id": rid, "item": item, "unit": unit, "value_type": vtype, "notes": note, "python_location": py}
        for m in MAIN:
            d[m] = f_(m, C[m])
        R.append(d)

    def cap(c, t, k):
        for g, techs in (c.groups or {}).items():
            if t in techs:
                return c.m * c.envelope[g][k], g
        return None, None
    P1 = "1. Scenario inputs"
    row(P1, "S1", "Scenario", "-", lambda m, c: MAIN_LABEL[m], "label", "20")
    row(P1, "S2", "Model family", "-", lambda m, c: c.model, "model structure", "20", loc("DEPLOY = {"))
    row(P1, "S3", "Project-evidence tier", "-", lambda m, c: A.DEPLOY[m].get("tier", "none"), "model structure", "14", loc("DEPLOY = {"))
    row(P1, "S4", "Construction-limit set", "-", lambda m, c: A.DEPLOY[m].get("env"), "model structure", "7", loc("DEPLOY = {"))
    row(P1, "S5", "Solar limit 2026-2030", "GW/yr", lambda m, c: cap(c, "solar", 0)[0], "input", "7, 8")
    row(P1, "S6", "Solar limit 2031-2035", "GW/yr", lambda m, c: cap(c, "solar", 5)[0], "input", "7, 8")
    row(P1, "S7", "Onshore-only limit (per year)", "GW/yr", lambda m, c: cap(c, "onshore", 0)[0] if cap(c, "onshore", 0)[1] == "onshore" else "N/A", "input", "7")
    row(P1, "S8", "Combined onshore + offshore wind limit 2026-2030", "GW/yr", lambda m, c: cap(c, "onshore", 0)[0] if cap(c, "onshore", 0)[1] == "wind" else "N/A",
        "input", "9")
    row(P1, "S9", "Combined onshore + offshore wind limit 2031-2035", "GW/yr", lambda m, c: cap(c, "onshore", 5)[0] if cap(c, "onshore", 5)[1] == "wind" else "N/A",
        "input", "9")
    row(P1, "S10", "Offshore-only annual limit", "GW/yr", lambda m, c: (cap(c, "offshore", 0)[0] if cap(c, "offshore", 0)[1] == "offshore" else
                                                                         "N/A" if cap(c, "offshore", 0)[1] == "wind" else "none"), "input", "10")
    row(P1, "S11", "Offshore construction capped per year", "yes/no", lambda m, c: "yes" if cap(c, "offshore", 0)[1] else "no", "input", "10")
    row(P1, "S12", "Unnamed solar/onshore permitted from", "year", lambda m, c: c.allow_unnamed["solar"], "input", "11")
    row(P1, "S13", "Unnamed (unidentified) offshore permitted from", "year", lambda m, c: c.allow_unnamed["offshore"] if c.allow_unnamed["offshore"] else "not permitted",
        "input", "11")
    row(P1, "S14", "Eligible named capacity", "GW", lambda m, c: float(c.projects["mw"].sum()) / 1000 if c.projects is not None else 0.0, "input", "15")
    row(P1, "S15", "Named commissioning window", "years", lambda m, c: (f"{int(c.projects['window_start'].min())}-2035" if c.projects is not None else "N/A"),
        "input", "18")
    row(P1, "S16", "Total generation 2035 (central case)", "TWh", lambda m, c: c.e_2035, "government projection", "21")
    row(P1, "S17", "Renewable share target", "fraction", lambda m, c: THETA, "policy target", "21", loc("THETA = 0.30"))
    row(P1, "S18", "Renewable generation requirement (0.30 x 691.5)", "TWh", lambda m, c: THETA * c.e_2035, "derived from target", "21", loc('names.append("target_30pct")'))
    row(P1, "S19", "Capacity-factor basis", "-", lambda m, c: "official (KPX), central", "input", "4")
    P2 = "2. Calculated optimisation results (outputs, not inputs)"
    for d in ("B_official", "A_constant", "V_bp10_interp", "S_stress"):
        row(P2, f"R1-{d}", f"Minimum uniform multiplier of the scenario's limits to reach 30% ({d}, E = {fmt(E[d], 3)} TWh)", "x", lambda m, c, d=d: float(acc[(m, d)]),
            "optimisation output", "22", loc("def required_multiplier"))
    row(P2, "R2", "Maximum renewable generation 2035 at unscaled limits", "TWh", lambda m, c: float(h.loc[(m, "B_official"), "re_achieved_twh"]), "optimisation output", "23")
    for d in ("B_official", "A_constant", "V_bp10_interp", "S_stress"):
        row(P2, f"R3-{d}", f"Shortfall against 30% ({d})", "TWh", lambda m, c, d=d: float(h.loc[(m, d), "shortfall_twh"]), "optimisation output", "23")
    row(P2, "R4", "Share of 2035 renewable output from weakly evidenced projects", "%", lambda m, c: float(h.loc[(m, "B_official"), "weak_evidence_share_of_re_pct"]),
        "optimisation output", "16")
    return pd.DataFrame(R)


def sensitivity_panel(I):
    E = dict(zip(I.demand["case"], I.demand["e_2035"]))
    s = pd.read_csv(INT / "sensitivity_results.csv")
    sw = s.groupby("parameter")["delta_shortfall_twh"].agg(lambda v: v.abs().sum())
    rows = []

    def add(rid, item, unit, low, central, high, applies, implemented, note, swing=np.nan):
        rows.append({"table": "A3", "panel": "3. Implemented sensitivity assumptions", "row_id": rid, "item": item, "unit": unit, "low": low,
                     "central": central, "high": high, "applies_to": applies, "implemented_in": implemented,
                     "shortfall_swing_twh_c3_plan_official": swing, "notes": note})
    for t in TECHS:
        lo, c, hi = I.cf["official"][t]
        par = {"solar": "solar CF (2018-25 min/max, KPX basis)", "onshore": "wind CF (2018-25 min/max)", "offshore": "offshore CF (0.233 / 0.42 external)"}[t]
        add(f"Z1-{t}", f"Capacity factor, {TECH_NAME[t]}", "fraction", lo, c, hi, "C-C3 plan rates (one-at-a-time); scenario matrix (all three jointly)",
            loc("SENS = [") + "; " + loc("def matrix"), "4", sw.get(par, np.nan))
    add("Z2", "2035 total generation: constant 2025 (KPX utilities)", "TWh", np.nan, E["A_constant"], np.nan, "all scenarios (h3 grid)", loc("I.demand = pd.DataFrame(["), "21")
    add("Z3", "2035 total generation: 11th Basic Plan (central)", "TWh", np.nan, E["B_official"], np.nan, "all scenarios", loc("I.demand = pd.DataFrame(["), "21")
    add("Z4", "2035 total generation: 10th Basic Plan interpolation / stress (+3.9% revision)", "TWh", E["V_bp10_interp"], E["B_official"], E["S_stress"],
        "all scenarios (h3 grid); C-C3 plan rates sensitivity", loc("I.demand = pd.DataFrame(["), "21", sw.get("2035 demand (10th-plan vintage / stress)", np.nan))
    add("Z5", "Non-VRE renewables held constant", "TWh/yr", I.h_official[0], I.h_official[1], I.h_official[2], "C-C3 plan rates", loc("SENS = ["), "3",
        sw.get("non-VRE renewables (2018-25 min/max)", np.nan))
    add("Z6", "Historical solar construction limit: e1 (used in principal scenarios) / e2 / e3", "GW/yr", I.envelopes["e1_sustained_median"]["solar"][0], I.envelopes["e2_max_5yr"]["solar"][0],
        I.envelopes["e3_peak"]["solar"][0], "B-e1 / B-e2 / B-e3; C hist / peak rates", loc("DEPLOY = {"), "7")
    add("Z7", "Construction-limit multiplier m (uniform scaling of the scenario's limits)", "x", 0.5, 1.0, 20.0, "frontier grid 0.5-5.0 (step 0.25); bisection to 20",
        loc("def required_multiplier") + "; " + loc("def frontier"), "22")
    add("Z8", "Project-evidence tier (C2 / C3 / C4)", "tier", "C2", "C3", "C4", "C-C3 plan rates", loc("SENS = ["), "14", sw.get("evidence tier (C2 / C4)", np.nan))
    add("Z9", "Named-project commissioning delay", "years", 0, 0, 2, "C-C3 plan rates; scenario matrix (+1, +2)", loc("SENS = ["), "24",
        sw.get("named-project commissioning delay (+2y / none)", np.nan))
    add("Z10", "2035 commissioning availability a", "fraction", 0.0, 0.5, 1.0, "C-C3 plan rates", loc("SENS = ["), "5", sw.get("2035 commissioning availability (a=0 / a=1)", np.nan))
    add("Z11", "Retirements (25-year life)", "GW", 0.0, 0.0, float(sum(I.retire["solar"]) + sum(I.retire["onshore"])), "C-C3 plan rates", loc("SENS = ["), "6",
        sw.get("retirements (25-yr life / none)", np.nan))
    add("Z12", "Statistical coverage of CFs (KPX / Ember)", "basis", "KPX", "KPX", "Ember", "C-C3 plan rates", loc("SENS = ["), "25",
        sw.get("statistical coverage (KPX / Ember CFs)", np.nan))
    add("Z13", "Objective: minimum GW vs minimum indicative CAPEX", "-", "min GW", "min GW", "min CAPEX", "all scenarios", loc("def solve(self)"), "26")
    add("Z14", "Discount rates applied to the CAPEX schedule: 0, 0.05 and 0.08 (present value, post-processing; no central value)", "fraction", 0.0, np.nan, 0.08, "investment table (all solved scenarios)",
        loc("for rate in (0.0, 0.05, 0.08)"), "27")
    q = I.krw_offshore["bn_krw_per_mw"]
    add("Z15", "Korean offshore project budgets (recorded; not used in the LP)", "bn KRW/MW (nominal)", float(q.min()), float(q.median()), float(q.max()),
        "investment table (offshore GW x KRW/MW)", loc('_reg(I, "capex_offshore_korean_projects"'), "27")
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------ annual limits
def annual_limits(C):
    rows = []
    for m, c in C.items():
        for k, y in enumerate(YEARS):
            covered = set()
            for g, techs in (c.groups or {}).items():
                covered |= set(techs)
                rows.append({"model_id": m, "year": y, "constraint_group": g, "technologies": "+".join(techs), "combined_constraint": len(techs) > 1,
                             "cap_gw_per_yr": c.m * c.envelope[g][k], "applies_to": "named + unnamed additions together",
                             "envelope_set": A.DEPLOY[m].get("env"), "unnamed_permitted": "; ".join(
                                 f"{t}:{'yes' if c.allow_unnamed.get(t) and y >= c.allow_unnamed[t] else 'no'}" for t in techs)})
            for t in TECHS:
                if t not in covered:
                    rows.append({"model_id": m, "year": y, "constraint_group": "none", "technologies": t, "combined_constraint": False, "cap_gw_per_yr": np.nan,
                                 "applies_to": "no annual limit: named projects limited only by project MW and commissioning windows",
                                 "envelope_set": A.DEPLOY[m].get("env"),
                                 "unnamed_permitted": f"{t}:{'yes' if c.allow_unnamed.get(t) and y >= c.allow_unnamed[t] else 'no'}"})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------ register
def register(A1, A2, A3, Z, I):
    reg = pd.read_csv(INT / "model_parameter_register.csv")
    R = []
    for r in A1.to_dict("records"):
        for t in ("solar", "onshore", "offshore", "system"):
            v = r[t]
            if isinstance(v, float) and np.isnan(v):
                continue
            R.append({"table_row": r["row_id"], "parameter": r["parameter"], "technology": t, "value": v, "unit": r["unit"], "value_type": r["value_type"],
                      "original_source": r["original_source"], "python_location": r["python_location"], "applies_to_scenarios": r["applies_to_scenarios"]})
    for r in A3[A3["panel"].str.startswith("1.")].to_dict("records"):
        for m in MAIN:
            R.append({"table_row": r["row_id"], "parameter": r["item"], "technology": "scenario", "value": r[m], "unit": r["unit"], "value_type": r["value_type"],
                      "original_source": SRC["MODEL"] if r["value_type"] in ("input", "model structure", "label") else SRC["BP11_KEEI"],
                      "python_location": r["python_location"] or loc("def make("), "applies_to_scenarios": m})
    df = pd.DataFrame(R)
    # dataset file + row / evidence id
    ds = {"A1.1": ("data/processed/korea_historical_baseline_2000_2025.csv; data/processed/korea_capacity_2000_2025.csv", "year=2025; technology components"),
          "A1.2": ("data/raw/kpx/kpx_generation_by_energy_2000_2025.csv (git-ignored)", "year=2025, column_header=Total, label_en=Solar Power"),
          "A1.3": ("data/raw/kpx/kpx_generation_by_energy_2000_2025.csv (git-ignored)", "year=2025, column_header=Total, label_en=Wind Power"),
          "A1.4": ("data/raw/kpx/kpx_generation_by_energy_2000_2025.csv (git-ignored)", "label_en=Hydro Power"),
          "A1.5": ("data/raw/kpx/kpx_generation_by_energy_2000_2025.csv (git-ignored)", "label_en=Bio Energy"),
          "A1.6": ("data/raw/kpx/kpx_generation_by_energy_2000_2025.csv (git-ignored)", "label_en=Marine Energy"),
          "A1.7": ("data/raw/kpx/kpx_generation_by_energy_2000_2025.csv (git-ignored)", "2025 hydro + bioenergy + marine"),
          "A1.8": ("data/processed/cross_source_discrepancies.csv", "KPX strict renewables - solar - wind, 2018-2025"),
          "B1.1": ("data/processed/cross_source_discrepancies.csv; korea_historical_baseline_2000_2025.csv; data/phase3_integrated/evidence/evidence_integrated.csv",
                   "KPX solar/wind TWh 2018-25 / (8.76 x avg IRENA GW); offshore INT-KWEA-OFFCF, INT-IRENA-CF-OFF"),
          "B1.2": ("as B1.1", "2018-25 minimum; offshore INT-KWEA-OFFCF (0.233)"), "B1.3": ("as B1.1", "2018-25 maximum; offshore INT-IRENA-CF-OFF (0.42)"),
          "B1.8": ("data/processed/korea_historical_baseline_2000_2025.csv", "net additions 2001-2010"),
          "C1.1": ("data/processed/korea_capacity_2000_2025.csv (via phase3b.data.baseline)", "annual net additions 2018-2025, median"),
          "C1.2": ("as C1.1", "max of 5-year rolling mean"), "C1.3": ("as C1.1", "maximum"),
          "C2.1": ("data/phase2/evidence/manual_evidence.csv", "M-BP-2025-solar, M-BP-2030-solar: (55.7-32.0)/5"),
          "C2.2": ("data/phase2/evidence/manual_evidence.csv", "M-BP-2030-solar, M-BP-2036-solar: (72.9-55.7)/6"),
          "C2.3": ("data/phase2/evidence/manual_evidence.csv", "M-BP-2025-wind_, M-BP-2030-wind_: (18.3-3.0)/5"),
          "C2.4": ("data/phase2/evidence/manual_evidence.csv", "M-BP-2030-wind_, M-BP-2036-wind_: (35.5-18.3)/6"),
          "D1.1": ("data/phase3_integrated/evidence/evidence_integrated.csv", "INT-IRENA-TIC"),
          "E1.1": ("data/phase3_integrated/evidence/evidence_integrated.csv", "INT-WP-SOLAR-TECH, INT-WP-WIND-TECH"),
          "E1.2": ("data/phase3_integrated/evidence/evidence_integrated.csv", "INT-WP-SOLAR-MKT, INT-WP-WIND-MKT"),
          "S14": (f"{D.PIPE}/scenario_project_assignments.csv; results/phase2/2026-11-2b/phase2b/project_classification.csv", "in_horizon=True, tier mapping"),
          "S16": ("data/phase3b/evidence/evidence_phase3b.csv", "P3B-KEEI-G2035"), "S18": ("data/phase3b/evidence/evidence_phase3b.csv", "0.30 x P3B-KEEI-G2035")}
    df["input_dataset"] = df["table_row"].map(lambda k: ds.get(k, ("python implementation", "-"))[0])
    df["dataset_row_or_evidence_id"] = df["table_row"].map(lambda k: ds.get(k, ("", "-"))[1])
    ry = {"A1": "2025", "B1.1": "2018-2025", "B1.2": "2018-2025", "B1.3": "2018-2025", "C1": "2018-2025", "C2": "2025-2036 (plan)", "D1": "2024", "E1": "2020",
          "S16": "2035 (plan)", "S18": "2035"}
    df["reference_year"] = df["table_row"].map(lambda k: next((v for p, v in ry.items() if k.startswith(p)), "-"))
    # cross-check against the committed parameter register where names overlap
    chk = []
    m = reg.set_index("parameter")["value"]
    pairs = {("A1.1", t): f"existing_capacity_end2025_{t}" for t in TECHS}
    pairs.update({("B1.1", t): f"cf_{t}_official" for t in TECHS})
    pairs.update({("D1.1", t): f"capex_{t}" for t in TECHS})
    pairs.update({("C1.1", t): f"envelope_e1_sustained_median_{t}" for t in TECHS})
    pairs.update({("C1.3", t): f"envelope_e3_peak_{t}" for t in TECHS})
    for (rid, t), p in pairs.items():
        v = df[(df["table_row"] == rid) & (df["technology"] == t)]["value"].iloc[0]
        chk.append((f"register {p} (committed register is rounded to 6 significant figures)", float(f"{float(v):.6g}") == float(m[p])))
    return df[["table_row", "parameter", "technology", "value", "unit", "value_type", "original_source", "reference_year", "input_dataset",
               "dataset_row_or_evidence_id", "python_location", "applies_to_scenarios"]], chk


# ------------------------------------------------------------------------------------------------ validation
def validate(I, C, A1, A2, A3, AL):
    chk = []

    def ck(name, ok, detail=""):
        chk.append({"check": name, "result": "PASS" if ok else "FAIL", "detail": detail})
    a1 = A1.set_index("row_id")
    for t in TECHS:
        ck(f"A1.1 {t} capacity = D.load().k0", a1.at["A1.1", t] == I.k0[t], fmt(I.k0[t], 6))
        ck(f"B1.1 {t} CF = central CF in every principal Config", all(C[m].cf[t] == a1.at["B1.1", t] for m in MAIN), fmt(a1.at["B1.1", t], 6))
        ck(f"D1.1 {t} CAPEX = Config.capex", all(C[m].capex[t] == a1.at["D1.1", t] for m in MAIN), fmt(a1.at["D1.1", t]))
    ck("A1.7 non-VRE = Config.h in every principal scenario", all(abs(C[m].h - a1.at["A1.7", "system"]) < 1e-12 for m in MAIN), fmt(a1.at["A1.7", "system"], 4))
    ck("A1.4+A1.5+A1.6 = A1.7", abs(a1.at["A1.4", "system"] + a1.at["A1.5", "system"] + a1.at["A1.6", "system"] - a1.at["A1.7", "system"]) < 1e-9)
    ck("KPX 2025 strict renewables = solar + wind + hydro + bio + marine",
       abs(sum(I.kpx_comp_2025[k] for k in ("solar", "wind", "hydro", "bioenergy", "marine")) - float(I.kpx.loc[2025, "kpx_strict_renewables_twh"])) < 1e-6)
    e4 = C["B-e4 plan-implied"]
    ck("plan wind limit is ONE combined constraint covering onshore and offshore", e4.groups["wind"] == ["onshore", "offshore"] and "onshore" not in e4.groups)
    ck("C2.3/C2.4 combined wind value = envelope", a1.at["C2.3", "system"] == e4.envelope["wind"][0] and a1.at["C2.4", "system"] == e4.envelope["wind"][5],
       f"{fmt(e4.envelope['wind'][0])} / {fmt(e4.envelope['wind'][5])}")
    ck("plan wind limits sum to 29.63 GW over 2026-2035", abs(sum(e4.envelope["wind"]) - 29.6333) < 1e-3, fmt(sum(e4.envelope["wind"]), 4))
    ck("C-C4 plan rates uses the same combined wind constraint", C["C-C4 plan rates"].groups == e4.groups and C["C-C4 plan rates"].envelope == e4.envelope)
    ck("C-C1 hist rates has no offshore annual limit (offshore not in any group)", all("offshore" not in v for v in C["C-C1 hist rates"].groups.values()))
    ck("B-e1 offshore limit 0.005 GW/yr; unnamed offshore from 2030", abs(C["B-e1 sustained"].envelope["offshore"][0] - 0.005) < 1e-12 and C["B-e1 sustained"].allow_unnamed["offshore"] == 2030)
    ck("Model C principal scenarios forbid unnamed offshore", C["C-C1 hist rates"].allow_unnamed["offshore"] is None and C["C-C4 plan rates"].allow_unnamed["offshore"] is None)
    for m in MAIN:
        lp = O.LP(C[m])
        g, const = lp.gen_coeffs()
        ok = all(abs(g[lp.idx[("x", t, 2035)]] - HOURS * C[m].cf[t] * 0.5) < 1e-12 and abs(g[lp.idx[("x", t, 2034)]] - HOURS * C[m].cf[t]) < 1e-12 for t in TECHS)
        ck(f"{m}: 2035 additions weighted 0.5, 2034 additions 1.0 in the generation row", ok)
        Am, b, bounds, names, _, _ = lp.build()
        ck(f"{m}: target row RHS = 0.30 x 691.5 - existing generation", abs(-b[names.index("target_30pct")] - (0.3 * 691.5 - const)) < 1e-9,
           f"0.30 x {C[m].e_2035} = {THETA * C[m].e_2035:.2f} TWh")
        ck(f"{m}: E2035 = 691.5 TWh", C[m].e_2035 == 691.5)
        al = AL[AL["model_id"] == m]
        ok = all(abs(r["cap_gw_per_yr"] - C[m].envelope[r["constraint_group"]][YEARS.index(r["year"])]) < 1e-12 for r in al[al["constraint_group"] != "none"].to_dict("records"))
        ck(f"{m}: annual_construction_limits.csv equals Config.envelope", ok)
    ck("207.45 = 0.30 x 691.5", abs(THETA * 691.5 - 207.45) < 1e-9)
    elig = pd.read_csv(INT / "project_delivery_constraints.csv")
    elig = elig[elig["objective"] == "eligibility_summary"].groupby("tier")["mw"].sum()
    a2 = A2.set_index("row_id")
    for tier in ("C1", "C2", "C3", "C4"):
        ck(f"A2 {tier} eligible MW = audited eligibility summary", abs(a2.at["P5", tier] * 1000 - elig[tier]) < 1e-6, f"{elig[tier]:.1f} MW")
        tot_classes = sum(a2.at[f"E{j}", tier] for j in range(1, 7))
        ck(f"A2 {tier} evidence classes sum to eligible capacity", abs(tot_classes - a2.at["P5", tier]) < 1e-9)
    sets = {t: set(I.projects[I.projects["tier"] == t]["project_key"]) for t in ("C1", "C2", "C3", "C4")}
    ck("tiers nest by project: C1 <= C2 <= C3 <= C4", sets["C1"] <= sets["C2"] <= sets["C3"] <= sets["C4"])
    ck("construction-evidence capacity = 0.7491 GW in every tier", all(abs(a2.at["E1", t] - 0.7491) < 1e-9 for t in ("C1", "C2", "C3", "C4")))
    a3 = A3.set_index("row_id")
    for m, v in (("B-e1 sustained", 102.705), ("C-C1 hist rates", 104.602), ("B-e4 plan-implied", 173.359), ("C-C4 plan rates", 179.542)):
        ck(f"A3 R2 {m} = validated Section 3.3 output", abs(float(a3.at["R2", m]) - v) < 1e-3, fmt(a3.at["R2", m], 3))
    s33 = pd.read_csv(S33 / "scenario_comparison.csv").set_index("model_id")
    for m in MAIN:
        ck(f"A3 R1 {m} = Section 3.3 required multiplier", abs(float(a3.at["R1-B_official", m]) - s33.at[m, "required_multiplier"]) < 1e-9)
    man = pd.read_csv(REPO / "results/phase3_final_validation/integrated_outputs_sha256.csv")
    ck("committed integrated outputs unchanged (42 SHA-256)", all(hashlib.sha256((REPO / p).read_bytes()).hexdigest() == h for p, h in zip(man["path"], man["sha256"])))
    diff = subprocess.run(["git", "-C", str(REPO), "diff", "--quiet", "94bffbe", "--", "src/korea2035/integrated"]).returncode
    ck("src/korea2035/integrated unchanged since 94bffbe", diff == 0)
    return pd.DataFrame(chk)


# ------------------------------------------------------------------------------------------------ markdown
NOTES_A1 = """**Sources.** The author's calculations use:
- IRENA (2026), *Renewable Capacity Statistics 2026* (IRENASTAT extract 2026 H1);
- KPX EPSIS (2026), annual generation by energy source and by generation source;
- MOTIE (2025), *11th Basic Plan for Electricity Supply and Demand* (annex table of renewable capacity outlook);
- IRENA (2025), *Renewable Power Generation Costs in 2024*;
- KWEA (2024), *Journal of Wind Energy* 15(3);
- KEA, *New & Renewable Energy White Paper 2020* (as reported by Hankook Ilbo, 22 July 2024).

Implementation: `src/korea2035/integrated/` (model code revision `94bffbe`).

**Notes.**
1. **Installed capacity** is the end-of-year stock from IRENA. Onshore and offshore are separated from IRENA's
   component records. IRENA's offshore figure (0.246 GW) is below the 0.292 GW of named operating projects. The
   model uses the IRENA value.
2. **2025 generation** is on the official KPX basis: utilities total, "strict renewables" = solar + wind + hydro +
   bioenergy + marine. KPX does not report onshore and offshore wind separately. These values document the baseline
   and calibrate the model; they are not decision variables.
3. **Hydro, bioenergy and marine** (KPX 2025) are held constant at the 2025 level in every 2035 scenario. They are
   an additive constant in the generation equation. The 2018–25 minimum–maximum is used only as a sensitivity.
   Fuel cells, IGCC and clean hydrogen/ammonia are excluded.
4. **Capacity factors.**
   - Solar and onshore are effective factors: KPX generation divided by 8.76 × the average of opening and closing
     IRENA capacity, for each year 2018–25. The central value is the median, and the bounds are the minimum and
     maximum. Curtailment and outages are therefore embedded.
   - The "onshore" factor is the national wind factor, which includes the small existing offshore fleet.
   - Offshore wind has no Korean generation series, so 0.30 is a labelled researcher midpoint between KWEA 2024
     (0.233) and IRENA's 2024 global average (0.42).
   - In calibration against 2025, the central solar factor reproduces KPX solar to within −0.9%. Wind is
     over-predicted by +19.8%, because 2025 was the lowest wind year of 2018–25. The wind assumption is therefore
     optimistic.
5. **Generation accounting.** 2035 generation is 8.76 × CF × GW (TWh) for the end-2025 stock plus additions.
   - Additions commissioned in 2026–2034 count fully in 2035.
   - Additions commissioned in 2035 count with weight a = 0.5 (half-year availability). a = 0 and a = 1 are tested
     as sensitivities.
   - Construction and commissioning are possible in every year from 2026 to 2035, subject to note 11.
6. **Retirements** are zero by default. The sensitivity retires 2001–2010 additions after a 25-year life.
7. **Historical construction limits** are statistics of IRENA annual *net* additions over 2018–25. They are
   benchmarks, not physical limits.
   - Each applies separately to each technology, and to named and unnamed additions together.
   - In C-* "hist"/"peak" pathways only the solar and onshore values are applied (note 10).
8. **Government-plan solar limits** are the plan's *net* capacity change per year:
   - 2026–2030: (55.7 − 32.0)/5;
   - 2031–2035: (72.9 − 55.7)/6.

   These use the plan's own capacity basis (2025: solar 32.0 GW, wind 3.0 GW), which differs from IRENA's
   30.35 / 2.45 GW. Gross construction would be higher than net.
9. **Government-plan wind limit: one combined constraint.** The plan projects wind (onshore + offshore) only, so the
   model imposes one shared constraint on the two technologies together:
   - Σ (onshore + offshore additions) ≤ 3.06 GW/yr in 2026–2030, i.e. (18.3 − 3.0)/5;
   - ≤ 2.8667 GW/yr in 2031–2035, i.e. (35.5 − 18.3)/6;
   - in total, 29.63 GW over 2026–2035.

   There are **no separate onshore and offshore limits** in plan pathways. The two "shared" cells refer to the same
   constraint and must not be added. The LP decides how the shared limit is split between onshore and offshore.
10. **Offshore wind construction limits by scenario.**
    - **B-e1 / B-e2 / B-e3:** offshore has its own historical limit (0.005 / 0.0346 / 0.10 GW/yr), and all offshore
      is unnamed, permitted from 2030.
    - **B-e4 and C-* plan rates:** offshore shares the combined wind limit (note 9).
    - **C-* "hist" and "peak" rates (including the strict case C-C1):** **no annual offshore limit** is imposed.
      Offshore is limited only by the eligible capacity of named projects and their commissioning windows. In C-C1
      this means at most 0.749 GW in total; in C-C4 peak, up to 14.3 GW in a single year.
11. **Unnamed capacity** is capacity not attached to any named project. In Model B it is permitted for solar and
    onshore from 2026, and for offshore from 2030. In Model C, unnamed offshore is not permitted (except in the
    labelled "+ unidentified offshore" variant), so all Model C offshore must come from eligible named projects.
12. **Capital costs** are IRENA's 2024 global weighted-average total installed costs, in 2024 USD/kW. They are not
    Korea-specific. They are used for the minimum-CAPEX objective and for indicative capital, and exclude grid
    connection, storage, financing, O&M and development costs. No WACC, O&M or NPV enters the LP.
13. **Resource potentials** are secondary-reported KEA White Paper 2020 values. They are imposed only in the Model A
    technical bound (A-technical, A-market), which has no annual construction limits. They do not apply to the four
    principal scenarios.
"""


def a1_md(A1):
    rows = []
    for r in A1.to_dict("records"):
        def c(v, unit=r["unit"]):
            if isinstance(v, str):
                return v
            if isinstance(v, float) and np.isnan(v):
                return "—"
            if unit == "year":
                return str(int(v))
            return fmt(v, 6 if abs(float(v)) < 100 else 0)
        rows.append({"panel": r["panel"], "Row": r["row_id"], "Parameter": r["parameter"], "Unit": r["unit"], "Solar PV": c(r["solar"]),
                     "Onshore wind": c(r["onshore"]), "Offshore wind": c(r["offshore"]), "Other / system-wide": c(r["system"]),
                     "Type": r["value_type"], "Note": r["notes"]})
    df = pd.DataFrame(rows)
    out = ["# Table A1. Technology Parameters and Construction Constraints Used in the Capacity-Expansion Model", "",
           "_All values are model inputs, not optimisation outputs. Stocks (GW) and annual construction flows (GW/yr) are in "
           "separate panels. \"—\" means not applicable to that column; \"shared\" marks one combined constraint (note 9)._", ""]
    for p, g in df.groupby("panel", sort=False):
        out += [f"**{p}**", "", md_table(g, ["Row", "Parameter", "Unit", "Solar PV", "Onshore wind", "Offshore wind", "Other / system-wide", "Type", "Note"],
                                         ["Row", "Parameter", "Unit", "Solar PV", "Onshore wind", "Offshore wind", "Other / system-wide", "Type", "Note"]), ""]
    return "\n".join(out) + "\n" + NOTES_A1


NOTES_A2 = """**Sources.** The author's independently compiled project register is the Phase 2B snapshot `2026-11-2b`. It
combines:
- Global Energy Monitor wind and solar trackers (CC BY 4.0);
- MCEE/MOTIE releases;
- GENCO open datasets (data.go.kr);
- developer and press sources.

Model mapping: `src/korea2035/integrated/data.py: eligible_projects()`; inputs
`data/processed/phase2/2026-11-2b/scenario_project_assignments.csv` and
`results/phase2/2026-11-2b/phase2b/project_classification.csv`.

**Notes.**

14. **Tiers.** Each tier is a cumulative evidence basis combined with a commissioning-date scenario:
    - C1 = officially or developer-verified projects only;
    - C2 adds corroborated secondary (press) evidence;
    - C3 adds tracker-only projects;
    - C1–C3 use central commissioning dates;
    - C4 uses the same evidence basis as C3 with *accelerated* commissioning dates.

    Only projects whose commissioning year falls within 2026–2035 in that scenario are eligible (`in_horizon`).
    The tiers nest by project (verified: C1 ⊂ C2 ⊂ C3 ⊂ C4).
    - C4 contains every C3 project, with an equal or earlier window start.
    - C4 adds the projects that fall inside the horizon only under accelerated dates (169 vs 34 projects).
15. **Eligibility is not delivery.** An eligible project *may* be commissioned by the LP, in any year of its window,
    up to its capacity. It is never forced to commission. Eligible capacity is an upper bound on named commissioning,
    not a forecast.
16. **Delivery evidence** records how far delivery is independently documented. The classes are:
    - construction independently documented;
    - financing/FID documented;
    - auction/offtake documented;
    - permitting and grid approvals documented;
    - early-stage development only;
    - no verified delivery milestones.

    The model flags as *weak delivery evidence* everything except construction or financing/FID evidence. That
    includes auction/offtake and permitting, which are milestones but not evidence of construction. No completion
    probabilities are assigned: the classes are evidence categories, not likelihoods. In every tier, only 0.7491 GW
    (Sinan Wui 390 MW; Yeonggwang Nakwol 359.1 MW, both offshore) has construction evidence. No project has
    documented FID without construction.
17. **Project verification** concerns whether the project exists as described, and is separate from delivery
    evidence. Classes: official or developer source; corroborated secondary/press evidence; tracker only.
18. **Commissioning dates.**
    - The window starts at the project's commissioning year (COD) in the tier's date scenario and ends in 2035.
    - The COD basis is one of: a tracker target year; a documented target year; or the Phase 2B lead-time assumption
      (used where no dated target exists). Lead-time CODs are assumptions, not announced dates.
    - The model's "delay" sensitivity lags only the generation year. Because commissioning is optional within the
      window, it has no effect (note 24).
19. **Cancelled and withdrawn projects.**
    - **Excluded** before tiering: projects with an *evidenced* terminal status, i.e. an explicit discontinuation or
      developer-withdrawal statement (4 offshore projects, 2.25 GW: Donghae Gray Whale phases 1–3 and Firefly).
    - **Retained**: projects with a developer exit or pause reported, but no evidenced discontinuation.
    - **Not a cancellation by itself**: a lost auction award or REC contract removes auction-backed evidence only.

**Offshore construction restrictions** (Table A1, note 10).
- **C-* hist/peak pathways:** named offshore has no annual limit.
- **C-* plan pathways:** named offshore shares the combined wind limit.
- **Model C:** unnamed offshore is never permitted (except in the labelled variant).
"""


def a2_md(A2):
    df = A2.copy()
    for t in ("C1", "C2", "C3", "C4"):
        df[t] = df.apply(lambda r: (str(r[t]) if isinstance(r[t], str) else str(int(r[t])) if r["unit"] in ("projects", "year") else fmt(r[t], 4)), axis=1)
    out = ["# Table A2. Renewable Project-Pipeline Eligibility and Commissioning Assumptions", "",
           "_Capacities are eligible upper bounds for optional commissioning, not delivered capacity. Evidence classes are not "
           "probabilities. Tiers nest by project (C1 ⊂ C2 ⊂ C3 ⊂ C4); C4 applies accelerated commissioning dates to the C3 evidence basis._", ""]
    for p, g in df.groupby("panel", sort=False):
        out += [f"**{p}**", "", md_table(g, ["row_id", "item", "unit", "C1", "C2", "C3", "C4", "notes"],
                                         ["Row", "Item", "Unit", "C1", "C2", "C3", "C4", "Note"]), ""]
    return "\n".join(out) + "\n" + NOTES_A2


NOTES_A3 = """**Sources.**
- **Scenario inputs:** Tables A1 and A2 (`analysis.make()` with `analysis.DEPLOY`).
- **Demand:** KPX (2026); MOTIE (2025) 11th Basic Plan, as compiled by KEEI (2026); MOTIE (2023) 10th Basic Plan.
- **Panel 2:** validated outputs `results/phase3_integrated_assessment/required_acceleration.csv` and
  `optimisation_scenario_results.csv` (code revision `94bffbe`), reproduced byte-for-byte in the Section 3.3 audit
  (`2ce04c1`).

**Notes.**

20. **Model families.**
    - **Model B:** unnamed additions only, within annual limits.
    - **Model C:** named eligible projects (Table A2) plus unnamed solar/onshore, within annual limits.
    - **Model A** (no annual limits; potential caps only) is a technical bound and is not a principal scenario.
21. **Demand and target.**
    - The target is 30% of total 2035 generation on the KPX utilities basis. Under the 11th Basic Plan central case
      (691.5 TWh, KEEI's compilation of the plan's annual series) this gives 207.45 TWh.
    - Alternative cases:
      - constant 2025 generation: 593.571 TWh (requirement 178.07 TWh);
      - 10th Basic Plan, interpolated to 2035: 659.717 TWh (197.92 TWh);
      - stress, 691.5 × 693.3 / 667.3 (one further upward plan revision): 718.443 TWh (215.53 TWh).
    - Demand is exogenous.
22. **Required multiplier m\\*.**
    - m\\* is the smallest uniform scaling of *that scenario's* annual limits at which the shortfall is zero
      (bisection, tolerance 0.005).
    - Its base differs by scenario: historical median rates (B-e1; C-C1 solar/onshore) or the plan's net additions
      (B-e4, C-C4).
    - Multipliers are therefore comparable within a base, not across bases.
    - It is a calculated result, not an input.
23. **Maximum renewable generation.** With the target unattainable, the LP returns the maximum 2035 renewable
    generation under the limits. That value is the same in every demand case, because demand does not affect supply;
    only the shortfall changes.
24. **Delay sensitivity.** Delay shifts only the generation year of an optional commissioning variable. The LP
    re-times projects earlier within their windows, so the effect of delay is **not identified** (it is not shown to
    be zero).
25. **Coverage sensitivity.** The Ember case mixes Ember capacity factors and non-VRE generation with KPX demand. It
    is not a performance-uncertainty test.
26. **Objectives.** In every target-missing principal scenario, the minimum-GW and minimum-CAPEX solutions are
    identical in technology totals, output and capital (Section 3.3 audit).
27. **Cost sensitivities.** Only post-processing of the capital schedule is implemented:
    - present value at 0%, 5% and 8%;
    - Korean offshore budget range in bn KRW/MW (not converted to USD, not used in the LP).

    No WACC, O&M or financing model exists.
"""


def a3_md(A3, Z):
    df = A3.copy()
    for m in MAIN:
        df[m] = df.apply(lambda r: str(r[m]) if isinstance(r[m], str) else str(int(r[m])) if r["unit"] == "year" else fmt(r[m], 4 if r["unit"] in ("x", "%") else 6), axis=1)
    heads = ["Row", "Item", "Unit"] + [f"{MAIN_LABEL[m]} (`{m}`)" for m in MAIN] + ["Note"]
    out = ["# Table A3. Capacity-Expansion Scenarios and Sensitivity Assumptions", "",
           "_Panel 1 contains scenario inputs. Panel 2 contains calculated optimisation results and must not be read as "
           "assumptions. Panel 3 lists only sensitivities already implemented in the validated model._", ""]
    for p, g in df.groupby("panel", sort=False):
        out += [f"**{p}**", "", md_table(g, ["row_id", "item", "unit"] + MAIN + ["notes"], heads), ""]
    z = Z.copy()
    for c in ("low", "central", "high", "shortfall_swing_twh_c3_plan_official"):
        z[c] = z[c].map(lambda v: v if isinstance(v, str) else fmt(v, 4))
    out += ["**3. Implemented sensitivity assumptions**", "",
            md_table(z, ["row_id", "item", "unit", "low", "central", "high", "applies_to", "shortfall_swing_twh_c3_plan_official", "notes"],
                     ["Row", "Assumption", "Unit", "Low", "Central", "High", "Applied to", "Shortfall swing (TWh, C-C3 plan, official)", "Note"]), ""]
    return "\n".join(out) + "\n" + NOTES_A3


FORMULATION = r"""# Mathematical formulation of the existing capacity-expansion LP

_Implementation: `src/korea2035/integrated/optimise.py` (class `LP`), with inputs from `data.py` and scenarios from
`analysis.py`. Code revision `94bffbe`, unchanged. This document describes the implemented model exactly. It adds
nothing._

**What the model is.** An annual national energy-balance LP for one target year, 2035, with ten construction years.
It is **not a least-cost electricity-system model**. It contains:
- no dispatch, hourly balance or reserve;
- no conventional generation;
- no transmission, storage or curtailment variables;
- no O&M, fuel, financing or discounting.

## 1. Sets and indices
| Symbol | Definition | Code |
|---|---|---|
| t ∈ T = {solar, onshore, offshore} | renewable technologies | `TECHS` |
| y ∈ Y = {2026, …, 2035} | construction / commissioning years | `YEARS` |
| p ∈ P | eligible named projects of the scenario's tier (Table A2); t(p) is the project's technology | `Config.projects` |
| g ∈ G | construction-limit groups; each g is a subset of T (e.g. {solar}, {onshore}, or {onshore, offshore} for the combined plan wind limit) | `Config.groups` |

## 2. Fixed parameters (inputs)
| Symbol | Definition | Value (principal scenarios) | Code |
|---|---|---|---|
| E | total generation 2035 | 691.5 TWh (sensitivity 593.571 / 659.717 / 718.443) | `Config.e_2035` |
| θ | renewable share target | 0.30 | `THETA` |
| h | constant hydro + bioenergy + marine generation | 15.7549 TWh | `Config.h` |
| K0_t | installed capacity end-2025 | 30.3464 / 2.20463 / 0.246 GW | `Config.k0` |
| CF_t | capacity factor | 0.150208 / 0.212784 / 0.30 | `Config.cf` |
| 8.76 | TWh per GW-year at CF = 1 | 8.76 | `HOURS` |
| w_y | 2035 generation weight of additions in year y | 1 for y ≤ 2034; a = 0.5 for y = 2035 | `LP.w`, `Config.a` |
| Ret_{t,y} | retirements | 0 (sensitivity only) | `Config.retire` |
| U_{g,y} | annual construction limit of group g | Table A1 panel C; `annual_construction_limits.csv` | `Config.envelope` |
| m | uniform multiplier on all U_{g,y} | 1 (varied only to find m\*) | `Config.m` |
| MW_p, [s_p, 2035] | project capacity and commissioning window (s_p = COD year) | Table A2 | `projects.mw`, `window_start`, `window_end` |
| y⁰_t | first year unnamed additions of t are allowed (none = never) | Table A1 C3.2–C3.3 | `Config.allow_unnamed` |
| Π_t | resource potential (Model A only) | Table A1 E | `Config.potential` |
| c_t | indicative capital cost | 691 / 1041 / 2852 USD/kW | `Config.capex` |

## 3. Decision variables (chosen by the optimisation)
| Variable | Definition | Domain |
|---|---|---|
| x_{t,y} | unnamed capacity additions of technology t in year y (GW) | ≥ 0; fixed to 0 if y < y⁰_t or y⁰_t = none |
| z_{p,y} | commissioning of named project p in year y (GW) | ≥ 0; fixed to 0 outside [s_p, 2035] |
| s | renewable generation shortfall against the target in 2035 (TWh) | ≥ 0 |

## 4. Equations

**Renewable generation in 2035** (the existing fleet and h are constants):

  R = h + Σ_t 8.76·CF_t·[ K0_t − Σ_y w_y·Ret_{t,y} + Σ_y w_y·( x_{t,y} + Σ_{p: t(p)=t} z_{p,y} ) ]

The constant part, h + Σ_t 8.76·CF_t·K0_t, equals 60.4413 TWh. Existing renewable generation therefore enters only
as a fixed constant.

**Installed-capacity accounting** (reporting, `LP.ledger`):

  K_{t,y} = K_{t,y−1} + x_{t,y} + Σ_{p: t(p)=t} z_{p,y} − Ret_{t,y}, with K_{t,2025} = K0_t

K_{t,2035} is the end-2035 stock. The generation equation uses the weights w_y, so additions made in 2035 contribute
half a year.

**Target constraint with shortfall:**

  R + s ≥ θ·E (= 207.45 TWh when E = 691.5)

**Annual construction limits**, for every group g and year y. Named and unnamed additions share the limit:

  Σ_{t∈g} ( x_{t,y} + Σ_{p: t(p)=t} z_{p,y} ) ≤ m·U_{g,y}

- **Historical limit sets (e1–e3):** g ∈ {{solar}, {onshore}, {offshore}}, constant over y.
- **Government plan (e4):** g ∈ {{solar}, {onshore, offshore}}.
  - The **combined wind constraint** is: x_on,y + x_off,y + Σ_{wind projects} z_{p,y} ≤ m·U_{wind,y}, with
    U_wind = 3.06 GW/yr (2026–30) and 2.8667 GW/yr (2031–35).
  - There are no separate onshore or offshore limits.
- **C-* hist/peak rates:** groups {solar} and {onshore} only. There is **no offshore group**, so offshore is limited
  only by the project constraints.

**Project capacity and commissioning window:**

  Σ_y z_{p,y} ≤ MW_p / 1000, and z_{p,y} = 0 for y ∉ [s_p, 2035]

**Resource potential** (Model A only):

  8.76·CF_t·( K0_t + Σ_y w_y·(x_{t,y} + Σ_{p} z_{p,y}) ) ≤ Π_t

## 5. Two-stage lexicographic objective
1. **Stage 1.** min s, subject to all constraints. This gives s\*.
2. **Stage 2.** Two separate LPs, each with the added constraint s ≤ s\* + 10⁻⁶:
   - (a) **minimum capacity:** min Σ_{t,y} x_{t,y} + Σ_{p,y} z_{p,y} (the reported headline objective);
   - (b) **minimum indicative CAPEX:** min Σ_{t,y} c_t·x_{t,y} + Σ_{p,y} c_{t(p)}·z_{p,y}.

The model therefore first minimises the renewable generation shortfall, then separately finds the minimum-capacity
and minimum-CAPEX builds that achieve it.
- **When s\* > 0** (all four principal scenarios), stage 2 must reproduce the maximum achievable generation, so every
  binding limit is filled. The two stage-2 solutions coincide in totals.
- **Required multiplier:** m\* = min{m : s\*(m) = 0}, found by bisection on [0, 20] with tolerance 0.005
  (`required_multiplier`).

## 6. Solver and numerical tolerances
| Item | Value | Code |
|---|---|---|
| Solver | SciPy `linprog(method="highs")` (HiGHS, default tolerances) | `LP.solve` |
| Stage-2 shortfall bound | s ≤ s\* + 1 × 10⁻⁶ TWh | `EPS` |
| Binding-constraint test | slack < 1 × 10⁻⁷ | `LP.summarise` |
| Shortfall reported as zero | s < 1 × 10⁻⁴ TWh | `LP.summarise` |
| Multiplier bisection | tolerance 0.005, upper bound 20 (m\* = ∞ if infeasible at 20) | `required_multiplier` |

## 7. Fixed vs chosen
- **Fixed:** all of section 2, including the scenario choice of tier, limit set, unnamed eligibility, E and the CF
  case.
- **Chosen by the optimisation:**
  - x_{t,y}, z_{p,y} and s;
  - hence which eligible projects are commissioned and when;
  - and how the combined wind limit is split between onshore and offshore.

  Under that combined limit, maximising generation fills it with offshore wherever offshore is eligible, because of
  its higher assumed CF.
- **Non-unique choices:** the choice among same-technology projects and the timing within windows (Section 3.3
  audit).
"""


def readme(FC):
    fc = FC.set_index("item") if FC is not None and len(FC) else None

    def g(k, col="result"):
        try:
            return str(fc.at[k, col]) if fc is not None else "not run"
        except KeyError:
            return "not run"
    kpx = ["data/raw/kpx/kpx_generation_by_source_2000_2025.csv", "data/raw/kpx/kpx_generation_by_energy_2000_2025.csv"]
    hashes = "\n".join(f"| `{k}` | `{hashlib.sha256((REPO / k).read_bytes()).hexdigest()}` | git-ignored (KPX redistribution not confirmed) |" for k in kpx)
    tracked = ["data/processed/korea_historical_baseline_2000_2025.csv", "data/processed/korea_capacity_2000_2025.csv",
               "data/processed/cross_source_discrepancies.csv", "data/phase2/evidence/manual_evidence.csv", "data/phase3b/evidence/evidence_phase3b.csv",
               "data/phase3_integrated/evidence/evidence_integrated.csv", f"{D.PIPE}/scenario_project_assignments.csv", f"{D.PIPE}/projects.csv",
               f"{D.PIPE}/project_costs.csv", "results/phase2/2026-11-2b/phase2b/project_classification.csv"]
    hashes += "\n" + "\n".join(f"| `{k}` | `{hashlib.sha256((REPO / k).read_bytes()).hexdigest()}` | tracked in git |" for k in tracked)
    outs = ["optimisation_scenario_results.csv", "required_acceleration.csv", "capacity_ledger.csv", "technology_capacity_pathways.csv",
            "project_delivery_constraints.csv", "model_parameter_register.csv"]
    ohash = "\n".join(f"| `results/phase3_integrated_assessment/{k}` | `{hashlib.sha256((INT / k).read_bytes()).hexdigest()}` |" for k in outs)
    s33 = pd.read_csv(S33 / "scenario_comparison.csv").set_index("model_id")
    res = "\n".join(f"| {MAIN_LABEL[m]} | `{m}` | {s33.at[m, 're_2035_twh']:.3f} | {s33.at[m, 'shortfall_vs_207_45_twh']:.3f} | {s33.at[m, 'required_multiplier']:.4f} |" for m in MAIN)
    import re as _re

    def clean(v):
        v = "" if (v is None or (isinstance(v, float) and np.isnan(v))) else str(v)
        return _re.sub(r"\S*korea2035_clone_[^/\s]*/repo", "<clone>", v)[:200]
    fcrows = ("\n".join(f"| {r['step']} | `{r['item']}` | {r['result']} | {clean(r['detail'])} |" for r in FC.to_dict("records"))
              if FC is not None and len(FC) else "| — | — | not run | — |")
    if FC is not None and len(FC):
        vals_ok = (FC[FC["step"] == "kpx input values"]["result"] == "identical").all()
        hash_ok = (FC[FC["step"] == "kpx input sha256"]["result"] == "identical").all()
        outs = FC[FC["step"] == "model outputs"]["result"].iloc[0] if (FC["step"] == "model outputs").any() else "not run"
        coldiff = FC[FC["step"] == "kpx input columns that differ"]
        cd = "; ".join(f"`{Path(r['item']).name}`: {r['result']}" for r in coldiff.to_dict("records")) or "not recorded"
        conclusion = (f"""**Conclusion.**
- **KPX values: {'reproduced' if vals_ok else 'NOT reproduced'}.** Every value column of the regenerated KPX inputs is identical to the local copies.
- **KPX file checksums: {'reproduced' if hash_ok else 'not reproduced byte-for-byte'}.** {'' if hash_ok else f'The differing columns are {cd}. These columns record the provenance of each retrieval (archived HTML file and its hash), not data values. Verify the KPX inputs by value, not by file hash.'}
- **Model outputs from the fresh clone: {outs}.**
- **Remaining limitations.**
  - The test ran on the author's machine and Python environment (versions in `appendix_tables_validation.md`), not on a second machine.
  - It depends on KPX EPSIS continuing to serve the same historical values; revisions by KPX would change the inputs.
  - The clone used the local repository, not a published remote.""")
    else:
        conclusion = "**Fresh-clone reproduction has not been run.**"
    return f"""# Reproducing the capacity-expansion optimisation

## Revisions

| Item | Commit |
|---|---|
| Model code (`src/korea2035/integrated/`), unchanged since | `94bffbe` |
| Validation of findings | `529a360` |
| Section 3.3 capacity-feasibility audit | `2ce04c1` |
| This documentation (Section 3.4) | the commit that adds this folder (reported in the commit log; its parent is `2ce04c1`) |

The repository has **no public remote yet**. After publication, cite the permanent commit form
`https://github.com/<owner>/<repo>/tree/<full-commit-hash>`. Do not cite a branch name. No URL is given here because
none exists yet.

## 1. Architecture
- **Inputs.** `src/korea2035/integrated/data.py: load()` assembles all inputs and writes a parameter register.
- **LP.** `optimise.py` builds and solves it (SciPy HiGHS).
- **Scenarios and experiments.** `analysis.py` defines scenarios (`DEPLOY`, `make()`) and the experiment grids.
- **Runners.**
  - `scripts/run_integrated_assessment.py` writes `results/phase3_integrated_assessment/` and
    `research/phase3_integrated_assessment/` (about 4 min).
  - `scripts/audit_section3_3.py` re-runs that runner in a sandbox and byte-compares every committed output.
  - `scripts/build_section3_4_documentation.py` produces this folder.
- **Formulation.** See `optimisation_formulation.md`.

## 2. Environment
- **Python 3.11** (tested on Intel macOS 12.5).
- **Install:**
  ```bash
  conda env create -f environment.yml
  conda activate korea2035
  pip install -e ".[dev]"
  ```
- **Dependencies, from `pyproject.toml`:** pandas ≥ 2.2, < 3; numpy ≥ 1.26, < 3; requests; PyYAML; matplotlib;
  openpyxl; pypdf; statsmodels. pytest is a dev dependency.
- **SciPy** (the HiGHS solver) is required by the LP, but it is **not declared** in `pyproject.toml` or
  `environment.yml`. It is present in the tested environment only as a dependency of statsmodels. Declare
  `scipy>=1.11` before publication. **This is a gap, not a change made here.**
- **Tested versions:** recorded in `appendix_tables_validation.md`.
- **Not required:** PyPSA, GIS or Snakemake.
- **Reading the CSVs.** The CSVs in this folder store floats at full precision (shortest exact repr). Read them with
  `pd.read_csv(..., float_precision="round_trip")` to recover the exact model values.

## 3. Input data

| File | SHA-256 | Status |
|---|---|---|
{hashes}

**Data origins and redistribution.**
- **KPX EPSIS.** Annual generation tables (menus 060101 and 060102) are public web pages. Redistribution rights have
  not been confirmed, so the consolidated CSVs are **not committed**. Recreate them with the download workflow
  (section 4).
- **Not needed by the LP, but kept locally:** the raw IRENA extract (redistribution not verified), the Ember raw
  file (CC-BY-4.0, too large) and the Phase 2 raw sources. The LP reads only processed, tracked derivatives of these.
- **Licence review before release.** Confirm KPX and IRENA terms (see the main README, "Licensing and publication
  safeguards"). `cross_source_discrepancies.csv` contains KPX values, and the processed capacity files contain
  IRENA-derived values.

## 4. Commands

```bash
python -m korea2035.cli download --source kpx      # recreates data/raw/kpx/*.csv from public KPX EPSIS pages
python scripts/run_integrated_assessment.py        # rewrites results/phase3_integrated_assessment/ (compare with git diff)
python scripts/audit_section3_3.py                 # sandbox reproduction + byte comparison (does not overwrite results)
python scripts/build_section3_4_documentation.py   # this folder
python scripts/verify_fresh_clone_reproduction.py  # fresh clone + KPX download + model run (network)
pytest
```

## 5. Fresh-clone verification (clone of `{g('HEAD', 'detail')[:7]}`)

`scripts/verify_fresh_clone_reproduction.py` performs the following steps:
1. Clones this repository (HEAD shown below) into an empty temporary directory.
2. Confirms the KPX inputs are absent.
3. Runs the KPX download inside the clone.
4. Compares the regenerated files with the local copies.
5. Runs the model in the clone and byte-compares every output.

Results are in `fresh_clone_verification.csv`:

| Step | Item | Result | Detail |
|---|---|---|---|
{fcrows}

{conclusion}

## 6. Expected results

**Validated outputs:**

| File | SHA-256 |
|---|---|
{ohash}

**Principal scenarios** (official demand, 207.45 TWh required; minimum-GW solutions):

| Scenario | Model id | 2035 renewable generation (TWh) | Shortfall (TWh) | Required multiplier |
|---|---|---|---|---|
{res}

## 7. Limitations
- **Accounting.** Annual national energy accounting for 2035 only. There is no hourly balance, grid, curtailment or
  storage, so the model **does not establish hourly reliability**.
- **Economics.** Capital costs are IRENA global averages; there is no Korean cost, WACC, O&M or system cost. The
  model **does not establish economic feasibility**.
- **Capacity factors.** Wind is optimistic (2025 over-predicted by 19.8%). Offshore 0.30 is an external assumption.
- **Construction limits.**
  - Plan limits are *net*.
  - Offshore is uncapped per year in C hist/peak pathways.
  - Named projects are optional within their windows, so delay effects are not identified.
- **Non-uniqueness.** Weak-evidence shares and annual timing are properties of the reported solution, not unique.
- **Detail.** See `results/section3_3_capacity_feasibility/constraints_and_limitations.md`.
"""


def exact(df: pd.DataFrame) -> pd.DataFrame:
    """Floats as their shortest exact round-trip repr (full precision); NaN as empty."""
    def cv(v):
        if isinstance(v, (float, np.floating)):
            return "" if np.isnan(v) else repr(float(v))
        return v
    return df.map(cv)


def main() -> int:
    warnings.simplefilter("ignore")
    OUT.mkdir(parents=True, exist_ok=True)
    I = D.load(REPO)
    C = cfgs(I)
    A1, A2, A3, Z = table_a1(I), table_a2(I), table_a3(I, C), sensitivity_panel(I)
    AL = annual_limits(C)
    REG, regchk = register(A1, A2, A3, Z, I)
    V = validate(I, C, A1, A2, A3, AL)
    V = pd.concat([V, pd.DataFrame([{"check": n, "result": "PASS" if ok else "FAIL", "detail": "equals committed model_parameter_register.csv"}
                                    for n, ok in regchk])], ignore_index=True)
    w = dict(index=False, lineterminator="\n")
    exact(A1).to_csv(OUT / "table_A1_technology_parameters.csv", **w)
    exact(A2).to_csv(OUT / "table_A2_project_pipeline.csv", **w)
    exact(pd.concat([A3, Z], ignore_index=True)).to_csv(OUT / "table_A3_scenarios_and_sensitivity.csv", **w)
    exact(AL).to_csv(OUT / "annual_construction_limits.csv", **w)
    exact(REG).to_csv(OUT / "parameter_source_register.csv", **w)
    (OUT / "table_A1_technology_parameters.md").write_text(a1_md(A1), encoding="utf-8")
    (OUT / "table_A2_project_pipeline.md").write_text(a2_md(A2), encoding="utf-8")
    (OUT / "table_A3_scenarios_and_sensitivity.md").write_text(a3_md(A3, Z), encoding="utf-8")
    (OUT / "optimisation_formulation.md").write_text(FORMULATION, encoding="utf-8")
    fcp = OUT / "fresh_clone_verification.csv"
    FC = pd.read_csv(fcp) if fcp.exists() else None
    (OUT / "reproducibility_README.md").write_text(readme(FC), encoding="utf-8")
    import scipy, numpy, pandas as pdm
    vers = f"Python {sys.version.split()[0]}; numpy {numpy.__version__}; pandas {pdm.__version__}; scipy {scipy.__version__}"
    n_fail = int((V["result"] == "FAIL").sum())
    vmd = ["# Appendix tables validation", "", f"_Generated by `scripts/build_section3_4_documentation.py`. Environment: {vers}._", "",
           f"**{len(V) - n_fail}/{len(V)} checks pass.**", "", md_table(V, ["check", "result", "detail"], ["Check", "Result", "Detail"]), ""]
    if FC is not None:
        vmd += ["## Fresh-clone reproduction", "", md_table(FC.astype(str).assign(detail=FC["detail"].astype(str).str.slice(0, 160)),
                                                            ["step", "item", "result", "detail"], ["Step", "Item", "Result", "Detail"]), ""]
    (OUT / "appendix_tables_validation.md").write_text("\n".join(vmd), encoding="utf-8")
    print(f"{len(V) - n_fail}/{len(V)} checks pass; {vers}")
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
