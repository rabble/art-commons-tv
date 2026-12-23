# Art Commons TV — Cross-Store Submission Pack

This directory contains review-safe, submission-ready app store copy, metadata, privacy declarations, partner onboarding checklists, and QA reviewer notes for **Art Commons TV** across **11 Smart TV, OEM, and set-top box platform packs**, backed by **75 UI languages** (with native OS auto-detection and full 5-script RTL support) and **25 world museums and cultural archives**.

### Strategy, Rights & Partner Companion Docs
- [`BUSINESS-PLAYBOOK.md`](BUSINESS-PLAYBOOK.md) — Distribution strategy, platform launch wave ordering, cost & operations playbook.
- [`CONTENT-RIGHTS-DECLARATION.md`](CONTENT-RIGHTS-DECLARATION.md) — Public-domain, CC0, open-access museum licensing, and provenance verification package for store legal reviewers.
- [`PARTNER-OUTREACH.md`](PARTNER-OUTREACH.md) — OEM partner contact templates, intake scripts, and outreach tracker for Tier-2 and Phase 2 ecosystems.

---

## 1. Cross-Store Positioning Strategy

### Core Framing: The Global Cultural Commons
Art Commons TV is positioned across every TV app store as a **public-interest cultural gallery** — bringing verified open-access and public-domain art, prints, photography, and natural heritage from **25 world museums and archives** directly to living-room screens.

### Value Proposition (Review-Safe)
Emphasize these concrete user benefits positively in every listing:
- **Completely Free Forever:** No subscription, no paywall, no trial, no in-app purchases.
- **No Account Required:** Launches straight into full-screen artwork with zero sign-in walls.
- **No Ads, No Tracking:** Zero third-party ad SDKs, zero analytics trackers, on-device preferences only.
- **25 Museums & Archives with Verified Provenance:** Every artwork includes a Museum Placard with title, artist, date, medium, collection, license badge (`CC0` / `Public Domain` / open-access CC), and a scannable QR code linking to the official museum record. Institutions span The Metropolitan Museum of Art, Rijksmuseum, National Gallery of Art, Art Institute of Chicago, Cleveland Museum of Art, Smithsonian Open Access, Harvard Art Museums, Victoria and Albert Museum, SMK — National Gallery of Denmark, Europeana, National Museum of Korea, Tokyo & Kyoto National Museums, National Palace Museum (Taipei), The Palace Museum (Beijing), National Museum New Delhi, Museum of Islamic Art & Persian Archives, Museo Nacional de Arte (Mexico), Pinacoteca de São Paulo, Museo Nacional de Bellas Artes (Argentina), Auckland Art Gallery & Te Papa Tongarewa (NZ), African Art & Heritage Collections, U.S. National Park Service, Library of Congress, and Wikimedia Commons Featured Gallery.
- **Living-Room Presentation Craft:** **12 Curated Exhibitions**, **6 Color Palettes** to match room decor, **5 Museum Mat Styles** (Dark Gallery, Warm Linen, Museum White, Charcoal Matte, Fill Screen), **Auto-Diptych** side-by-side portrait pairing, **Pin/Hold** (`Play/Pause`), evening dimming (`Auto at Dusk`, `70%`, `45%`), optional burn-in-safe ambient clock, and opt-in ambient soundscapes (strictly off by default).
- **Accountless Phone Remote:** Optional 4-character pairing code lets anyone search the catalog from their phone browser (`https://artcommonstv.rabblelabs.com/remote`) and send or pin artworks to the TV — no mobile app install or account needed.
- **75 Languages with Native OS Auto-Detection & RTL:** Automatically adapts to the TV's system language across 75 languages — including **5 full Right-to-Left (RTL) scripts** (Arabic, Hebrew, Persian, Urdu, Pashto) — with manual override in Frame Settings.
- **Native TV Screensavers Where Supported:** Built-in `DreamService` screensaver on Android TV / Google TV, native `RunScreenSaver()` on Roku, and official `screenSaverProperties.preferredType = 3` / `useGalleryMode = true` on LG webOS.

### Editorial & Store-Review Guardrails
1. **Never name competing or OEM-owned art services in store listings.** Do not reference paid TV art subscriptions, OEM gallery add-ons, or hardware-exclusive frame brands in titles, subtitles, descriptions, keywords, or screenshots. Store reviewers reject competitive disparagement and trademark references.
2. **Never claim guaranteed burn-in immunity.** Describe our OLED-considerate defaults accurately (dark gallery mat by default, regular artwork rotation, micro-shifting overlays, full compliance with the TV OS screensaver and dimming policy).
3. **Never promise unauthorized audio or keep-awake overrides.** Ambient sound is strictly off by default and never interrupts system audio unless explicitly enabled by the user. Apps respect the TV's native sleep and screensaver policies.
4. **Be transparent about hardware verification status.** These documents contain submission copy and technical compliance mappings; final portal forms must be populated with real physical-device QA evidence from the release build.

---

## 2. Canonical Publisher & App Metadata

| Field | Value |
| :--- | :--- |
| **Canonical App Name** | Art Commons TV |
| **Publisher / Legal Entity** | Rabble Labs Limited |
| **Localized Brand Titles** | `Art Commons TV` (Latin/global) · `아트 커먼즈 TV` (`ko`) · `アート・コモンズ TV` (`ja`) · `艺术公地 TV` (`zh`) · `藝術公地 TV` (`zh_TW`) |
| **Primary Category** | Lifestyle / Entertainment / Art & Culture (varies by storefront) |
| **Price / Monetization** | Free · No In-App Purchases · No Ads · No Subscriptions |
| **Content / Age Rating** | Everyone / All Ages (IARC 3+ / PEGI 3 / USK 0 / E) — museum fine art & nature photography |
| **Website** | `https://artcommonstv.rabblelabs.com` |
| **Live Web Gallery** | `https://artcommonstv.rabblelabs.com/app` |
| **Phone Remote Companion** | `https://artcommonstv.rabblelabs.com/remote` |
| **Privacy Policy URL** | `https://artcommonstv.rabblelabs.com/privacy-policy` |
| **Support Email** | `commons@commonsframe.org` |
| **Open-Source License** | Apache-2.0 |
| **Museums & Archives** | **25 institutions** (200+ bundled offline starter works + live HTTPS catalog) |
| **Supported UI Languages (75)** | 8 core inline locales (`en`, `ko`, `es`, `fr`, `de`, `ja`, `pt`, `zh`) + 67 packaged locales (`zh_TW`, `it`, `nl`, `sv`, `da`, `nb`, `fi`, `is`, `ca`, `eu`, `gl`, `cy`, `pl`, `cs`, `sk`, `hu`, `ro`, `bg`, `el`, `hr`, `sr`, `sl`, `bs`, `sq`, `ru`, `uk`, `be`, `lt`, `lv`, `et`, `mk`, `ka`, `hy`, `az`, `kk`, `uz`, `tr`, `ar`, `he`, `fa`, `ur`, `ps`, `af`, `sw`, `am`, `zu`, `hi`, `bn`, `pa`, `mr`, `gu`, `ta`, `te`, `kn`, `ml`, `si`, `ne`, `vi`, `th`, `id`, `ms`, `fil`, `my`, `km`, `lo`, `mn`, `ga`), including **5 RTL scripts** (`ar`, `he`, `fa`, `ur`, `ps`) with native OS auto-detection. |

---

## 3. Storefront Matrix (All 11 Platform Packs)

### Tier-1 Major TV App Stores

| Storefront | Pack | Package / App ID(s) | Runtime & OS Floor | Locale Bridge & Screensaver Integration |
| :--- | :--- | :--- | :--- | :--- |
| **LG Seller Lounge (webOS)** | [`lg-webos.md`](lg-webos.md) | `org.commonsframe.tv.classic` (webOS 6–25+, submit first)<br>`org.commonsframe.tv` (webOS 26 Re:New+) | ES2019 Web App `.ipk` (Classic)<br>Native `flutter-webos` `.ipk` (webOS 26+) | `getSystemSettings` (`localeInfo`) + `screenSaverProperties.preferredType = 3`, `useGalleryMode = true` |
| **Samsung Seller Office (Tizen)** | [`samsung-tizen.md`](samsung-tizen.md) | `ArtCommTV1.ArtCommonsTV` | Signed Tizen Web Widget (`.wgt`), Tizen 6.0+ (`tv-samsung`) | `tizen.systeminfo` (`LOCALE`) auto-detection; respects native TV screensaver & eco timers |
| **Google Play (Android TV / Google TV)** | [`google-tv-android.md`](google-tv-android.md) | `org.artcommonstv.android` | Zero-GMS Android APK / AAB, API 24+ (Leanback + WebView). Also covers **NVIDIA Shield, Chromecast with Google TV, `onn.` Google TV, Sony Bravia, TCL, Xiaomi TV Box**. | Native Android `LocaleList` bridge + native TV `DreamService` (`GalleryDreamService`) |
| **Roku Channel Store** | [`roku.md`](roku.md) | Roku Channel Package (`.pkg`) | Native BrightScript / SceneGraph (`rsg_version=1.2`), Roku OS 9.4+ | `roDeviceInfo.GetCurrentLocale()` + 75 packaged JSON packs + native `RunScreenSaver()` |
| **Amazon Appstore (Fire TV & Vega OS)** | [`amazon-fire-vega.md`](amazon-fire-vega.md) | `org.artcommonstv.android` (Fire OS 6+)<br>`org.commonsframe.tv.vega.main` (Vega OS 2.0) | Zero-GMS Android APK (Fire OS) & React Native for Vega `.vpkg` (`aarch64` / `armv7` / `x86_64`) | Native `LocaleList` (Fire OS) / browser locale (Vega); respects native sleep & screensaver policies |

### Tier-2 OEM Smart TV Ecosystems

| Storefront / OEM | Pack | Artifact / Target | Runtime & SDK Notes | Partner Route |
| :--- | :--- | :--- | :--- | :--- |
| **VIZIO OS / SmartCast & `onn.` (VIZIO OS)** | [`vizio-smartcast.md`](vizio-smartcast.md) | `art-commons-tv-vizio.zip` (`vizio`) | Hosted HTTPS CastOS HTML5 viewer (no APK sideload); TV Labs SmartCast smoke runner | VIZIO Content Partners + Airtable App Intake + SmartCast Companion SDK |
| **Whale TV (Whale OS 10 & Earlier)** | [`whale-tv.md`](whale-tv.md) | `art-commons-tv-android.apk` (Whale OS 10) + `art-commons-tv-whale.zip` (Earlier HTML5) | Zero-GMS Android 13 ARM APK (`WhaleTV` T962D4/T950D4) + hosted HTML5 viewer | `developer.whaletv.com` Partner Portal (zero ad/login friction) |
| **Titan OS (Philips / JVC EU)** | [`titan-os.md`](titan-os.md) | `art-commons-tv-titan.zip` (`titan`) | Hosted HTTPS viewer bundling pinned `@titan-os/sdk 1.14.0` (Apache-2.0) for Back key & native TTS | `docs.titanos.tv/publishing` (Free / Non-Commercial model) |
| **VIDAA / HomeOS (Hisense & Toshiba)** | [`vidaa-hisense.md`](vidaa-hisense.md) | `art-commons-tv-vidaa.zip` (`vidaa`) | Hosted HTTPS ES2019 viewer (Chromium parity with Classic webOS; requires VIDAA firmware pass) | `developer.vidaa.com` Partner Portal |
| **TiVo OS with Vewd Core (Xperi)** | [`tivo-vewd.md`](tivo-vewd.md) | `art-commons-tv-tivo.zip` (`tivo`) | Static HTTPS hosted ZIP with runtime `VK_*` key constants; verified for 720p & 1080p | Xperi Developer Support (`developers.tivo.com`) |

### Set-Top Boxes & Phase 2 Platforms

| Platforms Covered | Pack | Status & Strategy |
| :--- | :--- | :--- |
| **Google TV Set-Top Boxes (Already Covered)** + **Apple TV / tvOS**, **Comcast Entertainment OS (Xumo / Sky)**, **Xbox**, **PlayStation** | [`apple-tv-and-settop.md`](apple-tv-and-settop.md) | Confirms NVIDIA Shield, Chromecast/Google TV Streamer, `onn.` Google TV, Bravia, TCL, Xiaomi are covered by Google Play TV; details native Swift/tvOS + Top Shelf + Privacy Nutrition Label ("Data Not Collected"), Comcast HTML5 onboarding, Xbox UWP/WebView, and PlayStation Partners. |

---

## 4. Screenshot & Visual Asset Caption Plan

Capture all screenshots at native **1920×1080 (16:9 PNG/JPEG)** with clean 10-foot TV safe margins (5% title-safe inset). Avoid overlaying store-specific badges or naming other services.

| Slot | Screen Shown | Purpose | Recommended Caption (EN) |
| :--- | :--- | :--- | :--- |
| **1. Hero Wall** | Full-bleed 16:9 widescreen masterpiece (e.g., Monet or Yosemite) with subtle bottom-corner location pill | Instant aesthetic impact; shows zero clutter | *Turn your TV into a quiet, free museum wall.* |
| **2. Auto-Diptych & Museum Mat** | Two harmonizing portrait artworks framed side-by-side in Warm Linen or Museum White mat | Showcases signature presentation craft | *Automatic portrait diptychs and museum-grade mats.* |
| **3. 12 Exhibitions & 6 Color Palettes** | Bottom shelf open showing 12 Curated Exhibitions and 6 Color Palette chips | Highlights discovery & interior-decor matching | *Browse 12 exhibitions or match art to your room's palette.* |
| **4. Museum Placard & QR Provenance** | Artwork placard overlay showing artist, year, medium, institution from 25 museums, `CC0 Public Domain` badge, and scannable QR code | Proves authentic public-domain museum sourcing | *Verified works from 25 museums with QR provenance links.* |
| **5. Accountless Phone Remote** | Phone Remote panel on TV showing 4-character pairing code + QR code | Highlights effortless search & "Send to TV" without accounts | *Search and send artworks from your phone — no account required.* |
| **6. Frame Settings & 75 Languages** | Frame Settings row displaying Mat Style, Pin/Hold, Evening Dimming, Ambient Clock, and 75-language selector | Demonstrates living-room comfort & global accessibility | *Evening dimming, subtle clock, and 75 languages — always free.* |

### Icon & Banner Checklist
- **LG webOS:** 80×80 (`icon.png`), 130×130 (`largeIcon.png`), 1920×1080 splash, Seller Lounge 400×400 app icon.
- **Samsung Tizen:** 512×423 / 1920×1080 TV banner & 512×512 PNG icon.
- **Google Play TV & Whale OS 10:** 512×512 hi-res icon, 1024×500 feature graphic, 320×180 (`xhdpi`) Android TV launcher banner.
- **Roku:** 540×405 Channel Store poster (HD), 290×218 (SD), 1920×1080 FHD splash.
- **Amazon Fire TV / Vega:** 1280×720 / 1920×1080 background image, 512×512 & 114×114 icons.
- **VIZIO / Titan / VIDAA / TiVo:** 1920×1080 16:9 hero banner & screenshots, 512×512 transparent/opaque app tile (confirm exact partner tile dimensions upon portal onboarding).
- **Apple TV (Phase 2):** Layered Parallax `.lsr` icon (400×240 / 1280×768), Top Shelf banner (1920×720 / 2320×720), 4K/1080p screenshots.

---

## 5. Cross-Store Privacy & Data Safety Matrix

Art Commons TV is built on a **privacy-by-architecture** design. Use this matrix to answer privacy questionnaires consistently across every developer portal (including Google Play Data Safety and Apple Privacy Nutrition Label = **Data Not Collected**).

| Question / Category | Answer for Art Commons TV | Technical Basis |
| :--- | :--- | :--- |
| **User Accounts / Login** | **None** | No registration, no OAuth, no email or phone collection. |
| **Personal Data Collected** | **None** | Zero name, email, location, device ID, advertising ID, or voice data collected. |
| **Third-Party Ad / Analytics SDKs** | **None** | Zero tracking pixels, zero crash-telemetry SDKs, zero ad networks. |
| **Data Shared with Third Parties** | **None** | No user data is sold, shared, or transferred to third parties. |
| **Local On-Device Storage** | **Yes (local only)** | Favorites, pinned artwork, hidden works, taste weights, language, and frame settings stay exclusively in TV local storage (`localStorage`, `SharedPreferences`, or Roku Registry) and can be reset anytime in Settings. |
| **Network Traffic (Read-Only Media)** | **HTTPS only** | Fetches public JSON catalog feeds and WebP/JPEG artwork images from `https://media.artcommonstv.rabblelabs.com` (TLS encrypted). |
| **Optional Phone Remote Pairing** | **Ephemeral, anonymous, opt-in** | Only when a user opens *Phone Remote* does the TV request a temporary 4-character pairing code from `/api/pair/create`. Sessions store zero PII and auto-expire after **30 minutes**. |
| **Outbound QR Links** | **User-initiated on phone** | Scanning a Museum Placard QR opens the museum's official page or `/work/<id>` on the user's phone browser under that site's privacy policy. |
| **Children's Privacy (COPPA / GDPR-K)** | **Safe for general audiences** | Collects zero personal data from any user of any age; serves verified museum fine art and nature collections. |
| **Privacy Policy URL** | `https://artcommonstv.rabblelabs.com/privacy-policy` | Publicly accessible multilingual privacy notice. |

---

## 6. Reproducible Release Build Commands & Apple TV (tvOS)

- **Native Apple TV (tvOS 17+) SwiftUI App:** `platforms/apple-tv/ArtCommonsTV.xcodeproj` (see [apple-tv.md](apple-tv.md) and `python3 scripts/build-apple-tv.py`).

```bash
# 1. Regenerate app icons, launcher banners and splash screens, then all store graphics
uv run --with pillow --with numpy python3 scripts/render-logo-mark.py
uv run --with pillow python3 scripts/generate-icons.py
uv run --with pillow python3 scripts/generate-store-assets.py --listings

# 2. LG webOS Classic IPK (official LG ares-package)
npm exec --yes --package @webos-tools/cli -- bash scripts/build-classic-ipk.sh

# 3. Android TV Release APK (Amazon Fire TV) + Release AAB (Google Play)
./scripts/build-android-release.sh --version-code 3 --version-name 1.0.2

# 3b. Automated Google Play Build + Publish (auto-bumps versionCode via Play Developer API)
uv run --with google-api-python-client --with google-auth python3 scripts/publish-google-play.py --build --version-name 1.0.3 --notes "Release notes"

# 4. Roku Channel ZIP (tests + BrightScript compile + archive check)
./scripts/build-roku-tv.sh

# 5. Apple TV (tvOS) Xcode project + Simulator & arm64 Device compile verification
python3 scripts/build-apple-tv.py
```

### Signing Keys to Back Up Outside Git
- **Android Upload Keystore:** `~/.config/art-commons-tv/android-release.jks` and `~/.config/art-commons-tv/android-release.env` (`chmod 600`, RSA 4096-bit).
- **Apple TV Signing:** Managed in Xcode via Apple Developer Automatic Signing.
- **Roku Channel Key:** Generated on Roku via `Utilities → Packager` (`genkey`).
- **Samsung Tizen Certificate:** Created in Tizen Studio Certificate Manager.
