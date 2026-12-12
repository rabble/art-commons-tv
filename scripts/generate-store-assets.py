#!/usr/bin/env python3
"""Generate store-spec icons, feature graphics, banners, and screenshots for all TV app stores.

Usage:
  uv run --with pillow python3 scripts/generate-store-assets.py [--screenshots-dir ...]
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT_ROOT = ROOT / "docs" / "store-listings" / "assets"
LG_ASSETS = ROOT / "docs" / "lg-store" / "assets"

BG = (18, 18, 20)           # #121214 Gallery charcoal
BG_INNER = (24, 24, 28)     # #18181C Inner dark mat
GOLD = (201, 167, 106)      # #C9A76A Brushed museum gold
GOLD_LIGHT = (224, 196, 138)
GOLD_DARK = (138, 112, 66)
LINEN = (237, 232, 220)     # #EDE8DC Museum linen
SLATE = (48, 45, 39)        # #302D27 Deep earth
MUTED = (185, 180, 170)

SCREENSHOT_SOURCES = {
    "01-gallery-hero": "/Users/rabble/.gemini/antigravity-cli/brain/949fe7df-0c31-4e6d-963e-bb5f5e65a5bc/.system_generated/steps/736/media_0.png",
    "02-curated-shelf": "/Users/rabble/.gemini/antigravity-cli/brain/949fe7df-0c31-4e6d-963e-bb5f5e65a5bc/.system_generated/steps/770/media_0.png",
    "03-museum-placard": "/Users/rabble/.gemini/antigravity-cli/brain/949fe7df-0c31-4e6d-963e-bb5f5e65a5bc/.system_generated/steps/776/media_0.png",
    "04-gallery-mat-framing": "/Users/rabble/.gemini/antigravity-cli/brain/949fe7df-0c31-4e6d-963e-bb5f5e65a5bc/.system_generated/steps/783/media_0.png",
    "05-diptych-framing": "/Users/rabble/.gemini/antigravity-cli/brain/949fe7df-0c31-4e6d-963e-bb5f5e65a5bc/.system_generated/steps/721/media_0.png",
    "06-korean-locale": "/Users/rabble/.gemini/antigravity-cli/brain/949fe7df-0c31-4e6d-963e-bb5f5e65a5bc/.system_generated/steps/788/media_0.png",
}


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            "/System/Library/Fonts/Supplemental/Avenir Next.ttc",
            "/System/Library/Fonts/HelveticaNeue.ttc",
            "/System/Library/Fonts/SFNS.ttf",
        ]
        if bold
        else [
            "/System/Library/Fonts/HelveticaNeue.ttc",
            "/System/Library/Fonts/Supplemental/Avenir Next.ttc",
            "/System/Library/Fonts/SFNS.ttf",
        ]
    )
    for path in candidates:
        if Path(path).exists():
            try:
                index = 1 if bold and path.endswith(".ttc") else 0
                return ImageFont.truetype(path, size=size, index=index)
            except Exception:
                try:
                    return ImageFont.truetype(path, size=size)
                except Exception:
                    continue
    return ImageFont.load_default()


def draw_frame_emblem(
    canvas: Image.Image,
    cx: float,
    cy: float,
    frame_w: float,
    frame_h: float,
    transparent_bg: bool = False,
) -> None:
    """Draw the crisp Art Commons TV gold frame emblem centered at (cx, cy)."""
    draw = ImageDraw.Draw(canvas, "RGBA")
    x0 = cx - frame_w / 2
    y0 = cy - frame_h / 2
    x1 = cx + frame_w / 2
    y1 = cy + frame_h / 2

    radius = max(4, int(min(frame_w, frame_h) * 0.045))
    outer_border = max(3, int(min(frame_w, frame_h) * 0.115))
    bevel = max(2, int(outer_border * 0.16))

    # Subtle drop shadow when on transparent/banner surface
    if transparent_bg:
        shadow_pad = max(4, int(frame_w * 0.02))
        draw.rounded_rectangle(
            [x0 + shadow_pad, y0 + shadow_pad, x1 + shadow_pad, y1 + shadow_pad],
            radius=radius,
            fill=(0, 0, 0, 110),
        )

    # Outer gold frame
    draw.rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=GOLD, outline=GOLD_LIGHT, width=max(1, bevel // 2))

    # Inner dark bevel
    ix0, iy0, ix1, iy1 = x0 + outer_border, y0 + outer_border, x1 - outer_border, y1 - outer_border
    draw.rectangle([ix0 - bevel, iy0 - bevel, ix1 + bevel, iy1 + bevel], fill=GOLD_DARK)
    draw.rectangle([ix0, iy0, ix1, iy1], fill=BG_INNER)

    # Inner linen mat border
    mat_pad_x = (ix1 - ix0) * 0.145
    mat_pad_y = (iy1 - iy0) * 0.16
    mx0, my0, mx1, my1 = ix0 + mat_pad_x, iy0 + mat_pad_y, ix1 - mat_pad_x, iy1 - mat_pad_y
    line_w = max(2, int(min(frame_w, frame_h) * 0.026))
    draw.rectangle([mx0, my0, mx1, my1], outline=LINEN, width=line_w)

    # Inner minimalist landscape (horizon + moon/sun)
    px0, py0, px1, py1 = mx0 + line_w, my0 + line_w, mx1 - line_w, my1 - line_w
    horizon_y = py0 + (py1 - py0) * 0.62
    bar_h = max(2, int((py1 - py0) * 0.055))
    draw.rectangle([px0, horizon_y, px1, py1], fill=SLATE)
    draw.rectangle([px0, horizon_y - bar_h / 2, px1, horizon_y + bar_h / 2], fill=GOLD)

    sun_r = (py1 - py0) * 0.175
    sun_cx = px0 + (px1 - px0) * 0.38
    sun_cy = py0 + (py1 - py0) * 0.39
    draw.ellipse([sun_cx - sun_r, sun_cy - sun_r, sun_cx + sun_r, sun_cy + sun_r], fill=LINEN)


def render_icon(width: int, height: int, rounded_box: bool = True, scale: float = 0.72) -> Image.Image:
    ss = 4
    w, h = width * ss, height * ss
    img = Image.new("RGB", (w, h), BG)
    draw = ImageDraw.Draw(img)
    if rounded_box:
        pad = int(min(w, h) * 0.06)
        r = int(min(w, h) * 0.055)
        draw.rounded_rectangle(
            [pad, pad, w - pad, h - pad],
            radius=r,
            fill=(20, 20, 23),
            outline=(46, 46, 52),
            width=max(2, int(min(w, h) * 0.008)),
        )
    frame_w = w * scale
    frame_h = frame_w * 0.78
    if frame_h > h * 0.72:
        frame_h = h * 0.72
        frame_w = frame_h / 0.78
    draw_frame_emblem(img, w / 2, h / 2, frame_w, frame_h)
    return img.resize((width, height), Image.Resampling.LANCZOS)


def render_tvos_layered_icon(width: int, height: int) -> tuple[Image.Image, Image.Image, Image.Image]:
    """Return (combined_rgb, back_rgb, front_rgba) for Apple TV parallax icon."""
    ss = 2
    w, h = width * ss, height * ss

    # Back layer: rich charcoal gradient + subtle museum border
    back = Image.new("RGB", (w, h), BG)
    bdraw = ImageDraw.Draw(back)
    for y in range(h):
        t = y / max(1, h - 1)
        c = int(26 - 10 * t)
        bdraw.line([(0, y), (w, y)], fill=(c, c, c + 3))

    # Front layer: transparent PNG with floating gold emblem + crisp title
    front = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    frame_h = h * 0.56
    frame_w = frame_h / 0.78
    draw_frame_emblem(front, w * 0.5, h * 0.43, frame_w, frame_h, transparent_bg=True)

    fdraw = ImageDraw.Draw(front)
    title_font = load_font(int(h * 0.092), bold=True)
    title = "ART COMMONS TV"
    bbox = fdraw.textbbox((0, 0), title, font=title_font)
    tw = bbox[2] - bbox[0]
    fdraw.text(((w - tw) / 2, h * 0.785), title, font=title_font, fill=(*LINEN, 245))

    combined = back.convert("RGBA")
    combined.alpha_composite(front)

    return (
        combined.convert("RGB").resize((width, height), Image.Resampling.LANCZOS),
        back.resize((width, height), Image.Resampling.LANCZOS),
        front.resize((width, height), Image.Resampling.LANCZOS),
    )


def render_banner(width: int, height: int, hero_path: Path, subtitle: str) -> Image.Image:
    """Create a rich museum hero banner with Great Wave artwork + dark left vignette + branding."""
    hero = Image.open(hero_path).convert("RGB")
    # Crop/resize cover-fit shifted slightly right so the wave sits cleanly on the right 2/3
    target_ratio = width / height
    src_ratio = hero.width / hero.height
    if src_ratio > target_ratio:
        new_w = int(hero.height * target_ratio)
        left = int((hero.width - new_w) * 0.5)
        cropped = hero.crop((left, 0, left + new_w, hero.height))
    else:
        new_h = int(hero.width / target_ratio)
        top = int((hero.height - new_h) * 0.28)
        cropped = hero.crop((0, top, hero.width, top + new_h))
    bg = cropped.resize((width, height), Image.Resampling.LANCZOS).convert("RGBA")

    # Smooth museum dark gradient scrim from left to right
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    for x in range(width):
        frac = x / max(1, width - 1)
        if frac < 0.42:
            alpha = int(228 - 22 * (frac / 0.42))
        elif frac < 0.78:
            alpha = int(206 * (1 - (frac - 0.42) / 0.36) + 32 * ((frac - 0.42) / 0.36))
        else:
            alpha = 32
        odraw.line([(x, 0), (x, height)], fill=(14, 14, 17, alpha))

    bg.alpha_composite(overlay)

    # Gold frame emblem + typography on the left safe zone
    pad_x = int(width * 0.065)
    emblem_h = int(height * 0.24)
    emblem_w = int(emblem_h / 0.78)
    emblem_cx = pad_x + emblem_w / 2
    emblem_cy = int(height * 0.31)
    draw_frame_emblem(bg, emblem_cx, emblem_cy, emblem_w, emblem_h, transparent_bg=True)

    draw = ImageDraw.Draw(bg)
    title_font = load_font(int(height * 0.115), bold=True)
    sub_font = load_font(int(height * 0.048), bold=False)
    pill_font = load_font(int(height * 0.036), bold=True)

    title_y = int(height * 0.49)
    draw.text((pad_x, title_y), "Art Commons TV", font=title_font, fill=(*LINEN, 255))
    draw.text((pad_x, title_y + int(height * 0.145)), subtitle, font=sub_font, fill=(*MUTED, 255))

    # Crisp gold badge pills at bottom-left
    pill_y = title_y + int(height * 0.255)
    pills = ["6,600+ WORKS", "25 MUSEUMS", "FREE & AD-FREE"]
    cur_x = pad_x
    for label in pills:
        bbox = draw.textbbox((0, 0), label, font=pill_font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        pw = tw + int(height * 0.055)
        ph = th + int(height * 0.032)
        draw.rounded_rectangle(
            [cur_x, pill_y, cur_x + pw, pill_y + ph],
            radius=ph // 2,
            fill=(24, 24, 28, 210),
            outline=(*GOLD, 210),
            width=max(1, int(height * 0.003)),
        )
        draw.text((cur_x + (pw - tw) / 2, pill_y + (ph - th) / 2 - 2), label, font=pill_font, fill=(*GOLD_LIGHT, 255))
        cur_x += pw + int(height * 0.025)

    return bg.convert("RGB")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.parse_args()

    hero_src = Path(SCREENSHOT_SOURCES["01-gallery-hero"])
    if not hero_src.exists():
        raise FileNotFoundError(f"Missing captured hero screenshot: {hero_src}")

    # 1. Export crisp 4K (3840x2160) & 1080p (1920x1080) screenshots
    dir_4k = OUT_ROOT / "screenshots-4k"
    dir_1080 = OUT_ROOT / "screenshots-1080p"
    dir_lg_shots = LG_ASSETS / "screenshots"
    for d in (dir_4k, dir_1080, dir_lg_shots):
        d.mkdir(parents=True, exist_ok=True)

    for name, src_str in SCREENSHOT_SOURCES.items():
        src = Path(src_str)
        if not src.exists():
            raise FileNotFoundError(f"Missing screenshot: {src}")
        with Image.open(src) as im:
            rgb = im.convert("RGB")
            # 4K PNG for Apple TV 4K
            rgb_4k = rgb if rgb.size == (3840, 2160) else rgb.resize((3840, 2160), Image.Resampling.LANCZOS)
            rgb_4k.save(dir_4k / f"{name}.png", format="PNG", compress_level=3)
            # 1080p PNG & JPG (high quality, compact for store portals with 2-5MB limits)
            rgb_1080 = rgb.resize((1920, 1080), Image.Resampling.LANCZOS)
            rgb_1080.save(dir_1080 / f"{name}.png", format="PNG", compress_level=6)
            rgb_1080.save(dir_1080 / f"{name}.jpg", format="JPEG", quality=92, optimize=True)
            rgb_1080.save(dir_lg_shots / f"{name}.png", format="PNG", compress_level=6)
            rgb_1080.save(dir_lg_shots / f"{name}.jpg", format="JPEG", quality=92, optimize=True)

    # 2. Google Play (Android TV / Google TV)
    gp = OUT_ROOT / "google-play"
    gp.mkdir(parents=True, exist_ok=True)
    render_icon(512, 512, rounded_box=True).save(gp / "icon-512x512.png", format="PNG")
    render_banner(1024, 500, hero_src, "World-Class Museum Art for Your TV").save(gp / "feature-graphic-1024x500.png", format="PNG")
    render_banner(1280, 720, hero_src, "Turn Any Screen Into a Museum Gallery").save(gp / "tv-banner-1280x720.png", format="PNG")

    # 3. Amazon Appstore (Fire TV)
    az = OUT_ROOT / "amazon"
    az.mkdir(parents=True, exist_ok=True)
    render_icon(512, 512, rounded_box=True).save(az / "icon-512x512.png", format="PNG")
    render_icon(114, 114, rounded_box=True).save(az / "icon-114x114.png", format="PNG")
    render_banner(1920, 720, hero_src, "Free Public Domain Museum Art for Fire TV").save(az / "firetv-background-1920x720.png", format="PNG")

    # 4. LG Content Store
    lg = OUT_ROOT / "lg"
    lg.mkdir(parents=True, exist_ok=True)
    shutil.copy2(LG_ASSETS / "store-icon-400.png", lg / "icon-400x400.png")
    shutil.copy2(ROOT / "app-webos-classic" / "assets" / "largeIcon.png", lg / "icon-130x130.png")
    shutil.copy2(LG_ASSETS / "splash-1920x1080.png", lg / "splash-1920x1080.png")

    # 5. Roku Streaming Store
    roku = OUT_ROOT / "roku"
    roku.mkdir(parents=True, exist_ok=True)
    render_icon(540, 405, rounded_box=False, scale=0.68).save(roku / "poster-hd-540x405.png", format="PNG")
    render_icon(290, 218, rounded_box=False, scale=0.68).save(roku / "poster-sd-290x218.png", format="PNG")

    # 6. Samsung TV Apps (Tizen)
    sam = OUT_ROOT / "samsung"
    sam.mkdir(parents=True, exist_ok=True)
    render_icon(512, 423, rounded_box=False, scale=0.70).save(sam / "icon-512x423.png", format="PNG")

    # 7. Apple TV (tvOS App Store & Xcode Asset Catalog)
    tvos = OUT_ROOT / "apple-tv"
    tvos.mkdir(parents=True, exist_ok=True)
    comb_1280, back_1280, front_1280 = render_tvos_layered_icon(1280, 768)
    comb_1280.save(tvos / "app-icon-1280x768.png", format="PNG")
    back_1280.save(tvos / "app-icon-back-1280x768.png", format="PNG")
    front_1280.save(tvos / "app-icon-front-1280x768.png", format="PNG")

    _, back_400, front_400 = render_tvos_layered_icon(400, 240)
    back_400.save(tvos / "app-icon-back-400x240.png", format="PNG")
    front_400.save(tvos / "app-icon-front-400x240.png", format="PNG")

    render_banner(1920, 720, hero_src, "Free 4K Museum Art for Apple TV").save(tvos / "top-shelf-1920x720.png", format="PNG")
    render_banner(2320, 720, hero_src, "Free 4K Museum Art for Apple TV").save(tvos / "top-shelf-wide-2320x720.png", format="PNG")

    print("Generated all store assets under", OUT_ROOT)


if __name__ == "__main__":
    main()
