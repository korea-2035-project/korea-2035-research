# Final figure selection

_The figures are taken unchanged from `results/phase3_integrated_assessment/figures/` (commit `94bffbe`). No PDF
is regenerated. Where a published caption needs correcting, the replacement caption is given here and the original
`figure_captions.tex` is left as it was._

## Principal essay figures

### Figure 1: `fig1_historical_vs_required_growth.pdf` (H1)

**Purpose.** Shows the acceleration gap: historical growth and its trend counterfactual against the paths required
under constant and official demand.

**Reading.**
- Panel (a), official/KPX: trend about 110 TWh in 2035 against 178 / 207 TWh required.
- Panel (b), Ember: a separate accounting basis that must not be compared numerically with panel (a).
- The interval bars are model-consistent and unvalidated beyond five years.

**Caption.** The existing caption is adequate. Add: "Panels use different accounting bases and must not be compared
numerically."

### Figure 2: `fig2_required_vs_feasible_deployment.pdf` (H3)

**Purpose.** Shows the deliverability gap and its dependence on weakly evidenced projects.

**Corrected caption (replaces the 94bffbe caption):**
> Renewable generation deliverable in 2035 under the official demand projection (691.5 TWh; 30% = 207.45 TWh),
> minimum-capacity solutions at unscaled installation limits. Bars separate the existing fleet with hydro and
> bioenergy, named projects with construction or financing evidence, named projects without such evidence, and
> unnamed additions within annual installation limits. "hist rates" pathways apply historical solar and onshore
> limits **but no annual limit on offshore commissioning** (pipeline windows only). The C4 hist bar is therefore an
> upper bound. With the plan's wind installation rate, the same C4 pipeline yields 179.5 TWh ("C-C4 plan rates").
> Plan-rate pathways cap onshore and offshore jointly at the 11th Basic Plan's net wind additions. Sources: Phase 2B
> audited project register; IRENA; KPX; author's model.

**Pairing.** In the text or a small table, set the C4 plan (179.5 TWh) result against the C4 peak (198.8 TWh, upper
bound) result. Source: `definitive_scenario_comparison.csv`.

### Figure 3: `fig3_feasibility_frontier.pdf` (H2 and H4)

**Purpose.** Shows how the required installation multiplier changes with 2035 demand, for three deployment
conditions.

**Corrected caption addition.**
- The multiplier base differs by panel:
  - B-e1: historical sustained rates;
  - C-C2 hist: historical solar/onshore rates with offshore limited only by project windows;
  - C-C3 plan: 11th Basic Plan net additions.
- Multipliers are therefore comparable *within* a panel, not between panels.
- The staircase reflects the 0.25 grid step in m.

## Appendix figures

| Figure | Use | Caption note |
|---|---|---|
| `fig4_total_generation_uncertainty.pdf` | H2 demand cases | adequate as published |
| `fig5_optimisation_comparison.pdf` | Capacity mix by model (A–C) | add: "Model A has no annual installation limits (technical bound). Hist/peak C pathways have no annual offshore limit." |
| `fig6_uncertainty_economics.pdf` | (a) sensitivity; (b) CAPEX | **Appendix only, with warnings.** (a): the "statistical coverage" bar is a mixed-basis calculation (Ember inputs against KPX demand) and should be omitted or labelled as such; the commissioning-delay bar is zero by construction (experiment limitation). (b): the bars mix the unconstrained lower bound (A-market) with pathways that do *not* meet 30% (B-e4, C3 plan rates). They are not costs of achieving the target. Cite the constrained target-meeting schedules (USD 90.9 / 110.4 bn) from `definitive_scenario_comparison.csv` instead. |

## Not recommended for the essay body

- Fig 6(b) as an estimate of the "cost of 30%". Use the classified CAPEX table in `final_findings_validation.md` §7.
- Any figure showing Model A without the label "technical bound (no installation limits)".
