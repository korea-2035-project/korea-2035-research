#!/usr/bin/env python
"""Run the Phase 2 pipeline (offline and idempotent once sources are archived).

p2-ingest (archive listed sources; cached on re-runs) -> p2-build (project database, scenarios,
Phase 3 inputs, validation report). Phase 1 is not re-run or modified.
"""
from __future__ import annotations

import sys

from korea2035.cli import main as cli


def main() -> int:
    for st in (["p2-ingest"], ["p2-build"]):
        rc = cli(st)
        if rc != 0:
            print(f"Stage {st[0]} failed (exit {rc}); stopping.")
            return rc
    return 0


if __name__ == "__main__":
    sys.exit(main())
