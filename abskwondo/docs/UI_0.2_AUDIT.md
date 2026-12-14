# Absconde 0.2 — Lindos workflow UI adaptation

## Sources consulted

- User-supplied `Crawlindo-0.1.2-source-tree.zip`, particularly `crawlindo.py` and `docs/UI_BACKPORT_EXP1_AUDIT.md`.
- User-supplied `Youlindo-0.0.1-exp18-source-tree.zip`, particularly `youlindo.py` and `docs/EXP15_WORKSPACE_GEOMETRY_AUDIT.md`.
- Absconde 0.1 release source for the original image-cleaning functionality.

## UI contract

- SOURCE remains fixed at the top and accepts image drag/drop and selection.
- CONFIGURATION contains Output/Queue, top/bottom or scrollable left/right.
- REVIEW contains reorderable Images/Errors/Activity tabs; Images keeps the queue and metadata inspector side by side.
- PROGRESS is fixed above the status line and receives the Re-Scrub All action.
- View controls can independently hide Configuration and Review.
- File/Images/View/Help menus expose existing image operations and layout controls.
- Qt command SVGs use the generic artwork provided in Youlindo's source; native GTK controls use GTK symbols.
- Cleaning still begins on image add; no alternative data engine, new media formats, or upload service introduced.

## Parity and checks

- `absconde/core.py` is byte-for-byte identical to 0.1 (SHA-256 `13002b01d9c3a7083dae2dd29805e4b3d1ef574a390b08a98c33a32c75e13d54`).
- `absconde/gui_common.py` is byte-for-byte identical to 0.1.
- Existing 12 engine regression tests pass.
- Qt and GTK Python sources compile without syntax errors.
- Python wheel builds with included command icons.
- Interactive Fedora UI testing was **not possible in the build environment**, which lacks both toolkit bindings. Window presentation, four-layout transitions, menu actions, drag/drop, file dialogs, preview and exports require a Fedora smoke test.

## Deliberately excluded

- General-file metadata inspection or cleaning.
- Changes to image parsing, sanitisation, verification, export safety or size limits.
- Suite Pythoine integration, AppImage, a new application logo, or retitling to a Lindos product.
