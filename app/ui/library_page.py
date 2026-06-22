"""Library page: browse, search, filter, edit, and bulk-manage entries."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .. import crud
from ..constants import (
    BUILTIN_TOPICS,
    DIFFICULTY_LABELS,
    ENTRY_TYPE_LABELS,
    SOURCE_TYPE_LABELS,
)
from ..database import session_scope
from ..utils.time_utils import format_date
from .components import PageHeader, button, danger_button, primary_button
from .entry_detail_dialog import EntryDetailDialog

COLUMNS = ["", "词条", "音标", "词性", "中文释义", "主题", "难度", "下次复习", "掌握度"]


class LibraryPage(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self._row_ids: list[int] = []
        self._build()

    def _build(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 24, 24, 24)
        outer.setSpacing(12)
        outer.addWidget(PageHeader("Library 我的词库", "搜索、筛选、编辑与批量管理你的词条。"))

        # Filter bar
        filt = QHBoxLayout()
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("搜索词条 / 释义…")
        self.search_edit.returnPressed.connect(self.refresh)
        filt.addWidget(self.search_edit, 2)

        self.topic_combo = QComboBox()
        self.topic_combo.addItem("全部主题", "")
        for t in BUILTIN_TOPICS:
            self.topic_combo.addItem(t, t)
        filt.addWidget(self.topic_combo)

        self.diff_combo = QComboBox()
        self.diff_combo.addItem("全部难度", "")
        for k, v in DIFFICULTY_LABELS.items():
            self.diff_combo.addItem(v, k)
        filt.addWidget(self.diff_combo)

        self.type_combo = QComboBox()
        self.type_combo.addItem("全部类型", "")
        for k, v in ENTRY_TYPE_LABELS.items():
            self.type_combo.addItem(v, k)
        filt.addWidget(self.type_combo)

        self.source_combo = QComboBox()
        self.source_combo.addItem("全部来源", "")
        for k, v in SOURCE_TYPE_LABELS.items():
            self.source_combo.addItem(v, k)
        filt.addWidget(self.source_combo)

        filt.addWidget(primary_button("筛选", self.refresh))
        filt.addWidget(button("重置", self.reset_filters))
        outer.addLayout(filt)

        for combo in (self.topic_combo, self.diff_combo, self.type_combo, self.source_combo):
            combo.currentIndexChanged.connect(self.refresh)

        # Table
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(COLUMNS)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.doubleClicked.connect(self._open_selected_detail)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.Stretch)
        for c in (1, 2, 3, 5, 6, 7, 8):
            header.setSectionResizeMode(c, QHeaderView.ResizeToContents)
        outer.addWidget(self.table, 1)

        # Action bar
        actions = QHBoxLayout()
        self.count_label = QLabel("")
        self.count_label.setObjectName("Muted")
        actions.addWidget(self.count_label)
        actions.addStretch()
        actions.addWidget(button("查看详情", self._open_selected_detail))
        actions.addWidget(button("批量设置主题", self.bulk_set_topic))
        actions.addWidget(danger_button("批量删除", self.bulk_delete))
        outer.addLayout(actions)

    def reset_filters(self) -> None:
        self.search_edit.clear()
        for combo in (self.topic_combo, self.diff_combo, self.type_combo, self.source_combo):
            combo.setCurrentIndex(0)
        self.refresh()

    def refresh(self) -> None:
        with session_scope() as s:
            entries = crud.list_entries(
                s,
                search=self.search_edit.text().strip(),
                topic=self.topic_combo.currentData(),
                difficulty=self.diff_combo.currentData(),
                entry_type=self.type_combo.currentData(),
                source_type=self.source_combo.currentData(),
            )
            rows = []
            for e in entries:
                state = e.review_state
                rows.append({
                    "id": e.id,
                    "text": e.text,
                    "phonetic": e.phonetic,
                    "pos": e.part_of_speech,
                    "meaning": e.meaning_cn,
                    "topic": e.topic,
                    "difficulty": DIFFICULTY_LABELS.get(e.difficulty, e.difficulty),
                    "due": format_date(state.due_date) if state else "-",
                    "mastery": "★" * (state.mastery_level if state else 0) or "—",
                    "highlight": e.is_highlighted,
                })

        self.table.setRowCount(len(rows))
        self._row_ids = []
        for r, data in enumerate(rows):
            self._row_ids.append(data["id"])
            check_item = QTableWidgetItem()
            check_item.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            check_item.setCheckState(Qt.Unchecked)
            self.table.setItem(r, 0, check_item)
            text = data["text"] + ("  ●" if data["highlight"] else "")
            values = [text, data["phonetic"], data["pos"], data["meaning"],
                      data["topic"], data["difficulty"], data["due"], data["mastery"]]
            for c, val in enumerate(values, start=1):
                self.table.setItem(r, c, QTableWidgetItem(str(val)))
        self.count_label.setText(f"共 {len(rows)} 条")

    def _checked_ids(self) -> list[int]:
        ids = []
        for r in range(self.table.rowCount()):
            item = self.table.item(r, 0)
            if item and item.checkState() == Qt.Checked:
                ids.append(self._row_ids[r])
        return ids

    def _selected_id(self) -> int | None:
        row = self.table.currentRow()
        if row < 0 or row >= len(self._row_ids):
            return None
        return self._row_ids[row]

    def _open_selected_detail(self) -> None:
        entry_id = self._selected_id()
        if entry_id is None:
            QMessageBox.information(self, "提示", "请先选择一个词条。")
            return
        dlg = EntryDetailDialog(entry_id, self)
        dlg.exec()
        self.refresh()
        self.main_window.refresh_dashboard()

    def bulk_set_topic(self) -> None:
        ids = self._checked_ids()
        if not ids:
            QMessageBox.information(self, "提示", "请勾选要操作的词条（第一列复选框）。")
            return
        topic, ok = QInputDialog.getItem(
            self, "批量设置主题", "选择主题：", BUILTIN_TOPICS, 0, True
        )
        if not ok or not topic:
            return
        with session_scope() as s:
            crud.set_topic_for_entries(s, ids, topic)
            s.commit()
        self.refresh()
        QMessageBox.information(self, "完成", f"已为 {len(ids)} 个词条设置主题：{topic}")

    def bulk_delete(self) -> None:
        ids = self._checked_ids()
        if not ids:
            QMessageBox.information(self, "提示", "请勾选要删除的词条（第一列复选框）。")
            return
        if QMessageBox.question(
            self, "确认删除", f"确定删除选中的 {len(ids)} 个词条？此操作不可恢复。"
        ) != QMessageBox.Yes:
            return
        with session_scope() as s:
            crud.delete_entries(s, ids)
            s.commit()
        self.refresh()
        self.main_window.refresh_dashboard()

    def showEvent(self, event):  # noqa: N802
        super().showEvent(event)
        self.refresh()
