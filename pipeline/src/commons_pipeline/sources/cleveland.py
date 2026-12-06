"""Cleveland Museum of Art Open Access CC0 connector."""

from __future__ import annotations

import re
import time
from collections.abc import Callable, Iterator
from typing import Any

import httpx

from commons_pipeline.models import RawWork, slugify_id
from commons_pipeline.sources import build_http_client, get_json, safe_int
from commons_pipeline.sources.bulk import Throttle, get_json_with_retry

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


# --------------------------------------------------------------------------- bulk

# The API accepts one ``type`` per request (comma/pipe lists return 0 rows), so the bulk
# harvester pages through each wall-art type in turn.
CMA_BULK_TYPES: tuple[str, ...] = ("Painting", "Drawing", "Photograph", "Print")
# Only the fields normalize_cleveland_item reads (full records are ~10x larger). Note the
# API 500s on unknown field names such as ``depicted_location``.
CMA_BULK_FIELDS = (
    "id,title,share_license_status,images,url,creators,creation_date,creditline,"
    "culture,type,department,technique,find_spot"
)


def iter_cleveland_bulk(
    client: httpx.Client,
    *,
    types: tuple[str, ...] = CMA_BULK_TYPES,
    page_size: int = 1000,
    requests_per_second: float = 2.0,
    timeout: float = 120.0,
    sleep: Callable[[float], None] = time.sleep,
) -> Iterator[RawWork]:
    """Page through every CC0 + has-image CMA artwork of each type with ``skip``."""
    throttle = Throttle(requests_per_second, sleep=sleep)
    for object_type in types:
        skip = 0
        while True:
            throttle.wait()
            payload = get_json_with_retry(
                client,
                CMA_API_URL,
                params={
                    "cc0": 1,
                    "has_image": 1,
                    "type": object_type,
                    "limit": page_size,
                    "skip": skip,
                    "fields": CMA_BULK_FIELDS,
                },
                timeout=timeout,
                sleep=sleep,
            )
            rows = (payload or {}).get("data") or []
            for item in rows:
                if isinstance(item, dict):
                    work = normalize_cleveland_item(item)
                    if work is not None:
                        yield work
            skip += len(rows)
            total = safe_int(((payload or {}).get("info") or {}).get("total"), default=-1)
            if len(rows) < page_size or (total >= 0 and skip >= total):
                break
