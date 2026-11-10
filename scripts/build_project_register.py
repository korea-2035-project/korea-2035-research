#!/usr/bin/env python
"""Build the human-readable project register (Excel) from the audited Phase 2 snapshot (no rebuild)."""
from __future__ import annotations

import sys

from korea2035.cli import main as cli

if __name__ == "__main__":
    sys.exit(cli(["p2-register"]))
