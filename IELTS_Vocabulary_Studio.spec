# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for IELTS Vocabulary Studio.

Builds a one-folder application (dist/IELTS Vocabulary Studio/) that the user
can double-click. Runtime data (database, uploads, exports, logs) is created in
a per-user writable directory at runtime, NOT inside this read-only bundle.
"""

import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

block_cipher = None

# Only bundle static assets. Do NOT bundle data/ uploads/ exports/ logs/, which
# are user-writable and created at runtime in the per-user data directory.
datas = []
assets_dir = Path("assets")
if assets_dir.exists():
    datas.append(("assets", "assets"))

hiddenimports = []
hiddenimports += collect_submodules("app")

a = Analysis(
    ["run_app.py"],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

icon_file = "assets/icon.ico" if Path("assets/icon.ico").exists() else None

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="IELTS Vocabulary Studio",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=icon_file,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="IELTS Vocabulary Studio",
)
