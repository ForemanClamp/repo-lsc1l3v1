"""Application configuration and path management.

This module centralises every filesystem path the app uses and loads
configuration from a local ``.env`` file. It is written so that the app works
both when run from source (``python run_dev.py``) and when frozen with
PyInstaller (``sys.frozen``). In the frozen case all writable data is stored in
a per-user directory so we never try to write inside the read-only bundle.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

APP_NAME = "IELTS Vocabulary Studio"
APP_DIR_NAME = "IELTSVocabularyStudio"


def is_frozen() -> bool:
    """Return True when running inside a PyInstaller bundle."""
    return bool(getattr(sys, "frozen", False))


def _bundle_dir() -> Path:
    """Directory that contains bundled resources (read-only when frozen)."""
    if is_frozen():
        # PyInstaller sets sys._MEIPASS to the temp extraction dir.
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent.parent


def user_data_dir() -> Path:
    """Per-user writable directory for the application data.

    When frozen we must not write inside the bundle, so we pick a sensible
    OS-specific location. When running from source we keep everything inside the
    project folder so development is self-contained.
    """
    if not is_frozen():
        return _bundle_dir()

    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        return Path(base) / APP_DIR_NAME
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP_DIR_NAME
    # Linux / other
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / APP_DIR_NAME


@dataclass
class Settings:
    """Resolved runtime settings and paths."""

    base_dir: Path
    data_dir: Path
    upload_dir: Path
    export_dir: Path
    logs_dir: Path
    assets_dir: Path
    db_path: Path
    database_url: str

    # AI configuration (may be empty; the app still runs without it)
    openai_api_key: str = ""
    openai_base_url: str = ""
    openai_model: str = "gpt-4.1-mini"

    def as_public_dict(self) -> dict:
        """Return non-sensitive settings for display in the UI."""
        return {
            "data_dir": str(self.data_dir),
            "upload_dir": str(self.upload_dir),
            "export_dir": str(self.export_dir),
            "logs_dir": str(self.logs_dir),
            "db_path": str(self.db_path),
            "openai_base_url": self.openai_base_url,
            "openai_model": self.openai_model,
            "has_api_key": bool(self.openai_api_key),
        }


def _resolve_db_url(raw_url: str, data_dir: Path) -> tuple[str, Path]:
    """Resolve the configured DATABASE_URL into an absolute sqlite path.

    Relative sqlite paths are resolved against ``data_dir`` so the database is
    always created in a writable location.
    """
    prefix = "sqlite:///"
    if raw_url.startswith(prefix):
        raw_path = raw_url[len(prefix):]
        p = Path(raw_path)
        if not p.is_absolute():
            # Strip a leading ./data/ if present so we don't double it up.
            name = Path(raw_path).name or "ielts_vocab.db"
            p = data_dir / name
        return f"sqlite:///{p}", p
    # Non-sqlite URL: use as-is, db_path is informational only.
    return raw_url, data_dir / "ielts_vocab.db"


_SETTINGS: Settings | None = None


def load_settings(reload: bool = False) -> Settings:
    """Load (and cache) the application settings.

    Reads the ``.env`` file located next to the project (dev) and applies
    sensible defaults. Directories are created lazily by ``ensure_directories``.
    """
    global _SETTINGS
    if _SETTINGS is not None and not reload:
        return _SETTINGS

    base_dir = _bundle_dir()
    data_root = user_data_dir()

    # Load .env from the project root in dev, or next to the executable when frozen.
    env_candidates = [base_dir / ".env", data_root / ".env"]
    for env_file in env_candidates:
        if env_file.exists():
            load_dotenv(env_file, override=False)
            break

    data_dir = data_root / "data"
    upload_dir = data_root / (os.environ.get("UPLOAD_DIR", "uploads").lstrip("./") or "uploads")
    if Path(os.environ.get("UPLOAD_DIR", "")).name and not is_frozen():
        upload_dir = data_root / "uploads"
    export_dir = data_root / "exports"
    logs_dir = data_root / "logs"
    assets_dir = base_dir / "assets"

    raw_db_url = os.environ.get("DATABASE_URL", "sqlite:///./data/ielts_vocab.db")
    database_url, db_path = _resolve_db_url(raw_db_url, data_dir)

    _SETTINGS = Settings(
        base_dir=base_dir,
        data_dir=data_dir,
        upload_dir=upload_dir,
        export_dir=export_dir,
        logs_dir=logs_dir,
        assets_dir=assets_dir,
        db_path=db_path,
        database_url=database_url,
        openai_api_key=os.environ.get("OPENAI_API_KEY", "").strip(),
        openai_base_url=os.environ.get("OPENAI_BASE_URL", "").strip(),
        openai_model=os.environ.get("OPENAI_MODEL", "gpt-4.1-mini").strip() or "gpt-4.1-mini",
    )
    return _SETTINGS


def ensure_directories(settings: Settings | None = None) -> Settings:
    """Create all writable runtime directories if they do not exist."""
    s = settings or load_settings()
    for d in (s.data_dir, s.upload_dir, s.export_dir, s.logs_dir):
        d.mkdir(parents=True, exist_ok=True)
    return s
