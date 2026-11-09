"""Observed-data figures (PNG + SVG). No interpolation: missing years are gaps.

Palette: validated reference categorical slots 1-2 (blue #2a78d6, orange #eb6834),
recessive grid, text in neutral ink, single y-axis per panel.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from . import provenance as pv  # noqa: E402
from .settings import out_path  # noqa: E402

BLUE, ORANGE = "#2a78d6", "#eb6834"
INK, INK2, GRID, SURFACE = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "text.color": INK, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False, "font.size": 9, "axes.titlesize": 10.5,
    "axes.titleweight": "bold", "legend.frameon": False, "lines.linewidth": 2, "axes.axisbelow": True, "svg.hashsalt": "korea2035",
})


def source_note(cfg: dict[str, Any], gen_only: bool = False, capacity_interim: bool = True) -> str:
    reg = out_path(cfg, "sources_register")
    e = pv.current_source(reg, cfg["sources"]["ember"]["source_id"]) or {}
    parts = [f"Source: Ember, Yearly electricity data (accessed {e.get('access_date', '')[:10]}; "
             f"version not supplied by publisher), CC-BY-4.0"]
    if not gen_only and not capacity_interim:
        i = pv.current_source(reg, cfg["sources"]["irena"]["source_id"]) or {}
        title = (i.get("dataset_title") or "IRENASTAT").removeprefix("IRENA ")
        parts.append(f"IRENA ({i.get('publication_year') or 'n.d.'}), {title} (accessed {i.get('access_date', '')[:10]})")
    return "; ".join(parts) + ". Author calculations."


def _save(cfg: dict[str, Any], fig, key: str) -> list[Path]:
    fc = cfg["study"]["figures"]
    d = cfg["root"] / fc["directory"]
    d.mkdir(parents=True, exist_ok=True)
    paths = []
    for fmt in fc["formats"]:
        p = d / f"{fc['names'][key]}.{fmt}"
        # Fixed metadata so repeated runs give identical SVG/PNG bytes.
        meta = {"Date": None} if fmt == "svg" else {"Software": None}
        fig.savefig(p, dpi=fc["dpi"], bbox_inches="tight", metadata=meta)
        paths.append(p)
    plt.close(fig)
    return paths


def _caption(fig, text: str) -> None:
    fig.text(0.01, -0.02, text, ha="left", va="top", fontsize=7, color=INK2, wrap=True)


def _coverage(s: pd.Series, years: pd.Series) -> str:
    obs = years[s.notna()]
    if obs.empty:
        return "no observations"
    n = len(obs)
    return f"observed {obs.min()}-{obs.max()}, n={n}"


def make_all(cfg: dict[str, Any], base: pd.DataFrame, windows: pd.DataFrame) -> list[Path]:
    interim = base["capacity_is_interim"].astype(str).str.lower().eq("true").any()
    y = base["year"]
    out: list[Path] = []
    cap_tag = "Ember capacity (INTERIM; IRENA pending)" if interim else "IRENA capacity"

    # 1 Total vs renewable generation
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    ax.plot(y, base["total_generation_twh"], color=BLUE, label="Total generation")
    ax.plot(y, base["renewable_generation_twh"], color=ORANGE, label="Renewable generation")
    ax.set_ylabel("TWh")
    ax.set_ylim(bottom=0)
    ax.set_title("South Korea: total vs renewable electricity generation, 2000–2025")
    ax.legend(loc="upper left")
    _caption(fig, f"Renewables = solar + wind + hydro (excl. pumped storage) + bioenergy; nuclear excluded. "
                  f"Coverage: {_coverage(base['renewable_generation_twh'], y)}. " + source_note(cfg, gen_only=True))
    out += _save(cfg, fig, "total_vs_renewable")

    # 2 Renewable share with 30% reference line
    pol = cfg["study"]["policy_reference"]
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    ax.plot(y, base["renewable_share_pct"], color=BLUE, marker="o", markersize=3.5, label="Observed renewable share")
    ax.axhline(pol["renewable_share_target_pct"], color=INK2, linestyle="--", linewidth=1.2)
    ax.text(y.min(), pol["renewable_share_target_pct"] + 0.6,
            f"{pol['renewable_share_target_pct']}% target for {pol['target_year']} (policy reference, not a projection)",
            fontsize=8, color=INK2)
    last = base.dropna(subset=["renewable_share_pct"]).iloc[-1]
    ax.annotate(f"{last['renewable_share_pct']:.1f}% ({int(last['year'])})", (last["year"], last["renewable_share_pct"]),
                textcoords="offset points", xytext=(-10, 8), ha="right", fontsize=8, color=INK)
    ax.set_ylim(0, 35)
    ax.set_ylabel("% of total generation")
    ax.set_title("South Korea: renewable share of electricity generation, 2000–2025")
    _caption(fig, f"Share = 100 × renewable generation / Ember total national generation. "
                  f"Coverage: {_coverage(base['renewable_share_pct'], y)}. " + source_note(cfg, gen_only=True))
    out += _save(cfg, fig, "renewable_share")

    # 3 Solar & wind capacity
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    ax.plot(y, base["solar_capacity_gw"], color=BLUE, label="Solar")
    ax.plot(y, base["wind_capacity_gw"], color=ORANGE, label="Wind (onshore + offshore, not split)")
    ax.set_ylabel("GW")
    ax.set_ylim(bottom=0)
    ax.set_title(f"South Korea: installed solar and wind capacity, 2000–2025\n[{cap_tag}]")
    ax.legend(loc="upper left")
    _caption(fig, f"Coverage: solar {_coverage(base['solar_capacity_gw'], y)}; wind {_coverage(base['wind_capacity_gw'], y)}. "
                  + source_note(cfg, capacity_interim=interim)
                  + (" Ember capacity used as interim substitute for IRENA (not retrievable at build time)." if interim else ""))
    out += _save(cfg, fig, "solar_wind_capacity")

    # 4 Net additions (grouped bars, observed years only)
    d = base.dropna(subset=["solar_net_additions_gw", "wind_net_additions_gw"], how="all")
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    w = 0.4
    ax.bar(d["year"] - w / 2, d["solar_net_additions_gw"], width=w - 0.04, color=BLUE, label="Solar")
    ax.bar(d["year"] + w / 2, d["wind_net_additions_gw"], width=w - 0.04, color=ORANGE, label="Wind")
    ax.axhline(0, color=INK2, linewidth=0.8)
    ax.set_ylabel("GW per year (net)")
    start = int(d["year"].min()) if len(d) else None
    ax.set_title(f"South Korea: net solar and wind capacity additions, {start}–2025\n[{cap_tag}]")
    ax.legend(loc="upper left")
    _caption(fig, f"Net additions = P(t) − P(t−1); not gross builds. Series begins {start} because a verified "
                  f"prior-year capacity is unavailable for 2000. " + source_note(cfg, capacity_interim=interim))
    out += _save(cfg, fig, "net_additions")

    # 5 Window comparison (small multiples, one axis each)
    specs = [("renewable_share_pct__average_annual_change", "Renewable share\n(pp/yr)"),
             ("renewable_generation_twh__average_annual_change", "Renewable generation\n(TWh/yr)"),
             ("solar_net_additions_gw__mean_annual", "Solar net additions\n(GW/yr)"),
             ("wind_net_additions_gw__mean_annual", "Wind net additions\n(GW/yr)")]
    order = list(cfg["study"]["historical_analysis"]["analysis_windows"].keys())
    fig, axes = plt.subplots(1, 4, figsize=(9.6, 3.4))
    for ax, (metric, label) in zip(axes, specs):
        sub = windows[windows["metric"] == metric].set_index("window").reindex(order)
        names = [f"{int(r.window_start)}–{int(r.window_end)}\n(n={int(r.n_observations)})" for r in sub.itertuples()]
        ax.bar(range(len(sub)), sub["value"], color=BLUE, width=0.6)
        for i, v in enumerate(sub["value"]):
            if pd.notna(v):
                ax.text(i, v, f"{v:.2f}", ha="center", va="bottom", fontsize=7.5, color=INK)
        ax.set_xticks(range(len(sub)), names, fontsize=7)
        ax.set_title(label, fontsize=9)
        ax.grid(axis="x", visible=False)
    fig.suptitle("Historical comparison across windows (observed years only)", fontweight="bold", fontsize=10.5)
    fig.tight_layout()
    _caption(fig, "pp/yr and TWh/yr = endpoint change ÷ years elapsed; GW/yr = mean of observed annual net additions; "
                  "n = observed years. " + source_note(cfg, capacity_interim=interim))
    out += _save(cfg, fig, "window_comparison")
    return out
