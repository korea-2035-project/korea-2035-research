"""Provenance utilities: hashing, never-overwrite raw archiving, the source register
(``data/sources.csv``) and the output manifest.

Rules enforced here:
* Publisher originals are written once, with the SHA-256 prefix in the filename, and
  are never overwritten. Identical content -> status ``cached``.
* Unknown metadata (publication date, version) is left blank and annotated
  "not supplied by publisher" - never invented. ``publication_date`` holds only a verified
  ISO date; a year stated by the publisher (e.g. a citation "IRENA (2026)") goes in
  ``publication_year``. HTTP Last-Modified/ETag are server metadata, never publication dates.
"""
from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

NOT_SUPPLIED = "not supplied by publisher"

SOURCES_COLUMNS = [
    "source_id", "publisher", "dataset_title", "dataset_version", "publication_date",
    "publication_year", "access_date", "source_url", "download_url", "original_filename", "local_path",
    "file_format", "sha256", "licence", "redistribution_status", "year_coverage",
    "geographic_coverage", "units", "notes",
]


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path | str, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def archive_bytes(raw_dir: Path, original_filename: str, content: bytes,
                  metadata: dict[str, Any]) -> tuple[Path, str]:
    """Store ``content`` unmodified under ``raw_dir`` without ever overwriting.

    Returns (path, status) where status is ``downloaded`` (new file written) or
    ``cached`` (byte-identical file already archived).
    """
    raw_dir.mkdir(parents=True, exist_ok=True)
    digest = sha256_bytes(content)
    stem, dot, ext = original_filename.rpartition(".")
    if not dot:
        stem, ext = original_filename, "bin"
    path = raw_dir / f"{stem}__{digest[:12]}.{ext}"
    if path.exists():
        if sha256_file(path) != digest:  # pragma: no cover - would indicate tampering
            raise RuntimeError(f"Archived file {path} does not match its hash prefix")
        return path, "cached"
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_bytes(content)
    tmp.rename(path)
    meta = dict(metadata)
    meta.update({"original_filename": original_filename, "archived_filename": path.name,
                 "sha256": digest, "bytes": len(content)})
    meta.setdefault("retrieved_at_utc", utc_now())
    write_json(path.parent / f"{path.name}.meta.json", meta)
    return path, "downloaded"


def read_meta(path: Path) -> dict[str, Any]:
    side = path.parent / f"{path.name}.meta.json"
    if side.exists():
        return json.loads(side.read_text(encoding="utf-8"))
    return {}


def latest_archive(raw_dir: Path, glob: str) -> Path | None:
    """Most recently retrieved archived original matching ``glob`` (by sidecar time)."""
    cands = [p for p in raw_dir.glob(glob) if not p.name.endswith((".meta.json", ".part"))]
    if not cands:
        return None
    return max(cands, key=lambda p: (read_meta(p).get("retrieved_at_utc", ""), p.name))


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, default=str) + "\n",
                    encoding="utf-8")


# ---------------------------------------------------------------- source register
def read_sources(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def register_source(path: Path, row: dict[str, Any]) -> None:
    """Upsert one original file into the source register (key: local_path)."""
    missing = {"source_id", "local_path", "sha256"} - set(row)
    if missing:
        raise ValueError(f"register_source missing {missing}")
    clean = {c: ("" if row.get(c) is None else str(row.get(c))) for c in SOURCES_COLUMNS}
    unknown = set(row) - set(SOURCES_COLUMNS)
    if unknown:
        raise ValueError(f"Unknown source register columns: {unknown}")
    if clean["publication_date"] and not _is_iso_date(clean["publication_date"]):
        raise ValueError(f"publication_date must be an ISO date (YYYY-MM-DD) or blank: {clean['publication_date']!r}")
    if clean["publication_year"] and not clean["publication_year"].isdigit():
        raise ValueError(f"publication_year must be a 4-digit year or blank: {clean['publication_year']!r}")
    notes = []
    if not clean["dataset_version"]:
        notes.append(f"dataset_version: {NOT_SUPPLIED}")
    if not clean["publication_date"]:
        notes.append("publication_date: exact date not verified" if clean["publication_year"]
                     else f"publication_date: {NOT_SUPPLIED}")
    if notes and not any(n in clean["notes"] for n in notes):
        clean["notes"] = "; ".join(filter(None, [clean["notes"], *notes]))
    rows = [r for r in read_sources(path) if r.get("local_path") != clean["local_path"]]
    rows.append(clean)
    rows.sort(key=lambda r: (r["source_id"], r["access_date"], r["local_path"]))
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=SOURCES_COLUMNS)
        w.writeheader()
        w.writerows(rows)


def _is_iso_date(s: str) -> bool:
    try:
        datetime.strptime(s, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def current_source(path: Path, source_id: str) -> dict[str, str] | None:
    """The most recently accessed register entry for ``source_id``."""
    rows = [r for r in read_sources(path) if r["source_id"] == source_id]
    if not rows:
        return None
    return max(rows, key=lambda r: (r["access_date"], r["local_path"]))


# ---------------------------------------------------------------- output manifest
# Files the pipeline itself rewrites on every run (timestamps); they must not mark the
# code/data revision as dirty, otherwise every manifest stage records '+dirty'.
RUN_METADATA_PATHS = frozenset({
    "results/download_status.json", "results/output_manifest.json",
    "results/validation_report.md", "results/tests_last_run.txt",
    "results/phase2_output_manifest.json",
})


def git_dirty_paths(root: Path) -> list[str] | None:
    """Uncommitted paths other than pipeline run metadata (None if git is unavailable)."""
    try:
        st = subprocess.run(["git", "-C", str(root), "status", "--porcelain"],
                            capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    if st.returncode != 0:
        return None
    paths = [line[3:].strip().strip('"') for line in st.stdout.splitlines() if line.strip()]
    return sorted(p for p in paths if p not in RUN_METADATA_PATHS
                  and not p.endswith(("phase2_validation_report.md", "audit_report.md")))


def git_revision(root: Path) -> str:
    try:
        rev = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                             capture_output=True, text=True, timeout=10)
        if rev.returncode != 0:
            return "no-commit"
        dirty = git_dirty_paths(root)
        return rev.stdout.strip() + ("+dirty" if dirty else "")
    except (OSError, subprocess.SubprocessError):
        return "unavailable"


def update_output_manifest(root: Path, manifest_path: Path, stage: str,
                           outputs: Iterable[Path], inputs: Iterable[Path],
                           script: str, validation_status: str) -> None:
    """Record outputs of one pipeline stage (input hashes, script, git rev, checksums)."""
    manifest: dict[str, Any] = {}
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest.setdefault("stages", {})

    def rel(p: Path) -> str:
        try:
            return str(Path(p).resolve().relative_to(root.resolve()))
        except ValueError:
            return str(p)

    manifest["stages"][stage] = {
        "run_timestamp_utc": utc_now(),
        "producing_script": script,
        "git_revision": git_revision(root),
        "git_dirty_paths": git_dirty_paths(root) or [],
        "python": sys.version.split()[0],
        "validation_status": validation_status,
        "inputs": [{"path": rel(p), "sha256": sha256_file(p)} for p in inputs if Path(p).exists()],
        "outputs": [{"path": rel(p), "sha256": sha256_file(p)} for p in outputs if Path(p).exists()],
    }
    write_json(manifest_path, manifest)
