#!/usr/bin/env python
"""Fresh-clone reproduction test for the capacity-expansion LP (requires network access to KPX EPSIS).

1. `git clone` this repository (HEAD) into an empty temporary directory.
2. Confirm the two git-ignored KPX inputs are absent in the clone.
3. Run the documented workflow inside the clone only: `python -m korea2035.cli download --source kpx`.
4. Compare the regenerated KPX inputs with the local copies (SHA-256 and value level) and with data/sources.csv.
5. Run scripts/run_integrated_assessment.py inside the clone and byte-compare every output with the committed files.
Nothing outside the temporary clone is written except the summary CSV in results/section3_4_model_documentation/.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results/section3_4_model_documentation/fresh_clone_verification.csv"
KPX = ["data/raw/kpx/kpx_generation_by_source_2000_2025.csv", "data/raw/kpx/kpx_generation_by_energy_2000_2025.csv"]
VALUE_COLS = ["year", "table_id", "row_index", "original_label_ko", "label_en", "column_field", "column_header", "value", "unit"]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="korea2035_clone_"))
    clone = tmp / "repo"
    rows = []

    def rec(step, item, result, detail=""):
        rows.append({"step": step, "item": item, "result": result, "detail": detail})

    try:
        subprocess.run(["git", "clone", "--quiet", "--no-hardlinks", str(REPO), str(clone)], check=True)
        head = subprocess.run(["git", "-C", str(clone), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
        rec("clone", "HEAD", "ok", head)
        for k in KPX:
            rec("clone", k, "absent (git-ignored)" if not (clone / k).exists() else "PRESENT", "")
        env = {**os.environ, "KOREA2035_ROOT": str(clone), "PYTHONPATH": str(clone / "src")}
        imp = subprocess.run([sys.executable, "-c", "import korea2035,sys;print(korea2035.__file__)"], env=env, cwd=clone,
                             capture_output=True, text=True).stdout.strip()
        rec("environment", "package imported from clone", "ok" if imp.startswith(str(clone)) else "NOT FROM CLONE", imp)
        r = subprocess.run([sys.executable, "-m", "korea2035.cli", "download", "--source", "kpx"], env=env, cwd=clone,
                           capture_output=True, text=True)
        rec("download", "python -m korea2035.cli download --source kpx", "exit 0" if r.returncode == 0 else f"exit {r.returncode}",
            (r.stdout + r.stderr)[-400:].replace("\n", " | "))
        src = pd.read_csv(REPO / "data/sources.csv", dtype=str)
        for k in KPX:
            new, old = clone / k, REPO / k
            if not new.exists():
                rec("kpx input", k, "NOT CREATED")
                continue
            rec("kpx input sha256", k, "identical" if old.exists() and sha(new) == sha(old) else "differs",
                f"regenerated {sha(new)}; local {sha(old) if old.exists() else 'missing'}")
            a, b = pd.read_csv(new, dtype=str), pd.read_csv(old, dtype=str)
            cols = [c for c in VALUE_COLS if c in a.columns and c in b.columns]
            ka = a[cols].sort_values(cols).reset_index(drop=True)
            kb = b[cols].sort_values(cols).reset_index(drop=True)
            rec("kpx input values", k, "identical" if ka.equals(kb) else "differs", f"{len(a)} vs {len(b)} rows; columns compared: {','.join(cols)}")
            if len(a) == len(b) and list(a.columns) == list(b.columns):
                a2, b2 = a.sort_values(cols).reset_index(drop=True), b.sort_values(cols).reset_index(drop=True)
                dif = [c for c in a.columns if not a2[c].fillna("").equals(b2[c].fillna(""))]
                ex = "; ".join(f"{c}: {b2[c].iloc[0]} -> {a2[c].iloc[0]}" for c in dif)[:300]
                rec("kpx input columns that differ", k, ",".join(dif) if dif else "none", ex)
            hit = src[src.apply(lambda s: s.astype(str).str.contains(Path(k).name, regex=False)).any(axis=1)]
            rec("kpx input in data/sources.csv", k, "listed" if len(hit) else "not listed", "; ".join(hit.iloc[:, 0].tolist()))
        if all((clone / k).exists() for k in KPX):
            r = subprocess.run([sys.executable, str(clone / "scripts/run_integrated_assessment.py")], env=env, cwd=clone,
                               capture_output=True, text=True)
            rec("model run", "scripts/run_integrated_assessment.py", "exit 0" if r.returncode == 0 else f"exit {r.returncode}",
                (r.stdout + r.stderr)[-300:].replace("\n", " | "))
            base = REPO / "results/phase3_integrated_assessment"
            same = diff = 0
            for f in sorted(p for p in base.rglob("*") if p.is_file()):
                g = clone / f.relative_to(REPO)
                ok = g.exists() and f.read_bytes() == g.read_bytes()
                same += ok
                diff += not ok
                if not ok:
                    rec("model output", str(f.relative_to(REPO)), "differs" if g.exists() else "missing")
            rec("model outputs", "results/phase3_integrated_assessment/**", f"{same} byte-identical, {diff} differ", "")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(OUT, index=False, lineterminator="\n")
    print(pd.DataFrame(rows).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
