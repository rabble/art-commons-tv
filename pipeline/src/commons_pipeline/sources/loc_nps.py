"""Library of Congress & U.S. National Park Service Public Domain connectors."""

from __future__ import annotations

import re
from typing import Any

import httpx

from commons_pipeline.models import RawWork, slugify_id
from commons_pipeline.sources import build_http_client, get_json, safe_int

LOC_SEARCH_URL = "https://www.loc.gov/pictures/search/"
NPS_SEARCH_URL = "https://npgallery.nps.gov/api/search"

_POSITIVE_PD_RE = re.compile(
    r"\b(no\s+known\s+restrictions|not\s+restricted|public\s+domain|u\.?s\.?\s+government\s+work|cc0)\b",
    re.IGNORECASE,
)
_NEGATIVE_RIGHTS_RE = re.compile(
    r"(©|\b("
    r"may\s+be\s+restricted|copyright|claimant|asserts\s+rights|permission\s+required|"
    r"all\s+rights\s+reserved|restrict(?:ed|ions?|ive)?|non-commercial|proprietary|"
    r"cc\s+by|cc-by|license\s+required"
    r")\b)",
    re.IGNORECASE,
)


def _is_verified_public_domain(rights_text: str) -> bool:
    if not rights_text.strip():
        return False
    # Strip only the explicit "no known restrictions" clause so any other restrictions still fail.
    sanitized = re.sub(
        r"\bno\s+known\s+restrictions(?:\s+on\s+publication)?\b",
        "",
        rights_text,
        flags=re.I,
    )
    if _NEGATIVE_RIGHTS_RE.search(sanitized):
        return False
    return bool(_POSITIVE_PD_RE.search(rights_text))


def _first_str(value: Any) -> str:
    if isinstance(value, list):
        return str(value[0]).strip() if value else ""
    if isinstance(value, str):
        return value.strip()
    return ""


def normalize_loc_item(item: dict[str, Any]) -> RawWork | None:
    """Normalize a Library of Congress search result if verified public domain."""
    rights_val = item.get("rights") or item.get("rights_advisory") or ""
    rights_text = " ".join(str(x) for x in rights_val) if isinstance(rights_val, list) else str(rights_val)
    if not _is_verified_public_domain(rights_text):
        return None

    source_url = str(item.get("id") or item.get("url") or "").strip()
    title = str(item.get("title") or "").strip()
    image_urls = [
        str(u).strip()
        for u in (item.get("image_url") or [])
        if isinstance(u, str) and str(u).strip().startswith("https://")
    ]
    if not source_url.startswith("https://") or not title or not image_urls:
        return None

    preferred_url = next((u for u in image_urls if u.endswith("v.jpg") or u.endswith("u.jpg")), image_urls[-1])
    thumb_url = next((u for u in image_urls if u.endswith("r.jpg")), image_urls[0])

    raw_slug = source_url.rstrip("/").split("/")[-1]
    creator_raw = _first_str(item.get("contributor") or item.get("creator")) or "Unknown"
    artist = creator_raw.split(",")[0].strip() if "," in creator_raw else creator_raw
    if "Highsmith" in creator_raw:
        artist = "Carol M. Highsmith"
    year = _first_str(item.get("date")) or "Unknown"
    medium = _first_str(item.get("medium")) or "Photograph"

    subjects = [str(s).strip() for s in (item.get("subject") or []) if s]
    location = _first_str(item.get("location")) or None
    if not location and subjects:
        for subj in subjects:
            if "national park" in subj.lower() or "canyon" in subj.lower():
                location = re.sub(r"\s*\([^)]*\)\s*", "", subj).strip()
                break

    attribution = f"{artist}, {title}, {year}. Library of Congress Prints and Photographs Division, Public Domain."
    return RawWork(
        id=slugify_id("loc", raw_slug),
        title=title,
        artist=artist,
        year=year,
        medium=medium,
        object_type="Photograph",
        source_institution="Library of Congress",
        institution_slug="loc",
        license="Public Domain",
        attribution_text=attribution,
        source_url=source_url,
        image_url=preferred_url,
        thumb_url=thumb_url,
        width=safe_int(item.get("width")),
        height=safe_int(item.get("height")),
        raw_location=location,
        subjects=subjects,
    )


def normalize_nps_item(item: dict[str, Any]) -> RawWork | None:
    """Normalize an NPS NPGallery asset, strictly skipping non-PD contributor items."""
    if item.get("isPublicDomain") is False:
        return None

    rights_parts = [
        str(item.get(field) or "").strip()
        for field in ("license", "rights", "usageConstraints", "copyright")
    ]
    rights_text = " | ".join(part for part in rights_parts if part)
    if not _is_verified_public_domain(rights_text):
        return None

    guid = str(item.get("guid") or item.get("id") or "").strip()
    title = str(item.get("title") or "").strip()
    if not guid or not title:
        return None

    image_url = str(item.get("assetUrl") or f"https://npgallery.nps.gov/GetAsset/{guid}").strip()
    thumb_url = str(item.get("thumbUrl") or image_url).strip()
    source_url = str(item.get("detailUrl") or f"https://npgallery.nps.gov/AssetDetail/{guid}").strip()
    if not image_url.startswith("https://") or not source_url.startswith("https://"):
        return None

    artist = str(item.get("creator") or "National Park Service").strip() or "National Park Service"
    credit = str(item.get("credit") or "National Park Service").strip()
    year = str(item.get("date") or "Unknown").strip() or "Unknown"
    park_name = str(item.get("parkName") or item.get("location") or "").strip() or None

    attribution = f"{artist} / {credit}, Public Domain."
    subjects = [str(s).strip() for s in (item.get("keywords") or []) if s]
    if park_name:
        subjects.append(park_name)

    return RawWork(
        id=slugify_id("nps", guid),
        title=title,
        artist=artist,
        year=year,
        medium=str(item.get("medium") or "Digital photograph").strip(),
        object_type="Photograph",
        source_institution="U.S. National Park Service",
        institution_slug="nps",
        license="Public Domain",
        attribution_text=attribution,
        source_url=source_url,
        image_url=image_url,
        thumb_url=thumb_url,
        width=safe_int(item.get("width")),
        height=safe_int(item.get("height")),
        raw_location=park_name,
        subjects=subjects,
    )


def fetch_loc(
    *,
    query: str = "national park",
    limit: int = 25,
    client: httpx.Client | None = None,
) -> list[RawWork]:
    """Fetch verified public-domain landscape photos from the Library of Congress."""
    owns_client = client is None
    http = client or build_http_client()
    try:
        payload = get_json(
            http,
            LOC_SEARCH_URL,
            params={"fo": "json", "q": query.strip() or "national park", "c": limit},
        )
    finally:
        if owns_client:
            http.close()

    works: list[RawWork] = []
    for item in payload.get("results") or []:
        if isinstance(item, dict):
            normalized = normalize_loc_item(item)
            if normalized is not None:
                works.append(normalized)
    return works


def fetch_nps(
    *,
    query: str = "landscape",
    limit: int = 25,
    client: httpx.Client | None = None,
) -> list[RawWork]:
    """Fetch verified federal Public Domain photography from NPS NPGallery."""
    owns_client = client is None
    http = client or build_http_client()
    try:
        payload = get_json(
            http,
            NPS_SEARCH_URL,
            params={"q": query.strip() or "landscape", "limit": limit},
        )
    finally:
        if owns_client:
            http.close()

    rows = payload.get("items") or payload.get("results") or payload.get("data") or []
    works: list[RawWork] = []
    for item in rows[:limit]:
        if isinstance(item, dict):
            normalized = normalize_nps_item(item)
            if normalized is not None:
                works.append(normalized)
    return works
