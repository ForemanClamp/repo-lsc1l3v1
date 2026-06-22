"""Settings page: AI configuration, data directories, backup/restore, demo data."""

from __future__ import annotations

from PySide6.QtCore import QObject, QThread, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from .. import crud, database, seed_demo_data
from ..ai_service import AIServiceError, build_service_from_settings
from ..config import load_settings
from ..database import session_scope
from ..utils.file_utils import open_in_file_manager
from .components import Card, PageHeader, button, primary_button


class TestWorker(QObject):
    finished = Signal(str)
    failed = Signal(str)

    def run(self) -> None:
        try:
            with session_scope() as s:
                service = build_service_from_settings(s)
            msg = service.test_connection()
            self.finished.emit(msg)
        except AIServiceError as exc:
            self.failed.emit(str(exc))
        except Exception as exc:  # pragma: no cover
            self.failed.emit(f"未知错误：{exc}")


class SettingsPage(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self._thread = None
        self._worker = None
        self._build()
        self._load_values()

    def _build(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 24, 24, 24)
        outer.setSpacing(12)
        outer.addWidget(PageHeader("Settings 设置", "配置 AI 接口、查看数据目录、备份与恢复数据库。"))

        # AI config card
        ai_card = Card()
        ai_title = QLabel("AI 接口配置")
        ai_title.setObjectName("SectionTitle")
        ai_card.add(ai_title)

        self.api_key_edit = QLineEdit()
        self.api_key_edit.setEchoMode(QLineEdit.Password)
        self.api_key_edit.setPlaceholderText("sk-...（留空则停用 AI 功能）")
        ai_card.add(self._labeled("API Key", self.api_key_edit))

        self.base_url_edit = QLineEdit()
        self.base_url_edit.setPlaceholderText("留空使用官方；兼容服务示例：https://api.xxx.com/v1")
        ai_card.add(self._labeled("Base URL", self.base_url_edit))

        self.model_edit = QLineEdit()
        self.model_edit.setPlaceholderText("gpt-4.1-mini")
        ai_card.add(self._labeled("Model Name", self.model_edit))

        toggles = QHBoxLayout()
        self.vision_check = QCheckBox("启用 AI 图片识别")
        self.ocr_check = QCheckBox("启用本地 OCR fallback")
        toggles.addWidget(self.vision_check)
        toggles.addWidget(self.ocr_check)
        toggles.addStretch()
        tw = QWidget()
        tw.setLayout(toggles)
        ai_card.add(tw)

        btn_row = QHBoxLayout()
        btn_row.addWidget(primary_button("保存设置", self.save_settings))
        self.test_btn = button("测试 API 连接", self.test_connection)
        btn_row.addWidget(self.test_btn)
        btn_row.addStretch()
        bw = QWidget()
        bw.setLayout(btn_row)
        ai_card.add(bw)

        self.ai_status = QLabel("")
        self.ai_status.setObjectName("Muted")
        self.ai_status.setWordWrap(True)
        ai_card.add(self.ai_status)

        store_note = QLabel(
            "提示：API Key 保存在本地 SQLite 数据库（AppSetting 表）中，"
            "仅存于本机，不会上传。也可在项目根目录的 .env 中配置。"
        )
        store_note.setObjectName("Muted")
        store_note.setWordWrap(True)
        ai_card.add(store_note)
        outer.addWidget(ai_card)

        # Data card
        data_card = Card()
        data_title = QLabel("数据与目录")
        data_title.setObjectName("SectionTitle")
        data_card.add(data_title)
        self.db_path_label = QLabel("")
        self.db_path_label.setObjectName("Muted")
        self.db_path_label.setWordWrap(True)
        self.db_path_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        data_card.add(self.db_path_label)

        dir_row = QHBoxLayout()
        dir_row.addWidget(button("打开数据目录", self._open_data_dir))
        dir_row.addWidget(button("打开导出目录", self._open_export_dir))
        dir_row.addWidget(button("备份数据库", self.backup_db))
        dir_row.addWidget(button("恢复数据库", self.restore_db))
        dir_row.addStretch()
        dw = QWidget()
        dw.setLayout(dir_row)
        data_card.add(dw)
        outer.addWidget(data_card)

        # Demo card
        demo_card = Card()
        demo_title = QLabel("示例数据")
        demo_title.setObjectName("SectionTitle")
        demo_card.add(demo_title)
        demo_row = QHBoxLayout()
        demo_row.addWidget(button("插入示例数据", self.insert_demo))
        from .components import danger_button
        demo_row.addWidget(danger_button("清空示例数据", self.clear_demo))
        demo_row.addStretch()
        dmw = QWidget()
        dmw.setLayout(demo_row)
        demo_card.add(dmw)
        outer.addWidget(demo_card)
        outer.addStretch()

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

    # -- load / save --------------------------------------------------------

    def _load_values(self) -> None:
        settings = load_settings()
        with session_scope() as s:
            api_key = crud.get_setting(s, "openai_api_key", settings.openai_api_key)
            base_url = crud.get_setting(s, "openai_base_url", settings.openai_base_url)
            model = crud.get_setting(s, "openai_model", settings.openai_model)
            vision = crud.get_setting(s, "enable_vision", "1") != "0"
            ocr = crud.get_setting(s, "enable_ocr_fallback", "0") == "1"
        self.api_key_edit.setText(api_key)
        self.base_url_edit.setText(base_url)
        self.model_edit.setText(model or "gpt-4.1-mini")
        self.vision_check.setChecked(vision)
        self.ocr_check.setChecked(ocr)
        self.db_path_label.setText(self._paths_text(settings))

    @staticmethod
    def _paths_text(settings) -> str:
        return (
            f"数据库：{settings.db_path}\n"
            f"数据目录：{settings.data_dir}\n"
            f"上传目录：{settings.upload_dir}\n"
            f"导出目录：{settings.export_dir}\n"
            f"日志目录：{settings.logs_dir}"
        )

    def save_settings(self) -> None:
        try:
            with session_scope() as s:
                crud.set_setting(s, "openai_api_key", self.api_key_edit.text().strip())
                crud.set_setting(s, "openai_base_url", self.base_url_edit.text().strip())
                crud.set_setting(s, "openai_model", self.model_edit.text().strip() or "gpt-4.1-mini")
                crud.set_setting(s, "enable_vision", "1" if self.vision_check.isChecked() else "0")
                crud.set_setting(s, "enable_ocr_fallback", "1" if self.ocr_check.isChecked() else "0")
                s.commit()
        except Exception as exc:
            QMessageBox.critical(self, "保存失败", f"写入设置失败：{exc}")
            return
        self.ai_status.setText("设置已保存。")
        QMessageBox.information(self, "已保存", "设置已保存到本地数据库。")

    # -- test connection ----------------------------------------------------

    def test_connection(self) -> None:
        self.save_settings_quiet()
        self.test_btn.setEnabled(False)
        self.ai_status.setText("正在测试连接……")
        self._thread = QThread()
        self._worker = TestWorker()
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.finished.connect(self._on_test_done)
        self._worker.failed.connect(self._on_test_failed)
        self._thread.start()

    def save_settings_quiet(self) -> None:
        with session_scope() as s:
            crud.set_setting(s, "openai_api_key", self.api_key_edit.text().strip())
            crud.set_setting(s, "openai_base_url", self.base_url_edit.text().strip())
            crud.set_setting(s, "openai_model", self.model_edit.text().strip() or "gpt-4.1-mini")
            crud.set_setting(s, "enable_vision", "1" if self.vision_check.isChecked() else "0")
            crud.set_setting(s, "enable_ocr_fallback", "1" if self.ocr_check.isChecked() else "0")
            s.commit()

    def _on_test_done(self, msg: str) -> None:
        self._teardown()
        self.test_btn.setEnabled(True)
        self.ai_status.setText(msg)
        QMessageBox.information(self, "连接成功", msg)

    def _on_test_failed(self, msg: str) -> None:
        self._teardown()
        self.test_btn.setEnabled(True)
        self.ai_status.setText(msg)
        QMessageBox.warning(self, "连接失败", msg)

    def _teardown(self) -> None:
        if self._thread is not None:
            self._thread.quit()
            self._thread.wait()
            self._thread = None
            self._worker = None

    # -- directories / backup ----------------------------------------------

    def _open_data_dir(self) -> None:
        open_in_file_manager(load_settings().data_dir)

    def _open_export_dir(self) -> None:
        open_in_file_manager(load_settings().export_dir)

    def backup_db(self) -> None:
        settings = load_settings()
        path, _ = QFileDialog.getSaveFileName(
            self, "备份数据库", str(settings.data_dir / "ielts_vocab_backup.db"),
            "SQLite 数据库 (*.db)",
        )
        if not path:
            return
        try:
            dest = database.backup_database(path)
        except Exception as exc:
            QMessageBox.critical(self, "备份失败", str(exc))
            return
        QMessageBox.information(self, "备份完成", f"已备份到：\n{dest}")

    def restore_db(self) -> None:
        if QMessageBox.question(
            self, "确认恢复", "恢复将覆盖当前数据库，确定继续？建议先备份。"
        ) != QMessageBox.Yes:
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "选择备份文件", "", "SQLite 数据库 (*.db)"
        )
        if not path:
            return
        try:
            database.restore_database(path)
        except Exception as exc:
            QMessageBox.critical(self, "恢复失败", str(exc))
            return
        self.main_window.refresh_all()
        QMessageBox.information(self, "恢复完成", "数据库已恢复，界面已刷新。")

    def insert_demo(self) -> None:
        try:
            n = seed_demo_data.seed()
        except Exception as exc:
            QMessageBox.critical(self, "失败", f"插入示例数据失败：{exc}")
            return
        self.main_window.refresh_all()
        QMessageBox.information(self, "完成", f"已插入 {n} 条示例数据（已存在的会跳过）。")

    def clear_demo(self) -> None:
        if QMessageBox.question(
            self, "二次确认", "确定要清空所有示例（demo）数据吗？此操作不可恢复。"
        ) != QMessageBox.Yes:
            return
        if QMessageBox.question(
            self, "再次确认", "请再次确认：删除全部来源为“示例”的词条？"
        ) != QMessageBox.Yes:
            return
        try:
            n = seed_demo_data.clear_demo_data()
        except Exception as exc:
            QMessageBox.critical(self, "失败", f"清空示例数据失败：{exc}")
            return
        self.main_window.refresh_all()
        QMessageBox.information(self, "完成", f"已删除 {n} 条示例数据。")

    def showEvent(self, event):  # noqa: N802
        super().showEvent(event)
        self.db_path_label.setText(self._paths_text(load_settings()))
