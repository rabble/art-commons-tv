"""Tests for resumable R2 publishing, uploader backends, and the v1 catalog export."""

from __future__ import annotations

import hashlib
import json
import subprocess
import threading
from pathlib import Path

import pytest

from commons_pipeline.cli import main as cli_main
from commons_pipeline.models import CatalogFile, CatalogManifest, CuratedArtwork, RawWork
from commons_pipeline.publish_r2 import (
    ART_CACHE_CONTROL,
    S3Uploader,
    WranglerUploader,
    export_v1_catalog,
    publish_catalog_files,
    publish_pending,
)
from commons_pipeline.state import StateDB

CDN = "https://cdn.example"


def _art(id_: str, inst: str = "nga") -> CuratedArtwork:
    return CuratedArtwork.model_validate(
        {
            "id": id_,
            "title": f"Title {id_}",
            "artist": "Unknown",
            "year": "1880",
            "medium": "Oil on canvas",
            "source_institution": "Somewhere",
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
            "image_url": f"https://old.example/art/{id_}/display.webp",
            "thumb_url": f"https://old.example/art/{id_}/thumb.webp",
        }
    )


class FakeUploader:
    def __init__(self, fail_keys: set[str] | None = None, interrupt_on: str | None = None) -> None:
        self.fail_keys = fail_keys or set()
        self.interrupt_on = interrupt_on
        self.puts: list[tuple[str, str, str]] = []
        self._lock = threading.Lock()

    def put(self, key: str, path: Path, content_type: str, cache_control: str) -> None:
        if key == self.interrupt_on:
            raise KeyboardInterrupt
        if key in self.fail_keys:
            raise RuntimeError(f"upload failed: {key}")
        assert path.is_file()
        with self._lock:
            self.puts.append((key, content_type, cache_control))


def _seed_built(state: StateDB, build_dir: Path, ids: list[str], inst: str = "nga") -> None:
    for id_ in ids:
        state.upsert_discovered(RawWork(id=id_, title="x", institution_slug=inst))
        art_dir = build_dir / "art" / id_
        art_dir.mkdir(parents=True, exist_ok=True)
        (art_dir / "display.webp").write_bytes(b"display-" + id_.encode())
        (art_dir / "thumb.webp").write_bytes(b"thumb-" + id_.encode())
        state.mark_transcoded(id_, _art(id_, inst), "a" * 64, "b" * 64)


@pytest.fixture()
def state(tmp_path: Path) -> StateDB:
    db = StateDB(tmp_path / "state.sqlite")
    yield db
    db.close()


def test_failed_key_leaves_only_that_work_pending_and_prune_is_selective(state: StateDB, tmp_path: Path) -> None:
    build = tmp_path / "build"
    ids = ["nga-1", "nga-2", "nga-3"]
    _seed_built(state, build, ids)
    uploader = FakeUploader(fail_keys={"art/nga-2/thumb.webp"})

    result = publish_pending(state, build, uploader=uploader, workers=3, prune_uploaded=True)

    assert result.uploaded == 2 and result.failed == ["nga-2"]
    assert [state.get(i).r2_uploaded for i in ids] == [1, 0, 1]
    assert state.get("nga-1").status == "uploaded"
    assert state.get("nga-2").status == "transcoded"
    assert not (build / "art" / "nga-1").exists()
    assert not (build / "art" / "nga-3").exists()
    assert (build / "art" / "nga-2" / "display.webp").is_file()
    assert (build / "art" / "nga-2" / "thumb.webp").is_file()
    for key, ctype, cache in uploader.puts:
        assert ctype == "image/webp"
        assert cache == ART_CACHE_CONTROL == "public, max-age=31536000, immutable"
    assert {k for k, _, _ in uploader.puts} >= {
        "art/nga-1/display.webp",
        "art/nga-1/thumb.webp",
        "art/nga-3/display.webp",
        "art/nga-3/thumb.webp",
    }

    # Re-run uploads only the remaining work.
    retry = FakeUploader()
    result = publish_pending(state, build, uploader=retry, prune_uploaded=True)
    assert result.uploaded == 1
    assert sorted(k for k, _, _ in retry.puts) == ["art/nga-2/display.webp", "art/nga-2/thumb.webp"]
    assert all(state.get(i).r2_uploaded == 1 for i in ids)


def test_without_prune_files_are_kept(state: StateDB, tmp_path: Path) -> None:
    build = tmp_path / "build"
    _seed_built(state, build, ["nga-1"])
    publish_pending(state, build, uploader=FakeUploader())
    assert (build / "art" / "nga-1" / "display.webp").is_file()


def test_interrupt_mid_upload_keeps_completed_marks(state: StateDB, tmp_path: Path) -> None:
    build = tmp_path / "build"
    ids = [f"nga-{i}" for i in range(5)]
    _seed_built(state, build, ids)
    uploader = FakeUploader(interrupt_on="art/nga-3/display.webp")
    with pytest.raises(KeyboardInterrupt):
        publish_pending(state, build, uploader=uploader, workers=1, batch_size=200)
    marked = {i for i in ids if state.get(i).r2_uploaded}
    # Everything finished before the interrupt was committed despite the batch never filling.
    assert {"nga-0", "nga-1", "nga-2"} <= marked
    assert "nga-3" not in marked

    retry = FakeUploader()
    publish_pending(state, build, uploader=retry, workers=1)
    assert sorted({k.split("/")[1] for k, _, _ in retry.puts}) == sorted(set(ids) - marked)
    assert all(state.get(i).r2_uploaded for i in ids)


def test_missing_build_files_stay_pending(state: StateDB, tmp_path: Path) -> None:
    build = tmp_path / "build"
    _seed_built(state, build, ["nga-1"])
    (build / "art" / "nga-1" / "thumb.webp").unlink()
    uploader = FakeUploader()
    result = publish_pending(state, build, uploader=uploader)
    assert result.failed == ["nga-1"] and result.uploaded == 0
    assert state.get("nga-1").r2_uploaded == 0
    assert uploader.puts == []


def test_marks_in_batches(state: StateDB, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    build = tmp_path / "build"
    _seed_built(state, build, [f"nga-{i}" for i in range(5)])
    batches: list[int] = []
    real = state.mark_uploaded

    def spy(ids):
        ids = list(ids)
        batches.append(len(ids))
        real(ids)

    monkeypatch.setattr(state, "mark_uploaded", spy)
    publish_pending(state, build, uploader=FakeUploader(), workers=1, batch_size=2)
    assert batches == [2, 2, 1]


def test_s3_uploader_calls_upload_file() -> None:
    calls = []

    class FakeClient:
        def upload_file(self, filename, bucket, key, ExtraArgs=None):
            calls.append((filename, bucket, key, ExtraArgs))

    up = S3Uploader("art-commons-tv-media", client=FakeClient())
    up.put("art/x/display.webp", Path("/tmp/display.webp"), "image/webp", ART_CACHE_CONTROL)
    assert calls == [
        (
            "/tmp/display.webp",
            "art-commons-tv-media",
            "art/x/display.webp",
            {"ContentType": "image/webp", "CacheControl": ART_CACHE_CONTROL},
        )
    ]


def test_s3_uploader_from_env_requires_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in ("R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY"):
        monkeypatch.delenv(key, raising=False)
    with pytest.raises(RuntimeError, match="R2_ACCOUNT_ID"):
        S3Uploader.from_env("art-commons-tv-media")


def test_wrangler_uploader_builds_remote_put(tmp_path: Path) -> None:
    seen = []

    def runner(cmd, **kwargs):
        seen.append((cmd, kwargs))
        return subprocess.CompletedProcess(cmd, 0 if len(seen) == 1 else 1, stdout="", stderr="denied")

    up = WranglerUploader("art-commons-tv-media", runner=runner, cwd=tmp_path)
    up.put("art/x/display.webp", tmp_path / "d.webp", "image/webp", ART_CACHE_CONTROL)
    cmd, kwargs = seen[0]
    assert cmd[:5] == ["wrangler", "r2", "object", "put", "art-commons-tv-media/art/x/display.webp"]
    assert "--remote" in cmd
    assert cmd[cmd.index("--content-type") + 1] == "image/webp"
    assert cmd[cmd.index("--cache-control") + 1] == ART_CACHE_CONTROL
    assert kwargs["cwd"] == str(tmp_path)
    with pytest.raises(RuntimeError, match="denied"):
        up.put("art/y/display.webp", tmp_path / "d.webp", "image/webp", ART_CACHE_CONTROL)


# -- export-v1 -----------------------------------------------------------------------------


def _seed_uploaded(state: StateDB) -> None:
    for inst, n in (("nga", 5), ("met", 3), ("cma", 1)):
        for i in range(n):
            state.import_uploaded(_art(f"{inst}-{i}", inst))
    # Built but not uploaded: must never be exported.
    state.upsert_discovered(RawWork(id="aic-1", title="x", institution_slug="aic"))
    state.mark_transcoded("aic-1", _art("aic-1", "aic"), "a" * 64, "b" * 64)


def test_export_v1_balanced_round_robin_with_manifest(state: StateDB, tmp_path: Path) -> None:
    _seed_uploaded(state)
    catalog_path, manifest_path = export_v1_catalog(state, tmp_path / "out", size=6, cdn_base_url=CDN)

    assert catalog_path == tmp_path / "out" / "catalog" / "artworks-v1.json"
    raw = catalog_path.read_bytes()
    catalog = CatalogFile.model_validate_json(raw)
    by_inst: dict[str, int] = {}
    for art in catalog.artworks:
        by_inst[art.institution_slug] = by_inst.get(art.institution_slug, 0) + 1
        assert art.image_url == f"{CDN}/art/{art.id}/display.webp"
        assert art.thumb_url == f"{CDN}/art/{art.id}/thumb.webp"
    # Round-robin over cma, met, nga: cma-, met-, nga-, met-, nga-, met- (cma runs out first).
    assert by_inst == {"cma": 1, "met": 3, "nga": 2}
    assert "aic" not in by_inst

    manifest = CatalogManifest.model_validate_json(manifest_path.read_text(encoding="utf-8"))
    assert manifest.catalog_url == f"{CDN}/catalog/artworks-v1.json"
    assert manifest.artwork_count == 6
    assert manifest.sha256 == hashlib.sha256(raw).hexdigest()

    # Deterministic across runs (apart from generated_at).
    again, _ = export_v1_catalog(state, tmp_path / "out2", size=6, cdn_base_url=CDN)
    ids_a = [a["id"] for a in json.loads(raw)["artworks"]]
    ids_b = [a["id"] for a in json.loads(again.read_bytes())["artworks"]]
    assert ids_a == ids_b


def test_export_v1_cli_and_catalog_upload(state: StateDB, tmp_path: Path) -> None:
    _seed_uploaded(state)
    out = tmp_path / "out"
    rc = cli_main(
        ["export-v1", "--state-db", str(state.path), "--out-dir", str(out), "--size", "500", "--cdn-base-url", CDN]
    )
    assert rc == 0
    catalog = CatalogFile.model_validate_json((out / "catalog" / "artworks-v1.json").read_text())
    assert len(catalog.artworks) == 9

    uploader = FakeUploader()
    publish_catalog_files(out, uploader, version=1)
    assert [k for k, _, _ in uploader.puts] == ["catalog/artworks-v1.json", "catalog/manifest.json"]
    assert all(c == "public, max-age=300" for _, _, c in uploader.puts)
    assert all(t == "application/json; charset=utf-8" for _, t, _ in uploader.puts)


def test_publish_r2_cli_requires_explicit_backend_without_creds(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import commons_pipeline.cli as cli

    for key in ("R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(cli, "_load_dotenv", lambda *a, **k: None)
    with pytest.raises(SystemExit):
        cli_main(["publish-r2", "--state-db", str(tmp_path / "s.sqlite"), "--uploader", "s3"])


def test_wrangler_uploader_resolves_relative_paths(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seen = []
    monkeypatch.chdir(tmp_path)
    (tmp_path / "d.webp").write_bytes(b"x")
    up = WranglerUploader(
        "b", runner=lambda cmd, **kw: seen.append(cmd) or subprocess.CompletedProcess(cmd, 0), cwd=tmp_path / "cf"
    )
    up.put("art/x/display.webp", Path("d.webp"), "image/webp", ART_CACHE_CONTROL)
    file_arg = Path(seen[0][seen[0].index("--file") + 1])
    assert file_arg.is_absolute() and file_arg == (tmp_path / "d.webp").resolve()
