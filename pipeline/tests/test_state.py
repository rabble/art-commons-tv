"""Tests for the resumable SQLite pipeline state DB."""

from __future__ import annotations

import threading
from pathlib import Path

import pytest

from commons_pipeline.models import CuratedArtwork, RawWork
from commons_pipeline.state import RAND_KEY_RING, StateDB, WorkRow, base_rand_key


def _raw(id_: str, inst: str = "nga", **kw) -> RawWork:
    data = {
        "id": id_,
        "title": f"Title {id_}",
        "institution_slug": inst,
        "license": "CC0 1.0",
        "source_url": f"https://example.org/{id_}",
        "image_url": f"https://img.example.org/{id_}.jpg",
        "width": 3000,
        "height": 2000,
    }
    data.update(kw)
    return RawWork.model_validate(data)


def _curated(id_: str, inst: str = "nga", **kw) -> CuratedArtwork:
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
        "categories": ["landscapes"],
        "tags": ["landscapes"],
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


@pytest.fixture()
def state(tmp_path: Path) -> StateDB:
    db = StateDB(tmp_path / "state.sqlite")
    yield db
    db.close()


def test_base_rand_key_is_deterministic_and_in_range() -> None:
    import hashlib

    expected = int.from_bytes(hashlib.sha256(b"nga-123").digest()[:4], "big") & 0x7FFFFFFF
    assert base_rand_key("nga-123") == expected
    assert base_rand_key("nga-123") == base_rand_key("nga-123")
    assert 0 <= base_rand_key("met-1") < RAND_KEY_RING


def test_assign_rand_key_persists_and_is_stable(state: StateDB) -> None:
    state.upsert_discovered(_raw("nga-1"))
    key = state.assign_rand_key("nga-1")
    assert key == base_rand_key("nga-1")
    assert state.assign_rand_key("nga-1") == key
    assert state.get("nga-1").rand_key == key


def test_assign_rand_key_linear_probes_on_collision(state: StateDB) -> None:
    state.upsert_discovered(_raw("nga-1"))
    state.upsert_discovered(_raw("nga-2"))
    # Force nga-1 to occupy nga-2's natural slot.
    target = base_rand_key("nga-2")
    state.conn.execute("UPDATE works SET rand_key = ? WHERE id = 'nga-1'", (target,))
    state.conn.commit()
    assert state.assign_rand_key("nga-2") == (target + 1) % RAND_KEY_RING


def test_assign_rand_key_wraps_ring(state: StateDB, monkeypatch: pytest.MonkeyPatch) -> None:
    import commons_pipeline.state as state_mod

    monkeypatch.setattr(state_mod, "base_rand_key", lambda _id: RAND_KEY_RING - 1)
    state.upsert_discovered(_raw("nga-1"))
    state.upsert_discovered(_raw("nga-2"))
    assert state.assign_rand_key("nga-1") == RAND_KEY_RING - 1
    assert state.assign_rand_key("nga-2") == 0


def test_upsert_discovered_does_not_regress_progress(state: StateDB) -> None:
    assert state.upsert_discovered(_raw("nga-1")) is True
    # Still discovered: refresh is allowed.
    assert state.upsert_discovered(_raw("nga-1", title="New title")) is True
    assert RawWork.model_validate_json(state.get("nga-1").raw_json).title == "New title"

    state.mark_transcoded("nga-1", _curated("nga-1"), "a" * 64, "b" * 64)
    assert state.upsert_discovered(_raw("nga-1", title="Other")) is False
    row = state.get("nga-1")
    assert row.status == "transcoded"
    assert RawWork.model_validate_json(row.raw_json).title == "New title"


def test_status_transitions_and_pending_queries(state: StateDB) -> None:
    for i in range(4):
        state.upsert_discovered(_raw(f"nga-{i}"))
    state.mark_rejected("nga-0", "too small")
    state.mark_failed("nga-1", "boom")
    state.mark_transcoded("nga-2", _curated("nga-2"), "a" * 64, "b" * 64)
    state.mark_transcoded("nga-3", _curated("nga-3"), "c" * 64, "d" * 64)

    assert [r.id for r in state.iter_pending_upload()] == ["nga-2", "nga-3"]
    state.mark_uploaded(["nga-2"])
    assert [r.id for r in state.iter_pending_upload()] == ["nga-3"]
    assert [r.id for r in state.iter_pending_d1()] == ["nga-2"]
    assert state.get("nga-2").status == "uploaded"
    assert state.get("nga-2").rand_key == base_rand_key("nga-2")

    state.mark_d1_synced(["nga-2"])
    assert list(state.iter_pending_d1()) == []
    assert state.get("nga-2").status == "d1_synced"
    assert state.get("nga-0").error == "too small"
    assert state.get("nga-1").error == "boom"

    counts = state.counts()
    assert counts == {
        "rejected": {"nga": 1},
        "failed": {"nga": 1},
        "transcoded": {"nga": 1},
        "d1_synced": {"nga": 1},
    }


def test_local_and_remote_d1_sync_tracked_separately(state: StateDB) -> None:
    state.import_uploaded(_curated("nga-1"))
    state.mark_d1_synced(["nga-1"], target="local")
    assert list(state.iter_pending_d1(target="local")) == []
    assert [r.id for r in state.iter_pending_d1()] == ["nga-1"]
    assert state.get("nga-1").status == "uploaded"
    state.mark_d1_synced(["nga-1"])
    assert state.get("nga-1").status == "d1_synced"


def test_iter_by_status_filters_and_pages(state: StateDB) -> None:
    for i in range(1200):
        state.upsert_discovered(_raw(f"nga-{i:05d}"))
    for i in range(5):
        state.upsert_discovered(_raw(f"met-{i}", inst="met"))
    rows = list(state.iter_by_status("discovered", institution="nga"))
    assert len(rows) == 1200
    assert all(isinstance(r, WorkRow) for r in rows)
    assert [r.id for r in rows] == sorted(r.id for r in rows)
    assert len(list(state.iter_by_status("discovered", limit=7))) == 7
    # Rows may be mutated while iterating without breaking the iterator.
    seen = 0
    for row in state.iter_by_status("discovered", institution="nga"):
        state.mark_rejected(row.id, "x")
        seen += 1
    assert seen == 1200


def test_import_uploaded_does_not_downgrade_synced(state: StateDB) -> None:
    art = _curated("nga-1")
    assert state.import_uploaded(art) is True
    row = state.get("nga-1")
    assert (row.status, row.r2_uploaded, row.rand_key) == ("uploaded", 1, base_rand_key("nga-1"))
    state.mark_d1_synced(["nga-1"])
    assert state.import_uploaded(art) is False
    assert state.get("nga-1").status == "d1_synced"
    # Changed metadata re-queues the row for D1.
    assert state.import_uploaded(art.model_copy(update={"title": "Renamed"})) is True
    row = state.get("nga-1")
    assert row.status == "uploaded" and row.d1_synced == 0


def test_wikidata_cache_roundtrip_and_threads(state: StateDB) -> None:
    assert state.wikidata_get("paris") is None
    state.wikidata_put("paris", {"en": "Paris", "ko": "파리"})
    state.wikidata_put("nowhere", None)
    assert state.wikidata_get("paris") == {"en": "Paris", "ko": "파리"}
    assert state.wikidata_get("nowhere") == {}

    errors: list[BaseException] = []

    def worker(n: int) -> None:
        try:
            for i in range(20):
                state.wikidata_put(f"k{n}-{i}", {"en": f"v{i}"})
                state.wikidata_get(f"k{n}-{i}")
        except BaseException as exc:  # pragma: no cover - surfaced below
            errors.append(exc)

    threads = [threading.Thread(target=worker, args=(n,)) for n in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []


def test_state_survives_reopen(tmp_path: Path) -> None:
    path = tmp_path / "s.sqlite"
    db = StateDB(path)
    db.upsert_discovered(_raw("nga-1"))
    db.close()
    db2 = StateDB(path)
    assert db2.get("nga-1").status == "discovered"
    db2.close()


def test_photo_recheck_is_institution_scoped_limited_and_resumable(state: StateDB) -> None:
    for id_, inst in [('nga-1', 'nga'), ('nps-1', 'nps'), ('nps-2', 'nps'), ('nps-3', 'nps')]:
        state.upsert_discovered(_raw(id_, inst))
        state.mark_transcoded(id_, _curated(id_, inst), 'd', 't')
    for id_ in ['nga-1', 'nps-1', 'nps-2']:
        state.apply_llm_tags(id_, 'old-policy', ['landscapes'], True, 'scenery')
    state.conn.execute("UPDATE llm_tags SET tagged_at='2026-01-01T00:00:00Z' WHERE id IN ('nga-1','nps-1')")
    state.conn.execute("UPDATE llm_tags SET tagged_at='2026-03-01T00:00:00Z' WHERE id='nps-2'")
    state.conn.commit()
    cutoff = '2026-02-01T00:00:00Z'
    assert [r.id for r in state.iter_for_tagging(('transcoded',), institution='nps')] == ['nps-3']
    assert [r.id for r in state.iter_for_tagging(('transcoded',), institution='nps', retag_before=cutoff, limit=1)] == ['nps-1']
    state.apply_llm_tags('nps-1', 'new-policy', ['landscapes'], True, 'scenery')
    assert [r.id for r in state.iter_for_tagging(('transcoded',), institution='nps', retag_before=cutoff)] == ['nps-3']
