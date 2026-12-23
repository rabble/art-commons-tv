#!/usr/bin/env python3
"""Generate cross-TV app store submission visual assets for Art Commons TV.

Reuses the framed-picture mark, palette and lockups from ``scripts/generate-icons.py``
to render icons, banners, posters and splash screens for every supported TV store
platform, along with a ``manifest.json`` inventory.

Icons are wordless: Google Play's metadata policy bars price wording such as "Free"
from icons and titles, and Apple has rejected it in names, screenshots and previews.
The "Always free. No subscription." promise goes on splash screens, posters and store
graphics; ``tv-banner`` assets stay free of it. Check each store's current rules on
price wording in feature graphics before submitting.

Usage:
    uv run --with pillow python3 scripts/generate-store-assets.py
    uv run --with pillow python3 scripts/generate-store-assets.py --out build/store-assets
    uv run --with pillow python3 scripts/generate-store-assets.py --listings   # also rewrite docs/store-listings/assets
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

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT_DIR = ROOT / "build" / "store-assets"
LISTINGS_DIR = ROOT / "docs" / "store-listings" / "assets"
# CC0 source for the artwork-backed banners (The Metropolitan Museum of Art, met-436535).
ARTWORK_SOURCE = LISTINGS_DIR / "source" / "met-436535-wheat-field-cypresses.jpg"
ARTWORK_CREDIT = "Van Gogh, Wheat Field with Cypresses. The Metropolitan Museum of Art, CC0."


def _load_icon_generator() -> ModuleType:
    """Load scripts/generate-icons.py so palette, mark and lockups stay single-sourced."""
    icons_path = Path(__file__).resolve().parent / "generate-icons.py"
    spec = importlib.util.spec_from_file_location("art_commons_generate_icons", icons_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load emblem generator from {icons_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_ICONS = _load_icon_generator()

FOREST = _ICONS.FOREST
FOREST_DEEP = _ICONS.FOREST_DEEP
PAPER = _ICONS.PAPER
PAPER_MUTED = _ICONS.PAPER_MUTED
GILT = _ICONS.GILT
PROMISE = _ICONS.PROMISE
PROMISE_STRIP = _ICONS.PROMISE_STRIP
EMBLEM_ASPECT = _ICONS.EMBLEM_ASPECT

WORDMARK = "Art Commons TV"
FACT_PILLS = ("6,600+ WORKS", "25 MUSEUMS")
PILLS = FACT_PILLS + ("ALWAYS FREE", "NO ADS \u00b7 NO SUBSCRIPTION")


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


def render_icon(width: int, height: int) -> Image.Image:
    """Wordless app/store icon: the mark on forest green."""
    return _ICONS.render_icon(width, height)


def render_poster(width: int, height: int) -> Image.Image:
    """4:3 channel poster: mark above the wordmark, with the promise on larger sizes."""
    return _ICONS.render_stacked(width, height, promise=PROMISE if height >= 400 else None)


def render_banner(width: int, height: int, *, promise: bool = True) -> Image.Image:
    """Wide lockup. Store graphics carry the promise strip; launcher banners do not."""
    return _ICONS.render_wide(width, height, strip=PROMISE_STRIP if promise else None)


def render_splash(width: int, height: int) -> Image.Image:
    """OLED-safe launch screen with the promise line."""
    return _ICONS.render_splash(width, height)


def render_artwork_banner(
    width: int, height: int, artwork: Image.Image, subtitle: str, pills: Sequence[str] = PILLS
) -> Image.Image:
    """Store banner over a public-domain artwork: mark, wordmark, subtitle and fact pills."""
    scale = 2
    w, h = width * scale, height * scale
    art = artwork.convert("RGB")
    k = max(w / art.width, h / art.height)
    art = art.resize((round(art.width * k), round(art.height * k)), Image.Resampling.LANCZOS)
    left, top = (art.width - w) // 2, round((art.height - h) * 0.45)
    img = art.crop((left, top, left + w, top + h)).convert("RGBA")

    # Forest tint, heavy on the left where the text sits, lifting to show the art on the right.
    ramp = Image.new("L", (256, 1))
    ramp.putdata([round(255 * (0.93 - 0.25 * min(1.0, x / 140) - 0.56 * max(0.0, (x - 140) / 115))) for x in range(256)])
    tint = Image.new("RGBA", (w, h), FOREST_DEEP)
    tint.putalpha(ramp.resize((w, h), Image.Resampling.BILINEAR))
    img.alpha_composite(tint)
    draw = ImageDraw.Draw(img, "RGBA")

    x = h * 0.11
    unit = h * 0.34
    _ICONS.place_emblem(img, x + unit / 2, h * 0.235, unit)
    _ICONS.draw_wordmark(draw, x, h * 0.585, h * 0.165)
    draw.text((x, h * 0.685), subtitle, font=_ICONS.load_font("sans", h * 0.052, weight=500), fill=PAPER_MUTED, anchor="ls")

    pill_h, pad, gap = h * 0.09, h * 0.034, h * 0.02
    size = h * 0.036
    while True:  # shrink the row until it fits inside the right margin
        font = _ICONS.load_font("sans", size, weight=800)
        tracking = size * 0.1
        widths = [_ICONS._tracked_width(draw, text, font, tracking) + 2 * pad for text in pills]
        if x + sum(widths) + gap * (len(pills) - 1) <= w * 0.94 or size <= 8:
            break
        size *= 0.96
    cap_h = -draw.textbbox((0, 0), "A", font=font, anchor="ls")[1]
    px, py = x, h * 0.765
    for text, pill_w in zip(pills, widths):
        draw.rounded_rectangle([px, py, px + pill_w, py + pill_h], radius=pill_h / 2,
                               fill=FOREST_DEEP[:3] + (225,), outline=GILT, width=max(2, round(h * 0.004)))
        _ICONS.draw_tracked(draw, px + pad, py + pill_h / 2 + cap_h / 2, text, font, PAPER, tracking)
        px += pill_w + gap

    draw.text((w - h * 0.04, h * 0.965), ARTWORK_CREDIT, font=_ICONS.load_font("sans", h * 0.024, weight=500),
              fill=PAPER[:3] + (190,), anchor="rs")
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
        return render_banner(spec.width, spec.height, promise="tv-banner" not in spec.filename)
    if spec.layout == "splash":
        return render_splash(spec.width, spec.height)
    raise ValueError(f"Unknown layout: {spec.layout}")


def write_listing_assets() -> list[Path]:
    """Rewrite the checked-in store-listing graphics under docs/store-listings/assets."""
    written: list[Path] = []

    def put(img: Image.Image, rel: str) -> None:
        dest = LISTINGS_DIR / rel
        _save_image(img, dest, "PNG")
        written.append(dest)

    for rel, size in (
        ("lg/icon-130x130.png", (130, 130)),
        ("lg/icon-400x400.png", (400, 400)),
        ("samsung/icon-512x423.png", (512, 423)),
    ):
        put(render_icon(*size), rel)
    for rel, size in (
        ("amazon/icon-114x114.png", 114),
        ("amazon/icon-512x512.png", 512),
        ("google-play/icon-512x512.png", 512),
    ):
        put(_ICONS.render_circular_safe_icon(size), rel)
    put(render_splash(1920, 1080), "lg/splash-1920x1080.png")
    put(_ICONS.render_stacked(540, 405), "roku/poster-hd-540x405.png")
    put(_ICONS.render_stacked(290, 218), "roku/poster-sd-290x218.png")

    for size in ((1280, 768), (400, 240)):
        back, front, flat = _ICONS.render_tvos_layers(*size)
        put(back, f"apple-tv/app-icon-back-{size[0]}x{size[1]}.png")
        put(front, f"apple-tv/app-icon-front-{size[0]}x{size[1]}.png")
        if size == (1280, 768):
            put(flat, "apple-tv/app-icon-1280x768.png")

    if not ARTWORK_SOURCE.is_file():
        print(f"Skipped artwork banners: {ARTWORK_SOURCE.relative_to(ROOT)} is missing")
        return written
    with Image.open(ARTWORK_SOURCE) as artwork:
        artwork.load()
        # Google Play graphics carry facts but no price wording.
        for rel, size, subtitle, pills in (
            ("google-play/tv-banner-1280x720.png", (1280, 720), "World-Class Museum Art for Your TV", FACT_PILLS),
            ("google-play/feature-graphic-1024x500.png", (1024, 500), "World-Class Museum Art for Your TV", FACT_PILLS),
            ("amazon/firetv-background-1920x720.png", (1920, 720), "Free Public Domain Museum Art for Fire TV", PILLS),
            ("apple-tv/top-shelf-1920x720.png", (1920, 720), "Free 4K Museum Art for Apple TV", PILLS),
            ("apple-tv/top-shelf-wide-2320x720.png", (2320, 720), "Free 4K Museum Art for Apple TV", PILLS),
        ):
            put(render_artwork_banner(*size, artwork, subtitle, pills), rel)
    return written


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

    render_cache: dict[tuple[str, int, int, bool], Image.Image] = {}
    entries: list[dict[str, object]] = []

    for spec in specs:
        cache_key = (spec.layout, spec.width, spec.height, "tv-banner" in spec.filename)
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
    parser.add_argument(
        "--listings",
        action="store_true",
        help="Also rewrite the checked-in graphics under docs/store-listings/assets.",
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
    if args.listings:
        for path in write_listing_assets():
            print(f"Wrote {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
