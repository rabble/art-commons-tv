"""USGS Earth as Art & EROS Landsat Imagery connector (zero API key, Public Domain).

Harvests high-resolution satellite abstract Earth art from USGS EROS
(``https://eros.usgs.gov/image-gallery/earth-as-art`` collections 1–6 and
``https://eros.usgs.gov/media-gallery/image-of-the-week``). Full-resolution
Earth as Art JPEGs are distributed as ``_jpg.zip`` archives on
``edcintl.cr.usgs.gov`` (automatically extracted by ``bulk_build``), while
Image of the Week assets are direct high-res PNG/JPEGs.
"""

from __future__ import annotations

import html
import io
import logging
import re
from collections.abc import Iterator
from urllib.parse import urljoin

import httpx
from PIL import Image, UnidentifiedImageError

from commons_pipeline.curate import classify_aspect
from commons_pipeline.models import INSTITUTION_NAMES, RawWork, slugify_id
from commons_pipeline.sources import build_http_client
from commons_pipeline.sources.bulk import (
    MIN_LONG_EDGE,
    MIN_SHORT_EDGE,
    Throttle,
    request_with_retry,
)

logger = logging.getLogger(__name__)

USGS_BASE_URL = "https://eros.usgs.gov"
USGS_EAA_GALLERIES: tuple[tuple[int, str], ...] = (
    (6, "https://eros.usgs.gov/media-gallery/earth-as-art/earth-as-art-6"),
    (5, "https://eros.usgs.gov/media-gallery/earth-as-art/earth-as-art-5"),
    (4, "https://eros.usgs.gov/media-gallery/earth-as-art/earth-as-art-4"),
    (3, "https://eros.usgs.gov/media-gallery/earth-as-art/earth-as-art-3"),
    (2, "https://eros.usgs.gov/media-gallery/earth-as-art/earth-as-art-2"),
    (1, "https://eros.usgs.gov/media-gallery/earth-as-art/earth-as-art-1"),
)
USGS_IOTW_URL = "https://eros.usgs.gov/media-gallery/image-of-the-week"

# Standard USGS Earth as Art exhibition poster resolution (~3900x4200 inside _jpg.zip)
EAA_FULL_LONG_EDGE = 4200

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")
_H1_RE = re.compile(r"<h1[^>]*>(.*?)</h1>", re.IGNORECASE | re.DOTALL)
_OG_DESC_RE = re.compile(r'<meta[^>]+(?:name|property)=["\'](?:description|og:description)["\'][^>]+content=["\']([^"\']+)["\']', re.IGNORECASE)
_EAA_ITEM_RE = re.compile(r'href="(/media-gallery/earth-as-art/\d+/[^"?#]+)"')
_IOTW_ITEM_RE = re.compile(r'href="(/media-gallery/image-of-the-week/[^"?#]+)"')
_ZIP_JPG_RE = re.compile(r'href="(https://[^"]+_jpg\.zip)"', re.IGNORECASE)
_GALLERY_IMG_RE = re.compile(r'src="([^"]+/files/imagegallery/[^"]+\.(?:jpg|jpeg|png))"', re.IGNORECASE)
_CONTENT_IMG_RE = re.compile(r'(?:src|href)="([^"]+/files/[^"]+\.(?:jpg|jpeg|png))"', re.IGNORECASE)
_YEAR_RE = re.compile(r"\b(19\d{2}|20\d{2})\b")

_SKIP_IMG_RE = re.compile(r"(logo|flag|banner|icon|spacer|placeholder|default-banner|comparison)", re.IGNORECASE)


def _strip_html(raw: str | None) -> str:
    if not raw:
        return ""
    return _WS_RE.sub(" ", html.unescape(_HTML_TAG_RE.sub(" ", raw))).strip()


def _probe_image_size(client: httpx.Client, url: str, *, throttle: Throttle) -> tuple[int, int]:
    throttle.wait()
    try:
        resp = request_with_retry(client, url, timeout=20.0)
    except Exception:
        return 0, 0
    if resp is None or not resp.content:
        return 0, 0
    try:
        with Image.open(io.BytesIO(resp.content)) as img:
            return img.size
    except (UnidentifiedImageError, OSError, ValueError):
        return 0, 0


def parse_eaa_item_page(
    page_html: str,
    item_path: str,
    *,
    collection_num: int,
    preview_size: tuple[int, int] | None = None,
) -> RawWork | None:
    """Parse one USGS Earth as Art item page into a Public Domain RawWork."""
    h1_m = _H1_RE.search(page_html)
    title = _strip_html(h1_m.group(1)) if h1_m else ""
    if not title or len(title) < 2:
        return None

    zip_m = _ZIP_JPG_RE.search(page_html)
    preview_m = _GALLERY_IMG_RE.search(page_html)
    preview_url = urljoin(USGS_BASE_URL, preview_m.group(1)) if preview_m else ""
    image_url = zip_m.group(1).strip() if zip_m else ""
    if not image_url.startswith("https://"):
        return None

    # Compute high-res dimensions from preview aspect ratio (USGS EAA full-res JPGs match preview ratio at ~4200px)
    if preview_size and preview_size[0] > 0 and preview_size[1] > 0:
        pw, ph = preview_size
        if pw >= ph:
            width = EAA_FULL_LONG_EDGE
            height = max(1, round(EAA_FULL_LONG_EDGE * (ph / pw)))
        else:
            height = EAA_FULL_LONG_EDGE
            width = max(1, round(EAA_FULL_LONG_EDGE * (pw / ph)))
    else:
        width, height = 3900, 4200

    if max(width, height) < MIN_LONG_EDGE or min(width, height) < MIN_SHORT_EDGE:
        return None

    desc_m = _OG_DESC_RE.search(page_html)
    description = _strip_html(desc_m.group(1))[:450] if desc_m else ""
    year_m = _YEAR_RE.search(description) or _YEAR_RE.search(page_html[:6000])
    year = year_m.group(1) if year_m else "Unknown"

    slug_tail = item_path.rstrip("/").split("/")[-1]
    source_url = urljoin(USGS_BASE_URL, item_path)
    institution = INSTITUTION_NAMES["usgs_earth"]
    attribution = (
        f"U.S. Geological Survey (USGS) EROS, {title} (Earth as Art {collection_num}), {year}. "
        f"{institution}, Public Domain."
    )

    return RawWork(
        id=slugify_id(f"usgs-eaa{collection_num}", slug_tail),
        title=title[:200],
        artist="USGS EROS / Landsat",
        year=year,
        medium="Satellite Earth Imagery (Landsat)",
        object_type="Photograph",
        department=f"Earth as Art {collection_num}",
        description=description,
        source_institution=institution,
        institution_slug="usgs_earth",
        license="Public Domain",
        attribution_text=attribution,
        source_url=source_url,
        image_url=image_url,
        thumb_url=preview_url if preview_url.startswith("https://") else image_url,
        width=width,
        height=height,
        subjects=["space_cosmos", "abstract_modern", "earth as art", "landsat", "satellite imagery"],
        extra={"collection": collection_num, "is_zip_asset": image_url.lower().endswith(".zip")},
    )


def parse_iotw_item_page(
    page_html: str,
    item_path: str,
    *,
    image_url: str,
    width: int,
    height: int,
) -> RawWork | None:
    """Parse one USGS EROS Image of the Week page into a Public Domain RawWork."""
    h1_m = _H1_RE.search(page_html)
    title = _strip_html(h1_m.group(1)) if h1_m else ""
    if not title or len(title) < 3 or not image_url.startswith("https://"):
        return None
    if max(width, height) < MIN_LONG_EDGE or min(width, height) < MIN_SHORT_EDGE:
        return None

    desc_m = _OG_DESC_RE.search(page_html)
    description = _strip_html(desc_m.group(1))[:450] if desc_m else ""
    year_m = _YEAR_RE.search(image_url) or _YEAR_RE.search(description)
    year = year_m.group(1) if year_m else "Unknown"

    slug_tail = item_path.rstrip("/").split("/")[-1]
    source_url = urljoin(USGS_BASE_URL, item_path)
    institution = INSTITUTION_NAMES["usgs_earth"]
    attribution = f"U.S. Geological Survey (USGS) EROS, {title}, {year}. Landsat Image of the Week, Public Domain."

    return RawWork(
        id=slugify_id("usgs-iotw", slug_tail),
        title=title[:200],
        artist="USGS EROS / Landsat",
        year=year,
        medium="Satellite Earth Imagery (Landsat)",
        object_type="Photograph",
        department="Landsat Image of the Week",
        description=description,
        source_institution=institution,
        institution_slug="usgs_earth",
        license="Public Domain",
        attribution_text=attribution,
        source_url=source_url,
        image_url=image_url,
        thumb_url=image_url,
        width=width,
        height=height,
        subjects=["space_cosmos", "landscapes", "landsat", "satellite imagery", "earth from space"],
        extra={"collection": "image_of_the_week"},
    )


def iter_usgs_earth_bulk(
    client: httpx.Client,
    *,
    rate_per_sec: float = 2.5,
    max_iotw_pages: int = 12,
    aspect_only: str | None = None,
) -> Iterator[RawWork]:
    """Stream Public Domain Landsat satellite Earth art from USGS EROS."""
    throttle = Throttle(rate_per_sec)
    seen_paths: set[str] = set()

    # 1. When specifically requesting widescreen, scan Image of the Week first because
    #    it contains native 16:9 (1920x1080+) Landsat imagery, whereas Earth as Art posters
    #    are mostly vertical 3900x4200 prints.
    if aspect_only == "widescreen":
        for page_idx in range(max_iotw_pages):
            url = USGS_IOTW_URL if page_idx == 0 else f"{USGS_IOTW_URL}?page={page_idx}"
            throttle.wait()
            try:
                resp = request_with_retry(client, url, timeout=20.0)
            except Exception as exc:
                logger.warning("USGS IOTW page %d failed: %s", page_idx, exc)
                break
            if resp is None:
                break
            links = list(dict.fromkeys(_IOTW_ITEM_RE.findall(resp.text)))
            if not links:
                break
            new_links = [lk for lk in links if lk not in seen_paths]
            if not new_links:
                break
            for item_path in new_links:
                seen_paths.add(item_path)
                throttle.wait()
                try:
                    item_resp = request_with_retry(client, urljoin(USGS_BASE_URL, item_path), timeout=20.0)
                except Exception:
                    continue
                if item_resp is None:
                    continue
                raw_imgs = [
                    urljoin(USGS_BASE_URL, m)
                    for m in dict.fromkeys(_CONTENT_IMG_RE.findall(item_resp.text))
                    if not _SKIP_IMG_RE.search(m)
                ]
                for img_url in raw_imgs[:2]:
                    w, h = _probe_image_size(client, img_url, throttle=throttle)
                    if max(w, h) >= MIN_LONG_EDGE and min(w, h) >= MIN_SHORT_EDGE:
                        if classify_aspect(w, h) == "widescreen":
                            work = parse_iotw_item_page(
                                item_resp.text, item_path, image_url=img_url, width=w, height=h
                            )
                            if work is not None:
                                yield work
                                break

    # 2. Earth as Art collections 6 down to 1 (high-res 4K Landsat abstract art)
    for col_num, gallery_url in USGS_EAA_GALLERIES:
        throttle.wait()
        try:
            resp = request_with_retry(client, gallery_url, timeout=25.0)
        except Exception as exc:
            logger.warning("USGS Earth as Art %d failed: %s", col_num, exc)
            continue
        if resp is None:
            continue
        links = list(dict.fromkeys(_EAA_ITEM_RE.findall(resp.text)))
        for item_path in links:
            if item_path in seen_paths:
                continue
            seen_paths.add(item_path)
            throttle.wait()
            try:
                item_resp = request_with_retry(client, urljoin(USGS_BASE_URL, item_path), timeout=20.0)
            except Exception as exc:
                logger.debug("USGS EAA item %s failed: %s", item_path, exc)
                continue
            if item_resp is None:
                continue
            preview_m = _GALLERY_IMG_RE.search(item_resp.text)
            preview_size = (
                _probe_image_size(client, urljoin(USGS_BASE_URL, preview_m.group(1)), throttle=throttle)
                if preview_m
                else None
            )
            work = parse_eaa_item_page(
                item_resp.text,
                item_path,
                collection_num=col_num,
                preview_size=preview_size,
            )
            if work is None:
                continue
            if aspect_only is not None and classify_aspect(work.width, work.height) != aspect_only:
                continue
            yield work


def fetch_usgs_earth(
    *,
    limit: int = 25,
    client: httpx.Client | None = None,
) -> list[RawWork]:
    """Fetch up to ``limit`` Public Domain USGS Earth as Art works."""
    owns = client is None
    http = client or build_http_client()
    out: list[RawWork] = []
    try:
        for work in iter_usgs_earth_bulk(http, max_iotw_pages=2):
            out.append(work)
            if len(out) >= limit:
                break
    finally:
        if owns:
            http.close()
    return out
