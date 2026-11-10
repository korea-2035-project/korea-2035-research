"""Experiments for H1-H4 and the economic assessment (deterministic; no probabilities)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import optimise as O
from . import regression as RG
from .data import HOURS, TECHS, THETA, YEARS, Inputs

DEMANDS = ["A_constant", "V_bp10_interp", "B_official", "S_stress"]
NO_OFFSHORE_UNNAMED = {"solar": 2026, "onshore": 2026, "offshore": None}


def make(I: Inputs, model: str, demand: str | float, *, env: str | None = None, off: str = "window", tier: str | None = None,
         cf_basis: str = "official", cf_case: dict | None = None, delay: int = 0, retire: bool = False, a: float = 0.5,
         m: float = 1.0, potential: str | None = None, h_case: int = 1, unidentified_offshore: bool = False, name: str | None = None) -> O.Config:
    cf = {t: I.cf[cf_basis][t][1] for t in TECHS}
    for t, k in (cf_case or {}).items():
        cf[t] = I.cf[cf_basis][t][k]
    e = float(dict(zip(I.demand["case"], I.demand["e_2035"]))[demand]) if isinstance(demand, str) else float(demand)
    h = (I.h_official if cf_basis == "official" else I.h_ember)[h_case]
    envd, grp, allow, proj = None, None, {"solar": 2026, "onshore": 2026, "offshore": 2030}, None
    if model == "B":
        envd, grp = dict(I.envelopes[env]), dict(I.groups[env])
    if model == "C":
        proj = I.projects[I.projects["tier"] == tier]
        allow = dict(NO_OFFSHORE_UNNAMED)
        if env == "e4_plan_implied":
            envd, grp = dict(I.envelopes[env]), dict(I.groups[env])
            if unidentified_offshore:
                allow["offshore"] = 2030
        else:
            envd = {t: I.envelopes[env][t] for t in ("solar", "onshore")}
            grp = {"solar": ["solar"], "onshore": ["onshore"]}
            if off == "hist":
                envd["offshore"] = I.envelopes["e3_peak"]["offshore"]
                grp["offshore"] = ["offshore"]
            elif off == "plan":
                envd["offshore"] = I.envelopes["e4_plan_implied"]["wind"]
                grp["offshore"] = ["offshore"]
            if unidentified_offshore:
                allow["offshore"] = 2030
                if "offshore" not in envd:
                    envd["offshore"] = I.envelopes["e4_plan_implied"]["wind"]
                    grp["offshore"] = ["offshore"]
    nm = name or f"{model}|{env or potential or ''}|{tier or ''}|{off if model == 'C' else ''}|{demand}"
    return O.Config(name=nm, model=model, e_2035=e, cf=cf, h=h, k0=I.k0, envelope=envd, groups=grp, m=m, projects=proj, delay=delay,
                    allow_unnamed=allow, potential=I.potential[potential] if potential else None, retire=I.retire if retire else None,
                    a=a, capex=I.capex_usd)


DEPLOY = {  # label -> kwargs (deployment condition)
    "A-technical": dict(model="A", potential="technical"),
    "A-market": dict(model="A", potential="market"),
    "B-e1 sustained": dict(model="B", env="e1_sustained_median"),
    "B-e2 max 5-yr": dict(model="B", env="e2_max_5yr"),
    "B-e3 peak": dict(model="B", env="e3_peak"),
    "B-e4 plan-implied": dict(model="B", env="e4_plan_implied"),
}
for _t in ("C1", "C2", "C3", "C4"):
    DEPLOY[f"C-{_t} hist rates"] = dict(model="C", tier=_t, env="e1_sustained_median", off="window")
    DEPLOY[f"C-{_t} peak rates"] = dict(model="C", tier=_t, env="e3_peak", off="window")
    DEPLOY[f"C-{_t} plan rates"] = dict(model="C", tier=_t, env="e4_plan_implied")
DEPLOY["C-C2 plan rates + unidentified offshore"] = dict(model="C", tier="C2", env="e4_plan_implied", unidentified_offshore=True)


def h3_runs(I: Inputs) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    rows, ledgers, uses = [], [], []
    for d in DEMANDS:
        for lab, kw in DEPLOY.items():
            c = make(I, demand=d, name=f"{lab} | {d}", **kw)
            res, lp, sol = O.run(c)
            for r in res:
                r.update({"deployment": lab, "demand_case": d})
                rows.append(r)
            if sol.get("stage1_status") == 0:
                for obj in ("min_gw", "min_capex"):
                    ledgers.append(lp.ledger(sol, obj).assign(deployment=lab, demand_case=d))
                if kw.get("model") == "C":
                    uses.append(lp.project_use(sol, "min_gw").assign(deployment=lab, demand_case=d))
    return pd.DataFrame(rows), pd.concat(ledgers, ignore_index=True), pd.concat(uses, ignore_index=True)


def acceleration(I: Inputs) -> pd.DataFrame:
    rows = []
    for d in DEMANDS:
        for lab, kw in DEPLOY.items():
            if kw["model"] == "A":
                continue
            c = make(I, demand=d, **kw)
            m = O.required_multiplier(c)
            rows.append({"deployment": lab, "demand_case": d, "e_2035_twh": c.e_2035, "required_envelope_multiplier": m,
                         "interpretation": ("not attainable within x20 of envelope" if np.isinf(m) else
                                            "already sufficient" if m <= 1.0 else f"annual installation must be {m:.2f}x the envelope")})
    return pd.DataFrame(rows)


def nesting(I: Inputs) -> pd.DataFrame:
    rows = []
    P = I.projects
    for a, b in (("C1", "C2"), ("C2", "C3"), ("C3", "C4")):
        pa, pb = P[P["tier"] == a].set_index("project_key"), P[P["tier"] == b].set_index("project_key")
        subset = set(pa.index) <= set(pb.index)
        mw_ok = subset and all(pa.at[k, "mw"] <= pb.at[k, "mw"] + 1e-9 for k in pa.index)
        win_ok = subset and all(pa.at[k, "window_start"] >= pb.at[k, "window_start"] for k in pa.index)
        rows.append({"pair": f"{a} within {b}", "dimension": "eligible project set + MW + windows", "project_subset": subset,
                     "mw_subset": mw_ok, "window_subset": win_ok, "nested": bool(subset and mw_ok and win_ok),
                     "detail": "; ".join(f"{k}: window {pa.at[k, 'window_start']} vs {pb.at[k, 'window_start']}" for k in pa.index
                                         if k in pb.index and pa.at[k, "window_start"] < pb.at[k, "window_start"])[:300]})
    for a, b in (("e1_sustained_median", "e2_max_5yr"), ("e2_max_5yr", "e3_peak"), ("e1_sustained_median", "e3_peak")):
        ok = all(all(x <= y + 1e-12 for x, y in zip(I.envelopes[a][t], I.envelopes[b][t])) for t in TECHS)
        rows.append({"pair": f"{a} within {b}", "dimension": "annual caps elementwise", "project_subset": np.nan, "mw_subset": np.nan,
                     "window_subset": np.nan, "nested": ok, "detail": "" if ok else "; ".join(
                         f"{t}: {I.envelopes[a][t][0]:.3f} > {I.envelopes[b][t][0]:.3f}" for t in TECHS if I.envelopes[a][t][0] > I.envelopes[b][t][0])})
    ok = all(I.potential["market"][t] <= I.potential["technical"][t] for t in TECHS)
    rows.append({"pair": "A-market within A-technical", "dimension": "potential bounds", "project_subset": np.nan, "mw_subset": np.nan,
                 "window_subset": np.nan, "nested": ok, "detail": ""})
    rows.append({"pair": "B-e3 vs B-e4", "dimension": "different groups (wind combined in e4)", "project_subset": np.nan, "mw_subset": np.nan,
                 "window_subset": np.nan, "nested": False, "detail": "not comparable elementwise; descriptive comparison only"})
    return pd.DataFrame(rows)


def monotonicity(h3: pd.DataFrame, nest: pd.DataFrame) -> pd.DataFrame:
    """s* non-increasing along proven nested pairs only (same demand, same rate setting)."""
    rows = []
    g = h3[h3["objective"] == "min_gw"].set_index(["deployment", "demand_case"])["shortfall_twh"]
    pairs = []
    for r in nest[nest["nested"]].to_dict("records"):
        a, b = r["pair"].split(" within ")
        if a.startswith("C"):
            for rate in ("hist rates", "peak rates", "plan rates"):
                pairs.append((f"C-{a} {rate}", f"C-{b} {rate}", r["pair"]))
        elif a.startswith("e"):
            lab = {"e1_sustained_median": "B-e1 sustained", "e2_max_5yr": "B-e2 max 5-yr", "e3_peak": "B-e3 peak"}
            pairs.append((lab[a], lab[b], r["pair"]))
        elif a.startswith("A-market"):
            pairs.append(("A-market", "A-technical", r["pair"]))
    for small, large, why in pairs:
        for d in DEMANDS:
            sa, sb = g.get((small, d)), g.get((large, d))
            rows.append({"tighter": small, "looser": large, "demand_case": d, "s_tighter": sa, "s_looser": sb,
                         "monotone": bool(sb <= sa + 1e-6), "nesting_basis": why})
    return pd.DataFrame(rows)


def frontier(I: Inputs) -> pd.DataFrame:
    rows = []
    for lab, kw in DEPLOY.items():
        c = make(I, demand="B_official", **kw)
        r = O.max_generation(c)
        rows.append({"kind": "E_max (fixed max output)", "deployment": lab, "re_available_twh": r, "e_max_twh": r / THETA,
                     "e": np.nan, "m": np.nan, "s_star_twh": np.nan, "target_achieved": np.nan})
    for lab in ("B-e1 sustained", "C-C2 hist rates", "C-C3 plan rates"):
        for e in np.arange(560, 781, 10):
            for m in np.round(np.arange(0.5, 5.01, 0.25), 2):
                c = make(I, demand=float(e), m=float(m), **DEPLOY[lab])
                s = O.LP(c).solve()["s_star"]
                s = 0.0 if s < 1e-4 else s
                rows.append({"kind": "(E, m) grid", "deployment": lab, "re_available_twh": np.nan, "e_max_twh": np.nan, "e": float(e), "m": float(m),
                             "s_star_twh": s, "target_achieved": s == 0.0})
    return pd.DataFrame(rows)


MATRIX_DEPLOY = {"historical installation rates (B-e1)": "B-e1 sustained", "accelerated: plan-implied rates (B-e4)": "B-e4 plan-implied",
                 "evidence pipeline C2 + historical rates": "C-C2 hist rates", "expanded conditional pipeline C4 + plan rates": "C-C4 plan rates"}


def matrix(I: Inputs) -> pd.DataFrame:
    rows = []
    for d in ("A_constant", "B_official", "S_stress"):
        for mlab, lab in MATRIX_DEPLOY.items():
            for variant, extra in (("central", {}), ("CF low", {"cf_case": {"solar": 0, "onshore": 0, "offshore": 0}}),
                                   ("CF high", {"cf_case": {"solar": 2, "onshore": 2, "offshore": 2}}), ("named delay +1y", {"delay": 1}),
                                   ("named delay +2y", {"delay": 2})):
                if variant.startswith("named") and DEPLOY[lab]["model"] != "C":
                    continue
                res, lp, sol = O.run(make(I, demand=d, **DEPLOY[lab], **extra), objectives=("min_gw",))
                r = res[0]
                rows.append({"demand_case": d, "deployment_condition": mlab, "variant": variant, "e_2035_twh": r["e_2035_twh"],
                             "re_achieved_twh": r["re_achieved_twh"], "re_share_pct": r["re_share_pct"],
                             "surplus_or_shortfall_twh": -r["shortfall_twh"] if r["shortfall_twh"] > 0 else 0.0,
                             "shortfall_pp": r["shortfall_pp"], "target_achieved": r["target_achieved"],
                             "binding_constraints": r["binding_constraints"], "weak_evidence_share_of_re_pct": r["weak_evidence_share_of_re_pct"]})
    return pd.DataFrame(rows)


def delivery_dependency(I: Inputs) -> pd.DataFrame:
    """For pathways at their required multiplier (just meeting 30%), TWh by delivery category of named projects."""
    rows = []
    for d in ("A_constant", "B_official", "S_stress"):
        for lab in ("C-C1 plan rates", "C-C2 plan rates", "C-C3 plan rates", "C-C4 plan rates", "C-C2 hist rates", "C-C4 hist rates"):
            c = make(I, demand=d, **DEPLOY[lab])
            m = O.required_multiplier(c)
            if np.isinf(m):
                continue
            c2 = make(I, demand=d, m=max(m, 1.0), **DEPLOY[lab])
            res, lp, sol = O.run(c2, objectives=("min_gw",))
            use = lp.project_use(sol, "min_gw")
            g = sol["g"]
            x = sol["solutions"]["min_gw"][0].x
            twh = {}
            for i, p in lp.proj.iterrows():
                t = sum(x[lp.idx[("z", i, y)]] * g[lp.idx[("z", i, y)]] for y in YEARS)
                key = (p["delivery_verification"], p["cod_basis"])
                twh[key] = twh.get(key, 0.0) + t
            R = res[0]["re_achieved_twh"]
            for (dv, cod), t in twh.items():
                rows.append({"demand_case": d, "deployment": lab, "multiplier_used": max(m, 1.0), "delivery_category": dv, "cod_basis": cod,
                             "named_generation_twh": t, "share_of_2035_re_pct": 100 * t / R,
                             "offshore_named_gw": res[0]["offshore_named_gw"], "unnamed_solar_gw": res[0]["solar_unnamed_gw"]})
    return pd.DataFrame(rows)


ROBUST_SCEN = [dict(label=f"{d}|CF {cl}|delay {dl}", e_2035=None, demand=d, cfk=ck, delay=dl)
               for d in ("B_official", "S_stress") for cl, ck in (("central", 1), ("low", 0)) for dl in (0, 1)]


def robust_analysis(I: Inputs, lab: str = "C-C3 plan rates") -> tuple[pd.DataFrame, pd.DataFrame]:
    def scen_list(m):
        out = []
        for s in ROBUST_SCEN:
            c = make(I, demand=s["demand"], cf_case={t: s["cfk"] for t in TECHS}, delay=s["delay"], m=m, **DEPLOY[lab])
            out.append({"label": s["label"], "e_2035": c.e_2035, "cf": c.cf, "delay": c.delay})
        return out
    base_m = O.required_multiplier(make(I, demand="B_official", **DEPLOY[lab]))

    def worst(m):
        return O.robust(make(I, demand="B_official", m=m, **DEPLOY[lab]), scen_list(m))["worst_case_shortfall_twh"]
    lo, hi = (base_m if np.isfinite(base_m) else 1.0), 20.0
    robust_m = float("inf")
    if worst(hi) <= 1e-4:
        while hi - lo > 0.005:
            mid = (lo + hi) / 2
            if worst(mid) <= 1e-4:
                hi = mid
            else:
                lo = mid
        robust_m = hi
    rows, per = [], []
    ms = [1.0] + ([base_m] if np.isfinite(base_m) else []) + ([robust_m] if np.isfinite(robust_m) else [])
    for m in sorted(set(ms)):
        base = make(I, demand="B_official", m=m, **DEPLOY[lab])
        rb = O.robust(base, scen_list(m))
        assert rb["shared_vector_check"]
        spec = []
        for s in scen_list(m):
            c = O.Config(**{**base.__dict__, "e_2035": s["e_2035"], "cf": s["cf"], "delay": s["delay"]})
            r, _, _ = O.run(c, objectives=("min_gw",))
            spec.append(r[0])
        spec_gw = max(sum(r[f"{t}_added_gw"] for t in TECHS) for r in spec)
        rows.append({"deployment": lab, "envelope_multiplier": m, "robust_worst_case_shortfall_twh": rb["worst_case_shortfall_twh"],
                     "robust_meets_30pct_all": all(p["target_achieved"] for p in rb["per_scenario"]), "robust_total_gw": rb["robust_gw"],
                     "max_scenario_specific_gw": spec_gw, "robustness_gw_premium": rb["robust_gw"] - spec_gw,
                     "robust_capex_bn_usd": float(sum(rb["x"][j] * (I.capex_usd[k[0]] if k[0] in I.capex_usd else I.capex_usd[rb["lp0"].proj.loc[k[0], "tech"]])
                                                      for (kind, *k), j in rb["lp0"].idx.items() if kind in ("x", "z"))) / 1000,
                     "shared_decision_vector_verified": rb["shared_vector_check"], "solver_status": str(rb["status"]),
                     "role": ("historical-rate envelope" if m == 1.0 else "minimum multiplier meeting official central case" if m == base_m
                              else "minimum multiplier meeting 30% in EVERY scenario (robust)"),
                     "note": "shared x/z across all scenarios; worst-case shortfall minimised, then GW"})
        for p, sp in zip(rb["per_scenario"], spec):
            per.append({**p, "envelope_multiplier": m, "deployment": lab, "pathway": "shared robust"})
            per.append({"scenario": p["scenario"], "e_2035_twh": sp["e_2035_twh"], "re_achieved_twh": sp["re_achieved_twh"],
                        "re_share_pct": sp["re_share_pct"], "shortfall_twh": sp["shortfall_twh"], "shortfall_pp": sp["shortfall_pp"],
                        "target_achieved": sp["target_achieved"], "envelope_multiplier": m, "deployment": lab, "pathway": "scenario-specific"})
    out = pd.DataFrame(rows)
    if np.isfinite(robust_m) and np.isfinite(base_m):
        a, b = out[out["envelope_multiplier"] == base_m].iloc[0], out[out["envelope_multiplier"] == robust_m].iloc[0]
        out["robust_premium_gw_vs_central_pathway"] = b["robust_total_gw"] - a["robust_total_gw"]
        out["robust_premium_capex_bn_usd_vs_central_pathway"] = b["robust_capex_bn_usd"] - a["robust_capex_bn_usd"]
    return out, pd.DataFrame(per)


SENS = [  # (parameter, class, low kwargs, high kwargs)
    ("2035 demand (10th-plan vintage / stress)", "scenario", dict(demand="V_bp10_interp"), dict(demand="S_stress")),
    ("solar CF (2018-25 min/max, KPX basis)", "statistical", dict(cf_case={"solar": 0}), dict(cf_case={"solar": 2})),
    ("wind CF (2018-25 min/max)", "statistical", dict(cf_case={"onshore": 0}), dict(cf_case={"onshore": 2})),
    ("offshore CF (0.233 / 0.42 external)", "scenario", dict(cf_case={"offshore": 0}), dict(cf_case={"offshore": 2})),
    ("non-VRE renewables (2018-25 min/max)", "statistical", dict(h_case=0), dict(h_case=2)),
    ("named-project commissioning delay (+2y / none)", "scenario", dict(delay=2), dict(delay=0)),
    ("retirements (25-yr life / none)", "scenario", dict(retire=True), dict(retire=False)),
    ("2035 commissioning availability (a=0 / a=1)", "scenario", dict(a=0.0), dict(a=1.0)),
    ("statistical coverage (KPX / Ember CFs)", "structural (definition)", dict(cf_basis="official"), dict(cf_basis="ember")),
    ("evidence tier (C2 / C4)", "scenario", dict(tier="C2"), dict(tier="C4")),
]


def sensitivity(I: Inputs, lab: str = "C-C3 plan rates", demand: str = "B_official") -> pd.DataFrame:
    base_kw = dict(DEPLOY[lab])
    rb, _, _ = O.run(make(I, demand=demand, **base_kw), objectives=("min_gw",))
    b = rb[0]
    bm = O.required_multiplier(make(I, demand=demand, **base_kw))
    rows = []
    for name, cls, lo, hi in SENS:
        for side, kw in (("low", lo), ("high", hi)):
            k = {**base_kw, **kw}
            dd = k.pop("demand", demand)
            r = O.run(make(I, demand=dd, **k), objectives=("min_gw",))[0][0]
            m = O.required_multiplier(make(I, demand=dd, **k))
            rows.append({"parameter": name, "uncertainty_class": cls, "side": side, "base_config": f"{lab} | {demand}",
                         "re_achieved_twh": r["re_achieved_twh"], "delta_re_twh": r["re_achieved_twh"] - b["re_achieved_twh"],
                         "re_share_pct": r["re_share_pct"], "delta_share_pp": r["re_share_pct"] - b["re_share_pct"],
                         "shortfall_twh": r["shortfall_twh"], "delta_shortfall_twh": r["shortfall_twh"] - b["shortfall_twh"],
                         "added_gw": sum(r[f"{t}_added_gw"] for t in TECHS), "required_multiplier": m, "delta_required_multiplier": m - bm,
                         "capex_bn_usd": r.get("indicative_capex_bn_usd2024"), "target_achieved": r["target_achieved"],
                         "status_changed": r["target_achieved"] != b["target_achieved"]})
    out = pd.DataFrame(rows)
    out.attrs["base"] = {**b, "required_multiplier": bm}
    return out


def experiment2(I: Inputs) -> pd.DataFrame:
    rows = []
    gap = THETA * 691.5 - 179.9
    for t in TECHS:
        for k, lab in enumerate(("low", "central", "high")):
            cf = I.cf["official"][t][k]
            gw = gap / (HOURS * cf)
            rows.append({"increment_twh": gap, "technology": t, "cf_case": lab, "cf": cf, "gw_full_year": gw,
                         "gw_if_built_evenly_2026_2035": gap / (HOURS * cf * 0.95), "gw_per_yr_evenly": gap / (HOURS * cf * 0.95) / 10,
                         "capex_bn_usd2024": gw * I.capex_usd[t] / 1000,
                         "note": "CONDITIONAL on the plan's 179.9 TWh being delivered; 0.95 = (9 + 0.5)/10 availability for even additions"})
    return pd.DataFrame(rows)


def investment(h3: pd.DataFrame, ledger: pd.DataFrame, I: Inputs) -> pd.DataFrame:
    rows = []
    sel = h3[h3["solver_status"] == 0]
    for r in sel.to_dict("records"):
        L = ledger[(ledger["deployment"] == r["deployment"]) & (ledger["demand_case"] == r["demand_case"]) & (ledger["objective"] == r["objective"])]
        ann = L.assign(capex=lambda d: (d["named_pipeline_commissioned_gw"] + d["unnamed_additions_gw"]) * d["tech"].map(I.capex_usd) / 1000)
        by_year = ann.groupby("year")["capex"].sum()
        row = {"deployment": r["deployment"], "demand_case": r["demand_case"], "objective": r["objective"], "target_achieved": r["target_achieved"],
               "total_capex_bn_usd2024": float(by_year.sum()), "avg_annual_capex_bn_usd2024": float(by_year.mean()),
               "peak_annual_capex_bn_usd2024": float(by_year.max())}
        for rate in (0.0, 0.05, 0.08):
            row[f"pv_capex_{int(rate * 100)}pct_bn_usd2024"] = float(sum(v / (1 + rate) ** (y - 2025) for y, v in by_year.items()))
        off = float((L["tech"] == "offshore").pipe(lambda m: (L.loc[m, "named_pipeline_commissioned_gw"] + L.loc[m, "unnamed_additions_gw"]).sum()))
        row["offshore_gw"] = off
        q = I.krw_offshore["bn_krw_per_mw"]
        row["offshore_capex_korean_projects_trn_krw_low"] = off * 1000 * float(q.min()) / 1000
        row["offshore_capex_korean_projects_trn_krw_median"] = off * 1000 * float(q.median()) / 1000
        row["offshore_capex_korean_projects_trn_krw_high"] = off * 1000 * float(q.max()) / 1000
        for t in TECHS:
            row[f"{t}_capex_bn_usd2024"] = float(ann.loc[ann["tech"] == t, "capex"].sum())
        rows.append(row)
    return pd.DataFrame(rows)
