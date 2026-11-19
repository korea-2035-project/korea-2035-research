"""Part A (evidence inventory), Part G (missing evidence), publication-ready appendix tables and README."""
from __future__ import annotations

import pandas as pd

from pkg_common import AS_OF, ESSAY_PDF, ESSAY_TEX, REPO, git, last_commit, md_table, sha256, write_csv

INVENTORY = [
    # (category, path, role, authority)
    ("Essay", str(ESSAY_PDF), "Latest essay PDF (19 Nov 2026), the document audited in Part F", "AUTHORITATIVE (audit target)"),
    ("Essay", str(ESSAY_TEX), "Overleaf source of an earlier essay version (SHA prefix a2803418); not modified", "CONTEXT (not modified)"),
    ("Model code", "src/korea2035/integrated/optimise.py", "Annual LP (HiGHS), revision 94bffbe", "AUTHORITATIVE"),
    ("Model code", "src/korea2035/integrated/data.py", "LP inputs: K0, CF, h, construction limits, eligible projects", "AUTHORITATIVE"),
    ("Model code", "src/korea2035/integrated/analysis.py", "Scenario definitions (DEPLOY, make)", "AUTHORITATIVE"),
    ("Model code", "scripts/run_integrated_assessment.py", "LP runner", "AUTHORITATIVE"),
    ("Model code", "scripts/economics/phase1_investment.py", "lambda* refinement (1.3019144) and investment", "AUTHORITATIVE"),
    ("Model code", "scripts/economics/phase3_lcoe.py; phase3_revenue_benchmarks.py; phase3_offshore_delivery.py", "Corrected LCOE / LREV / IRR / offshore register (c9f04a9)", "AUTHORITATIVE"),
    ("Model code", "scripts/phase5_uncertainty.py", "Section 3.6 uncertainty scenarios", "AUTHORITATIVE"),
    ("Model code", "audit/economic_feasibility_2026-11/scripts/", "Independent economic audit (d8b816b); used here for recomputation", "INDEPENDENT CHECK"),
    ("Model code", "src/korea2035/phase3a, phase3b; pypsa_korea/; scripts/stage1_pypsa_audit.py", "Earlier diagnostics and the PyPSA-Korea adaptation (network validation failed)", "NOT USED for essay results"),
    ("Data (raw)", "data/raw/kpx/*.csv", "KPX EPSIS generation by source and by energy, 2000-2025 (git-ignored; re-downloadable)", "AUTHORITATIVE"),
    ("Data (raw)", "data/raw/irena/ (IRENA statistics extract 2026 H1)", "Installed capacity", "AUTHORITATIVE"),
    ("Data (raw)", "data/raw/ember/", "Ember yearly electricity data", "AUTHORITATIVE (Sec. 3.2)"),
    ("Data (processed)", "data/processed/korea_historical_baseline_2000_2025.csv; korea_capacity_2000_2025.csv; cross_source_discrepancies.csv", "Phase 1 processed baseline", "AUTHORITATIVE"),
    ("Data (evidence)", "data/phase2/evidence/manual_evidence.csv; data/processed/phase2/2026-11-2b/policy_references.csv", "11th Basic Plan capacity outlook (M-BP-*)", "AUTHORITATIVE"),
    ("Data (evidence)", "data/phase3b/evidence/evidence_phase3b.csv", "2035 total generation 691.5 TWh (KEEI p.8)", "AUTHORITATIVE"),
    ("Project register", "data/processed/phase2/2026-11-2b/ (projects, evidence_ledger, milestones, scenario_project_assignments, project_costs)", "Register snapshot 10 Nov 2026 (Phase 2B)", "AUTHORITATIVE"),
    ("Project register", "results/phase2/2026-11-2b/phase2b/project_classification.csv", "Delivery and verification classes", "AUTHORITATIVE"),
    ("Project register", "data/economics/phase3/offshore_status_update_2026-11-19.csv", "19 Nov 2026 offshore status overlay (12 projects)", "AUTHORITATIVE (latest)"),
    ("Project register", "data/processed/phase2/2026-11/ and 2026-11-audit/; results/phase2/2026-11*/ (non-2b)", "Earlier register versions", "SUPERSEDED by 2026-11-2b"),
    ("Model outputs", "results/section3_3_capacity_feasibility/scenario_comparison.csv; figure_data.csv", "Four Section 3.4 scenarios (Figure 2)", "AUTHORITATIVE"),
    ("Model outputs", "results/section3_4_model_documentation/", "Formulation, parameter register, construction limits, fresh-clone check", "AUTHORITATIVE"),
    ("Model outputs", "results/section3_5_economic_feasibility/phase1_investment/", "Investment (Table 3, D.1, D.5)", "AUTHORITATIVE"),
    ("Model outputs", "results/section3_5_economic_feasibility/phase3_revenue_lcoe_delivery/ (top level + correction_2026-11/)", "Corrected LCOE / LREV / IRR / offshore evidence (c9f04a9)", "AUTHORITATIVE"),
    ("Model outputs", "results/section3_5_economic_feasibility/phase3_revenue_lcoe_delivery/archive/pre_correction_d8b816b/", "Pre-correction outputs (US-CPI LBNL conversion)", "SUPERSEDED - do not use"),
    ("Model outputs", "results/section3_5_economic_feasibility/phase3_revenue_lcoe_delivery/essay_integration/; report.md; section3_5_proposed.md; table3_proposed.md", "Pre-correction essay drafts", "SUPERSEDED figures (banners added)"),
    ("Model outputs", "results/phase3_integrated_assessment/ (capex_bn_usd2024 columns)", "LP-internal indicative capital at IRENA 2024 costs (USD 88.63bn)", "NOT USED in essay (2024 USD)"),
    ("Model outputs", "results/phase5_integrated_uncertainty/", "Section 3.6 scenarios (26.1-34.5 %, delays, costs)", "AUTHORITATIVE"),
    ("Model outputs", "results/section3_1_historical_trend/growth_calculations.csv", "Section 3.2 Ember calculations", "AUTHORITATIVE"),
    ("Model outputs", "results/section3_5_pypsa_korea_integration/", "PyPSA-Korea adaptation; did not pass network validation", "NOT USED for claims"),
    ("Audit", "audit/economic_feasibility_2026-11/", "Independent economic audit (d8b816b)", "INDEPENDENT CHECK (not modified)"),
]

SOURCES = [
    ("MOTIE (2025) 11th Basic Plan annex: renewable capacity outlook", "Ministry of Trade, Industry and Energy", "2025-02-21", "p.5 table '11차 전기본 재생에너지 보급전망 (단위: GW)'",
     "https://www.motir.go.kr/attach/down/095a2dda9c864e1d90d751f7668a1117/fcb25bf4e6a063fd16f073fb33c181d7/13055e35ba7465cb478c5b4be490c5a8", "Appendix A; Tables 2, A.1"),
    ("MOTIE (2025) 11th Basic Plan reference: generation by source", "MOTIE", "2025-02-21", "p.6 table (2023, 2030, 2038)",
     "https://www.motir.go.kr/attach/down/095a2dda9c864e1d90d751f7668a1117/fcb25bf4e6a063fd16f073fb33c181d7/9a9db098b587ee18b321c826f3707a49", "context"),
    ("KEEI (2026) World Energy Market Insight 26-9", "Korea Energy Economics Institute", "2026-05-18", "p.8 table (2035: 691.5 TWh total; 179.9 TWh renewable), compiled from MOTIE (2025)",
     "https://www.keei.re.kr/pdfOpen.es?bid=0014&list_no=127445&seq=1", "Eq.(3); Sec. 2; Tables 1, 3"),
    ("Republic of Korea (2025) 2035 NDC", "UNFCCC", "2025-12", "p.2 ('around 9% in 2024 ... at least 30% by 2035')",
     "https://unfccc.int/sites/default/files/2025-12/The%20Republic%20of%20Koreas%202035%20NDC.pdf", "Sec. 1"),
    ("KPX EPSIS annual generation by source (060101) and by energy (060102)", "Korea Power Exchange", "accessed 2026-11-09", "menus 060101, 060102",
     "https://epsis.kpx.or.kr/epsisnew/selectMain.do?locale=eng", "Tables 1-3; CFs"),
    ("KPX EPSIS monthly SMP (040201)", "Korea Power Exchange", "accessed 2026-11", "menu 040201, mainland SMP", "https://epsis.kpx.or.kr", "D.3 post-contract revenue"),
    ("Ember Yearly Electricity Data", "Ember", "accessed 2026-11-09", "KOR generation by source", "https://ember-energy.org/data/yearly-electricity-data/", "Sec. 3.2, Fig. 1"),
    ("IRENA (2026) Renewable Capacity Statistics 2026 (statistics extract 2026 H1)", "IRENA", "2026", "IRENASTAT Electricity Installed Capacity (MW), KOR",
     "https://www.irena.org/Data/Downloads/IRENASTAT", "Table 2; K0; historical rates (NOT in essay reference list)"),
    ("IRENA (2026) Renewable Power Generation Costs in 2025: Executive Summary", "IRENA", "2026-07", "Figure S1, p.6 (667 / 976 / 2,931 USD/kW)",
     "https://www.irena.org/-/media/Files/IRENA/Agency/Publication/2026/Jul/IRENA_TEC_RPGC_2025_Executive_summary_2026.pdf", "Table 3; D.1"),
    ("Moon, Baik & Park (2025) Assessing the levelized cost of energy in South Korea", "Energy Strategy Reviews 62:101897 / LBNL", "2025 (LBNL repository copy 2026-08)",
     "sec. 3.4.3 (OCC), Table 3 (FOM), Table 2 (life, CFF), sec. 3.4.10 (1,218.36 KRW/USD)", "https://doi.org/10.1016/j.esr.2025.101897 ; https://eta-publications.lbl.gov/sites/default/files/2026-08/assessing_the_levelized_cost_of_energy_in_south_korea.pdf",
     "Table 4; D.2 (NOT in essay reference list)"),
    ("KEA (2026) 2026 R1 solar fixed-price auction results", "Korea Energy Agency", "2026-09-29", "p.1 (award average 146,920 KRW/MWh)",
     "https://www.knrec.or.kr/biz/file/File_down.do?no=7166&gubun=1&kinds=notice", "D.3 (NOT in reference list)"),
    ("KEA (2025) 2025 H2 wind auction notice (2025-18)", "Korea Energy Agency", "2025-11-17", "onshore ceiling 163,846 KRW/MWh",
     "https://www.knrec.or.kr/biz/file/File_down.do?no=6063&gubun=1&kinds=notice", "D.3"),
    ("KEA (2026) 2026 H1 wind auction notice (2026-3)", "Korea Energy Agency", "2026-03-30", "fixed offshore ceiling 171,229; base SMP 86,350 (p.17, p.26); 20-yr term (p.27)",
     "https://www.knrec.or.kr/biz/file/File_down.do?no=6365&gubun=1&kinds=notice", "D.3"),
    ("MOTIE (2025) RPS guideline Annex 2: REC weights (notice 2025-79)", "MOTIE via law.go.kr", "2025-05-20", "Annex 2", "https://www.law.go.kr/LSW/flDownload.do?flSeq=152252919", "D.3"),
    ("OECD CPI Korea (2015=100), annual", "OECD", "as served 2026-11", "2023: 117.6354; 2025: 122.9221",
     "https://sdmx.oecd.org/public/rest/data/OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL,1.0/KOR.A.N.CPI.IX._T.N._Z", "D.2 conversion"),
    ("OECD National Accounts Table 4: exchange rates, Korea", "OECD", "as served 2026-11", "EXC_A 2025 = 1,422.44 KRW/USD",
     "https://sdmx.oecd.org/public/rest/data/OECD.SDD.NAD,DSD_NAMAIN10@DF_TABLE4,2.0/A.KOR..........", "D.2 conversion"),
    ("Global Energy Monitor wind and solar power trackers (Feb 2026)", "GEM", "2026-02", "Korea rows", "https://globalenergymonitor.org", "Appendix B register"),
    ("Project-level press and official releases (Sinan Wui, Nakwol, Gochang, Wandogeumil, Geumodo, Anma, Taean, Haeuli, Hanbit, Firefly)", "various", "2023-2026",
     "see data/B1_project_register_full.csv and the 19 Nov 2026 overlay", "per-project URLs", "Appendix B; Sec. 3.5"),
    ("Kwak et al. (2025) PyPSA-Korea", "Energy Reports 13:5677-5691", "2025", "35 % by 2036 claim", "https://doi.org/10.1016/j.egyr.2025.05.018", "Sec. 2 (not re-checked)"),
    ("GWEC (2025) Innovative Finance Mechanisms for Southeast Asia's Offshore Wind", "GWEC", "2025-11-14", "Jeonnam 1 example", "see essay reference list", "Sec. 2 (not archived)"),
]

MISSING = [
    ("Kwak et al. (2025) '35 % by 2036' figure", "The paper is not archived in the repository and was not re-read", "Page / figure / table reference from the paper", "Low: literature context only"),
    ("Jeonnam 1 '20-year fixed-price arrangement' financing statement", "GWEC (2025) report not archived; the register documents capacity and COD only", "Archived GWEC PDF with page number, or the developer's financing announcement", "Low: illustrative example"),
    ("Official 2035 values of total and renewable generation in a MOTIE document", "Archived MOTIE PDFs give 2030 and 2038; 691.5 / 179.9 TWh for 2035 come from KEEI's compilation of MOTIE data", "The MOTIE full plan table with annual values, or cite KEEI (2026) p.8", "Low: the value is consistent with plan points; citation only"),
    ("Annual government construction ceilings", "Not published; the plan gives capacity levels for 2025/2030/2036 only", "Annual deployment targets, if MOTIE/MCEE publish them", "Medium: limits are averages (Appendix A.7)"),
    ("Onshore/offshore split of the plan's wind outlook", "The plan reports combined wind only", "Disaggregated plan figures", "Medium: the split is a model outcome (Appendix A.4)"),
    ("Korean offshore wind capacity factor", "No Korean offshore generation series (fleet < 0.3 GW)", "Measured CFs of Korean offshore farms (e.g. Southwest 1, Tamra, Jeonnam 1)", "Medium: 0.30 is a labelled assumption; sensitivity 0.233-0.42 is reported in Sec. 3.6"),
    ("Awarded onshore and offshore wind contract prices", "KEA publishes ceilings and averages for solar only; wind award prices are not public", "Published award prices or average bids", "Medium: wind LREVs are upper bounds, so recovery could be lower"),
    ("Financing status of 3,251.1 MW (F2b) and 1,360 MW (F2a) offshore", "No public financing documents; arranger mandates and frameworks only", "Lender announcements, financial close notices, DART filings", "High for delivery confidence, but NOT evidence of absent financing"),
    ("Formal financial close for Sinan Wui", "PF loan agreement signed 9 Apr 2026; close not formally announced", "Lender or sponsor close announcement", "Low: commitment already documented"),
    ("Gochang construction start", "Start announced 12 Nov 2026; not yet confirmed", "Construction progress report", "Low"),
    ("Korean offshore project cost scopes", "Mixed scopes (announced budgets vs actual spend; grid inclusion unclear); 2026 publications treated as 2025 KRW", "Itemised project cost data", "Medium for the US$35.2bn sensitivity"),
    ("Tax, degradation, decommissioning, grid-reinforcement costs", "Not modelled (stylised pre-tax LCOE)", "Korean tax parameters; grid cost allocation", "Medium: break-even IRR is pre-tax and unlevered"),
    ("Hourly / network feasibility of 30 %", "Annual model only; PyPSA-Korea baseline failed network validation", "Validated hourly network model", "High for system feasibility; outside the annual-model claims"),
    ("SciPy declared as a dependency", "Required by the LP but not listed in pyproject.toml / environment.yml", "Add scipy>=1.11", "Low: reproducibility hygiene"),
    ("Redistribution rights for KPX and IRENA data", "Not confirmed; KPX raw CSVs are git-ignored", "Licence confirmation", "Low for the essay; matters for public release"),
    ("Second-machine reproduction", "Fresh-clone test run on the author's machine only", "Run on a second machine / CI", "Low"),
    ("Missing references in the essay's bibliography", "IRENA capacity statistics, Moon et al. (2025), KEA auction documents, MOTIE REC-weight annex, OECD CPI/FX, KPX SMP, KEEI (2026) and GEM trackers are used but not listed", "Add the entries (Part A source list gives details)", "Medium: academic completeness, not results"),
    ("Moon et al. citation form", "Repository copy is an LBNL report PDF (2026-08); the model register cites Energy Strategy Reviews 62:101897 (2025)", "Confirm that section and table numbers match the journal version", "Low"),
    ("Essay Appendix C 'verified Python source code'", "Full code is preserved in this package (code/); the essay should cite the repository commit rather than reprint ~1,000 lines", "Public repository URL with commit hash (none exists yet)", "Low"),
]


def inventory() -> pd.DataFrame:
    rows = []
    for cat, path, role, auth in INVENTORY:
        p = REPO / path.split(";")[0].split(" (")[0].strip() if not path.startswith("/") else None
        sha = ""
        if path.startswith("/"):
            from pathlib import Path
            pp = Path(path)
            sha = sha256(pp)[:16] if pp.exists() else "MISSING"
            commit = "outside repo"
        else:
            commit = last_commit(path.split(";")[0].split(" (")[0].strip()) if p is not None else ""
            if p is not None and p.is_file():
                sha = sha256(p)[:16]
        rows.append({"category": cat, "path": path, "role": role, "authority": auth, "last_commit": commit, "sha256_prefix": sha})
    return pd.DataFrame(rows)


def part_a(inv: pd.DataFrame) -> str:
    src = pd.DataFrame(SOURCES, columns=["Source", "Publisher", "Date", "Page / table", "URL", "Used for"])
    write_csv(src, "A0_external_sources.csv")
    head = git("rev-parse", "--short", "HEAD")
    return f"""
# PART A — Evidence and Data Inventory

**Repository and audit target.**
- **Repository:** `korea-2035-research`. Package built at commit `{head}` plus this package's commit.
- **As of:** {AS_OF}.
- **Audit target:** the essay PDF `South_Korea_Essay_Acronyms_Table4.pdf` (19 Nov 2026). Its Appendices B, C.2 and C.3 are placeholders.

**Authority labels.**
- **AUTHORITATIVE:** produced the essay's reported figures.
- **INDEPENDENT CHECK:** recomputes them separately.
- **SUPERSEDED:** must not be used.
- **NOT USED:** exists but does not support any essay claim.

{md_table(inv)}

**Model versions.**
- **Annual LP:** code revision `94bffbe`, unchanged since.
- **λ\\*:** refined in `phase1_investment.py`.
- **Economic model:** corrected in commit `c9f04a9`, which fixed the LBNL currency conversion and added the 19 Nov 2026 offshore overlay. It was independently audited in `d8b816b`.
- **Pre-correction values:** none of them is used in this package.

## External source documents

{md_table(src)}

**Classification of results used in Parts B–F.**
- **Independently calculated** (this package or the audit): construction rates, λ\\* closed form, investment, LCOE / LREV / IRR, offshore totals.
- **Modelled** (LP): scenario generation and capacities.
- **Compiled from public records:** the project register and its status and financing classes.
- **Reported by external sources:** plan capacities, IRENA costs, LBNL costs, auction prices, NDC statement, literature claims.
"""


def part_g() -> str:
    m = pd.DataFrame(MISSING, columns=["Item", "Why it is missing / not verified", "Evidence needed", "Materiality for the essay's conclusions"])
    write_csv(m, "G1_missing_evidence.csv")
    return f"""
# PART G — Missing Evidence

{md_table(m)}

**Overall.**
- **Conclusions unaffected.** None of the gaps changes the essay's numerical conclusions.
- **Uncertainty already represented.** The material gaps are reflected in the qualified conclusion:
  - unobservable financing for most offshore capacity;
  - unpublished wind award prices;
  - the assumed offshore capacity factor;
  - the absence of hourly or network validation.
- **Bibliography.** The most important *editorial* gap is the missing entries for the sources used in Tables 2–4 and Appendix D.
"""


def publication_tables(a: dict, b: dict, c: dict, d: dict) -> str:
    T = a["T"][a["T"].year.isin([2025, 2030, 2036])]
    A1 = pd.DataFrame({"Year": T.year, "Solar PV (GW)": T.solar_pv_gw.map("{:.1f}".format), "Wind, combined (GW)": T.wind_combined_gw.map("{:.1f}".format)})
    A2 = pd.DataFrame([
        ["Solar PV", "2026–2030", "(55.7 − 32.0) / 5", "4.74"], ["Solar PV", "2031–2035", "(72.9 − 55.7) / 6", "2.87"],
        ["Wind (onshore + offshore)", "2026–2030", "(18.3 − 3.0) / 5", "3.06"], ["Wind (onshore + offshore)", "2031–2035", "(35.5 − 18.3) / 6", "2.87"]],
        columns=["Group", "Period", "Calculation (GW)", "Limit (GW/yr)"])
    st = a["stats"].set_index("technology")
    A3 = pd.DataFrame([[t.capitalize() if t != "solar" else "Solar PV", f"{st.at[t,'median_gw_per_yr']:.3f}", f"{st.at[t,'peak_gw_per_yr']:.3f}"] for t in ("solar", "onshore", "offshore")],
                      columns=["Technology", "Median net additions 2018–25 (GW/yr)", "Peak (GW/yr)"])
    A4 = pd.DataFrame([["Fixed generation C0 (TWh)", f"{c['closed_form']['C0']:.2f}"], ["Generation per unit of plan-rate construction S (TWh)", f"{c['closed_form']['S']:.2f}"],
                       ["Government-plan generation C0 + S (TWh)", f"{c['closed_form']['R1']:.2f}"], ["Required generation (TWh)", "207.45"],
                       ["λ* = (207.45 − C0) / S", f"{c['closed_form']['m_star']:.4f}"], ["Required increase in construction limits", f"{100*(c['closed_form']['m_star']-1):.2f} %"]],
                      columns=["Quantity", "Value"])
    off = b["off"].copy()
    off["Stage"] = off["stage"].str.replace(r"^\d ", "", regex=True).str.replace(" (not yet confirmed)", "", regex=False)
    off["Financing"] = off["financing_class_2026_11_19"].str.replace("financing commitment documented", "commitment documented").str.replace(" financing only", "")
    B1 = off[["project_name", "new_capacity_mw", "Stage", "award_date", "Financing"]].rename(columns={"project_name": "Project", "new_capacity_mw": "MW", "award_date": "Award"})
    B1["MW"] = B1["MW"].map("{:,.1f}".format)
    rec = b["recon"]
    g = lambda s: rec.loc[rec["item"].str.strip().str.startswith(s), "mw"].iloc[0]
    B2 = pd.DataFrame([["Accelerated offshore additions required, 2026–2035", f"{g('Accelerated'):,.1f}"], ["Construction confirmed", f"{g('Construction confirmed'):,.1f}"],
                       ["Construction start announced", f"{g('Construction start'):,.1f}"], ["Auction award only", f"{g('Auction award only'):,.1f}"],
                       ["Total with construction or auction milestones", f"{g('Projects with'):,.1f}"], ["  Financing commitment documented (F1)", f"{g('F1'):,.1f}"],
                       ["  Preparatory financing only (F2a)", f"{g('F2a'):,.1f}"], ["  Financing not publicly verified (F2b)", f"{g('F2b'):,.1f}"],
                       ["Failed award, excluded (Firefly)", f"{g('Failed'):,.1f}"]], columns=["Category (as of 19 Nov 2026)", "MW"])
    S = c["S"]
    C1 = pd.DataFrame({"Scenario": S.scenario.str[2:], "RE generation (TWh)": S.renewable_generation_2035_twh.map("{:.2f}".format),
                       "Share (%)": S.renewable_share_pct.map("{:.2f}".format), "New solar (GW)": S.new_solar_gw.map("{:.1f}".format),
                       "New onshore (GW)": S.new_onshore_gw.map("{:.1f}".format), "New offshore (GW)": S.new_offshore_gw.map("{:.1f}".format),
                       "Shortfall (TWh)": S.shortfall_vs_207_45_twh.clip(lower=0).map("{:.2f}".format)})
    inv = d["inv"]
    gl = inv[inv.cost_basis.str.startswith("IRENA 2025 global")]
    D1 = pd.DataFrame({"Technology": gl.technology, "Cost (US$/kW)": gl.installed_cost_usd_per_kw_2025.map(lambda v: "–" if pd.isna(v) else f"{v:,.0f}"),
                       "ΔK plan (GW)": gl.plan_new_gw.map("{:.1f}".format), "ΔK accelerated (GW)": gl.accelerated_new_gw.map("{:.1f}".format),
                       "Plan (US$bn)": gl.plan_capex_usd_bn.map("{:.1f}".format), "Accelerated (US$bn)": gl.accelerated_capex_usd_bn.map("{:.1f}".format),
                       "Additional (US$bn)": gl.additional_capex_usd_bn.map("{:.1f}".format)})
    E = d["E"]
    k = E[E.cost_set.isin(["LBNL-Korea", "Korean-median"])]
    D2 = pd.DataFrame({"Technology": k.technology + k.cost_set.map({"LBNL-Korea": "", "Korean-median": " (Korean project median)"}),
                       "CAPEX (US$/kW)": k.capex_usd_per_kw_2025.map("{:,.0f}".format), "FOM (US$/kW-yr)": k.fom_usd_per_kw_yr_2025.map("{:.1f}".format),
                       "CF": k.capacity_factor.map("{:.3f}".format), "LCOE": k.lcoe_usd_mwh_8pct.map("{:.1f}".format), "LREV": k.lrev_usd_mwh_8pct.map("{:.1f}".format),
                       "Recovery (%)": k.recovery_pct_8pct.map("{:.0f}".format), "Break-even real IRR (%)": k.breakeven_real_rate_pct.map("{:.1f}".format)})
    D3 = pd.DataFrame([["Solar PV", "Observed award average (2026 R1)", "146,920", "1.0", f"{d['rc']['solar'][1]:,.0f}"],
                       ["Onshore wind", "Ceiling (2025 H2), upper bound", "163,846", "1.2", f"{d['rc']['onshore'][1]:,.0f}"],
                       ["Offshore wind", "Fixed-offshore ceiling (2026 H1), upper bound", "171,229", "2.5", f"{d['rc']['offshore'][1]:,.0f}"]],
                      columns=["Technology", "Price basis", "Bid/ceiling (KRW/MWh)", "REC weight", "Contract price (KRW/MWh, nominal)"])
    kr = inv[inv.cost_basis.str.contains("Korean")]
    D4 = pd.DataFrame([["Offshore installed cost (US$/kW)", "2,931", f"{d['kmed']:,.0f}"],
                       ["Plan CAPEX (US$bn)", f"{gl.iloc[3].plan_capex_usd_bn:.1f}", f"{kr.iloc[3].plan_capex_usd_bn:.1f}"],
                       ["Accelerated CAPEX (US$bn)", f"{gl.iloc[3].accelerated_capex_usd_bn:.1f}", f"{kr.iloc[3].accelerated_capex_usd_bn:.1f}"],
                       ["Additional investment (US$bn)", f"{gl.iloc[3].additional_capex_usd_bn:.1f}", f"{kr.iloc[3].additional_capex_usd_bn:.1f}"]],
                      columns=["Quantity (2025 US$)", "IRENA global", "Korean offshore median"])
    return f"""
# Publication-ready appendix tables (concise; for conversion to LaTeX)

Each table stands alone. Full-precision data are in `data/`, and the derivations are in Parts B–E.

## Table A.1 Projected renewable capacity in the 11th Basic Plan
{md_table(A1)}

*Source:* MOTIE (2025), *11th Basic Plan for Electricity Supply and Demand (2024–2038)*, annex, p. 5. End-of-year rated capacity; wind = onshore + offshore.

## Table A.2 Annual construction limits derived from the plan
{md_table(A2)}

*Note:* the 2031–2035 limits use the 2030–2036 average (six-year divisor) and are applied to the five model years. These are average net additions, not official ceilings.

## Table A.3 Historical construction rates (2018–2025)
{md_table(A3)}

*Source:* author's calculations from IRENA (2026) *Renewable Capacity Statistics*. Annual net change in end-of-year capacity.

## Table A.4 Derivation of the acceleration factor λ*
{md_table(A4)}

*Note:* closed form, valid because every construction limit binds under plan rates. It agrees with repeated LP solves to within 10⁻⁷.

## Table B.1 Offshore wind projects with construction or auction milestones (status 19 Nov 2026)
{md_table(B1)}

*Source:* author's project register (Appendix B dataset). An auction award is not evidence of financing. "Not publicly verified" does not mean unfinanced.

## Table B.2 Offshore delivery and financing evidence
{md_table(B2)}

## Table C.1 Annual optimisation results, 2035
{md_table(C1)}

*Note:* total generation 691.5 TWh; requirement 207.45 TWh. Annual energy balance only; no hourly or network constraints.

## Table D.1 Generation capital investment (IRENA 2025 global installed costs, 2025 US$)
{md_table(D1)}

*Note:* annualised at 8 % real over 30 years (CRF 0.088827), this gives 7.8 (plan) and 10.2 (accelerated) US$bn/yr.

## Table D.2 LCOE, levelised revenue and cost recovery under Korean cost assumptions (8 % real, 2025 US$/MWh)
{md_table(D2)}

*Note:* LBNL Korea costs (Moon et al., 2025) are converted from 2023 USD via 2023 KRW (1,218.36 KRW/USD), Korean CPI and the 2025 exchange rate (1,422.44 KRW/USD). Wind revenues are ceiling-implied upper bounds; solar revenue excludes the low-carbon module premium. The break-even IRR is a stylised real, pre-tax, unlevered project return.

## Table D.3 Contract-price inputs
{md_table(D3)}

*Note:* contract price = 86,350 + (bid − 86,350) × REC weight. Nominal, fixed for 20 years. Post-contract revenue uses the 2018–2025 mean real SMP.

## Table D.4 Korean offshore cost sensitivity (Section 3.6)
{md_table(D4)}
"""


def readme(F: pd.DataFrame) -> str:
    n = F.status.value_counts().to_dict()
    return f"""
# Verified appendix package for the essay (as of {AS_OF})

*Can South Korea Achieve Its Target of 30% Renewable Electricity Generation by 2035? A Technological and Economic Assessment.*

## Contents
- `Part_A_evidence_inventory.md` lists the authoritative files, the superseded files and the external sources.
- `Part_B_Appendix_A_construction_limits.md` covers the plan rates, historical rates, wind allocation and λ\\*.
- `Part_C_Appendix_B_project_register.md` gives the register summary, the offshore milestones, the 22.6 / 5.0 / 0.39 GW reconciliation and the financing evidence.
- `Part_D_Appendix_C_model_and_reproducibility.md` covers the formulation, the code, the inputs, the re-solved scenarios and the reproduction steps.
- `Part_E_Appendix_D_economics.md` covers investment, LCOE, LREV, recovery, IRR, sensitivity and financing.
- `Part_F_numerical_consistency_audit.md` records {len(F)} figures: {n.get('PASS', 0)} PASS, {n.get('REVISED', 0)} REVISED and {n.get('UNVERIFIED', 0)} UNVERIFIED.
- `Part_G_missing_evidence.md` lists the evidence that is missing.
- `Appendix_tables_publication_ready.md` holds concise tables ready for LaTeX conversion.
- `data/` holds the complete CSV datasets (A*, B*, C*, D*, F*, G*).
- `code/` holds verbatim copies of the model and analysis code, plus this package's scripts. SHA-256 hashes are in `data/C3_code_manifest.csv`.
- `MANIFEST.csv` gives the SHA-256 of every file in the package.

## How to rebuild
```bash
conda activate korea2035
python scripts/appendix_package/build_appendix_package.py
```
The builder is read-only with respect to the research files. It writes only to `results/appendix_package_2026-11-19/` and makes the ZIP archive.

## Rules followed
- No essay, model, dataset or audited calculation was modified.
- No values were invented. Gaps are listed in Part G.
- The corrected economic model (`c9f04a9`) is used; superseded values are not.
- Ceilings are not treated as awards, and arranger mandates are not treated as financial close.
- Missing public financing evidence is never read as absent financing.
"""
