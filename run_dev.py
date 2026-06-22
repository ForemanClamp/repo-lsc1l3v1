#!/usr/bin/env python3
"""Development launcher for IELTS Vocabulary Studio.

Usage:
    python run_dev.py            # launch the desktop app (seeds demo data if empty)
    python run_dev.py --no-seed  # launch without seeding demo data

This script:
  1. Ensures data/ uploads/ exports/ logs/ exist.
  2. Initialises the SQLite database (creates tables on first run).
  3. Seeds demo data if the database is empty (unless --no-seed).
  4. Launches the PySide6 main window.
"""

from __future__ import annotations

import argparse
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description="IELTS Vocabulary Studio (dev launcher)")
    parser.add_argument("--no-seed", action="store_true", help="不要在空库时插入示例数据")
    args = parser.parse_args()

    # Import after argparse so --help is fast and dependency errors are clearer.
    from app.config import ensure_directories, load_settings

    ensure_directories(load_settings())

    from app.main import run

    return run(seed_if_empty=not args.no_seed)


if __name__ == "__main__":
    sys.exit(main())
