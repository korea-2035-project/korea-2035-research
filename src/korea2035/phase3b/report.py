"""B5: Phase 3B report, LaTeX captions and bibliography (numbers are read from the computed tables)."""
from __future__ import annotations

import pandas as pd


def _f(x, n=1):
    return f"{x:,.{n}f}"


def _md(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join(("n/a" if v != v else _f(v, 2)) if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(out)


def report(T: dict, commit: str) -> str:
    dec, sub, bm, comp, judg, cf, sh, cfr, rec, cs, acc = (T[k] for k in (
        "dec", "sub", "bm", "comp", "judg", "cf", "share", "cfr", "rec", "cases", "acc"))
    a = dec[dec["row_type"] == "annual"].set_index("year")
    s = sub.set_index("period")
    p = cs.set_index("case")
    e17 = s.loc[[i for i in s.index if i.startswith("2017-2025")][0]]
    p12 = s.loc[[i for i in s.index if i.startswith("2012-2025")][0]]
    b18 = bm[bm["window"] == "2018-2025"].set_index("technology")
    c35 = cf[cf["year"] == 2035].set_index(["series", "model"])
    sh35 = sh[(sh["year"] == 2035) & (sh["model"] == "M2")].iloc[0]
    cen = acc[acc["cf_case"] == "central"]
    pp = cen[cen["case"] == "P-plan"].set_index("mix")
    cfs = cfr[(cfr["method"] == "cf_average_capacity") & (cfr["window"] == "2018-2025")].set_index("technology")
    cfs24 = cfr[(cfr["technology"] == "solar") & (cfr["method"] == "cf_average_capacity") & (cfr["window"].str.startswith("2018-2024"))].iloc[0]
    tb = comp[comp["horizons"] == "h3-5"].pivot_table(index="model", columns="series", values="relative_mae_vs_M0").round(2)
    L = [f"# Phase 3B — historical and statistical analysis", "",
         f"_Generated from Phase 1 validated data and Phase 2B/3B evidence; commit {commit}. Only Phase 3A-approved methods are used. "
         "Projections are **historical-trend counterfactuals**, not predictions; they exclude future project commitments and policy effects. "
         "No optimisation or Monte Carlo has been run. Historical models alone do not determine whether Korea will reach 30%._", "",
         "## Reference year 2025 (verified against Phase 1)", "",
         f"- Total generation {_f(a.at[2025, 'total_generation_twh'], 3)} TWh; renewable generation {_f(a.at[2025, 'renewable_generation_twh'], 3)} TWh; "
         f"share {_f(a.at[2025, 'renewable_share_pct'], 3)}% (Ember; Phase 1).",
         "- Open data issues carried unmodified: the Ember 2025 solar observation (generation +1.1% vs capacity +13.7%) and Ember bioenergy "
         "33–54% above KPX (2018–2025).", "",
         "## 1. Which historical growth patterns are supported?", "",
         f"- Renewable generation grew {_f(p12['d_renewable_twh'])} TWh over 2012–2025 ({_f(p12['avg_annual_d_renewable_twh'], 2)} TWh/yr) and "
         f"{_f(e17['avg_annual_d_renewable_twh'], 2)} TWh/yr over 2017–2025; solar supplied {_f(e17['contribution_solar_pct_of_d_renewable'])}% and "
         f"bioenergy {_f(e17['contribution_bioenergy_pct_of_d_renewable'])}% of the 2017–2025 increase; wind only {_f(e17['contribution_wind_pct_of_d_renewable'])}%.",
         f"- The share rose {_f(p12['d_share_pp'], 2)} pp over 2012–2025: renewable growth contributed {_f(p12['share_change_numerator_effect_pp'], 2)} pp and "
         f"growth of total generation subtracted {_f(-p12['share_change_denominator_effect_pp'], 2)} pp.",
         f"- Renewable generation was flat in 2025 ({_f(a.at[2024, 'renewable_generation_twh'], 2)} → {_f(a.at[2025, 'renewable_generation_twh'], 2)} TWh), "
         "driven by the flagged solar observation.",
         "- Growth is regime-dependent (breaks around 2012 and 2017, Phase 3A); full-sample linear trends are not used.", "",
         "## 2. Which time-series benchmarks perform best?", "",
         "Rolling-origin, expanding-window evaluation on common origins 2017–2020, horizons 1–5 (no data after the origin enter any fit). "
         "Relative MAE vs naive persistence (M0) at horizons 3–5:", "", _md(tb.reset_index()), "",
         "Joint judgement (accuracy, residual diagnostics, stability, interval coverage, plausibility):", "",
         _md(judg[["series", "model", "use_in_counterfactual", "reasons"]]), "",
         "- **Renewable generation:** all models under-predicted after 2017 (acceleration); damped-trend ETS (M4) is the most accurate and best "
         "calibrated; post-2012 drift (M2) beats naive but its intervals under-cover (the growth rate itself rose).",
         "- **Total generation:** post-2012 drift (M2) and damped ETS (M4) beat naive; the full-window drift (M1) does not at short horizons.",
         "- Backtests cover horizons ≤5 years only; **10-year horizons cannot be validated** with this sample. 2035 intervals are model-consistent "
         "(analytic drift variance incl. drift-estimation error; state-space intervals for ETS) and are not extended from backtest errors.", "",
         "## 3. What does continuation of historical growth imply for 2035?", "",
         f"- Renewable generation 2035 (historical-trend counterfactual): M2 {_f(c35.loc[('renewable_generation_twh', 'M2'), 'point_twh'])} TWh "
         f"(95% {_f(c35.loc[('renewable_generation_twh', 'M2'), 'pi95_low'])}–{_f(c35.loc[('renewable_generation_twh', 'M2'), 'pi95_high'])}); "
         f"M4 {_f(c35.loc[('renewable_generation_twh', 'M4'), 'point_twh'])} TWh "
         f"({_f(c35.loc[('renewable_generation_twh', 'M4'), 'pi95_low'])}–{_f(c35.loc[('renewable_generation_twh', 'M4'), 'pi95_high'])}).",
         f"- Total generation 2035: M2 {_f(c35.loc[('total_generation_twh', 'M2'), 'point_twh'])} TWh, M4 {_f(c35.loc[('total_generation_twh', 'M4'), 'point_twh'])} TWh.",
         f"- Renewable share 2035 (M2, joint paired-difference uncertainty): {_f(sh35['share_point_pct'])}% "
         f"(95% {_f(sh35['share_pi95_low'])}–{_f(sh35['share_pi95_high'])}%). For other models only component intervals are reported "
         "(joint uncertainty not supported).",
         f"- Shortfall to 30% (E-plan basis): {_f(p.at['E-plan', 'historical_trend_shortfall_M2_twh'])} TWh (M2) to "
         f"{_f(p.at['E-plan', 'historical_trend_shortfall_M4_twh'])} TWh (M4). Continuation of historical growth falls well short.", "",
         "## 4. How much renewable electricity is needed (consistent definitions)?", "",
         "Denominators were reconciled (`denominator_definition_reconciliation.csv`). The 11th Basic Plan's annual 2035 total is **691.5 TWh** "
         "(KEEI compilation of MOTIE 2025, archived under Phase 3B); the Phase 3A value 681.3 TWh was a linear interpolation and is superseded. "
         "The plan's renewable column (재생e) excludes fuel cells/IGCC and clean hydrogen/ammonia and equals KPX strict renewables (2023: 49.4 TWh), "
         "on a KPX-utility total basis (2023: 588.0 vs KPX 586.9 TWh). Ember and plan figures are not equivalent.", "",
         _md(cs[["case", "re_2025", "d_2035", "re_target_2035_twh", "gap_vs_2025_baseline_twh", "required_avg_annual_increase_twh",
                 "required_cagr_pct", "required_share_pp_per_year", "gap_vs_government_2035_projection_twh"]]), "",
         f"- On the official basis (P-plan) 30% means {_f(p.at['P-plan', 're_target_2035_twh'])} TWh: {_f(p.at['P-plan', 'gap_vs_2025_baseline_twh'])} TWh "
         f"above 2025 (gap vs 2025 baseline) and {_f(p.at['P-plan', 'gap_vs_government_2035_projection_twh'])} TWh above the government's own 2035 projection "
         f"(179.9 TWh, {_f(p.at['P-plan', 'government_projection_share_2035_pct'])}%) — the gap vs government projection is reported separately.",
         f"- Required growth: about {_f(p.at['P-plan', 'required_avg_annual_increase_twh'])} TWh/yr ({_f(p.at['P-plan', 'required_cagr_pct'])}% a year), "
         f"vs the observed {_f(e17['avg_annual_d_renewable_twh'])} TWh/yr in 2017–2025 (Ember basis).", "",
         "## 5. What deployment acceleration is necessary? (illustrative, not optimised)", "",
         "Existing end-2025 solar and wind capacity is credited at full-year CF; hydro, bioenergy and other renewables are held at 2025 output; "
         "new capacity is added uniformly 2026–2035 with 2035 additions at availability 0.5. Omitted: retirements (0), degradation, incremental "
         "curtailment, grid constraints, offshore-specific CF.", "",
         _md(pp.reset_index()[["mix", "annual_additions_solar_gw", "annual_additions_wind_gw", "solar_ratio_vs_median_2018_2025",
                               "solar_ratio_vs_peak_2018_2025", "wind_ratio_vs_median_2018_2025", "wind_ratio_vs_peak_2018_2025"]]), "",
         f"Historical benchmarks 2018–2025: solar median {_f(b18.at['solar', 'median_gw_per_yr'], 2)} GW/yr, max 5-yr sustained "
         f"{_f(b18.at['solar', 'max_sustained_5yr_gw_per_yr'], 2)}, peak {_f(b18.at['solar', 'peak_gw_per_yr'], 2)} ({int(b18.at['solar', 'peak_year'])}); "
         f"wind median {_f(b18.at['wind', 'median_gw_per_yr'], 2)}, peak {_f(b18.at['wind', 'peak_gw_per_yr'], 2)} GW/yr. Ratios compare required "
         "rates with these benchmarks; past maxima are **not** physical limits.", "",
         "## 6. Which capacity-factor ranges are defensible?", "",
         f"- Solar effective CF (average capacity, 2018–2025): median {_f(cfs.at['solar', 'central_median'], 3)}, range {_f(cfs.at['solar', 'low_min'], 3)}–"
         f"{_f(cfs.at['solar', 'high_max'], 3)}; the low end is the flagged 2025 observation; excluding 2025: {_f(cfs24['low_min'], 3)}–{_f(cfs24['high_max'], 3)}.",
         f"- Wind effective CF: median {_f(cfs.at['wind', 'central_median'], 3)}, range {_f(cfs.at['wind', 'low_min'], 3)}–{_f(cfs.at['wind', 'high_max'], 3)} "
         "(national, mostly onshore; declining) — not an offshore estimate.",
         "- Year-end capacity understates CF (commissioning timing); KPX generation ÷ IRENA capacity is lower for solar (KPX coverage). "
         "Curtailment is already embedded; it must not be applied again. No regression was estimated (Phase 3A EC-2 rejected).", "",
         "## 7. Which empirical parameters can pass to Phase 3C?", "",
         "See `phase3c_empirical_inputs.csv`: verified 2025 capacity and generation, CF ranges (solar conditional on the 2025 flag), deployment "
         "benchmarks as scenario envelopes, the P-plan and E-plan denominators, and the government 2035 renewable projection (P-plan only). "
         "Not approved: offshore statistical forecasts, an estimated offshore CF (external source required), regression/lag coefficients, "
         "the superseded 681.3 TWh interpolation, probabilistic commissioning.", "",
         "## 8. Remaining uncertainty and limitations", "",
         "- 26 annual observations with regime changes; 10-year counterfactual horizons are unvalidated; renewable forecasts were biased low in backtests.",
         "- Definitions: Ember vs KPX vs Korean 신재생; E-plan is an explicitly scaled scenario; KEA Table 2 / 2025 statistics outstanding.",
         "- Open data issues: 2025 solar generation; bioenergy coverage; offshore base (IRENA vs named).",
         "- The 691.5 TWh value is a secondary (KEEI) compilation of the plan's annual series; plan points 2023/2030/2038 are verified from the plan itself.",
         "- Capacity illustrations omit retirements, degradation, incremental curtailment and grid constraints; the technology mix is not optimised (Phase 3C)."]
    return "\n".join(L)


CAPTIONS = r"""%% Phase 3B figure environments (generated). Place PDFs from results/phase3b/figures/ in figures/.
\begin{figure}[htbp]
  \centering
  \includegraphics[width=\textwidth]{figures/fig1_renewable_generation_share.pdf}
  \caption{Renewable electricity generation in South Korea by source (a) and renewable share of total generation (b), 2000--2025.
  Renewables follow the Ember definition (solar, wind, hydro excluding pumped storage, bioenergy, other renewables).
  The 2025 solar observation and Ember bioenergy coverage are documented open data issues and are shown unmodified.
  Source: \citet{ember2026}; author's calculations.}
  \label{fig:re_generation_share}
\end{figure}

\begin{figure}[htbp]
  \centering
  \includegraphics[width=\textwidth]{figures/fig2_capacity_deployment.pdf}
  \caption{Installed solar and wind capacity (end of year) and annual net additions with three- and five-year sustained averages, 2000--2025.
  Net additions are first differences of IRENA end-of-year capacity and are net of retirements. Historical rates are benchmarks, not physical limits.
  Source: \citet{irena2026}; author's calculations.}
  \label{fig:capacity_deployment}
\end{figure}

\begin{figure}[htbp]
  \centering
  \includegraphics[width=\textwidth]{figures/fig3_counterfactuals_target.pdf}
  \caption{Historical-trend counterfactuals to 2035 for renewable (a) and total (b) electricity generation, with 95\% model-consistent prediction intervals,
  compared with the 30\% target under the official-basis (P-plan) and Ember-scaled (E-plan) accounting cases. Counterfactuals extend historical
  growth only; they are not predictions and exclude project commitments and policy effects. Backtests validate horizons of up to five years only.
  Sources: \citet{ember2026,motie2025plan,keei2026}; author's calculations.}
  \label{fig:counterfactuals}
\end{figure}

\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.65\textwidth]{figures/fig4_growth_contributions.pdf}
  \caption{Contribution of each renewable source to the change in renewable generation (TWh) in 2000--2011, 2012--2016 and 2017--2025.
  Source: \citet{ember2026}; author's calculations.}
  \label{fig:growth_contributions}
\end{figure}

\begin{figure}[htbp]
  \centering
  \includegraphics[width=\textwidth]{figures/fig5_required_acceleration.pdf}
  \caption{Illustrative annual solar (a) and wind (b) additions required in 2026--2035 to reach 30\% under the official-basis case (P-plan) with central
  capacity factors, for alternative technology mixes, compared with historical median, maximum five-year sustained and peak additions (2018--2025).
  Existing capacity is credited at full-year output; retirements, degradation, incremental curtailment and grid constraints are omitted; the mix is not optimised.
  Sources: \citet{irena2026,ember2026,motie2025plan,keei2026}; author's calculations.}
  \label{fig:required_acceleration}
\end{figure}
"""

BIB = r"""@misc{ember2026,
  author = {{Ember}},
  title = {Yearly Electricity Data (global release)},
  year = {2026},
  note = {Accessed 2026-11-09; archived with SHA-256 08932763076f},
  url = {https://ember-energy.org/data/yearly-electricity-data/}
}
@misc{irena2026,
  author = {{International Renewable Energy Agency}},
  title = {Renewable Capacity Statistics 2026: Statistics Extract (2026 H1)},
  year = {2026},
  note = {IRENASTAT; accessed 2026-11-09; archived with SHA-256 5c243e93659c}
}
@misc{kpx2026,
  author = {{Korea Power Exchange}},
  title = {Electric Power Statistics Information System (EPSIS), tables 060101, 060102, 020702},
  year = {2026},
  note = {Accessed 2026-11-09},
  url = {https://epsis.kpx.or.kr}
}
@misc{motie2025plan,
  author = {{Ministry of Trade, Industry and Energy}},
  title = {The 11th Basic Plan for Long-term Electricity Supply and Demand (2024--2038)},
  year = {2025},
  note = {Finalised 21 February 2025; reference document p.~6 and annex}
}
@techreport{keei2026,
  author = {{Korea Energy Economics Institute}},
  title = {World Energy Market Insight No.~26-9: RE100 Trends and Renewable Energy Policy Implications},
  institution = {Korea Energy Economics Institute},
  year = {2026},
  note = {18 May 2026; table compiled from MOTIE (2025)},
  url = {https://www.keei.re.kr/pdfOpen.es?bid=0014&list_no=127445&seq=1}
}
@misc{gem2026,
  author = {{Global Energy Monitor}},
  title = {Global Wind Power Tracker and Global Solar Power Tracker},
  year = {2026},
  note = {February 2026 releases; CC BY 4.0}
}
"""
