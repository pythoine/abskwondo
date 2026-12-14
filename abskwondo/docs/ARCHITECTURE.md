# Absqonte 0.0.7 — Official Logo Integration

This version derives **directly from the issued Absqonte 0.0.6 source**.
The change is limited to replacing old shield branding with the explicitly
approved circular teal emblem, updating the version and its documentation/QA.
The exact approved original transparent 1254×1254 PNG is preserved in
`assets/branding/absqonte-roundel-original.png` without retouching. Derived
PNG icons are available in the conventional `hicolor` size directories.
The retired `assets/absqonte-mark.svg` is removed; the same local 48×48 PNG
is displayed in Qt and GTK headers, while the Qt window uses the full master
image as its window icon. The Suite manifest retains its original icon path,
which now resolves to the redesigned 256×256 roundel.

`core.py`, `gui_common.py` and the entire GTK frontend are byte-for-byte
identical to 0.0.6. The only Qt source changes load the new PNG window icon.
Both themes, layout, menus, cleaning functions, supported image formats, and
source-root Pythoine structure are unchanged. No additional functionality or
packaging builder is introduced.

---

## Historical 0.0.6 architecture notes

# Absqonte 0.0.6 — Source Architecture and Launcher

Absqonte 0.0.6 is a **rebrand only** of the accepted Absconde 0.5 source.
The package directory, import paths, main dispatcher, Qt and GTK application
identity, window text, configuration identity, icon filenames, project metadata,
console scripts and active documentation are renamed.

## Pythoine source structure

The accepted five-entry source root is retained: `README.md`, `main.py`,
`pyproject.toml`, `suite-pythoine-component.json`, and `absqonte/`.
Keeping `pyproject.toml` in the root is the previously agreed Pythoine exception.

`main.py` starts Qt by default. `python3 main.py --gtk` starts GTK.
`python3 main.py --version` does not load GUI libraries. Console entry
points are `absqonte-qt` and `absqonte-gtk`, with `python3 -m
absqonte.qt_gui` and `python3 -m absqonte.gtk_gui` also available.

The Suite manifest registers an extension/utility; it does not claim
command-line file-opening or routing features and is not proof of live Suite
integration. It references the same master artwork, now stored under the
Absqonte name; icon pixels and SVG drawing are unchanged from 0.5.

## Scope preservation

`absqonte/core.py` and `absqonte/gui_common.py` remain byte-for-byte
identical to their Absconde 0.5 equivalents. Qt/GTK UI operation, layout and
appearance styling are identical except for identity/name references.
The old internal `.absconde-part` temporary-file suffix in `core.py` is
intentionally unchanged to preserve the approved engine byte-for-byte; it
is not a published name or final exported filename.
Historical UI audits (`UI_0.2_AUDIT.md` etc.) continue to use the historical
product name for accuracy; they have not been retroactively rewritten.

The Qt/GTK preferences identifiers now use `absqonte` instead of `absconde`.
Prior UI preferences are not auto-migrated, so divider positions may reset.
Existing photos, cleaned outputs and the image-cleaning engine are unaffected.

**Packaging note:** Python packaging compares `0.0.6` as older than `0.5`.
This follows the explicitly requested release numbering, but users who
installed the old Python package may need to uninstall `absconde` before
installing `absqonte`; they are distinct distributions with distinct names.

GUI runtime and live Suite integration are not verified by headless QA.
