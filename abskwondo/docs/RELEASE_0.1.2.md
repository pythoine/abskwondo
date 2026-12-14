# Abskwondo 0.1.2 — Documentation and shortcuts

Source parent: exact issued Abskwondo 0.1.1 source archive.

## Changes in scope

- Both Qt and GTK now provide Help → Documentation, bound to F1, before Keyboard Shortcuts and About. Source mode opens the protected root README; installed mode uses the byte-identical bundled copy.
- Documentation appears in a separate, read-only window; the image-processing workspace is unchanged.
- Both frontends replace their static shortcuts message with a single-instance, modeless, searchable, category-filtered table, based on the Nuxpad 2.4.0 convention. Qt walks the live QActions recursively; GTK reads Gio.MenuModel entries and registered accelerators. No invented shortcuts are displayed.
- Abskwondo styles are retained, including teal/slate light and dark appearance, alternating rows, an OK button and text-only commands.
- The root README is byte-for-byte identical to 0.1.1 after reversing only the authorised current-version occurrence. The bundled README copy is byte-for-byte identical to the new root README.

## Explicit non-changes

- `core.py`, `gui_common.py`, approved roundel PNG and archived historical READMEs remain byte-identical to 0.1.1.
- No format, engine, export, queue, icon, branding, licensing, source-root convention or packaging-builder feature changes.

## Validation limits

Static and regression tests can run without GUI bindings. Fedora interactive Qt and GTK acceptance remains outstanding unless explicitly tested on a toolkit-equipped host; Python build success does not prove window rendering or shortcut event dispatch.
