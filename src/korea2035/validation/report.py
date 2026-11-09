"""Builds results/validation_report.md from statuses, register, outputs and checks."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from .. import provenance as pv
from ..settings import out_path, year_range
from .integrity import Check


READY_OPEN = "READY WITH OPEN DISCREPANCIES"
LABELS = {"COMPLETE": "COMPLETE", "PARTIAL": "PARTIAL — official data retrieval outstanding",
          "BLOCKED": "BLOCKED", READY_OPEN: READY_OPEN}


def expected_sources(cfg: dict[str, Any] | None) -> list[str]:
    if cfg is None:
        return []
    src = cfg["sources"]
    return [src["ember"]["source_id"], src["irena"]["source_id"],
            *[t["source_id"] for t in src["kpx"]["tables"].values()]]


def acquisition(statuses: dict[str, dict], expected: list[str] | None = None) -> tuple[str, list[str]]:
    """Data acquisition only: COMPLETE when every expected source is downloaded/cached.
    A source with no recorded status counts as not retrieved."""
    ember = statuses.get("ember_yearly_electricity", {}).get("status")
    if ember not in ("downloaded", "cached"):
        return "BLOCKED", ["Ember (primary generation source) not available"]
    ids = list(dict.fromkeys([*(expected or []), *statuses]))
    missing = [f"{sid}: {statuses.get(sid, {}).get('status', 'not attempted')}" for sid in ids
               if statuses.get(sid, {}).get("status") not in ("downloaded", "cached")]
    return ("PARTIAL" if missing else "COMPLETE"), missing


def open_issues(cfg: dict[str, Any]) -> list[dict]:
    return [i for i in cfg["study"].get("open_issues", []) or [] if str(i.get("status", "open")).lower() == "open"]


def readiness(statuses: dict[str, dict], checks: list[Check], issues: list[dict] | None = None,
              expected: list[str] | None = None) -> tuple[str, list[str]]:
    """Overall readiness. Successful acquisition alone never yields COMPLETE: integrity warnings
    and documented open issues keep the state at READY WITH OPEN DISCREPANCIES."""
    acq, reasons = acquisition(statuses, expected)
    if acq == "BLOCKED":
        return "BLOCKED", reasons
    if any(c.status == "fail" for c in checks):
        return "BLOCKED", reasons + ["integrity checks failed: " + ", ".join(c.name for c in checks if c.status == "fail")]
    if acq == "PARTIAL":
        return "PARTIAL", reasons + [f"{c.name}: {c.detail}" for c in checks if c.status == "warn"]
    open_ = [f"open issue {i['id']}: {i.get('title', '')}" for i in (issues or [])]
    warns = [f"{c.name}: {c.detail}" for c in checks if c.status == "warn"]
    return (READY_OPEN if open_ or warns else "COMPLETE"), open_ + warns


def _coverage_table(base: pd.DataFrame, cols: list[str]) -> str:
    lines = ["| Field | Observed years | n | Missing years |", "|---|---|---|---|"]
    for c in cols:
        obs = base.loc[base[c].notna(), "year"]
        miss = base.loc[base[c].isna(), "year"].tolist()
        rng = f"{obs.min()}–{obs.max()}" if len(obs) else "none"
        lines.append(f"| `{c}` | {rng} | {len(obs)} | {miss if miss else 'none'} |")
    return "\n".join(lines)


def _fmt_disc(disc: pd.DataFrame) -> str:
    if disc.empty:
        return "_No comparable cross-source observations available._"
    g = disc.groupby(["metric", "technology", "source_a", "source_b"])
    lines = ["| Metric | Tech | A | B | Years | Mean % diff (B vs A) | Max abs % diff | Status (mode) |",
             "|---|---|---|---|---|---|---|---|"]
    for (m, t, a, b), d in g:
        pdiff = d["percentage_difference"].astype(float)
        lines.append(f"| {m} | {t} | {a} | {b} | {d['year'].min()}–{d['year'].max()} (n={len(d)}) | "
                     f"{pdiff.mean():+.1f}% | {pdiff.abs().max():.1f}% | {d['review_status'].mode().iloc[0]} |")
    return "\n".join(lines)


def build_report(cfg: dict[str, Any], checks: list[Check], test_summary: str | None = None) -> tuple[str, str]:
    root = cfg["root"]
    y0, y1 = year_range(cfg)
    sp = out_path(cfg, "download_status")
    statuses = json.loads(sp.read_text()) if sp.exists() else {}
    issues_open = open_issues(cfg)
    exp = expected_sources(cfg)
    state, reasons = readiness(statuses, checks, issues_open, exp)
    acq_state, acq_reasons = acquisition(statuses, exp)
    data_state = state
    label = LABELS[state]
    reg = pv.read_sources(out_path(cfg, "sources_register"))
    base = pd.read_csv(out_path(cfg, "baseline")) if out_path(cfg, "baseline").exists() else pd.DataFrame()
    disc_p = out_path(cfg, "discrepancies")
    disc = pd.read_csv(disc_p) if disc_p.exists() else pd.DataFrame()
    L = [f"# Phase 1 validation report", "",
         f"_Generated {pv.utc_now()} · git {pv.git_revision(root)}_", "",
         f"## Readiness: **{label}**", ""]
    L += ["| Dimension | Status |", "|---|---|",
          f"| Data acquisition (all official originals archived and verified) | **{acq_state}** |",
          f"| Integrity checks | {sum(c.status == 'pass' for c in checks)} pass · "
          f"{sum(c.status == 'warn' for c in checks)} warn · {sum(c.status == 'fail' for c in checks)} fail |",
          f"| Open cross-source / data-quality issues (`config/study.yaml: open_issues`) | {len(issues_open)} |", ""]
    L += [f"- {r}" for r in reasons] or ["- All sources retrieved, all checks passed, no open issues."]
    L += ["", "Successful retrieval does **not** by itself make the dataset validated: open issues and "
          "integrity warnings are listed above and must be resolved or explicitly accepted (by editing "
          "`open_issues`) before the readiness state can become COMPLETE.", ""]
    if issues_open:
        L += ["### Open issues", ""] + [f"- **{i['id']}** — {i.get('title', '')}. {i.get('detail', '')}"
                                         for i in issues_open] + [""]

    L += ["## 1. Retrieval outcome per source", "", "| Source ID | Status | Message |", "|---|---|---|"]
    for sid, s in statuses.items():
        L.append(f"| {sid} | `{s.get('status')}` | {str(s.get('message', '')).replace('|', '/')[:220]} |")
    L += ["", "## 2. Original files (source register: `data/sources.csv`)", "",
          "| Source ID | Original file | Archived as | SHA-256 (12) | Coverage | Accessed |", "|---|---|---|---|---|---|"]
    for r in reg:
        L.append(f"| {r['source_id']} | {r['original_filename']} | `{r['local_path']}` | {r['sha256'][:12]} | "
                 f"{r['year_coverage']} | {r['access_date']} |")
    L += ["", "## 3. Record counts", ""]
    for key in ("generation", "capacity", "baseline", "discrepancies"):
        p = out_path(cfg, key)
        n = len(pd.read_csv(p)) if p.exists() else 0
        L.append(f"- `{p.relative_to(root)}`: {n} rows")
    for t in cfg["sources"]["kpx"]["tables"].values():
        p = root / t["output"]
        if p.exists():
            k = pd.read_csv(p)
            L.append(f"- `{t['output']}`: {len(k)} rows; years {k['year'].min()}–{k['year'].max()} "
                     f"({k['year'].nunique()} years) — **derived from official KPX original**")
        else:
            L.append(f"- `{t['output']}`: NOT PRODUCED")
    if not base.empty:
        L += ["", f"## 4. Coverage {y0}–{y1} (baseline)", "",
              _coverage_table(base, ["total_generation_twh", "renewable_generation_twh", "renewable_share_pct",
                                     "solar_generation_twh", "wind_generation_twh", "hydro_generation_twh",
                                     "bioenergy_generation_twh", "other_renewables_generation_twh",
                                     "solar_capacity_gw", "wind_capacity_gw", "total_renewable_capacity_gw",
                                     "solar_net_additions_gw", "total_renewable_net_additions_gw"])]
        L += ["", "KPX coverage note: EPSIS tables 060102 (generation by energy) and 020702 (capacity by energy) "
              "publish only 2018–2025; 060101 (generation by source) covers 1961–2025 but reports renewables as "
              "a single 'New & Renewable' aggregate. Required filenames retain '2000_2025' as specified; "
              "actual coverage is recorded above and in `data/sources.csv`."]
    L += ["", "## 5. Definitions and classification decisions", "",
          "- **Outcome metric**: renewable *generation* share = 100 × R / G, G = Ember total national generation.",
          "- **Renewables**: solar, wind, hydro (excluding pumped storage), bioenergy, geothermal/other renewables. "
          "**Nuclear excluded.** Korean 'new energy' (fuel cells, IGCC) and waste excluded from KPX renewable sums.",
          "- Ember reports no separate 'Other renewables' row for KOR → `other_renewables_generation_twh` is NA (not 0).",
          "- Wind is not split into onshore/offshore (neither Ember nor KPX tables provide it).",
          "- Full inclusion table: `research/data_methodology.md`.", ""]
    L += _capacity_sections(cfg)
    L += ["## 6. Cross-source differences (`data/processed/cross_source_discrepancies.csv`)", "", _fmt_disc(disc), ""]
    L += ["## 7. Integrity checks", "", "| Check | Status | Detail |", "|---|---|---|"]
    for c in checks:
        L.append(f"| {c.name} | {c.status.upper()} | {c.detail.replace('|', '/')[:300]} |")
    tests = test_summary
    tp = root / "results" / "tests_last_run.txt"
    if tests is None and tp.exists():
        tests = tp.read_text().strip()
    L += ["", "## 8. Automated tests", "", f"```\n{tests or 'not run in this invocation (run `pytest`)'}\n```", ""]
    issues = [f"[{i['id']}] {i.get('title', '')}: {i.get('detail', '')}" for i in issues_open]
    irena = statuses.get(cfg["sources"]["irena"]["source_id"], {})
    if irena.get("status") not in ("downloaded", "cached"):
        issues.append("IRENA not retrieved (" + str(irena.get("message", "no status"))[:160] + "). "
                      "Capacity currently uses Ember capacity as a flagged interim substitute. "
                      "Action: `python -m korea2035.cli download --source irena --refresh` or manual import.")
    if not disc.empty:
        mat = disc[disc["review_status"] == "material_difference_review"]
        for (m, t), d in mat.groupby(["metric", "technology"]):
            issues.append(f"Material Ember/KPX/IRENA difference for {m} [{t}] in {d['year'].min()}–{d['year'].max()} "
                          f"(n={len(d)}, mean {d['percentage_difference'].astype(float).mean():+.1f}%): "
                          "definitions/scope need review (see explanation column).")
    issues += ["KPX capacity reference date (end-of-year) is not stated on the EPSIS page.",
               "Redistribution rights for KPX/IRENA originals unverified → originals and KPX consolidated CSVs are "
               "git-ignored (kept locally for audit).",
               "Ember does not publish a dataset version label; files are identified by access date and SHA-256."]
    L += ["## 9. Unresolved issues", ""] + [f"{i}. {s}" for i, s in enumerate(issues, 1)] + [""]
    return "\n".join(L), data_state


def _capacity_sections(cfg: dict[str, Any]) -> list[str]:
    L: list[str] = []
    hp = out_path(cfg, "irena_hierarchy_check")
    if hp.exists():
        h = pd.read_csv(hp)
        L += ["## 5a. IRENA technology hierarchy (`results/tables/irena_hierarchy_check.csv`)", ""]
        if h.empty:
            L += ["_IRENA not primary in this run; no hierarchy check._", ""]
        else:
            g = h.groupby("parent").agg(years=("year", lambda y: f"{y.min()}–{y.max()}"), n=("year", "size"),
                                        passes=("status", lambda s: int((s == "pass").sum())),
                                        max_abs_diff=("difference_mw", lambda d: d.abs().max()))
            L += ["| Parent (reported) | Years | n | pass | max |reported − Σ children| (MW) |", "|---|---|---|---|---|"]
            L += [f"| {p} | {r.years} | {r.n} | {r.passes} | {r.max_abs_diff:.4f} |" for p, r in g.iterrows()]
            nonpass = h[h["status"] != "pass"]
            L += ["", f"Non-pass rows: {len(nonpass)}" + ("" if nonpass.empty else " — " + "; ".join(
                f"{r.parent} {r.year}: {r.status} ({r.cause or 'n/a'}; {r.note})" for r in nonpass.itertuples())[:800]), ""]
    cp = out_path(cfg, "capacity_reconciliation")
    if cp.exists():
        c = pd.read_csv(cp)
        L += ["## 5b. Capacity reconciliation IRENA vs Ember vs KPX (`results/tables/capacity_reconciliation.csv`)", "",
              "| Technology | Ember vs IRENA mean % (years) | max abs % | KPX vs IRENA mean % (years) | max abs % |",
              "|---|---|---|---|---|"]
        for t, d in c.groupby("technology", sort=False):
            e, k = d["ember_vs_irena_pct"].dropna(), d["kpx_vs_irena_pct"].dropna()
            ey = f"{d.loc[e.index, 'year'].min()}–{d.loc[e.index, 'year'].max()}" if len(e) else "n/a"
            ky = f"{d.loc[k.index, 'year'].min()}–{d.loc[k.index, 'year'].max()}" if len(k) else "n/a"
            L.append(f"| {t} | {e.mean():+.1f}% ({ey}) | {e.abs().max():.1f}% | {k.mean():+.1f}% ({ky}) | {k.abs().max():.1f}% |"
                     if len(e) or len(k) else f"| {t} | n/a | n/a | n/a | n/a |")
        L.append("")
    fp = out_path(cfg, "capacity_factors")
    if fp.exists():
        f = pd.read_csv(fp)
        recent = f[f["year"] >= 2018]
        L += ["## 5c. Indicative capacity factors (`results/tables/capacity_factors.csv`)", "",
              "Ember generation ÷ primary capacity. End-of-year = G·1000/(C_t·h); average = G·1000/(((C_t−1 + C_t)/2)·h); "
              "h = 8760 (8784 in leap years). Indicative only (commissioning dates unknown; scope differences).", "",
              "| Year | Solar CF end-of-year | Solar CF avg-capacity | Wind CF end-of-year | Wind CF avg-capacity |",
              "|---|---|---|---|---|"]
        for y, d in recent.groupby("year"):
            r = d.set_index("technology")
            fmt = lambda v: "NA" if pd.isna(v) else f"{100 * v:.1f}%"  # noqa: E731
            L.append(f"| {y} | {fmt(r.at['solar', 'cf_end_of_year'])} | {fmt(r.at['solar', 'cf_avg_capacity'])} | "
                     f"{fmt(r.at['wind', 'cf_end_of_year'])} | {fmt(r.at['wind', 'cf_avg_capacity'])} |")
        L.append("")
    return L


def write_report(cfg: dict[str, Any], checks: list[Check], test_summary: str | None = None) -> tuple[Path, str]:
    text, state = build_report(cfg, checks, test_summary)
    p = out_path(cfg, "validation_report")
    p.write_text(text, encoding="utf-8")
    return p, state
