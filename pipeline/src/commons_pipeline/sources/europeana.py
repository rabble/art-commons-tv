"""Europeana Cultural Heritage Search & Record API connector.

Uses the Europeana REST API (https://api.europeana.eu/record/v2/search.json)
with ``EUROPEANA_API_KEY``. Supports both ``reusability=open`` (Public Domain,
CC0, CC-BY, CC-BY-SA) and non-commercial Creative Commons (CC-BY-NC, CC-BY-NC-SA)
while strictly rejecting NoDerivatives (-ND) and In-Copyright records. Fetches
exact pixel dimensions and MIME types from the Europeana Record API, and never
leaks the ``wskey`` query parameter into stored source URLs.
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

EUROPEANA_SEARCH_URL = "https://api.europeana.eu/record/v2/search.json"
EUROPEANA_RECORD_BASE = "https://api.europeana.eu/record/v2"

_EUROPEANA_QUERIES: tuple[dict[str, Any], ...] = (
    {"query": 'what:"oil painting" AND landscape NOT postcard NOT photo', "reusability": "open"},
    {"query": 'what:painting AND (sea OR harbour OR coast OR lake) NOT postcard NOT photo', "reusability": "open"},
    {"query": 'what:painting AND (mountain OR river OR forest OR valley) NOT postcard NOT photo', "reusability": "open"},
    {"query": 'what:painting AND (sunset OR sky OR autumn OR winter) NOT postcard NOT photo', "reusability": "open"},
    {"query": 'what:painting AND (japan OR china OR persia OR india OR orient) NOT postcard NOT photo', "reusability": "open"},
    {"query": 'what:painting AND (architecture OR city OR bridge OR cathedral) NOT postcard NOT photo', "reusability": "open"},
    {"query": 'what:painting AND (flowers OR botanical OR "still life") NOT postcard NOT photo', "reusability": "open"},
    {"query": 'what:painting NOT postcard NOT photo', "qf_extra": "RIGHTS:*creativecommons.org/licenses/by-nc/*"},
    {"query": 'what:painting NOT postcard NOT photo', "qf_extra": "RIGHTS:*creativecommons.org/licenses/by-nc-sa/*"},
    {"query": 'what:"oil painting" OR what:"watercolour" OR what:"watercolor" NOT postcard NOT photo', "reusability": "open"},
)

_DISPLAYABLE_MIME_RE = re.compile(r"^image/(jpeg|jpg|png|webp)$", re.IGNORECASE)
_BAD_EXT_RE = re.compile(r"\.(pdf|tif|tiff|svg|gif|mp4|mp3|zip)(\?|$)", re.IGNORECASE)
_SKIP_ITEM_RE = re.compile(r"(postcard|postkaart|ansichtskarte|briefkaart|carte\s+postale|coin|medal|stamp)", re.IGNORECASE)


def _resolve_api_key(api_key: str | None = None) -> str:
    return (api_key or os.environ.get("EUROPEANA_API_KEY", "")).strip()


def _first_str(value: Any) -> str:
    if isinstance(value, list):
        for entry in value:
            s = str(entry or "").strip()
            if s:
                return s
        return ""
    return str(value or "").strip()


def _clean_source_url(item: dict[str, Any], item_id: str) -> str:
    shown_at = _first_str(item.get("edmIsShownAt"))
    if shown_at.startswith("https://"):
        return shown_at
    normalized_id = item_id if item_id.startswith("/") else f"/{item_id}"
    return f"https://www.europeana.eu/item{normalized_id}"


def _fetch_record_image_info(
    client: httpx.Client,
    item_id: str,
    api_key: str,
    *,
    throttle: Throttle,
) -> tuple[str, int, int] | None:
    normalized_id = item_id if item_id.startswith("/") else f"/{item_id}"
    url = f"{EUROPEANA_RECORD_BASE}{normalized_id}.json"
    throttle.wait()
    payload = get_json_with_retry(client, url, params={"wskey": api_key}, timeout=15.0)
    if not payload:
        return None
    obj = payload.get("object") or {}
    best: tuple[int, str, int, int] | None = None

    for agg in obj.get("aggregations") or []:
        if not isinstance(agg, dict):
            continue
        for wr in agg.get("webResources") or []:
            if not isinstance(wr, dict):
                continue
            about = str(wr.get("about") or "").strip()
            if not about.startswith("https://") or _BAD_EXT_RE.search(about):
                continue
            mime = str(wr.get("ebucoreHasMimeType") or "").strip()
            if mime and not _DISPLAYABLE_MIME_RE.match(mime):
                continue
            w = safe_int(wr.get("ebucoreWidth"))
            h = safe_int(wr.get("ebucoreHeight"))
            if max(w, h) < MIN_LONG_EDGE or min(w, h) < MIN_SHORT_EDGE:
                continue
            area = w * h
            if best is None or area > best[0]:
                best = (area, about, w, h)

    if best is None:
        return None
    return best[1], best[2], best[3]


def _first_creator(value: Any) -> str:
    entries = value if isinstance(value, list) else [value]
    for entry in entries:
        s = str(entry or "").strip()
        if s and not s.startswith(("http://", "https://")):
            return s
    return "Unknown"


def normalize_europeana_item(
    item: dict[str, Any],
    *,
    image_url: str,
    width: int,
    height: int,
) -> RawWork | None:
    """Normalize a Europeana search item with resolved image dimensions into a RawWork."""
    item_id = str(item.get("id") or "").strip()
    if not item_id:
        return None

    rights_raw = _first_str(item.get("rights"))
    canonical_license = normalize_license(rights_raw)
    if canonical_license is None:
        return None

    if not image_url.startswith("https://") or _BAD_EXT_RE.search(image_url):
        return None
    if max(width, height) < MIN_LONG_EDGE or min(width, height) < MIN_SHORT_EDGE:
        return None

    title = _first_str(item.get("title"))
    if not title or len(title) < 2:
        return None

    artist = _first_creator(item.get("dcCreator"))
    if artist.lower() in {"unknown", "anonymous", "unidentified"}:
        artist = "Unknown"
    year = _first_str(item.get("year")) or "Unknown"
    description = _first_str(item.get("dcDescription"))
    data_provider = _first_str(item.get("dataProvider")) or INSTITUTION_NAMES["europeana"]
    country = _first_str(item.get("country"))

    preview = _first_str(item.get("edmPreview"))
    thumb_url = preview if preview.startswith("https://") else image_url
    source_url = _clean_source_url(item, item_id)

    attribution = f"{artist}, {title}, {year}. {data_provider} via Europeana ({canonical_license})."
    subjects = [s.lower() for s in ("painting", country) if s]

    return RawWork(
        id=slugify_id("europeana", item_id.lstrip("/")),
        title=title[:200],
        artist=artist[:120],
        year=year[:60],
        medium="Painting",
        object_type="Painting",
        culture=country[:80],
        description=description[:400],
        source_institution=f"{data_provider} (Europeana)"[:140],
        institution_slug="europeana",
        license=canonical_license,
        attribution_text=attribution,
        source_url=source_url,
        image_url=image_url,
        thumb_url=thumb_url,
        width=width,
        height=height,
        raw_location=country or None,
        subjects=subjects[:8],
    )


def _search_params(
    *,
    api_key: str,
    query: str,
    reusability: str | None,
    qf_extra: str | None,
    rows: int,
    cursor: str,
    aspect_only: str | None,
) -> list[tuple[str, str]]:
    params: list[tuple[str, str]] = [
        ("wskey", api_key),
        ("query", query),
        ("qf", "TYPE:IMAGE"),
        ("qf", "IMAGE_SIZE:extra_large"),
        ("media", "true"),
        ("profile", "rich"),
        ("rows", str(rows)),
        ("cursor", cursor),
    ]
    if aspect_only == "widescreen":
        params.append(("qf", "IMAGE_ASPECTRATIO:landscape"))
    elif aspect_only == "portrait":
        params.append(("qf", "IMAGE_ASPECTRATIO:portrait"))
    if reusability:
        params.append(("reusability", reusability))
    if qf_extra:
        params.append(("qf", qf_extra))
    return params


def iter_europeana_bulk(
    client: httpx.Client,
    *,
    api_key: str | None = None,
    rows_per_page: int = 50,
    max_pages_per_query: int = 6,
    max_per_provider: int = 12,
    rate_per_sec: float = 8.0,
    aspect_only: str | None = None,
) -> Iterator[RawWork]:
    """Stream high-resolution open/non-commercial artworks from Europeana."""
    key = _resolve_api_key(api_key)
    if not key:
        logger.warning("EUROPEANA_API_KEY is not set; skipping europeana harvest.")
        return

    throttle = Throttle(rate_per_sec)
    seen: set[str] = set()
    provider_counts: dict[str, int] = {}

    for spec in _EUROPEANA_QUERIES:
        cursor = "*"
        for _ in range(max_pages_per_query):
            params = _search_params(
                api_key=key,
                query=spec["query"],
                reusability=spec.get("reusability"),
                qf_extra=spec.get("qf_extra"),
                rows=rows_per_page,
                cursor=cursor,
                aspect_only=aspect_only,
            )
            throttle.wait()
            payload = get_json_with_retry(client, EUROPEANA_SEARCH_URL, params=params)
            if not payload or not payload.get("success"):
                break
            items = payload.get("items") or []
            if not items:
                break
            for item in items:
                if not isinstance(item, dict):
                    continue
                item_id = str(item.get("id") or "").strip()
                if not item_id or item_id in seen:
                    continue
                seen.add(item_id)

                # Quick pre-checks before hitting the record endpoint.
                title_preview = _first_str(item.get("title"))
                if _SKIP_ITEM_RE.search(item_id) or _SKIP_ITEM_RE.search(title_preview):
                    continue
                provider = _first_str(item.get("dataProvider")) or "europeana"
                if max_per_provider > 0 and provider_counts.get(provider, 0) >= max_per_provider:
                    continue
                if normalize_license(_first_str(item.get("rights"))) is None:
                    continue
                shown_by = _first_str(item.get("edmIsShownBy"))
                if shown_by and _BAD_EXT_RE.search(shown_by):
                    continue

                info = _fetch_record_image_info(client, item_id, key, throttle=throttle)
                if info is None:
                    continue
                img_url, w, h = info
                work = normalize_europeana_item(item, image_url=img_url, width=w, height=h)
                if work is not None:
                    provider_counts[provider] = provider_counts.get(provider, 0) + 1
                    yield work

            next_cursor = str(payload.get("nextCursor") or "").strip()
            if not next_cursor or next_cursor == cursor or len(items) < rows_per_page:
                break
            cursor = next_cursor


def fetch_europeana(
    *,
    query: str = "landscape",
    limit: int = 25,
    api_key: str | None = None,
    client: httpx.Client | None = None,
) -> list[RawWork]:
    """Fetch up to ``limit`` high-res artworks from Europeana."""
    key = _resolve_api_key(api_key)
    if not key:
        logger.warning("EUROPEANA_API_KEY is not set; returning empty list for europeana.")
        return []

    owns = client is None
    http = client or build_http_client()
    throttle = Throttle(4.0)
    out: list[RawWork] = []
    try:
        params = _search_params(
            api_key=key,
            query=f"painting {query}",
            reusability="open",
            qf_extra=None,
            rows=max(limit * 3, 50),
            cursor="*",
            aspect_only=None,
        )
        payload = get_json_with_retry(http, EUROPEANA_SEARCH_URL, params=params)
        for item in (payload or {}).get("items") or []:
            if not isinstance(item, dict):
                continue
            item_id = str(item.get("id") or "").strip()
            if not item_id or normalize_license(_first_str(item.get("rights"))) is None:
                continue
            info = _fetch_record_image_info(http, item_id, key, throttle=throttle)
            if info is None:
                continue
            img_url, w, h = info
            work = normalize_europeana_item(item, image_url=img_url, width=w, height=h)
            if work is not None:
                out.append(work)
                if len(out) >= limit:
                    break
    finally:
        if owns:
            http.close()
    return out
