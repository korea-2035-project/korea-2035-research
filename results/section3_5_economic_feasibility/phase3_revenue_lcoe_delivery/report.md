# Economic Feasibility, Phase Three: cost recovery and verified financing for the accelerated 2035 pathway

> **Superseded figures (2026-11 correction).** Korean- and global-cost LCOE, coverage and break-even values in this file use the superseded US-CPI conversion of LBNL costs. Current values are in `correction_2026-11/` (see `model_reconciliation_report.md`). The rest of the content is unchanged.


**Research question.** Under what revenue, investment-cost and financing conditions could South Korea's accelerated
renewable pathway recover its costs, and how much of the required project capacity is supported by independently
verified financing evidence?

**Scope.**
- **New, separate work.** All outputs are in this folder. Phase One, Two and Five outputs, the annual LP and all figures
  are unchanged; this is hash-verified in `preservation_hashes_after.csv`.
- **Methods.** Full detail is in `appendix_C_economic_methods.md`.

## 1. What is new relative to Phases One and Two
1. **Full LCOE.** It includes capital and fixed O&M for all three technologies, under international and Korea-specific
   costs. Phase Two computed capital recovery only, for solar and offshore.
2. **Korean revenue rebuilt from primary sources.** It now comes from KEA auction notices and results (2023–2026), the
   RPS weight annex and KPX SMP. Ceilings, awards, SMP and REC are kept in separate categories.
3. **Correction to Phase Two.** KEA ceilings and award averages are *bid* prices on an "SMP + 1 REC" basis. The signed
   20-year price applies the REC weight:
   `contract price = 86,350 + (bid − 86,350) × weight`.
   - For a project whose confirmed weight is 2.5 (the minimum for non-coastal offshore), a bid at the 2026 H1
     fixed-bottom ceiling of 171,229 KRW/MWh corresponds to a contract price of **298,548 KRW/MWh**.
   - This is not an award or a signed price, and not an absolute maximum: higher-weight (farther or deeper) sites can
     exceed it.
   - The legal version and settlement were verified on 2026-11-18 (`verification/auction_rec_weight_verification.md`).
   - Phase Two compared costs with 176,565 KRW/MWh directly, and so understated the offshore revenue ceiling by roughly
     40%.
   - The Phase Two files are left unchanged; this report supersedes that one comparison.
4. **Revenue model.** It is real/nominal-consistent and gives coverage ratios, required contract prices and break-even
   real discount rates. Asset life (30 yr), contract term (20 yr) and financing tenor are kept distinct.
5. **Offshore financing evidence, re-audited project by project.** The three-way financing split is
   documented / none found / affirmatively not secured. The capital outside documented financing is reported as
   indicative exposure.

## 2. Analysis A: costs, revenues and cost recovery

### 2.1 Minimum required revenue (LCOE, real 2025, central CF, 30-yr life)

| Technology | Cost basis | 5% real | 8% real | 11% real |
|---|---|---:|---:|---:|
| Solar PV | IRENA global | 56 USD/MWh (80k KRW) | 68 (97k) | 82 (116k) |
| Solar PV | Korea (LBNL) | 76 (107k) | 95 (135k) | 116 (165k) |
| Onshore wind | IRENA global | 60 (86k) | 73 (103k) | 86 (123k) |
| Onshore wind | Korea (LBNL) | 102 (145k) | 129 (184k) | 160 (227k) |
| Offshore wind | IRENA global | 115 (163k) | 141 (201k) | 171 (243k) |
| Offshore wind | Korean project median | 155 (220k) | 196 (279k) | 241 (343k) |
| Offshore wind | Korea (LBNL) | 173 (246k) | 220 (313k) | 273 (388k) |

- **Effect of the financing rate.** Moving from 5% to 11% real raises LCOE by 45–58%. This is larger than the switch
  from global to Korean offshore CAPEX (+39% at 8%).
- **Effect of the capacity factor.** CF is the other first-order driver: offshore coverage at Korean median costs moves
  from 0.62 to 1.12 across the model's CF range.

### 2.2 Korean revenue benchmarks (`revenue_benchmarks.csv`; all primary unless stated)

| Benchmark | Value (KRW/MWh, nominal) | What it is |
|---|---:|---|
| Solar award average, 2026 round 1 (863 MW) | 146,920 | **award average** (bid basis); contract = same at weight 1.0, 134,806 at 0.8 |
| Solar award average, 2025 H1 (46 MW) | 154,664 | award average; under-subscribed round |
| Onshore ceiling, 2025 H2 | 163,846 → contract ≤ 179,345 | **ceiling** (upper bound); no award published |
| Offshore fixed-bottom ceiling, 2026 H1 / H2 | 171,229 / 168,937 → contract ≤ 298,548 / 292,818 | **ceiling** (upper bound for weight-2.5 projects only; 2.5 is the regulatory minimum, so higher-weight sites can exceed it); awards never published |
| Offshore ceiling, 2024 and 2025 H1 | 176,565 | ceiling |
| Mainland SMP, 2025 (mean of monthly) | 112,678 | **wholesale spot**; not securable by a new project |
| REC spot, 2025 | ≈71,900 per REC | spot (secondary source); new-plant REC issuance ends with the RPS transition |

- **What the notices say about non-disclosure.** KEA notices state that results beyond each bidder's own are not
  disclosed. No offshore or onshore award price, and no signed-contract price, exists in the public record.
- **The post-2027 contract market.** New entrants will sign long-term "SMP + difference" contracts with KEPCO
  (KEA 2026 briefing). Prices, indexation and volumes have not been published.

### 2.3 Coverage ratio (levelised real revenue ÷ LCOE) at 8% real, and break-even real rate

| Technology | Revenue case | Coverage, IRENA costs | Coverage, Korean costs | Break-even real rate, Korean costs |
|---|---|---:|---:|---:|
| Solar PV | award average, w = 1.0 | 1.28 | 0.92 | 6.8% |
| Solar PV | award average, w = 0.8 | 1.19 | 0.86 | 5.9% |
| Onshore wind | ceiling, w = 1.2 (**upper bound**) | 1.41 | 0.79 | 4.8% |
| Offshore wind | ceiling, w = 2.5 (**upper bound for w = 2.5 projects only**) | 1.11 | 0.80 (median) / 0.71 (LBNL) | 4.5% / 3.0% |
| Offshore wind | 85% of ceiling, w = 2.5 (**inferred**) | 0.89 | 0.64 / 0.57 | 1.7% / 0.5% |
| Offshore wind | ceiling, w = 3.0 (illustrative weight) | 1.25 | 0.90 / 0.80 | 6.4% / 4.7% |

Break-even rates assume post-contract revenue at real historical SMP; with zero post-contract revenue they fall by
1–4 points.

- **Solar.** Observed awards recover international-cost solar at any tested rate. Korean-cost solar recovers only at
  about 7% real or below, which is consistent with two consecutive under-subscribed solar rounds.
- **Onshore wind.** At Korean costs, even the ceiling recovers costs only below about 5% real.
- **Offshore wind.** The ceiling-derived contract price recovers Korean-level costs only if three things hold together:
  - real financing costs of about 3–4.5% (≈5–6.5% nominal);
  - bids close to the ceiling;
  - a REC weight of at least the regulatory minimum of 2.5 (weights rise with connection distance and depth, up to 4.9).

  At 8% real a gap of 20–29% remains, and at 11% real one of 33–41%. This revises Phase Two's "doubtful at any rate"
  to "**conditional on low-cost, policy-linked finance**", which is consistent with:
  - Sinan Wui's 85% debt from 18 domestic lenders, including the National Growth Fund;
  - the 2026 H1 offshore round's ~2:1 subscription.
- **Required prices.** The flat nominal contract price needed at 8% real is ≈267k KRW/MWh at IRENA costs and
  380–429k at Korean costs, against ≤299k available at the ceiling and base weight.
- **Sensitivities** (`revenue_coverage_sensitivity.csv`):
  - 3% inflation lowers offshore coverage by about 10%;
  - zero post-contract revenue lowers it by about 7%;
  - repaying capital within the 20-yr contract raises required revenue by 10–12%.

**Limits of the indicator.** The coverage ratio is a screening indicator, not an investment appraisal. It omits tax,
depreciation, debt structure, curtailment beyond the effective CF, grid reinforcement and balancing costs. For onshore
and offshore wind the revenue side is a bound, not an observed price.

## 3. Analysis B: offshore financing and delivery evidence

### 3.1 Reconciliation (`offshore_reconciliation.csv`)
- **Milestone-supported new pipeline: 5.001 GW** net of capacity already operating in 2025, counted once per project.
  The Phase Two definition gives 5.007 GW gross, and that figure is still reproduced.
  - **Construction: 0.749 GW net.** This is Sinan Wui 390 MW plus Yeonggwang Nakwol 359.1 MW. Nakwol unit 1 (5.7 MW)
    has been operating since 2 Dec 2025 and belongs to the 2025 baseline. This 0.749 GW is the same group as the model's
    C1 tier (0.75 GW in Section 3.4).
  - **Auction award: 4.252 GW** (16 projects, 2023–2026 rounds).
- **Overlaps.** Both constructing projects also hold awards; they are counted once.
- **Exclusions.**
  - 4 projects operating by 2025 (0.286 GW; the model's baseline holds 0.246 GW, a source difference not resolved
    here);
  - 59 terminal projects;
  - 6 duplicate, umbrella or unresolved rows;
  - no duplicate project keys.
- **Reproduction.** Phase Two's 5.0 GW and 0.39 GW are reproduced exactly.

### 3.2 Financing status against the 22.645 GW requirement (`offshore_financing_split.csv`)

| Class | GW | Share of 22.645 GW |
|---|---:|---:|
| F1 documented financing commitment / close (Sinan Wui) | 0.390 | 1.7% |
| F2a preparatory evidence only (Wandogeumil 1–2 arranger mandates; Geumodo FID target 2027-12) | 0.752 | 3.3% |
| F2b award or construction documented, no financing evidence identified (incl. Nakwol, 97.5% built) | 3.859 | 17.0% |
| Required capacity with no construction or award evidence yet | 17.644 | 77.9% |
| *Context:* F3 affirmative evidence not secured (Firefly 0.75 GW, terminal; outside the requirement) | 0.750 | – |

- **Unverified is not unfinanced.** The 22.255 GW outside F1 has **unverified** financing status, which is not the same
  as being unfinanced.
  - Nakwol is nearly complete, so it is almost certainly financed, but its terms are undisclosed.
  - Conversely, an award is not a financed project: Firefly lost its award after failing to sign its REC contract.
- **Indicative capital exposure** (`offshore_indicative_exposure.csv`; *not* a financing deficit):
  - US$65.2bn at IRENA cost, or US$101.3bn at the Korean median, for the 22.255 GW;
  - of which US$13.5–21.0bn is for projects already awarded or under construction.

### 3.3 Commissioning compatibility (indicative; `offshore_award_pace.csv`)
- **Required award pace.** The 17.6 GW without milestones must still be awarded and built. Korean award-to-COD
  intervals are:
  - Nakwol: 2 years to the first unit;
  - Jeonnam 1: about 3 years;
  - Sinan Wui: 5 years (target).

  This implies awards of about 2.5–4.4 GW a year in 2027–2030/33.
- **Recorded awards.** Register awards were 1.43 GW (2023), 1.14 (2024; 1.89 officially including Firefly),
  0.68 (2025) and 1.75 (2026 H1).
- **2026.** The year offers about 4 GW (H1 + H2), the first year at the required pace. It is offered, not awarded.
- **After 2026.** Later volumes move to the contract market, whose volumes and prices are unpublished.
- **Documented target dates.** Identified projects with documented target CODs ≤ 2035 total 32.5 GW, but 27.5 GW of
  that has no construction or award evidence.

### 3.4 Case evidence (used only where directly relevant)
- **Jeonnam 1.** Shows that a 20-year fixed-price contract with a state-owned offtaker can support non-recourse
  financing (KRW 615bn, nine lenders). It also shows an eight-year path from licence to operation.
- **Firefly/Bandibuli.** Shows that an award does not secure revenue: the project failed at the contract-signing step.
  The fixed nominal price was the reported reason.
- **Limits.** These two cases illustrate mechanisms; they do not estimate failure or success rates.

## 4. Analysis C: minimum-cost mix
- **Result.** Not material (`mincost_check.csv`).
  - At m\* every construction limit binds, and the minimum-CAPEX mix equals the reported mix.
  - At the committed multiplier, minimum CAPEX saves 0.65%.
- **Decision.** No separate optimisation was justified, and the result is omitted from the essay.

## 5. Integrated assessment

| Question | Finding | Evidence strength |
|---|---|---|
| **A. Investment requirement** | +US$26.7bn (IRENA) to +US$35.2bn (Korean offshore cost) over the government plan; offshore 58–68% of it | modelled (unchanged Phase One) |
| **B. Cost recovery** | **Solar:** recovers at observed awards with international costs; with Korean costs only at ≤ ~7% real. **Wind:** observable revenue limits are ceilings. Offshore at Korean costs recovers only with ≤ ~4.5% real finance and ceiling-level bids; international-cost offshore recovers up to ~10% real | primary prices; costs and rates assumption-dependent |
| **C. Financing and delivery readiness** | 0.39 GW (1.7%) of 22.6 GW has documented financing; 5.0 GW (22%) has an award or construction; required award pace has not yet been achieved; the revenue regime for most of the remaining capacity is unpublished | primary/secondary project evidence |

These are distinct properties:
- **Economic cost (A)** is a modelled requirement.
- **Project-level viability (B)** is conditional, not demonstrated.
- **Verified financing (C)** is very limited.
- **Commissioning feasibility (C)** depends on future awards under an unpublished regime.

## 6. Final research judgement
**Conditions under which the accelerated pathway could recover its costs.**
1. **Investment cost.** Capital costs near the lower end of the Korean evidence. Offshore at or below the Korean project
   median of ≈US$4,550/kW, and onshore and solar well below LBNL's Korean values. Alternatively, higher realised
   capacity factors: at 8% real, offshore would need ≈0.38 at the Korean median cost, against the model's 0.30 (coverage
   scales in proportion to CF).
2. **Revenue.** Contract prices close to current ceilings after REC weighting:
   - offshore ≈ 290–300k KRW/MWh nominal at weight 2.5, or more at higher weights;
   - the successor contract market must offer equivalent terms.
3. **Financing.** Real financing costs of about 3–5% for offshore and onshore, and ≤ ~7% for solar. In practice this
   means the concessional, policy-linked lending seen at Sinan Wui, not commercial rates of 8–11% real.

**Does the existing evidence show these conditions are likely to be met by 2035?** No; it shows they are attainable for
some projects, not for the pathway.
- **What the evidence demonstrates.**
  - A working contract mechanism exists.
  - One large financing has been documented (0.39 GW).
  - Competitive interest in offshore rounds has been rising.
- **What it does not demonstrate.**
  - Award prices, which are undisclosed.
  - Financing for 98% of the required offshore capacity, which is unverified.
  - An award pace consistent with 22.6 GW by 2035.
  - The terms of the post-2027 contract market.

**Verdict.** The accelerated pathway is **potentially financeable under specific, evidenced conditions**. It is **not
supported by sufficient verified commitments**. The economic case is conditional, and the binding uncertainty lies in
financing terms and delivery pace, not in the aggregate capital sum.

## 7. Does this work strengthen the economic-feasibility argument?
Yes, materially, in three ways.
1. **It replaces an undisclosed comparison with a primary, formula-based one.** The new comparison is between full LCOE
   and REC-weighted contract revenue. It corrects a substantive understatement of offshore revenue in Phase Two.
2. **It turns "financeable but doubtful" into explicit thresholds.** These are break-even real rates and required
   contract prices that can be checked against future award and financing disclosures.
3. **It separates unverified from unfinanced capacity.** Each figure is tied to an individual project record.

It does not resolve the two largest data gaps: undisclosed award prices, and the terms of the post-2027 contract market.

## 8. Data gaps preventing a stronger comparison
- **Offshore and onshore award prices.** Never published; KEA states that results other than the bidder's own are not
  disclosed.
- **Project-specific REC weights.** The formula is now verified (Annex 2 note 8). Projects' connection distances and
  depths, and therefore their confirmed weights, are unpublished.
- **Loan pricing and WACC.** Not public for any Korean offshore project.
- **The post-2027 contract market.** No price, indexation or volume rules have been published.
- **REC spot averages.** Only a secondary source was found, and they are not used in the coverage calculation.

## 9. Verification addendum (2026-11-18)
Details are in `verification/`. The correction log is `verification/corrections_log.md`.

**REC-weighted contract price: verified.**
- **Legal version.** The guideline version in force on the 2026 H1 notice date was MCEE notice 2025-3. Its offshore rules
  are identical to MOTIE 2025-79 and MCEE 2026-233, both archived.
- **Weights.** 2.5 is the minimum weight for non-coastal offshore wind.
- **Settlement.** KEA's FAQ confirms that the contract price is the total revenue per MWh: SMP is capped at the fixed price
  and the REC payment is floored at zero.
- **Numbers and labels.** No revenue, coverage or break-even number changes. The offshore figures are relabelled as bounds
  "for w = 2.5 projects only".
- **Limitations now added.** Delay-related price reductions, weight re-set at facility confirmation, and term extensions
  for negative SMP are not modelled.

**The three ≈0.75 GW figures are different groups** (`verification/offshore_075gw_reconciliation.md`):
- the C1 construction-evidenced group of 0.749 GW (Sinan Wui and Nakwol net);
- the F2a preliminary-financing group of 0.752 GW (Wandogeumil 1–2, Geumodo);
- Firefly, 0.750 GW, terminal.

**Correction.** Nakwol's 5.7 MW unit operating since Dec 2025 is removed from new capacity.
- Pipeline: 5.007 → 5.001 GW.
- F2b: 3.865 → 3.859 GW.
- Residual: 17.638 → 17.644 GW.
- Total unverified exposure is unchanged.

**Sinan Wui.** The undated "halted (vessel problems)" report is a pre-construction status from a 2025 article. It is
superseded by the MCEE construction-start release of 16 Jul 2026.

**None of these findings changes the conditional economic-feasibility judgement in Section 6.**

## Files
- **Analysis A:**
  - `lcoe_results.csv`, `required_revenue.csv`, `recovery_period_stress.csv`;
  - `contract_revenue_cases.csv`, `revenue_benchmarks_converted.csv`;
  - `revenue_coverage.csv`, `revenue_coverage_sensitivity.csv`, `breakeven_rate.csv`;
  - `merchant_reference.csv`, `fx_cpi_used.csv`.
- **Analysis B:**
  - `offshore_project_evidence_flags.csv`, `offshore_reconciliation.csv`, `offshore_financing_split.csv`;
  - `offshore_indicative_exposure.csv`, `offshore_award_pace.csv`.
- **Analysis C:** `mincost_check.csv`.
- **Proposals:** `table3_proposed.md`, `section3_5_proposed.md`, `appendix_C_economic_methods.md`,
  `evidence_limitations_register.md`.
- **Reproduction:** `README_reproduce.md`, `tests_baseline.txt`, `tests_phase3.txt`,
  `preservation_hashes_before.csv`, `preservation_hashes_after.csv`.
