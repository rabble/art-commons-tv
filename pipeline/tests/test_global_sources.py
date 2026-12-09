"""Unit tests for expanded permissive licensing, global categories, Wikimedia GLAM & SMK connectors."""

from __future__ import annotations

import pytest

from commons_pipeline.curate import classify_categories, curate_work, is_wall_worthy, normalize_license
from commons_pipeline.models import CATEGORY_SLUGS, INSTITUTION_SLUGS, RawWork
from commons_pipeline.sources.bulk import BULK_HARVESTERS
from commons_pipeline.sources.smk import _item_to_raw_work
from commons_pipeline.sources.wikimedia import (
    WIKIMEDIA_COLLECTIONS,
    _build_raw_work_from_page,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("CC0", "CC0 1.0"),
        ("CC0 1.0 Universal", "CC0 1.0"),
        ("Public domain", "Public Domain"),
        ("PD-Art", "Public Domain"),
        ("CC BY 4.0", "CC-BY 4.0"),
        ("cc-by-4.0", "CC-BY 4.0"),
        ("CC BY 3.0", "CC-BY 3.0"),
        ("CC BY-SA 4.0", "CC-BY-SA 4.0"),
        ("CC-BY-SA 3.0", "CC-BY-SA 3.0"),
        ("KOGL Type 1", "KOGL Type 1"),
        ("KOGL Type 2", "KOGL Type 2"),
        ("CC BY-NC 4.0", "CC-BY-NC 4.0"),
        ("CC BY-NC-SA 4.0", "CC-BY-NC-SA 4.0"),
        ("Open Non-Commercial", "Open Non-Commercial"),
        ("CC BY-ND 4.0", None),
        ("CC BY-NC-ND 4.0", None),
        ("In Copyright", None),
        ("All Rights Reserved", None),
        ("Fair use", None),
        ("", None),
    ],
)
def test_normalize_license(raw: str, expected: str | None) -> None:
    assert normalize_license(raw) == expected


def test_curate_work_preserves_cc_by_and_global_categories() -> None:
    work = RawWork(
        id="nm-delhi-wc-abc123",
        title="Radha and Krishna in the Rain",
        artist="Mughal Master",
        year="1760",
        medium="Opaque watercolor and gold on paper (miniature folio)",
        object_type="Painting",
        culture="Indian & South Asian",
        institution_slug="nm_delhi",
        license="CC BY 4.0",
        attribution_text="Mughal Master, Radha and Krishna in the Rain, 1760. National Museum, New Delhi, CC-BY 4.0.",
        source_url="https://commons.wikimedia.org/wiki/File:Radha_Krishna.jpg",
        image_url="https://upload.wikimedia.org/wikipedia/commons/Radha_Krishna.jpg",
        width=2048,
        height=1500,
    )
    assert is_wall_worthy(work)
    curated = curate_work(work)
    assert curated is not None
    assert curated.license == "CC-BY 4.0"
    assert "south_asian" in curated.categories
    assert curated.source_url == "https://commons.wikimedia.org/wiki/File:Radha_Krishna.jpg"


def test_global_category_rules() -> None:
    persian = RawWork(
        id="mia-doha-wc-1",
        title="Scene from the Shahnameh",
        institution_slug="mia_doha",
        culture="Persian",
        license="Public Domain",
        source_url="https://commons.wikimedia.org/wiki/File:Shahnameh.jpg",
        image_url="https://upload.wikimedia.org/wikipedia/commons/Shahnameh.jpg",
        width=2000,
        height=1600,
    )
    assert "islamic_persian" in classify_categories(persian)

    mexican = RawWork(
        id="munal-wc-1",
        title="El Valle de México",
        artist="José María Velasco",
        institution_slug="munal_mexico",
        license="Public Domain",
        source_url="https://commons.wikimedia.org/wiki/File:Velasco.jpg",
        image_url="https://upload.wikimedia.org/wikipedia/commons/Velasco.jpg",
        width=2400,
        height=1600,
    )
    cats = classify_categories(mexican)
    assert "latin_american" in cats

    african = RawWork(
        id="african-wc-1",
        title="Ethiopian Triptych Icon",
        institution_slug="african_commons",
        culture="Ethiopian",
        license="CC-BY 4.0",
        source_url="https://commons.wikimedia.org/wiki/File:Icon.jpg",
        image_url="https://upload.wikimedia.org/wikipedia/commons/Icon.jpg",
        width=2000,
        height=1600,
    )
    assert "african_oceanic" in classify_categories(african)


def test_wikimedia_page_builder_prefers_official_url_and_uses_2048_thumb_for_tiff() -> None:
    spec = WIKIMEDIA_COLLECTIONS["npm_taipei"]
    page = {
        "title": "File:Early_Spring_Guo_Xi.tif",
        "imageinfo": [
            {
                "width": 6000,
                "height": 8400,
                "mime": "image/tiff",
                "url": "https://upload.wikimedia.org/wikipedia/commons/a/ab/Early_Spring_Guo_Xi.tif",
                "thumburl": "https://upload.wikimedia.org/wikipedia/commons/thumb/a/ab/Early_Spring_Guo_Xi.tif/2048px-Early_Spring_Guo_Xi.tif.jpg",
                "thumbwidth": 2048,
                "thumbheight": 2867,
                "descriptionurl": "https://commons.wikimedia.org/wiki/File:Early_Spring_Guo_Xi.tif",
                "extmetadata": {
                    "LicenseShortName": {"value": "CC BY 4.0"},
                    "Artist": {"value": "<span>Guo Xi</span>"},
                    "DateTimeOriginal": {"value": "1072"},
                    "ObjectName": {"value": "Early Spring"},
                },
            }
        ],
    }
    work = _build_raw_work_from_page(
        page,
        spec,
        wd_hints={"described_at": "https://digitalarchive.npm.gov.tw/Painting/Content?pid=123"},
    )
    assert work is not None
    assert work.license == "CC-BY 4.0"
    assert work.source_url == "https://digitalarchive.npm.gov.tw/Painting/Content?pid=123"
    assert work.image_url.endswith("2048px-Early_Spring_Guo_Xi.tif.jpg")
    assert work.width == 2048
    assert work.artist == "Guo Xi"
    assert work.year == "1072"


def test_wikimedia_page_builder_rejects_nd_license() -> None:
    spec = WIKIMEDIA_COLLECTIONS["nmk_korea"]
    page = {
        "title": "File:Restricted_Painting.jpg",
        "imageinfo": [
            {
                "width": 2400,
                "height": 1800,
                "mime": "image/jpeg",
                "url": "https://upload.wikimedia.org/wikipedia/commons/a/ab/Restricted_Painting.jpg",
                "descriptionurl": "https://commons.wikimedia.org/wiki/File:Restricted_Painting.jpg",
                "extmetadata": {"LicenseShortName": {"value": "CC BY-ND 4.0"}},
            }
        ],
    }
    assert _build_raw_work_from_page(page, spec) is None


def test_vam_record_to_raw_work() -> None:
    from commons_pipeline.sources.vam import _record_to_raw_work

    rec = {
        "systemNumber": "O12345",
        "_primaryTitle": "Landscape in Kashmir",
        "_primaryMaker": {"name": "Indian Master"},
        "_primaryDate": "ca. 1780",
        "_primaryPlace": "India",
        "objectType": "Painting",
        "_images": {
            "imageResolution": "high",
            "_iiif_image_base_url": "https://framemark.vam.ac.uk/collections/2009CC1809/",
        },
    }
    work = _record_to_raw_work(rec, width=2500, height=1500)
    assert work is not None
    assert work.id == "vam-o12345"
    assert work.institution_slug == "vam_london"
    assert work.license == "Open Non-Commercial"
    assert work.source_url == "https://collections.vam.ac.uk/item/O12345/"
    assert work.image_url == "https://framemark.vam.ac.uk/collections/2009CC1809/full/full/0/default.jpg"


def test_smk_item_to_raw_work() -> None:
    item = {
        "object_number": "KMS8914",
        "public_domain": True,
        "titles": [
            {"title": "Skov med kroget træ", "language": "dansk"},
            {"title": "Wood with Crooked Tree", "language": "engelsk"},
        ],
        "artist": ["Mogens Ballin"],
        "production_date": [{"period": "1891-1892"}],
        "techniques": ["Tempera on millboard"],
        "object_names": [{"name": "painting"}],
        "image_width": 4800,
        "image_height": 3600,
        "image_iiif_id": "https://iip.smk.dk/iiif/jp2/kms8914.tif.jp2",
        "frontend_url": "https://open.smk.dk/artwork/image/KMS8914",
    }
    work = _item_to_raw_work(item)
    assert work is not None
    assert work.id == "smk-kms8914"
    assert work.title == "Wood with Crooked Tree"
    assert work.license == "CC0 1.0"
    assert work.source_url == "https://open.smk.dk/artwork/image/KMS8914"
    assert work.image_url == "https://iip.smk.dk/iiif/jp2/kms8914.tif.jp2/full/!3840,3840/0/default.jpg"


def test_aspect_bounds_reject_extreme_ribbons_and_bound_widescreen() -> None:
    from commons_pipeline.curate import classify_aspect

    assert classify_aspect(3840, 2160) == "widescreen"
    assert classify_aspect(3000, 1500) == "widescreen"
    # Wide panoramas >2.20 must NOT be auto-cropped as full-bleed widescreen.
    assert classify_aspect(2400, 1000) == "standard"

    ribbon = RawWork(
        id="palace-beijing-wc-ribbon",
        title="Ultra Wide Handscroll",
        institution_slug="palace_beijing",
        license="Public Domain",
        source_url="https://commons.wikimedia.org/wiki/File:Scroll.jpg",
        image_url="https://upload.wikimedia.org/wikipedia/commons/Scroll.jpg",
        width=19200,
        height=590,
    )
    assert not is_wall_worthy(ribbon)


def test_all_21_institutions_and_20_categories_registered() -> None:
    assert len(INSTITUTION_SLUGS) == 21
    assert len(CATEGORY_SLUGS) == 20
    assert set(BULK_HARVESTERS.keys()) == set(INSTITUTION_SLUGS)
