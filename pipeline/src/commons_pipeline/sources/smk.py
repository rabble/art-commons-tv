"""SMK — Statens Museum for Kunst (National Gallery of Denmark) open-access connector.

Uses SMK's zero-key public REST API (https://api.smk.dk/api/v1/art/search/) filtered
to `public_domain:true` and `has_image:true`, yielding CC0 1.0 artworks with IIIF
high-resolution downloads and direct links to https://open.smk.dk/artwork/image/<id>.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from typing import Any

import httpx

from commons_pipeline.models import INSTITUTION_NAMES, RawWork, slugify_id
from commons_pipeline.sources import build_http_client, safe_int
from commons_pipeline.sources.bulk import (
    MIN_LONG_EDGE,
    MIN_SHORT_EDGE,
    Throttle,
    get_json_with_retry,
)

logger = logging.getLogger(__name__)

SMK_SEARCH_URL = "https://api.smk.dk/api/v1/art/search/"

_SMK_OBJECT_FILTERS: tuple[str, ...] = (
    "[public_domain:true],[has_image:true],[object_names:painting]",
    "[public_domain:true],[has_image:true],[object_names:drawing]",
    "[public_domain:true],[has_image:true],[object_names:print]",
)


def _pick_title(item: dict[str, Any]) -> str:
    titles = item.get("titles") or []
    english = ""
    fallback = ""
    for entry in titles:
        if not isinstance(entry, dict):
            continue
        text = str(entry.get("title") or "").strip()
        if not text:
            continue
        lang = str(entry.get("language") or "").lower()
        if lang in ("engelsk", "en", "english") and not english:
            english = text
        elif not fallback:
            fallback = text
    return english or fallback


def _pick_year(item: dict[str, Any]) -> str:
    dates = item.get("production_date") or []
    for entry in dates:
        if not isinstance(entry, dict):
            continue
        period = str(entry.get("period") or "").strip()
        if period:
            return period
        start = str(entry.get("start") or "").strip()
        if len(start) >= 4:
            return start[:4]
    return "Unknown"


def _pick_artist(item: dict[str, Any]) -> str:
    artists = item.get("artist") or []
    names: list[str] = []
    for a in artists:
        if isinstance(a, str) and a.strip():
            names.append(a.strip())
        elif isinstance(a, dict) and str(a.get("name") or "").strip():
            names.append(str(a["name"]).strip())
    return ", ".join(names) if names else "Unknown"


def _item_to_raw_work(item: dict[str, Any]) -> RawWork | None:
    if not item.get("public_domain"):
        return None
    obj_num = str(item.get("object_number") or "").strip()
    if not obj_num:
        return None

    title = _pick_title(item)
    if not title:
        return None

    width = safe_int(item.get("image_width"))
    height = safe_int(item.get("image_height"))
    if max(width, height) < MIN_LONG_EDGE or min(width, height) < MIN_SHORT_EDGE:
        return None

    iiif_id = str(item.get("image_iiif_id") or "").strip().rstrip("/")
    native_url = str(item.get("image_native") or "").strip()
    if iiif_id.startswith("https://"):
        image_url = f"{iiif_id}/full/!3840,3840/0/default.jpg"
        thumb_url = f"{iiif_id}/full/!600,600/0/default.jpg"
    elif native_url.startswith("https://"):
        image_url = native_url
        thumb_url = str(item.get("image_thumbnail") or native_url).strip()
    else:
        return None

    source_url = str(item.get("frontend_url") or "").strip()
    if not source_url.startswith("https://"):
        source_url = f"https://open.smk.dk/artwork/image/{obj_num}"

    artist = _pick_artist(item)
    year = _pick_year(item)
    techniques = [str(t).strip() for t in (item.get("techniques") or []) if str(t).strip()]
    medium = ", ".join(techniques[:3]) or "Painting"
    object_names = [
        str(o.get("name") if isinstance(o, dict) else o).strip()
        for o in (item.get("object_names") or [])
        if o
    ]
    object_type = ", ".join(n for n in object_names if n)[:80] or "Painting"
    institution = INSTITUTION_NAMES["smk_denmark"]

    return RawWork(
        id=slugify_id("smk", obj_num),
        title=title,
        artist=artist,
        year=year,
        medium=medium[:120],
        object_type=object_type,
        culture="Danish & European",
        source_institution=institution,
        institution_slug="smk_denmark",
        license="CC0 1.0",
        attribution_text=f"{artist}, {title}, {year}. {institution}, CC0 1.0.",
        source_url=source_url,
        image_url=image_url,
        thumb_url=thumb_url if thumb_url.startswith("https://") else image_url,
        width=width,
        height=height,
        subjects=[s for s in ("danish", "nordic", object_type.lower()) if s],
    )


def iter_smk_bulk(
    client: httpx.Client,
    *,
    page_size: int = 100,
    rate_per_sec: float = 3.0,
) -> Iterator[RawWork]:
    """Stream CC0 public-domain artworks from SMK Denmark."""
    throttle = Throttle(rate_per_sec)
    seen: set[str] = set()

    for filt in _SMK_OBJECT_FILTERS:
        offset = 0
        while True:
            throttle.wait()
            payload = get_json_with_retry(
                client,
                SMK_SEARCH_URL,
                params={
                    "keys": "*",
                    "filters": filt,
                    "offset": str(offset),
                    "rows": str(page_size),
                    "lang": "en",
                },
            )
            if not payload:
                break
            items = payload.get("items") or []
            if not items:
                break
            for item in items:
                if not isinstance(item, dict):
                    continue
                work = _item_to_raw_work(item)
                if work is None or work.id in seen:
                    continue
                seen.add(work.id)
                yield work
            offset += len(items)
            found = safe_int(payload.get("found"))
            if len(items) < page_size or (found and offset >= found):
                break


def fetch_smk(
    *,
    query: str = "*",
    limit: int = 25,
    client: httpx.Client | None = None,
) -> list[RawWork]:
    """Fetch up to `limit` CC0 artworks from SMK Denmark."""
    owns = client is None
    http = client or build_http_client()
    out: list[RawWork] = []
    try:
        payload = get_json_with_retry(
            http,
            SMK_SEARCH_URL,
            params={
                "keys": query or "*",
                "filters": "[public_domain:true],[has_image:true],[object_names:painting]",
                "offset": "0",
                "rows": str(max(limit * 2, 40)),
                "lang": "en",
            },
        )
        for item in (payload or {}).get("items") or []:
            if not isinstance(item, dict):
                continue
            work = _item_to_raw_work(item)
            if work is not None:
                out.append(work)
                if len(out) >= limit:
                    break
    finally:
        if owns:
            http.close()
    return out
