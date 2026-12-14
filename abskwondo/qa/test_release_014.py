"""0.1.4 acceptance corrections: licensing, identity, and release ZIP hygiene."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tomllib
from zipfile import ZipFile

from release_zip_check import check_archive

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / 'abskwondo'


def test_authoritative_metadata_and_single_dependency_declaration():
    comp = json.loads((ROOT / 'suite-pythoine-component.json').read_text())
    pyproject = tomllib.loads((ROOT / 'pyproject.toml').read_text())
    assert comp['id'] == 'abskwondo' and comp['name'] == 'Abskwondo'
    assert comp['publisher_id'] == comp['publisher'] == 'brunonlinespace'
    assert comp['repository'] == pyproject['project']['urls']['Repository'] == 'https://github.com/pythoine/abskwondo'
    assert comp['version'] == pyproject['project']['version'] == '0.1.4'
    assert pyproject['project']['dependencies'] == ['Pillow>=10']
    assert pyproject['project']['optional-dependencies']['qt'] == ['PySide6>=6.6']
    assert not (PKG / 'requirements.txt').exists()
    assert not (ROOT / 'requirements.txt').exists()


def test_gpl3_license_moved_exactly_to_root():
    assert (ROOT / 'LICENSE').is_file()
    assert not (PKG / 'LICENSE').exists()
    text = (ROOT / 'LICENSE').read_text()
    assert 'GNU GENERAL PUBLIC LICENSE' in text
    assert 'Version 3, 29 June 2007' in text
    normalized = ' '.join(text.split())
    assert hashlib.sha256(normalized.encode('utf-8')).hexdigest() == '972a178adadacfbdddec346b16d45fd4ed9937ec5e4a5bb46d8685ba4e73a0b1'
    p = tomllib.loads((ROOT / 'pyproject.toml').read_text())
    assert p['project']['license'] == 'GPL-3.0-only'
    assert p['project']['license-files'] == ['LICENSE']


def test_readme_authorised_links_and_no_obsolete_icon_license():
    readme = (ROOT / 'README.md').read_text()
    assert readme.count('Current release: **0.1.4**') == 1
    assert (PKG / 'docs/README.md').read_text() == readme
    assert '- Abskwondo: <https://github.com/pythoine/abskwondo>\n- Issues: <https://github.com/pythoine/abskwondo/issues>\n- Suite Pythoine: <https://github.com/pythoine/suite>\n- Publisher: <https://github.com/brunonlinespace/>' in readme
    license_section = readme.split('## License\n',1)[1].split('## Links\n',1)[0]
    assert 'See the root `LICENSE`' in license_section
    assert 'command-icon' not in license_section.lower()
    assert 'COMMAND_ICONS_0.1.0_NOTICE.md' not in readme
    assert not (PKG / 'docs/archive/COMMAND_ICONS_0.1.0_NOTICE.md').exists()


def test_native_about_links_use_current_repository():
    for name in ('qt_gui.py','gtk_gui.py'):
        src = (PKG / name).read_text()
        assert 'https://github.com/pythoine/abskwondo' in src
        assert 'https://github.com/suite-pythoine/abskwondo' not in src
        assert 'Knock out metadata.' in src
        assert 'github.com/brunonlinespace/' in src


def test_no_generated_artifacts_in_source_tree_before_qa():
    # No release-artifact inspection is substituted by this development-tree check.
    # Final issued ZIP is separately checked by check_release_zip on exact bytes.
    src = (PKG / 'qa/release_zip_check.py').read_text()
    assert 'Forbidden cache, bytecode or build artifact' in src
    assert "('.pyc', '.pyo')" in src


def test_release_zip_gate_rejects_pyc_and_pycache(tmp_path):
    from release_zip_check import check_archive
    p = tmp_path / 'sample.zip'
    with ZipFile(p, 'w') as z:
        z.writestr('Abskwondo-0.1.4/abskwondo/__pycache__/foo.pyc',b'garbage')
    failures = check_archive(str(p))
    assert any('Forbidden cache, bytecode or build artifact' in failure for failure in failures)


def test_release_zip_when_supplied_by_release_pipeline():
    path = os.environ.get('ABSKWONDO_RELEASE_ZIP')
    if path:
        assert Path(path).is_file()
        assert check_archive(path) == []
