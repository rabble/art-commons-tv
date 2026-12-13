"""Resumable, concurrent bulk harvest + build runner backed by the SQLite state DB (spec §5.1).

Concurrency model: a bounded ThreadPoolExecutor does the per-work download/curate/transcode,
gated by a per-host ``threading.Semaphore`` for downloads. Every state-DB status write happens on
the calling (main) thread as each future completes, one commit per work, so an interrupted run
leaves unfinished works in ``discovered`` and the next run resumes exactly there.
"""

from __future__ import annotations

import concurrent.futures as cf
import hashlib
import inspect
import logging
import os
import threading
import time
import zipfile
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from PIL import Image, UnidentifiedImageError

from commons_pipeline.curate import (
    DEFAULT_USER_AGENT,
    _lookup_wikidata_place,
    _normalize_match_key,
    classify_aspect,
    curate_work,
    is_wall_worthy,
)
from commons_pipeline.models import CuratedArtwork, RawWork
from commons_pipeline.sources import build_http_client
from commons_pipeline.state import StateDB, WorkRow
from commons_pipeline.transcode import transcode_artwork

logger = logging.getLogger(__name__)

Harvester = Callable[..., Iterator[RawWork]]

_RETRYABLE_STATUS = frozenset({429, 500, 502, 503, 504})
_MAX_BACKOFF_SECONDS = 120.0
_EXIF_ORIENTATION_TAG = 0x0112
_HARVEST_COMMIT_EVERY = 500


# ---------------------------------------------------------------------------------------
# harvest
# ---------------------------------------------------------------------------------------


@dataclass
class HarvestStats:
    seen: int = 0
    upserted: int = 0
    error: str | None = None


def run_harvest(
    state: StateDB,
    harvesters: dict[str, Harvester],
    sources: Sequence[str],
    *,
    max_per_source: int | None,
    cache_dir: Path,
    http_factory: Callable[[], httpx.Client] | None = None,
    skip_known: bool = True,
    aspect_only: str | None = None,
) -> dict[str, HarvestStats]:
    """Stream each selected bulk harvester into the state DB as `discovered` rows.

    Rows already past `discovered` are left untouched, so re-harvesting is safe. With
    ``skip_known`` (default), harvesters that accept ``skip_ids`` are given every id already in
    the state DB so a resumed harvest skips them (no per-object refetch); ``max_per_source`` then
    bounds the *new* works per run. A failing source is recorded in its stats and does not stop
    the others.
    """
    selected = list(harvesters) if not sources or "all" in sources else list(sources)
    unknown = [s for s in selected if s not in harvesters]
    if unknown:
        raise ValueError(f"Unknown source slug(s): {', '.join(unknown)} (known: {', '.join(harvesters)})")

    cache_dir.mkdir(parents=True, exist_ok=True)
    factory = http_factory or (lambda: build_http_client(timeout=60.0))
    results: dict[str, HarvestStats] = {}
    with factory() as client:
        for slug in selected:
            stats = results[slug] = HarvestStats()
            harvester = harvesters[slug]
            kwargs: dict[str, object] = {"limit": max_per_source, "cache_dir": cache_dir}
            if skip_known and _accepts_kwarg(harvester, "skip_ids"):
                kwargs["skip_ids"] = frozenset(state.known_ids(slug))
            if aspect_only is not None and _accepts_kwarg(harvester, "aspect_only"):
                kwargs["aspect_only"] = aspect_only
            iterator = harvester(client, **kwargs)
            exhausted = False
            while not exhausted:
                # Commit in batches; a source error still commits the rows yielded before it.
                with state.transaction():
                    try:
                        for work in iterator:
                            stats.seen += 1
                            if state.upsert_discovered(work):
                                stats.upserted += 1
                            if stats.seen % _HARVEST_COMMIT_EVERY == 0:
                                break
                        else:
                            exhausted = True
                    except Exception as exc:  # one broken source must not sink the others
                        stats.error = f"{type(exc).__name__}: {exc}"
                        exhausted = True
                logger.info("harvest %s: %d seen, %d upserted", slug, stats.seen, stats.upserted)
            if stats.error:
                logger.error("harvest %s failed after %d works: %s", slug, stats.seen, stats.error)
    return results


def _accepts_kwarg(fn: Callable[..., object], name: str) -> bool:
    try:
        params = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return False
    return name in params


# ---------------------------------------------------------------------------------------
# bulk build
# ---------------------------------------------------------------------------------------


@dataclass
class BuildStats:
    transcoded: int = 0
    rejected: int = 0
    failed: int = 0
    by_institution: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class _Outcome:
    work_id: str
    institution: str
    kind: str  # transcoded | rejected | failed
    curated: CuratedArtwork | None = None
    display_sha256: str = ""
    thumb_sha256: str = ""
    reason: str = ""


class _Aborted(Exception):
    """Raised inside workers once the run is being torn down."""


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _oriented_size(path: Path) -> tuple[int, int]:
    """Real pixel size after EXIF orientation, verifying the file is a decodable image."""
    with Image.open(path) as img:
        width, height = img.size
        orientation = img.getexif().get(_EXIF_ORIENTATION_TAG)
    if orientation in (5, 6, 7, 8):
        width, height = height, width
    return width, height


def _metadata_precheck(work: RawWork) -> bool:
    """`is_wall_worthy` on metadata, assuming adequate resolution when dimensions are unknown."""
    probe = (
        work.model_copy(update={"width": 1600, "height": 1600})
        if (work.width <= 0 or work.height <= 0)
        else work
    )
    return is_wall_worthy(probe)


def _download_headers(url: str) -> dict[str, str]:
    """Polite UA for every host; artic.edu's IIIF server also requires AIC-User-Agent,
    otherwise it answers with a Cloudflare challenge (HTTP 403)."""
    headers = {"User-Agent": DEFAULT_USER_AGENT}
    host = (urlsplit(url).hostname or "").lower()
    if host == "artic.edu" or host.endswith(".artic.edu"):
        headers["AIC-User-Agent"] = DEFAULT_USER_AGENT
    return headers


def _retry_delay(response: httpx.Response | None, attempt: int) -> float:
    if response is not None:
        retry_after = response.headers.get("Retry-After", "").strip()
        if retry_after.isdigit():
            return min(float(retry_after), _MAX_BACKOFF_SECONDS)
    return min(2.0 * (2**attempt), _MAX_BACKOFF_SECONDS)


class _Builder:
    def __init__(
        self,
        state: StateDB,
        build_dir: Path,
        cdn_base_url: str,
        *,
        client: httpx.Client,
        per_host: int,
        prune_downloads: bool,
        wikidata: bool,
        download_dir: Path,
        max_retries: int,
        retry_sleep: Callable[[float], None] | None,
    ) -> None:
        self.state = state
        self.build_dir = build_dir
        self.cdn_base_url = cdn_base_url
        self.client = client
        self.per_host = per_host
        self.prune_downloads = prune_downloads
        self.wikidata = wikidata
        self.download_dir = download_dir
        self.max_retries = max_retries
        self.retry_sleep: Callable[[float], object] = retry_sleep or time.sleep
        self.stop = threading.Event()
        self._host_lock = threading.Lock()
        self._host_sems: dict[str, threading.Semaphore] = {}

    def _host_semaphore(self, url: str) -> threading.Semaphore:
        host = urlsplit(url).hostname or ""
        with self._host_lock:
            sem = self._host_sems.get(host)
            if sem is None:
                sem = self._host_sems[host] = threading.Semaphore(self.per_host)
            return sem

    def _check_stop(self) -> None:
        if self.stop.is_set():
            raise _Aborted()

    # -- wikidata cache -----------------------------------------------------------------

    def location_lookup(self, place: str) -> dict[str, str] | None:
        key = _normalize_match_key(place)
        cached = self.state.wikidata_get(key)
        if cached is not None:
            return cached or None
        try:
            with self._host_semaphore("https://www.wikidata.org/"):
                found = _lookup_wikidata_place(place, client=self.client, raise_http_errors=True)
        except httpx.HTTPError as exc:
            # Transient (429/5xx/timeout): skip enrichment this time, retry on a later build.
            logger.info("wikidata lookup for %r failed transiently: %s", place, exc)
            return None
        self.state.wikidata_put(key, found)
        return found

    # -- download -------------------------------------------------------------------------

    def _download(self, url: str, dest: Path) -> None:
        sem = self._host_semaphore(url)
        part = dest.with_name(dest.name + ".part")
        for attempt in range(self.max_retries + 1):
            self._check_stop()
            response: httpx.Response | None = None
            error: Exception | None = None
            try:
                with sem, self.client.stream("GET", url, headers=_download_headers(url)) as resp:
                    response = resp
                    if resp.status_code not in _RETRYABLE_STATUS:
                        resp.raise_for_status()
                        with part.open("wb") as fh:
                            for chunk in resp.iter_bytes(1 << 16):
                                self._check_stop()
                                fh.write(chunk)
                        if urlsplit(url).path.lower().endswith(".zip") and zipfile.is_zipfile(part):
                            extracted = part.with_name(part.name + ".extracted")
                            try:
                                with zipfile.ZipFile(part) as zf:
                                    img_infos = [
                                        info
                                        for info in zf.infolist()
                                        if not info.is_dir()
                                        and not info.filename.startswith("__MACOSX/")
                                        and info.filename.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))
                                        and info.file_size > 0
                                        and info.file_size <= 250 * 1024 * 1024
                                    ]
                                    if not img_infos:
                                        raise ValueError(f"ZIP archive {url} contains no supported image")
                                    best = max(img_infos, key=lambda info: info.file_size)
                                    with zf.open(best) as zsrc, extracted.open("wb") as zdst:
                                        while True:
                                            self._check_stop()
                                            buf = zsrc.read(1 << 16)
                                            if not buf:
                                                break
                                            zdst.write(buf)
                                extracted.replace(dest)
                            finally:
                                extracted.unlink(missing_ok=True)
                        else:
                            part.replace(dest)
                        return
                    error = httpx.HTTPStatusError(
                        f"HTTP {resp.status_code} for {url}", request=resp.request, response=resp
                    )
            except httpx.TransportError as exc:
                error = exc
            finally:
                part.unlink(missing_ok=True)
            if attempt >= self.max_retries:
                assert error is not None
                raise error
            self.retry_sleep(_retry_delay(response, attempt))

    # -- one work ---------------------------------------------------------------------------

    def process(self, work: RawWork) -> _Outcome:
        src = self.download_dir / f"{work.id}.img"
        try:
            return self._process(work, src)
        except _Aborted:
            raise
        except Exception as exc:  # any per-work error is recorded; only BaseException aborts the run
            return _Outcome(work.id, work.institution_slug, "failed", reason=f"{type(exc).__name__}: {exc}")
        finally:
            if self.prune_downloads or self.stop.is_set():
                src.unlink(missing_ok=True)

    def _process(self, work: RawWork, src: Path) -> _Outcome:
        if not src.exists():
            self._download(work.image_url, src)
        self._check_stop()
        try:
            width, height = _oriented_size(src)
        except (UnidentifiedImageError, Image.DecompressionBombError) as exc:
            src.unlink(missing_ok=True)  # never cache a bad payload
            raise ValueError(f"undecodable image: {exc}") from exc

        sized = work.model_copy(update={"width": width, "height": height})
        curated = curate_work(
            sized,
            image_path=src,
            cdn_base_url=self.cdn_base_url,
            wikidata_lookup=self.wikidata,
            client=self.client if self.wikidata else None,
            location_lookup=self.location_lookup if self.wikidata else None,
        )
        if curated is None:
            return _Outcome(
                work.id, work.institution_slug, "rejected", reason=f"curation rejected {width}x{height} download"
            )

        self._check_stop()
        display_path, thumb_path = transcode_artwork(src, self.build_dir, work.id)
        with Image.open(display_path) as d_img:
            d_width, d_height = d_img.size
        curated = curated.model_copy(
            update={"width": d_width, "height": d_height, "aspect_class": classify_aspect(d_width, d_height)}
        )
        curated = CuratedArtwork.model_validate(curated.model_dump())  # re-validate the final row
        return _Outcome(
            work.id,
            work.institution_slug,
            "transcoded",
            curated=curated,
            display_sha256=_sha256_file(display_path),
            thumb_sha256=_sha256_file(thumb_path),
        )


def _record(state: StateDB, outcome: _Outcome, stats: BuildStats) -> None:
    if outcome.kind == "transcoded":
        assert outcome.curated is not None
        state.mark_transcoded(outcome.work_id, outcome.curated, outcome.display_sha256, outcome.thumb_sha256)
        stats.transcoded += 1
        stats.by_institution[outcome.institution] = stats.by_institution.get(outcome.institution, 0) + 1
    elif outcome.kind == "rejected":
        state.mark_rejected(outcome.work_id, outcome.reason)
        stats.rejected += 1
    else:
        state.mark_failed(outcome.work_id, outcome.reason)
        stats.failed += 1
        logger.warning("build failed for %s: %s", outcome.work_id, outcome.reason)


def run_bulk_build(
    state: StateDB,
    build_dir: Path,
    cdn_base_url: str,
    *,
    workers: int = 8,
    per_host: int = 3,
    prune_downloads: bool = True,
    max_per_source: int = 20000,
    target: int | None = None,
    wikidata: bool = False,
    http_factory: Callable[[], httpx.Client] | None = None,
    download_dir: Path | None = None,
    max_retries: int = 4,
    retry_sleep: Callable[[float], None] | None = None,
    progress_every: int = 100,
) -> BuildStats:
    """Process `discovered` rows into transcoded WebPs, resumably and with balanced source quotas.

    Institutions are interleaved round-robin. ``max_per_source`` caps works built per institution
    (counting works built by earlier runs); ``target`` caps the total. Works beyond a quota stay
    `discovered` for a later run with a higher cap.
    """
    if not cdn_base_url.startswith("https://"):
        raise ValueError("cdn_base_url must be an https:// URL")
    workers = max(1, workers)
    build_dir.mkdir(parents=True, exist_ok=True)
    download_dir = download_dir or (build_dir / ".downloads")
    download_dir.mkdir(parents=True, exist_ok=True)

    built = dict(state.built_counts())
    total_built = sum(built.values())
    in_flight: dict[str, int] = {}
    stats = BuildStats()

    iterators: dict[str, Iterator[WorkRow]] = {
        inst: state.iter_by_status("discovered", institution=inst)
        for inst in state.institutions_with_status("discovered")
    }

    def has_room(inst: str) -> bool:
        if target is not None and total_built + sum(in_flight.values()) >= target:
            return False
        return built.get(inst, 0) + in_flight.get(inst, 0) < max_per_source

    order: list[str] = list(iterators)
    cursor = 0

    def next_candidate() -> RawWork | None:
        """Round-robin over institutions with quota room; metadata-rejects inline (main thread)."""
        nonlocal cursor
        while True:
            live = [inst for inst in order if inst in iterators and has_room(inst)]
            if not live:
                return None
            inst = live[cursor % len(live)]
            cursor += 1
            row = next(iterators[inst], None)
            if row is None:
                del iterators[inst]
                continue
            try:
                work = row.raw()
            except ValueError as exc:
                state.mark_failed(row.id, f"bad raw_json: {exc}")
                stats.failed += 1
                continue
            if not _metadata_precheck(work):
                state.mark_rejected(row.id, "metadata pre-check (license, resolution, or object type)")
                stats.rejected += 1
                continue
            return work

    factory = http_factory or build_http_client
    client = factory()
    builder = _Builder(
        state,
        build_dir,
        cdn_base_url,
        client=client,
        per_host=per_host,
        prune_downloads=prune_downloads,
        wikidata=wikidata,
        download_dir=download_dir,
        max_retries=max_retries,
        retry_sleep=retry_sleep,
    )
    if retry_sleep is None:
        # Interruptible backoff: Ctrl-C sets `stop`, which wakes sleeping retries immediately.
        builder.retry_sleep = builder.stop.wait
    pool = cf.ThreadPoolExecutor(max_workers=workers, thread_name_prefix="bulk-build")
    pending: dict[cf.Future[_Outcome], str] = {}
    window = workers * 2
    processed = 0

    def collect(fut: cf.Future[_Outcome]) -> BaseException | None:
        nonlocal total_built, processed
        inst = pending.pop(fut)
        in_flight[inst] -= 1
        exc = fut.exception()
        if exc is not None:
            return exc
        outcome = fut.result()
        _record(state, outcome, stats)
        if outcome.kind == "transcoded":
            built[inst] = built.get(inst, 0) + 1
            total_built += 1
        processed += 1
        if progress_every and processed % progress_every == 0:
            logger.info(
                "bulk-build: %d transcoded, %d rejected, %d failed", stats.transcoded, stats.rejected, stats.failed
            )
        return None

    try:
        while True:
            while len(pending) < window:
                work = next_candidate()
                if work is None:
                    break
                in_flight[work.institution_slug] = in_flight.get(work.institution_slug, 0) + 1
                pending[pool.submit(builder.process, work)] = work.institution_slug
            if not pending:
                break
            done, _ = cf.wait(pending, return_when=cf.FIRST_COMPLETED)
            # Record every finished work first, then surface an interrupt (e.g. KeyboardInterrupt).
            errors = [exc for exc in (collect(fut) for fut in done) if exc is not None]
            if errors:
                raise errors[0]
    except BaseException:
        # Abort promptly: unstarted work is cancelled, in-flight work stops at its next checkpoint.
        # Works that still completed are recorded; the rest stay `discovered` for the next run.
        builder.stop.set()
        pool.shutdown(wait=True, cancel_futures=True)
        for fut in list(pending):
            if fut.done() and not fut.cancelled():
                try:
                    collect(fut)
                except Exception:  # pragma: no cover - best effort while unwinding
                    logger.exception("bulk-build: could not record %s during abort", fut)
        raise
    finally:
        pool.shutdown(wait=True)
        client.close()
        if prune_downloads:
            _prune_partial_downloads(download_dir)
    return stats


def _prune_partial_downloads(download_dir: Path) -> None:
    for leftover in download_dir.glob("*.part"):
        leftover.unlink(missing_ok=True)
    try:
        os.rmdir(download_dir)
    except OSError:
        pass
