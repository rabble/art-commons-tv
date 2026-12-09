from pathlib import Path

import httpx
from PIL import Image

from commons_pipeline.curate import (
    classify_aspect,
    classify_categories,
    extract_palette_and_mood,
    is_wall_worthy,
    validate_depicted_location,
)
from commons_pipeline.models import RawWork


def _make_work(**overrides) -> RawWork:
    base = dict(
        id="met-436535",
        title="Wheat Field with Cypresses",
        artist="Vincent van Gogh",
        year="1889",
        medium="Oil on canvas",
        object_type="Painting",
        department="European Paintings",
        source_institution="The Metropolitan Museum of Art",
        institution_slug="met",
        license="CC0 1.0",
        attribution_text="Vincent van Gogh, Wheat Field with Cypresses, 1889. The Met, CC0.",
        source_url="https://www.metmuseum.org/art/collection/search/436535",
        image_url="https://images.metmuseum.org/CRDImages/ep/original/DP-42549-001.jpg",
        thumb_url="https://images.metmuseum.org/CRDImages/ep/web-large/DP-42549-001.jpg",
        width=2400,
        height=1600,
        raw_location="Saint-Rémy-de-Provence",
        subjects=["landscape", "cypresses", "wheat field", "clouds"],
    )
    base.update(overrides)
    return RawWork(**base)


def test_is_wall_worthy_rejects_artifacts_and_low_res():
    assert is_wall_worthy(_make_work()) is True
    assert is_wall_worthy(_make_work(license="Public Domain", width=1600, height=1067)) is True

    # Artifacts that must never clutter a wall gallery
    assert is_wall_worthy(_make_work(title="Roman Denarius", object_type="Coin", medium="Silver")) is False
    assert is_wall_worthy(_make_work(title="Ming Vase", object_type="Ceramics", medium="Porcelain")) is False
    assert is_wall_worthy(_make_work(title="Parade Helmet", object_type="Armor", department="Arms and Armor")) is False
    assert is_wall_worthy(_make_work(title="Louis XV Armchair", object_type="Furniture", medium="Gilded beech")) is False
    assert is_wall_worthy(_make_work(title="Archival Letter", object_type="Manuscript", medium="Printed text on paper")) is False

    # A painting depicting porcelain or Table Mountain or print plate IS wall-worthy
    assert is_wall_worthy(
        _make_work(
            title="Still Life with Porcelain Vase",
            object_type="Painting",
            medium="Oil on canvas",
        )
    ) is True
    assert is_wall_worthy(
        _make_work(
            title="View of Table Mountain",
            object_type="Painting",
            medium="Oil on canvas",
        )
    ) is True
    assert is_wall_worthy(
        _make_work(
            title="Osprey, Plate IV",
            object_type="Print",
            medium="Hand-colored engraving; plate",
        )
    ) is True
    assert is_wall_worthy(
        _make_work(
            title="Oak Side Table",
            object_type="Table",
            medium="Carved oak",
        )
    ) is False

    # Paintings housed in mixed departments ("Painting and Sculpture") must NOT be vetoed
    assert is_wall_worthy(
        _make_work(
            title="The Burning of the Houses of Lords and Commons",
            object_type="Painting",
            medium="Oil on canvas",
            department="European Painting and Sculpture",
            institution_slug="cma",
            source_institution="Cleveland Museum of Art",
        )
    ) is True
    assert is_wall_worthy(
        _make_work(
            title="A Sunday on La Grande Jatte — 1884",
            object_type="Painting",
            medium="Oil on canvas",
            department="Painting and Sculpture of Europe",
            institution_slug="aic",
            source_institution="Art Institute of Chicago",
        )
    ) is True
    # Actual sculptures in the same department ARE still rejected
    assert is_wall_worthy(
        _make_work(
            title="Marble Bust",
            object_type="Sculpture",
            medium="Marble",
            department="European Painting and Sculpture",
        )
    ) is False

    # Low resolution and bad licenses / non-https image URLs
    assert is_wall_worthy(_make_work(width=1599, height=1200)) is False
    assert is_wall_worthy(_make_work(width=1200, height=800)) is False
    assert is_wall_worthy(_make_work(width=0, height=0)) is False
    assert is_wall_worthy(_make_work(license="In Copyright")) is False
    assert is_wall_worthy(_make_work(license="CC BY-ND 4.0")) is False
    assert is_wall_worthy(_make_work(license="CC BY-NC-ND 4.0")) is False
    assert is_wall_worthy(_make_work(license="CC BY-NC 4.0")) is True
    assert is_wall_worthy(_make_work(license="CC BY-NC-SA 4.0")) is True
    assert is_wall_worthy(_make_work(license="Open Non-Commercial")) is True
    assert is_wall_worthy(_make_work(license="")) is False
    assert is_wall_worthy(_make_work(image_url="http://example.com/a.jpg")) is False
    assert is_wall_worthy(_make_work(image_url="")) is False


def test_validate_depicted_location_rejects_museum_noise():
    noise_inputs = [
        "Gallery 204",
        "Gallery 12B",
        "Room 402",
        "Unknown",
        "Unidentified location",
        "Gift of Mr. Smith",
        "Bequest of John L. Severance",
        "Purchase",
        "Purchase, Annenberg Foundation Fund",
        "Museum",
        "Cleveland Museum of Art",
        "Collection",
        "Private Collection",
        "Accession",
        "Accession 1942.647",
        "Not on view",
        "Italy?",
        "After Rembrandt",
        "Provenance: Paris",
        "   ",
        "",
        None,
    ]
    for raw in noise_inputs:
        assert validate_depicted_location(raw) is None, f"Should reject {raw!r}"

    yosemite = validate_depicted_location("Yosemite")
    assert yosemite == {
        "en": "Yosemite Valley, California",
        "ko": "요세미티 밸리, 캘리포니아",
    }

    assert validate_depicted_location("Giverny, France") == {
        "en": "Giverny, Normandy, France",
        "ko": "프랑스 노르망디 지베르니",
    }
    assert validate_depicted_location("Mount Fuji") == {
        "en": "Mount Fuji, Japan",
        "ko": "일본 후지산",
    }
    assert validate_depicted_location("Saint-Rémy-de-Provence") == {
        "en": "Saint-Rémy-de-Provence, France",
        "ko": "프랑스 생레미드프로방스",
    }
    assert validate_depicted_location("Arches") == {
        "en": "Arches National Park, Utah",
        "ko": "유타 아치스 국립공원",
    }
    assert validate_depicted_location("Triumphal Arches, Rome") == {
        "en": "Rome, Italy",
        "ko": "이탈리아 로마",
    }

    # Ambiguous city names must NOT false-positive on US/other places
    assert validate_depicted_location("Paris, Texas") == {"en": "Paris, Texas"}
    assert validate_depicted_location("New London, Connecticut") == {"en": "New London, Connecticut"}
    assert validate_depicted_location("London, Ontario") == {"en": "London, Ontario"}
    assert validate_depicted_location("East London, South Africa") == {
        "en": "East London, South Africa"
    }

    # Actual Paris & London still localize cleanly
    assert validate_depicted_location("Paris") == {"en": "Paris, France", "ko": "프랑스 파리"}
    assert validate_depicted_location("Paris, France") == {
        "en": "Paris, France",
        "ko": "프랑스 파리",
    }
    assert validate_depicted_location("Montmartre, Paris") == {
        "en": "Paris, France",
        "ko": "프랑스 파리",
    }
    assert validate_depicted_location("London") == {"en": "London, England", "ko": "영국 런던"}
    assert validate_depicted_location("London, England") == {
        "en": "London, England",
        "ko": "영국 런던",
    }

    # Unmapped clean geographic place falls back cleanly to {en} without a null ko key
    fallback = validate_depicted_location("Lake Como, Italy")
    assert fallback == {"en": "Lake Como, Italy"}
    assert "ko" not in fallback


def test_validate_depicted_location_wikidata_fallback_when_offline():
    def offline_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("offline", request=request)

    offline_client = httpx.Client(transport=httpx.MockTransport(offline_handler))
    result = validate_depicted_location(
        "Lake Como, Italy",
        wikidata_lookup=True,
        client=offline_client,
    )
    assert result == {"en": "Lake Como, Italy"}

    def wikidata_handler(request: httpx.Request) -> httpx.Response:
        action = request.url.params.get("action")
        if action == "wbsearchentities":
            return httpx.Response(
                200,
                json={"search": [{"id": "Q36450", "label": "Lake Como"}]},
            )
        if action == "wbgetentities":
            return httpx.Response(
                200,
                json={
                    "entities": {
                        "Q36450": {
                            "labels": {
                                "en": {"value": "Lake Como, Lombardy, Italy"},
                                "ko": {"value": "이탈리아 롬바르디아 코모 호수"},
                            }
                        }
                    }
                },
            )
        return httpx.Response(404)

    online_client = httpx.Client(transport=httpx.MockTransport(wikidata_handler))
    enriched = validate_depicted_location(
        "Lake Como, Italy",
        wikidata_lookup=True,
        client=online_client,
    )
    assert enriched == {
        "en": "Lake Como, Lombardy, Italy",
        "ko": "이탈리아 롬바르디아 코모 호수",
    }


def test_classify_categories_and_aspect():
    assert classify_aspect(1920, 1080) == "widescreen"
    assert classify_aspect(3000, 2000) == "widescreen"
    assert classify_aspect(1600, 1200) == "standard"
    assert classify_aspect(1200, 1800) == "portrait"

    nocturne = _make_work(
        title="Keelmen Heaving in Coals by Moonlight",
        subjects=["moonlight", "nocturne", "harbor", "sea"],
    )
    assert "night_nocturnes" in classify_categories(nocturne)
    assert "seascapes" in classify_categories(nocturne)

    ukiyo = _make_work(
        id="aic-77333",
        title="Under the Wave off Kanagawa",
        artist="Katsushika Hokusai",
        medium="Color woodblock print; oban",
        institution_slug="aic",
        source_institution="Art Institute of Chicago",
        subjects=["ukiyo-e", "ocean", "wave", "mount fuji"],
    )
    ukiyo_cats = classify_categories(ukiyo)
    assert "ukiyo_e" in ukiyo_cats
    assert "seascapes" in ukiyo_cats

    botanical = _make_work(
        title="Irises",
        subjects=["flowers", "botanical", "garden"],
        raw_location=None,
    )
    assert "botanical" in classify_categories(botanical)

    nps_park = _make_work(
        id="nps-delicate-arch",
        title="Sunset at Delicate Arch",
        artist="Nicole Segnini",
        medium="Digital photograph",
        object_type="Photograph",
        institution_slug="nps",
        source_institution="U.S. National Park Service",
        license="Public Domain",
        subjects=["arches", "sunset", "canyon"],
    )
    nps_cats = classify_categories(nps_park)
    assert "national_parks" in nps_cats
    assert "skies_sunsets" in nps_cats

    # Rijksmuseum works are categorized by metadata, not unconditionally tagged dutch_masters
    rijks_dutch = _make_work(
        id="rijks-sk-a-2344",
        title="The Milkmaid",
        artist="Johannes Vermeer",
        institution_slug="rijksmuseum",
        source_institution="Rijksmuseum",
        raw_location="Delft",
        subjects=["interior"],
    )
    assert "dutch_masters" in classify_categories(rijks_dutch)

    rijks_japanese = _make_work(
        id="rijks-rp-p-1952-205",
        title="Autumn Moon at Ishiyama",
        artist="Utagawa Hiroshige",
        medium="Color woodblock print",
        object_type="Print",
        department="Asian Art",
        culture="Japanese",
        institution_slug="rijksmuseum",
        source_institution="Rijksmuseum",
        raw_location="Tokyo, Japan",
        subjects=["ukiyo-e", "moonlight"],
    )
    rijks_japanese_cats = classify_categories(rijks_japanese)
    assert "ukiyo_e" in rijks_japanese_cats
    assert "dutch_masters" not in rijks_japanese_cats

    rijks_french = _make_work(
        id="rijks-sk-a-5000",
        title="Boulevard des Capucines",
        artist="Claude Monet",
        medium="Oil on canvas",
        department="19th Century Painting",
        culture="French",
        institution_slug="rijksmuseum",
        source_institution="Rijksmuseum",
        raw_location="Paris, France",
        subjects=["impressionism", "street", "cityscape"],
    )
    rijks_french_cats = classify_categories(rijks_french)
    assert "impressionism" in rijks_french_cats
    assert "dutch_masters" not in rijks_french_cats


def test_extract_palette_and_mood(tmp_path: Path):
    warm_img = tmp_path / "warm.png"
    Image.new("RGB", (64, 64), (215, 115, 45)).save(warm_img)
    warm_hex, warm_mood = extract_palette_and_mood(warm_img)
    assert warm_hex == "#d7732d"
    assert warm_mood == "warm"

    cool_img = tmp_path / "cool.png"
    Image.new("RGB", (64, 64), (65, 130, 195)).save(cool_img)
    cool_hex, cool_mood = extract_palette_and_mood(cool_img)
    assert cool_hex == "#4182c3"
    assert cool_mood == "cool"

    moody_img = tmp_path / "moody.png"
    Image.new("RGB", (64, 64), (24, 20, 18)).save(moody_img)
    moody_hex, moody_mood = extract_palette_and_mood(moody_img)
    assert moody_hex == "#181412"
    assert moody_mood == "moody"

    bright_img = tmp_path / "bright.png"
    Image.new("RGB", (64, 64), (240, 238, 232)).save(bright_img)
    bright_hex, bright_mood = extract_palette_and_mood(bright_img)
    assert bright_hex == "#f0eee8"
    assert bright_mood == "bright"
