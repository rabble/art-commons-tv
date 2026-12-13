"""Museum and public-domain archive connectors."""

from __future__ import annotations

import time
from typing import Any

import httpx

from commons_pipeline.curate import DEFAULT_USER_AGENT
from commons_pipeline.models import RawWork


def build_http_client(timeout: float = 30.0) -> httpx.Client:
    """Create an httpx.Client configured with a polite project User-Agent and timeout."""
    return httpx.Client(
        headers={"User-Agent": DEFAULT_USER_AGENT},
        timeout=timeout,
        follow_redirects=True,
    )


def get_json(
    client: httpx.Client,
    url: str,
    *,
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Perform a GET request with polite User-Agent headers and return decoded JSON."""
    response = client.get(
        url,
        params=params,
        headers={"User-Agent": DEFAULT_USER_AGENT},
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError(f"Expected JSON object from {url}, got {type(payload).__name__}")
    return payload


def safe_int(value: Any, default: int = 0) -> int:
    """Safely parse integer pixel dimensions from ints, floats, or numeric strings."""
    if value is None or isinstance(value, bool):
        return default
    try:
        return int(float(str(value).strip()))
    except (ValueError, TypeError):
        return default


def polite_sleep(delay_seconds: float) -> None:
    """Sleep gently between sequential API requests when delay_seconds > 0."""
    if delay_seconds > 0:
        time.sleep(delay_seconds)


def fetch_all_sources(
    sources: list[str] | None = None,
    *,
    query: str = "landscape",
    limit_per_source: int = 25,
    client: httpx.Client | None = None,
    rate_limit_delay: float = 0.05,
    rijksmuseum_api_key: str | None = None,
) -> list[RawWork]:
    """Fetch normalized RawWork items from the selected museum and archive connectors."""
    from commons_pipeline.sources.artic import fetch_artic
    from commons_pipeline.sources.cleveland import fetch_cleveland
    from commons_pipeline.sources.esa_eso import fetch_esa_eso
    from commons_pipeline.sources.europeana import fetch_europeana
    from commons_pipeline.sources.harvard import fetch_harvard
    from commons_pipeline.sources.japan_search import fetch_japan_search
    from commons_pipeline.sources.loc_nps import fetch_loc, fetch_nps
    from commons_pipeline.sources.met import fetch_met
    from commons_pipeline.sources.nasa import fetch_nasa
    from commons_pipeline.sources.nga import fetch_nga
    from commons_pipeline.sources.rijksmuseum import fetch_rijksmuseum
    from commons_pipeline.sources.smithsonian import fetch_smithsonian
    from commons_pipeline.sources.smk import fetch_smk
    from commons_pipeline.sources.tepapa import fetch_tepapa
    from commons_pipeline.sources.usgs_earth import fetch_usgs_earth
    from commons_pipeline.sources.vam import fetch_vam
    from commons_pipeline.sources.wellcome import fetch_wellcome
    from commons_pipeline.sources.wikimedia import WIKIMEDIA_COLLECTIONS, fetch_wikimedia_collection
    from commons_pipeline.sources.wp_photos import fetch_wp_photos

    registry = {
        "cma": lambda c: fetch_cleveland(query=query, limit=limit_per_source, client=c),
        "aic": lambda c: fetch_artic(query=query, limit=limit_per_source, client=c),
        "met": lambda c: fetch_met(
            query=query,
            limit=limit_per_source,
            rate_limit_delay=rate_limit_delay,
            client=c,
        ),
        "nga": lambda c: fetch_nga(query=query, limit=limit_per_source, client=c),
        "rijksmuseum": lambda c: fetch_rijksmuseum(
            query=query,
            limit=limit_per_source,
            api_key=rijksmuseum_api_key,
            client=c,
        ),
        "loc": lambda c: fetch_loc(query=query, limit=limit_per_source, client=c),
        "nps": lambda c: fetch_nps(query=query, limit=limit_per_source, client=c),
        "smk_denmark": lambda c: fetch_smk(query=query, limit=limit_per_source, client=c),
        "vam_london": lambda c: fetch_vam(query=query, limit=limit_per_source, client=c),
        "harvard_art": lambda c: fetch_harvard(query=query, limit=limit_per_source, client=c),
        "smithsonian": lambda c: fetch_smithsonian(query=query, limit=limit_per_source, client=c),
        "europeana": lambda c: fetch_europeana(query=query, limit=limit_per_source, client=c),
        "tepapa_nz": lambda c: fetch_tepapa(query=query, limit=limit_per_source, client=c),
        "nasa_images": lambda c: fetch_nasa(query=query, limit=limit_per_source, client=c),
        "esa_eso": lambda c: fetch_esa_eso(limit=limit_per_source, client=c),
        "usgs_earth": lambda c: fetch_usgs_earth(limit=limit_per_source, client=c),
        "wp_photos": lambda c: fetch_wp_photos(limit=limit_per_source, client=c),
        "wellcome": lambda c: fetch_wellcome(query=query, limit=limit_per_source, client=c),
        "japan_search": lambda c: fetch_japan_search(query=query, limit=limit_per_source, client=c),
    }
    for wm_slug in WIKIMEDIA_COLLECTIONS:
        registry[wm_slug] = lambda c, s=wm_slug: fetch_wikimedia_collection(
            s, limit=limit_per_source, client=c
        )

    selected = list(registry.keys()) if not sources or "all" in sources else sources
    owns_client = client is None
    http = client or build_http_client()
    works: list[RawWork] = []
    try:
        for slug in selected:
            if slug not in registry:
                raise ValueError(f"Unknown source slug: {slug!r}")
            works.extend(registry[slug](http))
    finally:
        if owns_client:
            http.close()
    return works


__all__ = [
    "DEFAULT_USER_AGENT",
    "build_http_client",
    "fetch_all_sources",
    "get_json",
    "polite_sleep",
    "safe_int",
]
