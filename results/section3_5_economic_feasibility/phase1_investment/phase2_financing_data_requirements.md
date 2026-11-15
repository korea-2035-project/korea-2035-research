# Evidence needed for Phase Two (not performed)

Phase One quantified **generation capital investment only**. Judging whether that investment is financially
attractive and deliverable needs the following, none of which was analysed here.

| Area | Data needed | Candidate sources | Why it matters |
|---|---|---|---|
| Operating costs | Fixed O&M (USD/kW-yr) by technology; offshore O&M (vessels, port access); insurance; land lease | IRENA RPGC 2025 (full report); LBNL (2026) Korea FOM (PV ~$29, onshore ~$46, fixed offshore ~$105/kW-yr in 2023, Table 3); KPX/KEA | Converts CAPEX into lifetime cost; offshore O&M is material |
| Revenues | SMP price paths; REC prices and multipliers; fixed-price auction contracts (wind/solar competitive bidding results); corporate PPAs; curtailment exposure | KPX market data (SMP), KEA REC market, MOTIE/KEA auction results | Determines cash inflows and the support needed |
| Cost of capital | Debt/equity split, interest rates, equity returns, construction-period financing; policy finance | LBNL (2026) Table 2 (nominal WACC 4.0–4.5%, debt 80%); Sinan Wui financing (KRW 2.89 tn debt / 0.51 tn equity, project register M-SW-5/6); bank reports | Needed for WACC, NPV, IRR and LCOE |
| Construction timing and cash flows | Construction durations by technology; payment milestones; COD slippage | Project register (Phase 2B); LBNL construction finance factors (1.027 PV to 1.073 fixed offshore) | Commissioning-year CAPEX is not cash flow; offshore spending precedes COD |
| Korea-specific CAPEX | Turbine/foundation/vessel costs; grid-connection charges; local-content effects; floating vs fixed share | Project budgets (Sinan Wui, Nakwol, Hanlim, Buan); LBNL OCC; KWEA; developer disclosures | Korean offshore evidence is 1.5–2.1x IRENA's global average |
| System and grid costs | Transmission reinforcement (KEPCO long-term plan), storage (11th Basic Plan: 2.1 GW BESS; 23 GW long-duration need by 2038), curtailment | KEPCO, MOTIE, KPX | Excluded from the generation CAPEX here; potentially large |
| Investment risks | Permitting (Offshore Wind Special Act implementation), grid-access delays (e.g. Honam), supply chain and FX exposure, developer exits | Project register evidence; policy documents | Affects required returns and deliverability |
| Policy and market arrangements | Auction volumes and ceiling prices, RPS obligations, carbon pricing (K-ETS), tax incentives | MOTIE, KEA, Ministry of Environment | Determines who bears the investment and at what return |
| Counterfactual and opportunity cost | Avoided fuel and carbon costs; alternative uses of capital | KPX fuel costs (already archived for 2024), K-ETS prices | Required for any net-benefit assessment |

The Phase One outputs to carry forward are `annual_capex.csv` (commissioning-year CAPEX by technology and year) and
`scenario_capacity_comparison.csv`.
