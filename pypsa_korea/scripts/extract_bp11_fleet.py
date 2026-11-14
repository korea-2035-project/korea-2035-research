"""G5: documented 2035 conventional fleet evidence base (no model run).

Sources
  * 11th Basic Plan annex (MOTIE, 2025-02-21; archived data/raw/phase2/motie_11th_bp_annex_pdf, pages 5 and 7):
    capacity outlook 2023/2030/2038 by source; nuclear units to be built (Shin-Hanul #2, Saeul #3-4, Shin-Hanul #3-4);
    28 coal units retired and converted to LNG by 2036; 12 further coal units converted 2037-38; new-build programme
    (CHP 2.2 GW 2031-32, SMR 0.7 GW 2035-36, zero-carbon market 1.5 GW, large nuclear 2.8 GW 2037-38); ESS 2.1 GW
    secured from 2026; Yongin cluster LNG 3 GW (2030~).
  * KPX/EPSIS 2025 unit list (menu 060105) for operating units and unit capacities.
  * WRI GPPD v1.3 for site coordinates (via configs/plant_site_mapping.csv); new units at existing sites inherit that
    site's coordinates only where the plan/unit name identifies the site.
Status classes: operating_2025 | government_plan_listed_unit | government_plan_programme_total | model_assumption.
Nothing here is a forecast; announced/planned items are not treated as certain.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from fetch_common import RAW, WORK  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
CFG = Path(__file__).resolve().parents[1] / "configs"
OUT = REPO / "results/section3_5_pypsa_korea_integration/stage2_validation"
ANNEX = "MOTIE 11th Basic Plan annex (2025-02-21), p.5/p.7"
PLAN_CAP = {2023: {"nuclear": 24.7, "coal": 39.2, "lng": 43.2, "renewables": 30.0, "new_energy": 1.4, "phs": 4.7, "other": 1.3, "zero_carbon_reserve": 0.0},
            2030: {"nuclear": 28.9, "coal": 31.7, "lng": 58.8, "renewables": 78.0, "new_energy": 2.9, "phs": 5.2, "other": 0.7, "zero_carbon_reserve": 0.0},
            2038: {"nuclear": 35.2, "coal": 22.2, "lng": 69.2, "renewables": 121.9, "new_energy": 4.0, "phs": 10.4, "other": 0.7, "zero_carbon_reserve": 4.6}}
RETIRE_BY_2036 = {"Taean": [1, 2, 3, 4, 5, 6], "Dangjin": [1, 2, 3, 4, 5, 6], "Boryeong": [5, 6], "Samchonpo": [3, 4, 5, 6], "Donghae": [1, 2],
                  "Hadong": [1, 2, 3, 4, 5, 6], "Yeongheung": [1, 2]}
CONVERT_2037_38 = {"Yeongheung": [3, 4], "Hadong": [7, 8], "Dangjin": [7, 8], "Taean": [7, 8], "Boryeong": [3, 4, 7, 8]}


def interp(year: int, k: str) -> float:
    return PLAN_CAP[2030][k] + (PLAN_CAP[2038][k] - PLAN_CAP[2030][k]) * (year - 2030) / 8


def build() -> tuple[pd.DataFrame, pd.DataFrame]:
    e = pd.read_csv(RAW / "epsis/epsis_060105_gen_by_plant_2025.csv")
    e = e[e.fuel_ko.isin(["원자력", "유연탄", "무연탄", "양수"])].copy()
    e["site"] = e["plant_ko"].astype(str).str.replace(r"\s*[#\d].*$", "", regex=True).str.strip()
    e["unit"] = e["plant_ko"].astype(str).str.extract(r"#(\d+)")[0].astype(float)
    mp = pd.read_csv(CFG / "plant_site_mapping.csv").set_index("site")["gppd_name"]
    g = pd.read_csv(RAW / "gppd/global_power_plant_database.csv", low_memory=False)
    g = g[g.country == "KOR"].drop_duplicates("name").set_index("name")

    def loc(site):
        nm = mp.get(site)
        if isinstance(nm, str) and nm in g.index:
            return g.at[nm, "longitude"], g.at[nm, "latitude"], f"GPPD site '{nm}'"
        return np.nan, np.nan, "not located"
    rows = []
    tech_of = {"원자력": "nuclear", "유연탄": "coal", "무연탄": "coal", "양수": "phs"}
    for r in e.itertuples():
        tech = tech_of[r.fuel_ko]
        lon, lat, lb = loc(r.site)
        st, in35, note = "operating_2025", True, ""
        if tech == "coal" and r.site in RETIRE_BY_2036 and r.unit in RETIRE_BY_2036[r.site]:
            st, in35, note = "operating_2025", False, "listed for retirement and LNG conversion by 2036 (annex p.5); assumed retired by end-2035 (model assumption: exact year per unit not in annex)"
        elif tech == "coal" and r.site in CONVERT_2037_38 and r.unit in CONVERT_2037_38[r.site]:
            note = "listed for conversion 2037-38 (after 2035): in 2035 fleet"
        elif tech == "nuclear":
            note = "plan premise: continued operation of existing units (계속운전 전제); requires licence extension where design life expires"
        if r.capacity_kw <= 0:
            st, in35, note = "retired_or_zero_2025", False, "zero capacity in EPSIS 2025"
        rows.append({"unit": r.plant_ko, "tech": tech, "mw": r.capacity_kw / 1000, "status_class": st, "in_2035_central": in35,
                     "cod_or_retirement": "", "lon": lon, "lat": lat, "location_basis": lb, "source": "KPX EPSIS 060105 (2025); " + ANNEX, "notes": note})
    # coal capacity in KPX totals but not in the EPSIS list (private plants; not individually identified here)
    fleet25 = pd.read_csv(WORK / "interim/fleet/fleet_2025_units.csv")
    gap = fleet25.loc[fleet25.location_basis.str.startswith("osm_unmatched"), "mw"].sum()
    rows.append({"unit": "coal units in KPX total but absent from EPSIS plant list", "tech": "coal", "mw": gap, "status_class": "operating_2025",
                 "in_2035_central": True, "cod_or_retirement": "", "lon": np.nan, "lat": np.nan, "location_basis": "OSM coal points (baseline model); units not identified",
                 "source": "KPX 020702 total minus EPSIS 060105 list", "notes": "not listed for retirement in the annex lists checked; kept (assumption)"})
    # nuclear additions
    hanul = loc("Hanul")
    kori = loc("Saeul")
    for u, (lon, lat, lb), note in (("Saeul#3", kori, "listed (annex p.5); counted in plan 2030 total (26.05+2.8=28.85 ~ 28.9 GW)"),
                                    ("Saeul#4", kori, "listed (annex p.5); counted in plan 2030 total"),
                                    ("Shinhanul#3", hanul, "listed (annex p.5); COD not stated in annex; included by 2035 = model assumption"),
                                    ("Shinhanul#4", hanul, "listed (annex p.5); COD not stated in annex; included by 2035 = model assumption")):
        rows.append({"unit": u, "tech": "nuclear", "mw": 1400.0, "status_class": "government_plan_listed_unit", "in_2035_central": True,
                     "cod_or_retirement": "by 2030 (Saeul) / not stated (Shin-Hanul)", "lon": lon, "lat": lat, "location_basis": lb + " (same site)",
                     "source": ANNEX, "notes": note})
    rows.append({"unit": "SMR demonstration unit", "tech": "nuclear", "mw": 700.0, "status_class": "government_plan_programme_total", "in_2035_central": False,
                 "cod_or_retirement": "2035-36 (annex p.7)", "lon": np.nan, "lat": np.nan, "location_basis": "not located (site not stated)", "source": ANNEX,
                 "notes": "excluded from 2035 central (commissioning window 2035-36; first-of-a-kind); sensitivity"})
    # LNG and others: programme totals only
    l25 = fleet25.loc[fleet25.tech == "lng", "mw"].sum()
    lng35 = interp(2035, "lng") * 1000
    rows += [
        {"unit": "LNG fleet operating 2025 (CC + group-energy CHP)", "tech": "lng", "mw": l25, "status_class": "operating_2025", "in_2035_central": True,
         "cod_or_retirement": "", "lon": np.nan, "lat": np.nan, "location_basis": "GPPD gas sites (baseline model)", "source": "KPX 020702 (2025)",
         "notes": "plan basis differs (2023 plan LNG 43.2 GW vs KPX CC+CHP)"},
        {"unit": "LNG additions to 2035 (coal-to-LNG conversions, CHP 2.2 GW 2031-32, Yongin 3 GW 2030~)", "tech": "lng", "mw": max(lng35 - l25, 0.0),
         "status_class": "model_assumption", "in_2035_central": True, "cod_or_retirement": "2026-2035", "lon": np.nan, "lat": np.nan,
         "location_basis": "not located (programme totals; conversions sited at retiring coal sites = assumption in integration)", "source": ANNEX,
         "notes": f"2035 LNG total {lng35 / 1000:.1f} GW = linear interpolation of plan 2030 (58.8) and 2038 (69.2): model assumption"},
        {"unit": "pumped storage additions to 2030", "tech": "phs", "mw": (PLAN_CAP[2030]["phs"] - 4.7) * 1000, "status_class": "government_plan_programme_total",
         "in_2035_central": True, "cod_or_retirement": "by 2030", "lon": np.nan, "lat": np.nan, "location_basis": "not located", "source": ANNEX,
         "notes": "plan 2030 PHS 5.2 GW vs 4.7 GW today; new PHS (Hapcheon, Gurye, etc.) enters from 2036 -> excluded from 2035"},
        {"unit": "long-duration ESS (BESS) secured from 2026", "tech": "battery", "mw": 2100.0, "status_class": "government_plan_programme_total",
         "in_2035_central": True, "cod_or_retirement": "2028-29 need, procured from 2026", "lon": np.nan, "lat": np.nan,
         "location_basis": "not located ('grid-saturated regions first')", "source": ANNEX + " p.9", "notes": "duration not stated in annex; 2038 need 23.0 GW incl. PHS"},
        {"unit": "new energy (fuel cells etc.)", "tech": "new_energy", "mw": interp(2035, "new_energy") * 1000, "status_class": "model_assumption",
         "in_2035_central": True, "cod_or_retirement": "", "lon": np.nan, "lat": np.nan, "location_basis": "not located", "source": ANNEX,
         "notes": "interpolation 2030 (2.9) - 2038 (4.0); not renewable under the strict KPX definition"},
    ]
    F = pd.DataFrame(rows)
    rec = []
    for tech, k in (("nuclear", "nuclear"), ("coal", "coal"), ("lng", "lng"), ("phs", "phs")):
        unit_sum = F[(F.tech == tech) & F.in_2035_central]["mw"].sum() / 1000
        rec.append({"tech": tech, "unit_level_2035_central_gw": round(unit_sum, 3), "plan_2030_gw": PLAN_CAP[2030][k], "plan_2038_gw": PLAN_CAP[2038][k],
                    "plan_interpolated_2035_gw": round(interp(2035, k), 3), "difference_gw": round(unit_sum - interp(2035, k), 3)})
    R = pd.DataFrame(rec)
    R["comment"] = R["tech"].map({
        "nuclear": "unit list excludes SMR (2035-36) and large units (2037-38); interpolation spreads them linearly -> unit list lower",
        "coal": "after all 28 listed retirements; plan 2038 counts ammonia co-firing as coal, so 2038 total is not reproducible from the lists",
        "lng": "2035 LNG set equal to the interpolation by construction (additions not unit-listed in the annex)",
        "phs": "plan 2030 value (5.2 GW) used; new PHS from 2036"})
    return F, R


def main() -> int:
    F, R = build()
    F.to_csv(OUT / "2035_conventional_fleet.csv", index=False, lineterminator="\n")
    R.to_csv(OUT / "2035_fleet_reconciliation.csv", index=False, lineterminator="\n")
    print(R.to_string(index=False))
    print(F.groupby(["tech", "status_class", "in_2035_central"])["mw"].sum().div(1000).round(2).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
