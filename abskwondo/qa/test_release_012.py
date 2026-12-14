"""0.1.2/0.1.4 regression tests: README lock, F1 documentation, live Qt/GTK inventories.

Dependency-free static checks supplement core tests; interactive Qt/GTK launch is
required for native acceptance in a Fedora environment with the toolkits.
"""
from __future__ import annotations

import ast
from pathlib import Path
import hashlib
import re
import tomllib

from abskwondo.documentation import documentation_path, host_documentation_path
from abskwondo.shortcut_search import shortcut_tokens, shortcut_query_matches, filtered_shortcuts

PROJECT = Path(__file__).resolve().parents[2]
PACKAGE = PROJECT / 'abskwondo'
BASE_README_SHA256 = '1ab9093653408296a50890d99a5798cd2fcb7f1cb5d7836acc5fdd1cfb8d52b9'


def _method(name: str, source: str) -> str:
    tree = ast.parse(source)
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'MainWindow')
    node = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == name)
    return ast.get_source_segment(source, node)


def _restore_authorised_readme_changes(blob: bytes) -> bytes:
    blob = blob.replace(b"Current release: **0.1.4**", b"Current release: **0.1.3**")
    blob = blob.replace(b"https://github.com/pythoine/abskwondo", b"https://github.com/suite-pythoine/abskwondo")
    blob = blob.replace(
        b"Published by **brunonlinespace**. See the root `LICENSE` for the full application licence.",
        b"Published by **brunonlinespace**. See `abskwondo/LICENSE` for the full application licence. "
        b"The retired command-icon bundle from 0.1.0 is documented in "
        b"`abskwondo/docs/archive/COMMAND_ICONS_0.1.0_NOTICE.md`; its original assets remain in the historical 0.1.0 release.",
    )
    blob = blob.replace(
        b"- Suite Pythoine: <https://github.com/pythoine/suite>\n- Publisher: <https://github.com/brunonlinespace/>",
        b"- GitHub profile: <https://github.com/brunonlinespace/>",
    )
    return blob


def test_root_readme_lock_limits_changes_to_user_approved_spans():
    current = (PROJECT / 'README.md').read_bytes()
    assert current.count(b'Current release: **0.1.4**') == 1
    assert hashlib.sha256(_restore_authorised_readme_changes(current)).hexdigest() == BASE_README_SHA256
    assert (PACKAGE / 'docs/README.md').read_bytes() == current
    assert documentation_path() == PROJECT / 'README.md'
    package_data = tomllib.loads((PROJECT / 'pyproject.toml').read_text())
    assert 'docs/README.md' in package_data['tool']['setuptools']['package-data']['abskwondo']


def test_readme_lock_does_not_accept_other_edits():
    mutated = (PROJECT / 'README.md').read_bytes().replace(b'Knock out metadata.', b'Hello world.')
    assert hashlib.sha256(_restore_authorised_readme_changes(mutated)).hexdigest() != BASE_README_SHA256


def test_f1_documentation_menu_opens_host_default_no_embedded_reader():
    qt = (PACKAGE / 'qt_gui.py').read_text()
    gtk = (PACKAGE / 'gtk_gui.py').read_text()
    for source in (qt, gtk):
        assert source.index('"Documentation"') < source.index('"Keyboard Shortcuts"')
        assert '"F1"' in source
        assert 'open_documentation()' in _method('_documentation', source)
        assert 'documentation_dialog' not in source
        assert 'read_documentation()' not in source
    qt_open = _method('_documentation', qt)
    gtk_open = _method('_documentation', gtk)
    assert 'QTextBrowser' not in qt and 'setMarkdown(' not in qt_open
    assert 'Gtk.TextView()' not in gtk_open
    assert 'self._action("Documentation", self._documentation, "F1")' in qt
    assert 'self._create_action("documentation", self._documentation, "F1")' in gtk
    assert 'help_menu.append("Documentation", "win.documentation")' in gtk


def test_nuxpad_style_live_qt_catalog_and_dialog():
    source = (PACKAGE / 'qt_gui.py').read_text()
    collector = _method('_shortcut_catalog', source)
    dialog = _method('_shortcuts', source)
    for required in ('menu.actions()', 'action.menu()', 'action.shortcut()',
                     'QKeySequence.SequenceFormat.NativeText', 'self.file_menu',
                     'self.images_menu', 'self.view_menu', 'self.help_menu'):
        assert required in collector
    for required in ('QDialog(self)', 'dialog.resize(700, 560)',
                     'QLineEdit(dialog)', 'QComboBox(dialog)',
                     'QTableWidget(', 'setAlternatingRowColors(True)',
                     '["Command", "Shortcut"]', 'setRowHidden(',
                     'No matching shortcuts.', 'shortcuts_dialog is not None',
                     'setModal(False)', 'shortcut_query_matches', 'setFocus('):
        assert required in dialog
    assert 'QMessageBox.information(' not in dialog
    assert 'shortcut_qt_stylesheet(dark)' in dialog


def test_nuxpad_style_live_gtk_catalog_and_dialog():
    source = (PACKAGE / 'gtk_gui.py').read_text()
    collector = _method('_shortcut_catalog', source)
    dialog = _method('_shortcuts', source)
    for required in ('self._menu_models', 'get_n_items()', 'Gio.MENU_LINK_SUBMENU',
                     'Gio.MENU_LINK_SECTION', 'Gio.MENU_ATTRIBUTE_ACTION',
                     'get_accels_for_action(', 'Gtk.accelerator_parse(',
                     'Gtk.accelerator_get_label('):
        assert required in collector
    for required in ('Gtk.SearchEntry()', 'Gtk.DropDown.new_from_strings(categories)',
                     'Gtk.ListBox()', 'Gtk.ListBoxRow()', 'Gtk.ScrolledWindow()',
                     'No matching shortcuts.', 'shortcuts_dialog is not None',
                     'set_modal(False)', 'filtered_shortcuts(', 'Gtk.Button(label="OK")',
                     'search.grab_focus()', 'shortcuts-even', 'shortcuts-odd'):
        assert required in dialog
    assert 'Gtk.MessageDialog(' not in dialog
    assert 'self._menu_models = ' in source
    from abskwondo.appearance import qt_stylesheet, gtk_stylesheet, shortcut_qt_stylesheet
    for dark in (True, False):
        assert 'keyboardShortcutsDialog' in shortcut_qt_stylesheet(dark)
        assert 'shortcuts-even' in gtk_stylesheet(dark)
        assert '#54ddbe' in qt_stylesheet(True)
        assert '#087e72' in gtk_stylesheet(False)


def test_modifier_aliases_order_and_real_actions_filtering():
    shortcut = shortcut_tokens('Ctrl+Shift+S')
    for query in ('Ctrl+Shift+S', 'Control+S+Shift', 'shift control s', 'SHIFT+CTRL+S'):
        assert shortcut_query_matches(query, shortcut)
    rows = [('File', 'Export All as ZIP', 'Ctrl+Shift+S'),
            ('Help', 'Documentation', 'F1'),
            ('View', 'Errors', 'Ctrl+2')]
    assert filtered_shortcuts(rows, 'All', 'Ctrl+Shift+S') == rows[:1]
    assert filtered_shortcuts(rows, 'Help', '') == rows[1:2]
    assert filtered_shortcuts(rows, 'All', 'F1') == rows[1:2]
    assert filtered_shortcuts(rows, 'Images', 'export') == []
    assert filtered_shortcuts(rows, 'All', 'documentation') == rows[1:2]


def test_cleaning_engine_and_approved_mark_still_identical_to_011():
    known = {
        'core.py': '13002b01d9c3a7083dae2dd29805e4b3d1ef574a390b08a98c33a32c75e13d54',
        'gui_common.py': '630d85f4232ef51b211b2d7b04a9c6776dc5755a8b74bd2edccb5cfd6e856242',
        'assets/branding/abskwondo-roundel-original.png':
            '950352234e96878c2a37e611c4830efc516a923be8c94dd510fd21dc12e96cd6',
    }
    for relative, digest in known.items():
        assert hashlib.sha256((PACKAGE / relative).read_bytes()).hexdigest() == digest
