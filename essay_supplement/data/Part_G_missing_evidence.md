# PART G — Missing Evidence

| Item | Why it is missing / not verified | Evidence needed | Materiality for the essay's conclusions |
|---|---|---|---|
| Kwak et al. (2025) '35 % by 2036' figure | The paper is not archived in the repository and was not re-read | Page / figure / table reference from the paper | Low: literature context only |
| Jeonnam 1 '20-year fixed-price arrangement' financing statement | GWEC (2025) report not archived; the register documents capacity and COD only | Archived GWEC PDF with page number, or the developer's financing announcement | Low: illustrative example |
| Official 2035 values of total and renewable generation in a MOTIE document | Archived MOTIE PDFs give 2030 and 2038; 691.5 / 179.9 TWh for 2035 come from KEEI's compilation of MOTIE data | The MOTIE full plan table with annual values, or cite KEEI (2026) p.8 | Low: the value is consistent with plan points; citation only |
| Annual government construction ceilings | Not published; the plan gives capacity levels for 2025/2030/2036 only | Annual deployment targets, if MOTIE/MCEE publish them | Medium: limits are averages (Appendix A.7) |
| Onshore/offshore split of the plan's wind outlook | The plan reports combined wind only | Disaggregated plan figures | Medium: the split is a model outcome (Appendix A.4) |
| Korean offshore wind capacity factor | No Korean offshore generation series (fleet < 0.3 GW) | Measured CFs of Korean offshore farms (e.g. Southwest 1, Tamra, Jeonnam 1) | Medium: 0.30 is a labelled assumption; sensitivity 0.233-0.42 is reported in Sec. 3.6 |
| Awarded onshore and offshore wind contract prices | KEA publishes ceilings and averages for solar only; wind award prices are not public | Published award prices or average bids | Medium: wind LREVs are upper bounds, so recovery could be lower |
| Financing status of 3,251.1 MW (F2b) and 1,360 MW (F2a) offshore | No public financing documents; arranger mandates and frameworks only | Lender announcements, financial close notices, DART filings | High for delivery confidence, but NOT evidence of absent financing |
| Formal financial close for Sinan Wui | PF loan agreement signed 9 Apr 2026; close not formally announced | Lender or sponsor close announcement | Low: commitment already documented |
| Gochang construction start | Start announced 12 Nov 2026; not yet confirmed | Construction progress report | Low |
| Korean offshore project cost scopes | Mixed scopes (announced budgets vs actual spend; grid inclusion unclear); 2026 publications treated as 2025 KRW | Itemised project cost data | Medium for the US$35.2bn sensitivity |
| Tax, degradation, decommissioning, grid-reinforcement costs | Not modelled (stylised pre-tax LCOE) | Korean tax parameters; grid cost allocation | Medium: break-even IRR is pre-tax and unlevered |
| Hourly / network feasibility of 30 % | Annual model only; PyPSA-Korea baseline failed network validation | Validated hourly network model | High for system feasibility; outside the annual-model claims |
| SciPy declared as a dependency | Required by the LP but not listed in pyproject.toml / environment.yml | Add scipy>=1.11 | Low: reproducibility hygiene |
| Redistribution rights for KPX and IRENA data | Not confirmed; KPX raw CSVs are git-ignored | Licence confirmation | Low for the essay; matters for public release |
| Second-machine reproduction | Fresh-clone test run on the author's machine only | Run on a second machine / CI | Low |
| Missing references in the essay's bibliography | IRENA capacity statistics, Moon et al. (2025), KEA auction documents, MOTIE REC-weight annex, OECD CPI/FX, KPX SMP, KEEI (2026) and GEM trackers are used but not listed | Add the entries (Part A source list gives details) | Medium: academic completeness, not results |
| Moon et al. citation form | Repository copy is an LBNL report PDF (2026-08); the model register cites Energy Strategy Reviews 62:101897 (2025) | Confirm that section and table numbers match the journal version | Low |
| Essay Appendix C 'verified Python source code' | Full code is preserved in this package (code/); the essay should cite the repository commit rather than reprint ~1,000 lines | Public repository URL with commit hash (none exists yet) | Low |

**Overall.**
- **Conclusions unaffected.** None of the gaps changes the essay's numerical conclusions.
- **Uncertainty already represented.** The material gaps are reflected in the qualified conclusion:
  - unobservable financing for most offshore capacity;
  - unpublished wind award prices;
  - the assumed offshore capacity factor;
  - the absence of hourly or network validation.
- **Bibliography.** The most important *editorial* gap is the missing entries for the sources used in Tables 2–4 and Appendix D.
