"""NetSonar's central, dependency-free Qt theme definition.

The module deliberately keeps the historic ``C`` color lookup available while
also exposing the richer ``THEME`` dictionary used by the new components.  Qt
stylesheets are generated at runtime so tests, previews, and future themes can
override individual tokens without duplicating a large QSS string.

Palette: "Obsidian Graphite & Cobalt" -- layered dark slate-graphite surfaces
with a crisp cobalt accent, tuned for dense SOC tables, charts, and high-DPI
Windows desktop clarity.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from config import app_path


def _icon_url(filename: str) -> str:
    """Return a QSS-safe forward-slash path for a bundled SVG icon."""
    path = Path(app_path("assets", "icons", filename))
    return f'url("{path.as_posix()}")' if path.exists() else "none"


COLORS: dict[str, str] = {
    # Historic keys -- do not rename: older screens import these directly.
    "bg": "#090C10",
    "bg1": "#0F131A",
    "bg2": "#151B24",
    "bg3": "#1C2430",
    "border": "#232C3B",
    "border2": "#313E52",
    "accent": "#4F8CFF",
    "accent2": "#2552A3",
    "teal": "#2DD4BF",
    "danger": "#F85167",
    "warning": "#F5B749",
    "success": "#2ED47A",
    "purple": "#A78BFA",
    "text": "#F1F5FA",
    "text2": "#BAC6D6",
    "text3": "#94A3B8",
    "mono": "Cascadia Mono",
    # Additional semantic aliases for new code.
    "surface": "#0F131A",
    "surface_raised": "#1A222E",
    "surface_hover": "#1E2736",
    "surface_active": "#242F40",
    "accent_hover": "#6CA0FF",
    "accent_pressed": "#366DD9",
    "focus": "#93BAFF",
    "disabled_bg": "#12171F",
    "disabled_text": "#525E70",
    # Pre-blended tints.  Qt parses QSS alpha per platform, so every translucent
    # surface is emitted as a solid hex blended over the colour behind it.
    "tint_accent_bg": "#16233A",
    "tint_accent_border": "#274475",
    "tint_success_bg": "#122B24",
    "tint_success_border": "#1F5E45",
    "tint_warning_bg": "#2B2314",
    "tint_warning_border": "#614B21",
    "tint_danger_bg": "#2E161D",
    "tint_danger_border": "#692938",
    "tint_purple_bg": "#211A36",
    "tint_purple_border": "#4C3B80",
    "nav_active_bg": "#16243B",
    "nav_active_border": "#254170",
    "table_sel_bg": "#1D2D47",
    "table_hover_bg": "#1A222F",
    "btn_danger_bg": "#2B161D",
    "btn_danger_border": "#6E2C3B",
    "btn_danger_hover": "#3D1C26",
    "btn_success_bg": "#132B24",
    "btn_success_border": "#216147",
    "btn_success_hover": "#193C31",
    "input_hover_border": "#3D557A",
    "card_hover_border": "#31435E",
    "menu_hover_bg": "#1C2940",
    "primary_grad_a": "#336AE6",
    "primary_grad_b": "#4F8CFF",
    "primary_hover_a": "#427AF5",
    "primary_hover_b": "#6AA0FF",
    "primary_press_a": "#2855BF",
    "primary_press_b": "#3B74E6",
}

FONTS: dict[str, str] = {
    # These are all present on supported Windows versions. Qt selects the first
    # installed family in the list and safely falls back to its default font.
    "ui": "'Segoe UI Variable', 'Segoe UI', sans-serif",
    "display": "'Segoe UI Variable Display', 'Segoe UI', sans-serif",
    "mono": "'Cascadia Mono', 'Cascadia Code', 'Consolas', monospace",
}

THEME: dict[str, Any] = {
    **COLORS,
    "colors": COLORS,
    "fonts": FONTS,
    "radius": {"sm": 6, "md": 8, "lg": 12, "xl": 16},
    "spacing": {"xs": 4, "sm": 8, "md": 12, "lg": 16, "xl": 24},
    "motion": {"fast": 120, "normal": 160, "slow": 180},
}

# Backwards-compatible palette name used throughout app_gui.py.  It aliases the
# central theme (rather than copying it), so overrides stay consistent.
C = THEME


def _resolved_tokens(overrides: Mapping[str, Any] | None) -> tuple[dict[str, str], dict[str, str]]:
    """Return color and font tokens with optional shallow/nested overrides."""

    colors = dict(COLORS)
    fonts = dict(FONTS)
    if not overrides:
        return colors, fonts

    nested_colors = overrides.get("colors")
    if isinstance(nested_colors, Mapping):
        colors.update({key: str(value) for key, value in nested_colors.items() if key in colors})
    nested_fonts = overrides.get("fonts")
    if isinstance(nested_fonts, Mapping):
        fonts.update({key: str(value) for key, value in nested_fonts.items() if key in fonts})

    colors.update({key: str(value) for key, value in overrides.items() if key in colors})
    return colors, fonts


def build_stylesheet(overrides: Mapping[str, Any] | None = None) -> str:
    """Build the application QSS from theme tokens.

    ``overrides`` can contain historic flat color keys (for example
    ``{"accent": "#00AAFF"}``) or nested ``colors`` / ``fonts`` dictionaries.
    The resulting stylesheet uses only syntax supported by Qt 6.
    """

    c, f = _resolved_tokens(overrides)
    check_url = _icon_url("check.svg")
    return f"""
/* ---------- Application shell and typography ---------- */
QApplication, QMainWindow, QDialog {{
    background-color: {c['bg']};
    color: {c['text']};
    font-family: {f['ui']};
    font-size: 13px;
}}
QWidget {{
    color: {c['text']};
    font-family: {f['ui']};
    font-size: 13px;
}}
QWidget#appRoot, QWidget#pageRoot, QWidget#pageViewport {{
    background-color: {c['bg']};
    border: none;
}}
QWidget#transparentPane, QWidget#cardBody {{
    background-color: transparent;
    border: none;
}}
QFrame#topBar {{
    background-color: {c['bg1']};
    border: none;
    border-bottom: 1px solid {c['border']};
}}
QFrame#statusBar {{
    background-color: {c['bg1']};
    border: none;
    border-top: 1px solid {c['border']};
}}
QLabel {{ background-color: transparent; border: none; }}
QLabel#title, QLabel[role="pageTitle"] {{
    color: {c['text']};
    font-family: {f['display']};
    font-size: 21px;
    font-weight: 700;
}}
QLabel#subtitle, QLabel[role="pageSubtitle"] {{
    color: {c['text3']};
    font-size: 12px;
}}
QLabel[role="eyebrow"] {{
    color: {c['accent']};
    font-family: {f['mono']};
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1px;
}}
QLabel[role="sectionLabel"] {{
    color: {c['text3']};
    font-family: {f['mono']};
    font-size: 11px;
    font-weight: 700;
}}

/* ---------- Buttons ---------- */
QPushButton, QToolButton {{
    min-height: 30px;
    padding: 0 14px;
    background-color: {c['bg3']};
    color: {c['text2']};
    border: 1px solid {c['border2']};
    border-radius: 7px;
    font-weight: 600;
}}
QPushButton:hover, QToolButton:hover {{
    background-color: {c['surface_active']};
    color: {c['text']};
    border-color: {c['input_hover_border']};
}}
QPushButton:pressed, QToolButton:pressed {{
    background-color: {c['border']};
    color: {c['text']};
    border-color: {c['accent']};
}}
QPushButton:focus, QToolButton:focus {{
    border: 1px solid {c['focus']};
}}
QPushButton:disabled, QToolButton:disabled {{
    background-color: {c['disabled_bg']};
    color: {c['disabled_text']};
    border-color: {c['border']};
}}

QPushButton[variant="primary"], QPushButton#primary {{
    background: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:0,
        stop:0 {c['primary_grad_a']}, stop:1 {c['primary_grad_b']});
    color: #FFFFFF;
    border: 1px solid {c['accent']};
    font-weight: 700;
}}
QPushButton[variant="primary"]:hover, QPushButton#primary:hover {{
    background: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:0,
        stop:0 {c['primary_hover_a']}, stop:1 {c['primary_hover_b']});
    border-color: {c['focus']};
}}
QPushButton[variant="primary"]:pressed, QPushButton#primary:pressed {{
    background: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:0,
        stop:0 {c['primary_press_a']}, stop:1 {c['primary_press_b']});
}}
QPushButton[variant="primary"]:checked, QPushButton#primary:checked {{
    background-color: {c['accent_pressed']};
    border-color: {c['focus']};
}}

QPushButton[variant="secondary"] {{
    background-color: {c['bg3']};
    color: {c['text']};
    border: 1px solid {c['border2']};
}}
QPushButton[variant="secondary"]:hover {{
    background-color: {c['surface_active']};
    border-color: {c['input_hover_border']};
}}
QPushButton[variant="secondary"]:checked {{
    background-color: {c['nav_active_bg']};
    color: {c['accent']};
    border-color: {c['nav_active_border']};
}}

QPushButton[variant="ghost"], QPushButton#ghost {{
    background-color: transparent;
    color: {c['text2']};
    border: 1px solid transparent;
}}
QPushButton[variant="ghost"]:hover, QPushButton#ghost:hover {{
    background-color: {c['bg3']};
    color: {c['text']};
    border-color: {c['border']};
}}
QPushButton[variant="ghost"]:checked, QPushButton#ghost:checked {{
    background-color: {c['nav_active_bg']};
    color: {c['accent']};
    border-color: {c['nav_active_border']};
}}

QPushButton[variant="success"], QPushButton#success {{
    background-color: {c['btn_success_bg']};
    color: {c['success']};
    border-color: {c['btn_success_border']};
}}
QPushButton[variant="success"]:hover, QPushButton#success:hover {{
    background-color: {c['btn_success_hover']};
    border-color: {c['success']};
}}
QPushButton[variant="success"]:pressed, QPushButton[variant="success"]:checked,
QPushButton#success:pressed, QPushButton#success:checked {{
    background-color: {c['btn_success_border']};
}}

QPushButton[variant="danger"], QPushButton#danger {{
    background-color: {c['btn_danger_bg']};
    color: {c['danger']};
    border-color: {c['btn_danger_border']};
}}
QPushButton[variant="danger"]:hover, QPushButton#danger:hover {{
    background-color: {c['btn_danger_hover']};
    border-color: {c['danger']};
}}
QPushButton[variant="danger"]:pressed, QPushButton[variant="danger"]:checked,
QPushButton#danger:pressed, QPushButton#danger:checked {{
    background-color: {c['btn_danger_border']};
}}
QPushButton[busy="true"] {{ color: {c['text2']}; }}

/* Segmented control container & buttons */
QFrame[role="segmentGroup"] {{
    background-color: {c['bg1']};
    border: 1px solid {c['border']};
    border-radius: 9px;
}}
QPushButton[segment="true"] {{
    background-color: transparent;
    color: {c['text3']};
    border: 1px solid {c['border']};
    border-radius: 7px;
    font-weight: 600;
}}
QFrame[role="segmentGroup"] QPushButton[segment="true"] {{
    border: 1px solid transparent;
    border-radius: 6px;
}}
QPushButton[segment="true"]:hover {{
    color: {c['text']};
    border-color: {c['border2']};
    background-color: {c['bg3']};
}}
QFrame[role="segmentGroup"] QPushButton[segment="true"]:hover {{
    border-color: transparent;
    background-color: {c['bg2']};
}}
QPushButton[segment="true"]:checked {{
    background-color: {c['nav_active_bg']};
    color: {c['accent']};
    border-color: {c['nav_active_border']};
    font-weight: 700;
}}

/* ---------- Inputs ---------- */
QLineEdit, QPlainTextEdit, QTextEdit, QTextBrowser, QComboBox,
QSpinBox, QDoubleSpinBox, QDateEdit, QDateTimeEdit, QTimeEdit {{
    background-color: {c['bg1']};
    color: {c['text']};
    border: 1px solid {c['border2']};
    border-radius: 7px;
    padding: 6px 11px;
    selection-background-color: {c['accent2']};
    selection-color: #FFFFFF;
}}
QLineEdit:hover, QPlainTextEdit:hover, QTextEdit:hover, QComboBox:hover,
QSpinBox:hover, QDoubleSpinBox:hover, QDateEdit:hover, QDateTimeEdit:hover {{
    border-color: {c['input_hover_border']};
}}
QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus, QComboBox:focus,
QSpinBox:focus, QDoubleSpinBox:focus, QDateEdit:focus, QDateTimeEdit:focus {{
    background-color: {c['bg2']};
    border-color: {c['focus']};
}}
QLineEdit:disabled, QPlainTextEdit:disabled, QTextEdit:disabled, QComboBox:disabled,
QSpinBox:disabled, QDoubleSpinBox:disabled {{
    background-color: {c['disabled_bg']};
    color: {c['disabled_text']};
    border-color: {c['border']};
}}
QLineEdit[readOnly="true"], QPlainTextEdit[readOnly="true"], QTextEdit[readOnly="true"] {{
    color: {c['text2']};
}}
QTextEdit, QTextBrowser, QPlainTextEdit {{
    font-family: {f['mono']};
    font-size: 12px;
}}
QTextBrowser[embedded="true"] {{
    background-color: {c['bg2']};
    border: none;
    border-radius: 0px;
    border-bottom-left-radius: 10px;
    border-bottom-right-radius: 10px;
    padding: 4px;
}}
QComboBox {{ padding-right: 28px; }}
QComboBox QAbstractItemView {{
    background-color: {c['bg2']};
    color: {c['text']};
    border: 1px solid {c['border2']};
    border-radius: 7px;
    selection-background-color: {c['nav_active_bg']};
    selection-color: {c['text']};
    outline: none;
    padding: 4px;
}}
QAbstractSpinBox::up-button, QAbstractSpinBox::down-button {{
    width: 22px;
    background-color: {c['bg3']};
    border: none;
}}
QAbstractSpinBox::up-button:hover, QAbstractSpinBox::down-button:hover {{
    background-color: {c['surface_active']};
}}

/* ---------- Tables and list data ---------- */
QTableView, QTableWidget, QTreeView, QListView {{
    background-color: {c['bg2']};
    alternate-background-color: {c['bg1']};
    color: {c['text2']};
    gridline-color: {c['border']};
    border: 1px solid {c['border']};
    border-radius: 10px;
    selection-background-color: {c['table_sel_bg']};
    selection-color: {c['text']};
    outline: none;
}}
QTableWidget[embedded="true"], QTableView[embedded="true"] {{
    border: none;
    border-radius: 0px;
    border-bottom-left-radius: 10px;
    border-bottom-right-radius: 10px;
}}
QTableView::item, QTableWidget::item, QTreeView::item, QListView::item {{
    padding: 6px 10px;
    border: none;
}}
QTableView::item:hover, QTableWidget::item:hover, QTreeView::item:hover,
QListView::item:hover {{ background-color: {c['table_hover_bg']}; }}
QHeaderView {{ background-color: transparent; }}
QHeaderView::section {{
    background-color: {c['bg3']};
    color: {c['text3']};
    border: none;
    border-bottom: 1px solid {c['border']};
    padding: 8px 10px;
    font-family: {f['mono']};
    font-size: 11px;
    font-weight: 700;
}}
QTableCornerButton::section {{
    background-color: {c['bg3']};
    border: none;
    border-bottom: 1px solid {c['border']};
}}

/* ---------- Dialogs, menus, tooltips ---------- */
QDialog {{
    background-color: {c['bg1']};
    border: 1px solid {c['border']};
}}
QDialogButtonBox {{ background-color: transparent; }}
QMessageBox QLabel {{ color: {c['text2']}; min-width: 240px; }}
QMenu {{
    background-color: {c['bg2']};
    color: {c['text2']};
    border: 1px solid {c['border2']};
    border-radius: 8px;
    padding: 6px;
}}
QMenu::item {{ padding: 8px 26px 8px 10px; border-radius: 5px; }}
QMenu::item:selected {{ background-color: {c['menu_hover_bg']}; color: {c['text']}; }}
QMenu::item:disabled {{ color: {c['disabled_text']}; }}
QMenu::separator {{ height: 1px; background-color: {c['border']}; margin: 5px 8px; }}
QToolTip {{
    background-color: {c['surface_active']};
    color: {c['text']};
    border: 1px solid {c['border2']};
    border-radius: 6px;
    padding: 5px 9px;
    font-size: 11px;
}}

/* ---------- Scrollbars ---------- */
QScrollBar:vertical {{
    background: transparent;
    width: 9px;
    margin: 2px 1px;
}}
QScrollBar::handle:vertical {{
    background-color: {c['border2']};
    min-height: 32px;
    border-radius: 4px;
}}
QScrollBar::handle:vertical:hover {{ background-color: {c['text3']}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QScrollBar:horizontal {{
    background: transparent;
    height: 9px;
    margin: 1px 2px;
}}
QScrollBar::handle:horizontal {{
    background-color: {c['border2']};
    min-width: 32px;
    border-radius: 4px;
}}
QScrollBar::handle:horizontal:hover {{ background-color: {c['text3']}; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{ background: transparent; }}

/* ---------- Common controls ---------- */
QGroupBox {{
    background-color: {c['bg2']};
    color: {c['text2']};
    border: 1px solid {c['border']};
    border-radius: 10px;
    margin-top: 14px;
    padding: 16px 12px 12px 12px;
    font-weight: 700;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    padding: 0 6px;
    color: {c['text3']};
    background-color: {c['bg2']};
}}
QCheckBox, QRadioButton {{ color: {c['text']}; spacing: 10px; }}
QCheckBox::indicator, QRadioButton::indicator {{
    width: 17px;
    height: 17px;
    background-color: {c['bg1']};
    border: 1px solid {c['border2']};
}}
QCheckBox::indicator {{ border-radius: 4px; }}
QRadioButton::indicator {{ border-radius: 9px; }}
QCheckBox::indicator:hover, QRadioButton::indicator:hover {{ border-color: {c['accent']}; }}
QCheckBox::indicator:checked, QRadioButton::indicator:checked {{
    background-color: {c['accent']};
    border: 1px solid {c['accent']};
}}
QCheckBox::indicator:checked {{
    image: {check_url};
}}
QCheckBox:disabled, QRadioButton:disabled {{ color: {c['disabled_text']}; }}
QProgressBar {{
    background-color: {c['bg3']};
    color: transparent;
    border: none;
    border-radius: 3px;
    min-height: 6px;
    max-height: 6px;
    text-align: center;
}}
QProgressBar::chunk {{
    background: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:0,
        stop:0 {c['accent2']}, stop:1 {c['accent']});
    border-radius: 3px;
}}
QSplitter::handle {{ background-color: transparent; }}
QSplitter::handle:horizontal {{ width: 8px; }}
QSplitter::handle:vertical {{ height: 8px; }}
QTabWidget::pane {{
    background-color: {c['bg1']};
    border: 1px solid {c['border']};
    border-radius: 8px;
}}
QTabBar::tab {{
    background-color: transparent;
    color: {c['text3']};
    padding: 10px 16px;
    border: none;
    border-bottom: 2px solid transparent;
    font-weight: 600;
}}
QTabBar::tab:hover {{ color: {c['text']}; background-color: {c['bg3']}; }}
QTabBar::tab:selected {{ color: {c['accent']}; border-bottom-color: {c['accent']}; }}

/* ---------- Reusable SOC components ---------- */
QFrame[role="pageHeader"] {{ background-color: transparent; border: none; }}
QLabel[role="statusPill"] {{
    color: {c['text2']};
    background-color: {c['bg3']};
    border: 1px solid {c['border']};
    border-radius: 10px;
    padding: 4px 11px;
    font-family: {f['mono']};
    font-size: 10px;
    font-weight: 700;
}}
QLabel[role="statusPill"][status="accent"] {{ color: {c['accent']}; background-color: {c['tint_accent_bg']}; border-color: {c['tint_accent_border']}; }}
QLabel[role="statusPill"][status="success"] {{ color: {c['success']}; background-color: {c['tint_success_bg']}; border-color: {c['tint_success_border']}; }}
QLabel[role="statusPill"][status="warning"] {{ color: {c['warning']}; background-color: {c['tint_warning_bg']}; border-color: {c['tint_warning_border']}; }}
QLabel[role="statusPill"][status="danger"] {{ color: {c['danger']}; background-color: {c['tint_danger_bg']}; border-color: {c['tint_danger_border']}; }}

QFrame[role="surfaceCard"] {{
    background-color: {c['bg2']};
    border: 1px solid {c['border']};
    border-radius: 11px;
}}
QFrame[role="surfaceCard"]:hover {{ border-color: {c['card_hover_border']}; }}
QFrame[role="cardHeader"] {{
    background-color: {c['bg3']};
    border: none;
    border-bottom: 1px solid {c['border']};
    border-top-left-radius: 10px;
    border-top-right-radius: 10px;
}}
QLabel[role="cardTitle"] {{ color: {c['text']}; font-size: 13px; font-weight: 700; }}
QLabel[role="cardSubtitle"] {{ color: {c['text3']}; font-family: {f['mono']}; font-size: 11px; }}

QFrame[role="metricCard"] {{
    background-color: {c['bg2']};
    border: 1px solid {c['border']};
    border-left: 3px solid {c['accent']};
    border-radius: 11px;
}}
QFrame[role="metricCard"]:hover {{ border-color: {c['card_hover_border']}; border-left-color: {c['accent']}; }}
QFrame[role="metricCard"][tone="danger"] {{ border-left-color: {c['danger']}; }}
QFrame[role="metricCard"][tone="danger"]:hover {{ border-left-color: {c['danger']}; }}
QFrame[role="metricCard"][tone="warning"] {{ border-left-color: {c['warning']}; }}
QFrame[role="metricCard"][tone="warning"]:hover {{ border-left-color: {c['warning']}; }}
QFrame[role="metricCard"][tone="success"] {{ border-left-color: {c['success']}; }}
QFrame[role="metricCard"][tone="success"]:hover {{ border-left-color: {c['success']}; }}
QFrame[role="metricCard"][tone="purple"] {{ border-left-color: {c['purple']}; }}
QFrame[role="metricCard"][tone="purple"]:hover {{ border-left-color: {c['purple']}; }}
QFrame[role="metricIcon"] {{
    background-color: {c['tint_accent_bg']};
    border: 1px solid {c['tint_accent_border']};
    border-radius: 8px;
}}
QFrame[role="metricIcon"][tone="danger"] {{ background-color: {c['tint_danger_bg']}; border-color: {c['tint_danger_border']}; }}
QFrame[role="metricIcon"][tone="warning"] {{ background-color: {c['tint_warning_bg']}; border-color: {c['tint_warning_border']}; }}
QFrame[role="metricIcon"][tone="success"] {{ background-color: {c['tint_success_bg']}; border-color: {c['tint_success_border']}; }}
QFrame[role="metricIcon"][tone="purple"] {{ background-color: {c['tint_purple_bg']}; border-color: {c['tint_purple_border']}; }}
QLabel[role="metricValue"] {{ color: {c['accent']}; font-family: {f['mono']}; font-size: 28px; font-weight: 700; }}
QFrame[role="metricCard"][tone="danger"] QLabel[role="metricValue"] {{ color: {c['danger']}; }}
QFrame[role="metricCard"][tone="warning"] QLabel[role="metricValue"] {{ color: {c['warning']}; }}
QFrame[role="metricCard"][tone="success"] QLabel[role="metricValue"] {{ color: {c['success']}; }}
QFrame[role="metricCard"][tone="purple"] QLabel[role="metricValue"] {{ color: {c['purple']}; }}
QLabel[role="metricLabel"] {{ color: {c['text']}; font-size: 12px; font-weight: 600; }}
QLabel[role="metricSubtitle"] {{ color: {c['text3']}; font-family: {f['mono']}; font-size: 10px; }}

QFrame[role="navigationRail"] {{
    background-color: {c['bg1']};
    border: none;
    border-right: 1px solid {c['border']};
}}
QToolButton[navItem="true"] {{
    min-height: 40px;
    padding: 0 12px;
    background-color: transparent;
    color: {c['text3']};
    border: 1px solid transparent;
    border-left: 3px solid transparent;
    border-radius: 8px;
    font-size: 12px;
    font-weight: 600;
    text-align: left;
}}
QToolButton[navItem="true"]:hover {{
    background-color: {c['bg2']};
    color: {c['text']};
    border-color: {c['border']};
    border-left-color: transparent;
}}
QToolButton[navItem="true"]:checked {{
    background-color: {c['nav_active_bg']};
    color: {c['accent']};
    border-color: {c['nav_active_border']};
    border-left-color: {c['accent']};
    font-weight: 700;
}}
QToolButton[navItem="true"]:focus {{ border-color: {c['focus']}; }}

/* Side sub-navigation (settings sections, key groups). */
QFrame[role="subNavRail"] {{
    background-color: {c['bg1']};
    border: 1px solid {c['border']};
    border-radius: 11px;
}}
QToolButton[subNav="true"] {{
    min-height: 36px;
    padding: 0 11px;
    background-color: transparent;
    color: {c['text3']};
    border: 1px solid transparent;
    border-left: 3px solid transparent;
    border-radius: 7px;
    font-size: 12px;
    font-weight: 600;
    text-align: left;
}}
QToolButton[subNav="true"]:hover {{
    background-color: {c['bg2']};
    color: {c['text']};
    border-color: {c['border']};
    border-left-color: transparent;
}}
QToolButton[subNav="true"]:checked {{
    background-color: {c['nav_active_bg']};
    color: {c['accent']};
    border-color: {c['nav_active_border']};
    border-left-color: {c['accent']};
    font-weight: 700;
}}
QToolButton[subNav="true"]:focus {{ border-color: {c['focus']}; }}

/* ---------- Empty states, detail strips, live feed ---------- */
QFrame[role="emptyState"] {{
    background-color: {c['bg1']};
    border: 1px solid {c['border']};
    border-radius: 11px;
}}
QLabel[role="emptyTitle"] {{ color: {c['text']}; font-size: 15px; font-weight: 700; }}
QLabel[role="emptyBody"] {{ color: {c['text3']}; font-size: 12px; }}

QFrame[role="detailStrip"] {{
    background-color: {c['bg2']};
    border: 1px solid {c['border2']};
    border-left: 3px solid {c['accent']};
    border-radius: 10px;
}}
QLabel[role="detailKey"] {{ color: {c['text3']}; font-family: {f['mono']}; font-size: 10px; font-weight: 700; }}
QLabel[role="detailValue"] {{ color: {c['text']}; font-size: 12px; font-weight: 600; }}

QProgressBar[role="ratio"] {{ min-height: 7px; max-height: 7px; background-color: {c['bg3']}; border-radius: 3px; }}
QFrame[role="barFill"] {{ background-color: {c['accent']}; border: none; border-radius: 2px; }}
QFrame[role="barTrack"] {{ background-color: {c['border']}; border: none; border-radius: 2px; }}

QFrame[role="feedRow"] {{
    background-color: transparent;
    border: none;
    border-bottom: 1px solid {c['border']};
}}
QFrame[role="feedRow"]:hover {{
    background-color: {c['table_hover_bg']};
}}
QLabel[role="feedText"] {{ color: {c['text2']}; font-size: 12px; }}
QLabel[role="feedTime"] {{ color: {c['text3']}; font-family: {f['mono']}; font-size: 10px; }}
"""


def apply_theme(widget: Any, overrides: Mapping[str, Any] | None = None) -> str:
    """Apply and return the generated stylesheet for an app or widget."""

    stylesheet = build_stylesheet(overrides)
    widget.setStyleSheet(stylesheet)
    return stylesheet


STYLESHEET = build_stylesheet()

__all__ = ["C", "COLORS", "FONTS", "THEME", "STYLESHEET", "apply_theme", "build_stylesheet"]