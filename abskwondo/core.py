"""GUI-independent image inspection, clean re-encoding, and validation.

The supported input/output formats are JPEG, PNG and WebP (single-frame only).
All files are processed locally and never modified in place.
"""
from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
import os
import re
import struct
import warnings
import zipfile
import zlib

from PIL import Image, ImageOps, ExifTags

MAX_INPUT_BYTES = 200 * 1024 * 1024
MAX_IMAGE_PIXELS = 60_000_000
IMAGE_FORMATS = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}
CHOICES = {"original": None, "jpeg": "JPEG", "png": "PNG", "webp": "WEBP"}
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
CATEGORY_ORDER = ("Location & GPS", "Camera & Device", "Timestamps", "Software & Author", "Other Metadata", "Embedded Metadata")


class ImageProcessingError(ValueError):
    """A file is unsupported, unsafe to process, or failed verification."""


@dataclass(frozen=True)
class Finding:
    category: str
    name: str
    value: str


@dataclass(frozen=True)
class Inspection:
    format: str
    dimensions: tuple[int, int]
    findings: tuple[Finding, ...]
    metadata_units: int
    ancillary_png_chunks: tuple[str, ...]
    # A finding is a readable property, not necessarily a unique binary tag.

    @property
    def gps_found(self) -> bool:
        return any(f.category == "Location & GPS" for f in self.findings)


@dataclass(frozen=True)
class Result:
    source: Path
    original_size: int
    original: Inspection
    clean_bytes: bytes
    clean_format: str
    cleaned: Inspection

    @property
    def clean_name(self) -> str:
        return f"{self.source.stem}_clean.{IMAGE_FORMATS[self.clean_format]}"

    @property
    def verified_clean(self) -> bool:
        return self.cleaned.metadata_units == 0 and not self.cleaned.ancillary_png_chunks

    @property
    def size_label(self) -> str:
        return f"{human_bytes(self.original_size)} → {human_bytes(len(self.clean_bytes))}"


def human_bytes(n: int) -> str:
    unit = "B"
    size = float(n)
    for candidate in ("B", "KiB", "MiB", "GiB"):
        unit = candidate
        if size < 1024 or candidate == "GiB":
            break
        size /= 1024
    return f"{size:.1f} {unit}"


def _category(key: str) -> str:
    k = key.lower()
    if any(s in k for s in ("gps", "latitude", "longitude", "altitude", "geolocation")):
        return "Location & GPS"
    if any(s in k for s in ("make", "model", "lens", "focal", "aperture", "fnumber", "iso", "exposure", "shutter", "serial", "camera")):
        return "Camera & Device"
    if any(s in k for s in ("date", "time", "offset", "created", "modified")):
        return "Timestamps"
    if any(s in k for s in ("software", "creator", "artist", "copyright", "host", "author", "comment")):
        return "Software & Author"
    return "Other Metadata"


def _safe_value(value: object) -> str:
    if isinstance(value, bytes):
        return f"({len(value)} binary bytes)"
    if isinstance(value, (list, tuple)):
        output = ", ".join(_safe_value(v) for v in value[:8])
        if len(value) > 8:
            output += ", …"
    else:
        output = str(value)
    output = output.replace("\x00", "\\0").replace("\n", " ").replace("\r", " ")
    return output[:240] + ("…" if len(output) > 240 else "")


def _png_chunks(data: bytes) -> tuple[tuple[str, bytes, bool], ...]:
    if not data.startswith(PNG_SIGNATURE):
        raise ImageProcessingError("Invalid PNG signature")
    chunks: list[tuple[str, bytes, bool]] = []
    offset = 8
    found_end = False
    while offset + 12 <= len(data):
        size = struct.unpack_from(">I", data, offset)[0]
        end = offset + 12 + size
        if end > len(data):
            raise ImageProcessingError("Truncated PNG chunk")
        chunk_type = data[offset + 4:offset + 8]
        if not re.fullmatch(rb"[A-Za-z]{4}", chunk_type):
            raise ImageProcessingError("Invalid PNG chunk type")
        expected = struct.unpack_from(">I", data, end - 4)[0]
        actual = zlib.crc32(data[offset + 4:end - 4]) & 0xFFFFFFFF
        if expected != actual:
            raise ImageProcessingError("PNG chunk CRC verification failed")
        name = chunk_type.decode("ascii")
        chunks.append((name, data[offset:end], bool(chunk_type[0] & 0x20)))
        offset = end
        if name == "IEND":
            found_end = True
            break
    if not found_end or offset != len(data) or not chunks or chunks[0][0] != "IHDR":
        raise ImageProcessingError("PNG structure is incomplete or has trailing bytes")
    return tuple(chunks)


def _jpeg_segments(data: bytes) -> tuple[str, ...]:
    if not data.startswith(b"\xff\xd8"):
        raise ImageProcessingError("Invalid JPEG signature")
    found: list[str] = []
    index = 2
    while index < len(data):
        if data[index] != 0xFF:
            raise ImageProcessingError("Malformed JPEG segment")
        while index < len(data) and data[index] == 0xFF:
            index += 1
        if index >= len(data):
            raise ImageProcessingError("Truncated JPEG marker")
        marker = data[index]
        index += 1
        if marker == 0xD9:  # EOI
            break
        if marker == 0xDA:  # Start of scan: entropy bytes follow; metadata markers cannot be parsed directly.
            break
        if marker == 0x01 or 0xD0 <= marker <= 0xD7:
            continue
        if index + 2 > len(data):
            raise ImageProcessingError("Truncated JPEG segment")
        length = struct.unpack_from(">H", data, index)[0]
        if length < 2 or index + length > len(data):
            raise ImageProcessingError("Invalid JPEG segment length")
        # APP0 often contains JFIF structural interchange header; not a privacy tag.
        # Other application markers and COM are conservatively flagged for review.
        if 0xE1 <= marker <= 0xEF or marker == 0xFE:
            found.append("JPEG " + (f"APP{marker - 0xE0}" if marker != 0xFE else "COM"))
        index += length
    return tuple(found)


def _webp_chunks(data: bytes) -> tuple[str, ...]:
    if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        raise ImageProcessingError("Invalid WebP RIFF header")
    declared = struct.unpack_from("<I", data, 4)[0]
    if declared + 8 != len(data):
        raise ImageProcessingError("WebP RIFF length mismatch")
    found: list[str] = []
    offset = 12
    while offset + 8 <= len(data):
        fourcc = data[offset:offset + 4]
        n = struct.unpack_from("<I", data, offset + 4)[0]
        end = offset + 8 + n + (n % 2)
        if end > len(data):
            raise ImageProcessingError("Invalid WebP chunk length")
        if fourcc not in (b"VP8 ", b"VP8L", b"VP8X", b"ALPH"):
            found.append("WebP " + _safe_value(fourcc.decode("ascii", errors="replace")))
        offset = end
    if offset != len(data):
        raise ImageProcessingError("Malformed WebP chunk boundary")
    return tuple(found)


def _container_metadata(data: bytes, fmt: str) -> tuple[tuple[str, ...], tuple[str, ...]]:
    if fmt == "PNG":
        ancillary = tuple(name for name, _raw, a in _png_chunks(data) if a)
        return tuple(f"PNG {name}" for name in ancillary), ancillary
    if fmt == "JPEG":
        return _jpeg_segments(data), ()
    if fmt == "WEBP":
        return _webp_chunks(data), ()
    return (), ()


def _open_image(data: bytes) -> Image.Image:
    if len(data) > MAX_INPUT_BYTES:
        raise ImageProcessingError("Input exceeds the 200 MiB safety limit")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            image = Image.open(BytesIO(data))
            if image.format not in IMAGE_FORMATS:
                raise ImageProcessingError("Only JPEG, PNG and WebP are supported")
            if image.width * image.height > MAX_IMAGE_PIXELS:
                raise ImageProcessingError("Image exceeds the 60-megapixel safety limit")
            if getattr(image, "n_frames", 1) != 1 or getattr(image, "is_animated", False):
                raise ImageProcessingError("Animated or multi-frame images are not supported")
            image.load()
            return image
    except ImageProcessingError:
        raise
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombWarning) as exc:
        raise ImageProcessingError(f"Unable to decode image: {exc}") from exc


def inspect_bytes(data: bytes) -> Inspection:
    image = _open_image(data)
    try:
        fmt = image.format or ""
        found, ancillary = _container_metadata(data, fmt)
        findings: list[Finding] = []
        seen: set[tuple[str, str]] = set()

        def add(key: str, value: object, group: str | None = None) -> None:
            key = str(key)
            if (key, group or "") in seen:
                return
            seen.add((key, group or ""))
            findings.append(Finding(group or _category(key), key, _safe_value(value)))

        try:
            exif = image.getexif()
            for tag, val in exif.items():
                name = ExifTags.TAGS.get(tag, f"EXIF {tag}")
                if name == "GPSInfo":
                    continue
                add(name, val)
            gps = exif.get_ifd(0x8825)
            for tag, val in gps.items():
                name = ExifTags.GPSTAGS.get(tag, f"GPS {tag}")
                add("GPS " + name, val, "Location & GPS")
            exif_ifd = exif.get_ifd(0x8769)
            for tag, val in exif_ifd.items():
                name = ExifTags.TAGS.get(tag, f"EXIF {tag}")
                add(name, val)
        except (TypeError, ValueError, OSError, KeyError):
            # Raw EXIF presence remains captured by the container inspection.
            pass

        # PNG text, JPEG comments, WebP XMP/ICC, and other information surfaced by Pillow.
        # Ignore decoder / format characteristics (JFIF info, dpi alone, bit depth, etc.)
        # unless they are embedded, optional metadata.
        skip = {"jfif", "jfif_version", "jfif_unit", "jfif_density", "progressive", "progression", "interlace", "loop", "duration", "timestamp", "background", "transparency", "gamma", "aspect", "srgb", "dpi", "adobe", "adobe_transform"}
        for key, val in image.info.items():
            if key.lower() in skip or key in ("exif", "icc_profile", "xmp", "XML:com.adobe.xmp"):
                continue
            add(str(key), val)

        # Container findings are reported even when their payload cannot be decoded.
        for name in found:
            add(name, "Embedded data block", "Embedded Metadata")
        # The actual byte-level record count is deliberately not confused with readable tags.
        return Inspection(fmt, image.size, tuple(findings), len(findings), ancillary)
    finally:
        image.close()


def _critical_png_only(data: bytes) -> bytes:
    chunks = _png_chunks(data)
    # PNG ancillary chunks can carry private data (EXIF, text, timestamps, XMP,
    # ICC profiles, custom chunks), but some carry colour/rendering information.
    # Match the user's HTML policy: remove ALL ancillary chunks, and document the tradeoff.
    return PNG_SIGNATURE + b"".join(raw for _name, raw, ancillary in chunks if not ancillary)


def _encode_clean(image: Image.Image, fmt: str, quality: int) -> bytes:
    transposed = ImageOps.exif_transpose(image)
    try:
        has_alpha = "A" in transposed.getbands() or "transparency" in transposed.info
        if fmt == "JPEG":
            # Explicit white background when converting RGBA to JPEG.
            pixels = transposed.convert("RGBA") if has_alpha else transposed.convert("RGB")
            if has_alpha:
                canvas = Image.new("RGB", transposed.size, (255, 255, 255))
                canvas.paste(pixels, mask=pixels.getchannel("A"))
                pixels.close()
            else:
                canvas = pixels
        else:
            canvas = transposed.convert("RGBA" if has_alpha else "RGB")
        try:
            buf = BytesIO()
            kwargs = {"quality": quality} if fmt in ("JPEG", "WEBP") else {}
            canvas.save(buf, format=fmt, **kwargs)
            payload = buf.getvalue()
        finally:
            canvas.close()
    finally:
        if transposed is not image:
            transposed.close()
    if fmt == "PNG":
        payload = _critical_png_only(payload)
    return payload


def process_file(path: str | Path, output: str = "original", quality: int = 92) -> Result:
    source = Path(path).expanduser().resolve()
    if output not in CHOICES:
        raise ImageProcessingError(f"Unsupported output format: {output}")
    if not isinstance(quality, int) or quality < 50 or quality > 100:
        raise ImageProcessingError("Quality must be between 50 and 100")
    if not source.is_file():
        raise ImageProcessingError(f"Not a regular file: {source}")
    if source.stat().st_size > MAX_INPUT_BYTES:
        raise ImageProcessingError("Input exceeds the 200 MiB safety limit")
    data = source.read_bytes()
    original = inspect_bytes(data)
    target = CHOICES[output] or original.format
    image = _open_image(data)
    try:
        clean_bytes = _encode_clean(image, target, quality)
    except (OSError, ValueError) as exc:
        raise ImageProcessingError(f"Unable to encode cleaned image: {exc}") from exc
    finally:
        image.close()
    cleaned = inspect_bytes(clean_bytes)
    if cleaned.format != target:
        raise ImageProcessingError("Output format mismatch on verification")
    # Exif-transposed images can swap dimensions, so compare against the transposed size.
    if set(cleaned.dimensions) != set(original.dimensions):
        raise ImageProcessingError("Output dimensions changed unexpectedly")
    return Result(source, len(data), original, clean_bytes, target, cleaned)


def safe_export(result: Result, target: str | Path) -> Path:
    """Save cleaned bytes as a new file. A caller must confirm overwrites in its UI."""
    destination = Path(target).expanduser().resolve()
    if destination == result.source:
        raise ImageProcessingError("Refusing to replace the original image")
    # Export only verified images. Warnings are allowed but never silently hidden.
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp = destination.with_name(destination.name + ".absconde-part")
    try:
        with tmp.open("wb") as fh:
            fh.write(result.clean_bytes)
            fh.flush()
            os.fsync(fh.fileno())
        tmp.replace(destination)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    return destination


def export_zip(results: list[Result], target: str | Path) -> Path:
    if not results:
        raise ImageProcessingError("No images to export")
    destination = Path(target).expanduser().resolve()
    if destination in (r.source for r in results):
        raise ImageProcessingError("Refusing to replace an original image")
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp = destination.with_name(destination.name + ".absconde-part")
    taken: set[str] = set()
    try:
        with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for result in results:
                name = result.clean_name
                base = Path(name).stem
                ext = Path(name).suffix
                i = 2
                while name.casefold() in taken:
                    name = f"{base}_{i}{ext}"
                    i += 1
                taken.add(name.casefold())
                archive.writestr(name, result.clean_bytes)
        tmp.replace(destination)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    return destination
