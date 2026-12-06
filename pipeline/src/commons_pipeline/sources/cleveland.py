"""Cleveland Museum of Art Open Access CC0 connector."""

from __future__ import annotations

import re
from typing import Any

import httpx

from commons_pipeline.models import RawWork, slugify_id
from commons_pipeline.sources import build_http_client, get_json, safe_int

CMA_API_URL = "https://openaccess-api.clevelandart.org/api/artworks/"
_CREATOR_PARENS_RE = re.compile(r"\s*\([^)]*\)\s*$")


def _clean_creator(creators: Any) -> str:
    if isinstance(creators, list) and creators:
        first = creators[0]
        if isinstance(first, dict):
            desc = str(first.get("description") or first.get("name") or "").strip()
            if desc:
                return _CREATOR_PARENS_RE.sub("", desc).strip() or desc
    return "Unknown"


def normalize_cleveland_item(item: dict[str, Any]) -> RawWork | None:
    """Normalize a single Cleveland Museum of Art API artwork record."""
    if str(item.get("share_license_status") or "").strip().upper() != "CC0":
        return None

    images = item.get("images") or {}
    preferred = images.get("print") or images.get("web") or {}
    thumb = images.get("web") or preferred
    image_url = str(preferred.get("url") or "").strip()
    if not image_url.startswith("https://"):
        return None

    thumb_url = str(thumb.get("url") or image_url).strip()
    if not thumb_url.startswith("https://"):
        thumb_url = image_url

    raw_id = item.get("id")
    title = str(item.get("title") or "").strip()
    source_url = str(item.get("url") or "").strip()
    if not raw_id or not title or not source_url.startswith("https://"):
        return None

    artist = _clean_creator(item.get("creators"))
    year = str(item.get("creation_date") or "Unknown").strip() or "Unknown"
    creditline = str(item.get("creditline") or "").strip()
    attribution = f"{artist}, {title}, {year}. Cleveland Museum of Art"
    if creditline:
        attribution += f", {creditline}"
    attribution += ", CC0."

    raw_loc = item.get("depicted_location") or item.get("find_spot")
    if isinstance(raw_loc, list):
        raw_loc = ", ".join(str(x).strip() for x in raw_loc if x) or None

    subjects: list[str] = []
    for key in ("culture", "type", "department", "technique"):
        val = item.get(key)
        if isinstance(val, list):
            subjects.extend(str(v).strip() for v in val if v)
        elif isinstance(val, str) and val.strip():
            subjects.append(val.strip())

    return RawWork(
        id=slugify_id("cma", str(raw_id)),
        title=title,
        artist=artist,
        year=year,
        medium=str(item.get("technique") or "").strip(),
        object_type=str(item.get("type") or "").strip(),
        department=str(item.get("department") or "").strip(),
        source_institution="Cleveland Museum of Art",
        institution_slug="cma",
        license="CC0 1.0",
        attribution_text=attribution,
        source_url=source_url,
        image_url=image_url,
        thumb_url=thumb_url,
        width=safe_int(preferred.get("width")),
        height=safe_int(preferred.get("height")),
        raw_location=str(raw_loc).strip() if isinstance(raw_loc, str) and raw_loc.strip() else None,
        subjects=subjects,
    )


def fetch_cleveland(
    *,
    query: str = "",
    limit: int = 25,
    skip: int = 0,
    client: httpx.Client | None = None,
) -> list[RawWork]:
    """Fetch CC0 artworks from the Cleveland Museum of Art Open Access API."""
    params: dict[str, Any] = {
        "cc0": 1,
        "has_image": 1,
        "limit": limit,
        "skip": skip,
    }
    if query.strip():
        params["q"] = query.strip()

    owns_client = client is None
    http = client or build_http_client()
    try:
        payload = get_json(http, CMA_API_URL, params=params)
    finally:
        if owns_client:
            http.close()

    works: list[RawWork] = []
    for item in payload.get("data") or []:
        if isinstance(item, dict):
            normalized = normalize_cleveland_item(item)
            if normalized is not None:
                works.append(normalized)
    return works
