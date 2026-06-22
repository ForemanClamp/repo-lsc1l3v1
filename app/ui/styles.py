"""Application-wide QSS stylesheet and palette constants.

A clean, light, study-app aesthetic. A dark theme palette is reserved for the
future but the app ships with the light theme enabled.
"""

from __future__ import annotations

# Light theme palette
PRIMARY = "#2f6fed"
PRIMARY_DARK = "#1f57c9"
BG = "#f5f7fb"
SURFACE = "#ffffff"
BORDER = "#e2e8f0"
TEXT = "#1f2933"
TEXT_MUTED = "#6b7280"
SUCCESS = "#16a34a"
WARNING = "#d97706"
DANGER = "#dc2626"
HIGHLIGHT = "#fde68a"

SIDEBAR_BG = "#1e293b"
SIDEBAR_TEXT = "#cbd5e1"
SIDEBAR_ACTIVE = "#2f6fed"


def light_qss() -> str:
    return f"""
    QWidget {{
        font-family: "Segoe UI", "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", sans-serif;
        font-size: 14px;
        color: {TEXT};
    }}
    QMainWindow, #ContentArea {{
        background-color: {BG};
    }}

    /* Sidebar */
    #Sidebar {{
        background-color: {SIDEBAR_BG};
        border: none;
    }}
    #SidebarTitle {{
        color: #ffffff;
        font-size: 16px;
        font-weight: 700;
        padding: 18px 16px 6px 16px;
    }}
    #SidebarSubtitle {{
        color: {SIDEBAR_TEXT};
        font-size: 12px;
        padding: 0 16px 16px 16px;
    }}
    QPushButton#NavButton {{
        color: {SIDEBAR_TEXT};
        background: transparent;
        border: none;
        text-align: left;
        padding: 12px 18px;
        font-size: 14px;
        border-radius: 8px;
        margin: 2px 10px;
    }}
    QPushButton#NavButton:hover {{
        background-color: rgba(255,255,255,0.08);
        color: #ffffff;
    }}
    QPushButton#NavButton:checked {{
        background-color: {SIDEBAR_ACTIVE};
        color: #ffffff;
        font-weight: 600;
    }}

    /* Cards */
    #Card, QFrame#Card {{
        background-color: {SURFACE};
        border: 1px solid {BORDER};
        border-radius: 12px;
    }}
    #StatCard {{
        background-color: {SURFACE};
        border: 1px solid {BORDER};
        border-radius: 12px;
    }}
    #StatValue {{
        font-size: 28px;
        font-weight: 700;
        color: {PRIMARY};
    }}
    #StatLabel {{
        color: {TEXT_MUTED};
        font-size: 13px;
    }}
    #PageTitle {{
        font-size: 22px;
        font-weight: 700;
        padding: 4px 0;
    }}
    #PageSubtitle {{
        color: {TEXT_MUTED};
        font-size: 13px;
    }}
    #SectionTitle {{
        font-size: 15px;
        font-weight: 600;
        color: {TEXT};
    }}
    #Muted {{
        color: {TEXT_MUTED};
    }}
    #Badge {{
        background-color: #eef2ff;
        color: {PRIMARY_DARK};
        border-radius: 8px;
        padding: 2px 8px;
        font-size: 12px;
    }}
    #HighlightBadge {{
        background-color: {HIGHLIGHT};
        color: #92400e;
        border-radius: 8px;
        padding: 2px 8px;
        font-size: 12px;
    }}

    /* Inputs */
    QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QSpinBox {{
        background-color: {SURFACE};
        border: 1px solid {BORDER};
        border-radius: 8px;
        padding: 7px 10px;
        selection-background-color: {PRIMARY};
    }}
    QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus {{
        border: 1px solid {PRIMARY};
    }}
    QComboBox::drop-down {{ border: none; width: 22px; }}

    /* Buttons */
    QPushButton {{
        background-color: {SURFACE};
        border: 1px solid {BORDER};
        border-radius: 8px;
        padding: 8px 16px;
    }}
    QPushButton:hover {{ border-color: {PRIMARY}; }}
    QPushButton#Primary {{
        background-color: {PRIMARY};
        color: #ffffff;
        border: none;
        font-weight: 600;
    }}
    QPushButton#Primary:hover {{ background-color: {PRIMARY_DARK}; }}
    QPushButton#Primary:disabled {{ background-color: #9db8f0; }}
    QPushButton#Danger {{ color: {DANGER}; border-color: #f3c4c4; }}
    QPushButton#Danger:hover {{ background-color: #fef2f2; }}

    /* Tables / lists */
    QTableWidget, QListWidget, QScrollArea {{
        background-color: {SURFACE};
        border: 1px solid {BORDER};
        border-radius: 10px;
    }}
    QHeaderView::section {{
        background-color: #f1f5f9;
        padding: 8px;
        border: none;
        border-bottom: 1px solid {BORDER};
        font-weight: 600;
    }}
    QTableWidget::item {{ padding: 4px; }}

    /* Scrollbars */
    QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
    QScrollBar::handle:vertical {{ background: #cbd5e1; border-radius: 5px; min-height: 30px; }}
    QScrollBar::handle:vertical:hover {{ background: #94a3b8; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}

    QTabWidget::pane {{ border: 1px solid {BORDER}; border-radius: 10px; }}
    QTabBar::tab {{
        background: transparent; padding: 8px 16px; border-radius: 8px; margin: 2px;
    }}
    QTabBar::tab:selected {{ background: {PRIMARY}; color: #ffffff; }}
    """
