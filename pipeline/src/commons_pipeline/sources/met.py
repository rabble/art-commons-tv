"""The Metropolitan Museum of Art Open Access CC0 connector."""

from __future__ import annotations

from typing import Any

import httpx

from commons_pipeline.models import RawWork, slugify_id
from commons_pipeline.sources import build_http_client, get_json, polite_sleep, safe_int

MET_BASE_URL = "https://collectionapi.metmuseum.org/public/collection/v1"
MET_SEARCH_URL = "https://collectionapi.metmuseum.org/public/collection/v1.1/search"


def normalize_met_object(item: dict[str, Any]) -> RawWork | None:
    """Normalize a single Met Museum Collection API object JSON payload."""
    if item.get("isPublicDomain") is not True:
        return None
    object_id = item.get("objectID")
    title = str(item.get("title") or "").strip()
    image_url = str(item.get("primaryImage") or "").strip()
    source_url = str(item.get("objectURL") or f"https://www.metmuseum.org/art/collection/search/{object_id}").strip()
    if not object_id or not title or not image_url.startswith("https://") or not source_url.startswith("https://"):
        return None

    thumb_url = str(item.get("primaryImageSmall") or image_url).strip()
    if not thumb_url.startswith("https://"):
        thumb_url = image_url

    artist = str(item.get("artistDisplayName") or "Unknown").strip() or "Unknown"
    year = str(item.get("objectDate") or "Unknown").strip() or "Unknown"
    credit = str(item.get("creditLine") or "").strip()
    attribution = f"{artist}, {title}, {year}. The Metropolitan Museum of Art"
    if credit:
        attribution += f", {credit}"
    attribution += ", CC0."

    location_parts = [
        str(item.get(field) or "").strip()
        for field in ("city", "state", "region", "country")
    ]
    clean_parts = [p for p in location_parts if p]
    raw_location = ", ".join(clean_parts) if clean_parts else None

    subjects: list[str] = []
    for tag in item.get("tags") or []:
        if isinstance(tag, dict) and tag.get("term"):
            subjects.append(str(tag["term"]).strip())

    return RawWork(
        id=slugify_id("met", str(object_id)),
        title=title,
        artist=artist,
        year=year,
        medium=str(item.get("medium") or "").strip(),
        object_type=str(item.get("classification") or item.get("objectName") or "").strip(),
        department=str(item.get("department") or "").strip(),
        culture=str(item.get("culture") or "").strip(),
        source_institution="The Metropolitan Museum of Art",
        institution_slug="met",
        license="CC0 1.0",
        attribution_text=attribution,
        source_url=source_url,
        image_url=image_url,
        thumb_url=thumb_url,
        width=safe_int(item.get("width")),
        height=safe_int(item.get("height")),
        raw_location=raw_location,
        subjects=subjects,
        is_highlight=bool(item.get("isHighlight", False)),
    )


def fetch_met(
    *,
    query: str = "landscape",
    limit: int = 25,
    rate_limit_delay: float = 0.05,
    client: httpx.Client | None = None,
) -> list[RawWork]:
    """Search and fetch CC0 objects from The Met Collection API."""
    owns_client = client is None
    http = client or build_http_client()
    works: list[RawWork] = []
    try:
        search_payload = get_json(
            http,
            MET_SEARCH_URL,
            params={
                "isPublicDomain": "true",
                "hasImages": "true",
                "q": query.strip() or "landscape",
                "limit": max(limit * 3, 25),
            },
        )
        object_ids = list(search_payload.get("objectIDs") or [])
        for idx, object_id in enumerate(object_ids):
            if len(works) >= limit:
                break
            if idx > 0:
                polite_sleep(rate_limit_delay)
            try:
                obj_payload = get_json(http, f"{MET_BASE_URL}/objects/{object_id}")
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code == 404:
                    continue
                raise
            normalized = normalize_met_object(obj_payload)
            if normalized is not None:
                works.append(normalized)
    finally:
        if owns_client:
            http.close()
    return works
