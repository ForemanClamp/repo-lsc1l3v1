"""Reusable Qt widgets shared across pages."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)


class Card(QFrame):
    """A simple white rounded card container."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("Card")
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(16, 16, 16, 16)
        self._layout.setSpacing(8)

    def layout(self) -> QVBoxLayout:  # type: ignore[override]
        return self._layout

    def add(self, widget: QWidget) -> None:
        self._layout.addWidget(widget)


class StatCard(QFrame):
    """A small dashboard statistic card with a value + label."""

    def __init__(self, label: str, value: str = "0", parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("StatCard")
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(2)
        self.value_label = QLabel(value)
        self.value_label.setObjectName("StatValue")
        self.text_label = QLabel(label)
        self.text_label.setObjectName("StatLabel")
        lay.addWidget(self.value_label)
        lay.addWidget(self.text_label)

    def set_value(self, value: str | int) -> None:
        self.value_label.setText(str(value))


class PageHeader(QWidget):
    """A page title + optional subtitle."""

    def __init__(self, title: str, subtitle: str = "", parent: QWidget | None = None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 8)
        lay.setSpacing(2)
        t = QLabel(title)
        t.setObjectName("PageTitle")
        lay.addWidget(t)
        if subtitle:
            s = QLabel(subtitle)
            s.setObjectName("PageSubtitle")
            s.setWordWrap(True)
            lay.addWidget(s)


class Badge(QLabel):
    def __init__(self, text: str, highlight: bool = False, parent: QWidget | None = None):
        super().__init__(text, parent)
        self.setObjectName("HighlightBadge" if highlight else "Badge")
        self.setAlignment(Qt.AlignCenter)
        self.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Maximum)


def primary_button(text: str, on_click: Callable | None = None) -> QPushButton:
    btn = QPushButton(text)
    btn.setObjectName("Primary")
    btn.setCursor(Qt.PointingHandCursor)
    if on_click:
        btn.clicked.connect(on_click)
    return btn


def danger_button(text: str, on_click: Callable | None = None) -> QPushButton:
    btn = QPushButton(text)
    btn.setObjectName("Danger")
    btn.setCursor(Qt.PointingHandCursor)
    if on_click:
        btn.clicked.connect(on_click)
    return btn


def button(text: str, on_click: Callable | None = None) -> QPushButton:
    btn = QPushButton(text)
    btn.setCursor(Qt.PointingHandCursor)
    if on_click:
        btn.clicked.connect(on_click)
    return btn


def hline() -> QFrame:
    line = QFrame()
    line.setFrameShape(QFrame.HLine)
    line.setStyleSheet("color: #e2e8f0;")
    return line


class FlowRow(QWidget):
    """A horizontal row that holds small widgets (e.g. badges)."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._lay = QHBoxLayout(self)
        self._lay.setContentsMargins(0, 0, 0, 0)
        self._lay.setSpacing(6)
        self._lay.addStretch()

    def add(self, widget: QWidget) -> None:
        self._lay.insertWidget(self._lay.count() - 1, widget)
