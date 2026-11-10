"""Six figures (three principal essay figures + three appendix). Data are exported to CSV first and each figure
is drawn from that CSV; vector PDF with fixed metadata (deterministic)."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#dddddd",
                     "grid.linewidth": 0.5, "pdf.fonttype": 42})
META = {"CreationDate": None, "Creator": "korea2035 integrated", "Producer": None}
OK = {"obs": "#000000", "trend": "#0072B2", "trend2": "#56B4E9", "req_a": "#009E73", "req_b": "#D55E00", "plan": "#CC79A7", "stress": "#E69F00",
      "exist": "#999999", "named_strong": "#009E73", "named_weak": "#E69F00", "unnamed": "#0072B2", "solar": "#E69F00", "onshore": "#0072B2",
      "offshore": "#CC79A7"}


def _save(fig, out, name):
    p = out / f"{name}.pdf"
    fig.savefig(p, metadata=META, bbox_inches="tight")
    plt.close(fig)
    return p


# ---------------------------------------------------------------- Figure 1 (principal): historical vs required growth
def fig1_data(I, regs: pd.DataFrame) -> pd.DataFrame:
    rows = []
    k = I.kpx["kpx_strict_renewables_twh"]
    for y, v in k.items():
        rows.append({"panel": "a_official_KPX", "series": "observed KPX strict renewables", "year": y, "value": v, "low": None, "high": None})
    dsc = regs[(regs["basis"] == "KPX strict (official)")].iloc[0]
    for y in range(2025, 2036):
        h = y - 2025
        rows.append({"panel": "a_official_KPX", "series": "historical-trend counterfactual (2018-25 mean growth, descriptive)", "year": y,
                     "value": k.loc[2025] + h * dsc["g_hat_twh_per_yr"], "low": None, "high": None})
    rows.append({"panel": "a_official_KPX", "series": "historical-trend counterfactual (2018-25 mean growth, descriptive)", "year": 2035,
                 "value": dsc["counterfactual_2035"], "low": dsc["counterfactual_pi95_low"], "high": dsc["counterfactual_pi95_high"]})
    for tgt, lab in ((0.3 * float(I.kpx_total.loc[2025]), "required path: 30% with constant generation (178.07 TWh)"),
                     (0.3 * 691.5, "required path: 30% with official 2035 generation (207.45 TWh)")):
        for y in range(2025, 2036):
            rows.append({"panel": "a_official_KPX", "series": lab, "year": y, "value": k.loc[2025] + (tgt - k.loc[2025]) * (y - 2025) / 10, "low": None, "high": None})
    pl = I.plan.drop_duplicates("year").set_index("year")["renewable_generation_twh"].dropna()
    for y, v in pl.items():
        if 2023 <= y <= 2036:
            rows.append({"panel": "a_official_KPX", "series": "11th Basic Plan renewables (strict definition)", "year": y, "value": v, "low": None, "high": None})
    e = I.b["renewable_generation_twh"]
    for y, v in e.items():
        rows.append({"panel": "b_Ember", "series": "observed Ember renewables", "year": y, "value": v, "low": None, "high": None})
    for _, r in regs[(regs["basis"] == "Ember") & (regs["series"] == "renewable_generation")].iterrows():
        lab = f"regression counterfactual, regime from {int(r['regime_start'])}"
        for y in range(2025, 2036):
            rows.append({"panel": "b_Ember", "series": lab, "year": y, "value": e.loc[2025] + (y - 2025) * r["g_hat_twh_per_yr"],
                         "low": None, "high": None})
        rows.append({"panel": "b_Ember", "series": lab + " 95% PI (unvalidated)", "year": 2035, "value": r["counterfactual_2035"],
                     "low": r["counterfactual_pi95_low"], "high": r["counterfactual_pi95_high"]})
    for y in range(2025, 2036):
        tgt = 0.3 * float(I.b.loc[2025, "total_generation_twh"])
        rows.append({"panel": "b_Ember", "series": "required path: 30% with constant Ember generation (188.35 TWh)", "year": y,
                     "value": e.loc[2025] + (tgt - e.loc[2025]) * (y - 2025) / 10, "low": None, "high": None})
    return pd.DataFrame(rows)


def fig1(d, out):
    fig, ax = plt.subplots(1, 2, figsize=(7.4, 3.2))
    sty = {"observed": dict(color=OK["obs"], lw=1.6), "historical-trend": dict(color=OK["trend"], lw=1.2, ls="--"),
           "regression counterfactual, regime from 2013": dict(color=OK["trend"], lw=1.2, ls="--"),
           "regression counterfactual, regime from 2018": dict(color=OK["trend2"], lw=1.2, ls=":"),
           "constant": dict(color=OK["req_a"], lw=1.2), "official": dict(color=OK["req_b"], lw=1.2), "11th": dict(color=OK["plan"], lw=0, marker="o", ms=3)}
    for i, pan in enumerate(["a_official_KPX", "b_Ember"]):
        x = d[d["panel"] == pan]
        for s in x["series"].unique():
            if "PI" in s:
                continue
            z = x[(x["series"] == s) & x["low"].isna()]
            st = next((v for k, v in sty.items() if k in s), dict(color="#444444", lw=1))
            ax[i].plot(z["year"], z["value"], label=s, **st)
        for s in x["series"].unique():
            z = x[(x["series"] == s) & x["low"].notna()]
            for _, r in z.iterrows():
                ax[i].errorbar(r["year"] + 0.2, r["value"], yerr=[[r["value"] - r["low"]], [r["high"] - r["value"]]], color=OK["trend"], capsize=2, lw=0.8)
        ax[i].set_ylabel("TWh")
        ax[i].legend(frameon=False, fontsize=5.5, loc="upper left")
    ax[0].set_xlim(2017.5, 2036.6)
    ax[1].set_xlim(2000, 2036.6)
    ax[0].set_title("(a) Official/KPX basis (strict renewables)", loc="left")
    ax[1].set_title("(b) Ember basis (separate accounting)", loc="left")
    fig.tight_layout()
    return _save(fig, out, "fig1_historical_vs_required_growth")


# ---------------------------------------------------------------- Figure 2 (principal): required vs feasible deployment
def fig2_data(h3, uses, I) -> pd.DataFrame:
    sel = ["B-e1 sustained", "B-e3 peak", "B-e4 plan-implied", "C-C1 plan rates", "C-C2 hist rates", "C-C2 plan rates", "C-C3 plan rates",
           "C-C4 hist rates", "C-C4 plan rates"]
    r = h3[(h3["objective"] == "min_gw") & (h3["demand_case"] == "B_official") & h3["deployment"].isin(sel)].set_index("deployment").loc[sel]
    u = uses[(uses["objective"] == "min_gw") & (uses["demand_case"] == "B_official")]
    rows = []
    for dep, x in r.iterrows():
        named = u[u["deployment"] == dep]
        cfs = {t: x[f"{t}_added_gw"] for t in ("solar", "onshore", "offshore")}
        strong = x["named_generation_twh"] - x["weak_evidence_generation_twh"]
        rows.append({"deployment": dep, "existing_and_nonvre_twh": x["base_generation_twh"],
                     "named_strong_evidence_twh": strong, "named_weak_evidence_twh": x["weak_evidence_generation_twh"], "unnamed_additions_twh": x["unnamed_generation_twh"],
                     "re_achieved_twh": x["re_achieved_twh"], "required_constant_twh": 0.3 * float(I.kpx_total.loc[2025]), "required_official_twh": 207.45,
                     "required_stress_twh": 0.3 * float(I.demand.set_index("case").at["S_stress", "e_2035"]), "target_achieved": x["target_achieved"],
                     "solar_gw": cfs["solar"], "onshore_gw": cfs["onshore"], "offshore_gw": cfs["offshore"], "n_named_projects_used": int((named["commissioned_mw"] > 0.5).sum())})
    return pd.DataFrame(rows)


def fig2(d, out):
    fig, ax = plt.subplots(figsize=(7.4, 3.3))
    y = np.arange(len(d))
    left = np.zeros(len(d))
    for col, lab, c in (("existing_and_nonvre_twh", "existing fleet + hydro/bio (2035)", OK["exist"]),
                        ("named_strong_evidence_twh", "named projects: construction/FID evidence", OK["named_strong"]),
                        ("named_weak_evidence_twh", "named projects: weak delivery evidence", OK["named_weak"]),
                        ("unnamed_additions_twh", "unnamed additions within envelope", OK["unnamed"])):
        ax.barh(y, d[col], left=left, color=c, edgecolor="white", linewidth=0.5, label=lab)
        left += d[col].values
    for col, lab, ls in (("required_constant_twh", "30% @ constant generation", ":"), ("required_official_twh", "30% @ official 2035", "-"),
                         ("required_stress_twh", "30% @ stress", "--")):
        ax.axvline(d[col].iloc[0], color="#000000", lw=0.9, ls=ls, label=lab)
    ax.set_yticks(y, d["deployment"])
    ax.invert_yaxis()
    ax.set_xlabel("2035 renewable generation achievable, official basis (TWh)")
    ax.set_title("Required vs deliverable renewable generation in 2035 (official demand, minimum-GW pathway)", loc="left")
    ax.legend(frameon=False, fontsize=6, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=4)
    return _save(fig, out, "fig2_required_vs_feasible_deployment")


# ---------------------------------------------------------------- Figure 3 (principal): feasibility under demand x delivery
def fig3_data(fr: pd.DataFrame, I) -> pd.DataFrame:
    g = fr[fr["kind"] == "(E, m) grid"].copy()
    g["demand_marker"] = ""
    return g[["deployment", "e", "m", "s_star_twh", "target_achieved"]]


def fig3(d, out, demands=None):
    deps = list(dict.fromkeys(d["deployment"]))
    fig, ax = plt.subplots(1, len(deps), figsize=(7.4, 2.9), sharey=True)
    for i, dep in enumerate(deps):
        z = d[d["deployment"] == dep].pivot(index="m", columns="e", values="s_star_twh")
        cs = ax[i].contourf(z.columns, z.index, z.values, levels=[0, 1e-4, 10, 25, 50, 75, 100, 150], cmap="Oranges")
        ax[i].contour(z.columns, z.index, z.values, levels=[1e-4], colors="#000000", linewidths=1.0)
        for e, ls in ((593.6, ":"), (691.5, "-"), (718.4, "--")):
            ax[i].axvline(e, color="#0072B2", lw=0.8, ls=ls)
        ax[i].axhline(1.0, color="#555555", lw=0.6)
        ax[i].set_title(dep, loc="left", fontsize=7)
        ax[i].set_xlabel("2035 total generation (TWh)")
    ax[0].set_ylabel("installation-rate multiplier m (x envelope)")
    cb = fig.colorbar(cs, ax=ax, shrink=0.85)
    cb.set_ticks([0, 10, 25, 50, 75, 100, 150])
    cb.set_label("shortfall to 30% (TWh); black line = 30% met")
    return _save(fig, out, "fig3_feasibility_frontier")


# ---------------------------------------------------------------- appendix figures
def fig4_data(I, regs) -> pd.DataFrame:
    rows = [{"series": "observed KPX utilities total", "year": y, "value": v, "low": None, "high": None} for y, v in I.kpx_total.items()]
    r = regs[(regs["series"] == "total_generation") & (regs["basis"].str.startswith("KPX"))].iloc[0]
    for y in range(2025, 2036):
        rows.append({"series": "regression counterfactual (post-2012 drift)", "year": y, "value": I.kpx_total.loc[2025] + (y - 2025) * r["g_hat_twh_per_yr"],
                     "low": None, "high": None})
    rows.append({"series": "regression 95% PI (unvalidated at 10 yr)", "year": 2035, "value": r["counterfactual_2035"], "low": r["counterfactual_pi95_low"],
                 "high": r["counterfactual_pi95_high"]})
    for y, v in I.plan.drop_duplicates("year").set_index("year")["total_generation_twh"].items():
        rows.append({"series": "11th Basic Plan", "year": y, "value": v, "low": None, "high": None})
    for y, v in ((2030, 621.8), (2036, 667.3)):
        rows.append({"series": "10th Basic Plan", "year": y, "value": v, "low": None, "high": None})
    rows.append({"series": "stress scenario", "year": 2035, "value": float(I.demand.set_index("case").at["S_stress", "e_2035"]), "low": None, "high": None})
    return pd.DataFrame(rows)


def fig4(d, out):
    fig, ax = plt.subplots(figsize=(5.2, 3.0))
    for s, st in (("observed KPX utilities total", dict(color="#000000", lw=1.5)), ("regression counterfactual (post-2012 drift)", dict(color="#0072B2", ls="--")),
                  ("11th Basic Plan", dict(color="#CC79A7", marker="o", lw=0.8)), ("10th Basic Plan", dict(color="#56B4E9", marker="s", lw=0.8)),
                  ("stress scenario", dict(color="#E69F00", marker="^", lw=0))):
        z = d[(d["series"] == s)]
        ax.plot(z["year"], z["value"], label=s, **st)
    z = d[d["low"].notna()].iloc[0]
    ax.errorbar(2035.3, z["value"], yerr=[[z["value"] - z["low"]], [z["high"] - z["value"]]], color="#0072B2", capsize=2, label=z["series"])
    ax.set_ylabel("TWh")
    ax.set_title("Total generation: history, regression counterfactual and plan projections", loc="left")
    ax.legend(frameon=False, fontsize=6)
    return _save(fig, out, "fig4_total_generation_uncertainty")


def fig5_data(h3) -> pd.DataFrame:
    sel = ["A-market", "A-technical", "B-e1 sustained", "B-e3 peak", "B-e4 plan-implied", "C-C1 plan rates", "C-C2 plan rates", "C-C3 plan rates", "C-C4 plan rates"]
    r = h3[(h3["objective"] == "min_gw") & h3["deployment"].isin(sel) & h3["demand_case"].isin(["A_constant", "B_official"])]
    return r[["deployment", "demand_case", "re_achieved_twh", "shortfall_twh", "solar_added_gw", "onshore_added_gw", "offshore_added_gw", "target_achieved"]]


def fig5(d, out):
    fig, ax = plt.subplots(1, 2, figsize=(7.4, 3.0))
    for i, dc in enumerate(["A_constant", "B_official"]):
        z = d[d["demand_case"] == dc]
        y = np.arange(len(z))
        left = np.zeros(len(z))
        for t in ("solar", "onshore", "offshore"):
            ax[i].barh(y, z[f"{t}_added_gw"], left=left, color=OK[t], edgecolor="white", linewidth=0.5, label=f"{t} added GW")
            left += z[f"{t}_added_gw"].values
        ax[i].set_yticks(y, z["deployment"] if i == 0 else [""] * len(z))
        for yy, (s, okk) in enumerate(zip(z["shortfall_twh"], z["target_achieved"])):
            ax[i].text(left[yy] + 1, yy, "meets 30%" if okk else f"short {s:.0f} TWh", va="center", fontsize=6)
        ax[i].invert_yaxis()
        ax[i].set_title(f"({'ab'[i]}) {dc.replace('_', ' ')}: capacity added 2026-35 (GW)", loc="left")
    ax[0].legend(frameon=False, fontsize=6, loc="upper center", bbox_to_anchor=(1.05, -0.08), ncol=3)
    fig.tight_layout()
    return _save(fig, out, "fig5_optimisation_comparison")


def fig6_data(sens: pd.DataFrame, inv: pd.DataFrame) -> pd.DataFrame:
    t = sens.pivot_table(index="parameter", columns="side", values="delta_shortfall_twh").reset_index()
    t["kind"] = "tornado"
    t["swing"] = (t["high"] - t["low"]).abs()
    t = t.sort_values("swing", ascending=True)
    v = inv[(inv["objective"] == "min_capex") & inv["deployment"].isin(["A-market", "B-e4 plan-implied", "C-C3 plan rates"])][
        ["deployment", "demand_case", "total_capex_bn_usd2024"]].assign(kind="capex")
    return pd.concat([t, v], ignore_index=True)


def fig6(d, out):
    fig, ax = plt.subplots(1, 2, figsize=(7.4, 3.2), gridspec_kw={"width_ratios": [1.4, 1]})
    t = d[d["kind"] == "tornado"]
    y = np.arange(len(t))
    ax[0].barh(y, t["low"], color="#0072B2", label="low side")
    ax[0].barh(y, t["high"], color="#E69F00", label="high side")
    ax[0].axvline(0, color="#000000", lw=0.6)
    ax[0].set_yticks(y, t["parameter"], fontsize=6)
    ax[0].set_xlabel("change in 2035 shortfall vs base (TWh)")
    ax[0].set_title("(a) One-at-a-time sensitivity (C-C3 plan rates, official)", loc="left", fontsize=7)
    ax[0].legend(frameon=False, fontsize=6)
    v = d[d["kind"] == "capex"]
    labels = [f"{a} | {b.split('_')[0]}" for a, b in zip(v["deployment"], v["demand_case"])]
    ax[1].barh(range(len(v)), v["total_capex_bn_usd2024"], color="#999999")
    ax[1].set_yticks(range(len(v)), labels, fontsize=6)
    ax[1].set_xlabel("indicative CAPEX 2026-35 (bn 2024 USD)")
    ax[1].set_title("(b) Indicative CAPEX (min-CAPEX solutions)", loc="left", fontsize=7)
    fig.tight_layout()
    return _save(fig, out, "fig6_uncertainty_economics")


def build_all(I, T, out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    specs = [("fig1_historical_vs_required_growth", fig1_data(I, T["regs"]), fig1),
             ("fig2_required_vs_feasible_deployment", fig2_data(T["h3"], T["uses"], I), fig2),
             ("fig3_feasibility_frontier", fig3_data(T["frontier"], I), fig3),
             ("fig4_total_generation_uncertainty", fig4_data(I, T["regs"]), fig4),
             ("fig5_optimisation_comparison", fig5_data(T["h3"]), fig5),
             ("fig6_uncertainty_economics", fig6_data(T["sens"], T["inv"]), fig6)]
    paths = {}
    for name, df, fn in specs:
        csv = out / f"{name}.csv"
        df.to_csv(csv, index=False, float_format="%.6g", lineterminator="\n")
        paths[name] = fn(pd.read_csv(csv), out)
        paths[name + "_csv"] = csv
    return paths
