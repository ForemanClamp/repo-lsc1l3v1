"""Topics page: browse entries grouped by IELTS topic."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .. import crud
from ..constants import BUILTIN_TOPICS, DIFFICULTY_LABELS
from ..database import session_scope
from .components import Card, PageHeader
from .entry_detail_dialog import EntryDetailDialog


class TopicsPage(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self._build()

    def _build(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 24, 24, 24)
        outer.setSpacing(12)
        outer.addWidget(PageHeader("Topics 雅思主题库", "按主题浏览高频词、高分短语、同义替换与例句。"))

        body = QHBoxLayout()
        body.setSpacing(12)

        self.topic_list = QListWidget()
        self.topic_list.setMaximumWidth(220)
        for t in BUILTIN_TOPICS:
            self.topic_list.addItem(QListWidgetItem(t))
        self.topic_list.currentTextChanged.connect(self._load_topic)
        body.addWidget(self.topic_list)

        self.detail_scroll = QScrollArea()
        self.detail_scroll.setWidgetResizable(True)
        self.detail_scroll.setFrameShape(QScrollArea.NoFrame)
        self.detail_container = QWidget()
        self.detail_layout = QVBoxLayout(self.detail_container)
        self.detail_layout.setSpacing(10)
        self.detail_layout.addStretch()
        self.detail_scroll.setWidget(self.detail_container)
        body.addWidget(self.detail_scroll, 1)

        outer.addLayout(body, 1)
        if self.topic_list.count():
            self.topic_list.setCurrentRow(0)

    def _clear(self) -> None:
        while self.detail_layout.count():
            item = self.detail_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

    def _load_topic(self, topic: str) -> None:
        if not topic:
            return
        self._clear()
        with session_scope() as s:
            entries = crud.entries_for_topic(s, topic)
            rows = []
            for e in entries:
                rows.append({
                    "id": e.id,
                    "text": e.text,
                    "phonetic": e.phonetic,
                    "pos": e.part_of_speech,
                    "meaning_cn": e.meaning_cn,
                    "difficulty": DIFFICULTY_LABELS.get(e.difficulty, e.difficulty),
                    "synonyms": [x.synonym for x in e.synonyms if x.synonym],
                    "collocations": [c.phrase for c in e.collocations if c.phrase],
                    "example": e.examples[0].sentence if e.examples else "",
                    "highlight": e.is_highlighted,
                })

        title = QLabel(f"{topic} · {len(rows)} 个词条")
        title.setObjectName("SectionTitle")
        self.detail_layout.addWidget(title)

        if not rows:
            empty = QLabel("该主题下还没有词条。可在词库中通过“批量设置主题”归类，或导入新资料。")
            empty.setObjectName("Muted")
            empty.setWordWrap(True)
            self.detail_layout.addWidget(empty)
            self.detail_layout.addStretch()
            return

        for data in rows:
            card = self._build_card(data)
            self.detail_layout.addWidget(card)
        self.detail_layout.addStretch()

    def _build_card(self, data: dict) -> Card:
        card = Card()
        head = QLabel(
            f"<b style='font-size:16px'>{data['text']}</b> "
            f"<span style='color:#6b7280'>{data['phonetic']} {data['pos']}</span>"
            f"  <span style='color:#9ca3af'>· {data['difficulty']}</span>"
            + ("  ●高亮" if data["highlight"] else "")
        )
        head.setTextFormat(Qt.RichText)
        card.add(head)
        card.add(QLabel(data["meaning_cn"] or "—"))
        if data["synonyms"]:
            syn = QLabel(f"<b>同义替换：</b>{', '.join(data['synonyms'])}")
            syn.setTextFormat(Qt.RichText)
            syn.setWordWrap(True)
            card.add(syn)
        if data["collocations"]:
            col = QLabel(f"<b>搭配：</b>{', '.join(data['collocations'])}")
            col.setTextFormat(Qt.RichText)
            col.setWordWrap(True)
            card.add(col)
        if data["example"]:
            ex = QLabel(f"<span style='color:#6b7280'>{data['example']}</span>")
            ex.setTextFormat(Qt.RichText)
            ex.setWordWrap(True)
            card.add(ex)

        from .components import button
        open_btn = button("查看详情", lambda _=False, eid=data["id"]: self._open_detail(eid))
        card.add(open_btn)
        return card

    def _open_detail(self, entry_id: int) -> None:
        dlg = EntryDetailDialog(entry_id, self)
        dlg.exec()
        current = self.topic_list.currentItem()
        if current:
            self._load_topic(current.text())

    def showEvent(self, event):  # noqa: N802
        super().showEvent(event)
        current = self.topic_list.currentItem()
        if current:
            self._load_topic(current.text())
