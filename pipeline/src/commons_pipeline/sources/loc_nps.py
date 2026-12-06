"""Library of Congress & U.S. National Park Service Public Domain connectors."""

from __future__ import annotations

import re
import time
from collections.abc import Callable, Iterator
from typing import Any

import httpx

from commons_pipeline.models import RawWork, slugify_id
from commons_pipeline.sources import build_http_client, get_json, safe_int
from commons_pipeline.sources.bulk import BULK_QUERIES, Throttle, get_json_with_retry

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


def _extract_nps_park_name(item: dict[str, Any]) -> str | None:
    direct = str(item.get("parkName") or item.get("location") or "").strip()
    if direct:
        return direct
    units = item.get("NPSUnits")
    if isinstance(units, list):
        title_lower = str(item.get("Title") or item.get("title") or "").lower()
        park_units: list[str] = []
        candidates: list[str] = []
        for unit in units:
            if not isinstance(unit, dict):
                continue
            name = str(unit.get("Name") or "").strip()
            if not name:
                continue
            # Prefer a unit whose core name appears in the asset title (e.g. "Grand Canyon")
            core = re.sub(
                r"\s+(?:national\s+(?:park|monument|preserve|seashore|lakeshore|recreation\s+area|historical\s+park)).*$",
                "",
                name,
                flags=re.IGNORECASE,
            ).strip().lower()
            if core and len(core) >= 4 and core in title_lower:
                return name
            unit_type = str(unit.get("Type") or "").lower()
            if any(k in unit_type for k in ("park", "monument", "preserve", "seashore", "lakeshore", "recreation")):
                park_units.append(name)
            elif "program" not in name.lower() and "division" not in name.lower():
                candidates.append(name)
        if park_units:
            return park_units[0]
        if candidates:
            return candidates[0]
    return None


def _extract_nps_date(item: dict[str, Any]) -> str:
    raw = item.get("date")
    if isinstance(raw, str) and raw.strip():
        return raw.strip()
    icd = item.get("ImageCreateDate")
    if isinstance(icd, dict):
        text = str(icd.get("Text") or icd.get("Date") or "").strip()
        if text:
            m = re.search(r"\b(1[89]\d{2}|20\d{2})\b", text)
            return m.group(1) if m else text
    elif isinstance(icd, str) and icd.strip():
        return icd.strip()
    return "Unknown"


def normalize_nps_item(item: dict[str, Any]) -> RawWork | None:
    """Normalize an NPS NPGallery asset, strictly skipping non-PD contributor items."""
    if isinstance(item.get("Asset"), dict):
        item = item["Asset"]

    if item.get("isPublicDomain") is False:
        return None

    primary_type = str(item.get("PrimaryType") or "").strip().lower()
    if primary_type and primary_type != "image":
        return None

    constraints = item.get("ConstraintsInformation")
    constraint_text = (
        str(constraints.get("Constraint") or "").strip()
        if isinstance(constraints, dict)
        else ""
    )

    rights_parts = [
        constraint_text,
        str(item.get("Copyright") or "").strip(),
        *(
            str(item.get(field) or "").strip()
            for field in ("license", "rights", "usageConstraints", "copyright")
        ),
    ]
    rights_text = " | ".join(part for part in rights_parts if part)
    if not _is_verified_public_domain(rights_text):
        return None

    guid = str(item.get("AssetID") or item.get("guid") or item.get("id") or "").strip()
    title = str(item.get("Title") or item.get("title") or "").strip()
    if not guid or not title:
        return None

    image_url = str(item.get("assetUrl") or f"https://npgallery.nps.gov/GetAsset/{guid}").strip()
    thumb_url = str(item.get("thumbUrl") or image_url).strip()
    source_url = str(item.get("detailUrl") or f"https://npgallery.nps.gov/AssetDetail/{guid}").strip()
    if not image_url.startswith("https://") or not source_url.startswith("https://"):
        return None

    artist = (
        str(item.get("creator") or item.get("PhotoCredit") or "National Park Service").strip()
        or "National Park Service"
    )
    credit = str(item.get("credit") or item.get("PhotoCredit") or "National Park Service").strip()
    year = _extract_nps_date(item)
    park_name = _extract_nps_park_name(item)

    attribution = f"{artist} / {credit}, Public Domain."
    raw_keywords = item.get("keywords") or item.get("Keywords") or []
    subjects = [str(s).strip() for s in raw_keywords if s]
    if park_name:
        subjects.append(park_name)

    return RawWork(
        id=slugify_id("nps", guid),
        title=title,
        artist=artist,
        year=year,
        medium=str(item.get("medium") or "Digital photograph").strip(),
        object_type="Photograph",
        description=str(item.get("Description") or item.get("AltText") or "").strip(),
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
    q = query.strip() or "landscape"
    try:
        payload = get_json(
            http,
            NPS_SEARCH_URL,
            params={
                "Title": q,
                "PrimaryType": "image",
                "PageSize": limit,
                "q": q,
                "limit": limit,
            },
        )
    finally:
        if owns_client:
            http.close()

    rows = (
        payload.get("Results")
        or payload.get("items")
        or payload.get("results")
        or payload.get("data")
        or []
    )
    works: list[RawWork] = []
    for item in rows[:limit]:
        if isinstance(item, dict):
            normalized = normalize_nps_item(item)
            if normalized is not None:
                works.append(normalized)
    return works


# --------------------------------------------------------------------------- bulk


def _loc_item_key(item: dict[str, Any]) -> str:
    key = item.get("id") or item.get("url") or item.get("title") or ""
    return str(key).strip()


def _loc_has_next_page(payload: dict[str, Any]) -> bool:
    """Best-effort read of LOC pagination; unknown shapes defer to the other guards."""
    for key in ("pages", "pagination"):
        block = payload.get(key)
        if isinstance(block, dict) and "next" in block:
            return bool(block.get("next"))
    return True


def iter_loc_bulk(
    client: httpx.Client,
    *,
    queries: tuple[str, ...] = BULK_QUERIES,
    page_size: int = 100,
    max_pages_per_query: int = 50,
    requests_per_second: float = 1.0,
    sleep: Callable[[float], None] = time.sleep,
) -> Iterator[RawWork]:
    """Page LOC Prints & Photographs search (``sp`` = 1-based page) for each query.

    A query stops on an empty page, a page with no unseen results, an explicit
    ``next: null`` in the pagination block, or ``max_pages_per_query``.
    """
    throttle = Throttle(requests_per_second, sleep=sleep)
    for query in queries:
        seen_keys: set[str] = set()
        for page in range(1, max_pages_per_query + 1):
            throttle.wait()
            payload = get_json_with_retry(
                client,
                LOC_SEARCH_URL,
                params={"fo": "json", "q": query, "c": page_size, "sp": page},
                sleep=sleep,
            )
            payload = payload or {}
            rows = [item for item in payload.get("results") or [] if isinstance(item, dict)]
            fresh = [item for item in rows if _loc_item_key(item) not in seen_keys]
            if not fresh:
                break
            for item in fresh:
                seen_keys.add(_loc_item_key(item))
                work = normalize_loc_item(item)
                if work is not None:
                    yield work
            if not _loc_has_next_page(payload):
                break


def iter_nps_bulk(
    client: httpx.Client,
    *,
    queries: tuple[str, ...] = BULK_QUERIES,
    page_size: int = 100,
    max_pages_per_query: int = 200,
    requests_per_second: float = 2.0,
    sleep: Callable[[float], None] = time.sleep,
) -> Iterator[RawWork]:
    """Page NPGallery title search (``Page`` = 1-based) for each query, images only.

    NPGallery clamps an out-of-range ``Page`` to the last page instead of returning an
    empty list, so paging stops at ``PageCount`` (and on an empty or all-seen page).
    """
    throttle = Throttle(requests_per_second, sleep=sleep)
    for query in queries:
        seen_keys: set[str] = set()
        for page in range(1, max_pages_per_query + 1):
            throttle.wait()
            payload = get_json_with_retry(
                client,
                NPS_SEARCH_URL,
                params={
                    "Title": query,
                    "PrimaryType": "image",
                    "PageSize": page_size,
                    "Page": page,
                },
                sleep=sleep,
            )
            payload = payload or {}
            rows = [item for item in payload.get("Results") or [] if isinstance(item, dict)]
            fresh = []
            for item in rows:
                asset = item.get("Asset") if isinstance(item.get("Asset"), dict) else item
                key = str(asset.get("AssetID") or asset.get("guid") or asset.get("id") or "")
                if key and key not in seen_keys:
                    seen_keys.add(key)
                    fresh.append(item)
            if not fresh:
                break
            for item in fresh:
                work = normalize_nps_item(item)
                if work is not None:
                    yield work
            page_count = safe_int(payload.get("PageCount"), default=-1)
            if page_count >= 0 and page >= page_count:
                break
