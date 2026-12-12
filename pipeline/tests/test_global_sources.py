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
        ("http://creativecommons.org/publicdomain/zero/1.0/", "CC0 1.0"),
        ("http://creativecommons.org/publicdomain/mark/1.0/", "Public Domain"),
        ("http://creativecommons.org/licenses/by/4.0/", "CC-BY 4.0"),
        ("http://creativecommons.org/licenses/by-nc/4.0/", "CC-BY-NC 4.0"),
        ("http://creativecommons.org/licenses/by-nc-sa/3.0/", "CC-BY-NC-SA 3.0"),
        ("http://rightsstatements.org/vocab/NoC-OKLR/1.0/", "Public Domain"),
        ("http://rightsstatements.org/vocab/NoC-NC/1.0/", "Open Non-Commercial"),
        ("http://rightsstatements.org/vocab/InC/1.0/", None),
        ("http://rightsstatements.org/vocab/CNE/1.0/", None),
        ("http://creativecommons.org/licenses/by-nc-nd/4.0/", None),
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


def test_harvard_record_normalization_and_guards() -> None:
    from commons_pipeline.sources.harvard import normalize_harvard_record

    rec = {
        "id": 340445,
        "title": "Spring and Fall Farming Scenes",
        "dated": "early 18th century",
        "medium": "Ink and light color on paper",
        "classification": "Paintings",
        "culture": "Japanese",
        "division": "Asian and Mediterranean Art",
        "url": "https://www.harvardartmuseums.org/collections/object/340445",
        "copyright": None,
        "imagepermissionlevel": 0,
        "people": [{"name": "Hanabusa Nobukatsu"}],
        "images": [
            {
                "baseimageurl": "https://nrs.harvard.edu/urn-3:HUAM:758768",
                "iiifbaseuri": "https://ids.lib.harvard.edu/ids/iiif/12345",
                "width": 2550,
                "height": 1400,
            }
        ],
    }
    work = normalize_harvard_record(rec)
    assert work is not None
    assert work.id == "harvard-340445"
    assert work.institution_slug == "harvard_art"
    assert work.license == "Open Non-Commercial"
    assert work.image_url == "https://ids.lib.harvard.edu/ids/iiif/12345/full/full/0/default.jpg"
    assert work.width == 2550 and work.height == 1400

    # Restricted permission tier or third-party artwork copyright must be rejected.
    assert normalize_harvard_record({**rec, "imagepermissionlevel": 1}) is None
    assert normalize_harvard_record({**rec, "copyright": "© Artist Estate"}) is None


def test_smithsonian_row_normalization_and_cc0_guard() -> None:
    from commons_pipeline.sources.smithsonian import normalize_smithsonian_row

    row = {
        "id": "ld1-test-123",
        "title": "Mountain Mist over Lake",
        "content": {
            "descriptiveNonRepeating": {
                "unit_code": "FSA",
                "data_source": "Freer Gallery of Art and Arthur M. Sackler Gallery",
                "record_link": "https://asia.si.edu/object/F1909.244/",
                "online_media": {
                    "media": [
                        {
                            "usage": {"access": "CC0"},
                            "content": "https://ids.si.edu/ids/deliveryService?id=FS-123",
                            "thumbnail": "https://ids.si.edu/ids/deliveryService?id=FS-123&max=400",
                            "resources": [
                                {"label": "High-resolution TIFF", "width": 4000, "height": 2250, "url": "https://ids.si.edu/ids/download?id=FS-123.tif"},
                                {"label": "High-resolution JPEG", "width": 3840, "height": 2160, "url": "https://ids.si.edu/ids/download?id=FS-123.jpg"},
                            ],
                        }
                    ]
                },
            },
            "indexedStructured": {
                "object_type": ["Painting"],
                "culture": ["Japanese"],
                "date": ["18th century"],
                "name": ["Hokusai"],
                "topic": ["Landscapes"],
            },
            "freetext": {
                "physicalDescription": [{"label": "Medium", "content": "Ink and color on silk"}],
            },
        },
    }
    work = normalize_smithsonian_row(row)
    assert work is not None
    assert work.id == "si-ld1-test-123"
    assert work.institution_slug == "smithsonian"
    assert work.license == "CC0 1.0"
    assert work.image_url.endswith("FS-123.jpg")
    assert work.width == 3840 and work.height == 2160
    assert work.source_url == "https://asia.si.edu/object/F1909.244/"

    # Non-CC0 usage must be rejected.
    row["content"]["descriptiveNonRepeating"]["online_media"]["media"][0]["usage"] = {"access": "Usage conditions apply"}
    assert normalize_smithsonian_row(row) is None


def test_europeana_item_normalization_strips_key_and_enforces_rights() -> None:
    from commons_pipeline.sources.europeana import normalize_europeana_item

    item = {
        "id": "/916119/blm_item_4483",
        "title": ["Nordic Fjord Landscape"],
        "dcCreator": ["Anna Lind"],
        "year": ["1895"],
        "dataProvider": ["Blekinge Museum"],
        "country": ["Sweden"],
        "rights": ["http://creativecommons.org/licenses/by-nc/4.0/"],
        "guid": "https://www.europeana.eu/item/916119/blm_item_4483?utm_campaign=SECRETKEY",
        "edmIsShownAt": [],
        "edmPreview": ["https://api.europeana.eu/thumbnail/v2/url.json?uri=test"],
    }
    work = normalize_europeana_item(
        item,
        image_url="https://blm.kulturhotell.se/files/original/fjord.jpg",
        width=3200,
        height=1800,
    )
    assert work is not None
    assert work.institution_slug == "europeana"
    assert work.license == "CC-BY-NC 4.0"
    assert work.source_url == "https://www.europeana.eu/item/916119/blm_item_4483"
    assert "SECRETKEY" not in work.source_url
    assert "Blekinge Museum" in work.attribution_text

    # NoDerivatives and In Copyright must be rejected.
    assert normalize_europeana_item(
        {**item, "rights": ["http://creativecommons.org/licenses/by-nc-nd/4.0/"]},
        image_url="https://blm.kulturhotell.se/files/original/fjord.jpg",
        width=3200,
        height=1800,
    ) is None


def test_tepapa_record_normalization_and_rights_guard() -> None:
    from commons_pipeline.sources.tepapa import normalize_tepapa_record

    rec = {
        "id": 124579,
        "title": "Milford Sound at Dusk",
        "collectionLabel": "Art",
        "production": [
            {
                "contributor": {"title": "John Gully"},
                "verbatimCreatedDate": "1877",
                "spatial": {"title": "Fiordland (New Zealand)"},
            }
        ],
        "isMadeOf": [{"title": "watercolour"}, {"title": "paper"}],
        "hasRepresentation": [
            {
                "id": 473309,
                "type": "ImageObject",
                "width": 3840,
                "height": 2160,
                "contentUrl": "https://media.tepapa.govt.nz/collection/473309/full",
                "previewUrl": "https://media.tepapa.govt.nz/collection/473309/preview",
                "rights": {"title": "No Known Copyright Restrictions", "allowsDownload": True},
            }
        ],
    }
    work = normalize_tepapa_record(rec)
    assert work is not None
    assert work.id == "tepapa-124579"
    assert work.institution_slug == "tepapa_nz"
    assert work.license == "Public Domain"
    assert work.artist == "John Gully"
    assert work.source_url == "https://collections.tepapa.govt.nz/object/124579"

    # CC BY-NC-ND or allowsDownload=False must be rejected.
    bad_nd = {
        **rec,
        "hasRepresentation": [
            {**rec["hasRepresentation"][0], "rights": {"title": "CC BY-NC-ND 4.0", "allowsDownload": True}}
        ],
    }
    assert normalize_tepapa_record(bad_nd) is None
    bad_closed = {
        **rec,
        "hasRepresentation": [
            {**rec["hasRepresentation"][0], "rights": {"title": "No Known Copyright Restrictions", "allowsDownload": False}}
        ],
    }
    assert normalize_tepapa_record(bad_closed) is None


def test_nasa_connector_parses_assets_and_filters_diagrams() -> None:
    from commons_pipeline.sources.nasa import (
        _build_nasa_work,
        _extract_dimensions,
        _is_candidate_worthy,
        _pick_asset_urls,
    )

    assets = [
        "http://images-assets.nasa.gov/image/iss030e119777/iss030e119777~orig.jpg",
        "http://images-assets.nasa.gov/image/iss030e119777/iss030e119777~large.jpg",
        "http://images-assets.nasa.gov/image/iss030e119777/iss030e119777~medium.jpg",
        "http://images-assets.nasa.gov/image/iss030e119777/metadata.json",
    ]
    img_url, thumb_url, meta_url = _pick_asset_urls(assets)
    assert img_url == "https://images-assets.nasa.gov/image/iss030e119777/iss030e119777~orig.jpg"
    assert thumb_url == "https://images-assets.nasa.gov/image/iss030e119777/iss030e119777~medium.jpg"
    assert meta_url == "https://images-assets.nasa.gov/image/iss030e119777/metadata.json"

    w, h = _extract_dimensions({"File:ImageWidth": 4256, "File:ImageHeight": 2832})
    assert (w, h) == (4256, 2832)

    data = {
        "nasa_id": "iss030e119777",
        "title": "Aurora Borealis over Earth from ISS",
        "center": "JSC",
        "date_created": "2012-03-03T00:00:00Z",
        "media_type": "image",
        "description": "Night view of Earth showing green aurora from orbit.",
        "keywords": ["aurora", "ISS", "Earth"],
    }
    assert _is_candidate_worthy(data)
    work = _build_nasa_work(data, image_url=img_url, thumb_url=thumb_url, width=w, height=h)
    assert work is not None
    assert work.institution_slug == "nasa_images"
    assert work.license == "Public Domain"
    assert work.source_url == "https://images.nasa.gov/details/iss030e119777"
    assert "space_cosmos" in classify_categories(work)

    # Reject press conferences and diagrams
    assert not _is_candidate_worthy({**data, "title": "NASA Press Conference at Headquarters"})
    assert not _is_candidate_worthy({**data, "title": "Orbital Trajectory Schematic Diagram"})


def test_esa_eso_parser_extracts_credit_dimensions_and_cc_by() -> None:
    from commons_pipeline.sources.esa_eso import _ARCHIVE_SOURCES, parse_item_page

    html_doc = """
    <html><head><meta property="og:description" content="Deep-space nebula captured by Webb." /></head>
    <body>
      <h1>Carina Nebula Cosmic Cliffs (NIRCam)</h1>
      <table>
        <tr><td>Size:</td><td>4200 x 2400 px</td></tr>
        <tr><td>Release date:</td><td>12 July 2022</td></tr>
        <tr><td>Credit:</td><td>NASA, ESA, CSA, and STScI</td></tr>
      </table>
      <a href="https://cdn.esawebb.org/archives/images/large/weic2205a.jpg">Large</a>
      <a href="https://cdn.esawebb.org/archives/images/screen/weic2205a.jpg">Screen</a>
    </body></html>
    """
    webb = _ARCHIVE_SOURCES[0]
    work = parse_item_page(html_doc, webb, "weic2205a", aspect_only="widescreen")
    assert work is not None
    assert work.institution_slug == "esa_eso"
    assert work.license == "CC-BY 4.0"
    assert work.width == 4200 and work.height == 2400
    assert work.image_url == "https://cdn.esawebb.org/archives/images/large/weic2205a.jpg"
    assert work.source_url == "https://esawebb.org/images/weic2205a/"
    assert "ESA/Webb" in work.attribution_text
    assert "space_cosmos" in classify_categories(work)


def test_usgs_earth_parser_builds_public_domain_work() -> None:
    from commons_pipeline.sources.usgs_earth import parse_eaa_item_page, parse_iotw_item_page

    eaa_html = """
    <html><head><meta name="description" content="Landsat 8 satellite view of desert dunes in 2021." /></head>
    <body>
      <h1>Desert Ribbons</h1>
      <img src="/sites/eros.usgs.gov/files/imagegallery/desert-ribbons.jpg" />
      <a href="https://edcintl.cr.usgs.gov/downloads/sciweb1/shared/co/media_gallery/earth_art/desert-ribbons_jpg.zip">JPG</a>
    </body></html>
    """
    work = parse_eaa_item_page(eaa_html, "/media-gallery/earth-as-art/6/desert-ribbons", collection_num=6, preview_size=(464, 500))
    assert work is not None
    assert work.institution_slug == "usgs_earth"
    assert work.license == "Public Domain"
    assert work.source_url == "https://eros.usgs.gov/media-gallery/earth-as-art/6/desert-ribbons"
    assert "space_cosmos" in classify_categories(work)

    iotw_html = """<html><body><h1>Lake Eyre Basin</h1></body></html>"""
    wide_work = parse_iotw_item_page(
        iotw_html,
        "/media-gallery/image-of-the-week/lake-eyre",
        image_url="https://eros.usgs.gov/sites/eros.usgs.gov/files/2025-06/LakeEyre.png",
        width=1920,
        height=1080,
    )
    assert wide_work is not None
    assert wide_work.width == 1920 and wide_work.height == 1080


def test_wp_photos_parser_cc0_and_widescreen() -> None:
    from commons_pipeline.sources.wp_photos import parse_wp_photo

    item = {
        "id": 9901,
        "slug": "abc123def",
        "date_gmt": "2026-05-12T10:00:00",
        "link": "https://wordpress.org/photos/photo/abc123def/",
        "title": {"rendered": "Misty Alpine Valley at Sunrise"},
        "_embedded": {
            "author": [{"name": "Elena Novak"}],
            "wp:featuredmedia": [
                {
                    "source_url": "https://pd.w.org/2026/05/abc123def.jpg",
                    "alt_text": "Misty mountains at dawn",
                    "media_details": {
                        "width": 3840,
                        "height": 2160,
                        "sizes": {"large": {"source_url": "https://pd.w.org/2026/05/abc123def-1024x576.jpg"}},
                    },
                }
            ],
            "wp:term": [[{"taxonomy": "photo-categories", "name": "Nature"}]],
        },
    }
    work = parse_wp_photo(item, category_label="nature", aspect_only="widescreen")
    assert work is not None
    assert work.institution_slug == "wp_photos"
    assert work.license == "CC0 1.0"
    assert work.artist == "Elena Novak"
    assert work.source_url == "https://wordpress.org/photos/photo/abc123def/"
    assert "photography" in classify_categories(work)


def test_wellcome_parser_iiif_4k_and_license() -> None:
    from commons_pipeline.sources.wellcome import parse_wellcome_result

    item = {
        "id": "L0016049",
        "aspectRatio": 1.6,
        "source": {"id": "c2jj7zfd", "title": "Celestial Star Chart of the Southern Sky, 1790"},
        "locations": [
            {
                "url": "https://iiif.wellcomecollection.org/image/L0016049/info.json",
                "credit": "Wellcome Collection",
                "license": {"id": "pdm", "label": "Public Domain Mark"},
            }
        ],
    }
    work = parse_wellcome_result(item, width=5600, height=3500, extra_subjects=("space_cosmos",))
    assert work is not None
    assert work.institution_slug == "wellcome"
    assert work.license == "Public Domain"
    assert work.image_url == "https://iiif.wellcomecollection.org/image/L0016049/full/!3840,3840/0/default.jpg"
    assert work.width == 3840 and work.height == 2400
    assert work.source_url == "https://wellcomecollection.org/works/c2jj7zfd"


def test_japan_search_parser_strict_license_filter() -> None:
    from commons_pipeline.sources.japan_search import _map_jps_license, parse_jps_item

    assert _map_jps_license("cc0") == "CC0 1.0"
    assert _map_jps_license("pdm") == "Public Domain"
    assert _map_jps_license("ccby") == "CC-BY 4.0"
    assert _map_jps_license("ccbysa") == "CC-BY-SA 4.0"
    assert _map_jps_license("ccbync") == "CC-BY-NC 4.0"
    assert _map_jps_license("ccbyncsa") == "CC-BY-NC-SA 4.0"
    assert _map_jps_license("ccbynd") is None
    assert _map_jps_license("ccbyncnd") is None
    assert _map_jps_license("incr") is None
    assert _map_jps_license("others") is None

    item = {
        "id": "tfam_art_db-6548",
        "common": {
            "title": "雪禽図屏風",
            "contentsRightsType": "cc0",
            "contributor": ["伊藤若冲"],
            "ownerOrg": "東京富士美術館",
            "linkUrl": "https://www.fujibi.or.jp/collection/artwork/06548/",
        },
    }
    work = parse_jps_item(
        item,
        image_url="https://www.fujibi.or.jp/webp/assets/images/artwork/source/06548_01.jpg.webp",
        thumb_url="https://www.fujibi.or.jp/webp/assets/images/artwork/500x500/06548_01.jpg.webp",
        width=3200,
        height=1800,
        extra_subjects=("byobu",),
    )
    assert work is not None
    assert work.institution_slug == "japan_search"
    assert work.license == "CC0 1.0"
    assert work.source_url == "https://www.fujibi.or.jp/collection/artwork/06548/"

    # Reject -ND strictly
    nd_item = {**item, "common": {**item["common"], "contentsRightsType": "ccbyncnd"}}
    assert parse_jps_item(
        nd_item,
        image_url="https://example.org/img.jpg",
        thumb_url="https://example.org/thumb.jpg",
        width=3200,
        height=1800,
    ) is None


def test_wiki_loves_collection_registered_in_wikimedia() -> None:
    assert "wiki_loves" in WIKIMEDIA_COLLECTIONS
    spec = WIKIMEDIA_COLLECTIONS["wiki_loves"]
    assert any("Wiki Loves Earth" in c for c in spec.commons_categories)
    assert any("Wiki Loves Monuments" in c for c in spec.commons_categories)
    assert any("Pictures of the Year" in c for c in spec.commons_categories)


def test_all_32_institutions_and_22_categories_registered() -> None:
    assert len(INSTITUTION_SLUGS) == 32
    assert len(CATEGORY_SLUGS) == 22
    assert "space_cosmos" in CATEGORY_SLUGS
    assert "photography" in CATEGORY_SLUGS
    assert set(BULK_HARVESTERS.keys()) == set(INSTITUTION_SLUGS)
