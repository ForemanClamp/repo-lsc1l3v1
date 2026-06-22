"""Main application window: sidebar navigation + stacked content pages."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QButtonGroup,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ..config import load_settings
from .dashboard_page import DashboardPage
from .export_page import ExportPage
from .import_page import ImportPage
from .import_review_page import ImportReviewPage
from .library_page import LibraryPage
from .review_page import ReviewPage
from .settings_page import SettingsPage
from .styles import light_qss
from .topics_page import TopicsPage

# (key, label) for sidebar nav
NAV_ITEMS = [
    ("dashboard", "🏠  Dashboard"),
    ("import", "📥  Import 导入整理"),
    ("library", "📚  Library 我的词库"),
    ("review", "🔁  Daily Review 今日复习"),
    ("topics", "🏷  Topics 主题库"),
    ("export", "📤  Export 导出"),
    ("settings", "⚙  Settings 设置"),
]


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("IELTS Vocabulary Studio")
        self.resize(1180, 760)
        settings = load_settings()
        icon_path = settings.assets_dir / "icon.png"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))
        self.setStyleSheet(light_qss())
        self._pages: dict[str, QWidget] = {}
        self._nav_buttons: dict[str, QPushButton] = {}
        self._build()

    def _build(self) -> None:
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Sidebar
        sidebar = QWidget()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(240)
        sb_layout = QVBoxLayout(sidebar)
        sb_layout.setContentsMargins(0, 8, 0, 16)
        sb_layout.setSpacing(0)

        title = QLabel("IELTS Vocabulary")
        title.setObjectName("SidebarTitle")
        subtitle = QLabel("Studio · 雅思词汇工作室")
        subtitle.setObjectName("SidebarSubtitle")
        sb_layout.addWidget(title)
        sb_layout.addWidget(subtitle)

        self._nav_group = QButtonGroup(self)
        self._nav_group.setExclusive(True)
        for key, label in NAV_ITEMS:
            btn = QPushButton(label)
            btn.setObjectName("NavButton")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _=False, k=key: self.navigate(k))
            sb_layout.addWidget(btn)
            self._nav_buttons[key] = btn
            self._nav_group.addButton(btn)
        sb_layout.addStretch()
        version = QLabel("v1.0 · 本地运行")
        version.setObjectName("SidebarSubtitle")
        sb_layout.addWidget(version)

        root.addWidget(sidebar)

        # Content stack
        content = QWidget()
        content.setObjectName("ContentArea")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        self.stack = QStackedWidget()
        content_layout.addWidget(self.stack)
        root.addWidget(content, 1)

        # Pages
        self._pages["dashboard"] = DashboardPage(self)
        self._pages["import"] = ImportPage(self)
        self._pages["import_review"] = ImportReviewPage(self)
        self._pages["library"] = LibraryPage(self)
        self._pages["review"] = ReviewPage(self)
        self._pages["topics"] = TopicsPage(self)
        self._pages["export"] = ExportPage(self)
        self._pages["settings"] = SettingsPage(self)
        for page in self._pages.values():
            self.stack.addWidget(page)

        self.navigate("dashboard")

    # -- navigation ---------------------------------------------------------

    def navigate(self, key: str) -> None:
        page = self._pages.get(key)
        if page is None:
            return
        self.stack.setCurrentWidget(page)
        if key in self._nav_buttons:
            self._nav_buttons[key].setChecked(True)

    def open_import_review(self, result, source_type: str, raw_text: str = "", image_path: str = "") -> None:
        review = self._pages["import_review"]
        review.load(result, source_type=source_type, raw_text=raw_text, image_path=image_path)
        self.stack.setCurrentWidget(review)
        # No nav button is highlighted for the review sub-page.
        for btn in self._nav_buttons.values():
            btn.setChecked(False)

    # -- refresh helpers ----------------------------------------------------

    def refresh_dashboard(self) -> None:
        self._pages["dashboard"].refresh()

    def refresh_all(self) -> None:
        self._pages["dashboard"].refresh()
        self._pages["library"].refresh()
