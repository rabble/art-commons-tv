"""Tests for D1 SQL rendering and the resumable chunked wrangler sync."""

from __future__ import annotations

import json
import sqlite3
import subprocess
from pathlib import Path

import pytest

from commons_pipeline.cli import main as cli_main
from commons_pipeline.d1_sync import (
    META_REFRESH_SQL,
    D1SyncError,
    render_artwork_sql,
    render_meta_sql,
    sync_d1,
)
from commons_pipeline.models import CuratedArtwork
from commons_pipeline.state import StateDB, base_rand_key

MIGRATIONS_DIR = Path(__file__).resolve().parents[2] / "cloudflare" / "migrations"


def _art(id_: str, inst: str = "nga", **kw) -> CuratedArtwork:
    data = {
        "id": id_,
        "title": f"Title {id_}",
        "artist": "Unknown",
        "year": "1880",
        "medium": "Oil on canvas",
        "source_institution": "National Gallery of Art",
        "institution_slug": inst,
        "license": "CC0 1.0",
        "attribution_text": "Attribution.",
        "source_url": f"https://example.org/{id_}",
        "categories": ["landscapes", "seascapes"],
        "tags": ["landscapes", "sea"],
        "aspect_class": "widescreen",
        "width": 1920,
        "height": 1080,
        "dominant_hex": "#336699",
        "mood": "cool",
        "image_url": f"https://cdn.example/art/{id_}/display.webp",
        "thumb_url": f"https://cdn.example/art/{id_}/thumb.webp",
    }
    data.update(kw)
    return CuratedArtwork.model_validate(data)


def _d1() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
        conn.executescript(path.read_text(encoding="utf-8"))
    return conn


def _row_to_artwork(conn: sqlite3.Connection, artwork_id: str) -> CuratedArtwork:
    conn.row_factory = sqlite3.Row
    row = dict(conn.execute("SELECT * FROM artworks WHERE id = ?", (artwork_id,)).fetchone())
    conn.row_factory = None
    data = {k: v for k, v in row.items() if k not in ("rand_key", "created_at", "media_type", "palette")}
    data["categories"] = json.loads(data.pop("categories_json"))
    data["tags"] = json.loads(data.pop("tags_json"))
    loc = data.pop("depicted_location_json")
    data["depicted_location"] = json.loads(loc) if loc is not None else None
    return CuratedArtwork.model_validate(data)


def test_rendered_sql_round_trips_through_migration_schema() -> None:
    art = _art("nga-1", depicted_location={"en": "Seoul, South Korea", "ko": "대한민국 서울"})
    plain = _art("nga-2")
    conn = _d1()
    conn.executescript(render_artwork_sql(art, 42, "2026-12-07T00:00:00Z"))
    conn.executescript(render_artwork_sql(plain, 43, "2026-12-07T00:00:00Z"))

    assert _row_to_artwork(conn, "nga-1") == art
    assert _row_to_artwork(conn, "nga-2") == plain
    assert conn.execute("SELECT depicted_location_json FROM artworks WHERE id='nga-2'").fetchone()[0] is None
    assert conn.execute("SELECT rand_key, created_at FROM artworks WHERE id='nga-1'").fetchone() == (
        42,
        "2026-12-07T00:00:00Z",
    )
    assert conn.execute("SELECT media_type FROM artworks WHERE id='nga-1'").fetchone()[0] == "painting"

    photo = _art("wp-1", inst="wp_photos", medium="Digital Photography", categories=["photography", "landscapes"])
    conn.executescript(render_artwork_sql(photo, 44, "2026-12-07T00:00:00Z"))
    assert conn.execute("SELECT media_type FROM artworks WHERE id='wp-1'").fetchone()[0] == "photo"
    conn.executescript(render_meta_sql(1))
    media_counts = json.loads(
        conn.execute("SELECT value_json FROM catalog_meta WHERE key='counts_by_media'").fetchone()[0]
    )
    assert media_counts == {"painting": 2, "photo": 1}
    cats = conn.execute(
        "SELECT category_slug, rand_key FROM artwork_categories WHERE artwork_id='nga-1' ORDER BY 1"
    ).fetchall()
    assert cats == [("landscapes", 42), ("seascapes", 42)]


def test_rendered_sql_shape() -> None:
    sql = render_artwork_sql(_art("nga-1"), 7, "2026-12-07T00:00:00Z")
    upper = sql.upper()
    assert "BEGIN" not in upper and "COMMIT" not in upper
    assert "DELETE FROM artwork_categories WHERE artwork_id = 'nga-1';" in sql
    assert sql == render_artwork_sql(_art("nga-1"), 7, "2026-12-07T00:00:00Z")
    assert "NULL" in sql  # absent depicted_location


def test_reapply_after_category_change_leaves_no_orphans() -> None:
    conn = _d1()
    conn.executescript(render_artwork_sql(_art("nga-1"), 5, "2026-12-01T00:00:00Z"))
    changed = _art("nga-1", categories=["portraits"], title="Renamed")
    conn.executescript(render_artwork_sql(changed, 5, "2026-12-07T00:00:00Z"))
    assert conn.execute("SELECT category_slug FROM artwork_categories").fetchall() == [("portraits",)]
    assert conn.execute("SELECT title, created_at FROM artworks").fetchall() == [
        ("Renamed", "2026-12-01T00:00:00Z")  # created_at keeps the first-seen value
    ]


def test_quotes_and_korean_survive() -> None:
    nasty = _art(
        "nga-1",
        title="L'Allée d'Eau; -- \"quoted\" ''double''",
        artist="O'Keeffe",
        depicted_location={"en": "Jeju's Coast", "ko": "제주도 '해안'"},
        tags=["it's", "바다"],
    )
    conn = _d1()
    conn.executescript(render_artwork_sql(nasty, 9, "2026-12-07T00:00:00Z"))
    assert _row_to_artwork(conn, "nga-1") == nasty


def test_meta_refresh_counts_match_tables() -> None:
    conn = _d1()
    conn.executescript(render_artwork_sql(_art("nga-1"), 1, "t"))
    conn.executescript(render_artwork_sql(_art("nga-2", categories=["portraits"]), 2, "t"))
    conn.executescript(render_artwork_sql(_art("met-1", inst="met", source_institution="Met"), 3, "t"))
    conn.executescript(render_meta_sql(7))
    meta = {k: json.loads(v) for k, v in conn.execute("SELECT key, value_json FROM catalog_meta")}
    assert meta["version"] == 7
    assert meta["total_count"] == 3
    assert meta["counts_by_category"] == {"landscapes": 2, "seascapes": 2, "portraits": 1}
    assert meta["counts_by_institution"] == {"met": 1, "nga": 2}
    assert isinstance(meta["generated_at"], str) and meta["generated_at"].endswith("Z")

    # Recomputed (not accumulated) on every run, including an empty catalog.
    empty = _d1()
    empty.executescript(META_REFRESH_SQL)
    meta = {k: json.loads(v) for k, v in empty.execute("SELECT key, value_json FROM catalog_meta")}
    assert meta["total_count"] == 0
    assert meta["counts_by_category"] == {} and meta["counts_by_institution"] == {}


# -- sync_d1 ---------------------------------------------------------------------------


class FakeWrangler:
    """Runner that applies each --file to an in-memory D1 stand-in, optionally failing a chunk."""

    def __init__(self, fail_on: set[str] | None = None) -> None:
        self.conn = _d1()
        self.fail_on = fail_on or set()
        self.calls: list[tuple[list[str], Path]] = []

    def __call__(self, cmd, cwd=None, **kwargs):
        self.calls.append((list(cmd), Path(cwd)))
        file_path = Path(cmd[cmd.index("--file") + 1])
        if file_path.name in self.fail_on:
            return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="D1 import failed")
        self.conn.executescript(file_path.read_text(encoding="utf-8"))
        return subprocess.CompletedProcess(cmd, 0, stdout="ok", stderr="")

    def files(self) -> list[str]:
        return [Path(c[c.index("--file") + 1]).name for c, _ in self.calls]


@pytest.fixture()
def state(tmp_path: Path) -> StateDB:
    db = StateDB(tmp_path / "state.sqlite")
    for i in range(5):
        db.import_uploaded(_art(f"nga-{i}"))
    db.import_uploaded(_art("met-0", inst="met", source_institution="Met"))
    yield db
    db.close()


def test_sync_failure_on_chunk_two_is_resumable(state: StateDB, tmp_path: Path) -> None:
    out = tmp_path / "d1-sql"
    runner = FakeWrangler(fail_on={"chunk-00002.sql"})
    with pytest.raises(D1SyncError):
        sync_d1(state, out, mode="remote", chunk_size=2, version=3, runner=runner, wrangler_cwd=tmp_path)

    ids = ["met-0", "nga-0", "nga-1", "nga-2", "nga-3", "nga-4"]
    assert [state.get(i).d1_synced for i in ids] == [1, 1, 0, 0, 0, 0]
    assert state.get("met-0").status == "d1_synced"
    assert runner.files() == ["chunk-00001.sql", "chunk-00002.sql", "meta.sql"]
    cmd, cwd = runner.calls[0]
    assert cmd[:5] == ["wrangler", "d1", "execute", "art-commons-tv-catalog", "--remote"]
    assert cmd[-1] == "--yes" and Path(cmd[cmd.index("--file") + 1]).is_absolute()
    assert cwd == tmp_path
    # Meta refresh ran after the partial run, so counts reflect what was applied.
    meta = dict(runner.conn.execute("SELECT key, value_json FROM catalog_meta"))
    assert json.loads(meta["total_count"]) == 2

    # Resume: chunk 1's ids are never sent again.
    runner.fail_on.clear()
    runner.calls.clear()
    result = sync_d1(state, out, mode="remote", chunk_size=2, version=3, runner=runner, wrangler_cwd=tmp_path)
    assert result.synced == 4
    assert runner.files() == ["chunk-00001.sql", "chunk-00002.sql", "meta.sql"]
    sent = "".join((out / f).read_text() for f in ("chunk-00001.sql", "chunk-00002.sql"))
    assert "'met-0'" not in sent and "'nga-0'" not in sent
    assert sorted(out.glob("chunk-*.sql")) == [out / "chunk-00001.sql", out / "chunk-00002.sql"]
    assert all(state.get(i).d1_synced == 1 for i in ids)
    meta = dict(runner.conn.execute("SELECT key, value_json FROM catalog_meta"))
    assert json.loads(meta["total_count"]) == 6
    assert json.loads(meta["version"]) == 3
    stored = runner.conn.execute("SELECT id, rand_key FROM artworks ORDER BY id").fetchall()
    assert stored == [(i, state.get(i).rand_key) for i in ids]
    assert all(rk == base_rand_key(i) for i, rk in stored)

    # Nothing pending: only the meta refresh runs.
    runner.calls.clear()
    result = sync_d1(state, out, mode="remote", chunk_size=2, version=4, runner=runner, wrangler_cwd=tmp_path)
    assert result.synced == 0
    assert runner.files() == ["meta.sql"]
    assert list(out.glob("chunk-*.sql")) == []


def test_emit_only_is_deterministic_and_marks_nothing(state: StateDB, tmp_path: Path) -> None:
    out = tmp_path / "d1-sql"

    def boom(*a, **k):  # pragma: no cover - must not be called
        raise AssertionError("emit-only must not run wrangler")

    first = sync_d1(state, out, mode="emit-only", chunk_size=4, version=1, runner=boom)
    snapshot = {p.name: p.read_bytes() for p in out.iterdir()}
    assert sorted(snapshot) == ["chunk-00001.sql", "chunk-00002.sql", "meta.sql"]
    assert first.synced == 0 and len(first.chunks) == 2
    assert all(state.get(f"nga-{i}").d1_synced == 0 for i in range(5))

    sync_d1(state, out, mode="emit-only", chunk_size=4, version=1, runner=boom)
    assert {p.name: p.read_bytes() for p in out.iterdir()} == snapshot

    for name, data in snapshot.items():
        text = data.decode("utf-8")
        assert "BEGIN" not in text.upper() and "COMMIT" not in text.upper(), name
    # Every emitted chunk applies cleanly to the real schema.
    conn = _d1()
    for name in ("chunk-00001.sql", "chunk-00002.sql", "meta.sql"):
        conn.executescript(snapshot[name].decode("utf-8"))
    assert conn.execute("SELECT COUNT(*) FROM artworks").fetchone()[0] == 6


def test_local_and_remote_targets_are_independent(state: StateDB, tmp_path: Path) -> None:
    local = FakeWrangler()
    sync_d1(state, tmp_path / "sql", mode="local", version=1, runner=local, wrangler_cwd=tmp_path)
    assert "--local" in local.calls[0][0]
    assert all(state.get(f"nga-{i}").d1_local_synced == 1 for i in range(5))
    assert all(state.get(f"nga-{i}").d1_synced == 0 for i in range(5))

    remote = FakeWrangler()
    result = sync_d1(state, tmp_path / "sql", mode="remote", version=1, runner=remote, wrangler_cwd=tmp_path)
    assert result.synced == 6
    assert remote.conn.execute("SELECT COUNT(*) FROM artworks").fetchone()[0] == 6

    # --full re-renders everything (e.g. after wiping the local D1).
    local2 = FakeWrangler()
    result = sync_d1(state, tmp_path / "sql", mode="local", version=1, runner=local2, wrangler_cwd=tmp_path, full=True)
    assert result.synced == 6


def test_only_uploaded_rows_are_synced(tmp_path: Path) -> None:
    with StateDB(tmp_path / "s.sqlite") as db:
        from commons_pipeline.models import RawWork

        db.upsert_discovered(
            RawWork(id="nga-9", title="x", institution_slug="nga", license="CC0 1.0")
        )
        db.mark_transcoded("nga-9", _art("nga-9"), "a" * 64, "b" * 64)  # built, not uploaded
        runner = FakeWrangler()
        result = sync_d1(db, tmp_path / "sql", mode="local", version=1, runner=runner, wrangler_cwd=tmp_path)
        assert result.synced == 0
        assert runner.conn.execute("SELECT COUNT(*) FROM artworks").fetchone()[0] == 0


def test_sync_d1_cli_emit_only(state: StateDB, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out = tmp_path / "cli-sql"
    rc = cli_main(
        [
            "sync-d1",
            "--state-db",
            str(state.path),
            "--out-dir",
            str(out),
            "--mode",
            "emit-only",
            "--version",
            "2",
        ]
    )
    assert rc == 0
    assert (out / "chunk-00001.sql").is_file() and (out / "meta.sql").is_file()
    assert "'2'" in (out / "meta.sql").read_text()


def test_include_unuploaded_for_local_smoke_only(tmp_path: Path) -> None:
    from commons_pipeline.models import RawWork

    with StateDB(tmp_path / "s.sqlite") as db:
        db.upsert_discovered(RawWork(id="nga-9", title="x", institution_slug="nga", license="CC0 1.0"))
        db.mark_transcoded("nga-9", _art("nga-9"), "a" * 64, "b" * 64)
        db.import_uploaded(_art("nga-1"))

        runner = FakeWrangler()
        result = sync_d1(db, tmp_path / "sql", mode="local", version=1, runner=runner, wrangler_cwd=tmp_path)
        assert (result.synced, result.skipped_unuploaded) == (1, 1)

        # Bulk-built works are held back until llm-tag has categorised them...
        result = sync_d1(
            db, tmp_path / "sql", mode="local", version=1, runner=runner, wrangler_cwd=tmp_path, include_unuploaded=True
        )
        assert (result.synced, result.skipped_unuploaded) == (0, 0)
        db.apply_llm_tags("nga-9", "test-model", ["landscapes"], True, "")
        result = sync_d1(
            db, tmp_path / "sql", mode="local", version=1, runner=runner, wrangler_cwd=tmp_path, include_unuploaded=True
        )
        assert (result.synced, result.skipped_unuploaded) == (1, 0)
        assert runner.conn.execute("SELECT id FROM artworks ORDER BY id").fetchall() == [("nga-1",), ("nga-9",)]
        assert db.get("nga-9").d1_local_synced == 1 and db.get("nga-9").d1_synced == 0

        with pytest.raises(ValueError, match="remote"):
            sync_d1(db, tmp_path / "sql", mode="remote", version=1, runner=runner, include_unuploaded=True)
        # Remote still requires the R2 upload.
        remote = FakeWrangler()
        result = sync_d1(db, tmp_path / "sql", mode="remote", version=1, runner=remote, wrangler_cwd=tmp_path)
        assert remote.conn.execute("SELECT id FROM artworks").fetchall() == [("nga-1",)]
