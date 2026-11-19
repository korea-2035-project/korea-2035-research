# PART C — Appendix B: Renewable Project Register and Data Provenance

**What this is.** An original, independently compiled register of 386 records:
- **Records:** 372 counted projects/phases, plus 14 duplicate, umbrella or unresolved records kept for transparency.
- **Sources:** government records, generation-company open data, auction results, developer and press reports, and the Global Energy Monitor trackers.
- **Status date:** offshore projects are classified as of **19 Nov 2026**. Other technologies use the register snapshot of 10 Nov 2026.

**Data file.** The complete register, with every requested field (name and alias, technology, location, MW, developer, status, commissioning, auction, financing, construction, eligibility, primary source and verification date), is `data/B1_project_register_full.csv` (39 columns).

**What the register is not.** It is a *record of documented evidence*. It does not forecast delivery.

## B.1 Register summary (counted records only)

| Technology | Development status | Projects | Capacity (MW) |
|---|---|---|---|
| Offshore wind | auction award | 15 | 4,176.0 |
| Offshore wind | construction confirmed | 2 | 754.8 |
| Offshore wind | construction start announced (not yet confirmed) | 1 | 76.0 |
| Offshore wind | no award or construction milestone | 77 | 35,877.1 |
| Offshore wind | operating by 2025 (baseline) | 4 | 286.1 |
| Offshore wind | withdrawn / cancelled / failed award | 59 | 27,979.0 |
| Onshore wind | Cancelled / shelved / withdrawn | 20 | 1,024.8 |
| Onshore wind | Operational by end-2025 | 48 | 1,525.6 |
| Onshore wind | Pipeline (not operating) | 73 | 4,170.4 |
| Onshore wind | Status unknown | 6 | 159.6 |
| Solar PV (utility-scale) | Cancelled / shelved / withdrawn | 18 | 2,043.0 |
| Solar PV (utility-scale) | Operational by end-2025 | 27 | 2,210.3 |
| Solar PV (utility-scale) | Pipeline (not operating) | 18 | 3,183.0 |
| Solar PV (utility-scale) | Status unknown | 2 | 55.0 |
| Wind (on/offshore not identified) | Cancelled / shelved / withdrawn | 1 | 400.0 |
| Wind (on/offshore not identified) | Pipeline (not operating) | 1 | 2,000.0 |

*Note:* "construction confirmed" register capacity (754.8 MW) includes 5.7 MW of Nakwol already operating by end-2025. The new capacity counted against the 2026–2035 requirement is 749.1 MW.

Records not counted (double-counting control):

| Record role | Records | MW (not counted) |
|---|---|---|
| duplicate | 5 | 105.2 |
| umbrella | 3 | 9,200.0 |
| unresolved_member | 6 | 2,001.8 |

**Coverage limits.**
- **Solar.** Utility-scale solar records cover only 7,491 MW, against a national solar stock of 30.3 GW. Most Korean solar is small-scale and is not project-registered. The model therefore represents solar mainly as unnamed capacity.
- **Wind.** The register is most complete for offshore wind, where delivery evidence matters most for the 2035 target.

## B.2 Offshore wind projects with construction or auction milestones (Table B.1 candidate)

| Project | New capacity (MW) | Stage (19 Nov 2026) | Auction award | Financing evidence class | Construction evidence | COD target | Adverse signal |
|---|---|---|---|---|---|---|---|
| Sinan Wui wind farm | 390.0 | construction confirmed | 2023-12-20 | F1 financing commitment documented | construction confirmed 2026-07-16 [overlay; secondary press reporting FSC/KDB ceremony; MCEE construction release (archived)] | 2029-01/2029-02 | – |
| Yeonggwang Nakwol offshore wind power generation project | 359.1 | construction confirmed | 2023-12 | F2b financing not publicly verified | construction confirmed 2024-03; partial COD 2025-12-02 (unit 1) [overlay; secondary press] | 2026-12 (full COD target) | – |
| Jeonbuk Gochang Offshore wind farm | 76.0 | construction start announced (not yet confirmed) | 2023-12-20 | F2a preparatory financing only | construction start ANNOUNCED 2026-11 (EPC signed; start announced 2026-11-12) (not yet confirmed) [overlay; secondary press] | 2029-08 | – |
| Anma-Do Offshore wind farm [phase 1] | 226.0 | auction award | 2024-12-19 | F2a preparatory financing only | none documented | – | stalled: defence test-area permit conflict; supplier contracts suspended (2026-04) or terminated; majority owner seeking sale |
| Anma-Do Offshore wind farm [phase 2] | 306.0 | auction award | 2024-12-19 | F2a preparatory financing only | none documented | – | stalled: as phase 1 |
| Wandogeumil Offshore wind farm [phase 1] | 200.0 | auction award | 2023-12-20 | F2a preparatory financing only | none documented | 2029-12 | – |
| Wandogeumil Offshore wind farm [phase 2] | 400.0 | auction award | 2023-12-20 | F2a preparatory financing only | none documented | 2029-12 | – |
| Yeosu Geum Odo Offshore wind farm | 152.0 | auction award | 2026-06-30 | F2a preparatory financing only | none documented | 2030 | – |
| Aphae wind farm [phase 1] | 84.0 | auction award | 2025-09-01 | F2b financing not publicly verified | none documented | – | – |
| Dadaepo wind farm | 96.0 | auction award | 2025-09-01 | F2b financing not publicly verified | none documented | – | – |
| Haesong offshore wind farm [phase 3] | 504.0 | auction award | 2026-06-30 | F2b financing not publicly verified | none documented | – | – |
| Haeuli Floating Offshore Wind Power [phase 2] | 495.0 | auction award | 2026-06-30 | F2b financing not publicly verified | none documented | – | – |
| Handong Pyongdae Offshore wind farm | 105.0 | auction award | 2025-09-01 | F2b financing not publicly verified | none documented | – | – |
| Incheon Ongjin Offshore wind farm | 256.0 | auction award | 2026-06-30 | F2b financing not publicly verified | none documented | – | – |
| Southwest Offshore wind farm [phase 2] | 400.0 | auction award | 2025-09-01 | F2b financing not publicly verified | none documented | – | – |
| Taean wind farm | 504.0 | auction award | 2024-12-19 | F2b financing not publicly verified | none documented | 2030 | – |
| Yeonggwang Hanbit offshore wind farm | 344.0 | auction award | 2026-06-30 | F2b financing not publicly verified | none documented | – | – |
| Yeonggwang Yawol Offshore wind farm | 104.0 | auction award | 2024-12-19 | F2b financing not publicly verified | none documented | – | – |

*Sources:*
- Project-level URLs are in `data/B4_offshore_milestone_projects.csv`.
- Auction results: MOTIE press release 20 Dec 2023; KEA/MOTIE 2024–2026 results.
- Status overlay: `data/economics/phase3/offshore_status_update_2026-11-19.csv`, verified 19 Nov 2026.

## B.3 Offshore delivery reconciliation (essay: 22.6 GW / 5.0 GW / 0.39 GW)

| Item | MW | Composition | Essay | Status |
|---|---|---|---|---|
| Accelerated offshore additions required, 2026-2035 | 22,644.6 | annual LP accelerated pathway (Appendix C) | 22.6 GW | PASS |
| Construction confirmed | 749.1 | Sinan Wui 390 + Nakwol 359.1 (364.8 MW less 5.7 MW operating by 2025) | – | – |
| Construction start announced (not yet confirmed) | 76.0 | Gochang 76 (EPC signed; start announced 12 Nov 2026) | – | – |
| Auction award only (no construction evidence) | 4,176.0 | 15 projects | – | – |
| Projects with documented construction or auction milestones | 5,001.1 | sum of the three rows above; each project once | 5.0 GW | PASS |
|   F1 financing commitment documented | 390.0 | Sinan Wui: PF loan agreement signed 9 Apr 2026 (KDB, KB Kookmin) | 0.39 GW | PASS |
|   F2a preparatory financing only | 1,360.0 | Wandogeumil 1-2, Geumodo, Anma 1-2, Gochang | – | – |
|   F2b financing not publicly verified | 3,251.1 | 11 projects; NOT evidence of absent financing | – | – |
|   check: F1 + F2a + F2b = milestones | 5,001.1 | every milestone project in exactly one class | – | – |
| Register snapshot (10 Nov 2026): F2a | 752.0 | before the 19 Nov 2026 overlay | – | – |
| Register snapshot (10 Nov 2026): F2b | 3,859.1 | before the 19 Nov 2026 overlay | – | – |
| Failed / withdrawn award (excluded) | 750.0 | Firefly (Bandibuli) 750 MW | – | – |
| Requirement not matched to any milestone project | 17,643.5 | requirement minus milestones | – | – |
| Milestones as share of requirement (%) | 22.1 | – | – | – |
| Documented financing commitment as share of requirement (%) | 1.7 | evidence coverage, not a financing deficit | – | – |

**All three essay figures are reproduced from individual project records.**
- **22,644.6 MW** = accelerated offshore additions from the annual LP.
- **5,001.1 MW** = 749.1 construction confirmed + 76.0 construction announced + 4,176.0 award only. Each project is counted once.
- **390 MW** = Sinan Wui, the only documented lender commitment.

**What changed since the earlier snapshot.** The 19 Nov 2026 status update moves Anma-Do 1–2 (532 MW) and Gochang (76 MW) from F2b to F2a.
- F2a: 752 → 1,360 MW.
- F2b: 3,859.1 → 3,251.1 MW.
- The 5.0 GW and 0.39 GW totals are unchanged.
- Appendix D.6 of the essay should use the 19 Nov 2026 figures and state the date.

**Operating offshore by end-2025 (in the baseline, not new capacity):**

| project_key | project_name | capacity_mw | operating_by_2025_mw_partial |
|---|---|---|---|
| G100000900856 | Southwest Offshore wind farm [phase 1 (Demonstration)] | 60.00 | 0 |
| G100000900858 | Jeju Hanlim wind farm | 100.08 | 0 |
| G100000900979 | Tamra Offshore wind farm | 30.00 | 0 |
| G100000901113 | Jeonnam (SK E&C) wind farm [phase 1] | 96.00 | 0 |

## B.4 Financing evidence summary

| Project | MW | Class | Evidence | Source |
|---|---|---|---|---|
| Sinan Wui wind farm | 390.0 | F1 financing commitment documented | financing commitment documented: signed PF loan agreement (KRW 2.89tn debt; KRW 0.51tn equity; staged drawdowns); commitment 2026-04-09; arranger 2026 (KDB and KB Kookmin Bank); financial close: not formally announced | https://www.mt.co.kr/finance/2026/04/09/2026040912562670827 ; https://mobile.newsis.com/view/NISX20260716_0003711831 |
| Jeonbuk Gochang Offshore wind farm | 76.0 | F2a preparatory financing only | preparatory financing only: regional infrastructure fund support framework (MOU-type; 2026-08-06) | https://newstomato.com/ReadNews.aspx?no=1320186 ; https://www.news1.kr/amp/local/jeonbuk/6251453 |
| Anma-Do Offshore wind farm [phase 1] | 226.0 | F2a preparatory financing only | preparatory financing only: arrangers named; process stalled; arranger 2026-04 (KB/KDB/IBK named) | https://en.sedaily.com/finance/2026/04/24/sk-oceanplant-cs-wind-halt-supply-contracts-for-anma ; https://en.sedaily.com/economy/2026/11/16/iea-cuts-korea-offshore-wind-forecast-41-percent-on-permit |
| Anma-Do Offshore wind farm [phase 2] | 306.0 | F2a preparatory financing only | preparatory financing only: arrangers named; process stalled; arranger 2026-04 (KB/KDB/IBK named) | https://en.sedaily.com/finance/2026/04/24/sk-oceanplant-cs-wind-halt-supply-contracts-for-anma |
| Wandogeumil Offshore wind farm [phase 1] | 200.0 | F2a preparatory financing only | preparatory financing only: arranger appointed; PF close targeted end-2026/early-2027; arranger 2026-06-17 (Hana Bank) | https://view.asiae.co.kr/article/2026061710321358616 ; https://www.asiatoday.co.kr/kn/view.php?key=20260818010005872 |
| Wandogeumil Offshore wind farm [phase 2] | 400.0 | F2a preparatory financing only | preparatory financing only: arranger appointed; PF close targeted end-2026/early-2027; arranger 2026-06-17 (Hana Bank) | https://view.asiae.co.kr/article/2026061710321358616 |
| Yeosu Geum Odo Offshore wind farm | 152.0 | F2a preparatory financing only | preparatory financing only: PF talks; FID target 2027-12 | https://m.go.seoul.co.kr/news/2026/07/02/20260702500207 |

**Interpretation rules.**
- No milestone project has an announced **financial close**.
- Sinan Wui's signed PF loan agreement (9 Apr 2026) is a **financing commitment**.
- Arranger mandates and support frameworks (F2a) are **preparatory**.
- For the 3,251.1 MW in F2b, **no public financing document was found**. This is a limit of public evidence, not proof that financing is absent.
- Failed award (excluded): Firefly (Bandibuli), 750 MW. The REC contract was not signed and the licence returned (2026).


## B.5 Classification and inclusion rules

**Development stage (offshore, as of 19 Nov 2026).** Each project is assigned to exactly one stage: the highest documented.
1. **Operating by 2025.** Commercial operation (full or partial) by end-2025. This capacity is in the 2025 baseline (K0) and is **excluded** from 2026–2035 additions.
2. **Construction confirmed.** Construction start documented by an official source or by dated construction reports.
3. **Construction start announced.** EPC signed and start announced, without confirmation that work has started.
4. **Auction award.** Fixed-price wind auction award. **An award is not evidence of financing.**
5. **No award or construction milestone.** Permitting or tracker-only. In the requirement but not counted as milestone capacity.
9. **Withdrawn / cancelled / failed award.** Terminal; reported separately and excluded from deliverable capacity.

**Financing evidence class.** Applies to milestone projects only. It is recorded separately from the stage and from adverse signals.
- **F1 financial close confirmed.** Formal financial close announced. *None found.*
- **F1 financing commitment documented.** Signed loan / PF agreement or equivalent lender commitment.
- **F2a preparatory financing only.** Arranger appointed, financing talks, FID target or support framework; no commitment.
- **F2b financing not publicly verified.** No public financing document was found. **This is not evidence that financing is missing.** Large utility-led projects (for example Nakwol, 97.5 % built) may be financed from balance sheets or through undisclosed facilities.
- **F3 failed or withdrawn.** Affirmative evidence that financing or the revenue contract was not secured.

**Adverse development signal.** Recorded in its own column (for example Anma-Do: stalled over a defence test-area permit conflict; supplier contracts suspended). It does not change the stage or the financing class.

**Double-counting controls.**
- Every project appears once, keyed by `project_key`, which links to the optimisation model's `scenario_project_assignments.csv`.
- Duplicate, umbrella and unresolved-member records are kept for transparency but are **not counted** (`counted_in_register_totals = False`).
- A partly operating project (Nakwol) contributes only its non-operating capacity (359.1 of 364.8 MW) to new additions.
- Capacities are register capacities (MW, AC rating as reported). Where an award differs (Geumodo 160 vs 152 MW; Haeuli 2: 532 vs 495 MW; Hanbit 340 vs 344 MW), the register capacity is used and the difference is noted in the overlay.

**Model eligibility (evidence tiers used by the optimisation; Appendix C):**
- **C1 strict:** primary-verified construction or financing evidence. Sinan Wui + Nakwol, 749.1 MW offshore.
- **C2:** C1 plus press-verified milestones (5,001.1 MW offshore).
- **C3:** C2 plus tracker-listed projects with central commissioning years.
- **C4:** C3 with accelerated commissioning years (32.5 GW offshore).

A project is eligible from its evidenced, tracker or assumed COD year up to 2035. Operating, terminal and not-counted records are never eligible.

**Sources and verification.**
- **Register sources:** Global Energy Monitor wind and solar trackers (Feb 2026 release); Korean generation-company open data (data.go.kr); MOTIE/MCEE press releases; KEA/KNREC auction results; developer and press reports.
- **Recorded per project:** source class (primary official > developer > secondary press > independent tracker), source ID, URL and retrieval date.
- **Overlay projects:** the 12 offshore projects in the 19 Nov 2026 overlay were re-checked on 19 Nov 2026.
