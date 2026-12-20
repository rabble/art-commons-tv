#!/usr/bin/env python3
"""Generate minimalist gallery-frame PNG icons and splash screens for Commons Frame.

Usage:
    uv run --with pillow python3 scripts/generate-icons.py
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent

# Palette: OLED-safe deep charcoal + warm museum gold & gallery cream
BG_CHARCOAL = (18, 18, 20, 255)        # #121214
MAT_CHARCOAL = (24, 24, 28, 255)       # #18181C
CANVAS_SLATE = (30, 30, 35, 255)       # #1E1E23
GOLD_PRIMARY = (204, 171, 108, 255)    # #CCAB6C
GOLD_HIGHLIGHT = (224, 196, 138, 255)  # #E0C48A
GOLD_SHADOW = (146, 118, 68, 255)      # #927644
CREAM_FILLET = (239, 232, 216, 255)    # #EFE8D8
CREAM_DISC = (239, 232, 216, 255)      # Opaque warm gallery cream (preserves full brightness on RGBA adaptive layers)
CREAM_MUTED = CREAM_DISC

SUPERSAMPLE = 4

# Android TV / Google TV circular & adaptive icon geometry:
# Adaptive icons use a 108dp canvas with a 72dp circular mask and 66dp circular safe zone
# (diameter ratio 66 / 108 = 0.6111). Because the emblem has aspect 1 : 0.78, its bounding
# circle diameter is unit * sqrt(1 + 0.78^2) = unit * 1.26823.
# Keeping unit_ratio <= 0.46 guarantees bounding diameter <= 0.5834 < 0.6111 (strictly inside
# both the 66dp adaptive safe circle and any full-circle launcher crop, with zero outer border).
ADAPTIVE_FOREGROUND_UNIT_RATIO = 0.44
CIRCULAR_SAFE_ICON_UNIT_RATIO = 0.46

_LATIN_SERIF_FONTS = (
    "/System/Library/Fonts/Supplemental/Georgia.ttf",
    "/System/Library/Fonts/NewYork.ttf",
    "/System/Library/Fonts/Supplemental/Baskerville.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSerif-Regular.ttf",
)

_KOREAN_FONTS = (
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",
    "/System/Library/Fonts/Supplemental/AppleGothic.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansKR-Regular.ttf",
)


def _draw_emblem(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    unit: float,
) -> None:
    """Draw a crisp nested gallery-frame emblem centered at (cx, cy).

    `unit` is the outer square/landscape emblem reference size (e.g. 0.62 * min(w, h)).
    """
    # Landscape-proportioned outer gallery frame (4:3 museum aspect)
    outer_w = unit
    outer_h = unit * 0.78
    ox0 = cx - outer_w / 2
    oy0 = cy - outer_h / 2
    ox1 = cx + outer_w / 2
    oy1 = cy + outer_h / 2

    frame_thickness = max(2.0, unit * 0.085)
    outer_radius = max(2.0, unit * 0.03)

    # Outer gold frame
    draw.rounded_rectangle(
        [ox0, oy0, ox1, oy1],
        radius=outer_radius,
        fill=GOLD_PRIMARY,
    )

    # Subtle top-left bevel highlight & bottom-right shadow edge
    bevel = max(1.0, frame_thickness * 0.16)
    draw.rounded_rectangle(
        [ox0, oy0, ox1, oy1],
        radius=outer_radius,
        outline=GOLD_HIGHLIGHT,
        width=max(1, round(bevel)),
    )

    # Inner recessed museum mat
    mx0 = ox0 + frame_thickness
    my0 = oy0 + frame_thickness
    mx1 = ox1 - frame_thickness
    my1 = oy1 - frame_thickness
    draw.rectangle([mx0, my0, mx1, my1], fill=MAT_CHARCOAL)

    # Inner shadow lip right inside the gold frame
    lip = max(1.0, unit * 0.014)
    draw.rectangle(
        [mx0, my0, mx1, my1],
        outline=GOLD_SHADOW,
        width=max(1, round(lip)),
    )

    # Passe-partout mat margin -> cream inner fillet line
    mat_pad_x = outer_w * 0.125
    mat_pad_y = outer_h * 0.135
    fx0 = mx0 + mat_pad_x
    fy0 = my0 + mat_pad_y
    fx1 = mx1 - mat_pad_x
    fy1 = my1 - mat_pad_y
    fillet_w = max(1.0, unit * 0.022)

    draw.rectangle([fx0, fy0, fx1, fy1], fill=CANVAS_SLATE)
    draw.rectangle(
        [fx0, fy0, fx1, fy1],
        outline=CREAM_FILLET,
        width=max(1, round(fillet_w)),
    )

    # Minimalist geometric composition inside the inner canvas:
    # A calm horizon plane and subtle architectural arch/sun mark in warm gold/cream
    inner_pad = max(2.0, fillet_w * 1.4)
    ax0 = fx0 + inner_pad
    ay0 = fy0 + inner_pad
    ax1 = fx1 - inner_pad
    ay1 = fy1 - inner_pad
    aw = ax1 - ax0
    ah = ay1 - ay0

    if aw > 4 and ah > 4:
        # Horizon band in warm muted gold
        horizon_y = ay0 + ah * 0.62
        draw.rectangle(
            [ax0, horizon_y, ax1, ay1],
            fill=(42, 39, 34, 255),
        )
        line_w = max(1, round(unit * 0.016))
        draw.line(
            [(ax0, horizon_y), (ax1, horizon_y)],
            fill=GOLD_PRIMARY,
            width=line_w,
        )

        # Minimalist warm cream circular motif resting above the horizon (gallery focal point)
        disc_r = min(aw, ah) * 0.19
        disc_cx = ax0 + aw * 0.36
        disc_cy = ay0 + ah * 0.38
        draw.ellipse(
            [
                disc_cx - disc_r,
                disc_cy - disc_r,
                disc_cx + disc_r,
                disc_cy + disc_r,
            ],
            fill=CREAM_MUTED,
        )


def render_square_icon(size: int) -> Image.Image:
    """Render an anti-aliased square app/store icon of exact (size, size) pixels."""
    hi = size * SUPERSAMPLE
    img = Image.new("RGBA", (hi, hi), BG_CHARCOAL)
    draw = ImageDraw.Draw(img, "RGBA")

    # Subtle museum vignette frame border for large store tiles (>= 130px)
    if size >= 130:
        inset = hi * 0.06
        draw.rounded_rectangle(
            [inset, inset, hi - inset, hi - inset],
            radius=hi * 0.04,
            outline=(38, 38, 43, 255),
            width=max(1, round(hi * 0.008)),
        )

    _draw_emblem(draw, cx=hi / 2, cy=hi / 2, unit=hi * 0.72)
    return img.resize((size, size), Image.Resampling.LANCZOS).convert("RGB")


def render_circular_safe_icon(
    size: int,
    *,
    unit_ratio: float = CIRCULAR_SAFE_ICON_UNIT_RATIO,
) -> Image.Image:
    """Render an edge-to-edge charcoal square icon whose emblem stays strictly inside
    Android / Google TV's circular safe zone (no outer square border to get clipped).
    """
    hi = size * SUPERSAMPLE
    img = Image.new("RGBA", (hi, hi), BG_CHARCOAL)
    draw = ImageDraw.Draw(img, "RGBA")
    _draw_emblem(draw, cx=hi / 2, cy=hi / 2, unit=hi * unit_ratio)
    return img.resize((size, size), Image.Resampling.LANCZOS).convert("RGB")


def render_adaptive_foreground(
    size: int = 512,
    *,
    unit_ratio: float = ADAPTIVE_FOREGROUND_UNIT_RATIO,
) -> Image.Image:
    """Render a transparent-background Android adaptive-icon foreground layer (108dp canvas
    with emblem centered strictly inside the 66dp circular safe zone).
    """
    hi = size * SUPERSAMPLE
    img = Image.new("RGBA", (hi, hi), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    _draw_emblem(draw, cx=hi / 2, cy=hi / 2, unit=hi * unit_ratio)
    return img.resize((size, size), Image.Resampling.LANCZOS)


def _load_banner_font(size: int, *, korean: bool = False) -> ImageFont.FreeTypeFont:
    candidates = _KOREAN_FONTS if korean else _LATIN_SERIF_FONTS
    for candidate in candidates:
        path = Path(candidate)
        if not path.is_file():
            continue
        try:
            return ImageFont.truetype(str(path), size=size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def render_tv_banner(
    width: int = 320,
    height: int = 180,
    *,
    title: str = "Art Commons TV",
    korean: bool = False,
) -> Image.Image:
    """Render a crisp 16:9 Android TV xhdpi launcher banner (320x180) with clean safe margins."""
    hi_w = width * SUPERSAMPLE
    hi_h = height * SUPERSAMPLE
    img = Image.new("RGBA", (hi_w, hi_h), BG_CHARCOAL)
    draw = ImageDraw.Draw(img, "RGBA")

    # Centered emblem in the upper half with generous top/side safe margins
    emblem_unit = hi_h * 0.42
    emblem_cy = hi_h * 0.39
    _draw_emblem(draw, cx=hi_w / 2, cy=emblem_cy, unit=emblem_unit)

    # Clear, high-contrast title centered below the emblem inside TV title-safe area
    font_size = round(hi_h * (0.125 if korean else 0.135))
    font = _load_banner_font(font_size, korean=korean)
    max_text_w = hi_w * 0.80
    while font_size > 16:
        bbox = draw.textbbox((0, 0), title, font=font)
        tw = bbox[2] - bbox[0]
        if tw <= max_text_w:
            break
        font_size = max(16, int(font_size * 0.94))
        font = _load_banner_font(font_size, korean=korean)

    bbox = draw.textbbox((0, 0), title, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    text_x = (hi_w - tw) / 2 - bbox[0]
    text_y = hi_h * 0.77 - th / 2 - bbox[1]
    draw.text((text_x, text_y), title, font=font, fill=CREAM_FILLET)

    return img.resize((width, height), Image.Resampling.LANCZOS).convert("RGB")


def render_splash(width: int = 1920, height: int = 1080) -> Image.Image:
    """Render an OLED-safe 1920x1080 splash screen centered on #121214."""
    # Render at 2x for crisp anti-aliasing without excessive memory use
    scale = 2
    hi_w, hi_h = width * scale, height * scale
    img = Image.new("RGBA", (hi_w, hi_h), BG_CHARCOAL)
    draw = ImageDraw.Draw(img, "RGBA")

    # Subtle outer architectural hairline framing on the TV screen
    margin = 72 * scale
    draw.rectangle(
        [margin, margin, hi_w - margin, hi_h - margin],
        outline=(32, 32, 37, 255),
        width=2 * scale,
    )

    # Centered minimalist gallery-frame emblem
    _draw_emblem(draw, cx=hi_w / 2, cy=hi_h / 2, unit=460 * scale)

    return img.resize((width, height), Image.Resampling.LANCZOS).convert("RGB")


def save_png(img: Image.Image, rel_path: str) -> Path:
    out_path = ROOT / rel_path
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG", optimize=True)
    return out_path


def main() -> None:
    icon_80 = render_square_icon(80)
    icon_130 = render_square_icon(130)
    icon_400 = render_square_icon(400)
    splash_1080 = render_splash(1920, 1080)

    android_icon_512 = render_circular_safe_icon(512)
    android_icon_114 = render_circular_safe_icon(114)
    android_fg_512 = render_adaptive_foreground(512)
    android_banner_en = render_tv_banner(320, 180, title="Art Commons TV", korean=False)
    android_banner_ko = render_tv_banner(320, 180, title="아트 커먼즈 TV", korean=True)

    outputs = [
        (icon_80, "app-flutter/webos/icon.png"),
        (icon_130, "app-flutter/webos/largeIcon.png"),
        (splash_1080, "app-flutter/webos/splash.png"),
        (icon_80, "app-webos-classic/assets/icon.png"),
        (icon_130, "app-webos-classic/assets/largeIcon.png"),
        (splash_1080, "app-webos-classic/assets/splash.png"),
        (icon_400, "docs/lg-store/assets/store-icon-400.png"),
        (splash_1080, "docs/lg-store/assets/splash-1920x1080.png"),
        # Android TV / Google TV / Fire TV in-app launcher & adaptive icon resources
        (android_icon_512, "platforms/android/src/main/res/drawable-xhdpi/tv_icon.png"),
        (android_fg_512, "platforms/android/src/main/res/drawable-nodpi/tv_icon_foreground.png"),
        (android_banner_en, "platforms/android/src/main/res/drawable-xhdpi/tv_banner.png"),
        (android_banner_ko, "platforms/android/src/main/res/drawable-ko-xhdpi/tv_banner.png"),
        # Store-listing circular-safe icons for Google Play & Amazon Appstore
        (android_icon_512, "docs/store-listings/assets/google-play/icon-512x512.png"),
        (android_icon_512, "docs/store-listings/assets/amazon/icon-512x512.png"),
        (android_icon_114, "docs/store-listings/assets/amazon/icon-114x114.png"),
    ]

    for img, rel in outputs:
        path = save_png(img, rel)
        print(f"Wrote {path.relative_to(ROOT)} ({img.width}x{img.height} {img.mode})")


if __name__ == "__main__":
    main()
