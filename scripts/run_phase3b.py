#!/usr/bin/env python
"""Phase 3B: historical and statistical analysis (Phase 3A-approved methods only; no optimisation, no Monte Carlo).

Read-only on all inputs; writes results/phase3b/ and research/phase3b/.
"""
from __future__ import annotations

import sys
import warnings

import pandas as pd

from korea2035 import provenance as pv
from korea2035 import settings
from korea2035.phase3b import capacity, data, figures, handover, history, report, target
from korea2035.phase3b import timeseries as ts


def _w(df: pd.DataFrame, p):
    p.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(p, index=False, float_format="%.6g", lineterminator="\n")


def main() -> int:
    warnings.simplefilter("ignore")
    root = settings.load_config()["root"]
    R, D = root / "results/phase3b", root / "research/phase3b"
    b, kpx, plan = data.baseline(root), data.kpx_series(root), data.plan_points(root)
    dec = history.decomposition(b)
    sub = history.subperiods(b)
    cap = history.capacity_additions(b)
    bm = history.benchmarks(cap)
    S = {"renewable_generation_twh": b["renewable_generation_twh"], "total_generation_twh": b["total_generation_twh"]}
    ro = ts.rolling_origin(S)
    comp = ts.comparison(ro, S)
    judg = ts.judgement(comp)
    cf = ts.counterfactuals(S, judg)
    sh = ts.share_path(S, cf)
    cft = capacity.cf_table(b, kpx)
    cfr = capacity.cf_ranges(cft)
    rec = target.reconciliation(b, kpx, plan)
    cs = target.cases(b, kpx, plan, cf, sh)
    ev = pd.read_csv(root / "data/phase2/evidence/manual_evidence.csv", dtype=str).set_index("evidence_id")
    caps = {"solar_2025": float(ev.at["M-BP-2025-solar", "value"]), "wind_2025": float(ev.at["M-BP-2025-wind_", "value"]),
            "solar_2036": float(ev.at["M-BP-2036-solar", "value"]), "wind_2036": float(ev.at["M-BP-2036-wind_", "value"])}
    acc = target.acceleration(cs, b, kpx, cfr, bm, caps)
    _w(pd.concat([dec, sub], ignore_index=True), R / "historical_generation_decomposition.csv")
    _w(cap, R / "historical_capacity_additions.csv")
    _w(bm, R / "historical_deployment_benchmarks.csv")
    _w(comp.merge(judg[["series", "model", "use_in_counterfactual", "reasons"]], on=["series", "model"]), R / "time_series_model_comparison.csv")
    _w(ro, R / "rolling_origin_validation.csv")
    _w(cf.merge(sh[["model", "year", "share_point_pct", "share_pi95_low", "share_pi95_high", "joint_uncertainty"]], on=["model", "year"], how="left"),
       R / "historical_2035_counterfactuals.csv")
    _w(pd.concat([cft.assign(row_type="annual"), cfr.assign(row_type="range")], ignore_index=True), R / "capacity_factor_analysis.csv")
    _w(rec, R / "denominator_definition_reconciliation.csv")
    _w(acc, R / "required_acceleration_analysis.csv")
    _w(cs, R / "target_cases.csv")
    hand = handover.build(b, kpx, cfr, bm, cs, cf, plan)
    _w(hand, D / "phase3c_empirical_inputs.csv")
    figs = figures.build_all(dec, sub, cap, cf, cs, acc, bm, R / "figures")
    T = {"dec": dec, "sub": sub, "bm": bm, "comp": comp, "judg": judg, "cf": cf, "share": sh, "cfr": cfr, "rec": rec, "cases": cs, "acc": acc}
    D.mkdir(parents=True, exist_ok=True)
    (D / "phase3b_report.md").write_text(report.report(T, pv.git_revision(root)), encoding="utf-8")
    (D / "figure_captions.tex").write_text(report.CAPTIONS, encoding="utf-8")
    (D / "references.bib").write_text(report.BIB, encoding="utf-8")
    print(f"phase3b: {len([p for p in R.rglob('*.csv')])} result CSVs; {len([p for p in figs.values() if str(p).endswith('.pdf')])} figures; "
          f"handover rows={len(hand)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
