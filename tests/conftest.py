"""Pytest fixtures: isolated temp database per test."""

from __future__ import annotations

import importlib

import pytest


@pytest.fixture()
def db(tmp_path, monkeypatch):
    """Provide a fresh, isolated SQLite database for each test."""
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    db_file = data_dir / "test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))

    # Reload config + database so they pick up the patched env and reset globals.
    from app import config, database

    importlib.reload(config)
    importlib.reload(database)

    settings = config.load_settings(reload=True)
    # Force all writable dirs under tmp_path.
    settings.data_dir = data_dir
    settings.upload_dir = tmp_path / "uploads"
    settings.export_dir = tmp_path / "exports"
    settings.logs_dir = tmp_path / "logs"
    settings.db_path = db_file
    settings.database_url = f"sqlite:///{db_file}"

    database.init_engine(settings)
    yield database
    database.get_engine().dispose()
