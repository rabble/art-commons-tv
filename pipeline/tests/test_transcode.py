import json
from pathlib import Path

from PIL import Image

from commons_pipeline.cli import main as cli_main
from commons_pipeline.models import CatalogFile, CuratedArtwork, DepictedLocation, RawWork
from commons_pipeline.transcode import generate_contact_sheet, transcode_artwork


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

    curated_path = tmp_path / "curated.json"
    assert cli_main(["curate", "--in", str(raw_path), "--out", str(curated_path)]) == 0
    curated_cat = CatalogFile.model_validate_json(curated_path.read_text(encoding="utf-8"))
    assert len(curated_cat.artworks) == 1
    assert curated_cat.artworks[0].id == "aic-27992"
    assert curated_cat.artworks[0].depicted_location is None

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
    built_cat = CatalogFile.model_validate_json(built_catalog_path.read_text(encoding="utf-8"))
    assert len(built_cat.artworks) == 1
    art = built_cat.artworks[0]
    assert art.width == 1920
    assert art.height == 1280
    assert art.aspect_class == "widescreen"
    assert art.image_url == "https://commons.b-cdn.net/art/aic-27992/display.webp"
    assert art.thumb_url == "https://commons.b-cdn.net/art/aic-27992/thumb.webp"
    assert (build_dir / "art" / "aic-27992" / "display.webp").exists()
    assert (build_dir / "art" / "aic-27992" / "thumb.webp").exists()

    sheet_path = tmp_path / "sheet.html"
    assert cli_main(["contact-sheet", "--catalog", str(built_catalog_path), "--out", str(sheet_path)]) == 0
    assert "A Sunday on La Grande Jatte" in sheet_path.read_text(encoding="utf-8")
