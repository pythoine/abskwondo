"""Native Qt 6 interface for Abskwondo. Image processing remains in core.py."""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QSettings, QThread, Qt, Signal
from PySide6.QtGui import QAction, QIcon, QKeySequence, QPalette, QPixmap, QColor
from PySide6.QtWidgets import (
    QApplication, QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFrame, QHBoxLayout,
    QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow, QMessageBox,
    QPlainTextEdit, QProgressBar, QTableWidget, QTableWidgetItem,
    QSlider, QSplitter, QTabWidget, QToolButton, QTreeWidget, QTreeWidgetItem,
    QVBoxLayout, QWidget,
)

from . import __version__
from .core import IMAGE_FORMATS, export_zip, process_file, safe_export
from .gui_common import QueueEntry, inspection_lines
from .appearance import APP_ICON, BRAND_MARK, qt_stylesheet, shortcut_qt_stylesheet
from .documentation import open_documentation
from .shortcut_search import shortcut_tokens, shortcut_query_matches

class DropArea(QFrame):
    files_dropped = Signal(list)

    def __init__(self, browse):
        super().__init__()
        self.browse = browse
        self.setAcceptDrops(True)
        self.setObjectName("dropArea")
        self.setProperty("dragActive", False)
        self.setMinimumHeight(74)
        self.setToolTip("Click to choose local JPEG, PNG or WebP images, or drop them here")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(15, 8, 15, 8)
        layout.setSpacing(13)
        column = QVBoxLayout()
        column.setSpacing(2)
        title = QLabel("Drop your images here")
        title.setObjectName("dropTitle")
        column.addWidget(title)
        hint = QLabel("JPEG · PNG · WebP    •    Or click anywhere here to browse")
        hint.setObjectName("dropHint")
        hint.setWordWrap(True)
        column.addWidget(hint)
        layout.addLayout(column, 1)

    def _set_drag_active(self, enabled):
        self.setProperty("dragActive", enabled)
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.isEnabled():
            self.browse()
        super().mousePressEvent(event)

    def dragEnterEvent(self, event):
        if self.isEnabled() and event.mimeData().hasUrls() and any(
            url.isLocalFile() for url in event.mimeData().urls()
        ):
            self._set_drag_active(True)
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self._set_drag_active(False)
        super().dragLeaveEvent(event)

    def dropEvent(self, event):
        self._set_drag_active(False)
        files = [url.toLocalFile() for url in event.mimeData().urls() if url.isLocalFile()]
        if self.isEnabled() and files:
            self.files_dropped.emit(files)
            event.acceptProposedAction()
        else:
            event.ignore()


class ImageWorker(QThread):
    completed = Signal(str, object, str)

    def __init__(self, work: list[tuple[str, Path]], output: str, quality: int):
        super().__init__()
        self.work = work
        self.output = output
        self.quality = quality

    def run(self):
        for uid, path in self.work:
            try:
                self.completed.emit(uid, process_file(path, self.output, self.quality), "")
            except Exception as exc:
                self.completed.emit(uid, None, str(exc))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"Abskwondo {__version__}")
        self.resize(1160, 800)
        self.setWindowIcon(QIcon(str(APP_ICON)))
        dark = self.palette().color(QPalette.ColorRole.Window).lightness() < 128
        self.setStyleSheet(qt_stylesheet(dark))
        self.settings = QSettings(
            QSettings.Format.IniFormat, QSettings.Scope.UserScope,
            "brunonlinespace", "abskwondo-qt",
        )
        # The workspace has a single predictable layout: queue | inspector.
        # Keep divider position only; 0.2's arbitrary panel positions are retired.
        self.queue_width = max(260, self._setting_int("queue_width", 380))
        self.entries: list[QueueEntry] = []
        self.worker: ImageWorker | None = None
        self._busy = False
        self.about_dialog = None
        self.shortcuts_dialog = None
        self.about_details_label = None
        self._processed = 0
        self._total = 0
        self._build()
        self._refresh()

    def _setting_int(self, key, default):
        try:
            return int(self.settings.value(key, default))
        except (TypeError, ValueError):
            return default

    @staticmethod
    def _heading(text):
        label = QLabel(text)
        label.setObjectName("eyebrow")
        return label

    def _action(self, text, slot, shortcut=None):
        action = QAction(text, self)
        action.triggered.connect(slot)
        if shortcut:
            action.setShortcut(QKeySequence(shortcut))
        return action

    def _tool(self, action, role=None):
        button = QToolButton()
        button.setDefaultAction(action)
        if role:
            button.setObjectName(role)
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        return button

    def _build_menus(self):
        self.open_action = self._action("Add Images…", self._browse, "Ctrl+O")
        self.save_action = self._action("Save Selected…", self._save_selected, "Ctrl+S")
        self.zip_action = self._action("Export All as ZIP…", self._save_zip, "Ctrl+Shift+S")
        self.remove_action = self._action("Remove Selected", self._remove_selected, "Delete")
        self.clear_action = self._action("Clear Queue", self._clear, "Ctrl+L")
        self.reprocess_action = self._action("Re-Scrub All", self._reprocess, "Ctrl+R")
        exit_action = self._action("Exit", self.close, "Ctrl+Q")
        file_menu = self.file_menu = self.menuBar().addMenu("&File")
        for action in (self.open_action, self.save_action, self.zip_action):
            file_menu.addAction(action)
        file_menu.addSeparator()
        file_menu.addAction(exit_action)

        image_menu = self.images_menu = self.menuBar().addMenu("&Images")
        image_menu.addAction(self.reprocess_action)
        image_menu.addSeparator()
        image_menu.addAction(self.remove_action)
        image_menu.addAction(self.clear_action)
        format_menu = image_menu.addMenu("Output Format")
        self.format_actions = []
        for label, mode in (("Match Original", "original"), ("JPEG", "jpeg"), ("PNG", "png"), ("WebP", "webp")):
            action = QAction(label, self)
            action.triggered.connect(lambda _checked=False, value=mode: self._select_output_format(value))
            format_menu.addAction(action)
            self.format_actions.append(action)

        view_menu = self.view_menu = self.menuBar().addMenu("&View")
        for label, index, shortcut in (
            ("Metadata & Verification", 0, "Ctrl+1"),
            ("Errors", 1, "Ctrl+2"),
            ("Activity", 2, "Ctrl+3"),
        ):
            view_menu.addAction(self._action(
                label, lambda _checked=False, n=index: self.inspector_tabs.setCurrentIndex(n), shortcut
            ))
        help_menu = self.help_menu = self.menuBar().addMenu("&Help")
        help_menu.addAction(self._action("Documentation", self._documentation, "F1"))
        help_menu.addAction(self._action("Keyboard Shortcuts", self._shortcuts))
        help_menu.addAction(self._action("About Abskwondo", self._about))

    def _select_output_format(self, mode):
        index = self.format_select.findData(mode)
        if index >= 0:
            self.format_select.setCurrentIndex(index)

    def _build(self):
        self._build_menus()
        central = QWidget(self)
        central.setObjectName("appRoot")
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(18, 12, 18, 12)
        layout.setSpacing(12)

        # Brand and privacy signal: no new processing or networking behaviour.
        brand = QWidget()
        brand_row = QHBoxLayout(brand)
        brand_row.setContentsMargins(4, 0, 4, 0)
        brand_row.setSpacing(12)
        mark = QLabel()
        mark.setPixmap(QIcon(str(BRAND_MARK)).pixmap(46, 46))
        mark.setFixedSize(46, 46)
        brand_row.addWidget(mark)
        brand_copy = QVBoxLayout()
        brand_copy.setSpacing(0)
        title = QLabel("Abskwondo")
        title.setObjectName("brandTitle")
        brand_copy.addWidget(title)
        subtitle = QLabel("Knock out metadata")
        subtitle.setObjectName("brandSubtitle")
        brand_copy.addWidget(subtitle)
        brand_row.addLayout(brand_copy, 1)
        privacy = QLabel("LOCAL & PRIVATE")
        privacy.setObjectName("privacyPill")
        brand_row.addWidget(privacy)
        layout.addWidget(brand)

        # Import. Clicking or dropping an image continues to clean it immediately.
        source = QFrame()
        source.setObjectName("surfaceCard")
        source_layout = QHBoxLayout(source)
        source_layout.setContentsMargins(12, 12, 12, 12)
        source_layout.setSpacing(12)
        self.drop = DropArea(self._browse)
        self.drop.files_dropped.connect(self._add)
        source_layout.addWidget(self.drop, 1)
        self.add_btn = self._tool(self.open_action)
        self.add_btn.setMinimumHeight(42)
        source_layout.addWidget(self.add_btn)
        layout.addWidget(source)

        # Settings apply to every import or manual re-scrub; no extra dialogs.
        options = QFrame()
        options.setObjectName("surfaceCard")
        options_row = QHBoxLayout(options)
        options_row.setContentsMargins(16, 13, 16, 13)
        options_row.setSpacing(10)
        options_row.addWidget(self._heading("CLEANING SETTINGS"))
        options_row.addSpacing(7)
        format_label = QLabel("Output")
        format_label.setObjectName("fieldLabel")
        options_row.addWidget(format_label)
        self.format_select = QComboBox()
        for label, value in (("Match Original", "original"), ("JPEG", "jpeg"),
                             ("PNG", "png"), ("WebP", "webp")):
            self.format_select.addItem(label, value)
        self.format_select.currentIndexChanged.connect(self._rescrub_if_ready)
        options_row.addWidget(self.format_select)
        options_row.addSpacing(10)
        quality_label = QLabel("Quality")
        quality_label.setObjectName("fieldLabel")
        options_row.addWidget(quality_label)
        self.quality = QSlider(Qt.Orientation.Horizontal)
        self.quality.setRange(50, 100)
        self.quality.setValue(92)
        self.quality.setMinimumWidth(105)
        self.quality.setMaximumWidth(180)
        self.quality.sliderReleased.connect(self._rescrub_if_ready)
        options_row.addWidget(self.quality)
        self.quality_label = QLabel("92%")
        self.quality_label.setObjectName("fieldValue")
        self.quality_label.setMinimumWidth(42)
        self.quality.valueChanged.connect(lambda value: self.quality_label.setText(f"{value}%"))
        options_row.addWidget(self.quality_label)
        options_row.addStretch(1)
        options_row.addWidget(self._tool(self.reprocess_action, "quietAction"))
        layout.addWidget(options)

        # Persistent queue | inspector is the approved 0.3 structure.
        self.workspace = QSplitter(Qt.Orientation.Horizontal)
        self.workspace.setChildrenCollapsible(False)
        self.workspace.setHandleWidth(10)
        queue_pane = QFrame()
        queue_pane.setObjectName("surfaceCard")
        queue_layout = QVBoxLayout(queue_pane)
        queue_layout.setContentsMargins(15, 14, 15, 15)
        queue_layout.setSpacing(11)
        queue_header = QHBoxLayout()
        queue_header.setSpacing(7)
        queue_header.addWidget(self._heading("YOUR IMAGES"))
        self.queue_heading = QLabel("0")
        self.queue_heading.setObjectName("countPill")
        queue_header.addWidget(self.queue_heading)
        queue_header.addStretch(1)
        queue_layout.addLayout(queue_header)
        self.list = QListWidget()
        self.list.currentItemChanged.connect(lambda _current, _prev: self._show_details())
        self.list.setMinimumWidth(230)
        self.list.setSpacing(4)
        queue_layout.addWidget(self.list, 1)
        queue_actions = QHBoxLayout()
        queue_actions.setSpacing(8)
        queue_actions.addWidget(self._tool(self.remove_action, "quietAction"))
        queue_actions.addWidget(self._tool(self.clear_action, "destructiveAction"))
        queue_actions.addStretch(1)
        queue_layout.addLayout(queue_actions)
        self.workspace.addWidget(queue_pane)

        inspector_pane = QFrame()
        inspector_pane.setObjectName("surfaceCard")
        inspector_layout = QVBoxLayout(inspector_pane)
        inspector_layout.setContentsMargins(15, 14, 15, 15)
        inspector_layout.setSpacing(9)
        inspector_header = QHBoxLayout()
        inspector_header.addWidget(self._heading("IMAGE INSPECTOR"))
        inspector_header.addStretch(1)
        self.verdict = QLabel("NO SELECTION")
        self.verdict.setObjectName("verdictPill")
        self._set_verdict("NO SELECTION", "idle")
        inspector_header.addWidget(self.verdict)
        inspector_layout.addLayout(inspector_header)
        self.summary = QLabel("Select an image to inspect")
        self.summary.setObjectName("summaryTitle")
        self.summary.setWordWrap(True)
        self.summary.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        inspector_layout.addWidget(self.summary)
        self.summary_detail = QLabel("Original metadata and cleaned-file checks appear here.")
        self.summary_detail.setObjectName("summaryDetail")
        self.summary_detail.setWordWrap(True)
        inspector_layout.addWidget(self.summary_detail)
        preview_card = QFrame()
        preview_card.setObjectName("previewCard")
        preview_layout = QVBoxLayout(preview_card)
        preview_layout.setContentsMargins(8, 8, 8, 8)
        self.preview = QLabel("IMAGE PREVIEW")
        self.preview.setObjectName("previewLabel")
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setMinimumHeight(84)
        self.preview.setMaximumHeight(127)
        preview_layout.addWidget(self.preview)
        inspector_layout.addWidget(preview_card)
        self.inspector_tabs = QTabWidget()
        self.details = QTreeWidget()
        self.details.setObjectName("metadataTree")
        self.details.setHeaderLabels(["Property", "Value"])
        self.details.setAlternatingRowColors(True)
        self.details.header().setStretchLastSection(True)
        self.inspector_tabs.addTab(self.details, "Metadata & Verification")
        self.errors_view = QPlainTextEdit()
        self.errors_view.setReadOnly(True)
        self.errors_view.setPlaceholderText("Processing errors will appear here.")
        self.inspector_tabs.addTab(self.errors_view, "Errors")
        self.activity_view = QPlainTextEdit()
        self.activity_view.setReadOnly(True)
        self.activity_view.setPlaceholderText("Session activity will appear here.")
        self.inspector_tabs.addTab(self.activity_view, "Activity")
        inspector_layout.addWidget(self.inspector_tabs, 1)
        self.workspace.addWidget(inspector_pane)
        self.workspace.setStretchFactor(0, 1)
        self.workspace.setStretchFactor(1, 2)
        self.workspace.setSizes([self.queue_width, max(470, 1160 - self.queue_width)])
        layout.addWidget(self.workspace, 1)

        # Progress and export remain directly below the inspected result.
        footer = QFrame()
        footer.setObjectName("surfaceCard")
        footer_row = QHBoxLayout(footer)
        footer_row.setContentsMargins(14, 12, 14, 12)
        footer_row.setSpacing(10)
        self.progress = QProgressBar()
        self.progress.setRange(0, 1)
        self.progress.setValue(0)
        self.progress.setFormat("Ready")
        footer_row.addWidget(self.progress, 1)
        footer_row.addWidget(self._tool(self.save_action))
        footer_row.addWidget(self._tool(self.zip_action, "primaryAction"))
        layout.addWidget(footer)
        self.statusBar().showMessage("Ready · cleaning is local · source images are never overwritten")

    def _set_verdict(self, label, state):
        self.verdict.setText(label)
        self.verdict.setProperty("state", state)
        self.verdict.style().unpolish(self.verdict)
        self.verdict.style().polish(self.verdict)
        self.verdict.update()

    def _documentation(self):
        """Ask the host's default application to open the protected README (F1)."""
        try:
            open_documentation()
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, "Documentation unavailable", str(exc))

    def _shortcut_catalog(self):
        """Discover bound QAction shortcuts recursively from live Abskwondo menus."""
        def collect(menu):
            entries = []
            for action in menu.actions():
                submenu = action.menu()
                if submenu is not None:
                    entries.extend(collect(submenu))
                elif not action.isSeparator():
                    shortcut = action.shortcut().toString(QKeySequence.SequenceFormat.NativeText).strip()
                    if shortcut:
                        entries.append((action.text(), shortcut))
            return entries
        return {"File": collect(self.file_menu), "Images": collect(self.images_menu),
                "View": collect(self.view_menu), "Help": collect(self.help_menu)}

    def _shortcuts(self):
        """Nuxpad-style live keyboard shortcut table, styled for Abskwondo."""
        if self.shortcuts_dialog is not None:
            self.shortcuts_dialog.show()
            self.shortcuts_dialog.raise_()
            self.shortcuts_dialog.activateWindow()
            return
        dialog = QDialog(self)
        dialog.setObjectName("keyboardShortcutsDialog")
        dialog.setWindowTitle("Keyboard Shortcuts — Abskwondo")
        dialog.setWindowIcon(self.windowIcon())
        dialog.setModal(False)
        dialog.resize(700, 560)
        dark = self.palette().color(QPalette.ColorRole.Window).lightness() < 128
        dialog.setStyleSheet(shortcut_qt_stylesheet(dark))
        outer = QVBoxLayout(dialog)
        filter_row = QHBoxLayout()
        search = QLineEdit(dialog)
        search.setObjectName("shortcutsSearch")
        search.setPlaceholderText("Search commands or shortcuts")
        search.setClearButtonEnabled(True)
        search.setAccessibleName("Search keyboard shortcuts")
        filter_row.addWidget(search, 1)
        filter_row.addWidget(QLabel("Menu:", dialog))
        category = QComboBox(dialog)
        category.setObjectName("keyboardShortcutsMenu")
        category.setAccessibleName("Shortcut menu")
        catalog = self._shortcut_catalog()
        category.addItems(["All", *catalog.keys()])
        filter_row.addWidget(category)
        outer.addLayout(filter_row)
        seen = set()
        rows = []
        for menu_name, entries in catalog.items():
            for label, shortcut in entries:
                label = label.replace("&", "").replace("…", "").strip()
                if not label or not shortcut or (label, shortcut) in seen:
                    continue
                seen.add((label, shortcut))
                rows.append((menu_name, label, shortcut))
        rows.sort(key=lambda row: row[1].casefold())
        table = QTableWidget(len(rows), 2, dialog)
        table.setObjectName("shortcutsTable")
        table.setAccessibleName("Keyboard shortcuts, command and shortcut")
        table.setAlternatingRowColors(True)
        table.setHorizontalHeaderLabels(["Command", "Shortcut"])
        table.horizontalHeader().setStretchLastSection(True)
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        for i, (_menu, label, shortcut) in enumerate(rows):
            table.setItem(i, 0, QTableWidgetItem(label))
            table.setItem(i, 1, QTableWidgetItem(shortcut))
        table.resizeColumnsToContents()
        outer.addWidget(table, 1)
        no_matches = QLabel("No matching shortcuts.", dialog)
        no_matches.setAlignment(Qt.AlignmentFlag.AlignCenter)
        no_matches.hide()
        outer.addWidget(no_matches)

        def apply_filter():
            selected = category.currentText()
            query = search.text().strip().casefold()
            visible = False
            for index, (menu_name, label, shortcut) in enumerate(rows):
                show = ((selected == "All" or selected == menu_name) and
                        (not query or query in label.casefold() or
                         shortcut_query_matches(query, shortcut_tokens(shortcut))))
                table.setRowHidden(index, not show)
                visible |= show
            table.setVisible(visible)
            no_matches.setVisible(not visible)

        search.textChanged.connect(apply_filter)
        category.currentTextChanged.connect(apply_filter)
        apply_filter()
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok, parent=dialog)
        buttons.accepted.connect(dialog.close)
        outer.addWidget(buttons)
        dialog.finished.connect(lambda _result: setattr(self, "shortcuts_dialog", None))
        self.shortcuts_dialog = dialog
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()
        search.setFocus(Qt.FocusReason.ShortcutFocusReason)

    def _about(self):
        """Nuxpad-convention, reusable, modeless native About dialog."""
        if self.about_dialog is not None:
            self.about_dialog.show()
            self.about_dialog.raise_()
            self.about_dialog.activateWindow()
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("About — Abskwondo")
        dialog.setWindowIcon(self.windowIcon())
        dialog.setModal(False)
        dialog.setMinimumSize(640, 480)
        dialog.resize(640, 480)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(24, 22, 24, 18)
        layout.setSpacing(10)

        logo_label = QLabel(dialog)
        logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pixmap = QPixmap(str(APP_ICON))
        if not pixmap.isNull():
            logo_label.setPixmap(pixmap.scaled(
                112, 112,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            ))
            layout.addWidget(logo_label)

        title = QLabel("<h2>Abskwondo</h2>", dialog)
        title.setTextFormat(Qt.TextFormat.RichText)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        version = QLabel(f"Version {__version__}", dialog)
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(version)

        tagline = QLabel("<b>Knock out metadata.</b>", dialog)
        tagline.setTextFormat(Qt.TextFormat.RichText)
        tagline.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(tagline)

        description = QLabel(
            "A lightweight, local JPEG, PNG and WebP image metadata inspector and "
            "cleaner with native Qt and GTK frontends.", dialog,
        )
        description.setWordWrap(True)
        description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(description)

        details = QLabel(dialog)
        details.setTextFormat(Qt.TextFormat.RichText)
        details.setWordWrap(True)
        details.setAlignment(Qt.AlignmentFlag.AlignCenter)
        details.setOpenExternalLinks(True)
        details.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        dark = self.palette().color(QPalette.ColorRole.Window).lightness() < 128
        link_hex = "#9cdcfe" if dark else "#0b64a0"
        link_style = f"color:{link_hex};"
        details.setText(
            f'<a style="{link_style}" href="https://github.com/pythoine/abskwondo">'
            "https://github.com/pythoine/abskwondo</a><br>"
            "Built with Python and PySide6.<br><br>"
            f'Copyright © 2026 Bruno Machado (<a style="{link_style}" '
            'href="https://github.com/brunonlinespace/">brunonlinespace</a>)<br>'
            "Licensed under the GNU General Public License v3."
        )
        palette = QPalette(details.palette())
        link_colour = QColor(link_hex)
        palette.setColor(QPalette.ColorRole.Link, link_colour)
        palette.setColor(QPalette.ColorRole.LinkVisited, link_colour)
        details.setPalette(palette)
        self.about_details_label = details
        layout.addWidget(details)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok, parent=dialog)
        buttons.accepted.connect(dialog.close)
        layout.addWidget(buttons)

        def clear_about_dialog(_result):
            self.about_dialog = None
            self.about_details_label = None

        dialog.finished.connect(clear_about_dialog)
        self.about_dialog = dialog
        dialog.show()

    def _activity(self, message, error=False):
        self.activity_view.appendPlainText(message)
        if error:
            self.errors_view.appendPlainText(message)

    def _selected(self) -> QueueEntry | None:
        item = self.list.currentItem()
        if item is None:
            return None
        return next((e for e in self.entries if e.uid == item.data(Qt.ItemDataRole.UserRole)), None)

    def _browse(self):
        if self._busy:
            return
        files, _ = QFileDialog.getOpenFileNames(
            self, "Add images", "", "Images (*.jpg *.jpeg *.png *.webp);;All files (*)"
        )
        self._add(files)

    def _add(self, paths):
        if self._busy or not paths:
            return
        new = [QueueEntry(Path(path).expanduser()) for path in paths]
        self.entries.extend(new)
        self._activity(f"Added {len(new)} image(s) to queue")
        self._refresh(select_uid=new[0].uid)
        self._start(new)

    def _start(self, entries):
        if not entries or self._busy:
            return
        self._busy = True
        self._processed = 0
        self._total = len(entries)
        self.progress.setRange(0, self._total)
        self.progress.setValue(0)
        self.progress.setFormat("%v / %m images")
        for entry in entries:
            entry.error = ""
            entry.result = None
        self._refresh()
        self.worker = ImageWorker(
            [(entry.uid, entry.path) for entry in entries],
            str(self.format_select.currentData()), self.quality.value(),
        )
        self.worker.completed.connect(self._on_completed)
        self.worker.finished.connect(self._on_finished)
        self.worker.start()
        self.statusBar().showMessage(f"Processing {self._total} image(s)…")

    def _on_completed(self, uid, result, error):
        entry = next((entry for entry in self.entries if entry.uid == uid), None)
        if entry is not None:
            entry.result = result
            entry.error = error
            self._activity(f"{entry.path.name}: {'Error — ' + error if error else entry.display_status}", bool(error))
        self._processed += 1
        self.progress.setValue(self._processed)
        self._refresh()

    def _on_finished(self):
        self._busy = False
        worker = self.worker
        self.worker = None
        if worker is not None:
            worker.deleteLater()
        self._refresh()
        errors = sum(bool(entry.error) for entry in self.entries)
        self.progress.setFormat(f"Finished · {self._processed} processed · {errors} error(s)")
        self.statusBar().showMessage(f"Finished · {errors} error(s) · originals unchanged")

    def _reprocess(self):
        if not self._busy:
            self._start(self.entries)

    def _rescrub_if_ready(self, *_args):
        if self.entries and not self._busy:
            self._reprocess()

    def _refresh(self, select_uid=None):
        selected = self._selected()
        chosen = select_uid or (selected.uid if selected else None)
        self.queue_heading.setText(str(len(self.entries)))
        self.list.blockSignals(True)
        self.list.clear()
        row_to_select = None
        for index, entry in enumerate(self.entries):
            count = f"{len(entry.result.original.findings)} inspected findings" if entry.result else ""
            item = QListWidgetItem(f"{entry.path.name}\n{count}   {entry.display_status}")
            item.setData(Qt.ItemDataRole.UserRole, entry.uid)
            item.setToolTip(str(entry.path))
            self.list.addItem(item)
            if entry.uid == chosen:
                row_to_select = index
        if row_to_select is not None:
            self.list.setCurrentRow(row_to_select)
        elif self.entries:
            self.list.setCurrentRow(0)
        self.list.blockSignals(False)
        selection = self._selected()
        self.open_action.setEnabled(not self._busy)
        self.drop.setEnabled(not self._busy)
        self.clear_action.setEnabled(bool(self.entries) and not self._busy)
        self.format_select.setEnabled(not self._busy)
        for action in self.format_actions:
            action.setEnabled(not self._busy)
        self.quality.setEnabled(not self._busy)
        self.reprocess_action.setEnabled(bool(self.entries) and not self._busy)
        self.zip_action.setEnabled(any(entry.result for entry in self.entries) and not self._busy)
        self.save_action.setEnabled(bool(selection and selection.result) and not self._busy)
        self.remove_action.setEnabled(bool(selection) and not self._busy)
        self._show_details()

    def _show_details(self):
        self.details.clear()
        self.preview.clear()
        entry = self._selected()
        self.save_action.setEnabled(bool(entry and entry.result) and not self._busy)
        self.remove_action.setEnabled(bool(entry) and not self._busy)
        if entry is None:
            self.summary.setText("Select an image to inspect")
            self.summary_detail.setText("Original metadata and cleaned-file checks appear here.")
            self.preview.setText("IMAGE PREVIEW")
            self._set_verdict("NO SELECTION", "idle")
            return
        self.summary.setText(entry.path.name)
        if entry.error:
            self.summary_detail.setText(f"Error: {entry.error}")
            self.preview.setText("PREVIEW UNAVAILABLE")
            self._set_verdict("ERROR", "error")
            return
        if not entry.result:
            self.summary_detail.setText("Processing…")
            self.preview.setText("PROCESSING IMAGE")
            self._set_verdict("PROCESSING", "idle")
            return
        result = entry.result
        pixmap = QPixmap(str(entry.path))
        if not pixmap.isNull():
            self.preview.setPixmap(pixmap.scaled(
                430, 120, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            ))
        else:
            self.preview.setText("PREVIEW UNAVAILABLE")
        self.summary_detail.setText(
            f"{result.original.dimensions[0]} × {result.original.dimensions[1]} px   ·   {result.size_label}"
        )
        self._set_verdict(
            "✓  VERIFIED CLEAN" if result.verified_clean else "!  CHECK RESULTS",
            "verified" if result.verified_clean else "warning",
        )
        groups = {}
        for category, key, value in inspection_lines(result):
            if category not in groups:
                groups[category] = QTreeWidgetItem(self.details, [category, ""])
            child = QTreeWidgetItem(groups[category], [key, value])
            child.setToolTip(1, value)
        self.details.expandAll()
        self.details.resizeColumnToContents(0)

    def _remove_selected(self):
        if self._busy:
            return
        entry = self._selected()
        if entry:
            self.entries.remove(entry)
            self._activity(f"Removed {entry.path.name} from queue")
            self._refresh()

    def _clear(self):
        if not self._busy:
            self.entries.clear()
            self.progress.setRange(0, 1)
            self.progress.setValue(0)
            self.progress.setFormat("Ready")
            self._activity("Queue cleared")
            self._refresh()

    def _confirm_replace(self, path):
        if not path.exists():
            return True
        return QMessageBox.question(
            self, "Replace file?", f"Replace existing file?\n{path}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        ) == QMessageBox.StandardButton.Yes

    def _save_selected(self):
        entry = self._selected()
        if self._busy or entry is None or entry.result is None:
            return
        result = entry.result
        target, _ = QFileDialog.getSaveFileName(
            self, "Save cleaned image", str(result.source.with_name(result.clean_name)),
            f"{result.clean_format} (*.{IMAGE_FORMATS[result.clean_format]})",
        )
        if not target:
            return
        destination = Path(target).resolve()
        if not self._confirm_replace(destination):
            return
        try:
            safe_export(result, destination)
            self.statusBar().showMessage(f"Saved: {destination}")
            self._activity(f"Saved {destination}")
        except Exception as exc:
            QMessageBox.warning(self, "Export failed", str(exc))
            self._activity(f"Save failed: {exc}", True)

    def _save_zip(self):
        if self._busy:
            return
        results = [entry.result for entry in self.entries if entry.result is not None]
        if not results:
            return
        target, _ = QFileDialog.getSaveFileName(
            self, "Export cleaned images", str(Path.home() / "abskwondo-cleaned.zip"),
            "ZIP archives (*.zip)",
        )
        if not target:
            return
        destination = Path(target).resolve()
        if not self._confirm_replace(destination):
            return
        try:
            export_zip(results, destination)
            self.statusBar().showMessage(f"Exported {len(results)} cleaned images: {destination}")
            self._activity(f"Exported {len(results)} cleaned images to {destination}")
        except Exception as exc:
            QMessageBox.warning(self, "Export failed", str(exc))
            self._activity(f"ZIP export failed: {exc}", True)

    def closeEvent(self, event):
        if self._busy:
            QMessageBox.information(
                self, "Processing", "Please let the current processing batch finish before closing."
            )
            event.ignore()
            return
        widths = self.workspace.sizes()
        if widths and widths[0] >= 260:
            self.settings.setValue("queue_width", widths[0])
        self.settings.sync()
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
