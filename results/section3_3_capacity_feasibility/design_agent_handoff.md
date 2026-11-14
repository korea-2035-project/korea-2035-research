# Design-agent handoff: Section 3.3 figure

**Question.** Can South Korea build and commission enough renewable capacity by 2035 to generate 207.45 TWh?

**One figure.** Horizontal stacked bars of modelled 2035 renewable generation for four deployment scenarios, against
a vertical **207.45 TWh** target line. Data: `figure_data.csv`.

| Bar | Model id | Existing fleet + hydro/bio | Named projects, construction evidence | Named projects, weak evidence | Unnamed additions | Total | Shortfall |
|---|---|---|---|---|---|---|---|
| Historical build rates | `B-e1 sustained` | 60.44 | 0.00 | 0.00 | 42.26 | **102.7** | 104.7 |
| Strict project evidence (historical rates) | `C-C1 hist rates` | 60.44 | 1.97 | 0.00 | 42.19 | **104.6** | 102.8 |
| Government-plan build rates | `B-e4 plan-implied` | 60.44 | 0.00 | 0.00 | 112.92 | **173.4** | 34.1 |
| Expanded pipeline (plan build limits) | `C-C4 plan rates` | 60.44 | 0.94 | 67.09 | 51.07 | **179.5** | 27.9 |

**Styling.**
- Segment order, left to right: existing fleet → construction-evidenced projects → weakly evidenced projects →
  unnamed additions.
- Weakly evidenced projects get a hatched or lighter fill, so the delivery risk is visible.
- Print the total at each bar end and the shortfall as a gap label ("−104.7 TWh").
- Target line label: "30% target under the 11th Basic Plan's 2035 generation (207.45 TWh)".
- X-axis: "Renewable electricity generation in 2035 (TWh)", from 0 to 220.
- Bar sub-labels must state the assumptions:
  - "Historical rates; offshore ≤ 0.005 GW/yr";
  - "Historical rates; 0.75 GW construction-evidenced offshore";
  - "Plan net-addition rates; includes 17.4 GW unidentified offshore";
  - "Plan rates; tracker pipeline; offshore within plan wind cap".
- **Title:** "Modelled 2035 renewable generation under construction and project limits falls short of 30%".
- **Required footnote:** "Modelled maximum generation under the stated annual build limits and project lists, not
  forecasts. Annual energy only; no hourly grid, curtailment or financing constraints. Central capacity factors (wind
  calibrated +19.8% above 2025 observed: optimistic). Sources: author's LP using IRENA, KPX, MOTIE 11th Basic Plan and
  the Phase 2B project register."
- **Do not:**
  - present any bar as a forecast;
  - add the uncapped-offshore 198.8 TWh case or the C2 case to the main figure (appendix only);
  - merge weak and construction-evidenced segments.

**Appendix note (text only).**
- An optimistic upper bound with uncapped offshore commissioning (`C-C4 peak rates`) reaches 198.8 TWh, still
  8.7 TWh short, with 44% of output from weakly evidenced projects.
- The less restrictive C2 case reaches 115.8 TWh, with 9.7% weak evidence and offshore uncapped per year.

## Section 3.3 interpretation (for the essay)

No. Under the tested assumptions South Korea cannot build and commission enough renewable capacity by 2035 to
generate 207.45 TWh:
- **Historical construction rates** deliver about 103–105 TWh, half the requirement. That holds whether or not the
  two offshore projects with construction evidence are included.
- **The 11th Basic Plan's planned net additions** deliver about 173 TWh. That figure already relies on 17 GW of
  offshore wind with no identified project.
- **Adding the full tracked pipeline** within the plan's wind-installation limits gives about 180 TWh, 28 TWh short.
  Roughly 37% of renewable output would then come from projects without construction or financing evidence.

The decisive constraints are annual construction rates (solar and combined wind caps bind in every year) and the
immaturity of the offshore pipeline (only 0.75 GW has construction evidence), not resource potential.

Reaching 30% would need sustained installation about 1.24–1.46 times the plan's net additions, or about 3.5 times
historical rates.

These are modelled maxima under stated limits, based on annual energy accounting. They do not establish hourly grid
reliability or economic feasibility.
