"""B6: essay figures. Each figure's data are written to CSV first and the figure is drawn FROM that CSV, so the
plotted values are reproducible from the exported data. Vector PDF with fixed metadata (deterministic)."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

# Okabe-Ito categorical palette (colour-vision-deficiency safe), fixed order by technology
C = {"solar": "#E69F00", "wind": "#0072B2", "hydro": "#56B4E9", "bioenergy": "#009E73", "other_renewables": "#999999",
     "onshore_wind": "#0072B2", "offshore_wind": "#CC79A7", "M2": "#D55E00", "M4": "#0072B2", "hist": "#000000"}
plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": "#dddddd", "grid.linewidth": 0.5, "pdf.fonttype": 42, "svg.hashsalt": "korea2035"})
META = {"CreationDate": None, "Creator": "korea2035 phase3b", "Producer": None}


def _save(fig, out: Path, name: str):
    p = out / f"{name}.pdf"
    fig.savefig(p, metadata=META, bbox_inches="tight")
    plt.close(fig)
    return p


def fig1_data(dec: pd.DataFrame) -> pd.DataFrame:
    a = dec[dec["row_type"] == "annual"]
    return a[["year", "solar_twh", "wind_twh", "hydro_twh", "bioenergy_twh", "other_renewables_twh", "renewable_generation_twh",
              "total_generation_twh", "renewable_share_pct"]].reset_index(drop=True)


def fig1(d: pd.DataFrame, out: Path):
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.8))
    techs = ["solar", "wind", "hydro", "bioenergy", "other_renewables"]
    ax[0].stackplot(d["year"], *[d[f"{t}_twh"] for t in techs], labels=[t.replace("_", " ") for t in techs],
                    colors=[C[t] for t in techs], edgecolor="white", linewidth=0.5)
    ax[0].set_title("(a) Renewable generation by source (TWh)", loc="left")
    ax[0].legend(frameon=False, fontsize=7, loc="upper left")
    ax[1].plot(d["year"], d["renewable_share_pct"], color=C["hist"], lw=1.5)
    ax[1].set_title("(b) Renewable share of total generation (%)", loc="left")
    for a_ in ax:
        a_.set_xlim(2000, 2025)
    return _save(fig, out, "fig1_renewable_generation_share")


def fig2_data(cap: pd.DataFrame) -> pd.DataFrame:
    return cap[["year", "solar_capacity_gw", "solar_net_additions_gw", "solar_additions_3yr_mean_gw", "solar_additions_5yr_mean_gw",
                "onshore_wind_capacity_gw", "offshore_wind_capacity_gw", "wind_net_additions_gw", "wind_additions_3yr_mean_gw",
                "wind_additions_5yr_mean_gw"]].reset_index(drop=True)


def fig2(d: pd.DataFrame, out: Path):
    fig, ax = plt.subplots(2, 2, figsize=(7.2, 4.8))
    ax[0, 0].plot(d["year"], d["solar_capacity_gw"], color=C["solar"], lw=1.5)
    ax[0, 0].set_title("(a) Solar installed capacity (GW, end of year)", loc="left")
    ax[0, 1].bar(d["year"], d["solar_net_additions_gw"], color=C["solar"], edgecolor="white", linewidth=0.5, label="annual net additions")
    ax[0, 1].plot(d["year"], d["solar_additions_3yr_mean_gw"], color="#000000", lw=1, label="3-year mean")
    ax[0, 1].plot(d["year"], d["solar_additions_5yr_mean_gw"], color="#000000", lw=1, ls="--", label="5-year mean")
    ax[0, 1].set_title("(b) Solar net additions (GW/yr)", loc="left")
    ax[0, 1].legend(frameon=False, fontsize=7)
    ax[1, 0].plot(d["year"], d["onshore_wind_capacity_gw"], color=C["onshore_wind"], lw=1.5, label="onshore")
    ax[1, 0].plot(d["year"], d["offshore_wind_capacity_gw"], color=C["offshore_wind"], lw=1.5, label="offshore")
    ax[1, 0].set_title("(c) Wind installed capacity (GW, end of year)", loc="left")
    ax[1, 0].legend(frameon=False, fontsize=7)
    ax[1, 1].bar(d["year"], d["wind_net_additions_gw"], color=C["wind"], edgecolor="white", linewidth=0.5, label="annual net additions")
    ax[1, 1].plot(d["year"], d["wind_additions_3yr_mean_gw"], color="#000000", lw=1, label="3-year mean")
    ax[1, 1].plot(d["year"], d["wind_additions_5yr_mean_gw"], color="#000000", lw=1, ls="--", label="5-year mean")
    ax[1, 1].set_title("(d) Wind net additions (GW/yr)", loc="left")
    ax[1, 1].legend(frameon=False, fontsize=7)
    for a_ in ax.flat:
        a_.set_xlim(2000, 2025.8)
    fig.tight_layout()
    return _save(fig, out, "fig2_capacity_deployment")


def fig3_data(dec: pd.DataFrame, cf: pd.DataFrame, cases: pd.DataFrame) -> pd.DataFrame:
    a = dec[dec["row_type"] == "annual"]
    rows = [{"kind": "observed", "series": s, "model": "", "year": y, "value": v, "low95": None, "high95": None}
            for s, col in (("renewable_generation_twh", "renewable_generation_twh"), ("total_generation_twh", "total_generation_twh"))
            for y, v in zip(a["year"], a[col])]
    for _, r in cf[cf["model"].isin(["M2", "M4"])].iterrows():
        rows.append({"kind": "historical-trend counterfactual", "series": r["series"], "model": r["model"], "year": r["year"],
                     "value": r["point_twh"], "low95": r["pi95_low"], "high95": r["pi95_high"]})
    for _, c in cases[cases["case"].isin(["P-plan", "E-plan"])].iterrows():
        rows.append({"kind": f"30% target ({c['case']})", "series": "renewable_generation_twh", "model": "", "year": 2035,
                     "value": c["re_target_2035_twh"], "low95": None, "high95": None})
        rows.append({"kind": f"2035 denominator ({c['case']})", "series": "total_generation_twh", "model": "", "year": 2035,
                     "value": c["d_2035"], "low95": None, "high95": None})
    return pd.DataFrame(rows)


def fig3(d: pd.DataFrame, out: Path):
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.0))
    for i, s in enumerate(["renewable_generation_twh", "total_generation_twh"]):
        o = d[(d["kind"] == "observed") & (d["series"] == s)]
        ax[i].plot(o["year"], o["value"], color=C["hist"], lw=1.5, label="observed (Ember)")
        for m, lab in (("M2", "post-2012 drift (M2)"), ("M4", "damped-trend ETS (M4)")):
            x = d[(d["kind"] == "historical-trend counterfactual") & (d["series"] == s) & (d["model"] == m)]
            ax[i].plot(x["year"], x["value"], color=C[m], lw=1.2, label=lab)
            ax[i].fill_between(x["year"], x["low95"].astype(float), x["high95"].astype(float), color=C[m], alpha=0.15, linewidth=0)
        for k, mk in (("P-plan", "o"), ("E-plan", "s")):
            t = d[(d["kind"].str.contains(k)) & (d["series"] == s)]
            if len(t):
                ax[i].scatter(t["year"], t["value"], marker=mk, color="#000000", s=18, zorder=5,
                              label=("30% target, " if i == 0 else "2035 denominator, ") + k)
        ax[i].set_xlim(2000, 2036)
        ax[i].legend(frameon=False, fontsize=6, loc="upper left")
    ax[0].set_title("(a) Renewable generation (TWh)", loc="left")
    ax[1].set_title("(b) Total generation (TWh)", loc="left")
    fig.tight_layout()
    return _save(fig, out, "fig3_counterfactuals_target")


def fig4_data(sub: pd.DataFrame) -> pd.DataFrame:
    s = sub[sub["period"].str.match(r"^(2000-2011|2012-2016|2017-2025) ")]
    cols = ["contribution_solar_twh", "contribution_wind_twh", "contribution_hydro_twh", "contribution_bioenergy_twh",
            "contribution_other_renewables_twh"]
    return s[["period"] + cols + ["d_renewable_twh"]].reset_index(drop=True)


def fig4(d: pd.DataFrame, out: Path):
    fig, ax = plt.subplots(figsize=(4.6, 3.0))
    bottom_pos = [0.0] * len(d)
    bottom_neg = [0.0] * len(d)
    for t in ("solar", "wind", "hydro", "bioenergy", "other_renewables"):
        v = d[f"contribution_{t}_twh"].tolist()
        b = [bp if x >= 0 else bn for x, bp, bn in zip(v, bottom_pos, bottom_neg)]
        ax.bar(range(len(d)), v, bottom=b, color=C[t], edgecolor="white", linewidth=0.5, label=t.replace("_", " "))
        bottom_pos = [bp + max(x, 0) for x, bp in zip(v, bottom_pos)]
        bottom_neg = [bn + min(x, 0) for x, bn in zip(v, bottom_neg)]
    ax.set_xticks(range(len(d)), [p.split(" (")[0] for p in d["period"]])
    ax.set_title("Change in renewable generation by source (TWh)", loc="left")
    ax.legend(frameon=False, fontsize=7)
    return _save(fig, out, "fig4_growth_contributions")


def fig5_data(acc: pd.DataFrame, bm: pd.DataFrame) -> pd.DataFrame:
    a = acc[(acc["cf_case"] == "central") & acc["case"].isin(["P-plan", "E-plan"])]
    rows = []
    for _, r in a.iterrows():
        rows.append({"kind": "required", "case": r["case"], "mix": r["mix"], "technology": "solar", "gw_per_yr": r["annual_additions_solar_gw"]})
        rows.append({"kind": "required", "case": r["case"], "mix": r["mix"], "technology": "wind", "gw_per_yr": r["annual_additions_wind_gw"]})
    b = bm[bm["window"] == "2018-2025"].set_index("technology")
    for t in ("solar", "wind"):
        for k, lab in (("median_gw_per_yr", "historical median 2018-2025"), ("max_sustained_5yr_gw_per_yr", "max 5-yr sustained"),
                       ("peak_gw_per_yr", "historical peak")):
            rows.append({"kind": "benchmark", "case": "", "mix": lab, "technology": t, "gw_per_yr": float(b.at[t, k])})
    return pd.DataFrame(rows)


def fig5(d: pd.DataFrame, out: Path):
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.9), sharey=True)
    req = d[(d["kind"] == "required") & (d["case"] == "P-plan")]
    mixes = list(dict.fromkeys(req["mix"]))
    short = {m: m.split(" (")[0] for m in mixes}
    handles = []
    for i, t in enumerate(["solar", "wind"]):
        r = req[req["technology"] == t].set_index("mix").loc[mixes]
        ax[i].barh(range(len(r)), r["gw_per_yr"], color=C[t], edgecolor="white", linewidth=0.5)
        for (_, bmk), ls in zip(d[(d["kind"] == "benchmark") & (d["technology"] == t)].iterrows(), [":", "--", "-"]):
            h = ax[i].axvline(bmk["gw_per_yr"], color="#000000", lw=0.8, ls=ls, label=bmk["mix"])
            if i == 0:
                handles.append(h)
        ax[i].set_title(f"({'ab'[i]}) {t.capitalize()} additions required (GW/yr)", loc="left")
        ax[i].set_xlabel("GW per year, 2026-2035")
    ax[0].set_yticks(range(len(mixes)), [short[m] for m in mixes])
    fig.legend(handles=handles, labels=[h.get_label() + " (2018-2025)" if "median" not in h.get_label() else h.get_label() for h in handles],
               frameon=False, fontsize=7, loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.06))
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    return _save(fig, out, "fig5_required_acceleration")


def build_all(dec, sub, cap, cf, cases, acc, bm, out: Path) -> dict[str, Path]:
    out.mkdir(parents=True, exist_ok=True)
    specs = [("fig1_renewable_generation_share", fig1_data(dec), fig1), ("fig2_capacity_deployment", fig2_data(cap), fig2),
             ("fig3_counterfactuals_target", fig3_data(dec, cf, cases), fig3), ("fig4_growth_contributions", fig4_data(sub), fig4),
             ("fig5_required_acceleration", fig5_data(acc, bm), fig5)]
    paths = {}
    for name, df, fn in specs:
        csv = out / f"{name}.csv"
        df.to_csv(csv, index=False, float_format="%.6g", lineterminator="\n")
        paths[name] = fn(pd.read_csv(csv), out)  # drawn from the exported CSV
        paths[name + "_csv"] = csv
    return paths
