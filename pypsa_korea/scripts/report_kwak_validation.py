"""Stage Three: collect the pre-registered Kwak-siting runs and the Stage Two runs they are compared with.

Reads only workspace outputs written by solve_*.py and validate_baseline.py (nothing is re-solved). Writes to
results/section3_5_pypsa_korea_integration/stage3_kwak_inputs/:
  validation_results.csv    every check for the four runs (Stage Two PRIMARY/SENSITIVITY, K-PRIMARY/K-SENSITIVITY)
  validation_comparison.csv independent checks side by side; K minus Stage Two on the same network = effect of siting (KA1)
  run_records.csv           solver status, condition, objective, runtime, demand
  shedding_by_cluster.csv   unserved energy per cluster for each run
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pypsa

sys.path.insert(0, str(Path(__file__).parent))
from fetch_common import WORK  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "results/section3_5_pypsa_korea_integration/stage3_kwak_inputs"
RUNS = {"S2-PRIMARY": "baseline_2025_56_circuits_div3_3h", "S2-SENSITIVITY": "baseline_2025_56_circuits_as_committed_3h",
        "K-PRIMARY": "baseline_2025_56_circuits_div3_3h_kwaksiting", "K-SENSITIVITY": "baseline_2025_56_circuits_as_committed_3h_kwaksiting"}
PAIRS = {"circuits_div3 (PRIMARY, judged)": ("S2-PRIMARY", "K-PRIMARY"), "circuits_as_committed (SENSITIVITY)": ("S2-SENSITIVITY", "K-SENSITIVITY")}


def main() -> int:
    vals, recs, shed = [], [], {}
    for label, tag in RUNS.items():
        v = WORK / f"results/{tag}_validation.csv"
        if not v.exists():
            print(f"missing: {v.name}")
            continue
        vals.append(pd.read_csv(v).assign(run_label=label))
        r = json.loads((WORK / f"results/{tag}_run.json").read_text())
        recs.append({"run_label": label, "tag": tag, **{k: r.get(k) for k in ("status", "condition", "objective_krw", "runtime_s", "n_snapshots",
                                                                          "n_generators", "n_lines", "demand_twh", "peak_gw")}})
        n = pypsa.Network(WORK / f"networks/{tag}.nc")
        g = n.generators[n.generators.carrier == "shed"].index
        shed[label] = (n.generators_t.p[g].multiply(n.snapshot_weightings.generators, axis=0).sum() / 1e6).rename(lambda s: s.replace(" shed", ""))
    V = pd.concat(vals, ignore_index=True)
    V = V[["run_label"] + [c for c in V.columns if c != "run_label"]]
    V.to_csv(OUT / "validation_results.csv", index=False)
    pd.DataFrame(recs).to_csv(OUT / "run_records.csv", index=False)
    S = pd.DataFrame(shed).fillna(0.0)
    S = S[(S > 1e-6).any(axis=1)].round(4)
    S.index.name = "cluster"
    S.sort_values(S.columns[0], ascending=False).to_csv(OUT / "shedding_by_cluster.csv")
    iv = V[V.check_type == "independent_validation"]
    rows = []
    for net, (a, b) in PAIRS.items():
        A, B = iv[iv.run_label == a].set_index("metric"), iv[iv.run_label == b].set_index("metric")
        for m in B.index:
            rows.append({"network": net, "metric": m, "observed_or_reference": B.at[m, "observed_or_reference"], "unit": B.at[m, "unit"],
                         "tolerance": B.at[m, "tolerance"], "stage2_model": A.at[m, "model"] if m in A.index else None,
                         "stage2_result": A.at[m, "result"] if m in A.index else None, "kwak_model": B.at[m, "model"], "kwak_result": B.at[m, "result"],
                         "kwak_minus_stage2": (B.at[m, "model"] - A.at[m, "model"]) if m in A.index else None})
    C = pd.DataFrame(rows)
    C.to_csv(OUT / "validation_comparison.csv", index=False)
    pd.set_option("display.width", 250)
    print(pd.DataFrame(recs).to_string(index=False))
    print(C.to_string(index=False))
    print(S.head(10).to_string())
    for lab in V.run_label.unique():
        x = V[(V.run_label == lab) & (V.check_type == "independent_validation")]
        print(lab, x.result.value_counts().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
