#!/usr/bin/env python3
"""Render the Art Commons TV logo: Hokusai's Great Wave in a round gilded frame.

The picture is the real print (Art Institute of Chicago, CC0), cropped to the breaking
wave and Mount Fuji. The frame is a turned moulding shaded from a height profile. A round
frame fits Google TV's circular icon mask exactly, so nothing is ever cropped.

Writes docs/store-listings/assets/brand/logo-mark.png, which scripts/generate-icons.py
places on every icon, banner and splash screen.

Usage:
    uv run --with pillow --with numpy python3 scripts/render-logo-mark.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "docs/store-listings/assets/source/aic-77333-great-wave.jpg"
OUTPUT = ROOT / "docs/store-listings/assets/brand/logo-mark.png"
SIZE = 1024
INNER = 0.83                    # picture radius / frame radius
CROP = (0.412, 0.352, 0.318)    # centre x, centre y, radius, all as fractions of image width
BEADS = 96


def _smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _dome(x, centre, half):
    return np.sqrt(np.clip(1 - ((x - centre) / half) ** 2, 0, 1))


def _height(t, theta):
    """Moulding height for t = 0 (inner lip) to 1 (outer edge)."""
    h = 0.30 * _dome(t, 0.08, 0.08)
    h = h + 0.50 * _smooth(t, 0.16, 0.44) * (1 - _smooth(t, 0.80, 0.86))
    h = h + 0.52 * _dome(t, 0.62, 0.20)
    phase = (theta * BEADS / (2 * np.pi)) % 1 - 0.5
    h = h + 0.34 * np.sqrt(np.clip(1 - (phase / 0.46) ** 2 - ((t - 0.92) / 0.07) ** 2, 0, 1))
    return h + 0.10 * _smooth(t, 0.80, 0.86)


def render_frame(n: int):
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    c = (n - 1) / 2
    x, y = (x - c) / c, (y - c) / c
    r = np.hypot(x, y)
    w = 1 - INNER
    e = 2.0 / n

    def height(xx, yy):
        return _height((np.hypot(xx, yy) - INNER) / w, np.arctan2(yy, xx)) * w * 0.62

    gx = (height(x + e, y) - height(x - e, y)) / (2 * e)
    gy = (height(x, y + e) - height(x, y - e)) / (2 * e)
    normal = np.stack([-gx, -gy, np.ones_like(gx)], -1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)

    def light(direction, power):
        d = np.array(direction, np.float32)
        return np.clip((normal * (d / np.linalg.norm(d))).sum(-1), 0, 1) ** power

    value = 0.18 + 0.64 * light((-0.55, -0.75, 0.65), 1) + 0.18 * light((0.7, 0.6, 0.5), 2)
    spec = 0.75 * light((-0.45, -0.65, 0.95), 26) + 0.18 * light((0.6, 0.55, 0.8), 30)
    stops = [0, 0.28, 0.55, 0.8, 1.0]
    gold = np.array([[44, 22, 6], [124, 74, 20], [205, 146, 50], [244, 204, 110], [255, 240, 190]], np.float32)
    rgb = np.stack([np.interp(value, stops, gold[:, i]) for i in range(3)], -1)
    rgb = np.clip(rgb + spec[..., None] * np.array([255, 238, 190]), 0, 255)
    alpha = _smooth(r, INNER - e, INNER + e) * (1 - _smooth(r, 1 - 3 * e, 1 - e))
    return Image.fromarray(np.dstack([rgb, alpha * 255]).astype(np.uint8)), r


def render_mark(size: int = SIZE) -> Image.Image:
    n = size * 2
    frame, r = render_frame(n)
    with Image.open(SOURCE) as art:
        art = art.convert("RGB")
        cx, cy, rad = (v * art.width for v in CROP)
        if min(cx, cy) < rad or cx + rad > art.width or cy + rad > art.height:
            raise ValueError("CROP runs outside the artwork")
        d = int(n * INNER * 1.02)
        picture = art.crop(tuple(round(v) for v in (cx - rad, cy - rad, cx + rad, cy + rad)))
        picture = picture.resize((d, d), Image.Resampling.LANCZOS)
    picture = ImageEnhance.Contrast(ImageEnhance.Color(picture).enhance(1.35)).enhance(1.18)
    canvas = Image.new("RGBA", (n, n))
    canvas.paste(picture, ((n - d) // 2, (n - d) // 2))
    pixels = np.array(canvas).astype(np.float32)
    y, x = np.mgrid[0:n, 0:n]
    c = (n - 1) / 2
    shade = np.hypot((x - c) / c - 0.025, (y - c) / c - 0.035)  # frame's shadow on the picture
    pixels[..., :3] *= (1 - 0.5 * _smooth(shade, INNER - 0.08, INNER + 0.02))[..., None]
    pixels[..., 3] = np.where(r < INNER + 0.004, 255, 0)
    out = Image.fromarray(pixels.astype(np.uint8))
    out.alpha_composite(frame)
    return out.resize((size, size), Image.Resampling.LANCZOS)


if __name__ == "__main__":
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    render_mark().save(OUTPUT, optimize=True)
    print(f"Wrote {OUTPUT.relative_to(ROOT)} ({SIZE}x{SIZE})")
