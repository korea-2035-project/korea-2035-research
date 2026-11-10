"""Section 3.1 chart data: can South Korea's recent renewable-share growth reach 30% by 2035?

Deterministic and read-only on its inputs. No modelling: arithmetic on archived, verified data only.
  - Historical share: Ember yearly release (archived raw file), 'Share of generation (%)', source 'Renewables'.
  - Government 2035 plan share: 11th Basic Plan 재생에너지 179.9 / 691.5 TWh (KEEI compilation of MOTIE 2025).
  - Government 2030 plan share (optional milestone): 120.9 / 642.6 TWh (plan reference PDF, p.6).
  - NDC 2035 target: 'at least 30%' (2035 NDC, UNFCCC, p.2; archived PDF).
Writes results/section3_1_historical_trend/{renewable_share_2000_2035.csv, growth_calculations.csv,
sources.md, design_agent_handoff.md}.
"""
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results/section3_1_historical_trend"
EMBER_RAW = REPO / "data/raw/ember/release_generation_yearly_global__08932763076f.csv"
EMBER_SHA = "08932763076fa781634371dd1b75d8156f76592710c7e984836ed56a663d5688"
BASELINE = REPO / "data/processed/korea_historical_baseline_2000_2025.csv"
KEEI = REPO / "data/phase3b/evidence/evidence_phase3b.csv"
BP_2030 = REPO / "data/processed/phase2/2026-11-2b/phase3_inputs/generation_inputs/demand_scenarios.csv"
KPX_GROWTH = REPO / "results/phase3_integrated_assessment/historical_vs_required_growth.csv"
NDC_PDF = REPO / "data/section3_1/evidence/raw/korea_2035_ndc_unfccc_2025-12.pdf"
NDC_SHA = "f5f90ef5ff7050f33a821c614866bc326f7630c614ebdbe791feb00a1b6617ef"

TARGET, BASE_Y, START_Y, END_Y = 30.0, 2025, 2020, 2035


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def ember_share():
    assert sha(EMBER_RAW) == EMBER_SHA, "Ember raw file changed"
    r = pd.read_csv(EMBER_RAW, low_memory=False, usecols=["ISO 3 code", "Year", "Electricity source", "Share of generation (%)"])
    s = r[(r["ISO 3 code"] == "KOR") & (r["Electricity source"] == "Renewables") & r["Year"].between(2000, 2025)]
    s = s.set_index("Year")["Share of generation (%)"].astype(float).sort_index()
    assert list(s.index) == list(range(2000, 2026)) and s.notna().all()
    b = pd.read_csv(BASELINE).set_index("year")["renewable_share_pct"]
    assert (s - b.loc[2000:2025]).abs().max() < 1e-3, "Ember raw vs processed baseline mismatch"
    return s


def plan_values():
    k = pd.read_csv(KEEI).set_index("evidence_id")["value"]
    d = pd.read_csv(BP_2030)
    g = lambda ser, y: float(d[(d["series"] == ser) & (d["year"] == y)]["value"].iloc[0])
    p2035 = 100 * k["P3B-KEEI-R2035"] / k["P3B-KEEI-G2035"]
    p2030 = 100 * g("11th_basic_plan_renewable_generation_twh", 2030) / g("11th_basic_plan_total_generation_twh", 2030)
    return p2035, p2030, float(k["P3B-KEEI-R2035"]), float(k["P3B-KEEI-G2035"])


def kpx_share_2025():
    h = pd.read_csv(KPX_GROWTH).set_index("case")
    return float(h.at["official | A_constant", "share_2025_pct"])


def build():
    s = ember_share()
    assert sha(NDC_PDF) == NDC_SHA, "NDC PDF changed"
    p2035, p2030, r2035, g2035 = plan_values()
    kpx25 = kpx_share_2025()

    s20, s24, s25 = s[START_Y], s[2024], s[BASE_Y]
    changes = s.diff().loc[2021:2025]
    rate = changes.mean()                                   # = (s25 - s20) / 5
    proj35 = s25 + rate * (END_Y - BASE_Y)
    req = (TARGET - s25) / (END_Y - BASE_Y)
    accel = req / rate
    gap35 = TARGET - proj35
    # sensitivities (non-headline)
    ols = np.polyfit(np.arange(START_Y, BASE_Y + 1), s.loc[START_Y:BASE_Y].values, 1)[0]
    excl25 = (s24 - s20) / 4
    longrun = (s25 - s[2000]) / 25
    req_kpx = (TARGET - kpx25) / (END_Y - BASE_Y)

    # ---- chart-ready wide table
    rows = []
    for y in range(2000, END_Y + 1):
        act = s.get(y, np.nan)
        ext = s25 + rate * (y - BASE_Y) if y >= BASE_Y else np.nan
        rq = s25 + req * (y - BASE_Y) if y >= BASE_Y else np.nan
        plan35 = p2035 if y == 2035 else np.nan
        ndc = TARGET if y == 2035 else np.nan
        plan30 = p2030 if y == 2030 else np.nan
        cat, src, note = [], [], []
        if y <= BASE_Y:
            cat.append("actual (Ember)"); src.append("ember_yearly_electricity")
        if y >= BASE_Y:
            cat += ["extrapolated (2020-25 mean annual change)", "illustrative required pathway to 30%"]
        if y == BASE_Y:
            note.append("2025 actual is the common anchor of both projection lines; 2025 Ember value is the latest year and may be revised")
        if y == 2030:
            cat.append("government projection (optional 2030 milestone)"); src.append("motie_11th_bp_reference_pdf")
            note.append("optional: 11th Basic Plan 2030 renewables 120.9 / 642.6 TWh (plan basis, not Ember)")
        if y == 2035:
            cat += ["government projection (11th Basic Plan)", "government target (2035 NDC, at least 30%)"]
            src += ["keei_wemi_26_9_20260518", "kor_ndc_2035_unfccc"]
            note.append(f"plan: 재생에너지 {r2035:g} / {g2035:g} TWh; NDC: 'at least 30% by 2035'; both on government (KPX-type) basis, not Ember")
        rows.append(dict(year=y, actual_share_pct=act, historical_extrapolation_pct=ext, required_pathway_pct=rq,
                         government_plan_2035_pct=plan35, ndc_target_2035_pct=ndc, government_plan_2030_optional_pct=plan30,
                         data_category="; ".join(cat), source_id="; ".join(src), note="; ".join(note)))
    t = pd.DataFrame(rows)
    num = [c for c in t.columns if c.endswith("_pct")]
    t[num] = t[num].round(3)

    # ---- calculations
    C = []
    add = lambda m, v, u, f, i, n, role="headline": C.append(dict(role=role, metric=m, value=round(float(v), 4) if not isinstance(v, str) else v,
                                                                   unit=u, formula=f, inputs=i, note=n))
    add("share_2020", s20, "%", "Ember published value", "Ember KOR Renewables 2020", "Ember basis (all producers, incl. hydro and bioenergy)")
    add("share_2025", s25, "%", "Ember published value", "Ember KOR Renewables 2025", "latest Ember year; may be revised")
    for y, v in changes.items():
        add(f"annual_change_{y}", v, "pp", f"share_{y} - share_{y - 1}", "Ember", "actual annual change")
    add("recent_mean_annual_change_2020_2025", rate, "pp/yr", "mean of the five annual changes 2021-2025 = (share_2025 - share_2020) / 5",
        f"{s25:.3f}, {s20:.3f}", "MAIN extrapolation rate")
    add("extrapolated_share_2035", proj35, "%", "share_2025 + 10 x recent_mean_annual_change", f"{s25:.3f}, {rate:.4f}",
        "historical-trend extrapolation, not a forecast")
    add("check_approximately_17pct_in_2035", "yes" if abs(proj35 - 17) < 1 else "no", "-", "|extrapolated_share_2035 - 17| < 1 pp",
        f"{proj35:.2f}", f"calculated value {proj35:.2f}%; reported as calculated, not forced")
    add("required_annual_increase_to_30pct", req, "pp/yr", "(30 - share_2025) / 10", f"{s25:.3f}", "linear illustrative pathway; Ember-based comparison against the 30% target")
    add("acceleration_factor", accel, "x", "required_annual_increase / recent_mean_annual_change", f"{req:.4f}, {rate:.4f}",
        "Ember-based comparison against the 30% target; not an official forecast")
    add("gap_to_30pct_in_2035", gap35, "pp", "30 - extrapolated_share_2035", f"{proj35:.4f}", "distance from the NDC target if recent growth continues")
    add("gap_to_plan_26pct_in_2035", p2035 - proj35, "pp", "plan_2035 - extrapolated_share_2035", f"{p2035:.3f}, {proj35:.4f}",
        "indicative only: plan figure is on the government basis, extrapolation on Ember basis")
    add("government_plan_share_2035", p2035, "%", f"{r2035:g} / {g2035:g} TWh", "KEEI WEMI 26-9 p.8 (MOTIE 2025)", "11th Basic Plan 재생에너지 only; government basis")
    add("government_plan_share_2030_optional", p2030, "%", "120.9 / 642.6 TWh", "11th Basic Plan reference PDF p.6", "optional milestone; government basis")
    add("ndc_target_2035", TARGET, "%", "stated target ('at least 30%')", "2035 NDC p.2", "minimum; basis not defined in the NDC (its 2024 value ~9% matches the government basis)")
    S = "sensitivity"
    add("ols_slope_2020_2025", ols, "pp/yr", "least-squares slope of share on year, 2020-2025", "Ember 2020-2025", "alternative rate estimator", S)
    add("ols_extrapolated_share_2035", s25 + 10 * ols, "%", "share_2025 + 10 x ols_slope", "", "alternative", S)
    add("mean_annual_change_2020_2024_excl_flat_2025", excl25, "pp/yr", "(share_2024 - share_2020) / 4", f"{s24:.3f}, {s20:.3f}",
        "shows the effect of the flat 2025 result", S)
    add("excl2025_extrapolated_share_2035", s25 + 10 * excl25, "%", "share_2025 + 10 x rate_2020_2024", "", "from the 2025 actual anchor", S)
    add("excl2025_acceleration_factor", req / excl25, "x", "required / rate_2020_2024", "", "still more than double", S)
    add("long_run_mean_annual_change_2000_2025", longrun, "pp/yr", "(share_2025 - share_2000) / 25", "", "context: long-run pace", S)
    add("kpx_basis_share_2025", kpx25, "%", "KPX strict renewables / KPX utilities total, 2025", "results/phase3_integrated_assessment/historical_vs_required_growth.csv",
        "government-type basis (57.29 / 593.57 TWh)", S)
    add("kpx_basis_required_annual_increase", req_kpx, "pp/yr", "(30 - kpx_basis_share_2025) / 10", f"{kpx25:.3f}",
        "required rate if the start point uses the government-type basis", S)
    c = pd.DataFrame(C)

    V = dict(s20=s20, s24=s24, s25=s25, rate=rate, proj35=proj35, req=req, accel=accel, gap35=gap35, p2035=p2035, p2030=p2030,
             ols=ols, excl25=excl25, longrun=longrun, kpx25=kpx25, req_kpx=req_kpx, r2035=r2035, g2035=g2035,
             d2025=changes[2025], d2020=s[2020] - s[2019], d2020_is_max=bool((s.diff().loc[2001:2025]).idxmax() == 2020))
    assert max(rate, ols, excl25) < req / 2, "'below half the required rate' claim no longer holds"
    assert V['d2020_is_max']
    return t, c, V


def sources_md(V):
    return f"""# Sources, definitions and limitations: Section 3.1 data

_Generated by `scripts/build_section3_1_data.py`. All values come from archived files in this repository. No
values are estimated or filled in._

## Sources

| Item | Source | Locator | Retrieved | Archive / sha256 |
|---|---|---|---|---|
| Renewable share of electricity generation, 2000–2025 (actual) | Ember, *Yearly electricity data* (global release), CC-BY-4.0. https://ember-energy.org/data/yearly-electricity-data/ (file: https://files.ember-energy.org/public-downloads/generation/outputs/release_generation_yearly_global.csv) | ISO3 = KOR, source = "Renewables", column "Share of generation (%)" | 2026-11-09 (file last modified 2026-11-03) | `data/raw/ember/release_generation_yearly_global__08932763076f.csv`, `08932763…5688` |
| 11th Basic Plan renewables share, 2035 ({V['p2035']:.2f}%) | KEEI, *World Energy Market Insight* 26-9 (2026-05-18), table compiled from MOTIE (2025) 11th Basic Plan data. https://www.keei.re.kr/pdfOpen.es?bid=0014&list_no=127445&seq=1 | p.8 table: 2035 total {V['g2035']:g} TWh; 재생에너지 {V['r2035']:g} TWh | 2026-11-10 | `data/phase3b/evidence/raw/keei_wemi_26_9_20260518/`, `81f44496…326d` |
| 11th Basic Plan renewables share, 2030 ({V['p2030']:.2f}%; optional) | MOTIE, (참고자료) 제11차 전력수급기본계획 확정, 2025-02-21 (motir.go.kr) | reference PDF p.6 table: 2030 renewables 120.9 TWh, total 642.6 TWh | 2026-11-09 | `data/raw/phase2/` (evidence id M-BP-R2030 / M-BP-G2030) |
| 2035 NDC target ("at least 30%") | Republic of Korea, *2035 Nationally Determined Contribution*, submitted to the UNFCCC, December 2025. https://unfccc.int/sites/default/files/2025-12/The%20Republic%20of%20Koreas%202035%20NDC.pdf | p.2: "The share of renewables in power generation, which stands at around 9% in 2024, aims to increase to at least 30% by 2035" (repeated p.12) | 2026-11-10 | `data/section3_1/evidence/raw/korea_2035_ndc_unfccc_2025-12.pdf`, `f5f90ef5…17ef` |
| KPX-basis 2025 share ({V['kpx25']:.2f}%; sensitivity only) | KPX EPSIS, as processed in the integrated assessment | `results/phase3_integrated_assessment/historical_vs_required_growth.csv`, `share_2025_pct` | 2026-11-09 | committed `94bffbe` |

## Definitions: the two bases are kept separate

- **Historical data (Ember basis).** Renewable generation (hydro, solar, wind, bioenergy, other renewables) ÷ total
  national generation, all producers, as published by Ember.
- **Government figures (government basis).**
  - The 11th Basic Plan figures use 재생에너지 (renewable energy only). They exclude "new energy" (fuel cells, IGCC)
    and clean hydrogen/ammonia, on the plan's KPX-utility generation basis.
  - The NDC does not define its basis. Its stated 2024 value ("around 9%") matches the government basis, not Ember
    (Ember 2024: {V['s24']:.2f}%).
  - In 2025 the KPX-basis share was {V['kpx25']:.2f}%, against Ember's {V['s25']:.2f}%.
- **What the comparison is.** The extrapolation, the required pathway and the {V['accel']:.2f}× acceleration factor
  are an **Ember-based comparison against the 30% target**. They are not an official forecast and not a
  government-basis calculation. On the government basis the required rate would be slightly higher:
  {V['req_kpx']:.2f} pp/yr, against {V['req']:.2f} pp/yr on the Ember basis.

## Calculation method

- **Main rate.** The mean of the five actual annual changes from 2021 to 2025, which equals
  (share 2025 − share 2020) / 5 = **{V['rate']:.3f} pp/yr**.
- **Extrapolation.** share 2025 + rate × (year − 2025). This gives **{V['proj35']:.2f}% in 2035**, consistent with
  the expected ~17%. It was calculated, not forced.
- **Required pathway.** A straight line from the 2025 actual to 30.0% in 2035, i.e. **{V['req']:.3f} pp/yr**. This is
  illustrative: the pathway's shape is not a government trajectory.

## Limitations

1. **The flat 2025 result.** Ember's 2025 share ({V['s25']:.3f}%) is {abs(V['d2025']):.3f} pp *below* 2024. This is
   the latest year and may be revised.
   - Because the main rate uses the 2020 and 2025 endpoints, the flat year lowers the rate.
   - Excluding 2025 (2020–24 mean) gives {V['excl25']:.3f} pp/yr, which projects {V['s25'] + 10 * V['excl25']:.1f}% in
     2035 from the 2025 anchor.
   - A least-squares slope over 2020–25 gives {V['ols']:.3f} pp/yr, which projects {V['s25'] + 10 * V['ols']:.1f}%.
   - Every variant stays below half of the required rate, so the conclusion does not depend on 2025.
2. **2020 as the start year.** 2020 had the largest single-year rise in the 2000–25 series (+{V['d2020']:.2f} pp,
   partly a pandemic-year fall in total generation). It is the start point, so it does not enter the 2021–25
   changes.
3. **A linear percentage-point extrapolation** assumes the recent pace continues. It is not a forecast and does not
   model policy, investment, project delivery or demand.
4. **Demand.** The share combines renewable growth and total-generation growth. The effect of future demand is
   examined separately in Section 3.2.
5. **The plan's 2035 value is a secondary compilation.** The 179.9 / 691.5 TWh figures come from KEEI's table of
   MOTIE data. The plan's own document gives 2030 and 2038, which are consistent with it.
6. **The 26% figure** is the plan's renewables-only share. Press figures for the plan that include new energy (for
   example about 22% in 2030) are on a broader basis and are not used here.
"""


def handoff_md(V):
    return f"""# Design-agent handoff: Section 3.1 graph

**The question the graph answers.** If South Korea's recent renewable-share growth continues, how far will it remain
from its 2035 target?

**Answer to show.**
- At the 2020–25 pace ({V['rate']:.2f} pp/yr) the renewable share reaches about **{V['proj35']:.1f}% in 2035**.
- That is **{V['gap35']:.1f} pp short of the 30% NDC target** and {V['p2035'] - V['proj35']:.1f} pp below the 11th
  Basic Plan's 26%.
- Reaching 30% needs about **{V['req']:.2f} pp/yr, roughly {V['accel']:.1f}× the recent pace**. This is an
  Ember-based comparison against the 30% target, not an official forecast.

## Data: `renewable_share_2000_2035.csv` (one row per year, 2000–2035; blanks are intentional)

| Graph element | Column | Style |
|---|---|---|
| Historical renewable share, 2000–2025 | `actual_share_pct` | Solid line. The main series |
| Recent trend continued, 2025–2035 | `historical_extrapolation_pct` | Dashed line from the 2025 point. Label: "If 2020–25 growth continues (extrapolation, not a forecast)" |
| Required pathway, 2025–2035 | `required_pathway_pct` | A distinct line from the 2025 point to 30%. Label: "Illustrative pathway to 30%" |
| 2035 NDC target | `ndc_target_2035_pct` (30.0) | Marker at 2035. Label: "2035 NDC target: at least 30%" |
| 2035 government plan | `government_plan_2035_pct` (26.0) | Marker at 2035. Label: "11th Basic Plan projection: 26%" |
| *Optional:* 2030 plan milestone | `government_plan_2030_optional_pct` (18.8) | Small marker, only if it does not clutter the chart |

- Annotate the 2035 gap between the dashed line ({V['proj35']:.1f}%) and 30% (≈ {V['gap35']:.1f} pp).
- Y-axis: "Renewable share of electricity generation (%)", from 0 to about 32. X-axis: 2000–2035.

**Footnote (required).**
> Historical data: Ember (all producers). The 26% plan projection and the 30% NDC target use the government's
> definition; on that basis the 2025 share was about 9.7% (Ember 10.5%). The extrapolation applies the 2020–25
> average annual change; it is not a forecast. Sources: Ember (2026); MOTIE 11th Basic Plan via KEEI (2026);
> Republic of Korea 2035 NDC (UNFCCC, 2025).

**Do not:**
- extend the actual line beyond 2025;
- smooth or fit the historical series;
- describe the dashed line as a forecast or projection by the government;
- imply that the 26% and 30% markers share Ember's definition.

## Section 3.1 answer (for the essay)

No. Continuing South Korea's recent renewable-share growth would leave it at about {V['proj35']:.0f}% in 2035, around
{V['gap35']:.0f} percentage points below the 30% target. Meeting the target would need the share to rise roughly
{V['accel']:.1f} times faster than in 2020–25. The conclusion holds if the flat 2025 result is excluded:
{V['excl25']:.2f} pp/yr would give about {V['s25'] + 10 * V['excl25']:.0f}%. This is a historical-trend
extrapolation, not a forecast. Section 3.2 examines how demand growth changes the requirement.
"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t, c, V = build()
    t.to_csv(OUT / "renewable_share_2000_2035.csv", index=False, lineterminator="\n")
    c.to_csv(OUT / "growth_calculations.csv", index=False, lineterminator="\n")
    (OUT / "sources.md").write_text(sources_md(V), encoding="utf-8")
    (OUT / "design_agent_handoff.md").write_text(handoff_md(V), encoding="utf-8")
    print(f"rate {V['rate']:.4f} pp/yr | 2035 {V['proj35']:.3f}% | required {V['req']:.4f} | x{V['accel']:.3f} | gap {V['gap35']:.3f}")


if __name__ == "__main__":
    main()
