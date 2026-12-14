"""0.1.4: host-native F1 documentation, including AppImage runtime isolation."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import subprocess
from unittest.mock import patch

import pytest

from abskwondo.documentation import (
    documentation_path, host_documentation_path, host_environment, open_documentation,
)

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / "abskwondo"
BASE_README_013 = "1ab9093653408296a50890d99a5798cd2fcb7f1cb5d7836acc5fdd1cfb8d52b9"


def test_root_readme_approved_014_changes_and_bundled_copy():
    from test_release_012 import _restore_authorised_readme_changes
    doc = (ROOT / "README.md").read_bytes()
    assert doc.count(b"Current release: **0.1.4**") == 1
    assert hashlib.sha256(_restore_authorised_readme_changes(doc)).hexdigest() == BASE_README_013
    assert (PKG / "docs/README.md").read_bytes() == doc


def test_host_env_is_unchanged_outside_appimage():
    initial = {"PATH":"/custom/path", "QT_PLUGIN_PATH":"/custom/qt", "DISPLAY":":8"}
    assert host_environment(initial) == initial
    assert documentation_path() == ROOT / "README.md"


def test_appimage_strips_injected_libraries_and_mount_paths():
    original = {
        "APPIMAGE":"/home/user/Abskwondo.AppImage", "APPDIR":"/tmp/.mount_abskwondo",
        "PATH":"/tmp/.mount_abskwondo/usr/bin:/usr/local/bin:/usr/bin",
        "XDG_DATA_DIRS":"/tmp/.mount_abskwondo/usr/share:/usr/share",
        "LD_LIBRARY_PATH":"/tmp/.mount_abskwondo/usr/lib",
        "QT_PLUGIN_PATH":"/tmp/.mount_abskwondo/usr/plugins",
        "GI_TYPELIB_PATH":"/tmp/.mount_abskwondo/usr/lib/girepository-1.0",
        "GIO_EXTRA_MODULES":"/tmp/.mount_abskwondo/usr/lib/gio/modules",
        "DBUS_SESSION_BUS_ADDRESS":"unix:path=/run/user/1000/bus",
        "WAYLAND_DISPLAY":"wayland-0", "XDG_RUNTIME_DIR":"/run/user/1000",
        "DISPLAY":":1", "XDG_CURRENT_DESKTOP":"KDE",
    }
    out = host_environment(original)
    assert out["PATH"] == "/usr/local/bin:/usr/bin"
    assert out["XDG_DATA_DIRS"] == "/usr/share"
    assert "LD_LIBRARY_PATH" not in out
    for name in ("QT_PLUGIN_PATH", "GI_TYPELIB_PATH", "GIO_EXTRA_MODULES"):
        assert name not in out
    for name in ("DBUS_SESSION_BUS_ADDRESS", "WAYLAND_DISPLAY", "DISPLAY",
                 "XDG_RUNTIME_DIR", "XDG_CURRENT_DESKTOP"):
        assert out[name] == original[name]


def test_appimage_respects_original_system_library_paths():
    out = host_environment({"APPIMAGE":"/tmp/test.AppImage",
                            "LD_LIBRARY_PATH":"/tmp/.mount_app/usr/lib",
                            "LD_LIBRARY_PATH_ORIG":"/usr/local/lib",
                            "PATH":"/tmp/.mount_app/usr/bin:/usr/bin",
                            "PATH_ORIG":"/opt/host/bin:/usr/bin"})
    assert out["LD_LIBRARY_PATH"] == "/usr/local/lib"
    assert out["PATH"] == "/opt/host/bin:/usr/bin"


def test_appimage_uses_host_cache_for_stable_byte_identical_readme(tmp_path):
    original = ROOT / "README.md"
    env = {"APPIMAGE":"/opt/Abskwondo.AppImage", "APPDIR":"/tmp/.mount_abskwondo",
           "XDG_CACHE_HOME":str(tmp_path / "user cache")}
    result = host_documentation_path(original, env)
    assert result.is_file() and result != original
    assert result.name == "README.md"
    assert result.read_bytes() == original.read_bytes()
    assert result == host_documentation_path(original, env)
    assert "/tmp/.mount_abskwondo" not in str(result)


def test_host_launcher_uses_default_application_and_clean_environment(tmp_path):
    env = {"APPIMAGE":"/opt/Abskwondo.AppImage", "APPDIR":"/tmp/.mount_abskwondo",
           "XDG_CACHE_HOME":str(tmp_path), "PATH":"/tmp/.mount_abskwondo/usr/bin:/usr/bin",
           "LD_LIBRARY_PATH":"/tmp/.mount_abskwondo/usr/lib",
           "DISPLAY":":3"}
    calls = []
    class Spawn:
        def __init__(self, argv, **kwargs):
            calls.append((argv, kwargs))
    def which(name, path=None):
        assert path == "/usr/bin"
        return "/usr/bin/xdg-open" if name == "xdg-open" else None
    with patch.dict(os.environ, env, clear=True), patch("shutil.which", side_effect=which), \
         patch("subprocess.Popen", side_effect=Spawn):
        path = open_documentation()
    assert path.name == "README.md"
    assert path.read_bytes() == (ROOT / "README.md").read_bytes()
    assert path.parent.is_relative_to(tmp_path)
    assert calls[0][0] == ["/usr/bin/xdg-open", str(path)]
    assert "LD_LIBRARY_PATH" not in calls[0][1]["env"]
    assert calls[0][1]["env"]["DISPLAY"] == ":3"
    assert calls[0][1]["start_new_session"] is True
    assert Path(calls[0][1]["cwd"]).is_dir()
    assert not str(calls[0][1]["cwd"]).startswith("/tmp/.mount_abskwondo")


def test_fallback_to_gio_if_xdg_open_missing(tmp_path):
    env = {"PATH":"/usr/bin"}
    with patch.dict(os.environ, env, clear=True), \
         patch("shutil.which", side_effect=lambda name, path=None: "/usr/bin/gio" if name == "gio" else None), \
         patch("subprocess.Popen") as spawn:
        path = open_documentation()
    spawn.assert_called_once()
    assert spawn.call_args.args[0] == ["/usr/bin/gio", "open", str(path)]


def test_fails_explicitly_without_any_host_opener():
    with patch("shutil.which", return_value=None):
        with pytest.raises(OSError, match="host's default application"):
            open_documentation()


def test_original_functionality_and_brand_are_byte_identical_to_012():
    reference = {
        "core.py":"13002b01d9c3a7083dae2dd29805e4b3d1ef574a390b08a98c33a32c75e13d54",
        "gui_common.py":"630d85f4232ef51b211b2d7b04a9c6776dc5755a8b74bd2edccb5cfd6e856242",
        "assets/branding/abskwondo-roundel-original.png":
            "950352234e96878c2a37e611c4830efc516a923be8c94dd510fd21dc12e96cd6",
    }
    for name, digest in reference.items():
        assert hashlib.sha256((PKG/name).read_bytes()).hexdigest() == digest


def test_appimage_host_launch_real_process_without_embedded_reader(tmp_path, monkeypatch):
    """Simulated AppImage hands the stable document to an actual host executable."""
    import time
    host_bin = tmp_path / "host-bin"
    host_bin.mkdir()
    mount = tmp_path / ".mount_Abskwondo" / "usr" / "bin"
    mount.mkdir(parents=True)
    fake = host_bin / "xdg-open"
    fake.write_text("#!/bin/sh\n"
                    "printf '%s\\n' \"$1\" > \"$ABSKWONDO_TEST_RECORD\"\n"
                    "cat \"$1\" >> \"$ABSKWONDO_TEST_RECORD\"\n"
                    "printf '%s\\n' \"${LD_LIBRARY_PATH-unset}\" >> \"$ABSKWONDO_TEST_RECORD\"\n")
    fake.chmod(0o755)
    record = tmp_path / "observed.txt"
    env = {"APPIMAGE":str(tmp_path / "Abskwondo.AppImage"),
           "APPDIR":str(mount.parent.parent),
           "PATH":f"{mount}:{host_bin}:/usr/bin:/bin",
           "XDG_CACHE_HOME":str(tmp_path / "cache"),
           "LD_LIBRARY_PATH":str(mount.parent / "lib"),
           "ABSKWONDO_TEST_RECORD":str(record), "HOME":str(Path.home())}
    with patch.dict(os.environ, env, clear=True):
        launched = open_documentation()
    deadline = time.monotonic() + 4
    while not record.is_file() and time.monotonic() < deadline:
        time.sleep(0.02)
    assert record.is_file()
    recorded = record.read_text()
    assert recorded.startswith(str(launched) + "\n")
    assert (ROOT / "README.md").read_text() in recorded
    assert recorded.endswith("unset\n")
    assert launched.is_file() and launched.parent.is_relative_to(tmp_path / "cache")


def test_appimage_path_cleaning_without_appdir():
    env = {"APPIMAGE":"/home/user/Abskwondo.AppImage",
           "PATH":"/tmp/.mount_XYZ/usr/bin:/usr/bin",
           "XDG_DATA_DIRS":"/tmp/.mount_XYZ/usr/share:/usr/share"}
    out = host_environment(env)
    assert out["PATH"] == "/usr/bin"
    assert out["XDG_DATA_DIRS"] == "/usr/share"
