"""Command-line interface: python -m korea2035.cli <command>.

Exit status: 0 = success (an explicit PARTIAL banner is printed when non-mandatory
sources are missing); 1 = a mandatory stage failed (e.g. Ember unavailable, integrity
failure, processing error); 2 = usage error.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

from . import provenance as pv
from .download import CACHED, DOWNLOADED, DownloadResult
from .download import ember as ember_dl
from .download import irena as irena_dl
from .download import kpx as kpx_dl
from .settings import load_config, out_path

MANDATORY = {"ember_yearly_electricity"}


def _save_status(cfg: dict[str, Any], results: list[DownloadResult]) -> dict[str, dict]:
    p = out_path(cfg, "download_status")
    cur = json.loads(p.read_text()) if p.exists() else {}
    root = cfg["root"].resolve()

    def rel(x: str) -> str:  # never store private absolute machine paths
        try:
            return str(Path(x).resolve().relative_to(root))
        except ValueError:
            return Path(x).name

    for r in results:
        d = r.to_dict()
        d["paths"] = [rel(x) for x in d["paths"]]
        d["message"] = d["message"].replace(str(root) + "/", "")
        cur[r.source_id] = {**d, "recorded_at_utc": pv.utc_now()}
    pv.write_json(p, cur)
    return cur


def _print_results(results: list[DownloadResult]) -> None:
    for r in results:
        print(f"  [{r.status:>24}] {r.source_id}: {r.message}")
        if r.details.get("instructions"):
            print(r.details["instructions"])


def cmd_download(cfg, args) -> int:
    results: list[DownloadResult] = []
    sel = args.source
    if sel in ("all", "ember"):
        results.append(ember_dl.download(cfg, refresh=args.refresh))
    if sel in ("all", "irena"):
        results.append(irena_dl.download(cfg, refresh=args.refresh))
    if sel in ("all", "kpx"):
        results += kpx_dl.download(cfg, refresh=args.refresh)
    _print_results(results)
    _save_status(cfg, results)
    bad_mandatory = [r for r in results if r.source_id in MANDATORY and r.status not in (DOWNLOADED, CACHED)]
    if bad_mandatory:
        print("FAILED: mandatory source unavailable:", [r.source_id for r in bad_mandatory])
        return 1
    if any(r.status not in (DOWNLOADED, CACHED) for r in results):
        print("PARTIAL — official data retrieval outstanding (see statuses above)")
    return 0


def cmd_import_irena(cfg, args) -> int:
    r = irena_dl.import_export(cfg, Path(args.file), table_id=args.table_id, version=args.version,
                               assume_country=args.assume_country)
    _print_results([r])
    _save_status(cfg, [r])
    return 0


def cmd_import_kpx(cfg, args) -> int:
    r = kpx_dl.import_export(cfg, args.table, Path(args.file), year=args.year)
    _print_results([r])
    _save_status(cfg, [r])
    return 0


def cmd_import_ember(cfg, args) -> int:
    r = ember_dl.import_file(cfg, Path(args.file))
    _print_results([r])
    _save_status(cfg, [r])
    return 0


def run_process(cfg) -> dict[str, Any]:
    from .processing import baseline, capacity, generation
    from .validation import reconciliation

    gen = generation.run(cfg)
    cap = capacity.run(cfg, gen)
    base = baseline.run(cfg, gen, cap)
    rec = reconciliation.run(cfg, gen, cap)
    inputs = [Path(r["local_path"]) if Path(r["local_path"]).is_absolute() else cfg["root"] / r["local_path"]
              for r in pv.read_sources(out_path(cfg, "sources_register"))]
    inputs += [cfg["root"] / t["output"] for t in cfg["sources"]["kpx"]["tables"].values()]
    pv.update_output_manifest(cfg["root"], out_path(cfg, "output_manifest"), "process",
                              gen["outputs"] + cap["outputs"] + base["outputs"] + rec["outputs"], inputs,
                              "src/korea2035/cli.py process", "pending validation")
    return {"gen": gen, "cap": cap, "base": base, "rec": rec}


def cmd_process(cfg, args) -> int:
    if ember_dl.current_file(cfg) is None:
        print("FAILED: no Ember original archived; run `download` first")
        return 1
    res = run_process(cfg)
    b = res["base"]["baseline"]
    print(f"  baseline rows={len(b)}; renewable share observed in {int(b['renewable_share_pct'].notna().sum())} years; "
          f"capacity source={res['cap']['primary_source_id']}{' (INTERIM)' if res['cap']['interim'] else ''}")
    print(f"  discrepancy rows={len(res['rec']['discrepancies'])}")
    h = res["cap"]["hierarchy"]
    if len(h):
        print(f"  IRENA hierarchy checks={len(h)}; non-pass={int((h['status'] != 'pass').sum())}")
    return 0


def cmd_windows(cfg, args) -> int:
    from .processing.baseline import run_windows
    bp = out_path(cfg, "baseline")
    if not bp.exists():
        print("FAILED: baseline missing; run `process` first")
        return 1
    res = run_windows(cfg, pd.read_csv(bp))
    pv.update_output_manifest(cfg["root"], out_path(cfg, "output_manifest"), "windows", res["outputs"], [bp],
                              "src/korea2035/cli.py windows", "derived from validated baseline")
    sel = res["windows"][res["windows"]["metric"] == "renewable_share_pct__average_annual_change"]
    for r in sel.itertuples():
        print(f"  {r.window} {r.window_start}-{r.window_end}: {r.value:+.3f} pp/yr (n={r.n_observations})")
    return 0


def cmd_figures(cfg, args) -> int:
    from .figures import make_all
    bp, wp = out_path(cfg, "baseline"), out_path(cfg, "window_comparison")
    if not bp.exists():
        print("FAILED: baseline missing; run `process` first")
        return 1
    if not wp.exists():
        cmd_windows(cfg, args)
    paths = make_all(cfg, pd.read_csv(bp), pd.read_csv(wp))
    pv.update_output_manifest(cfg["root"], out_path(cfg, "output_manifest"), "figures", paths, [bp, wp],
                              "src/korea2035/figures.py", "observed data only")
    print(f"  wrote {len(paths)} figure files")
    return 0


def cmd_validate(cfg, args) -> int:
    from .validation.integrity import run_checks
    from .validation.report import write_report
    checks = run_checks(cfg)
    summary = Path(args.tests_summary).read_text() if getattr(args, "tests_summary", None) else None
    path, state = write_report(cfg, checks, summary)
    n_fail = sum(c.status == "fail" for c in checks)
    n_warn = sum(c.status == "warn" for c in checks)
    print(f"  checks: {len(checks) - n_fail - n_warn} pass, {n_warn} warn, {n_fail} fail -> {path.name}")
    from .validation.report import LABELS
    print(f"  READINESS: {LABELS[state]}")
    outs = [out_path(cfg, k) for k in ("generation", "capacity", "baseline", "discrepancies")]
    pv.update_output_manifest(cfg["root"], out_path(cfg, "output_manifest"), "validate", [path], outs,
                              "src/korea2035/validation", state)
    return 1 if n_fail else 0


# ---------------------------------------------------------------- Phase 2
def cmd_p2_import(cfg, args) -> int:
    from .phase2 import sources as p2s
    if args.kind in ("gem-wind", "gem-solar"):
        path, status = p2s.import_gem(cfg, args.kind.split("-")[1], Path(args.file))
    else:
        path, status = p2s.import_kea(cfg, args.kind.replace("kea-", ""), Path(args.file))
    print(f"  [{status}] {path.relative_to(cfg['root'])}")
    return 0


def cmd_p2_ingest(cfg, args) -> int:
    from .phase2 import sources as p2s
    res = (p2s.fetch_datagokr(cfg, refresh=args.refresh) + p2s.fetch_datagokr(cfg, refresh=args.refresh, group="audit_datasets")
           + p2s.fetch_manual_sources(cfg, refresh=args.refresh))
    for r in res:
        if r["status"] != "cached" or args.verbose:
            print(f"  [{r['status']:>24}] {r['source_id']} {r.get('message', '')}")
    n_cached = sum(r["status"] == "cached" for r in res)
    print(f"  {len(res)} sources; {n_cached} cached (offline)")
    return 1 if any(r["status"] == "failed" for r in res) else 0


def cmd_p2_build(cfg, args) -> int:
    from .phase2 import pipeline
    out = pipeline.run(cfg, write=True)
    state, acq = out["readiness"]
    n = {k: sum(c.status == k for c in out["checks"]) for k in ("pass", "warn", "fail")}
    print(f"  projects={len(out['projects'])}; evidence rows={len(out['ledger'])}; "
          f"checks {n['pass']} pass, {n['warn']} warn, {n['fail']} fail")
    print(f"  PHASE 2 READINESS: {state} (data acquisition: {acq})")
    return 1 if n["fail"] else 0


def cmd_p2_register(cfg, args) -> int:
    from .phase2 import register
    from .phase2.common import load_phase2
    out = register.run(cfg, load_phase2(cfg))
    ck = out["checks"]
    bad = ck[~ck["matches"]]
    print(f"  register: {out['path'].relative_to(cfg['root'])}; overview rows={len(out['sheets']['1 Project Overview'][0][2])}; "
          f"reconciliation checks {len(ck) - len(bad)}/{len(ck)} match")
    for r in bad.to_dict("records"):
        print(f"  MISMATCH {r['check']}: register {r['register_value']} vs audit {r['audit_value']} ({r['audit_source']})")
    return 1 if len(bad) else 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="korea2035", description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="command", required=True)
    d = sub.add_parser("download", help="retrieve/verify official originals")
    d.add_argument("--source", choices=["all", "ember", "irena", "kpx"], default="all")
    d.add_argument("--refresh", action="store_true", help="re-check publishers (never overwrites originals)")
    d.set_defaults(func=cmd_download)
    i = sub.add_parser("import-irena", help="import an official IRENASTAT manual export (CSV/XLSX)")
    i.add_argument("file")
    i.add_argument("--table-id", default="")
    i.add_argument("--version", default="", help="PxWeb 'last updated' text, if shown")
    i.add_argument("--assume-country", action="store_true", help="export was filtered to Republic of Korea only")
    i.set_defaults(func=cmd_import_irena)
    k = sub.add_parser("import-kpx", help="import a file produced by an EPSIS CSV/EXCEL button")
    k.add_argument("table", choices=list(kpx_dl.TABLE_KEYS))
    k.add_argument("file")
    k.add_argument("--year", type=int, help="year selected on the page (required for by-energy tables)")
    k.set_defaults(func=cmd_import_kpx)
    e = sub.add_parser("import-ember", help="import a manually downloaded official Ember CSV")
    e.add_argument("file")
    e.set_defaults(func=cmd_import_ember)
    for name, fn, h in (("process", cmd_process, "build processed datasets"),
                        ("windows", cmd_windows, "three-window comparison"),
                        ("figures", cmd_figures, "observed-data figures")):
        s = sub.add_parser(name, help=h)
        s.set_defaults(func=fn)
    pi = sub.add_parser("p2-import", help="Phase 2: import a user-downloaded GEM/KEA file")
    pi.add_argument("kind", choices=["gem-wind", "gem-solar", "kea-table1", "kea-table2", "kea-table3", "kea-summary_pdf"])
    pi.add_argument("file")
    pi.set_defaults(func=cmd_p2_import)
    pg = sub.add_parser("p2-ingest", help="Phase 2: archive data.go.kr datasets and listed web sources (offline when cached)")
    pg.add_argument("--refresh", action="store_true")
    pg.add_argument("--verbose", action="store_true")
    pg.set_defaults(func=cmd_p2_ingest)
    pb = sub.add_parser("p2-build", help="Phase 2: project database, scenarios, Phase 3 inputs, validation")
    pb.set_defaults(func=cmd_p2_build)
    pr = sub.add_parser("p2-register", help="Phase 2: human-readable project register (Excel) from the audited snapshot")
    pr.set_defaults(func=cmd_p2_register)
    v = sub.add_parser("validate", help="integrity checks + validation report")
    v.add_argument("--tests-summary", help="file containing pytest summary to embed")
    v.set_defaults(func=cmd_validate)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    cfg = load_config()
    print(f"korea2035 {args.command} (root={cfg['root'].name})")
    try:
        return int(args.func(cfg, args) or 0)
    except Exception as exc:  # noqa: BLE001 - report cleanly with nonzero status
        print(f"FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
