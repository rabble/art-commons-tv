"""Smithsonian Open Access API connector.

Uses the Smithsonian Open Access REST API (https://api.si.edu/openaccess/api/v1.0/search)
with ``SMITHSONIAN_API_KEY`` (an ``api.data.gov`` key). Strictly filters to records
with ``usage.access == "CC0"`` and targets Smithsonian's flagship art museums:
National Museum of Asian Art / Freer & Sackler (``FSA``), National Museum of African Art
(``NMAfA``), National Museum of the American Indian (``NMAI``), Smithsonian American Art
Museum (``SAAM``), Cooper Hewitt Design Museum (``CHNDM``), and National Portrait Gallery
(``NPG``).
"""

from __future__ import annotations

import logging
import os
import re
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

SMITHSONIAN_SEARCH_URL = "https://api.si.edu/openaccess/api/v1.0/search"

_SMITHSONIAN_QUERIES: tuple[str, ...] = (
    "unit_code:FSA AND (painting OR screen OR scroll OR woodblock OR landscape)",
    "unit_code:SAAM AND (landscape OR seascape OR mountain OR sunset OR painting)",
    "unit_code:NMAfA AND online_media_type:Images",
    "unit_code:NMAI AND (painting OR drawing OR watercolor OR landscape)",
    "unit_code:CHNDM AND (painting OR drawing OR landscape OR botanical OR wallpaper)",
    "unit_code:NPG AND painting",
    "unit_code:FSA AND online_media_type:Images",
    "unit_code:SAAM AND online_media_type:Images",
)

_ALLOWED_TYPES_RE = re.compile(
    r"\b(painting|watercolor|watercolour|oil|print|woodblock|lithograph|etching|"
    r"drawing|gouache|tempera|miniature|scroll|screen|pastel|photograph|albumen|"
    r"wallpaper|poster|collage|fresco|mural|ink|calligraphy)\b",
    re.IGNORECASE,
)


def _resolve_api_key(api_key: str | None = None) -> str:
    return (
        api_key
        or os.environ.get("SMITHSONIAN_API_KEY", "")
        or os.environ.get("DATA_GOV_API_KEY", "")
    ).strip()


def _pick_cc0_media(row: dict[str, Any]) -> tuple[str, str, int, int] | None:
    content = row.get("content") or {}
    dnr = content.get("descriptiveNonRepeating") or {}
    media_list = (dnr.get("online_media") or {}).get("media") or []

    best: tuple[int, str, str, int, int] | None = None
    for media in media_list:
        if not isinstance(media, dict):
            continue
        usage = media.get("usage") or {}
        if str(usage.get("access") or "").strip().upper() != "CC0":
            continue

        thumb = str(media.get("thumbnail") or "").strip()
        resources = media.get("resources") or []
        chosen_url = ""
        chosen_w = 0
        chosen_h = 0

        # Prefer high-resolution JPEG over giant TIFF files.
        for res in resources:
            if not isinstance(res, dict):
                continue
            url = str(res.get("url") or "").strip()
            label = str(res.get("label") or "").lower()
            if not url.startswith("https://"):
                continue
            if "tif" in label or url.lower().endswith((".tif", ".tiff")):
                continue
            w = safe_int(res.get("width"))
            h = safe_int(res.get("height"))
            if "jpeg" in label or "jpg" in label or url.lower().endswith((".jpg", ".jpeg")):
                if max(w, h) >= MIN_LONG_EDGE and min(w, h) >= MIN_SHORT_EDGE:
                    if w * h > chosen_w * chosen_h:
                        chosen_url, chosen_w, chosen_h = url, w, h

        # Fall back to deliveryService content URL if JPEG resource lacks dimensions.
        if not chosen_url:
            delivery = str(media.get("content") or "").strip()
            if delivery.startswith("https://"):
                # Try to read dimensions from TIFF resource if available for aspect filtering.
                for res in resources:
                    if isinstance(res, dict):
                        w = safe_int(res.get("width"))
                        h = safe_int(res.get("height"))
                        if max(w, h) >= MIN_LONG_EDGE and min(w, h) >= MIN_SHORT_EDGE:
                            chosen_w, chosen_h = w, h
                            break
                chosen_url = delivery

        if not chosen_url:
            continue
        if chosen_w <= 0 or chosen_h <= 0:
            continue
        if max(chosen_w, chosen_h) < MIN_LONG_EDGE or min(chosen_w, chosen_h) < MIN_SHORT_EDGE:
            continue

        thumb_url = thumb if thumb.startswith("https://") else chosen_url
        area = chosen_w * chosen_h
        if best is None or area > best[0]:
            best = (area, chosen_url, thumb_url, chosen_w, chosen_h)

    if best is None:
        return None
    return best[1], best[2], best[3], best[4]


def _first_note(notes: list[dict[str, Any]], labels: set[str]) -> str:
    for note in notes:
        if not isinstance(note, dict):
            continue
        lbl = str(note.get("label") or "").strip().lower()
        val = str(note.get("content") or "").strip()
        if val and lbl in labels:
            return val
    return ""


def normalize_smithsonian_row(row: dict[str, Any]) -> RawWork | None:
    """Normalize a single Smithsonian Open Access search row into a RawWork."""
    raw_id = str(row.get("id") or "").strip()
    title = str(row.get("title") or "").strip()
    if not raw_id or not title or len(title) < 2:
        return None

    picked = _pick_cc0_media(row)
    if picked is None:
        return None
    image_url, thumb_url, width, height = picked

    content = row.get("content") or {}
    dnr = content.get("descriptiveNonRepeating") or {}
    freetext = content.get("freetext") or {}
    indexed = content.get("indexedStructured") or {}

    object_types = [str(v).strip() for v in (indexed.get("object_type") or []) if v]
    physical_desc = _first_note(freetext.get("physicalDescription") or [], {"medium", "materials", "dimensions"})
    medium = physical_desc or (object_types[0] if object_types else "Artwork")
    obj_type = object_types[0] if object_types else medium

    unit_code = str(dnr.get("unit_code") or "").strip()
    if not (_ALLOWED_TYPES_RE.search(obj_type) or _ALLOWED_TYPES_RE.search(medium)):
        return None

    artist = _first_note(freetext.get("name") or [], {"artist", "maker", "creator", "photographer", "painter", "printmaker"})
    if not artist:
        names = [str(n).strip() for n in (indexed.get("name") or []) if n]
        artist = names[0] if names else "Unknown"
    artist = re.sub(r",\s*(?:born|b\.|ca\.|active)\b.*$", "", artist, flags=re.IGNORECASE).strip() or "Unknown"
    if artist.lower() in {"unknown", "unidentified", "anonymous"}:
        artist = "Unknown"

    dates = [str(d).strip() for d in (indexed.get("date") or []) if d]
    year = _first_note(freetext.get("date") or [], {"date", "dates"}) or (dates[0] if dates else "Unknown")

    cultures = [str(c).strip() for c in (indexed.get("culture") or []) if c]
    places = [str(p).strip() for p in (indexed.get("place") or []) if p]
    topics = [str(t).strip() for t in (indexed.get("topic") or []) if t]
    description = _first_note(freetext.get("notes") or [], {"description", "summary", "label text"})

    data_source = str(dnr.get("data_source") or "").strip() or INSTITUTION_NAMES["smithsonian"]
    record_link = str(dnr.get("record_link") or dnr.get("guid") or "").strip()
    if record_link.startswith("http://"):
        record_link = "https://" + record_link[len("http://") :]
    if not record_link.startswith("https://"):
        record_link = f"https://www.si.edu/object/{raw_id}"

    attribution = f"{artist}, {title}, {year}. {data_source} (CC0 1.0)."
    subjects = [s.lower() for s in (*topics[:4], *cultures[:2], *object_types[:2]) if s]

    return RawWork(
        id=slugify_id("si", raw_id),
        title=title[:200],
        artist=artist[:120],
        year=year[:60],
        medium=medium[:160],
        object_type=obj_type[:80],
        department=unit_code[:40],
        culture=(cultures[0] if cultures else "")[:80],
        description=description[:400],
        source_institution=data_source[:140],
        institution_slug="smithsonian",
        license="CC0 1.0",
        attribution_text=attribution,
        source_url=record_link,
        image_url=image_url,
        thumb_url=thumb_url,
        width=width,
        height=height,
        raw_location=(places[0] if places else (cultures[0] if cultures else None)),
        subjects=subjects[:8],
    )


def iter_smithsonian_bulk(
    client: httpx.Client,
    *,
    api_key: str | None = None,
    rows_per_page: int = 100,
    max_pages_per_query: int = 8,
    rate_per_sec: float = 3.0,
) -> Iterator[RawWork]:
    """Stream CC0 high-resolution artworks from Smithsonian Open Access."""
    key = _resolve_api_key(api_key)
    if not key:
        logger.warning("SMITHSONIAN_API_KEY is not set; skipping smithsonian harvest.")
        return

    throttle = Throttle(rate_per_sec)
    seen: set[str] = set()

    for query in _SMITHSONIAN_QUERIES:
        for page in range(max_pages_per_query):
            params = {
                "api_key": key,
                "q": query,
                "rows": rows_per_page,
                "start": page * rows_per_page,
            }
            throttle.wait()
            payload = get_json_with_retry(client, SMITHSONIAN_SEARCH_URL, params=params)
            if not payload:
                break
            resp = payload.get("response") or {}
            rows = resp.get("rows") or []
            if not rows:
                break
            for row in rows:
                if not isinstance(row, dict):
                    continue
                rid = str(row.get("id") or "").strip()
                if not rid or rid in seen:
                    continue
                seen.add(rid)
                work = normalize_smithsonian_row(row)
                if work is not None:
                    yield work

            total = safe_int(resp.get("rowCount"))
            if len(rows) < rows_per_page or (total and (page + 1) * rows_per_page >= total):
                break


def fetch_smithsonian(
    *,
    query: str = "landscape",
    limit: int = 25,
    api_key: str | None = None,
    client: httpx.Client | None = None,
) -> list[RawWork]:
    """Fetch up to ``limit`` CC0 artworks from Smithsonian Open Access."""
    key = _resolve_api_key(api_key)
    if not key:
        logger.warning("SMITHSONIAN_API_KEY is not set; returning empty list for smithsonian.")
        return []

    owns = client is None
    http = client or build_http_client()
    out: list[RawWork] = []
    try:
        payload = get_json_with_retry(
            http,
            SMITHSONIAN_SEARCH_URL,
            params={
                "api_key": key,
                "q": f"({query}) AND painting",
                "rows": max(limit * 3, 50),
                "start": 0,
            },
        )
        for row in ((payload or {}).get("response") or {}).get("rows") or []:
            if not isinstance(row, dict):
                continue
            work = normalize_smithsonian_row(row)
            if work is not None:
                out.append(work)
                if len(out) >= limit:
                    break
    finally:
        if owns:
            http.close()
    return out
