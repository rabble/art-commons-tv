# Commons Frame Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build and prepare for launch **Commons Frame**—a free, ad-free, nonprofit Samsung Frame–style LG webOS art TV platform consisting of a flagship native `flutter-webos` app (webOS 26 Re:New+), a featherweight classic webOS web app (webOS 6–25), a shared multilingual (`en` + `ko`) string system, an open-source CC0 museum + public-domain landscape curation and Bunny CDN upload pipeline, and the LG Seller Lounge launch pack.

**Architecture:** Zero always-on backend servers. A reproducible Python CLI curates verified CC0/Public Domain artworks from 5 museums plus NPS/Library of Congress landscapes, validates human-readable multilingual depicted locations, transcodes `1920px` and `480px` WebP assets, and publishes images plus `catalog/manifest.json` and `catalog/artworks-v1.json` to Bunny Storage/CDN. Both TV clients (`app-flutter/` and `app-webos-classic/`) consume that identical Bunny catalog, bundle a verified starter catalog for instant offline launch, and run an identical deterministic on-device taste engine (`Like`/`Dwell`/`Skip`/`Hide` + rolling cooldown recycling) persisted locally on the TV.

**Tech Stack:** Flutter 3.47+ / Dart 3.13+ (`lg-flutter-webos` native `.ipk` via Docker DevContainer), Vanilla ES2019 HTML/CSS/JS + `webOSTV.js` (`app-webos-classic/` `.ipk`), Python 3.12+ via `uv` (`httpx`, `pillow`, `pydantic`, `pytest`), Node 26 built-in test runner (`node --test`), Bunny Storage HTTP API + CDN.

**Spec:** [2026-12-04-art-tv-webos-design.md](file:///Users/rabble/code/explorations/art-tv-webos/docs/superpowers/specs/2026-12-04-art-tv-webos-design.md)

## Global Constraints

- Zero backend servers, zero databases, zero accounts/logins, zero ads, zero telemetry/PII leaving the TV.
- 100% verified **CC0 1.0** or **Public Domain** artworks only; every artwork carries `source_institution`, `license`, `attribution_text`, and `source_url`.
- All project code licensed under **Apache-2.0**.
- Default auto-rotation interval is **90 seconds** (configurable: `60`, `120`, `300`, `900`, `0`/paused); smooth **1.2-second** crossfades; OLED-safe default **Dark Gallery Mat** (low-luminance tint derived from `dominant_hex`, never static pure white); alternating bottom-left / bottom-right landscape location pill.
- Multilanguage (`l10n`) from commit one with complete **English (`en`)** and **Korean (`ko`)** translations generated from a single source (`shared/l10n/strings.json`); TV system CJK fonts only (no large bundled CJK font binaries).
- **16 visual categories** + **7 commons institutions** + **3 smart feeds** (`for_you`, `favorites`, `new_to_you`).
- Both TV clients render on a `1920×1080` logical UI plane, support both full **D-pad directional navigation** and **Magic Remote pointer/hover**, and follow LG Seller Lounge **Back** key rules (close overlay -> exit confirmation on root canvas).
- `app-webos-classic/` uses zero runtime frameworks, zero WASM/WebGL/CanvasKit, and ES2019-compatible JavaScript for Chromium 79–87 (webOS 6–25).
- Deterministic on-device `FeedEngine` rules identical across Flutter and Classic: `like` (`+1.5`), `dwell` (`+0.25` at ≥75% interval), `skip` (`-0.4` if manual Next within `12s`), `hide` (`-1.2` + permanent `hiddenIds`), tag scores clamped to `[-3.0, +5.0]`, rolling `40%` recency cooldown, `20%` exploration jitter.

## Review Focus

1. **Non-geographic museum location strings** (e.g., `"Gallery 204"`, `"Unknown"`, `"Gift of Mr. X"`, or whitespace-only) must be rejected by `pipeline/` and never rendered as a landscape location pill in either TV app. -> Pinned in Tasks 2, 4, and 6.
2. **Offline boot, corrupt CDN JSON, or broken artwork image URL (404/timeout)** must never black-screen or stall the TV; both apps fall back cleanly to cached/bundled starter catalog and silently advance past failed images without penalizing taste (`skip`). -> Pinned in Tasks 3, 4, and 6.
3. **Category exhaustion or all items hidden in a category** must never throw or infinite-loop: recency cooldown recycles oldest non-hidden works gracefully, and an all-hidden category displays a calm localized empty state with a jump to *For You* or *Reset*. -> Pinned in Tasks 3, 4, and 6.
4. **Rapid remote mashing & multi-hour OLED memory safety** must never stack multiple rotation timers, leak unbounded decoded images (`imageCache` capped in Flutter; single-buffer cleanup in Classic), or skip the LG-required Back-to-exit dialog. -> Pinned in Tasks 4 and 6.
5. **Unsupported TV system locale (`fr-FR`, `de-DE`) or missing Korean `depicted_location` field** must fall back cleanly to `en` UI copy and per-field `depicted_location.en` with zero raw key leaks or `"null"` strings. -> Pinned in Tasks 1, 4, and 6.

---

## File Map

```text
/Users/rabble/code/explorations/art-tv-webos/
├── LICENSE                                         # Apache-2.0
├── .gitignore
├── README.md
├── shared/
│   ├── l10n/
│   │   ├── strings.json                            # Canonical en + ko strings, 16 categories, 7 institutions
│   │   └── generate.py                             # Emits Flutter ARB + Classic JS locale bundle
│   ├── catalog/
│   │   ├── schema.json                             # JSON Schema for manifest.json & artworks-v1.json
│   │   └── starter-catalog.json                    # Verified CC0 starter artworks (widescreen + portrait + landscapes with en/ko places)
│   └── tests/
│       └── test_l10n_and_schema.py
├── pipeline/
│   ├── pyproject.toml
│   ├── src/commons_pipeline/
│   │   ├── __init__.py
│   │   ├── models.py                               # Pydantic Artwork, Catalog, Manifest models
│   │   ├── curate.py                               # Filter, 16-category classifier, palette/mood, location validator + en/ko map
│   │   ├── transcode.py                            # WebP 1920px & 480px generator + HTML contact sheet
│   │   ├── bunny.py                                # Bunny Storage HTTP uploader + CDN purge
│   │   ├── sources/
│   │   │   ├── __init__.py
│   │   │   ├── cleveland.py                        # Cleveland Museum of Art CC0 API
│   │   │   ├── artic.py                            # Art Institute of Chicago CC0 + IIIF API
│   │   │   ├── met.py                              # The Met Open Access CC0 API
│   │   │   ├── nga.py                              # National Gallery of Art Open Data + IIIF
│   │   │   ├── rijksmuseum.py                      # Rijksmuseum Open Data + IIIF
│   │   │   └── loc_nps.py                          # Library of Congress & NPS federal PD landscapes
│   │   └── cli.py                                  # commons-pipeline CLI
│   └── tests/
│       ├── test_curate.py
│       ├── test_sources.py
│       ├── test_transcode.py
│       └── test_bunny.py
├── app-flutter/
│   ├── pubspec.yaml
│   ├── l10n.yaml
│   ├── .devcontainer/devcontainer.json             # LG official lg-flutter-webos Ubuntu build container
│   ├── webos/
│   │   ├── appinfo.json                            # Native flutter-webos manifest (org.commonsframe.tv)
│   │   ├── icon.png / largeIcon.png / splash.png
│   ├── assets/catalog/starter-catalog.json         # Synced from shared/catalog/starter-catalog.json
│   ├── lib/
│   │   ├── main.dart
│   │   ├── l10n/                                   # Generated ARB + AppLocalizations
│   │   ├── models/
│   │   │   ├── artwork.dart
│   │   │   ├── catalog.dart
│   │   │   └── frame_settings.dart
│   │   ├── services/
│   │   │   ├── catalog_repository.dart
│   │   │   ├── taste_store.dart
│   │   │   ├── taste_engine.dart
│   │   │   └── webos_platform.dart
│   │   └── ui/
│   │       ├── theme.dart
│   │       ├── gallery_screen.dart
│   │       ├── artwork_frame.dart
│   │       ├── landscape_location_pill.dart
│   │       ├── museum_placard.dart
│   │       ├── bottom_shelf.dart
│   │       └── exit_dialog.dart
│   └── test/
│       ├── catalog_repository_test.dart
│       ├── taste_engine_test.dart
│       └── gallery_screen_test.dart
├── app-webos-classic/
│   ├── appinfo.json                                # Classic webOS type:"web" manifest (org.commonsframe.tv.classic)
│   ├── index.html
│   ├── css/styles.css
│   ├── js/
│   │   ├── l10n.generated.js                       # Generated from shared/l10n/strings.json
│   │   ├── starter-catalog.generated.js            # Generated from shared/catalog/starter-catalog.json
│   │   ├── taste-engine.js                         # Identical FeedEngine logic (ES2019 + UMD for node --test)
│   │   ├── catalog.js                              # CDN fetch + localStorage cache + fallback
│   │   ├── qr.js                                   # Tiny zero-dep SVG QR generator for museum links
│   │   └── app.js                                  # Canvas, OLED mat, location pill, remote + Magic Remote, keepalive
│   ├── assets/                                     # icon.png, largeIcon.png, splash.png, keepalive.mp4
│   └── tests/
│       ├── taste-engine.test.js
│       └── l10n-and-catalog.test.js
├── scripts/
│   ├── generate-icons.py                           # Generates store & webOS PNG assets via Pillow
│   ├── build-flutter-webos-ipk.sh                  # Docker build using lg-flutter-webos toolchain
│   └── build-classic-ipk.sh                        # Builds valid webOS .ipk (ar/tar.gz) for app-webos-classic
└── docs/
    ├── superpowers/specs/2026-12-04-art-tv-webos-design.md
    ├── superpowers/plans/2026-12-04-commons-frame.md
    └── lg-store/
        ├── ux-scenario.md
        ├── privacy-policy.html
        └── self-checklist.md
```

---

### Task 1: Repo Foundation, Shared `l10n` Generator & Starter CC0 Catalog

**Files:**
- Create: `LICENSE`, `.gitignore`, `README.md`
- Create: `shared/l10n/strings.json`
- Create: `shared/l10n/generate.py`
- Create: `shared/catalog/schema.json`
- Create: `shared/catalog/starter-catalog.json`
- Test: `shared/tests/test_l10n_and_schema.py`

**Interfaces:**
- Produces:
  - `shared/l10n/strings.json` containing `locales: ["en", "ko"]`, `ui`, `categories` (exact 16 slugs), and `institutions` (exact 7 slugs).
  - `python3 shared/l10n/generate.py` emitting:
    - `app-flutter/lib/l10n/app_en.arb` and `app-flutter/lib/l10n/app_ko.arb`
    - `app-webos-classic/js/l10n.generated.js` (`window.COMMONS_L10N` + `module.exports`)
    - `app-flutter/assets/catalog/starter-catalog.json` and `app-webos-classic/js/starter-catalog.generated.js`
  - Canonical artwork JSON shape pinned by `shared/catalog/schema.json`:
    `{ id, title, artist, year, medium, source_institution, institution_slug, license, attribution_text, source_url, categories, tags, aspect_class, width, height, dominant_hex, mood, depicted_location: { en, ko? } | null, image_url, thumb_url }`
  - Exact 16 category slugs: `landscapes`, `national_parks`, `seascapes`, `skies_sunsets`, `night_nocturnes`, `impressionism`, `ukiyo_e`, `east_asian_ink`, `dutch_masters`, `renaissance`, `architecture`, `botanical`, `wildlife`, `still_life`, `abstract_modern`, `portraits`.
  - Exact 7 institution slugs: `met`, `aic`, `cma`, `nga`, `rijksmuseum`, `nps`, `loc`.

- [ ] **Step 1: Initialize git repository and write `LICENSE` (Apache-2.0) and `.gitignore`**

Run: `git init` and create Apache-2.0 `LICENSE` plus `.gitignore` excluding Python venvs, `.dart_tool/`, Flutter build artifacts, `*.ipk`, `.env`, and `pipeline/.cache/`.

- [ ] **Step 2: Write the failing test `shared/tests/test_l10n_and_schema.py`**

```python
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXPECTED_CATEGORIES = {
    "landscapes", "national_parks", "seascapes", "skies_sunsets",
    "night_nocturnes", "impressionism", "ukiyo_e", "east_asian_ink",
    "dutch_masters", "renaissance", "architecture", "botanical",
    "wildlife", "still_life", "abstract_modern", "portraits",
}
EXPECTED_INSTITUTIONS = {"met", "aic", "cma", "nga", "rijksmuseum", "nps", "loc"}


def test_l10n_keys_complete_for_en_and_ko():
    data = json.loads((ROOT / "shared/l10n/strings.json").read_text())
    assert set(data["locales"]) >= {"en", "ko"}
    for section in ("ui", "categories", "institutions"):
        assert set(data[section]["en"].keys()) == set(data[section]["ko"].keys())
        for locale in ("en", "ko"):
            for key, val in data[section][locale].items():
                assert isinstance(val, str) and val.strip(), f"Empty {locale}.{section}.{key}"
    assert set(data["categories"]["en"].keys()) == EXPECTED_CATEGORIES
    assert set(data["institutions"]["en"].keys()) == EXPECTED_INSTITUTIONS


def test_starter_catalog_has_verified_cc0_and_localized_landscapes():
    catalog = json.loads((ROOT / "shared/catalog/starter-catalog.json").read_text())
    assert catalog["version"] == 1
    artworks = catalog["artworks"]
    assert len(artworks) >= 16
    seen_categories = set()
    landscape_with_ko = 0
    for art in artworks:
        assert art["license"] in {"CC0 1.0", "Public Domain"}
        assert art["institution_slug"] in EXPECTED_INSTITUTIONS
        assert art["source_url"].startswith("https://")
        assert art["aspect_class"] in {"widescreen", "standard", "portrait"}
        assert art["dominant_hex"].startswith("#") and len(art["dominant_hex"]) == 7
        seen_categories.update(art["categories"])
        loc = art.get("depicted_location")
        if loc is not None:
            assert isinstance(loc.get("en"), str) and loc["en"].strip()
            if isinstance(loc.get("ko"), str) and loc["ko"].strip():
                landscape_with_ko += 1
    assert seen_categories == EXPECTED_CATEGORIES
    assert landscape_with_ko >= 4


def test_generator_emits_arb_and_classic_bundles():
    res = subprocess.run(
        [sys.executable, str(ROOT / "shared/l10n/generate.py")],
        capture_output=True, text=True, check=False,
    )
    assert res.returncode == 0, res.stderr
    en_arb = json.loads((ROOT / "app-flutter/lib/l10n/app_en.arb").read_text())
    ko_arb = json.loads((ROOT / "app-flutter/lib/l10n/app_ko.arb").read_text())
    assert en_arb["@@locale"] == "en"
    assert ko_arb["@@locale"] == "ko"
    assert (ROOT / "app-webos-classic/js/l10n.generated.js").exists()
    assert (ROOT / "app-webos-classic/js/starter-catalog.generated.js").exists()
    assert (ROOT / "app-flutter/assets/catalog/starter-catalog.json").exists()
```

- [ ] **Step 3: Run test to verify it fails**

Run: `uv run --with pytest pytest shared/tests/test_l10n_and_schema.py -v`
Expected: FAIL with `FileNotFoundError`.

- [ ] **Step 4: Author `shared/l10n/strings.json`, `shared/catalog/schema.json`, `shared/catalog/starter-catalog.json`, and `shared/l10n/generate.py`**

- `shared/l10n/strings.json`: Complete English & natural Korean translations for every UI label, all 16 categories, all 7 institutions, interval options, mat styles, location pill modes, empty states, exit prompt, and About the Commons copy.
- `shared/catalog/starter-catalog.json`: 20 real, famous verified CC0 / Public Domain works spanning all 16 categories and all 7 institutions (e.g., Hokusai *Great Wave* / Mount Fuji, Monet *Water Lilies* / Giverny, Van Gogh *Starry Night* / Saint-Rémy-de-Provence, Bierstadt *Among the Sierra Nevada*, Vermeer *Milkmaid*, Rembrandt *Night Watch*, Ansel Adams *Yosemite*, etc.) with verified public IIIF/museum URLs for immediate dev rendering and clean `depicted_location: { en, ko }` entries for landscapes.
- `shared/l10n/generate.py`: Pure stdlib Python script generating camelCase ARB keys (`app_en.arb`, `app_ko.arb`), Classic JS UMD bundle (`l10n.generated.js`), and syncing `starter-catalog.json` to both apps.

- [ ] **Step 5: Run tests to verify pass**

Run: `uv run --with pytest pytest shared/tests/test_l10n_and_schema.py -v`
Expected: 3 passed.

- [ ] **Step 6: Commit**

```bash
git add LICENSE .gitignore shared/ app-flutter/lib/l10n/ app-flutter/assets/catalog/ app-webos-classic/js/ docs/superpowers/
git commit -m "feat: initialize repo, shared en/ko l10n generator, and CC0 starter catalog"
```

---

### Task 2: Museum & Public-Domain Curation + Bunny CDN Pipeline (`pipeline/`)

**Files:**
- Create: `pipeline/pyproject.toml`
- Create: `pipeline/src/commons_pipeline/__init__.py`
- Create: `pipeline/src/commons_pipeline/models.py`
- Create: `pipeline/src/commons_pipeline/curate.py`
- Create: `pipeline/src/commons_pipeline/transcode.py`
- Create: `pipeline/src/commons_pipeline/bunny.py`
- Create: `pipeline/src/commons_pipeline/sources/__init__.py`
- Create: `pipeline/src/commons_pipeline/sources/cleveland.py`
- Create: `pipeline/src/commons_pipeline/sources/artic.py`
- Create: `pipeline/src/commons_pipeline/sources/met.py`
- Create: `pipeline/src/commons_pipeline/sources/nga.py`
- Create: `pipeline/src/commons_pipeline/sources/rijksmuseum.py`
- Create: `pipeline/src/commons_pipeline/sources/loc_nps.py`
- Create: `pipeline/src/commons_pipeline/cli.py`
- Test: `pipeline/tests/test_curate.py`, `pipeline/tests/test_sources.py`, `pipeline/tests/test_transcode.py`, `pipeline/tests/test_bunny.py`

**Interfaces:**
- Consumes: `shared/catalog/schema.json` field contract and exact 16 category / 7 institution slugs from Task 1.
- Produces:
  - `commons_pipeline.models`: `RawWork`, `CuratedArtwork`, `CatalogManifest`, `CatalogFile`.
  - `commons_pipeline.curate`:
    - `is_wall_worthy(work: RawWork) -> bool`
    - `classify_categories(work: RawWork) -> list[str]`
    - `validate_depicted_location(raw: str | None) -> dict[str, str] | None` (rejects non-geographic strings like `"Gallery 204"`, `"Unknown"`, `"Gift of..."`, `"Bequest of..."`, returns `{en, ko?}` via built-in curated place gazetteer + optional Wikidata lookup)
    - `extract_palette_and_mood(image_path: Path) -> tuple[str, str]` -> `(dominant_hex, mood)`
    - `classify_aspect(width: int, height: int) -> Literal["widescreen", "standard", "portrait"]`
  - `commons_pipeline.transcode`:
    - `transcode_artwork(src_path: Path, out_dir: Path, artwork_id: str) -> tuple[Path, Path]` (`display.webp` ≤1920px q84 sRGB, `thumb.webp` 480px)
    - `generate_contact_sheet(artworks: list[CuratedArtwork], out_html: Path) -> Path`
  - `commons_pipeline.bunny`:
    - `BunnyStorageClient(zone: str, access_key: str, region: str = "", cdn_base_url: str = "")` with `upload_file(local_path: Path, remote_path: str) -> bool`, `publish_catalog(build_dir: Path, version: int) -> str`, and optional `purge_url(url: str) -> None`.
  - CLI entrypoint `commons-pipeline` with subcommands: `fetch`, `curate`, `build`, `contact-sheet`, `publish`.

- [ ] **Step 1: Create `pipeline/pyproject.toml` and write failing unit tests (`test_curate.py`, `test_sources.py`, `test_transcode.py`, `test_bunny.py`)**

Test cases pinned directly to spec & Review Focus #1:
- `test_is_wall_worthy_rejects_artifacts_and_low_res`: rejects coins, ceramics, armor, furniture, `< 1600px`, non-CC0/non-PD licenses; accepts 2400×1600 CC0 oil painting.
- `test_validate_depicted_location_rejects_museum_noise`: returns `None` for `"Gallery 204"`, `"Unknown"`, `"Gift of Mr. Smith"`, `"   "`, `None`; returns `{"en": "Yosemite Valley, California", "ko": "요세미티 밸리, 캘리포니아"}` for Yosemite.
- `test_classify_categories_and_aspect`: classifies 16:9 widescreen vs 4:3 standard vs vertical portrait; maps nocturnal, ukiyo-e, seascape, botanical, and national park works to exact canonical slugs.
- `test_sources_normalize_api_payloads`: mocked responses for Cleveland, AIC (IIIF URL construction), Met, NGA, Rijksmuseum, and LOC/NPS (strictly skipping non-PD NPS contributor items).
- `test_transcode_creates_1920_and_480_webp_and_contact_sheet`: creates synthetic 3000×2000 PNG, verifies `display.webp` max side `== 1920`, `thumb.webp` width `== 480`, and `contact_sheet.html` lists category headings and location labels.
- `test_bunny_uploader_sends_access_key_and_writes_manifest`: mocked `httpx.Client` verifies `PUT` path, `AccessKey` header, idempotent SHA-256 manifest skip, and `catalog/manifest.json` + `catalog/artworks-v1.json` upload.

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd pipeline && uv run pytest -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement `models.py`, `curate.py`, `sources/*.py`, `transcode.py`, `bunny.py`, and `cli.py`**

Implement each module cleanly with type annotations, polite rate limiting & custom `User-Agent` headers for museum APIs, Pillow WebP transcoding with sRGB conversion, HTML contact sheet, and Bunny Storage HTTP upload + CDN purge.

- [ ] **Step 4: Run pipeline tests to verify pass**

Run: `cd pipeline && uv run pytest -v`
Expected: All pipeline tests PASS.

- [ ] **Step 5: Commit**

```bash
git add pipeline/
git commit -m "feat(pipeline): add CC0 museum/landscape curation, WebP transcoder, and Bunny CDN uploader"
```

---

### Task 3: Flagship Flutter App — Core Models, Catalog Repository & Minimal Taste Engine (`app-flutter/`)

**Files:**
- Create: `app-flutter/pubspec.yaml`, `app-flutter/l10n.yaml`, `app-flutter/analysis_options.yaml`
- Create: `app-flutter/lib/models/artwork.dart`
- Create: `app-flutter/lib/models/catalog.dart`
- Create: `app-flutter/lib/models/frame_settings.dart`
- Create: `app-flutter/lib/services/catalog_repository.dart`
- Create: `app-flutter/lib/services/taste_store.dart`
- Create: `app-flutter/lib/services/taste_engine.dart`
- Test: `app-flutter/test/catalog_repository_test.dart`
- Test: `app-flutter/test/taste_engine_test.dart`

**Interfaces:**
- Consumes: `app-flutter/lib/l10n/app_en.arb`, `app-flutter/lib/l10n/app_ko.arb`, `app-flutter/assets/catalog/starter-catalog.json` from Task 1.
- Produces:
  - `Artwork.fromJson(Map<String, dynamic>)` with `String? localizedLocation(String langCode)` (falls back to `en`, returns `null` if blank/absent).
  - `FrameSettings` with `rotationSeconds` (`90` default; choices `60, 120, 300, 900, 0`), `matStyle` (`darkGallery`, `warmLinen`, `fullBleed`), `locationPillMode` (`always`, `fade15s`, `off`), `localeOverride` (`String?`), `activeFeedId` (`String`, default `'for_you'`).
  - `CatalogRepository`: `Future<Catalog> loadInitial()` (instant bundled starter or cached CDN copy) and `Future<Catalog?> refreshFromCdn()` (HTTP fetch with 3s timeout, JSON validation, never throws).
  - `TasteEngine`:
    - `void recordLike(Artwork art)` (`+1.5` tags, adds to `favoriteIds`)
    - `void toggleFavorite(Artwork art)`
    - `void recordDwell(Artwork art)` (`+0.25` tags)
    - `void recordSkip(Artwork art)` (`-0.4` tags)
    - `void recordHide(Artwork art)` (`-1.2` tags, adds permanently to `hiddenIds`, removes from `favoriteIds`)
    - `void recordShown(Artwork art, {DateTime? now})`
    - `void resetTasteProfile()`
    - `Artwork? nextArtwork(List<Artwork> catalog, {required String feedId, Artwork? current})` (supports `for_you`, `favorites`, `new_to_you`, `cat:<slug>`, `inst:<slug>`)

- [ ] **Step 1: Scaffold `app-flutter/` project configuration (`pubspec.yaml`, `l10n.yaml`, `analysis_options.yaml`) and run `flutter pub get` + `flutter gen-l10n`**

Include dependencies: `flutter_localizations`, `intl`, `http`, `shared_preferences`, `qr_flutter`, `path_provider`.

- [ ] **Step 2: Write failing tests `app-flutter/test/taste_engine_test.dart` and `app-flutter/test/catalog_repository_test.dart`**

Pin exact spec rules and Review Focus #2, #3, #5:
- `test_like_dwell_skip_hide_adjust_clamped_tag_scores`: verifies exact deltas `+1.5`, `+0.25`, `-0.4`, `-1.2` and clamp bounds `[-3.0, +5.0]`.
- `test_hidden_items_never_reappear_even_when_pool_recycles`: hiding an item permanently excludes it while non-hidden seen items recycle cleanly after exhausting the rolling 40% recency window (Review Focus #3).
- `test_all_hidden_category_returns_null_without_looping`: returns `null` cleanly instead of hanging (Review Focus #3).
- `test_new_to_you_strictly_excludes_all_seen_items`: returns only unseen items.
- `test_localized_location_falls_back_to_en_and_rejects_blank`: missing `ko` returns `en`; whitespace-only location returns `null` (Review Focus #5).
- `test_catalog_repository_falls_back_on_network_error_or_corrupt_json`: mocked HTTP client returning 500 or invalid JSON cleanly returns bundled starter catalog without throwing (Review Focus #2).

- [ ] **Step 3: Run tests to verify they fail**

Run: `cd app-flutter && flutter test test/taste_engine_test.dart test/catalog_repository_test.dart`
Expected: FAIL (missing source files).

- [ ] **Step 4: Implement models (`artwork.dart`, `catalog.dart`, `frame_settings.dart`) and services (`catalog_repository.dart`, `taste_store.dart`, `taste_engine.dart`)**

- [ ] **Step 5: Run tests to verify pass**

Run: `cd app-flutter && flutter test test/taste_engine_test.dart test/catalog_repository_test.dart`
Expected: All tests PASS.

- [ ] **Step 6: Commit**

```bash
git add app-flutter/
git commit -m "feat(flutter): add catalog loader, l10n setup, and on-device taste engine"
```

---

### Task 4: Flagship Flutter App — OLED-Safe Gallery UI, Location Pill, Placard & 10-Foot Remote UX (`app-flutter/`)

**Files:**
- Create: `app-flutter/lib/services/webos_platform.dart`
- Create: `app-flutter/lib/ui/theme.dart`
- Create: `app-flutter/lib/ui/artwork_frame.dart`
- Create: `app-flutter/lib/ui/landscape_location_pill.dart`
- Create: `app-flutter/lib/ui/museum_placard.dart`
- Create: `app-flutter/lib/ui/bottom_shelf.dart`
- Create: `app-flutter/lib/ui/exit_dialog.dart`
- Create: `app-flutter/lib/ui/gallery_screen.dart`
- Create: `app-flutter/lib/main.dart`
- Test: `app-flutter/test/gallery_screen_test.dart`

**Interfaces:**
- Consumes: `Artwork`, `Catalog`, `FrameSettings`, `CatalogRepository`, `TasteEngine`, `AppLocalizations` from Task 3.
- Produces:
  - `WebOSPlatform` adapter (`enableKeepAwake()`, `detectSystemLocale()`, `exitApp()`) with method-channel hooks (`org.commonsframe.tv/webos`) for native `flutter-webos` Display/Luna plugins and clean desktop no-op fallback.
  - `CommonsFrameApp` root widget accepting injectable `CatalogRepository`, `TasteStore`, `WebOSPlatform`, and optional `ImageProviderBuilder` for fast deterministic widget testing without live network calls.

- [ ] **Step 1: Write failing widget tests `app-flutter/test/gallery_screen_test.dart`**

Pin spec UX & Review Focus #1–#5:
- `launches_straight_into_artwork_with_no_login`: first frame shows artwork and location pill when landscape has a verified location.
- `location_pill_alternates_corners_and_hides_for_non_landscapes`: advancing between landscapes alternates bottom-left and bottom-right alignment; non-landscape or blank location renders zero pill (Review Focus #1).
- `remote_ok_toggles_museum_placard_with_cc0_badge_and_hide_action`: pressing `LogicalKeyboardKey.enter` shows museum name, `CC0 Public Domain` badge, and QR widget; activating "Less like this" hides artwork and advances immediately.
- `remote_down_opens_shelf_with_16_categories_and_korean_switch`: pressing `ArrowDown` opens shelf showing all 16 categories; switching locale to `ko` updates UI labels and landscape location pill to Korean (and falls back cleanly on unsupported locale) (Review Focus #5).
- `remote_back_closes_overlays_before_exit_dialog`: `Escape`/`GoBack` closes placard/shelf first; pressing `Escape`/`GoBack` on bare canvas opens the LG-required Exit confirmation dialog (Review Focus #4).
- `rapid_next_does_not_stack_timers_and_all_hidden_shows_calm_empty_state`: rapid `ArrowRight` keeps single active rotation timer; hiding all artworks in a category renders localized empty state with a "Back to For You" button (Review Focus #3, #4).

- [ ] **Step 2: Run widget tests to verify they fail**

Run: `cd app-flutter && flutter test test/gallery_screen_test.dart`
Expected: FAIL (missing UI files).

- [ ] **Step 3: Implement `webos_platform.dart`, UI widgets (`theme.dart`, `artwork_frame.dart`, `landscape_location_pill.dart`, `museum_placard.dart`, `bottom_shelf.dart`, `exit_dialog.dart`, `gallery_screen.dart`), and `main.dart`**

Key implementation constraints pinned by spec:
- Cap `PaintingBinding.instance.imageCache.maximumSize = 20` and `maximumSizeBytes = 64 << 20` on startup (OLED multi-hour RAM safety).
- Smooth `1200ms` crossfade via `AnimatedSwitcher`.
- Dark Gallery Mat computes an OLED-safe darkened tint (`HSL` lightness clamped `<= 0.10`) from `artwork.dominantHex`.
- Failed image load calls `errorBuilder` / post-frame silent advance without recording a `skip` penalty (Review Focus #2).
- Pointer movement reveals subtle corner controls (`MouseRegion.onHover`) that auto-hide after `4s`.

- [ ] **Step 4: Run full Flutter test suite & static analysis**

Run: `cd app-flutter && flutter analyze && flutter test`
Expected: 0 analyzer issues, all tests PASS.

- [ ] **Step 5: Commit**

```bash
git add app-flutter/
git commit -m "feat(flutter): implement OLED-safe gallery UI, location pill, museum placard, and 10-foot remote UX"
```

---

### Task 5: Native `flutter-webos` Packaging, Store Icons & LG DevContainer Setup

**Files:**
- Create: `scripts/generate-icons.py`
- Create: `app-flutter/webos/appinfo.json`
- Create: `app-flutter/.devcontainer/devcontainer.json`
- Create: `scripts/build-flutter-webos-ipk.sh`
- Modify: `app-flutter/pubspec.yaml` (if asset references needed)

**Interfaces:**
- Produces:
  - Crisp, minimalist gallery-frame PNG icons (`80x80` `icon.png`, `130x130` `largeIcon.png`, `400x400` `store-icon-400.png`, `1920x1080` `splash.png`) generated cleanly into `app-flutter/webos/`, `app-webos-classic/assets/`, and `docs/lg-store/assets/`.
  - Valid `app-flutter/webos/appinfo.json` (`"id": "org.commonsframe.tv"`, `"type": "native"`, `"resolution": "1920x1080"`, `"title": "Commons Frame"`, `"version": "1.0.0"`).
  - Ready-to-run `app-flutter/.devcontainer/devcontainer.json` + `scripts/build-flutter-webos-ipk.sh` invoking LG's `lg-flutter-webos` toolchain inside Ubuntu Docker to emit an unsigned release `.ipk`.

- [ ] **Step 1: Write `scripts/generate-icons.py` and generate icon/splash PNGs**

Run: `uv run --with pillow python3 scripts/generate-icons.py`
Expected: Creates exact-dimension PNGs (`80x80`, `130x130`, `400x400`, `1920x1080`) with valid headers.

- [ ] **Step 2: Create `app-flutter/webos/appinfo.json`, `.devcontainer/devcontainer.json`, and `scripts/build-flutter-webos-ipk.sh`**

Make `scripts/build-flutter-webos-ipk.sh` executable (`chmod +x`) and include `bash -n` syntax validation plus clear error messages if `lg-flutter-webos` Docker image needs first-time pull.

- [ ] **Step 3: Verify macOS desktop build (instant local TV preview) and shell/JSON checks**

Run:
```bash
bash -n scripts/build-flutter-webos-ipk.sh
python3 -m json.tool app-flutter/webos/appinfo.json > /dev/null
cd app-flutter && flutter test && flutter build macos --debug
```
Expected: All pass cleanly (native macOS preview binary compiles!).

- [ ] **Step 4: Commit**

```bash
git add scripts/generate-icons.py scripts/build-flutter-webos-ipk.sh app-flutter/webos/ app-flutter/.devcontainer/ docs/lg-store/assets/
git commit -m "feat(webos): add flutter-webos appinfo, LG DevContainer, build script, and store icons"
```

---

### Task 6: Classic webOS Web App for Older LG TVs (webOS 6–25) (`app-webos-classic/`)

**Files:**
- Create: `app-webos-classic/appinfo.json`
- Create: `app-webos-classic/index.html`
- Create: `app-webos-classic/css/styles.css`
- Create: `app-webos-classic/js/taste-engine.js`
- Create: `app-webos-classic/js/catalog.js`
- Create: `app-webos-classic/js/qr.js`
- Create: `app-webos-classic/js/app.js`
- Create: `scripts/build-classic-ipk.sh`
- Test: `app-webos-classic/tests/taste-engine.test.js`
- Test: `app-webos-classic/tests/l10n-and-catalog.test.js`

**Interfaces:**
- Consumes: `app-webos-classic/js/l10n.generated.js` and `app-webos-classic/js/starter-catalog.generated.js` from Task 1; `app-webos-classic/assets/*.png` from Task 5.
- Produces:
  - `app-webos-classic/js/taste-engine.js`: ES2019 UMD module exporting `createTasteEngine(storage, rng)` with identical scoring/clamping/cooldown/permanent-hide behavior as Flutter's `TasteEngine`.
  - `app-webos-classic/js/catalog.js`: ES2019 UMD module exporting `loadCatalog({ cdnBaseUrl, fetchImpl, storage, starterCatalog })` with 3s timeout, JSON validation, `localStorage` caching, and graceful fallback.
  - `app-webos-classic/appinfo.json` (`"id": "org.commonsframe.tv.classic"`, `"type": "web"`, `"main": "index.html"`, `"resolution": "1920x1080"`, `"disableBackHistoryAPI": true`).
  - `scripts/build-classic-ipk.sh`: packages `app-webos-classic/` into a real installable webOS `.ipk` (`debian-binary`, `control.tar.gz`, `data.tar.gz` via `ar`—works on macOS with zero LG CLI dependency, and automatically uses `ares-package` if installed!).

- [ ] **Step 1: Write failing Node tests (`taste-engine.test.js`, `l10n-and-catalog.test.js`)**

Pin exact parity with Flutter's `TasteEngine` + Review Focus #1, #2, #3, #5:
- `like/dwell/skip/hide` deltas & `[-3.0, +5.0]` clamp.
- Permanent hide + 40% recency recycling + all-hidden returns `null`.
- `loadCatalog` falls back to starter catalog on fetch rejection or malformed JSON.
- `resolveLocale` falls back from `fr-FR` -> `en`, supports `ko-KR` -> `ko`, and `resolveLocation(art, 'ko')` falls back to `en` and returns `null` for blank locations.

- [ ] **Step 2: Run tests to verify they fail**

Run: `node --test app-webos-classic/tests/*.test.js`
Expected: FAIL with `MODULE_NOT_FOUND`.

- [ ] **Step 3: Implement `taste-engine.js`, `catalog.js`, `qr.js`, `app.js`, `styles.css`, `index.html`, `appinfo.json`, and `scripts/build-classic-ipk.sh`**

Key constraints:
- ES2019 syntax only (`const`/`let`, no optional chaining `?.` or nullish coalescing `??` so Chromium 79 on webOS 6 parses cleanly!).
- Double-buffered two-`<img>` crossfade (`1.2s` CSS opacity transition) so memory stays flat over multi-hour runs.
- Full LG remote keyCode handling (`37` Left, `38` Up, `39` Right, `40` Down, `13` OK, `461` LG Back + `27` Escape for desktop testing) + Magic Remote pointer hover.
- Configurable silent `<video>` keepalive toggle (defaults on for webOS 6–25 OLED screensaver suppression; uses tiny generated blank WebM/MP4 asset or `MediaSource`/canvas stream fallback so zero external dependency).

- [ ] **Step 4: Run Node tests and build the real `.ipk` package**

Run:
```bash
node --test app-webos-classic/tests/*.test.js
bash scripts/build-classic-ipk.sh
ls -lh dist/org.commonsframe.tv.classic_1.0.0_all.ipk
```
Expected: All Node tests PASS, and `dist/org.commonsframe.tv.classic_1.0.0_all.ipk` is produced and verified with `ar t`.

- [ ] **Step 5: Commit**

```bash
git add app-webos-classic/ scripts/build-classic-ipk.sh
git commit -m "feat(classic): add ES2019 webOS 6-25 web app, parity taste engine, and .ipk builder"
```

---

### Task 7: Launch Pack — LG Seller Lounge Docs, Privacy Policy, README & End-to-End Verification

**Files:**
- Create: `docs/lg-store/ux-scenario.md`
- Create: `docs/lg-store/privacy-policy.html`
- Create: `docs/lg-store/self-checklist.md`
- Modify: `README.md`

**Interfaces:**
- Produces:
  - Complete LG Seller Lounge QA submission documents for both `org.commonsframe.tv` (native Flutter) and `org.commonsframe.tv.classic` (classic webOS), including remote key flow diagrams, Back-key behavior, OLED safety notes, and LG R&D webOS 26 Display/keep-awake alignment notes.
  - Bilingual (`en` + `ko`) `docs/lg-store/privacy-policy.html` ready to host directly on Bunny CDN or GitHub Pages (zero personal data collected).
  - Polished root `README.md` celebrating LG's official Flutter webOS support, the public-domain museum commons, quick-start commands (macOS preview, browser preview, Bunny publish, DevContainer `.ipk`, Classic `.ipk`), and open-source licensing.

- [ ] **Step 1: Author `docs/lg-store/ux-scenario.md`, `docs/lg-store/privacy-policy.html`, `docs/lg-store/self-checklist.md`, and root `README.md`**

- [ ] **Step 2: Run full cross-repo verification suite**

Run:
```bash
uv run --with pytest pytest shared/tests/ -v
(cd pipeline && uv run pytest -v)
(cd app-flutter && flutter analyze && flutter test)
node --test app-webos-classic/tests/*.test.js
bash -n scripts/build-flutter-webos-ipk.sh && bash scripts/build-classic-ipk.sh
```
Expected: Every test suite, analyzer, and `.ipk` packaging check exits `0`.

- [ ] **Step 3: Commit**

```bash
git add docs/lg-store/ README.md
git commit -m "docs: add LG Seller Lounge submission pack, bilingual privacy policy, and launch README"
```
