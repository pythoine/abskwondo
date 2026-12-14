# Abskwondo 0.1.1 — Approved scope and implementation record

Parent source: **Abskwondo 0.1.0**, with no unrelated changes.

## 1. Native interface icon removal

Remove decorative and command/action icons from **both Qt and GTK** interfaces, including menu actions, command buttons and standalone ornamental symbols where present. Preserve all text labels, actions, shortcuts, layout and behaviour. Do not turn removal of icons into removal of functionality.

**Explicit exception:** retain the officially approved teal martial-arts roundel as the application/window icon and visual brand identity. Keep image previews, because they are user content rather than interface command icons. Retain required hicolor application icon assets.

Remove unused command icon assets only after verifying that no runtime or packaging path still references them. Preserve their historical licensing and attribution in the archived release records. No unrelated artwork redesign.

## 2. Public README alignment

Archive the exact **0.1.0** root README at `abskwondo/docs/archive/README-0.1.0-original.md` and replace the public root `README.md` with the consistent Pythoine style found in the user's reference collection: centred linked logo; application name and tagline; current release and repository; purpose; highlights; interface and workflows; shortcuts; running from source; build-status honesty; QA; configuration; scope; licence; links.

At scope approval, the draft README correctly identified **0.1.0** as latest issued. The final 0.1.1 root README now identifies **0.1.1** and reconciles the icon-removal wording.

Repository: <https://github.com/suite-pythoine/abskwondo>. Publisher: **brunonlinespace**. Licence: **GPL-3.0-only**. Keep `pyproject.toml` at the source root.

## 3. About dialog — exact Nuxpad 2.4.0 presentation convention

**Source authority:** user-provided `Nuxpad-2.4.0-source.zip`, `nuxpad2/source/nuxpad.py`, specifically `apply_about_link_palette()` and `show_about_dialog()` (plus `nuxpad2/qa/test_theme_237.py` and `qa/release_check.py`). The source About is a custom, modeless 640×480 Qt dialog; the existing Abskwondo Qt and GTK About functions are simple message boxes and must be replaced by properly laid-out native dialogs.

Use **the same hierarchy, geometry, spacing and author-link convention**, adapted only where Abskwondo's product-specific content or native toolkit requires it. The expected display order is:

1. Window caption **`About — Abskwondo`**, application/window roundel icon, and a reusable About window rather than stacked duplicate dialogs.
2. Centred approved martial-arts **roundel**, displayed at **112×112 px maximum** with aspect ratio preserved, no additional decorative symbols or shields.
3. Centred heading **`Abskwondo`**.
4. Centred **`Version 0.1.1`** (not 0.1.0, once this release is issued).
5. Centred **bold** official slogan **`Knock out metadata.`**. This is Abskwondo's actual slogan; do not copy Nuxpad's `Friendly. Fast. Focused.` literally.
6. Centred, word-wrapped one-sentence **truthful app description**: local JPEG, PNG and WebP image metadata inspection and cleaning, with native Qt and GTK frontends.
7. Centred details with **clickable repository** `https://github.com/suite-pythoine/abskwondo`, **accurate toolkit attribution** (`Built with Python and PySide6.` for Qt; `Built with Python and GTK 4 / PyGObject.` for GTK), and no fictitious configuration-path line. A configuration line may appear only if the application actually has a real, supported persisted configuration file.
8. **`Copyright © 2026 Bruno Machado (brunonlinespace)`** — link **only** the `brunonlinespace` handle to `https://github.com/brunonlinespace/`; **Bruno Machado** and both parentheses stay unlinked. This is one author line, not a separate GitHub-profile line.
9. **`Licensed under the GNU General Public License v3.`** The application is `GPL-3.0-only`: do **not** copy Nuxpad's `or later` wording.
10. Native **OK** button at the bottom, closing the About window.

Presentation details are taken from Nuxpad 2.4.0: **640×480 default and minimum size** for Qt (match geometry in GTK where supported), 24/22/24/18 outer margins and 10 spacing in Qt, centred title/version/slogan/description/details, theme-legible and deterministic link colours, and a centred logo with smooth scaling. Do not introduce any new UI command icon to this dialog beyond the approved application roundel. Implement GTK4 with the closest native equivalent to this visual order rather than a text-only message box. The dialog should be reachable through each frontend's existing **Help → About Abskwondo** action without adding new workflows.

**Product-specific exclusions:** Nuxpad's `Retro appearance: Chicago95, Raleigh` credit is *not* appropriate for Abskwondo, which does not use those themes; do not add fictitious credits. Likewise do not copy Nuxpad's editor-oriented description, repository URL, licensing qualifier, or configuration path.

### About-dialog acceptance checks

- Both frontends expose the same ordered content and use the official version, slogan, repository and licence.
- Qt About is a custom dialog with Nuxpad's size, centred logo, typography hierarchy and OK control; GTK follows the same visual structure in native GTK4 widgets.
- The author handle is the **only** part of the author line carrying a link. Other links use the application repository URL, not Nuxpad's URL.
- Theme-appropriate, legible hyperlinks work without accidental hyperlinking of the author name or brackets.
- The About dialog does not add command icons, break the approved roundel, alter the main window, or introduce unsupported features.
- Static/source tests cover About content, order, link targets, geometry and duplicated-window handling; Qt/GTK interactive GUI validation remains pending if the native dependencies are unavailable.

## Acceptance criteria

- Source lineages and packaging remain directly traceable to exact 0.1.0.
- Shared cleaning engine (`core.py`) and queue model (`gui_common.py`) stay byte-for-byte identical.
- No source/file-type, encoding, export, UI-workflow or menu/shortcut changes other than nonfunctional icons.
- Both frontends keep the approved application roundel but display text-only command actions.
- Both About dialogs reproduce Nuxpad 2.4.0’s presentation convention with Abskwondo-specific identity, slogan, correct licence and repository, and author-handle-only hyperlink.
- New root README uses truthful feature descriptions and official repository/publisher/licence.
- Archived 0.1.0 README is byte-for-byte identical to the issued parent.
- Regenerate full-tree source manifest and rerun existing tests, including after ZIP extraction.
- Interactive Fedora GTK/Qt GUI runtime testing remains a separate acceptance gate if unavailable.

Scope implemented for the 0.1.1 source release. Native interactive GUI testing remains outstanding pending Fedora Qt/GTK access.
