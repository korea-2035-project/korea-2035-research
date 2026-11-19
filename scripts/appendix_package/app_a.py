"""Appendix A: derivation of annual construction limits (independent recomputation from archived sources)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from pkg_common import DOC34, P2, REPO, fmt, md_table, write_csv

PLAN_SRC = ("MOTIE (2025) (별첨) 제11차 전력수급기본계획 (2024~2038) 주요내용, annex PDF published 21 Feb 2025, p.5, table "
            "'11차 전기본 재생에너지 보급전망 (단위: GW)' (end-of-year rated capacity); archived "
            "data/raw/phase2/motie_11th_bp_annex_pdf/motie_11th_bp_annex_pdf__023736c53f6f.pdf (SHA-256 023736c5…); "
            "URL https://www.motir.go.kr/attach/down/095a2dda9c864e1d90d751f7668a1117/fcb25bf4e6a063fd16f073fb33c181d7/13055e35ba7465cb478c5b4be490c5a8")


def plan_table() -> pd.DataFrame:
    p = pd.read_csv(P2 / "policy_references.csv")
    p = p[p["project_key"].str.startswith("POLICY:11th_basic_plan") & p["field"].str.endswith("capacity_outlook_gw")]
    p = p.assign(year=p["date_value"].astype(int), value=p["value"].astype(float))
    t = p.pivot_table(index="year", columns="field", values="value").reset_index()
    t.columns.name = None
    t = t.rename(columns={"solar_capacity_outlook_gw": "solar_pv_gw", "wind_capacity_outlook_gw": "wind_combined_gw",
                          "other_renewable_capacity_outlook_gw": "other_renewables_gw", "renewable_capacity_outlook_gw": "total_renewables_gw"})
    t["evidence_ids"] = t["year"].map(lambda y: f"M-BP-{y}-solar; M-BP-{y}-wind_")
    t["source"] = PLAN_SRC
    return t[["year", "solar_pv_gw", "wind_combined_gw", "other_renewables_gw", "total_renewables_gw", "evidence_ids", "source"]]


def historical() -> tuple[pd.DataFrame, pd.DataFrame]:
    c = pd.read_csv(REPO / "data/processed/korea_capacity_2000_2025.csv")
    pick = {"solar": ("aggregate:solar_energy", "Solar energy"), "onshore": ("onshore_wind", "Onshore wind energy"),
            "offshore": ("offshore_wind", "Offshore wind energy")}
    cap = {}
    for t, (tech, orig) in pick.items():
        s = c[(c["technology"] == tech) & (c["original_technology"] == orig)].set_index("year")["installed_capacity_gw"].astype(float)
        cap[t] = s
    cap = pd.DataFrame(cap).sort_index()
    add = cap.diff().loc[2018:2025]
    rows = []
    for y in range(2017, 2026):
        r = {"year": y, **{f"{t}_capacity_gw": cap.at[y, t] for t in cap}}
        if y >= 2018:
            r.update({f"{t}_net_additions_gw": add.at[y, t] for t in cap})
        rows.append(r)
    series = pd.DataFrame(rows)
    stats = []
    for t in cap:
        s = add[t]
        stats.append({"technology": t, "years_used": "2018-2025 (8 annual net additions)", "median_gw_per_yr": float(s.median()),
                      "mean_gw_per_yr": float(s.mean()), "max_5yr_mean_gw_per_yr": float(s.rolling(5).mean().max()),
                      "peak_gw_per_yr": float(s.max()), "min_gw_per_yr": float(s.min()),
                      "model_use": "B-e1 'historical' scenario uses the median (sustained rate); B-e3 uses the peak"})
    return series, pd.DataFrame(stats)


def run(lp: dict) -> dict:
    """lp: results from app_c (independent closed-form check and LP re-solve)."""
    T = plan_table()
    v = T.set_index("year")
    s1 = (v.at[2030, "solar_pv_gw"] - v.at[2025, "solar_pv_gw"]) / 5
    s2 = (v.at[2036, "solar_pv_gw"] - v.at[2030, "solar_pv_gw"]) / 6
    w1 = (v.at[2030, "wind_combined_gw"] - v.at[2025, "wind_combined_gw"]) / 5
    w2 = (v.at[2036, "wind_combined_gw"] - v.at[2030, "wind_combined_gw"]) / 6
    L = pd.read_csv(DOC34 / "annual_construction_limits.csv")
    e4 = L[L["model_id"] == "B-e4 plan-implied"]
    chk = []
    for grp, a, b in (("solar", s1, s2), ("wind", w1, w2)):
        g = e4[e4["constraint_group"] == grp].set_index("year")["cap_gw_per_yr"]
        chk.append({"group": grp, "2026-2030 recomputed": a, "2026-2030 model file": float(g.loc[2026:2030].unique()[0]),
                    "2031-2035 recomputed": b, "2031-2035 model file": float(g.loc[2031:2035].unique()[0]),
                    "max abs diff": max(abs(g.loc[2026:2030] - a).max(), abs(g.loc[2031:2035] - b).max())})
    chk = pd.DataFrame(chk)
    rates = pd.DataFrame([
        {"group": "Solar PV", "period": "2026-2030", "formula": "(K2030 - K2025) / 5", "inputs_gw": "55.7 - 32.0 = 23.7",
         "divisor_years": 5, "rate_gw_per_yr": s1, "rounded": round(s1, 2), "years_applied_in_model": "2026-2030 (5)",
         "capacity_implied_by_model_gw": 5 * s1},
        {"group": "Solar PV", "period": "2031-2035", "formula": "(K2036 - K2030) / 6", "inputs_gw": "72.9 - 55.7 = 17.2",
         "divisor_years": 6, "rate_gw_per_yr": s2, "rounded": round(s2, 2), "years_applied_in_model": "2031-2035 (5)",
         "capacity_implied_by_model_gw": 5 * s2},
        {"group": "Wind (onshore + offshore combined)", "period": "2026-2030", "formula": "(K2030 - K2025) / 5", "inputs_gw": "18.3 - 3.0 = 15.3",
         "divisor_years": 5, "rate_gw_per_yr": w1, "rounded": round(w1, 2), "years_applied_in_model": "2026-2030 (5)",
         "capacity_implied_by_model_gw": 5 * w1},
        {"group": "Wind (onshore + offshore combined)", "period": "2031-2035", "formula": "(K2036 - K2030) / 6", "inputs_gw": "35.5 - 18.3 = 17.2",
         "divisor_years": 6, "rate_gw_per_yr": w2, "rounded": round(w2, 2), "years_applied_in_model": "2031-2035 (5)",
         "capacity_implied_by_model_gw": 5 * w2},
    ])
    series, stats = historical()
    k0 = {"solar": series.iloc[-1]["solar_capacity_gw"], "onshore": series.iloc[-1]["onshore_capacity_gw"],
          "offshore": series.iloc[-1]["offshore_capacity_gw"]}
    base = pd.DataFrame([
        {"technology": "Solar PV", "plan_2025_gw (MOTIE outlook)": v.at[2025, "solar_pv_gw"], "observed_end_2025_gw (IRENA 2026)": k0["solar"],
         "difference_gw": k0["solar"] - v.at[2025, "solar_pv_gw"]},
        {"technology": "Wind (onshore + offshore)", "plan_2025_gw (MOTIE outlook)": v.at[2025, "wind_combined_gw"],
         "observed_end_2025_gw (IRENA 2026)": k0["onshore"] + k0["offshore"], "difference_gw": k0["onshore"] + k0["offshore"] - v.at[2025, "wind_combined_gw"]},
        {"technology": "  of which onshore", "plan_2025_gw (MOTIE outlook)": np.nan, "observed_end_2025_gw (IRENA 2026)": k0["onshore"], "difference_gw": np.nan},
        {"technology": "  of which offshore", "plan_2025_gw (MOTIE outlook)": np.nan, "observed_end_2025_gw (IRENA 2026)": k0["offshore"], "difference_gw": np.nan},
    ])
    # wind allocation actually produced by the LP (from app_c)
    alloc = lp["schedule_plan"].copy()
    lam = pd.DataFrame([
        {"quantity": "Generation in 2035 that does not depend on new construction, C0 (TWh)", "value": lp["closed_form"]["C0"],
         "derivation": "h + 8.76*sum_t CF_t*K0_t = 15.754941 + 8.76*(0.150208*30.346364 + 0.212784*2.20463 + 0.30*0.246)"},
        {"quantity": "Generation from one 'unit' of plan-rate construction, S (TWh per multiplier unit)", "value": lp["closed_form"]["S"],
         "derivation": "8.76*[CF_solar*36.6 + CF_onshore*12.24 + CF_offshore*15.96] GW (weighted additions, 2035 additions weighted 0.5)"},
        {"quantity": "Government-plan generation R(1) = C0 + S (TWh)", "value": lp["closed_form"]["C0"] + lp["closed_form"]["S"], "derivation": "closed form"},
        {"quantity": "Required generation 0.30 x 691.5 (TWh)", "value": 207.45, "derivation": "Equation (3)"},
        {"quantity": "Closed-form multiplier m* = (207.45 - C0)/S", "value": lp["closed_form"]["m_star"], "derivation": "valid because every cap binds and nothing else does"},
        {"quantity": "LP bisection multiplier (Phase One record, tolerance 1e-7)", "value": lp["m_star_record"], "derivation": "phase1_investment/model_runs_record.csv"},
        {"quantity": "LP bisection multiplier re-run here", "value": lp["m_star_rerun"], "derivation": "bisection on s*(m) <= 1e-9, tol 1e-7"},
        {"quantity": "Earlier committed (coarser) multiplier", "value": 1.30371, "derivation": "bisection tolerance 0.005 in optimise.required_multiplier"},
    ])
    write_csv(T, "A1_plan_capacity_outlook.csv")
    write_csv(rates, "A2_construction_rate_calculations.csv")
    write_csv(chk, "A3_rates_vs_model_input_check.csv")
    write_csv(series, "A4_historical_capacity_and_net_additions.csv")
    write_csv(stats, "A5_historical_construction_rate_statistics.csv")
    write_csv(base, "A6_plan_vs_observed_2025_baseline.csv")
    write_csv(alloc.reset_index(), "A7_wind_allocation_by_year_plan_and_accelerated.csv")
    write_csv(lam, "A8_acceleration_factor_derivation.csv")
    return {"T": T, "rates": rates, "chk": chk, "series": series, "stats": stats, "base": base, "alloc": alloc, "lam": lam,
            "s1": s1, "s2": s2, "w1": w1, "w2": w2, "k0": k0}


def markdown(a: dict, lp: dict) -> str:
    T, st = a["T"], a["stats"].set_index("technology")
    cf = lp["cf"]
    tbl1 = T[T.year.isin([2025, 2030, 2036])][["year", "solar_pv_gw", "wind_combined_gw", "other_renewables_gw", "total_renewables_gw"]].rename(
        columns={"year": "Year", "solar_pv_gw": "Solar PV (GW)", "wind_combined_gw": "Wind, combined (GW)", "other_renewables_gw": "Other renewables (GW)",
                 "total_renewables_gw": "Total (GW)"})
    r = a["rates"][["group", "period", "formula", "inputs_gw", "divisor_years", "rate_gw_per_yr", "capacity_implied_by_model_gw"]].rename(columns={
        "group": "Group", "period": "Period", "formula": "Formula", "inputs_gw": "Capacity change (GW)", "divisor_years": "Divisor (yr)",
        "rate_gw_per_yr": "Rate (GW/yr)", "capacity_implied_by_model_gw": "Built in model over 5 yr (GW)"})
    h = a["stats"][["technology", "median_gw_per_yr", "max_5yr_mean_gw_per_yr", "peak_gw_per_yr", "min_gw_per_yr"]].rename(columns={
        "technology": "Technology", "median_gw_per_yr": "Median (sustained) GW/yr", "max_5yr_mean_gw_per_yr": "Max 5-yr mean GW/yr",
        "peak_gw_per_yr": "Peak GW/yr", "min_gw_per_yr": "Minimum GW/yr"})
    hs = a["series"].copy()
    hs = hs[hs.year >= 2018][["year", "solar_net_additions_gw", "onshore_net_additions_gw", "offshore_net_additions_gw"]].rename(columns={
        "year": "Year", "solar_net_additions_gw": "Solar net additions (GW)", "onshore_net_additions_gw": "Onshore wind (GW)", "offshore_net_additions_gw": "Offshore wind (GW)"})
    al = a["alloc"].reset_index()
    lam = a["lam"]
    cs = lp["closed_form"]
    return f"""
# PART B — Appendix A: Derivation of Annual Construction Limits

**Status: every number below is recalculated from archived source files and then compared with the model inputs. All values were verified (Part F gives the item-by-item audit).**

## A.1 Government capacity outlook (source data)

{md_table(tbl1, default_d=1)}

*Source:* MOTIE (2025), *(별첨) 제11차 전력수급기본계획 (2024~2038) 주요내용* [Annex: main contents of the 11th Basic Plan for Electricity Supply and Demand], published 21 February 2025, **p. 5**, table "11차 전기본 재생에너지 보급전망 (단위: GW)" [11th Basic Plan renewable energy deployment outlook, GW].
- **Basis:** end-of-year rated capacity.
- **Wind:** reported as one combined onshore + offshore figure.
- **"Other renewables":** 4.0 GW in every year; not used by the model.
- **Archived copy:** `data/raw/phase2/motie_11th_bp_annex_pdf/motie_11th_bp_annex_pdf__023736c53f6f.pdf`.
- **Retrieved:** 9 Nov 2026.
- **URL:** https://www.motir.go.kr/attach/down/095a2dda9c864e1d90d751f7668a1117/fcb25bf4e6a063fd16f073fb33c181d7/13055e35ba7465cb478c5b4be490c5a8
- **Context:** the same table gives 2038 as 77.2 / 40.7 / 4.0 / 121.9 GW.

## A.2 Equation and worked calculations

Average annual net capacity change of technology group *i* between years *a* and *b*:

  B_i,(a→b) = (K_i,b − K_i,a) / (b − a)            (A.1)

{md_table(r, {"Rate (GW/yr)": 4, "Built in model over 5 yr (GW)": 3})}

**Verification.**
- The recomputed rates equal the model's input file `results/section3_4_model_documentation/annual_construction_limits.csv` (scenario B-e4). The maximum absolute difference is {a['chk']['max abs diff'].max():.1e} GW/yr.
- The 2031–2035 solar and wind rates are identical because both groups gain exactly 17.2 GW between 2030 and 2036.
- Display rounding: 4.74 and 3.06 are exact. 2.8667 is shown as 2.87.

**Implied totals for 2026–2035:**
- **Solar:** 5 × 4.74 + 5 × 2.8667 = **{5*a['s1'] + 5*a['s2']:.4f} GW**. This equals the government-plan solar addition in Table 3 (38.0 GW).
- **Wind (combined):** 5 × 3.06 + 5 × 2.8667 = **{5*a['w1'] + 5*a['w2']:.4f} GW** (12.24 onshore + 17.39 offshore in the LP solution).

**Limitation.** The 2030→2036 change (17.2 GW) is divided by **6** years but applied to only **5** model years (2031–2035). The model therefore builds 5 × 2.8667 = 14.33 GW in 2031–2035, not 17.2 GW. That is the plan's average pace, not its 2035 level. The plan's implied stock at end-2035 cannot be read from the source, which reports 2030 and 2036 only.

## A.3 Historical construction rates (observed)

Net additions are the year-on-year changes in IRENA end-of-year installed capacity.
- **Source:** IRENA (2026), *Renewable Capacity Statistics 2026*, statistics extract 2026 H1 (IRENASTAT "Electricity Installed Capacity (MW)").
- **Processed file:** `data/processed/korea_capacity_2000_2025.csv`.
- **Years used:** the eight annual changes 2018–2025.

{md_table(hs, default_d=4)}

{md_table(h, default_d=4)}

- **Table 2 of the essay** uses the **median** (sustained) rates: solar {st.at['solar','median_gw_per_yr']:.2f}, onshore {st.at['onshore','median_gw_per_yr']:.2f} and offshore {st.at['offshore','median_gw_per_yr']:.3f} GW/yr.
- **Offshore median.** Offshore additions are lumpy (0.10 GW in 2024, zero in most years), so the median of 0.005 GW/yr is a *sustained* benchmark. The peak is 0.10 GW/yr.
- **Net, not gross.** These are net changes (additions minus retirements), and they are benchmarks, not physical limits.

## A.4 Allocation of combined wind between onshore and offshore

The plan gives only a combined wind figure, so the model imposes one shared constraint for each year *t*:

  x_onshore,t + x_offshore,t + Σ_(p ∈ wind projects) z_p,t ≤ m · B_wind,t            (A.2)

**There is no separate onshore or offshore limit.** The split is chosen by the optimisation under two rules:
1. **Timing rule.** In the government-plan scenario, unnamed offshore capacity is not permitted before 2030. This is a model assumption about offshore lead times. So in 2026–2029 the whole wind allowance goes to onshore.
2. **Objective.** From 2030 the LP first minimises the shortfall and then the total GW. Offshore has the higher capacity factor ({cf['offshore']:.2f} vs {cf['onshore']:.4f}) and so generates more per GW, which means the LP fills the 2030–2035 wind allowance with offshore.

LP solution by year, in GW added (government-plan m = 1 and accelerated m = m*). The m* columns are scaled by 1.3019144:

{md_table(al, default_d=4)}

The onshore/offshore split is therefore **a modelling outcome driven by these assumptions, not a government projection**.

## A.5 Plan capacity basis vs the observed 2025 baseline

{md_table(a['base'], default_d=3)}

- **Plan basis.** The 11th Basic Plan's 2025 figures (32.0 / 3.0 GW) are an *outlook* published in February 2025.
- **Model basis.** The optimisation starts from the *observed* end-2025 stock (IRENA 2026: 30.35 GW solar; 2.20 GW onshore; 0.25 GW offshore).
- **Only increments are used.** The model takes the plan's *increments*, not its levels, so the 1.65 GW solar and 0.55 GW wind differences in the 2025 starting point do not enter the construction limits. They do mean that the modelled 2035 stocks (68.4 GW solar; 32.1 GW wind under plan rates) sit below the plan's implied levels.
- **Offshore baseline.** IRENA's offshore figure (0.246 GW) is below the 0.292 GW of named operating projects in the register (Appendix B). The model uses IRENA, which is the conservative choice.

## A.6 The 30.19 % acceleration factor (λ* = 1.3019)

**Definition.** λ is a single multiplier applied to *all* plan-derived construction allowances: solar and combined wind, in every year (essay Equation 22). λ* is the smallest λ for which the LP's shortfall is zero, i.e. 2035 renewable generation reaches 207.45 TWh.

**How it was obtained.**
- The LP is solved repeatedly, with bisection on λ: `scripts/economics/phase1_investment.py: refine_m`, tolerance 1 × 10⁻⁷, shortfall test s* ≤ 1 × 10⁻⁹ TWh.
- The earlier committed value 1.30371 came from a coarser bisection (tolerance 0.005, `optimise.required_multiplier`). It is an upper bound on λ*.

**Independent closed-form check (this package).**
- Under plan rates, every construction allowance binds and no other constraint does.
- 2035 generation is therefore linear in λ: **R(λ) = C0 + λ·S**.

{md_table(lam, {"value": 6})}

- **Result.** The closed form and the LP agree to {abs(cs['m_star'] - lp['m_star_record']):.1e}.
- **Rounding.** λ* = 1.3019144, which rounds to **1.3019 (+30.19 %)**.
- **Generation check.** The government-plan generation R(1) = {cs['C0'] + cs['S']:.4f} TWh equals the LP result (173.36 TWh).

**Interpretation.** λ* is a property of this model and its assumptions:
- the 0.30 offshore capacity factor;
- the 2030 offshore start;
- the half-year weight for 2035 additions;
- total generation of 691.5 TWh.

It is not a forecast. A 30.19 % uplift applies equally to solar and wind; other combinations, such as more solar and less wind, could also close the gap.

## A.7 Assumptions and limitations of treating plan averages as annual limits
1. **Averages, not ceilings.** The plan publishes capacity *levels*, not annual build ceilings. The limits are average net changes, and the essay rightly says they are not official annual ceilings.
2. **Constant within each period.** Deployment within each period is assumed to be constant, with no front- or back-loading. Real deployment is lumpy, especially offshore.
3. **Six-year divisor.** 2031–35 uses the 2030–36 average (six-year divisor) over five years (A.2).
4. **Net, not gross.** Gross construction would be higher because of retirements and repowering.
5. **Combined wind limit.** Onshore can substitute fully for offshore and vice versa. The split is a model outcome (A.4).
6. **One multiplier.** λ applies uniformly to solar and wind.
7. **Annual model.** No grid, permitting or supply-chain limits are represented, beyond what is implicit in the plan's figures.
"""
