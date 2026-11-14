#!/usr/bin/env python
"""Section 3.3 audit of the existing annual capacity-expansion LP (no new model, no code or data changes).

Stage 1  Reproduce ALL committed integrated outputs: the unmodified runner (scripts/run_integrated_assessment.py) is
         executed against a sandbox root (KOREA2035_ROOT) whose inputs are read-only symlinks to this repository and
         whose output folders are empty scratch directories. Every output is byte-compared with the committed file.
         Reports are written only if every comparison passes.
Stage 2  Re-solve the headline configurations in memory with the same functions (analysis.make + optimise.run),
         check them against the committed CSVs, and tabulate capacity, annual additions, binding constraints,
         min-GW vs min-CAPEX differences and the committed acceleration thresholds.
Writes only results/section3_3_capacity_feasibility/.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from korea2035.integrated import analysis as A
from korea2035.integrated import data as D
from korea2035.integrated import optimise as O
from korea2035.integrated.data import HOURS, TECHS, THETA, YEARS

REPO = Path(__file__).resolve().parents[1]
INT = REPO / "results/phase3_integrated_assessment"
INT_DOCS = REPO / "research/phase3_integrated_assessment"
OUT = REPO / "results/section3_3_capacity_feasibility"
REQ = 207.45
DEMAND = "B_official"

# label, model id, role, precise assumption label, offshore limit, multiplier base, credibility class
SCEN = [
    ("Historical deployment", "B-e1 sustained", "main",
     "Historical sustained build rates (2018-25 median net additions); no named projects; unnamed offshore from 2030 capped at the historical median 0.005 GW/yr",
     "historical median 0.005 GW/yr (unnamed, from 2030)", "historical median rates (e1)", "rate-constrained (historical)"),
    ("Strict project-evidence case", "C-C1 hist rates", "main",
     "Historical solar/onshore rates (e1); offshore only from the C1 pipeline (2 projects, 0.75 GW, construction independently documented); no unidentified offshore",
     "no annual cap; limited by project MW and windows (0.75 GW in total; max 0.39 GW in 2029 vs historical peak 0.10 GW/yr)", "historical median rates (e1) for solar/onshore",
     "evidence-constrained (strict)"),
    ("Less restrictive project case (C2)", "C-C2 hist rates", "appendix",
     "Historical solar/onshore rates (e1); C2 pipeline incl. press-verified projects (5.0 GW offshore, 4.25 GW with weak delivery evidence); no unidentified offshore",
     "NO annual cap (project windows only): up to 1.60 GW/yr vs historical peak 0.10 GW/yr", "historical median rates (e1) for solar/onshore",
     "evidence-constrained (incl. weak evidence; offshore unconstrained per year)"),
    ("Government-plan deployment", "B-e4 plan-implied", "main",
     "11th Basic Plan net additions: solar cap; onshore + offshore share a combined wind cap; no named projects; unidentified offshore allowed from 2030",
     "within plan combined wind cap 3.06 / 2.87 GW/yr (shared with onshore)", "11th Basic Plan net additions (e4)", "rate-constrained (plan); relies on unidentified offshore"),
    ("Expanded pipeline, plan construction limits", "C-C4 plan rates", "main",
     "11th Basic Plan net-addition caps (solar; combined wind); C4 tracker pipeline with accelerated CODs; unnamed solar/onshore allowed, no unidentified offshore",
     "within plan combined wind cap 3.06 / 2.87 GW/yr (shared with onshore)", "11th Basic Plan net additions (e4)",
     "evidence-constrained (largely weak evidence) + plan rates"),
    ("Upper bound: expanded pipeline, uncapped offshore", "C-C4 peak rates", "appendix",
     "Peak historical solar/onshore rates (e3); C4 tracker pipeline; offshore commissioning NOT capped per year (upper bound)",
     "NO annual cap (project windows only): 14.3 GW in 2028", "peak historical rates (e3) for solar/onshore", "optimistic upper bound"),
]
CONTEXT = [("C-C1 plan rates", "Plan rates; C1 strict pipeline; no unidentified offshore"),
           ("C-C3 plan rates", "Plan rates; C3 tracker pipeline (central CODs); no unidentified offshore"),
           ("C-C2 plan rates + unidentified offshore", "Plan rates; C2 pipeline; unidentified offshore from 2030"),
           ("B-e3 peak", "Peak historical rates; no named projects; offshore 0.10 GW/yr from 2030"),
           ("A-market", "No annual limits; market-potential caps only (technical bound, not a delivery pathway)")]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# --------------------------------------------------------------------------- stage 1
def reproduce_all(keep: Path | None) -> pd.DataFrame:
    sb = Path(keep) if keep else Path(tempfile.mkdtemp(prefix="korea2035_sandbox_"))
    if sb.exists() and any(sb.iterdir()):
        raise SystemExit(f"sandbox {sb} not empty")
    (sb / "results").mkdir(parents=True, exist_ok=True)
    (sb / "research").mkdir(exist_ok=True)
    shutil.copytree(REPO / "config", sb / "config")
    os.symlink(REPO / "data", sb / "data")
    for p in (REPO / "results").iterdir():
        if p.name != "phase3_integrated_assessment":
            os.symlink(p, sb / "results" / p.name)
    env = {**os.environ, "KOREA2035_ROOT": str(sb)}
    r = subprocess.run([sys.executable, str(REPO / "scripts/run_integrated_assessment.py")], env=env, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("runner failed in sandbox:\n" + r.stderr[-2000:])
    rows = []
    for base, kind in ((INT, "result"), (INT_DOCS, "document")):
        rel_root = base.relative_to(REPO)
        for f in sorted(p for p in base.rglob("*") if p.is_file()):
            rel = f.relative_to(base)
            g = sb / rel_root / rel
            ident = g.exists() and f.read_bytes() == g.read_bytes()
            note = "byte-identical"
            if not ident and g.exists() and kind == "document":
                a = [l for l in f.read_text(encoding="utf-8").splitlines() if "code base revision" not in l]
                b = [l for l in g.read_text(encoding="utf-8").splitlines() if "code base revision" not in l]
                ident = a == b
                note = ("identical except the generated 'code base revision' header (sandbox is not a git checkout; the committed "
                        "header 'b2bbfb6...+dirty' is explained in research/phase3_final_validation/final_findings_validation.md)"
                        if ident else "CONTENT DIFFERS")
            elif not ident:
                note = "MISSING in reproduction" if not g.exists() else "CONTENT DIFFERS"
            rows.append({"file": str(rel_root / rel), "kind": kind, "committed_sha256": sha(f),
                         "reproduced_sha256": sha(g) if g.exists() else "", "reproduced": bool(ident), "note": note})
    out = pd.DataFrame(rows)
    if not keep:
        shutil.rmtree(sb)            # removes symlinks themselves, never their targets
    return out


# --------------------------------------------------------------------------- stage 2
def caps_for(c: O.Config, t: str, k: int):
    if not c.envelope:
        return None, np.nan
    for g, techs in c.groups.items():
        if t in techs:
            return g, c.m * c.envelope[g][k]
    return None, np.nan


def solve(I, label, m=None):
    kw = dict(A.DEPLOY[label])
    if m is not None:
        kw["m"] = m
    c = A.make(I, demand=DEMAND, name=f"{label} | {DEMAND}", **kw)
    res, lp, sol = O.run(c)
    return c, {r["objective"]: r for r in res}, lp, sol


def annual(c, lp, sol, obj, label):
    L = lp.ledger(sol, obj)
    rows = []
    for (t, y), r in L.set_index(["tech", "year"]).iterrows():
        k = YEARS.index(y)
        g, cap = caps_for(c, t, k)
        grp_total = L[(L["year"] == y) & L["tech"].isin(c.groups[g] if g else [t])][["named_pipeline_commissioned_gw", "unnamed_additions_gw"]].sum().sum()
        tot = r["named_pipeline_commissioned_gw"] + r["unnamed_additions_gw"]
        rows.append({"model_id": label, "objective": obj, "tech": t, "year": y, "named_gw": r["named_pipeline_commissioned_gw"],
                     "unnamed_gw": r["unnamed_additions_gw"], "total_added_gw": tot,
                     "cap_group": g or ("none (project windows only)" if t == "offshore" and c.model == "C" else "none"),
                     "cap_gw_per_yr": cap, "group_added_gw": grp_total if g else tot,
                     "at_cap": bool(g is not None and grp_total >= cap - 1e-6), "closing_stock_gw": r["closing_stock_gw"]})
    return pd.DataFrame(rows)


def stage2(I):
    H = pd.read_csv(INT / "optimisation_scenario_results.csv")
    H = H[H["demand_case"] == DEMAND].set_index(["deployment", "objective"])
    LED = pd.read_csv(INT / "capacity_ledger.csv")
    ACC = pd.read_csv(INT / "required_acceleration.csv")
    ACC = ACC[ACC["demand_case"] == DEMAND].set_index("deployment")["required_envelope_multiplier"]
    U = pd.read_csv(INT / "project_delivery_constraints.csv")
    U = U[(U["demand_case"] == DEMAND) & (U["objective"] == "min_gw")]
    rows, ann, chk, thr = [], [], [], []
    for lab, mid, role, desc, offlim, mbase, cred in SCEN + [(None, m, "context", d, "", "", "") for m, d in CONTEXT]:
        c, R, lp, sol = solve(I, mid)
        for obj, r in R.items():
            ref = H.loc[(mid, obj)]
            for col in ("re_achieved_twh", "shortfall_twh", "solar_added_gw", "onshore_added_gw", "offshore_added_gw", "weak_evidence_generation_twh"):
                chk.append({"model_id": mid, "objective": obj, "quantity": col, "committed": float(ref[col]), "re_solved": float(r[col]),
                            "abs_diff": abs(float(ref[col]) - float(r[col])), "match": abs(float(ref[col]) - float(r[col])) <= 1e-5 * max(1, abs(float(ref[col])))})
            chk.append({"model_id": mid, "objective": obj, "quantity": "binding_constraints", "committed": ref["binding_constraints"] if isinstance(ref["binding_constraints"], str) else "",
                        "re_solved": r["binding_constraints"], "abs_diff": np.nan,
                        "match": (ref["binding_constraints"] if isinstance(ref["binding_constraints"], str) else "") == r["binding_constraints"]})
        a = {o: annual(c, lp, sol, o, mid) for o in R}
        led = LED[(LED["deployment"] == mid) & (LED["demand_case"] == DEMAND) & (LED["objective"] == "min_gw")]
        mg = a["min_gw"].merge(led[["tech", "year", "closing_stock_gw"]], on=["tech", "year"], suffixes=("", "_committed"))
        chk.append({"model_id": mid, "objective": "min_gw", "quantity": "annual ledger closing stock (30 cells)", "committed": np.nan, "re_solved": np.nan,
                    "abs_diff": float((mg["closing_stock_gw"] - mg["closing_stock_gw_committed"]).abs().max()),
                    "match": bool((mg["closing_stock_gw"] - mg["closing_stock_gw_committed"]).abs().max() < 1e-4)})
        g, k_ = R["min_gw"], R.get("min_capex")
        stock = a["min_gw"][a["min_gw"]["year"] == 2035].set_index("tech")["closing_stock_gw"]
        dg = {t: (k_[f"{t}_added_gw"] - g[f"{t}_added_gw"]) if k_ else np.nan for t in TECHS}
        sched_diff = float((a["min_capex"]["total_added_gw"].values - a["min_gw"]["total_added_gw"].values).__abs__().sum()) if k_ else np.nan
        d_re = (k_["re_achieved_twh"] - g["re_achieved_twh"]) if k_ else np.nan
        material = bool(k_ and (abs(d_re) > 0.01 or max(abs(v) for v in dg.values()) > 0.1))
        named_mw = U[U["deployment"] == mid] if c.model == "C" else U.iloc[0:0]
        strong_unused = float(named_mw[(named_mw["weak_delivery_evidence"].astype(str) == "False")]["uncommissioned_eligible_mw"].sum()) if len(named_mw) else 0.0
        weak_used = float(named_mw[(named_mw["weak_delivery_evidence"].astype(str) == "True")]["commissioned_mw"].sum()) if len(named_mw) else 0.0
        # indicative: swapping unused strong-evidence offshore (same CF, window <= 2034) for weak offshore
        swap_twh = min(strong_unused, weak_used) / 1000 * HOURS * c.cf["offshore"] if strong_unused else 0.0
        mstar = ACC.get(mid, np.nan)
        rows.append({
            "role": role, "label": lab or mid, "model_id": mid, "assumptions": desc, "model_family": c.model,
            "envelope": A.DEPLOY[mid].get("env") or A.DEPLOY[mid].get("potential"), "pipeline_tier": A.DEPLOY[mid].get("tier", "none"),
            "offshore_annual_limit": offlim or ("plan combined wind cap" if A.DEPLOY[mid].get("env") == "e4_plan_implied" else
                                                "none (window only)" if c.model == "C" else "n/a"),
            "demand_case": DEMAND, "e_2035_twh": c.e_2035, "required_twh": THETA * c.e_2035,
            **{f"{t}_stock_2035_gw": float(stock[t]) for t in TECHS},
            **{f"{t}_added_2026_2035_gw": g[f"{t}_added_gw"] for t in TECHS},
            **{f"{t}_named_gw": g[f"{t}_named_gw"] for t in TECHS},
            "unidentified_offshore_gw": g["offshore_unnamed_gw"],
            "re_2035_twh": g["re_achieved_twh"], "re_share_pct": g["re_share_pct"], "shortfall_vs_207_45_twh": g["shortfall_twh"],
            "target_met": g["target_achieved"], "existing_fleet_and_non_vre_twh": g["base_generation_twh"],
            "named_project_twh": g["named_generation_twh"], "weak_evidence_twh": g["weak_evidence_generation_twh"],
            "weak_evidence_share_of_re_pct": g["weak_evidence_share_of_re_pct"], "unnamed_additions_twh": g["unnamed_generation_twh"],
            "relies_on_weak_evidence": bool(g["weak_evidence_generation_twh"] > 1e-6),
            "pipeline_eligible_mw": float(named_mw["eligible_mw"].sum()) if len(named_mw) else 0.0,
            "pipeline_commissioned_mw": float(named_mw["commissioned_mw"].sum()) if len(named_mw) else 0.0,
            "strong_evidence_mw_left_uncommissioned": strong_unused,
            "weak_share_if_strong_swapped_in_pct": (100 * (g["weak_evidence_generation_twh"] - swap_twh) / g["re_achieved_twh"]) if swap_twh else np.nan,
            "binding_constraints_min_gw": g["binding_constraints"], "binding_constraints_min_capex": k_["binding_constraints"] if k_ else "",
            "required_multiplier": mstar, "multiplier_base": mbase or "", "capex_min_gw_schedule_bn_usd": g.get("indicative_capex_bn_usd2024"),
            "capex_min_capex_schedule_bn_usd": k_.get("indicative_capex_bn_usd2024") if k_ else np.nan,
            "min_capex_minus_min_gw_re_twh": d_re, **{f"min_capex_minus_min_gw_{t}_gw": dg[t] for t in TECHS},
            "annual_schedule_abs_diff_gw": sched_diff, "objectives_differ_materially": material,
            "credibility_class": cred or "context", "status": "modelled maximum under stated limits; not a forecast"})
        if role == "main" or role == "appendix":
            for o, df in a.items():
                ann.append(df.assign(label=lab, role=role))
        # technology additions at the committed threshold multiplier (re-solve of the unchanged model)
        if role == "main" and np.isfinite(mstar):
            c2, R2, lp2, sol2 = solve(I, mid, m=float(mstar))
            r2 = R2["min_gw"]
            thr.append({"model_id": mid, "label": lab, "required_multiplier": float(mstar), "multiplier_base": mbase,
                        "re_2035_twh": r2["re_achieved_twh"], "target_met": r2["target_achieved"],
                        **{f"{t}_added_gw": r2[f"{t}_added_gw"] for t in TECHS}, **{f"{t}_gw_per_yr": r2[f"{t}_gw_per_yr"] for t in TECHS},
                        "unidentified_offshore_gw": r2["offshore_unnamed_gw"], "weak_evidence_share_of_re_pct": r2["weak_evidence_share_of_re_pct"],
                        "binding_constraints": r2["binding_constraints"],
                        "note": "re-solve of the existing LP at the committed threshold multiplier (required_acceleration.csv); min-GW schedule; not a forecast"})
    return pd.DataFrame(rows), pd.concat(ann, ignore_index=True), pd.DataFrame(chk), pd.DataFrame(thr)


# --------------------------------------------------------------------------- assumptions
def assumptions(I) -> pd.DataFrame:
    reg = pd.read_csv(INT / "model_parameter_register.csv")
    re_reg = pd.DataFrame(I.register)
    same = (len(reg) == len(re_reg)) and np.allclose(reg["value"].astype(float), re_reg["value"].astype(float), rtol=1e-5)
    assert same, "re-derived parameter register differs from committed register"
    cal = pd.read_csv(INT / "calibration_2025.csv").set_index(["technology", "basis"])
    tiers = I.projects.groupby(["tier", "tech"])["mw"].sum().unstack().fillna(0)
    weak = I.projects.groupby(["tier", "weak_delivery_evidence"])["mw"].sum().unstack().fillna(0)
    cod = I.projects.groupby(["tier", "cod_basis"])["mw"].sum().unstack().fillna(0)
    rows = []

    def add(cat, name, value, unit, source, effect, support, flag=""):
        rows.append({"category": cat, "assumption": name, "value": value, "unit": unit, "source": source,
                     "effect_on_results": effect, "support": support, "flag": flag})
    src_cap = "IRENA end-of-year capacity via data/processed/korea_historical_baseline_2000_2025.csv"
    for t in TECHS:
        add("2025 base", f"installed capacity end-2025: {t}", round(I.k0[t], 4), "GW", src_cap,
            "starting stock; operates all of 2035", "observed",
            "IRENA offshore 0.246 GW vs 0.292 GW of named operating projects" if t == "offshore" else "")
    add("2025 base", "KPX strict renewable generation 2025", round(float(cal.loc[("strict renewables total", "official (KPX)"), "observed_2025_twh"]), 3), "TWh",
        "KPX EPSIS (data/raw/kpx)", "official accounting basis for the 30% target", "observed")
    add("2025 base", "modelled 2035 output of the end-2025 fleet incl. hydro/bio/marine", round(60.4413, 3), "TWh",
        "optimisation_scenario_results.csv base_generation_twh", "common floor of every pathway (end-2025 stock x central CF + non-VRE)", "derived",
        "above 2025 observed 57.29 TWh because end-2025 capacity runs a full year")
    for t, k in (("solar", "solar"), ("onshore", "onshore"), ("offshore", "offshore")):
        lo, mid_, hi = I.cf["official"][t]
        add("capacity factor", f"{t} CF (central; low-high)", f"{mid_:.4f} ({lo:.4f}-{hi:.4f})", "fraction",
            "KPX generation / IRENA average capacity, 2018-25 median" if t != "offshore" else
            "external: KWEA 2024 0.233 (low), researcher midpoint 0.30, IRENA 2024 0.42 (high)",
            "scales generation of every GW; sensitivity swing 9-12 TWh (C3 plan)",
            "empirically estimated" if t != "offshore" else "external assumption (weak)",
            {"solar": "", "onshore": "OPTIMISTIC: 2025 wind modelled +19.8% above observed (0.726 TWh); national wind CF incl. existing offshore",
             "offshore": "WEAK: no Korean offshore generation series; 0.30 is a labelled researcher assumption"}[t])
    add("capacity factor", "hours and 2035 availability", "8.76 TWh per GW-yr at CF=1; 2035 additions count 0.5", "-",
        "model convention (optimise.py)", "2035 additions contribute half a year", "convention")
    for e, nm in (("e1_sustained_median", "historical sustained (median)"), ("e2_max_5yr", "historical max 5-yr mean"), ("e3_peak", "historical peak")):
        v = I.envelopes[e]
        add("historical additions", f"annual cap, {nm}", "; ".join(f"{t} {v[t][0]:.3f}" for t in TECHS), "GW/yr",
            "IRENA net additions 2018-25 (data/processed/korea_capacity_2000_2025.csv)", "binds every year in historical-rate pathways",
            "researcher scenario (benchmark, not a physical limit)", "net of retirements")
    e4 = I.envelopes["e4_plan_implied"]
    add("plan rates", "11th Basic Plan solar cap 2026-30 / 2031-35", f"{e4['solar'][0]:.3f} / {e4['solar'][5]:.3f}", "GW/yr",
        "MOTIE 11th Basic Plan annex (manual_evidence.csv M-BP-*): (55.7-32.0)/5, (72.9-55.7)/6", "binds every year in plan pathways",
        "government projection", "NET additions on the plan's capacity basis; gross build would be higher")
    add("plan rates", "11th Basic Plan combined wind cap (onshore+offshore) 2026-30 / 2031-35", f"{e4['wind'][0]:.3f} / {e4['wind'][5]:.3f}", "GW/yr",
        "MOTIE 11th Basic Plan annex: (18.3-3.0)/5, (35.5-18.3)/6", "binds every year in plan pathways; onshore/offshore split chosen by the LP",
        "government projection", "NET; total 29.63 GW 2026-35")
    add("installation limits", "unidentified (unnamed) offshore", "Model B: allowed from 2030; Model C: not allowed (unless '+ unidentified offshore')", "-",
        "analysis.make / NO_OFFSHORE_UNNAMED", "B-e4 builds 17.4 GW of offshore with no identified project", "researcher scenario",
        "B-e4 relies on offshore not in any project register")
    add("installation limits", "offshore annual cap in C 'hist'/'peak' pathways", "none (off='window')", "-", "analysis.make", "permits e.g. 14.3 GW offshore in 2028 (C4 peak)",
        "modelling choice", "UNRESTRICTED CONSTRUCTION: C2/C3/C4 hist/peak offshore is constrained only by project MW and windows")
    for tier in ("C1", "C2", "C3", "C4"):
        add("project eligibility", f"tier {tier} eligible MW", "; ".join(f"{t} {tiers.loc[tier].get(t, 0):.0f}" for t in TECHS), "MW",
            "Phase 2B scenario_project_assignments.csv (in horizon) + project_classification.csv",
            "upper bound on named commissioning (project_mw)", "Phase 2B evidence register",
            f"weak delivery evidence {weak.loc[tier].get(True, 0):.0f} MW of {tiers.loc[tier].sum():.0f} MW")
    add("project eligibility", "weak delivery evidence definition", "delivery_verification not in {construction independently documented, financing/FID documented}",
        "-", "data.eligible_projects", "drives weak-evidence shares", "definition (strict)", "auction/offtake and permitting count as weak")
    for tier in ("C1", "C2", "C4"):
        add("commissioning dates", f"tier {tier} COD basis", "; ".join(f"{k} {v:.0f}" for k, v in cod.loc[tier].items() if v), "MW",
            "Phase 2B commissioning_year -> window_start; window_end 2035", "earliest year a project may be commissioned (optional, not forced)",
            "mixed", "scenario_lead_time_assumption CODs are assumptions, not announced dates" if tier != "C1" else "")
    add("other renewables", "hydro + bioenergy + marine held at 2025", f"{I.h_official[1]:.3f} ({I.h_official[0]:.3f}-{I.h_official[2]:.3f})", "TWh/yr",
        "KPX 2025 components", "constant addition to every pathway; sensitivity -6.0/+1.4 TWh", "observed (held constant)")
    for r in I.demand.to_dict("records"):
        add("demand and target", f"2035 total generation: {r['case']}", round(r["e_2035"], 3), "TWh", r["source"],
            f"requirement = 0.30 x E = {THETA * r['e_2035']:.2f} TWh", r["type"])
    add("demand and target", "target share", 0.30, "fraction", "2035 NDC / Basic Plan policy target", "requirement 207.45 TWh under B_official", "policy target")
    for t in TECHS:
        add("costs", f"CAPEX {t}", I.capex_usd[t], "2024 USD/kW", "IRENA Renewable Power Generation Costs 2024 (global weighted average)",
            "min-CAPEX objective and indicative capital only", "external assumption", "global, not Korea-specific; excludes grid, storage, financing, O&M")
    add("costs", "Korean offshore project budgets (median, range)", "6.30 (5.50-8.72)", "bn KRW/MW nominal", f"{D.PIPE}/project_costs.csv",
        "sensitivity only; not converted or mixed with USD", "observed (5 projects)", "suggests Korean offshore costs above IRENA global")
    add("costs", "retirements", "0 by default (sensitivity 1.007 GW)", "GW", "IRENA 2001-10 additions at 25-year life", "default ignores retirements", "researcher scenario")
    add("system", "curtailment and transmission", "not modelled explicitly (embedded in observed effective CF)", "-", "-",
        "no grid-connection, curtailment or hourly constraint", "not modelled", "LIMITATION")
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- documents
def f(x, d=1):
    return f"{round(float(x), d) + 0.0:,.{d}f}"


def docs(S, ANN, THR, REP, CHK, AS):
    s = S.set_index("model_id")
    M = [r for r in SCEN if r[2] == "main"]
    sens = pd.read_csv(INT / "sensitivity_results.csv")
    sw = sens.groupby("parameter")["delta_shortfall_twh"].agg(lambda v: v.abs().sum()).sort_values(ascending=False)
    n_ok, n_all = int(REP["reproduced"].sum()), len(REP)
    t = s.loc[[m[1] for m in M]]

    def scen_table(ids):
        hdr = ("| Scenario (model id) | Offshore annual limit | Stock 2035 solar / onshore / offshore (GW) | Added 2026-35 (GW) | RE 2035 (TWh) | "
               "Shortfall (TWh) | Binding (min-GW) | Weak evidence | Required multiplier |\n|---|---|---|---|---|---|---|---|---|\n")
        out = []
        for i in ids:
            r = s.loc[i]
            add_ = sum(r[f"{x}_added_2026_2035_gw"] for x in TECHS)
            out.append(f"| {r['label']} (`{i}`) | {r['offshore_annual_limit']} | {f(r['solar_stock_2035_gw'],2)} / {f(r['onshore_stock_2035_gw'],2)} / "
                       f"{f(r['offshore_stock_2035_gw'],2)} | {f(add_,1)} | {f(r['re_2035_twh'],1)} | {f(r['shortfall_vs_207_45_twh'],1)} | "
                       f"{r['binding_constraints_min_gw'].replace(';', '; ')} | {f(r['weak_evidence_share_of_re_pct'],1)}% | "
                       f"{f(r['required_multiplier'],2)}x {r['multiplier_base']} |")
        return hdr + "\n".join(out)

    audit = f"""# Model audit: annual renewable capacity-expansion LP (Section 3.3)

_The existing model is inspected, reproduced and validated here. No new model was built, and no code, data or
validated output was changed. Every number comes from `scripts/audit_section3_3.py`._

## 1. Implementation

| Component | Location | Role |
|---|---|---|
| LP formulation and solver | `src/korea2035/integrated/optimise.py` (`Config`, `LP`, `run`, `max_generation`, `required_multiplier`, `robust`) | builds A·x ≤ b and solves it with scipy `linprog(method="highs")` |
| Input assembly | `src/korea2035/integrated/data.py` (`load`, `eligible_projects`) | capacity, CFs, envelopes, projects, potentials, CAPEX, demand; writes the parameter register |
| Scenario factory and experiments | `src/korea2035/integrated/analysis.py` (`make`, `DEPLOY`, `h3_runs`, `acceleration`, `sensitivity`, `robust_analysis`, `frontier`, `investment`) | maps a scenario label to a `Config`; runs the experiment grids |
| Runner | `scripts/run_integrated_assessment.py` | writes `results/phase3_integrated_assessment/` and `research/phase3_integrated_assessment/` |
| Tests | `tests/test_integrated.py` (24), `tests/test_final_validation.py` (11), `tests/test_section3_3.py` (new) | formulation, ledger, envelopes, reproducibility |

**Data flow.**
- **IRENA capacity, Ember and KPX generation** → `data/processed/korea_historical_baseline_2000_2025.csv` and
  `data/raw/kpx/*` → `data.load()`. This gives:
  - K0 (end-2025 GW);
  - CFs (KPX generation / IRENA average capacity, 2018–25);
  - non-VRE renewables H (KPX 2025);
  - historical envelopes (IRENA net additions 2018–25).
- **11th Basic Plan capacity points** (`data/phase2/evidence/manual_evidence.csv`, M-BP-*) → plan envelope e4.
- **Phase 2B project register:**
  - `data/processed/phase2/2026-11-2b/scenario_project_assignments.csv` and
    `results/phase2/2026-11-2b/phase2b/project_classification.csv` → `eligible_projects()` → tiers C1–C4, with MW,
    commissioning window and delivery-evidence class;
  - `project_costs.csv` → Korean offshore budgets (sensitivity only).
- **Demand:** KPX 2025 total; 11th Basic Plan 691.5 TWh (KEEI compilation); 10th Plan interpolation; stress case.
- **Scenario assembly:** `analysis.make()` builds the `Config`. `optimise.run()` returns one summary per objective,
  plus `ledger()` (annual stock–flow) and `project_use()` (project commissioning).
- **CSVs** in `results/phase3_integrated_assessment/`: `optimisation_scenario_results.csv`, `capacity_ledger.csv`,
  `technology_capacity_pathways.csv`, `project_delivery_constraints.csv`, `required_acceleration.csv`,
  `sensitivity_results.csv`, `robust_results.csv`, `model_parameter_register.csv`, …

## 2. Formulation (as implemented)

**Decision variables (GW).**
- x[t,y]: unnamed additions of technology t ∈ {{solar, onshore, offshore}} in year y = 2026…2035.
- z[p,y]: optional commissioning of eligible named project p.
- s ≥ 0: the 2035 shortfall (TWh).

**2035 generation.** G = H + Σ_t 8.76·CF_t·(K0_t − Ret_t + Σ_y w_y·(x[t,y] + Σ_{{p∈t}} z[p,y])), where w_y = 1 for
y ≤ 2034 and 0.5 for 2035.

**Constraints.**
1. Target: G + s ≥ 0.30·E₂₀₃₅.
2. Annual envelope, per group and year: Σ_{{t∈group}} (x[t,y] + Σ_p z[p,y]) ≤ m·cap[group,y]. Named and unnamed
   additions share the cap. The groups are:
   - historical envelopes: solar / onshore / offshore separately;
   - plan envelope: solar, plus a combined wind cap (onshore + offshore).
3. Project size: Σ_y z[p,y] ≤ MW_p / 1000.
4. Commissioning window: z[p,y] = 0 outside [COD year, 2035].
5. Unnamed eligibility:
   - unnamed offshore from 2030 in Model B;
   - none in Model C (unless "+ unidentified offshore");
   - solar and onshore from 2026.
6. Model A only: a resource-potential cap on 2035 generation by technology (no annual limits).

**Objective (lexicographic).**
1. Stage 1: minimise s.
2. Stage 2: with s ≤ s* + 10⁻⁶, two independent solves:
   - (a) **min total GW** (the reported headline objective);
   - (b) **min indicative CAPEX** at IRENA global USD/kW.

**What the model is.** The model minimises **renewable generation shortfall first**, then capacity (or, separately,
indicative capital cost). **It is not a least-cost electricity-system model:**
- no dispatch;
- no conventional fleet;
- no O&M, fuel, financing, storage, grid or system costs.

When the target cannot be met (s* > 0), stage 2 returns a maximum-generation build at the caps. The tie-break
between technologies is the lowest GW, which favours the highest CF.

**Chosen vs fixed.**
- The LP chooses unnamed additions by technology and year, and which eligible projects to commission in which
  year.
- It holds fixed:
  - K0, CFs, H and E₂₀₃₅;
  - envelope caps and the multiplier m;
  - project MW and windows;
  - unnamed-offshore eligibility;
  - the 0.5 availability convention;
  - CAPEX.

**Acceleration.** `required_multiplier()` bisects m (tolerance 0.005) to find the smallest uniform scaling of the
envelope with s* = 0.

## 3. Reproduction

- **Full reproduction.** The unmodified runner was executed in a sandbox root whose inputs are read-only symlinks to
  this repository: **{n_ok}/{n_all} committed files reproduced** (`reproduction_check.csv`).
  - All 27 result CSVs and 6 figure PDFs are byte-identical.
  - The 7 generated documents are identical except their "code base revision" header, because the sandbox is not a
    git checkout.
- **Headline re-solve.** The headline configurations were also re-solved in memory and matched to the committed CSVs:
  {int(CHK['match'].sum())}/{len(CHK)} checks pass (`reproduction_check_headline.csv`).

## 4. Scenario identifiers

Official demand (691.5 TWh, requirement 207.45 TWh); min-GW solutions.

{scen_table([m[1] for m in M])}

**Appendix cases (not in the main figure).**

{scen_table(['C-C2 hist rates', 'C-C4 peak rates'])}

**Labelling corrections.**
- The approximately 115.8 TWh "evidence-supported" result is `C-C2 hist rates`. It is **not** strictly evidence-supported:
  - it includes press-verified projects, with 4.25 GW of offshore carrying weak delivery evidence
    ({f(s.loc['C-C2 hist rates','weak_evidence_share_of_re_pct'],1)}% of output);
  - its offshore is **not capped per year**.
- The strict case is `C-C1 hist rates` ({f(s.loc['C-C1 hist rates','re_2035_twh'],1)} TWh).
"""
    lim_rows = "\n".join(f"| {p} | {f(v, 1)} |" for p, v in sw.items())
    thr_rows = "\n".join(
        f"| {r['label']} (`{r['model_id']}`) | {f(r['required_multiplier'],2)}x {r['multiplier_base']} | {f(r['solar_added_gw'],1)} / {f(r['onshore_added_gw'],1)} / "
        f"{f(r['offshore_added_gw'],1)} | {f(r['solar_gw_per_yr'],2)} / {f(r['onshore_gw_per_yr'],2)} / {f(r['offshore_gw_per_yr'],2)} | "
        f"{f(r['unidentified_offshore_gw'],1)} | {f(r['weak_evidence_share_of_re_pct'],1)}% |" for r in THR.to_dict("records"))
    obj_rows = "\n".join(
        f"| `{i}` | {f(r['capex_min_gw_schedule_bn_usd'],1)} | {f(r['capex_min_capex_schedule_bn_usd'],1)} | {f(r['min_capex_minus_min_gw_re_twh'],3)} | "
        f"{f(r['min_capex_minus_min_gw_solar_gw'],2)} / {f(r['min_capex_minus_min_gw_onshore_gw'],2)} / {f(r['min_capex_minus_min_gw_offshore_gw'],2)} | "
        f"{f(r['annual_schedule_abs_diff_gw'],2)} | {'yes' if r['objectives_differ_materially'] else 'no'} |"
        for i, r in s.loc[[m[1] for m in SCEN]].iterrows())
    c4 = s.loc["C-C4 plan rates"]
    lims = f"""# Binding constraints, sensitivity findings and model limitations (Section 3.3)

_Official demand (207.45 TWh required). All results are modelled maxima under stated limits, not forecasts._

## 1. Binding constraints and acceleration

{scen_table([m[1] for m in M])}

- **Historical construction limits.**
  - The target is not reached: 102.7 TWh with no named projects, 104.6 TWh with the strict pipeline.
  - The binding constraints are the solar and onshore build rates, every year.
  - The gap closes only with **about 3.4–3.5× historical median build rates**.
- **Government-planned construction limits.** The target is not reached either:
  - 173.4 TWh, with 17.4 GW of offshore that has no identified project;
  - 179.5 TWh with the expanded tracker pipeline.

  The solar cap and the combined wind cap bind in every year. The gap closes at **1.30× (B-e4) or 1.24× (C-C4)** the
  plan's *net* additions, and at 1.42–1.46× with the C1–C3 pipelines (`required_acceleration.csv`).
- **The project pipeline.** It is fully commissioned in the strict (C1) and C2 historical-rate cases
  ({f(s.loc['C-C1 hist rates','pipeline_commissioned_mw'],0)} of {f(s.loc['C-C1 hist rates','pipeline_eligible_mw'],0)} MW;
  {f(s.loc['C-C2 hist rates','pipeline_commissioned_mw'],0)} of {f(s.loc['C-C2 hist rates','pipeline_eligible_mw'],0)} MW), so
  pipeline size binds there. In `C-C4 plan rates` the combined wind cap binds first:
  - {f(c4['pipeline_commissioned_mw'],0)} of {f(c4['pipeline_eligible_mw'],0)} MW is commissioned;
  - {f(c4['pipeline_eligible_mw'] - c4['pipeline_commissioned_mw'],0)} MW remains, including
    {f(c4['strong_evidence_mw_left_uncommissioned'],0)} MW with construction evidence.

## 2. Capacity required at the threshold multipliers

These are re-solves of the unchanged LP at the committed m*; `threshold_capacity_additions.csv`.

| Scenario | m* | Added 2026–35 solar / onshore / offshore (GW) | GW/yr solar / onshore / offshore | Unidentified offshore (GW) | Weak evidence |
|---|---|---|---|---|---|
{thr_rows}

**Solar needs the largest GW additions in every pathway. Offshore wind is decisive in the plan pathways.**
- **Historical-rate structure.** Meeting the target would need about {f(THR.set_index('model_id').loc['B-e1 sustained','solar_gw_per_yr'],1)} GW/yr of
  solar, against 3.1 GW/yr historically. Offshore is effectively absent.
- **Plan rates.** At 1.30x the plan (B-e4), the target needs {f(THR.set_index('model_id').loc['B-e4 plan-implied','unidentified_offshore_gw'],1)} GW of offshore
  with **no identified project**.
- **Plan rates with the C4 pipeline.** At 1.24x, it needs {f(THR.set_index('model_id').loc['C-C4 plan rates','offshore_added_gw'],1)} GW of named offshore,
  and {f(THR.set_index('model_id').loc['C-C4 plan rates','weak_evidence_share_of_re_pct'],1)}% of 2035 renewable output comes from weakly evidenced
  projects.
- **What separates the cases.** The lower plan-rate thresholds are reachable only by relying on offshore capacity
  that is either unidentified or weakly evidenced.

## 3. min-GW vs min-CAPEX

| Model id | CAPEX of min-GW schedule (bn USD) | Min CAPEX (bn USD) | Δ RE (TWh) | Δ GW solar / onshore / offshore | Σ\\|Δ annual GW\\| | Material? |
|---|---|---|---|---|---|---|
{obj_rows}

**The two objectives give the same headline results.** In every scenario that misses the target, min-GW and
min-CAPEX give **identical** technology totals, 2035 generation and capital cost.
- **Why.** Stage 1 forces maximum 2035 generation, so every annual cap must be filled.
- **The onshore/offshore split is forced, not chosen.** Under the plan's combined wind cap (in GW), offshore yields
  more TWh per GW (CF 0.30 vs 0.213). Maximising generation therefore puts offshore into the cap as soon as it is
  eligible (from 2030 for unidentified offshore, or from each project's window). The split is a consequence of the
  CF assumption, not of the second-stage objective.
- **Timing.** Only `C-C3 plan rates` shows a difference: {f(s.loc['C-C3 plan rates','annual_schedule_abs_diff_gw'],1)} GW of
  additions are moved between years, with the same totals and output. The annual commissioning *timing* within
  windows is therefore not unique.
- **Where the objectives do differ.** The only material difference is in `A-market`, which meets the target: min-CAPEX
  builds all solar in one year, and min-GW builds onshore and offshore.

**Project choice is not unique.** Projects of the same technology have the same CF, so the solver is
indifferent between them.
- In `C-C4 plan rates` the min-GW solution leaves {f(c4['strong_evidence_mw_left_uncommissioned'],0)} MW of
  construction-evidenced offshore uncommissioned while commissioning weakly evidenced projects.
- Swapping it in would lower the weak-evidence share from {f(c4['weak_evidence_share_of_re_pct'],1)}% to about
  {f(c4['weak_share_if_strong_swapped_in_pct'],1)}% (indicative arithmetic).
- Weak-evidence shares are therefore reported for the stated solution, not as a unique property of the scenario.

## 4. Sensitivity

Reused from `sensitivity_results.csv`: C-C3 plan rates, official demand. The table gives the total swing in
shortfall (TWh) across each parameter's low and high cases.

| Parameter | Swing (TWh) |
|---|---|
{lim_rows}

**Limitations of the sensitivity results.**
- **Statistical coverage.** The Ember-basis case mixes Ember CFs and non-VRE generation with KPX demand. It is not
  interpretable as performance uncertainty.
- **Commissioning delay.** The delay lags the generation year of an optional, reschedulable variable, so the LP
  re-times projects earlier within their windows. Its effect is **not identified**; it is not shown to be zero.
- **Status.** No single sensitivity changes the target status of the pathway.

## 5. Limitations

| Issue | Effect on the results | Direction |
|---|---|---|
| Wind CF calibration | 2025 wind modelled +19.8% above observed. The central onshore CF (0.213) is a 2018–25 median including existing offshore | Optimistic: shortfalls are understated |
| Offshore CF 0.30 | External assumption (range 0.233–0.42); no Korean series | Uncertain (±3–6 TWh, C3 plan) |
| Construction schedules | Envelopes are *net* additions (historical or plan), uniform per period, with no ramp-up dynamics. `hist`/`peak` C pathways leave offshore uncapped per year | Plan net rates understate gross build; uncapped offshore is optimistic |
| Commissioning dates | Window start = Phase 2B COD (tracker or lead-time assumption), commissioning optional thereafter; no forced delays; the delay test is uninformative | Optimistic for weakly evidenced projects |
| Project maturity | C4 output relies on weak evidence for 37–46% of renewable output; only 749 MW has construction evidence | Upper bounds depend on unproven projects |
| Curtailment and transmission | Not modelled; embedded only in historical effective CFs. No grid-connection queue (e.g. Honam), transmission build or curtailment growth at higher VRE shares | Optimistic |
| No hourly modelling | Annual energy accounting only. The model **does not establish hourly adequacy, flexibility, storage need or grid reliability** | Unknown; needs PyPSA-type analysis |
| Costs and financing | IRENA global CAPEX only; no Korean WACC, O&M, grid, storage, development or system costs. The model **does not establish economic feasibility** | Capital figures are indicative lower orders of magnitude |
| Non-uniqueness | Headline totals are unique, and identical under both objectives. The choice among projects with the same CF, and the commissioning timing within windows (C3 plan), are not unique | Weak-evidence shares and annual timing are specific to the reported solution |
| CF-driven offshore preference | Under the combined wind cap, maximising output fills the cap with offshore wherever eligible, because of the assumed 0.30 vs 0.213 CF | Plan pathways lean on offshore; the result is sensitive to the offshore CF assumption |
| Retirements | 0 by default (sensitivity 1.0 GW) | Slightly optimistic |
"""
    pypsa = f"""# PyPSA-Korea readiness (assessment only; nothing implemented or run)

## 1. Outputs from the annual LP usable as PyPSA inputs

| Output | File | Use in PyPSA |
|---|---|---|
| 2035 installed capacity by technology and scenario | `scenario_comparison.csv` (`*_stock_2035_gw`) | Fixed `p_nom` (or `p_nom_min`) for solar, onwind and offwind carriers in a 2035 snapshot year |
| Annual commissioning 2026–35 by technology | `annual_capacity_additions.csv` | Brownfield or myopic pathway inputs; build years |
| Named project list with MW, COD window, evidence class | `results/phase3_integrated_assessment/project_delivery_constraints.csv` | Site-specific offshore allocation (projects carry names but **no coordinates or bus**) |
| Threshold capacities (target-meeting) | `threshold_capacity_additions.csv` | Stress test: can the 30% mix be integrated hourly? |
| 2035 demand cases | `model_parameter_register.csv` (591–718 TWh) | Annual load to scale hourly profiles |

**Recommended scenarios to pass on:** B-e1, C-C1 hist, B-e4 and C-C4 plan (the main four), plus a threshold case.
Use the min-GW schedules. They are identical to min-CAPEX in these scenarios. Record that the project choice and
the timing within windows are not unique.

## 2. Compatibility of the existing PyPSA-KR model

Inspected read-only:
- PyPSA-KR `5c20b27`: config `configs/config.default.yaml` and directory listing;
- pypsa-earth `v0.3.0`.

| Area | PyPSA-KR as found | Needed for the 2035 scenarios | Change class |
|---|---|---|---|
| Workflow | Scripts and configs only. **No Snakefile**; relies on the pypsa-earth v0.3.0 workflow | Run inside pypsa-earth v0.3.0 with the PyPSA-KR scripts and configs overlaid | Substantial setup |
| Software | `pypsa`, `atlite`, `snakemake`, `powerplantmatching` and `highspy` are **not installed** in `korea2035`; no PyPSA conda environment exists. pypsa-earth pins `pypsa>=0.24,<0.25`, `snakemake-minimal<8` | A dedicated environment from `pypsa-earth-v0.3.0/envs/environment.yaml` (do not modify the repositories), plus a solver (HiGHS/Gurobi) | Moderate (installation) |
| Baseline year | Snapshots 2018-01-01 to 2018-12-31; weather year 2018; `estimate_renewable_capacities` uses IRENA 2020 stats (`p_nom_min: 1.8`) | 2035 capacities from this LP replace the IRENA-2020-scaled minimums; the weather year can stay 2018 (stated as an assumption) | Configuration + custom input |
| Weather / renewable profiles | `data/renewable_profiles/` holds only `profile_csp.nc`; cutout `korea-2018-era5` is **not present** (`build_cutout: false`) | Build the ERA5 2018 cutout (Copernicus CDS key) or obtain a bundle; solar, onwind and offwind profiles | Substantial data |
| Network | Base network CSVs (649 buses), OSM clean data, bus-region shapes for several cluster sizes; default 26 clusters; `ll: copt` | No 2035 transmission plan is included. The grid expansion in the 11th Basic Plan / KEPCO plans would need to be added | Substantial (data not in this project) |
| Demand | `load_options`: SSP2-2.6, prediction year 2036, `scale: 1.7`, on GEGIS-type synthetic profiles | Rescale to 691.5 TWh (official 2035) and the alternative cases; check the KPX hourly shape | Configuration (scale) + validation |
| Generation fleet | `powerplantmatching` (`DateOut >= 2023` filter), `custom_powerplants: false`; conventional carriers nuclear, CCGT, coal, biomass | A 2035 conventional fleet (nuclear additions, coal phase-down, LNG, clean H₂/NH₃ co-firing) per the 11th Basic Plan: **not in this project's data** | Substantial |
| Renewable siting | Capacities are distributed by land eligibility and potentials | Named offshore projects need coordinates; the LP gives national totals only | Substantial (new spatial data) |
| Costs | `costs: year: 2030` (DEA-based `costs (data).csv`, 194 rows, all 2030) | 2035 Korean costs and WACC; consistency with the IRENA CAPEX used here | Moderate |
| Policy | `co2limit: 1.499e8` (2030 NDC), `Co2L-CCL-1H` | 2035 NDC (53–61% below 2018) and 30% RE constraint | Configuration |
| Hydro, bioenergy, marine | Hydro via runoff (2013 statistics); biomass as conventional | Must equal the KPX-basis 15.75 TWh held in the LP, for accounting consistency | Validation |

**Conclusion.** The existing PyPSA-KR model **cannot run the proposed 2035 scenarios without substantial changes**
to its baseline year, demand scaling, generation fleet, network, renewable profiles and environment. The LP outputs
are ready as national capacity inputs, but spatial allocation, hourly profiles, a 2035 conventional fleet and a
transmission plan are missing.

## 3. Outstanding requirements before a reproducible PyPSA-Korea run

1. **Environment.** A separate conda environment pinned to pypsa-earth v0.3.0, plus a solver. Neither PyPSA
   repository is modified.
2. **Data.**
   - ERA5 2018 cutout;
   - pypsa-earth data bundle;
   - 2035 conventional fleet;
   - 2035 transmission projects;
   - offshore project coordinates;
   - Korean costs and WACC.
3. **Assumptions to fix and document:**
   - weather year;
   - demand profile shape and scale;
   - capacity treatment (fixed `p_nom` vs `p_nom_min`);
   - curtailment accounting;
   - definition alignment (KPX strict renewables vs PyPSA carriers; exclude fuel cells and H₂).
4. **Validation.**
   - Reproduce 2025 KPX generation by carrier before running 2035.
   - Check that annual RE in PyPSA matches the LP's 2035 energy before interpreting hourly results.
"""
    fig = S[S["role"] == "main"].set_index("model_id").loc[[m[1] for m in M]]
    fd = pd.DataFrame({
        "bar_label": ["Historical build rates", "Strict project evidence (historical rates)", "Government-plan build rates",
                      "Expanded pipeline (plan build limits)"],
        "model_id": fig.index,
        "existing_fleet_and_hydro_bio_twh": fig["existing_fleet_and_non_vre_twh"].values,
        "named_projects_construction_evidence_twh": (fig["named_project_twh"] - fig["weak_evidence_twh"]).values,
        "named_projects_weak_evidence_twh": fig["weak_evidence_twh"].values,
        "unnamed_additions_twh": fig["unnamed_additions_twh"].values,
        "total_2035_twh": fig["re_2035_twh"].values,
        "requirement_twh": REQ, "shortfall_twh": fig["shortfall_vs_207_45_twh"].values,
        "offshore_annual_limit": fig["offshore_annual_limit"].values})
    rows = "\n".join(f"| {r.bar_label} | `{r.model_id}` | {f(r.existing_fleet_and_hydro_bio_twh,2)} | {f(r.named_projects_construction_evidence_twh,2)} | "
                     f"{f(r.named_projects_weak_evidence_twh,2)} | {f(r.unnamed_additions_twh,2)} | **{f(r.total_2035_twh,1)}** | {f(r.shortfall_twh,1)} |"
                     for r in fd.itertuples())
    ue = s.loc["B-e4 plan-implied", "unidentified_offshore_gw"]
    hand = f"""# Design-agent handoff: Section 3.3 figure

**Question.** Can South Korea build and commission enough renewable capacity by 2035 to generate 207.45 TWh?

**One figure.** Horizontal stacked bars of modelled 2035 renewable generation for four deployment scenarios, against
a vertical **207.45 TWh** target line. Data: `figure_data.csv`.

| Bar | Model id | Existing fleet + hydro/bio | Named projects, construction evidence | Named projects, weak evidence | Unnamed additions | Total | Shortfall |
|---|---|---|---|---|---|---|---|
{rows}

**Styling.**
- Segment order, left to right: existing fleet → construction-evidenced projects → weakly evidenced projects →
  unnamed additions.
- Weakly evidenced projects get a hatched or lighter fill, so the delivery risk is visible.
- Print the total at each bar end and the shortfall as a gap label ("−104.7 TWh").
- Target line label: "30% target under the 11th Basic Plan's 2035 generation (207.45 TWh)".
- X-axis: "Renewable electricity generation in 2035 (TWh)", from 0 to 220.
- Bar sub-labels must state the assumptions:
  - "Historical rates; offshore ≤ 0.005 GW/yr";
  - "Historical rates; 0.75 GW construction-evidenced offshore";
  - "Plan net-addition rates; includes {f(ue,1)} GW unidentified offshore";
  - "Plan rates; tracker pipeline; offshore within plan wind cap".
- **Title:** "Modelled 2035 renewable generation under construction and project limits falls short of 30%".
- **Required footnote:** "Modelled maximum generation under the stated annual build limits and project lists, not
  forecasts. Annual energy only; no hourly grid, curtailment or financing constraints. Central capacity factors (wind
  calibrated +19.8% above 2025 observed: optimistic). Sources: author's LP using IRENA, KPX, MOTIE 11th Basic Plan and
  the Phase 2B project register."
- **Do not:**
  - present any bar as a forecast;
  - add the uncapped-offshore 198.8 TWh case or the C2 case to the main figure (appendix only);
  - merge weak and construction-evidenced segments.

**Appendix note (text only).**
- An optimistic upper bound with uncapped offshore commissioning (`C-C4 peak rates`) reaches 198.8 TWh, still
  8.7 TWh short, with 44% of output from weakly evidenced projects.
- The less restrictive C2 case reaches 115.8 TWh, with 9.7% weak evidence and offshore uncapped per year.

## Section 3.3 interpretation (for the essay)

No. Under the tested assumptions South Korea cannot build and commission enough renewable capacity by 2035 to
generate 207.45 TWh:
- **Historical construction rates** deliver about 103–105 TWh, half the requirement. That holds whether or not the
  two offshore projects with construction evidence are included.
- **The 11th Basic Plan's planned net additions** deliver about 173 TWh. That figure already relies on 17 GW of
  offshore wind with no identified project.
- **Adding the full tracked pipeline** within the plan's wind-installation limits gives about 180 TWh, 28 TWh short.
  Roughly 37% of renewable output would then come from projects without construction or financing evidence.

The decisive constraints are annual construction rates (solar and combined wind caps bind in every year) and the
immaturity of the offshore pipeline (only 0.75 GW has construction evidence), not resource potential.

Reaching 30% would need sustained installation about 1.24–1.46 times the plan's net additions, or about 3.5 times
historical rates.

These are modelled maxima under stated limits, based on annual energy accounting. They do not establish hourly grid
reliability or economic feasibility.
"""
    return {"model_audit.md": audit, "constraints_and_limitations.md": lims, "pypsa_korea_readiness.md": pypsa,
            "design_agent_handoff.md": hand}, fd


def main() -> int:
    warnings.simplefilter("ignore")
    ap = argparse.ArgumentParser()
    ap.add_argument("--sandbox", help="empty directory to keep the sandbox reproduction (default: temporary, removed)")
    ap.add_argument("--skip-full-reproduction", action="store_true", help="development only: reuse existing reproduction_check.csv")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    rp = OUT / "reproduction_check.csv"
    if a.skip_full_reproduction:
        REP = pd.read_csv(rp)
    else:
        REP = reproduce_all(Path(a.sandbox) if a.sandbox else None)
        REP.to_csv(rp, index=False, lineterminator="\n")
    if not REP["reproduced"].all():
        print(REP[~REP["reproduced"]].to_string())
        raise SystemExit("STOP: committed results not reproduced; reports not written")
    I = D.load(REPO)
    S, ANN, CHK, THR = stage2(I)
    CHK.to_csv(OUT / "reproduction_check_headline.csv", index=False, float_format="%.6g", lineterminator="\n")
    if not CHK["match"].all():
        print(CHK[~CHK["match"]].to_string())
        raise SystemExit("STOP: headline re-solve differs from committed outputs; reports not written")
    AS = assumptions(I)
    w = dict(index=False, float_format="%.6g", lineterminator="\n")
    S.to_csv(OUT / "scenario_comparison.csv", **w)
    ANN.to_csv(OUT / "annual_capacity_additions.csv", **w)
    THR.to_csv(OUT / "threshold_capacity_additions.csv", **w)
    AS.to_csv(OUT / "assumptions_and_sources.csv", index=False, lineterminator="\n")
    texts, fd = docs(S, ANN, THR, REP, CHK, AS)
    fd.to_csv(OUT / "figure_data.csv", **w)
    for n, t in texts.items():
        (OUT / n).write_text(t, encoding="utf-8")
    print(f"reproduced {int(REP['reproduced'].sum())}/{len(REP)} committed files; headline checks {int(CHK['match'].sum())}/{len(CHK)}")
    print(S[["model_id", "re_2035_twh", "shortfall_vs_207_45_twh", "objectives_differ_materially"]].to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
