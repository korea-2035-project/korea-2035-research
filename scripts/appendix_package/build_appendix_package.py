#!/usr/bin/env python
"""Build the verified appendix package (Parts A-G) for the essay's Appendices A-D.

Read-only with respect to every existing research file: outputs go only to results/appendix_package_2026-11-19/
(and a ZIP copy in ~/Downloads). Run in the korea2035 conda environment.
"""
from __future__ import annotations

import shutil
import sys
import warnings
from pathlib import Path

import pandas as pd
import pypdf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import app_a  # noqa: E402
import app_b  # noqa: E402
import app_c  # noqa: E402
import app_d  # noqa: E402
import audit_f  # noqa: E402
import parts_aeg  # noqa: E402
from pkg_common import ESSAY_PDF, OUT, REPO, git, sha256, write_csv, write_md  # noqa: E402

ZIP_BASE = Path.home() / "Downloads/South_Korea_2035_Appendix_Package_2026-11-19"


def essay_text() -> str:
    r = pypdf.PdfReader(str(ESSAY_PDF))
    t = "\n".join(f"===== PAGE {i + 1}\n" + (p.extract_text() or "") for i, p in enumerate(r.pages))
    (OUT / "essay_text_extracted_2026-11-19.txt").write_text(t, encoding="utf-8")
    return t


def main() -> int:
    warnings.simplefilter("ignore")
    status_before = git("status", "--porcelain", "--untracked-files=no")
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    txt = essay_text()
    c = app_c.run()
    a = app_a.run(c)
    c["hist"] = a["stats"]
    b = app_b.run(c)
    d = app_d.run(c)
    F = audit_f.run(c, a, b, d, txt)
    inv = parts_aeg.inventory()
    write_csv(inv, "A_inventory.csv")
    write_md("Part_A_evidence_inventory.md", parts_aeg.part_a(inv))
    write_md("Part_B_Appendix_A_construction_limits.md", app_a.markdown(a, c))
    write_md("Part_C_Appendix_B_project_register.md", app_b.markdown(b))
    write_md("Part_D_Appendix_C_model_and_reproducibility.md", app_c.markdown(c))
    write_md("Part_E_Appendix_D_economics.md", app_d.markdown(d))
    write_md("Part_F_numerical_consistency_audit.md", audit_f.markdown(F))
    write_md("Part_G_missing_evidence.md", parts_aeg.part_g())
    write_md("Appendix_tables_publication_ready.md", parts_aeg.publication_tables(a, b, c, d))
    write_md("README.md", parts_aeg.readme(F))
    # ---- validation gates (fail loudly rather than publish an inconsistent package)
    S = c["S"].set_index("model_id")
    checks = {
        "LP plan generation 173.36": abs(c["S"].iloc[2].renewable_generation_2035_twh - 173.35864116612223) < 1e-6,
        "LP accelerated reaches 207.45": abs(c["S"].iloc[4].renewable_generation_2035_twh - 207.45) < 1e-5,
        "lambda* rerun = record": abs(c["m_star_rerun"] - c["m_star_record"]) < 1e-9,
        "lambda* closed form": abs(c["closed_form"]["m_star"] - c["m_star_record"]) < 1e-6,
        "independent generation recompute": (c["S"].renewable_generation_2035_twh - c["S"].independent_generation_recompute_twh).abs().max() < 1e-8,
        "rates match model input": a["chk"]["max abs diff"].max() < 1e-12,
        "offshore requirement 22,644.6": abs(b["req"] - 22644.631) < 0.01,
        "milestones 5,001.1": abs(b["ms"] - 5001.1) < 0.05,
        "F1 390": abs(b["f1"] - 390) < 1e-9,
        "investment = Phase One": d["inv"].abs_diff_vs_model_usd_bn.max() < 1e-9,
        "economics = corrected model": d["comp"].abs_diff.max() < 1e-8 and len(d["comp"]) == 28,
        "no 'unfinanced' wording": not any("unfinanced" in p.read_text().lower().replace("not mean unfinanced", "").replace("necessarily unfinanced", "")
                                            for p in OUT.glob("*.md")),
        "all essay figures located": (F.figure_located_in_essay_pdf != "NOT FOUND").all(),
        "tracked research files unchanged": git("status", "--porcelain", "--untracked-files=no") == status_before,
    }
    ck = pd.DataFrame([{"check": k, "result": "PASS" if v else "FAIL"} for k, v in checks.items()])
    write_csv(ck, "Z_package_validation_checks.csv")
    man = [{"file": str(p.relative_to(OUT)), "bytes": p.stat().st_size, "sha256": sha256(p)} for p in sorted(OUT.rglob("*")) if p.is_file()]
    pd.DataFrame(man).to_csv(OUT / "MANIFEST.csv", index=False)
    shutil.make_archive(str(ZIP_BASE), "zip", root_dir=OUT.parent, base_dir=OUT.name)
    print(ck.to_string(index=False))
    print(F.status.value_counts().to_string())
    print("package:", OUT, "| zip:", str(ZIP_BASE) + ".zip", "| files:", len(man), "| HEAD", git("rev-parse", "--short", "HEAD"))
    return 0 if ck.result.eq("PASS").all() else 1


if __name__ == "__main__":
    sys.exit(main())
