"""Inputs for the integrated assessment, each with source and input type (feeds model_parameter_register.csv)."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from ..phase3b import data as d3b

HOURS = 8.76
THETA = 0.30
YEARS = list(range(2026, 2036))
TECHS = ["solar", "onshore", "offshore"]
PIPE = "data/processed/phase2/2026-11-2b"
TIERS = {"C1": ("primary_verified", "central"), "C2": ("incl_secondary_press", "central"),
         "C3": ("incl_tracker", "central"), "C4": ("incl_tracker", "accelerated")}
TECH_MAP = {"solar_utility": "solar", "onshore_wind": "onshore", "offshore_wind": "offshore"}


@dataclass
class Inputs:
    root: Path
    b: pd.DataFrame                     # Phase 1 baseline (Ember + IRENA)
    kpx: pd.DataFrame                   # KPX 2018-2025 series
    kpx_total: pd.Series                # KPX utilities total 2000-2025 (TWh)
    kpx_comp_2025: dict                 # KPX 2025 components (TWh)
    plan: pd.DataFrame
    k0: dict                            # end-2025 capacity GW (IRENA)
    cf: dict                            # {basis: {tech: (low, central, high)}}
    h_official: tuple                   # non-VRE renewables (low, central, high) TWh, KPX basis
    h_ember: tuple
    envelopes: dict                     # name -> {group: [cap per year]}
    groups: dict                        # name -> {group: [techs]}
    projects: pd.DataFrame              # eligible named projects by tier
    potential: dict
    capex_usd: dict
    krw_offshore: pd.DataFrame
    retire: dict
    demand: pd.DataFrame
    register: list = field(default_factory=list)


def _reg(I, name, unit, value, low, high, source, publisher, period, method, itype, limits, approved="yes"):
    I.register.append({"parameter": name, "unit": unit, "value": value, "low": low, "high": high, "source_file": source,
                       "publisher": publisher, "period": period, "derivation": method, "input_type": itype,
                       "limitations": limits, "phase3a_phase3b_approved": approved})


def kpx_utilities_total(root: Path) -> pd.Series:
    k = pd.read_csv(root / "data/raw/kpx/kpx_generation_by_source_2000_2025.csv")
    return (k[k["column_header"] == "Total"].groupby("year")["value"].sum() / 1e6).astype(float)


def kpx_components_2025(root: Path) -> dict:
    e = pd.read_csv(root / "data/raw/kpx/kpx_generation_by_energy_2000_2025.csv")
    e = e[(e["year"] == 2025) & (e["column_header"] == "Total")].set_index("label_en")["value"] / 1000
    return {"solar": float(e["Solar Power"]), "wind": float(e["Wind Power"]), "hydro": float(e["Hydro Power"]),
            "bioenergy": float(e["Bio Energy"]), "marine": float(e["Marine Energy"]), "total": float(e["Total"]),
            "new_and_renewable": float(e["New&Renewable Total"])}


def eligible_projects(root: Path) -> pd.DataFrame:
    S = pd.read_csv(root / f"{PIPE}/scenario_project_assignments.csv")
    S = S[S["in_horizon"].astype(bool)]
    cls = pd.read_csv(root / "results/phase2/2026-11-2b/phase2b/project_classification.csv")[
        ["project_key", "project_verification", "delivery_verification"]]
    rows = []
    for tier, (basis, scen) in TIERS.items():
        d = S[(S["evidence_basis"] == basis) & (S["scenario"] == scen)].merge(cls, on="project_key", how="left")
        for r in d.to_dict("records"):
            rows.append({"tier": tier, "evidence_basis": basis, "scenario": scen, "project_key": r["project_key"],
                         "project_name": r["project_name"], "tech": TECH_MAP[r["technology"]], "mw": float(r["capacity_mw"]),
                         "window_start": int(r["commissioning_year"]), "window_end": 2035, "cod_basis": r["cod_basis"],
                         "project_verification": r["project_verification"], "delivery_verification": r["delivery_verification"],
                         "weak_delivery_evidence": r["delivery_verification"] not in ("construction independently documented",
                                                                                      "financing/FID documented")})
    return pd.DataFrame(rows)


def load(root: Path) -> Inputs:
    b, kpx, plan = d3b.baseline(root), d3b.kpx_series(root), d3b.plan_points(root)
    kt = kpx_utilities_total(root)
    kc = kpx_components_2025(root)
    I = Inputs(root=root, b=b, kpx=kpx, kpx_total=kt, kpx_comp_2025=kc, plan=plan, k0={}, cf={}, h_official=(0, 0, 0),
               h_ember=(0, 0, 0), envelopes={}, groups={}, projects=pd.DataFrame(), potential={}, capex_usd={},
               krw_offshore=pd.DataFrame(), retire={}, demand=pd.DataFrame())
    # ---- capacity base (IRENA end-2025)
    I.k0 = {"solar": float(b.loc[2025, "solar_capacity_gw"]), "onshore": float(b.loc[2025, "onshore_wind_capacity_gw"]),
            "offshore": float(b.loc[2025, "offshore_wind_capacity_gw"])}
    for t, v in I.k0.items():
        _reg(I, f"existing_capacity_end2025_{t}", "GW", v, np.nan, np.nan, "data/processed/korea_historical_baseline_2000_2025.csv",
             "IRENA", "2025", "end-of-year installed capacity", "observed",
             "offshore: IRENA 0.246 GW vs named operational 0.292 GW (INV-OFFSHORE-2025)" if t == "offshore" else "")
    # ---- capacity factors: official basis = KPX generation / IRENA average capacity; Ember basis as coverage sensitivity
    cf_kpx, cf_emb = {}, {}
    for t, gk, ge, kcol in (("solar", "kpx_solar_generation_twh", "solar_generation_twh", "solar_capacity_gw"),
                            ("wind", "kpx_wind_generation_twh", "wind_generation_twh", "wind_capacity_gw")):
        yrs = range(2018, 2026)
        kav = np.array([(b.loc[y, kcol] + b.loc[y - 1, kcol]) / 2 for y in yrs])
        ck = np.array([kpx.loc[y, gk] for y in yrs]) / (HOURS * kav)
        ce = np.array([b.loc[y, ge] for y in yrs]) / (HOURS * kav)
        cf_kpx[t] = (float(ck.min()), float(np.median(ck)), float(ck.max()))
        cf_emb[t] = (float(ce.min()), float(np.median(ce)), float(ce.max()))
    off = (0.233, 0.30, 0.42)
    I.cf = {"official": {"solar": cf_kpx["solar"], "onshore": cf_kpx["wind"], "offshore": off},
            "ember": {"solar": cf_emb["solar"], "onshore": cf_emb["wind"], "offshore": off}}
    for basis, d in I.cf.items():
        for t, (lo, c, hi) in d.items():
            ext = t == "offshore"
            _reg(I, f"cf_{t}_{basis}", "fraction", c, lo, hi,
                 "data/phase3_integrated/evidence/evidence_integrated.csv" if ext else "results/phase3b/capacity_factor_analysis.csv",
                 "IRENA 2024 (high); KWEA 2024 cited assumption (low); researcher midpoint (central)" if ext else
                 ("KPX / IRENA" if basis == "official" else "Ember / IRENA"),
                 "2018-2025" if not ext else "2024", "external range" if ext else "G / (8.76 x average capacity), min/median/max",
                 "external_assumption" if ext else "empirically_estimated",
                 "no Korean offshore generation series; central 0.30 is a labelled researcher assumption" if ext else
                 ("effective CF, curtailment embedded; wind = national (incl. existing offshore); "
                  + ("official basis (KPX coverage)" if basis == "official" else "Ember coverage - statistical coverage sensitivity")),
                 "yes" if not ext else "conditional (external)")
    # ---- non-VRE renewables held (hydro + bioenergy + marine), KPX basis; range 2018-2025 of strict - solar - wind
    hk = (kpx["kpx_strict_renewables_twh"] - kpx["kpx_solar_generation_twh"] - kpx["kpx_wind_generation_twh"]).loc[2018:2025]
    I.h_official = (float(hk.min()), float(kc["hydro"] + kc["bioenergy"] + kc["marine"]), float(hk.max()))
    he = (b["hydro_generation_twh"] + b["bioenergy_generation_twh"]).loc[2018:2025]
    I.h_ember = (float(he.min()), float(b.loc[2025, "hydro_generation_twh"] + b.loc[2025, "bioenergy_generation_twh"]), float(he.max()))
    _reg(I, "non_vre_renewables_official", "TWh/yr", I.h_official[1], I.h_official[0], I.h_official[2], "data/raw/kpx/kpx_generation_by_energy_2000_2025.csv",
         "KPX", "2025 (range 2018-2025)", "hydro + bioenergy + marine held at 2025", "observed", "held constant (scenario); bioenergy scope differs from Ember")
    # ---- envelopes (GW/yr), applied to named + unnamed additions
    cap = d3b.baseline(root)
    add = {t: cap[c].diff().loc[2018:2025] for t, c in (("solar", "solar_capacity_gw"), ("onshore", "onshore_wind_capacity_gw"),
                                                         ("offshore", "offshore_wind_capacity_gw"))}

    def mx5(s):
        return float(s.rolling(5).mean().max())
    hist = {"e1_sustained_median": {t: float(add[t].median()) for t in TECHS}, "e2_max_5yr": {t: mx5(add[t]) for t in TECHS},
            "e3_peak": {t: float(add[t].max()) for t in TECHS}}
    for e, v in hist.items():
        I.envelopes[e] = {t: [v[t]] * 10 for t in TECHS}
        I.groups[e] = {t: [t] for t in TECHS}
        for t in TECHS:
            _reg(I, f"envelope_{e}_{t}", "GW/yr", v[t], np.nan, np.nan, "data/processed/korea_capacity_2000_2025.csv", "IRENA (derived)",
                 "2018-2025", f"{e} of annual net additions", "researcher_scenario", "historical benchmark, NOT a physical limit; net of retirements")
    ev = pd.read_csv(root / "data/phase2/evidence/manual_evidence.csv", dtype=str).set_index("evidence_id")
    pv_ = {k: float(ev.at[k, "value"]) for k in ("M-BP-2025-solar", "M-BP-2030-solar", "M-BP-2036-solar", "M-BP-2025-wind_", "M-BP-2030-wind_", "M-BP-2036-wind_")}
    s1, s2 = (pv_["M-BP-2030-solar"] - pv_["M-BP-2025-solar"]) / 5, (pv_["M-BP-2036-solar"] - pv_["M-BP-2030-solar"]) / 6
    w1, w2 = (pv_["M-BP-2030-wind_"] - pv_["M-BP-2025-wind_"]) / 5, (pv_["M-BP-2036-wind_"] - pv_["M-BP-2030-wind_"]) / 6
    I.envelopes["e4_plan_implied"] = {"solar": [s1] * 5 + [s2] * 5, "wind": [w1] * 5 + [w2] * 5}
    I.groups["e4_plan_implied"] = {"solar": ["solar"], "wind": ["onshore", "offshore"]}
    for nm, v, calc in (("solar_2026_2030", s1, "(55.7-32.0)/5"), ("solar_2031_2035", s2, "(72.9-55.7)/6"),
                        ("wind_2026_2030", w1, "(18.3-3.0)/5"), ("wind_2031_2035", w2, "(35.5-18.3)/6")):
        _reg(I, f"envelope_e4_plan_implied_{nm}", "GW/yr", v, np.nan, np.nan, "data/phase2/evidence/manual_evidence.csv (M-BP-*)",
             "MOTIE 11th Basic Plan annex", "2025-2036", f"net stock change {calc}", "government_projection",
             "NET additions on the plan's capacity basis (2025: solar 32.0 GW, wind 3.0 GW vs IRENA 30.35/2.45); gross commissioning >= net")
    # ---- eligible named projects
    I.projects = eligible_projects(root)
    # ---- resource potential (TWh/yr upper bounds; secondary-reported)
    I.potential = {"technical": {"solar": 3117.0, "onshore": 781.0, "offshore": 1176.0},
                   "market": {"solar": 495.0, "onshore": 52.0, "offshore": 119.0}}
    for k, d in I.potential.items():
        for t, v in d.items():
            _reg(I, f"potential_{k}_{t}", "TWh/yr", v, np.nan, np.nan, "data/phase3_integrated/evidence/evidence_integrated.csv",
                 "KEA New & Renewable Energy White Paper 2020 (via Hankook Ilbo 2024-07-22)", "2020", "as reported",
                 "external_assumption", "secondary_reported_KEA_WP2020; solar corrected 2021; resource UPPER BOUND, not deliverable capacity",
                 "conditional")
    # ---- CAPEX (IRENA 2024 USD/kW, global weighted averages)
    I.capex_usd = {"solar": 691.0, "onshore": 1041.0, "offshore": 2852.0}
    for t, v in I.capex_usd.items():
        _reg(I, f"capex_{t}", "2024 USD/kW", v, np.nan, np.nan, "data/phase3_integrated/evidence/evidence_integrated.csv", "IRENA RPGC 2024",
             "2024", "global weighted-average total installed cost", "external_assumption", "global, not Korea-specific; excludes grid reinforcement, financing", "conditional")
    c = pd.read_csv(root / f"{PIPE}/project_costs.csv")
    P = pd.read_csv(root / f"{PIPE}/projects.csv").set_index("project_key")
    c = c[c["cost_type"].isin(["announced_budget", "actual_expenditure"])].copy()
    c["mw"] = c["project_key"].map(P["capacity_mw"])
    c["bn_krw_per_mw"] = c["amount"] / 1e9 / c["mw"]
    I.krw_offshore = c[["project_key", "cost_type", "amount", "mw", "bn_krw_per_mw", "source_class", "evidence_id"]]
    _reg(I, "capex_offshore_korean_projects", "bn KRW/MW (nominal)", float(I.krw_offshore["bn_krw_per_mw"].median()),
         float(I.krw_offshore["bn_krw_per_mw"].min()), float(I.krw_offshore["bn_krw_per_mw"].max()), f"{PIPE}/project_costs.csv",
         "MCEE / developers / press (Phase 2)", "2017-2026", "project budget / expenditure / MW (5 projects)", "observed",
         "nominal KRW, mixed scopes and years; sensitivity only, never mixed with USD", "conditional")
    # ---- retirements sensitivity: capacity added 2001-2010 retires at 25 years (2026-2035)
    I.retire = {}
    for t, col in (("solar", "solar_capacity_gw"), ("onshore", "onshore_wind_capacity_gw")):
        a = b[col].diff().loc[2001:2010].clip(lower=0)
        I.retire[t] = [float(a.loc[y - 25]) for y in YEARS]
    I.retire["offshore"] = [0.0] * 10
    _reg(I, "retirements_sensitivity", "GW", sum(I.retire["solar"]) + sum(I.retire["onshore"]), np.nan, np.nan,
         "data/processed/korea_historical_baseline_2000_2025.csv", "IRENA (derived)", "2001-2010 additions",
         "25-year life: additions in year t retire in t+25", "researcher_scenario", "default is 0 retirements; labelled sensitivity")
    # ---- demand cases (official basis)
    pg = plan.drop_duplicates("year").set_index("year")["total_generation_twh"]
    bp10_2035 = 621.8 + (667.3 - 621.8) * 5 / 6
    stress = 691.5 * (693.3 / 667.3)
    I.demand = pd.DataFrame([
        {"case": "A_constant", "e_2035": float(kt.loc[2025]), "type": "control (2025 held)", "source": "KPX utilities 2025"},
        {"case": "B_official", "e_2035": float(pg.loc[2035]), "type": "published projection", "source": "11th Basic Plan (KEEI compilation, P3B-KEEI-G2035)"},
        {"case": "V_bp10_interp", "e_2035": bp10_2035, "type": "published projection (earlier vintage), linear interpolation 2030-2036",
         "source": "10th Basic Plan p.47 (INT-BP10-G2030/G2036)"},
        {"case": "S_stress", "e_2035": stress, "type": "researcher stress scenario: one further upward revision equal to 10th->11th plan 2036 revision (+3.9%)",
         "source": "derived from INT-BP10-G2036 and P3B-KEEI-G2036"}])
    for r in I.demand.to_dict("records"):
        _reg(I, f"demand_2035_{r['case']}", "TWh", r["e_2035"], np.nan, np.nan, r["source"], "KPX / MOTIE / KEEI", "2035", r["type"],
             "observed" if r["case"] == "A_constant" else "government_projection" if r["case"] in ("B_official", "V_bp10_interp") else "researcher_scenario",
             "official KPX-utility generation basis")
    return I
