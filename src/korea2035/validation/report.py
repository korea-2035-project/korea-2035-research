"""Builds results/validation_report.md from statuses, register, outputs and checks."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from .. import provenance as pv
from ..settings import out_path, year_range
from .integrity import Check


def readiness(statuses: dict[str, dict], checks: list[Check]) -> tuple[str, list[str]]:
    reasons = []
    ember = statuses.get("ember_yearly_electricity", {}).get("status")
    if ember not in ("downloaded", "cached"):
        return "BLOCKED", ["Ember (primary generation source) not available"]
    if any(c.status == "fail" for c in checks):
        reasons.append("integrity checks failed: " + ", ".join(c.name for c in checks if c.status == "fail"))
        return "BLOCKED", reasons
    for sid, s in statuses.items():
        if s.get("status") not in ("downloaded", "cached"):
            reasons.append(f"{sid}: {s.get('status')}")
    reasons += [f"{c.name}: {c.detail}" for c in checks if c.status == "warn"]
    return ("PARTIAL" if reasons else "COMPLETE"), reasons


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
    state, reasons = readiness(statuses, checks)
    data_state = state
    label = {"COMPLETE": "COMPLETE", "PARTIAL": "PARTIAL — official data retrieval outstanding",
             "BLOCKED": "BLOCKED"}[state]
    reg = pv.read_sources(out_path(cfg, "sources_register"))
    base = pd.read_csv(out_path(cfg, "baseline")) if out_path(cfg, "baseline").exists() else pd.DataFrame()
    disc_p = out_path(cfg, "discrepancies")
    disc = pd.read_csv(disc_p) if disc_p.exists() else pd.DataFrame()
    L = [f"# Phase 1 validation report", "",
         f"_Generated {pv.utc_now()} · git {pv.git_revision(root)}_", "",
         f"## Readiness: **{label}**", ""]
    L += [f"- {r}" for r in reasons] or ["- All sources retrieved and all checks passed."]
    L += ["", "**Pipeline/code status** is reported separately from **data completeness**: "
          "the code paths for every source (automated + manual import) are implemented and tested; "
          "data completeness depends on publisher availability (above).", ""]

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
    L += ["## 6. Cross-source differences (`data/processed/cross_source_discrepancies.csv`)", "", _fmt_disc(disc), ""]
    L += ["## 7. Integrity checks", "", "| Check | Status | Detail |", "|---|---|---|"]
    for c in checks:
        L.append(f"| {c.name} | {c.status.upper()} | {c.detail.replace('|', '/')[:300]} |")
    tests = test_summary
    tp = root / "results" / "tests_last_run.txt"
    if tests is None and tp.exists():
        tests = tp.read_text().strip()
    L += ["", "## 8. Automated tests", "", f"```\n{tests or 'not run in this invocation (run `pytest`)'}\n```", ""]
    issues = []
    irena = statuses.get(cfg["sources"]["irena"]["source_id"], {})
    if irena.get("status") not in ("downloaded", "cached"):
        issues.append("IRENA IRENASTAT not retrieved (" + str(irena.get("message", "no status"))[:160] + "). "
                      "Capacity currently uses Ember capacity as a flagged interim substitute. "
                      "Action: official manual export + `python -m korea2035.cli import-irena <file>`.")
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


def write_report(cfg: dict[str, Any], checks: list[Check], test_summary: str | None = None) -> tuple[Path, str]:
    text, state = build_report(cfg, checks, test_summary)
    p = out_path(cfg, "validation_report")
    p.write_text(text, encoding="utf-8")
    return p, state
