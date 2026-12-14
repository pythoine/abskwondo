# Absconde 0.3 — image-first native UI audit

## Source and scope

- Exact base: Absconde 0.2 source archive provided in this conversation.
- Interface references: user-provided Crawlindo 0.1.2 and Youlindo exp18 sources, already used by 0.2. Their native visual restraint and Qt command-icon set remain present.
- Requested change: reorganise the interface around the image-cleaning workflow rather than mirror a crawler/downloader.
- No changes to the image engine, queue data model, security limits, file formats, image verification rules or export code.

## Old → new locations

| Operation or information | 0.2 | 0.3 |
|---|---|---|
| Add/drop | SOURCE section | Top, compact add strip |
| Format/quality | CONFIGURATION → OUTPUT | Fixed output settings strip just below Add |
| Re-Scrub All | Fixed PROGRESS section | Output settings, beside format/quality |
| Queue | REVIEW → Images → Image Queue | Persistent left pane |
| Preview + original metadata + verification | REVIEW → Images → Metadata Inspector | Persistent right pane, first tab |
| Errors and Activity | Separate REVIEW tabs | Tabs within the right inspector pane |
| Remove/Clear | CONFIGURATION → QUEUE | Immediately below the left queue |
| Save Selected / ZIP | CONFIGURATION → QUEUE | Below inspection, next to progress |
| Progress | Fixed PROGRESS section | Compact indicator in save strip |
| Configuration positions and visibility | View menu, 4 movable locations | Removed; divider between queue/inspector is resizable |

## Parity and release gates

- Shared `absconde/core.py` and `absconde/gui_common.py` are SHA-256-identical to 0.2.
- Original 12 engine tests pass without edits.
- Same menu operations: add, save selected, export all as ZIP, remove, clear, re-scrub, output formats, shortcuts, about, exit.
- Same cleaning on image import and automatic re-scrub on output-format / quality change.
- Same read-only original inspection, output verification, errors and activity logs, and background processing.
- Old panel-specific menu actions and four arbitrary configuration positions are removed intentionally. Tab-switch actions in View preserve access to metadata, errors and activity.
- New persisted preference: queue pane width. Old 0.2 layout preferences are not required or used.
- Both GUI modules compile, but Qt and GTK are not installed in this environment; actual Fedora runtime appearance and interactions must be smoke-tested.

## Out of scope

- No universal file metadata inspection, other formats, AppImage, new icon or branding, or cleaning engine revision.
