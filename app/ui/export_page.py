"""Export page: export the library to CSV / JSON / Anki."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from .. import crud, export_service
from ..database import session_scope
from ..utils.file_utils import open_in_file_manager
from .components import Card, PageHeader, button, primary_button


class ExportPage(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self._last_path = None
        self._build()

    def _build(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 24, 24, 24)
        outer.setSpacing(12)
        outer.addWidget(PageHeader("Export 导出", "把词库导出为 CSV、JSON 或 Anki 可导入文件。"))

        card = Card()
        self.count_label = QLabel("")
        card.add(self.count_label)

        row = QHBoxLayout()
        row.addWidget(primary_button("导出 CSV", lambda: self._export("csv")))
        row.addWidget(primary_button("导出 JSON", lambda: self._export("json")))
        row.addWidget(primary_button("导出 Anki CSV", lambda: self._export("anki")))
        row.addWidget(primary_button("导出 Anki 牌组(.apkg)", lambda: self._export("apkg")))
        row.addStretch()
        wrap = QWidget()
        wrap.setLayout(row)
        card.add(wrap)

        self.result_label = QLabel("")
        self.result_label.setObjectName("Muted")
        self.result_label.setWordWrap(True)
        self.result_label.setTextInteractionFlags(self.result_label.textInteractionFlags())
        card.add(self.result_label)

        self.open_btn = button("打开导出目录", self._open_dir)
        self.open_btn.setEnabled(False)
        card.add(self.open_btn)

        note = QLabel(
            "Anki CSV 字段：Front, Back, Example, Synonyms, Collocations, Topic。\n"
            "导入 Anki 时选择以逗号分隔、允许 HTML。"
        )
        note.setObjectName("Muted")
        note.setWordWrap(True)
        card.add(note)
        card.layout().addStretch()
        outer.addWidget(card)
        outer.addStretch()

    def _export(self, kind: str) -> None:
        with session_scope() as s:
            if crud.count_entries(s) == 0:
                QMessageBox.information(self, "提示", "词库为空，没有可导出的内容。")
                return
            try:
                if kind == "csv":
                    path = export_service.export_csv(s)
                elif kind == "json":
                    path = export_service.export_json(s)
                elif kind == "anki":
                    path = export_service.export_anki_csv(s)
                else:
                    path = export_service.export_anki_deck(s)
            except Exception as exc:
                QMessageBox.critical(self, "导出失败", f"导出时出错：{exc}")
                return
        self._last_path = path
        self.result_label.setText(f"导出成功：\n{path}")
        self.open_btn.setEnabled(True)
        QMessageBox.information(self, "导出完成", f"文件已保存到：\n{path}")

    def _open_dir(self) -> None:
        if self._last_path:
            open_in_file_manager(self._last_path)

    def showEvent(self, event):  # noqa: N802
        super().showEvent(event)
        with session_scope() as s:
            n = crud.count_entries(s)
        self.count_label.setText(f"当前词库共有 {n} 个词条。")
