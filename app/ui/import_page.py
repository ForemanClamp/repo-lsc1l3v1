"""Import page: four ways to add material (manual / sentence / article / image)."""

from __future__ import annotations

from PySide6.QtCore import QObject, Qt, QThread, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QVBoxLayout,
    QWidget,
)

from .. import crud, image_service
from ..ai_service import AIServiceError, build_service_from_settings
from ..database import session_scope
from ..image_service import ImageServiceError
from ..schemas import AIResult, ItemSchema
from .components import Card, PageHeader, button, primary_button

# input type combo: (label, value)
INPUT_TYPES = [
    ("自动识别", "auto"),
    ("图片词表", "image"),
    ("句子拆解", "sentence"),
    ("普通文章", "article"),
    ("手动词条", "manual"),
]


class AIWorker(QObject):
    """Runs an AI analysis off the GUI thread."""

    finished = Signal(object)  # AIResult
    failed = Signal(str)

    def __init__(self, mode: str, text: str = "", image_path: str = ""):
        super().__init__()
        self.mode = mode
        self.text = text
        self.image_path = image_path

    def run(self) -> None:
        try:
            with session_scope() as s:
                service = build_service_from_settings(s)
            if self.mode == "image":
                result = service.analyze_image(self.image_path, self.text)
            else:
                input_type = self.mode if self.mode in ("sentence", "article") else "auto"
                result = service.analyze_text(self.text, input_type)
            self.finished.emit(result)
        except AIServiceError as exc:
            self.failed.emit(str(exc))
        except Exception as exc:  # pragma: no cover - defensive
            self.failed.emit(f"未知错误：{exc}")


class ImportPage(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.image_path: str = ""
        self.stored_image_path: str = ""
        self._thread: QThread | None = None
        self._worker: AIWorker | None = None
        self._build()

    def _build(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 24, 24, 24)
        outer.setSpacing(16)
        outer.addWidget(PageHeader(
            "Import 导入整理",
            "粘贴句子拆解、文章，或上传图片，由 AI 整理成结构化词条；也可手动添加。",
        ))

        body = QHBoxLayout()
        body.setSpacing(16)

        # Left: text + type
        left = Card()
        type_row = QHBoxLayout()
        type_row.addWidget(QLabel("资料类型："))
        self.type_combo = QComboBox()
        for label, value in INPUT_TYPES:
            self.type_combo.addItem(label, value)
        self.type_combo.currentIndexChanged.connect(self._on_type_changed)
        type_row.addWidget(self.type_combo)
        type_row.addStretch()
        type_wrap = QWidget()
        type_wrap.setLayout(type_row)
        left.add(type_wrap)

        self.text_edit = QPlainTextEdit()
        self.text_edit.setPlaceholderText(
            "在此粘贴英文原句+中文翻译+编号词条，或粘贴普通英文文章……"
        )
        self.text_edit.setMinimumHeight(260)
        left.add(self.text_edit)

        # Manual entry fields (hidden unless manual)
        self.manual_widget = self._build_manual_fields()
        self.manual_widget.setVisible(False)
        left.add(self.manual_widget)

        btn_row = QHBoxLayout()
        self.ai_btn = primary_button("AI 整理", self.run_ai)
        self.save_btn = button("本地保存（手动词条）", self.save_manual)
        self.save_btn.setVisible(False)
        self.clear_btn = button("清空", self.clear_inputs)
        btn_row.addWidget(self.ai_btn)
        btn_row.addWidget(self.save_btn)
        btn_row.addWidget(self.clear_btn)
        btn_row.addStretch()
        btn_wrap = QWidget()
        btn_wrap.setLayout(btn_row)
        left.add(btn_wrap)

        self.status_label = QLabel("")
        self.status_label.setObjectName("Muted")
        self.status_label.setWordWrap(True)
        left.add(self.status_label)

        # Right: image upload + preview
        right = Card()
        img_title = QLabel("图片上传")
        img_title.setObjectName("SectionTitle")
        right.add(img_title)
        self.upload_btn = button("选择图片…", self.choose_image)
        right.add(self.upload_btn)
        self.preview = QLabel("未选择图片")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(280, 280)
        self.preview.setStyleSheet(
            "border:1px dashed #cbd5e1; border-radius:10px; color:#9ca3af;"
        )
        right.add(self.preview)
        hint = QLabel("提示：黄色高亮词会被优先识别为核心词条。")
        hint.setObjectName("Muted")
        hint.setWordWrap(True)
        right.add(hint)
        right.layout().addStretch()

        body.addWidget(left, 3)
        body.addWidget(right, 2)
        outer.addLayout(body, 1)

    def _build_manual_fields(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 8, 0, 8)
        lay.setSpacing(6)
        self.m_text = QLineEdit()
        self.m_text.setPlaceholderText("单词 / 短语 *")
        self.m_phonetic = QLineEdit()
        self.m_phonetic.setPlaceholderText("音标，例如 /ˈɒptɪmɪzəm/")
        self.m_pos = QLineEdit()
        self.m_pos.setPlaceholderText("词性，例如 noun")
        self.m_meaning = QLineEdit()
        self.m_meaning.setPlaceholderText("中文释义 *")
        self.m_topic = QLineEdit()
        self.m_topic.setPlaceholderText("主题，例如 Education")
        for widget in (self.m_text, self.m_phonetic, self.m_pos, self.m_meaning, self.m_topic):
            lay.addWidget(widget)
        return w

    # -- type switching -----------------------------------------------------

    def _on_type_changed(self) -> None:
        value = self.type_combo.currentData()
        is_manual = value == "manual"
        self.manual_widget.setVisible(is_manual)
        self.save_btn.setVisible(is_manual)
        self.ai_btn.setVisible(not is_manual)
        self.text_edit.setVisible(not is_manual)

    # -- image --------------------------------------------------------------

    def choose_image(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "选择图片", "",
            "图片文件 (*.png *.jpg *.jpeg *.bmp *.webp *.gif *.tiff)",
        )
        if not path:
            return
        try:
            image_service.validate_image(path)
        except ImageServiceError as exc:
            QMessageBox.warning(self, "图片错误", str(exc))
            return
        self.image_path = path
        pix = QPixmap(path)
        if not pix.isNull():
            self.preview.setPixmap(
                pix.scaled(280, 280, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            )
        # Auto-switch to image mode for convenience.
        idx = self.type_combo.findData("image")
        if idx >= 0:
            self.type_combo.setCurrentIndex(idx)

    # -- manual save --------------------------------------------------------

    def save_manual(self) -> None:
        text = self.m_text.text().strip()
        meaning = self.m_meaning.text().strip()
        if not text:
            QMessageBox.warning(self, "提示", "请填写单词 / 短语。")
            return
        if not meaning:
            QMessageBox.warning(self, "提示", "请填写中文释义。")
            return
        topic = self.m_topic.text().strip()
        item = ItemSchema(
            text=text,
            phonetic=self.m_phonetic.text().strip(),
            part_of_speech=self.m_pos.text().strip(),
            meaning_cn=meaning,
            topics=[topic] if topic else [],
        )
        try:
            with session_scope() as s:
                existing = crud.find_entry_by_text(s, text)
                if existing is not None:
                    QMessageBox.information(
                        self, "已存在", f"词条 “{text}” 已存在，请到词库中编辑或使用 AI 合并。"
                    )
                    return
                entry = crud.create_entry_from_item(s, item, source_type="manual")
                s.commit()
                new_id = entry.id
        except Exception as exc:
            QMessageBox.critical(self, "保存失败", f"写入数据库失败：{exc}")
            return
        self.status_label.setText(f"已保存词条 “{text}”（#{new_id}）。")
        self.clear_inputs()
        self.main_window.refresh_all()

    # -- AI -----------------------------------------------------------------

    def run_ai(self) -> None:
        mode = self.type_combo.currentData()
        text = self.text_edit.toPlainText().strip()
        if mode == "image":
            if not self.image_path:
                QMessageBox.warning(self, "提示", "请先选择一张图片。")
                return
        else:
            if not text:
                QMessageBox.warning(self, "提示", "请输入要整理的文本。")
                return

        # Persist image to uploads before sending.
        stored = ""
        source_type = "text"
        if mode == "image":
            try:
                stored = str(image_service.save_upload(self.image_path))
            except ImageServiceError as exc:
                QMessageBox.warning(self, "图片错误", str(exc))
                return
            source_type = "image"
        elif mode == "article":
            source_type = "article"

        self._set_loading(True, "AI 正在分析，请稍候……")
        self._thread = QThread()
        self._worker = AIWorker(mode=mode, text=text, image_path=stored or self.image_path)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._pending_source_type = source_type
        self._pending_raw_text = text
        self._pending_image = stored
        self._worker.finished.connect(self._on_ai_finished)
        self._worker.failed.connect(self._on_ai_failed)
        self._thread.start()

    def _on_ai_finished(self, result: AIResult) -> None:
        self._teardown_thread()
        self._set_loading(False, "")
        if not result.items:
            QMessageBox.information(self, "未提取到词条", "AI 没有从该资料中提取到词条，请尝试其他资料或类型。")
            return
        self.main_window.open_import_review(
            result,
            source_type=self._pending_source_type,
            raw_text=self._pending_raw_text,
            image_path=self._pending_image,
        )

    def _on_ai_failed(self, message: str) -> None:
        self._teardown_thread()
        self._set_loading(False, "")
        QMessageBox.critical(self, "AI 整理失败", message)

    def _teardown_thread(self) -> None:
        if self._thread is not None:
            self._thread.quit()
            self._thread.wait()
            self._thread = None
            self._worker = None

    def _set_loading(self, loading: bool, message: str) -> None:
        self.ai_btn.setEnabled(not loading)
        self.upload_btn.setEnabled(not loading)
        self.ai_btn.setText("分析中…" if loading else "AI 整理")
        self.status_label.setText(message)

    def clear_inputs(self) -> None:
        self.text_edit.clear()
        for w in (self.m_text, self.m_phonetic, self.m_pos, self.m_meaning, self.m_topic):
            w.clear()
        self.image_path = ""
        self.preview.setPixmap(QPixmap())
        self.preview.setText("未选择图片")
