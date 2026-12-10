#!/usr/bin/env python
"""Restore the third-party source files that are not redistributed in this repository.

Some publisher documents used in the analysis (KNREC/KEA auction notices, KPX EPSIS pages, law.go.kr
administrative rules, MOTIE/MCEE annexes, KEEI, KWEA, a Hankook Ilbo article and the LBNL/Moon et al.
LCOE paper) have no confirmed licence for redistribution. They are therefore kept out of Git. Every
one of them is listed in ``data/restricted_sources.csv`` with its public URL, size and SHA-256 hash,
so a reader can obtain the identical file and verify it.

    python scripts/restore_restricted_sources.py                 # download what is missing, verify all
    python scripts/restore_restricted_sources.py --from-dir DIR  # copy from a local archive instead
    python scripts/restore_restricted_sources.py --check         # verify only, download nothing

Rows of kind ``pypdf_text`` are plain-text extracts used by the independent economic audit
(``audit/economic_feasibility_2026-11``). They are rebuilt from the restored PDFs with pypdf, using the
same page format as the original extraction, and checked against the recorded hash.

Publishers can change or withdraw files. A hash mismatch is reported and the file is kept under a
``.mismatch`` suffix; it is never silently accepted. Exit code 0 means every file is present and
verified, 1 means at least one file is missing or differs.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import shutil
import sys
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MANIFEST = REPO / "data/restricted_sources.csv"
UA = "korea2035-reproduction/1.0 (academic research; restores archived public sources)"


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def pdf_text(pdf: Path) -> str:
    import pypdf

    r = pypdf.PdfReader(str(pdf))
    return "".join(f"\n=== PAGE {i + 1} ===\n{pg.extract_text() or ''}\n" for i, pg in enumerate(r.pages))[:-1]


def download(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as resp, open(dest, "wb") as out:
        shutil.copyfileobj(resp, out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from-dir", type=Path, help="root of a local copy that holds the files at the same paths")
    ap.add_argument("--check", action="store_true", help="verify only; do not download or rebuild")
    a = ap.parse_args()

    rows = list(csv.DictReader(open(MANIFEST, encoding="utf-8")))
    status: dict[str, str] = {}
    for r in sorted(rows, key=lambda r: r["kind"] != "download"):  # downloads before derived text
        dest = REPO / r["path"]
        if dest.exists() and sha256(dest) == r["sha256"]:
            status[r["path"]] = "verified"
            continue
        if a.check:
            status[r["path"]] = "MISSING" if not dest.exists() else "HASH MISMATCH"
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_name(dest.name + ".part")
        try:
            if r["kind"] == "download":
                src = a.from_dir / r["path"] if a.from_dir else None
                if src and src.exists():
                    shutil.copyfile(src, tmp)
                else:
                    download(r["url"], tmp)
            else:
                parent = REPO / r["derived_from"]
                if status.get(r["derived_from"]) not in ("verified", "restored"):
                    status[r["path"]] = f"SKIPPED (needs {r['derived_from']})"
                    continue
                tmp.write_text(pdf_text(parent), encoding="utf-8")
        except Exception as e:  # noqa: BLE001 - report and continue with the rest
            tmp.unlink(missing_ok=True)
            status[r["path"]] = f"FAILED ({type(e).__name__}: {e})"
            continue
        if sha256(tmp) == r["sha256"]:
            tmp.replace(dest)
            status[r["path"]] = "restored"
        else:
            tmp.replace(dest.with_name(dest.name + ".mismatch"))
            status[r["path"]] = "HASH MISMATCH (publisher file changed; kept as .mismatch)"

    for p, s in status.items():
        print(f"{s:<12} {p}" if s in ("verified", "restored") else f"{s}\n             {p}")
    bad = [p for p, s in status.items() if s not in ("verified", "restored")]
    print(f"\n{len(status) - len(bad)}/{len(status)} restricted files present and verified.")
    if bad:
        print("Analysis steps that read the missing files cannot be re-run; all committed outputs remain valid.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
