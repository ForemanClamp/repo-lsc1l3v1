"""Entry detail dialog: view full info, edit, or delete an entry."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .. import crud
from ..constants import DIFFICULTIES, DIFFICULTY_LABELS
from ..database import session_scope
from ..utils.time_utils import format_date, format_datetime, humanize_due
from .components import button, danger_button, hline, primary_button


class EntryDetailDialog(QDialog):
    def __init__(self, entry_id: int, parent=None):
        super().__init__(parent)
        self.entry_id = entry_id
        self.setWindowTitle("词条详情")
        self.setMinimumSize(560, 640)
        self._editing = False
        self._build()
        self._load()

    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(8)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.NoFrame)
        self.body = QWidget()
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setSpacing(10)
        self.scroll.setWidget(self.body)
        root.addWidget(self.scroll, 1)

        bar = QHBoxLayout()
        self.edit_btn = primary_button("编辑", self.toggle_edit)
        self.delete_btn = danger_button("删除", self.delete_entry)
        self.close_btn = button("关闭", self.accept)
        bar.addWidget(self.edit_btn)
        bar.addWidget(self.delete_btn)
        bar.addStretch()
        bar.addWidget(self.close_btn)
        root.addLayout(bar)

    def _clear_body(self) -> None:
        while self.body_layout.count():
            item = self.body_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

    def _section(self, title: str) -> None:
        lbl = QLabel(title)
        lbl.setObjectName("SectionTitle")
        self.body_layout.addWidget(lbl)

    def _line(self, text: str, muted: bool = False) -> None:
        lbl = QLabel(text)
        lbl.setWordWrap(True)
        lbl.setTextFormat(Qt.RichText)
        if muted:
            lbl.setObjectName("Muted")
        self.body_layout.addWidget(lbl)

    def _load(self) -> None:
        self._editing = False
        self.edit_btn.setText("编辑")
        self._clear_body()
        with session_scope() as s:
            e = crud.get_entry(s, self.entry_id)
            if e is None:
                self._line("词条不存在或已被删除。")
                return
            # snapshot fields to avoid detached-instance access later
            self._snapshot = {
                "text": e.text, "phonetic": e.phonetic, "pos": e.part_of_speech,
                "meaning_cn": e.meaning_cn, "meaning_en": e.meaning_en,
                "difficulty": e.difficulty, "topic": e.topic, "memory_tip": e.memory_tip,
                "ielts_module": e.ielts_module, "entry_type": e.entry_type,
                "is_highlighted": e.is_highlighted, "confidence": e.confidence,
            }
            self._line(
                f"<span style='font-size:20px;font-weight:700'>{e.text}</span> "
                f"<span style='color:#6b7280'>{e.phonetic} {e.part_of_speech}</span>"
            )
            tags = [DIFFICULTY_LABELS.get(e.difficulty, e.difficulty), e.entry_type]
            if e.topic:
                tags.append(e.topic)
            if e.is_highlighted:
                tags.append("高亮词")
            self._line("　·　".join(t for t in tags if t), muted=True)
            self.body_layout.addWidget(hline())

            self._section("中文释义")
            self._line(e.meaning_cn or "—")
            self._section("英文释义")
            self._line(e.meaning_en or "—")

            self._section("同义词及区别")
            if e.synonyms:
                for syn in e.synonyms:
                    extra = f" — {syn.difference_note}" if syn.difference_note else ""
                    ex = f"<br><span style='color:#9ca3af'>{syn.example}</span>" if syn.example else ""
                    self._line(f"• <b>{syn.synonym}</b>{extra}{ex}")
            else:
                self._line("—", muted=True)

            self._section("搭配")
            if e.collocations:
                for col in e.collocations:
                    m = f" （{col.meaning_cn}）" if col.meaning_cn else ""
                    ex = f"<br><span style='color:#9ca3af'>{col.example}</span>" if col.example else ""
                    self._line(f"• <b>{col.phrase}</b>{m}{ex}")
            else:
                self._line("—", muted=True)

            self._section("例句")
            if e.examples:
                for ex in e.examples:
                    tr = f"<br><span style='color:#6b7280'>{ex.translation_cn}</span>" if ex.translation_cn else ""
                    ctx = f" <span style='color:#9ca3af'>[{ex.ielts_context}]</span>" if ex.ielts_context else ""
                    self._line(f"• {ex.sentence}{ctx}{tr}")
            else:
                self._line("—", muted=True)

            self._section("母句")
            if e.source_links:
                for link in e.source_links:
                    ss = link.source_sentence
                    if ss:
                        tr = f"<br><span style='color:#6b7280'>{ss.translation_cn}</span>" if ss.translation_cn else ""
                        self._line(f"• {ss.sentence}{tr}")
            else:
                self._line("—", muted=True)

            self._section("记忆提示")
            self._line(e.memory_tip or "—", muted=not e.memory_tip)

            self._section("复习状态")
            st = e.review_state
            if st:
                self._line(
                    f"掌握度：{'★' * st.mastery_level or '—'}　·　"
                    f"复习次数：{st.repetitions}　·　遗忘次数：{st.lapses}"
                )
                self._line(
                    f"间隔：{st.interval_days} 天　·　难度因子：{st.ease_factor:.2f}", muted=True
                )
                self._line(
                    f"下次复习：{format_date(st.due_date)}（{humanize_due(st.due_date)}）　·　"
                    f"上次复习：{format_datetime(st.last_reviewed_at)}", muted=True
                )
            else:
                self._line("尚未安排复习。", muted=True)

    # -- edit mode ----------------------------------------------------------

    def toggle_edit(self) -> None:
        if self._editing:
            self._save_edits()
        else:
            self._enter_edit()

    def _enter_edit(self) -> None:
        self._editing = True
        self.edit_btn.setText("保存")
        self._clear_body()
        snap = self._snapshot
        self.f_text = QLineEdit(snap["text"])
        self.f_phonetic = QLineEdit(snap["phonetic"])
        self.f_pos = QLineEdit(snap["pos"])
        self.f_meaning_cn = QLineEdit(snap["meaning_cn"])
        self.f_meaning_en = QLineEdit(snap["meaning_en"])
        self.f_topic = QLineEdit(snap["topic"])
        self.f_diff = QComboBox()
        for d in DIFFICULTIES:
            self.f_diff.addItem(DIFFICULTY_LABELS[d], d)
        idx = self.f_diff.findData(snap["difficulty"])
        if idx >= 0:
            self.f_diff.setCurrentIndex(idx)
        self.f_memory = QPlainTextEdit(snap["memory_tip"])
        self.f_memory.setFixedHeight(70)

        for label, w in [
            ("单词/短语", self.f_text), ("音标", self.f_phonetic), ("词性", self.f_pos),
            ("中文释义", self.f_meaning_cn), ("英文释义", self.f_meaning_en),
            ("主题", self.f_topic), ("难度", self.f_diff), ("记忆提示", self.f_memory),
        ]:
            lbl = QLabel(label)
            lbl.setObjectName("Muted")
            self.body_layout.addWidget(lbl)
            self.body_layout.addWidget(w)
        note = QLabel("提示：同义词、搭配、例句可在确认入库页编辑；此处编辑基础字段。")
        note.setObjectName("Muted")
        note.setWordWrap(True)
        self.body_layout.addWidget(note)
        self.body_layout.addStretch()

    def _save_edits(self) -> None:
        text = self.f_text.text().strip()
        if not text:
            QMessageBox.warning(self, "提示", "词条不能为空。")
            return
        try:
            with session_scope() as s:
                crud.update_entry_fields(
                    s, self.entry_id,
                    text=text,
                    phonetic=self.f_phonetic.text().strip(),
                    part_of_speech=self.f_pos.text().strip(),
                    meaning_cn=self.f_meaning_cn.text().strip(),
                    meaning_en=self.f_meaning_en.text().strip(),
                    topic=self.f_topic.text().strip(),
                    difficulty=self.f_diff.currentData(),
                    memory_tip=self.f_memory.toPlainText().strip(),
                )
                s.commit()
        except Exception as exc:
            QMessageBox.critical(self, "保存失败", f"写入数据库失败：{exc}")
            return
        self._load()

    def delete_entry(self) -> None:
        if QMessageBox.question(
            self, "确认删除", "确定删除该词条？此操作不可恢复。"
        ) != QMessageBox.Yes:
            return
        with session_scope() as s:
            crud.delete_entry(s, self.entry_id)
            s.commit()
        self.accept()
