"""Rijksmuseum Open Data + IIIF connector."""

from __future__ import annotations

import os
import re
import time
from collections.abc import Callable, Iterator
from typing import Any

import httpx

from commons_pipeline.curate import DEFAULT_USER_AGENT
from commons_pipeline.models import RawWork, slugify_id
from commons_pipeline.sources import build_http_client, get_json, safe_int
from commons_pipeline.sources.bulk import Throttle, get_json_with_retry

RIJKS_API_URL = "https://www.rijksmuseum.nl/api/en/collection"
RIJKS_LINKED_ART_SEARCH_URL = "https://data.rijksmuseum.nl/search/collection"
_IIIF_MICR_FULL_RE = re.compile(r"^(https://iiif\.micr\.io/[^/]+)/full/[^/]+/0/default\.jpg$")

_RIJKS_ALLOWED_RIGHTS_RE = re.compile(
    r"(cc0|public\s+domain|creativecommons\.org/publicdomain/(?:zero|mark))",
    re.IGNORECASE,
)
_RIJKS_DENIED_RIGHTS_RE = re.compile(
    r"(copyright|all\s+rights\s+reserved|cc\s+by|cc-by|restricted|non-commercial|permission)",
    re.IGNORECASE,
)


def _resolve_rijksmuseum_license(item: dict[str, Any]) -> str | None:
    if item.get("copyrightHolder"):
        return None
    rights_raw = str(item.get("rights") or item.get("license") or "").strip()
    if not rights_raw:
        return "CC0 1.0"
    if _RIJKS_DENIED_RIGHTS_RE.search(rights_raw):
        return None
    if not _RIJKS_ALLOWED_RIGHTS_RE.search(rights_raw):
        return None
    lower = rights_raw.lower()
    if "public domain" in lower and "cc0" not in lower and "zero" not in lower:
        return "Public Domain"
    return "CC0 1.0"


def normalize_rijksmuseum_item(item: dict[str, Any]) -> RawWork | None:
    """Normalize a single Rijksmuseum Collection API artObject payload."""
    if item.get("hasImage") is False or item.get("permitDownload") is False:
        return None
    license_label = _resolve_rijksmuseum_license(item)
    if license_label is None:
        return None

    object_number = str(item.get("objectNumber") or "").strip()
    title = str(item.get("title") or "").strip()
    if not object_number or not title:
        return None

    web_image = item.get("webImage") or {}
    iiif_id = str(item.get("iiifId") or "").strip()
    if iiif_id:
        image_url = f"https://iiif.micr.io/{iiif_id}/full/3840,/0/default.jpg"
        thumb_url = f"https://iiif.micr.io/{iiif_id}/full/480,/0/default.jpg"
    else:
        image_url = str(web_image.get("url") or "").strip()
        thumb_url = image_url

    if not image_url.startswith("https://"):
        return None

    links = item.get("links") or {}
    source_url = str(links.get("web") or f"https://www.rijksmuseum.nl/en/collection/{object_number}").strip()
    artist = str(item.get("principalOrFirstMaker") or "Unknown").strip() or "Unknown"
    dating = item.get("dating") or {}
    year = str(dating.get("presentingDate") or item.get("year") or "Unknown").strip() or "Unknown"

    attribution = f"{artist}, {title}, {year}. Rijksmuseum, Amsterdam, {license_label}."
    places = [str(p).strip() for p in (item.get("productionPlaces") or []) if p]
    raw_location = ", ".join(places) if places else None

    object_types = [str(s).strip() for s in (item.get("objectTypes") or []) if s]
    object_type = object_types[0] if object_types else ""
    medium = str(item.get("medium") or item.get("physicalMedium") or "").strip()

    return RawWork(
        id=slugify_id("rijks", object_number),
        title=title,
        artist=artist,
        year=year,
        medium=medium,
        object_type=object_type,
        source_institution="Rijksmuseum",
        institution_slug="rijksmuseum",
        license=license_label,
        attribution_text=attribution,
        source_url=source_url,
        image_url=image_url,
        thumb_url=thumb_url,
        width=safe_int(web_image.get("width")),
        height=safe_int(web_image.get("height")),
        raw_location=raw_location,
        subjects=object_types,
    )


def _get_linked_art_json(http: httpx.Client, url: str) -> dict[str, Any]:
    resp = http.get(
        url,
        headers={
            "User-Agent": DEFAULT_USER_AGENT,
            "Accept": "application/ld+json, application/json",
        },
    )
    resp.raise_for_status()
    payload = resp.json()
    if not isinstance(payload, dict):
        raise ValueError(f"Expected JSON object from {url}")
    return payload


def _extract_linked_art_object_number(obj: dict[str, Any]) -> str:
    for ident in obj.get("identified_by") or []:
        if not isinstance(ident, dict) or ident.get("type") != "Identifier":
            continue
        classes = ident.get("classified_as") or []
        is_obj_num = any(
            "22015218" in str(ca.get("id") or "")
            or any(
                str(n.get("@value") or "").lower() == "object number"
                for n in (ca.get("notation") or [])
                if isinstance(n, dict)
            )
            for ca in classes
            if isinstance(ca, dict)
        )
        if is_obj_num and ident.get("content"):
            return str(ident["content"]).strip()
    return ""


def _extract_linked_art_title(obj: dict[str, Any]) -> str:
    title_en = ""
    title_any = ""
    for ident in obj.get("identified_by") or []:
        if not isinstance(ident, dict) or ident.get("type") != "Name":
            continue
        content = str(ident.get("content") or "").strip()
        if not content:
            continue
        classes = ident.get("classified_as") or []
        is_former = any("22015528" in str(ca.get("id") or "") for ca in classes if isinstance(ca, dict))
        if is_former:
            continue
        langs = [str(l.get("id") or "") for l in (ident.get("language") or []) if isinstance(l, dict)]
        if any("300388277" in lang for lang in langs):
            title_en = content
            break
        if not title_any:
            title_any = content
    return title_en or title_any


def _extract_linked_art_artist_and_year(obj: dict[str, Any], http: httpx.Client) -> tuple[str, str]:
    artist = "Unknown"
    year = "Unknown"
    pb = obj.get("produced_by") or {}
    if not isinstance(pb, dict):
        return artist, year

    ts = pb.get("timespan") or {}
    if isinstance(ts, dict):
        for ib in ts.get("identified_by") or []:
            if isinstance(ib, dict) and ib.get("content"):
                year = str(ib["content"]).strip()
                break

    parts = pb.get("part") if isinstance(pb.get("part"), list) and pb.get("part") else [pb]
    for part in parts:
        if not isinstance(part, dict):
            continue
        for actor in part.get("carried_out_by") or []:
            if not isinstance(actor, dict):
                continue
            for n in actor.get("notation") or []:
                if isinstance(n, dict) and n.get("@value"):
                    artist = str(n["@value"]).strip()
                    if n.get("@language") == "en":
                        return artist, year
            if artist != "Unknown":
                return artist, year
        for assignment in part.get("assigned_by") or []:
            if not isinstance(assignment, dict):
                continue
            if assignment.get("assigned_property") != "carried_out_by":
                continue
            for assigned in assignment.get("assigned") or []:
                if isinstance(assigned, dict) and str(assigned.get("id") or "").startswith("https://"):
                    try:
                        person = _get_linked_art_json(http, str(assigned["id"]))
                    except (httpx.HTTPError, ValueError):
                        continue
                    for ident in person.get("identified_by") or []:
                        if isinstance(ident, dict) and ident.get("type") == "Name" and ident.get("content"):
                            return str(ident["content"]).strip(), year
    return artist, year


def _extract_linked_art_type(obj: dict[str, Any]) -> str:
    for ca in obj.get("classified_as") or []:
        if not isinstance(ca, dict):
            continue
        for n in ca.get("notation") or []:
            if isinstance(n, dict) and n.get("@language") == "en" and n.get("@value"):
                return str(n["@value"]).strip()
    return ""


def _resolve_linked_art_license(vis: dict[str, Any]) -> str | None:
    right_urls: list[str] = []
    for subj in vis.get("subject_of") or []:
        if not isinstance(subj, dict):
            continue
        for st in subj.get("subject_to") or []:
            if not isinstance(st, dict):
                continue
            for ca in st.get("classified_as") or []:
                if isinstance(ca, dict) and ca.get("id"):
                    right_urls.append(str(ca["id"]).lower())
    if not right_urls:
        return None
    for url in right_urls:
        if "publicdomain/zero/1.0" in url or "cc0" in url:
            return "CC0 1.0"
        if "publicdomain/mark/1.0" in url or "publicdomain" in url:
            return "Public Domain"
    return None


def _resolve_linked_art_entry(
    http: httpx.Client,
    entry_id: str,
    object_type: str,
    fetch_json: Callable[[str], dict[str, Any] | None] | None = None,
) -> RawWork | None:
    """Resolve one Linked Art search hit (object -> visual item -> digital object).

    ``fetch_json`` overrides the plain GET (the bulk harvester passes a retrying one);
    it may return None for a missing document.
    """
    fetch = fetch_json or (lambda url: _get_linked_art_json(http, url))
    try:
        obj = fetch(entry_id)
    except (httpx.HTTPError, ValueError):
        return None
    if obj is None:
        return None

    object_number = _extract_linked_art_object_number(obj)
    title = _extract_linked_art_title(obj)
    if not object_number or not title:
        return None

    shows = obj.get("shows") or []
    vis_id = str(shows[0].get("id") or "") if shows and isinstance(shows[0], dict) else ""
    if not vis_id:
        return None
    try:
        vis = fetch(vis_id)
    except (httpx.HTTPError, ValueError):
        return None
    if vis is None:
        return None

    license_label = _resolve_linked_art_license(vis)
    if license_label is None:
        return None

    dig_list = vis.get("digitally_shown_by") or []
    dig_id = (
        str(dig_list[0].get("id") or "")
        if dig_list and isinstance(dig_list[0], dict)
        else ""
    )
    if not dig_id:
        return None
    try:
        dig = fetch(dig_id)
    except (httpx.HTTPError, ValueError):
        return None
    if dig is None:
        return None

    access_points = dig.get("access_point") or []
    raw_img = (
        str(access_points[0].get("id") or "").strip()
        if access_points and isinstance(access_points[0], dict)
        else ""
    )
    if not raw_img.startswith("https://"):
        return None

    match = _IIIF_MICR_FULL_RE.match(raw_img)
    if match:
        iiif_prefix = match.group(1)
        image_url = f"{iiif_prefix}/full/3840,/0/default.jpg"
        thumb_url = f"{iiif_prefix}/full/480,/0/default.jpg"
    else:
        image_url = raw_img
        thumb_url = raw_img

    artist, year = _extract_linked_art_artist_and_year(obj, http)
    obj_type = _extract_linked_art_type(obj) or object_type
    source_url = f"https://www.rijksmuseum.nl/en/collection/{object_number}"
    attribution = f"{artist}, {title}, {year}. Rijksmuseum, Amsterdam, {license_label}."

    return RawWork(
        id=slugify_id("rijks", object_number),
        title=title,
        artist=artist,
        year=year,
        medium=obj_type.capitalize(),
        object_type=obj_type.capitalize(),
        source_institution="Rijksmuseum",
        institution_slug="rijksmuseum",
        license=license_label,
        attribution_text=attribution,
        source_url=source_url,
        image_url=image_url,
        thumb_url=thumb_url,
        width=0,
        height=0,
        raw_location=None,
        subjects=[obj_type] if obj_type else [],
    )


def fetch_rijksmuseum_linked_art(
    *,
    query: str = "landscape",
    limit: int = 25,
    object_type: str = "painting",
    client: httpx.Client | None = None,
) -> list[RawWork]:
    """Fetch CC0 public-domain artworks from the keyless Rijksmuseum Linked Art Search API."""
    owns_client = client is None
    http = client or build_http_client()
    works: list[RawWork] = []
    try:
        params: dict[str, Any] = {
            "imageAvailable": "true",
            "type": object_type,
        }
        q = query.strip()
        if q:
            params["title"] = q

        next_url: str | None = RIJKS_LINKED_ART_SEARCH_URL
        next_params: dict[str, Any] | None = params

        while next_url and len(works) < limit:
            page = (
                get_json(http, next_url, params=next_params)
                if next_params is not None
                else _get_linked_art_json(http, next_url)
            )
            next_params = None
            items = page.get("orderedItems") or []
            if not items:
                break

            for entry in items:
                if len(works) >= limit:
                    break
                if not isinstance(entry, dict) or not entry.get("id"):
                    continue
                work = _resolve_linked_art_entry(http, str(entry["id"]), object_type)
                if work is not None:
                    works.append(work)

            next_block = page.get("next")
            next_url = (
                str(next_block.get("id") or "")
                if isinstance(next_block, dict) and next_block.get("id")
                else None
            )
    finally:
        if owns_client:
            http.close()
    return works


def fetch_rijksmuseum(
    *,
    query: str = "landscape",
    limit: int = 25,
    api_key: str | None = None,
    client: httpx.Client | None = None,
) -> list[RawWork]:
    """Fetch CC0 public-domain artworks from the Rijksmuseum Collection API."""
    params: dict[str, Any] = {
        "q": query.strip() or "landscape",
        "imgonly": "True",
        "ps": limit,
        "format": "json",
    }
    resolved_key = (
        api_key if api_key is not None else os.environ.get("RIJKSMUSEUM_API_KEY", "")
    ).strip()
    if resolved_key:
        params["key"] = resolved_key

    owns_client = client is None
    http = client or build_http_client()
    try:
        try:
            payload = get_json(http, RIJKS_API_URL, params=params)
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 410:
                return fetch_rijksmuseum_linked_art(query=query, limit=limit, client=http)
            raise
    finally:
        if owns_client:
            http.close()

    works: list[RawWork] = []
    for item in payload.get("artObjects") or []:
        if isinstance(item, dict):
            normalized = normalize_rijksmuseum_item(item)
            if normalized is not None:
                works.append(normalized)
    return works


# --------------------------------------------------------------------------- bulk

RIJKS_BULK_TYPES: tuple[str, ...] = ("painting", "print", "drawing", "photograph")


def iter_rijksmuseum_bulk(
    client: httpx.Client,
    *,
    types: tuple[str, ...] = RIJKS_BULK_TYPES,
    entries_per_second: float = 5.0,
    sleep: Callable[[float], None] = time.sleep,
) -> Iterator[RawWork]:
    """Follow Linked Art ``next`` links for each object type, resolving each hit lazily.

    Each hit costs 3-4 follow-up requests (object, visual item, digital object, and
    sometimes the maker), so ``entries_per_second`` throttles per hit, not per request.
    Search hits already seen in this run are skipped before any follow-up request.
    """
    throttle = Throttle(entries_per_second, sleep=sleep)
    accept = {"Accept": "application/ld+json, application/json"}

    def fetch_json(url: str) -> dict[str, Any] | None:
        return get_json_with_retry(client, url, headers=accept, sleep=sleep)

    seen_entries: set[str] = set()
    for object_type in types:
        next_url: str | None = RIJKS_LINKED_ART_SEARCH_URL
        params: dict[str, Any] | None = {"imageAvailable": "true", "type": object_type}
        visited_pages: set[str] = set()
        while next_url:
            page = get_json_with_retry(
                client,
                next_url,
                params=params,
                headers=accept,
                sleep=sleep,
            )
            params = None
            items = (page or {}).get("orderedItems") or []
            if not items:
                break
            for entry in items:
                if not isinstance(entry, dict) or not entry.get("id"):
                    continue
                entry_id = str(entry["id"])
                if entry_id in seen_entries:
                    continue
                seen_entries.add(entry_id)
                throttle.wait()
                work = _resolve_linked_art_entry(client, entry_id, object_type, fetch_json)
                if work is not None:
                    yield work
            next_block = (page or {}).get("next")
            candidate = (
                str(next_block.get("id") or "")
                if isinstance(next_block, dict) and next_block.get("id")
                else None
            )
            if candidate is None or candidate in visited_pages:
                break
            visited_pages.add(candidate)
            next_url = candidate
