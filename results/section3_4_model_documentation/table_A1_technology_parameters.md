# Table A1. Technology Parameters and Construction Constraints Used in the Capacity-Expansion Model

_All values are model inputs, not optimisation outputs. Stocks (GW) and annual construction flows (GW/yr) are in separate panels. "—" means not applicable to that column; "shared" marks one combined constraint (note 9)._

**A. Installed capacity and existing generation**

| Row | Parameter | Unit | Solar PV | Onshore wind | Offshore wind | Other / system-wide | Type | Note |
|---|---|---|---:|---:|---:|---:|---|---|
| A1.1 | Installed capacity, end-2025 (stock) | GW | 30.346364 | 2.20463 | 0.246 | — | observed | 1 |
| A1.2 | Generation 2025, solar (KPX) | TWh | 37.868633 | — | — | — | observed | 2 |
| A1.3 | Generation 2025, wind (onshore + offshore, not separated by KPX) | TWh | — | — | — | 3.665038 | observed | 2 |
| A1.4 | Generation 2025, hydro (KPX) | TWh | — | — | — | 3.805453 | observed | 3 |
| A1.5 | Generation 2025, bioenergy (KPX) | TWh | — | — | — | 11.949466 | observed | 3 |
| A1.6 | Generation 2025, marine (KPX) | TWh | — | — | — | 0.000022 | observed | 3 |
| A1.7 | Non-VRE renewables held constant to 2035 (hydro + bioenergy + marine), central | TWh/yr | — | — | — | 15.754941 | observed (held constant: model assumption) | 3 |
| A1.8 | Non-VRE renewables, sensitivity range (2018-25 min-max) | TWh/yr | — | — | — | 9.7877-17.1946 | observed range | 3 |

**B. Capacity factors and generation accounting**

| Row | Parameter | Unit | Solar PV | Onshore wind | Offshore wind | Other / system-wide | Type | Note |
|---|---|---|---:|---:|---:|---:|---|---|
| B1.1 | Capacity factor, central | fraction | 0.150208 | 0.212784 | 0.3 | — | estimated from observed data (solar, onshore); external assumption (offshore) | 4 |
| B1.2 | Capacity factor, lower | fraction | 0.14106 | 0.174241 | 0.233 | — | estimated from observed data (solar, onshore); external assumption (offshore) | 4 |
| B1.3 | Capacity factor, upper | fraction | 0.160256 | 0.229084 | 0.42 | — | estimated from observed data (solar, onshore); external assumption (offshore) | 4 |
| B1.4 | Energy conversion at capacity factor 1 | TWh per GW-year | — | — | — | 8.76 | model constant | 5 |
| B1.5 | Generation weight in 2035 of additions commissioned 2026-2034 | fraction | 1 | 1 | 1 | — | model assumption | 5 |
| B1.6 | Generation weight in 2035 of additions commissioned in 2035 | fraction | 0.5 | 0.5 | 0.5 | — | model assumption | 5 |
| B1.7 | Retirements 2026-2035 (default) | GW | 0 | 0 | 0 | — | model assumption | 6 |
| B1.8 | Retirements 2026-2035 (sensitivity, 25-year life) | GW | 0.647 | 0.36 | 0 | — | model assumption (sensitivity) | 6 |

**C. Annual construction limits (flows)**

| Row | Parameter | Unit | Solar PV | Onshore wind | Offshore wind | Other / system-wide | Type | Note |
|---|---|---|---:|---:|---:|---:|---|---|
| C1.1 | Historical sustained limit (2018-25 median net additions) | GW/yr | 3.147724 | 0.160617 | 0.005 | — | model assumption (from observed data) | 7 |
| C1.2 | Historical limit, maximum 5-year mean (2018-25) | GW/yr | 3.166577 | 0.157815 | 0.0346 | — | model assumption (from observed data) | 7 |
| C1.3 | Historical peak limit (2018-25 maximum) | GW/yr | 3.908226 | 0.229845 | 0.1 | — | model assumption (from observed data) | 7 |
| C2.1 | Government-plan solar limit, 2026-2030 | GW/yr | 4.74 | — | — | — | government projection (net) | 8 |
| C2.2 | Government-plan solar limit, 2031-2035 | GW/yr | 2.866667 | — | — | — | government projection (net) | 8 |
| C2.3 | Government-plan COMBINED onshore + offshore wind limit, 2026-2030 (one shared constraint) | GW/yr | — | shared (row C2.3) | shared (row C2.3) | 3.06 | government projection (net) | 9 |
| C2.4 | Government-plan COMBINED onshore + offshore wind limit, 2031-2035 (one shared constraint) | GW/yr | — | shared (row C2.4) | shared (row C2.4) | 2.866667 | government projection (net) | 9 |
| C3.1 | Offshore annual limit in C-* hist and peak rates pathways | GW/yr | — | — | None | — | model assumption | 10 |
| C3.2 | First year unnamed additions permitted, Model B | year | 2026 | 2026 | 2030 | — | model assumption | 11 |
| C3.3 | First year unnamed additions permitted, Model C | year | 2026 | 2026 | None | — | model assumption | 11 |
| C3.4 | Last year of construction / commissioning | year | 2035 | 2035 | 2035 | — | model assumption | 5 |

**D. Indicative capital costs**

| Row | Parameter | Unit | Solar PV | Onshore wind | Offshore wind | Other / system-wide | Type | Note |
|---|---|---|---:|---:|---:|---:|---|---|
| D1.1 | Capital cost (total installed cost, global weighted average) | 2024 USD/kW | 691 | 1,041 | 2,852 | — | external assumption | 12 |

**E. Resource-potential limits**

| Row | Parameter | Unit | Solar PV | Onshore wind | Offshore wind | Other / system-wide | Type | Note |
|---|---|---|---:|---:|---:|---:|---|---|
| E1.1 | Resource potential, technical (cap on 2035 generation) | TWh/yr | 3,117 | 781 | 1,176 | — | external assumption (secondary-reported) | 13 |
| E1.2 | Resource potential, market (cap on 2035 generation) | TWh/yr | 495 | 52 | 119 | — | external assumption (secondary-reported) | 13 |

**Sources.** The author's calculations use:
- IRENA (2026), *Renewable Capacity Statistics 2026* (IRENASTAT extract 2026 H1);
- KPX EPSIS (2026), annual generation by energy source and by generation source;
- MOTIE (2025), *11th Basic Plan for Electricity Supply and Demand* (annex table of renewable capacity outlook);
- IRENA (2025), *Renewable Power Generation Costs in 2024*;
- KWEA (2024), *Journal of Wind Energy* 15(3);
- KEA, *New & Renewable Energy White Paper 2020* (as reported by Hankook Ilbo, 22 July 2024).

Implementation: `src/korea2035/integrated/` (model code revision `94bffbe`).

**Notes.**
1. **Installed capacity** is the end-of-year stock from IRENA. Onshore and offshore are separated from IRENA's
   component records. IRENA's offshore figure (0.246 GW) is below the 0.292 GW of named operating projects. The
   model uses the IRENA value.
2. **2025 generation** is on the official KPX basis: utilities total, "strict renewables" = solar + wind + hydro +
   bioenergy + marine. KPX does not report onshore and offshore wind separately. These values document the baseline
   and calibrate the model; they are not decision variables.
3. **Hydro, bioenergy and marine** (KPX 2025) are held constant at the 2025 level in every 2035 scenario. They are
   an additive constant in the generation equation. The 2018–25 minimum–maximum is used only as a sensitivity.
   Fuel cells, IGCC and clean hydrogen/ammonia are excluded.
4. **Capacity factors.**
   - Solar and onshore are effective factors: KPX generation divided by 8.76 × the average of opening and closing
     IRENA capacity, for each year 2018–25. The central value is the median, and the bounds are the minimum and
     maximum. Curtailment and outages are therefore embedded.
   - The "onshore" factor is the national wind factor, which includes the small existing offshore fleet.
   - Offshore wind has no Korean generation series, so 0.30 is a labelled researcher midpoint between KWEA 2024
     (0.233) and IRENA's 2024 global average (0.42).
   - In calibration against 2025, the central solar factor reproduces KPX solar to within −0.9%. Wind is
     over-predicted by +19.8%, because 2025 was the lowest wind year of 2018–25. The wind assumption is therefore
     optimistic.
5. **Generation accounting.** 2035 generation is 8.76 × CF × GW (TWh) for the end-2025 stock plus additions.
   - Additions commissioned in 2026–2034 count fully in 2035.
   - Additions commissioned in 2035 count with weight a = 0.5 (half-year availability). a = 0 and a = 1 are tested
     as sensitivities.
   - Construction and commissioning are possible in every year from 2026 to 2035, subject to note 11.
6. **Retirements** are zero by default. The sensitivity retires 2001–2010 additions after a 25-year life.
7. **Historical construction limits** are statistics of IRENA annual *net* additions over 2018–25. They are
   benchmarks, not physical limits.
   - Each applies separately to each technology, and to named and unnamed additions together.
   - In C-* "hist"/"peak" pathways only the solar and onshore values are applied (note 10).
8. **Government-plan solar limits** are the plan's *net* capacity change per year:
   - 2026–2030: (55.7 − 32.0)/5;
   - 2031–2035: (72.9 − 55.7)/6.

   These use the plan's own capacity basis (2025: solar 32.0 GW, wind 3.0 GW), which differs from IRENA's
   30.35 / 2.45 GW. Gross construction would be higher than net.
9. **Government-plan wind limit: one combined constraint.** The plan projects wind (onshore + offshore) only, so the
   model imposes one shared constraint on the two technologies together:
   - Σ (onshore + offshore additions) ≤ 3.06 GW/yr in 2026–2030, i.e. (18.3 − 3.0)/5;
   - ≤ 2.8667 GW/yr in 2031–2035, i.e. (35.5 − 18.3)/6;
   - in total, 29.63 GW over 2026–2035.

   There are **no separate onshore and offshore limits** in plan pathways. The two "shared" cells refer to the same
   constraint and must not be added. The LP decides how the shared limit is split between onshore and offshore.
10. **Offshore wind construction limits by scenario.**
    - **B-e1 / B-e2 / B-e3:** offshore has its own historical limit (0.005 / 0.0346 / 0.10 GW/yr), and all offshore
      is unnamed, permitted from 2030.
    - **B-e4 and C-* plan rates:** offshore shares the combined wind limit (note 9).
    - **C-* "hist" and "peak" rates (including the strict case C-C1):** **no annual offshore limit** is imposed.
      Offshore is limited only by the eligible capacity of named projects and their commissioning windows. In C-C1
      this means at most 0.749 GW in total; in C-C4 peak, up to 14.3 GW in a single year.
11. **Unnamed capacity** is capacity not attached to any named project. In Model B it is permitted for solar and
    onshore from 2026, and for offshore from 2030. In Model C, unnamed offshore is not permitted (except in the
    labelled "+ unidentified offshore" variant), so all Model C offshore must come from eligible named projects.
12. **Capital costs** are IRENA's 2024 global weighted-average total installed costs, in 2024 USD/kW. They are not
    Korea-specific. They are used for the minimum-CAPEX objective and for indicative capital, and exclude grid
    connection, storage, financing, O&M and development costs. No WACC, O&M or NPV enters the LP.
13. **Resource potentials** are secondary-reported KEA White Paper 2020 values. They are imposed only in the Model A
    technical bound (A-technical, A-market), which has no annual construction limits. They do not apply to the four
    principal scenarios.
