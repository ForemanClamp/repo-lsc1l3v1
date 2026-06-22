#!/usr/bin/env python3
"""Cross-platform PyInstaller build helper.

Run:
    python build.py

Produces a one-folder app under dist/IELTS Vocabulary Studio/.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SPEC = ROOT / "IELTS_Vocabulary_Studio.spec"


def main() -> int:
    if shutil.which("pyinstaller") is None:
        print("未找到 pyinstaller。请先运行: pip install pyinstaller", file=sys.stderr)
        return 1

    # Clean previous build artifacts.
    for d in (ROOT / "build", ROOT / "dist"):
        if d.exists():
            print(f"清理 {d} …")
            shutil.rmtree(d, ignore_errors=True)

    cmd = ["pyinstaller", "--noconfirm", "--clean", str(SPEC)]
    print("运行:", " ".join(cmd))
    result = subprocess.run(cmd, cwd=str(ROOT))
    if result.returncode == 0:
        out = ROOT / "dist" / "IELTS Vocabulary Studio"
        print("\n打包完成！可双击运行的程序位于：")
        print(f"  {out}")
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
