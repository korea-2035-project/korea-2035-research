# Phase 2 source assessment: review gate before bulk collection

Workstream A, assessed 2026-11-09. Reachability was tested from the build machine with the
project's identified client (`korea2035-research/0.1`). The terms recorded are those shown on the
publisher's page. "Verify" marks a fact taken only from secondary reporting, which must be
confirmed from the primary document in workstream B.

## 1. Summary for review

| # | Source | Role in Phase 2 | Reachable | Terms (as published) | Proposed route |
|---|---|---|---|---|---|
| 1 | GEM Global Wind Power Tracker (≥10 MW) and Global Solar Power Tracker (≥20 MW), Feb 2026 release | Project discovery and status cross-check | **HTTP 403** for our client. Download is via a contact form. | GEM states its tracker data is **CC BY 4.0** unless otherwise noted. This must be confirmed on the wind and solar download pages. | **The user downloads** via the form; then `p2-import gem <file>`. Used for discovery and cross-checking; never the sole evidence for a milestone. |
| 2 | Offshore wind fixed-price competitive bidding results (MCEE / KEA) | Auction-award milestones | korea.kr: 200 OK; mcee.go.kr: 200 OK (board URL still to be located) | Government press releases. The KOGL type is to be read per release. | Manual curation: archive each official release and record evidence rows |
| 3 | GENCO renewable project lists, data.go.kr "(발전공기업 표준) 신재생에너지 사업현황" | Project records incl. construction and completion months and equity capacity | data.go.kr: 200 OK | Usage scope **"제한 없음" (no restriction)** | **Automated** CSV download and archive |
| 4 | KEA municipal renewable deployment, data.go.kr 15086292 (to 2024-12-31; next release 2027-04-07) | New and cumulative capacity by municipality and source | 200 OK | No restriction | Automated. Regional control totals; **no size class**. |
| 5 | KEA New & Renewable Energy Statistics (보급통계) | Official small-scale and distributed solar data (size class, business vs self-use) | knrec.or.kr: 200 OK | Site footer "All Rights Reserved"; no KOGL mark found | **The user downloads** (attachments sit behind a voluntary usage-survey pop-up, which we will not bypass). Raw files kept local. |
| 6 | Regional licence lists on data.go.kr (Chungbuk 인허가, Gyeonggi 전기사업업체, Yeongju solar licences, Gangwon 전기사업허가) | Licence milestones (partial) | 200 OK | No restriction (per dataset) | Automated where a file download exists. Coverage is **regional and incomplete**. |
| 7 | Electricity Regulatory Commission licence decisions | Licence milestones | — | — | **No national open list found.** Licence evidence comes per project from official notices or GENCO data. Expect many `not_publicly_available` entries. |
| 8 | EIASS (eiass.go.kr) | EIA milestones | 200 OK | Public portal; no API found | Manual per-project lookups for material projects |
| 9 | KEPCO grid connection (계통관리변전소; connection-waiting data) | Grid-access milestones and constraints | home.kepco.co.kr: **timed out (25 s)**; online.kepco.co.kr: 200 OK | — | Manual. KEPCO withheld designation review data (litigation reported by Climate Solutions), so project-level grid status is often unavailable. |
| 10 | OpenDART (dart.fss.or.kr / opendart) | FID / project-finance disclosures | 200 OK | Open API needs a free key | Optional: only if the user registers a key. Otherwise manual reading of filings for material projects. |
| 11 | 11th Basic Plan for Electricity Supply and Demand (finalised 21 Feb 2025) | Policy reference and demand outlook | motir.go.kr: 200 OK | Government document | Manual: archive the official plan PDF and record each figure with its page reference |
| 12 | Offshore Wind Special Act (law.go.kr) | Regulatory change (planned-siting regime) | 200 OK | Statutes are excluded from copyright protection (Korean Copyright Act, Art. 7) | Automated archive of the statute page and its revision history |
| 13 | KPX EPSIS | Operational capacity control (2018–2025) | 200 OK (Phase 1) | Unverified (Phase 1) | Reuse the Phase 1 archives |
| 14 | IRENA 2026 H1 extract | 2025 operational control | Phase 1 | Phase 1 | Reuse; no new download |

### GENCO and public-agency project datasets found (data.go.kr; no usage restriction)

| Dataset | Reference date | Rows | Notes |
|---|---|---|---|
| KOMIPO (한국중부발전) 신재생에너지 사업현황 | 2025-08-30 | 68 | Construction and completion month, equity capacity, investment type |
| EWP (한국동서발전) | **2023-06-30** (stale) | 123 | Some construction months are blank (publisher note) |
| KOEN (한국남동발전) | **2022-12-31** (stale) | 35 | Includes expected completion date |
| KOWEPO (한국서부발전) 신재생에너지 건설 및 개발현황 | real-time API | — | Needs a data.go.kr service key (automatic approval; requires user registration) |
| Jeju Energy Corp. 발전시설 현황 | 2025-12-31 | 13 | Operating assets |

KOSPO and KHNP equivalents are still to be searched for in workstream B.

## 2. Facts found so far (all pending primary-source verification)

| Item | Value as reported | Source type | Status |
|---|---|---|---|
| Offshore wind auction 2026 H1 | 5 projects, **1,786 MW** (1,254 MW fixed + 532 MW floating); 9 bids, 3,656 MW; announced 30 Jun 2026 | MCEE statement as reproduced by KDI EIEC and the press | Verify the official release and the project-level list |
| Offshore wind auction 2025 H1 | 4 projects, **689 MW**; announced 1 Sep 2025 | Trade press | Verify. One project's MW differs between sources (100 vs 110). |
| Offshore wind auction 2024 | about 1.9 GW | Trade press | Verify |
| Offshore wind auction 2026 H2 | Notice 30 Oct 2026, about 2.2 GW; **results pending** | Press | Results after the data freeze are recorded as pending |
| 11th Basic Plan | Finalised 21 Feb 2025. Press figures conflict: 2038 demand 129.3 GW vs 125.9 GW (different bases); renewables 121.9 GW by 2038 | Press and law-firm notes | **Verify from the plan document**, recording the basis of each figure |
| Offshore Wind Special Act | Original commencement reported as **25 or 26 Mar 2026**. law.go.kr shows the current consolidated text **in force from 18 Sep 2026** (Act No. 21462, 17 Mar 2026, amended through another act). | law.go.kr (primary) and press | Confirm the original commencement date from the statute's revision history |
| Offshore wind 2035 target | 25 GW | Press | Policy reference only; verify |
| KEPCO grid-constrained substations | Designated 30 May 2024: 205 substations (Gwangju–Jeonnam 103, Jeonbuk 61, East Coast 25, Jeju 16) | Law-firm newsletter | Verify the KEPCO notice |
| Honam designation lifted | Reported **from 1 Oct 2026**, with freed capacity allocated first to waiting projects | Press (Sep 2026) | **Material for scenario grid rules**; verify from a KEPCO or MCEE primary notice |
| KEA 2024 deployment statistics | Posted 2025-12-31; corrected 2026-03-03 and 2026-04-22 | KEA (primary) | Confirmed |
| KEA 2025 deployment statistics | Publication scheduled **December 2026** | KEA notice of 2026-07-29 (primary) | Confirmed: **not yet available** |

## 3. What this means for the Phase 2 plan

1. **Coverage will be uneven by milestone.**
   - Auction awards and COD/construction for GENCO projects: good evidence.
   - Licence, EIA, grid access and FID: sparse.

   The delivery evidence matrix will therefore contain many `not publicly available` or `not found` cells. These are findings, not gaps to be filled by inference.
2. **Official 2025 small-scale and distributed solar data does not exist yet**; it is due in December 2026. Until then:
   - official distributed data runs to 2024 only;
   - the 2025 split stays as `unnamed_small_scale_residual`, with the `unreconciled_remainder` reported.
3. **Grid-constraint rules depend on a possible regulatory change** (the Honam de-designation from 1 Oct 2026). Scenario grid rules will be set only after primary verification. If it cannot be verified, it goes in the uncertainty register.
4. **GEM cannot be fetched automatically from this machine** (HTTP 403 respected). It needs a manual download by the user, as IRENA originally did.
5. Some GENCO datasets are stale (EWP 2023, KOEN 2022). Their records are dated accordingly, and status is never carried forward beyond the dataset's reference date.

## 4. Decisions requested at this gate

1. **Manual downloads by the user:**
   - (a) GEM wind and solar tracker files (via the download form);
   - (b) KEA 2024 deployment statistics, three Excel files and a PDF (via the survey pop-up).

   Optional: (c) a data.go.kr service key for the KOWEPO API; (d) an OpenDART key.
2. **Data freeze date.** Proposed: **2026-11-30**. Later evidence, such as the 2026 H2 auction results or the KEA 2025 statistics, would be added in a documented refresh. The alternative is to wait for December 2026 releases.
3. **Named-project thresholds.** Confirm the defaults: all offshore wind; onshore wind ≥10 MW; solar ≥20 MW.

## 5. Outcome after the gate (implementation, 2026-11-09)

- **GEM Wind and Solar trackers (Feb 2026).** The user supplied the files. Both workbooks state **CC BY 4.0**. They were imported and archived (SHA-256 in `data/phase2/sources_phase2.csv`).
- **KEA 2024 statistics.** Tables 1 and 3 and the summary PDF were supplied by the user (direct attachment links). **Table 2 is outstanding.** The 2025 statistics are not yet published (scheduled December 2026).
- **data.go.kr GENCO datasets.** KOMIPO, EWP, KOEN and Jeju Energy were downloaded through the public procedure; the check-limit was honoured and no CAPTCHA was required. The KOMIPO and KOEN dates failed the date-quality check.
- **Primary MOTIE/MCEE releases.** Archived for:
  - auction rounds 2023, 2024, 2025 H1 and 2026 H1, and the 2026 H2 notice;
  - the Sinan Wui construction start;
  - the 11th Basic Plan, with both attachments;
  - the Offshore Wind Special Act (Cabinet approval);
  - the 2026 grid reform;
  - Tamra.

  The MCEE PDFs were retrieved through the KDI EIEC mirror.
- **Primary-source checks that changed facts:**
  - The Honam grid-designation lifting (effective 2026-10-01) is officially announced in the MCEE release of 2026-09-29. Its implementation is not independently verified.
  - The Special Act's amended text has been in force since 2026-09-18 (law.go.kr). The 2026-03-26 initial implementation is supported only by a press report of the MCEE announcement.
  - The 2022 offshore auction volume differs between official releases (99 MW vs 96 MW).
- **Project-level award lists** are not published on government sites. Press and developer reports were used and flagged `secondary_only`.
- **Not obtained:**
  - Electricity Regulatory Commission licence lists;
  - EIASS records;
  - KEPCO project-level grid status;
  - DART FID disclosures;
  - KOSPO and KHNP project datasets.

  These are coverage gaps recorded in the report.
