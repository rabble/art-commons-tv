# Free TV Art Competitive Upgrades Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or parallel isolated git worktrees to implement Tracks 1–6 concurrently, then merge and verify on `feat/competitive-upgrades`.

**Goal:** Upgrade Art Commons TV across all TV platforms to decisively outperform paid subscription TV art apps (Samsung Art Store, LG Gallery+, Meural, Artcast, Loupe) while preserving zero accounts, zero ads, zero subscriptions, and pennies/month static + D1 Cloudflare economics.

**Architecture:**
- Every web-backed TV target (`webos`, `tizen`, `vidaa`, `vizio`, `whale`, `titan`, `tivo`, `android`, `vega`) shares `app-webos-classic/` via `platforms/build-web.mjs`, so living-room presentation, exhibitions, palettes, pairing, and 8-language UI ship across 9 TV OSes from one ES2019 source.
- Native OS idle/screensaver hooks live in `platforms/android/` (`DreamService`) and `platforms/roku/` (`RunScreenSaver()` + BrightScript feature parity).
- Catalog discovery (color palettes, 12 curated exhibitions, NASA open-access imagery) and accountless phone-to-TV pairing live on the existing Cloudflare Worker + D1 database (`cloudflare/src/`) and static `site/` pages (`site/remote.html`, `site/work.html`), requiring zero new paid infrastructure or user accounts.

**Tech Stack:** ES2019 Vanilla JS/CSS (`app-webos-classic`), Cloudflare Workers + D1 SQLite (`cloudflare`), Static HTML/JS (`site`), Java Android WebView + `DreamService` (`platforms/android`), BrightScript/SceneGraph (`platforms/roku`), Python 3 (`shared/l10n`, `pipeline`).

---

## Global Constraints

1. **ES2019 floor for TV WebViews:** Every file in `app-webos-classic/js/*.js` MUST pass `./scripts/check-es2019.sh` (LG webOS 6 / Chromium 79: no optional chaining `?.`, no nullish coalescing `??`, no `let`/`const` leaks outside IIFEs; follow existing ES5/ES2019 UMD style).
2. **Zero accounts, zero tracking, zero ads:** Pairing codes are ephemeral (30-minute TTL in D1), store no PII, and are never required to view art.
3. **Never hijack background TV audio:** Ambient audio is OFF by default and never creates an `AudioContext` unless explicitly enabled by the user. Android WebView sets `setMediaPlaybackRequiresUserGesture(true)` and never requests `AudioManager` focus.
4. **OLED burn-in safety preserved by default:** `darkGallery` remains default mat; minimal clock shifts corner/micro-offset periodically and defaults to `off`; screensaver mode honors gentle dimming.
5. **Backward compatibility:** Existing `/api/manifest`, `/api/feed`, `/api/artworks`, `settings` localStorage schema, and starter catalog fallback MUST continue working with no breaking changes for un-updated clients.
6. **Non-overlapping parallel ownership:** Tracks 1–6 work in separate git worktrees branched from `feat/competitive-upgrades`, then merge cleanly and pass the full verification suite.

## Review Focus

1. **Portrait Diptych edge cases:** What happens when only 1 portrait artwork exists in a filtered feed (e.g. Favorites with 1 portrait), or when `aspectFilter === 'widescreen'` is active? Diptych MUST gracefully fall back to single-frame layout and NEVER show the same artwork twice side-by-side.
2. **Pinned artwork persistence & missing IDs:** If a user pins an artwork whose ID is later absent from the current feed or offline starter catalog, the app MUST clear/bypass the stale pin gracefully instead of hanging on a blank screen.
3. **Pairing code abuse & expiry:** Invalid, malformed, or expired pairing codes MUST return `404`/`400` cleanly, command queues MUST cap payload size and command types strictly via allowlist, and TV polling MUST stop when unpaired/expired/hidden.
4. **Android `DreamService` CSP & query strings:** Loading `https://appassets.androidplatform.net/gallery/index.html?mode=screensaver` MUST still match main-frame allowlist and attach the strict CSP header while rejecting arbitrary URLs or path traversal.
5. **Roku `RunScreenSaver()` offline resilience & registry safety:** Roku screensaver MUST start cleanly even with zero network connectivity using bundled offline JPEGs, and MUST not crash when preferences JSON is missing or from an older version.

---

## Shared Interfaces & Canonical Keys (Locked Across All Tracks)

### Canonical New L10n UI Keys (`shared/l10n/strings.json`)

All 8 locales (`en`, `ko`, `es`, `fr`, `de`, `ja`, `pt`, `zh`) MUST include:
- **Presentation & Controls (Track 1):**
  - `mat_museum_white`, `mat_charcoal_matte`
  - `settings_diptych`, `diptych_auto`, `diptych_off`
  - `settings_night_dim`, `dim_off`, `dim_auto_dusk`, `dim_70`, `dim_45`
  - `settings_clock`, `clock_off`, `clock_minimal`
  - `settings_ambient_audio`, `audio_off`, `audio_museum_hush`, `audio_gentle_rain`
  - `settings_pin_artwork`, `pin_active`, `pin_off`
  - `toast_pinned`, `toast_unpinned`, `toast_screensaver_mode`
  - `placard_diptych_left`, `placard_diptych_right`
- **Exhibitions & Color Palettes (Track 2):**
  - `shelf_exhibitions`, `shelf_palettes`
  - `palette_warm_earth`, `palette_deep_blues`, `palette_muted_neutrals`, `palette_lush_greens`, `palette_bold_vivid`, `palette_monochrome_ink`
  - Exhibition titles (12 slugs): `exh_iconic_masterpieces`, `exh_edo_rain_mist`, `exh_parks_golden_hour`, `exh_quiet_dutch_interiors`, `exh_great_seascapes`, `exh_night_candlelight`, `exh_botanical_plates`, `exh_modern_abstraction`, `exh_sacred_architecture`, `exh_global_portraits`, `exh_winter_snow`, `exh_autumn_gold`
- **Phone Remote Pairing (Track 5):**
  - `shelf_remote`, `remote_title`, `remote_subtitle`, `remote_code_label`, `remote_scan_hint`, `remote_connected`, `remote_disconnected`, `remote_new_code`, `remote_disconnect`
- **Languages (Track 6):**
  - `language_es`, `language_fr`, `language_de`, `language_ja`, `language_pt`, `language_zh`

### Color Palette Slugs (Track 2 & Track 1)
Exact 6 slugs: `warm_earth`, `deep_blues`, `muted_neutrals`, `lush_greens`, `bold_vivid`, `monochrome_ink`.

### Pairing API Contract (Track 5)
- `POST /api/pair/create` → `{ code, expires_at, poll_interval_ms: 3000, remote_url }`
- `GET /api/pair/:code?since=<seq>` → `{ code, active: true, expires_at, commands: [{ seq, type, payload, created_at }] }`
- `POST /api/pair/:code/command` → body `{ type, payload }` where `type` ∈ `['pin_artwork', 'unpin', 'set_feed', 'set_exhibition', 'set_palette', 'set_category', 'set_settings', 'next', 'prev']`

---

## Track 1: Presentation & Living-Room Wall Engine (`app-webos-classic`)

**Branch:** `feat/cu-presentation`

**Files:**
- Create: `app-webos-classic/js/diptych.js` (ES2019 UMD: `window.CommonsDiptych`)
- Create: `app-webos-classic/js/ambient-audio.js` (ES2019 UMD: `window.CommonsAmbientAudio`)
- Modify: `app-webos-classic/index.html` (diptych slot markup, minimal clock element, ambient dim overlay, script includes)
- Modify: `app-webos-classic/css/styles.css` (realistic museum bevel/mat styles for `warmLinen`, `museumWhite`, `charcoalMatte`; diptych 2-up layout; ambient dim veil; burn-in-safe minimal clock)
- Modify: `app-webos-classic/js/app.js` (pin/hold state & Play/Pause shortcut, diptych rendering & placard support, ambient dim scheduler, burn-in-safe clock ticker, opt-in ambient audio wiring, `?mode=screensaver` query handling)
- Create/Update tests: `app-webos-classic/tests/presentation.test.js`

**Interfaces:**
- Produces:
  - `CommonsDiptych.isPortrait(artwork) -> boolean`
  - `CommonsDiptych.findPartner(primary, candidates, excludeIds) -> artwork | null`
  - `CommonsAmbientAudio.setMode(mode: 'off' | 'museum_hush' | 'gentle_rain') -> void` (strictly lazy `AudioContext`, never touches audio when `'off'`)
  - Settings keys in `commons_frame.frame_settings.v1`: `mat_style` (`darkGallery` | `warmLinen` | `museumWhite` | `charcoalMatte` | `fullBleed`), `diptych_mode` (`auto` | `off`), `night_dim` (`off` | `autoDusk` | `dim70` | `dim45`), `clock_mode` (`off` | `minimal`), `ambient_audio` (`off` | `museum_hush` | `gentle_rain`), `pinned_artwork_id` (`string | null`)

- [ ] Write unit tests in `app-webos-classic/tests/presentation.test.js` covering diptych partner selection (no self-pairing, hue/category affinity, single-item fallback), ambient dim time-of-day computation, clock corner rotation, pin persistence/stale-pin recovery, and lazy audio non-initialization when `off`.
- [ ] Implement `diptych.js`, `ambient-audio.js`, CSS styles, HTML slots, and `app.js` integration.
- [ ] Verify with `node --test app-webos-classic/tests/*.test.js` and `./scripts/check-es2019.sh`.

---

## Track 2: Curated Exhibitions, Color Palettes & NASA/Modern Curation (`shared`, `cloudflare`, `pipeline`)

**Branch:** `feat/cu-exhibitions-palettes`

**Files:**
- Create: `shared/catalog/palettes.js` (ES2019 UMD + ESM-friendly deterministic `classifyPalette(hex)` returning one of the 6 palette slugs)
- Create: `shared/catalog/exhibitions.json` (12 curated exhibitions with slug, title_key, description, cover hints, filter rules: `categories`, `institutions`, `palettes`, `tags`, `aspect`)
- Create: `cloudflare/migrations/0003_palettes.sql` (adds `palette TEXT NOT NULL DEFAULT 'muted_neutrals'` column + index `idx_artworks_palette_rand(palette, rand_key)`)
- Create: `cloudflare/src/exhibitions.js` (exports `EXHIBITIONS`, `getExhibition(slug)`, `classifyPalette(hex)`)
- Modify: `cloudflare/src/api.js` (add `GET /api/exhibitions`, support `palette=<slug>` and `exhibition=<slug>` on `GET /api/feed`, expose `counts_by_palette` on `/api/manifest`, add `GET /api/search?q=...&palette=...&category=...&institution=...&limit=...` for phone companion search)
- Create: `pipeline/src/commons_pipeline/sources/nasa.py` (NASA Images API public-domain space/earth photography adapter for modern/cosmic wall art)
- Create tests: `cloudflare/tests/exhibitions-palettes.test.mjs`, `pipeline/tests/test_nasa_source.py`

**Interfaces:**
- Produces:
  - `GET /api/exhibitions` → `{ exhibitions: [{ slug, title_key, subtitle, filter }] }`
  - `GET /api/feed?palette=warm_earth` and `GET /api/feed?exhibition=edo_rain_mist`
  - `GET /api/search?q=monet&limit=24` → `{ artworks: [...] }`
  - `classifyPalette(hex: string) -> 'warm_earth' | 'deep_blues' | 'muted_neutrals' | 'lush_greens' | 'bold_vivid' | 'monochrome_ink'`

- [ ] Write failing tests for palette classification across HSL regions, exhibition feed filtering, `/api/exhibitions`, `/api/search`, and NASA source adapter normalization.
- [ ] Implement `shared/catalog/palettes.js`, `shared/catalog/exhibitions.json`, `0003_palettes.sql`, `cloudflare/src/exhibitions.js`, `cloudflare/src/api.js`, and `nasa.py`.
- [ ] Verify with `(cd cloudflare && node --test tests/)`, `./scripts/check-es2019.sh shared/catalog/palettes.js`, and `(cd pipeline && uv run pytest tests/test_nasa_source.py -v)`.

---

## Track 3: Android TV / Google TV / Fire TV `DreamService` Screensaver (`platforms/android`)

**Branch:** `feat/cu-android-dream`

**Files:**
- Create: `platforms/android/src/main/java/org/artcommonstv/android/GalleryWebViewHost.java` (shared secure WebView builder + `WebViewClient` enforcing HTTPS `appassets.androidplatform.net`, strict CSP, `?mode=screensaver` query allowance, `setMediaPlaybackRequiresUserGesture(true)`, zero audio focus requests)
- Create: `platforms/android/src/main/java/org/artcommonstv/android/GalleryDreamService.java` (`extends DreamService`: fullscreen, interactive, `screenBright=false`, loads `index.html?mode=screensaver`, handles D-pad/Back cleanly, tears down WebView on `onDetachedFromWindow`)
- Create: `platforms/android/src/main/res/xml/gallery_dream.xml` (`<dream>` metadata)
- Modify: `platforms/android/src/main/AndroidManifest.xml` (declare `GalleryDreamService` with `BIND_DREAM_SERVICE` permission and `android.service.dreams.DreamService` intent filter)
- Modify: `platforms/android/src/main/java/org/artcommonstv/android/GalleryActivity.java` (delegate WebView creation/client to `GalleryWebViewHost`)
- Modify: `platforms/android/README.md` (document DreamService screensaver setup & verification via `adb shell settings put secure screensaver_components ...`)
- Create test: `platforms/tests/android-dream.test.mjs` (verifies manifest, dream XML, CSP, query allowlist, audio-focus safety, and compiles Java if Android SDK/javac is installed)

- [ ] Write failing verification test `platforms/tests/android-dream.test.mjs`.
- [ ] Extract `GalleryWebViewHost`, add `GalleryDreamService`, `gallery_dream.xml`, update `AndroidManifest.xml`, `GalleryActivity.java`, and `README.md`.
- [ ] Run `node --test platforms/tests/android-dream.test.mjs` and attempt Android build if SDK is present.

---

## Track 4: Roku Screensaver Entry Point & Feature Parity (`platforms/roku`)

**Branch:** `feat/cu-roku-parity`

**Files:**
- Modify: `platforms/roku/source/main.brs` (add `RunScreenSaver()` entry point launching `GalleryScene` with `screensaverMode: true`, sharing registry preferences and offline fallback)
- Modify: `platforms/roku/components/GalleryModel.brs` (add Pin/Hold state persisting across launches, palette classification helper, curated exhibitions list, night dim level, warm mat / dark mat options, minimal clock toggle)
- Modify: `platforms/roku/components/GalleryScene.xml` & `GalleryScene.brs` (support `screensaverMode`, Play/Pause remote key for Pin/Hold, dim veil overlay, minimal burn-in-safe clock label, warm linen / dark gallery mat rendering)
- Modify: `platforms/roku/components/GalleryMenu.brs` (add Exhibitions, Color Palettes, Pin/Hold, Mat Style, Night Dim, and Clock options)
- Modify: `platforms/roku/assets/strings-roku.json` & `platforms/roku/README.md`
- Update tests: `platforms/roku/tests/gallery-tests.brs`

- [ ] Add BrightScript unit tests for `RunScreenSaver` startup mode, pin/hold persistence, palette classification, exhibition filtering, and night dim/clock state.
- [ ] Implement `RunScreenSaver()` and parity features in `platforms/roku/`.
- [ ] Verify with `node platforms/roku/tests/run.mjs` and `python3 platforms/roku/tests/check-package.py`.

---

## Track 5: Accountless Phone Companion ("Send to TV") & Rich QR Artwork Cards (`cloudflare`, `site`, `app-webos-classic`)

**Branch:** `feat/cu-phone-remote`

**Files:**
- Create: `cloudflare/migrations/0004_pair_sessions.sql` (`pair_sessions` + `pair_commands` tables with `expires_at` index)
- Create: `cloudflare/src/pair.js` (`handlePairRequest(request, env, url)`: create 4-char unambiguous code, poll commands since `seq`, enqueue validated allowlisted commands, prune expired sessions)
- Modify: `cloudflare/src/worker.js` (route `/api/pair/*` without edge caching, route `/work/<id>` to `work.html` asset, route `/remote` to `remote.html` asset)
- Create: `site/remote.html` (mobile-first accountless catalog search/browse + 4-char code entry + "Show on TV" / "Pin on TV" / "Next" / "Previous" / Exhibition & Palette launchers)
- Create: `site/work.html` (rich mobile QR landing card: high-res artwork, full museum metadata, license badge, direct official museum link, "More by this artist", "Send to TV" action)
- Create: `app-webos-classic/js/remote-pair.js` (ES2019 UMD `window.CommonsRemotePair`: creates code, polls `/api/pair/:code` gently every 3s while active, dispatches validated commands, cleanly stops on disconnect/expiry)
- Create tests: `cloudflare/tests/pair.test.mjs`, `app-webos-classic/tests/remote-pair.test.js`

- [ ] Write failing tests for pairing code generation, expiry cleanup, command validation/allowlist, polling sequence tracking, and `CommonsRemotePair` lifecycle.
- [ ] Implement `0004_pair_sessions.sql`, `pair.js`, `worker.js` routing, `site/remote.html`, `site/work.html`, and `app-webos-classic/js/remote-pair.js`.
- [ ] Verify with `(cd cloudflare && node --test tests/)`, `node --test app-webos-classic/tests/remote-pair.test.js`, and `./scripts/check-es2019.sh app-webos-classic/js/remote-pair.js`.

---

## Track 6: 8-Language Multilingual UI (`en, ko, es, fr, de, ja, pt, zh`) & TV Store Submission Copy (`shared/l10n`, `docs/store-listings`)

**Branch:** `feat/cu-l10n-stores`

**Files:**
- Modify: `shared/l10n/strings.json` (add `es`, `fr`, `de`, `ja`, `pt`, `zh` locales + all canonical new UI keys listed in Shared Interfaces across all 8 locales)
- Run generator: `uv run python3 shared/l10n/generate.py` (updates `app-flutter/lib/l10n/app_*.arb` and `app-webos-classic/js/l10n.generated.js`)
- Update: `shared/tests/test_l10n_and_schema.py` (assert 8-locale completeness, zero missing keys, non-empty translations)
- Create: `docs/store-listings/README.md` + per-store submission packs (`lg-webos.md`, `samsung-tizen.md`, `google-tv-android.md`, `roku.md`, `amazon-fire-vega.md`) with review-safe positioning, privacy declarations, and localized titles/descriptions across all 8 languages.

- [ ] Add all 8 locales and new canonical UI keys to `shared/l10n/strings.json`.
- [ ] Run `uv run python3 shared/l10n/generate.py` and verify `uv run --with pytest pytest shared/tests/ -v`.
- [ ] Write complete store submission packs under `docs/store-listings/`.

---

## Final Integration & Verification Phase (Coordinator)

After Tracks 1–6 finish and pass their own tests:
1. Merge Tracks 1–6 into `feat/competitive-upgrades` cleanly.
2. Wire Track 2 (Exhibitions + Color Palettes shelf rows & `palettes.js`/`exhibitions.json` loading) and Track 5 (Phone Remote pairing shelf panel + `remote-pair.js` command handlers) and Track 6 (8-language selector in Settings) into `app-webos-classic/js/app.js` and `app-webos-classic/index.html`.
3. Update `scripts/deploy-cloudflare.sh` / `site/` copy if needed so `/remote` and `/work` deploy cleanly.
4. Rebuild all 9 web TV targets via `node platforms/build-web.mjs all`.
5. Run the complete verification suite:
   - `uv run --with pytest pytest shared/tests/ -v`
   - `(cd pipeline && uv run pytest tests/test_nasa_source.py -v)`
   - `node --test app-webos-classic/tests/*.test.js platforms/tests/*.test.mjs`
   - `./scripts/check-es2019.sh`
   - `(cd cloudflare && node --test tests/)`
   - `node platforms/roku/tests/run.mjs && python3 platforms/roku/tests/check-package.py`
6. Clean up temporary track worktrees and report full verified status.
