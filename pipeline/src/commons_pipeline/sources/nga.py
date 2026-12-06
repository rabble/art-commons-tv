"""National Gallery of Art Open Data + IIIF connector."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import httpx

from commons_pipeline.models import RawWork, slugify_id
from commons_pipeline.sources import build_http_client, get_json, safe_int
from commons_pipeline.sources.bulk import download_to_cache, iter_csv_dicts, meets_resolution_floor

NGA_SEARCH_URL = "https://www.nga.gov/api/v1/collection/search"
NGA_IIIF_BASE = "https://api.nga.gov/iiif"


def _is_open_access(item: dict[str, Any]) -> bool:
    openaccess = item.get("openaccess")
    if isinstance(openaccess, bool):
        return openaccess
    if isinstance(openaccess, (int, float)):
        return int(openaccess) == 1
    if isinstance(openaccess, str):
        norm = openaccess.strip().lower()
        if norm in {"1", "true", "yes"}:
            return True
        if norm in {"0", "false", "no"}:
            return False
    license_str = str(item.get("license") or "").strip().lower()
    return license_str in {"cc0", "cc0 1.0", "public domain"}


def normalize_nga_record(item: dict[str, Any]) -> RawWork | None:
    """Normalize an NGA Open Data / API object record into a RawWork."""
    if not _is_open_access(item):
        return None

    object_id = item.get("objectid") or item.get("id")
    uuid = str(item.get("uuid") or "").strip()
    title = str(item.get("title") or "").strip()
    if not object_id or not uuid or not title:
        return None

    image_url = str(item.get("iiifurl") or f"{NGA_IIIF_BASE}/{uuid}/full/!1920,1920/0/default.jpg").strip()
    if image_url.endswith(f"/{uuid}"):
        image_url = f"{image_url}/full/!1920,1920/0/default.jpg"
    thumb_url = str(item.get("iiifthumburl") or f"{NGA_IIIF_BASE}/{uuid}/full/!480,480/0/default.jpg").strip()
    if thumb_url.endswith(f"/{uuid}"):
        thumb_url = f"{thumb_url}/full/!480,480/0/default.jpg"

    source_url = str(
        item.get("source_url") or f"https://www.nga.gov/collection/art-object-page.{object_id}.html"
    ).strip()

    artist = str(item.get("attribution") or item.get("artist") or "Unknown").strip() or "Unknown"
    year = str(item.get("displaydate") or item.get("year") or "Unknown").strip() or "Unknown"
    credit = str(item.get("creditline") or "").strip()
    attribution = f"{artist}, {title}, {year}. National Gallery of Art, Washington"
    if credit:
        attribution += f", {credit}"
    attribution += ", CC0."

    raw_loc = item.get("depicted_location") or item.get("place") or None
    subjects = [str(s).strip() for s in (item.get("subjects") or []) if s]
    if item.get("classification"):
        subjects.append(str(item["classification"]).strip())

    return RawWork(
        id=slugify_id("nga", str(object_id)),
        title=title,
        artist=artist,
        year=year,
        medium=str(item.get("medium") or "").strip(),
        object_type=str(item.get("classification") or "").strip(),
        source_institution="National Gallery of Art",
        institution_slug="nga",
        license="CC0 1.0",
        attribution_text=attribution,
        source_url=source_url,
        image_url=image_url,
        thumb_url=thumb_url,
        width=safe_int(item.get("width")),
        height=safe_int(item.get("height")),
        raw_location=str(raw_loc).strip() if isinstance(raw_loc, str) and raw_loc.strip() else None,
        subjects=subjects,
    )


def fetch_nga(
    *,
    query: str = "landscape",
    limit: int = 25,
    client: httpx.Client | None = None,
) -> list[RawWork]:
    """Fetch open-access CC0 artworks from the National Gallery of Art."""
    owns_client = client is None
    http = client or build_http_client()
    try:
        payload = get_json(
            http,
            NGA_SEARCH_URL,
            params={"q": query.strip() or "landscape", "openaccess": 1, "limit": limit},
        )
    finally:
        if owns_client:
            http.close()

    rows = payload.get("records") or payload.get("data") or payload.get("results") or []
    works: list[RawWork] = []
    for item in rows[:limit]:
        if isinstance(item, dict):
            normalized = normalize_nga_record(item)
            if normalized is not None:
                works.append(normalized)
    return works


# --------------------------------------------------------------------------- bulk

NGA_OBJECTS_CSV_URL = "https://github.com/NationalGalleryOfArt/opendata/raw/main/data/objects.csv"
NGA_IMAGES_CSV_URL = (
    "https://github.com/NationalGalleryOfArt/opendata/raw/main/data/published_images.csv"
)
# Classification passes, best wall art first, so a capped run gets paintings before prints.
NGA_BULK_CLASSIFICATION_ORDER: tuple[str, ...] = ("painting", "drawing", "photograph", "print")
# Index of American Design watercolour renderings (~18k, mostly decorative objects) come last.
_NGA_INDEX_OF_AMERICAN_DESIGN = "index of american design"
_NGA_IMAGE_FIELDS = ("uuid", "iiifurl", "iiifthumburl", "width", "height")
_NGA_OBJECT_FIELDS = (
    "objectid",
    "title",
    "displaydate",
    "medium",
    "attribution",
    "creditline",
    "classification",
)


def load_nga_primary_images(images_csv: Path) -> dict[str, dict[str, str]]:
    """Map objectid -> primary open-access image fields from ``published_images.csv``."""
    images: dict[str, dict[str, str]] = {}
    for row in iter_csv_dicts(images_csv):
        if str(row.get("viewtype") or "").strip().lower() != "primary":
            continue
        if str(row.get("openaccess") or "").strip() != "1":
            continue
        object_id = str(row.get("depictstmsobjectid") or "").strip()
        if not object_id or object_id in images:
            continue
        images[object_id] = {key: str(row.get(key) or "").strip() for key in _NGA_IMAGE_FIELDS}
    return images


def _nga_pass_rank(row: dict[str, str], order: tuple[str, ...]) -> int | None:
    browse_class = str(row.get("visualbrowserclassification") or "").strip().lower()
    if browse_class not in order:
        return None
    if str(row.get("classification") or "").strip().lower() == _NGA_INDEX_OF_AMERICAN_DESIGN:
        return len(order)
    return order.index(browse_class)


def iter_nga_bulk(
    client: httpx.Client,
    *,
    cache_dir: Path,
    classification_order: tuple[str, ...] = NGA_BULK_CLASSIFICATION_ORDER,
    objects_url: str = NGA_OBJECTS_CSV_URL,
    images_url: str = NGA_IMAGES_CSV_URL,
) -> Iterator[RawWork]:
    """Stream open-access NGA works from the Open Data CSV dumps (downloaded once).

    Joins ``published_images.depictstmsobjectid -> objects.objectid`` using only primary,
    open-access image rows; the image row's IIIF uuid/urls and pixel size override the
    object's (``objects.csv`` ``uuid`` is the object uuid, not an image id). Only the
    ``visualbrowserclassification`` values in ``classification_order`` are kept, and
    ``objects.csv`` is streamed once per class (a few seconds each) in that order.
    """
    nga_dir = Path(cache_dir) / "nga"
    images_csv = download_to_cache(client, images_url, nga_dir / "published_images.csv")
    objects_csv = download_to_cache(client, objects_url, nga_dir / "objects.csv")
    images = load_nga_primary_images(images_csv)

    for pass_rank in range(len(classification_order) + 1):
        for row in iter_csv_dicts(objects_csv):
            if _nga_pass_rank(row, classification_order) != pass_rank:
                continue
            if str(row.get("isvirtual") or "").strip() == "1":
                continue
            image = images.get(str(row.get("objectid") or "").strip())
            if image is None:
                continue
            if not meets_resolution_floor(safe_int(image["width"]), safe_int(image["height"])):
                continue
            record: dict[str, Any] = {key: row.get(key) or "" for key in _NGA_OBJECT_FIELDS}
            record.update(image)
            record["openaccess"] = "1"
            work = normalize_nga_record(record)
            if work is not None:
                yield work
