# Art Commons TV

**Free, ad-free, open-source public-domain art for your TV and the global cultural commons.**

Art Commons TV transforms any LG Smart TV into a quiet, living museum wall. Launch straight into full-screen CC0 and Public Domain masterpieces and wild national park landscapes with **zero accounts, zero subscriptions, zero ads, and zero always-on backend servers**.

Team device builds now extend beyond LG. Open the [TV test kit](https://artcommonstv.rabblelabs.com/test-kit/) for Android/Google TV, Fire OS, Vega, Roku, Samsung Tizen, VIDAA/HomeOS, VIZIO/SmartCast, Whale, Titan and TiVo/Vewd downloads or hosted candidates. Each entry distinguishes build, emulator and physical-device evidence. These are development builds, not approved store releases. Apple TV and casting are separate future work.

Build instructions and shared-client architecture: [platforms/README.md](platforms/README.md). With the listed native SDKs installed, run `bash scripts/build-tv-test-kit.sh`; use `--web-only` to assemble web candidates plus any already-built device packages. Output is build/team-test-kit, including the complete ZIP and SHA-256 manifest. Publish it with `bash scripts/deploy-cloudflare.sh --with-local-test-kit`. Normal website-only deploys preserve the latest published kit rather than reusing stale local artifacts.

---

## Why Art Commons TV

1. **Flagship Showcase for LG `flutter-webos` (webOS 26 Re:New+):** Built in collaboration with LG R&D to demonstrate LG's official open-source [`lg-flutter-webos`](https://github.com/lg-flutter-webos/flutter-webos) native runtime with crisp 10-foot D-pad focus ergonomics, Magic Remote pointer controls, and native Display/Luna integration.
2. **A Sustainable Gift to the Commons:** Open-source (`Apache-2.0`) and hosted for pennies a month off static **Cloudflare R2 + Workers** (`https://media.artcommonstv.rabblelabs.com`, zero egress fees — with optional Bunny CDN support), serving pre-sized WebP art and a static JSON catalog while crediting public institutions with scannable museum QR codes.
3. **Live Web Showcase & Two Dedicated LG TV Clients:**
   - **Website & Live Web Gallery:** [https://artcommonstv.rabblelabs.com](https://artcommonstv.rabblelabs.com) · Web App: [https://artcommonstv.rabblelabs.com/app](https://artcommonstv.rabblelabs.com/app) · Privacy Policy: [https://artcommonstv.rabblelabs.com/privacy-policy](https://artcommonstv.rabblelabs.com/privacy-policy)
   - **`app-flutter/` (`org.commonsframe.tv`)** — Flagship native `flutter-webos` app for **webOS 26 Re:New+** (with macOS/desktop preview).
   - **`app-webos-classic/` (`org.commonsframe.tv.classic`)** — Featherweight vanilla ES2019 HTML/CSS/JS webOS app (`type: "web"`) engineered for smooth performance on **webOS 6–25** TVs without CanvasKit/WebGL memory overhead.

---

## Public Institutions & Open-Access Collections

Every artwork in Art Commons TV is verified **CC0 1.0** or **Public Domain**, retains full institutional attribution, and links directly to its official collection record via a scannable QR code on the Museum Placard:

| Institution | Slug | License | Focus |
| :--- | :--- | :--- | :--- |
| **The Metropolitan Museum of Art** | `met` | CC0 1.0 | Paintings, Japanese woodblocks, global classics |
| **Art Institute of Chicago** | `aic` | CC0 1.0 | Impressionism, landscapes, modern & Asian art |
| **Cleveland Museum of Art** | `cma` | CC0 1.0 | European masters, East Asian ink, decorative arts |
| **National Gallery of Art** | `nga` | CC0 1.0 / PD | American & European paintings, nocturnes, botanicals |
| **Rijksmuseum** | `rijksmuseum` | Public Domain | Dutch & Flemish masters, seascapes, still lifes |
| **U.S. National Park Service** | `nps` | Public Domain | Federal park landscapes & wild nature photography |
| **Library of Congress** | `loc` | Public Domain | Ansel Adams NPS works & Carol M. Highsmith Archive |

---

## Key Features

- **Launch Straight Into Art:** Boots immediately from a bundled 203-artwork curated CC0 catalog or local cache, then refreshes asynchronously from `https://media.artcommonstv.rabblelabs.com/catalog/manifest.json` with a 3-second timeout and 3-artwork lookahead preloading.
- **16 Curated Visual Categories + 3 Smart Feeds:** `For You` (on-device taste weighted), `Favorites`, `New to You`, plus 16 categories from *Landscapes*, *National Parks & Wild Nature*, and *Night & Nocturnes* to *Japanese Woodblock Prints (Ukiyo-e)* and *Dutch & Flemish Masters*.
- **Localized Landscape Location Pill:** Displays verified depicted places (e.g., *Yosemite Valley, California* / *요세미티 밸리, 캘리포니아*) enriched via Wikidata, alternating corners with micro pixel offsets.
- **OLED Burn-In Safety by Default:** 90-second default auto-rotation, 1.2-second crossfades, OLED-safe Dark Gallery Mat (dominant-hue dark tint clamped below 10% HSL lightness), bounded decoded image caches, and LG's gallery screensaver mode (Type 3: gradual dimming and the system screensaver after 30 minutes).
- **Zero-Server On-Device Taste Engine (`TasteEngine`):** Learns locally on your TV from **Like (`Up`)**, **Dwell (`>=75%` of rotation interval)**, **Fast Skip (`<12s`)**, and **Less like this** hides—with artist diversity and 20% serendipity jitter. Resettable anytime in Settings.
- **Multilingual (`en` & `ko`) From Day One:** Canonical string catalog in `shared/l10n/strings.json` generating both Flutter `.arb` files and Classic JS bundles, using TV system CJK fonts.

### 10-Foot Remote Controls

- **`Left` / `Right`**: Previous / Next artwork
- **`Up`**: Save / Remove Favorite (heart toast + local taste boost)
- **`Down`**: Open Bottom Shelf (Feeds, 16 Categories, 7 Museums, Frame Settings, About the Commons)
- **`OK` / `Enter` / `Info`**: Toggle Museum Placard (Title, Artist, Date, Medium, Depicted Place, Collection, `CC0` / `PD` badge, QR code, and *Less like this*)
- **`Back`**: Closes open overlay → Classic TV delegates root Back to webOS; native Flutter and desktop preview use a confirmation before platform exit
- **Magic Remote Pointer**: Reveals minimal corner controls for 4 seconds on pointer movement

---

## Repository Layout

```text
art-tv-webos/
├── app-flutter/          # Flagship native flutter-webos app (org.commonsframe.tv) + DevContainer
├── app-webos-classic/    # ES2019 vanilla webOS 6–25 app (org.commonsframe.tv.classic)
├── pipeline/             # Python curation, Wikidata enrichment, WebP transcode & Bunny CDN CLI
├── shared/               # Canonical schema, starter catalog, l10n strings & generator
├── scripts/              # Icon/splash generator + .ipk packaging scripts for both clients
└── docs/lg-store/        # LG Seller Lounge UX scenario, bilingual privacy policy, checklist & assets
```

---

## Quick Start

### 1. Sync Localization & Starter Catalog

Whenever `shared/l10n/strings.json` or `shared/catalog/starter-catalog.json` changes, regenerate the Flutter ARB files and Classic JS bundles:

```bash
uv run python3 shared/l10n/generate.py
```

### 2. Preview Flagship Flutter App (macOS Desktop)

```bash
cd app-flutter
flutter pub get
flutter run -d macos
```

To point at a deployed Bunny CDN catalog:

```bash
cd app-flutter
flutter run -d macos --dart-define=COMMONS_CDN_BASE_URL=https://your-pull-zone.b-cdn.net
```

### 3. Preview Classic webOS App (Any Modern Browser)

```bash
python3 -m http.server 8080 --directory app-webos-classic
# Open http://localhost:8080 (use Arrow keys, Enter, and Escape)
```

### 4. Curate, Transcode & Publish to Bunny CDN (`pipeline/`)

```bash
cd pipeline

# 1. Fetch candidate CC0 / PD works from museums & archives
uv run commons-pipeline fetch --source all --query landscape --limit 25 --out /tmp/raw.json

# 2. Download, filter wall-worthy works, enrich Wikidata locations, and transcode 1920px/480px WebPs
uv run commons-pipeline build \
  --in /tmp/raw.json \
  --build-dir ./build \
  --cdn-base-url https://your-pull-zone.b-cdn.net \
  --wikidata

# 3. Generate a static HTML contact sheet for curator visual QA
uv run commons-pipeline contact-sheet \
  --catalog ./build/catalog/artworks-v1.json \
  --out ./build/contact-sheet.html

# 4. Upload WebPs + catalog/artworks-v1.json + catalog/manifest.json to Bunny Storage & purge CDN
BUNNY_STORAGE_ZONE=commons-frame \
BUNNY_STORAGE_ACCESS_KEY=your-storage-key \
BUNNY_CDN_BASE_URL=https://your-pull-zone.b-cdn.net \
  uv run commons-pipeline publish --build-dir ./build --version 1
```

### 4b. Scale to 100k: Bulk Pipeline → R2 → Cloudflare D1 Feed API

TV clients boot from the bundled starter catalog. They then stream 60-work pages from `GET /api/feed` (D1, indexed `rand_key` sampling) into a rolling pool of at most 300 works. Images are served from R2. Design: [`docs/superpowers/specs/2026-12-06-cloudflare-100k-scale-design.md`](docs/superpowers/specs/2026-12-06-cloudflare-100k-scale-design.md) (§7 amendments).

Every step is resumable. Progress is checkpointed in `pipeline/.cache/pipeline.sqlite`, so re-running a command after Ctrl-C picks up where it stopped.

```bash
cd pipeline
# 1. Discover candidates (CSV dumps cached under pipeline/.cache/bulk-sources)
# (loc is omitted: loc.gov answers automated clients with a Cloudflare 403 challenge)
uv run commons-pipeline harvest --sources nga,met,cma,aic,rijksmuseum,nps --max-per-source 20000
# 2. Download → curate → transcode display/thumb WebP (originals pruned as you go)
uv run commons-pipeline bulk-build --workers 8 --per-host 3
# 2b. Categorize with a vision LLM (LunaRoute glm-5.3-vision; needs LUNAROUTE_API_KEY in .env).
#     Replaces rule-classifier categories and rejects non-wall-worthy works; sync-d1 refuses
#     untagged bulk works. Eval: docs/evals/llm-tagging-2026-12-07/ (98% vs 63% primary-correct).
uv run commons-pipeline llm-tag --workers 6
# Re-review previously accepted park photos after changing the quality criteria.
# Save one UTC cutoff before starting; reuse that exact value after interruption.
# Institution filtering happens before --limit; new reviews are skipped on resume.
date -u +%Y-%m-%dT%H:%M:%SZ > .cache/nps-review-cutoff.txt # Run this line only once
uv run commons-pipeline llm-tag --institution nps --statuses transcoded \
  --retag-before "$(cat .cache/nps-review-cutoff.txt)" --workers 6
# 3. Bring the already-published 205-work catalog into the state DB
uv run commons-pipeline import-catalog --catalog https://media.artcommonstv.rabblelabs.com/catalog/artworks-v1.json
# 4. Upload WebPs to R2 (S3 API if R2_ACCOUNT_ID/R2_ACCESS_KEY_ID/R2_SECRET_ACCESS_KEY are set,
#    otherwise concurrent `wrangler r2 object put`); --prune-uploaded keeps local disk small
uv run --extra r2 commons-pipeline publish-r2 --uploader auto --workers 16 --prune-uploaded
# 5. Seed D1 in resumable 500-work SQL chunks, then recompute catalog_meta counts
uv run commons-pipeline sync-d1 --mode remote --wrangler "npx --yes wrangler@latest"
# 6. Refresh the backward-compatible v1 catalog (~500 works) for un-updated clients, then upload it
uv run commons-pipeline export-v1 --size 500 --cdn-base-url https://media.artcommonstv.rabblelabs.com
uv run --extra r2 commons-pipeline publish-r2 --with-catalog
```

Photo curation requires compelling composition, light, atmosphere or subject beauty.
Public-domain status and a national-park location are insufficient. Routine trail-condition,
maintenance, equipment and visitor snapshots are excluded; beautiful scenic trails remain
eligible. See [the curation evidence and live exclusion procedure](docs/evals/scenic-curation-2026-12-08.md).

**One-time Cloudflare setup (before the first remote sync):**

```bash
cd cloudflare
npx --yes wrangler@latest d1 create art-commons-tv-catalog   # paste database_id into wrangler.jsonc
npx --yes wrangler@latest d1 migrations apply art-commons-tv-catalog --remote
cd .. && ./scripts/deploy-cloudflare.sh                       # Worker with /api/* + /app/ gallery
```

**Local end-to-end (no remote writes):**

```bash
(cd cloudflare && npx --yes wrangler@latest d1 migrations apply art-commons-tv-catalog --local)
(cd pipeline && uv run commons-pipeline sync-d1 --mode local --include-unuploaded --wrangler "npx --yes wrangler@latest")
(cd cloudflare && npx --yes wrangler@latest dev)   # curl localhost:8787/api/manifest
```

Notes:
- Use `wrangler@latest`. The globally installed wrangler 4.50 on Node 26 applies `d1 execute --file` and then exits 1 anyway, and `sync-d1` treats that as a failed chunk.
- **Known source quirks (Dec 2026).**
  - The Library of Congress (`loc.gov`) answers automated clients with a Cloudflare bot challenge (HTTP 403), so it is left out of bulk runs.
  - The Art Institute of Chicago's IIIF server needs the `AIC-User-Agent` header and serves at most 1686px wide. The pipeline handles both.
  - Rijksmuseum harvesting runs at about 1 work/s, because each work needs 3–4 Linked Art lookups.

### 5. Build Installable LG `.ipk` Packages

**Classic webOS (`webOS 6–25`, works natively on macOS/Linux):**

```bash
./scripts/build-classic-ipk.sh
# Outputs: dist/org.commonsframe.tv.classic_1.0.0_all.ipk
```

**Flagship Native `flutter-webos` (`webOS 26 Re:New+`, via LG DevContainer):**

```bash
# Builds app-flutter/.devcontainer/Dockerfile (Ubuntu 22.04 + lg-flutter-webos + webOS NDK 11.2.0)
# and packages an unsigned native release .ipk into dist/
./scripts/build-flutter-webos-ipk.sh
```

*(Building the DevContainer passes `WEBOS_NDK_ACCEPT_EULA=1` per LG's webOS NDK setup.)*

**Regenerating TV & LG Store Icons/Splashes (optional):**

```bash
uv run --with pillow python3 scripts/generate-icons.py
```

---

## Verification & Tests

Run the full cross-repo test and analysis suite:

```bash
uv run --with pytest pytest shared/tests/ -v
(cd pipeline && uv run pytest -v -W error)
(cd app-flutter && flutter analyze && flutter test)
node --test app-webos-classic/tests/*.test.js
./scripts/check-es2019.sh
(cd cloudflare && node --test tests/)
bash -n scripts/build-flutter-webos-ipk.sh && bash scripts/build-classic-ipk.sh
```

---

## LG Seller Lounge Submission Pack

Ready-to-submit QA and store compliance materials live under [`docs/lg-store/`](docs/lg-store/):

- [`docs/lg-store/ux-scenario.md`](docs/lg-store/ux-scenario.md) — Remote mapping, `Back` key flow, OLED safety, and QA test scenarios for both apps
- [`docs/lg-store/privacy-policy.html`](docs/lg-store/privacy-policy.html) — Self-contained bilingual (`en` + `ko`) privacy policy ready for Bunny CDN or GitHub Pages
- [`docs/lg-store/self-checklist.md`](docs/lg-store/self-checklist.md) — LG Seller Lounge self-checklist and `org.commonsframe.tv/webos` R&D integration notes
- [`docs/lg-store/assets/`](docs/lg-store/assets/) — `400×400` store icon and `1920×1080` splash assets

---

## License

Project source code is licensed under the [Apache License, Version 2.0](LICENSE). All curated artworks and photographs included in the catalog are **CC0 1.0** or verified **Public Domain** with full institutional attribution.
