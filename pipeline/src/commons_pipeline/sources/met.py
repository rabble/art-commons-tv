"""The Metropolitan Museum of Art Open Access CC0 connector."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Container, Iterator
from pathlib import Path
from typing import Any

import httpx

from commons_pipeline.curate import _PICTURE_MEDIUM_OR_TYPE_RE, is_wall_worthy
from commons_pipeline.models import RawWork, slugify_id
from commons_pipeline.sources import build_http_client, get_json, polite_sleep, safe_int
from commons_pipeline.sources.bulk import (
    Throttle,
    download_to_cache,
    get_json_with_retry,
    iter_csv_dicts,
)

logger = logging.getLogger(__name__)

MET_BASE_URL = "https://collectionapi.metmuseum.org/public/collection/v1"
MET_SEARCH_URL = "https://collectionapi.metmuseum.org/public/collection/v1.1/search"


def normalize_met_object(item: dict[str, Any]) -> RawWork | None:
    """Normalize a single Met Museum Collection API object JSON payload."""
    if item.get("isPublicDomain") is not True:
        return None
    object_id = item.get("objectID")
    title = str(item.get("title") or "").strip()
    image_url = str(item.get("primaryImage") or "").strip()
    source_url = str(item.get("objectURL") or f"https://www.metmuseum.org/art/collection/search/{object_id}").strip()
    if not object_id or not title or not image_url.startswith("https://") or not source_url.startswith("https://"):
        return None

    thumb_url = str(item.get("primaryImageSmall") or image_url).strip()
    if not thumb_url.startswith("https://"):
        thumb_url = image_url

    artist = str(item.get("artistDisplayName") or "Unknown").strip() or "Unknown"
    year = str(item.get("objectDate") or "Unknown").strip() or "Unknown"
    credit = str(item.get("creditLine") or "").strip()
    attribution = f"{artist}, {title}, {year}. The Metropolitan Museum of Art"
    if credit:
        attribution += f", {credit}"
    attribution += ", CC0."

    location_parts = [
        str(item.get(field) or "").strip()
        for field in ("city", "state", "region", "country")
    ]
    clean_parts = [p for p in location_parts if p]
    raw_location = ", ".join(clean_parts) if clean_parts else None

    subjects: list[str] = []
    for tag in item.get("tags") or []:
        if isinstance(tag, dict) and tag.get("term"):
            subjects.append(str(tag["term"]).strip())

    return RawWork(
        id=slugify_id("met", str(object_id)),
        title=title,
        artist=artist,
        year=year,
        medium=str(item.get("medium") or "").strip(),
        object_type=str(item.get("classification") or item.get("objectName") or "").strip(),
        department=str(item.get("department") or "").strip(),
        culture=str(item.get("culture") or "").strip(),
        source_institution="The Metropolitan Museum of Art",
        institution_slug="met",
        license="CC0 1.0",
        attribution_text=attribution,
        source_url=source_url,
        image_url=image_url,
        thumb_url=thumb_url,
        width=safe_int(item.get("width")),
        height=safe_int(item.get("height")),
        raw_location=raw_location,
        subjects=subjects,
        is_highlight=bool(item.get("isHighlight", False)),
    )


def fetch_met(
    *,
    query: str = "landscape",
    limit: int = 25,
    rate_limit_delay: float = 0.05,
    client: httpx.Client | None = None,
) -> list[RawWork]:
    """Search and fetch CC0 objects from The Met Collection API."""
    owns_client = client is None
    http = client or build_http_client()
    works: list[RawWork] = []
    try:
        search_payload = get_json(
            http,
            MET_SEARCH_URL,
            params={
                "isPublicDomain": "true",
                "hasImages": "true",
                "q": query.strip() or "landscape",
                "limit": max(limit * 3, 25),
            },
        )
        object_ids = list(search_payload.get("objectIDs") or [])
        for idx, object_id in enumerate(object_ids):
            if len(works) >= limit:
                break
            if idx > 0:
                polite_sleep(rate_limit_delay)
            try:
                obj_payload = get_json(http, f"{MET_BASE_URL}/objects/{object_id}")
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code == 404:
                    continue
                raise
            normalized = normalize_met_object(obj_payload)
            if normalized is not None:
                works.append(normalized)
    finally:
        if owns_client:
            http.close()
    return works


# --------------------------------------------------------------------------- bulk

MET_OBJECTS_CSV_URL = (
    "https://media.githubusercontent.com/media/metmuseum/openaccess/master/MetObjects.csv"
)
# Consecutive object fetches that may fail (after retries) before the harvest aborts.
MET_MAX_CONSECUTIVE_FAILURES = 10
# Low-yield classifications (trade/baseball/visiting cards, ornament pattern books) go last.
_MET_LOW_PRIORITY_RE = ("ephemera", "ornament", "books", "codices")


def met_csv_candidate_rank(row: dict[str, str]) -> int | None:
    """Rank a ``MetObjects.csv`` row for fetching, or None when it cannot be wall art.

    Applies, before any HTTP, the same metadata gate ``curate.is_wall_worthy`` will apply
    to the normalized API object (``object_type = Classification or Object Name``), and
    requires a picture-like classification/object name/medium. Rank 0 = highlights and
    paintings, 1 = other single-classification pictures, 2 = everything else.
    """
    if str(row.get("Is Public Domain") or "").strip().lower() != "true":
        return None
    object_id = str(row.get("Object ID") or "").strip()
    if not object_id.isdigit():
        return None
    # Many rows (notably Asian Art) have an empty CSV Title while the API object has one,
    # so an empty title is probed as "Untitled"; normalize_met_object drops untitled works.
    title = str(row.get("Title") or "").strip() or "Untitled"
    classification = str(row.get("Classification") or "").strip()
    object_name = str(row.get("Object Name") or "").strip()
    medium = str(row.get("Medium") or "").strip()
    picture_text = " ".join(part for part in (classification, object_name, medium) if part)
    if not _PICTURE_MEDIUM_OR_TYPE_RE.search(picture_text):
        return None
    probe = RawWork(
        id=slugify_id("met", object_id),
        title=title,
        medium=medium,
        object_type=classification or object_name,
        department=str(row.get("Department") or "").strip(),
        institution_slug="met",
        license="CC0 1.0",
        source_url="https://www.metmuseum.org/",
        image_url="https://images.metmuseum.org/",
        width=1600,
        height=1600,
    )
    if not is_wall_worthy(probe):
        return None
    lowered = classification.lower()
    if str(row.get("Is Highlight") or "").strip().lower() == "true" or lowered == "paintings":
        return 0
    if "|" in classification or any(token in lowered for token in _MET_LOW_PRIORITY_RE):
        return 2
    return 1


def iter_met_candidate_ids(objects_csv: Path, *, tiers: int = 3) -> Iterator[str]:
    """Stream candidate Object IDs from ``MetObjects.csv``, one CSV pass per rank tier."""
    for tier in range(tiers):
        for row in iter_csv_dicts(objects_csv):
            if met_csv_candidate_rank(row) == tier:
                yield str(row["Object ID"]).strip()


MET_BLOCK_WAIT_SECONDS = 120.0
MET_MAX_BLOCK_WAITS = 4


def iter_met_bulk(
    client: httpx.Client,
    *,
    cache_dir: Path,
    requests_per_second: float = 5.0,
    skip_ids: Container[str] | None = None,
    csv_url: str = MET_OBJECTS_CSV_URL,
    max_attempts: int = 5,
    sleep: Callable[[float], None] = time.sleep,
) -> Iterator[RawWork]:
    """Stream CC0 Met works: pre-filter ``MetObjects.csv``, then fetch each object (throttled).

    ``skip_ids`` (e.g. ids already in the state DB) are skipped before any request.
    404s are skipped; 429/5xx are retried with backoff; an object that still fails is
    logged and skipped unless ``MET_MAX_CONSECUTIVE_FAILURES`` fail in a row.
    """
    objects_csv = download_to_cache(client, csv_url, Path(cache_dir) / "met" / "MetObjects.csv")
    throttle = Throttle(requests_per_second, sleep=sleep)
    consecutive_failures = 0
    for object_id in iter_met_candidate_ids(objects_csv):
        if skip_ids is not None and slugify_id("met", object_id) in skip_ids:
            continue
        throttle.wait()
        try:
            payload = None
            for block in range(MET_MAX_BLOCK_WAITS + 1):
                try:
                    payload = get_json_with_retry(
                        client,
                        f"{MET_BASE_URL}/objects/{object_id}",
                        max_attempts=max_attempts,
                        sleep=sleep,
                    )
                    break
                except httpx.HTTPStatusError as exc:
                    # The Met API sits behind Imperva, which answers bursts with a temporary 403.
                    # Wait it out and retry the same object rather than skipping works.
                    if exc.response.status_code != 403 or block >= MET_MAX_BLOCK_WAITS:
                        raise
                    wait = MET_BLOCK_WAIT_SECONDS * (2**block)
                    logger.warning("Met API blocked (403) on object %s; waiting %.0fs", object_id, wait)
                    sleep(wait)
        except (httpx.HTTPError, ValueError) as exc:
            consecutive_failures += 1
            logger.warning("Met object %s failed: %s", object_id, exc)
            if consecutive_failures >= MET_MAX_CONSECUTIVE_FAILURES:
                raise
            continue
        consecutive_failures = 0
        if payload is None:
            continue
        work = normalize_met_object(payload)
        if work is not None:
            yield work
