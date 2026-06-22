"""Daily Review page: five review modes driven by the SM-2 scheduler."""

from __future__ import annotations

import random

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QVBoxLayout,
    QWidget,
)

from .. import review_service
from ..database import session_scope
from ..review_service import (
    MODE_CLOZE,
    MODE_CN_TO_EN,
    MODE_COLLOCATION,
    MODE_EN_TO_CN,
    MODE_LABELS,
    MODE_SYNONYM,
)
from .components import Card, PageHeader, button, primary_button

SCORE_LABELS = [
    (0, "完全不会"),
    (1, "模糊"),
    (2, "基本记得"),
    (3, "熟练掌握"),
]


class ReviewPage(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self._queue: list[dict] = []
        self._index = 0
        self._answer_shown = False
        self._current_mode = MODE_EN_TO_CN
        self._current_answer = ""
        self._reviewed = 0
        self._build()

    def _build(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 24, 24, 24)
        outer.setSpacing(12)
        outer.addWidget(PageHeader("Daily Review 今日复习", "基于简化版 SM-2 间隔复习算法。"))

        top = QHBoxLayout()
        self.progress = QProgressBar()
        self.progress.setTextVisible(True)
        top.addWidget(self.progress, 1)
        self.start_btn = primary_button("开始 / 重新加载", self.start)
        top.addWidget(self.start_btn)
        outer.addLayout(top)

        self.card = Card()
        self.mode_label = QLabel("")
        self.mode_label.setObjectName("Muted")
        self.card.add(self.mode_label)

        self.question_label = QLabel("点击“开始”加载今日复习。")
        self.question_label.setWordWrap(True)
        self.question_label.setAlignment(Qt.AlignCenter)
        self.question_label.setStyleSheet("font-size:22px; padding:30px 10px;")
        self.card.add(self.question_label)

        self.answer_label = QLabel("")
        self.answer_label.setWordWrap(True)
        self.answer_label.setAlignment(Qt.AlignCenter)
        self.answer_label.setTextFormat(Qt.RichText)
        self.answer_label.setStyleSheet("font-size:18px; color:#16a34a; padding:10px;")
        self.answer_label.setVisible(False)
        self.card.add(self.answer_label)
        self.card.layout().addStretch()
        outer.addWidget(self.card, 1)

        # Controls
        self.show_btn = primary_button("显示答案", self.show_answer)
        controls = QHBoxLayout()
        controls.addWidget(self.show_btn)
        outer.addLayout(controls)

        self.score_row = QHBoxLayout()
        self.score_buttons = []
        for score, label in SCORE_LABELS:
            btn = button(f"{score} · {label}", lambda _=False, sc=score: self.grade(sc))
            btn.setEnabled(False)
            self.score_buttons.append(btn)
            self.score_row.addWidget(btn)
        outer.addLayout(self.score_row)

        self.status_label = QLabel("")
        self.status_label.setObjectName("Muted")
        self.status_label.setAlignment(Qt.AlignCenter)
        outer.addWidget(self.status_label)

    # -- queue loading ------------------------------------------------------

    def start(self) -> None:
        self._reviewed = 0
        with session_scope() as s:
            entries = review_service.due_entries(s)
            self._queue = [self._entry_to_payload(e) for e in entries]
        self._index = 0
        if not self._queue:
            self.progress.setMaximum(1)
            self.progress.setValue(0)
            self.question_label.setText("🎉 今日复习已全部完成！")
            self.answer_label.setVisible(False)
            self._set_controls(enabled=False)
            self.status_label.setText("复习列表为空。去 Import 添加更多词条，或明天再来。")
            return
        self.progress.setMaximum(len(self._queue))
        self.progress.setValue(0)
        self._show_current()

    def _entry_to_payload(self, entry) -> dict:
        return {
            "id": entry.id,
            "text": entry.text,
            "phonetic": entry.phonetic,
            "pos": entry.part_of_speech,
            "meaning_cn": entry.meaning_cn,
            "meaning_en": entry.meaning_en,
            "synonyms": [s.synonym for s in entry.synonyms if s.synonym],
            "collocations": [(c.phrase, c.meaning_cn) for c in entry.collocations if c.phrase],
            "examples": [(e.sentence, e.translation_cn) for e in entry.examples if e.sentence],
            "modes": review_service.choose_modes_for_entry(entry),
        }

    # -- rendering ----------------------------------------------------------

    def _show_current(self) -> None:
        self._answer_shown = False
        self.answer_label.setVisible(False)
        self._set_controls(enabled=False)
        self.show_btn.setEnabled(True)

        payload = self._queue[self._index]
        self.progress.setValue(self._index)
        self.progress.setFormat(f"{self._index}/{len(self._queue)}  已复习 {self._reviewed}")

        mode = random.choice(payload["modes"])
        self._current_mode = mode
        self.mode_label.setText(f"模式：{MODE_LABELS.get(mode, mode)}")

        question, answer = self._build_qa(payload, mode)
        self.question_label.setText(question)
        self._current_answer = answer

    def _build_qa(self, p: dict, mode: str) -> tuple[str, str]:
        if mode == MODE_EN_TO_CN:
            return p["text"], f"{p['phonetic']} {p['pos']}<br><b>{p['meaning_cn']}</b>"
        if mode == MODE_CN_TO_EN:
            return p["meaning_cn"] or p["meaning_en"] or "(无释义)", f"<b>{p['text']}</b> {p['phonetic']}"
        if mode == MODE_CLOZE and p["examples"]:
            sentence, translation = p["examples"][0]
            blanked = self._blank_word(sentence, p["text"])
            return f"{blanked}<br><span style='font-size:14px;color:#6b7280'>{translation}</span>", \
                   f"<b>{p['text']}</b>"
        if mode == MODE_SYNONYM and p["synonyms"]:
            return f"{p['text']}<br><span style='font-size:14px;color:#6b7280'>回忆同义替换</span>", \
                   ", ".join(p["synonyms"])
        if mode == MODE_COLLOCATION and p["collocations"]:
            phrase, meaning = p["collocations"][0]
            blanked = self._blank_word(phrase, p["text"])
            return f"{blanked}<br><span style='font-size:14px;color:#6b7280'>{meaning}</span>", \
                   f"<b>{phrase}</b>"
        # Fallback to en->cn
        return p["text"], f"{p['phonetic']} {p['pos']}<br><b>{p['meaning_cn']}</b>"

    @staticmethod
    def _blank_word(text: str, word: str) -> str:
        import re

        if not word:
            return text
        pattern = re.compile(re.escape(word), re.IGNORECASE)
        if pattern.search(text):
            return pattern.sub("______", text, count=1)
        # blank the root if exact word not present (e.g. conjugated form)
        root = word[: max(3, len(word) - 2)]
        pattern2 = re.compile(re.escape(root) + r"\w*", re.IGNORECASE)
        return pattern2.sub("______", text, count=1) if root else text

    def show_answer(self) -> None:
        if not self._queue:
            return
        self._answer_shown = True
        self.answer_label.setText(self._current_answer)
        self.answer_label.setVisible(True)
        self.show_btn.setEnabled(False)
        self._set_controls(enabled=True)

    def grade(self, score: int) -> None:
        if not self._queue or not self._answer_shown:
            return
        payload = self._queue[self._index]
        try:
            with session_scope() as s:
                review_service.apply_review(s, payload["id"], score, self._current_mode)
                s.commit()
        except Exception as exc:
            self.status_label.setText(f"保存复习结果失败：{exc}")
            return
        self._reviewed += 1
        self._index += 1
        if self._index >= len(self._queue):
            self._finish()
        else:
            self._show_current()
        self.main_window.refresh_dashboard()

    def _finish(self) -> None:
        self.progress.setValue(len(self._queue))
        self.progress.setFormat(f"{len(self._queue)}/{len(self._queue)}  已复习 {self._reviewed}")
        self.question_label.setText("🎉 今日复习已全部完成！")
        self.answer_label.setVisible(False)
        self.mode_label.setText("")
        self._set_controls(enabled=False)
        self.show_btn.setEnabled(False)
        self.status_label.setText(f"本轮共复习 {self._reviewed} 个词条。")

    def _set_controls(self, enabled: bool) -> None:
        for btn in self.score_buttons:
            btn.setEnabled(enabled)
