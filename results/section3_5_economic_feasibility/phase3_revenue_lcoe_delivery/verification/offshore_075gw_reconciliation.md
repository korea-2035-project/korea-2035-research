# Verification 2: the three "≈0.75 GW" offshore figures

**Conclusion.** Three different groups of projects each total about 0.75 GW. They do not overlap and are not
interchangeable. Each total is rebuilt project by project from the annual-LP project tiers, the Phase 2B register and
the evidence ledger, using `scripts/economics/phase3_verify_075gw.py`. Results are in `offshore_075gw_projects.csv`.

| Label (use these to avoid confusion) | MW | Projects | What it is |
|---|---:|---|---|
| **G1: construction-evidenced offshore (model tier C1)** | **749.1** | Sinan Wui 390.0; Yeonggwang Nakwol 359.1 | Offshore capacity eligible in the strict project-evidence case (Section 3.3/3.4). Both projects have dated construction evidence from an official source |
| **G2: preliminary financing steps only (Phase Three class F2a)** | **752.0** | Wandogeumil 1 (200), Wandogeumil 2 (400), Yeosu Geumodo (152) | Awarded projects whose only financing evidence is an arranger mandate or an FID *target*. No construction, no FID, no financial close |
| **G3: failed award (Firefly / Bandibuli, terminal)** | **750.0** | Firefly floating, Ulsan | 2024 award lost after the REC contract was not signed; licence returned; Equinor exit |

## 1. Project-level reconciliation

| Group | Project (key) | MW in group (register) | Construction | Financing | Award | Expected COD | Classification used |
|---|---|---:|---|---|---|---|---|
| G1 | Sinan Wui (G100000901055), S. Jeolla | 390.0 (390.0) | **Construction-start ceremony 16 Jul 2026** (MCEE release, M-SW-1, primary) | **Financing arranged**: KRW 2.89 tn debt from 18 domestic lenders + KRW 0.51 tn equity (M-SW-3/5/6, primary, 16 Jul 2026) | Dec 2023 auction (M-SW-8, secondary) | Jan 2029 (M-SW-2, primary) | C1: `construction independently documented`; milestones used: construction_start, financing_fid; COD basis `evidence_target_year` |
| G1 | Yeonggwang Nakwol (G100000920953), S. Jeolla | **359.1** (364.8) | Started Mar 2024 (M-AUD-NW-4, secondary); "under construction" per MCEE 16 Jul 2026 (M-NW-1, primary); 7 turbines installed by Nov 2025; 45 on trial operation Oct 2026 | **None documented** (cost KRW 2.3 tn reported, M-NW-5) | Dec 2023 auction (M-AUD-NW-5, secondary) | Completion target Dec 2026 (M-NW-4, secondary) | C1: `construction independently documented`; milestone used: construction_start; COD basis `scenario_lead_time_assumption` |
| G2 | Wandogeumil 1 (G100000920941), S. Jeolla | 200.0 | none | **Arranger mandate** signed 16 Jun 2026 (M-2B-WG-1, secondary). *Not* FID or close | 2023 auction (M-AUD-A23-1, secondary, article dated 2025) | not documented | Phase Three F2a |
| G2 | Wandogeumil 2 (G100000920942), S. Jeolla | 400.0 | none | Arranger mandate (M-2B-WG-2, secondary) | 2023 auction (M-AUD-A23-2) | not documented | F2a |
| G2 | Yeosu Geumodo (G100000920962), S. Jeolla | 152.0 | none | **FID target** Dec 2027 (M-2B-GO-3, secondary). FID not taken | 30 Jun 2026 auction (M-A26-1, secondary) | ~2030 (M-2B-GO-1) | F2a |
| G3 | Firefly / Bandibuli (G100000920935), floating | 750.0 | none | none | 2024 auction (M-A24-5) → **failed**: REC contract not concluded (M-2B-FF-4, 5 Jan 2026; M-FF-1) | – | terminal; Phase Three F3 (affirmative evidence the revenue contract was not secured) |

Two terms used in this table:
- **Primary** means an official or developer source.
- **Secondary** means press.

### Meaning of the C1 "390 / 359" split
- **The split is about COD dates, not evidence.** The decomposition "evidence_target_year 390; scenario_lead_time_assumption
  359" in `section3_3_capacity_feasibility/assumptions_and_sources.csv` describes how each project's commissioning
  window was set (`cod_basis`). It does **not** describe its evidence class.
  - Sinan Wui's window starts from its officially announced target COD (Jan 2029).
  - Nakwol's window comes from a lead-time assumption applied to its construction start.
- **The evidence class is the same for both.** Both projects enter C1 because `delivery_verification = "construction
  independently documented"` and `evidence_basis = primary_verified`.
- **C1 is a model eligibility tier**, not a separate physical-status finding. It rests on these specific construction
  records:
  - **Sinan Wui:** a formal construction-start ceremony (착공식) evidenced by the MCEE release. No independent evidence of
    offshore installation works was found.
  - **Nakwol:** physical progress evidenced by turbines installed, partial commercial operation and trial operation.

### Nakwol 359.1 vs 364.8 MW
- **What the 5.7 MW is.** Nakwol is 64 × 5.7 MW (M-AUD-NW-2). Unit 1 began commercial operation on 2 Dec 2025
  (M-AUD-NW-1). Phase 2B's unresolved-issue register records "5.7 MW verified operating end-2025; 359.1 MW commissioning
  period unresolved (split_high 39.9 MW)". The model's C1 tier therefore uses **359.1 MW** as 2026–35 additions.
- **The Phase Two and Phase Three treatment.** Both counted the full **364.8 MW** as new construction-stage capacity, so
  5.7 MW overlapped with 2025-operating capacity.
  - This is now corrected in Phase Three: construction-stage new capacity is 749.1 MW (= G1), and the milestone-supported
    new pipeline is **5.001 GW** (was 5.007).
  - The original Phase Two reproduction row is kept for audit.
- **Unresolved.** Up to 39.9 MW (seven installed turbines) may have been operating by end-2025. Whether the model's 2025
  baseline (IRENA 0.246 GW) includes any Nakwol units is not established. The effect is ≤ 0.04 GW and does not change any
  rounded figure.

### Sinan Wui's conflicting status (M-AUD-ST-2)
- **The two records.**
  - "선박 문제로 사업이 멈춘 상태다" ("halted because of vessel problems") comes from an M Economy News article on the 2023
    awards. It has no day-level date; the source registry gives the year as 2025.
  - The later primary record, the MCEE release of 16 Jul 2026, documents the construction-start ceremony, an announced COD
    of Jan 2029 and financing arranged.
- **They describe different stages.** The first is a pre-construction delay (vessel availability). The second is the
  formal start of construction after financing was arranged.
- **Latest independently verified status** at the research cut-off (Nov 2026): **construction started (ceremony), financing
  arranged**, from a primary source.
- **The historical record is kept.** The register entry is unchanged, and its own note reads "superseded by the MCEE
  construction start of 2026-07-16". Phase Three's flags file now carries this note next to the adverse-signal flag, so the
  signal is not read as current.

## 2. Reconciliation with the Phase Three totals (`offshore_reconciliation.csv`)

| Quantity | Value | Relation to the groups |
|---|---:|---|
| Construction documented (highest milestone), gross | 0.755 GW | G1 + Nakwol's 5.7 MW already operating |
| Construction documented, **net** of 2025 operation | **0.749 GW** | = G1 |
| Awards without construction (16 projects) | 4.252 GW | includes all of G2 (0.752 GW) |
| Milestone-supported new pipeline, gross (Phase Two definition) | 5.007 GW | G1 + awards + 5.7 MW |
| Milestone-supported new pipeline, **net** | **5.001 GW** | headline "≈5.0 GW" unchanged |
| Documented financing commitment (F1) | 0.390 GW | Sinan Wui only; a subset of G1 |
| Preliminary financing only (F2a) | 0.752 GW | = G2; a subset of the awards |
| No financing evidence identified (F2b) | 3.859 GW (was 3.865) | includes Nakwol 359.1 MW, under construction, terms undisclosed |
| Required, not yet milestone-supported | 17.644 GW (was 17.638) | – |
| Accelerated requirement | 22.645 GW | – |
| Terminal, outside the requirement (F3) | 0.750 GW | = G3 |

**Other checks.**
- No project key is duplicated.
- Operating projects (4, 0.286 GW) and terminal projects (59) are excluded.
- Evidence verification dates are the register snapshot `2026-11-2b`. Item-level publication dates are given in the table.

## 3. Distinguishing the evidence types (as applied)

| Stage | Counts as | Examples in this set |
|---|---|---|
| Construction commencement | construction evidence | Sinan Wui ceremony (primary); Nakwol start 2024-03 (secondary) plus MCEE "under construction" (primary) |
| Development activity, permits, licence | not construction | Geumodo licence 2021 |
| Auction award | award, **not** financing or revenue certainty | all G2; Firefly (later failed) |
| Financial-adviser / arranger mandate | preliminary financing step | Wandogeumil 1–2 |
| FID target | intention only | Geumodo (Dec 2027) |
| Financing arranged / financial close | financing commitment | Sinan Wui only |

Absence of financing evidence (F2b, including Nakwol) is **not** evidence that financing was not secured.

## 4. Is the Section 3.4 wording defensible?
- **Essay text:** "…requires 22.6 GW of new offshore wind, compared with only 0.75 GW supported by verified construction
  evidence in the earlier strictly audited project dataset."
- **Verdict:** **defensible.** The 0.75 GW is G1 (749.1 MW, Sinan Wui and the rest of Nakwol), and both projects have
  dated, officially sourced construction evidence.
- **Recommended refinements:**
  1. Name the two projects.
  2. Say "construction evidence", not commissioning.
  3. Keep "0.75 GW" distinct from the 0.752 GW with only preliminary financing steps and from Firefly's 0.75 GW.
- **Proposed LaTeX:** `proposed_latex_3_4_3_5.tex`.
