import subprocess

from korea2035 import provenance as pv


def _git(root, *a):
    subprocess.run(["git", "-C", str(root), *a], check=True, capture_output=True)


def test_run_metadata_does_not_mark_revision_dirty(tmp_path):
    root = tmp_path / "repo"
    (root / "results").mkdir(parents=True)
    (root / "results" / "output_manifest.json").write_text("{}")
    (root / "code.py").write_text("x = 1\n")
    _git(root, "init", "-q")
    _git(root, "-c", "user.email=t@example.invalid", "-c", "user.name=t", "add", "-A")
    _git(root, "-c", "user.email=t@example.invalid", "-c", "user.name=t", "commit", "-qm", "init")
    (root / "results" / "output_manifest.json").write_text('{"changed": 1}')   # run metadata only
    assert not pv.git_revision(root).endswith("+dirty") and pv.git_dirty_paths(root) == []
    (root / "code.py").write_text("x = 2\n")                                   # real change
    assert pv.git_revision(root).endswith("+dirty") and pv.git_dirty_paths(root) == ["code.py"]
