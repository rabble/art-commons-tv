"""Tests for the resumable, concurrent bulk build runner and the harvest/import-catalog commands."""

from __future__ import annotations

import io
import json
import sys
import types
from collections import Counter
from pathlib import Path

import httpx
import pytest
from PIL import Image

import commons_pipeline.bulk_build as bulk_build
from commons_pipeline.bulk_build import run_bulk_build, run_harvest
from commons_pipeline.cli import main as cli_main
from commons_pipeline.models import CatalogFile, CuratedArtwork, RawWork
from commons_pipeline.state import StateDB, base_rand_key

CDN = "https://cdn.example"


def _png(width: int, height: int, color: tuple[int, int, int] = (40, 90, 160)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (width, height), color).save(buf, format="PNG")
    return buf.getvalue()


BIG_PNG = _png(1700, 1000)
SMALL_PNG = _png(1000, 800)


def _raw(id_: str, inst: str = "nga", **kw) -> RawWork:
    data = {
        "id": id_,
        "title": f"River landscape {id_}",
        "medium": "Oil on canvas",
        "object_type": "Painting",
        "institution_slug": inst,
        "license": "CC0 1.0",
        "source_url": f"https://example.org/{id_}",
        "image_url": f"https://img-{inst}.example.org/{id_}.png",
        "width": 0,
        "height": 0,
    }
    data.update(kw)
    return RawWork.model_validate(data)


class FakeServer:
    """httpx.MockTransport handler serving PNGs by path with scripted failures."""

    def __init__(self, images: dict[str, bytes] | None = None, default: bytes = BIG_PNG) -> None:
        self.images = images or {}
        self.default = default
        self.requests: Counter[str] = Counter()
        self.script: dict[str, list[int]] = {}

    def __call__(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path.strip("/")
        key = path.rsplit(".", 1)[0]
        self.requests[key] += 1
        statuses = self.script.get(key)
        if statuses:
            status = statuses.pop(0)
            if status != 200:
                return httpx.Response(status, headers={"Retry-After": "1"}, content=b"slow down")
        if key.startswith("missing"):
            return httpx.Response(404, content=b"nope")
        return httpx.Response(200, content=self.images.get(key, self.default))

    def factory(self):
        return lambda: httpx.Client(transport=httpx.MockTransport(self))


@pytest.fixture()
def state(tmp_path: Path) -> StateDB:
    db = StateDB(tmp_path / "state.sqlite")
    yield db
    db.close()


def _build(state: StateDB, tmp_path: Path, server: FakeServer, **kw):
    kw.setdefault("workers", 2)
    kw.setdefault("retry_sleep", lambda _s: None)
    return run_bulk_build(state, tmp_path / "build", CDN, http_factory=server.factory(), **kw)


def test_builds_discovered_works_and_rewrites_urls(state: StateDB, tmp_path: Path) -> None:
    for i in range(3):
        state.upsert_discovered(_raw(f"nga-{i}"))
    server = FakeServer()
    stats = _build(state, tmp_path, server)

    assert stats.transcoded == 3 and stats.failed == 0 and stats.rejected == 0
    for i in range(3):
        row = state.get(f"nga-{i}")
        assert row.status == "transcoded"
        art = CuratedArtwork.model_validate_json(row.curated_json)
        assert art.image_url == f"{CDN}/art/nga-{i}/display.webp"
        assert art.thumb_url == f"{CDN}/art/nga-{i}/thumb.webp"
        assert (art.width, art.height, art.aspect_class) == (1700, 1000, "widescreen")
        assert len(row.display_sha256) == 64 and len(row.thumb_sha256) == 64
        assert row.rand_key == base_rand_key(f"nga-{i}")
        assert (tmp_path / "build" / "art" / f"nga-{i}" / "display.webp").is_file()
        assert (tmp_path / "build" / "art" / f"nga-{i}" / "thumb.webp").is_file()
    # prune_downloads defaults on: no source images left behind.
    leftovers = [p for p in (tmp_path / "build").rglob("*") if p.is_file() and p.suffix != ".webp"]
    assert leftovers == []


def test_rerun_after_interrupt_processes_only_remaining(
    state: StateDB, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ids = [f"nga-{i}" for i in range(5)]
    for id_ in ids:
        state.upsert_discovered(_raw(id_))
    server = FakeServer()

    real_transcode = bulk_build.transcode_artwork
    calls = {"n": 0}

    def flaky_transcode(src, out_dir, artwork_id):
        calls["n"] += 1
        if calls["n"] == 3:
            raise KeyboardInterrupt  # simulates Ctrl-C mid-build
        return real_transcode(src, out_dir, artwork_id)

    monkeypatch.setattr(bulk_build, "transcode_artwork", flaky_transcode)
    with pytest.raises(KeyboardInterrupt):
        _build(state, tmp_path, server, workers=1)

    done = [r.id for r in state.iter_by_status("transcoded")]
    remaining = [r.id for r in state.iter_by_status("discovered")]
    assert set(ids[:2]) <= set(done)
    assert "nga-2" in remaining
    assert sorted(done + remaining) == ids
    assert state.counts().get("failed") is None

    monkeypatch.setattr(bulk_build, "transcode_artwork", real_transcode)
    server.requests.clear()
    stats = _build(state, tmp_path, server, workers=1)
    assert stats.transcoded == len(remaining)
    assert set(server.requests) == set(remaining)
    assert all(n == 1 for n in server.requests.values())
    assert [r.id for r in state.iter_by_status("transcoded")] == ids

    # A third run has nothing left to do and makes no requests.
    server.requests.clear()
    stats = _build(state, tmp_path, server)
    assert stats.transcoded == 0 and not server.requests


@pytest.mark.parametrize("claimed", [(0, 0), (4000, 3000)])
def test_low_resolution_download_rejected_and_pruned(
    state: StateDB, tmp_path: Path, claimed: tuple[int, int]
) -> None:
    state.upsert_discovered(_raw("nga-small", width=claimed[0], height=claimed[1]))
    server = FakeServer(images={"nga-small": SMALL_PNG})
    stats = _build(state, tmp_path, server)

    assert stats.rejected == 1
    row = state.get("nga-small")
    assert row.status == "rejected"
    assert server.requests["nga-small"] == 1
    assert not (tmp_path / "build" / "art" / "nga-small").exists()
    files = [p for p in (tmp_path / "build").rglob("*") if p.is_file()]
    assert files == []


def test_without_pruning_download_cache_is_reused(state: StateDB, tmp_path: Path) -> None:
    state.upsert_discovered(_raw("nga-1"))
    server = FakeServer()
    _build(state, tmp_path, server, prune_downloads=False)
    cached = list((tmp_path / "build" / ".downloads").glob("*.img"))
    assert [p.name for p in cached] == ["nga-1.img"]
    state.reset_failed()
    state.conn.execute("UPDATE works SET status = 'discovered' WHERE id = 'nga-1'")
    state.conn.commit()
    server.requests.clear()
    _build(state, tmp_path, server, prune_downloads=False)
    assert not server.requests
    assert state.get("nga-1").status == "transcoded"


def test_metadata_precheck_rejects_without_download(state: StateDB, tmp_path: Path) -> None:
    state.upsert_discovered(_raw("nga-cc", license="All rights reserved"))
    state.upsert_discovered(_raw("nga-tiny", width=900, height=600))
    server = FakeServer()
    stats = _build(state, tmp_path, server)
    assert stats.rejected == 2
    assert not server.requests
    assert state.get("nga-cc").status == "rejected"


def test_429_then_200_succeeds_after_retry(state: StateDB, tmp_path: Path) -> None:
    state.upsert_discovered(_raw("nga-1"))
    server = FakeServer()
    server.script["nga-1"] = [429, 503, 200]
    sleeps: list[float] = []
    stats = _build(state, tmp_path, server, retry_sleep=sleeps.append)
    assert stats.transcoded == 1
    assert server.requests["nga-1"] == 3
    assert len(sleeps) == 2 and all(s > 0 for s in sleeps)


def test_persistent_errors_mark_failed(state: StateDB, tmp_path: Path) -> None:
    state.upsert_discovered(_raw("nga-1", image_url="https://img-nga.example.org/missing-1.png"))
    state.upsert_discovered(_raw("nga-2"))
    state.upsert_discovered(_raw("nga-3"))
    server = FakeServer(images={"nga-3": b"not an image at all"})
    server.script["nga-2"] = [500] * 10
    stats = _build(state, tmp_path, server, max_retries=2)
    assert stats.failed == 3
    assert server.requests["nga-2"] == 3
    assert all(state.get(f"nga-{i}").status == "failed" for i in (1, 2, 3))
    assert "404" in state.get("nga-1").error
    assert state.reset_failed() == 3


def test_max_per_source_caps_each_institution(state: StateDB, tmp_path: Path) -> None:
    for i in range(4):
        state.upsert_discovered(_raw(f"nga-{i}"))
    for i in range(3):
        state.upsert_discovered(_raw(f"met-{i}", inst="met"))
    server = FakeServer()
    stats = _build(state, tmp_path, server, max_per_source=2)
    assert stats.transcoded == 4
    assert state.built_counts() == {"nga": 2, "met": 2}
    assert len(list(state.iter_by_status("discovered"))) == 3

    # Quota counts works built in earlier runs too.
    stats = _build(state, tmp_path, server, max_per_source=3)
    assert stats.transcoded == 2
    assert state.built_counts() == {"nga": 3, "met": 3}


def test_target_caps_total(state: StateDB, tmp_path: Path) -> None:
    for i in range(4):
        state.upsert_discovered(_raw(f"nga-{i}"))
        state.upsert_discovered(_raw(f"met-{i}", inst="met"))
    stats = _build(state, tmp_path, FakeServer(), target=3)
    assert stats.transcoded == 3
    assert sum(state.built_counts().values()) == 3


def test_wikidata_lookups_are_cached_in_state(state: StateDB, tmp_path: Path) -> None:
    for i in range(3):
        state.upsert_discovered(_raw(f"nga-{i}", raw_location="Zzyzx Springs"))
    wikidata_calls: list[str] = []
    server = FakeServer()

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "www.wikidata.org":
            action = request.url.params["action"]
            wikidata_calls.append(action)
            if action == "wbsearchentities":
                return httpx.Response(200, json={"search": [{"id": "Q1"}]})
            return httpx.Response(
                200,
                json={"entities": {"Q1": {"labels": {"en": {"value": "Zzyzx, California"}, "ko": {"value": "지직스"}}}}},
            )
        return server(request)

    stats = run_bulk_build(
        state,
        tmp_path / "build",
        CDN,
        workers=1,
        wikidata=True,
        http_factory=lambda: httpx.Client(transport=httpx.MockTransport(handler)),
        retry_sleep=lambda _s: None,
    )
    assert stats.transcoded == 3
    assert wikidata_calls == ["wbsearchentities", "wbgetentities"]
    art = CuratedArtwork.model_validate_json(state.get("nga-2").curated_json)
    assert art.depicted_location is not None
    assert art.depicted_location.to_dict() == {"en": "Zzyzx, California", "ko": "지직스"}


# -- harvest -----------------------------------------------------------------------------


def _fake_harvesters(calls: list[tuple[str, int | None, Path]]):
    def make(inst: str, n: int):
        def harvest(client: httpx.Client, *, limit: int | None, cache_dir: Path):
            calls.append((inst, limit, cache_dir))
            for i in range(n if limit is None else min(n, limit)):
                yield _raw(f"{inst}-{i}", inst=inst)

        return harvest

    return {"nga": make("nga", 5), "met": make("met", 3)}


def test_run_harvest_inserts_discovered_and_is_idempotent(state: StateDB, tmp_path: Path) -> None:
    calls: list = []
    registry = _fake_harvesters(calls)
    stats = run_harvest(
        state,
        registry,
        ["all"],
        max_per_source=4,
        cache_dir=tmp_path / "cache",
        http_factory=lambda: httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(500))),
    )
    assert {k: (v.seen, v.upserted) for k, v in stats.items()} == {"nga": (4, 4), "met": (3, 3)}
    assert state.counts() == {"discovered": {"met": 3, "nga": 4}}
    assert {c[0] for c in calls} == {"nga", "met"}
    assert all(c[1] == 4 for c in calls)

    state.mark_rejected("nga-0", "x")
    stats = run_harvest(
        state,
        registry,
        ["nga"],
        max_per_source=None,
        cache_dir=tmp_path / "cache",
        http_factory=lambda: httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(500))),
    )
    assert {k: (v.seen, v.upserted) for k, v in stats.items()} == {"nga": (5, 4)}  # nga-0 already past discovered; nga-4 is new
    assert state.get("nga-0").status == "rejected"

    with pytest.raises(ValueError):
        run_harvest(state, registry, ["nope"], max_per_source=1, cache_dir=tmp_path, http_factory=httpx.Client)


def test_harvest_cli_uses_bulk_registry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls: list = []
    fake = types.ModuleType("commons_pipeline.sources.bulk")
    fake.BULK_HARVESTERS = _fake_harvesters(calls)
    monkeypatch.setitem(sys.modules, "commons_pipeline.sources.bulk", fake)
    db_path = tmp_path / "state.sqlite"
    rc = cli_main(
        [
            "harvest",
            "--sources",
            "met",
            "--max-per-source",
            "2",
            "--state-db",
            str(db_path),
            "--cache-dir",
            str(tmp_path / "cache"),
        ]
    )
    assert rc == 0
    with StateDB(db_path) as db:
        assert db.counts() == {"discovered": {"met": 2}}
    assert calls[0][1] == 2
    assert "met" in capsys.readouterr().out


def test_bulk_build_cli_smoke(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    db_path = tmp_path / "state.sqlite"
    with StateDB(db_path) as db:
        db.upsert_discovered(_raw("nga-1"))
    server = FakeServer()
    monkeypatch.setattr(bulk_build, "build_http_client", server.factory())
    rc = cli_main(
        [
            "bulk-build",
            "--state-db",
            str(db_path),
            "--build-dir",
            str(tmp_path / "build"),
            "--cdn-base-url",
            CDN,
            "--workers",
            "1",
        ]
    )
    assert rc == 0
    with StateDB(db_path) as db:
        assert db.get("nga-1").status == "transcoded"


# -- import-catalog ----------------------------------------------------------------------


def _catalog_payload() -> dict:
    art = {
        "id": "nga-46",
        "title": "Rocky Landscape",
        "artist": "Unknown",
        "year": "1880",
        "medium": "Oil on canvas",
        "source_institution": "National Gallery of Art",
        "institution_slug": "nga",
        "license": "CC0 1.0",
        "attribution_text": "Attribution.",
        "source_url": "https://www.nga.gov/collection/art-object-page.46.html",
        "categories": ["landscapes"],
        "tags": ["landscapes"],
        "aspect_class": "widescreen",
        "width": 1920,
        "height": 1080,
        "dominant_hex": "#336699",
        "mood": "cool",
        "depicted_location": None,
        "image_url": f"{CDN}/art/nga-46/display.webp",
        "thumb_url": f"{CDN}/art/nga-46/thumb.webp",
    }
    met = dict(art, id="met-1", institution_slug="met", source_institution="The Metropolitan Museum of Art")
    return CatalogFile(version=1, artworks=[art, met]).model_dump(mode="json")


def test_import_catalog_from_file(tmp_path: Path) -> None:
    catalog_path = tmp_path / "artworks-v1.json"
    catalog_path.write_text(json.dumps(_catalog_payload()), encoding="utf-8")
    db_path = tmp_path / "state.sqlite"
    assert cli_main(["import-catalog", "--catalog", str(catalog_path), "--state-db", str(db_path)]) == 0
    with StateDB(db_path) as db:
        row = db.get("nga-46")
        assert (row.status, row.r2_uploaded, row.d1_synced) == ("uploaded", 1, 0)
        assert row.rand_key == base_rand_key("nga-46")
        assert CuratedArtwork.model_validate_json(row.curated_json).title == "Rocky Landscape"
        assert [r.id for r in db.iter_pending_d1()] == ["met-1", "nga-46"]
    # Re-import is a no-op.
    assert cli_main(["import-catalog", "--catalog", str(catalog_path), "--state-db", str(db_path)]) == 0


def test_import_catalog_from_url(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import commons_pipeline.cli as cli

    payload = _catalog_payload()
    monkeypatch.setattr(
        cli,
        "build_http_client",
        lambda: httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json=payload))),
    )
    db_path = tmp_path / "state.sqlite"
    rc = cli_main(
        ["import-catalog", "--catalog", "https://cdn.example/catalog/artworks-v1.json", "--state-db", str(db_path)]
    )
    assert rc == 0
    with StateDB(db_path) as db:
        assert db.counts() == {"uploaded": {"met": 1, "nga": 1}}


def test_harvest_source_failure_keeps_progress_and_other_sources(state: StateDB, tmp_path: Path) -> None:
    def broken(client, *, limit, cache_dir):
        yield _raw("nga-0")
        yield _raw("nga-1")
        raise httpx.ConnectError("network down")

    def ok(client, *, limit, cache_dir):
        yield _raw("met-0", inst="met")

    stats = run_harvest(
        state,
        {"nga": broken, "met": ok},
        ["all"],
        max_per_source=None,
        cache_dir=tmp_path / "cache",
        http_factory=lambda: httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(500))),
    )
    assert stats["nga"].seen == 2 and "network down" in stats["nga"].error
    assert stats["met"].error is None
    assert state.counts() == {"discovered": {"met": 1, "nga": 2}}


def test_harvest_passes_known_ids_as_skip_ids(state: StateDB, tmp_path: Path) -> None:
    received: list = []

    def harvester(client, *, limit, cache_dir, skip_ids=None):
        received.append(skip_ids)
        for i in range(4):
            if skip_ids is not None and f"met-{i}" in skip_ids:
                continue
            yield _raw(f"met-{i}", inst="met")

    state.upsert_discovered(_raw("met-1", inst="met"))
    state.upsert_discovered(_raw("nga-1"))
    http = lambda: httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(500)))  # noqa: E731
    stats = run_harvest(state, {"met": harvester}, ["met"], max_per_source=None, cache_dir=tmp_path, http_factory=http)
    assert received[0] == {"met-1"}
    assert (stats["met"].seen, stats["met"].upserted) == (3, 3)

    stats = run_harvest(
        state, {"met": harvester}, ["met"], max_per_source=None, cache_dir=tmp_path, http_factory=http, skip_known=False
    )
    assert received[1] is None and stats["met"].seen == 4


def test_aic_iiif_downloads_send_aic_user_agent(state: StateDB, tmp_path: Path) -> None:
    # www.artic.edu/iiif answers a Cloudflare challenge (403) unless AIC-User-Agent is sent.
    state.upsert_discovered(
        _raw("aic-1", inst="aic", image_url="https://www.artic.edu/iiif/2/abc/full/1686,/0/default.jpg")
    )
    state.upsert_discovered(_raw("nga-2"))
    seen: dict[str, str | None] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen[request.url.host] = request.headers.get("AIC-User-Agent")
        if request.url.host == "www.artic.edu" and not request.headers.get("AIC-User-Agent"):
            return httpx.Response(403, content=b"Just a moment...")
        return httpx.Response(200, content=BIG_PNG)

    stats = run_bulk_build(
        state,
        tmp_path / "build",
        CDN,
        workers=1,
        retry_sleep=lambda _s: None,
        http_factory=lambda: httpx.Client(transport=httpx.MockTransport(handler)),
    )
    assert stats.transcoded == 2
    assert seen["www.artic.edu"]
    assert seen["img-nga.example.org"] is None


def test_wikidata_transient_errors_are_not_cached_as_no_match(state: StateDB, tmp_path: Path) -> None:
    state.upsert_discovered(_raw("nga-1", raw_location="Zzyzx Springs"))
    server = FakeServer()
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "www.wikidata.org":
            calls.append(request.url.params["action"])
            return httpx.Response(429, headers={"Retry-After": "1"})
        return server(request)

    run_bulk_build(
        state, tmp_path / "build", CDN, workers=1, wikidata=True,
        http_factory=lambda: httpx.Client(transport=httpx.MockTransport(handler)),
        retry_sleep=lambda _s: None,
    )
    assert calls  # Wikidata was attempted
    assert state.wikidata_get("zzyzx springs") is None  # a 429 is not a cached "no match"


def test_wikidata_genuine_no_match_is_cached(state: StateDB, tmp_path: Path) -> None:
    state.upsert_discovered(_raw("nga-1", raw_location="Zzyzx Springs"))
    server = FakeServer()

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "www.wikidata.org":
            return httpx.Response(200, json={"search": []})
        return server(request)

    run_bulk_build(
        state, tmp_path / "build", CDN, workers=1, wikidata=True,
        http_factory=lambda: httpx.Client(transport=httpx.MockTransport(handler)),
        retry_sleep=lambda _s: None,
    )
    assert state.wikidata_get("zzyzx springs") == {}
