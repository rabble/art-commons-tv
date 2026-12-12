"""Wellcome Collection Images API v2 connector (zero API key, CC0 / PDM / CC-BY).

Queries ``https://api.wellcomecollection.org/catalogue/v2/images`` filtered to
open licenses (``cc0``, ``pdm``, ``cc-by``), uses the search result's
``aspectRatio`` to skip non-matching ratios before calling IIIF ``info.json``,
and requests 4K-capped IIIF JPEGs for crisp botanical plates, vintage maps,
astronomical charts, and global natural history illustrations.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Iterator
from typing import Any

import httpx

from commons_pipeline.curate import classify_aspect, normalize_license
from commons_pipeline.models import INSTITUTION_NAMES, RawWork, slugify_id
from commons_pipeline.sources import build_http_client, safe_int
from commons_pipeline.sources.bulk import (
    MIN_LONG_EDGE,
    MIN_SHORT_EDGE,
    Throttle,
    get_json_with_retry,
)

logger = logging.getLogger(__name__)

WELLCOME_IMAGES_URL = "https://api.wellcomecollection.org/catalogue/v2/images"
WELLCOME_MAX_EDGE = 3840

WELLCOME_BULK_QUERIES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("botanical flower plant illustration", ("botanical", "natural history", "illustration")),
    ("astronomical constellation star celestial map", ("space_cosmos", "astronomy", "vintage map")),
    ("vintage map cartography world atlas", ("architecture", "cartography", "landscape")),
    ("bird butterfly animal natural history plate", ("wildlife", "natural history", "illustration")),
    ("landscape painting engraving panorama", ("landscapes", "print", "historic")),
    ("japanese woodblock ukiyo-e print", ("ukiyo_e", "japanese art", "print")),
    ("architecture temple cathedral bridge engraving", ("architecture", "historic", "engraving")),
    ("seascape ship harbour ocean map", ("seascapes", "maritime", "engraving")),
)

_SKIP_WELLCOME_RE = re.compile(
    r"\b("
    r"title\s+page|frontispiece|table\s+of\s+contents|index\s+page|book\s+cover|"
    r"spine|binding|letter\s+from|correspondence|receipt|invoice|advertisement|"
    r"poster\s+for|pamphlet|leaflet|prescription|medical\s+instrument|surgical|"
    r"skeleton|skull|autopsy|pathology|disease|ulcer|tumour|tumor|lesion|wound|"
    r"syringe|hospital\s+ward|x-ray|radiograph|micrograph"
    r")\b",
    re.IGNORECASE,
)

_YEAR_RE = re.compile(r"\b(1[4-9]\d{2}|20\d{2})\b")


def _license_from_location(loc: dict[str, Any]) -> str | None:
    lic = loc.get("license") or {}
    lic_id = str(lic.get("id") or "").strip().lower()
    if lic_id == "cc0":
        return "CC0 1.0"
    if lic_id == "pdm":
        return "Public Domain"
    if lic_id == "cc-by":
        return "CC-BY 4.0"
    if lic_id == "cc-by-sa":
        return "CC-BY-SA 4.0"
    if lic_id == "cc-by-nc":
        return "CC-BY-NC 4.0"
    if lic_id == "cc-by-nc-sa":
        return "CC-BY-NC-SA 4.0"
    return normalize_license(str(lic.get("url") or lic.get("label") or ""))


def _iiif_base_from_info(info_url: str) -> str:
    cleaned = info_url.strip()
    if cleaned.endswith("/info.json"):
        return cleaned[: -len("/info.json")]
    return cleaned.rstrip("/")


def _scaled_iiif_dimensions(width: int, height: int, max_edge: int = WELLCOME_MAX_EDGE) -> tuple[str, int, int]:
    long_edge = max(width, height)
    if long_edge > max_edge:
        scale = max_edge / long_edge
        w = max_edge if width >= height else max(1, round(width * scale))
        h = max_edge if height > width else max(1, round(height * scale))
        return f"!{max_edge},{max_edge}", w, h
    return "full", width, height


def parse_wellcome_result(
    item: dict[str, Any],
    *,
    width: int,
    height: int,
    extra_subjects: tuple[str, ...] = (),
) -> RawWork | None:
    """Build a RawWork from a Wellcome Catalogue v2 image result and verified IIIF dimensions."""
    img_id = str(item.get("id") or "").strip()
    source = item.get("source") or {}
    work_id = str(source.get("id") or "").strip()
    title = re.sub(r"\s+", " ", str(source.get("title") or "")).strip()
    if not img_id or not work_id or not title or len(title) < 3:
        return None
    if _SKIP_WELLCOME_RE.search(title):
        return None

    locations = item.get("locations") or []
    chosen_loc: dict[str, Any] | None = None
    canonical_license: str | None = None
    for loc in locations:
        if not isinstance(loc, dict):
            continue
        url = str(loc.get("url") or "")
        if "iiif.wellcomecollection.org/image/" not in url:
            continue
        lic = _license_from_location(loc)
        if lic is not None:
            chosen_loc = loc
            canonical_license = lic
            break
    if chosen_loc is None or canonical_license is None:
        return None

    if max(width, height) < MIN_LONG_EDGE or min(width, height) < MIN_SHORT_EDGE:
        return None

    iiif_base = _iiif_base_from_info(str(chosen_loc["url"]))
    size_seg, out_w, out_h = _scaled_iiif_dimensions(width, height)
    image_url = f"{iiif_base}/full/{size_seg}/0/default.jpg"
    thumb_url = f"{iiif_base}/full/480,/0/default.jpg"
    source_url = f"https://wellcomecollection.org/works/{work_id}"

    credit = str(chosen_loc.get("credit") or "Wellcome Collection").strip()
    year_m = _YEAR_RE.search(title)
    year = year_m.group(1) if year_m else "Unknown"

    institution = INSTITUTION_NAMES["wellcome"]
    attribution = f"{title[:150]}. {credit}, {canonical_license}."

    subjects = ["wellcome", "historical illustration", *extra_subjects]
    return RawWork(
        id=slugify_id("wellcome", img_id),
        title=title[:200],
        artist=credit[:120],
        year=year,
        medium="Archival Illustration & Print",
        object_type="Print",
        source_institution=institution,
        institution_slug="wellcome",
        license=canonical_license,
        attribution_text=attribution,
        source_url=source_url,
        image_url=image_url,
        thumb_url=thumb_url,
        width=out_w,
        height=out_h,
        subjects=list(dict.fromkeys(subjects))[:10],
        extra={"wellcome_image_id": img_id, "wellcome_work_id": work_id},
    )


def _aspect_matches_hint(aspect_ratio: Any, aspect_only: str | None) -> bool:
    if aspect_only is None or aspect_ratio is None:
        return True
    try:
        ratio = float(aspect_ratio)
    except (TypeError, ValueError):
        return True
    if ratio <= 0:
        return True
    if aspect_only == "widescreen":
        return 1.44 <= ratio <= 2.22
    if aspect_only == "portrait":
        return ratio < 1.02
    if aspect_only == "standard":
        return 0.98 <= ratio <= 1.48
    return True


def iter_wellcome_bulk(
    client: httpx.Client,
    *,
    queries: tuple[tuple[str, tuple[str, ...]], ...] = WELLCOME_BULK_QUERIES,
    page_size: int = 100,
    max_pages_per_query: int = 3,
    rate_per_sec: float = 4.0,
    aspect_only: str | None = None,
) -> Iterator[RawWork]:
    """Stream open-license 4K IIIF illustrations, botanical plates, and charts from Wellcome."""
    throttle = Throttle(rate_per_sec)
    seen_ids: set[str] = set()

    for query, extra_subjects in queries:
        for page in range(1, max_pages_per_query + 1):
            throttle.wait()
            try:
                payload = get_json_with_retry(
                    client,
                    WELLCOME_IMAGES_URL,
                    params={
                        "query": query,
                        "locations.license": "cc0,pdm,cc-by",
                        "pageSize": str(page_size),
                        "page": str(page),
                    },
                    timeout=25.0,
                )
            except Exception as exc:
                logger.warning("Wellcome query %r page %d failed: %s", query, page, exc)
                break
            if not payload:
                break
            results = payload.get("results") or []
            if not results:
                break
            for item in results:
                if not isinstance(item, dict):
                    continue
                img_id = str(item.get("id") or "").strip()
                if not img_id or img_id in seen_ids:
                    continue
                seen_ids.add(img_id)
                if not _aspect_matches_hint(item.get("aspectRatio"), aspect_only):
                    continue
                title = str((item.get("source") or {}).get("title") or "")
                if not title or _SKIP_WELLCOME_RE.search(title):
                    continue
                info_url = ""
                for loc in item.get("locations") or []:
                    if isinstance(loc, dict) and "iiif.wellcomecollection.org/image/" in str(loc.get("url") or ""):
                        if _license_from_location(loc) is not None:
                            info_url = str(loc["url"])
                            break
                if not info_url:
                    continue
                throttle.wait()
                try:
                    info = get_json_with_retry(client, info_url, timeout=15.0)
                except Exception as exc:
                    logger.debug("Wellcome info.json %s failed: %s", info_url, exc)
                    continue
                if not info:
                    continue
                w = safe_int(info.get("width"))
                h = safe_int(info.get("height"))
                if max(w, h) < MIN_LONG_EDGE or min(w, h) < MIN_SHORT_EDGE:
                    continue
                if aspect_only is not None and classify_aspect(w, h) != aspect_only:
                    continue
                work = parse_wellcome_result(item, width=w, height=h, extra_subjects=extra_subjects)
                if work is not None:
                    yield work
            if len(results) < page_size:
                break


def fetch_wellcome(
    query: str = "botanical flower plant illustration",
    *,
    limit: int = 25,
    client: httpx.Client | None = None,
) -> list[RawWork]:
    """Fetch up to ``limit`` open-license IIIF works from the Wellcome Collection."""
    owns = client is None
    http = client or build_http_client()
    out: list[RawWork] = []
    try:
        for work in iter_wellcome_bulk(http, queries=((query, ("botanical",)),), max_pages_per_query=2):
            out.append(work)
            if len(out) >= limit:
                break
    finally:
        if owns:
            http.close()
    return out
