"""Art Institute of Chicago CC0 + IIIF connector."""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator
from typing import Any

import httpx

from commons_pipeline.curate import DEFAULT_USER_AGENT
from commons_pipeline.models import RawWork, slugify_id
from commons_pipeline.sources import build_http_client, get_json, safe_int
from commons_pipeline.sources.bulk import Throttle, get_json_with_retry

ARTIC_API_URL = "https://api.artic.edu/api/v1/artworks/search"
ARTIC_LISTING_URL = "https://api.artic.edu/api/v1/artworks"
DEFAULT_ARTIC_IIIF_URL = "https://www.artic.edu/iiif/2"
_FIELDS = (
    "id,title,artist_title,date_display,medium_display,artwork_type_title,"
    "department_title,place_of_origin,credit_line,is_public_domain,image_id,"
    "thumbnail,subject_titles,style_titles,classification_titles,category_titles"
)


def normalize_artic_item(
    item: dict[str, Any],
    *,
    iiif_base_url: str = DEFAULT_ARTIC_IIIF_URL,
) -> RawWork | None:
    """Normalize a single Art Institute of Chicago artwork payload into a RawWork."""
    if item.get("is_public_domain") is not True:
        return None
    image_id = str(item.get("image_id") or "").strip()
    art_id = item.get("id")
    title = str(item.get("title") or "").strip()
    if not image_id or not art_id or not title:
        return None

    iiif_base = iiif_base_url.rstrip("/")
    # AIC public IIIF serves at most 1686px wide (1920/max return 403).
    image_url = f"{iiif_base}/{image_id}/full/1686,/0/default.jpg"
    thumb_url = f"{iiif_base}/{image_id}/full/480,/0/default.jpg"
    source_url = f"https://www.artic.edu/artworks/{art_id}"

    thumbnail = item.get("thumbnail") or {}
    width = safe_int(item.get("width") or thumbnail.get("width"))
    height = safe_int(item.get("height") or thumbnail.get("height"))

    artist = str(item.get("artist_title") or "Unknown").strip() or "Unknown"
    year = str(item.get("date_display") or "Unknown").strip() or "Unknown"
    credit = str(item.get("credit_line") or "").strip()
    attribution = f"{artist}, {title}, {year}. Art Institute of Chicago"
    if credit:
        attribution += f", {credit}"
    attribution += ", CC0."

    subjects: list[str] = []
    for key in ("subject_titles", "style_titles", "classification_titles", "category_titles"):
        vals = item.get(key)
        if isinstance(vals, list):
            subjects.extend(str(v).strip() for v in vals if v)

    raw_loc = str(item.get("place_of_origin") or "").strip() or None

    return RawWork(
        id=slugify_id("aic", str(art_id)),
        title=title,
        artist=artist,
        year=year,
        medium=str(item.get("medium_display") or "").strip(),
        object_type=str(item.get("artwork_type_title") or "").strip(),
        department=str(item.get("department_title") or "").strip(),
        source_institution="Art Institute of Chicago",
        institution_slug="aic",
        license="CC0 1.0",
        attribution_text=attribution,
        source_url=source_url,
        image_url=image_url,
        thumb_url=thumb_url,
        width=width,
        height=height,
        raw_location=raw_loc,
        subjects=subjects,
    )


def fetch_artic(
    *,
    query: str = "landscape",
    limit: int = 25,
    page: int = 1,
    client: httpx.Client | None = None,
) -> list[RawWork]:
    """Fetch CC0 public-domain artworks from the Art Institute of Chicago API."""
    params: dict[str, Any] = {
        "q": query.strip() or "landscape",
        "query[term][is_public_domain]": "true",
        "fields": _FIELDS,
        "limit": limit,
        "page": page,
    }

    owns_client = client is None
    http = client or build_http_client()
    try:
        payload = get_json(http, ARTIC_API_URL, params=params)
    finally:
        if owns_client:
            http.close()

    iiif_base = str((payload.get("config") or {}).get("iiif_url") or DEFAULT_ARTIC_IIIF_URL)
    works: list[RawWork] = []
    for item in payload.get("data") or []:
        if isinstance(item, dict):
            normalized = normalize_artic_item(item, iiif_base_url=iiif_base)
            if normalized is not None:
                works.append(normalized)
    return works


# --------------------------------------------------------------------------- bulk


def iter_artic_bulk(
    client: httpx.Client,
    *,
    page_size: int = 100,
    start_page: int = 1,
    max_pages: int | None = None,
    requests_per_second: float = 1.0,
    sleep: Callable[[float], None] = time.sleep,
) -> Iterator[RawWork]:
    """Page the plain AIC listing endpoint (all ~133k records) and keep PD works with images.

    The listing endpoint pages past the /search 10k window (spec 7.10), so filtering on
    ``is_public_domain`` and ``image_id`` happens locally. AIC asks anonymous clients to
    stay near 60 requests/minute, hence the 1 req/s default.
    """
    throttle = Throttle(requests_per_second, sleep=sleep)
    page = start_page
    pages_fetched = 0
    while max_pages is None or pages_fetched < max_pages:
        throttle.wait()
        payload = get_json_with_retry(
            client,
            ARTIC_LISTING_URL,
            params={"page": page, "limit": page_size, "fields": _FIELDS},
            headers={"AIC-User-Agent": DEFAULT_USER_AGENT},
            sleep=sleep,
        )
        pages_fetched += 1
        payload = payload or {}
        iiif_base = str((payload.get("config") or {}).get("iiif_url") or DEFAULT_ARTIC_IIIF_URL)
        rows = payload.get("data") or []
        for item in rows:
            if isinstance(item, dict) and item.get("is_public_domain") is True and item.get("image_id"):
                work = normalize_artic_item(item, iiif_base_url=iiif_base)
                if work is not None:
                    yield work
        total_pages = safe_int((payload.get("pagination") or {}).get("total_pages"), default=-1)
        if not rows or (total_pages >= 0 and page >= total_pages):
            break
        page += 1
