# Abskwondo

**Version 0.1.0 — Knock out metadata**

Abskwondo is a native, fully offline image metadata inspector and cleaner in the Pythoine family, rebranded from **Absqonte 0.0.9**. It provides separate **Qt 6 (PySide6)** and **GTK 4 (PyGObject)** interfaces sharing the same Python cleaning engine. No browser component, server connection, telemetry or cloud upload is required.

## Official identity

- **Name:** Abskwondo
- **Tagline:** Knock out metadata
- **Publisher:** `brunonlinespace`
- **Repository:** https://github.com/suite-pythoine/abskwondo
- **Licence:** GNU GPLv3 (`GPL-3.0-only`), application-wide text at `abskwondo/LICENSE`
- **Logo:** the exact approved transparent teal circular roundel depicting a martial artist kicking metadata; original untouched PNG at `abskwondo/assets/branding/abskwondo-roundel-original.png` (1254 × 1254 RGBA). App icons are downscaled from this supplied artwork for all existing hicolor sizes, 16 through 1024 pixels.

The command icons retain their original bundled licence and attribution; colours, layouts, source-image handling and cleaning workflow are unchanged from 0.0.9.

## Launch on Fedora

Install the required native dependencies:

```bash
sudo dnf install python3-pillow python3-pyside6 python3-gobject gtk4
```

Extract `Abskwondo-0.1.0-source.zip`, change into `Abskwondo-0.1.0/`, then run:

```bash
python3 main.py               # default Qt/KDE frontend
python3 main.py --gtk         # GTK 4 frontend
python3 main.py --version     # no GUI dependencies needed
```

Alternative module launchers: `python3 -m abskwondo.qt_gui` and `python3 -m abskwondo.gtk_gui`. After Python installation the entry points are `abskwondo-qt` and `abskwondo-gtk`. The repo does not include an AppImage builder.

## Image-cleaning workflow

1. **Add Images** by browsing or drag and drop. Existing behaviour processes images on import.
2. **Inspect** supported EXIF, GPS, camera/device, timestamps, and other metadata in the inspector.
3. **Choose Output:** match original, JPEG, PNG, or WebP; JPEG/WebP quality 50–100% (default 92%). Re-Scrub All regenerates outputs from originals.
4. **Verify** the re-encoded cleaned result using the inspector. A positive result reports only the metadata checks supported by this engine; it does **not** prove anonymity.
5. **Save Selected** or **Export All as ZIP**. Original source files are never overwritten.

The image-first UI keeps the add area at the top, output settings, image queue and metadata/verification inspector side by side, and export actions below. Errors and Activity remain available. All existing native menu and keyboard shortcut behaviour is preserved.

## Supported formats and limitations

- **JPEG, PNG and WebP**, single-frame input and these three output formats.
- PNG is re-encoded and all ancillary chunks removed, including optional colour-management information (colours may change).
- JPEG and WebP re-encode pixels, which can be lossy. EXIF orientation is applied before stripping; JPEG output composites transparency on white.
- The engine accepts input images of up to **200 MiB** and **60 megapixels**.
- GIF, HEIC, TIFF, animation, audio, video, PDF and general file cleaning are unsupported.
- Faces, textual content in pixels, filenames, archive metadata and filesystem attributes may still identify people or content. **Verified clean is not a guarantee of privacy or anonymity.**
- Batch-processed image data is held in memory; large queues may exhaust RAM.

## Pythoine source structure

```text
Abskwondo-0.1.0/
├── README.md
├── main.py
├── pyproject.toml                     # agreed five-entry-root exception
├── suite-pythoine-component.json
└── abskwondo/
    ├── __init__.py
    ├── LICENSE                        # application-wide GPLv3
    ├── abskwondo.py                   # Qt/GTK selector
    ├── core.py                        # unchanged from Absqonte 0.0.9
    ├── gui_common.py                  # unchanged from Absqonte 0.0.9
    ├── qt_gui.py
    ├── gtk_gui.py
    ├── appearance.py
    ├── requirements.txt
    ├── assets/                        # approved logo, hicolor icons, unchanged commands
    ├── docs/                          # history + current rebrand audit
    ├── qa/                            # tests and source integrity checks
    └── SOURCE_MANIFEST.sha256
```

The component registration declares **no automatic file routing**, as in the previous release. The Python build metadata remains at the root so standard packaging tools can find it. All historical audit documents retain their earlier names, version statements and provenance, intentionally.

## Compliance, testing and provenance

This 0.1.0 release is an **identity-and-logo-only rebrand** of the exact issued `Absqonte-0.0.9-source.zip` (SHA-256 `5a5e1a7239c2b474465dad8f3947670e542078cc04e5982c6602583c45804cdd`). The shared image-cleaning engine (`core.py`) and queue model (`gui_common.py`) remain byte-for-byte identical; visual changes are limited to the official logo, application name and tagline. The inert `.absconde-part` temporary-file suffix in the preserved engine intentionally remains for parity; it does not appear in the user-facing application identity.

The rebrand continues the approved five-entry Pythoine source root and the prior universal source checks. **Native GUI launches on Fedora, Suite integration, AppImage/Windows EXE/Flatpak builds and end-to-end packaging acceptance have not been established** by source QA alone.

Run source tests with pytest installed:

```bash
python3 -m pytest -q abskwondo/qa
python3 -m abskwondo.qa.source_integrity
python3 main.py --version
```

The original application-wide GPLv3 and separate command-icon licensing are retained unchanged.

## Release history

Absconde 0.1–0.5 → Absqonte 0.0.6–0.0.9 → **Abskwondo 0.1.0**. This release changes the name and official artwork, not the metadata-cleaning functionality. Python treats `abskwondo` and `absqonte` as different installed distributions; uninstall a retired distribution if you no longer wish to retain its console commands. Qt/GTK UI preferences move to the new identity and may not migrate automatically.
