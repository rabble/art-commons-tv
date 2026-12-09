"""Victoria and Albert Museum (V&A, London) open-access IIIF connector.

Uses V&A's zero-key REST API (https://api.vam.ac.uk/v2/objects/search) and IIIF
image service (https://framemark.vam.ac.uk/collections/<id>/), targeting paintings,
watercolours, prints, South Asian miniatures, Persian/Islamic works, East Asian
scrolls/screens, and global artworks under V&A Non-Commercial Open Access terms
with full attribution and direct links back to https://collections.vam.ac.uk/item/<id>/.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Iterator
from typing import Any

import httpx

from commons_pipeline.models import INSTITUTION_NAMES, RawWork, slugify_id
from commons_pipeline.sources import build_http_client, safe_int
from commons_pipeline.sources.bulk import (
    MIN_LONG_EDGE,
    MIN_SHORT_EDGE,
    Throttle,
    get_json_with_retry,
)

logger = logging.getLogger(__name__)

VAM_SEARCH_URL = "https://api.vam.ac.uk/v2/objects/search"

# Curated V&A queries prioritizing global/non-Western & scenic 2D art with high-res IIIF scans.
_VAM_QUERIES: tuple[dict[str, Any], ...] = (
    {"id_category": "THES48917", "q": "landscape"},
    {"id_category": "THES48917", "q": "India"},
    {"id_category": "THES48917", "q": "Iran OR Persia"},
    {"id_category": "THES48917", "q": "Japan"},
    {"id_category": "THES48917", "q": "China"},
    {"id_category": "THES48917", "q": "sea OR harbour OR coast"},
    {"id_category": "THES48917", "q": "mountain OR river OR valley"},
    {"id_category": "THES48917", "q": "Africa OR Egypt OR Morocco"},
    {"id_category": "THES48917", "q": "Mexico OR Brazil OR South America"},
    {"id_category": "THES48917"},
)

_ALLOWED_TYPES_RE = re.compile(
    r"\b(painting|watercolour|watercolor|oil|print|woodblock|lithograph|etching|"
    r"drawing|gouache|tempera|miniature|scroll|screen|pastel|photograph|albumen)\b",
    re.IGNORECASE,
)


def _fetch_iiif_dimensions(
    client: httpx.Client,
    iiif_base: str,
    *,
    throttle: Throttle,
) -> tuple[int, int]:
    throttle.wait()
    info = get_json_with_retry(client, f"{iiif_base}/info.json", timeout=15.0)
    if not info:
        return 0, 0
    return safe_int(info.get("width")), safe_int(info.get("height"))


def _record_to_raw_work(
    record: dict[str, Any],
    *,
    width: int,
    height: int,
) -> RawWork | None:
    system_num = str(record.get("systemNumber") or "").strip()
    if not system_num:
        return None
    title = str(record.get("_primaryTitle") or "").strip()
    if not title or len(title) < 2:
        return None
    obj_type = str(record.get("objectType") or "").strip() or "Painting"
    if not _ALLOWED_TYPES_RE.search(obj_type):
        return None

    images = record.get("_images") or {}
    if str(images.get("imageResolution") or "").lower() != "high":
        return None
    iiif_base = str(images.get("_iiif_image_base_url") or "").strip().rstrip("/")
    if not iiif_base.startswith("https://"):
        return None

    if max(width, height) < MIN_LONG_EDGE or min(width, height) < MIN_SHORT_EDGE:
        return None

    maker_obj = record.get("_primaryMaker") or {}
    artist = str(maker_obj.get("name") or "").strip() if isinstance(maker_obj, dict) else ""
    if not artist or artist.lower() in ("unknown", "anonymous"):
        artist = "Unknown"
    year = str(record.get("_primaryDate") or "").strip() or "Unknown"
    place = str(record.get("_primaryPlace") or "").strip()

    image_url = f"{iiif_base}/full/full/0/default.jpg"
    thumb_url = f"{iiif_base}/full/!600,600/0/default.jpg"
    source_url = f"https://collections.vam.ac.uk/item/{system_num}/"
    institution = INSTITUTION_NAMES["vam_london"]
    attribution = (
        f"{artist}, {title}, {year}. {institution} "
        "(Non-Commercial Open Access)."
    )

    subjects = [s for s in (obj_type.lower(), place.lower() if place else "") if s]

    return RawWork(
        id=slugify_id("vam", system_num),
        title=title[:200],
        artist=artist[:120],
        year=year[:60],
        medium=obj_type[:120],
        object_type=obj_type[:80],
        culture=place[:80],
        source_institution=institution,
        institution_slug="vam_london",
        license="Open Non-Commercial",
        attribution_text=attribution,
        source_url=source_url,
        image_url=image_url,
        thumb_url=thumb_url,
        width=width,
        height=height,
        raw_location=place or None,
        subjects=subjects[:8],
    )


def iter_vam_bulk(
    client: httpx.Client,
    *,
    page_size: int = 50,
    max_pages_per_query: int = 8,
    rate_per_sec: float = 4.0,
) -> Iterator[RawWork]:
    """Stream high-resolution IIIF artworks from the Victoria and Albert Museum."""
    throttle = Throttle(rate_per_sec)
    seen: set[str] = set()

    for q_params in _VAM_QUERIES:
        for page in range(1, max_pages_per_query + 1):
            params: dict[str, Any] = {
                "images_exist": 1,
                "page": page,
                "page_size": page_size,
                **q_params,
            }
            throttle.wait()
            payload = get_json_with_retry(client, VAM_SEARCH_URL, params=params)
            if not payload:
                break
            records = payload.get("records") or []
            if not records:
                break
            for rec in records:
                if not isinstance(rec, dict):
                    continue
                sys_num = str(rec.get("systemNumber") or "").strip()
                if not sys_num or sys_num in seen:
                    continue
                seen.add(sys_num)

                # Quick pre-checks before hitting IIIF info.json
                title = str(rec.get("_primaryTitle") or "").strip()
                obj_type = str(rec.get("objectType") or "").strip() or "Painting"
                images = rec.get("_images") or {}
                iiif_base = str(images.get("_iiif_image_base_url") or "").strip().rstrip("/")
                if (
                    not title
                    or not _ALLOWED_TYPES_RE.search(obj_type)
                    or str(images.get("imageResolution") or "").lower() != "high"
                    or not iiif_base.startswith("https://")
                ):
                    continue

                w, h = _fetch_iiif_dimensions(client, iiif_base, throttle=throttle)
                work = _record_to_raw_work(rec, width=w, height=h)
                if work is not None:
                    yield work

            pages_total = safe_int((payload.get("info") or {}).get("pages"))
            if len(records) < page_size or (pages_total and page >= pages_total):
                break


def fetch_vam(
    *,
    query: str = "landscape",
    limit: int = 25,
    client: httpx.Client | None = None,
) -> list[RawWork]:
    """Fetch up to `limit` high-res artworks from V&A London."""
    owns = client is None
    http = client or build_http_client()
    throttle = Throttle(4.0)
    out: list[RawWork] = []
    try:
        payload = get_json_with_retry(
            http,
            VAM_SEARCH_URL,
            params={"images_exist": 1, "id_category": "THES48917", "q": query, "page_size": max(limit * 3, 50)},
        )
        for rec in (payload or {}).get("records") or []:
            if not isinstance(rec, dict):
                continue
            iiif_base = str((rec.get("_images") or {}).get("_iiif_image_base_url") or "").strip().rstrip("/")
            if not iiif_base.startswith("https://"):
                continue
            w, h = _fetch_iiif_dimensions(http, iiif_base, throttle=throttle)
            work = _record_to_raw_work(rec, width=w, height=h)
            if work is not None:
                out.append(work)
                if len(out) >= limit:
                    break
    finally:
        if owns:
            http.close()
    return out
