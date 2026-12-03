#!/usr/bin/env python3
"""Point d'entrée : ``python3 tools/build.py``."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ligfr.build import main  # noqa: E402

if __name__ == "__main__":
    main()
