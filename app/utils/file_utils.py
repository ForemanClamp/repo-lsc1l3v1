"""Filesystem helpers: safe filenames, directory helpers, file opening."""

from __future__ import annotations

import os
import re
import subprocess
import sys
import unicodedata
import uuid
from pathlib import Path

_SAFE_RE = re.compile(r"[^A-Za-z0-9._-]+")


def safe_filename(original: str, default_ext: str = ".png") -> str:
    """Return a collision-resistant, filesystem-safe filename.

    Keeps the original extension if it looks valid, prefixes a short uuid so
    uploads never clobber each other.
    """
    name = unicodedata.normalize("NFKD", original or "")
    stem = Path(name).stem or "file"
    ext = Path(name).suffix.lower()
    if not ext or len(ext) > 6:
        ext = default_ext
    stem = _SAFE_RE.sub("_", stem).strip("_") or "file"
    stem = stem[:48]
    return f"{uuid.uuid4().hex[:8]}_{stem}{ext}"


def ensure_dir(path: str | Path) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def open_in_file_manager(path: str | Path) -> None:
    """Open a directory (or a file's directory) in the OS file manager."""
    p = Path(path)
    target = str(p if p.is_dir() else p.parent)
    try:
        if sys.platform.startswith("win"):
            os.startfile(target)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", target])
        else:
            subprocess.Popen(["xdg-open", target])
    except Exception:
        # Opening a file manager is best-effort; never crash the UI for it.
        pass
