"""Deterministic D1 seed SQL rendering and resumable chunked `wrangler d1 execute` sync (spec §5.1, §7)."""

from __future__ import annotations

import json
import logging
import subprocess
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from commons_pipeline.curate import classify_media_type
from commons_pipeline.models import CuratedArtwork, utc_now_iso
from commons_pipeline.state import StateDB, WorkRow

logger = logging.getLogger(__name__)

DEFAULT_DATABASE = "art-commons-tv-catalog"
DEFAULT_WRANGLER_CWD = Path(__file__).resolve().parents[3] / "cloudflare"

SyncMode = Literal["local", "remote", "emit-only"]
Runner = Callable[..., subprocess.CompletedProcess]

_ARTWORK_COLUMNS: tuple[str, ...] = (
    "id",
    "title",
    "artist",
    "year",
    "medium",
    "source_institution",
    "institution_slug",
    "license",
    "attribution_text",
    "source_url",
    "categories_json",
    "tags_json",
    "aspect_class",
    "width",
    "height",
    "dominant_hex",
    "mood",
    "depicted_location_json",
    "image_url",
    "thumb_url",
    "rand_key",
    "created_at",
    "media_type",
)
# created_at keeps its first-synced value on re-sync; everything else is replaced.
_UPDATE_COLUMNS = tuple(c for c in _ARTWORK_COLUMNS if c not in ("id", "created_at"))

_NOW_SQL = "strftime('%Y-%m-%dT%H:%M:%SZ', 'now')"

META_REFRESH_SQL = f"""INSERT INTO catalog_meta (key, value_json, updated_at) VALUES
  ('total_count', (SELECT CAST(COUNT(*) AS TEXT) FROM artworks), {_NOW_SQL}),
  ('counts_by_category', (SELECT COALESCE(json_group_object(category_slug, n), '{{}}') FROM (
    SELECT ac.category_slug AS category_slug, COUNT(*) AS n
    FROM artwork_categories ac JOIN artworks a ON a.id = ac.artwork_id
    GROUP BY ac.category_slug ORDER BY ac.category_slug)), {_NOW_SQL}),
  ('counts_by_institution', (SELECT COALESCE(json_group_object(institution_slug, n), '{{}}') FROM (
    SELECT institution_slug, COUNT(*) AS n FROM artworks
    GROUP BY institution_slug ORDER BY institution_slug)), {_NOW_SQL}),
  ('counts_by_aspect', (SELECT COALESCE(json_group_object(aspect_class, n), '{{}}') FROM (
    SELECT aspect_class, COUNT(*) AS n FROM artworks
    GROUP BY aspect_class ORDER BY aspect_class)), {_NOW_SQL}),
  ('counts_by_media', (SELECT COALESCE(json_group_object(media_type, n), '{{}}') FROM (
    SELECT media_type, COUNT(*) AS n FROM artworks
    GROUP BY media_type ORDER BY media_type)), {_NOW_SQL}),
  ('generated_at', json_quote({_NOW_SQL}), {_NOW_SQL})
ON CONFLICT(key) DO UPDATE SET value_json = excluded.value_json, updated_at = excluded.updated_at;
"""
"""Recomputes total_count / counts_by_* / generated_at in `catalog_meta` from the live tables (§7.4)."""


def sql_literal(value: object) -> str:
    """Render a Python value as a SQLite literal. Strings double single quotes; NUL is dropped."""
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, int):
        return str(value)
    text = str(value).replace("\x00", "")
    return "'" + text.replace("'", "''") + "'"


def _compact_json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def render_artwork_sql(art: CuratedArtwork, rand_key: int, created_at: str) -> str:
    """UPSERT one artwork, then replace its category rows (§7.2). No BEGIN/COMMIT (§7.5)."""
    loc = art.depicted_location.to_dict() if art.depicted_location is not None else None
    values: dict[str, object] = {
        "id": art.id,
        "title": art.title,
        "artist": art.artist,
        "year": art.year,
        "medium": art.medium,
        "source_institution": art.source_institution,
        "institution_slug": art.institution_slug,
        "license": art.license,
        "attribution_text": art.attribution_text,
        "source_url": art.source_url,
        "categories_json": _compact_json(list(art.categories)),
        "tags_json": _compact_json(list(art.tags)),
        "aspect_class": art.aspect_class,
        "width": int(art.width),
        "height": int(art.height),
        "dominant_hex": art.dominant_hex,
        "mood": art.mood,
        "depicted_location_json": _compact_json(loc) if loc is not None else None,
        "image_url": art.image_url,
        "thumb_url": art.thumb_url,
        "rand_key": int(rand_key),
        "created_at": created_at,
        "media_type": classify_media_type(art),
    }
    columns = ", ".join(_ARTWORK_COLUMNS)
    literals = ", ".join(sql_literal(values[c]) for c in _ARTWORK_COLUMNS)
    updates = ", ".join(f"{c} = excluded.{c}" for c in _UPDATE_COLUMNS)
    art_id = sql_literal(art.id)
    lines = [
        f"INSERT INTO artworks ({columns}) VALUES ({literals}) ON CONFLICT(id) DO UPDATE SET {updates};",
        f"DELETE FROM artwork_categories WHERE artwork_id = {art_id};",
    ]
    for slug in art.categories:
        lines.append(
            "INSERT INTO artwork_categories (category_slug, rand_key, artwork_id) "
            f"VALUES ({sql_literal(slug)}, {int(rand_key)}, {art_id});"
        )
    return "\n".join(lines) + "\n"


def render_meta_sql(version: int) -> str:
    """Set the catalog version, then recompute the derived catalog_meta keys."""
    if version < 1:
        raise ValueError("version must be >= 1")
    version_sql = (
        "INSERT INTO catalog_meta (key, value_json, updated_at) VALUES "
        f"('version', {sql_literal(str(int(version)))}, {_NOW_SQL}) "
        "ON CONFLICT(key) DO UPDATE SET value_json = excluded.value_json, updated_at = excluded.updated_at;\n"
    )
    return version_sql + META_REFRESH_SQL


class D1SyncError(RuntimeError):
    """A wrangler execution failed; works from earlier chunks stay marked synced."""


@dataclass
class SyncResult:
    chunks: list[Path] = field(default_factory=list)
    meta_file: Path | None = None
    executed_chunks: int = 0
    synced: int = 0
    meta_applied: bool = False
    skipped_unuploaded: int = 0


def _wrangler_cmd(wrangler: Sequence[str], database: str, mode: str, path: Path) -> list[str]:
    return [*wrangler, "d1", "execute", database, f"--{mode}", "--file", str(path.resolve()), "--yes"]


def _run(runner: Runner, cmd: list[str], cwd: Path) -> tuple[bool, str]:
    try:
        proc = runner(cmd, cwd=str(cwd), capture_output=True, text=True, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        return False, f"{type(exc).__name__}: {exc}"
    if proc.returncode != 0:
        return False, (proc.stderr or proc.stdout or f"exit {proc.returncode}").strip()
    return True, ""


def sync_d1(
    state: StateDB,
    out_dir: Path,
    *,
    database: str = DEFAULT_DATABASE,
    mode: SyncMode,
    chunk_size: int = 500,
    version: int,
    runner: Runner = subprocess.run,
    full: bool = False,
    include_unuploaded: bool = False,
    require_llm_tags: bool = True,
    wrangler_cwd: Path | None = None,
    wrangler: Sequence[str] = ("wrangler",),
) -> SyncResult:
    """Write pending uploaded works as `chunk-NNNNN.sql` (id order) and apply them one by one.

    Each successfully executed chunk marks its works synced for ``mode`` (local and remote are
    tracked separately) before the next chunk runs, so a failed or interrupted run resumes with
    only the remaining works. The meta refresh runs after the chunks, and also after a partial
    run, so `catalog_meta` counts always match the tables. ``emit-only`` writes files and marks
    nothing. ``full`` re-renders every uploaded work regardless of sync flags.

    Only works already on R2 (`r2_uploaded=1`) are synced, so D1 never points at missing images.
    ``include_unuploaded`` (local/emit-only only) also takes built-but-not-uploaded works, for
    local smoke tests before any R2 upload.

    ``require_llm_tags`` (default on) holds back bulk-built works that have not been through
    ``llm-tag`` yet, so rule-classifier categories never reach D1. Imported works are exempt.
    """
    if mode not in ("local", "remote", "emit-only"):
        raise ValueError(f"Unknown mode {mode!r}")
    if include_unuploaded and mode == "remote":
        raise ValueError("include_unuploaded is not allowed for remote D1 (images must be on R2 first)")
    if chunk_size < 1:
        raise ValueError("chunk_size must be >= 1")
    out_dir.mkdir(parents=True, exist_ok=True)
    for stale in [*out_dir.glob("chunk-*.sql"), out_dir / "meta.sql"]:
        stale.unlink(missing_ok=True)

    target = "local" if mode == "local" else "remote"
    fallback_created_at = utc_now_iso()
    result = SyncResult()
    chunk_ids: list[list[str]] = []
    buffer: list[str] = []
    ids: list[str] = []

    def flush() -> None:
        if not ids:
            return
        path = out_dir / f"chunk-{len(chunk_ids) + 1:05d}.sql"
        header = f"-- Art Commons TV D1 seed chunk {len(chunk_ids) + 1}: {len(ids)} artworks\n"
        path.write_text(header + "".join(buffer), encoding="utf-8")
        result.chunks.append(path)
        chunk_ids.append(list(ids))
        buffer.clear()
        ids.clear()

    row: WorkRow
    if not include_unuploaded:
        result.skipped_unuploaded = state.count_built_not_uploaded()
        if result.skipped_unuploaded:
            logger.info(
                "sync-d1: skipping %d built works not yet on R2 (run publish-r2 first)", result.skipped_unuploaded
            )
    for row in state.iter_pending_d1(
        target=target,
        include_synced=full,
        include_unuploaded=include_unuploaded,
        require_llm_tags=require_llm_tags,
    ):
        art = row.curated()
        rand_key = row.rand_key if row.rand_key is not None else state.assign_rand_key(row.id)
        buffer.append(render_artwork_sql(art, rand_key, row.created_at or fallback_created_at))
        ids.append(row.id)
        if len(ids) >= chunk_size:
            flush()
    flush()

    result.meta_file = out_dir / "meta.sql"
    result.meta_file.write_text(render_meta_sql(version), encoding="utf-8")
    logger.info("sync-d1: wrote %d chunk(s) + meta.sql to %s", len(result.chunks), out_dir)
    if mode == "emit-only":
        return result

    cwd = wrangler_cwd or DEFAULT_WRANGLER_CWD
    failure: str | None = None
    for path, chunk in zip(result.chunks, chunk_ids):
        ok, detail = _run(runner, _wrangler_cmd(wrangler, database, mode, path), cwd)
        if not ok:
            failure = f"{path.name}: {detail}"
            break
        state.mark_d1_synced(chunk, target=target)
        result.executed_chunks += 1
        result.synced += len(chunk)
        logger.info("sync-d1: applied %s (%d works)", path.name, len(chunk))

    if failure is None or result.executed_chunks > 0:
        ok, detail = _run(runner, _wrangler_cmd(wrangler, database, mode, result.meta_file), cwd)
        result.meta_applied = ok
        if not ok and failure is None:
            failure = f"meta.sql: {detail}"
    if failure is not None:
        raise D1SyncError(
            f"D1 sync stopped at {failure} ({result.synced} works synced this run; re-run to resume)"
        )
    return result
