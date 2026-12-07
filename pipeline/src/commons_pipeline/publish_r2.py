"""Resumable concurrent R2 upload of built WebPs, plus the v1 catalog export (spec §5.1, §7.12)."""

from __future__ import annotations

import concurrent.futures as cf
import hashlib
import json
import logging
import os
import subprocess
import threading
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from commons_pipeline.models import CatalogFile, CatalogManifest, CuratedArtwork, utc_now_iso
from commons_pipeline.state import StateDB

logger = logging.getLogger(__name__)

DEFAULT_BUCKET = "art-commons-tv-media"
ART_CACHE_CONTROL = "public, max-age=31536000, immutable"
ART_CONTENT_TYPE = "image/webp"
CATALOG_CACHE_CONTROL = "public, max-age=300"
CATALOG_CONTENT_TYPE = "application/json; charset=utf-8"
R2_ENV_VARS = ("R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY")
_WRANGLER_CWD = Path(__file__).resolve().parents[3] / "cloudflare"
_ART_FILES = ("display.webp", "thumb.webp")


class Uploader(Protocol):
    def put(self, key: str, path: Path, content_type: str, cache_control: str) -> None: ...


class S3Uploader:
    """Uploads through R2's S3-compatible endpoint with boto3 (thread-safe client)."""

    def __init__(
        self,
        bucket: str,
        *,
        client: Any | None = None,
        account_id: str | None = None,
        access_key_id: str | None = None,
        secret_access_key: str | None = None,
        max_pool_connections: int = 32,
    ) -> None:
        self.bucket = bucket
        if client is None:
            try:
                import boto3
                from botocore.config import Config
            except ImportError as exc:  # pragma: no cover - depends on optional extra
                raise RuntimeError("boto3 is not installed; run `uv sync --extra r2`") from exc
            client = boto3.client(
                "s3",
                endpoint_url=f"https://{account_id}.r2.cloudflarestorage.com",
                aws_access_key_id=access_key_id,
                aws_secret_access_key=secret_access_key,
                region_name="auto",
                config=Config(max_pool_connections=max_pool_connections, retries={"max_attempts": 5}),
            )
        self.client = client

    @classmethod
    def from_env(cls, bucket: str, **kwargs: Any) -> S3Uploader:
        missing = [name for name in R2_ENV_VARS if not os.environ.get(name, "").strip()]
        if missing:
            raise RuntimeError(f"S3 uploader needs {', '.join(missing)} in the environment")
        return cls(
            bucket,
            account_id=os.environ["R2_ACCOUNT_ID"].strip(),
            access_key_id=os.environ["R2_ACCESS_KEY_ID"].strip(),
            secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"].strip(),
            **kwargs,
        )

    def put(self, key: str, path: Path, content_type: str, cache_control: str) -> None:
        self.client.upload_file(
            str(path),
            self.bucket,
            key,
            ExtraArgs={"ContentType": content_type, "CacheControl": cache_control},
        )


class WranglerUploader:
    """Fallback: one `wrangler r2 object put --remote` subprocess per object."""

    def __init__(
        self,
        bucket: str,
        *,
        runner: Callable[..., subprocess.CompletedProcess] = subprocess.run,
        cwd: Path | None = None,
        wrangler: Sequence[str] = ("wrangler",),
    ) -> None:
        self.bucket = bucket
        self.runner = runner
        self.cwd = cwd or _WRANGLER_CWD
        self.wrangler = tuple(wrangler)

    def put(self, key: str, path: Path, content_type: str, cache_control: str) -> None:
        cmd = [
            *self.wrangler,
            "r2",
            "object",
            "put",
            f"{self.bucket}/{key}",
            "--file",
            str(Path(path).resolve()),  # wrangler runs with cwd=cloudflare/
            "--content-type",
            content_type,
            "--cache-control",
            cache_control,
            "--remote",
        ]
        proc = self.runner(cmd, cwd=str(self.cwd), capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            raise RuntimeError(f"wrangler r2 put {key} failed: {(proc.stderr or proc.stdout or '').strip()}")


def make_uploader(kind: str, bucket: str = DEFAULT_BUCKET, *, workers: int = 16) -> Uploader:
    """`s3`, `wrangler`, or `auto` (S3 when all R2_* credentials are set, else wrangler)."""
    if kind == "auto":
        kind = "s3" if all(os.environ.get(n, "").strip() for n in R2_ENV_VARS) else "wrangler"
    if kind == "s3":
        return S3Uploader.from_env(bucket, max_pool_connections=max(10, workers * 2))
    if kind == "wrangler":
        return WranglerUploader(bucket)
    raise ValueError(f"Unknown uploader {kind!r}")


@dataclass
class PublishResult:
    uploaded: int = 0
    failed: list[str] = field(default_factory=list)
    errors: dict[str, str] = field(default_factory=dict)


class _Aborted(Exception):
    pass


def _prune(build_dir: Path, artwork_id: str) -> None:
    art_dir = build_dir / "art" / artwork_id
    for name in _ART_FILES:
        (art_dir / name).unlink(missing_ok=True)
    try:
        art_dir.rmdir()
    except OSError:
        pass


def publish_pending(
    state: StateDB,
    build_dir: Path,
    *,
    bucket: str = DEFAULT_BUCKET,
    workers: int = 16,
    prune_uploaded: bool = False,
    uploader: Uploader | None = None,
    batch_size: int = 200,
    require_llm_tags: bool = False,
) -> PublishResult:
    """Upload `art/<id>/{display,thumb}.webp` for every transcoded, not-yet-uploaded work.

    With ``require_llm_tags`` (the CLI default) bulk-built works must have been through
    ``llm-tag`` first, matching the sync-d1 gate.

    A work counts as uploaded only when both objects succeed. Successes are marked
    `r2_uploaded=1` in batches of ``batch_size`` (and on any exit, including Ctrl-C), so a re-run
    never re-uploads them. With ``prune_uploaded`` the local WebPs are deleted only after their
    mark is committed.
    """
    uploader = uploader or make_uploader("auto", bucket, workers=workers)
    workers = max(1, workers)
    stop = threading.Event()
    result = PublishResult()
    batch: list[str] = []

    def flush() -> None:
        if not batch:
            return
        ids = list(batch)
        state.mark_uploaded(ids)
        result.uploaded += len(ids)
        batch.clear()
        if prune_uploaded:
            for artwork_id in ids:
                _prune(build_dir, artwork_id)
        logger.info("publish-r2: %d works uploaded", result.uploaded)

    def upload_one(artwork_id: str) -> str:
        art_dir = build_dir / "art" / artwork_id
        paths = [art_dir / name for name in _ART_FILES]
        missing = [p.name for p in paths if not p.is_file()]
        if missing:
            raise FileNotFoundError(f"missing {', '.join(missing)} in {art_dir}")
        for path in paths:
            if stop.is_set():
                raise _Aborted()
            uploader.put(f"art/{artwork_id}/{path.name}", path, ART_CONTENT_TYPE, ART_CACHE_CONTROL)
        return artwork_id

    def collect(fut: cf.Future[str], artwork_id: str) -> BaseException | None:
        exc = fut.exception()
        if exc is None:
            batch.append(artwork_id)
            if len(batch) >= batch_size:
                flush()
            return None
        if isinstance(exc, Exception) and not isinstance(exc, _Aborted):
            result.failed.append(artwork_id)
            result.errors[artwork_id] = f"{type(exc).__name__}: {exc}"
            logger.warning("publish-r2: %s not uploaded: %s", artwork_id, exc)
            return None
        return exc

    pending_rows = (row.id for row in state.iter_pending_upload(require_llm_tags=require_llm_tags))
    pool = cf.ThreadPoolExecutor(max_workers=workers, thread_name_prefix="publish-r2")
    pending: dict[cf.Future[str], str] = {}
    try:
        exhausted = False
        while True:
            while not exhausted and len(pending) < workers * 4:
                artwork_id = next(pending_rows, None)
                if artwork_id is None:
                    exhausted = True
                    break
                pending[pool.submit(upload_one, artwork_id)] = artwork_id
            if not pending:
                break
            done, _ = cf.wait(pending, return_when=cf.FIRST_COMPLETED)
            errors = [e for e in (collect(f, pending.pop(f)) for f in done) if e is not None]
            if errors:
                raise errors[0]
    except BaseException:
        stop.set()
        pool.shutdown(wait=True, cancel_futures=True)
        for fut, artwork_id in list(pending.items()):
            if fut.done() and not fut.cancelled() and fut.exception() is None:
                batch.append(artwork_id)
        raise
    finally:
        pool.shutdown(wait=True)
        flush()
    result.failed.sort()
    return result


def publish_catalog_files(build_dir: Path, uploader: Uploader, *, version: int = 1) -> list[str]:
    """Upload the v1 catalog JSON, then its manifest (so the manifest never points at a missing file)."""
    keys = [f"catalog/artworks-v{version}.json", "catalog/manifest.json"]
    for key in keys:
        path = build_dir / key
        if not path.is_file():
            raise FileNotFoundError(f"{path} not found; run export-v1 first")
        uploader.put(key, path, CATALOG_CONTENT_TYPE, CATALOG_CACHE_CONTROL)
    return keys


def export_v1_catalog(
    state: StateDB,
    out_dir: Path,
    *,
    size: int = 500,
    cdn_base_url: str,
    version: int = 1,
) -> tuple[Path, Path]:
    """Write a balanced v1 sample (`catalog/artworks-v{version}.json` + `catalog/manifest.json`).

    Only works already on R2 are eligible. Institutions are taken round-robin (sorted by slug);
    within an institution works are taken in rand_key order, so the sample is deterministic.
    """
    if size < 1:
        raise ValueError("size must be >= 1")
    cdn = cdn_base_url.rstrip("/")
    by_inst: dict[str, list[tuple[int, str, str]]] = {}
    for row in state.iter_pending_d1(include_synced=True):
        rand_key = row.rand_key if row.rand_key is not None else state.assign_rand_key(row.id)
        by_inst.setdefault(row.institution_slug, []).append((rand_key, row.id, row.curated_json or ""))
    queues = {inst: sorted(items) for inst, items in sorted(by_inst.items())}

    chosen: list[CuratedArtwork] = []
    depth = 0
    while len(chosen) < size and any(depth < len(q) for q in queues.values()):
        for items in queues.values():
            if depth < len(items) and len(chosen) < size:
                art = CuratedArtwork.model_validate_json(items[depth][2])
                chosen.append(
                    art.model_copy(
                        update={
                            "image_url": f"{cdn}/art/{art.id}/display.webp",
                            "thumb_url": f"{cdn}/art/{art.id}/thumb.webp",
                        }
                    )
                )
        depth += 1
    if not chosen:
        raise ValueError("No uploaded artworks in the state DB to export")

    catalog = CatalogFile(version=version, generated_at=utc_now_iso(), artworks=chosen)
    catalog_dir = out_dir / "catalog"
    catalog_dir.mkdir(parents=True, exist_ok=True)
    catalog_path = catalog_dir / f"artworks-v{version}.json"
    payload = (json.dumps(catalog.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    catalog_path.write_bytes(payload)

    manifest = CatalogManifest(
        version=version,
        catalog_url=f"{cdn}/catalog/artworks-v{version}.json",
        generated_at=catalog.generated_at,
        artwork_count=len(chosen),
        sha256=hashlib.sha256(payload).hexdigest(),
    )
    manifest_path = catalog_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return catalog_path, manifest_path
