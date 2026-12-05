"""Rijksmuseum Open Data + IIIF connector."""

from __future__ import annotations

from typing import Any

import httpx

from commons_pipeline.models import RawWork, slugify_id
from commons_pipeline.sources import build_http_client, get_json, safe_int

RIJKS_API_URL = "https://www.rijksmuseum.nl/api/en/collection"


def normalize_rijksmuseum_item(item: dict[str, Any]) -> RawWork | None:
    """Normalize a single Rijksmuseum Collection API artObject payload."""
    if item.get("hasImage") is False or item.get("permitDownload") is False:
        return None
    if "copyright" in str(item.get("rights") or "").lower():
        return None

    object_number = str(item.get("objectNumber") or "").strip()
    title = str(item.get("title") or "").strip()
    if not object_number or not title:
        return None

    web_image = item.get("webImage") or {}
    iiif_id = str(item.get("iiifId") or "").strip()
    if iiif_id:
        image_url = f"https://iiif.micr.io/{iiif_id}/full/1920,/0/default.jpg"
        thumb_url = f"https://iiif.micr.io/{iiif_id}/full/480,/0/default.jpg"
    else:
        image_url = str(web_image.get("url") or "").strip()
        thumb_url = image_url

    if not image_url.startswith("https://"):
        return None

    links = item.get("links") or {}
    source_url = str(links.get("web") or f"https://www.rijksmuseum.nl/en/collection/{object_number}").strip()
    artist = str(item.get("principalOrFirstMaker") or "Unknown").strip() or "Unknown"
    dating = item.get("dating") or {}
    year = str(dating.get("presentingDate") or item.get("year") or "Unknown").strip() or "Unknown"

    attribution = f"{artist}, {title}, {year}. Rijksmuseum, Amsterdam, CC0."
    places = [str(p).strip() for p in (item.get("productionPlaces") or []) if p]
    raw_location = ", ".join(places) if places else None

    subjects = [str(s).strip() for s in (item.get("objectTypes") or []) if s]
    return RawWork(
        id=slugify_id("rijks", object_number),
        title=title,
        artist=artist,
        year=year,
        medium=str(item.get("medium") or "Oil on canvas").strip(),
        object_type=str((item.get("objectTypes") or ["Painting"])[0]).strip(),
        source_institution="Rijksmuseum",
        institution_slug="rijksmuseum",
        license="CC0 1.0",
        attribution_text=attribution,
        source_url=source_url,
        image_url=image_url,
        thumb_url=thumb_url,
        width=safe_int(web_image.get("width")),
        height=safe_int(web_image.get("height")),
        raw_location=raw_location,
        subjects=subjects,
    )


def fetch_rijksmuseum(
    *,
    query: str = "landscape",
    limit: int = 25,
    api_key: str = "",
    client: httpx.Client | None = None,
) -> list[RawWork]:
    """Fetch CC0 public-domain artworks from the Rijksmuseum Collection API."""
    params: dict[str, Any] = {
        "q": query.strip() or "landscape",
        "imgonly": "True",
        "ps": limit,
        "format": "json",
    }
    if api_key.strip():
        params["key"] = api_key.strip()

    owns_client = client is None
    http = client or build_http_client()
    try:
        payload = get_json(http, RIJKS_API_URL, params=params)
    finally:
        if owns_client:
            http.close()

    works: list[RawWork] = []
    for item in payload.get("artObjects") or []:
        if isinstance(item, dict):
            normalized = normalize_rijksmuseum_item(item)
            if normalized is not None:
                works.append(normalized)
    return works
