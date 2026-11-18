# Verification 1: REC-weighted contract price for the 2026 H1 offshore wind auction

**Evidence status: VERIFIED.** The status covers three things:
- **Legal version.** The version of the guideline in force on the 2026 H1 notice date is identified.
- **Formula.** The official equations were extracted and reproduced.
- **Price interpretation.** Confirmed by KEA's own worked settlement example.

**Scope limit.** The verified figure is the contract price that a bid *at the ceiling* would obtain *at REC weight 2.5*. It is
not an award, a signed contract, or an absolute offshore maximum.

## 1. Legal instruments

| Instrument | Korean title | Authority | Number | Promulgated / in force | Role |
|---|---|---|---|---|---|
| Act | 「신에너지 및 재생에너지 개발·이용·보급 촉진법」 (from 2026: 「재생에너지 개발·이용·보급 촉진법」, Law 21462) | National Assembly | – | – | RPS (art. 12-5); basis of the guideline |
| Enforcement Rule | 같은 법 시행규칙, arts. 31-2 to 31-4 (fixed-price contract competitive bidding) | Ministry | – | – | Cited in the KEA notices; **not independently retrieved** |
| Guideline in force on 30 Mar 2026 | 「신·재생에너지 공급의무화제도 및 연료 혼합의무화제도 관리·운영지침」 | MCEE (기후에너지환경부) | 고시 제2025-3호 | 2 Oct 2025 / 2 Oct 2025 | Annex 2 (별표 2) sets the REC weights |
| Preceding version | same | MOTIE (산업통상자원부) | 고시 제2025-79호 | 20 May 2025 / 20 May 2025 | Annex 2 archived (HWP and PDF) |
| Following version | 「재생에너지 공급의무화제도 및 연료 혼합의무화제도 관리ㆍ운영지침」 | MCEE | 고시 제2026-233호 | 18 Sep 2026 / 18 Sep 2026 | Annex 2 archived (HWPX and PDF) |
| Auction notice | 2026년 상반기 풍력 고정가격계약 경쟁입찰 공고 | KEA Renewable Energy Centre | 공고 제2026-3호 | 30 Mar 2026 | Ceiling, base SMP, contract formula |
| Auction FAQ | 풍력 고정가격계약 경쟁입찰 FAQ | KEA RPS사업처 | – | 30 Mar 2026 | Settlement example (Q12); price cap (Q21); weight version (Q25) |

**Why the 30 March 2026 version can be fixed without its own annex file.** law.go.kr did not serve version 2025-3 by date
without an API key. The offshore rules are established from the two versions on either side of it:
1. **The offshore equations are identical in both.** The six offshore-weight equations in the **2025-79** Annex 2 (read
   from the HWP binary) match those in the **2026-233** Annex 2 (read from the HWPX XML) character for character. The
   surrounding offshore text is also identical apart from whitespace.
2. **2025-3 changed bioenergy only.** Its supplementary provisions (부칙 <제2025-3호, 2025. 10. 2.>, arts. 2–3, as held in
   the consolidated text) are titled "바이오에너지 설비의 공급인증서 가중치에 대한 적용례" and concern bioenergy weights only.
3. **2026-233 contains no offshore-weight provision.** Its supplementary provisions deal with renaming the Act (Law 21462)
   and with REC transition rules.
4. **The auction itself points to the version at the notice date.** KEA states that the weight applied is the Annex 2 in
   force on the notice date: "풍력 고정가격계약 경쟁입찰의 공고일 당시 … 별표2에 따른 가중치를 적용합니다" (FAQ Q25, p.14;
   notice p.26).

**Correction to the earlier provenance.** The Annex 2 PDF archived in Phase Three (`raw/phase3/rps_guideline_annex2_rec_weights.pdf`)
is the **2026-233** version. Its file name reads "재생에너지 … 관리ㆍ운영지침", the renamed title. Its offshore content is
identical to the version in force on 30 March 2026, so no number changes.

## 2. Offshore REC weight (Annex 2, verbatim)
- **Table entries.** "해상풍력 … 연안해상풍력 **2.0** 기본가중치 / **2.5** 기본가중치"; the base weight for coastal offshore is
  2.0, and for offshore wind 2.5.
- **Note 8 ⑦:** "해상풍력 가중치는 발전단지 전체용량에 대하여 부여하되 소수점 넷째자리에서 절사하며, 연계거리 및 수심별로 구분하여
  구간별 해당 가중치를 아래와 같이 적용한다." The weight applies to the whole farm, is truncated at the fourth decimal, and
  is set band by band by connection distance and water depth.
- **Basic formula:** "해상풍력 가중치 기본산정식 (①연계거리 복합가중치 + ②수심 복합가중치) − 기본가중치".
- **Distance composite.** Base weight up to 5 km, then +0.4 for 5–10 km, +0.8 for 10–15 km and +1.2 beyond 15 km, as a
  distance-weighted mean. For example, `{(5×기본가중치)+(총연계거리−5)×(기본가중치+0.4)} over {총연계거리}`.
- **Depth composite.** Base weight up to 20 m, then +0.4, +0.8 and +1.2 in 5 m bands, divided by (depth − 15).
- **Note 8 ⑨:** "해당 발전사업자의 가중치는 지침 제8조제1항에 따른 설비확인이 완료되는 시점에 최종 확정". The final weight is
  fixed at facility confirmation.

**Implications** (reproduced in `rec_weight_examples.csv`; checked by hand in the tests):

| Connection distance → / depth ↓ | 20 m | 25 m | 30 m | 40 m |
|---|---:|---:|---:|---:|
| 5 km | **2.50** | 2.70 | 2.90 | 3.22 |
| 15 km | 2.90 | 3.10 | 3.30 | 3.62 |
| 30 km | 3.30 | 3.50 | 3.70 | 4.02 |
| 50 km | 3.46 | 3.66 | 3.86 | 4.18 |

- **2.5 is the minimum** for non-coastal offshore wind; it applies only at ≤5 km and ≤20 m.
- **The theoretical limit is 4.9** (3.7 + 3.7 − 2.5), matching the MCEE figure reported in the press.
- **Project weights are not published.**

## 3. Contract price and settlement (KEA 2026 H1 notice and FAQ, verbatim)

| Item | Korean wording | English | Source |
|---|---|---|---|
| Ceiling | "라. 상한가격(SMP+1REC가격) … 해상풍력(고정식) 육지 171,229 … *SMP는 1MWh를 기준으로 함" | Ceiling on the **SMP + 1 REC bid basis**, 171,229 KRW/MWh, fixed-bottom, mainland | notice p.17 |
| Grid cost | "계통연계비용은 입찰가격에 반영하여 입찰 참여(별도 정산 없음)" | Grid-connection cost is included in the bid | p.17 |
| Base SMP | "기준 전력거래가격(원/MWh) 86,350" | Reference SMP used only to compute the contract price | p.17 |
| Bid definition | "입찰가격(원) = SMP(원) + 1REC가격(원)" | Same basis as the ceiling, so the ceiling and 86,350 are defined consistently | p.17; FAQ Q9 |
| Contract price | "고정가격 = 기준 전력거래가격 + [{(입찰가격+우대가격) − 기준 전력거래가격} × 가중치]" | Fixed price = 86,350 + ((bid + preference) − 86,350) × weight | p.26; FAQ Q12 |
| Definition | "고정가격이란 선정 사업자의 입찰가격을 기준으로, 계약방식에 따라 결정된 최종가격을 말함" | The fixed price is the final contract price derived from the winner's bid | p.26 |
| REC payment | "공급인증서(REC) 지급단가 = (고정가격 – 월단위 전력거래가격) ÷ 가중치" | REC unit payment tops monthly SMP up to the fixed price | p.26; FAQ Q12 |
| Floor | "월단위 전력거래가격이 고정가격을 초과하는 경우 공급인증서(REC) 지급단가는 '0'으로 적용" | No REC payment when SMP exceeds the fixed price | p.26 |
| SMP cap | "SMP 정산단가는 공급의무자와 계약체결한 고정가격을 초과할 수 없으며" | For winners from the 2023 round onward, SMP settlement is **capped at the fixed price** | FAQ Q21, p.13 |
| Term | "계약기간은 계약일로부터 20년을 원칙으로 하되, 필요한 경우 계약기간을 단축 또는 연장할 수 있으며" | 20 years in principle; may be shortened or extended. Runs from COD if COD is after contract signing (FAQ Q11) | p.27 |
| Negative SMP | "음의 SMP 발생시 REC의 계약단가는 해당 발전설비의 고정가격으로 하며 … 계약기간을 연장함" | In regions under the renewable bidding system, negative-SMP hours are paid at the fixed price for the REC part and the term is extended | p.25 |
| Weight change | "가중치가 변경되는 경우 변경된 가중치를 적용한 고정가격으로 변경 계약" | The contract price is re-set if the weight changes at facility confirmation | p.26; FAQ Q13 |
| Delay | "설비 설치기간 연장 또는 사업내역서 변경 등으로 낙찰가격이 감액되는 경우, 계약단가는 변경될 수 있습니다" | The price can be **reduced** for installation delays or changes to the business plan | FAQ Q13 |
| Scoring | "입찰가격이 상한가격의 85% 미만인 경우, 입찰가격은 상한가격의 85%에 해당하는 값으로 적용" | Bids below 85% of the ceiling are scored as 85% | p.15 |
| Disclosure | "선정결과에 대한 본인 정보 이외의 세부 정보는 공개하지 않으며" | Award details are not published | p.1 |

**KEA's worked example (FAQ Q12, reproduced exactly).**
- Weight 2.5, bid 150,000, base SMP 80,000: fixed price = 80,000 + (150,000 − 80,000) × 2.5 = **255,000 KRW/MWh**.
- Month 1, with SMP at 100,000 and 10 MWh produced:
  - SMP revenue: 1,000,000;
  - REC revenue: (255,000 − 100,000)/2.5 × 10 MWh × 2.5 REC/MWh = 1,550,000;
  - **total 2,550,000 = 255,000 per MWh**.
- Month 2, with SMP at 110,000, also gives 2,550,000.

The formula therefore yields **total revenue per MWh** (SMP + REC), not a certificate-only amount.

## 4. Reproduced arithmetic for Phase Three

`P = 86,350 + (171,229 − 86,350) × 2.5 = 86,350 + 84,879 × 2.5 = 298,547.5 KRW/MWh` (nominal, flat for 20 years, not indexed)

**What the figure is:**
- The contract price **implied by a bid equal to the 2026 H1 fixed-bottom mainland ceiling for a project whose confirmed
  weight is 2.5**.
- It is the maximum for weight-2.5 projects on the general track. Public-led projects add the 3,660 KRW/MWh preference
  before weighting.

**What it is not:**
- an award (awards are unpublished);
- a signed contract;
- realised revenue;
- an absolute offshore ceiling. A project at 30 km and 30 m (weight 3.70) bidding the ceiling would obtain 400,402 KRW/MWh.

## 5. Implications for Phase Three
- **Numbers.** No coverage ratio, required price, break-even rate or LCOE changes (`output_diff.csv`: text-only changes in
  the revenue files).
- **Labels.** Offshore revenue labels now read "upper bound **for w = 2.5 projects only** (higher-weight sites can exceed
  it)". Proposals no longer present 298,548 or "≤ 1.11 / ≤ 0.80" as absolute bounds.
- **Interpretation.** Because 2.5 is the minimum weight, the base-weight results are conservative on revenue for any given
  bid. Higher weights go with farther or deeper sites, which usually cost more.
  - The existing weight-3.0 sensitivity (break-even 6.4% real at the Korean median cost) shows the direction.
  - A project-specific comparison is impossible without published weights and costs.
- **Settlement support for the revenue model.**
  - The SMP cap and REC floor mean revenue per MWh equals the fixed price throughout the contract, with no upside. The
    Phase Three revenue model already assumes exactly this.
  - Contract years count from COD, matching the model.
  - Possible downward adjustments (delay penalties, weight re-set) and term extensions for negative SMP are not modelled.
    They are now listed as limitations.
