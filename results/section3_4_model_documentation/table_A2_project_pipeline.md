# Table A2. Renewable Project-Pipeline Eligibility and Commissioning Assumptions

_Capacities are eligible upper bounds for optional commissioning, not delivered capacity. Evidence classes are not probabilities. Tiers nest by project (C1 ⊂ C2 ⊂ C3 ⊂ C4); C4 applies accelerated commissioning dates to the C3 evidence basis._

**Tier definition**

| Row | Item | Unit | C1 | C2 | C3 | C4 | Note |
|---|---|---|---:|---:|---:|---:|---|
| T1 | Project-verification basis admitted | - | primary_verified | incl_secondary_press | incl_tracker | incl_tracker | 14 |
| T2 | Commissioning-date scenario | - | central | central | central | accelerated | 14 |

**Eligible capacity**

| Row | Item | Unit | C1 | C2 | C3 | C4 | Note |
|---|---|---|---:|---:|---:|---:|---|
| P1 | Eligible projects (count) | projects | 2 | 18 | 34 | 169 | 15 |
| P2 | Eligible capacity, Solar PV | GW | 0 | 0 | 0.449 | 1.303 | 15 |
| P2n | Eligible projects, Solar PV | projects | 0 | 0 | 6 | 16 | 15 |
| P3 | Eligible capacity, Onshore wind | GW | 0 | 0 | 0.3915 | 4.0724 | 15 |
| P3n | Eligible projects, Onshore wind | projects | 0 | 0 | 9 | 73 | 15 |
| P4 | Eligible capacity, Offshore wind | GW | 0.7491 | 5.0011 | 5.3611 | 32.5092 | 15 |
| P4n | Eligible projects, Offshore wind | projects | 2 | 18 | 19 | 80 | 15 |
| P5 | Eligible capacity, total | GW | 0.7491 | 5.0011 | 6.2016 | 37.8846 | 15 |

**Delivery evidence (not a probability)**

| Row | Item | Unit | C1 | C2 | C3 | C4 | Note |
|---|---|---|---:|---:|---:|---:|---|
| E1 | Construction evidence: capacity | GW | 0.7491 | 0.7491 | 0.7491 | 0.7491 | 16 |
| E1n | Construction evidence: projects | projects | 2 | 2 | 2 | 2 | 16 |
| E2 | Financing / FID evidence: capacity | GW | 0 | 0 | 0 | 0 | 16 |
| E2n | Financing / FID evidence: projects | projects | 0 | 0 | 0 | 0 | 16 |
| E3 | Auction or offtake evidence: capacity | GW | 0 | 4.252 | 4.252 | 4.252 | 16 |
| E3n | Auction or offtake evidence: projects | projects | 0 | 16 | 16 | 16 | 16 |
| E4 | Permitting / grid-approval evidence: capacity | GW | 0 | 0 | 0 | 4.448 | 16 |
| E4n | Permitting / grid-approval evidence: projects | projects | 0 | 0 | 0 | 4 | 16 |
| E5 | Early-stage development only: capacity | GW | 0 | 0 | 0.148 | 4.057 | 16 |
| E5n | Early-stage development only: projects | projects | 0 | 0 | 2 | 10 | 16 |
| E6 | No verified delivery milestones: capacity | GW | 0 | 0 | 1.0525 | 24.3785 | 16 |
| E6n | No verified delivery milestones: projects | projects | 0 | 0 | 14 | 137 | 16 |
| E7 | Capacity flagged 'weak delivery evidence' in the model | GW | 0 | 4.252 | 5.4525 | 37.1355 | 16 |

**Project verification (existence, not delivery)**

| Row | Item | Unit | C1 | C2 | C3 | C4 | Note |
|---|---|---|---:|---:|---:|---:|---|
| V1 | Project verified by official or developer source: capacity | GW | 0.7491 | 0.8531 | 0.8811 | 2.2061 | 17 |
| V2 | Project verified by corroborated press / secondary evidence: capacity | GW | 0 | 4.148 | 4.268 | 11.3 | 17 |
| V3 | Project known from tracker only: capacity | GW | 0 | 0 | 1.0525 | 24.3785 | 17 |

**Commissioning dates**

| Row | Item | Unit | C1 | C2 | C3 | C4 | Note |
|---|---|---|---:|---:|---:|---:|---|
| D1 | COD from tracker target year: capacity | GW | 0 | 0 | 5.0396 | 20.9008 | 18 |
| D2 | COD from documented target year: capacity | GW | 0.39 | 1.5091 | 0.256 | 0.256 | 18 |
| D3 | COD from lead-time assumption: capacity | GW | 0.3591 | 3.492 | 0.906 | 16.7278 | 18 |
| D4 | Earliest commissioning-window start | year | 2028 | 2026 | 2026 | 2026 | 18 |
| D5 | Latest commissioning-window start | year | 2029 | 2031 | 2031 | 2034 | 18 |
| D6 | Commissioning-window end | year | 2035 | 2035 | 2035 | 2035 | 18 |

**Exclusions**

| Row | Item | Unit | C1 | C2 | C3 | C4 | Note |
|---|---|---|---:|---:|---:|---:|---|
| X1 | Cancelled or withdrawn capacity excluded before tiering | GW | 2.25 | 2.25 | 2.25 | 2.25 | 19 |
| X2 | Cancelled or withdrawn projects excluded | projects | 4 | 4 | 4 | 4 | 19 |

**Sources.** The author's independently compiled project register is the Phase 2B snapshot `2026-11-2b`. It
combines:
- Global Energy Monitor wind and solar trackers (CC BY 4.0);
- MCEE/MOTIE releases;
- GENCO open datasets (data.go.kr);
- developer and press sources.

Model mapping: `src/korea2035/integrated/data.py: eligible_projects()`; inputs
`data/processed/phase2/2026-11-2b/scenario_project_assignments.csv` and
`results/phase2/2026-11-2b/phase2b/project_classification.csv`.

**Notes.**

14. **Tiers.** Each tier is a cumulative evidence basis combined with a commissioning-date scenario:
    - C1 = officially or developer-verified projects only;
    - C2 adds corroborated secondary (press) evidence;
    - C3 adds tracker-only projects;
    - C1–C3 use central commissioning dates;
    - C4 uses the same evidence basis as C3 with *accelerated* commissioning dates.

    Only projects whose commissioning year falls within 2026–2035 in that scenario are eligible (`in_horizon`).
    The tiers nest by project (verified: C1 ⊂ C2 ⊂ C3 ⊂ C4).
    - C4 contains every C3 project, with an equal or earlier window start.
    - C4 adds the projects that fall inside the horizon only under accelerated dates (169 vs 34 projects).
15. **Eligibility is not delivery.** An eligible project *may* be commissioned by the LP, in any year of its window,
    up to its capacity. It is never forced to commission. Eligible capacity is an upper bound on named commissioning,
    not a forecast.
16. **Delivery evidence** records how far delivery is independently documented. The classes are:
    - construction independently documented;
    - financing/FID documented;
    - auction/offtake documented;
    - permitting and grid approvals documented;
    - early-stage development only;
    - no verified delivery milestones.

    The model flags as *weak delivery evidence* everything except construction or financing/FID evidence. That
    includes auction/offtake and permitting, which are milestones but not evidence of construction. No completion
    probabilities are assigned: the classes are evidence categories, not likelihoods. In every tier, only 0.7491 GW
    (Sinan Wui 390 MW; Yeonggwang Nakwol 359.1 MW, both offshore) has construction evidence. No project has
    documented FID without construction.
17. **Project verification** concerns whether the project exists as described, and is separate from delivery
    evidence. Classes: official or developer source; corroborated secondary/press evidence; tracker only.
18. **Commissioning dates.**
    - The window starts at the project's commissioning year (COD) in the tier's date scenario and ends in 2035.
    - The COD basis is one of: a tracker target year; a documented target year; or the Phase 2B lead-time assumption
      (used where no dated target exists). Lead-time CODs are assumptions, not announced dates.
    - The model's "delay" sensitivity lags only the generation year. Because commissioning is optional within the
      window, it has no effect (note 24).
19. **Cancelled and withdrawn projects.**
    - **Excluded** before tiering: projects with an *evidenced* terminal status, i.e. an explicit discontinuation or
      developer-withdrawal statement (4 offshore projects, 2.25 GW: Donghae Gray Whale phases 1–3 and Firefly).
    - **Retained**: projects with a developer exit or pause reported, but no evidenced discontinuation.
    - **Not a cancellation by itself**: a lost auction award or REC contract removes auction-backed evidence only.

**Offshore construction restrictions** (Table A1, note 10).
- **C-* hist/peak pathways:** named offshore has no annual limit.
- **C-* plan pathways:** named offshore shares the combined wind limit.
- **Model C:** unnamed offshore is never permitted (except in the labelled variant).
