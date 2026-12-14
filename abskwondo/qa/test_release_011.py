"""0.1.1 scoped UI and About parity checks without optional Qt/GTK libraries."""
import ast
import hashlib
from pathlib import Path
import re
import tomllib
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "abskwondo"
QT = (PACKAGE / "qt_gui.py").read_text(encoding="utf-8")
GTK = (PACKAGE / "gtk_gui.py").read_text(encoding="utf-8")


def _method(source, method):
    tree = ast.parse(source)
    cls = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "MainWindow")
    target = next(node for node in cls.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == method)
    return ast.get_source_segment(source, target)


def test_original_readme_exactly_archived():
    archive = PACKAGE / "docs/archive/README-0.1.0-original.md"
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == "815d781a951682357945cfdb926f4fb5dd2e45834799d78ac86101f03ee53993"
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "Current release: **0.1.4**" in readme
    assert "https://github.com/pythoine/abskwondo" in readme
    assert "Knock out metadata." in readme
    assert "brunonlinespace" in readme
    assert "GPL-3.0-only" in readme
    assert "text-only menu and command actions" in readme


def test_all_command_icons_removed_while_brand_and_previews_remain():
    assert not (PACKAGE / "assets/commands").exists()
    assert not (PACKAGE / "docs/archive/COMMAND_ICONS_0.1.0_NOTICE.md").exists()
    assert "ICON_BASE" not in QT and "setIcon(" not in QT
    assert "QStyle.StandardPixmap" not in QT
    assert "setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)" in QT
    assert "new_from_icon_name" not in GTK
    assert "dropGlyph" not in QT and "drop-glyph" not in GTK
    assert '"LOCAL & PRIVATE"' in QT and '"LOCAL & PRIVATE"' in GTK
    assert "setPixmap(QIcon(str(BRAND_MARK))" in QT
    assert "Gtk.Image.new_from_file(str(BRAND_MARK))" in GTK
    assert "self.preview" in QT and "self.preview" in GTK
    toml = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert not any("commands" in pattern for pattern in toml["tool"]["setuptools"]["package-data"]["abskwondo"])


def test_nuxpad_about_dialog_content_and_structure():
    qt = _method(QT, "_about")
    gtk = _method(GTK, "_about")
    for source in (qt, gtk):
        expected = ["About — Abskwondo", "Abskwondo", "Version {__version__}",
                    "Knock out metadata.", "JPEG, PNG and WebP", "github.com/pythoine/abskwondo",
                    "Copyright © 2026 Bruno Machado", "github.com/brunonlinespace/",
                    "Licensed under the GNU General Public License v3."]
        for part in expected:
            assert part in source, part
        assert "640, 480" in source
        assert "112, 112" in source
        assert "24" in source and "22" in source and "18" in source
        assert "about_dialog is not None" in source
        assert "self.about_dialog = None" in source
        assert "or later" not in source
        assert "Chicago95" not in source and "Raleigh" not in source
        assert "configuration" not in source.lower()
        # Two URLs: repo and profile. The author name and parentheses are OUTSIDE the profile anchor.
        assert source.count('href=') == 2
        assert not re.search(r'<a[^>]*>Bruno Machado', source)
    assert "QDialog(self)" in qt and "QDialogButtonBox.StandardButton.Ok" in qt
    assert 'Gtk.Button(label="OK")' in gtk
    assert "dialog.setModal(False)" in qt
    assert "dialog.setMinimumSize(640, 480)" in qt
    assert "dialog.resize(640, 480)" in qt
    assert "layout.setContentsMargins(24, 22, 24, 18)" in qt
    assert "layout.setSpacing(10)" in qt
    assert "Qt.TransformationMode.SmoothTransformation" in qt
    assert "Built with Python and PySide6." in qt
    assert "details.setOpenExternalLinks(True)" in qt
    assert '"#9cdcfe" if dark else "#0b64a0"' in qt
    assert "Gtk.Window(application=self.get_application()" in gtk and "dialog.set_modal(False)" in gtk
    assert "dialog.set_default_size(640, 480)" in gtk
    assert "dialog.set_size_request(640, 480)" in gtk
    assert "Gtk.Picture.new_for_filename" in gtk
    assert "Built with Python and GTK 4 / PyGObject." in gtk
    assert "set_markup" in gtk and "dialog.connect(\"close-request\"" in gtk
    assert '"#9cdcfe" if dark else "#0b64a0"' in gtk


def test_about_mark_is_derived_roundel_not_an_alternative_design():
    with Image.open(PACKAGE / "assets/branding/abskwondo-about-112.png") as im:
        assert im.mode == "RGBA" and im.size == (112,112)
        assert im.getpixel((0,0))[3] == 0
    assert "abskwondo-about-112.png" in GTK


def test_unchanged_core_and_queue_fingerprints():
    expected = {
        "core.py": "13002b01d9c3a7083dae2dd29805e4b3d1ef574a390b08a98c33a32c75e13d54",
        "gui_common.py": "630d85f4232ef51b211b2d7b04a9c6776dc5755a8b74bd2edccb5cfd6e856242",
    }
    for filename, digest in expected.items():
        assert hashlib.sha256((PACKAGE / filename).read_bytes()).hexdigest() == digest
