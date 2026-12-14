"""Open the protected README with the Linux host's default document application.

No Markdown renderer is embedded. In an AppImage, stage an exact copy outside the
transient mount and sanitise AppImage-only environment paths before invoking a
host launcher. The authoritative README is never modified.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def documentation_path() -> Path:
    """Find source-root README, or the exact copy bundled in the installed package."""
    package_dir = Path(__file__).resolve().parent
    root = package_dir.parent / "README.md"
    if root.is_file() and (package_dir.parent / "suite-pythoine-component.json").is_file():
        return root
    bundled = package_dir / "docs" / "README.md"
    if bundled.is_file():
        return bundled
    raise FileNotFoundError("Abskwondo documentation (README.md) was not found.")


def _appimage_env(env: dict[str, str]) -> bool:
    return bool(env.get("APPIMAGE") or env.get("APPDIR"))


def _inside(path: str, directory: str) -> bool:
    """Compare path components without requiring paths to exist."""
    if not path or not directory:
        return False
    try:
        return Path(path).resolve().is_relative_to(Path(directory).resolve())
    except (OSError, RuntimeError, ValueError):
        return False


def _appimage_mount_path(path: str) -> bool:
    """Recognise transient AppImage FUSE paths if APPDIR is missing."""
    return any(part.startswith(".mount_") for part in Path(path).parts)


def host_environment(source: dict[str, str] | None = None) -> dict[str, str]:
    """Preserve desktop session variables, but undo AppImage runtime injection."""
    env = dict(os.environ if source is None else source)
    if not _appimage_env(env):
        return env
    appdir = env.get("APPDIR", "")
    # AppImage AppRuns commonly alter these variables and save an *_ORIG copy.
    # System desktop openers must not load bundled Qt/GTK/glibc libraries.
    for key in ("LD_LIBRARY_PATH", "LD_PRELOAD", "LD_AUDIT", "PYTHONPATH", "PYTHONHOME",
                "QT_PLUGIN_PATH", "QT_QPA_PLATFORM_PLUGIN_PATH", "QT_QPA_FONTDIR",
                "QML2_IMPORT_PATH", "GIO_EXTRA_MODULES", "GIO_MODULE_DIR",
                "GI_TYPELIB_PATH", "GTK_PATH", "GTK_EXE_PREFIX", "GTK_DATA_PREFIX",
                "GDK_PIXBUF_MODULE_FILE", "GDK_PIXBUF_MODULEDIR",
                "GSETTINGS_SCHEMA_DIR"):
        old = env.get(f"{key}_ORIG")
        if old is not None:
            env[key] = old
        else:
            env.pop(key, None)
    # AppDir executables, desktop files and plugins must not appear in host
    # command lookups. Keep the other user/host paths in their original order.
    for key in ("PATH", "XDG_DATA_DIRS"):
        old = env.get(f"{key}_ORIG")
        if old is not None:
            env[key] = old
        else:
            paths = [p for p in env.get(key, "").split(os.pathsep)
                     if p and not _inside(p, appdir) and not _appimage_mount_path(p)]
            if paths:
                env[key] = os.pathsep.join(paths)
            else:
                env.pop(key, None)
    # Avoid leaving an AppDir fallback in PATH when there is no saved PATH.
    if not env.get("PATH"):
        env["PATH"] = os.defpath
    # Keep DISPLAY, WAYLAND_DISPLAY, XDG_RUNTIME_DIR, DBUS_SESSION_BUS_ADDRESS
    # and the user's desktop/session selection so portals work on Plasma/GNOME.
    return env


def host_documentation_path(path: Path, env: dict[str, str] | None = None) -> Path:
    """Keep a byte-identical README available after an AppImage is unmounted."""
    source = dict(os.environ if env is None else env)
    if not _appimage_env(source):
        return path
    # Stable host cache, not the AppImage's /tmp/.mount_* path. Never edit the
    # source README; the file name retains the .md association for the host.
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    home = Path.home()
    cache_env = source.get("XDG_CACHE_HOME", "")
    cache = Path(cache_env) if cache_env and Path(cache_env).is_absolute() else home / ".cache"
    if (source.get("APPDIR") and _inside(str(cache), source["APPDIR"])) or _appimage_mount_path(str(cache)):
        cache = home / ".cache"
    target_dir = cache / "abskwondo" / "documentation" / digest
    target_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    target = target_dir / "README.md"
    if target.is_file() and target.read_bytes() == data:
        return target
    fd, temporary = tempfile.mkstemp(prefix=".README-", suffix=".tmp", dir=target_dir)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temporary, 0o600)
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return target


def open_documentation() -> Path:
    """Hand the README to the host's file association without creating a viewer."""
    path = documentation_path()
    env = host_environment()
    path = host_documentation_path(path)
    if sys.platform == "win32":
        os.startfile(str(path))
        return path
    commands = ("open",) if sys.platform == "darwin" else ("xdg-open", "gio")
    errors: list[str] = []
    for executable in commands:
        program = shutil.which(executable, path=env.get("PATH"))
        if not program:
            continue
        argv = [program, str(path)] if executable != "gio" else [program, "open", str(path)]
        try:
            subprocess.Popen(argv, env=env, cwd=str(Path.home()),
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, start_new_session=True)
            return path
        except OSError as exc:
            errors.append(f"{executable}: {exc}")
    detail = "; ".join(errors) if errors else "neither xdg-open nor gio was found on the host"
    raise OSError(f"Cannot open README.md with the host's default application: {detail}")
