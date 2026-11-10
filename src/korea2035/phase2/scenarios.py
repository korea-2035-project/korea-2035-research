"""Conditional commissioning scenarios (no probabilities; conservative is NOT a guaranteed minimum).

For each scenario (conservative / central / accelerated) and each EVIDENCE BASIS:
  primary_verified      - milestones evidenced by official or developer sources only
  incl_secondary_press  - additionally admits press-reported milestones (flagged)
  incl_tracker          - additionally admits GEM status as a stage floor (discovery level)
a project is included if it has an admissible milestone listed in ``include_if_any`` or an
admissible stage >= ``include_if_stage_at_least``, is not terminal, and is not already operational
by end-2025. Its commissioning year is a documented target (``cod_basis = evidence_target_year``)
when one exists from an admissible source, otherwise anchor date + scenario lead time
(``scenario_lead_time_assumption``). Overdue years are moved to the first horizon year and flagged.
Commissioning after the horizon is reported in a separate ``post_horizon`` bucket.
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from .projects import STAGE_OF_MILESTONE, _date_key

BASES = {"primary_verified": {"verified"}, "incl_secondary_press": {"verified", "secondary_only"},
         "incl_tracker": {"verified", "secondary_only"}}
LEAD = {"conservative": "upper", "central": "central", "accelerated": "lower"}
COD_FIELDS = ("announced_cod", "revised_cod", "original_announced_cod")
TECHS = ("offshore_wind", "onshore_wind", "solar_utility")


def _admissible_cod(ch: pd.DataFrame, key: str, basis: str) -> tuple[float, str, str]:
    d = ch[(ch["project_key"] == key) & ch["type"].isin(COD_FIELDS)]
    allowed = {"primary_verified": {"primary_official", "developer"},
               "incl_secondary_press": {"primary_official", "developer", "secondary_press", "academic"},
               "incl_tracker": {"primary_official", "developer", "secondary_press", "academic"}}[basis]
    d = d[d["source_class"].isin(allowed)]
    if basis == "incl_tracker":
        g = ch[(ch["project_key"] == key) & (ch["type"] == "announced_or_expected_cod")]
        d = pd.concat([d, g])
    if d.empty:
        return np.nan, "", ""
    # latest statement by publication/retrieval date wins (revisions supersede originals)
    d = d.assign(_k=d["publication_date"].map(_date_key) + "|" + d["retrieval_date"].map(_date_key))
    r = d.sort_values("_k").iloc[-1]
    return float(str(r["stated_date"])[:4]), r["evidence_id"], r["source_class"]


def assign(p2: dict[str, Any], projects: pd.DataFrame, milestones: pd.DataFrame, ch: pd.DataFrame) -> pd.DataFrame:
    h = p2["horizon"]
    y0, y1 = int(h["start_year"]), int(h["end_year"])
    lead = p2["lead_times_years"]
    rows = []
    cand = projects[projects["technology"].isin(TECHS)
                    & ~projects["operational_by_2025_verified"].astype(bool)
                    & ~projects["operational_by_2025_tracker"].astype(bool)
                    & projects["terminal_state"].isna()]
    for basis, allowed in BASES.items():
        for r in cand.to_dict("records"):
            if basis == "incl_tracker" and pd.notna(r.get("tracker_terminal")):
                continue
            ms = milestones[(milestones["project_key"] == r["project_key"]) & milestones["verification"].isin(allowed)]
            neg = ms[ms["negative"].astype(bool)]
            pos = ms[~ms["negative"].astype(bool)]
            if len(neg):
                last_neg = neg.groupby("milestone")["date"].agg(lambda d: max(_date_key(x) for x in d))
                pos = pos[[not (m in last_neg.index and last_neg[m] >= _date_key(dt))
                           for m, dt in zip(pos["milestone"], pos["date"])]]
            present = set(pos["milestone"])
            stage = max((STAGE_OF_MILESTONE[m] for m in present), default=0)
            floor = int(r["stage_tracker_floor"]) if basis == "incl_tracker" and pd.notna(r.get("stage_tracker_floor")) else 0
            for scen, rule in p2["scenarios"].items():
                if scen == "evidence_bases":
                    continue
                ok = bool(present & set(rule["include_if_any"])) or max(stage, floor) >= rule["include_if_stage_at_least"]
                if not ok:
                    continue
                cod, cod_eid, cod_cls = _admissible_cod(ch, r["project_key"], basis)
                flags = []
                if pd.notna(cod):
                    year, cod_basis = int(cod), "evidence_target_year"
                    if cod_cls == "secondary_press":
                        flags.append("target_from_secondary_press")
                    if cod_cls == "independent_tracker":
                        cod_basis = "tracker_target_year"
                else:
                    # anchor: latest admissible milestone date, else tracker status date, else freeze year
                    order = sorted(present, key=lambda m: STAGE_OF_MILESTONE[m])
                    anchor_m = order[-1] if order else ("gem_stage_floor" if floor else None)
                    if anchor_m and anchor_m != "gem_stage_floor":
                        dates = pos.loc[pos["milestone"] == anchor_m, "date"].map(_date_key)
                        ay = int(max(dates)[:4]) if len(dates) and max(dates) else int(p2["snapshot"]["data_freeze_date"][:4])
                    else:
                        ay = int(str(r.get("gem_status_as_of") or p2["snapshot"]["data_freeze_date"])[:4])
                        flags.append("anchor_tracker_status_date")
                    lt = lead.get(r["technology"], {}).get(anchor_m or "gem_stage_floor", {})
                    year = ay + int(lt.get(LEAD[scen], lt.get("central", 0)))
                    cod_basis = "scenario_lead_time_assumption"
                    flags.append(f"lead_time_from_{anchor_m or 'none'}")
                if r.get("scenario_flag"):
                    flags.append(str(r["scenario_flag"]))
                if year < y0:
                    flags.append(f"overdue_target_{year}_reset_to_{y0}")
                    year = y0
                rows.append({"evidence_basis": basis, "scenario": scen, "project_key": r["project_key"],
                             "project_name": r["project_name"], "technology": r["technology"],
                             "capacity_mw": r["capacity_mw"], "commissioning_year": year,
                             "in_horizon": y0 <= year <= y1, "cod_basis": cod_basis, "cod_evidence_id": cod_eid,
                             "milestones_used": ";".join(sorted(present)) or ("tracker_floor" if floor else ""),
                             "evidence_level": r["evidence_level"], "uncertainty_flags": ";".join(flags),
                             "conditional": True})
    return pd.DataFrame(rows)


def annual(p2: dict[str, Any], assigned: pd.DataFrame, rates: dict[str, float], base_2025: dict[str, float]) -> dict[str, pd.DataFrame]:
    h = p2["horizon"]
    y0, y1 = int(h["start_year"]), int(h["end_year"])
    years = list(range(y0, y1 + 1))
    add_rows, traj_rows = [], []
    for basis in BASES:
        for scen in ("conservative", "central", "accelerated"):
            a = assigned[(assigned["evidence_basis"] == basis) & (assigned["scenario"] == scen)]
            for tech in TECHS:
                t = a[a["technology"] == tech]
                cum = base_2025.get(tech, np.nan)
                for y in years:
                    named = t.loc[t["commissioning_year"] == y, "capacity_mw"].sum()
                    small = rates[scen] if tech == "solar_utility" else 0.0
                    add_rows.append({"evidence_basis": basis, "scenario": scen, "technology": tech, "year": y,
                                     "named_project_additions_mw": named,
                                     "small_scale_solar_additions_mw": small if tech == "solar_utility" else np.nan,
                                     "total_additions_mw": named + small,
                                     "n_projects": int((t["commissioning_year"] == y).sum()),
                                     "mw_cod_evidence_target": t.loc[(t["commissioning_year"] == y) & (t["cod_basis"] != "scenario_lead_time_assumption"), "capacity_mw"].sum(),
                                     "mw_cod_lead_time_assumption": t.loc[(t["commissioning_year"] == y) & (t["cod_basis"] == "scenario_lead_time_assumption"), "capacity_mw"].sum(),
                                     "layer": "conditional_commissioning_scenarios",
                                     "small_scale_basis": "scenario_rate_assumption" if tech == "solar_utility" else ""})
                    cum = cum + named + small
                    traj_rows.append({"evidence_basis": basis, "scenario": scen, "technology": tech, "year": y,
                                      "cumulative_mw": cum, "base_2025_mw": base_2025.get(tech, np.nan),
                                      "layer": "conditional_commissioning_scenarios"})
                post = t.loc[t["commissioning_year"] > y1, "capacity_mw"].sum()
                add_rows.append({"evidence_basis": basis, "scenario": scen, "technology": tech, "year": "post_horizon",
                                 "named_project_additions_mw": post, "small_scale_solar_additions_mw": np.nan,
                                 "total_additions_mw": post, "n_projects": int((t["commissioning_year"] > y1).sum()),
                                 "mw_cod_evidence_target": np.nan, "mw_cod_lead_time_assumption": np.nan,
                                 "layer": "conditional_commissioning_scenarios", "small_scale_basis": ""})
    return {"annual_additions": pd.DataFrame(add_rows), "trajectories": pd.DataFrame(traj_rows)}


def monotonic_issues(assigned: pd.DataFrame) -> list[str]:
    issues = []
    for basis in BASES:
        s = {sc: set(assigned[(assigned["evidence_basis"] == basis) & (assigned["scenario"] == sc)]["project_key"])
             for sc in ("conservative", "central", "accelerated")}
        if not s["conservative"] <= s["central"]:
            issues.append(f"{basis}: conservative not subset of central: {sorted(s['conservative'] - s['central'])[:5]}")
        if not s["central"] <= s["accelerated"]:
            issues.append(f"{basis}: central not subset of accelerated: {sorted(s['central'] - s['accelerated'])[:5]}")
    return issues
