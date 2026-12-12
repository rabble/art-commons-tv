"""NASA Image and Video Library connector (zero API key, Public Domain).

Queries ``https://images-api.nasa.gov/search?media_type=image``, resolves each
item's asset manifest (``collection.json``) to select the highest-resolution
JPEG/PNG (``~orig`` or ``~large``), reads ``metadata.json`` for verified pixel
dimensions and credit, and filters out diagrams, text slides, press conferences,
and hardware/lab documentation.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Iterator
from typing import Any
from urllib.parse import quote

import httpx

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

NASA_SEARCH_URL = "https://images-api.nasa.gov/search"

NASA_BULK_QUERIES: tuple[str, ...] = (
    "aurora earth international space station",
    "earth horizon international space station",
    "earth night lights international space station",
    "nebula hubble",
    "galaxy james webb",
    "carina nebula deep space",
    "mars panorama landscape",
    "moon earthrise lunar surface",
    "jupiter saturn cassini",
    "earth from space river delta desert",
    "milky way stars night sky",
    "solar eclipse corona",
)

_SKIP_NASA_RE = re.compile(
    r"\b("
    r"press\s+conference|news\s+conference|briefing|media\s+day|headquarters|"
    r"official\s+portrait|portrait\s+of|astronaut\s+portrait|crew\s+portrait|"
    r"diagram|infographic|schematic|chart|graph|plot|spectrum|spectra|"
    r"logo|insignia|patch|emblem|emblems|seal|certificate|award\s+ceremony|"
    r"classroom|auditorium|panel\s+discussion|signing\s+ceremony|symposium|"
    r"clean\s+room|cleanroom|assembly\s+building|test\s+stand|wind\s+tunnel|"
    r"mission\s+control|control\s+room|flight\s+director|ribbon\s+cutting|"
    r"poster|brochure|flyer|fact\s+sheet|map\s+key|annotated|labeled|"
    r"artist'?s\s+concept\s+chart|timeline|blueprint|slide\s+deck"
    r")\b",
    re.IGNORECASE,
)

_RESTRICTED_CREDIT_RE = re.compile(
    r"\b(all\s+rights\s+reserved|copyrighted|getty|reuters|associated\s+press|afp)\b",
    re.IGNORECASE,
)

_YEAR_RE = re.compile(r"\b(19\d{2}|20\d{2})\b")


def _upgrade_https(url: str) -> str:
    cleaned = (url or "").strip()
    if cleaned.startswith("http://"):
        return "https://" + cleaned[len("http://") :]
    return cleaned


def _parse_year(raw: str | None) -> str:
    if not raw:
        return "Unknown"
    m = _YEAR_RE.search(str(raw))
    return m.group(1) if m else "Unknown"


def _pick_asset_urls(assets: list[str]) -> tuple[str, str, str]:
    """Return ``(best_image_url, thumb_url, metadata_url)`` from a NASA ``collection.json`` list."""
    normalized = [_upgrade_https(a) for a in assets if isinstance(a, str) and a.strip()]
    metadata_url = next((u for u in normalized if u.lower().endswith("/metadata.json")), "")

    def _find(suffixes: tuple[str, ...]) -> str:
        for suf in suffixes:
            for u in normalized:
                low = u.lower()
                if low.endswith(suf) and u.startswith("https://"):
                    return u
        return ""

    # Prefer ~orig JPEG/PNG; if ~orig is a giant TIFF, pick ~large JPEG/PNG for fast 4K transcode.
    image_url = _find(("~orig.jpg", "~orig.jpeg", "~orig.png", "~large.jpg", "~large.jpeg", "~large.png"))
    if not image_url:
        image_url = _find(("~medium.jpg", "~medium.jpeg", "~medium.png"))

    thumb_url = _find(("~medium.jpg", "~small.jpg", "~thumb.jpg", "~large.jpg")) or image_url
    return image_url, thumb_url, metadata_url


def _extract_dimensions(meta: dict[str, Any] | None) -> tuple[int, int]:
    """Read verified width/height from NASA ``metadata.json`` EXIF/File/Composite fields."""
    if not isinstance(meta, dict):
        return 0, 0
    w = (
        safe_int(meta.get("File:ImageWidth"))
        or safe_int(meta.get("EXIF:ExifImageWidth"))
        or safe_int(meta.get("XMP:ExifImageWidth"))
        or safe_int(meta.get("EXIF:ImageWidth"))
        or safe_int(meta.get("PNG:ImageWidth"))
    )
    h = (
        safe_int(meta.get("File:ImageHeight"))
        or safe_int(meta.get("EXIF:ExifImageHeight"))
        or safe_int(meta.get("XMP:ExifImageHeight"))
        or safe_int(meta.get("EXIF:ImageHeight"))
        or safe_int(meta.get("PNG:ImageHeight"))
    )
    if (w <= 0 or h <= 0) and isinstance(meta.get("Composite:ImageSize"), str):
        m = re.match(r"^\s*(\d+)\s*[xX×]\s*(\d+)\s*$", meta["Composite:ImageSize"])
        if m:
            w, h = int(m.group(1)), int(m.group(2))
    return w, h


def _is_candidate_worthy(data: dict[str, Any]) -> bool:
    if str(data.get("media_type") or "").lower() != "image":
        return False
    title = str(data.get("title") or "").strip()
    desc = str(data.get("description") or "").strip()
    keywords = data.get("keywords") or []
    if not title or len(title) < 3:
        return False
    combined = " ".join([title, desc[:500], *(str(k) for k in keywords if k)])
    if _SKIP_NASA_RE.search(combined):
        return False
    secondary = str(data.get("secondary_creator") or "")
    if secondary and _RESTRICTED_CREDIT_RE.search(secondary):
        return False
    return True


def _build_nasa_work(
    data: dict[str, Any],
    *,
    image_url: str,
    thumb_url: str,
    width: int,
    height: int,
    meta: dict[str, Any] | None = None,
) -> RawWork | None:
    nasa_id = str(data.get("nasa_id") or "").strip()
    title = str(data.get("title") or "").strip()
    if not nasa_id or not title or not image_url.startswith("https://"):
        return None
    if max(width, height) < MIN_LONG_EDGE or min(width, height) < MIN_SHORT_EDGE:
        return None

    center = str(data.get("center") or "NASA").strip()
    photographer = str(data.get("photographer") or "").strip()
    secondary = str(data.get("secondary_creator") or "").strip()
    if meta and not photographer:
        photographer = str(meta.get("AVAIL:Photographer") or meta.get("XMP:Creator") or "").strip()
    artist = photographer or secondary or (f"NASA / {center}" if center and center.upper() != "NASA" else "NASA")
    artist = re.sub(r"\s+", " ", artist).strip()[:120] or "NASA"

    year = _parse_year(data.get("date_created"))
    description = re.sub(r"\s+", " ", str(data.get("description") or "")).strip()[:450]
    location = str(data.get("location") or "").strip() or None
    if location and len(location) > 100:
        location = None

    keywords = [str(k).strip() for k in (data.get("keywords") or []) if str(k).strip()]
    subjects = ["space_cosmos", "nasa", "astronomy"]
    for kw in keywords[:8]:
        if len(kw) <= 50 and kw.lower() not in {s.lower() for s in subjects}:
            subjects.append(kw)

    source_url = f"https://images.nasa.gov/details/{quote(nasa_id, safe='')}"
    institution = INSTITUTION_NAMES["nasa_images"]
    attribution = f"{artist}, {title}, {year}. {institution} ({center}), Public Domain."

    is_orbital = "iss" in nasa_id.lower() or "earth" in title.lower()
    medium = "Orbital Space Photography" if is_orbital else "Astronomical Space Imaging"

    return RawWork(
        id=slugify_id("nasa", nasa_id),
        title=title[:200],
        artist=artist,
        year=year,
        medium=medium,
        object_type="Photograph",
        department=center,
        description=description,
        source_institution=institution,
        institution_slug="nasa_images",
        license="Public Domain",
        attribution_text=attribution,
        source_url=source_url,
        image_url=image_url,
        thumb_url=thumb_url if thumb_url.startswith("https://") else image_url,
        width=width,
        height=height,
        raw_location=location,
        subjects=subjects[:10],
        extra={"nasa_id": nasa_id, "center": center},
    )


def _resolve_item_assets(
    client: httpx.Client,
    item: dict[str, Any],
    *,
    throttle: Throttle,
    aspect_only: str | None = None,
) -> RawWork | None:
    data_list = item.get("data") or []
    if not data_list or not isinstance(data_list[0], dict):
        return None
    data = data_list[0]
    if not _is_candidate_worthy(data):
        return None

    manifest_href = _upgrade_https(str(item.get("href") or ""))
    if not manifest_href.startswith("https://"):
        return None

    throttle.wait()
    resp = request_with_retry(client, manifest_href, timeout=20.0)
    if resp is None:
        return None
    try:
        assets = resp.json()
    except ValueError:
        return None
    if not isinstance(assets, list):
        return None

    image_url, thumb_url, metadata_url = _pick_asset_urls(assets)
    if not image_url:
        return None

    meta: dict[str, Any] | None = None
    width = 0
    height = 0
    if metadata_url:
        throttle.wait()
        try:
            meta = get_json_with_retry(client, metadata_url, timeout=15.0)
        except Exception:
            meta = None
        width, height = _extract_dimensions(meta)

    if max(width, height) < MIN_LONG_EDGE or min(width, height) < MIN_SHORT_EDGE:
        return None
    if aspect_only is not None and classify_aspect(width, height) != aspect_only:
        return None

    return _build_nasa_work(
        data,
        image_url=image_url,
        thumb_url=thumb_url,
        width=width,
        height=height,
        meta=meta,
    )


def iter_nasa_bulk(
    client: httpx.Client,
    *,
    queries: tuple[str, ...] = NASA_BULK_QUERIES,
    page_size: int = 50,
    max_pages_per_query: int = 3,
    rate_per_sec: float = 4.0,
    aspect_only: str | None = None,
) -> Iterator[RawWork]:
    """Stream verified high-res Public Domain NASA space & Earth photographs."""
    throttle = Throttle(rate_per_sec)
    seen_ids: set[str] = set()

    for query in queries:
        for page in range(1, max_pages_per_query + 1):
            throttle.wait()
            try:
                payload = get_json_with_retry(
                    client,
                    NASA_SEARCH_URL,
                    params={
                        "q": query,
                        "media_type": "image",
                        "page": str(page),
                        "page_size": str(page_size),
                    },
                    timeout=25.0,
                )
            except Exception as exc:
                logger.warning("NASA search %r page %d failed: %s", query, page, exc)
                break
            if not payload:
                break
            items = (payload.get("collection") or {}).get("items") or []
            if not items:
                break
            for item in items:
                if not isinstance(item, dict):
                    continue
                data_list = item.get("data") or []
                nasa_id = str(data_list[0].get("nasa_id") or "") if data_list and isinstance(data_list[0], dict) else ""
                if not nasa_id or nasa_id in seen_ids:
                    continue
                seen_ids.add(nasa_id)
                try:
                    work = _resolve_item_assets(client, item, throttle=throttle, aspect_only=aspect_only)
                except Exception as exc:
                    logger.debug("NASA item %s failed: %s", nasa_id, exc)
                    continue
                if work is not None:
                    yield work
            if len(items) < page_size:
                break


def fetch_nasa(
    query: str = "nebula hubble",
    *,
    limit: int = 25,
    client: httpx.Client | None = None,
) -> list[RawWork]:
    """Fetch up to ``limit`` high-res Public Domain NASA space/Earth images."""
    owns = client is None
    http = client or build_http_client()
    out: list[RawWork] = []
    try:
        for work in iter_nasa_bulk(http, queries=(query,), max_pages_per_query=2):
            out.append(work)
            if len(out) >= limit:
                break
    finally:
        if owns:
            http.close()
    return out
