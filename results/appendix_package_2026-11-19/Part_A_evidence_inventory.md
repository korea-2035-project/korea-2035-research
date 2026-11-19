# PART A — Evidence and Data Inventory

**Repository and audit target.**
- **Repository:** `korea-2035-research`. Package built at commit `c9f04a9` plus this package's commit.
- **As of:** 2026-11-19.
- **Audit target:** the essay PDF `South_Korea_Essay_Acronyms_Table4.pdf` (19 Nov 2026). Its Appendices B, C.2 and C.3 are placeholders.

**Authority labels.**
- **AUTHORITATIVE:** produced the essay's reported figures.
- **INDEPENDENT CHECK:** recomputes them separately.
- **SUPERSEDED:** must not be used.
- **NOT USED:** exists but does not support any essay claim.

| category | path | role | authority | last_commit | sha256_prefix |
|---|---|---|---|---|---|
| Essay | /Users/mac/Downloads/South_Korea_Essay_Acronyms_Table4.pdf | Latest essay PDF (19 Nov 2026), the document audited in Part F | AUTHORITATIVE (audit target) | outside repo | 108ddd884b10aafd |
| Essay | /Users/mac/Downloads/South_Korea_2035_Consolidated_Overleaf/main.tex | Overleaf source of an earlier essay version (SHA prefix a2803418); not modified | CONTEXT (not modified) | outside repo | a2803418c52d7b09 |
| Model code | src/korea2035/integrated/optimise.py | Annual LP (HiGHS), revision 94bffbe | AUTHORITATIVE | 94bffbe | adaf890c50fb8b48 |
| Model code | src/korea2035/integrated/data.py | LP inputs: K0, CF, h, construction limits, eligible projects | AUTHORITATIVE | 94bffbe | 3fd3084eee5eb570 |
| Model code | src/korea2035/integrated/analysis.py | Scenario definitions (DEPLOY, make) | AUTHORITATIVE | 94bffbe | de3010770d59f622 |
| Model code | scripts/run_integrated_assessment.py | LP runner | AUTHORITATIVE | 94bffbe | 7d025203470d566b |
| Model code | scripts/economics/phase1_investment.py | lambda* refinement (1.3019144) and investment | AUTHORITATIVE | c28ddf2 | 029bbf4bf022af57 |
| Model code | scripts/economics/phase3_lcoe.py; phase3_revenue_benchmarks.py; phase3_offshore_delivery.py | Corrected LCOE / LREV / IRR / offshore register (c9f04a9) | AUTHORITATIVE | c9f04a9 | c09b655cacf681fb |
| Model code | scripts/phase5_uncertainty.py | Section 3.6 uncertainty scenarios | AUTHORITATIVE | 2f20766 | 48457a047b36a32a |
| Model code | audit/economic_feasibility_2026-11/scripts/ | Independent economic audit (d8b816b); used here for recomputation | INDEPENDENT CHECK | d8b816b | – |
| Model code | src/korea2035/phase3a, phase3b; pypsa_korea/; scripts/stage1_pypsa_audit.py | Earlier diagnostics and the PyPSA-Korea adaptation (network validation failed) | NOT USED for essay results | untracked | – |
| Data (raw) | data/raw/kpx/*.csv | KPX EPSIS generation by source and by energy, 2000-2025 (git-ignored; re-downloadable) | AUTHORITATIVE | untracked | – |
| Data (raw) | data/raw/irena/ (IRENA statistics extract 2026 H1) | Installed capacity | AUTHORITATIVE | 7c9a87c | – |
| Data (raw) | data/raw/ember/ | Ember yearly electricity data | AUTHORITATIVE (Sec. 3.2) | 8c2ad96 | – |
| Data (processed) | data/processed/korea_historical_baseline_2000_2025.csv; korea_capacity_2000_2025.csv; cross_source_discrepancies.csv | Phase 1 processed baseline | AUTHORITATIVE | 7c9a87c | 6011cd0c0b222e07 |
| Data (evidence) | data/phase2/evidence/manual_evidence.csv; data/processed/phase2/2026-11-2b/policy_references.csv | 11th Basic Plan capacity outlook (M-BP-*) | AUTHORITATIVE | 677a8cf | b6dd2a4818b7c5b1 |
| Data (evidence) | data/phase3b/evidence/evidence_phase3b.csv | 2035 total generation 691.5 TWh (KEEI p.8) | AUTHORITATIVE | b2bbfb6 | 84c9a6e28aafea7d |
| Project register | data/processed/phase2/2026-11-2b/ (projects, evidence_ledger, milestones, scenario_project_assignments, project_costs) | Register snapshot 10 Nov 2026 (Phase 2B) | AUTHORITATIVE | 677a8cf | – |
| Project register | results/phase2/2026-11-2b/phase2b/project_classification.csv | Delivery and verification classes | AUTHORITATIVE | 677a8cf | 71beec58a1bd665e |
| Project register | data/economics/phase3/offshore_status_update_2026-11-19.csv | 19 Nov 2026 offshore status overlay (12 projects) | AUTHORITATIVE (latest) | c9f04a9 | b3f0d00e41fb273d |
| Project register | data/processed/phase2/2026-11/ and 2026-11-audit/; results/phase2/2026-11*/ (non-2b) | Earlier register versions | SUPERSEDED by 2026-11-2b | untracked | – |
| Model outputs | results/section3_3_capacity_feasibility/scenario_comparison.csv; figure_data.csv | Four Section 3.4 scenarios (Figure 2) | AUTHORITATIVE | 2ce04c1 | 8604f6ee6eb26ff7 |
| Model outputs | results/section3_4_model_documentation/ | Formulation, parameter register, construction limits, fresh-clone check | AUTHORITATIVE | 8db2f9f | – |
| Model outputs | results/section3_5_economic_feasibility/phase1_investment/ | Investment (Table 3, D.1, D.5) | AUTHORITATIVE | c28ddf2 | – |
| Model outputs | results/section3_5_economic_feasibility/phase3_revenue_lcoe_delivery/ (top level + correction_2026-11/) | Corrected LCOE / LREV / IRR / offshore evidence (c9f04a9) | AUTHORITATIVE | c9f04a9 | – |
| Model outputs | results/section3_5_economic_feasibility/phase3_revenue_lcoe_delivery/archive/pre_correction_d8b816b/ | Pre-correction outputs (US-CPI LBNL conversion) | SUPERSEDED - do not use | c9f04a9 | – |
| Model outputs | results/section3_5_economic_feasibility/phase3_revenue_lcoe_delivery/essay_integration/; report.md; section3_5_proposed.md; table3_proposed.md | Pre-correction essay drafts | SUPERSEDED figures (banners added) | 5cef4cf | – |
| Model outputs | results/phase3_integrated_assessment/ (capex_bn_usd2024 columns) | LP-internal indicative capital at IRENA 2024 costs (USD 88.63bn) | NOT USED in essay (2024 USD) | 94bffbe | – |
| Model outputs | results/phase5_integrated_uncertainty/ | Section 3.6 scenarios (26.1-34.5 %, delays, costs) | AUTHORITATIVE | 2f20766 | – |
| Model outputs | results/section3_1_historical_trend/growth_calculations.csv | Section 3.2 Ember calculations | AUTHORITATIVE | 4e6c05a | d2ec258d7965696c |
| Model outputs | results/section3_5_pypsa_korea_integration/ | PyPSA-Korea adaptation; did not pass network validation | NOT USED for claims | 50cf595 | – |
| Audit | audit/economic_feasibility_2026-11/ | Independent economic audit (d8b816b) | INDEPENDENT CHECK (not modified) | d8b816b | – |

**Model versions.**
- **Annual LP:** code revision `94bffbe`, unchanged since.
- **λ\*:** refined in `phase1_investment.py`.
- **Economic model:** corrected in commit `c9f04a9`, which fixed the LBNL currency conversion and added the 19 Nov 2026 offshore overlay. It was independently audited in `d8b816b`.
- **Pre-correction values:** none of them is used in this package.

## External source documents

| Source | Publisher | Date | Page / table | URL | Used for |
|---|---|---|---|---|---|
| MOTIE (2025) 11th Basic Plan annex: renewable capacity outlook | Ministry of Trade, Industry and Energy | 2025-02-21 | p.5 table '11차 전기본 재생에너지 보급전망 (단위: GW)' | https://www.motir.go.kr/attach/down/095a2dda9c864e1d90d751f7668a1117/fcb25bf4e6a063fd16f073fb33c181d7/13055e35ba7465cb478c5b4be490c5a8 | Appendix A; Tables 2, A.1 |
| MOTIE (2025) 11th Basic Plan reference: generation by source | MOTIE | 2025-02-21 | p.6 table (2023, 2030, 2038) | https://www.motir.go.kr/attach/down/095a2dda9c864e1d90d751f7668a1117/fcb25bf4e6a063fd16f073fb33c181d7/9a9db098b587ee18b321c826f3707a49 | context |
| KEEI (2026) World Energy Market Insight 26-9 | Korea Energy Economics Institute | 2026-05-18 | p.8 table (2035: 691.5 TWh total; 179.9 TWh renewable), compiled from MOTIE (2025) | https://www.keei.re.kr/pdfOpen.es?bid=0014&list_no=127445&seq=1 | Eq.(3); Sec. 2; Tables 1, 3 |
| Republic of Korea (2025) 2035 NDC | UNFCCC | 2025-12 | p.2 ('around 9% in 2024 ... at least 30% by 2035') | https://unfccc.int/sites/default/files/2025-12/The%20Republic%20of%20Koreas%202035%20NDC.pdf | Sec. 1 |
| KPX EPSIS annual generation by source (060101) and by energy (060102) | Korea Power Exchange | accessed 2026-11-09 | menus 060101, 060102 | https://epsis.kpx.or.kr/epsisnew/selectMain.do?locale=eng | Tables 1-3; CFs |
| KPX EPSIS monthly SMP (040201) | Korea Power Exchange | accessed 2026-11 | menu 040201, mainland SMP | https://epsis.kpx.or.kr | D.3 post-contract revenue |
| Ember Yearly Electricity Data | Ember | accessed 2026-11-09 | KOR generation by source | https://ember-energy.org/data/yearly-electricity-data/ | Sec. 3.2, Fig. 1 |
| IRENA (2026) Renewable Capacity Statistics 2026 (statistics extract 2026 H1) | IRENA | 2026 | IRENASTAT Electricity Installed Capacity (MW), KOR | https://www.irena.org/Data/Downloads/IRENASTAT | Table 2; K0; historical rates (NOT in essay reference list) |
| IRENA (2026) Renewable Power Generation Costs in 2025: Executive Summary | IRENA | 2026-07 | Figure S1, p.6 (667 / 976 / 2,931 USD/kW) | https://www.irena.org/-/media/Files/IRENA/Agency/Publication/2026/Jul/IRENA_TEC_RPGC_2025_Executive_summary_2026.pdf | Table 3; D.1 |
| Moon, Baik & Park (2025) Assessing the levelized cost of energy in South Korea | Energy Strategy Reviews 62:101897 / LBNL | 2025 (LBNL repository copy 2026-08) | sec. 3.4.3 (OCC), Table 3 (FOM), Table 2 (life, CFF), sec. 3.4.10 (1,218.36 KRW/USD) | https://doi.org/10.1016/j.esr.2025.101897 ; https://eta-publications.lbl.gov/sites/default/files/2026-08/assessing_the_levelized_cost_of_energy_in_south_korea.pdf | Table 4; D.2 (NOT in essay reference list) |
| KEA (2026) 2026 R1 solar fixed-price auction results | Korea Energy Agency | 2026-09-29 | p.1 (award average 146,920 KRW/MWh) | https://www.knrec.or.kr/biz/file/File_down.do?no=7166&gubun=1&kinds=notice | D.3 (NOT in reference list) |
| KEA (2025) 2025 H2 wind auction notice (2025-18) | Korea Energy Agency | 2025-11-17 | onshore ceiling 163,846 KRW/MWh | https://www.knrec.or.kr/biz/file/File_down.do?no=6063&gubun=1&kinds=notice | D.3 |
| KEA (2026) 2026 H1 wind auction notice (2026-3) | Korea Energy Agency | 2026-03-30 | fixed offshore ceiling 171,229; base SMP 86,350 (p.17, p.26); 20-yr term (p.27) | https://www.knrec.or.kr/biz/file/File_down.do?no=6365&gubun=1&kinds=notice | D.3 |
| MOTIE (2025) RPS guideline Annex 2: REC weights (notice 2025-79) | MOTIE via law.go.kr | 2025-05-20 | Annex 2 | https://www.law.go.kr/LSW/flDownload.do?flSeq=152252919 | D.3 |
| OECD CPI Korea (2015=100), annual | OECD | as served 2026-11 | 2023: 117.6354; 2025: 122.9221 | https://sdmx.oecd.org/public/rest/data/OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL,1.0/KOR.A.N.CPI.IX._T.N._Z | D.2 conversion |
| OECD National Accounts Table 4: exchange rates, Korea | OECD | as served 2026-11 | EXC_A 2025 = 1,422.44 KRW/USD | https://sdmx.oecd.org/public/rest/data/OECD.SDD.NAD,DSD_NAMAIN10@DF_TABLE4,2.0/A.KOR.......... | D.2 conversion |
| Global Energy Monitor wind and solar power trackers (Feb 2026) | GEM | 2026-02 | Korea rows | https://globalenergymonitor.org | Appendix B register |
| Project-level press and official releases (Sinan Wui, Nakwol, Gochang, Wandogeumil, Geumodo, Anma, Taean, Haeuli, Hanbit, Firefly) | various | 2023-2026 | see data/B1_project_register_full.csv and the 19 Nov 2026 overlay | per-project URLs | Appendix B; Sec. 3.5 |
| Kwak et al. (2025) PyPSA-Korea | Energy Reports 13:5677-5691 | 2025 | 35 % by 2036 claim | https://doi.org/10.1016/j.egyr.2025.05.018 | Sec. 2 (not re-checked) |
| GWEC (2025) Innovative Finance Mechanisms for Southeast Asia's Offshore Wind | GWEC | 2025-11-14 | Jeonnam 1 example | see essay reference list | Sec. 2 (not archived) |

**Classification of results used in Parts B–F.**
- **Independently calculated** (this package or the audit): construction rates, λ\* closed form, investment, LCOE / LREV / IRR, offshore totals.
- **Modelled** (LP): scenario generation and capacities.
- **Compiled from public records:** the project register and its status and financing classes.
- **Reported by external sources:** plan capacities, IRENA costs, LBNL costs, auction prices, NDC statement, literature claims.
