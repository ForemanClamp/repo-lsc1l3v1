"""Dashboard: overview statistics and recent additions."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .. import crud, review_service
from ..database import session_scope
from ..utils.time_utils import format_date
from .components import Card, PageHeader, StatCard, button


class DashboardPage(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self._build()

    def _build(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 24, 24, 24)
        outer.setSpacing(16)

        header_row = QHBoxLayout()
        header_row.addWidget(PageHeader("Dashboard 首页", "你的雅思词汇学习概览"))
        header_row.addStretch()
        refresh_btn = button("刷新", self.refresh)
        header_row.addWidget(refresh_btn, alignment=Qt.AlignTop)
        outer.addLayout(header_row)

        # Stat cards grid
        self.grid = QGridLayout()
        self.grid.setSpacing(12)
        self.card_total = StatCard("总词条数")
        self.card_due = StatCard("今日待复习")
        self.card_mastered = StatCard("已掌握")
        self.card_image = StatCard("图片导入")
        self.card_text = StatCard("文本导入")
        self.card_article = StatCard("文章导入")
        for i, c in enumerate([
            self.card_total, self.card_due, self.card_mastered,
            self.card_image, self.card_text, self.card_article,
        ]):
            self.grid.addWidget(c, i // 3, i % 3)
        outer.addLayout(self.grid)

        # Lower area: recent + breakdowns
        lower = QHBoxLayout()
        lower.setSpacing(12)

        self.recent_card = Card()
        rc_title = QLabel("最近添加词条")
        rc_title.setObjectName("SectionTitle")
        self.recent_card.add(rc_title)
        self.recent_container = QVBoxLayout()
        rc_wrap = QWidget()
        rc_wrap.setLayout(self.recent_container)
        self.recent_card.add(rc_wrap)
        self.recent_card.layout().addStretch()

        self.topic_card = Card()
        tc_title = QLabel("按主题统计")
        tc_title.setObjectName("SectionTitle")
        self.topic_card.add(tc_title)
        self.topic_container = QVBoxLayout()
        tc_wrap = QWidget()
        tc_wrap.setLayout(self.topic_container)
        self.topic_card.add(tc_wrap)
        self.topic_card.layout().addStretch()

        self.diff_card = Card()
        dc_title = QLabel("按难度统计")
        dc_title.setObjectName("SectionTitle")
        self.diff_card.add(dc_title)
        self.diff_container = QVBoxLayout()
        dc_wrap = QWidget()
        dc_wrap.setLayout(self.diff_container)
        self.diff_card.add(dc_wrap)
        self.diff_card.layout().addStretch()

        lower.addWidget(self.recent_card, 2)
        lower.addWidget(self.topic_card, 1)
        lower.addWidget(self.diff_card, 1)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        wrap = QWidget()
        wrap.setLayout(lower)
        scroll.setWidget(wrap)
        outer.addWidget(scroll, 1)

    @staticmethod
    def _clear_layout(layout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

    def refresh(self) -> None:
        from ..constants import DIFFICULTY_LABELS

        with session_scope() as s:
            total = crud.count_entries(s)
            due = review_service.count_due_today(s)
            mastered = review_service.count_mastered(s)
            img = crud.count_by_source_type(s, "image")
            txt = crud.count_by_source_type(s, "text")
            art = crud.count_by_source_type(s, "article")
            recents = crud.recent_entries(s, 8)
            recent_rows = [
                (e.text, e.meaning_cn, format_date(e.review_state.due_date if e.review_state else None))
                for e in recents
            ]
            topics = crud.topic_counts(s)
            diffs = crud.difficulty_counts(s)

        self.card_total.set_value(total)
        self.card_due.set_value(due)
        self.card_mastered.set_value(mastered)
        self.card_image.set_value(img)
        self.card_text.set_value(txt)
        self.card_article.set_value(art)

        self._clear_layout(self.recent_container)
        if not recent_rows:
            self.recent_container.addWidget(QLabel("还没有词条，去 Import 页面添加吧。"))
        for text, meaning, due_date in recent_rows:
            row = QLabel(f"<b>{text}</b>  <span style='color:#6b7280'>{meaning}</span>"
                         f"  <span style='color:#9ca3af'>· 复习 {due_date}</span>")
            row.setTextFormat(Qt.RichText)
            self.recent_container.addWidget(row)

        self._clear_layout(self.topic_container)
        if not topics:
            self.topic_container.addWidget(QLabel("暂无主题数据"))
        for name, count in topics[:10]:
            self.topic_container.addWidget(QLabel(f"{name} · {count}"))

        self._clear_layout(self.diff_container)
        for name, count in diffs:
            label = DIFFICULTY_LABELS.get(name, name)
            self.diff_container.addWidget(QLabel(f"{label} · {count}"))

    def showEvent(self, event):  # noqa: N802
        super().showEvent(event)
        self.refresh()
