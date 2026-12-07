"""Resumable SQLite checkpoint state for the bulk harvest/build/publish pipeline (spec §5.1, §7.1)."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from commons_pipeline.models import CuratedArtwork, RawWork, utc_now_iso

RAND_KEY_RING = 2**31
STATUSES: tuple[str, ...] = (
    "discovered",
    "rejected",
    "curated",
    "transcoded",
    "uploaded",
    "d1_synced",
    "failed",
    "deferred",  # held back by select-balanced; revived by a later, larger selection
)
BUILT_STATUSES: tuple[str, ...] = ("transcoded", "uploaded", "d1_synced")
D1Target = Literal["local", "remote"]

_PAGE_SIZE = 500

_SCHEMA = """
CREATE TABLE IF NOT EXISTS works (
  id TEXT PRIMARY KEY,
  institution_slug TEXT NOT NULL,
  status TEXT NOT NULL,
  raw_json TEXT,
  curated_json TEXT,
  display_sha256 TEXT,
  thumb_sha256 TEXT,
  r2_uploaded INTEGER NOT NULL DEFAULT 0,
  d1_synced INTEGER NOT NULL DEFAULT 0,
  d1_local_synced INTEGER NOT NULL DEFAULT 0,
  rand_key INTEGER UNIQUE,
  error TEXT,
  updated_at TEXT,
  created_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_works_status_inst ON works(status, institution_slug);
CREATE INDEX IF NOT EXISTS idx_works_publish ON works(r2_uploaded, d1_synced);
CREATE TABLE IF NOT EXISTS llm_tags (
  id TEXT PRIMARY KEY,
  model TEXT NOT NULL,
  categories_json TEXT NOT NULL,
  wall_worthy INTEGER NOT NULL,
  reason TEXT,
  tagged_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS wikidata_cache (
  key TEXT PRIMARY KEY,
  value_json TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
"""

_COLUMNS = (
    "id, institution_slug, status, raw_json, curated_json, display_sha256, thumb_sha256, "
    "r2_uploaded, d1_synced, d1_local_synced, error, updated_at, rand_key, created_at"
)


def base_rand_key(artwork_id: str) -> int:
    """Deterministic uniform ring position for an artwork id (spec §7.1)."""
    return int.from_bytes(hashlib.sha256(artwork_id.encode("utf-8")).digest()[:4], "big") & 0x7FFFFFFF


@dataclass(frozen=True)
class WorkRow:
    """One `works` row: the spec §5.1 columns plus `rand_key`."""

    id: str
    institution_slug: str
    status: str
    raw_json: str | None
    curated_json: str | None
    display_sha256: str | None
    thumb_sha256: str | None
    r2_uploaded: int
    d1_synced: int
    d1_local_synced: int
    error: str | None
    updated_at: str | None
    rand_key: int | None
    created_at: str | None = None

    def raw(self) -> RawWork:
        if not self.raw_json:
            raise ValueError(f"Work {self.id} has no raw_json")
        return RawWork.model_validate_json(self.raw_json)

    def curated(self) -> CuratedArtwork:
        if not self.curated_json:
            raise ValueError(f"Work {self.id} has no curated_json")
        return CuratedArtwork.model_validate_json(self.curated_json)


def _curated_to_json(art: CuratedArtwork) -> str:
    return json.dumps(art.model_dump(mode="json"), ensure_ascii=False, separators=(",", ":"), sort_keys=True)


class StateDB:
    """Thread-safe (single RLock) wrapper over the pipeline checkpoint SQLite database."""

    def __init__(self, path: Path | str) -> None:
        self.path = Path(path)
        if str(path) != ":memory:":
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._tx_depth = 0
        self.conn = sqlite3.connect(str(path), check_same_thread=False, timeout=30.0)
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA synchronous=NORMAL")
        self.conn.executescript(_SCHEMA)
        existing = {row[1] for row in self.conn.execute("PRAGMA table_info(works)")}
        for column, decl in (("d1_local_synced", "INTEGER NOT NULL DEFAULT 0"), ("created_at", "TEXT")):
            if column not in existing:  # forward-migrate DBs from earlier builds of this module
                self.conn.execute(f"ALTER TABLE works ADD COLUMN {column} {decl}")
        self.conn.commit()

    # -- plumbing -----------------------------------------------------------------

    def close(self) -> None:
        with self._lock:
            self.conn.commit()
            self.conn.close()

    def __enter__(self) -> StateDB:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    @contextmanager
    def transaction(self) -> Iterator[None]:
        """Group many writes into one commit (used by harvest for bulk inserts)."""
        with self._lock:
            self._tx_depth += 1
            try:
                yield
            except BaseException:
                self._tx_depth -= 1
                if self._tx_depth == 0:
                    self.conn.rollback()
                raise
            self._tx_depth -= 1
            if self._tx_depth == 0:
                self.conn.commit()

    def _commit(self) -> None:
        if self._tx_depth == 0:
            self.conn.commit()

    @staticmethod
    def _row(values: tuple) -> WorkRow:
        return WorkRow(*values)

    def get(self, artwork_id: str) -> WorkRow | None:
        with self._lock:
            cur = self.conn.execute(f"SELECT {_COLUMNS} FROM works WHERE id = ?", (artwork_id,))
            found = cur.fetchone()
        return self._row(found) if found else None

    def _iter_where(self, where: str, params: tuple, limit: int | None = None) -> Iterator[WorkRow]:
        """Keyset-paginate by id so callers may mutate rows while iterating."""
        last_id = ""
        yielded = 0
        while True:
            page = _PAGE_SIZE if limit is None else min(_PAGE_SIZE, limit - yielded)
            if page <= 0:
                return
            with self._lock:
                rows = self.conn.execute(
                    f"SELECT {_COLUMNS} FROM works WHERE ({where}) AND id > ? ORDER BY id LIMIT ?",
                    (*params, last_id, page),
                ).fetchall()
            if not rows:
                return
            for values in rows:
                yield self._row(values)
                yielded += 1
            last_id = rows[-1][0]
            if len(rows) < page:
                return

    # -- discovery / build ----------------------------------------------------------

    def upsert_discovered(self, work: RawWork) -> bool:
        """Insert or refresh a discovered work. Returns False if it is already past `discovered`."""
        raw_json = work.model_dump_json()
        now = utc_now_iso()
        with self._lock:
            cur = self.conn.execute(
                """
                INSERT INTO works (id, institution_slug, status, raw_json, updated_at, created_at)
                VALUES (?, ?, 'discovered', ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET raw_json = excluded.raw_json,
                  institution_slug = excluded.institution_slug, updated_at = excluded.updated_at
                WHERE works.status = 'discovered'
                """,
                (work.id, work.institution_slug, raw_json, now, now),
            )
            changed = cur.rowcount > 0
            self._commit()
        return changed

    def iter_by_status(
        self,
        status: str,
        institution: str | None = None,
        limit: int | None = None,
    ) -> Iterator[WorkRow]:
        if institution is None:
            return self._iter_where("status = ?", (status,), limit)
        return self._iter_where("status = ? AND institution_slug = ?", (status, institution), limit)

    def institutions_with_status(self, status: str) -> list[str]:
        with self._lock:
            rows = self.conn.execute(
                "SELECT DISTINCT institution_slug FROM works WHERE status = ? ORDER BY institution_slug",
                (status,),
            ).fetchall()
        return [r[0] for r in rows]

    def known_ids(self, institution: str | None = None) -> set[str]:
        """Every id already recorded (any status), optionally for one institution."""
        with self._lock:
            if institution is None:
                rows = self.conn.execute("SELECT id FROM works").fetchall()
            else:
                rows = self.conn.execute(
                    "SELECT id FROM works WHERE institution_slug = ?", (institution,)
                ).fetchall()
        return {r[0] for r in rows}

    def built_counts(self) -> dict[str, int]:
        """Works per institution that have made it to `transcoded` or beyond."""
        placeholders = ",".join("?" for _ in BUILT_STATUSES)
        with self._lock:
            rows = self.conn.execute(
                f"SELECT institution_slug, COUNT(*) FROM works WHERE status IN ({placeholders}) "
                "GROUP BY institution_slug",
                BUILT_STATUSES,
            ).fetchall()
        return {inst: n for inst, n in rows}

    def _set_status(self, artwork_id: str, status: str, error: str | None) -> None:
        with self._lock:
            self.conn.execute(
                "UPDATE works SET status = ?, error = ?, updated_at = ? WHERE id = ?",
                (status, error, utc_now_iso(), artwork_id),
            )
            self._commit()

    def mark_rejected(self, artwork_id: str, reason: str) -> None:
        self._set_status(artwork_id, "rejected", reason)

    def mark_failed(self, artwork_id: str, error: str) -> None:
        self._set_status(artwork_id, "failed", error)

    def reset_failed(self, institution: str | None = None) -> int:
        """Move `failed` rows back to `discovered` so the next build retries them."""
        sql = "UPDATE works SET status = 'discovered', error = NULL, updated_at = ? WHERE status = 'failed'"
        params: tuple = (utc_now_iso(),)
        if institution is not None:
            sql += " AND institution_slug = ?"
            params += (institution,)
        with self._lock:
            cur = self.conn.execute(sql, params)
            self._commit()
        return cur.rowcount

    def mark_transcoded(
        self,
        artwork_id: str,
        curated: CuratedArtwork,
        display_sha256: str,
        thumb_sha256: str,
    ) -> None:
        with self._lock:
            self.conn.execute(
                """
                UPDATE works SET status = 'transcoded', curated_json = ?, display_sha256 = ?,
                  thumb_sha256 = ?, r2_uploaded = 0, d1_synced = 0, d1_local_synced = 0,
                  error = NULL, updated_at = ?
                WHERE id = ?
                """,
                (_curated_to_json(curated), display_sha256, thumb_sha256, utc_now_iso(), artwork_id),
            )
            self.assign_rand_key(artwork_id)
            self._commit()

    def import_uploaded(self, art: CuratedArtwork) -> bool:
        """Record an already-published artwork (spec §7.8). Returns True if it is (re)queued for D1."""
        curated_json = _curated_to_json(art)
        now = utc_now_iso()
        with self._lock:
            existing = self.get(art.id)
            if existing is not None and existing.r2_uploaded and existing.curated_json == curated_json:
                self.assign_rand_key(art.id)
                self._commit()
                return False
            self.conn.execute(
                """
                INSERT INTO works (id, institution_slug, status, curated_json, r2_uploaded, updated_at, created_at)
                VALUES (?, ?, 'uploaded', ?, 1, ?, ?)
                ON CONFLICT(id) DO UPDATE SET status = 'uploaded', curated_json = excluded.curated_json,
                  institution_slug = excluded.institution_slug, r2_uploaded = 1, d1_synced = 0,
                  d1_local_synced = 0, error = NULL, updated_at = excluded.updated_at
                """,
                (art.id, art.institution_slug, curated_json, now, now),
            )
            self.assign_rand_key(art.id)
            self._commit()
        return True

    # -- publish -------------------------------------------------------------------

    def iter_pending_upload(self, limit: int | None = None, *, require_llm_tags: bool = False) -> Iterator[WorkRow]:
        where = "status = 'transcoded' AND r2_uploaded = 0"
        if require_llm_tags:
            where += " AND (raw_json IS NULL OR id IN (SELECT id FROM llm_tags))"
        return self._iter_where(where, (), limit)

    def mark_uploaded(self, ids: Iterable[str]) -> None:
        now = utc_now_iso()
        with self._lock:
            self.conn.executemany(
                """
                UPDATE works SET r2_uploaded = 1,
                  status = CASE WHEN status IN ('curated', 'transcoded') THEN 'uploaded' ELSE status END,
                  updated_at = ?
                WHERE id = ?
                """,
                [(now, i) for i in ids],
            )
            self._commit()

    def iter_pending_d1(
        self,
        *,
        target: D1Target = "remote",
        include_synced: bool = False,
        include_unuploaded: bool = False,
        require_llm_tags: bool = False,
        limit: int | None = None,
    ) -> Iterator[WorkRow]:
        """Uploaded works not yet synced to the given D1 target (or all uploaded works).

        ``include_unuploaded`` also yields built (`transcoded`) works whose WebPs are not on R2
        yet; only meant for local smoke tests, never for the production D1.
        """
        if include_unuploaded:
            where = "curated_json IS NOT NULL AND status IN ('transcoded', 'uploaded', 'd1_synced')"
        else:
            where = "r2_uploaded = 1 AND curated_json IS NOT NULL AND status IN ('uploaded', 'd1_synced')"
        if not include_synced:
            where += " AND d1_local_synced = 0" if target == "local" else " AND d1_synced = 0"
        if require_llm_tags:
            # Works built by the bulk pipeline must be LLM-tagged; imported works (no raw_json)
            # carry curated categories already.
            where += " AND (raw_json IS NULL OR id IN (SELECT id FROM llm_tags))"
        return self._iter_where(where, (), limit)

    def mark_d1_synced(self, ids: Iterable[str], *, target: D1Target = "remote") -> None:
        now = utc_now_iso()
        if target == "local":
            sql = "UPDATE works SET d1_local_synced = 1, updated_at = ? WHERE id = ?"
        else:
            sql = "UPDATE works SET d1_synced = 1, status = 'd1_synced', updated_at = ? WHERE id = ?"
        with self._lock:
            self.conn.executemany(sql, [(now, i) for i in ids])
            self._commit()

    def count_built_not_uploaded(self) -> int:
        with self._lock:
            return int(
                self.conn.execute(
                    "SELECT COUNT(*) FROM works WHERE status = 'transcoded' AND r2_uploaded = 0"
                ).fetchone()[0]
            )

    def counts(self) -> dict[str, dict[str, int]]:
        with self._lock:
            rows = self.conn.execute(
                "SELECT status, institution_slug, COUNT(*) FROM works "
                "GROUP BY status, institution_slug ORDER BY status, institution_slug"
            ).fetchall()
        out: dict[str, dict[str, int]] = {}
        for status, inst, n in rows:
            out.setdefault(status, {})[inst] = n
        return out

    def set_status_many(self, ids: Iterable[str], status: str) -> None:
        if status not in STATUSES:
            raise ValueError(status)
        now = utc_now_iso()
        with self._lock:
            self.conn.executemany(
                "UPDATE works SET status = ?, updated_at = ? WHERE id = ?", [(status, now, i) for i in ids]
            )
            self._commit()

    # -- LLM tags -------------------------------------------------------------------

    def iter_for_tagging(
        self, statuses: Iterable[str], limit: int | None = None, *,
        institution: str | None = None, retag_before: str | None = None,
    ) -> Iterator[WorkRow]:
        """Untagged works, plus older reviews when a fixed cutoff is supplied.

        Keep the same UTC cutoff when resuming: completed reviews get a newer
        tagged_at and are skipped. Institution filtering precedes the limit.
        """
        statuses = tuple(statuses)
        marks = ", ".join("?" for _ in statuses)
        where = f"status IN ({marks}) AND curated_json IS NOT NULL"
        params = statuses
        if institution is not None:
            where += " AND institution_slug = ?"
            params += (institution,)
        missing = "id NOT IN (SELECT id FROM llm_tags)"
        if retag_before is None:
            where += f" AND ({missing})"
        else:
            where += f" AND ({missing} OR id IN (SELECT id FROM llm_tags WHERE tagged_at < ?))"
            params += (retag_before,)
        return self._iter_where(where, params, limit)

    def iter_untagged(self, statuses: Iterable[str], limit: int | None = None) -> Iterator[WorkRow]:
        """Works in ``statuses`` with curated metadata and no LLM tag record yet."""
        return self.iter_for_tagging(statuses, limit)

    def llm_tag_for(self, artwork_id: str) -> dict | None:
        with self._lock:
            found = self.conn.execute(
                "SELECT model, categories_json, wall_worthy, reason, tagged_at FROM llm_tags WHERE id = ?",
                (artwork_id,),
            ).fetchone()
        if not found:
            return None
        model, cats, worthy, reason, at = found
        return {"model": model, "categories": json.loads(cats), "wall_worthy": bool(worthy), "reason": reason, "tagged_at": at}

    def apply_llm_tags(
        self, artwork_id: str, model: str, categories: list[str], wall_worthy: bool, reason: str
    ) -> str:
        """Record an LLM tagging result and apply it. Returns 'tagged', 'rejected' or 'kept'.

        Usable categories replace the curated ones and re-queue the work for both D1 targets.
        A not-wall-worthy verdict rejects works that are not yet live; works already uploaded
        or synced are left as they are (removal from D1 is a manual decision) -> 'kept'.
        """
        now = utc_now_iso()
        with self._lock:
            row = self.get(artwork_id)
            if row is None or row.curated_json is None:
                raise KeyError(artwork_id)
            self.conn.execute(
                "INSERT OR REPLACE INTO llm_tags (id, model, categories_json, wall_worthy, reason, tagged_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (artwork_id, model, json.dumps(categories), int(wall_worthy), reason, now),
            )
            if wall_worthy and categories:
                curated = row.curated().model_copy(update={"categories": categories})
                curated = CuratedArtwork.model_validate(curated.model_dump())
                self.conn.execute(
                    "UPDATE works SET curated_json = ?, d1_synced = 0, d1_local_synced = 0, "
                    "status = CASE WHEN status = 'd1_synced' THEN 'uploaded' ELSE status END, "
                    "updated_at = ? WHERE id = ?",
                    (_curated_to_json(curated), now, artwork_id),
                )
                outcome = "tagged"
            elif not row.r2_uploaded and not row.d1_synced:
                self.conn.execute(
                    "UPDATE works SET status = 'rejected', error = ?, updated_at = ? WHERE id = ?",
                    (f"llm: not wall-worthy ({reason})"[:500], now, artwork_id),
                )
                outcome = "rejected"
            else:
                outcome = "kept"
            self._commit()
        return outcome

    # -- rand_key -------------------------------------------------------------------

    def assign_rand_key(self, artwork_id: str) -> int:
        """Return the persisted rand_key, assigning sha256-derived + linear probe if absent (§7.1)."""
        with self._lock:
            found = self.conn.execute("SELECT rand_key FROM works WHERE id = ?", (artwork_id,)).fetchone()
            if found is None:
                raise KeyError(artwork_id)
            if found[0] is not None:
                return int(found[0])
            key = base_rand_key(artwork_id)
            while self.conn.execute(
                "SELECT 1 FROM works WHERE rand_key = ? AND id != ?", (key, artwork_id)
            ).fetchone():
                key = (key + 1) % RAND_KEY_RING
            self.conn.execute("UPDATE works SET rand_key = ? WHERE id = ?", (key, artwork_id))
            self._commit()
            return key

    # -- wikidata cache ---------------------------------------------------------------

    def wikidata_get(self, key: str) -> dict[str, str] | None:
        """Cached lookup: None = never looked up, {} = looked up with no match, else the labels."""
        with self._lock:
            found = self.conn.execute("SELECT value_json FROM wikidata_cache WHERE key = ?", (key,)).fetchone()
        if found is None:
            return None
        value = json.loads(found[0])
        return value if isinstance(value, dict) else {}

    def wikidata_put(self, key: str, value: dict[str, str] | None) -> None:
        with self._lock:
            self.conn.execute(
                "INSERT INTO wikidata_cache (key, value_json, updated_at) VALUES (?, ?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value_json = excluded.value_json, updated_at = excluded.updated_at",
                (key, json.dumps(value or {}, ensure_ascii=False), utc_now_iso()),
            )
            self._commit()
