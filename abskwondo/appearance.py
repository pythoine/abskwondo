"""Presentation-only palette and styles for Abskwondo's native frontends.

No processing, queue or persistence behaviour belongs in this module.
"""
from __future__ import annotations

from pathlib import Path

BRAND_MARK = Path(__file__).resolve().parent / "assets" / "hicolor" / "48x48" / "apps" / "abskwondo.png"
APP_ICON = Path(__file__).resolve().parent / "assets" / "branding" / "abskwondo-roundel-original.png"


def _palette(dark: bool) -> dict[str, str]:
    if dark:
        return {
            "bg": "#0d151b", "panel": "#14212a", "panel_alt": "#192a34",
            "field": "#101c24", "line": "#2b404c", "line_soft": "#233540",
            "text": "#eaf4f3", "muted": "#99aeb7", "subtle": "#78909a",
            "accent": "#54ddbe", "accent_on": "#052d29", "accent_bg": "#193e3a",
            "hover": "#24414a", "selected": "#204a47", "danger": "#f2a0a7",
            "danger_bg": "#432b33", "warning": "#ffd38d", "warning_bg": "#463826",
            "shadow": "rgba(1, 10, 16, 0.22)",
        }
    return {
        "bg": "#f3f7f7", "panel": "#ffffff", "panel_alt": "#f5faf9",
        "field": "#f8fbfb", "line": "#cddfdd", "line_soft": "#e0ecea",
        "text": "#173139", "muted": "#587079", "subtle": "#74878d",
        "accent": "#087e72", "accent_on": "#ffffff", "accent_bg": "#e0f4ee",
        "hover": "#eaf6f3", "selected": "#d4eee6", "danger": "#aa394c",
        "danger_bg": "#fceaf0", "warning": "#986014", "warning_bg": "#fff2d7",
        "shadow": "rgba(28, 67, 72, 0.09)",
    }


def qt_stylesheet(dark: bool) -> str:
    p = _palette(dark)
    return """
QWidget#appRoot { background: %(bg)s; color: %(text)s; }
QMainWindow, QSplitter { background: %(bg)s; }
QWidget { font-family: 'Noto Sans', 'DejaVu Sans', sans-serif; font-size: 10pt; }
QMenuBar { background: %(bg)s; color: %(text)s; border: 0; padding: 3px 10px; }
QMenuBar::item { padding: 6px 12px; border-radius: 6px; background: transparent; }
QMenuBar::item:selected { background: %(hover)s; }
QMenu { background: %(panel)s; color: %(text)s; border: 1px solid %(line)s; padding: 5px; }
QMenu::item { padding: 6px 22px 6px 20px; border-radius: 5px; }
QMenu::item:selected { background: %(hover)s; }
QMenu::separator { background: %(line)s; height: 1px; margin: 5px 9px; }
QFrame#surfaceCard { background: %(panel)s; border: 1px solid %(line_soft)s; border-radius: 14px; }
QFrame#dropArea { background: %(panel_alt)s; border: 1px dashed %(line)s; border-radius: 11px; }
QFrame#dropArea:hover, QFrame#dropArea[dragActive="true"] { background: %(accent_bg)s; border: 1px dashed %(accent)s; }
QFrame#previewCard { background: %(field)s; border: 1px solid %(line_soft)s; border-radius: 10px; }
QLabel#brandTitle { color: %(text)s; font-size: 21pt; font-weight: 750; }
QLabel#brandSubtitle { color: %(muted)s; font-size: 9pt; }
QLabel#privacyPill { background: %(accent_bg)s; color: %(accent)s; border: 1px solid %(line)s;
                      border-radius: 13px; padding: 6px 12px; font-size: 9pt; font-weight: 650; }
QLabel#eyebrow { color: %(muted)s; font-size: 8pt; font-weight: 700; letter-spacing: 1px; }
QLabel#sectionTitle { color: %(text)s; font-size: 11pt; font-weight: 700; }
QLabel#countPill { background: %(accent_bg)s; color: %(accent)s; border-radius: 11px;
                  padding: 3px 10px; font-size: 9pt; font-weight: 700; }
QLabel#dropTitle { color: %(text)s; font-size: 11pt; font-weight: 700; }
QLabel#dropHint { color: %(muted)s; font-size: 9pt; }
QLabel#fieldLabel { color: %(muted)s; font-size: 9pt; font-weight: 650; }
QLabel#fieldValue { color: %(accent)s; font-weight: 700; font-size: 10pt; }
QLabel#summaryTitle { color: %(text)s; font-weight: 700; font-size: 11pt; }
QLabel#summaryDetail { color: %(muted)s; font-size: 9pt; }
QLabel#previewLabel { color: %(subtle)s; font-size: 9pt; }
QLabel#verdictPill { background: %(accent_bg)s; color: %(accent)s; border-radius: 10px;
                     padding: 4px 10px; font-size: 8pt; font-weight: 700; }
QLabel#verdictPill[state="warning"] { background: %(warning_bg)s; color: %(warning)s; }
QLabel#verdictPill[state="error"] { background: %(danger_bg)s; color: %(danger)s; }
QLabel#verdictPill[state="idle"] { background: %(panel_alt)s; color: %(muted)s; }
QToolButton { color: %(text)s; background: %(field)s; border: 1px solid %(line)s; border-radius: 8px;
              padding: 8px 12px; min-height: 22px; font-weight: 600; }
QToolButton:hover { background: %(hover)s; border-color: %(accent)s; }
QToolButton:pressed { background: %(selected)s; }
QToolButton:disabled { color: %(subtle)s; background: %(field)s; border-color: %(line_soft)s; }
QToolButton#primaryAction { background: %(accent)s; color: %(accent_on)s; border-color: %(accent)s; font-weight: 750; }
QToolButton#primaryAction:hover { background: %(accent)s; border-color: %(text)s; }
QToolButton#primaryAction:disabled { background: %(line_soft)s; color: %(subtle)s; border-color: %(line)s; }
QToolButton#quietAction { background: transparent; border-color: %(line_soft)s; }
QToolButton#destructiveAction { background: transparent; color: %(danger)s; border-color: %(line_soft)s; }
QToolButton#destructiveAction:hover { background: %(danger_bg)s; }
QComboBox { color: %(text)s; background: %(field)s; border: 1px solid %(line)s; border-radius: 8px;
            padding: 7px 26px 7px 10px; min-height: 24px; min-width: 128px; }
QComboBox:hover, QComboBox:focus { border-color: %(accent)s; }
QComboBox::drop-down { border: none; width: 22px; }
QComboBox QAbstractItemView { background: %(panel)s; color: %(text)s; border: 1px solid %(line)s;
                             selection-background-color: %(selected)s; selection-color: %(text)s; }
QSlider::groove:horizontal { background: %(line)s; height: 5px; border-radius: 2px; }
QSlider::sub-page:horizontal { background: %(accent)s; border-radius: 2px; }
QSlider::handle:horizontal { background: %(accent)s; border: 2px solid %(panel)s;
                             width: 16px; height: 16px; margin: -7px 0; border-radius: 9px; }
QSplitter::handle { background: %(bg)s; width: 9px; }
QListWidget, QTreeWidget, QPlainTextEdit { background: %(field)s; color: %(text)s;
    border: 1px solid %(line_soft)s; border-radius: 9px; outline: none; }
QListWidget { padding: 5px; }
QListWidget::item { padding: 11px 10px; margin: 2px; border-radius: 8px; }
QListWidget::item:hover { background: %(hover)s; }
QListWidget::item:selected { background: %(selected)s; color: %(text)s; }
QTreeWidget { alternate-background-color: %(panel_alt)s; }
QTreeWidget::item { padding: 5px 6px; }
QTreeWidget::item:selected { background: %(selected)s; color: %(text)s; }
QHeaderView::section { background: %(panel_alt)s; color: %(muted)s; border: none;
                        border-bottom: 1px solid %(line)s; padding: 8px 9px; font-weight: 700; }
QTabWidget::pane { border: 1px solid %(line_soft)s; background: %(field)s; border-radius: 9px; }
QTabBar::tab { color: %(muted)s; background: %(panel)s; padding: 9px 15px;
               margin-right: 4px; border: 1px solid %(line_soft)s; border-bottom: none;
               border-top-left-radius: 7px; border-top-right-radius: 7px; }
QTabBar::tab:selected { color: %(accent)s; background: %(field)s; border-color: %(line)s; }
QTabBar::tab:hover:!selected { color: %(text)s; background: %(hover)s; }
QPlainTextEdit { padding: 8px; }
QProgressBar { background: %(field)s; color: %(text)s; border: 1px solid %(line_soft)s;
               border-radius: 8px; padding: 2px; text-align: center; min-height: 23px; }
QProgressBar::chunk { background: %(accent)s; border-radius: 5px; }
QStatusBar { background: %(bg)s; color: %(muted)s; font-size: 9pt; }
QStatusBar::item { border: none; }
QScrollBar:vertical { background: transparent; width: 9px; margin: 0; }
QScrollBar::handle:vertical { background: %(line)s; border-radius: 4px; min-height: 24px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal { background: transparent; height: 9px; margin: 0; }
QScrollBar::handle:horizontal { background: %(line)s; border-radius: 4px; min-width: 24px; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
""" % p


def gtk_stylesheet(dark: bool) -> str:
    p = _palette(dark)
    return """
window { background: %(bg)s; color: %(text)s; }
.app-shell { background: %(bg)s; color: %(text)s; }
.app-menubar { margin: 0 0 2px 0; }
.app-menubar > button { padding: 5px 10px; }
.surface-card { background: %(panel)s; color: %(text)s; border: 1px solid %(line_soft)s;
                border-radius: 14px; padding: 13px; box-shadow: 0 3px 16px %(shadow)s; }
.drop-surface { background: %(panel_alt)s; border: 1px dashed %(line)s; border-radius: 11px; }
.drop-surface:hover, .drop-surface.drop-active { background: %(accent_bg)s; border-color: %(accent)s; }
.brand-title { font-weight: 800; font-size: 28px; color: %(text)s; }
.brand-subtitle { font-size: 12px; color: %(muted)s; }
.privacy-pill { background: %(accent_bg)s; color: %(accent)s; border-radius: 20px;
                border: 1px solid %(line)s; padding: 7px 13px; font-size: 12px; font-weight: 700; }
.section-eyebrow { color: %(muted)s; font-size: 11px; font-weight: 800; letter-spacing: 1px; }
.section-title { color: %(text)s; font-size: 15px; font-weight: 700; }
.count-pill { background: %(accent_bg)s; color: %(accent)s; border-radius: 12px;
              padding: 4px 11px; font-size: 12px; font-weight: 750; }
.drop-title { color: %(text)s; font-size: 15px; font-weight: 700; }
.drop-hint { color: %(muted)s; font-size: 12px; }
.field-label { color: %(muted)s; font-size: 12px; font-weight: 650; }
.field-value { color: %(accent)s; font-size: 13px; font-weight: 700; }
.summary-title { color: %(text)s; font-size: 15px; font-weight: 700; }
.summary-detail { color: %(muted)s; font-size: 12px; }
.preview-surface { background: %(field)s; border: 1px solid %(line_soft)s;
                   border-radius: 10px; padding: 7px; }
.preview-placeholder { color: %(subtle)s; font-size: 12px; }
.verdict-pill { background: %(accent_bg)s; color: %(accent)s;
                border-radius: 12px; padding: 5px 11px; font-size: 11px; font-weight: 750; }
.verdict-pill.warning { background: %(warning_bg)s; color: %(warning)s; }
.verdict-pill.error { background: %(danger_bg)s; color: %(danger)s; }
.verdict-pill.idle { background: %(panel_alt)s; color: %(muted)s; }
button { background: %(field)s; color: %(text)s; border: 1px solid %(line)s;
         border-radius: 8px; padding: 8px 13px; font-weight: 600; min-height: 24px; }
button:hover { background: %(hover)s; border-color: %(accent)s; }
button:disabled { opacity: 0.55; }
button.primary-action { color: %(accent_on)s; background: %(accent)s; border-color: %(accent)s; font-weight: 750; }
button.primary-action:hover { border-color: %(text)s; }
button.quiet-action { background: transparent; border-color: %(line_soft)s; }
button.destructive-action { color: %(danger)s; background: transparent; border-color: %(line_soft)s; }
button.destructive-action:hover { background: %(danger_bg)s; }
dropdown > button { background: %(field)s; color: %(text)s; border: 1px solid %(line)s;
                    border-radius: 8px; padding: 8px 12px; min-height: 24px; }
dropdown popover { background: %(panel)s; color: %(text)s; }
scale trough { background: %(line)s; min-height: 5px; border-radius: 4px; }
scale highlight { background: %(accent)s; border-radius: 4px; }
scale slider { background: %(accent)s; border: 2px solid %(panel)s;
               border-radius: 50%%; min-height: 16px; min-width: 16px; }
paned > separator { background: %(bg)s; min-width: 9px; }
list { background: %(field)s; border: 1px solid %(line_soft)s; border-radius: 9px; }
list row { border-radius: 8px; margin: 3px 5px; padding: 3px; }
list row:hover { background: %(hover)s; }
list row:selected { background: %(selected)s; color: %(text)s; }
.file-name { font-size: 13px; font-weight: 700; color: %(text)s; }
.file-state { font-size: 12px; color: %(muted)s; }
.file-state.verified { color: %(accent)s; }
.file-state.error { color: %(danger)s; }
.file-state.warning { color: %(warning)s; }
notebook { background: %(panel)s; }
notebook > header { background: transparent; border: none; }
notebook > header > tabs > tab { color: %(muted)s; background: %(panel)s;
                                 border: 1px solid %(line_soft)s; border-radius: 8px 8px 0 0;
                                 padding: 8px 15px; margin: 0 4px 0 0; }
notebook > header > tabs > tab:checked { color: %(accent)s; background: %(field)s; }
notebook > stack { background: %(field)s; border: 1px solid %(line_soft)s; border-radius: 8px; }
textview, textview text { background: %(field)s; color: %(text)s; }
scrollbar slider { background: %(line)s; border-radius: 9px; min-width: 7px; min-height: 7px; }
progressbar trough { background: %(field)s; border: 1px solid %(line_soft)s;
                    border-radius: 8px; min-height: 28px; }
progressbar progress { background: %(accent)s; border-radius: 8px; }
progressbar text { color: %(text)s; font-weight: 650; }
.status-strip { color: %(muted)s; font-size: 12px; }
.shortcuts-dialog { background: %(panel)s; color: %(text)s; }
.shortcuts-dialog searchentry > text, .shortcuts-dialog dropdown > button {
    background: %(field)s; color: %(text)s; border: 1px solid %(line)s;
    border-radius: 7px; padding: 7px; }
.shortcuts-heading { background: %(panel_alt)s; color: %(text)s; font-weight: 750;
    border-bottom: 1px solid %(line)s; padding: 9px 10px; }
.shortcuts-list { background: %(field)s; }
.shortcuts-row { padding: 9px 10px; border-bottom: 1px solid %(line_soft)s; }
.shortcuts-row.shortcuts-even { background: %(field)s; }
.shortcuts-row.shortcuts-odd { background: %(panel_alt)s; }
.shortcuts-row:selected { background: %(selected)s; color: %(text)s; }
.shortcuts-empty { color: %(muted)s; padding: 20px; }
""" % p


def shortcut_qt_stylesheet(dark: bool) -> str:
    """Scoped native Qt styling for the searchable shortcuts dialog."""
    p = _palette(dark)
    return """
QDialog#keyboardShortcutsDialog { background: %(panel)s; color: %(text)s; }
QDialog#keyboardShortcutsDialog QLabel { color: %(text)s; }
QDialog#keyboardShortcutsDialog QLineEdit, QDialog#keyboardShortcutsDialog QComboBox {
    background: %(field)s; color: %(text)s; border: 1px solid %(line)s;
    border-radius: 7px; padding: 7px; min-height: 23px; }
QDialog#keyboardShortcutsDialog QLineEdit:focus, QDialog#keyboardShortcutsDialog QComboBox:focus {
    border-color: %(accent)s; }
QDialog#keyboardShortcutsDialog QTableWidget { background: %(field)s; color: %(text)s;
    alternate-background-color: %(panel_alt)s; border: 1px solid %(line)s; gridline-color: %(line_soft)s;
    selection-background-color: %(selected)s; selection-color: %(text)s; }
QDialog#keyboardShortcutsDialog QHeaderView::section { background: %(panel_alt)s;
    color: %(text)s; padding: 8px; font-weight: 700; border-bottom: 1px solid %(line)s; }
QDialog#keyboardShortcutsDialog QPushButton { background: %(field)s; color: %(text)s;
    border: 1px solid %(line)s; border-radius: 7px; padding: 7px 18px; }
QDialog#keyboardShortcutsDialog QPushButton:hover { background: %(hover)s; border-color: %(accent)s; }
""" % p
