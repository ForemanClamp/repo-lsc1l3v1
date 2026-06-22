"""Application entry point: configure logging, init DB, launch the GUI."""

from __future__ import annotations

import logging
import sys
import traceback
from pathlib import Path

from .config import APP_NAME, ensure_directories, load_settings
from .database import database_is_empty, init_engine


def setup_logging() -> None:
    settings = ensure_directories(load_settings())
    log_file = settings.logs_dir / "app.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )


def _install_excepthook(app) -> None:
    """Show a dialog instead of crashing silently on uncaught exceptions."""
    from PySide6.QtWidgets import QMessageBox

    def hook(exc_type, exc_value, exc_tb):
        msg = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        logging.error("Uncaught exception:\n%s", msg)
        try:
            QMessageBox.critical(
                None, "发生错误",
                f"程序遇到一个错误，但已被拦截，不会崩溃：\n\n{exc_value}",
            )
        except Exception:
            pass

    sys.excepthook = hook


def run(seed_if_empty: bool = True) -> int:
    """Initialise everything and run the Qt event loop. Returns exit code."""
    setup_logging()
    logging.info("Starting %s", APP_NAME)
    init_engine()

    if seed_if_empty and database_is_empty():
        from . import seed_demo_data

        try:
            n = seed_demo_data.seed()
            logging.info("Seeded %d demo entries on first launch.", n)
        except Exception:
            logging.exception("Failed to seed demo data")

    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    settings = load_settings()
    icon_path = Path(settings.assets_dir) / "icon.png"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    _install_excepthook(app)

    from .ui.main_window import MainWindow

    window = MainWindow()
    window.show()
    return app.exec()


def main() -> None:  # pragma: no cover
    sys.exit(run())


if __name__ == "__main__":  # pragma: no cover
    main()
