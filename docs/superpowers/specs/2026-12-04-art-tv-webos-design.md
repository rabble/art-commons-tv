# Commons Frame — LG webOS Art TV App Design

**Date:** 2026-12-04
**Status:** Approved (v1 Zero-Server Static CDN + Minimal In-App Taste Engine)
**Target Repo:** `/Users/rabble/code/explorations/art-tv-webos`

---

## 1. Intent & Why

Build and launch a free, ad-free, nonprofit Samsung Frame–style art display application for LG Smart TVs that celebrates the **cultural commons, public museums, and open-license technology**—giving people a calm, living gallery on their wall without subscriptions, ads, or platform lock-in.

The project serves two linked purposes:
1. **Flagship showcase for LG’s official Flutter support (`flutter-webos`):** Built in collaboration with the LG R&D team to promote LG’s new native Flutter support on webOS 26 Re:New+ TVs with a polished, open-source reference app.
2. **A lasting, ultra-cheap nonprofit gift to the commons:** Published free on the LG Content Store (and fully open-source on GitHub), crediting public museum open-access programs (CC0 / Public Domain), reaching older LG TVs via a companion classic webOS app, and running for pennies a month off **Bunny Storage + Bunny CDN** with **zero always-on backend servers**.

---

## 2. Goals, Non-Goals, and Anti-Goals

### Goals
- **Calm, zero-friction gallery experience:** Launching the app goes straight to full-screen art—no login screen, no splash-ad clutter, no subscription nags.
- **Rich Public Domain / CC0 catalog & lots of categories:** Curated, TV-worthy works from major open-access museums (The Met, Art Institute of Chicago, Cleveland Museum of Art, National Gallery of Art, Rijksmuseum) plus public-domain landscape photography (U.S. National Park Service & Library of Congress), organized across 16 visual categories and 7 institution collections.
- **Landscape location badge:** Whenever a landscape artwork or photograph with a verified depicted place is shown, display a small, tasteful label indicating where the place is (e.g., *Yosemite Valley, California* or *Giverny, France*).
- **OLED burn-in safety by default:** Automatically rotate artworks every 1–2 minutes (default 90s, user-configurable), with smooth crossfades, shifting/subtle overlays, and OLED-friendly framing.
- **Multilanguage from day one:** Full internationalization (`l10n`) across both TV apps and localized category/location metadata, launching with **English (`en`)** and **Korean (`ko`)** and structured so additional languages drop in cleanly.
- **Minimal, zero-cost in-app taste engine:** Lightweight on-device preference scoring (Favorites, permanent hides, per-tag affinity weights from Like / Dwell / Skip / Hide + cooldown recycling) behind a clean `FeedEngine` interface—no servers or databases to pay for or operate in v1.
- **Minimal-cost CDN delivery:** Pre-process and host optimized WebP images + static catalog JSON on **Bunny Storage + Bunny CDN** so the app is globally fast, reliable, never hammers museum IIIF servers, and costs pennies a month.
- **Two dedicated LG TV clients sharing one CDN catalog & l10n source:**
  - **Flagship (`app-flutter/`):** Official native `flutter-webos` `.ipk` for webOS 26 Re:New+ (plus macOS/desktop preview).
  - **Classic (`app-webos-classic/`):** Featherweight vanilla HTML/CSS/JS webOS `.ipk` (`type: "web"`) built specifically to run smoothly on older LG TVs (webOS 6–25, Chromium 79–87) without CanvasKit/WebGL memory overhead.

### Non-Goals (v1)
- No backend VPS, no PostgreSQL, and no Gorse server in v1 (deferred unless cross-household collaborative filtering is wanted later).
- No user accounts, email sign-up, passwords, or cross-device cloud sync.
- No companion mobile app or personal photo-upload workflow in v1.
- No paid tiers, commercial art licensing, DRM, or ads.
- No reliance on TV rooting or unofficial system exploits (both apps must pass standard LG Content Store QA).

### Anti-Goals (Failure Modes to Avoid)
- **Feeling like a cluttered TV streaming app** instead of a quiet framed gallery on a wall.
- **Causing OLED burn-in** via permanent high-brightness white mats, fixed high-contrast corner logos, or frozen screens.
- **Showing uncurated museum noise** (pottery shards, coins, blurry archive scans, awkwardly cropped portraits, or broken third-party museum image URLs).
- **Relying on "fair use" legally** where Public Domain / CC0 gives indisputable global publishing rights for LG Content Store review and open-source redistribution.
- **Forcing heavy Flutter CanvasKit/WebGL onto older webOS 6–22 TVs**, causing sluggish performance or OOM crashes.
- **Ongoing server ops or cloud bills** that jeopardize a free nonprofit app.
- **Broken 10-foot remote ergonomics** (D-pad focus traps, dead Back button, ignoring Magic Remote pointer/hover, or memory leaks over 8+ hour viewing sessions).

---

## 3. Platform & Operational Constraints

### LG webOS Platform Split
- **Flagship native Flutter (`lg-flutter-webos`):**
  - Targets **webOS 26 Re:New and later** (`github.com/lg-flutter-webos` is publicly available).
  - Cross-compiles on Ubuntu Linux (22.04/24.04/26.04); on macOS, UI iteration runs natively on macOS/desktop Flutter and `.ipk` builds run inside LG’s official `lg-flutter-webos/devcontainer` Docker container.
  - Uses official webOS plugins (Display API, Luna Service, App Manager) and Flutter `Focus`/D-pad + Magic Remote pointer support.
- **Classic webOS web app (`app-webos-classic/`):**
  - Targets **webOS 6–25** (`type: "web"`, standard `webOSTV.js`).
  - Zero runtime frameworks or WASM/WebGL bloat—plain ES2019-compatible JS + CSS transitions so Chromium 79–87 TVs stay fast and well under TV RAM limits.
- **Display resolution & RAM:** webOS UI planes render at `1920×1080` and hardware-upscale cleanly to 4K panels. Pre-sized `1920px` WebP keeps TV memory bounded and transitions instantaneous.
- **Screensaver suppression (critical on LG OLEDs):** webOS activates LG’s built-in screensaver after ~2–5 minutes of static content unless suppressed.
  - *Flagship Flutter build:* Coordinate with LG R&D on the sanctioned webOS 26 Display/Luna keep-awake API.
  - *Classic web build:* Configurable silent looping `<video>` keepalive (toggleable via settings/build flag for LG Store QA flexibility).
- **LG Seller Lounge (Content Store) QA requirements (both apps):**
  - Full D-pad navigation + Magic Remote pointer support.
  - Predictable `Back` button behavior (close overlay -> show exit confirmation on root canvas).
  - Stable memory profile across multi-hour runs (strict image cache ceiling & cleanup).
  - Submission pack: unsigned `.ipk`, store icons/screenshots, Privacy Policy URL (trivial since zero personal data leaves the TV!), UX Scenario document, and latest LG Self-Checklist.

### Licensing & Commons Integrity
- Every included artwork must be **CC0 1.0** or verified **Public Domain**.
- Every record retains `source_institution`, `license`, `attribution_text`, and `source_url` so viewers can explore and credit the originating museum or public archive.
- All project code is open-source (Apache-2.0).

### Nonprofit Cost Envelope
- **Bunny Storage + Bunny CDN only:** ~3,000–5,000 pre-resized WebP artworks (~1.5–3 GB storage) + static `catalog/artworks-v1.json` = **~$1/month minimum** on Bunny, zero VPS bills, zero database maintenance, zero uptime anxiety.

---

## 4. Approaches Considered

| Approach | Summary | Tradeoffs | Decision |
| :--- | :--- | :--- | :--- |
| **A. Curated Bunny CDN Catalog + Thin Gorse API** | Bunny CDN images/catalog + VPS running Gorse + Postgres + thin API. | Multi-household collaborative filtering—but adds VPS cost, DB ops, monitoring, and privacy policy complexity. | Deferred (optional Phase 2) |
| **B. Curated Bunny CDN Catalog + Minimal In-App Taste Engine** | Static curated catalog JSON + pre-sized WebP images on Bunny CDN; lightweight on-device affinity scoring (`Like`/`Dwell`/`Skip`/`Hide` + cooldown recycling) inside both TV apps. | Literally pennies/month, zero servers to maintain, instant zero-PII LG Store privacy compliance, fastest path to launch. No cross-household collaborative filtering in v1. | **Selected** |
| **C. Live Museum API Indexing + Bunny Pull Zone** | Query raw museum APIs dynamically via Bunny Pull Zone. | Noisy raw museum objects, broken crops, unreliable landscape locations, fragile museum rate limits. | Rejected |

**Why Approach B won for launch:** Keeping operating cost near zero is critical for a sustainable nonprofit app. Bunny CDN + a clean static catalog + a minimal on-device taste engine launches fast, never goes down, collects zero user data, and leaves a clean `FeedEngine` boundary if collaborative Gorse recommendations are ever added later.

**Client architecture decision (Two Apps):** Instead of forcing modern Flutter Web (CanvasKit/WebGL) onto older Chromium 79–87 LG TVs, we ship **two clean TV clients** sharing one Bunny CDN catalog and one localization source:
1. `app-flutter/` — Flagship native `flutter-webos` app for webOS 26 Re:New+ (plus macOS/desktop preview).
2. `app-webos-classic/` — Featherweight vanilla HTML/CSS/JS webOS app for webOS 6–25.

---

## 5. System Architecture & Product Decisions

### 5.1 Repository Structure
Single open-source monorepo:
- `app-flutter/` — Flagship Flutter app targeting native `flutter-webos` (webOS 26 Re:New+) + macOS/desktop preview.
- `app-webos-classic/` — Lightweight vanilla HTML/CSS/JS webOS `type: "web"` app for webOS 6–25.
- `shared/l10n/` — Canonical UI string catalog (`en`, `ko`, extensible) with a generator script emitting Flutter `.arb` files and Classic JSON bundles so both apps stay 100% in sync.
- `pipeline/` — Reproducible Python CLI to ingest CC0 collections, filter & visually QA artworks, enrich categories and multilingual landscape locations, transcode WebP assets, and upload images + `catalog/artworks-v1.json` to Bunny Storage/CDN.
- `docs/` — Architecture specs, LG Seller Lounge UX Scenario, Self-Checklist notes, and Privacy Policy page (hostable right on Bunny CDN or GitHub Pages).

### 5.2 TV Viewing Experience & UI (`app-flutter/` & `app-webos-classic/`)

Both clients implement the exact same calm 10-foot experience:
- **Launch straight into art:** Opening the app immediately resumes the viewer's last feed (default: **For You**) with zero login or splash clutter. Bundles a small built-in seed catalog (so even a fresh offline launch or dev demo looks gorgeous immediately) and refreshes seamlessly from Bunny CDN `catalog/manifest.json`.
- **Rotation & OLED Burn-In Safety:**
  - Auto-rotate artworks every **1–2 minutes** by default (default **90 seconds**, configurable to 1 min / 2 min / 5 min / 15 min / Pause).
  - Smooth **1.2-second crossfade** transitions; pre-load next 2 artworks ahead of time; bounded image cache so multi-hour runs never leak RAM.
- **Framing & Aspect Ratios:**
  - Widescreen works (~16:9 / 3:2) display **full-bleed edge-to-edge**.
  - 4:3 and portrait paintings default to an **OLED-safe Dark Gallery Mat** (deep charcoal/adaptive dark tint derived from the painting's dominant palette—never blinding static pure white—with optional Warm Linen Mat or Fill-Screen toggle).
- **Landscape Location Pill:**
  - Whenever an artwork has a verified `depicted_location` (e.g., `Yosemite Valley, California` / `요세미티 밸리, 캘리포니아`), display a small, quiet translucent dark pill with a minimal location pin and localized place name.
  - Alternates bottom-left / bottom-right corner with slight pixel-offset variation between artworks for OLED safety; configurable in Settings (`Always on landscapes` [default] / `Fade after 15s` / `Off`).
- **Museum Placard & Commons Attribution:**
  - Hidden during normal viewing so the TV feels like framed art on the wall.
  - Pressing `OK` / `Info` toggles a clean gallery placard showing: Title, Artist, Year, Medium, Depicted Location (if any), **Museum / Archive name**, **`CC0 Public Domain`** commons badge, a "Less like this" (`hide`) action, and a QR code linking directly to the official museum record.
- **Rich Category Taxonomy (16 Visual Themes + 7 Commons Institutions):**
  - *Smart Feeds:* **For You** (in-app taste weighted), **Favorites**, **New to You** (strictly unseen).
  - *Visual & Theme Categories (16):*
    1. **Landscapes**
    2. **National Parks & Wild Nature**
    3. **Seascapes & Oceans**
    4. **Skies, Clouds & Sunsets**
    5. **Night & Nocturnes**
    6. **Impressionism**
    7. **Japanese Woodblock Prints (Ukiyo-e)**
    8. **East Asian Ink & Scrolls**
    9. **Dutch & Flemish Masters**
    10. **Renaissance & Classical**
    11. **Architecture & Historic Cities**
    12. **Botanical & Floral**
    13. **Animals & Wildlife**
    14. **Still Life**
    15. **Abstract, Modern & Geometric**
    16. **Portraits & Figures**
  - *Browse by Commons Institution:* **The Met**, **Art Institute of Chicago**, **Cleveland Museum of Art**, **National Gallery of Art**, **Rijksmuseum**, **U.S. National Park Service**, **Library of Congress**.
- **Multilanguage (`l10n`):**
  - Launches with **English (`en`)** and **Korean (`ko`)** fully translated (UI strings, all 16 categories, institutions, settings, and localized Wikidata place names where available, falling back cleanly to English).
  - Auto-detects TV system language on startup with a manual Language selector in Settings.
  - Uses TV system CJK fonts so neither `.ipk` is bloated by multi-megabyte bundled fonts.
- **10-Foot Remote Controls:**
  - `Left` / `Right`: Previous / Next artwork.
  - `Up`: **Like / Heart** (saves to Favorites + boosts artwork tags in local taste profile; brief subtle heart feedback).
  - `Down`: Opens quiet bottom shelf (Categories, Museums, Favorites, Frame Settings, Language, About the Commons).
  - `OK` / `Enter`: Toggle Museum Placard (including "Less like this").
  - `Back`: Closes any open overlay/shelf; on bare canvas, opens a clean Exit confirmation dialog (LG QA requirement).
  - **Magic Remote:** Pointer movement gently reveals minimal hoverable corner controls that auto-hide after 4 seconds of stillness.

### 5.3 Minimal In-App Taste Engine (`FeedEngine`)
Implemented cleanly with identical deterministic logic in both `app-flutter/` and `app-webos-classic/`, persisted locally on the TV (`shared_preferences` / `localStorage`):
- **State stored locally (zero network calls, zero PII):**
  - `favoriteIds`: Set of liked artwork IDs.
  - `hiddenIds`: Permanent set of hidden artwork IDs ("Less like this") — never shown again unless user resets taste profile.
  - `recentSeen`: Map of `artworkId -> timestamp` (recycled cleanly once cooldown passes or pool runs low; `New to You` strictly excludes all seen IDs).
  - `tagScores`: Map of `tag -> double` (clamped `[-3.0, +5.0]`) covering category, artist, era, mood, and museum tags:
    - `Like` (`Up`): `+1.5` to item tags, adds to `favoriteIds`.
    - `Dwell` (viewed ≥75% of interval without manual skip): `+0.25` to item tags.
    - `Skip` (manual Next within 12s): `-0.4` to item tags.
    - `Hide` ("Less like this"): `-1.2` to item tags, adds permanently to `hiddenIds`.
- **Feed Ranking (`For You` and category feeds):**
  - Filters out `hiddenIds` and recently-shown works within a rolling recency window (e.g., last 40% of active category pool so nothing repeats back-to-back, while cycling smoothly over long sessions).
  - Scores remaining candidates by average tag affinity + small diversity bonus (avoiding back-to-back identical artists) + mild exploration jitter (20% serendipity so taste never gets trapped in a tiny bubble).
  - Settings include **Reset Taste Profile** to wipe local scores/hides cleanly.

### 5.4 Curated Catalog & Bunny CDN Pipeline (`pipeline/`)
- **CC0 / Public Domain Sources:**
  - Fine Art Museums (CC0): **The Met**, **Art Institute of Chicago**, **Cleveland Museum of Art**, **National Gallery of Art**, **Rijksmuseum**.
  - Public Domain Landscape Photography: **U.S. National Park Service** (federal PD park assets) & **Library of Congress** (Carol M. Highsmith Archive & Ansel Adams NPS collection).
- **Curation, Tagging & Location Enrichment:**
  - **Stage 1 (Deterministic ETL):** Pull CC0 records via official APIs/CSVs; filter paintings, prints, drawings, woodblocks, and verified PD landscape photos; require ≥1600px long edge; exclude coins, ceramics, armor, furniture, and text-only scans; extract aspect class, dominant palette hex + mood (`warm`, `cool`, `moody`, `bright`), and map museum subjects/styles to our 16 categories.
  - **Stage 2 (Landscape Location Verification + Optional Cached VLM Pass):** Extract depicted places from museum fields + Wikidata (`P180` / `P1071` with `en` & `ko` labels); optionally run a cheap cached VLM visual-QA/tagging pass to verify geographic locations and catch visual themes like *Night & Nocturnes*.
  - **Stage 3 (Spot-Check Contact Sheet):** Generate a local static HTML contact sheet grouped by category & landscape location for quick curator inspection before upload.
  - **Stage 4 (WebP Transcode & Bunny Upload):**
    - `art/{id}/display.webp` (max `1920px` long edge, quality 84, sRGB, ~150–400 KB).
    - `art/{id}/thumb.webp` (`480px` wide for category/favorites shelves).
    - `catalog/manifest.json` + `catalog/artworks-v1.json` uploaded directly to **Bunny Storage** via Bunny Storage HTTP API (and CDN purge on publish).

### 5.5 Launch & LG Seller Lounge Readiness
- Build a working end-to-end launchable package right in Phase 1:
  1. Complete `shared/l10n/` (`en` + `ko`) and generator.
  2. Complete `pipeline/` with live connectors, WebP transcoder, HTML contact sheet, Bunny Storage uploader, and a real initial curated catalog ready to push to Bunny CDN (plus an embedded starter sample for instant local dev/offline boot).
  3. Complete flagship `app-flutter/` (runs natively on macOS today + LG `flutter-webos` DevContainer build config for webOS 26 `.ipk`).
  4. Complete `app-webos-classic/` (runs in any browser today + standard webOS `type: "web"` `.ipk` build for webOS 6–25).
  5. Complete LG Seller Lounge submission docs (`docs/lg-store/ux-scenario.md`, `docs/lg-store/privacy-policy.html`, `docs/lg-store/self-checklist.md`) + clean README celebrating LG Flutter + the cultural commons.
