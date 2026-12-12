"""Japan Search Cross-Search API connector (zero API key, strict open-license filter).

Queries ``https://jpsearch.go.jp/api/item/search/jps-cross`` strictly filtered to
open licenses (``cc0``, ``pdm``, ``ccby``, ``ccbysa``, ``ccbync``, ``ccbyncsa`` —
never ``-ND`` or in-copyright), resolving full-resolution IIIF canvases (e.g.
National Diet Library) and museum high-resolution images across Japanese cultural
collections.
"""

from __future__ import annotations

import io
import logging
import re
from collections.abc import Iterator
from typing import Any

import httpx
from PIL import Image, UnidentifiedImageError

from commons_pipeline.curate import classify_aspect
from commons_pipeline.models import INSTITUTION_NAMES, RawWork, slugify_id
from commons_pipeline.sources import build_http_client, safe_int
from commons_pipeline.sources.bulk import (
    MIN_LONG_EDGE,
    MIN_SHORT_EDGE,
    Throttle,
    get_json_with_retry,
    request_with_retry,
)

logger = logging.getLogger(__name__)

JAPAN_SEARCH_API_URL = "https://jpsearch.go.jp/api/item/search/jps-cross"
JPS_MAX_EDGE = 3840

# Strictly allow open/non-commercial licenses without NoDerivatives (-ND)
JPS_RIGHTS_MAP: dict[str, str] = {
    "cc0": "CC0 1.0",
    "pdm": "Public Domain",
    "ccby": "CC-BY 4.0",
    "ccbysa": "CC-BY-SA 4.0",
    "ccbync": "CC-BY-NC 4.0",
    "ccbyncsa": "CC-BY-NC-SA 4.0",
}

# Queries prioritizing naturally widescreen/scenic Japanese art (screens, ukiyo-e, ink, photography)
JAPAN_SEARCH_QUERIES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("屏風", ("east_asian_ink", "byobu", "folding screen", "japanese art")),
    ("浮世絵 風景", ("ukiyo_e", "landscapes", "japanese art")),
    ("絵巻", ("east_asian_ink", "handscroll", "japanese art")),
    ("山水", ("east_asian_ink", "landscapes", "japanese art")),
    ("名所 浮世絵", ("ukiyo_e", "landscapes", "japanese art")),
    ("花鳥 屏風", ("east_asian_ink", "botanical", "wildlife", "japanese art")),
    ("古写真 風景", ("photography", "landscapes", "historical photography")),
    ("日本画 風景", ("east_asian_ink", "landscapes", "painting")),
)

_IIIF_FULL_RE = re.compile(r"^(https?://.+)/full/[^/]+/\d+/default\.(?:jpg|jpeg|png)$", re.IGNORECASE)
_YEAR_RE = re.compile(r"\b(1[0-9]{3}|20[0-2]\d)\b")
_SKIP_JPS_RE = re.compile(
    r"(目録|文書|書簡|証文|記録|台帳|新聞|官報|統計|名簿|論文|報告書|地図一覧|表紙|奥付|見返し|"
    r"text\s+page|catalog|ledger|receipt|document|letter)",
    re.IGNORECASE,
)


def _upgrade_https(url: str) -> str:
    cleaned = (url or "").strip()
    if cleaned.startswith("http://"):
        return "https://" + cleaned[len("http://") :]
    return cleaned


def _first_str(val: Any) -> str:
    if isinstance(val, list):
        for entry in val:
            s = str(entry or "").strip()
            if s:
                return s
        return ""
    return str(val or "").strip()


def _map_jps_license(rights_code: Any) -> str | None:
    if not rights_code:
        return None
    if isinstance(rights_code, list):
        for code in rights_code:
            mapped = _map_jps_license(code)
            if mapped:
                return mapped
        return None
    key = re.sub(r"[^a-z0-9]", "", str(rights_code).strip().lower())
    return JPS_RIGHTS_MAP.get(key)


def _resolve_jps_image(
    client: httpx.Client,
    common: dict[str, Any],
    *,
    throttle: Throttle,
    aspect_only: str | None = None,
) -> tuple[str, str, int, int] | None:
    """Resolve best >=1600px image URL, thumb URL, and exact pixel dimensions for one JPS item."""
    contents_urls = [u for u in (common.get("contentsUrl") or []) if isinstance(u, str) and u.strip()]
    thumb_urls = [u for u in (common.get("thumbnailUrl") or []) if isinstance(u, str) and u.strip()]
    candidates = [*contents_urls, *thumb_urls]
    if not candidates:
        return None

    # 1. IIIF path (National Diet Library, Kyoto/Tokyo museums, etc.): fast info.json lookup!
    for raw in candidates:
        url = _upgrade_https(raw)
        m = _IIIF_FULL_RE.match(url)
        if not m:
            continue
        iiif_base = m.group(1)
        info_url = f"{iiif_base}/info.json"
        throttle.wait()
        try:
            info = get_json_with_retry(client, info_url, timeout=15.0)
        except Exception:
            continue
        if not info:
            continue
        w = safe_int(info.get("width"))
        h = safe_int(info.get("height"))
        if max(w, h) < MIN_LONG_EDGE or min(w, h) < MIN_SHORT_EDGE:
            return None
        if aspect_only is not None and classify_aspect(w, h) != aspect_only:
            return None
        if max(w, h) > JPS_MAX_EDGE:
            scale = JPS_MAX_EDGE / max(w, h)
            out_w = JPS_MAX_EDGE if w >= h else max(1, round(w * scale))
            out_h = JPS_MAX_EDGE if h > w else max(1, round(h * scale))
            image_url = f"{iiif_base}/full/!{JPS_MAX_EDGE},{JPS_MAX_EDGE}/0/default.jpg"
        else:
            out_w, out_h = w, h
            image_url = f"{iiif_base}/full/full/0/default.jpg"
        thumb_url = f"{iiif_base}/full/480,/0/default.jpg"
        return image_url, thumb_url, out_w, out_h

    # 2. Direct high-res museum URL (e.g. Tokyo Fuji Art Museum source WebP, ColBase, JMapps)
    raw_primary = _upgrade_https(contents_urls[0]) if contents_urls else ""
    if not raw_primary.startswith("https://"):
        return None
    # Skip tiny ColBase slideshow_s unless we upgrade or verify dimensions
    probe_urls = [raw_primary]
    if "/slideshow_s/" in raw_primary:
        probe_urls.insert(0, raw_primary.replace("/slideshow_s/", "/slideshow_l/"))

    raw_thumb = _upgrade_https(thumb_urls[0]) if thumb_urls else raw_primary
    for candidate_url in probe_urls:
        throttle.wait()
        try:
            resp = request_with_retry(client, candidate_url, timeout=20.0)
        except Exception:
            continue
        if resp is None or not resp.content:
            continue
        try:
            with Image.open(io.BytesIO(resp.content)) as img:
                w, h = img.size
        except (UnidentifiedImageError, OSError, ValueError):
            continue
        if max(w, h) < MIN_LONG_EDGE or min(w, h) < MIN_SHORT_EDGE:
            continue
        if aspect_only is not None and classify_aspect(w, h) != aspect_only:
            return None
        thumb = raw_thumb if raw_thumb.startswith("https://") else candidate_url
        return candidate_url, thumb, w, h

    return None


def parse_jps_item(
    item: dict[str, Any],
    *,
    image_url: str,
    thumb_url: str,
    width: int,
    height: int,
    extra_subjects: tuple[str, ...] = (),
) -> RawWork | None:
    """Convert one Japan Search item + resolved image metadata into a RawWork."""
    common = item.get("common") or {}
    item_id = str(item.get("id") or common.get("id") or "").strip()
    title = re.sub(r"\s+", " ", _first_str(common.get("title"))).strip()
    if not item_id or not title or len(title) < 2:
        return None
    if _SKIP_JPS_RE.search(title):
        return None

    canonical_license = _map_jps_license(common.get("contentsRightsType"))
    if canonical_license is None:
        return None

    if not image_url.startswith("https://"):
        return None
    if max(width, height) < MIN_LONG_EDGE or min(width, height) < MIN_SHORT_EDGE:
        return None

    link_url = _upgrade_https(_first_str(common.get("linkUrl")))
    source_url = link_url if link_url.startswith("https://") else f"https://jpsearch.go.jp/item/{item_id}"

    artist = _first_str(common.get("contributor")) or _first_str(common.get("ownerOrg")) or "Unknown"
    artist = re.sub(r"\s+", " ", artist).strip()[:120] or "Unknown"

    temporal = _first_str(common.get("temporal")) or _first_str(common.get("description"))
    year_m = _YEAR_RE.search(temporal)
    year = year_m.group(1) if year_m else "Unknown"

    description = re.sub(r"\s+", " ", _first_str(common.get("description"))).strip()[:400]
    provider = _first_str(common.get("ownerOrg")) or _first_str(common.get("provider")) or "Japan Search"
    institution = INSTITUTION_NAMES["japan_search"]
    attribution = f"{artist}, {title[:140]} ({year}). {provider} via {institution}, {canonical_license}."

    subjects = ["japanese art", "japan search", *extra_subjects]
    is_photo = "写真" in title or "photo" in " ".join(extra_subjects).lower()
    medium = "Historical Photography" if is_photo else "Japanese Painting & Print"
    object_type = "Photograph" if is_photo else "Painting"

    return RawWork(
        id=slugify_id("jps", item_id),
        title=title[:200],
        artist=artist,
        year=year,
        medium=medium,
        object_type=object_type,
        culture="Japanese",
        description=description,
        source_institution=institution,
        institution_slug="japan_search",
        license=canonical_license,
        attribution_text=attribution,
        source_url=source_url,
        image_url=image_url,
        thumb_url=thumb_url if thumb_url.startswith("https://") else image_url,
        width=width,
        height=height,
        subjects=list(dict.fromkeys(subjects))[:10],
        extra={"jps_id": item_id, "database": common.get("database"), "provider": provider},
    )


def iter_japan_search_bulk(
    client: httpx.Client,
    *,
    queries: tuple[tuple[str, tuple[str, ...]], ...] = JAPAN_SEARCH_QUERIES,
    rights_filters: tuple[str, ...] = ("cc0", "pdm", "ccby", "ccbysa", "ccbync", "ccbyncsa"),
    page_size: int = 40,
    max_pages_per_query: int = 2,
    rate_per_sec: float = 3.0,
    aspect_only: str | None = None,
) -> Iterator[RawWork]:
    """Stream strictly open-licensed Japanese art & historical photography from Japan Search."""
    throttle = Throttle(rate_per_sec)
    seen_ids: set[str] = set()

    # Prioritize CC0, PDM, and CC-BY across each visual topic query
    for query, extra_subjects in queries:
        for rights in rights_filters:
            for page in range(max_pages_per_query):
                offset = page * page_size
                throttle.wait()
                try:
                    payload = get_json_with_retry(
                        client,
                        JAPAN_SEARCH_API_URL,
                        params={
                            "keyword": query,
                            "size": str(page_size),
                            "from": str(offset),
                            "f-contents": "thumb",
                            "f-rights": rights,
                        },
                        timeout=25.0,
                    )
                except Exception as exc:
                    logger.warning("Japan Search query=%r rights=%s offset=%d failed: %s", query, rights, offset, exc)
                    break
                if not payload:
                    break
                items = payload.get("list") or []
                if not items:
                    break
                for item in items:
                    if not isinstance(item, dict):
                        continue
                    item_id = str(item.get("id") or "").strip()
                    if not item_id or item_id in seen_ids:
                        continue
                    seen_ids.add(item_id)
                    common = item.get("common") or {}
                    if _map_jps_license(common.get("contentsRightsType")) is None:
                        continue
                    title = _first_str(common.get("title"))
                    if not title or _SKIP_JPS_RE.search(title):
                        continue
                    resolved = _resolve_jps_image(
                        client,
                        common,
                        throttle=throttle,
                        aspect_only=aspect_only,
                    )
                    if resolved is None:
                        continue
                    img_url, thumb_url, w, h = resolved
                    work = parse_jps_item(
                        item,
                        image_url=img_url,
                        thumb_url=thumb_url,
                        width=w,
                        height=h,
                        extra_subjects=extra_subjects,
                    )
                    if work is not None:
                        yield work
                if len(items) < page_size:
                    break


def fetch_japan_search(
    query: str = "屏風",
    *,
    limit: int = 25,
    client: httpx.Client | None = None,
) -> list[RawWork]:
    """Fetch up to ``limit`` open-license Japanese art items from Japan Search."""
    owns = client is None
    http = client or build_http_client()
    out: list[RawWork] = []
    try:
        for work in iter_japan_search_bulk(
            http,
            queries=((query, ("japanese art",)),),
            rights_filters=("cc0", "pdm", "ccby"),
            max_pages_per_query=1,
        ):
            out.append(work)
            if len(out) >= limit:
                break
    finally:
        if owns:
            http.close()
    return out
