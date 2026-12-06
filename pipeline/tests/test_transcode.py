import io
import json
import logging
import re
from pathlib import Path
from typing import Any

import httpx
from PIL import Image

from commons_pipeline.cli import main as cli_main
from commons_pipeline.models import CatalogManifest, CuratedArtwork, DepictedLocation, RawWork
from commons_pipeline.transcode import generate_contact_sheet, transcode_artwork

SCHEMA_PATH = Path(__file__).resolve().parents[2] / "shared" / "catalog" / "schema.json"


def _assert_matches_schema_def(payload: Any, def_name: str) -> None:
    """Validate raw JSON payload directly against shared/catalog/schema.json $defs."""
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    defs = schema["$defs"]

    def validate(val: Any, node: dict[str, Any], path: str = "$") -> None:
        if "$ref" in node:
            ref_name = node["$ref"].split("/")[-1]
            validate(val, defs[ref_name], path)
            return
        if "oneOf" in node:
            errors = []
            matches = 0
            for branch in node["oneOf"]:
                try:
                    validate(val, branch, path)
                    matches += 1
                except AssertionError as exc:
                    errors.append(str(exc))
            assert matches == 1, f"{path}: expected 1 oneOf match, got {matches}: {errors}"
            return

        expected_type = node.get("type")
        if expected_type == "null":
            assert val is None, f"{path}: expected null, got {val!r}"
            return
        if expected_type == "object":
            assert isinstance(val, dict), f"{path}: expected object, got {type(val).__name__}"
            for req in node.get("required", []):
                assert req in val, f"{path}: missing required key {req!r}"
            props = node.get("properties", {})
            if node.get("additionalProperties") is False:
                extra = set(val.keys()) - set(props.keys())
                assert not extra, f"{path}: unexpected extra keys {extra}"
            for key, sub_val in val.items():
                if key in props:
                    validate(sub_val, props[key], f"{path}.{key}")
            return
        if expected_type == "array":
            assert isinstance(val, list), f"{path}: expected array, got {type(val).__name__}"
            if "minItems" in node:
                assert len(val) >= node["minItems"], f"{path}: too few items ({len(val)})"
            if node.get("uniqueItems"):
                assert len(val) == len(set(val)), f"{path}: duplicate items in {val!r}"
            if "items" in node:
                for idx, item in enumerate(val):
                    validate(item, node["items"], f"{path}[{idx}]")
            return
        if expected_type == "string":
            assert isinstance(val, str), f"{path}: expected string, got {val!r}"
            if "minLength" in node:
                assert len(val) >= node["minLength"], f"{path}: string shorter than {node['minLength']}"
            if "pattern" in node:
                assert re.search(node["pattern"], val), f"{path}: {val!r} failed pattern {node['pattern']}"
            if "enum" in node:
                assert val in node["enum"], f"{path}: {val!r} not in {node['enum']}"
            return
        if expected_type == "integer":
            assert isinstance(val, int) and not isinstance(val, bool), f"{path}: expected integer, got {val!r}"
            if "minimum" in node:
                assert val >= node["minimum"], f"{path}: {val} < {node['minimum']}"

    validate(payload, defs[def_name])


def test_transcode_creates_1920_and_480_webp_and_contact_sheet(tmp_path: Path):
    src_png = tmp_path / "source.png"
    Image.new("RGBA", (3000, 2000), (190, 120, 70, 255)).save(src_png)

    out_dir = tmp_path / "build"
    display_path, thumb_path = transcode_artwork(src_png, out_dir, "nps-yosemite-1")

    assert display_path.exists()
    assert thumb_path.exists()
    assert display_path.name == "display.webp"
    assert thumb_path.name == "thumb.webp"

    with Image.open(display_path) as d_img:
        assert d_img.format == "WEBP"
        assert d_img.mode == "RGB"
        assert max(d_img.size) == 1920
        assert d_img.size == (1920, 1280)

    with Image.open(thumb_path) as t_img:
        assert t_img.format == "WEBP"
        assert t_img.mode == "RGB"
        assert t_img.width == 480
        assert t_img.size == (480, 320)

    # Smaller source (1600x1000) is not upscaled for display.webp
    small_png = tmp_path / "small.png"
    Image.new("RGB", (1600, 1000), (80, 100, 140)).save(small_png)
    small_display, small_thumb = transcode_artwork(small_png, out_dir, "nga-small-1")
    with Image.open(small_display) as sd_img:
        assert sd_img.size == (1600, 1000)
    with Image.open(small_thumb) as st_img:
        assert st_img.width == 480

    artworks = [
        CuratedArtwork(
            id="nps-yosemite-1",
            title="Valley View Dawn",
            artist="Ansel Adams",
            year="1941",
            medium="Photograph",
            source_institution="U.S. National Park Service",
            institution_slug="nps",
            license="Public Domain",
            attribution_text="Ansel Adams / NPS, Public Domain.",
            source_url="https://npgallery.nps.gov/AssetDetail/yosemite-1",
            categories=["national_parks", "landscapes"],
            tags=["yosemite", "california", "valley"],
            aspect_class="widescreen",
            width=1920,
            height=1280,
            dominant_hex="#be7846",
            mood="warm",
            depicted_location=DepictedLocation(
                en="Yosemite Valley, California",
                ko="요세미티 밸리, 캘리포니아",
            ),
            image_url="https://commons.b-cdn.net/art/nps-yosemite-1/display.webp",
            thumb_url="https://commons.b-cdn.net/art/nps-yosemite-1/thumb.webp",
        ),
        CuratedArtwork(
            id="nga-small-1",
            title="Nocturne in Slate",
            artist="Unknown Master",
            year="1890",
            medium="Oil on canvas",
            source_institution="National Gallery of Art",
            institution_slug="nga",
            license="CC0 1.0",
            attribution_text="National Gallery of Art, CC0.",
            source_url="https://www.nga.gov/collection/art-object-page.1.html",
            categories=["night_nocturnes"],
            tags=["nocturne", "night"],
            aspect_class="widescreen",
            width=1600,
            height=1000,
            dominant_hex="#50648c",
            mood="cool",
            depicted_location=None,
            image_url="https://commons.b-cdn.net/art/nga-small-1/display.webp",
            thumb_url="https://commons.b-cdn.net/art/nga-small-1/thumb.webp",
        ),
    ]

    contact_html = tmp_path / "contact_sheet.html"
    written = generate_contact_sheet(artworks, contact_html)
    assert written == contact_html
    html_text = contact_html.read_text(encoding="utf-8")

    assert "National Parks" in html_text or "national_parks" in html_text
    assert "Night &amp; Nocturnes" in html_text or "night_nocturnes" in html_text
    assert "Yosemite Valley, California" in html_text
    assert "요세미티 밸리, 캘리포니아" in html_text
    assert "Valley View Dawn" in html_text
    assert "Nocturne in Slate" in html_text


def test_cli_curate_build_and_contact_sheet_offline(tmp_path: Path):
    raw_works = [
        RawWork(
            id="aic-27992",
            title="A Sunday on La Grande Jatte",
            artist="Georges Seurat",
            year="1884",
            medium="Oil on canvas",
            object_type="Painting",
            institution_slug="aic",
            license="CC0 1.0",
            source_url="https://www.artic.edu/artworks/27992",
            image_url="https://www.artic.edu/iiif/2/abc/full/1920,/0/default.jpg",
            width=3000,
            height=2000,
            raw_location="Gallery 204",
            subjects=["impressionism", "park", "seine"],
        ).model_dump(mode="json"),
        RawWork(
            id="met-50000",
            title="Lake Como at Twilight",
            artist="Jean-Baptiste-Camille Corot",
            year="1834",
            medium="Oil on canvas",
            object_type="Painting",
            institution_slug="met",
            license="CC0 1.0",
            source_url="https://www.metmuseum.org/art/collection/search/50000",
            image_url="https://images.metmuseum.org/CRDImages/ep/original/como.jpg",
            width=2400,
            height=1800,
            raw_location="Lake Como, Italy",
            subjects=["landscape", "lake"],
        ).model_dump(mode="json"),
        RawWork(
            id="cma-999",
            title="Ancient Gold Coin",
            artist="Unknown",
            year="100 BCE",
            medium="Gold",
            object_type="Coin",
            institution_slug="cma",
            license="CC0 1.0",
            source_url="https://clevelandart.org/art/999",
            image_url="https://openaccess-cdn.clevelandart.org/999/999_print.jpg",
            width=2400,
            height=2400,
        ).model_dump(mode="json"),
    ]
    raw_path = tmp_path / "raw.json"
    raw_path.write_text(json.dumps(raw_works), encoding="utf-8")

    # Pre-populate image cache so `build` runs 100% offline
    cache_dir = tmp_path / "cache"
    cache_dir.mkdir()
    Image.new("RGB", (2400, 1600), (110, 145, 180)).save(cache_dir / "aic-27992.img", format="PNG")
    Image.new("RGB", (2400, 1800), (90, 120, 150)).save(cache_dir / "met-50000.img", format="PNG")

    curated_path = tmp_path / "curated.json"
    assert cli_main(["curate", "--in", str(raw_path), "--out", str(curated_path)]) == 0
    curated_raw = json.loads(curated_path.read_text(encoding="utf-8"))
    _assert_matches_schema_def(curated_raw, "catalog")
    assert len(curated_raw["artworks"]) == 2
    assert curated_raw["artworks"][0]["id"] == "aic-27992"
    assert "depicted_location" in curated_raw["artworks"][0]
    assert curated_raw["artworks"][0]["depicted_location"] is None
    assert curated_raw["artworks"][1]["depicted_location"] == {"en": "Lake Como, Italy"}
    assert "ko" not in curated_raw["artworks"][1]["depicted_location"]

    build_dir = tmp_path / "build"
    assert (
        cli_main(
            [
                "build",
                "--in",
                str(raw_path),
                "--build-dir",
                str(build_dir),
                "--cache-dir",
                str(cache_dir),
                "--cdn-base-url",
                "https://commons.b-cdn.net",
            ]
        )
        == 0
    )
    built_catalog_path = build_dir / "catalog" / "artworks-v1.json"
    built_raw = json.loads(built_catalog_path.read_text(encoding="utf-8"))
    _assert_matches_schema_def(built_raw, "catalog")
    assert len(built_raw["artworks"]) == 2
    art = built_raw["artworks"][0]
    assert art["width"] == 1920
    assert art["height"] == 1280
    assert art["aspect_class"] == "widescreen"
    assert art["image_url"] == "https://commons.b-cdn.net/art/aic-27992/display.webp"
    assert art["thumb_url"] == "https://commons.b-cdn.net/art/aic-27992/thumb.webp"
    assert "depicted_location" in art and art["depicted_location"] is None
    assert built_raw["artworks"][1]["depicted_location"] == {"en": "Lake Como, Italy"}
    assert (build_dir / "art" / "aic-27992" / "display.webp").exists()
    assert (build_dir / "art" / "aic-27992" / "thumb.webp").exists()

    sheet_path = tmp_path / "sheet.html"
    assert cli_main(["contact-sheet", "--catalog", str(built_catalog_path), "--out", str(sheet_path)]) == 0
    assert "A Sunday on La Grande Jatte" in sheet_path.read_text(encoding="utf-8")

    manifest_with_sha = CatalogManifest(
        version=1,
        catalog_url="https://commons.b-cdn.net/catalog/artworks-v1.json",
        generated_at="2026-12-05T00:00:00Z",
        artwork_count=2,
        sha256="a" * 64,
    ).model_dump(mode="json")
    _assert_matches_schema_def(manifest_with_sha, "manifest")

    manifest_without_sha = CatalogManifest(
        version=1,
        catalog_url="https://commons.b-cdn.net/catalog/artworks-v1.json",
        generated_at="2026-12-05T00:00:00Z",
        artwork_count=2,
    ).model_dump(mode="json")
    assert "sha256" not in manifest_without_sha
    _assert_matches_schema_def(manifest_without_sha, "manifest")


def test_cli_build_isolates_failing_items_and_cleans_temp_files(
    tmp_path: Path, monkeypatch, caplog
):
    buf = io.BytesIO()
    Image.new("RGB", (2400, 1600), (100, 130, 160)).save(buf, format="PNG")
    valid_png = buf.getvalue()

    raw_works = [
        RawWork(
            id="met-fail-404",
            title="Missing Remote Work",
            artist="Unknown",
            year="1880",
            medium="Oil on canvas",
            object_type="Painting",
            institution_slug="met",
            license="CC0 1.0",
            source_url="https://www.metmuseum.org/art/collection/search/1",
            image_url="https://cdn.example.org/missing.jpg",
            width=2400,
            height=1600,
        ).model_dump(mode="json"),
        RawWork(
            id="met-corrupt-img",
            title="Corrupt Download Work",
            artist="Unknown",
            year="1881",
            medium="Oil on canvas",
            object_type="Painting",
            institution_slug="met",
            license="CC0 1.0",
            source_url="https://www.metmuseum.org/art/collection/search/2",
            image_url="https://cdn.example.org/corrupt.jpg",
            width=2400,
            height=1600,
        ).model_dump(mode="json"),
        RawWork(
            id="met-valid-ok",
            title="Valid Landscape",
            artist="Claude Monet",
            year="1882",
            medium="Oil on canvas",
            object_type="Painting",
            institution_slug="met",
            license="CC0 1.0",
            source_url="https://www.metmuseum.org/art/collection/search/3",
            image_url="https://cdn.example.org/valid.png",
            width=2400,
            height=1600,
            subjects=["landscape"],
        ).model_dump(mode="json"),
    ]
    raw_path = tmp_path / "raw_batch.json"
    raw_path.write_text(json.dumps(raw_works), encoding="utf-8")

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/missing.jpg"):
            return httpx.Response(404, text="Not Found")
        if request.url.path.endswith("/corrupt.jpg"):
            return httpx.Response(200, content=b"<html>not an image</html>")
        if request.url.path.endswith("/valid.png"):
            return httpx.Response(200, content=valid_png)
        return httpx.Response(500)

    monkeypatch.setattr(
        "commons_pipeline.cli.build_http_client",
        lambda: httpx.Client(transport=httpx.MockTransport(handler)),
    )

    build_dir = tmp_path / "build"
    cache_dir = tmp_path / "cache"
    with caplog.at_level(logging.WARNING, logger="commons_pipeline.cli"):
        rc = cli_main(
            [
                "build",
                "--in",
                str(raw_path),
                "--build-dir",
                str(build_dir),
                "--cache-dir",
                str(cache_dir),
                "--cdn-base-url",
                "https://commons.b-cdn.net",
            ]
        )

    assert rc == 0
    built = json.loads((build_dir / "catalog" / "artworks-v1.json").read_text(encoding="utf-8"))
    _assert_matches_schema_def(built, "catalog")
    assert [art["id"] for art in built["artworks"]] == ["met-valid-ok"]
    assert (build_dir / "art" / "met-valid-ok" / "display.webp").exists()
    assert not (cache_dir / "met-fail-404.img").exists()
    assert not (cache_dir / "met-corrupt-img.img").exists()
    assert list(cache_dir.glob("*.tmp")) == []
    assert "met-fail-404" in caplog.text
    assert "met-corrupt-img" in caplog.text
