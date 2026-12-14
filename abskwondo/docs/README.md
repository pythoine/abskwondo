<p align="center">
  <a href="https://github.com/pythoine/abskwondo">
    <img
      src="abskwondo/assets/hicolor/256x256/apps/abskwondo.png"
      alt="Abskwondo"
      width="256"
    >
  </a>
</p>

# Abskwondo

**Knock out metadata.**

Abskwondo is a lightweight, offline image metadata inspector and cleaner built with Python. It provides separate native **Qt 6** and **GTK 4** interfaces backed by one shared image-processing engine. The application examines metadata present in ordinary image files, creates cleaned copies, and checks the resulting output without uploading images to a server.

Current release: **0.1.4**

Repository: <https://github.com/pythoine/abskwondo>

## What Abskwondo is

Abskwondo is designed for people who want to inspect and remove supported metadata from their images before keeping or sharing a copy. It focuses on ordinary **JPEG, PNG and WebP** files rather than becoming an image editor, document cleaner, archive utility, or general-purpose file inspector.

The Qt and GTK frontends have separate native interfaces but use the same Python inspection, cleaning, verification, and export functions. Image processing takes place locally. Adding images initiates processing using the current output settings; it does not modify their original files.

Verification describes the checks performed by the engine. It must not be interpreted as proof that an image, its contents, or the person sharing it is anonymous.

## Highlights

- Native **Qt 6 (PySide6)** and **GTK 4 (PyGObject)** interfaces with a shared Python processing core.
- Offline image processing without browser components, server uploads, or telemetry.
- **JPEG, PNG and WebP** input and output, including a **Match Original** format option.
- Inspection of supported **EXIF, GPS, timestamps, device information and embedded metadata**.
- Re-encoding of images to create separate cleaned copies.
- **PNG ancillary-chunk removal**, including optional metadata-bearing chunks.
- Post-cleaning inspection of output bytes and visible verification results.
- Multi-image queue with background processing, image preview, and progress indication.
- **Re-Scrub All** to regenerate cleaned images from their original sources with new settings.
- **Save Selected** and **Export All as ZIP**, with duplicate ZIP member names disambiguated.
- Source-image overwrite protection for direct export and whole-queue ZIP export.
- Light/dark styling, text-only menu and command actions, keyboard shortcuts, and resizable queue/inspector panels.

## Interface

Abskwondo uses the same image-first workflow in its two native frontends: add area and cleaning settings above a side-by-side **Image Queue** and **Image Inspector**, followed by progress and export controls below.

The application menus are:

**File · Images · View · Help**

### File

- **Add Images…** — browse for local JPEG, PNG or WebP images.
- **Save Selected…** — save the cleaned result of the selected image to a chosen destination.
- **Export All as ZIP…** — export available cleaned results in one ZIP archive.
- **Exit** — close the application.

### Images

- **Re-Scrub All** — reprocess images from their original files with the selected output settings.
- **Remove Selected** — remove the selected image from the queue.
- **Clear Queue** — remove all queued images.
- **Output Format** — choose Match Original, JPEG, PNG or WebP.

Image quality can be adjusted from **50–100%**, defaulting to **92%**. Quality applies to JPEG and WebP encoding; it is not a PNG compression-quality setting.

### View

The right-hand inspector contains these views:

- **Metadata & Verification** — original metadata findings and cleaned-output checks.
- **Errors** — problems encountered during inspection or processing.
- **Activity** — processing and queue activity.

### Help

- **Keyboard Shortcuts** — built-in shortcut reference.
- **About Abskwondo** — Nuxpad-convention About window, with the official roundel, slogan, repository and author attribution.

## Image inspection

Abskwondo examines supported image metadata before cleaning. Its inspection results can include **Location & GPS**, device/camera information, dates and times, software and authorship information, and embedded metadata blocks exposed by the image decoder or container parser.

The inspector also presents file and image properties such as format, dimensions, and available size information. These properties are useful for inspection, but are not necessarily private metadata that should be counted as removed.

Unsupported or unrecognised metadata may remain undetected. A zero finding count means no remaining findings were detected by the implemented checks, not that every possible metadata carrier was exhaustively analysed.

## Cleaning and verification

The engine decodes an input image, applies EXIF orientation, encodes a fresh JPEG, PNG, or WebP image, then inspects the resulting bytes again.

- **JPEG** is re-encoded without copying original EXIF and other optional metadata segments.
- **PNG** is re-encoded and then rebuilt with only critical PNG chunks. Ancillary chunks may contain EXIF, text, timestamps, colour profiles, or other information, and are removed regardless of whether they are privacy-related.
- **WebP** is re-encoded and its output is reinspected for supported metadata blocks.
- **JPEG conversion** places transparent image content over a white background because JPEG does not support transparency.

The checker validates the output format and expected image dimensions and reports findings it can detect in the cleaned image. It does not promise identical pixel colours, lossless re-encoding, complete identification of embedded information, or anonymity.

PNG ancillary-chunk removal may change colour appearance, and JPEG/WebP encoding may change image quality or size. Review important images before distribution.

## Batch processing and export

Images can be added individually or in groups. The queue displays processing status and allows you to select a file for preview and inspection. **Re-Scrub All** always uses the original input rather than repeatedly recompressing a previous cleaned result.

**Save Selected…** writes the chosen cleaned output to a user-selected path. **Export All as ZIP…** writes cleaned results to a ZIP archive, renaming repeated member names as necessary so they do not collide.

The engine refuses to export directly over a source image. Export destinations must be chosen separately, and both frontends handle destination selection. The application keeps processed image data in memory during a session, so large queues can require substantial RAM.

## File handling and drag and drop

The add area supports browsing and dragging **local image files** into the application. Only JPEG, PNG and WebP are supported by the cleaning engine; a filename extension alone is not sufficient to make an unsupported or malformed image valid.

The engine enforces limits of **200 MiB per input** and **60 megapixels per image**. Animated or multi-frame images are unsupported. GIF, TIFF, HEIC, PDF, audio, video and other general file types are outside the current scope.

The original image files are not modified by inspection, queue processing, or export. As with any privacy tool, file names, surrounding documents, archive properties, visible faces, readable text, landmarks, and other pixel content may still disclose identifying information.

## Appearance

Abskwondo has coordinated light and dark styling with teal accents. The Qt interface chooses its styling from its starting window palette; the GTK interface uses GTK theme preferences. No embedded browser is needed for either frontend.

The official application icon is the approved **transparent teal roundel** showing a martial artist kicking image metadata. It remains the application identity across the native interfaces and installed icon sizes.

## Useful keyboard shortcuts

| Command | Shortcut |
| --- | --- |
| Add Images | `Ctrl+O` |
| Save Selected | `Ctrl+S` |
| Export All as ZIP | `Ctrl+Shift+S` |
| Re-Scrub All | `Ctrl+R` |
| Remove Selected | `Delete` |
| Clear Queue | `Ctrl+L` |
| Metadata & Verification | `Ctrl+1` |
| Errors | `Ctrl+2` |
| Activity | `Ctrl+3` |
| Exit | `Ctrl+Q` |

The complete supported list is also displayed by **Help → Keyboard Shortcuts**.

## Running from source

Abskwondo requires **Python 3.11 or later**, **Pillow 10 or later**, and the native GUI bindings for the interface you choose.

On Fedora, install the required host packages for the two frontends:

```bash
sudo dnf install python3-pillow python3-pyside6 python3-gobject gtk4
```

From the extracted source root, start **Qt (default)**:

```bash
python3 main.py
```

Or start **GTK 4**:

```bash
python3 main.py --gtk
```

The version probe is available without loading a graphical toolkit:

```bash
python3 -S main.py --version
```

The standard Python package entry points are `abskwondo-qt` and `abskwondo-gtk` after installation with their respective runtime dependencies. The source distribution uses the Pythoine five-entry root convention: `README.md`, `main.py`, `pyproject.toml`, `suite-pythoine-component.json`, and `abskwondo/`. The root TOML is the agreed packaging exception.

## Building the AppImage

**No AppImage build script is included in the current source.** AppImage, Windows EXE, and Flatpak packaging are not claimed as supported or validated outputs of this release. Packaging should be handled by a separately validated Pythoine build workflow rather than assumed from a successful Python source or wheel build.

## Validation

Run the source-level automated tests from the extracted source root, with `pytest` available:

```bash
python3 -m pytest -q abskwondo/qa
python3 -m abskwondo.qa.source_integrity
python3 -S main.py --version
```

The source QA covers the image-processing engine, application identity, structure, artwork integrity, and full source-manifest checks. The **0.1.1** release is verified using its bundled source QA after archive extraction, along with Python wheel packaging checks. These results do not establish native interactive Qt/GTK behaviour on Fedora, Suite Pythoine integration, or AppImage/EXE/Flatpak runtime acceptance; those remain to be validated.

## Configuration

The Qt frontend uses Qt's per-user **QSettings** store with organisation `brunonlinespace` and application `abskwondo-qt`. The exact location depends on Qt and the host environment.

GTK stores its queue-divider preference at:

```text
~/.config/brunonlinespace/abskwondo/gtk.json
```

These preferences control the interface rather than modifying source images. The queue itself is in memory and is not presented as a permanent image library.

## Scope

Abskwondo is an **offline image metadata inspector and cleaner** for single-frame JPEG, PNG and WebP files. It does not edit pixels as an image editor, guarantee removal of every possible identifying trace, inspect arbitrary file types, or replace professional privacy review.

Its purpose is to help identify supported embedded metadata, produce new image copies without copying recognised metadata, and report what the implemented verification checks can and cannot establish.

## License

Abskwondo is licensed under the **GNU General Public License version 3 only (GPL-3.0-only)**.

Published by **brunonlinespace**. See the root `LICENSE` for the full application licence.

## Links

- Abskwondo: <https://github.com/pythoine/abskwondo>
- Issues: <https://github.com/pythoine/abskwondo/issues>
- Suite Pythoine: <https://github.com/pythoine/suite>
- Publisher: <https://github.com/brunonlinespace/>

Copyright © 2026 Bruno Machado.
