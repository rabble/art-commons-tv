#!/usr/bin/env python3
"""Generate cross-TV app store submission visual assets for Art Commons TV.

Reuses the museum gallery-frame emblem and OLED-safe palette from
``scripts/generate-icons.py`` to render 4x-supersampled icons, banners,
posters, and splash backgrounds for every supported TV store platform,
along with a ``manifest.json`` inventory.

Usage:
    uv run --with pillow python3 scripts/generate-store-assets.py
    uv run --with pillow python3 scripts/generate-store-assets.py --out build/store-assets
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import importlib.util
import json
from pathlib import Path
from types import ModuleType
from typing import Iterable, Sequence

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT_DIR = ROOT / "build" / "store-assets"
FONTS_DIR = ROOT / "site" / "assets" / "fonts"


def _load_icon_generator() -> ModuleType:
    """Load scripts/generate-icons.py so palette and emblem stay single-sourced."""
    icons_path = Path(__file__).resolve().parent / "generate-icons.py"
    spec = importlib.util.spec_from_file_location("art_commons_generate_icons", icons_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load emblem generator from {icons_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_ICONS = _load_icon_generator()

# Shared gallery palette from scripts/generate-icons.py
BG_CHARCOAL = _ICONS.BG_CHARCOAL
MAT_CHARCOAL = _ICONS.MAT_CHARCOAL
CANVAS_SLATE = _ICONS.CANVAS_SLATE
GOLD_PRIMARY = _ICONS.GOLD_PRIMARY
GOLD_HIGHLIGHT = _ICONS.GOLD_HIGHLIGHT
GOLD_SHADOW = _ICONS.GOLD_SHADOW
CREAM_FILLET = _ICONS.CREAM_FILLET
CREAM_MUTED = _ICONS.CREAM_MUTED
SUPERSAMPLE = _ICONS.SUPERSAMPLE
_draw_emblem = _ICONS._draw_emblem

# Subtle architectural line colors derived from the gallery charcoal palette
BORDER_SUBTLE = (38, 38, 43, 255)
HAIRLINE_DARK = (32, 32, 37, 255)
GOLD_RULE = (204, 171, 108, 130)
GOLD_SUBTLE = (204, 171, 108, 210)

WORDMARK = "Art Commons TV"
TAGLINE = "OPEN MUSEUM GALLERY"

# Curated fallback font search paths (bundled TTF/OTF fonts take priority)
_SERIF_FONT_CANDIDATES = (
    "/System/Library/Fonts/Supplemental/Georgia.ttf",
    "/System/Library/Fonts/NewYork.ttf",
    "/System/Library/Fonts/Supplemental/Baskerville.ttc",
    "/System/Library/Fonts/Palatino.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSerif-Regular.ttf",
)

_SANS_FONT_CANDIDATES = (
    "/System/Library/Fonts/HelveticaNeue.ttc",
    "/System/Library/Fonts/Supplemental/Futura.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
)

# Minimal geometric stroke glyphs for deterministic fallback if no TrueType font works
_VECTOR_GLYPHS: dict[str, tuple[tuple[tuple[float, float], ...], ...]] = {
    "A": (((0.0, 1.0), (0.5, 0.0), (1.0, 1.0)), ((0.2, 0.65), (0.8, 0.65))),
    "C": (((0.95, 0.2), (0.65, 0.0), (0.25, 0.0), (0.0, 0.25), (0.0, 0.75), (0.25, 1.0), (0.65, 1.0), (0.95, 0.8)),),
    "E": (((0.95, 0.0), (0.05, 0.0), (0.05, 1.0), (0.95, 1.0)), ((0.05, 0.5), (0.78, 0.5))),
    "G": (((0.95, 0.2), (0.65, 0.0), (0.25, 0.0), (0.0, 0.25), (0.0, 0.75), (0.25, 1.0), (0.75, 1.0), (0.95, 0.78), (0.95, 0.52), (0.52, 0.52)),),
    "L": (((0.1, 0.0), (0.1, 1.0), (0.95, 1.0)),),
    "M": (((0.0, 1.0), (0.0, 0.0), (0.5, 0.58), (1.0, 0.0), (1.0, 1.0)),),
    "N": (((0.05, 1.0), (0.05, 0.0), (0.95, 1.0), (0.95, 0.0)),),
    "O": (((0.25, 0.0), (0.75, 0.0), (1.0, 0.25), (1.0, 0.75), (0.75, 1.0), (0.25, 1.0), (0.0, 0.75), (0.0, 0.25), (0.25, 0.0)),),
    "P": (((0.08, 1.0), (0.08, 0.0), (0.72, 0.0), (0.95, 0.16), (0.95, 0.42), (0.72, 0.56), (0.08, 0.56)),),
    "R": (((0.08, 1.0), (0.08, 0.0), (0.72, 0.0), (0.95, 0.16), (0.95, 0.4), (0.72, 0.54), (0.08, 0.54)), ((0.55, 0.54), (0.95, 1.0))),
    "S": (((0.92, 0.16), (0.68, 0.0), (0.28, 0.0), (0.05, 0.16), (0.05, 0.36), (0.28, 0.48), (0.72, 0.54), (0.95, 0.68), (0.95, 0.85), (0.7, 1.0), (0.26, 1.0), (0.05, 0.84)),),
    "T": (((0.0, 0.0), (1.0, 0.0)), ((0.5, 0.0), (0.5, 1.0))),
    "U": (((0.08, 0.0), (0.08, 0.74), (0.3, 1.0), (0.7, 1.0), (0.92, 0.74), (0.92, 0.0)),),
    "V": (((0.0, 0.0), (0.5, 1.0), (1.0, 0.0)),),
    "Y": (((0.0, 0.0), (0.5, 0.52), (1.0, 0.0)), ((0.5, 0.52), (0.5, 1.0))),
    " ": (),
}


@dataclass(frozen=True)
class AssetSpec:
    platform: str
    filename: str
    width: int
    height: int
    fmt: str      # "PNG" or "JPEG"
    layout: str   # "icon", "poster", "banner", "splash"

    @property
    def rel_path(self) -> str:
        return f"{self.platform}/{self.filename}"


ASSET_SPECS: tuple[AssetSpec, ...] = (
    # Google TV / Android TV
    AssetSpec("google-tv", "icon-512x512.png", 512, 512, "PNG", "circular_icon"),
    AssetSpec("google-tv", "feature-graphic-1024x500.png", 1024, 500, "PNG", "banner"),
    AssetSpec("google-tv", "tv-banner-1280x720.png", 1280, 720, "PNG", "banner"),
    AssetSpec("google-tv", "tv-banner-320x180.png", 320, 180, "PNG", "banner"),
    # Amazon Fire TV / Vega OS
    AssetSpec("amazon-fire-vega", "icon-512x512.png", 512, 512, "PNG", "circular_icon"),
    AssetSpec("amazon-fire-vega", "icon-114x114.png", 114, 114, "PNG", "circular_icon"),
    AssetSpec("amazon-fire-vega", "background-1920x1080.png", 1920, 1080, "PNG", "splash"),
    AssetSpec("amazon-fire-vega", "featured-1920x720.png", 1920, 720, "PNG", "banner"),
    # LG webOS
    AssetSpec("lg-webos", "store-icon-400x400.png", 400, 400, "PNG", "icon"),
    AssetSpec("lg-webos", "app-icon-130x130.png", 130, 130, "PNG", "icon"),
    AssetSpec("lg-webos", "app-icon-80x80.png", 80, 80, "PNG", "icon"),
    AssetSpec("lg-webos", "splash-1920x1080.png", 1920, 1080, "PNG", "splash"),
    # Samsung Tizen
    AssetSpec("samsung-tizen", "icon-512x423.png", 512, 423, "PNG", "icon"),
    AssetSpec("samsung-tizen", "logo-1920x1080.png", 1920, 1080, "PNG", "splash"),
    # Roku
    AssetSpec("roku", "poster-fhd-540x405.png", 540, 405, "PNG", "poster"),
    AssetSpec("roku", "poster-hd-290x218.png", 290, 218, "PNG", "poster"),
    AssetSpec("roku", "splash-fhd-1920x1080.jpg", 1920, 1080, "JPEG", "splash"),
    AssetSpec("roku", "splash-hd-1280x720.jpg", 1280, 720, "JPEG", "splash"),
    # Partner OEMs (Whale TV, Titan OS, VIZIO SmartCast, VIDAA/Hisense, TiVo OS)
    AssetSpec("partner-oems", "icon-512x512.png", 512, 512, "PNG", "circular_icon"),
    AssetSpec("partner-oems", "tile-16x9-1920x1080.png", 1920, 1080, "PNG", "banner"),
    AssetSpec("partner-oems", "tile-4x3-1200x900.png", 1200, 900, "PNG", "poster"),
    AssetSpec("partner-oems", "banner-1280x720.png", 1280, 720, "PNG", "banner"),
    # Apple TV (tvOS)
    AssetSpec("apple-tv", "app-icon-1280x768.png", 1280, 768, "PNG", "icon"),
    AssetSpec("apple-tv", "top-shelf-wide-2320x720.png", 2320, 720, "PNG", "banner"),
)


def _discover_bundled_font(prefer_serif: bool) -> Path | None:
    """Return a bundled TTF/OTF font in site/assets/fonts if available."""
    if not FONTS_DIR.is_dir():
        return None
    font_files = sorted(
        p for p in FONTS_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in {".ttf", ".otf"}
    )
    if not font_files:
        return None
    preferred_tokens = ("serif", "instrument", "garamond", "georgia") if prefer_serif else ("sans", "dm-sans", "inter")
    for path in font_files:
        lower = path.name.lower()
        if any(token in lower for token in preferred_tokens) and "italic" not in lower:
            return path
    return font_files[0]


def _load_font(size: int, *, prefer_serif: bool = True) -> ImageFont.FreeTypeFont | None:
    """Load a crisp TrueType/OpenType font at `size`, or None for vector fallback."""
    font_size = max(12, int(round(size)))
    bundled = _discover_bundled_font(prefer_serif=prefer_serif)
    candidates: list[str] = []
    if bundled is not None:
        candidates.append(str(bundled))
    candidates.extend(_SERIF_FONT_CANDIDATES if prefer_serif else _SANS_FONT_CANDIDATES)

    for candidate in candidates:
        path = Path(candidate)
        if not path.is_file():
            continue
        try:
            return ImageFont.truetype(str(path), size=font_size)
        except OSError:
            continue

    try:
        loaded = ImageFont.load_default(size=font_size)
        if isinstance(loaded, ImageFont.FreeTypeFont):
            return loaded
    except TypeError:
        pass
    return None


def _measure_vector_text(text: str, height: float, tracking: float) -> float:
    glyph_w = height * 0.62
    space_w = height * 0.42
    total = 0.0
    upper = text.upper()
    for idx, ch in enumerate(upper):
        total += space_w if ch == " " else glyph_w
        if idx + 1 < len(upper):
            total += tracking
    return total


def _draw_vector_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    x: float,
    y: float,
    height: float,
    color: tuple[int, int, int, int],
    tracking: float,
) -> None:
    glyph_w = height * 0.62
    space_w = height * 0.42
    stroke = max(1, round(height * 0.085))
    cursor = x
    for ch in text.upper():
        if ch == " ":
            cursor += space_w + tracking
            continue
        strokes = _VECTOR_GLYPHS.get(ch)
        if strokes:
            for polyline in strokes:
                pts = [(cursor + px * glyph_w, y + py * height) for px, py in polyline]
                draw.line(pts, fill=color, width=stroke, joint="curve")
        cursor += glyph_w + tracking


def _measure_tracked_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont | None,
    size: float,
    tracking: float,
) -> tuple[float, float]:
    """Return (width, height) for `text` rendered with optional letter tracking."""
    if font is None:
        return (_measure_vector_text(text, size * 0.72, tracking), size * 0.72)
    if tracking <= 0:
        bbox = draw.textbbox((0, 0), text, font=font)
        return (float(bbox[2] - bbox[0]), float(bbox[3] - bbox[1]))
    total_w = 0.0
    max_h = 0.0
    for idx, ch in enumerate(text):
        adv = float(draw.textlength(ch, font=font))
        bbox = draw.textbbox((0, 0), ch, font=font)
        max_h = max(max_h, float(bbox[3] - bbox[1]))
        total_w += adv
        if idx + 1 < len(text):
            total_w += tracking
    return (total_w, max_h if max_h > 0 else size * 0.75)


def _draw_tracked_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    x: float,
    y: float,
    font: ImageFont.FreeTypeFont | None,
    size: float,
    color: tuple[int, int, int, int],
    tracking: float = 0.0,
) -> None:
    """Draw `text` with top-left aligned at `(x, y)`."""
    if font is None:
        _draw_vector_text(draw, text, x, y, size * 0.72, color, tracking)
        return
    if tracking <= 0:
        bbox = draw.textbbox((0, 0), text, font=font)
        draw.text((x - bbox[0], y - bbox[1]), text, font=font, fill=color)
        return
    # Compute shared baseline offset from full string so glyph baselines stay aligned
    ref_bbox = draw.textbbox((0, 0), text, font=font)
    cursor = x
    for idx, ch in enumerate(text):
        draw.text((cursor, y - ref_bbox[1]), ch, font=font, fill=color)
        cursor += float(draw.textlength(ch, font=font))
        if idx + 1 < len(text):
            cursor += tracking


def _fit_font_for_width(
    draw: ImageDraw.ImageDraw,
    text: str,
    target_size: float,
    max_width: float,
    *,
    prefer_serif: bool,
    tracking_ratio: float = 0.0,
) -> tuple[ImageFont.FreeTypeFont | None, float, float, float, float]:
    """Scale font down if needed so rendered text fits inside `max_width`."""
    size = target_size
    for _ in range(10):
        font = _load_font(int(round(size)), prefer_serif=prefer_serif)
        tracking = size * tracking_ratio
        tw, th = _measure_tracked_text(draw, text, font, size, tracking)
        if tw <= max_width or size <= 14:
            return (font, size, tracking, tw, th)
        size *= max_width / tw * 0.96
    font = _load_font(int(round(size)), prefer_serif=prefer_serif)
    tracking = size * tracking_ratio
    tw, th = _measure_tracked_text(draw, text, font, size, tracking)
    return (font, size, tracking, tw, th)


def _draw_gallery_border(
    draw: ImageDraw.ImageDraw,
    hi_w: int,
    hi_h: int,
    margin: float,
    *,
    accent_corners: bool = True,
) -> None:
    """Draw an OLED-safe architectural hairline border with optional museum corner ticks."""
    stroke = max(2, round(min(hi_w, hi_h) * 0.0022))
    x0, y0 = margin, margin
    x1, y1 = hi_w - margin, hi_h - margin
    draw.rectangle([x0, y0, x1, y1], outline=HAIRLINE_DARK, width=stroke)

    if accent_corners:
        tick = max(10.0, min(hi_w, hi_h) * 0.022)
        corner_w = max(2, round(stroke * 1.15))
        # Top-left
        draw.line([(x0, y0 + tick), (x0, y0), (x0 + tick, y0)], fill=GOLD_RULE, width=corner_w)
        # Top-right
        draw.line([(x1 - tick, y0), (x1, y0), (x1, y0 + tick)], fill=GOLD_RULE, width=corner_w)
        # Bottom-left
        draw.line([(x0, y1 - tick), (x0, y1), (x0 + tick, y1)], fill=GOLD_RULE, width=corner_w)
        # Bottom-right
        draw.line([(x1 - tick, y1), (x1, y1), (x1, y1 - tick)], fill=GOLD_RULE, width=corner_w)


def render_icon(width: int, height: int) -> Image.Image:
    """Render a 4x-supersampled pure-emblem square or rectangular app/store icon."""
    hi_w = width * SUPERSAMPLE
    hi_h = height * SUPERSAMPLE
    img = Image.new("RGBA", (hi_w, hi_h), BG_CHARCOAL)
    draw = ImageDraw.Draw(img, "RGBA")

    min_dim = min(width, height)
    hi_min = min(hi_w, hi_h)

    if min_dim >= 130:
        inset = hi_min * 0.06
        draw.rounded_rectangle(
            [inset, inset, hi_w - inset, hi_h - inset],
            radius=hi_min * 0.04,
            outline=BORDER_SUBTLE,
            width=max(1, round(hi_min * 0.008)),
        )

    # Preserve exact 0.72 ratio on squares while keeping rectangular icons safely framed
    if width == height:
        unit = hi_min * 0.72
    else:
        max_w_unit = hi_w * 0.68
        max_h_unit = (hi_h * 0.62) / 0.78
        unit = min(max_w_unit, max_h_unit)

    _draw_emblem(draw, cx=hi_w / 2, cy=hi_h / 2, unit=unit)
    return img.resize((width, height), Image.Resampling.LANCZOS).convert("RGB")


def render_poster(width: int, height: int) -> Image.Image:
    """Render a 4x-supersampled 4:3 channel poster / tile with emblem + wordmark."""
    hi_w = width * SUPERSAMPLE
    hi_h = height * SUPERSAMPLE
    img = Image.new("RGBA", (hi_w, hi_h), BG_CHARCOAL)
    draw = ImageDraw.Draw(img, "RGBA")

    margin = min(hi_w, hi_h) * 0.055
    _draw_gallery_border(draw, hi_w, hi_h, margin, accent_corners=True)

    # Emblem centered slightly above mid-line
    emblem_unit = min(hi_w * 0.56, (hi_h * 0.44) / 0.78)
    emblem_h = emblem_unit * 0.78
    emblem_cy = hi_h * 0.41
    _draw_emblem(draw, cx=hi_w / 2, cy=emblem_cy, unit=emblem_unit)

    # Subtle gold rule beneath emblem
    rule_y = emblem_cy + emblem_h / 2 + hi_h * 0.065
    rule_half = emblem_unit * 0.24
    rule_w = max(2, round(hi_h * 0.0035))
    draw.line(
        [(hi_w / 2 - rule_half, rule_y), (hi_w / 2 + rule_half, rule_y)],
        fill=GOLD_RULE,
        width=rule_w,
    )

    # Crisp centered wordmark
    font, fsize, tracking, tw, th = _fit_font_for_width(
        draw,
        WORDMARK,
        target_size=hi_h * 0.095,
        max_width=hi_w * 0.74,
        prefer_serif=True,
        tracking_ratio=0.03,
    )
    text_y = rule_y + hi_h * 0.055
    _draw_tracked_text(
        draw,
        WORDMARK,
        x=(hi_w - tw) / 2,
        y=text_y,
        font=font,
        size=fsize,
        color=CREAM_FILLET,
        tracking=tracking,
    )

    # Subtle museum subtitle on larger posters
    if height >= 400:
        sub_font, sub_size, sub_track, sub_w, _ = _fit_font_for_width(
            draw,
            TAGLINE,
            target_size=hi_h * 0.032,
            max_width=hi_w * 0.62,
            prefer_serif=False,
            tracking_ratio=0.18,
        )
        _draw_tracked_text(
            draw,
            TAGLINE,
            x=(hi_w - sub_w) / 2,
            y=text_y + th + hi_h * 0.036,
            font=sub_font,
            size=sub_size,
            color=GOLD_SUBTLE,
            tracking=sub_track,
        )

    return img.resize((width, height), Image.Resampling.LANCZOS).convert("RGB")


def render_banner(width: int, height: int) -> Image.Image:
    """Render a 4x-supersampled wide TV banner / featured graphic / top-shelf asset."""
    hi_w = width * SUPERSAMPLE
    hi_h = height * SUPERSAMPLE
    img = Image.new("RGBA", (hi_w, hi_h), BG_CHARCOAL)
    draw = ImageDraw.Draw(img, "RGBA")

    margin = min(hi_w, hi_h) * 0.065
    _draw_gallery_border(draw, hi_w, hi_h, margin, accent_corners=True)

    aspect = width / height
    # Keep horizontal lockup inside the central safe zone even on ultra-wide banners
    safe_content_w = hi_w * (0.62 if aspect >= 2.5 else 0.78)
    emblem_unit = min(hi_h * 0.56, safe_content_w * 0.34)
    emblem_h = emblem_unit * 0.78
    gap = emblem_unit * 0.16
    divider_gap = emblem_unit * 0.14

    max_text_w = safe_content_w - emblem_unit - gap - divider_gap
    target_wordmark = hi_h * (0.145 if height <= 200 else 0.132)
    font, fsize, tracking, tw, th = _fit_font_for_width(
        draw,
        WORDMARK,
        target_size=target_wordmark,
        max_width=max_text_w,
        prefer_serif=True,
        tracking_ratio=0.025,
    )

    show_tagline = height >= 360
    sub_font = None
    sub_size = 0.0
    sub_track = 0.0
    sub_w = 0.0
    sub_h = 0.0
    sub_gap = hi_h * 0.042
    if show_tagline:
        sub_font, sub_size, sub_track, sub_w, sub_h = _fit_font_for_width(
            draw,
            TAGLINE,
            target_size=hi_h * 0.036,
            max_width=max_text_w,
            prefer_serif=False,
            tracking_ratio=0.18,
        )

    text_block_w = max(tw, sub_w)
    total_lockup_w = emblem_unit + gap + divider_gap + text_block_w
    left_x = (hi_w - total_lockup_w) / 2
    center_y = hi_h / 2

    # Emblem on the left of the lockup
    emblem_cx = left_x + emblem_unit / 2
    _draw_emblem(draw, cx=emblem_cx, cy=center_y, unit=emblem_unit)

    # Subtle vertical museum gold divider
    divider_x = left_x + emblem_unit + gap
    divider_h = emblem_h * 0.74
    divider_w = max(2, round(hi_h * 0.0032))
    draw.line(
        [(divider_x, center_y - divider_h / 2), (divider_x, center_y + divider_h / 2)],
        fill=GOLD_RULE,
        width=divider_w,
    )

    # Wordmark + optional museum tagline on the right of the divider
    text_x = divider_x + divider_gap
    if show_tagline:
        total_text_h = th + sub_gap + sub_h
        wordmark_y = center_y - total_text_h / 2
        _draw_tracked_text(
            draw,
            WORDMARK,
            x=text_x,
            y=wordmark_y,
            font=font,
            size=fsize,
            color=CREAM_FILLET,
            tracking=tracking,
        )
        _draw_tracked_text(
            draw,
            TAGLINE,
            x=text_x,
            y=wordmark_y + th + sub_gap,
            font=sub_font,
            size=sub_size,
            color=GOLD_SUBTLE,
            tracking=sub_track,
        )
    else:
        _draw_tracked_text(
            draw,
            WORDMARK,
            x=text_x,
            y=center_y - th / 2,
            font=font,
            size=fsize,
            color=CREAM_FILLET,
            tracking=tracking,
        )

    return img.resize((width, height), Image.Resampling.LANCZOS).convert("RGB")


def render_splash(width: int, height: int) -> Image.Image:
    """Render a 4x-supersampled OLED-safe 16:9 TV splash / background screen."""
    hi_w = width * SUPERSAMPLE
    hi_h = height * SUPERSAMPLE
    img = Image.new("RGBA", (hi_w, hi_h), BG_CHARCOAL)
    draw = ImageDraw.Draw(img, "RGBA")

    margin = min(hi_w, hi_h) * (72.0 / 1080.0)
    _draw_gallery_border(draw, hi_w, hi_h, margin, accent_corners=True)

    # Centered museum gallery emblem above optical center
    emblem_unit = hi_h * (420.0 / 1080.0)
    emblem_h = emblem_unit * 0.78
    emblem_cy = hi_h * 0.435
    _draw_emblem(draw, cx=hi_w / 2, cy=emblem_cy, unit=emblem_unit)

    # Fine gold horizontal rule beneath emblem
    rule_y = emblem_cy + emblem_h / 2 + hi_h * 0.058
    rule_half = emblem_unit * 0.22
    draw.line(
        [(hi_w / 2 - rule_half, rule_y), (hi_w / 2 + rule_half, rule_y)],
        fill=GOLD_RULE,
        width=max(2, round(hi_h * 0.0022)),
    )

    # Subtle centered wordmark & gallery caption
    font, fsize, tracking, tw, th = _fit_font_for_width(
        draw,
        WORDMARK,
        target_size=hi_h * 0.068,
        max_width=hi_w * 0.62,
        prefer_serif=True,
        tracking_ratio=0.04,
    )
    wordmark_y = rule_y + hi_h * 0.046
    _draw_tracked_text(
        draw,
        WORDMARK,
        x=(hi_w - tw) / 2,
        y=wordmark_y,
        font=font,
        size=fsize,
        color=CREAM_FILLET,
        tracking=tracking,
    )

    sub_font, sub_size, sub_track, sub_w, _ = _fit_font_for_width(
        draw,
        TAGLINE,
        target_size=hi_h * 0.022,
        max_width=hi_w * 0.48,
        prefer_serif=False,
        tracking_ratio=0.22,
    )
    _draw_tracked_text(
        draw,
        TAGLINE,
        x=(hi_w - sub_w) / 2,
        y=wordmark_y + th + hi_h * 0.028,
        font=sub_font,
        size=sub_size,
        color=GOLD_SUBTLE,
        tracking=sub_track,
    )

    return img.resize((width, height), Image.Resampling.LANCZOS).convert("RGB")


def _render_spec(spec: AssetSpec) -> Image.Image:
    if spec.layout == "circular_icon":
        assert spec.width == spec.height, "circular_icon requires square dimensions"
        return _ICONS.render_circular_safe_icon(spec.width)
    if spec.layout == "icon":
        return render_icon(spec.width, spec.height)
    if spec.layout == "poster":
        return render_poster(spec.width, spec.height)
    if spec.layout == "banner":
        return render_banner(spec.width, spec.height)
    if spec.layout == "splash":
        return render_splash(spec.width, spec.height)
    raise ValueError(f"Unknown layout: {spec.layout}")


def _save_image(img: Image.Image, path: Path, fmt: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fmt == "PNG":
        img.save(path, format="PNG", optimize=True)
    elif fmt == "JPEG":
        rgb = img.convert("RGB") if img.mode != "RGB" else img
        rgb.save(path, format="JPEG", quality=94, subsampling=0, optimize=True)
    else:
        raise ValueError(f"Unsupported format: {fmt}")


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def generate_all_assets(
    out_dir: Path = DEFAULT_OUT_DIR,
    specs: Iterable[AssetSpec] = ASSET_SPECS,
) -> dict[str, object]:
    """Generate all cross-TV store assets and write `<out_dir>/manifest.json`."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    render_cache: dict[tuple[str, int, int], Image.Image] = {}
    entries: list[dict[str, object]] = []

    for spec in specs:
        cache_key = (spec.layout, spec.width, spec.height)
        if cache_key not in render_cache:
            render_cache[cache_key] = _render_spec(spec)
        img = render_cache[cache_key]

        dest = out_dir / spec.platform / spec.filename
        _save_image(img, dest, spec.fmt)
        size_bytes = dest.stat().st_size
        sha256 = _sha256_file(dest)

        entries.append(
            {
                "platform": spec.platform,
                "path": spec.rel_path,
                "width": spec.width,
                "height": spec.height,
                "format": spec.fmt,
                "bytes": size_bytes,
                "sha256": sha256,
            }
        )

    manifest: dict[str, object] = {
        "generator": "scripts/generate-store-assets.py",
        "count": len(entries),
        "assets": entries,
    }
    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate cross-TV app store visual assets for Art Commons TV.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUT_DIR,
        help="Output directory for generated store assets (default: build/store-assets).",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    out_dir = args.out
    manifest = generate_all_assets(out_dir=out_dir)
    assets = manifest["assets"]
    assert isinstance(assets, list)
    for item in assets:
        print(
            f"Wrote {item['path']} "
            f"({item['width']}x{item['height']} {item['format']}, {item['bytes']} bytes)"
        )
    print(f"Wrote manifest.json ({manifest['count']} assets) in {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
