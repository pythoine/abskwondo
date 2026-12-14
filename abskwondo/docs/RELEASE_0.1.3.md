# Abskwondo 0.1.3 — Host documentation opener corrective

Parent: exact issued Abskwondo 0.1.2 source archive (`4b37e24da505d490199a38365befc53dd133cd27bd6e04c0fdea25a04610ea10`).

## Corrective scope

- Help → Documentation / F1 in both Qt and GTK now delegates `README.md` to the host's default file association via `xdg-open`, falling back to `gio open`; **no application-internal Markdown viewer** is constructed.
- Source checkout: opens the authoritative root `README.md` directly. An installed package: opens its exact bundled copy.
- AppImage: an exact README copy is staged in the host's XDG cache outside the transient AppImage mount, and AppImage-injected library/plugin paths are removed from the host launcher process. This prevents most bundled Qt/GTK dependency conflicts and prevents the README vanishing immediately after unmount.
- Failure to locate the README or host launcher is reported to the user. No source README is modified when opened.
- The root `README.md` is unchanged except its explicitly authorised version occurrence 0.1.2 → 0.1.3; its bundled copy is identical.

## Explicit non-changes

- The Nuxpad-style Keyboard Shortcuts dialogs, F1 binding, menus, image processing, queue, appearance and roundel are preserved.
- `core.py`, `gui_common.py`, logo pixels and source root convention unchanged.
- No AppImage builder is added, and no native GUI runtime acceptance is claimed by static tests.

## Runtime validation

- Automated tests cover both GUI call paths statically, AppImage environment sanitisation, host app launch arguments, fallback opener and stable README cache.
- Interactive AppImage/Fedora host-association confirmation remains pending until built and exercised on Fedora.
