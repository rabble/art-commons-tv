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
EXPECTED_LOCALES = ["en", "ko", "es", "fr", "de", "ja", "pt", "zh"]
NATIVE_LANGUAGE_NAMES = {
    "language_en": "English",
    "language_ko": "한국어",
    "language_es": "Español",
    "language_fr": "Français",
    "language_de": "Deutsch",
    "language_ja": "日本語",
    "language_pt": "Português",
    "language_zh": "中文",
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
    "mat_museum_white",
    "mat_charcoal_matte",
    "mat_full_bleed",
    "settings_diptych",
    "diptych_auto",
    "diptych_off",
    "settings_night_dim",
    "dim_off",
    "dim_auto_dusk",
    "dim_70",
    "dim_45",
    "settings_clock",
    "clock_off",
    "clock_minimal",
    "settings_ambient_audio",
    "audio_off",
    "audio_museum_hush",
    "audio_gentle_rain",
    "settings_pin_artwork",
    "pin_active",
    "pin_off",
    "toast_pinned",
    "toast_unpinned",
    "toast_screensaver_mode",
    "placard_diptych_left",
    "placard_diptych_right",
    "shelf_exhibitions",
    "shelf_palettes",
    "palette_warm_earth",
    "palette_deep_blues",
    "palette_muted_neutrals",
    "palette_lush_greens",
    "palette_bold_vivid",
    "palette_monochrome_ink",
    "exh_iconic_masterpieces",
    "exh_edo_rain_mist",
    "exh_parks_golden_hour",
    "exh_quiet_dutch_interiors",
    "exh_great_seascapes",
    "exh_night_candlelight",
    "exh_botanical_plates",
    "exh_modern_abstraction",
    "exh_sacred_architecture",
    "exh_global_portraits",
    "exh_winter_snow",
    "exh_autumn_gold",
    "shelf_remote",
    "remote_title",
    "remote_subtitle",
    "remote_code_label",
    "remote_scan_hint",
    "remote_connected",
    "remote_disconnected",
    "remote_new_code",
    "remote_disconnect",
    "language_en",
    "language_ko",
    "language_es",
    "language_fr",
    "language_de",
    "language_ja",
    "language_pt",
    "language_zh",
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


def test_l10n_keys_complete_for_all_eight_locales():
    data = json.loads((ROOT / "shared/l10n/strings.json").read_text(encoding="utf-8"))
    assert data["locales"] == EXPECTED_LOCALES
    for section in ("ui", "categories", "institutions"):
        assert set(data[section].keys()) == set(EXPECTED_LOCALES)
        en_keys = set(data[section]["en"].keys())
        for locale in EXPECTED_LOCALES:
            assert set(data[section][locale].keys()) == en_keys, (
                f"Key mismatch for {locale}.{section}"
            )
            for key, val in data[section][locale].items():
                assert isinstance(val, str) and val.strip(), f"Empty {locale}.{section}.{key}"
    for locale in EXPECTED_LOCALES:
        for lang_key, native_name in NATIVE_LANGUAGE_NAMES.items():
            assert data["ui"][locale][lang_key] == native_name, (
                f"Expected native name {native_name!r} for {locale}.ui.{lang_key}"
            )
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
    assert en_arb["@@locale"] == "en"
    en_msg_keys = {k for k in en_arb if not k.startswith("@")}
    for key in en_msg_keys:
        assert re.fullmatch(r"[a-z][A-Za-z0-9]*", key), f"Non-camelCase ARB key: {key}"

    for locale in EXPECTED_LOCALES:
        arb_path = ROOT / f"app-flutter/lib/l10n/app_{locale}.arb"
        assert arb_path.exists(), f"Missing ARB file for {locale}"
        arb = json.loads(arb_path.read_text(encoding="utf-8"))
        assert arb["@@locale"] == locale
        msg_keys = {k for k in arb if not k.startswith("@")}
        assert msg_keys == en_msg_keys, f"ARB key mismatch for {locale}"
        for k in msg_keys:
            assert isinstance(arb[k], str) and arb[k].strip(), f"Empty ARB {locale}.{k}"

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

    meta = json.loads((ROOT / "shared/l10n/locales-meta.json").read_text(encoding="utf-8"))
    all_locales = meta["locales"]
    assert len(all_locales) == 75
    for locale in all_locales:
        arb_path = ROOT / f"app-flutter/lib/l10n/app_{locale}.arb"
        assert arb_path.exists(), f"Missing ARB file for {locale}"
        arb = json.loads(arb_path.read_text(encoding="utf-8"))
        assert arb["@@locale"] == locale
        msg_keys = {k for k in arb if not k.startswith("@")}
        assert msg_keys == en_msg_keys, f"ARB key mismatch for {locale}"
        for k in msg_keys:
            assert isinstance(arb[k], str) and arb[k].strip(), f"Empty ARB {locale}.{k}"
        assert (ROOT / f"app-webos-classic/js/l10n/{locale}.js").exists(), f"Missing classic lazy JS for {locale}"
        assert (ROOT / f"platforms/roku/assets/l10n/{locale}.json").exists(), f"Missing roku JSON for {locale}"

    # Verify ES2019 JS loads cleanly in Node and matches canonical JSON across all 75 locales
    node_check = subprocess.run(
        [
            "node",
            "-e",
            (
                "const assert = require('node:assert/strict');"
                "const l10n = require('./app-webos-classic/js/l10n.generated.js');"
                "const cat = require('./app-webos-classic/js/starter-catalog.generated.js');"
                "const inline = ['en', 'ko', 'es', 'fr', 'de', 'ja', 'pt', 'zh'];"
                "assert.equal(l10n.locales.length, 75);"
                "assert.deepEqual(l10n.inline_locales, inline);"
                "const enUiKeys = Object.keys(l10n.ui.en).sort();"
                "for (const loc of inline) {"
                "  assert.deepEqual(Object.keys(l10n.ui[loc]).sort(), enUiKeys);"
                "  assert.equal(Object.keys(l10n.categories[loc]).length, 22);"
                "  assert.equal(Object.keys(l10n.institutions[loc]).length, 32);"
                "}"
                "for (const loc of l10n.locales) {"
                "  const pack = require('./app-webos-classic/js/l10n/' + loc + '.js');"
                "  assert.deepEqual(Object.keys(pack.ui).sort(), enUiKeys);"
                "  assert.equal(Object.keys(pack.categories).length, 22);"
                "  assert.equal(Object.keys(pack.institutions).length, 32);"
                "}"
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
