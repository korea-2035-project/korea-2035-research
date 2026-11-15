# Figure 3 caption and methodological note

**Figure 3. Scenario-based sensitivity of South Korea's 2035 renewable target to technological and economic
assumptions.**

**Panel A** shows the modelled renewable share of total electricity generation in 2035:
- for five integrated scenarios (diamonds: A favourable, B central, C adverse technological, D adverse economic,
  E combined adverse);
- for selected single-factor sensitivities (circles).

**Panel B** shows additional generation capital expenditure relative to the government-plan pathway, in USD billion at
2025 prices. It has two components:
- the acceleration increment, for the original accelerated portfolio;
- the restoration premium: the extra capacity needed to return to 30% under scenarios C and E. This requires
  construction limits about 1.6 times plan rates, above the accelerated limits of 1.30.

**Methodological note.**
- **Generation.** The annual capacity-expansion model's accounting is used:
  - additions in 2035 contribute half a year;
  - delayed capacity commissioned after 2035 contributes nothing to 2035 output, but its investment is still incurred.
- **Denominator.** Total generation, 691.5 TWh in the central case.
- **Costs.** IRENA (2026) 2025 installed costs, or the Korean offshore median of 4,550 USD/kW (scenarios D and E).
  Generation capital only: grid, storage and O&M are excluded.
- **Not shown.** Annualised capital recovery (USD bn/yr) is not plotted; see `integrated_scenarios.csv`.
- **Interpretation.** The ranges illustrate sensitivity to selected assumptions. They are not forecasts, confidence
  intervals or probability ranges, and the scenarios are not equally likely.

**Sources:**
- annual LP (`src/korea2035/integrated`);
- Phase One and Phase Two economic results;
- KPX EPSIS;
- 11th Basic Plan for Electricity Supply and Demand;
- IRENA (2026).

Every plotted value is in `uncertainty_band_data.csv`.
