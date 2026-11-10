# Design-agent handoff: Section 3.1 graph

**The question the graph answers.** If South Korea's recent renewable-share growth continues, how far will it remain
from its 2035 target?

**Answer to show.**
- At the 2020–25 pace (0.69 pp/yr) the renewable share reaches about **17.4% in 2035**.
- That is **12.6 pp short of the 30% NDC target** and 8.7 pp below the 11th
  Basic Plan's 26%.
- Reaching 30% needs about **1.95 pp/yr, roughly 2.8× the recent pace**. This is an
  Ember-based comparison against the 30% target, not an official forecast.

## Data: `renewable_share_2000_2035.csv` (one row per year, 2000–2035; blanks are intentional)

| Graph element | Column | Style |
|---|---|---|
| Historical renewable share, 2000–2025 | `actual_share_pct` | Solid line. The main series |
| Recent trend continued, 2025–2035 | `historical_extrapolation_pct` | Dashed line from the 2025 point. Label: "If 2020–25 growth continues (extrapolation, not a forecast)" |
| Required pathway, 2025–2035 | `required_pathway_pct` | A distinct line from the 2025 point to 30%. Label: "Illustrative pathway to 30%" |
| 2035 NDC target | `ndc_target_2035_pct` (30.0) | Marker at 2035. Label: "2035 NDC target: at least 30%" |
| 2035 government plan | `government_plan_2035_pct` (26.0) | Marker at 2035. Label: "11th Basic Plan projection: 26%" |
| *Optional:* 2030 plan milestone | `government_plan_2030_optional_pct` (18.8) | Small marker, only if it does not clutter the chart |

- Annotate the 2035 gap between the dashed line (17.4%) and 30% (≈ 12.6 pp).
- Y-axis: "Renewable share of electricity generation (%)", from 0 to about 32. X-axis: 2000–2035.

**Footnote (required).**
> Historical data: Ember (all producers). The 26% plan projection and the 30% NDC target use the government's
> definition; on that basis the 2025 share was about 9.7% (Ember 10.5%). The extrapolation applies the 2020–25
> average annual change; it is not a forecast. Sources: Ember (2026); MOTIE 11th Basic Plan via KEEI (2026);
> Republic of Korea 2035 NDC (UNFCCC, 2025).

**Do not:**
- extend the actual line beyond 2025;
- smooth or fit the historical series;
- describe the dashed line as a forecast or projection by the government;
- imply that the 26% and 30% markers share Ember's definition.

## Section 3.1 answer (for the essay)

No. Continuing South Korea's recent renewable-share growth would leave it at about 17% in 2035, around
13 percentage points below the 30% target. Meeting the target would need the share to rise roughly
2.8 times faster than in 2020–25. The conclusion holds if the flat 2025 result is excluded:
0.87 pp/yr would give about 19%. This is a historical-trend
extrapolation, not a forecast. Section 3.2 examines how demand growth changes the requirement.
