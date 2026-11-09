# Existing model repositories (read-only references)

Recorded 2026-11-09 by inspection (`git remote`, `git rev-parse`, `git status`). Machine-readable
copy: `research/repository_manifest.json`. Local paths live only in the git-ignored
`config/local.yaml`.

| Repository | Upstream (origin) | HEAD commit | Commit date | Tag / branch | Working tree |
|---|---|---|---|---|---|
| PyPSA-KR | https://github.com/RogerKwak/PyPSA-KR | `5c20b27552475a042b2e31856d12323d77a8615e` | 2025-02-09 | branch `main` | clean |
| pypsa-earth | https://github.com/pypsa-meets-earth/pypsa-earth | `6f8aa806e306f6e987095df14cde7ea6f6873d00` | 2023-12-24 | `v0.3.0` (detached HEAD) | 1 untracked file: `envs/environment.mac.yaml` (pre-existing; left untouched) |

Policy for Phase 1:

- Neither repository was modified, re-cloned, or had dependencies installed.
- No PyPSA installation or optimisation was attempted. Phase 1 runs in its own
  lightweight conda environment (`korea2035`, Python 3.11).
- The repositories will be used in later phases (pipeline, 2035 gap, PyPSA-Korea optimisation).
  Re-check the commits above before relying on them.
