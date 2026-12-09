"""Standalone NASA Image and Video Library public-domain art photography adapter."""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Any
from urllib.parse import quote

import httpx
from pydantic import BaseModel, Field

from commons_pipeline.models import slugify_id
from commons_pipeline.sources import build_http_client, get_json, safe_int

NASA_SEARCH_URL = "https://images-api.nasa.gov/search"
NASA_DETAILS_BASE_URL = "https://images.nasa.gov/details"
NASA_SOURCE_INSTITUTION = "NASA Image and Video Library"
NASA_INSTITUTION_SLUG = "nasa"
NASA_LICENSE = "PD"

NASA_CURATED_QUERIES: tuple[str, ...] = (
    "james webb nebula",
    "hubble galaxy nebula",
    "earth from orbit",
    "apollo earthrise moon",
    "aurora international space station",
    "saturn cassini rings",
    "mars landscape perseverance",
)

_YEAR_RE = re.compile(r"\b(19\d{2}|20\d{2})\b")
_IMAGE_EXT_RE = re.compile(r"\.(?:jpe?g|png|webp)(?:\?.*)?$", re.IGNORECASE)
_NO_COPYRIGHT_RE = re.compile(r"\bno\s+(?:known\s+)?copyright\b", re.IGNORECASE)
_COPYRIGHT_RESTRICTED_RE = re.compile(
    r"(©|\b("
    r"copyright|all\s+rights\s+reserved|permission\s+required|"
    r"getty\s+images|reuters|associated\s+press|shutterstock|alamy|proprietary"
    r")\b)",
    re.IGNORECASE,
)
_NON_WALL_ART_RE = re.compile(
    r"\b("
    r"logo|insignia|mission\s+patch|press\s+conference|infographic|schematic|diagram"
    r")\b",
    re.IGNORECASE,
)
_ORBITAL_HINT_RE = re.compile(
    r"\b(earth|orbit|orbital|iss|international\s+space\s+station|aurora|apollo|earthrise)\b",
    re.IGNORECASE,
)


class RawArtwork(BaseModel):
    """Normalized public-domain artwork candidate returned by the standalone NASA adapter."""

    id: str = Field(pattern=r"^[a-z0-9-]+$")
    title: str = Field(min_length=1)
    artist: str = "NASA"
    year: str = "Unknown"
    medium: str = "Space photography"
    object_type: str = "Photograph"
    description: str = ""
    source_institution: str = NASA_SOURCE_INSTITUTION
    institution_slug: str = NASA_INSTITUTION_SLUG
    license: str = NASA_LICENSE
    attribution_text: str = ""
    source_url: str = Field(pattern=r"^https://")
    image_url: str = Field(pattern=r"^https://")
    thumb_url: str = Field(pattern=r"^https://")
    width: int = 0
    height: int = 0
    raw_location: str | None = None
    subjects: list[str] = Field(default_factory=list)
    extra: dict[str, Any] = Field(default_factory=dict)


def _normalize_nasa_https(raw_url: Any) -> str:
    url = str(raw_url or "").strip()
    if url.startswith("http://images-assets.nasa.gov/"):
        return "https://" + url[len("http://") :]
    return url


def _has_copyright_restriction(meta: dict[str, Any]) -> bool:
    fields = (
        str(meta.get("secondary_creator") or ""),
        str(meta.get("photographer") or ""),
        str(meta.get("description") or ""),
        str(meta.get("title") or ""),
    )
    combined = " | ".join(part for part in fields if part.strip())
    if not combined:
        return False
    sanitized = _NO_COPYRIGHT_RE.sub("", combined)
    return bool(_COPYRIGHT_RESTRICTED_RE.search(sanitized))


def _is_non_wall_art(title: str, keywords: list[str]) -> bool:
    haystack = " ".join([title, *keywords])
    return bool(_NON_WALL_ART_RE.search(haystack))


def _link_quality_rank(href: str, rel: str) -> int:
    lower = href.lower()
    if "~orig." in lower:
        return 4
    if "~large." in lower:
        return 3
    if rel == "canonical" or "~medium." in lower:
        return 2
    if "~thumb." in lower or rel == "preview":
        return 1
    return 2


def _select_image_urls(links: Any) -> tuple[str, str, int, int] | None:
    if not isinstance(links, list):
        return None

    candidates: list[dict[str, Any]] = []
    for link in links:
        if not isinstance(link, dict):
            continue
        href = _normalize_nasa_https(link.get("href"))
        if not href.startswith("https://"):
            continue
        render = str(link.get("render") or "").strip().lower()
        rel = str(link.get("rel") or "").strip().lower()
        if render != "image" and not _IMAGE_EXT_RE.search(href):
            continue
        width = safe_int(link.get("width"))
        height = safe_int(link.get("height"))
        candidates.append(
            {
                "href": href,
                "rel": rel,
                "width": width,
                "height": height,
                "rank": _link_quality_rank(href, rel),
            }
        )

    if not candidates:
        return None

    primary = max(candidates, key=lambda c: (c["rank"], c["width"] * c["height"]))
    thumb = next(
        (c for c in candidates if c["rel"] == "preview" or "~thumb." in c["href"].lower()),
        None,
    )
    if thumb is None:
        thumb = min(candidates, key=lambda c: (c["rank"], c["width"] * c["height"]))

    return primary["href"], thumb["href"], primary["width"], primary["height"]


def _extract_year(date_created: Any) -> str:
    text = str(date_created or "").strip()
    if not text:
        return "Unknown"
    match = _YEAR_RE.search(text)
    return match.group(1) if match else "Unknown"


def _extract_artist(meta: dict[str, Any]) -> str:
    for key in ("photographer", "secondary_creator"):
        val = str(meta.get(key) or "").strip()
        if val:
            return val
    center = str(meta.get("center") or "").strip()
    if center:
        return f"NASA / {center}"
    return "NASA"


def normalize_nasa_item(item: dict[str, Any]) -> RawArtwork | None:
    """Normalize a single NASA Images API search item into a public-domain RawArtwork."""
    data_list = item.get("data")
    if not isinstance(data_list, list) or not data_list or not isinstance(data_list[0], dict):
        return None
    meta = data_list[0]

    media_type = str(meta.get("media_type") or "").strip().lower()
    if media_type != "image":
        return None

    nasa_id = str(meta.get("nasa_id") or "").strip()
    title = str(meta.get("title") or "").strip()
    if not nasa_id or not title:
        return None

    raw_keywords = meta.get("keywords") or []
    keywords = [str(k).strip() for k in raw_keywords if isinstance(k, (str, int, float)) and str(k).strip()]

    if _has_copyright_restriction(meta) or _is_non_wall_art(title, keywords):
        return None

    selected = _select_image_urls(item.get("links"))
    if selected is None:
        return None
    image_url, thumb_url, width, height = selected

    artist = _extract_artist(meta)
    year = _extract_year(meta.get("date_created"))
    description = str(meta.get("description") or meta.get("description_508") or "").strip()
    center = str(meta.get("center") or "").strip()
    location = str(meta.get("location") or "").strip() or None

    hint_text = " ".join([title, description, *keywords])
    medium = "Orbital photography" if _ORBITAL_HINT_RE.search(hint_text) else "Space photography"

    subjects: list[str] = []
    seen_subjects: set[str] = set()
    for tag in [*keywords, center, "space", "astronomy"]:
        cleaned = tag.strip()
        if cleaned and cleaned.lower() not in seen_subjects:
            seen_subjects.add(cleaned.lower())
            subjects.append(cleaned)

    source_url = f"{NASA_DETAILS_BASE_URL}/{quote(nasa_id, safe='-_')}"
    attribution = f"{artist}, {title}, {year}. {NASA_SOURCE_INSTITUTION}, Public Domain."

    return RawArtwork(
        id=slugify_id(NASA_INSTITUTION_SLUG, nasa_id),
        title=title,
        artist=artist,
        year=year,
        medium=medium,
        object_type="Photograph",
        description=description,
        source_institution=NASA_SOURCE_INSTITUTION,
        institution_slug=NASA_INSTITUTION_SLUG,
        license=NASA_LICENSE,
        attribution_text=attribution,
        source_url=source_url,
        image_url=image_url,
        thumb_url=thumb_url,
        width=width,
        height=height,
        raw_location=location,
        subjects=subjects,
        extra={
            "nasa_id": nasa_id,
            "center": center,
            "collection_href": str(item.get("href") or "").strip(),
        },
    )


def fetch_nasa_candidates(
    *,
    queries: Sequence[str] | None = None,
    query: str | None = None,
    limit_per_query: int = 20,
    max_total: int | None = None,
    page: int = 1,
    client: httpx.Client | None = None,
) -> list[RawArtwork]:
    """Fetch deduplicated public-domain NASA space/earth photography candidates."""
    if limit_per_query < 1:
        raise ValueError("limit_per_query must be >= 1")
    if page < 1:
        raise ValueError("page must be >= 1")
    if max_total is not None and max_total < 1:
        raise ValueError("max_total must be >= 1")

    if query is not None and query.strip():
        active_queries = [query.strip()]
    elif queries is not None:
        active_queries = [q.strip() for q in queries if isinstance(q, str) and q.strip()]
    else:
        active_queries = list(NASA_CURATED_QUERIES)

    if not active_queries:
        return []

    owns_client = client is None
    http = client or build_http_client()
    candidates: list[RawArtwork] = []
    seen_ids: set[str] = set()

    try:
        for q in active_queries:
            if max_total is not None and len(candidates) >= max_total:
                break
            payload = get_json(
                http,
                NASA_SEARCH_URL,
                params={
                    "media_type": "image",
                    "q": q,
                    "page": page,
                    "page_size": limit_per_query,
                },
            )
            collection = payload.get("collection") or {}
            items = collection.get("items") or []
            added_for_query = 0
            for item in items:
                if added_for_query >= limit_per_query:
                    break
                if max_total is not None and len(candidates) >= max_total:
                    break
                if not isinstance(item, dict):
                    continue
                candidate = normalize_nasa_item(item)
                if candidate is None or candidate.id in seen_ids:
                    continue
                seen_ids.add(candidate.id)
                candidates.append(candidate)
                added_for_query += 1
    finally:
        if owns_client:
            http.close()

    return candidates


__all__ = [
    "NASA_CURATED_QUERIES",
    "NASA_DETAILS_BASE_URL",
    "NASA_INSTITUTION_SLUG",
    "NASA_LICENSE",
    "NASA_SEARCH_URL",
    "NASA_SOURCE_INSTITUTION",
    "RawArtwork",
    "fetch_nasa_candidates",
    "normalize_nasa_item",
]
