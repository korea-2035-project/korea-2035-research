"""Appendix C: optimisation model formulation, verified code, inputs, scenario re-solve and reproducibility."""
from __future__ import annotations

import platform
import shutil
import sys
import warnings

import numpy as np
import pandas as pd

from pkg_common import CODE, DOC34, INV, REPO, last_commit, md_table, sha256, write_csv

sys.path.insert(0, str(REPO / "src"))
from korea2035.integrated import analysis as AN  # noqa: E402
from korea2035.integrated import data as D  # noqa: E402
from korea2035.integrated import optimise as O  # noqa: E402
from korea2035.integrated.data import HOURS, TECHS, YEARS  # noqa: E402

SCEN = [("1 Historical construction rates", "B-e1 sustained"),
        ("2 Strict project-evidence eligibility (historical rates)", "C-C1 hist rates"),
        ("3 Government-plan construction rates", "B-e4 plan-implied"),
        ("4 Expanded pipeline, plan construction limits", "C-C4 plan rates")]

CODE_FILES = [
    ("LP model", "src/korea2035/integrated/optimise.py"),
    ("LP inputs", "src/korea2035/integrated/data.py"),
    ("LP scenarios", "src/korea2035/integrated/analysis.py"),
    ("LP inputs (baseline helpers)", "src/korea2035/phase3b/data.py"),
    ("LP runner", "scripts/run_integrated_assessment.py"),
    ("lambda* refinement + investment", "scripts/economics/phase1_investment.py"),
    ("LCOE (corrected)", "scripts/economics/phase3_lcoe.py"),
    ("Revenue, coverage, IRR (corrected)", "scripts/economics/phase3_revenue_benchmarks.py"),
    ("Offshore delivery register", "scripts/economics/phase3_offshore_delivery.py"),
    ("Phase Three runner", "scripts/economics/phase3_run_all.py"),
    ("Correction reconciliation", "scripts/economics/phase3_correction_reconcile.py"),
    ("Uncertainty analysis (Section 3.6)", "scripts/phase5_uncertainty.py"),
    ("Independent audit helpers", "audit/economic_feasibility_2026-11/scripts/common.py"),
    ("Independent audit LCOE/LREV", "audit/economic_feasibility_2026-11/scripts/a1_lcoe_revenue.py"),
    ("Environment", "pyproject.toml"),
    ("Environment", "environment.yml"),
]
PKG_FILES = ["pkg_common.py", "app_a.py", "app_b.py", "app_c.py", "app_d.py", "audit_f.py", "parts_aeg.py", "build_appendix_package.py"]

INPUT_FILES = [
    ("KPX generation by source 2000-2025 (total generation)", "data/raw/kpx/kpx_generation_by_source_2000_2025.csv", "git-ignored; recreate with `python -m korea2035.cli download --source kpx`"),
    ("KPX generation by energy 2000-2025 (renewable components)", "data/raw/kpx/kpx_generation_by_energy_2000_2025.csv", "git-ignored; as above"),
    ("Historical baseline (Ember generation + IRENA capacity)", "data/processed/korea_historical_baseline_2000_2025.csv", "tracked"),
    ("IRENA installed capacity by technology", "data/processed/korea_capacity_2000_2025.csv", "tracked"),
    ("Cross-source discrepancies (KPX series for CFs)", "data/processed/cross_source_discrepancies.csv", "tracked"),
    ("Government plan points (11th Basic Plan capacity outlook)", "data/phase2/evidence/manual_evidence.csv", "tracked"),
    ("Demand / total-generation cases", "data/phase3b/evidence/evidence_phase3b.csv", "tracked"),
    ("Integrated evidence (CF offshore, costs, potentials)", "data/phase3_integrated/evidence/evidence_integrated.csv", "tracked"),
    ("Project eligibility and commissioning years", "data/processed/phase2/2026-11-2b/scenario_project_assignments.csv", "tracked"),
    ("Project register", "data/processed/phase2/2026-11-2b/projects.csv", "tracked"),
    ("Project delivery classification", "results/phase2/2026-11-2b/phase2b/project_classification.csv", "tracked"),
    ("Project costs (Korean offshore)", "data/processed/phase2/2026-11-2b/project_costs.csv", "tracked"),
]


def solve(I, label, m=1.0):
    c = AN.make(I, demand="B_official", m=m, **AN.DEPLOY[label])
    res, lp, sol = O.run(c, objectives=("min_gw",))
    r = res[0]
    L = lp.ledger(sol, "min_gw")
    L["added_gw"] = L["named_pipeline_commissioned_gw"] + L["unnamed_additions_gw"]
    return c, r, L, lp, sol


def gen_recompute(c, L) -> float:
    """Independent of the LP's own accounting: R = h + sum_t 8.76*CF_t*(K0_t + sum_y w_y*add_{t,y})."""
    tot = c.h
    for t in TECHS:
        s = L[L.tech == t].set_index("year")["added_gw"]
        w = np.array([1.0 if y < 2035 else c.a for y in YEARS])
        tot += HOURS * c.cf[t] * (c.k0[t] + float((s.loc[YEARS].values * w).sum()))
    return tot


def refine(I, lo=1.29, hi=1.30371, tol=1e-7):
    s = lambda m: O.LP(AN.make(I, demand="B_official", m=m, **AN.DEPLOY["B-e4 plan-implied"])).solve()["s_star"]
    assert s(hi) <= 1e-9 and s(lo) > 1e-6
    while hi - lo > tol:
        mid = (lo + hi) / 2
        if s(mid) <= 1e-9:
            hi = mid
        else:
            lo = mid
    return hi


def run() -> dict:
    warnings.simplefilter("ignore")
    I = D.load(REPO)
    committed = pd.read_csv(REPO / "results/section3_3_capacity_feasibility/scenario_comparison.csv", float_precision="round_trip").set_index("model_id")
    rec = pd.read_csv(INV / "model_runs_record.csv", index_col=0)
    m_rec = float(rec.loc["m_star_refined", "value"])
    m_new = refine(I)
    rows, ledgers = [], {}
    for name, lab in SCEN + [("5 Accelerated pathway (plan rates x lambda*)", "B-e4 plan-implied")]:
        m = m_rec if name.startswith("5") else 1.0
        c, r, L, lp, sol = solve(I, lab, m)
        ledgers[name] = L
        R_ind = gen_recompute(c, L)
        cm = committed.loc[lab] if (lab in committed.index and not name.startswith("5")) else None
        rows.append({
            "scenario": name, "model_id": lab, "multiplier": m, "renewable_generation_2035_twh": r["re_achieved_twh"],
            "independent_generation_recompute_twh": R_ind, "renewable_share_pct": r["re_share_pct"],
            "new_solar_gw": r["solar_added_gw"], "new_onshore_gw": r["onshore_added_gw"], "new_offshore_gw": r["offshore_added_gw"],
            "offshore_named_projects_gw": r["offshore_named_gw"], "offshore_unnamed_gw": r["offshore_unnamed_gw"],
            "shortfall_vs_207_45_twh": 207.45 - r["re_achieved_twh"], "target_met": r["re_achieved_twh"] >= 207.45 - 1e-6,
            "binding_constraints": r["binding_constraints"],
            "committed_generation_twh": float(cm["re_2035_twh"]) if cm is not None else np.nan,
            "abs_diff_vs_committed_twh": abs(r["re_achieved_twh"] - float(cm["re_2035_twh"])) if cm is not None else np.nan,
        })
    S = pd.DataFrame(rows)
    # closed form for plan rates (independent of the LP): every cap binds; offshore unnamed only from 2030; 2035 weight a
    cf, h, k0, a = I.cf["official"], I.h_official[1], I.k0, 0.5
    cf = {"solar": cf["solar"][1], "onshore": cf["onshore"][1], "offshore": cf["offshore"][1]}
    s1, s2, w1, w2 = 23.7 / 5, 17.2 / 6, 15.3 / 5, 17.2 / 6
    sol_w = 5 * s1 + 4 * s2 + a * s2
    on_w = 4 * w1
    off_w = w1 + 4 * w2 + a * w2
    C0 = h + HOURS * sum(cf[t] * k0[t] for t in TECHS)
    Sx = HOURS * (cf["solar"] * sol_w + cf["onshore"] * on_w + cf["offshore"] * off_w)
    closed = {"C0": C0, "S": Sx, "m_star": (207.45 - C0) / Sx, "R1": C0 + Sx}
    plan, acc = ledgers["3 Government-plan construction rates"], ledgers["5 Accelerated pathway (plan rates x lambda*)"]
    sched = pd.concat({"plan m=1": plan.pivot(index="year", columns="tech", values="added_gw")[TECHS],
                       "accelerated m*": acc.pivot(index="year", columns="tech", values="added_gw")[TECHS]}, axis=1)
    sched.columns = [f"{a_} {t} (GW)" for a_, t in sched.columns]
    sched.index.name = "year"
    # package environment and code copies
    CODE.mkdir(parents=True, exist_ok=True)
    man = []
    for role, f in CODE_FILES:
        src = REPO / f
        dst = CODE / f
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        man.append({"role": role, "path": f, "last_commit": last_commit(f), "sha256": sha256(src), "lines": sum(1 for _ in open(src, encoding="utf-8"))})
    for f in PKG_FILES:
        src = REPO / "scripts/appendix_package" / f
        dst = CODE / "scripts/appendix_package" / f
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        man.append({"role": "this appendix package (verification only)", "path": f"scripts/appendix_package/{f}", "last_commit": "this commit",
                    "sha256": sha256(src), "lines": sum(1 for _ in open(src, encoding="utf-8"))})
    code_man = pd.DataFrame(man)
    inp = pd.DataFrame([{"input": n, "path": p, "status": s, "sha256": sha256(REPO / p) if (REPO / p).exists() else "MISSING"} for n, p, s in INPUT_FILES])
    import importlib.metadata as md
    vers = [{"component": "Python", "version": platform.python_version()}, {"component": "Platform", "version": platform.platform()}]
    for pkg in ("numpy", "pandas", "scipy", "statsmodels", "matplotlib", "openpyxl", "pypdf", "PyYAML", "requests", "pytest"):
        try:
            vers.append({"component": pkg, "version": md.version(pkg)})
        except md.PackageNotFoundError:
            vers.append({"component": pkg, "version": "not installed"})
    vers.append({"component": "Solver", "version": "HiGHS via scipy.optimize.linprog(method='highs')"})
    vers = pd.DataFrame(vers)
    proj = I.projects.groupby(["tier", "tech"]).agg(projects=("project_key", "count"), mw=("mw", "sum")).reset_index()
    write_csv(S, "C1_scenario_results_resolved.csv")
    write_csv(sched.reset_index(), "C2_annual_additions_plan_and_accelerated.csv")
    write_csv(code_man, "C3_code_manifest.csv")
    write_csv(inp, "C4_input_files_and_hashes.csv")
    write_csv(vers, "C5_software_versions.csv")
    write_csv(proj, "C6_eligible_projects_by_tier.csv")
    write_csv(I.projects, "C7_eligible_projects_full.csv")
    return {"S": S, "sched": sched, "schedule_plan": sched, "closed_form": closed, "m_star_record": m_rec, "m_star_rerun": m_new,
            "cf": cf, "h": h, "k0": k0, "code_man": code_man, "inp": inp, "vers": vers, "proj": proj, "I": I}


FORMULATION_MAP = [
    ("(14) min s", "Stage 1: linprog minimises s (optimise.py LP.solve)", "Matches. NOT stated in the essay: stage 2 minimises total GW subject to s ≤ s* + 10⁻⁶ (lexicographic). Stage 2 picks the cheapest-in-GW build among equal-shortfall solutions; reported capacities come from stage 2.", "Add one sentence on the lexicographic second stage."),
    ("(15) R2035 + s ≥ 207.45, s ≥ 0", "Row 'target_30pct': −g·x − s ≤ −(θE − const)", "Matches (θ = 0.30, E = 691.5).", "None."),
    ("(16) solar limit", "envelope rows per group and year, with named + unnamed together", "Matches. The limit B is scenario-specific: historical median (B-e1), plan (B-e4), or plan × λ.", "State that B depends on the scenario."),
    ("(17) combined wind limit", "group 'wind' = {onshore, offshore} in e4_plan_implied", "Matches for plan scenarios (3, 4, accelerated). In scenario 1 offshore has its own limit of 0.005 GW/yr. In scenario 2 there is NO annual offshore limit: offshore is bounded only by project MW and windows.", "Add a note that (17) applies to plan-rate scenarios only."),
    ("(18) Σ_t z_p,t ≤ P_p", "row 'project_mw:<key>'", "Matches.", "None."),
    ("(19) 0 ≤ z_p,t ≤ P_p a_p,t", "variable bounds fixed to 0 outside [COD year, 2035]", "Matches (a_p,t = 1 for t ≥ evidenced or assumed COD year).", "None."),
    ("x_i,t ≥ 0", "bounds", "Matches. NOT stated: unnamed offshore x_offshore,t = 0 for t < 2030 (Model B), and for all t in Model C (offshore only from named projects).", "Add the timing restriction; it drives the onshore/offshore split (Appendix A.4)."),
    ("(20) generation", "LP.gen_coeffs: h + Σ 8.76 CF_t (K0_t − Ret + Σ w_y add)", "Matches. R_base = 60.4413 TWh = 15.7549 (hydro + bio + marine, KPX 2025) + existing fleet. Retirements are zero in all reported scenarios.", "Optionally give R_base = 60.44 TWh."),
    ("(21) w = 1 (t<2035), 0.5 (t=2035)", "LP.w; Config.a = 0.5", "Matches.", "None."),
    ("(22) B_acc = λ B_plan", "Config.m multiplies every envelope row", "Matches.", "None."),
    ("(23) λ* ≈ 1.3019", "phase1_investment.refine_m (bisection, tol 1e-7)", "Matches: 1.3019144. Confirmed by closed form (Appendix A.6).", "None."),
]


def markdown(c: dict) -> str:
    S = c["S"].copy()
    show = S[["scenario", "model_id", "renewable_generation_2035_twh", "renewable_share_pct", "new_solar_gw", "new_onshore_gw", "new_offshore_gw",
              "offshore_named_projects_gw", "shortfall_vs_207_45_twh"]].rename(columns={
        "scenario": "Scenario", "model_id": "Model ID", "renewable_generation_2035_twh": "RE generation 2035 (TWh)", "renewable_share_pct": "RE share (%)",
        "new_solar_gw": "New solar (GW)", "new_onshore_gw": "New onshore (GW)", "new_offshore_gw": "New offshore (GW)",
        "offshore_named_projects_gw": "of which named offshore projects (GW)", "shortfall_vs_207_45_twh": "Shortfall vs 207.45 (TWh)"})
    fm = pd.DataFrame(FORMULATION_MAP, columns=["Essay equation", "Code", "Check", "Suggested wording change"])
    vers = c["vers"]
    inp = c["inp"].assign(sha256=lambda d: d.sha256.str[:16] + "…")
    cm = c["code_man"][["role", "path", "last_commit", "lines", "sha256"]].assign(sha256=lambda d: d.sha256.str[:16] + "…")
    maxdiff = float(S["abs_diff_vs_committed_twh"].max())
    maxind = float((S["renewable_generation_2035_twh"] - S["independent_generation_recompute_twh"]).abs().max())
    pj = c["proj"].rename(columns={"tier": "Tier", "tech": "Technology", "projects": "Projects", "mw": "MW"})
    return f"""
# PART D — Appendix C: Python Optimisation Model and Reproducibility

## C.1 What the model is (and is not)
- **What it is:** an **annual national energy-balance linear programme** for one target year (2035), with ten construction years (2026–2035). It is implemented in Python and solved with **HiGHS** through `scipy.optimize.linprog`.
- **What it leaves out:** dispatch, hourly balance, transmission, storage, curtailment variables, conventional plant, and costs in the objective.
- **What it can show:** whether enough renewable **energy (TWh/yr)** could be *built* under construction and eligibility limits.
- **What it cannot show:** hourly or network feasibility.
- **PyPSA-Korea is separate.** The adapted PyPSA-Korea baseline (Kwak et al., 2025) is a separate hourly network model. It **did not pass network validation**, so no result in the essay depends on it (`results/section3_5_pypsa_korea_integration/stage2_validation/`).

## C.2 Mathematical formulation

**Sets:**
- technologies i ∈ {{solar, onshore, offshore}};
- years t ∈ {{2026,…,2035}};
- named projects p ∈ P (tier-dependent; Appendix B).

**Decision variables:**

| Symbol | Meaning | Unit | Domain |
|---|---|---|---|
| x_i,t | unnamed capacity of technology i commissioned in year t | GW | ≥ 0; x_offshore,t = 0 for t < 2030 (Model B) and for all t (Model C) |
| z_p,t | capacity of named project p commissioned in year t | GW | 0 ≤ z_p,t ≤ P_p·a_p,t |
| s | renewable generation shortfall in 2035 | TWh | ≥ 0 |

**Objective (lexicographic):**
- Stage 1: min s.
- Stage 2: min Σ(x + z) subject to s ≤ s* + 10⁻⁶.
- Both stages use HiGHS; the reported capacities are from stage 2.

**Constraints:**
- **Target:** R2035 + s ≥ 0.30 × 691.5 = 207.45 TWh.
- **Construction:** Σ_(i∈g) (x_i,t + Σ_(p∈P_i) z_p,t) ≤ λ·B_g,t for each construction group g and year t.
  - Plan scenarios: g ∈ {{solar}}, {{onshore, offshore}}.
  - Historical scenario: g ∈ {{solar}}, {{onshore}}, {{offshore}}.
  - Strict-evidence scenario: solar and onshore only (offshore bounded only by projects).
- **Project capacity:** Σ_t z_p,t ≤ P_p.
- **Commissioning window:** a_p,t = 1 if COD_p ≤ t ≤ 2035, else 0.

**Generation:**

  R2035 = h + Σ_i 8.76·CF_i·[ K0_i + Σ_t w_t ( x_i,t + Σ_(p∈P_i) z_p,t ) ],   with w_t = 1 (t ≤ 2034) and 0.5 (t = 2035)

**Parameters (central):**

| Parameter | Value | Unit | Source |
|---|---|---|---|
| h (hydro + bioenergy + marine, held at 2025) | {c['h']:.4f} | TWh/yr | KPX EPSIS 2025 |
| K0 solar / onshore / offshore (end-2025) | {c['k0']['solar']:.4f} / {c['k0']['onshore']:.4f} / {c['k0']['offshore']:.3f} | GW | IRENA (2026) capacity statistics |
| CF solar / onshore / offshore | {c['cf']['solar']:.6f} / {c['cf']['onshore']:.6f} / {c['cf']['offshore']:.2f} | fraction | KPX 2018–25 median effective CF (solar, wind); offshore 0.30 researcher midpoint between KWEA 2024 (0.233) and IRENA 2024 global (0.42) |
| Fixed generation h + Σ 8.76 CF K0 | {c['closed_form']['C0']:.4f} | TWh | derived |
| Total generation 2035, E | 691.5 | TWh | MOTIE (2025) 11th Basic Plan, as compiled by KEEI (2026) WEMI 26-9 p.8 |
| Construction limits B | Appendix A | GW/yr | MOTIE (2025); IRENA (2026) |
| λ (accelerated) | {c['m_star_record']:.7f} | – | bisection; closed form in Appendix A.6 |

**Essay formulation vs code (checked line by line):**

{md_table(fm)}

## C.3 Implementation (verified source code)
- The reported results were produced by `src/korea2035/integrated/` (code revision **`94bffbe`**, unchanged since).
- λ* was refined by `scripts/economics/phase1_investment.py`.
- **Full source code** is preserved verbatim in `code/`, with SHA-256 hashes in `data/C3_code_manifest.csv`. **No code was reconstructed or edited for this package.**
- **Key functions:**
  - `optimise.py: LP.build()`: constraint matrix. Target row, construction rows by group and year, project-capacity rows, variable bounds for windows and the offshore timing rule.
  - `LP.solve()`: two-stage lexicographic HiGHS solve.
  - `LP.gen_coeffs()`: Equation (20).
  - `data.py: load()`: all inputs (K0, CF, h, limits, eligible projects).
  - `analysis.py: make()` and `DEPLOY`: scenario definitions.

{md_table(cm)}

## C.4 Input data

{md_table(inp)}

**Eligible named projects by evidence tier** (C1 strict … C4 expanded; Appendix B gives the project list). The essay uses C1 (scenario 2) and C4 (scenario 4):

{md_table(pj, {"MW": 1})}

## C.5 Results (re-solved in this package, read-only)

{md_table(show, {"RE generation 2035 (TWh)": 2, "RE share (%)": 2, "New solar (GW)": 2, "New onshore (GW)": 2, "New offshore (GW)": 2, "of which named offshore projects (GW)": 2, "Shortfall vs 207.45 (TWh)": 2})}

- **Shares** use total generation of 691.5 TWh.
- **Accelerated pathway:** it reaches 207.45 TWh (shortfall 0 within 10⁻⁶ TWh). New capacity is solar 49.52, onshore 15.94 and offshore 22.64 GW.
- **Government plan:** 173.36 TWh, a shortfall of 34.09 TWh.

**Numerical validation:**
- **Re-solve vs committed outputs.** Re-solved generation equals the committed outputs (`results/section3_3_capacity_feasibility/scenario_comparison.csv`) to within **{maxdiff:.1e} TWh**. That file stores six significant figures, so the difference is storage rounding only.
- **Full-precision check.** The full-precision Phase One record (`phase1_investment/model_runs_record.csv`: 173.35864116612223 TWh plan; m* = 1.301914401283264) is reproduced exactly.
- **Independent recompute.** Generation recomputed from the solved annual additions with the generation equation (code written for this package) agrees to **{maxind:.1e} TWh**.
- **λ* re-run.** λ* re-run by bisection: **{c['m_star_rerun']:.7f}**. Recorded value: **{c['m_star_record']:.7f}**. Closed form: **{c['closed_form']['m_star']:.7f}**.
- **Investment table.** The Phase One investment table uses exactly these capacities (Appendix D).

## C.6 Reproduction

**Software:**

{md_table(vers)}

**Dependency gap.** SciPy is required (HiGHS) but is not declared in `pyproject.toml` or `environment.yml`. It is installed only as a dependency of statsmodels. Add `scipy>=1.11` before publication.

```bash
conda env create -f environment.yml && conda activate korea2035 && pip install -e ".[dev]"
python -m korea2035.cli download --source kpx          # recreates the git-ignored KPX inputs from public EPSIS pages
python scripts/run_integrated_assessment.py            # LP scenarios -> results/phase3_integrated_assessment/
python scripts/economics/phase1_investment.py          # lambda* refinement + investment (Appendix D.1)
python scripts/economics/phase3_run_all.py             # corrected LCOE / LREV / IRR / offshore register (Appendix D.2-D.6)
python scripts/phase5_uncertainty.py                   # Section 3.6 scenarios
python scripts/appendix_package/build_appendix_package.py   # this package (read-only verification)
pytest                                                 # 265 tests at the time of writing
```

**Earlier reproducibility evidence:**
- A fresh-clone run reproduced all 33 LP outputs byte-for-byte (`results/section3_4_model_documentation/fresh_clone_verification.csv`).
- KPX inputs reproduce by value but not by file hash, because the provenance columns change with each retrieval.
- **Limitation:** tested on one machine (Intel macOS 12.5, Python 3.11).
"""
