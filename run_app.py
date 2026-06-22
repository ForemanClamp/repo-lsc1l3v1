#!/usr/bin/env python3
"""Frozen-application entry point used by PyInstaller.

Kept minimal (no argparse) so the packaged double-click executable launches the
GUI directly and seeds demo data on first run.
"""

from __future__ import annotations

import sys


def main() -> int:
    from app.config import ensure_directories, load_settings

    ensure_directories(load_settings())

    from app.main import run

    return run(seed_if_empty=True)


if __name__ == "__main__":
    sys.exit(main())
