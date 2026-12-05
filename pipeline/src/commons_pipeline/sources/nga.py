"""National Gallery of Art Open Data + IIIF connector."""

from __future__ import annotations

from typing import Any

import httpx

from commons_pipeline.models import RawWork, slugify_id
from commons_pipeline.sources import build_http_client, get_json, safe_int

NGA_SEARCH_URL = "https://www.nga.gov/api/v1/collection/search"
NGA_IIIF_BASE = "https://api.nga.gov/iiif"


def _is_open_access(item: dict[str, Any]) -> bool:
    openaccess = item.get("openaccess")
    if isinstance(openaccess, bool):
        return openaccess
    if isinstance(openaccess, (int, float)):
        return int(openaccess) == 1
    if isinstance(openaccess, str):
        norm = openaccess.strip().lower()
        if norm in {"1", "true", "yes"}:
            return True
        if norm in {"0", "false", "no"}:
            return False
    license_str = str(item.get("license") or "").strip().lower()
    return license_str in {"cc0", "cc0 1.0", "public domain"}


def normalize_nga_record(item: dict[str, Any]) -> RawWork | None:
    """Normalize an NGA Open Data / API object record into a RawWork."""
    if not _is_open_access(item):
        return None

    object_id = item.get("objectid") or item.get("id")
    uuid = str(item.get("uuid") or "").strip()
    title = str(item.get("title") or "").strip()
    if not object_id or not uuid or not title:
        return None

    image_url = str(item.get("iiifurl") or f"{NGA_IIIF_BASE}/{uuid}/full/!1920,1920/0/default.jpg").strip()
    if image_url.endswith(f"/{uuid}"):
        image_url = f"{image_url}/full/!1920,1920/0/default.jpg"
    thumb_url = str(item.get("iiifthumburl") or f"{NGA_IIIF_BASE}/{uuid}/full/!480,480/0/default.jpg").strip()
    if thumb_url.endswith(f"/{uuid}"):
        thumb_url = f"{thumb_url}/full/!480,480/0/default.jpg"

    source_url = str(
        item.get("source_url") or f"https://www.nga.gov/collection/art-object-page.{object_id}.html"
    ).strip()

    artist = str(item.get("attribution") or item.get("artist") or "Unknown").strip() or "Unknown"
    year = str(item.get("displaydate") or item.get("year") or "Unknown").strip() or "Unknown"
    credit = str(item.get("creditline") or "").strip()
    attribution = f"{artist}, {title}, {year}. National Gallery of Art, Washington"
    if credit:
        attribution += f", {credit}"
    attribution += ", CC0."

    raw_loc = item.get("depicted_location") or item.get("place") or None
    subjects = [str(s).strip() for s in (item.get("subjects") or []) if s]
    if item.get("classification"):
        subjects.append(str(item["classification"]).strip())

    return RawWork(
        id=slugify_id("nga", str(object_id)),
        title=title,
        artist=artist,
        year=year,
        medium=str(item.get("medium") or "").strip(),
        object_type=str(item.get("classification") or "").strip(),
        source_institution="National Gallery of Art",
        institution_slug="nga",
        license="CC0 1.0",
        attribution_text=attribution,
        source_url=source_url,
        image_url=image_url,
        thumb_url=thumb_url,
        width=safe_int(item.get("width")),
        height=safe_int(item.get("height")),
        raw_location=str(raw_loc).strip() if isinstance(raw_loc, str) and raw_loc.strip() else None,
        subjects=subjects,
    )


def fetch_nga(
    *,
    query: str = "landscape",
    limit: int = 25,
    client: httpx.Client | None = None,
) -> list[RawWork]:
    """Fetch open-access CC0 artworks from the National Gallery of Art."""
    owns_client = client is None
    http = client or build_http_client()
    try:
        payload = get_json(
            http,
            NGA_SEARCH_URL,
            params={"q": query.strip() or "landscape", "openaccess": 1, "limit": limit},
        )
    finally:
        if owns_client:
            http.close()

    rows = payload.get("records") or payload.get("data") or payload.get("results") or []
    works: list[RawWork] = []
    for item in rows[:limit]:
        if isinstance(item, dict):
            normalized = normalize_nga_record(item)
            if normalized is not None:
                works.append(normalized)
    return works
