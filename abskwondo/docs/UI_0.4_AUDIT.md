# Absconde 0.4 — Native visual refresh audit

## Authority and scope

Built directly from the exact `absconde-0.3-source.zip` source archive.
The approved 0.3 workflow is unchanged: add images, configure output, inspect
queue and verification side by side, save selected or export all. The first
experiment remains image-only, with Qt 6 and GTK 4 frontends.

## Visual decisions

- A small Absconde shield/camera mark and brief subtitle establish identity.
- Muted slate panels and teal accents unify Qt and GTK. Both have light and dark
  palette definitions in `absconde/appearance.py`; the chosen GTK scheme is
  based on GTK's theme settings, the Qt one on its palette at launch.
- Import becomes a large, easy-to-recognise drop surface without changing its
  browse or drag/drop callback.
- Settings are a compact horizontal control strip. Format and quality still
  regenerate outputs from original images exactly as before.
- Queue and inspector are cards within the preserved horizontal splitter.
  The queue shows clearer filenames and status, and the inspector gives the
  result verdict, preview, grouped metadata, errors and activity visible hierarchy.
- The completed-output ZIP action is the primary button beside the original
  Save Selected action and progress indicator.
- Avoided unrequested mode switches, hiding panels, layout presets,
  animations, new processing controls or additions to supported file formats.

## Exact implementation scope

Changed from 0.3: `absconde/qt_gui.py`, `absconde/gtk_gui.py`,
`absconde/__init__.py`, `README.md`, `pyproject.toml`.
Added: `absconde/appearance.py`, `absconde/assets/absconde-mark.svg`,
`docs/UI_0.4_AUDIT.md`, `tests/test_appearance.py`.

**Byte-for-byte unchanged:** `absconde/core.py`, `absconde/gui_common.py`,
`tests/test_core.py`, both launchers, all bundled Lindos command SVGs,
licence notices and the earlier UI audit documents.

## Validation and limits

- Core unit tests passed; both frontends compiled at the Python syntax level.
- Appearance tests validate dark and light stylesheet generation and the SVG.
- Source metadata and wheel package-data checks passed; wheel contains the mark.
- Interactive Fedora launch and actual visual/drag-drop checks were not possible
  in this build environment (the Qt and GTK Python bindings are absent). The
  design should be reviewed on Fedora before being treated as visually accepted.
