"""Database engine, session management, and initialisation."""

from __future__ import annotations

import shutil
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Iterator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from .config import Settings, ensure_directories, load_settings
from .models import Base

_engine: Engine | None = None
_SessionFactory: sessionmaker | None = None


def _enable_sqlite_fk(dbapi_connection, _connection_record) -> None:
    """Enforce foreign keys on SQLite connections."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def init_engine(settings: Settings | None = None, echo: bool = False) -> Engine:
    """Create the global engine + session factory and the schema."""
    global _engine, _SessionFactory
    s = ensure_directories(settings or load_settings())

    connect_args = {}
    if s.database_url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}

    _engine = create_engine(s.database_url, echo=echo, future=True, connect_args=connect_args)
    if s.database_url.startswith("sqlite"):
        event.listen(_engine, "connect", _enable_sqlite_fk)

    _SessionFactory = sessionmaker(bind=_engine, autoflush=False, expire_on_commit=False)
    Base.metadata.create_all(_engine)
    return _engine


def get_engine() -> Engine:
    if _engine is None:
        init_engine()
    assert _engine is not None
    return _engine


def get_session_factory() -> sessionmaker:
    if _SessionFactory is None:
        init_engine()
    assert _SessionFactory is not None
    return _SessionFactory


def new_session() -> Session:
    """Return a brand new Session. Caller is responsible for closing it."""
    return get_session_factory()()


@contextmanager
def session_scope() -> Iterator[Session]:
    """Provide a transactional scope around a series of operations."""
    session = new_session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def database_is_empty() -> bool:
    """Return True if there are no entries yet."""
    from .models import Entry  # local import to avoid cycles

    with session_scope() as session:
        return session.query(Entry).count() == 0


def backup_database(dest: str | Path) -> Path:
    """Copy the sqlite database file to ``dest``. Returns the destination path."""
    s = load_settings()
    dest_path = Path(dest)
    if dest_path.is_dir():
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        dest_path = dest_path / f"ielts_vocab_backup_{stamp}.db"
    if not s.db_path.exists():
        raise FileNotFoundError(f"Database file not found: {s.db_path}")
    # Ensure the WAL/journal are flushed before copying.
    if _engine is not None:
        _engine.dispose()
    shutil.copy2(s.db_path, dest_path)
    return dest_path


def restore_database(src: str | Path) -> Path:
    """Replace the current database with the file at ``src`` and re-init engine."""
    s = load_settings()
    src_path = Path(src)
    if not src_path.exists():
        raise FileNotFoundError(f"Backup file not found: {src_path}")
    global _engine, _SessionFactory
    if _engine is not None:
        _engine.dispose()
        _engine = None
        _SessionFactory = None
    shutil.copy2(src_path, s.db_path)
    init_engine(s)
    return s.db_path
