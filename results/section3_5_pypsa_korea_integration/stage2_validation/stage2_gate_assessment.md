# Stage Two gate assessment (for review: Stage Three NOT started)

| Gate | Verdict | Evidence | Remaining limitations | Corrective action if incomplete |
|---|---|---|---|---|
| **G1** Software and solver | **PASS** | Isolated `pypsa-kr` environment (PyPSA 1.4.0, linopy 0.10.1, HiGHS 1.16.0); lockfile of 320 packages. Smoke test reproduces two hand-computed optima exactly (47,200; 142,200 with 100 MWh shed). Historical v0.3.0 environment shown resolvable (141 s, pinned) but not installed; the cause of the Stage One stall was identified | Simplex runtime 8–34 min per 3-hourly baseline; interior point was ill-conditioned (resolved by cost scaling and tie-breaking) | — |
| **G2** Hourly weather | **PASS (with limitations)** | ERA5 2025 (same year as validation) via Open-Meteo `models=era5`; 270 points at 0.25°; 8,760 h with no gaps; SHA-256 manifest. No year substitution. Solar shape r = 0.95 vs KPX; solar energy within 2.5–13%. CDS access shown to be not essential (setup documented) | One weather year; onshore wind under-predicted (ERA5 CF 13.7% vs effective 21.3%); point sampling | Add weather years (free); site-level wind calibration on a non-validation year |
| **G3** Data and storage | **PASS** | Conda caches cleaned (+1.1 GB). Workspace 195 MB + environment 1.7 GB; free disk 11 GB (≥ 5 GB floor kept throughout). The 25 GB target was unnecessary because global pypsa-earth bundles are not needed for a fixed-capacity dispatch model. `data_inventory.csv`: URLs, versions, access dates, licences, SHA-256. No user data deleted | KPX/EPSIS raw kept local (redistribution unconfirmed); GEM gas/coal trackers need a form download (not done) | User-owned caches that could be cleared **only with your approval**: `~/Library/Caches` 15 GB (CocoaPods 2.6, Yarn 2.5, Google 2.5, Firefox 2.0, VS Code 1.6, pip 0.5, Homebrew 0.3 GB); `~/Library/Developer` 43 GB; `/opt/anaconda3` 4.8 GB. None is needed for Stage Two |
| **G4** Historical baseline validated | **PARTIAL** | New 2025 baseline executed (optimal). Dispatch layer validated in the single-node diagnostic (nuclear +1.9%, coal −5.7%, LNG +1.6%, no unserved energy). **The pre-registered primary FAILS**: 2.73% unserved energy; nuclear −13%, coal −23%, LNG +31%. The pre-registered sensitivity (3× line capacity) passes 14/16 checks but still sheds 0.06% | The network layer (line ratings and 2018 topology) is unvalidated and decisive. Not a reproduction of published PyPSA-Korea | Obtain KEPCO/KPX transmission data (circuit-km and ratings by voltage; 765/345 kV corridors; HVDC #3; the long-term transmission plan); rebuild ratings; re-run the pre-registered checks |
| **G5** 2035 conventional fleet | **PARTIAL** | `2035_conventional_fleet.csv` from the 11th Basic Plan annex plus the KPX/EPSIS unit list. Nuclear 31.65 GW (listed units; plan interpolation 32.84). Coal 25.89 GW after 28 listed retirements (interpolation 25.76). LNG 65.3 GW (plan interpolation). Pumped storage 5.2 GW; BESS 2.1 GW. Status classes separate operating, listed plan units, programme totals and assumptions. No invented coordinates | LNG additions (18.7 GW), SMR, CHP, Yongin LNG, BESS and new pumped storage are **not located**; Shin-Hanul 3–4 COD not stated; retirement year per coal unit not stated; 2038 coal not reproducible (ammonia co-firing counted as coal); **2035 transmission infrastructure undocumented** | Full 11th Basic Plan unit annex; KEPCO long-term transmission plan; KPX LNG unit list |

## Integration inputs for 2035 (prepared, not run)
- **Portfolio:** B-e4 × 1.30371, verified as 79.62 / 18.16 / 22.92 GW (solar / onshore / offshore; 22.68 GW of
  offshore unidentified).
- **Siting:** two rules (R1: existing distribution and project pipeline; R2: resource-weighted). They relocate 15.7 GW
  of solar, 12.6 GW of onshore and 11.6 GW of offshore between clusters (`siting_rule_comparison.csv`), and are kept for
  sensitivity.
- **Potential vs the annual model (2025 weather):**
  - solar 112.4 vs 104.8 TWh;
  - onshore 21.8–23.4 vs 33.9 TWh;
  - offshore 63.7–64.2 vs 60.2 TWh.

  The onshore gap reflects the known ERA5 bias.
- **Accounting rules:**
  - hydro and bioenergy counted once;
  - storage output never counted as renewable;
  - 2035 grid demand = 691.5 × 0.952 = 658.3 TWh (assumption), with the 30% share keeping 691.5 TWh as its
    denominator.

## Is the 2035 transmission comparison scientifically defensible now?
**No, not yet.**
- The experiment would vary the network, and the network layer is precisely what failed validation. Its behaviour
  depends threefold on an unresolved line-rating convention.
- Case B also lacks a documented reinforcement.
- Running Case A/B now would mostly measure artefacts of OSM-derived 2018 line data.

## Recommendation
**Do not proceed to Stage Three as currently specified.** Options for your decision:
1. **Close G4 first (preferred).**
   - Obtain KEPCO/KPX transmission statistics and the long-term transmission plan.
   - Rebuild the line ratings, then re-validate against the same pre-registered tolerances.
   - Only then define Case A/B.
2. **Redesign to a defensible reduced experiment.** A single-node or few-zone 2035 integration analysis (curtailment,
   unserved energy and storage needs for the 207.45 TWh portfolio), with no claim about transmission. The dispatch
   layer validated well without the network. This is a design change that needs your approval.
3. **Fallback.** Report the Stage One/Two findings qualitatively in Section 3.5.
