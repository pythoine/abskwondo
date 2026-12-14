# Absqonte 0.0.8 — Pythoine universal technical-standards audit

Baseline: exact issued `Absqonte-0.0.7-source.zip`, SHA-256
`5a53a609977996b2b8303d8391905a0402c4e58dac714db2a7de1df67a40b914`.
This review applies the four user-supplied documents:
`Pythoine-Chunk-01-Entry-Point.md`, `Pythoine-Chunk-02-Identity-and-Metadata.md`,
`Pythoine-Chunk-03-Native-Appearance.md`, and the separate
`Pythoine-Factory-Corrective-Audit-Register.md`.
The factory register identifies **factory** deficiencies, not instructions to
introduce application-specific workarounds or modify the factories here.

## Summary of demonstrated source findings

| Standard | Baseline finding | 0.0.8 disposition |
| --- | --- | --- |
| 1: Entry | Root `main.py` uses static import of the existing frontend selector, works with dependency-free `python -S main.py --version`, and remains import-safe. | Preserve existing implementation. Additional isolation/off-directory QA. |
| 1: Entry | `main.py` had no Linux executable bit in the issued ZIP. | Set owner-executable bit in the source tree and new ZIP. Keep existing shebang. |
| 1: Dependencies | Base requirement is Pillow, optional PySide6 is in `pyproject.toml` `qt` extra; GTK 4/PyGObject are OS-level dependencies documented in README. | Do not invent a factory profile or unsupported target contract. GTK/Qt runtime availability needs native packaging acceptance. |
| 1: Resources | Qt and GTK resource lookups already use `Path(__file__)` / application package-relative paths; no cwd or frozen-only paths. | No source change; wheel asset inventory QA. |
| 2: Identity | Stable ID/name/package/desktop identity and truthful empty routing extension claims already exist. | Preserve. Version advanced uniformly to 0.0.8. |
| 2: AppStream | No explicit `appstream_id` field. Actual GTK app ID is `io.github.brunonlinespace.Absqonte`. | Declare existing GTK application ID in proposed `appstream_id`; retain `desktop_id=absqonte`. Factory adoption **not** established. |
| 2: Repository and licence | No authoritative repository URL or application-wide licence declaration was supplied in the accepted source. The separate icon-command `LICENSE` is not an application licence. | **Open metadata blockers**. Do not fabricate either declaration. Confirm both before claiming full metadata conformity. |
| 2: Checksum | The 0.0.7 manifest covers the complete issued source, but prior QA did not enforce path integrity, duplicate rejection, or untracked-file coverage. | Add source-integrity validator and negative/tampering tests; regenerate complete source-root-relative manifest for 0.0.8. |
| 3: Native appearance | Qt QSS and GTK CSS are constructed inside application source; images and command icons are under `absqonte/assets`. No factory-specific stylesheet or theme variable observed. | **Already compliant at source level**. No appearance rewrite or logo change. |

The approved original roundel, all derived icons, `core.py`, `gui_common.py`,
`qt_gui.py`, `gtk_gui.py` and `appearance.py` are unchanged byte-for-byte.
Window geometry, menus, keyboard shortcuts, source file protection, cleanup
rules, metadata output, ZIP export and existing user preferences are untouched.

## Runtime/package matrix: do not confuse QA with native acceptance

- **Source inspected:** baseline ZIP, launch/import paths, program metadata,
  resource lookups, native stylesheet ownership and all source records.
- **Source tested:** dependency-free `--version` without GUI/import/display,
  isolated home and foreign working directory, full tree integrity including
  deliberate tampering, original JPEG/PNG/WebP core test suite and both
  appearance source checks.
- **Portable GUI launch:** **NOT TESTED** without Qt/GTK runtime/display in the
  available build environment. Requires Fedora live verification.
- **Python wheel:** builds with standard setuptools; verify retained icon files.
  A wheel build alone is not evidence of an AppImage or EXE.
- **Generic Linux frozen build / AppImage on Fedora and Linux Mint:**
  **NOT TESTED**; generic factory and target distributions not available.
- **Windows OneFile/OneDir and live GUI:** **NOT TESTED**; no Windows build/runtime.
  GTK availability on Windows is unverified; do not claim it as supported.
- **Flatpak build, install, update and sandbox launch:** **NOT TESTED**;
  factory and platform SDK unavailable; GTK and Qt targets require actual
  dependency resolution and permission testing.
- **Suite recognition, handover, restoration, upgrade, routing:** **NOT TESTED**.
  Existing manifest truthfully advertises no automatic file routing.
- **Desktop/AppStream validation via `appstreamcli`:** **NOT TESTED**; generic
  factory metadata generation and appstreamcli are absent. `appstream_id` is a
  proposed field not necessarily consumed by current factories.

## Remaining issues before declaring *full* universal compliance

1. Provide and confirm a real canonical Absqonte GitHub (or other repository)
   URL for the required `repository` field, and the application-wide licence
   for generated distribution metadata. Neither is established by the baseline;
   do not invent them.
2. Agree and validate optional Linux GTK native-dependency declaration in the
   eventual common technology/capability schema, while preserving the working
   standalone GTK route and the default Qt route.
3. Run **real** portable GUI tests on Fedora, Linux Mint and supported Windows
   targets, generic frozen/AppImage/Windows/Flatpak builds, identity/resource
   checks, Suite integration and acceptance comparisons to 0.0.7.
4. Independently migrate and test any factory-side compatibility profiles or
   appearance injections; the factory audit register remains open. This source
   release changes **no** factory code and claims no factory exception closure.

The code changes in 0.0.8 are restricted to version and proposed identity
metadata, the missing executable bit, and release-specific QA/documentation.
There is no functional or visual redesign.
