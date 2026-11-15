"""Figure 3 (Phase 5): scenario-based uncertainty bands, drawn ONLY from uncertainty_band_data.csv."""
from __future__ import annotations

import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

SURF, INK, INK2, MUTED, GRID, AXIS = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
BLUE, ORANGE = "#2a78d6", "#eb6834"                      # validated categorical slots 1-2 (dataviz validator: all PASS)
LAST_PLOTTED = None
SHORT = {"T0": "Central (accelerated, m* = 1.30)", "D1": "Offshore +1 yr", "D2": "Offshore +2 yr", "D3": "All technologies +1 yr",
         "D5": "Only verified 5.0 GW new offshore", "C-solar": "Solar CF −10%", "C-onshore": "Onshore CF −10%", "C-offshore": "Offshore CF −10%",
         "C-wind": "Wind CF −10%", "C-all": "All VRE CF −10%", "C+all": "All VRE CF +10%", "C-hist": "CF at documented low", "C+hist": "CF at documented high",
         "E-5": "Total generation −5%", "E+5": "Total generation +5%", "E-bp10": "Generation: 10th Plan (659.7 TWh)", "E-stress": "Generation: stress (718.4 TWh)",
         "S-A": "A  Favourable", "S-B": "B  Central", "S-C": "C  Adverse technological", "S-D": "D  Adverse economic", "S-E": "E  Combined adverse"}
COMPACT_SINGLE = ["D1", "D2", "D3", "C-wind", "C-all", "C+all", "E-5", "E+5"]
NOTE = ("Scenario-based sensitivity to selected assumptions — not a forecast, confidence interval or probability range; "
        "scenarios are not equally likely.")
SRC = ("Sources: annual capacity-expansion LP (unchanged); IRENA (2026) installed costs; Korean offshore median (project register); "
       "KPX EPSIS; 11th Basic Plan. Generation capital only (no grid, storage or O&M).")


def _style(ax):
    ax.set_facecolor(SURF)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.tick_params(colors=INK2, labelsize=8, length=0)
    ax.xaxis.grid(True, color=GRID, lw=0.6)
    ax.set_axisbelow(True)


def panel_a(ax, d: pd.DataFrame, ids: list[str], plotted: list):
    rows = [i for i in ["S-A", "S-B", "S-C", "S-D", "S-E"]] + ids
    y = list(range(len(rows)))[::-1]
    for yy, i in zip(y, rows):
        r = d[d.scenario_id == i].iloc[0]
        integrated = i.startswith("S-")
        col = ORANGE if integrated else BLUE
        ax.plot([30, r.value], [yy, yy], color=GRID, lw=1.2, zorder=1)
        ax.scatter(r.value, yy, s=42, color=col, edgecolor=SURF, linewidth=1.5, zorder=3, marker="D" if integrated else "o")
        ax.text(r.value + (0.25 if r.value >= 30 else -0.25), yy, f"{r.value:.1f}", va="center", ha="left" if r.value >= 30 else "right", fontsize=7.5, color=INK2)
        plotted.append((i, "A", r.value))
    ax.axvline(30, color=INK, lw=1.1, ls=(0, (4, 3)), zorder=2)
    ax.text(30.2, max(y) + 0.9, "30% target", ha="left", va="bottom", fontsize=8, color=INK)
    ax.axhline(len(ids) - 0.5, color=AXIS, lw=0.6)
    ax.set_yticks(y, [SHORT[i] for i in rows], fontsize=8, color=INK)
    ax.set_xlabel("Renewable share of total generation, 2035 (%)", fontsize=8.5, color=INK2)
    lo, hi = min(p[2] for p in plotted if p[1] == "A"), max(p[2] for p in plotted if p[1] == "A")
    ax.set_xlim(min(22.5, lo - 1.5), max(35.5, hi + 1.5))
    ax.set_ylim(-0.7, max(y) + 1.6)
    h = [Line2D([], [], ls="", marker="D", ms=6, color=ORANGE, label="Integrated scenario (A–E)"),
         Line2D([], [], ls="", marker="o", ms=6, color=BLUE, label="Single-factor sensitivity"),
         Line2D([], [], ls=(0, (4, 3)), color=INK, lw=1.1, label="30% target")]
    ax.legend(handles=h, loc="upper center", bbox_to_anchor=(0.5, -0.11), ncol=3, fontsize=7.5, frameon=False, labelcolor=INK2)
    _style(ax)


def panel_b(ax, d: pd.DataFrame, plotted: list, with_costs: bool = False):
    ids = ["S-A", "S-B", "S-C", "S-D", "S-E"]
    base = d[(d.panel == "B") & (d.series == "accelerated-deployment increment")].set_index("scenario_id").value
    prem = d[(d.panel == "B") & (d.series == "restoration premium")].set_index("scenario_id").value
    rows = ids + (list(d[d.panel == "B-cost"].scenario_id) if with_costs else [])
    y = list(range(len(rows)))[::-1]
    for yy, i in zip(y, rows):
        if i in ids:
            b, p = base[i], prem[i]
            ax.barh(yy, b, height=0.55, color=BLUE, edgecolor=SURF, linewidth=1.5)
            if p > 0:
                ax.barh(yy, p, left=b, height=0.55, color=ORANGE, edgecolor=SURF, linewidth=1.5, hatch="////")
            ax.text(b + p + 0.8, yy, f"{b:.1f}" + (f" + {p:.1f} = {b + p:.1f}" if p > 0 else ""), va="center", fontsize=7.5, color=INK2)
            plotted += [(i, "B-base", b), (i, "B-prem", p)]
        else:
            v = d[(d.panel == "B-cost") & (d.scenario_id == i)].value.iloc[0]
            ax.barh(yy, v, height=0.55, color=AXIS, edgecolor=SURF, linewidth=1.5)
            ax.text(v + 0.8, yy, f"{v:.1f}", va="center", fontsize=7.5, color=INK2)
            plotted.append((i, "B-cost", v))
    labels = [SHORT.get(i, i) for i in rows]
    ax.set_yticks(y, labels, fontsize=8, color=INK)
    if with_costs:
        ax.axhline(len(rows) - len(ids) - 0.5, color=AXIS, lw=0.6)
    ax.set_xlabel("Additional generation CAPEX vs government plan (USD bn, 2025 prices)", fontsize=8.5, color=INK2)
    h = [Patch(facecolor=BLUE, label="Acceleration increment (plan → 30%)"),
         Patch(facecolor=ORANGE, hatch="////", edgecolor=SURF, label="Restoration premium")]
    if with_costs:
        h.append(Patch(facecolor=AXIS, label="Cost sensitivity only (no restoration)"))
    ax.legend(handles=h, loc="upper center", bbox_to_anchor=(0.5, -0.11), ncol=2 if not with_costs else 2, fontsize=7.5, frameon=False, labelcolor=INK2)
    xmax = max(base.max() + prem.max(), 0) * 1.35
    ax.set_xlim(0, xmax)
    _style(ax)


def make_figures(out: Path):
    global LAST_PLOTTED
    d = pd.read_csv(out / "uncertainty_band_data.csv")
    meta = {"pdf": {"CreationDate": None, "Producer": None, "Creator": None}, "png": {"Software": None}}
    plt.rcParams.update({"font.family": "DejaVu Sans", "hatch.color": SURF, "hatch.linewidth": 0.8})
    # compact two-panel essay figure
    fig, (a, b) = plt.subplots(1, 2, figsize=(12.0, 5.0), gridspec_kw={"width_ratios": [1.05, 1]}, facecolor=SURF)
    junk = []
    panel_a(a, d[d.panel == "A"], COMPACT_SINGLE, junk)
    panel_b(b, d, junk)
    a.set_title("A. Renewable share, 2035", loc="left", fontsize=10, color=INK, fontweight="bold")
    b.set_title("B. Additional generation investment", loc="left", fontsize=10, color=INK, fontweight="bold")
    fig.text(0.01, 0.035, NOTE, fontsize=7.3, color=INK2)
    fig.text(0.01, 0.01, SRC, fontsize=7.0, color=MUTED)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    for ext in ("png", "pdf"):
        fig.savefig(out / f"figure3_integrated_uncertainty.{ext}", dpi=300, facecolor=SURF, metadata=meta[ext])
    plt.close(fig)
    # full appendix versions (all values)
    plotted = []
    fig, a = plt.subplots(figsize=(8, 7.6), facecolor=SURF)
    panel_a(a, d[d.panel == "A"], [i for i in d[(d.panel == "A") & ~d.scenario_id.str.startswith("S-")].scenario_id], plotted)
    a.set_title("Figure 3A. Renewable share in 2035 under scenario assumptions", loc="left", fontsize=10, color=INK, fontweight="bold")
    fig.text(0.01, 0.006, textwrap.fill(NOTE + " " + SRC, 140), fontsize=6.6, color=INK2)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(out / "figure3a_renewable_share.png", dpi=300, facecolor=SURF, metadata=meta["png"])
    plt.close(fig)
    fig, b = plt.subplots(figsize=(8, 5.2), facecolor=SURF)
    panel_b(b, d, plotted, with_costs=True)
    b.set_title("Figure 3B. Additional generation CAPEX vs government plan", loc="left", fontsize=10, color=INK, fontweight="bold")
    fig.text(0.01, 0.006, textwrap.fill(NOTE + " " + SRC, 140), fontsize=6.6, color=INK2)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(out / "figure3b_investment.png", dpi=300, facecolor=SURF, metadata=meta["png"])
    plt.close(fig)
    # map plotted values back onto CSV row order
    key = {}
    for i, p, v in plotted:
        key[(i, p)] = v
    vals = []
    for r in d.itertuples():
        if r.panel == "A":
            vals.append(key[(r.scenario_id, "A")])
        elif r.panel == "B":
            vals.append(key[(r.scenario_id, "B-base" if r.series.startswith("accelerated") else "B-prem")])
        else:
            vals.append(key[(r.scenario_id, "B-cost")])
    LAST_PLOTTED = pd.Series(vals, name="value")
