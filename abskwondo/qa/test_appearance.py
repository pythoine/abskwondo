"""Dependency-free checks for both native appearance styles and bundled mark."""
from pathlib import Path
from PIL import Image

from abskwondo.appearance import APP_ICON, BRAND_MARK, gtk_stylesheet, qt_stylesheet


def test_both_native_styles_have_complete_dark_and_light_palettes():
    for factory in (gtk_stylesheet, qt_stylesheet):
        dark = factory(True)
        light = factory(False)
        assert dark != light
        assert len(dark) > 2000 and len(light) > 2000
        assert "%(" not in dark and "%(" not in light
        assert "#54ddbe" in dark
        assert "#087e72" in light


def test_workflow_surfaces_are_present_in_both_styles():
    for factory in (gtk_stylesheet, qt_stylesheet):
        css = factory(True)
        assert "drop" in css.lower()
        assert "verdict" in css.lower()
        assert "progress" in css.lower()
        assert "primary" in css.lower()


def test_approved_roundel_is_bundled_and_used_by_both_frontends():
    assert BRAND_MARK.is_file() and APP_ICON.is_file()
    for icon, size in ((BRAND_MARK, (48, 48)), (APP_ICON, (1254, 1254))):
        with Image.open(icon) as image:
            assert image.format == "PNG"
            assert image.mode == "RGBA" and image.size == size
            assert image.getpixel((0, 0))[3] == 0
            assert image.getpixel((image.width // 2, image.height // 2))[3] > 200


def test_icon_size_family_and_removed_legacy_shield():
    assets = APP_ICON.parents[1]
    assert not (assets / "abskwondo-mark.svg").exists()
    for size in (16, 22, 24, 32, 48, 64, 128, 256, 512, 1024):
        icon = assets / "hicolor" / f"{size}x{size}" / "apps" / "abskwondo.png"
        with Image.open(icon) as image:
            assert image.size == (size, size)
            assert image.mode == "RGBA"
            assert image.getpixel((0, 0))[3] == 0
