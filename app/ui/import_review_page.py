"""Import confirmation page: review/edit AI candidates before committing."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QScrollArea,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .. import crud, import_service
from ..constants import DIFFICULTIES, DIFFICULTY_LABELS
from ..database import session_scope
from ..schemas import (
    AIResult,
    CollocationSchema,
    ExampleSchema,
    ItemSchema,
    SourceSentenceSchema,
    SynonymSchema,
)
from .components import Badge, Card, PageHeader, button, danger_button, primary_button


def _synonyms_to_text(syns: list[SynonymSchema]) -> str:
    return "\n".join(
        " | ".join(filter(None, [s.word, s.difference_note, s.example])) for s in syns
    )


def _collocations_to_text(cols: list[CollocationSchema]) -> str:
    return "\n".join(
        " | ".join(filter(None, [c.phrase, c.meaning_cn, c.example, c.usage_note])) for c in cols
    )


def _examples_to_text(exs: list[ExampleSchema]) -> str:
    return "\n".join(
        " | ".join(filter(None, [e.sentence, e.translation_cn, e.ielts_context])) for e in exs
    )


def _parse_pipe_lines(text: str) -> list[list[str]]:
    rows = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split("|")]
        rows.append(parts)
    return rows


class CandidateWidget(QFrame):
    """A single candidate entry: checkbox, summary, and a collapsible editor."""

    def __init__(self, item: ItemSchema, parent=None):
        super().__init__(parent)
        self.setObjectName("Card")
        self.item = item
        self._expanded = False
        self._build()

    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 10, 12, 10)
        root.setSpacing(6)

        header = QHBoxLayout()
        self.checkbox = QCheckBox()
        self.checkbox.setChecked(True)
        header.addWidget(self.checkbox)

        self.title = QLabel(self._summary_text())
        self.title.setTextFormat(Qt.RichText)
        self.title.setWordWrap(True)
        header.addWidget(self.title, 1)

        if self.item.is_highlighted:
            header.addWidget(Badge("高亮词", highlight=True))
        header.addWidget(Badge(f"AI {self.item.confidence:.0%}"))

        self.toggle_btn = QToolButton()
        self.toggle_btn.setText("展开编辑 ▾")
        self.toggle_btn.setAutoRaise(True)
        self.toggle_btn.clicked.connect(self.toggle)
        header.addWidget(self.toggle_btn)

        self.delete_btn = danger_button("删除", self._delete_self)
        header.addWidget(self.delete_btn)

        header_wrap = QWidget()
        header_wrap.setLayout(header)
        root.addWidget(header_wrap)

        # Editor (hidden by default)
        self.editor = self._build_editor()
        self.editor.setVisible(False)
        root.addWidget(self.editor)

    def _summary_text(self) -> str:
        return (
            f"<b>{self.item.text}</b> "
            f"<span style='color:#6b7280'>{self.item.phonetic} {self.item.part_of_speech}</span><br>"
            f"<span style='color:#374151'>{self.item.meaning_cn}</span>"
        )

    def _build_editor(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(4, 6, 4, 4)
        lay.setSpacing(6)

        row1 = QHBoxLayout()
        self.e_text = QLineEdit(self.item.text)
        self.e_phonetic = QLineEdit(self.item.phonetic)
        self.e_phonetic.setPlaceholderText("音标")
        self.e_pos = QLineEdit(self.item.part_of_speech)
        self.e_pos.setPlaceholderText("词性")
        row1.addWidget(self._labeled("单词/短语", self.e_text), 2)
        row1.addWidget(self._labeled("音标", self.e_phonetic), 2)
        row1.addWidget(self._labeled("词性", self.e_pos), 1)
        lay.addLayout(row1)

        self.e_meaning_cn = QLineEdit(self.item.meaning_cn)
        lay.addWidget(self._labeled("中文释义", self.e_meaning_cn))
        self.e_meaning_en = QLineEdit(self.item.meaning_en)
        lay.addWidget(self._labeled("英文释义", self.e_meaning_en))

        row2 = QHBoxLayout()
        self.e_topic = QLineEdit(", ".join(self.item.topics))
        self.e_topic.setPlaceholderText("主题，用逗号分隔")
        self.e_diff = QComboBox()
        for d in DIFFICULTIES:
            self.e_diff.addItem(DIFFICULTY_LABELS[d], d)
        idx = self.e_diff.findData(self.item.difficulty)
        if idx >= 0:
            self.e_diff.setCurrentIndex(idx)
        self.e_highlight = QCheckBox("高亮词")
        self.e_highlight.setChecked(self.item.is_highlighted)
        row2.addWidget(self._labeled("主题", self.e_topic), 2)
        row2.addWidget(self._labeled("难度", self.e_diff), 1)
        row2.addWidget(self.e_highlight)
        lay.addLayout(row2)

        self.e_synonyms = QPlainTextEdit(_synonyms_to_text(self.item.synonyms))
        self.e_synonyms.setPlaceholderText("每行一个：同义词 | 区别说明 | 例句")
        self.e_synonyms.setFixedHeight(64)
        lay.addWidget(self._labeled("同义词", self.e_synonyms))

        self.e_collocations = QPlainTextEdit(_collocations_to_text(self.item.collocations))
        self.e_collocations.setPlaceholderText("每行一个：搭配 | 中文 | 例句 | 用法说明")
        self.e_collocations.setFixedHeight(64)
        lay.addWidget(self._labeled("搭配", self.e_collocations))

        self.e_examples = QPlainTextEdit(_examples_to_text(self.item.examples))
        self.e_examples.setPlaceholderText("每行一个：例句 | 中文翻译 | 雅思场景")
        self.e_examples.setFixedHeight(64)
        lay.addWidget(self._labeled("例句", self.e_examples))

        self.e_memory = QLineEdit(self.item.memory_tip)
        self.e_memory.setPlaceholderText("记忆提示")
        lay.addWidget(self._labeled("记忆提示", self.e_memory))
        return w

    @staticmethod
    def _labeled(label: str, widget: QWidget) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(2)
        lbl = QLabel(label)
        lbl.setObjectName("Muted")
        lay.addWidget(lbl)
        lay.addWidget(widget)
        return w

    def toggle(self) -> None:
        self._expanded = not self._expanded
        self.editor.setVisible(self._expanded)
        self.toggle_btn.setText("收起 ▴" if self._expanded else "展开编辑 ▾")

    def _delete_self(self) -> None:
        self.setParent(None)
        self.deleteLater()

    def is_checked(self) -> bool:
        return self.checkbox.isChecked()

    def set_checked(self, value: bool) -> None:
        self.checkbox.setChecked(value)

    def to_item(self) -> ItemSchema:
        """Collect possibly-edited values back into an ItemSchema."""
        if not self._expanded:
            return self.item
        syns = [
            {"word": r[0], "difference_note": r[1] if len(r) > 1 else "",
             "example": r[2] if len(r) > 2 else ""}
            for r in _parse_pipe_lines(self.e_synonyms.toPlainText()) if r and r[0]
        ]
        cols = [
            {"phrase": r[0], "meaning_cn": r[1] if len(r) > 1 else "",
             "example": r[2] if len(r) > 2 else "", "usage_note": r[3] if len(r) > 3 else ""}
            for r in _parse_pipe_lines(self.e_collocations.toPlainText()) if r and r[0]
        ]
        exs = [
            {"sentence": r[0], "translation_cn": r[1] if len(r) > 1 else "",
             "ielts_context": r[2] if len(r) > 2 else ""}
            for r in _parse_pipe_lines(self.e_examples.toPlainText()) if r and r[0]
        ]
        topics = [t.strip() for t in self.e_topic.text().split(",") if t.strip()]
        return ItemSchema(
            text=self.e_text.text().strip() or self.item.text,
            entry_type=self.item.entry_type,
            phonetic=self.e_phonetic.text().strip(),
            part_of_speech=self.e_pos.text().strip(),
            meaning_cn=self.e_meaning_cn.text().strip(),
            meaning_en=self.e_meaning_en.text().strip(),
            difficulty=self.e_diff.currentData(),
            ielts_module=self.item.ielts_module,
            topics=topics,
            is_highlighted=self.e_highlight.isChecked(),
            confidence=self.item.confidence,
            synonyms=syns,
            collocations=cols,
            examples=exs,
            memory_tip=self.e_memory.text().strip(),
        )


class ImportReviewPage(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.result: AIResult | None = None
        self.source_type = "text"
        self.raw_text = ""
        self.image_path = ""
        self._cards: list[CandidateWidget] = []
        self._build()

    def _build(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 24, 24, 24)
        outer.setSpacing(12)

        head_row = QHBoxLayout()
        head_row.addWidget(PageHeader("确认入库", "检查、编辑并勾选要保存的词条，再点击“确认入库”。"))
        head_row.addStretch()
        head_row.addWidget(button("返回导入", lambda: self.main_window.navigate("import")))
        outer.addLayout(head_row)

        # Source + mother sentence summary
        self.summary_card = Card()
        self.source_label = QLabel("")
        self.source_label.setWordWrap(True)
        self.summary_card.add(self.source_label)
        self.image_preview = QLabel("")
        self.image_preview.setAlignment(Qt.AlignCenter)
        self.summary_card.add(self.image_preview)
        outer.addWidget(self.summary_card)

        # Toolbar
        tool = QHBoxLayout()
        tool.addWidget(button("全选", lambda: self._set_all(True)))
        tool.addWidget(button("取消全选", lambda: self._set_all(False)))
        tool.addStretch()
        tool.addWidget(QLabel("重复词条处理："))
        self.dup_combo = QComboBox()
        self.dup_combo.addItem("合并（推荐）", import_service.DUP_MERGE)
        self.dup_combo.addItem("跳过", import_service.DUP_SKIP)
        self.dup_combo.addItem("创建新词条", import_service.DUP_NEW)
        tool.addWidget(self.dup_combo)
        outer.addLayout(tool)

        # Candidate list
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.NoFrame)
        self.list_container = QWidget()
        self.list_layout = QVBoxLayout(self.list_container)
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.list_layout.setSpacing(10)
        self.list_layout.addStretch()
        self.scroll.setWidget(self.list_container)
        outer.addWidget(self.scroll, 1)

        # Confirm bar
        bottom = QHBoxLayout()
        self.count_label = QLabel("")
        self.count_label.setObjectName("Muted")
        bottom.addWidget(self.count_label)
        bottom.addStretch()
        bottom.addWidget(primary_button("确认入库", self.confirm))
        outer.addLayout(bottom)

    def load(self, result: AIResult, source_type: str, raw_text: str = "", image_path: str = "") -> None:
        self.result = result
        self.source_type = source_type
        self.raw_text = raw_text
        self.image_path = image_path

        # Reset list
        for card in self._cards:
            card.setParent(None)
            card.deleteLater()
        self._cards.clear()

        # Summary
        parts = [f"<b>来源类型：</b>{result.source_type}"]
        if result.source_sentence and result.source_sentence.sentence:
            ss = result.source_sentence
            parts.append(f"<b>识别出的母句：</b>{ss.sentence}")
            if ss.translation_cn:
                parts.append(f"<span style='color:#6b7280'>{ss.translation_cn}</span>")
        elif raw_text:
            preview = raw_text[:160] + ("…" if len(raw_text) > 160 else "")
            parts.append(f"<b>原始文本：</b>{preview}")
        self.source_label.setText("<br>".join(parts))

        if image_path:
            pix = QPixmap(image_path)
            if not pix.isNull():
                self.image_preview.setPixmap(
                    pix.scaled(260, 260, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                )
            self.image_preview.setVisible(True)
        else:
            self.image_preview.clear()
            self.image_preview.setVisible(False)

        for item in result.items:
            card = CandidateWidget(item)
            self._cards.append(card)
            self.list_layout.insertWidget(self.list_layout.count() - 1, card)
        self.count_label.setText(f"共 {len(self._cards)} 个候选词条")

    def _alive_cards(self) -> list[CandidateWidget]:
        return [c for c in self._cards if c.parent() is not None]

    def _set_all(self, value: bool) -> None:
        for card in self._alive_cards():
            card.set_checked(value)

    def confirm(self) -> None:
        cards = [c for c in self._alive_cards() if c.is_checked()]
        if not cards:
            QMessageBox.information(self, "提示", "请至少勾选一个词条。")
            return
        try:
            items = [c.to_item() for c in cards]
        except Exception as exc:
            QMessageBox.warning(self, "数据有误", f"部分词条无法解析：{exc}")
            return

        ss: SourceSentenceSchema | None = None
        if self.result and self.result.source_sentence:
            ss = self.result.source_sentence

        strategy = self.dup_combo.currentData()
        try:
            with session_scope() as s:
                source_id = None
                if self.source_type in ("image", "text", "article"):
                    src = crud.create_source(
                        s,
                        source_type=self.source_type,
                        file_path=self.image_path,
                        raw_text=self.raw_text,
                    )
                    source_id = src.id
                outcome = import_service.commit_items(
                    s,
                    items,
                    source_type=self.source_type,
                    source_id=source_id,
                    source_sentence=ss,
                    duplicate_strategy=strategy,
                    raw_context=(ss.sentence if ss else self.raw_text[:500]),
                )
        except Exception as exc:
            QMessageBox.critical(self, "入库失败", f"写入数据库失败：{exc}")
            return

        QMessageBox.information(self, "入库完成", outcome.summary())
        self.main_window.refresh_all()
        self.main_window.navigate("library")
