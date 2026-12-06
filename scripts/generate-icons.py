#!/usr/bin/env python3
"""Generate minimalist gallery-frame PNG icons and splash screens for Commons Frame.

Usage:
    uv run --with pillow python3 scripts/generate-icons.py
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent

# Palette: OLED-safe deep charcoal + warm museum gold & gallery cream
BG_CHARCOAL = (18, 18, 20, 255)        # #121214
MAT_CHARCOAL = (24, 24, 28, 255)       # #18181C
CANVAS_SLATE = (30, 30, 35, 255)       # #1E1E23
GOLD_PRIMARY = (204, 171, 108, 255)    # #CCAB6C
GOLD_HIGHLIGHT = (224, 196, 138, 255)  # #E0C48A
GOLD_SHADOW = (146, 118, 68, 255)      # #927644
CREAM_FILLET = (239, 232, 216, 255)    # #EFE8D8
CREAM_MUTED = (239, 232, 216, 150)

SUPERSAMPLE = 4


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

    outputs = [
        (icon_80, "app-flutter/webos/icon.png"),
        (icon_130, "app-flutter/webos/largeIcon.png"),
        (splash_1080, "app-flutter/webos/splash.png"),
        (icon_80, "app-webos-classic/assets/icon.png"),
        (icon_130, "app-webos-classic/assets/largeIcon.png"),
        (splash_1080, "app-webos-classic/assets/splash.png"),
        (icon_400, "docs/lg-store/assets/store-icon-400.png"),
        (splash_1080, "docs/lg-store/assets/splash-1920x1080.png"),
    ]

    for img, rel in outputs:
        path = save_png(img, rel)
        print(f"Wrote {path.relative_to(ROOT)} ({img.width}x{img.height})")


if __name__ == "__main__":
    main()
