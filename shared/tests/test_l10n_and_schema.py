import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORE_STARTER_CATEGORIES = {
    "landscapes",
    "national_parks",
    "seascapes",
    "skies_sunsets",
    "night_nocturnes",
    "impressionism",
    "ukiyo_e",
    "east_asian_ink",
    "dutch_masters",
    "renaissance",
    "architecture",
    "botanical",
    "wildlife",
    "still_life",
    "abstract_modern",
    "portraits",
}
EXPECTED_CATEGORIES = CORE_STARTER_CATEGORIES | {
    "south_asian",
    "islamic_persian",
    "latin_american",
    "african_oceanic",
    "space_cosmos",
    "photography",
}
CORE_STARTER_INSTITUTIONS = {"met", "aic", "cma", "nga", "rijksmuseum", "nps", "loc"}
EXPECTED_INSTITUTIONS = CORE_STARTER_INSTITUTIONS | {
    "npm_taipei",
    "palace_beijing",
    "tnm_japan",
    "nmk_korea",
    "nm_delhi",
    "mia_doha",
    "munal_mexico",
    "pinacoteca_sp",
    "mnba_argentina",
    "auckland_art",
    "african_commons",
    "smk_denmark",
    "vam_london",
    "wikimedia_featured",
    "harvard_art",
    "smithsonian",
    "europeana",
    "tepapa_nz",
    "nasa_images",
    "esa_eso",
    "usgs_earth",
    "wp_photos",
    "wiki_loves",
    "wellcome",
    "japan_search",
}
EXPECTED_LICENSES = {
    "CC0 1.0",
    "Public Domain",
    "CC-BY 4.0",
    "CC-BY 3.0",
    "CC-BY-SA 4.0",
    "CC-BY-SA 3.0",
    "CC-BY-NC 4.0",
    "CC-BY-NC 3.0",
    "CC-BY-NC-SA 4.0",
    "CC-BY-NC-SA 3.0",
    "KOGL Type 1",
    "KOGL Type 2",
    "Open Non-Commercial",
}
REQUIRED_ARTWORK_FIELDS = {
    "id",
    "title",
    "artist",
    "year",
    "medium",
    "source_institution",
    "institution_slug",
    "license",
    "attribution_text",
    "source_url",
    "categories",
    "tags",
    "aspect_class",
    "width",
    "height",
    "dominant_hex",
    "mood",
    "depicted_location",
    "image_url",
    "thumb_url",
}
REQUIRED_UI_KEYS = {
    "app_title",
    "feed_for_you",
    "feed_favorites",
    "feed_new_to_you",
    "categories_clear",
    "categories_mix_hint",
    "interval_60",
    "interval_90",
    "interval_120",
    "interval_300",
    "interval_900",
    "interval_0",
    "mat_dark_gallery",
    "mat_warm_linen",
    "mat_full_bleed",
    "location_always",
    "location_fade15s",
    "location_off",
    "settings_rotation",
    "settings_mat_style",
    "settings_location_pill",
    "settings_language",
    "settings_reset_taste",
    "placard_less_like_this",
    "placard_cc0_badge",
    "placard_pd_badge",
    "empty_favorites_title",
    "empty_all_hidden_title",
    "empty_new_to_you_title",
    "empty_offline_title",
    "empty_offline_body",
    "empty_action_retry",
    "exit_dialog_title",
    "exit_dialog_confirm",
    "exit_dialog_cancel",
    "about_title",
    "about_body",
}


def test_l10n_keys_complete_for_en_and_ko():
    data = json.loads((ROOT / "shared/l10n/strings.json").read_text(encoding="utf-8"))
    assert set(data["locales"]) >= {"en", "ko"}
    for section in ("ui", "categories", "institutions"):
        assert set(data[section]["en"].keys()) == set(data[section]["ko"].keys())
        for locale in ("en", "ko"):
            for key, val in data[section][locale].items():
                assert isinstance(val, str) and val.strip(), f"Empty {locale}.{section}.{key}"
    assert set(data["categories"]["en"].keys()) == EXPECTED_CATEGORIES
    assert set(data["institutions"]["en"].keys()) == EXPECTED_INSTITUTIONS
    assert REQUIRED_UI_KEYS <= set(data["ui"]["en"].keys())


def test_catalog_schema_defines_canonical_contract():
    schema = json.loads((ROOT / "shared/catalog/schema.json").read_text(encoding="utf-8"))
    assert "$schema" in schema
    artwork_def = schema["$defs"]["artwork"]
    assert REQUIRED_ARTWORK_FIELDS <= set(artwork_def["required"])
    assert set(artwork_def["properties"].keys()) >= REQUIRED_ARTWORK_FIELDS
    assert set(artwork_def["properties"]["institution_slug"]["enum"]) == EXPECTED_INSTITUTIONS
    assert set(artwork_def["properties"]["categories"]["items"]["enum"]) == EXPECTED_CATEGORIES
    assert set(artwork_def["properties"]["aspect_class"]["enum"]) == {
        "widescreen",
        "standard",
        "portrait",
    }
    assert set(artwork_def["properties"]["license"]["enum"]) == EXPECTED_LICENSES
    assert "manifest" in schema["$defs"]
    assert "catalog" in schema["$defs"]


def test_starter_catalog_has_verified_cc0_and_localized_landscapes():
    catalog = json.loads((ROOT / "shared/catalog/starter-catalog.json").read_text(encoding="utf-8"))
    assert catalog["version"] == 1
    artworks = catalog["artworks"]
    assert 150 <= len(artworks) <= 250
    category_counts = {slug: 0 for slug in CORE_STARTER_CATEGORIES}
    seen_institutions = set()
    seen_aspects = set()
    seen_ids = set()
    landscape_with_ko = 0
    non_landscape_null = 0

    for art in artworks:
        assert REQUIRED_ARTWORK_FIELDS <= set(art.keys())
        assert art["id"] not in seen_ids
        seen_ids.add(art["id"])
        assert art["license"] in EXPECTED_LICENSES
        assert art["institution_slug"] in EXPECTED_INSTITUTIONS
        seen_institutions.add(art["institution_slug"])
        assert art["source_url"].startswith("https://")
        assert art["image_url"].startswith("https://")
        assert art["thumb_url"].startswith("https://")
        assert art["aspect_class"] in {"widescreen", "standard", "portrait"}
        seen_aspects.add(art["aspect_class"])
        assert isinstance(art["width"], int) and art["width"] > 0
        assert isinstance(art["height"], int) and art["height"] > 0
        assert re.fullmatch(r"#[0-9a-fA-F]{6}", art["dominant_hex"])
        assert art["mood"] in {"warm", "cool", "moody", "bright"}
        assert art["categories"] and set(art["categories"]) <= EXPECTED_CATEGORIES
        for cat in art["categories"]:
            if cat in category_counts:
                category_counts[cat] += 1
        assert isinstance(art["tags"], list) and len(art["tags"]) >= 2

        loc = art.get("depicted_location")
        if loc is None:
            non_landscape_null += 1
        else:
            assert isinstance(loc.get("en"), str) and loc["en"].strip()
            if isinstance(loc.get("ko"), str) and loc["ko"].strip():
                landscape_with_ko += 1

    assert all(count >= 10 for count in category_counts.values()), category_counts
    assert CORE_STARTER_INSTITUTIONS <= seen_institutions
    assert seen_aspects == {"widescreen", "standard", "portrait"}
    assert landscape_with_ko >= 4
    assert non_landscape_null >= 4


def test_generator_emits_arb_and_classic_bundles():
    res = subprocess.run(
        [sys.executable, str(ROOT / "shared/l10n/generate.py")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, res.stderr

    en_arb = json.loads((ROOT / "app-flutter/lib/l10n/app_en.arb").read_text(encoding="utf-8"))
    ko_arb = json.loads((ROOT / "app-flutter/lib/l10n/app_ko.arb").read_text(encoding="utf-8"))
    assert en_arb["@@locale"] == "en"
    assert ko_arb["@@locale"] == "ko"

    en_msg_keys = {k for k in en_arb if not k.startswith("@")}
    ko_msg_keys = {k for k in ko_arb if not k.startswith("@")}
    assert en_msg_keys == ko_msg_keys
    for key in en_msg_keys:
        assert re.fullmatch(r"[a-z][A-Za-z0-9]*", key), f"Non-camelCase ARB key: {key}"

    l10n_js_path = ROOT / "app-webos-classic/js/l10n.generated.js"
    cat_js_path = ROOT / "app-webos-classic/js/starter-catalog.generated.js"
    flutter_cat_path = ROOT / "app-flutter/assets/catalog/starter-catalog.json"

    assert l10n_js_path.exists()
    assert cat_js_path.exists()
    assert flutter_cat_path.exists()

    l10n_js = l10n_js_path.read_text(encoding="utf-8")
    cat_js = cat_js_path.read_text(encoding="utf-8")
    assert "window.COMMONS_L10N" in l10n_js
    assert "window.COMMONS_STARTER_CATALOG" in cat_js
    assert "module.exports" in l10n_js
    assert "module.exports" in cat_js

    starter_json = json.loads((ROOT / "shared/catalog/starter-catalog.json").read_text(encoding="utf-8"))

    # Verify ES2019 JS loads cleanly in Node and matches canonical JSON
    node_check = subprocess.run(
        [
            "node",
            "-e",
            (
                "const assert = require('node:assert/strict');"
                "const l10n = require('./app-webos-classic/js/l10n.generated.js');"
                "const cat = require('./app-webos-classic/js/starter-catalog.generated.js');"
                "assert.ok(l10n.ui && l10n.ui.en && l10n.ui.ko);"
                "assert.equal(Object.keys(l10n.categories.en).length, 22);"
                "assert.equal(Object.keys(l10n.institutions.en).length, 32);"
                f"assert.equal(cat.artworks.length, {len(starter_json['artworks'])});"
            ),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert node_check.returncode == 0, node_check.stderr

    assert json.loads(flutter_cat_path.read_text(encoding="utf-8")) == starter_json
