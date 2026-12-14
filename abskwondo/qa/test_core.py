"""Core regression tests; no Qt or GTK installation is needed."""
from io import BytesIO
from pathlib import Path
import struct
import zlib
import zipfile

import pytest
from PIL import Image, PngImagePlugin, features

from abskwondo.core import (
    ImageProcessingError, PNG_SIGNATURE, _png_chunks, export_zip,
    inspect_bytes, process_file, safe_export,
)


def make_image(path: Path, fmt: str, *, rgb=(30, 140, 220)) -> None:
    im = Image.new("RGB", (48, 27), rgb)
    try:
        if fmt == "JPEG":
            exif = Image.Exif()
            exif[0x010F] = "TopSecret Camera"
            exif[0x0112] = 6  # rotation before stripping
            im.save(path, format=fmt, exif=exif.tobytes())
        elif fmt == "PNG":
            info = PngImagePlugin.PngInfo()
            info.add_text("Author", "Sensitive identity")
            info.add_text("Creation Time", "2026-01-01")
            im.save(path, format=fmt, pnginfo=info)
        elif fmt == "WEBP":
            exif = Image.Exif()
            exif[0x010F] = "TopSecret Camera"
            im.save(path, format=fmt, exif=exif.tobytes())
        else:
            raise AssertionError(fmt)
    finally:
        im.close()


def insert_chunk(data: bytes, name: bytes, payload: bytes) -> bytes:
    assert data.startswith(PNG_SIGNATURE) and len(name) == 4
    first_len = struct.unpack_from(">I", data, 8)[0]
    after_ihdr = 8 + 12 + first_len
    chunk = struct.pack(">I", len(payload)) + name + payload
    chunk += struct.pack(">I", zlib.crc32(name + payload) & 0xFFFFFFFF)
    return data[:after_ihdr] + chunk + data[after_ihdr:]


def test_jpeg_exif_removed_and_orientation_applied(tmp_path):
    source = tmp_path / "photo.jpg"
    make_image(source, "JPEG")
    original = inspect_bytes(source.read_bytes())
    assert original.metadata_units > 0
    result = process_file(source)
    assert result.clean_format == "JPEG"
    assert result.verified_clean
    assert result.cleaned.dimensions == (27, 48)
    with Image.open(BytesIO(result.clean_bytes)) as image:
        assert len(image.getexif()) == 0


def test_png_text_and_custom_ancillary_chunks_removed(tmp_path):
    source = tmp_path / "photo.png"
    make_image(source, "PNG")
    source.write_bytes(insert_chunk(source.read_bytes(), b"deBG", b"possible fingerprint"))
    original = inspect_bytes(source.read_bytes())
    assert "deBG" in original.ancillary_png_chunks
    assert "tEXt" in original.ancillary_png_chunks
    result = process_file(source)
    assert result.clean_format == "PNG"
    assert result.verified_clean
    assert result.cleaned.ancillary_png_chunks == ()
    assert [kind for kind, _raw, _ancillary in _png_chunks(result.clean_bytes)] == ["IHDR", "IDAT", "IEND"]


@pytest.mark.skipif(not features.check("webp"), reason="Pillow built without WebP")
def test_webp_exif_removed(tmp_path):
    source = tmp_path / "photo.webp"
    make_image(source, "WEBP")
    assert inspect_bytes(source.read_bytes()).metadata_units > 0
    result = process_file(source)
    assert result.clean_format == "WEBP"
    assert result.verified_clean


@pytest.mark.parametrize("target", ["jpeg", "png", "webp"])
def test_png_to_other_formats(tmp_path, target):
    if target == "webp" and not features.check("webp"):
        pytest.skip("WebP unavailable")
    source = tmp_path / "picture.png"
    make_image(source, "PNG")
    result = process_file(source, output=target, quality=83)
    assert result.clean_format == target.upper()
    assert result.verified_clean
    assert result.clean_name == f"picture_clean.{('jpg' if target == 'jpeg' else target)}"


def test_png_alpha_jpeg_background_is_white(tmp_path):
    source = tmp_path / "transparent.png"
    image = Image.new("RGBA", (20, 20), (100, 200, 30, 0))
    image.save(source)
    result = process_file(source, output="jpeg", quality=95)
    assert result.verified_clean
    with Image.open(BytesIO(result.clean_bytes)) as output:
        r, g, b = output.getpixel((10, 10))
        assert min(r, g, b) >= 245


def test_original_source_is_never_overwritten(tmp_path):
    source = tmp_path / "original.png"
    make_image(source, "PNG")
    original_bytes = source.read_bytes()
    result = process_file(source)
    with pytest.raises(ImageProcessingError, match="Refusing"):
        safe_export(result, source)
    assert source.read_bytes() == original_bytes
    saved = safe_export(result, tmp_path / "clean.png")
    assert saved.read_bytes() == result.clean_bytes
    assert source.read_bytes() == original_bytes


def test_zip_duplicate_names_are_disambiguated(tmp_path):
    first = tmp_path / "a" / "photo.png"
    second = tmp_path / "b" / "photo.png"
    first.parent.mkdir()
    second.parent.mkdir()
    make_image(first, "PNG")
    make_image(second, "PNG", rgb=(10, 20, 30))
    results = [process_file(first), process_file(second)]
    zip_path = export_zip(results, tmp_path / "archive.zip")
    with zipfile.ZipFile(zip_path) as archive:
        assert archive.namelist() == ["photo_clean.png", "photo_clean_2.png"]
        for name in archive.namelist():
            assert inspect_bytes(archive.read(name)).metadata_units == 0


def test_rejects_invalid_and_unsupported(tmp_path):
    source = tmp_path / "bad.png"
    source.write_bytes(b"not an image")
    with pytest.raises(ImageProcessingError):
        process_file(source)
    source.write_bytes(b"\0" * 128)
    with pytest.raises(ImageProcessingError):
        process_file(source, output="pdf")


def test_png_crc_corruption_rejected(tmp_path):
    source = tmp_path / "photo.png"
    make_image(source, "PNG")
    raw = bytearray(source.read_bytes())
    raw[-6] ^= 1  # Corrupt final PNG chunk CRC
    source.write_bytes(raw)
    with pytest.raises(ImageProcessingError):
        process_file(source)


def test_animated_gif_not_accepted(tmp_path):
    source = tmp_path / "a.gif"
    Image.new("RGB", (2, 2)).save(source)
    with pytest.raises(ImageProcessingError, match="Only JPEG, PNG and WebP"):
        process_file(source)
