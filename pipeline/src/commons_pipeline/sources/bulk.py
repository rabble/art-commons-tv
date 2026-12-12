"""Bulk (whole-collection) harvesters for the 100k-scale pipeline.

``BULK_HARVESTERS`` maps each institution slug to a lazy generator function with the
signature ``(client, *, limit=None, cache_dir) -> Iterator[RawWork]``. Each harvester
streams its source (CSV dumps are downloaded once into ``cache_dir`` and parsed row by
row; APIs are paged), dedupes ids within the run, yields only CC0/Public Domain works,
and stops issuing requests as soon as ``limit`` works have been yielded.

The per-source generators live next to their single-page connectors
(``iter_nga_bulk`` in ``nga.py`` and so on). This module holds the shared HTTP/CSV
helpers they use and the registry, which imports the source modules lazily so the
source modules can import these helpers without an import cycle.
"""

from __future__ import annotations

import csv
import logging
import os
import sys
import tempfile
import time
from collections.abc import Callable, Container, Iterator
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any

import httpx

from commons_pipeline.curate import ALLOWED_LICENSES, classify_aspect, is_wall_worthy, normalize_license
from commons_pipeline.models import RawWork

logger = logging.getLogger(__name__)

RETRY_STATUS_CODES: frozenset[int] = frozenset({429, 500, 502, 503, 504})

# Resolution floor used by curate.is_wall_worthy (long edge / short edge, in pixels).
MIN_LONG_EDGE = 1600
MIN_SHORT_EDGE = 500

# Fixed query list paged through by the LOC and NPS keyword-search harvesters.
BULK_QUERIES: tuple[str, ...] = (
    "landscape",
    "national park",
    "mountains",
    "river",
    "coast",
    "forest",
    "canyon",
    "waterfall",
    "wildlife",
    "lake",
)

Sleep = Callable[[float], None]


# --------------------------------------------------------------------------- HTTP


class Throttle:
    """Space successive calls to ``wait()`` at least ``1 / rate_per_sec`` seconds apart."""

    def __init__(
        self,
        rate_per_sec: float,
        *,
        clock: Callable[[], float] = time.monotonic,
        sleep: Sleep = time.sleep,
    ) -> None:
        self.interval = 1.0 / rate_per_sec if rate_per_sec and rate_per_sec > 0 else 0.0
        self._clock = clock
        self._sleep = sleep
        self._next_at: float | None = None

    def wait(self) -> None:
        if self.interval <= 0:
            return
        now = self._clock()
        if self._next_at is not None and self._next_at > now:
            self._sleep(self._next_at - now)
            now = self._next_at
        self._next_at = now + self.interval


def _retry_after_seconds(response: httpx.Response) -> float | None:
    raw = response.headers.get("Retry-After")
    if not raw:
        return None
    raw = raw.strip()
    try:
        return max(0.0, float(raw))
    except ValueError:
        pass
    try:
        when = parsedate_to_datetime(raw)
    except (TypeError, ValueError):
        return None
    return max(0.0, when.timestamp() - time.time())


def request_with_retry(
    client: httpx.Client,
    url: str,
    *,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: float | None = None,
    max_attempts: int = 5,
    backoff_base: float = 1.0,
    max_backoff: float = 60.0,
    sleep: Sleep = time.sleep,
) -> httpx.Response | None:
    """GET ``url``, retrying 429/5xx and transport errors with exponential backoff.

    Returns ``None`` for 404. Honors ``Retry-After``. Raises ``httpx.HTTPStatusError``
    for other error statuses (or once retries are exhausted) and re-raises the last
    transport error when every attempt failed to connect.
    """
    kwargs: dict[str, Any] = {"params": params, "headers": headers}
    if timeout is not None:
        kwargs["timeout"] = timeout
    for attempt in range(1, max_attempts + 1):
        delay = min(max_backoff, backoff_base * (2 ** (attempt - 1)))
        try:
            response = client.get(url, **kwargs)
        except httpx.TransportError as exc:
            if attempt >= max_attempts:
                raise
            logger.warning("GET %s failed (%s); retry %d in %.1fs", url, exc, attempt, delay)
            sleep(delay)
            continue
        if response.status_code == 404:
            return None
        if response.status_code in RETRY_STATUS_CODES and attempt < max_attempts:
            retry_after = _retry_after_seconds(response)
            wait = min(max_backoff, retry_after) if retry_after is not None else delay
            logger.warning(
                "GET %s -> %d; retry %d in %.1fs", url, response.status_code, attempt, wait
            )
            sleep(wait)
            continue
        response.raise_for_status()
        return response
    raise AssertionError("unreachable")  # pragma: no cover


def get_json_with_retry(
    client: httpx.Client,
    url: str,
    **kwargs: Any,
) -> dict[str, Any] | None:
    """``request_with_retry`` + JSON object decoding. Returns ``None`` on 404."""
    response = request_with_retry(client, url, **kwargs)
    if response is None:
        return None
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError(f"Expected JSON object from {url}, got {type(payload).__name__}")
    return payload


# --------------------------------------------------------------------------- files


def download_to_cache(
    client: httpx.Client,
    url: str,
    dest: Path,
    *,
    chunk_size: int = 1 << 20,
) -> Path:
    """Stream ``url`` to ``dest`` once (temp file + atomic rename); reuse it if present."""
    dest = Path(dest)
    if dest.is_file() and dest.stat().st_size > 0:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=dest.parent, prefix=f".{dest.name}.", suffix=".part")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as fh:
            with client.stream("GET", url, follow_redirects=True) as response:
                response.raise_for_status()
                for chunk in response.iter_bytes(chunk_size):
                    fh.write(chunk)
        os.replace(tmp_path, dest)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise
    logger.info("Downloaded %s -> %s (%d bytes)", url, dest, dest.stat().st_size)
    return dest


def _raise_csv_field_limit() -> None:
    limit = sys.maxsize
    while True:
        try:
            csv.field_size_limit(limit)
            return
        except OverflowError:
            limit //= 10


def iter_csv_dicts(path: Path) -> Iterator[dict[str, str]]:
    """Stream rows of a (possibly BOM-prefixed, multi-line-field) CSV file as dicts."""
    _raise_csv_field_limit()
    with open(path, encoding="utf-8-sig", newline="") as fh:
        yield from csv.DictReader(fh)


def meets_resolution_floor(width: int, height: int) -> bool:
    """Return True when known pixel dimensions satisfy curate's resolution floor."""
    if width <= 0 or height <= 0:
        return False
    return max(width, height) >= MIN_LONG_EDGE and min(width, height) >= MIN_SHORT_EDGE


# --------------------------------------------------------------------------- filtering


def is_allowed_license(work: RawWork) -> bool:
    return normalize_license(work.license) is not None


def metadata_wall_worthy(work: RawWork) -> bool:
    """``is_wall_worthy`` on metadata alone, probing unknown dimensions as 1600x1600."""
    probe = (
        work.model_copy(update={"width": MIN_LONG_EDGE, "height": MIN_LONG_EDGE})
        if work.width <= 0 or work.height <= 0
        else work
    )
    return is_wall_worthy(probe)


def harvest(
    works: Iterator[RawWork],
    *,
    limit: int | None = None,
    prefilter: bool = True,
    skip_ids: Container[str] | None = None,
    aspect_only: str | None = None,
) -> Iterator[RawWork]:
    """Dedupe, license-gate, optionally wall-worthiness-gate, and cap a work stream.

    Stops pulling from ``works`` (and closes it) as soon as ``limit`` works have been
    yielded, so no further requests are made by the underlying generator.
    """
    if limit is not None and limit <= 0:
        close = getattr(works, "close", None)
        if close is not None:
            close()
        return
    seen: set[str] = set()
    yielded = 0
    try:
        for work in works:
            if work.id in seen:
                continue
            seen.add(work.id)
            if skip_ids is not None and work.id in skip_ids:
                continue
            if not is_allowed_license(work):
                continue
            if prefilter and not metadata_wall_worthy(work):
                continue
            if aspect_only is not None:
                if work.width <= 0 or work.height <= 0:
                    continue
                if classify_aspect(work.width, work.height) != aspect_only:
                    continue
            yield work
            yielded += 1
            if limit is not None and yielded >= limit:
                return
    finally:
        close = getattr(works, "close", None)
        if close is not None:
            close()


# --------------------------------------------------------------------------- registry
#
# Each entry is a generator function, so calling it does no I/O until first ``next()``.
# Source-specific keyword arguments (rates, ``sleep``, query lists, ...) are forwarded.


def _nga(
    client: httpx.Client,
    *,
    limit: int | None = None,
    cache_dir: Path,
    prefilter: bool = True,
    skip_ids: Container[str] | None = None,
    aspect_only: str | None = None,
    **kwargs: Any,
) -> Iterator[RawWork]:
    from commons_pipeline.sources.nga import iter_nga_bulk

    yield from harvest(
        iter_nga_bulk(client, cache_dir=Path(cache_dir), **kwargs),
        limit=limit,
        prefilter=prefilter,
        skip_ids=skip_ids,
        aspect_only=aspect_only,
    )


def _met(
    client: httpx.Client,
    *,
    limit: int | None = None,
    cache_dir: Path,
    prefilter: bool = True,
    skip_ids: Container[str] | None = None,
    aspect_only: str | None = None,
    **kwargs: Any,
) -> Iterator[RawWork]:
    from commons_pipeline.sources.met import iter_met_bulk

    yield from harvest(
        iter_met_bulk(client, cache_dir=Path(cache_dir), skip_ids=skip_ids, **kwargs),
        limit=limit,
        prefilter=prefilter,
        skip_ids=skip_ids,
        aspect_only=aspect_only,
    )


def _cma(
    client: httpx.Client,
    *,
    limit: int | None = None,
    cache_dir: Path,
    prefilter: bool = True,
    skip_ids: Container[str] | None = None,
    aspect_only: str | None = None,
    **kwargs: Any,
) -> Iterator[RawWork]:
    from commons_pipeline.sources.cleveland import iter_cleveland_bulk

    yield from harvest(
        iter_cleveland_bulk(client, **kwargs),
        limit=limit,
        prefilter=prefilter,
        skip_ids=skip_ids,
        aspect_only=aspect_only,
    )


def _aic(
    client: httpx.Client,
    *,
    limit: int | None = None,
    cache_dir: Path,
    prefilter: bool = True,
    skip_ids: Container[str] | None = None,
    aspect_only: str | None = None,
    **kwargs: Any,
) -> Iterator[RawWork]:
    from commons_pipeline.sources.artic import iter_artic_bulk

    yield from harvest(
        iter_artic_bulk(client, **kwargs),
        limit=limit,
        prefilter=prefilter,
        skip_ids=skip_ids,
        aspect_only=aspect_only,
    )


def _rijksmuseum(
    client: httpx.Client,
    *,
    limit: int | None = None,
    cache_dir: Path,
    prefilter: bool = True,
    skip_ids: Container[str] | None = None,
    aspect_only: str | None = None,
    **kwargs: Any,
) -> Iterator[RawWork]:
    from commons_pipeline.sources.rijksmuseum import iter_rijksmuseum_bulk

    yield from harvest(
        iter_rijksmuseum_bulk(client, **kwargs),
        limit=limit,
        prefilter=prefilter,
        skip_ids=skip_ids,
        aspect_only=aspect_only,
    )


def _loc(
    client: httpx.Client,
    *,
    limit: int | None = None,
    cache_dir: Path,
    prefilter: bool = True,
    skip_ids: Container[str] | None = None,
    aspect_only: str | None = None,
    **kwargs: Any,
) -> Iterator[RawWork]:
    from commons_pipeline.sources.loc_nps import iter_loc_bulk

    yield from harvest(
        iter_loc_bulk(client, **kwargs),
        limit=limit,
        prefilter=prefilter,
        skip_ids=skip_ids,
        aspect_only=aspect_only,
    )


def _nps(
    client: httpx.Client,
    *,
    limit: int | None = None,
    cache_dir: Path,
    prefilter: bool = True,
    skip_ids: Container[str] | None = None,
    aspect_only: str | None = None,
    **kwargs: Any,
) -> Iterator[RawWork]:
    from commons_pipeline.sources.loc_nps import iter_nps_bulk

    yield from harvest(
        iter_nps_bulk(client, **kwargs),
        limit=limit,
        prefilter=prefilter,
        skip_ids=skip_ids,
        aspect_only=aspect_only,
    )


def _smk(
    client: httpx.Client,
    *,
    limit: int | None = None,
    cache_dir: Path,
    prefilter: bool = True,
    skip_ids: Container[str] | None = None,
    aspect_only: str | None = None,
    **kwargs: Any,
) -> Iterator[RawWork]:
    from commons_pipeline.sources.smk import iter_smk_bulk

    yield from harvest(
        iter_smk_bulk(client, **kwargs),
        limit=limit,
        prefilter=prefilter,
        skip_ids=skip_ids,
        aspect_only=aspect_only,
    )


def _vam(
    client: httpx.Client,
    *,
    limit: int | None = None,
    cache_dir: Path,
    prefilter: bool = True,
    skip_ids: Container[str] | None = None,
    aspect_only: str | None = None,
    **kwargs: Any,
) -> Iterator[RawWork]:
    from commons_pipeline.sources.vam import iter_vam_bulk

    yield from harvest(
        iter_vam_bulk(client, **kwargs),
        limit=limit,
        prefilter=prefilter,
        skip_ids=skip_ids,
        aspect_only=aspect_only,
    )


def _harvard(
    client: httpx.Client,
    *,
    limit: int | None = None,
    cache_dir: Path,
    prefilter: bool = True,
    skip_ids: Container[str] | None = None,
    aspect_only: str | None = None,
    **kwargs: Any,
) -> Iterator[RawWork]:
    from commons_pipeline.sources.harvard import iter_harvard_bulk

    yield from harvest(
        iter_harvard_bulk(client, **kwargs),
        limit=limit,
        prefilter=prefilter,
        skip_ids=skip_ids,
        aspect_only=aspect_only,
    )


def _smithsonian(
    client: httpx.Client,
    *,
    limit: int | None = None,
    cache_dir: Path,
    prefilter: bool = True,
    skip_ids: Container[str] | None = None,
    aspect_only: str | None = None,
    **kwargs: Any,
) -> Iterator[RawWork]:
    from commons_pipeline.sources.smithsonian import iter_smithsonian_bulk

    yield from harvest(
        iter_smithsonian_bulk(client, **kwargs),
        limit=limit,
        prefilter=prefilter,
        skip_ids=skip_ids,
        aspect_only=aspect_only,
    )


def _europeana(
    client: httpx.Client,
    *,
    limit: int | None = None,
    cache_dir: Path,
    prefilter: bool = True,
    skip_ids: Container[str] | None = None,
    aspect_only: str | None = None,
    **kwargs: Any,
) -> Iterator[RawWork]:
    from commons_pipeline.sources.europeana import iter_europeana_bulk

    yield from harvest(
        iter_europeana_bulk(client, aspect_only=aspect_only, **kwargs),
        limit=limit,
        prefilter=prefilter,
        skip_ids=skip_ids,
        aspect_only=aspect_only,
    )


def _tepapa(
    client: httpx.Client,
    *,
    limit: int | None = None,
    cache_dir: Path,
    prefilter: bool = True,
    skip_ids: Container[str] | None = None,
    aspect_only: str | None = None,
    **kwargs: Any,
) -> Iterator[RawWork]:
    from commons_pipeline.sources.tepapa import iter_tepapa_bulk

    yield from harvest(
        iter_tepapa_bulk(client, **kwargs),
        limit=limit,
        prefilter=prefilter,
        skip_ids=skip_ids,
        aspect_only=aspect_only,
    )


def _nasa(
    client: httpx.Client,
    *,
    limit: int | None = None,
    cache_dir: Path,
    prefilter: bool = True,
    skip_ids: Container[str] | None = None,
    aspect_only: str | None = None,
    **kwargs: Any,
) -> Iterator[RawWork]:
    from commons_pipeline.sources.nasa import iter_nasa_bulk

    yield from harvest(
        iter_nasa_bulk(client, aspect_only=aspect_only, **kwargs),
        limit=limit,
        prefilter=prefilter,
        skip_ids=skip_ids,
        aspect_only=aspect_only,
    )


def _esa_eso(
    client: httpx.Client,
    *,
    limit: int | None = None,
    cache_dir: Path,
    prefilter: bool = True,
    skip_ids: Container[str] | None = None,
    aspect_only: str | None = None,
    **kwargs: Any,
) -> Iterator[RawWork]:
    from commons_pipeline.sources.esa_eso import iter_esa_eso_bulk

    yield from harvest(
        iter_esa_eso_bulk(client, aspect_only=aspect_only, **kwargs),
        limit=limit,
        prefilter=prefilter,
        skip_ids=skip_ids,
        aspect_only=aspect_only,
    )


def _usgs_earth(
    client: httpx.Client,
    *,
    limit: int | None = None,
    cache_dir: Path,
    prefilter: bool = True,
    skip_ids: Container[str] | None = None,
    aspect_only: str | None = None,
    **kwargs: Any,
) -> Iterator[RawWork]:
    from commons_pipeline.sources.usgs_earth import iter_usgs_earth_bulk

    yield from harvest(
        iter_usgs_earth_bulk(client, aspect_only=aspect_only, **kwargs),
        limit=limit,
        prefilter=prefilter,
        skip_ids=skip_ids,
        aspect_only=aspect_only,
    )


def _wp_photos(
    client: httpx.Client,
    *,
    limit: int | None = None,
    cache_dir: Path,
    prefilter: bool = True,
    skip_ids: Container[str] | None = None,
    aspect_only: str | None = None,
    **kwargs: Any,
) -> Iterator[RawWork]:
    from commons_pipeline.sources.wp_photos import iter_wp_photos_bulk

    yield from harvest(
        iter_wp_photos_bulk(client, aspect_only=aspect_only, **kwargs),
        limit=limit,
        prefilter=prefilter,
        skip_ids=skip_ids,
        aspect_only=aspect_only,
    )


def _wellcome(
    client: httpx.Client,
    *,
    limit: int | None = None,
    cache_dir: Path,
    prefilter: bool = True,
    skip_ids: Container[str] | None = None,
    aspect_only: str | None = None,
    **kwargs: Any,
) -> Iterator[RawWork]:
    from commons_pipeline.sources.wellcome import iter_wellcome_bulk

    yield from harvest(
        iter_wellcome_bulk(client, aspect_only=aspect_only, **kwargs),
        limit=limit,
        prefilter=prefilter,
        skip_ids=skip_ids,
        aspect_only=aspect_only,
    )


def _japan_search(
    client: httpx.Client,
    *,
    limit: int | None = None,
    cache_dir: Path,
    prefilter: bool = True,
    skip_ids: Container[str] | None = None,
    aspect_only: str | None = None,
    **kwargs: Any,
) -> Iterator[RawWork]:
    from commons_pipeline.sources.japan_search import iter_japan_search_bulk

    yield from harvest(
        iter_japan_search_bulk(client, aspect_only=aspect_only, **kwargs),
        limit=limit,
        prefilter=prefilter,
        skip_ids=skip_ids,
        aspect_only=aspect_only,
    )


def _make_wikimedia_harvester(slug: str) -> Callable[..., Iterator[RawWork]]:
    def _runner(
        client: httpx.Client,
        *,
        limit: int | None = None,
        cache_dir: Path,
        prefilter: bool = True,
        skip_ids: Container[str] | None = None,
        aspect_only: str | None = None,
        **kwargs: Any,
    ) -> Iterator[RawWork]:
        from commons_pipeline.sources.wikimedia import iter_wikimedia_collection_bulk

        if aspect_only == "widescreen" and "max_candidates" not in kwargs:
            kwargs["max_candidates"] = 2000
        yield from harvest(
            iter_wikimedia_collection_bulk(slug, client, **kwargs),
            limit=limit,
            prefilter=prefilter,
            skip_ids=skip_ids,
            aspect_only=aspect_only,
        )

    return _runner


BULK_HARVESTERS: dict[str, Callable[..., Iterator[RawWork]]] = {
    "nga": _nga,
    "met": _met,
    "cma": _cma,
    "aic": _aic,
    "rijksmuseum": _rijksmuseum,
    "loc": _loc,
    "nps": _nps,
    "npm_taipei": _make_wikimedia_harvester("npm_taipei"),
    "palace_beijing": _make_wikimedia_harvester("palace_beijing"),
    "tnm_japan": _make_wikimedia_harvester("tnm_japan"),
    "nmk_korea": _make_wikimedia_harvester("nmk_korea"),
    "nm_delhi": _make_wikimedia_harvester("nm_delhi"),
    "mia_doha": _make_wikimedia_harvester("mia_doha"),
    "munal_mexico": _make_wikimedia_harvester("munal_mexico"),
    "pinacoteca_sp": _make_wikimedia_harvester("pinacoteca_sp"),
    "mnba_argentina": _make_wikimedia_harvester("mnba_argentina"),
    "auckland_art": _make_wikimedia_harvester("auckland_art"),
    "african_commons": _make_wikimedia_harvester("african_commons"),
    "smk_denmark": _smk,
    "vam_london": _vam,
    "wikimedia_featured": _make_wikimedia_harvester("wikimedia_featured"),
    "harvard_art": _harvard,
    "smithsonian": _smithsonian,
    "europeana": _europeana,
    "tepapa_nz": _tepapa,
    "nasa_images": _nasa,
    "esa_eso": _esa_eso,
    "usgs_earth": _usgs_earth,
    "wp_photos": _wp_photos,
    "wiki_loves": _make_wikimedia_harvester("wiki_loves"),
    "wellcome": _wellcome,
    "japan_search": _japan_search,
}


__all__ = [
    "BULK_HARVESTERS",
    "BULK_QUERIES",
    "MIN_LONG_EDGE",
    "MIN_SHORT_EDGE",
    "RETRY_STATUS_CODES",
    "Throttle",
    "download_to_cache",
    "get_json_with_retry",
    "harvest",
    "is_allowed_license",
    "iter_csv_dicts",
    "meets_resolution_floor",
    "metadata_wall_worthy",
    "request_with_retry",
]
