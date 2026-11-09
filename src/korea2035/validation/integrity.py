"""Scientific integrity checks. Each check returns pass / warn / fail with detail."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .. import provenance as pv
from ..settings import out_path, year_range
from .schema import check_schema


@dataclass
class Check:
    name: str
    status: str  # pass | warn | fail
    detail: str = ""

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


def _c(name: str, ok: bool, detail: str = "", warn: bool = False) -> Check:
    return Check(name, "pass" if ok else ("warn" if warn else "fail"), detail)


def gwh_to_twh(x):
    return x / 1000.0


def mw_to_gw(x):
    return x / 1000.0


def safe_pct(num, den):
    """100*num/den, NA when the denominator is zero or missing."""
    if den is None or num is None or pd.isna(den) or pd.isna(num) or den == 0:
        return np.nan
    return 100.0 * num / den


def check_source_hashes(cfg: dict[str, Any]) -> list[Check]:
    out = []
    for r in pv.read_sources(out_path(cfg, "sources_register")):
        p = cfg["root"] / r["local_path"]
        if not p.exists():
            out.append(Check(f"hash:{r['local_path']}", "fail", "original file missing"))
            continue
        ok = pv.sha256_file(p) == r["sha256"]
        out.append(_c(f"hash:{p.name}", ok, "SHA-256 matches register" if ok else "SHA-256 MISMATCH"))
    return out


def run_checks(cfg: dict[str, Any]) -> list[Check]:
    y0, y1 = year_range(cfg)
    checks: list[Check] = []
    paths = {k: out_path(cfg, k) for k in ("generation", "capacity", "baseline", "generation_totals_audit")}
    missing = [k for k, p in paths.items() if not p.exists()]
    if missing:
        return [Check("outputs_exist", "fail", f"missing outputs: {missing}")]
    gen = pd.read_csv(paths["generation"])
    cap = pd.read_csv(paths["capacity"])
    base = pd.read_csv(paths["baseline"])
    tot = pd.read_csv(paths["generation_totals_audit"])
    for key, df in (("generation", gen), ("capacity", cap), ("baseline", base)):
        issues = check_schema(df, key)
        checks.append(_c(f"schema:{key}", not issues, "; ".join(issues) or "columns and types OK"))
    for key in ("discrepancies", "irena_hierarchy_check", "capacity_factors"):
        pth = out_path(cfg, key)
        if pth.exists():
            issues = check_schema(pd.read_csv(pth), key)
            checks.append(_c(f"schema:{key}", not issues, "; ".join(issues) or "OK"))

    # Years / one row per year
    checks.append(_c("baseline_one_row_per_year", list(base["year"]) == list(range(y0, y1 + 1)),
                     f"{len(base)} rows, years {base['year'].min()}-{base['year'].max()}"))
    for key, df in (("generation", gen), ("capacity", cap)):
        ok = df["year"].between(y0, y1).all()
        checks.append(_c(f"year_range:{key}", ok, f"{df['year'].min()}-{df['year'].max()}"))
    dup_g = gen.duplicated(["year", "original_source_name"]).sum()
    dup_c = cap.duplicated(["year", "source_id", "original_technology"]).sum()
    checks.append(_c("no_duplicate_observations", dup_g == 0 and dup_c == 0,
                     f"generation dups={dup_g}, capacity dups={dup_c}"))

    # Percentages
    sh = base["renewable_share_pct"].dropna()
    checks.append(_c("share_within_0_100", sh.between(0, 100).all(), f"range {sh.min():.3f}-{sh.max():.3f}"))
    gs = gen["generation_share_pct"].dropna()
    checks.append(_c("ember_shares_within_0_100", gs.between(0, 100).all(), f"n={len(gs)}"))

    # Unit conversions
    conv = (cap["installed_capacity_mw"] / 1000.0 - cap["installed_capacity_gw"]).abs().max()
    checks.append(_c("unit_conversion_mw_gw", not (conv > 1e-9), f"max |MW/1000 - GW| = {conv}"))
    na = (cap["annual_net_additions_mw"] / 1000.0 - cap["annual_net_additions_gw"]).abs().max()
    checks.append(_c("unit_conversion_net_additions", not (na > 1e-9), f"max diff = {na}"))

    # Renewable inclusion rules
    nuc_ren = gen[(gen["electricity_source"] == "nuclear") & gen["is_renewable"]]
    checks.append(_c("nuclear_not_renewable", nuc_ren.empty, f"{len(nuc_ren)} nuclear rows flagged renewable"))
    used = tot["renewable_components_used"].fillna("").str.lower()
    checks.append(_c("nuclear_not_in_renewable_sum", not used.str.contains("nuclear").any()))
    checks.append(_c("pumped_storage_not_renewable",
                     not gen["original_source_name"].str.contains("pump", case=False).any() or
                     not gen[gen["original_source_name"].str.contains("pump", case=False)]["is_renewable"].any()))
    agg_ren = gen[(gen["record_type"] == "aggregate") & gen["is_renewable"]]
    checks.append(_c("aggregates_not_counted_as_components", agg_ren.empty))

    # Aggregate/component reconciliation (no double counting)
    t = tot[tot["in_study_period"]]
    bad_c = t[~t["components_reconcile"].astype(bool)]
    checks.append(_c("total_equals_sum_of_components", bad_c.empty,
                     f"max |total - components| = {t['total_minus_components_twh'].abs().max():.4f} TWh"))
    bad_r = t[~t["renewables_reconcile"].astype(bool) & t["ember_renewables_aggregate_twh"].notna()]
    checks.append(_c("renewables_equal_ember_aggregate", bad_r.empty,
                     f"max |R - Ember Renewables| = {t['renewable_minus_ember_aggregate_twh'].abs().max():.4f} TWh"))
    grp = base[["solar_generation_twh", "wind_generation_twh", "hydro_generation_twh",
                "bioenergy_generation_twh", "other_renewables_generation_twh"]].sum(axis=1, min_count=1)
    diff = (grp - base["renewable_generation_twh"]).abs().max()
    checks.append(_c("baseline_renewable_equals_groups", not (diff > 1e-9), f"max diff {diff}"))
    share_chk = (100 * base["renewable_generation_twh"] / base["total_generation_twh"] - base["renewable_share_pct"]).abs().max()
    checks.append(_c("share_formula", not (share_chk > 1e-9), "S = 100*R/G recomputed"))

    # Negative values
    neg_g = gen[(gen["record_type"] == "component") & (gen["generation_twh"] < 0)]
    checks.append(_c("no_negative_generation", neg_g.empty, f"{len(neg_g)} negative component values (review)", warn=True))
    neg_c = cap[cap["review_flag"].fillna("") == "negative_net_change_review"]
    checks.append(Check("negative_net_capacity_changes", "warn" if len(neg_c) else "pass",
                        f"{len(neg_c)} flagged for source review: " +
                        ", ".join(f"{r.original_technology} {r.year} ({r.annual_net_additions_gw:+.3f} GW)"
                                  for r in neg_c.itertuples())[:600]))

    # Coverage
    miss_g = base.loc[base["renewable_share_pct"].isna(), "year"].tolist()
    checks.append(_c("generation_coverage_complete", not miss_g, f"missing years: {miss_g or 'none'}", warn=True))
    miss_c = base.loc[base["total_renewable_capacity_gw"].isna(), "year"].tolist()
    checks.append(_c("capacity_coverage_complete", not miss_c, f"missing years: {miss_c or 'none'}", warn=True))
    interim = base["capacity_is_interim"].astype(str).str.lower().eq("true").any()
    checks.append(_c("capacity_primary_source_irena", not interim,
                     "capacity uses Ember INTERIM values; IRENA import outstanding" if interim else "IRENA", warn=True))
    if not interim:
        checks.extend(irena_checks(cfg, cap, base))
    cfp = out_path(cfg, "capacity_factors")
    if cfp.exists():
        cf = pd.read_csv(cfp)
        fl = cf[cf["review_flag"].fillna("").str.contains("outside_screen")]
        checks.append(Check("capacity_factor_screen", "warn" if len(fl) else "pass",
                            f"{len(fl)} indicative CF rows outside plausibility screen: " +
                            ", ".join(f"{r.technology} {r.year}" for r in fl.itertuples())[:400]))
    checks.extend(check_source_hashes(cfg))
    return checks


def irena_checks(cfg: dict[str, Any], cap: pd.DataFrame, base: pd.DataFrame, tol_gw: float = 0.0005) -> list[Check]:
    """Hierarchy / double-counting checks on IRENA capacity (primary source)."""
    out: list[Check] = []
    irena = cap[cap["source_id"] == cfg["sources"]["irena"]["source_id"]]
    unres = irena[irena["record_type"] == "unresolved"]
    nonzero = unres[unres["installed_capacity_mw"].fillna(0) != 0]
    labels = sorted(unres["original_technology"].unique())
    out.append(Check("irena_labels_resolved", "fail" if len(nonzero) else ("warn" if labels else "pass"),
                     f"unresolved labels: {labels or 'none'}" + (" (non-zero values!)" if len(nonzero) else "")))
    pumped = irena[irena["original_technology"].str.contains("pump", case=False)]
    out.append(_c("irena_pumped_hydro_excluded", not pumped["is_renewable"].astype(bool).any()
                  and not pumped["record_type"].eq("component").any(),
                  f"{pumped['original_technology'].nunique()} pumped labels, all excluded"))
    # No double counting: strict component sum must equal the reported total where both exist
    comp = irena[(irena["record_type"] == "component") & irena["is_renewable"].astype(bool)]
    csum = comp.groupby("year")["installed_capacity_gw"].agg(lambda v: v.sum() if v.notna().all() else np.nan)
    b = base.set_index("year")["total_renewable_capacity_gw"]
    both = pd.concat([b, csum.rename("c")], axis=1).dropna()
    diff = (both.iloc[:, 0] - both["c"]).abs()
    out.append(_c("irena_total_equals_component_sum", not (diff > tol_gw).any() and len(both) > 0,
                  f"n={len(both)} years; max |reported total - component sum| = {diff.max() if len(diff) else float('nan'):.6f} GW"))
    hp = out_path(cfg, "irena_hierarchy_check")
    if hp.exists():
        h = pd.read_csv(hp)
        bad = h[h["status"] == "difference_review"]
        hard = bad[bad["cause"] != "rounding"]
        inc = h[h["status"] == "incomplete"]
        status = "fail" if len(hard) else ("warn" if len(bad) or len(inc) else "pass")
        out.append(Check("irena_hierarchy_consistent", status,
                         f"{len(h)} parent-year checks; {int((h['status'] == 'pass').sum())} pass, "
                         f"{len(bad)} difference>0.5 MW (causes: {bad['cause'].value_counts().to_dict() or 'none'}), "
                         f"{len(inc)} incomplete; max |diff| = {h['difference_mw'].abs().max():.4f} MW"))
    return out
