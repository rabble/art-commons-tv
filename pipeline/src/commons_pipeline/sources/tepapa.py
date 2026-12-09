"""Museum of New Zealand Te Papa Tongarewa Collections API connector.

Uses Te Papa's official Collections API (https://data.tepapa.govt.nz/collection/object)
with the ``x-api-key`` header (``TEPAPA_API_KEY``). Targets New Zealand, Māori,
Pacific, botanical, landscape, and fine-art paintings, prints, watercolours, and
historic photographs with ``allowsDownload == True`` and an explicitly allowed open
or non-commercial license (strictly excluding ``All Rights Reserved`` and ``-ND``).
"""

from __future__ import annotations

import logging
import os
import re
from collections.abc import Iterator
from typing import Any

import httpx

from commons_pipeline.curate import normalize_license
from commons_pipeline.models import INSTITUTION_NAMES, RawWork, slugify_id
from commons_pipeline.sources import build_http_client, safe_int
from commons_pipeline.sources.bulk import (
    MIN_LONG_EDGE,
    MIN_SHORT_EDGE,
    Throttle,
    get_json_with_retry,
)

logger = logging.getLogger(__name__)

TEPAPA_OBJECT_URL = "https://data.tepapa.govt.nz/collection/object"

_TEPAPA_QUERIES: tuple[str, ...] = (
    'collection:Art AND "No Known Copyright Restrictions" AND (landscape OR painting OR watercolour)',
    'collection:Art AND "No Known Copyright Restrictions" AND (sea OR harbour OR coast OR mountain OR lake)',
    'collection:Art AND "No Known Copyright Restrictions" AND (botanical OR bird OR forest OR maori OR pacific)',
    'collection:Art AND "No Known Copyright Restrictions"',
    'collection:Photography AND "No Known Copyright Restrictions" AND (landscape OR mountain OR fjord OR lake OR coast)',
    'collection:Art AND ("CC BY 4.0" OR "CC BY-NC 4.0")',
)

_ALLOWED_COLLECTIONS = {"art", "photography", "pacific cultures", "taonga māori", "taonga maori"}
_ALLOWED_MEDIUM_RE = re.compile(
    r"\b(painting|watercolour|watercolor|oil|print|lithograph|etching|engraving|"
    r"drawing|gouache|tempera|pastel|photograph|albumen|gelatin|silver|chromolithograph|"
    r"woodcut|woodblock|ink|canvas|paper|board)\b",
    re.IGNORECASE,
)


def _resolve_api_key(api_key: str | None = None) -> str:
    return (api_key or os.environ.get("TEPAPA_API_KEY", "")).strip()


def _pick_open_representation(record: dict[str, Any]) -> tuple[str, str, int, int, str] | None:
    reps = record.get("hasRepresentation") or []
    best: tuple[int, str, str, int, int, str] | None = None

    for rep in reps:
        if not isinstance(rep, dict):
            continue
        if str(rep.get("type") or "") != "ImageObject":
            continue
        rights = rep.get("rights") or {}
        if rights.get("allowsDownload") is not True:
            continue
        canonical_license = normalize_license(str(rights.get("title") or ""))
        if canonical_license is None:
            continue

        w = safe_int(rep.get("width"))
        h = safe_int(rep.get("height"))
        if max(w, h) < MIN_LONG_EDGE or min(w, h) < MIN_SHORT_EDGE:
            continue

        content_url = str(rep.get("contentUrl") or "").strip()
        preview_url = str(rep.get("previewUrl") or rep.get("thumbnailUrl") or content_url).strip()
        if not content_url.startswith("https://"):
            continue
        if not preview_url.startswith("https://"):
            preview_url = content_url

        area = w * h
        if best is None or area > best[0]:
            best = (area, content_url, preview_url, w, h, canonical_license)

    if best is None:
        return None
    return best[1], best[2], best[3], best[4], best[5]


def _extract_production_metadata(record: dict[str, Any]) -> tuple[str, str, str]:
    artist = "Unknown"
    year = "Unknown"
    place = ""

    for prod in record.get("production") or []:
        if not isinstance(prod, dict):
            continue
        contrib = prod.get("contributor")
        if artist == "Unknown" and isinstance(contrib, dict):
            name = str(contrib.get("title") or "").strip()
            if name and name.lower() not in {"unknown", "anonymous", "unidentified"}:
                artist = name
        if year == "Unknown":
            raw_date = str(prod.get("verbatimCreatedDate") or prod.get("createdDate") or "").strip()
            if raw_date:
                year = raw_date
        if not place:
            spatial = prod.get("spatial")
            if isinstance(spatial, dict):
                place = str(spatial.get("title") or spatial.get("prefLabel") or "").strip()
            elif isinstance(spatial, list) and spatial and isinstance(spatial[0], dict):
                place = str(spatial[0].get("title") or spatial[0].get("prefLabel") or "").strip()

    return artist, year, place


def _extract_medium(record: dict[str, Any], collection_label: str) -> str:
    materials = [
        str(m.get("title") or m.get("prefLabel") or "").strip()
        for m in (record.get("isMadeOf") or [])
        if isinstance(m, dict)
    ]
    materials = [m for m in materials if m]
    if materials:
        return ", ".join(materials[:4])
    return "Photograph" if collection_label.lower() == "photography" else "Painting"


def normalize_tepapa_record(record: dict[str, Any]) -> RawWork | None:
    """Normalize a single Te Papa Collections object record into a RawWork."""
    obj_id = record.get("id")
    title = str(record.get("title") or "").strip()
    if not obj_id or not title or len(title) < 2:
        return None

    collection_label = str(record.get("collectionLabel") or "").strip()
    if collection_label and collection_label.lower() not in _ALLOWED_COLLECTIONS:
        return None

    picked = _pick_open_representation(record)
    if picked is None:
        return None
    image_url, thumb_url, width, height, canonical_license = picked

    medium = _extract_medium(record, collection_label)
    obj_type = "Photograph" if collection_label.lower() == "photography" else "Painting"
    if not (_ALLOWED_MEDIUM_RE.search(medium) or collection_label.lower() in {"art", "photography"}):
        return None

    artist, year, place = _extract_production_metadata(record)
    source_url = f"https://collections.tepapa.govt.nz/object/{obj_id}"
    institution = INSTITUTION_NAMES["tepapa_nz"]
    attribution = f"{artist}, {title}, {year}. {institution} ({canonical_license})."

    subjects = [
        s.lower()
        for s in (collection_label, "new zealand", "oceania", place)
        if s
    ]

    return RawWork(
        id=slugify_id("tepapa", str(obj_id)),
        title=title[:200],
        artist=artist[:120],
        year=year[:60],
        medium=medium[:160],
        object_type=obj_type[:80],
        department=collection_label[:80],
        culture="New Zealand / Oceania",
        source_institution=institution,
        institution_slug="tepapa_nz",
        license=canonical_license,
        attribution_text=attribution,
        source_url=source_url,
        image_url=image_url,
        thumb_url=thumb_url,
        width=width,
        height=height,
        raw_location=place or "New Zealand",
        subjects=subjects[:8],
    )


def iter_tepapa_bulk(
    client: httpx.Client,
    *,
    api_key: str | None = None,
    page_size: int = 50,
    max_pages_per_query: int = 8,
    rate_per_sec: float = 4.0,
) -> Iterator[RawWork]:
    """Stream high-resolution open-access artworks from Te Papa Tongarewa."""
    key = _resolve_api_key(api_key)
    if not key:
        logger.warning("TEPAPA_API_KEY is not set; skipping tepapa_nz harvest.")
        return

    throttle = Throttle(rate_per_sec)
    headers = {"x-api-key": key}
    seen: set[int] = set()

    for query in _TEPAPA_QUERIES:
        for page in range(max_pages_per_query):
            params = {
                "q": query,
                "size": page_size,
                "from": page * page_size,
            }
            throttle.wait()
            payload = get_json_with_retry(
                client,
                TEPAPA_OBJECT_URL,
                params=params,
                headers=headers,
            )
            if not payload:
                break
            records = payload.get("results") or []
            if not records:
                break
            for rec in records:
                if not isinstance(rec, dict):
                    continue
                obj_id = safe_int(rec.get("id"))
                if not obj_id or obj_id in seen:
                    continue
                seen.add(obj_id)
                work = normalize_tepapa_record(rec)
                if work is not None:
                    yield work

            total = safe_int(((payload.get("_metadata") or {}).get("resultset") or {}).get("count"))
            if len(records) < page_size or (total and (page + 1) * page_size >= total):
                break


def fetch_tepapa(
    *,
    query: str = "landscape",
    limit: int = 25,
    api_key: str | None = None,
    client: httpx.Client | None = None,
) -> list[RawWork]:
    """Fetch up to ``limit`` high-res open-access artworks from Te Papa Tongarewa."""
    key = _resolve_api_key(api_key)
    if not key:
        logger.warning("TEPAPA_API_KEY is not set; returning empty list for tepapa_nz.")
        return []

    owns = client is None
    http = client or build_http_client()
    out: list[RawWork] = []
    try:
        payload = get_json_with_retry(
            http,
            TEPAPA_OBJECT_URL,
            params={
                "q": f'collection:Art AND "No Known Copyright Restrictions" AND ({query})',
                "size": max(limit * 3, 50),
                "from": 0,
            },
            headers={"x-api-key": key},
        )
        for rec in (payload or {}).get("results") or []:
            if not isinstance(rec, dict):
                continue
            work = normalize_tepapa_record(rec)
            if work is not None:
                out.append(work)
                if len(out) >= limit:
                    break
    finally:
        if owns:
            http.close()
    return out
