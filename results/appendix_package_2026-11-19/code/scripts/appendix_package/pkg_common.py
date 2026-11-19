"""Shared helpers for the appendix package (read-only with respect to every existing research file).

Every output is written under results/appendix_package_2026-11-19/. Nothing else in the repository is modified.
"""
from __future__ import annotations

import hashlib
import math
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "results/appendix_package_2026-11-19"
DATA = OUT / "data"
CODE = OUT / "code"
ESSAY_PDF = Path.home() / "Downloads/South_Korea_Essay_Acronyms_Table4.pdf"
ESSAY_TEX = Path.home() / "Downloads/South_Korea_2035_Consolidated_Overleaf/main.tex"
AS_OF = "2026-11-19"

P2 = REPO / "data/processed/phase2/2026-11-2b"
P3 = REPO / "results/section3_5_economic_feasibility/phase3_revenue_lcoe_delivery"
INV = REPO / "results/section3_5_economic_feasibility/phase1_investment"
PH5 = REPO / "results/phase5_integrated_uncertainty"
DOC34 = REPO / "results/section3_4_model_documentation"
AUDIT = REPO / "audit/economic_feasibility_2026-11"
CORR = P3 / "correction_2026-11"


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def git(*args) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True).stdout.strip()


def last_commit(path: str) -> str:
    return git("log", "-1", "--format=%h", "--", path) or "untracked"


def fmt(v, d=2) -> str:
    if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
        return "n/a" if not (isinstance(v, float) and math.isinf(v)) else "none within 30 yr"
    if isinstance(v, (int, np.integer)):
        return f"{v:,}"
    return f"{v:,.{d}f}"


def md_table(df: pd.DataFrame, floatfmt: dict | None = None, default_d: int | None = None) -> str:
    """Plain GitHub-flavoured Markdown table (no LaTeX)."""
    floatfmt = floatfmt or {}
    cols = list(df.columns)
    out = ["| " + " | ".join(str(c) for c in cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            if str(c).lower() == "year" and not (isinstance(v, float) and pd.isna(v)):
                cells.append(str(int(v)))
            elif isinstance(v, (float, np.floating)):
                if pd.isna(v):
                    cells.append("–")
                elif c in floatfmt:
                    cells.append(fmt(float(v), floatfmt[c]))
                elif default_d is not None:
                    cells.append(fmt(float(v), default_d))
                else:
                    cells.append(f"{v:g}")
            elif v is None or (isinstance(v, str) and v == "") or (not isinstance(v, str) and pd.isna(v)):
                cells.append("–")
            else:
                cells.append(str(v).replace("|", "/").replace("\n", " "))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def write_csv(df: pd.DataFrame, name: str) -> Path:
    DATA.mkdir(parents=True, exist_ok=True)
    p = DATA / name
    df.to_csv(p, index=False)
    return p


def write_md(name: str, text: str) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / name
    p.write_text(text.strip() + "\n", encoding="utf-8")
    return p


def crf(r: float, n: int) -> float:
    return r * (1 + r) ** n / ((1 + r) ** n - 1)
