"""WebP transcoding and static HTML curator contact sheet generator."""

from __future__ import annotations

import html
import io
from collections import defaultdict
from pathlib import Path

from PIL import Image, ImageCms, ImageOps

from commons_pipeline.models import CATEGORY_LABELS_EN, CuratedArtwork

DISPLAY_MAX_EDGE = 3840
DISPLAY_WEBP_QUALITY = 88
THUMB_WIDTH = 480
THUMB_WEBP_QUALITY = 80
_SRGB_PROFILE = ImageCms.createProfile("sRGB")


def _to_srgb_rgb(image_path: Path) -> Image.Image:
    """Load an image, normalize EXIF orientation, and convert safely to sRGB RGB."""
    with Image.open(image_path) as raw:
        img = ImageOps.exif_transpose(raw)
        icc_bytes = img.info.get("icc_profile")

        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            rgba = img.convert("RGBA")
            canvas = Image.new("RGB", rgba.size, (18, 18, 20))
            canvas.paste(rgba, mask=rgba.split()[-1])
            rgb = canvas
        else:
            rgb = img.convert("RGB")

        if icc_bytes:
            try:
                src_profile = ImageCms.ImageCmsProfile(io.BytesIO(icc_bytes))
                converted = ImageCms.profileToProfile(
                    rgb,
                    src_profile,
                    _SRGB_PROFILE,
                    renderingIntent=ImageCms.Intent.PERCEPTUAL,
                    outputMode="RGB",
                )
                if converted is not None:
                    return converted
            except (ImageCms.PyCMSError, OSError, ValueError):
                # Fall back to the RGB copy if the embedded profile is malformed.
                pass
        return rgb


def transcode_artwork(src_path: Path, out_dir: Path, artwork_id: str) -> tuple[Path, Path]:
    """Transcode a source image into display.webp (<=3840px 4K UHD q88 sRGB) and thumb.webp (480px)."""
    rgb = _to_srgb_rgb(src_path)
    width, height = rgb.size

    art_dir = (out_dir / artwork_id) if out_dir.name == "art" else (out_dir / "art" / artwork_id)
    art_dir.mkdir(parents=True, exist_ok=True)

    max_side = max(width, height)
    if max_side > DISPLAY_MAX_EDGE:
        scale = DISPLAY_MAX_EDGE / max_side
        display_size = (
            DISPLAY_MAX_EDGE if width >= height else max(1, round(width * scale)),
            DISPLAY_MAX_EDGE if height > width else max(1, round(height * scale)),
        )
        display_img = rgb.resize(display_size, Image.Resampling.LANCZOS)
    else:
        display_img = rgb

    display_path = art_dir / "display.webp"
    display_img.save(display_path, format="WEBP", quality=DISPLAY_WEBP_QUALITY, method=6)

    if width > THUMB_WIDTH:
        thumb_height = max(1, round(height * (THUMB_WIDTH / width)))
        thumb_img = rgb.resize((THUMB_WIDTH, thumb_height), Image.Resampling.LANCZOS)
    else:
        thumb_img = rgb

    thumb_path = art_dir / "thumb.webp"
    thumb_img.save(thumb_path, format="WEBP", quality=THUMB_WEBP_QUALITY, method=6)

    return display_path, thumb_path


def _render_artwork_card(art: CuratedArtwork) -> str:
    title = html.escape(art.title)
    artist = html.escape(art.artist)
    year = html.escape(art.year)
    institution = html.escape(art.source_institution)
    license_text = html.escape(art.license)
    source_url = html.escape(art.source_url, quote=True)
    thumb_url = html.escape(art.thumb_url, quote=True)
    swatch = html.escape(art.dominant_hex, quote=True)

    loc_badge = ""
    if art.depicted_location is not None:
        en_loc = html.escape(art.depicted_location.en)
        ko_loc = f" · {html.escape(art.depicted_location.ko)}" if art.depicted_location.ko else ""
        loc_badge = f'<div class="location">📍 {en_loc}{ko_loc}</div>'

    return (
        '<article class="card">'
        f'<a href="{source_url}" target="_blank" rel="noopener noreferrer">'
        f'<img src="{thumb_url}" alt="{title}" loading="lazy" />'
        "</a>"
        '<div class="meta">'
        f'<h3>{title}</h3>'
        f'<p class="sub">{artist} ({year})</p>'
        f'{loc_badge}'
        '<div class="badges">'
        f'<span class="swatch" style="background:{swatch}"></span>'
        f'<span>{html.escape(art.aspect_class)} · {art.width}×{art.height} · {html.escape(art.mood)}</span>'
        f'<span>{institution} · {license_text}</span>'
        "</div>"
        "</div>"
        "</article>"
    )


def generate_contact_sheet(artworks: list[CuratedArtwork], out_html: Path) -> Path:
    """Generate a static HTML contact sheet grouped by category and landscape location."""
    grouped: dict[str, list[CuratedArtwork]] = defaultdict(list)
    for art in artworks:
        for cat in art.categories:
            grouped[cat].append(art)

    sections: list[str] = []
    for slug, items in grouped.items():
        heading = html.escape(CATEGORY_LABELS_EN.get(slug, slug))
        cards = "\n".join(_render_artwork_card(item) for item in items)
        sections.append(
            f'<section class="category" id="{html.escape(slug, quote=True)}">'
            f"<h2>{heading} <small>({html.escape(slug)} · {len(items)})</small></h2>"
            f'<div class="grid">{cards}</div>'
            "</section>"
        )

    located = [a for a in artworks if a.depicted_location is not None]
    location_items = "\n".join(
        f"<li><strong>{html.escape(a.depicted_location.en)}</strong>"
        + (f" ({html.escape(a.depicted_location.ko)})" if a.depicted_location.ko else "")
        + f" — {html.escape(a.title)} ({html.escape(a.id)})</li>"
        for a in located
        if a.depicted_location is not None
    )

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Commons Frame Curator Contact Sheet</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background: #111214; color: #f1efe9; margin: 0; padding: 32px; }}
  header {{ margin-bottom: 32px; border-bottom: 1px solid #2b2e33; padding-bottom: 16px; }}
  h1 {{ margin: 0 0 8px; font-weight: 600; }}
  h2 {{ margin: 36px 0 16px; border-left: 3px solid #c9a96e; padding-left: 12px; }}
  h2 small {{ color: #9ea3ab; font-weight: 400; font-size: 0.75em; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 18px; }}
  .card {{ background: #1b1d21; border: 1px solid #2a2d33; border-radius: 10px; overflow: hidden; display: flex; flex-direction: column; }}
  .card img {{ width: 100%; height: 180px; object-fit: cover; display: block; background: #0c0d0f; }}
  .meta {{ padding: 12px 14px; display: flex; flex-direction: column; gap: 6px; }}
  .meta h3 {{ margin: 0; font-size: 15px; line-height: 1.3; }}
  .sub {{ margin: 0; color: #b7bcc4; font-size: 13px; }}
  .location {{ font-size: 12px; color: #e7d4a8; background: #26241f; padding: 4px 8px; border-radius: 6px; width: fit-content; }}
  .badges {{ display: flex; flex-wrap: wrap; gap: 6px; align-items: center; font-size: 11px; color: #9ea3ab; margin-top: 4px; }}
  .swatch {{ width: 12px; height: 12px; border-radius: 50%; border: 1px solid #ffffff33; display: inline-block; }}
  .locations-summary {{ background: #17191c; padding: 16px 20px; border-radius: 10px; border: 1px solid #2a2d33; }}
  .locations-summary ul {{ margin: 8px 0 0; padding-left: 20px; columns: 2; gap: 24px; }}
  .locations-summary li {{ margin-bottom: 6px; font-size: 13px; color: #d5d8de; }}
</style>
</head>
<body>
  <header>
    <h1>Commons Frame — Curator Contact Sheet</h1>
    <p>{len(artworks)} curated works across {len(grouped)} categories · {len(located)} verified depicted locations</p>
  </header>
  <section class="locations-summary">
    <h2>Verified Depicted Locations ({len(located)})</h2>
    <ul>{location_items}</ul>
  </section>
  {"".join(sections)}
</body>
</html>
"""
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(doc, encoding="utf-8")
    return out_html
