"""Release 0.1.4 packaging/source checks (no GUI toolkit required)."""
import json
from pathlib import Path
import subprocess
import sys
import tomllib

from abskwondo import __version__

PROJECT = Path(__file__).resolve().parents[2]

def test_source_root_and_version():
    assert sorted(p.name for p in PROJECT.iterdir()
                  if p.name not in {".pytest_cache", "__pycache__", "build", "dist"}
                  and not p.name.endswith(".egg-info")) == [
        "LICENSE", "README.md", "abskwondo", "main.py", "pyproject.toml",
        "suite-pythoine-component.json",
    ]
    assert __version__ == "0.1.4"
    project = tomllib.loads((PROJECT / "pyproject.toml").read_text())
    assert project["project"]["version"] == "0.1.4"
    assert project["tool"]["setuptools"]["packages"]["find"]["namespaces"] is False
    patterns = project["tool"]["setuptools"]["package-data"]["abskwondo"]
    assert "assets/hicolor/*/apps/*.png" in patterns
    assert "assets/branding/*.png" in patterns
    assert project["project"]["scripts"] == {
        "abskwondo-qt": "abskwondo.qt_gui:main",
        "abskwondo-gtk": "abskwondo.gtk_gui:main",
    }

def test_manifest_and_icon():
    manifest = json.loads((PROJECT / "suite-pythoine-component.json").read_text())
    assert manifest["id"] == "abskwondo"
    assert manifest["version"] == "0.1.4"
    assert manifest["portable_command"] == ["main.py"]
    assert manifest["extensions"] == []
    assert manifest["capabilities"] == {"routing":False,"open":False,"create":False}
    icon = PROJECT / manifest["icon"]
    assert icon.is_file() and icon.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"

def test_root_launcher_without_optional_gui_installed():
    for args, expected in [("--version", "Abskwondo 0.1.4"), ("--help", "--gtk")]:
        p = subprocess.run([sys.executable,"main.py",args],cwd=PROJECT,
                           text=True,capture_output=True,timeout=15)
        assert p.returncode == 0, (p.stderr,p.stdout)
        assert expected in p.stdout


def test_canonical_version_from_foreign_working_directory_without_gui_or_side_effects(tmp_path):
    import os
    import stat
    assert (PROJECT / "main.py").stat().st_mode & stat.S_IXUSR
    foreign_cwd = tmp_path / "another folder — тест"
    foreign_cwd.mkdir()
    home = tmp_path / "isolated home"
    home.mkdir()
    env = os.environ.copy()
    env["HOME"] = str(home)
    env["XDG_CONFIG_HOME"] = str(home / "config")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env.pop("PYTHONPATH", None)
    p = subprocess.run([sys.executable, "-S", str(PROJECT / "main.py"), "--version"],
                       cwd=foreign_cwd, env=env, text=True,
                       capture_output=True, timeout=15)
    assert p.returncode == 0, (p.stdout, p.stderr)
    assert p.stdout == "Abskwondo 0.1.4\n"
    assert p.stderr == ""
    assert not list(home.iterdir())
    assert not list(foreign_cwd.iterdir())


def test_native_identity_and_existing_features_are_preserved():
    manifest = json.loads((PROJECT / 'suite-pythoine-component.json').read_text())
    gtk_source = (PROJECT / 'abskwondo/gtk_gui.py').read_text()
    qt_source = (PROJECT / 'abskwondo/qt_gui.py').read_text()
    assert manifest['desktop_id'] == 'abskwondo'
    assert manifest['appstream_id'] == 'io.github.brunonlinespace.Abskwondo'
    assert 'application_id="io.github.brunonlinespace.Abskwondo"' in gtk_source
    assert manifest['component_kind'] == 'extension'
    assert 'QSettings(' in qt_source
    assert 'abskwondo-qt' in qt_source


def test_application_owns_native_styles_and_all_artwork():
    import hashlib
    pkg = PROJECT / 'abskwondo'
    sources = '\n'.join(f.read_text(encoding='utf-8') for f in pkg.glob('*.py'))
    assert 'APPIMAGE_THEME' not in sources
    assert 'packaging/appimage/styles' not in sources
    assert 'factory/' not in sources
    art = pkg / 'assets/branding/abskwondo-roundel-original.png'
    assert hashlib.sha256(art.read_bytes()).hexdigest() == (
        '950352234e96878c2a37e611c4830efc516a923be8c94dd510fd21dc12e96cd6'
    )


def test_authoritative_distribution_identity_and_application_license():
    import hashlib
    manifest = json.loads((PROJECT / "suite-pythoine-component.json").read_text())
    project = tomllib.loads((PROJECT / "pyproject.toml").read_text())
    assert manifest["publisher"] == manifest["publisher_id"] == "brunonlinespace"
    assert manifest["repository"] == project["project"]["urls"]["Repository"] == (
        "https://github.com/pythoine/abskwondo"
    )
    assert manifest["license"] == project["project"]["license"] == "GPL-3.0-only"
    assert project["project"]["license-files"] == ["LICENSE"]
    assert "LICENSE" not in project["tool"]["setuptools"]["package-data"]["abskwondo"]
    license_text = (PROJECT / "LICENSE").read_text(encoding="utf-8")
    assert "GNU GENERAL PUBLIC LICENSE" in license_text
    assert "Version 3, 29 June 2007" in license_text
    assert not (PROJECT / "abskwondo/assets/commands").exists()
    assert not (PROJECT / "abskwondo/requirements.txt").exists()
    assert not (PROJECT / "abskwondo/docs/archive/COMMAND_ICONS_0.1.0_NOTICE.md").exists()


def test_official_abskwondo_rebrand_and_tagline():
    from abskwondo.appearance import APP_ICON, BRAND_MARK
    import hashlib
    manifest = json.loads((PROJECT / "suite-pythoine-component.json").read_text())
    assert manifest["name"] == "Abskwondo"
    assert manifest["tagline"] == "Knock out metadata"
    assert manifest["publisher"] == manifest["publisher_id"] == "brunonlinespace"
    assert manifest["repository"] == "https://github.com/pythoine/abskwondo"
    assert manifest["appstream_id"] == "io.github.brunonlinespace.Abskwondo"
    assert hashlib.sha256(APP_ICON.read_bytes()).hexdigest() == "950352234e96878c2a37e611c4830efc516a923be8c94dd510fd21dc12e96cd6"
    assert BRAND_MARK.is_file()
    assert "Knock out metadata" in (PROJECT / "abskwondo/qt_gui.py").read_text()
    assert "Knock out metadata" in (PROJECT / "abskwondo/gtk_gui.py").read_text()
