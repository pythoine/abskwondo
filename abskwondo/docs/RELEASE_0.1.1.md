# Abskwondo 0.1.1 — Source release

Parent: `Abskwondo-0.1.0-source.zip` (SHA-256 `741157eea593d7ba2272284a396b708c3f0a46de6e3d79bf4e7f2ed1afea6ba8`).

Scope: text-only command actions in Qt and GTK; official application roundel retained; unused command icon files retired with original attribution archived. Public README replaced with approved Pythoine-style redraft; exact 0.1.0 README archived. Both About dialogs implement the Nuxpad 2.4.0 layout hierarchy and author-link convention, using Abskwondo-specific identity and toolkit wording.

Shared image-processing engine (`core.py`) and queue model (`gui_common.py`) are byte-for-byte identical to 0.1.0. No image formats, operations, menus, keyboard shortcuts, source-root structure or packaging backend were changed. The 112-pixel About icon is a resized derivative of the approved roundel, not a redesign.

Available QA: source-level tests, full-tree manifest verification, wheel build, extracted-archive retest, and static About/UI checks. Interactive Fedora Qt/GTK window testing, Suite Pythoine integration, AppImage/EXE/Flatpak validation are not claimed.

Final source QA on 10 December 2026: **39/39 automated tests passed**. The source manifest covers every issued file other than itself, and is checked for both missing files and untracked files. Interactive Qt/GTK testing on Fedora remains outstanding.
