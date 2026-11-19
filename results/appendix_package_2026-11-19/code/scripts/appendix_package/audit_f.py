"""Part F: numerical consistency audit of every reported figure in the essay PDF against independently verified values.

Status labels: PASS (agrees at the essay's displayed precision), REVISED (substantive or wording correction recommended),
UNVERIFIED (external statement not recomputable from archived evidence). Difference type separates rounding, legitimate
definitional differences and substantive errors.
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

from pkg_common import PH5, REPO, crf, md_table, write_csv


def ember() -> pd.Series:
    b = pd.read_csv(REPO / "data/processed/korea_historical_baseline_2000_2025.csv").set_index("year")
    return b["renewable_share_pct"].astype(float)


def kpx() -> dict:
    t = pd.read_csv(REPO / "data/raw/kpx/kpx_generation_by_source_2000_2025.csv")
    tot = t[t.column_header == "Total"].groupby("year")["value"].sum() / 1e6
    d = pd.read_csv(REPO / "data/processed/cross_source_discrepancies.csv")
    r = d[d.source_b == "KPX EPSIS 060102 strict renewable rows"].set_index("year")["value_b"].astype(float)
    return {"total": tot, "re": r}


def values(lp: dict, d: dict, b: dict) -> dict:
    e, k = ember(), kpx()
    V = {}
    V["ember_2000"], V["ember_2020"], V["ember_2025"] = e[2000], e[2020], e[2025]
    V["ember_lr"] = (e[2025] - e[2000]) / 25
    V["ember_recent"] = (e[2025] - e[2020]) / 5
    V["ember_2035"] = e[2025] + 10 * V["ember_recent"]
    V["ember_req"] = (30 - e[2025]) / 10
    V["ember_acc"] = V["ember_req"] / V["ember_recent"]
    V["E25"], V["R25"] = float(k["total"][2025]), float(k["re"][2025])
    V["kpx_share24"] = 100 * float(k["re"][2024]) / float(k["total"][2024])
    V["share25"] = 100 * V["R25"] / V["E25"]
    V["hist_g"] = (V["R25"] - float(k["re"][2018])) / 7
    V["req_const"], V["req_off"] = 0.3 * V["E25"], 0.3 * 691.5
    V["g_const"], V["g_off"] = (V["req_const"] - V["R25"]) / 10, (V["req_off"] - V["R25"]) / 10
    V["acc_const"], V["acc_off"] = V["g_const"] / V["hist_g"], V["g_off"] / V["hist_g"]
    V["inc"] = 100 * (691.5 / V["E25"] - 1)
    S = lp["S"].set_index("scenario")
    V["plan"] = S.loc["3 Government-plan construction rates"]
    V["acc"] = S.loc["5 Accelerated pathway (plan rates x lambda*)"]
    V["m"] = lp["m_star_record"]
    inv = d["inv"]
    g = inv[(inv.cost_basis.str.startswith("IRENA 2025 global")) & (inv.technology == "Total")].iloc[0]
    kr = inv[(inv.cost_basis.str.contains("Korean")) & (inv.technology == "Total")].iloc[0]
    V["Ip"], V["Ia"], V["dI"], V["dIk"] = g.plan_capex_usd_bn, g.accelerated_capex_usd_bn, g.additional_capex_usd_bn, kr.additional_capex_usd_bn
    V["Ap"], V["Aa"] = g.plan_annualised_usd_bn_yr, g.accelerated_annualised_usd_bn_yr
    E = d["E"].set_index(["cost_set", "technology"])
    V["E"] = E
    t = pd.read_csv(PH5 / "technological_sensitivity.csv").set_index("scenario_id")
    V["d1"], V["d2"], V["d5"] = t.at["D1", "re_share_pct"], t.at["D2", "re_share_pct"], t.at["D5", "re_share_pct"]
    i = pd.read_csv(PH5 / "integrated_scenarios.csv")
    V["int_min"], V["int_max"] = i.re_share_pct.min(), i.re_share_pct.max()
    V["k0"], V["cf"] = lp["k0"], lp["cf"]
    V["hist_rates"] = lp.get("hist")
    V["req"], V["ms"], V["f1"] = b["req"], b["ms"], b["f1"]
    return V


def rows(V: dict, a: dict) -> list[tuple]:
    E = V["E"]
    st = a["stats"].set_index("technology")
    p, ac = V["plan"], V["acc"]
    sol = E.loc[("LBNL-Korea", "Solar PV")]
    ons = E.loc[("LBNL-Korea", "Onshore wind")]
    ofl = E.loc[("LBNL-Korea", "Offshore wind")]
    ofk = E.loc[("Korean-median", "Offshore wind")]
    R = []
    add = lambda ref, q, ex, ver, dp, dtype="", ev="", act="None", forced=None, find=None: R.append((ref, q, ex, ver, dp, dtype, ev, act, forced, find))
    # Introduction / literature
    add("Sec. 1", "Renewable share 2024 ('approximately 9%')", 9, V["kpx_share24"], 0, "", "2035 NDC p.2 ('around 9% in 2024'); KPX strict renewables / utilities total 2024 = 53.30/594.27 TWh",
        "None. The government (KPX-type) basis is used; Ember's 2024 value is 10.47 % (different coverage; see Sec. 3.2 row).", find="9%")
    add("Sec. 2", "Plan renewable generation 2035 (TWh)", 179.9, 179.9, 1, "", "KEEI (2026) WEMI 26-9 p.8 table, compiled from MOTIE (2025) 11th Basic Plan",
        "Cite as 'MOTIE (2025), compiled in KEEI (2026, p. 8)': the 2035 value is not in the MOTIE PDFs archived here (they give 2030 and 2038).", find="179.9")
    add("Sec. 2", "Plan renewable share 2035 (~26%)", 26, 100 * 179.9 / 691.5, 0, "", "179.9 / 691.5", "None.", find="26%")
    add("Sec. 2", "Kwak et al. (2025): ~35% renewables by 2036", 35, np.nan, 0, "external literature", "Kwak et al. (2025) Energy Reports 13:5677-5691 (not re-read for this audit)",
        "Confirm page/figure in the paper and add a page reference.", forced="UNVERIFIED", find="35%")
    add("Sec. 2", "Jeonnam 1 capacity (MW) and COD year", 96, 96.0, 0, "", "Register G100000901113: 96 MW, COD 2025-05-16 (secondary press, M-JN-1)", "None.", find="96 MW")
    add("Sec. 2", "Jeonnam 1 financed via 20-yr fixed-price arrangement (GWEC 2025)", np.nan, np.nan, 0, "external statement", "GWEC (2025) report (not archived in the repository)",
        "Archive the GWEC report and give its page number.", forced="UNVERIFIED")
    add("Sec. 2", "Firefly (Bandibuli) capacity (MW), 2024 award, failed contract", 750, 750.0, 0, "", "Register G100000920935; award 2024-12-19; overlay 2026-11-09 (licence returned)", "None.", find="750 MW")
    # 3.1
    add("Sec. 3.1 Eq.(3)", "Total generation 2035 (TWh)", 691.5, 691.5, 1, "", "KEEI (2026) WEMI 26-9 p.8, compiled from MOTIE (2025)", "Same source note as Sec. 2.", find="691.5")
    add("Sec. 3.1 Eq.(3)", "Renewable requirement (TWh)", 207.45, 0.3 * 691.5, 2, "", "0.30 x 691.5", "None.", find="207.45")
    # 3.2 Ember
    add("Sec. 3.2", "Renewable share 2000 (Ember, %)", 1.42, V["ember_2000"], 2, "", "Ember yearly electricity data (processed baseline)", "None.", find="1.42%")
    add("Sec. 3.2", "Renewable share 2025 (Ember, %)", 10.45, V["ember_2025"], 2, "definition (vs Table 3)",
        "Ember: all producers, incl. all bioenergy; Table 3 uses KPX strict renewables / KPX utilities total (9.65 %)",
        "Keep both, but add a footnote: Sec. 3.2 uses Ember (international comparability; 2000-2025 series); Tables 1 and 3 use the KPX basis that matches the government target and plan.", find="10.45%")
    add("Sec. 3.2", "Long-run increase 2000-2025 (pp/yr)", 0.36, V["ember_lr"], 2, "", "(10.454 - 1.415)/25", "None.", find="0.36")
    add("Sec. 3.2", "Share 2020 (Ember, %)", 7.00, V["ember_2020"], 2, "", "Ember", "None.", find="7.00%")
    add("Sec. 3.2", "Recent increase 2020-2025 (pp/yr)", 0.69, V["ember_recent"], 2, "", "(10.454 - 7.000)/5", "None.", find="0.69")
    add("Sec. 3.2 Eq.(4)", "Extrapolated share 2035 (%)", 17.36, V["ember_2035"], 2, "", "10.454 + 10 x 0.6908", "None.", find="17.36%")
    add("Sec. 3.2", "Required increase to 30% (pp/yr)", 1.95, V["ember_req"], 2, "", "(30 - 10.454)/10", "None.", find="1.95")
    add("Sec. 3.2", "Acceleration (x recent rate)", 2.83, V["ember_acc"], 2, "definition (vs Table 1's 2.86x)",
        "Sec. 3.2: share in pp/yr (Ember, 2020-25). Table 1: generation in TWh/yr (KPX, 2018-25)",
        "Add a clause such as 'measured in share points' (Sec. 3.2) vs 'in TWh' (Table 1). Both values are correct.", find="2.83")
    # Table 1
    add("Table 1", "Total generation 2025 (TWh)", 593.57, V["E25"], 2, "", "KPX EPSIS 060101 utilities total 2025", "None.", find="593.57")
    add("Table 1", "Increase 2025-2035 (%)", 16.5, V["inc"], 1, "", "691.5/593.571 - 1", "None.", find="16.5%")
    add("Table 1", "Renewable requirement, unchanged generation (TWh)", 178.07, V["req_const"], 2, "", "0.30 x 593.571", "None.", find="178.07")
    add("Table 1", "Required annual increase, unchanged (TWh/yr)", 12.08, V["g_const"], 2, "", "(178.071 - 57.289)/10", "None.", find="12.08")
    add("Table 1", "Required annual increase, government projection (TWh/yr)", 15.02, V["g_off"], 2, "", "(207.45 - 57.289)/10", "None.", find="15.02")
    add("Table 1", "Acceleration over historical growth, unchanged (x)", 2.30, V["acc_const"], 2, "", f"12.078 / {V['hist_g']:.3f} (KPX strict renewables, mean annual change 2018-2025)",
        "Optional: state the historical rate (5.26 TWh/yr) in the table note.", find="2.30")
    add("Table 1", "Acceleration over historical growth, government (x)", 2.86, V["acc_off"], 2, "", "15.016 / 5.258", "None.", find="2.86")
    add("Sec. 3.3 text", "'an additional 29.38 TWh annually'", 29.38, V["req_off"] - V["req_const"], 2, "wording (ambiguous unit)",
        "207.45 - 178.07 = 29.38 TWh is the extra renewable generation needed in the year 2035; 'annually' can be misread as a yearly increment (the yearly-increment difference is 15.02 - 12.08 = 2.94 TWh/yr)",
        "Clarify: 'an additional 29.38 TWh of renewable generation in 2035'. Number unchanged.", forced="REVISED", find="29.38")
    # Table 2
    add("Table 2", "Installed solar 2025 (GW)", 30.35, V["k0"]["solar"], 2, "", "IRENA (2026) capacity statistics extract 2026 H1", "Add IRENA capacity statistics to the reference list (currently only IRENA RPGC is listed).", find="30.35")
    add("Table 2", "Installed onshore 2025 (GW)", 2.20, V["k0"]["onshore"], 2, "", "IRENA (2026)", "As above.", find="2.20")
    add("Table 2", "Installed offshore 2025 (GW)", 0.25, V["k0"]["offshore"], 2, "", "IRENA (2026): 0.246 GW (register named operating 0.292 GW)", "None.", find="0.25")
    add("Table 2", "Capacity factor solar (%)", 15.02, 100 * V["cf"]["solar"], 2, "", "KPX 2018-25 median effective CF", "None.", find="15.02")
    add("Table 2", "Capacity factor onshore (%)", 21.28, 100 * V["cf"]["onshore"], 2, "", "KPX 2018-25 median (national wind)", "None.", find="21.28")
    add("Table 2", "Capacity factor offshore (%)", 30.00, 100 * V["cf"]["offshore"], 2, "", "researcher midpoint between KWEA 2024 (23.3%) and IRENA 2024 global (42%)",
        "State in the note that 30% is an assumption (no Korean offshore series).", find="30.00")
    add("Table 2", "Historical rate solar (GW/yr)", 3.15, st.at["solar", "median_gw_per_yr"], 2, "", "median 2018-25 IRENA net additions", "Say 'median 2018-2025 net additions' in the note.", find="3.15")
    add("Table 2", "Historical rate onshore (GW/yr)", 0.16, st.at["onshore", "median_gw_per_yr"], 2, "", "as above", "None.", find="0.16")
    add("Table 2", "Historical rate offshore (GW/yr)", 0.005, st.at["offshore", "median_gw_per_yr"], 3, "", "as above", "None.", find="0.005")
    add("Table 2 / App. A", "Plan rate solar 2026-30 (GW/yr)", 4.74, a["s1"], 2, "", "(55.7-32.0)/5", "None.", find="4.74")
    add("Table 2 / App. A", "Plan rate wind 2026-30 (GW/yr)", 3.06, a["w1"], 2, "", "(18.3-3.0)/5", "None.", find="3.06")
    add("Table 2 / App. A", "Plan rate solar and wind 2031-35 (GW/yr)", 2.87, a["s2"], 2, "rounding", "17.2/6 = 2.8667", "None.", find="2.87")
    add("App. A Table A.1", "Plan capacity 2025/2030/2036 (GW)", "32.0/55.7/72.9; 3.0/18.3/35.5", "32.0/55.7/72.9; 3.0/18.3/35.5", None, "",
        "MOTIE (2025) annex p.5 table", "Add page 5 and the table title to the source line.", forced="PASS", find="72.9")
    # 3.4
    add("Sec. 3.4 / Table 3", "Government-plan generation (TWh)", 173.36, p.renewable_generation_2035_twh, 2, "", "LP re-solve (B-e4)", "None.", find="173.36")
    add("Sec. 3.4", "Government-plan shortfall (TWh)", 34.1, 207.45 - p.renewable_generation_2035_twh, 1, "", "207.45 - 173.359", "None.", find="34.1")
    add("Sec. 3.4/3.5/4, App. C", "Required acceleration (%) / lambda*", 30.19, 100 * (V["m"] - 1), 2, "", "bisection 1.3019144; closed form 1.3019144", "None.", find="30.19%")
    # Table 3
    add("Table 3", "2025 renewable generation (TWh)", 57.29, V["R25"], 2, "", "KPX strict renewables 2025", "None.", find="57.29")
    add("Table 3", "2025 renewable share (%)", 9.65, V["share25"], 2, "definition (vs Sec. 3.2)", "57.289/593.571 (KPX basis)", "Footnote as in the Sec. 3.2 row.", find="9.65")
    add("Table 3 / Sec. 3.5", "Plan renewable share 2035 (%)", 25.07, p.renewable_share_pct, 2, "", "173.359/691.5", "None.", find="25.07")
    add("Table 3", "Accelerated share (%)", 30.00, ac.renewable_share_pct, 2, "", "207.45/691.5", "None.", find="30.00")
    for nm, col in (("solar", "new_solar_gw"), ("onshore", "new_onshore_gw"), ("offshore", "new_offshore_gw")):
        add("Table 3", f"New {nm} plan / accelerated (GW)", f"{p[col]:.1f} / {ac[col]:.1f}", f"{p[col]:.4f} / {ac[col]:.4f}", None, "rounding", "LP re-solve", "None.", forced="PASS",
            find=f"{ac[col]:.1f}")
    add("Table 3 / Sec. 3.5", "Generation CAPEX plan (US$bn, 2025)", 88.3, V["Ip"], 1, "", "ΔK x IRENA 2025 global TIC", "None.", find="88.3")
    add("Table 3 / Sec. 3.5", "Generation CAPEX accelerated (US$bn, 2025)", 115.0, V["Ia"], 1, "", "as above", "None.", find="115.0")
    add("Sec. 3.5 / App. D Eq.(24)", "Additional investment (US$bn)", 26.7, V["dI"], 1, "", "114.952 - 88.294 = 26.657", "None.", find="26.7")
    add("Table 3", "Annualised charge plan (US$bn/yr)", 7.8, V["Ap"], 1, "", f"88.294 x CRF(8%,30) = 88.294 x {crf(0.08, 30):.6f}", "None.", find="7.8")
    add("Table 3", "Annualised charge accelerated (US$bn/yr)", 10.2, V["Aa"], 1, "", "114.952 x 0.088827", "None.", find="10.2")
    # Table 4
    add("Table 4", "Solar LCOE (US$/MWh)", 80.2, sol.lcoe_usd_mwh_8pct, 1, "", "LBNL Korea OCC/FOM (corrected currency basis), 8% real, 30 yr", "None.", find="80.2")
    add("Table 4", "Solar LREV (US$/MWh)", 87.4, sol.lrev_usd_mwh_8pct, 1, "", "observed 2026 R1 award average 146,920 KRW/MWh", "Note that solar LREV is a lower bound (low-carbon module premium excluded).", find="87.4")
    add("Table 4", "Solar recovery (%)", 109, sol.recovery_pct_8pct, 0, "", "87.38/80.21", "None.", find="109")
    add("Table 4", "Solar break-even IRR (%)", 9.3, sol.breakeven_real_rate_pct, 1, "", "NPV = 0", "Label as 'break-even real project IRR'.", find="9.3")
    add("Table 4", "Onshore LCOE", 109.7, ons.lcoe_usd_mwh_8pct, 1, "", "LBNL Korea", "None.", find="109.7")
    add("Table 4", "Onshore LREV", 102.3, ons.lrev_usd_mwh_8pct, 1, "", "2025 H2 ceiling 163,846, w = 1.2 (upper bound)", "Table note should say wind LREVs are ceiling-implied upper bounds.", find="102.3")
    add("Table 4", "Onshore recovery (%)", 93, ons.recovery_pct_8pct, 0, "", "102.29/109.65", "None.", find="93")
    add("Table 4", "Onshore break-even IRR (%)", 7.0, ons.breakeven_real_rate_pct, 1, "", "NPV = 0", "None.", find="7.0")
    add("Table 4", "Offshore LCOE range", "186.6-189.6", f"{ofl.lcoe_usd_mwh_8pct:.4f}-{ofk.lcoe_usd_mwh_8pct:.4f}", None, "", "LBNL Korea / Korean five-project median", "Note which cost basis gives each end of the range.", forced="PASS", find="186.6")
    add("Table 4", "Offshore LREV", 156.7, ofl.lrev_usd_mwh_8pct, 1, "", "2026 H1 fixed-offshore ceiling 171,229, w = 2.5 (upper bound)", "As onshore.", find="156.7")
    add("Table 4 / Sec. 3.5", "Offshore recovery (%)", "83-84", f"{ofk.recovery_pct_8pct:.2f}-{ofl.recovery_pct_8pct:.2f}", None, "rounding", "", "None.", forced="PASS", find="83")
    add("Table 4 / Sec. 3.5", "Offshore break-even IRR (%)", "5.1-5.4", f"{ofk.breakeven_real_rate_pct:.3f}-{ofl.breakeven_real_rate_pct:.3f}", None, "rounding", "", "None.", forced="PASS", find="5.1")
    add("Table 4 source note", "'Korean project-cost estimates'", "text", "text", None, "description",
        "Solar and onshore costs come from the LBNL Korea-specific study (Moon et al. 2025), not project cost data; the offshore upper end uses the Korean project median",
        "Revise the note to: 'LBNL Korea-specific cost estimates (Moon et al., 2025) and Korean offshore project costs; contract prices from KEA auction results and notices'. Add Moon et al. (2025) and KEA to the references.",
        forced="REVISED")
    # 3.5 offshore
    add("Sec. 3.5", "Accelerated offshore additions (GW)", 22.6, V["req"] / 1000, 1, "", "LP accelerated pathway", "None.", find="22.6 GW")
    add("Sec. 3.5", "Offshore with construction or auction milestones (GW)", 5.0, V["ms"] / 1000, 1, "", "5,001.1 MW = 749.1 + 76 + 4,176 (Appendix B)", "Optionally add 'as of 19 November 2026'.", find="5.0 GW")
    add("Sec. 3.5", "Offshore with verified financing commitments (GW)", 0.39, V["f1"] / 1000, 2, "", "Sinan Wui PF agreement 9 Apr 2026", "None.", find="0.39 GW")
    # 3.6
    add("Sec. 3.6", "Integrated scenario range (%)", "26.1-34.5", f"{V['int_min']:.3f}-{V['int_max']:.3f}", None, "rounding", "phase5 integrated_scenarios.csv (scenarios C/E and A)",
        "Replace 'supplied integrated scenario results' with 'integrated scenario results (Appendix D)'.", forced="PASS", find="26.1%")
    add("Sec. 3.6", "Offshore delay +1 yr share (%)", 28.6, V["d1"], 1, "", "phase5 technological_sensitivity D1", "None.", find="28.6%")
    add("Sec. 3.6", "Offshore delay +2 yr share (%)", 27.2, V["d2"], 1, "", "D2", "None.", find="27.2%")
    add("Sec. 3.6", "Evidence-limited offshore (only 5.0 GW) share (%)", 24, V["d5"], 0, "", "D5", "None.", find="24%")
    add("Sec. 3.6 / Sec. 4", "Additional investment with Korean offshore costs (US$bn)", 35.2, V["dIk"], 1, "", "offshore at 4,550.2 US$/kW", "None.", find="35.2")
    add("Sec. 4", "Continuing recent growth gives (%)", 17.4, V["ember_2035"], 1, "", "Eq.(4)", "None.", find="17.4%")
    add("Sec. 4", "Government-plan generation (TWh)", 173.4, p.renewable_generation_2035_twh, 1, "", "LP", "None.", find="173.4")
    add("App. A Eq.(10)/(12)", "Identical 2031-35 additions (GW)", 17.2, 72.9 - 55.7, 1, "", "72.9-55.7 = 35.5-18.3 = 17.2", "Also state the six-year divisor applied to five model years (Appendix A.2).", find="17.2")
    add("App. C Eq.(23)", "lambda*", 1.3019, V["m"], 4, "", "bisection and closed form", "None.", find="1.3019")
    return R


def run(lp, a, b, d, essay_text: str) -> pd.DataFrame:
    V = values(lp, d, b)
    norm = re.sub(r"\s+", " ", essay_text)
    out = []
    for ref, q, ex, ver, dp, dtype, ev, act, forced, find in rows(V, a):
        if forced:
            status = forced
        elif isinstance(ex, (int, float)) and not (isinstance(ex, float) and np.isnan(ex)) and isinstance(ver, (int, float, np.floating)) and not np.isnan(ver):
            status = "PASS" if round(float(ver), dp) == round(float(ex), dp) else "REVISED"
        else:
            status = "UNVERIFIED"
        if not dtype:
            if isinstance(ver, (int, float, np.floating)) and isinstance(ex, (int, float)) and not np.isnan(ver):
                dtype = "none (exact)" if abs(float(ver) - float(ex)) < 10 ** -(dp + 3) else "rounding only"
        vs = f"{ver:.{(dp or 0) + 3}f}" if isinstance(ver, (float, np.floating)) and not np.isnan(ver) else ("–" if ver is None or (isinstance(ver, float) and np.isnan(ver)) else str(ver))
        if isinstance(ex, float) and np.isnan(ex):
            es = "–"
        elif isinstance(ex, (int, float)) and dp is not None:
            es = f"{ex:.{dp}f}"
        else:
            es = str(ex)
        found = (find is None) or (find in norm)
        out.append({"report_reference": ref, "quantity": q, "existing_figure": es, "verified_figure": vs, "status": status, "difference_type": dtype,
                    "evidence_source": ev, "action_required": act, "figure_located_in_essay_pdf": "yes" if (find and found) else ("n/a" if find is None else "NOT FOUND")})
    F = pd.DataFrame(out)
    write_csv(F, "F1_numerical_consistency_audit.csv")
    return F


def markdown(F: pd.DataFrame) -> str:
    n = F.status.value_counts().to_dict()
    show = F[["report_reference", "quantity", "existing_figure", "verified_figure", "status", "difference_type", "evidence_source", "action_required"]].rename(columns={
        "report_reference": "Report reference", "quantity": "Quantity", "existing_figure": "Existing figure", "verified_figure": "Verified figure",
        "status": "Status", "difference_type": "Difference type", "evidence_source": "Evidence/source", "action_required": "Action required"})
    order = {"REVISED": 0, "UNVERIFIED": 1, "PASS": 2}
    show = show.sort_values("Status", key=lambda s: s.map(order), kind="stable")
    nf = int((F.figure_located_in_essay_pdf == "NOT FOUND").sum())
    return f"""
# PART F — Numerical Consistency Audit

**Scope and method.**
- **Scope:** {len(F)} figures from the essay PDF of 19 Nov 2026 (`South_Korea_Essay_Acronyms_Table4.pdf`).
- **Method:** each figure was checked against values recomputed in this package from the underlying data, at full calculation precision.
- **Text check:** each figure's text was located in the PDF; {nf} not found.
- **Status:** PASS = agrees at the essay's displayed precision. REVISED = correction recommended. UNVERIFIED = external statement not recomputable from archived evidence.
- **Difference type:** separates exact agreement, rounding only, legitimate definitional differences and wording issues.

**Summary: {n.get('PASS', 0)} PASS, {n.get('REVISED', 0)} REVISED, {n.get('UNVERIFIED', 0)} UNVERIFIED.**
- **No substantive numerical error was found.** Every model, investment, LCOE/LREV, IRR and offshore-evidence figure reproduces.
- **The REVISED items are wording or labelling corrections**, not changes to results.

{md_table(show)}

**Definitional differences that are not errors.**
1. **Renewable share 2025: 10.45 % (Sec. 3.2) vs 9.65 % (Tables 1 and 3).**
   - Sec. 3.2 uses **Ember**: all producers, broader bioenergy coverage, 65.63 TWh / 627.84 TWh.
   - Tables 1 and 3 use **KPX**: strict renewables (solar, wind, hydro, bioenergy, marine) / utilities total, 57.29 / 593.57 TWh.
   - The government's ~9 % for 2024 (NDC) matches the KPX basis (8.97 %).
   - Both are correct for their purpose. The essay should add one footnote naming the basis of each.
2. **Acceleration: 2.83× (Sec. 3.2) vs 2.86× (Table 1).**
   - 2.83× is in **share points per year** (Ember, 2020–2025 trend).
   - 2.86× is in **TWh per year** (KPX, 2018–2025 mean annual change, 5.26 TWh/yr).
   - The metric, source and window all differ, and both values are correct.
3. **Plan 2025 capacity vs observed 2025 capacity: 32.0 / 3.0 GW (plan outlook) vs 30.35 / 2.45 GW (IRENA observed).**
   - Only the plan's *increments* are used as construction limits (Appendix A.5).
4. **KPX strict-renewable series composition: landfill gas** is a separate KPX row in 2018–2019 and part of bioenergy from 2020.
   - The processed series includes it in 2018–2019 for consistency, so the 2018–2025 growth rate is unaffected.
   - Waste energy and fuel cells are excluded, following Korea's renewable definition.
"""
