"""Harvard Art Museums API connector.

Uses the Harvard Art Museums REST API (https://api.harvardartmuseums.org/object)
with ``HARVARD_ART_API_KEY``. Targets unrestricted public-domain / open-access
paintings, prints, drawings, and photographs (``imagepermissionlevel == 0`` and
no third-party artwork copyright), with strong East Asian, Islamic/Persian,
South Asian, European, and American holdings.
"""

from __future__ import annotations

import logging
import os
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

HARVARD_OBJECT_URL = "https://api.harvardartmuseums.org/object"

_HARVARD_QUERIES: tuple[dict[str, Any], ...] = (
    {"classification": "Paintings", "q": "landscape"},
    {"classification": "Paintings", "culture": "Japanese"},
    {"classification": "Paintings", "culture": "Chinese"},
    {"classification": "Paintings", "culture": "Persian"},
    {"classification": "Paintings", "culture": "Indian"},
    {"classification": "Paintings", "culture": "Islamic"},
    {"classification": "Paintings", "q": "sea OR harbor OR mountain OR river"},
    {"classification": "Paintings"},
    {"classification": "Prints", "culture": "Japanese"},
    {"classification": "Drawings", "q": "landscape"},
    {"classification": "Photographs", "q": "landscape OR mountain OR sea"},
)

_ALLOWED_CLASSIFICATIONS_RE = re.compile(
    r"\b(paintings?|prints?|drawings?|photographs?|watercolors?|watercolours?|scrolls?|screens?|miniatures?)\b",
    re.IGNORECASE,
)


def _resolve_api_key(api_key: str | None = None) -> str:
    return (api_key or os.environ.get("HARVARD_ART_API_KEY", "")).strip()


def _pick_best_image(record: dict[str, Any]) -> tuple[str, str, int, int] | None:
    images = record.get("images") or []
    best: tuple[int, str, str, int, int] | None = None

    for img in images:
        if not isinstance(img, dict):
            continue
        w = safe_int(img.get("width"))
        h = safe_int(img.get("height"))
        if max(w, h) < MIN_LONG_EDGE or min(w, h) < MIN_SHORT_EDGE:
            continue
        iiif_base = str(img.get("iiifbaseuri") or "").strip().rstrip("/")
        base_url = str(img.get("baseimageurl") or "").strip()
        if iiif_base.startswith("https://"):
            full_url = f"{iiif_base}/full/full/0/default.jpg"
            thumb_url = f"{iiif_base}/full/!600,600/0/default.jpg"
        elif base_url.startswith("https://"):
            full_url = base_url
            thumb_url = base_url
        else:
            continue
        area = w * h
        if best is None or area > best[0]:
            best = (area, full_url, thumb_url, w, h)

    if best is None:
        return None
    return best[1], best[2], best[3], best[4]


def _extract_artist(record: dict[str, Any]) -> str:
    people = record.get("people") or []
    for person in people:
        if not isinstance(person, dict):
            continue
        name = str(person.get("displayname") or person.get("name") or "").strip()
        if name and name.lower() not in {"unknown", "unidentified", "unidentified artist", "anonymous"}:
            return name
    return "Unknown"


def normalize_harvard_record(record: dict[str, Any]) -> RawWork | None:
    """Normalize a single Harvard Art Museums object record into a RawWork."""
    obj_id = record.get("id")
    if not obj_id:
        return None

    # Only allow unrestricted image permission tier (0) and works without third-party copyright.
    if safe_int(record.get("imagepermissionlevel"), default=1) != 0:
        return None
    raw_copyright = str(record.get("copyright") or "").strip()
    if raw_copyright:
        return None

    title = str(record.get("title") or "").strip()
    if not title or len(title) < 2:
        return None

    classification = str(record.get("classification") or "").strip() or "Painting"
    if not _ALLOWED_CLASSIFICATIONS_RE.search(classification):
        return None

    picked = _pick_best_image(record)
    if picked is None:
        return None
    image_url, thumb_url, width, height = picked

    artist = _extract_artist(record)
    year = str(record.get("dated") or "").strip() or "Unknown"
    medium = str(record.get("medium") or record.get("technique") or classification).strip()
    culture = str(record.get("culture") or "").strip()
    division = str(record.get("division") or "").strip()
    department = str(record.get("department") or "").strip()
    description = str(record.get("description") or "").strip()

    source_url = str(record.get("url") or "").strip()
    if not source_url.startswith("https://"):
        source_url = f"https://www.harvardartmuseums.org/collections/object/{obj_id}"

    institution = INSTITUTION_NAMES["harvard_art"]
    attribution = f"{artist}, {title}, {year}. {institution} (Open Non-Commercial)."

    subjects = [
        s.lower()
        for s in (
            classification,
            culture,
            str(record.get("century") or "").strip(),
            str(record.get("period") or "").strip(),
        )
        if s
    ]

    return RawWork(
        id=slugify_id("harvard", str(obj_id)),
        title=title[:200],
        artist=artist[:120],
        year=year[:60],
        medium=medium[:160],
        object_type=classification[:80],
        department=(department or division)[:120],
        culture=culture[:80],
        description=description[:400],
        source_institution=institution,
        institution_slug="harvard_art",
        license="Open Non-Commercial",
        attribution_text=attribution,
        source_url=source_url,
        image_url=image_url,
        thumb_url=thumb_url,
        width=width,
        height=height,
        raw_location=culture or None,
        subjects=subjects[:8],
    )


def iter_harvard_bulk(
    client: httpx.Client,
    *,
    api_key: str | None = None,
    page_size: int = 100,
    max_pages_per_query: int = 8,
    rate_per_sec: float = 3.0,
) -> Iterator[RawWork]:
    """Stream high-resolution artworks from the Harvard Art Museums API."""
    key = _resolve_api_key(api_key)
    if not key:
        logger.warning("HARVARD_ART_API_KEY is not set; skipping harvard_art harvest.")
        return

    throttle = Throttle(rate_per_sec)
    seen: set[int] = set()

    for q_params in _HARVARD_QUERIES:
        for page in range(1, max_pages_per_query + 1):
            params: dict[str, Any] = {
                "apikey": key,
                "hasimage": 1,
                "size": page_size,
                "page": page,
                "sort": "rank",
                "sortorder": "desc",
                **q_params,
            }
            throttle.wait()
            payload = get_json_with_retry(client, HARVARD_OBJECT_URL, params=params)
            if not payload:
                break
            records = payload.get("records") or []
            if not records:
                break
            for rec in records:
                if not isinstance(rec, dict):
                    continue
                obj_id = safe_int(rec.get("id"))
                if not obj_id or obj_id in seen:
                    continue
                seen.add(obj_id)
                work = normalize_harvard_record(rec)
                if work is not None:
                    yield work

            total_pages = safe_int((payload.get("info") or {}).get("pages"))
            if len(records) < page_size or (total_pages and page >= total_pages):
                break


def fetch_harvard(
    *,
    query: str = "landscape",
    limit: int = 25,
    api_key: str | None = None,
    client: httpx.Client | None = None,
) -> list[RawWork]:
    """Fetch up to ``limit`` high-res artworks from Harvard Art Museums."""
    key = _resolve_api_key(api_key)
    if not key:
        logger.warning("HARVARD_ART_API_KEY is not set; returning empty list for harvard_art.")
        return []

    owns = client is None
    http = client or build_http_client()
    out: list[RawWork] = []
    try:
        payload = get_json_with_retry(
            http,
            HARVARD_OBJECT_URL,
            params={
                "apikey": key,
                "classification": "Paintings",
                "hasimage": 1,
                "q": query,
                "size": max(limit * 3, 50),
                "sort": "rank",
                "sortorder": "desc",
            },
        )
        for rec in (payload or {}).get("records") or []:
            if not isinstance(rec, dict):
                continue
            work = normalize_harvard_record(rec)
            if work is not None:
                out.append(work)
                if len(out) >= limit:
                    break
    finally:
        if owns:
            http.close()
    return out
