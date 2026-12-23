#!/usr/bin/env python3
"""Automated verification tests for scripts/generate-store-assets.py.

Usage:
    uv run --with pillow --with pytest pytest scripts/test_store_assets.py -v
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

from PIL import Image, ImageStat
import pytest

SCRIPTS_DIR = Path(__file__).resolve().parent
GENERATOR_SCRIPT = SCRIPTS_DIR / "generate-store-assets.py"

EXPECTED_ASSETS: tuple[tuple[str, str, int, int, str], ...] = (
    # Google TV / Android TV
    ("google-tv", "google-tv/icon-512x512.png", 512, 512, "PNG"),
    ("google-tv", "google-tv/feature-graphic-1024x500.png", 1024, 500, "PNG"),
    ("google-tv", "google-tv/tv-banner-1280x720.png", 1280, 720, "PNG"),
    ("google-tv", "google-tv/tv-banner-320x180.png", 320, 180, "PNG"),
    # Amazon Fire TV / Vega OS
    ("amazon-fire-vega", "amazon-fire-vega/icon-512x512.png", 512, 512, "PNG"),
    ("amazon-fire-vega", "amazon-fire-vega/icon-114x114.png", 114, 114, "PNG"),
    ("amazon-fire-vega", "amazon-fire-vega/background-1920x1080.png", 1920, 1080, "PNG"),
    ("amazon-fire-vega", "amazon-fire-vega/featured-1920x720.png", 1920, 720, "PNG"),
    # LG webOS
    ("lg-webos", "lg-webos/store-icon-400x400.png", 400, 400, "PNG"),
    ("lg-webos", "lg-webos/app-icon-130x130.png", 130, 130, "PNG"),
    ("lg-webos", "lg-webos/app-icon-80x80.png", 80, 80, "PNG"),
    ("lg-webos", "lg-webos/splash-1920x1080.png", 1920, 1080, "PNG"),
    # Samsung Tizen
    ("samsung-tizen", "samsung-tizen/icon-512x423.png", 512, 423, "PNG"),
    ("samsung-tizen", "samsung-tizen/logo-1920x1080.png", 1920, 1080, "PNG"),
    # Roku
    ("roku", "roku/poster-fhd-540x405.png", 540, 405, "PNG"),
    ("roku", "roku/poster-hd-290x218.png", 290, 218, "PNG"),
    ("roku", "roku/splash-fhd-1920x1080.jpg", 1920, 1080, "JPEG"),
    ("roku", "roku/splash-hd-1280x720.jpg", 1280, 720, "JPEG"),
    # Partner OEMs (Whale TV, Titan OS, VIZIO SmartCast, VIDAA/Hisense, TiVo OS)
    ("partner-oems", "partner-oems/icon-512x512.png", 512, 512, "PNG"),
    ("partner-oems", "partner-oems/tile-16x9-1920x1080.png", 1920, 1080, "PNG"),
    ("partner-oems", "partner-oems/tile-4x3-1200x900.png", 1200, 900, "PNG"),
    ("partner-oems", "partner-oems/banner-1280x720.png", 1280, 720, "PNG"),
    # Apple TV
    ("apple-tv", "apple-tv/app-icon-1280x768.png", 1280, 768, "PNG"),
    ("apple-tv", "apple-tv/top-shelf-wide-2320x720.png", 2320, 720, "PNG"),
)

SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


@pytest.fixture(scope="module")
def generated_output(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, dict]:
    out_dir = tmp_path_factory.mktemp("store-assets")
    result = subprocess.run(
        [sys.executable, str(GENERATOR_SCRIPT), "--out", str(out_dir)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, (
        f"Generator exited with {result.returncode}\n"
        f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    )

    manifest_path = out_dir / "manifest.json"
    assert manifest_path.is_file(), "manifest.json was not written"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    return out_dir, manifest


def test_manifest_lists_all_24_expected_assets(generated_output: tuple[Path, dict]) -> None:
    _, manifest = generated_output
    assert len(EXPECTED_ASSETS) == 24
    assert manifest["count"] == 24
    assets = manifest["assets"]
    assert isinstance(assets, list)
    assert len(assets) == 24

    expected_keys = {
        (platform, rel_path, width, height, fmt)
        for platform, rel_path, width, height, fmt in EXPECTED_ASSETS
    }
    actual_keys = {
        (item["platform"], item["path"], item["width"], item["height"], item["format"])
        for item in assets
    }
    assert actual_keys == expected_keys


@pytest.mark.parametrize(
    ("platform", "rel_path", "width", "height", "expected_format"),
    EXPECTED_ASSETS,
    ids=[entry[1] for entry in EXPECTED_ASSETS],
)
def test_generated_asset_integrity_and_visual_content(
    generated_output: tuple[Path, dict],
    platform: str,
    rel_path: str,
    width: int,
    height: int,
    expected_format: str,
) -> None:
    out_dir, manifest = generated_output
    by_path = {item["path"]: item for item in manifest["assets"]}
    assert rel_path in by_path
    entry = by_path[rel_path]

    file_path = out_dir / rel_path
    assert file_path.is_file(), f"Missing generated asset: {rel_path}"

    raw_bytes = file_path.read_bytes()
    assert len(raw_bytes) > 0, f"Empty asset file: {rel_path}"
    assert entry["platform"] == platform
    assert entry["bytes"] == len(raw_bytes)
    assert SHA256_RE.match(entry["sha256"]), f"Invalid SHA-256 format: {entry['sha256']}"
    assert entry["sha256"] == hashlib.sha256(raw_bytes).hexdigest()

    with Image.open(file_path) as img:
        assert img.size == (width, height), (
            f"{rel_path}: expected {(width, height)}, got {img.size}"
        )
        assert img.format == expected_format, (
            f"{rel_path}: expected format {expected_format}, got {img.format}"
        )
        if expected_format == "JPEG":
            assert img.mode == "RGB", f"{rel_path}: JPEG must be RGB, got {img.mode}"
        else:
            assert img.mode in {"RGB", "RGBA"}, f"{rel_path}: unexpected PNG mode {img.mode}"

        # Verify non-blank museum visual content (distinct tones + non-zero variance)
        rgb = img.convert("RGB")
        stat = ImageStat.Stat(rgb)
        assert max(stat.stddev) > 5.0, (
            f"{rel_path}: image appears blank or near-uniform (stddev={stat.stddev})"
        )

        # Verify the brand ground at the corner: forest green, or deep forest on splash screens
        corner = rgb.getpixel((0, 0))
        grounds = ((36, 76, 62), (16, 36, 29))
        assert any(all(abs(c - bg) <= 12 for c, bg in zip(corner, ground)) for ground in grounds), (
            f"{rel_path}: corner pixel {corner} is neither forest #244c3e nor deep forest #10241d"
        )
        extrema = rgb.getextrema()
        max_channel = max(high for _, high in extrema)
        min_channel = min(low for low, _ in extrema)
        assert max_channel - min_channel >= 140, (
            f"{rel_path}: insufficient visual contrast (extrema={extrema})"
        )


# Opaque square icons are cropped at most to the full inscribed circle; keep a 10% margin.
# Adaptive foregrounds use the stricter 66dp / 108dp default.
FULL_CIRCLE_SAFE_RATIO = 0.90


def _assert_inside_circular_safe_zone(
    img: Image.Image,
    *,
    label: str,
    safe_diameter_ratio: float = 66.0 / 108.0,
    transparent_bg: bool = False,
) -> None:
    """Assert every non-background pixel lies strictly inside the centered safe circle."""
    assert img.width == img.height, f"{label}: icon must be square, got {img.size}"
    size = img.width
    cx = (size - 1) / 2.0
    cy = (size - 1) / 2.0
    max_radius = (size / 2.0) * safe_diameter_ratio
    max_r2 = max_radius * max_radius

    rgba = img.convert("RGBA")
    px = rgba.load()
    bg = (36, 76, 62)
    worst_r = 0.0
    non_bg_pixels = 0

    for y in range(size):
        for x in range(size):
            r, g, b, a = px[x, y]
            if transparent_bg:
                is_fg = a > 8
            else:
                is_fg = (
                    abs(r - bg[0]) > 6
                    or abs(g - bg[1]) > 6
                    or abs(b - bg[2]) > 6
                )
            if is_fg:
                non_bg_pixels += 1
                dx = x - cx
                dy = y - cy
                dist2 = dx * dx + dy * dy
                if dist2 > worst_r * worst_r:
                    worst_r = dist2 ** 0.5
                assert dist2 <= max_r2, (
                    f"{label}: foreground pixel at ({x}, {y}) is at radius {dist2 ** 0.5:.2f}px "
                    f"> safe circle radius {max_radius:.2f}px (size={size})"
                )

    assert non_bg_pixels > (size * size * 0.05), f"{label}: icon appears blank"
    assert worst_r <= max_radius


def test_android_launcher_icons_and_banners_meet_google_tv_quality_guidelines() -> None:
    repo_root = SCRIPTS_DIR.parent
    android_res = repo_root / "platforms" / "android" / "src" / "main" / "res"

    tv_icon_path = android_res / "drawable-xhdpi" / "tv_icon.png"
    tv_fg_path = android_res / "drawable-nodpi" / "tv_icon_foreground.png"
    tv_banner_en_path = android_res / "drawable-xhdpi" / "tv_banner.png"
    tv_banner_ko_path = android_res / "drawable-ko-xhdpi" / "tv_banner.png"

    with Image.open(tv_icon_path) as img:
        assert img.size == (512, 512), f"tv_icon.png must be 512x512, got {img.size}"
        assert img.format == "PNG"
        _assert_inside_circular_safe_zone(
            img, label="drawable-xhdpi/tv_icon.png", safe_diameter_ratio=FULL_CIRCLE_SAFE_RATIO
        )

    with Image.open(tv_fg_path) as img:
        assert img.size == (512, 512), f"tv_icon_foreground.png must be 512x512, got {img.size}"
        assert img.format == "PNG"
        assert img.mode == "RGBA"
        _assert_inside_circular_safe_zone(
            img,
            label="drawable-nodpi/tv_icon_foreground.png",
            transparent_bg=True,
        )

    for label, banner_path in (
        ("drawable-xhdpi/tv_banner.png", tv_banner_en_path),
        ("drawable-ko-xhdpi/tv_banner.png", tv_banner_ko_path),
    ):
        with Image.open(banner_path) as img:
            assert img.size == (320, 180), f"{label} must be 320x180, got {img.size}"
            assert img.format == "PNG"
            stat = ImageStat.Stat(img.convert("RGB"))
            assert max(stat.stddev) > 10.0, f"{label} appears blank"

    for store_rel in (
        "docs/store-listings/assets/google-play/icon-512x512.png",
        "docs/store-listings/assets/amazon/icon-512x512.png",
    ):
        with Image.open(repo_root / store_rel) as img:
            assert img.size == (512, 512)
            _assert_inside_circular_safe_zone(img, label=store_rel, safe_diameter_ratio=FULL_CIRCLE_SAFE_RATIO)


@pytest.mark.parametrize(
    "rel_path",
    [
        "google-tv/icon-512x512.png",
        "amazon-fire-vega/icon-512x512.png",
        "amazon-fire-vega/icon-114x114.png",
        "partner-oems/icon-512x512.png",
    ],
)
def test_generated_circular_store_icons_stay_within_safe_zone(
    generated_output: tuple[Path, dict],
    rel_path: str,
) -> None:
    out_dir, _ = generated_output
    with Image.open(out_dir / rel_path) as img:
        _assert_inside_circular_safe_zone(img, label=rel_path, safe_diameter_ratio=FULL_CIRCLE_SAFE_RATIO)
