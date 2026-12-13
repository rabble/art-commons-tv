"""WordPress Photo Directory connector (zero API key, CC0 1.0).

Queries the official human-moderated WordPress Photo Directory REST API
(``https://wordpress.org/photos/wp-json/wp/v2/photos``), which explicitly rejects
AI-generated images and publishes all photography under CC0 1.0 Public Domain
dedication with full photographer attribution and source links.
"""

from __future__ import annotations

import html
import logging
import re
from collections.abc import Iterator
from typing import Any

import httpx

from commons_pipeline.curate import classify_aspect
from commons_pipeline.models import INSTITUTION_NAMES, RawWork, slugify_id
from commons_pipeline.sources import build_http_client, safe_int
from commons_pipeline.sources.bulk import (
    MIN_LONG_EDGE,
    MIN_SHORT_EDGE,
    Throttle,
    request_with_retry,
)

logger = logging.getLogger(__name__)

WP_PHOTOS_API_URL = "https://wordpress.org/photos/wp-json/wp/v2/photos"

# WordPress Photo Directory taxonomy IDs (live-verified):
# photo-orientations: 23 = landscape, 24 = portrait, 25 = square
WP_ORIENTATION_LANDSCAPE = 23

# Curated scenic/artistic categories (excluding food-drink, technology, objects, athletics):
# 8=Nature, 3=Architecture, 2=Animals, 4=Arts & Culture, 9=Patterns, 224=Interiors
WP_CURATED_CATEGORIES: tuple[tuple[int, str], ...] = (
    (8, "nature"),
    (3, "architecture"),
    (2, "wildlife"),
    (4, "arts & culture"),
    (9, "patterns"),
    (224, "interiors"),
)

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")
_SKIP_WP_RE = re.compile(
    r"\b("
    r"screenshot|screen\s+shot|laptop|keyboard|smartphone|iphone|monitor|"
    r"receipt|invoice|barcode|qr\s+code|signage|traffic\s+sign|stop\s+sign|"
    r"parking\s+lot|dumpster|trash\s+can|garbage|toilet|bathroom|"
    r"selfie|mugshot|id\s+card|business\s+card|spreadsheet|whiteboard|"
    r"toast|sandwich|burger|pizza|plate\s+of\s+food|coffee\s+mug"
    r")\b",
    re.IGNORECASE,
)


def _clean_text(raw: str | None) -> str:
    if not raw:
        return ""
    return _WS_RE.sub(" ", html.unescape(_HTML_TAG_RE.sub(" ", str(raw)))).strip()


def _parse_year(date_str: str | None) -> str:
    if not date_str:
        return "Unknown"
    m = re.match(r"^(\d{4})", str(date_str).strip())
    return m.group(1) if m else "Unknown"


def parse_wp_photo(
    item: dict[str, Any],
    *,
    category_label: str = "",
    aspect_only: str | None = None,
) -> RawWork | None:
    """Convert one WordPress Photo Directory REST item (with ``_embed=1``) to a RawWork."""
    photo_id = item.get("id")
    slug = str(item.get("slug") or photo_id or "").strip()
    source_url = str(item.get("link") or "").strip()
    if not slug or not source_url.startswith("https://"):
        return None

    embedded = item.get("_embedded") or {}
    media_list = embedded.get("wp:featuredmedia") or []
    if not media_list or not isinstance(media_list[0], dict):
        return None
    media = media_list[0]

    image_url = str(media.get("source_url") or "").strip()
    if not image_url.startswith("https://"):
        return None

    details = media.get("media_details") or {}
    width = safe_int(details.get("width"))
    height = safe_int(details.get("height"))
    if max(width, height) < MIN_LONG_EDGE or min(width, height) < MIN_SHORT_EDGE:
        return None
    if aspect_only is not None and classify_aspect(width, height) != aspect_only:
        return None

    sizes = details.get("sizes") or {}
    thumb_url = ""
    for size_key in ("medium_large", "large", "medium"):
        candidate = (sizes.get(size_key) or {}).get("source_url")
        if isinstance(candidate, str) and candidate.startswith("https://"):
            thumb_url = candidate
            break
    if not thumb_url:
        thumb_url = image_url

    title_raw = (item.get("title") or {}).get("rendered") if isinstance(item.get("title"), dict) else item.get("title")
    alt_raw = media.get("alt_text") or ""
    title = _clean_text(title_raw) or _clean_text(alt_raw)
    # Trim trailing ellipsis on WordPress auto-truncated titles cleanly
    title = title.rstrip("…").strip()
    if not title or len(title) < 3:
        return None
    if _SKIP_WP_RE.search(title):
        return None

    author_list = embedded.get("author") or []
    artist = "WordPress Photo Contributor"
    if author_list and isinstance(author_list[0], dict):
        name = _clean_text(author_list[0].get("name"))
        if name:
            artist = name[:120]

    year = _parse_year(item.get("date_gmt") or item.get("date"))
    subjects = ["photography", "wordpress photo"]
    if category_label:
        subjects.append(category_label)

    for term_group in embedded.get("wp:term") or []:
        if not isinstance(term_group, list):
            continue
        for term in term_group:
            if not isinstance(term, dict):
                continue
            tax = str(term.get("taxonomy") or "")
            name = _clean_text(term.get("name"))
            if tax in ("photo-categories", "photo-tags") and name and len(name) <= 40:
                if name.lower() not in {s.lower() for s in subjects}:
                    subjects.append(name)

    institution = INSTITUTION_NAMES["wp_photos"]
    attribution = f"{artist}, {title[:140]}, {year}. {institution}, CC0 1.0."

    return RawWork(
        id=slugify_id("wp", slug),
        title=title[:200],
        artist=artist,
        year=year,
        medium="Digital Photography",
        object_type="Photograph",
        description=_clean_text(alt_raw)[:400],
        source_institution=institution,
        institution_slug="wp_photos",
        license="CC0 1.0",
        attribution_text=attribution,
        source_url=source_url,
        image_url=image_url,
        thumb_url=thumb_url,
        width=width,
        height=height,
        subjects=subjects[:10],
        extra={"wp_id": photo_id, "wp_slug": slug},
    )


def iter_wp_photos_bulk(
    client: httpx.Client,
    *,
    categories: tuple[tuple[int, str], ...] = WP_CURATED_CATEGORIES,
    per_page: int = 50,
    max_pages_per_category: int = 6,
    rate_per_sec: float = 2.0,
    aspect_only: str | None = None,
) -> Iterator[RawWork]:
    """Stream CC0 1.0 contemporary photographs from the WordPress Photo Directory."""
    throttle = Throttle(rate_per_sec)
    seen_ids: set[str] = set()

    # Round-robin page 1 across categories first for topic diversity, then deeper pages.
    for page in range(1, max_pages_per_category + 1):
        any_results = False
        for cat_id, cat_label in categories:
            params: dict[str, str] = {
                "per_page": str(per_page),
                "page": str(page),
                "_embed": "1",
                "photo-categories": str(cat_id),
            }
            if aspect_only == "widescreen":
                params["photo-orientations"] = str(WP_ORIENTATION_LANDSCAPE)
            throttle.wait()
            try:
                resp = request_with_retry(client, WP_PHOTOS_API_URL, params=params, timeout=25.0)
            except httpx.HTTPStatusError as exc:
                if exc.response is not None and exc.response.status_code == 400:
                    continue
                logger.warning("WordPress Photos cat=%s page=%d failed: %s", cat_label, page, exc)
                continue
            except Exception as exc:
                logger.warning("WordPress Photos cat=%s page=%d failed: %s", cat_label, page, exc)
                continue
            if resp is None:
                continue
            try:
                items = resp.json()
            except ValueError:
                continue
            if not isinstance(items, list) or not items:
                continue
            any_results = True
            for item in items:
                if not isinstance(item, dict):
                    continue
                key = str(item.get("slug") or item.get("id") or "")
                if not key or key in seen_ids:
                    continue
                seen_ids.add(key)
                work = parse_wp_photo(item, category_label=cat_label, aspect_only=aspect_only)
                if work is not None:
                    yield work
        if not any_results:
            break


def fetch_wp_photos(
    *,
    limit: int = 25,
    client: httpx.Client | None = None,
) -> list[RawWork]:
    """Fetch up to ``limit`` CC0 1.0 photographs from the WordPress Photo Directory."""
    owns = client is None
    http = client or build_http_client()
    out: list[RawWork] = []
    try:
        for work in iter_wp_photos_bulk(http, max_pages_per_category=2):
            out.append(work)
            if len(out) >= limit:
                break
    finally:
        if owns:
            http.close()
    return out
