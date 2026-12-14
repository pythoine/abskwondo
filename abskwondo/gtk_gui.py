"""Native GTK4 frontend for Abskwondo. Requires PyGObject (gi)."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import os
import sys

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gtk, Gdk, GLib, GObject, Gio, Pango

from . import __version__
from .core import IMAGE_FORMATS, export_zip, process_file, safe_export
from .gui_common import QueueEntry, inspection_lines
from .appearance import APP_ICON, BRAND_MARK, gtk_stylesheet
from .documentation import open_documentation
from .shortcut_search import filtered_shortcuts


class MainWindow(Gtk.ApplicationWindow):
    def __init__(self, application):
        super().__init__(application=application, title=f"Abskwondo {__version__}")
        self.set_default_size(1160, 800)
        self.entries: list[QueueEntry] = []
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="abskwondo")
        self.busy = False
        self._refreshing = False
        self._rows: dict[Gtk.ListBoxRow, str] = {}
        self._quality_timer = 0
        self.about_dialog = None
        self.shortcuts_dialog = None
        self._processed = 0
        self._total = 0
        self._menu_actions = {}
        self._prefs_path = Path.home() / ".config" / "brunonlinespace" / "abskwondo" / "gtk.json"
        prefs = self._read_prefs()
        try:
            self.queue_width = max(260, int(prefs.get("queue_width", 380)))
        except (TypeError, ValueError):
            self.queue_width = 380
        self._css_provider = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_display(
            self.get_display(), self._css_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )
        self._apply_appearance()
        self._build(application)
        self._refresh()
        self.connect("close-request", self._close_requested)

    def _read_prefs(self):
        try:
            value = json.loads(self._prefs_path.read_text(encoding="utf-8"))
            return value if isinstance(value, dict) else {}
        except (OSError, ValueError):
            return {}

    def _write_prefs(self):
        directory = self._prefs_path.parent
        try:
            directory.mkdir(parents=True, exist_ok=True, mode=0o700)
            tmp = self._prefs_path.with_suffix(".tmp")
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump({
                    "queue_width": self.queue_width,
                }, handle)
            os.replace(tmp, self._prefs_path)
        except OSError:
            # Read-only home directory must not prevent closing Abskwondo.
            pass

    @staticmethod
    def _heading(label):
        heading = Gtk.Label(label=label, xalign=0)
        heading.add_css_class("section-eyebrow")
        return heading

    @staticmethod
    def _frame_with_box(spacing=6):
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        card.add_css_class("surface-card")
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=spacing)
        card.append(content)
        return card, content

    def _apply_appearance(self, *_args):
        settings = Gtk.Settings.get_default()
        name = (settings.get_property("gtk-theme-name") or "").lower() if settings else ""
        dark = (bool(settings.get_property("gtk-application-prefer-dark-theme"))
                if settings else False) or "dark" in name
        self._css_provider.load_from_data(gtk_stylesheet(dark).encode("utf-8"))

    @staticmethod
    def _text(label, css, wrap=False):
        widget = Gtk.Label(label=label, xalign=0)
        widget.add_css_class(css)
        widget.set_wrap(wrap)
        return widget

    @staticmethod
    def _button(label, css=None):
        button = Gtk.Button(label=label)
        if css:
            button.add_css_class(css)
        return button

    def _set_verdict(self, label, state):
        for cls in ("idle", "verified", "warning", "error"):
            self.verdict.remove_css_class(cls)
        self.verdict.add_css_class(state)
        self.verdict.set_label(label)

    def _create_action(self, name, callback, accelerator=None):
        action = Gio.SimpleAction.new(name, None)
        action.connect("activate", lambda *_: callback())
        self.add_action(action)
        self._menu_actions[name] = action
        if accelerator:
            self.get_application().set_accels_for_action(f"win.{name}", [accelerator])
        return action

    def _build_menus(self, application):
        self._create_action("add_images", self._browse, "<Primary>o")
        self._create_action("save_selected", self._save_selected, "<Primary>s")
        self._create_action("export_zip", self._save_zip, "<Primary><Shift>s")
        self._create_action("remove_selected", self._remove_selected, "Delete")
        self._create_action("clear_queue", self._clear, "<Primary>l")
        self._create_action("rescrub", self._reprocess, "<Primary>r")
        self._create_action("close", self.close, "<Primary>q")
        self._create_action("documentation", self._documentation, "F1")
        self._create_action("shortcuts", self._shortcuts)
        self._create_action("about", self._about)
        for mode in ("original", "jpeg", "png", "webp"):
            self._create_action(f"format_{mode}", lambda value=mode: self._choose_output(value))
        for index, name in enumerate(("metadata", "errors", "activity")):
            self._create_action(f"view_{name}", lambda idx=index: self.inspector_tabs.set_current_page(idx),
                                f"<Primary>{index + 1}")

        file_menu = Gio.Menu()
        file_open = Gio.Menu()
        for label, name in (("Add Images…", "add_images"),
                            ("Save Selected…", "save_selected"),
                            ("Export All as ZIP…", "export_zip")):
            file_open.append(label, f"win.{name}")
        file_menu.append_section(None, file_open)
        file_exit = Gio.Menu()
        file_exit.append("Exit", "win.close")
        file_menu.append_section(None, file_exit)

        images_menu = Gio.Menu()
        images_menu.append("Re-Scrub All", "win.rescrub")
        images_menu.append("Remove Selected", "win.remove_selected")
        images_menu.append("Clear Queue", "win.clear_queue")
        formats_menu = Gio.Menu()
        for label, mode in (("Match Original", "original"), ("JPEG", "jpeg"),
                            ("PNG", "png"), ("WebP", "webp")):
            formats_menu.append(label, f"win.format_{mode}")
        images_menu.append_submenu("Output Format", formats_menu)

        view_menu = Gio.Menu()
        view_menu.append("Metadata & Verification", "win.view_metadata")
        view_menu.append("Errors", "win.view_errors")
        view_menu.append("Activity", "win.view_activity")

        help_menu = Gio.Menu()
        help_menu.append("Documentation", "win.documentation")
        help_menu.append("Keyboard Shortcuts", "win.shortcuts")
        help_menu.append("About Abskwondo", "win.about")
        menubar = Gio.Menu()
        self._menu_models = {"File": file_menu, "Images": images_menu,
                             "View": view_menu, "Help": help_menu}
        for label, menu in (("File", file_menu), ("Images", images_menu),
                            ("View", view_menu), ("Help", help_menu)):
            menubar.append_submenu(label, menu)
        return Gtk.PopoverMenuBar.new_from_model(menubar)

    def _build(self, application):
        self.outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.outer.add_css_class("app-shell")
        for key in ("top", "bottom", "start", "end"):
            getattr(self.outer, f"set_margin_{key}")(16)
        self.set_child(self.outer)
        menubar = self._build_menus(application)
        menubar.add_css_class("app-menubar")
        self.outer.append(menubar)

        # Brand is intentionally informational; both frontends remain offline.
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=13)
        header.set_margin_start(4)
        header.set_margin_end(4)
        logo = Gtk.Image.new_from_file(str(BRAND_MARK))
        logo.set_pixel_size(46)
        header.append(logo)
        brand_text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        brand_text.append(self._text("Abskwondo", "brand-title"))
        brand_text.append(self._text("Knock out metadata", "brand-subtitle"))
        header.append(brand_text)
        spacer = Gtk.Box()
        spacer.set_hexpand(True)
        header.append(spacer)
        header.append(self._text("LOCAL & PRIVATE", "privacy-pill"))
        self.outer.append(header)

        # Import: same click and drag actions, now with a purposeful drop surface.
        source_card, source_box = self._frame_with_box()
        source_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        self.dropbtn = Gtk.Button()
        self.dropbtn.add_css_class("drop-surface")
        self.dropbtn.add_css_class("drop-target-button")
        self.dropbtn.set_hexpand(True)
        self.dropbtn.set_size_request(-1, 75)
        drop_content = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        drop_content.set_margin_start(8)
        drop_content.set_margin_end(8)
        drop_text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        drop_text.set_valign(Gtk.Align.CENTER)
        drop_text.append(self._text("Drop your images here", "drop-title"))
        drop_text.append(self._text("JPEG · PNG · WebP    •    Or click here to browse", "drop-hint", True))
        drop_content.append(drop_text)
        self.dropbtn.set_child(drop_content)
        self.dropbtn.connect("clicked", lambda *_: self._browse())
        drop_target = Gtk.DropTarget.new(GObject.TYPE_NONE, Gdk.DragAction.COPY)
        drop_target.set_gtypes([Gdk.FileList])
        drop_target.connect("drop", self._on_drop)
        self.dropbtn.add_controller(drop_target)
        source_row.append(self.dropbtn)
        self.add_btn = self._button("Add Images…")
        self.add_btn.connect("clicked", lambda *_: self._browse())
        source_row.append(self.add_btn)
        source_box.append(source_row)
        self.outer.append(source_card)

        # Compact cleaning settings directly above the results.
        options_card, options_box = self._frame_with_box()
        options_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        options_row.append(self._heading("CLEANING SETTINGS"))
        options_row.append(self._text("Output", "field-label"))
        self.format_select = Gtk.DropDown.new_from_strings(["Match Original", "JPEG", "PNG", "WebP"])
        self.format_select.connect("notify::selected", self._format_changed)
        options_row.append(self.format_select)
        options_row.append(self._text("Quality", "field-label"))
        self.quality = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 50, 100, 1)
        self.quality.set_value(92)
        self.quality.set_size_request(138, -1)
        self.quality.set_draw_value(True)
        self.quality.connect("value-changed", self._quality_changed)
        options_row.append(self.quality)
        spacer = Gtk.Box()
        spacer.set_hexpand(True)
        options_row.append(spacer)
        self.reprocess_btn = self._button("Re-Scrub All", "quiet-action")
        self.reprocess_btn.connect("clicked", lambda *_: self._reprocess())
        options_row.append(self.reprocess_btn)
        options_box.append(options_row)
        self.outer.append(options_card)

        # The same 0.3 fixed two-panel workspace, given clearer visual hierarchy.
        self.workspace = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        self.workspace.set_wide_handle(True)
        self.workspace.set_hexpand(True)
        self.workspace.set_vexpand(True)
        queue_card, queue_pane = self._frame_with_box(11)
        queue_header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        queue_header.append(self._heading("YOUR IMAGES"))
        self.queue_heading = self._text("0", "count-pill")
        queue_header.append(self.queue_heading)
        queue_pane.append(queue_header)
        listscroll = Gtk.ScrolledWindow()
        listscroll.set_vexpand(True)
        listscroll.set_min_content_width(240)
        self.queue = Gtk.ListBox()
        self.queue.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.queue.connect("row-selected", self._on_selection)
        listscroll.set_child(self.queue)
        queue_pane.append(listscroll)
        queue_actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.remove_btn = self._button("Remove Selected", "quiet-action")
        self.remove_btn.connect("clicked", lambda *_: self._remove_selected())
        queue_actions.append(self.remove_btn)
        self.clear_btn = self._button("Clear Queue", "destructive-action")
        self.clear_btn.connect("clicked", lambda *_: self._clear())
        queue_actions.append(self.clear_btn)
        queue_pane.append(queue_actions)
        self.workspace.set_start_child(queue_card)

        inspect_card, inspector_pane = self._frame_with_box(8)
        inspector_header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        inspector_header.append(self._heading("IMAGE INSPECTOR"))
        spacer = Gtk.Box()
        spacer.set_hexpand(True)
        inspector_header.append(spacer)
        self.verdict = self._text("NO SELECTION", "verdict-pill")
        self._set_verdict("NO SELECTION", "idle")
        inspector_header.append(self.verdict)
        inspector_pane.append(inspector_header)
        self.summary = self._text("Select an image to inspect", "summary-title", True)
        self.summary.set_selectable(True)
        inspector_pane.append(self.summary)
        self.summary_detail = self._text(
            "Original metadata and cleaned-file checks appear here.", "summary-detail", True
        )
        inspector_pane.append(self.summary_detail)
        preview_surface = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        preview_surface.add_css_class("preview-surface")
        preview_surface.set_size_request(-1, 127)
        overlay = Gtk.Overlay()
        self.preview = Gtk.Picture()
        self.preview.set_size_request(250, 112)
        self.preview.set_can_shrink(True)
        self.preview.set_content_fit(Gtk.ContentFit.CONTAIN)
        overlay.set_child(self.preview)
        self.preview_empty = self._text("IMAGE PREVIEW", "preview-placeholder")
        self.preview_empty.set_halign(Gtk.Align.CENTER)
        self.preview_empty.set_valign(Gtk.Align.CENTER)
        overlay.add_overlay(self.preview_empty)
        preview_surface.append(overlay)
        inspector_pane.append(preview_surface)

        self.inspector_tabs = Gtk.Notebook()
        self.inspector_tabs.set_vexpand(True)
        detail_scroll = Gtk.ScrolledWindow()
        self.details = Gtk.TextView()
        self.details.set_editable(False)
        self.details.set_cursor_visible(False)
        self.details.set_monospace(True)
        self.details.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.details.set_left_margin(14)
        self.details.set_right_margin(14)
        self.details.set_top_margin(12)
        self.details.set_bottom_margin(12)
        self.details.set_pixels_above_lines(2)
        detail_scroll.set_child(self.details)
        self.inspector_tabs.append_page(detail_scroll, Gtk.Label(label="Metadata & Verification"))
        self.errors_view = Gtk.TextView()
        self.errors_view.set_editable(False)
        self.errors_view.set_monospace(True)
        self.errors_view.set_cursor_visible(False)
        errors_scroll = Gtk.ScrolledWindow()
        errors_scroll.set_child(self.errors_view)
        self.inspector_tabs.append_page(errors_scroll, Gtk.Label(label="Errors"))
        self.activity_view = Gtk.TextView()
        self.activity_view.set_editable(False)
        self.activity_view.set_monospace(True)
        self.activity_view.set_cursor_visible(False)
        activity_scroll = Gtk.ScrolledWindow()
        activity_scroll.set_child(self.activity_view)
        self.inspector_tabs.append_page(activity_scroll, Gtk.Label(label="Activity"))
        inspector_pane.append(self.inspector_tabs)
        self.workspace.set_end_child(inspect_card)
        self.workspace.set_resize_start_child(False)
        self.workspace.set_resize_end_child(True)
        self.workspace.set_shrink_start_child(False)
        self.workspace.set_shrink_end_child(False)
        self.outer.append(self.workspace)
        GLib.timeout_add(40, self._initial_divider, 0)

        # Export is the visually primary action, not another processing mode.
        footer_card, footer_box = self._frame_with_box()
        footer_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.progress = Gtk.ProgressBar()
        self.progress.set_hexpand(True)
        self.progress.set_show_text(True)
        self.progress.set_text("Ready")
        footer_row.append(self.progress)
        self.save_btn = self._button("Save Selected…")
        self.save_btn.connect("clicked", lambda *_: self._save_selected())
        footer_row.append(self.save_btn)
        self.zip_btn = self._button("Export All as ZIP…", "primary-action")
        self.zip_btn.connect("clicked", lambda *_: self._save_zip())
        footer_row.append(self.zip_btn)
        footer_box.append(footer_row)
        self.outer.append(footer_card)
        self.status = self._text(
            "Ready · cleaning is local · source images are never overwritten", "status-strip", True
        )
        self.status.set_margin_start(5)
        self.outer.append(self.status)

    def _initial_divider(self, attempt):
        if self.workspace.get_allocated_width() < 500:
            if attempt < 8:
                GLib.timeout_add(40, self._initial_divider, attempt + 1)
            return GLib.SOURCE_REMOVE
        self.workspace.set_position(min(self.queue_width, self.workspace.get_allocated_width() - 340))
        return GLib.SOURCE_REMOVE

    def _choose_output(self, mode):
        index = ("original", "jpeg", "png", "webp").index(mode)
        self.format_select.set_selected(index)

    def _documentation(self):
        """Ask the host's default application to open the protected README (F1)."""
        try:
            open_documentation()
        except (OSError, ValueError) as exc:
            self._notify_error(f"Documentation unavailable: {exc}")

    def _shortcut_catalog(self):
        """Read active Gio.MenuModel labels and Gio.Application accelerator mappings."""
        application = self.get_application()

        def collect(model):
            entries = []
            for index in range(model.get_n_items()):
                for link in (Gio.MENU_LINK_SECTION, Gio.MENU_LINK_SUBMENU):
                    child = model.get_item_link(index, link)
                    if child is not None:
                        entries.extend(collect(child))
                action_variant = model.get_item_attribute_value(
                    index, Gio.MENU_ATTRIBUTE_ACTION, GLib.VariantType.new("s"))
                label_variant = model.get_item_attribute_value(
                    index, Gio.MENU_ATTRIBUTE_LABEL, GLib.VariantType.new("s"))
                if action_variant is None or label_variant is None:
                    continue
                action_name = action_variant.get_string()
                if not action_name.startswith("win."):
                    continue
                # Ignore menu items that no longer have a registered window action.
                if action_name[4:] not in self._menu_actions:
                    continue
                for accel in application.get_accels_for_action(action_name):
                    keyval, modifiers = Gtk.accelerator_parse(accel)
                    label = Gtk.accelerator_get_label(keyval, modifiers) if keyval else accel
                    if label:
                        entries.append((label_variant.get_string(), label))
            return entries

        catalog = {name: collect(model) for name, model in self._menu_models.items()}
        return catalog

    def _shortcuts(self):
        """Native GTK4 equivalent of Nuxpad's modeless searchable inventory."""
        if self.shortcuts_dialog is not None:
            self.shortcuts_dialog.present()
            return
        dialog = Gtk.Window(application=self.get_application(), transient_for=self,
                            title="Keyboard Shortcuts — Abskwondo")
        dialog.set_modal(False)
        dialog.set_default_size(700, 560)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        outer.add_css_class("shortcuts-dialog")
        for side in ("start", "end", "top", "bottom"):
            getattr(outer, f"set_margin_{side}")(14)
        dialog.set_child(outer)
        controls = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        search = Gtk.SearchEntry()
        search.set_placeholder_text("Search commands or shortcuts")
        search.set_hexpand(True)
        search.set_tooltip_text("Search keyboard shortcuts")
        controls.append(search)
        menu_label = Gtk.Label(label="Menu:")
        controls.append(menu_label)
        catalog = self._shortcut_catalog()
        categories = ["All", *catalog.keys()]
        dropdown = Gtk.DropDown.new_from_strings(categories)
        dropdown.set_tooltip_text("Shortcut menu")
        controls.append(dropdown)
        outer.append(controls)

        seen = set()
        rows = []
        for menu_name, entries in catalog.items():
            for label, shortcut in entries:
                clean_label = label.replace("_", "").replace("…", "").strip()
                if clean_label and shortcut and (clean_label, shortcut) not in seen:
                    seen.add((clean_label, shortcut))
                    rows.append((menu_name, clean_label, shortcut))
        rows.sort(key=lambda row: row[1].casefold())

        headings = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        headings.add_css_class("shortcuts-heading")
        command_header = Gtk.Label(label="Command", xalign=0)
        command_header.set_hexpand(True)
        shortcut_header = Gtk.Label(label="Shortcut", xalign=0)
        shortcut_header.set_size_request(180, -1)
        for widget in (command_header, shortcut_header):
            headings.append(widget)
        outer.append(headings)
        scroller = Gtk.ScrolledWindow()
        scroller.set_vexpand(True)
        scroller.set_hexpand(True)
        listing = Gtk.ListBox()
        listing.set_selection_mode(Gtk.SelectionMode.SINGLE)
        listing.add_css_class("shortcuts-list")
        scroller.set_child(listing)
        outer.append(scroller)
        no_matches = Gtk.Label(label="No matching shortcuts.")
        no_matches.add_css_class("shortcuts-empty")
        no_matches.set_vexpand(True)
        outer.append(no_matches)
        displayed = []
        for index, (_menu, label, shortcut) in enumerate(rows):
            row = Gtk.ListBoxRow()
            row.add_css_class("shortcuts-row")
            row.add_css_class("shortcuts-even" if index % 2 == 0 else "shortcuts-odd")
            row_content = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            command_label = Gtk.Label(label=label, xalign=0)
            command_label.set_hexpand(True)
            command_label.set_wrap(True)
            shortcut_label = Gtk.Label(label=shortcut, xalign=0)
            shortcut_label.set_size_request(180, -1)
            row_content.append(command_label)
            row_content.append(shortcut_label)
            row.set_child(row_content)
            listing.append(row)
            displayed.append(row)

        def apply_filter(*_unused):
            category = categories[dropdown.get_selected()]
            visible = filtered_shortcuts(rows, category, search.get_text())
            shown = set(visible)
            for item, row in zip(displayed, rows):
                item.set_visible(row in shown)
            scroller.set_visible(bool(visible))
            no_matches.set_visible(not visible)
        search.connect("search-changed", apply_filter)
        dropdown.connect("notify::selected", apply_filter)
        apply_filter()
        button_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        button_row.set_halign(Gtk.Align.END)
        ok = Gtk.Button(label="OK")
        ok.connect("clicked", lambda *_: dialog.close())
        button_row.append(ok)
        outer.append(button_row)
        dialog.connect("close-request", lambda *_: setattr(self, "shortcuts_dialog", None) or False)
        self.shortcuts_dialog = dialog
        dialog.present()
        search.grab_focus()

    def _about(self):
        """Native GTK4 equivalent of the Nuxpad About presentation."""
        if self.about_dialog is not None:
            self.about_dialog.present()
            return

        dialog = Gtk.Window(application=self.get_application(), title="About — Abskwondo", transient_for=self)
        dialog.set_modal(False)
        dialog.set_default_size(640, 480)
        dialog.set_size_request(640, 480)
        layout = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        layout.set_margin_start(24)
        layout.set_margin_end(24)
        layout.set_margin_top(22)
        layout.set_margin_bottom(18)
        dialog.set_child(layout)

        logo = Gtk.Picture.new_for_filename(str(APP_ICON.parent / "abskwondo-about-112.png"))
        logo.set_content_fit(Gtk.ContentFit.CONTAIN)
        logo.set_can_shrink(True)
        logo.set_size_request(112, 112)
        logo.set_halign(Gtk.Align.CENTER)
        layout.append(logo)

        def centred(text, *, markup=False, wrap=False):
            label = Gtk.Label()
            if markup:
                label.set_markup(text)
            else:
                label.set_label(text)
            label.set_xalign(0.5)
            label.set_halign(Gtk.Align.FILL)
            label.set_justify(Gtk.Justification.CENTER)
            label.set_wrap(wrap)
            layout.append(label)
            return label

        centred('<span size="x-large" weight="bold">Abskwondo</span>', markup=True)
        centred(f"Version {__version__}")
        centred("<b>Knock out metadata.</b>", markup=True)
        centred(
            "A lightweight, local JPEG, PNG and WebP image metadata inspector and "
            "cleaner with native Qt and GTK frontends.", wrap=True,
        )

        settings = Gtk.Settings.get_default()
        theme = (settings.get_property("gtk-theme-name") or "").lower() if settings else ""
        dark = (bool(settings.get_property("gtk-application-prefer-dark-theme"))
                if settings else False) or "dark" in theme
        link_hex = "#9cdcfe" if dark else "#0b64a0"
        details = centred(
            f'<a href="https://github.com/pythoine/abskwondo">'
            f'<span foreground="{link_hex}">https://github.com/pythoine/abskwondo</span></a>\n'
            'Built with Python and GTK 4 / PyGObject.\n\n'
            f'Copyright © 2026 Bruno Machado (<a href="https://github.com/brunonlinespace/">'
            f'<span foreground="{link_hex}">brunonlinespace</span></a>)\n'
            'Licensed under the GNU General Public License v3.',
            markup=True, wrap=True,
        )
        details.set_selectable(True)

        spacer = Gtk.Box()
        spacer.set_vexpand(True)
        layout.append(spacer)
        button_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        button_row.set_halign(Gtk.Align.END)
        ok = Gtk.Button(label="OK")
        ok.connect("clicked", lambda *_: dialog.close())
        button_row.append(ok)
        layout.append(button_row)

        def clear_about_dialog(*_args):
            self.about_dialog = None
            return False

        dialog.connect("close-request", clear_about_dialog)
        self.about_dialog = dialog
        dialog.present()

    def _activity(self, message, error=False):
        buffer = self.activity_view.get_buffer()
        buffer.insert(buffer.get_end_iter(), message + "\n")
        if error:
            error_buffer = self.errors_view.get_buffer()
            error_buffer.insert(error_buffer.get_end_iter(), message + "\n")

    def _on_drop(self, _target, value, _x, _y):
        if self.busy or not isinstance(value, Gdk.FileList):
            return False
        paths = [file.get_path() for file in value.get_files()]
        self._add([p for p in paths if p])
        return True

    def _browse(self):
        if self.busy:
            return
        dialog = Gtk.FileChooserNative.new("Add images", self, Gtk.FileChooserAction.OPEN, "_Open", "_Cancel")
        dialog.set_select_multiple(True)
        image_filter = Gtk.FileFilter()
        image_filter.set_name("JPEG, PNG, WebP")
        for pattern in ("*.jpg", "*.jpeg", "*.png", "*.webp", "*.JPG", "*.JPEG", "*.PNG", "*.WEBP"):
            image_filter.add_pattern(pattern)
        dialog.add_filter(image_filter)

        def selected(dlg, response):
            if response == Gtk.ResponseType.ACCEPT:
                model = dlg.get_files()
                paths = [model.get_item(i).get_path() for i in range(model.get_n_items())]
                self._add([p for p in paths if p])
            dlg.destroy()

        dialog.connect("response", selected)
        dialog.show()

    def _add(self, paths):
        if not paths or self.busy:
            return
        new = [QueueEntry(Path(p).expanduser()) for p in paths]
        self.entries.extend(new)
        self._activity(f"Added {len(new)} image(s) to queue")
        self._refresh(select_uid=new[0].uid)
        self._start(new)

    def _selected(self):
        row = self.queue.get_selected_row()
        uid = self._rows.get(row) if row else None
        return next((e for e in self.entries if e.uid == uid), None)

    def _output_choice(self):
        return ("original", "jpeg", "png", "webp")[self.format_select.get_selected()]

    def _start(self, entries):
        if self.busy or not entries:
            return
        self._cancel_quality_timer()
        self.busy = True
        self._processed = 0
        self._total = len(entries)
        self.progress.set_fraction(0)
        self.progress.set_text(f"0 / {self._total} images")
        for entry in entries:
            entry.result = None
            entry.error = ""
        work = [(e.uid, e.path) for e in entries]
        output, quality = self._output_choice(), round(self.quality.get_value())
        self._refresh()
        self.status.set_label(f"Processing {len(work)} image(s)…")

        def process_batch():
            for uid, path in work:
                try:
                    result = process_file(path, output, quality)
                    GLib.idle_add(self._completed, uid, result, "")
                except Exception as exc:
                    GLib.idle_add(self._completed, uid, None, str(exc))
            GLib.idle_add(self._finished)

        self.executor.submit(process_batch)

    def _completed(self, uid, result, error):
        entry = next((e for e in self.entries if e.uid == uid), None)
        if entry:
            entry.result, entry.error = result, error
            self._activity(f"{entry.path.name}: {'Error — ' + error if error else entry.display_status}", bool(error))
        self._processed += 1
        self.progress.set_fraction(self._processed / max(1, self._total))
        self.progress.set_text(f"{self._processed} / {self._total} images")
        self._refresh()
        return GLib.SOURCE_REMOVE

    def _finished(self):
        self.busy = False
        self._refresh()
        errors = sum(bool(e.error) for e in self.entries)
        self.progress.set_text(f"Finished · {self._processed} processed · {errors} error(s)")
        self.status.set_label(f"Finished · {errors} error(s) · originals unchanged")
        return GLib.SOURCE_REMOVE

    def _reprocess(self):
        if not self.busy:
            self._start(self.entries)

    def _format_changed(self, *_args):
        if self.entries and not self.busy:
            self._reprocess()

    def _cancel_quality_timer(self):
        if self._quality_timer:
            GLib.source_remove(self._quality_timer)
            self._quality_timer = 0

    def _quality_changed(self, *_args):
        self._cancel_quality_timer()
        if self.entries and not self.busy:
            self._quality_timer = GLib.timeout_add(450, self._apply_quality)

    def _apply_quality(self):
        self._quality_timer = 0
        self._reprocess()
        return GLib.SOURCE_REMOVE

    def _refresh(self, select_uid=None):
        chosen = select_uid or (self._selected().uid if self._selected() else None)
        self.queue_heading.set_label(str(len(self.entries)))
        self._refreshing = True
        while (child := self.queue.get_first_child()) is not None:
            self.queue.remove(child)
        self._rows.clear()
        chosen_row = None
        first = None
        for entry in self.entries:
            row = Gtk.ListBoxRow()
            row.set_selectable(True)
            body = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=11)
            body.set_margin_top(9)
            body.set_margin_bottom(9)
            body.set_margin_start(10)
            body.set_margin_end(10)
            copy = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            copy.set_hexpand(True)
            label = self._text(entry.path.name, "file-name")
            label.set_ellipsize(Pango.EllipsizeMode.END)
            label.set_max_width_chars(36)
            copy.append(label)
            detail = self._text(entry.display_status, "file-state", True)
            if entry.error:
                detail.add_css_class("error")
            elif entry.result:
                detail.add_css_class("verified" if entry.result.verified_clean else "warning")
            copy.append(detail)
            body.append(copy)
            row.set_child(body)
            self.queue.append(row)
            self._rows[row] = entry.uid
            first = first or row
            if entry.uid == chosen:
                chosen_row = row
        if chosen_row or first:
            self.queue.select_row(chosen_row or first)
        self._refreshing = False
        self.add_btn.set_sensitive(not self.busy)
        self.dropbtn.set_sensitive(not self.busy)
        self.clear_btn.set_sensitive(bool(self.entries) and not self.busy)
        self.format_select.set_sensitive(not self.busy)
        self.quality.set_sensitive(not self.busy)
        for mode in ("original", "jpeg", "png", "webp"):
            self._menu_actions[f"format_{mode}"].set_enabled(not self.busy)
        self.reprocess_btn.set_sensitive(bool(self.entries) and not self.busy)
        self.zip_btn.set_sensitive(any(e.result for e in self.entries) and not self.busy)
        selected = self._selected()
        self.save_btn.set_sensitive(bool(selected and selected.result) and not self.busy)
        self.remove_btn.set_sensitive(bool(selected) and not self.busy)
        for name, enabled in (
            ("add_images", not self.busy),
            ("save_selected", bool(selected and selected.result) and not self.busy),
            ("export_zip", any(e.result for e in self.entries) and not self.busy),
            ("remove_selected", bool(selected) and not self.busy),
            ("clear_queue", bool(self.entries) and not self.busy),
            ("rescrub", bool(self.entries) and not self.busy),
        ):
            self._menu_actions[name].set_enabled(enabled)
        self._show_details()

    def _on_selection(self, *_args):
        if not self._refreshing:
            selected = self._selected()
            self.save_btn.set_sensitive(bool(selected and selected.result) and not self.busy)
            self.remove_btn.set_sensitive(bool(selected) and not self.busy)
            self._menu_actions["save_selected"].set_enabled(bool(selected and selected.result) and not self.busy)
            self._menu_actions["remove_selected"].set_enabled(bool(selected) and not self.busy)
            self._show_details()

    def _show_details(self):
        self.preview.set_filename(None)
        self.preview_empty.set_visible(True)
        entry = self._selected()
        buffer = self.details.get_buffer()
        if not entry:
            self.summary.set_label("Select an image to inspect")
            self.summary_detail.set_label("Original metadata and cleaned-file checks appear here.")
            self.preview_empty.set_label("IMAGE PREVIEW")
            self._set_verdict("NO SELECTION", "idle")
            buffer.set_text("")
            return
        self.summary.set_label(entry.path.name)
        if entry.error:
            self.summary_detail.set_label(f"Error: {entry.error}")
            self.preview_empty.set_label("PREVIEW UNAVAILABLE")
            self._set_verdict("ERROR", "error")
            buffer.set_text("")
            return
        if not entry.result:
            self.summary_detail.set_label("Processing…")
            self.preview_empty.set_label("PROCESSING IMAGE")
            self._set_verdict("PROCESSING", "idle")
            buffer.set_text("")
            return
        result = entry.result
        self.preview.set_filename(str(entry.path))
        self.preview_empty.set_visible(False)
        self.summary_detail.set_label(
            f"{result.original.dimensions[0]} × {result.original.dimensions[1]} px   ·   {result.size_label}"
        )
        self._set_verdict(
            "✓  VERIFIED CLEAN" if result.verified_clean else "!  CHECK RESULTS",
            "verified" if result.verified_clean else "warning",
        )
        # Same inspection_lines values, but readable grouped text instead of a wall of text.
        buffer.set_text("")
        tags = buffer.get_tag_table()
        head_tag = tags.lookup("group-heading") or buffer.create_tag(
            "group-heading", weight=Pango.Weight.BOLD, foreground="#399f91",
            pixels_above_lines=9, pixels_below_lines=4,
        )
        key_tag = tags.lookup("meta-key") or buffer.create_tag(
            "meta-key", weight=Pango.Weight.SEMIBOLD,
        )
        last_group = None
        for group, key, value in inspection_lines(result):
            if group != last_group:
                buffer.insert_with_tags(buffer.get_end_iter(), ("\n" if last_group else "") + group.upper() + "\n", head_tag)
                last_group = group
            buffer.insert_with_tags(buffer.get_end_iter(), f"{key}:  ", key_tag)
            buffer.insert(buffer.get_end_iter(), f"{value}\n")

    def _remove_selected(self):
        if self.busy:
            return
        entry = self._selected()
        if entry:
            self.entries.remove(entry)
            self._activity(f"Removed {entry.path.name} from queue")
            self._refresh()

    def _clear(self):
        if not self.busy:
            self._cancel_quality_timer()
            self.entries.clear()
            self.progress.set_fraction(0)
            self.progress.set_text("Ready")
            self._activity("Queue cleared")
            self._refresh()

    def _choose_save(self, suggested, callback, title, file_pattern):
        dialog = Gtk.FileChooserNative.new(title, self, Gtk.FileChooserAction.SAVE, "_Save", "_Cancel")
        dialog.set_current_name(suggested)
        flt = Gtk.FileFilter()
        flt.set_name(file_pattern)
        flt.add_pattern(file_pattern)
        dialog.add_filter(flt)

        def answered(dlg, response):
            if response == Gtk.ResponseType.ACCEPT:
                file = dlg.get_file()
                path = file.get_path() if file else None
                if path:
                    self._confirm_replace(Path(path), callback)
            dlg.destroy()

        dialog.connect("response", answered)
        dialog.show()

    def _confirm_replace(self, destination, callback):
        if not destination.exists():
            callback(destination)
            return
        dialog = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.QUESTION,
                                   buttons=Gtk.ButtonsType.YES_NO, text=f"Replace existing file?\n{destination}")

        def response(dlg, answer):
            dlg.destroy()
            if answer == Gtk.ResponseType.YES:
                callback(destination)

        dialog.connect("response", response)
        dialog.present()

    def _notify_error(self, message):
        self.status.set_label("Error: " + str(message))
        self._activity(f"Error: {message}", True)
        dialog = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.ERROR,
                                   buttons=Gtk.ButtonsType.CLOSE, text=str(message))
        dialog.connect("response", lambda dlg, *_: dlg.destroy())
        dialog.present()

    def _save_selected(self):
        entry = self._selected()
        if self.busy or entry is None or entry.result is None:
            return
        result = entry.result

        def do_save(destination):
            try:
                safe_export(result, destination)
                self.status.set_label(f"Saved: {destination}")
                self._activity(f"Saved {destination}")
            except Exception as exc:
                self._notify_error(exc)

        self._choose_save(result.clean_name, do_save, "Save cleaned image", f"*.{IMAGE_FORMATS[result.clean_format]}")

    def _save_zip(self):
        if self.busy:
            return
        results = [e.result for e in self.entries if e.result is not None]
        if not results:
            return

        def do_save(destination):
            try:
                export_zip(results, destination)
                self.status.set_label(f"Exported {len(results)} image(s): {destination}")
                self._activity(f"Exported {len(results)} cleaned images to {destination}")
            except Exception as exc:
                self._notify_error(exc)

        self._choose_save("abskwondo-cleaned.zip", do_save, "Export cleaned images", "*.zip")

    def _close_requested(self, *_args):
        if self.busy:
            self.status.set_label("Processing is running. Close when the batch has finished.")
            return True
        self._cancel_quality_timer()
        width = self.workspace.get_position()
        if width >= 260:
            self.queue_width = width
        self._write_prefs()
        self.executor.shutdown(wait=False, cancel_futures=True)
        return False


class AbskwondoApplication(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="io.github.brunonlinespace.Abskwondo")

    def do_activate(self):
        window = self.props.active_window
        if window is None:
            window = MainWindow(self)
        window.present()


def main():
    return AbskwondoApplication().run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
