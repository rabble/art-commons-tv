"""Rijksmuseum Open Data + IIIF connector."""

from __future__ import annotations

import os
import re
from typing import Any

import httpx

from commons_pipeline.models import RawWork, slugify_id
from commons_pipeline.sources import build_http_client, get_json, safe_int

RIJKS_API_URL = "https://www.rijksmuseum.nl/api/en/collection"

_RIJKS_ALLOWED_RIGHTS_RE = re.compile(
    r"(cc0|public\s+domain|creativecommons\.org/publicdomain/(?:zero|mark))",
    re.IGNORECASE,
)
_RIJKS_DENIED_RIGHTS_RE = re.compile(
    r"(copyright|all\s+rights\s+reserved|cc\s+by|cc-by|restricted|non-commercial|permission)",
    re.IGNORECASE,
)


def _resolve_rijksmuseum_license(item: dict[str, Any]) -> str | None:
    if item.get("copyrightHolder"):
        return None
    rights_raw = str(item.get("rights") or item.get("license") or "").strip()
    if not rights_raw:
        return "CC0 1.0"
    if _RIJKS_DENIED_RIGHTS_RE.search(rights_raw):
        return None
    if not _RIJKS_ALLOWED_RIGHTS_RE.search(rights_raw):
        return None
    lower = rights_raw.lower()
    if "public domain" in lower and "cc0" not in lower and "zero" not in lower:
        return "Public Domain"
    return "CC0 1.0"


def normalize_rijksmuseum_item(item: dict[str, Any]) -> RawWork | None:
    """Normalize a single Rijksmuseum Collection API artObject payload."""
    if item.get("hasImage") is False or item.get("permitDownload") is False:
        return None
    license_label = _resolve_rijksmuseum_license(item)
    if license_label is None:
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

    attribution = f"{artist}, {title}, {year}. Rijksmuseum, Amsterdam, {license_label}."
    places = [str(p).strip() for p in (item.get("productionPlaces") or []) if p]
    raw_location = ", ".join(places) if places else None

    object_types = [str(s).strip() for s in (item.get("objectTypes") or []) if s]
    object_type = object_types[0] if object_types else ""
    medium = str(item.get("medium") or item.get("physicalMedium") or "").strip()

    return RawWork(
        id=slugify_id("rijks", object_number),
        title=title,
        artist=artist,
        year=year,
        medium=medium,
        object_type=object_type,
        source_institution="Rijksmuseum",
        institution_slug="rijksmuseum",
        license=license_label,
        attribution_text=attribution,
        source_url=source_url,
        image_url=image_url,
        thumb_url=thumb_url,
        width=safe_int(web_image.get("width")),
        height=safe_int(web_image.get("height")),
        raw_location=raw_location,
        subjects=object_types,
    )


def fetch_rijksmuseum(
    *,
    query: str = "landscape",
    limit: int = 25,
    api_key: str | None = None,
    client: httpx.Client | None = None,
) -> list[RawWork]:
    """Fetch CC0 public-domain artworks from the Rijksmuseum Collection API."""
    params: dict[str, Any] = {
        "q": query.strip() or "landscape",
        "imgonly": "True",
        "ps": limit,
        "format": "json",
    }
    resolved_key = (
        api_key if api_key is not None else os.environ.get("RIJKSMUSEUM_API_KEY", "")
    ).strip()
    if resolved_key:
        params["key"] = resolved_key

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
