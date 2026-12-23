#!/usr/bin/env python3
"""Generate the Art Commons TV mark, app icons, launcher banners and splash screens.

The mark is a real picture: Hokusai's Great Wave (CC0) in a round gilded frame, rendered
by scripts/render-logo-mark.py. Icons sit on forest green, the website's colour.

Icons carry no words. Google Play's metadata policy bars price wording such as "Free"
from icons and titles, and Apple has rejected it in names, screenshots and previews, so
"Always free. No subscription." lives on splash screens and store graphics instead.

Usage:
    uv run --with pillow python3 scripts/generate-icons.py
"""

from __future__ import annotations

import base64
from functools import lru_cache
import io
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONTS_DIR = ROOT / "site" / "assets" / "fonts"
KOREAN_FONT = ROOT / "platforms" / "roku" / "assets" / "fonts" / "NotoSansKR-Regular.ttf"

# Palette shared with site/assets/site.css
FOREST = (36, 76, 62, 255)          # #244c3e  app tile ground
FOREST_DEEP = (16, 36, 29, 255)     # #10241d  OLED-safe splash ground
PAPER = (246, 243, 235, 255)        # #f6f3eb
PAPER_MUTED = (214, 211, 198, 255)  # #d6d3c6
GILT = (232, 188, 98, 255)          # #e8bc62  matches the frame
CLEAR = (0, 0, 0, 0)

WORDMARK_NAME = "Art Commons"
WORDMARK_NAME_KO = "아트 커먼즈"
PROMISE = "Always free. No subscription."
PROMISE_STRIP = "ALWAYS FREE  ·  NO SUBSCRIPTION"

LOGO_MARK = ROOT / "docs" / "store-listings" / "assets" / "brand" / "logo-mark.png"
# Emblem height / width. Layouts must use this, not a literal.
EMBLEM_ASPECT = 1.0
# Google TV crops launcher icons to a circle. Adaptive icons guarantee only the central
# 66dp of a 108dp canvas (0.611). The mark is itself a circle, so 0.60 always survives.
# Google Play rejected version 1 (1.0.0) for a cropped icon: do not raise this.
CIRCULAR_SAFE_UNIT = 0.60
# Opaque square icons get at most a full-width circular crop, so the round mark can be larger.
SQUARE_ICON_UNIT = 0.86

_FONT_FILES = {
    "serif": (FONTS_DIR / "instrument-serif-normal.woff2", "/System/Library/Fonts/Supplemental/Georgia.ttf"),
    "italic": (FONTS_DIR / "instrument-serif-italic.woff2", "/System/Library/Fonts/Supplemental/Georgia Italic.ttf"),
    "sans": (FONTS_DIR / "dm-sans-latin.woff2", "/System/Library/Fonts/HelveticaNeue.ttc"),
    "korean": (KOREAN_FONT, "/System/Library/Fonts/AppleSDGothicNeo.ttc"),
}


def load_font(kind: str, px: float, weight: int = 700) -> ImageFont.FreeTypeFont:
    """Load a brand font. `kind` is serif, italic, sans or korean."""
    size = max(6, int(round(px)))
    for candidate in _FONT_FILES[kind]:
        if not Path(candidate).is_file():
            continue
        try:
            font = ImageFont.truetype(str(candidate), size)
        except OSError:
            continue
        if kind == "sans":
            try:
                axes = font.get_variation_axes()
                font.set_variation_by_axes([weight if a["maximum"] >= 700 else a["default"] for a in axes])
            except OSError:
                pass
        return font
    return ImageFont.load_default(size=size)


@lru_cache(maxsize=1)
def _logo_mark() -> Image.Image:
    with Image.open(LOGO_MARK) as mark:
        return mark.convert("RGBA")


def place_emblem(img: Image.Image, cx: float, cy: float, unit: float) -> None:
    """Composite the framed picture onto an RGBA image, `unit` wide, centred at (cx, cy)."""
    size = round(unit)
    mark = _logo_mark().resize((size, size), Image.Resampling.LANCZOS)
    img.alpha_composite(mark, (round(cx - size / 2), round(cy - size / 2)))


def emblem_svg(px: int = 144) -> str:
    """The mark wrapped as an SVG, so the website and favicon keep one stable path."""
    buf = io.BytesIO()
    _logo_mark().resize((px, px), Image.Resampling.LANCZOS).save(buf, "PNG", optimize=True)
    data = base64.b64encode(buf.getvalue()).decode()
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48">'
        f'<image width="48" height="48" href="data:image/png;base64,{data}"/></svg>\n'
    )


def _canvas(width: int, height: int, ground: tuple[int, int, int, int]):
    scale = 4 if max(width, height) <= 1300 else 2
    img = Image.new("RGBA", (width * scale, height * scale), ground)
    return img, ImageDraw.Draw(img, "RGBA"), scale


def _finish(img: Image.Image, width: int, height: int, *, alpha: bool = False) -> Image.Image:
    out = img.resize((width, height), Image.Resampling.LANCZOS)
    return out if alpha else out.convert("RGB")


def _name_kind(name: str) -> str:
    return "serif" if name.isascii() else "korean"


def wordmark_width(draw: ImageDraw.ImageDraw, px: float, name: str = WORDMARK_NAME) -> float:
    name_font = load_font(_name_kind(name), px)
    tv_font = load_font("sans", px * 0.47)
    return draw.textlength(name, font=name_font) + px * 0.09 + draw.textlength("TV", font=tv_font)


def draw_wordmark(
    draw: ImageDraw.ImageDraw,
    x: float,
    baseline: float,
    px: float,
    *,
    ink: tuple[int, int, int, int] = PAPER,
    sun: tuple[int, int, int, int] = GILT,
    name: str = WORDMARK_NAME,
) -> None:
    """Draw `<name> TV` on one line: the name in the brand serif, TV small in the sun colour."""
    name_font = load_font(_name_kind(name), px)
    draw.text((x, baseline), name, font=name_font, fill=ink, anchor="ls")
    draw.text(
        (x + draw.textlength(name, font=name_font) + px * 0.09, baseline),
        "TV",
        font=load_font("sans", px * 0.47),
        fill=sun,
        anchor="ls",
    )


def _tracked_width(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, tracking: float) -> float:
    return sum(draw.textlength(ch, font=font) for ch in text) + tracking * (len(text) - 1)


def draw_tracked(
    draw: ImageDraw.ImageDraw,
    x: float,
    baseline: float,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int, int],
    tracking: float,
) -> None:
    for ch in text:
        draw.text((x, baseline), ch, font=font, fill=fill, anchor="ls")
        x += draw.textlength(ch, font=font) + tracking


def fit_tracked(draw: ImageDraw.ImageDraw, text: str, px: float, max_width: float, tracking_ratio: float = 0.14):
    """Shrink a tracked sans line until it fits `max_width`. Returns (font, tracking, width)."""
    size = px
    while True:
        font = load_font("sans", size, weight=800)
        tracking = size * tracking_ratio
        width = _tracked_width(draw, text, font, tracking)
        if width <= max_width or size <= 8:
            return font, tracking, width
        size *= 0.97


def render_icon(
    width: int,
    height: int | None = None,
    *,
    ground: tuple[int, int, int, int] = FOREST,
) -> Image.Image:
    """A wordless app/store icon of any aspect: the mark on a flat ground."""
    height = height or width
    img, draw, s = _canvas(width, height, ground)
    w, h = width * s, height * s
    unit = min(w, h) * SQUARE_ICON_UNIT
    place_emblem(img, w / 2, h / 2, unit)
    return _finish(img, width, height)


def render_square_icon(size: int) -> Image.Image:
    return render_icon(size, size)


def render_circular_safe_icon(size: int) -> Image.Image:
    """Full-bleed forest square whose round mark survives a circular crop."""
    return render_icon(size, size)


def render_adaptive_foreground(size: int = 512) -> Image.Image:
    """Transparent Android adaptive-icon foreground (108dp canvas, mark inside 66dp)."""
    img, draw, s = _canvas(size, size, CLEAR)
    place_emblem(img, size * s / 2, size * s / 2, size * s * CIRCULAR_SAFE_UNIT)
    return _finish(img, size, size, alpha=True)


def render_stacked(
    width: int,
    height: int,
    *,
    ground: tuple[int, int, int, int] = FOREST,
    promise: str | None = None,
    name: str = WORDMARK_NAME,
    alpha: bool = False,
) -> Image.Image:
    """Mark above the wordmark, optionally with the promise line beneath (posters, splash)."""
    img, draw, s = _canvas(width, height, ground)
    w, h = width * s, height * s
    if promise:
        unit, emblem_cy, name_px, name_base = min(w * 0.4, h * 0.36 / EMBLEM_ASPECT), h * 0.29, h * 0.16, h * 0.69
    else:
        unit, emblem_cy, name_px, name_base = min(w * 0.42, h * 0.44 / EMBLEM_ASPECT), h * 0.36, h * 0.17, h * 0.83
    place_emblem(img, w / 2, emblem_cy, unit)
    while wordmark_width(draw, name_px, name) > w * 0.84:
        name_px *= 0.96
    draw_wordmark(draw, (w - wordmark_width(draw, name_px, name)) / 2, name_base, name_px, name=name)
    if promise:
        draw.text((w / 2, h * 0.835), promise, font=load_font("italic", h * 0.088), fill=PAPER_MUTED, anchor="ms")
    return _finish(img, width, height, alpha=alpha)


def render_splash(width: int = 1920, height: int = 1080) -> Image.Image:
    """Launch screen: dark forest ground, the mark, the wordmark and the promise."""
    return render_stacked(width, height, ground=FOREST_DEEP, promise=PROMISE)


def render_wide(
    width: int,
    height: int,
    *,
    ground: tuple[int, int, int, int] = FOREST,
    ink: tuple[int, int, int, int] = PAPER,
    sun: tuple[int, int, int, int] = GILT,
    strip: str | None = None,
    name: str = WORDMARK_NAME,
) -> Image.Image:
    """Mark left, two-line wordmark right; an optional full-width promise strip at the bottom."""
    img, draw, s = _canvas(width, height, ground)
    w, h = width * s, height * s
    strip_h = round(h * 0.2) if strip else 0
    top_h = h - strip_h
    cy = top_h / 2
    first, _, rest = name.partition(" ")
    kind = _name_kind(name)
    px = h * (0.215 if strip else 0.25)
    unit = min(w * 0.3, top_h * 0.66 / EMBLEM_ASPECT)
    while True:  # shrink the whole lockup until it sits inside the side margins
        name_font = load_font(kind, px)
        tv_font = load_font("sans", px * 0.47)
        gap, tv_gap = unit * 0.3, px * 0.09
        text_w = max(draw.textlength(first, font=name_font),
                     draw.textlength(rest, font=name_font) + tv_gap + draw.textlength("TV", font=tv_font))
        if unit + gap + text_w <= w * 0.84:
            break
        px, unit = px * 0.96, unit * 0.96
    x0 = (w - (unit + gap + text_w)) / 2
    place_emblem(img, x0 + unit / 2, cy, unit)
    x = x0 + unit + gap
    line1 = cy - px * 0.08
    line2 = line1 + px * 0.95
    draw.text((x, line1), first, font=name_font, fill=ink, anchor="ls")
    draw.text((x, line2), rest, font=name_font, fill=ink, anchor="ls")
    draw.text((x + draw.textlength(rest, font=name_font) + tv_gap, line2), "TV", font=tv_font, fill=sun, anchor="ls")
    if strip:
        draw.rectangle([0, top_h, w, h], fill=ink)
        font, tracking, tw = fit_tracked(draw, strip, h * 0.075, w * 0.8)
        cap_h = -draw.textbbox((0, 0), "A", font=font, anchor="ls")[1]
        draw_tracked(draw, (w - tw) / 2, top_h + strip_h / 2 + cap_h / 2, strip, font, ground, tracking)
    return _finish(img, width, height)


def render_tvos_layers(width: int, height: int) -> tuple[Image.Image, Image.Image, Image.Image]:
    """tvOS layered icon: (opaque back, transparent front, flattened preview)."""
    back = Image.new("RGB", (width, height), FOREST[:3])
    front = render_stacked(width, height, ground=CLEAR, alpha=True)
    flat = back.convert("RGBA")
    flat.alpha_composite(front)
    return back, front, flat.convert("RGB")


def render_macos_icon(size: int) -> Image.Image:
    """macOS app icon: a rounded forest tile with the standard transparent margin."""
    s = 4
    hi = size * s
    img = Image.new("RGBA", (hi, hi), CLEAR)
    draw = ImageDraw.Draw(img, "RGBA")
    inset = hi * 100 / 1024
    body = hi - 2 * inset
    draw.rounded_rectangle([inset, inset, hi - inset, hi - inset], radius=body * 0.225, fill=FOREST)
    place_emblem(img, hi / 2, hi / 2, body * 0.86)
    return img.resize((size, size), Image.Resampling.LANCZOS)


def save_image(img: Image.Image, rel_path: str) -> Path:
    out_path = ROOT / rel_path
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.suffix.lower() in {".jpg", ".jpeg"}:
        img.convert("RGB").save(out_path, format="JPEG", quality=94, subsampling=0, optimize=True)
    else:
        img.save(out_path, format="PNG", optimize=True)
    return out_path


# Older callers import this name.
save_png = save_image


def main() -> None:
    icon_80 = render_square_icon(80)
    icon_130 = render_square_icon(130)
    splash_1080 = render_splash(1920, 1080)
    roku_fhd = render_stacked(540, 405)
    roku_hd = render_stacked(290, 218)

    outputs: list[tuple[Image.Image, str]] = [
        # LG webOS (Tizen and Vega builds copy the classic assets)
        (icon_80, "app-flutter/webos/icon.png"),
        (icon_130, "app-flutter/webos/largeIcon.png"),
        (splash_1080, "app-flutter/webos/splash.png"),
        (icon_80, "app-webos-classic/assets/icon.png"),
        (icon_130, "app-webos-classic/assets/largeIcon.png"),
        (splash_1080, "app-webos-classic/assets/splash.png"),
        (render_square_icon(400), "docs/lg-store/assets/store-icon-400.png"),
        (splash_1080, "docs/lg-store/assets/splash-1920x1080.png"),
        # Android TV / Fire TV launcher. Banners stay free of price wording.
        # The adaptive background colour is tv_icon_background in res/values/colors.xml (FOREST).
        (render_circular_safe_icon(512), "platforms/android/src/main/res/drawable-xhdpi/tv_icon.png"),
        (render_adaptive_foreground(512), "platforms/android/src/main/res/drawable-nodpi/tv_icon_foreground.png"),
        (render_wide(320, 180), "platforms/android/src/main/res/drawable-xhdpi/tv_banner.png"),
        (render_wide(320, 180, name=WORDMARK_NAME_KO), "platforms/android/src/main/res/drawable-ko-xhdpi/tv_banner.png"),
        # Roku: the home grid shows no app names, so the poster carries the wordmark.
        (roku_fhd, "platforms/roku/images/icon-fhd.png"),
        (roku_hd, "platforms/roku/images/icon-hd.png"),
        (splash_1080, "platforms/roku/images/splash-fhd.jpg"),
        (render_splash(1280, 720), "platforms/roku/images/splash-hd.jpg"),
        (render_splash(720, 480), "platforms/roku/images/splash-sd.jpg"),
    ]
    for size in (16, 32, 64, 128, 256, 512, 1024):
        outputs.append(
            (render_macos_icon(size), f"app-flutter/macos/Runner/Assets.xcassets/AppIcon.appiconset/app_icon_{size}.png")
        )

    for img, rel in outputs:
        path = save_image(img, rel)
        print(f"Wrote {path.relative_to(ROOT)} ({img.width}x{img.height})")

    svg_path = ROOT / "site" / "assets" / "brand-mark.svg"
    svg_path.write_text(emblem_svg(), encoding="utf-8")
    print(f"Wrote {svg_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
