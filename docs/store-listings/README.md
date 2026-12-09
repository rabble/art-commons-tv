# Art Commons TV — Cross-Store Submission Pack

This directory contains review-safe, submission-ready app store copy, metadata, privacy declarations, and QA reviewer notes for **Art Commons TV** across five major Smart TV ecosystems, localized across all **8 supported UI languages** (`en`, `ko`, `es`, `fr`, `de`, `ja`, `pt`, `zh`).

---

## 1. Cross-Store Positioning Strategy

### Core Framing: The Global Cultural Commons
Art Commons TV is positioned across every TV app store as a **public-interest cultural gallery** — bringing verified open-access and public-domain art, photography, and natural heritage from world museums directly to living-room screens.

### Value Proposition (Review-Safe)
Emphasize these concrete user benefits positively in every listing:
- **Completely Free Forever:** No subscription, no paywall, no trial, no in-app purchases.
- **No Account Required:** Launches straight into full-screen artwork with zero sign-in walls.
- **No Ads, No Tracking:** Zero third-party ad SDKs, zero analytics trackers, on-device preferences only.
- **Verified Museum Provenance:** Every artwork includes a Museum Placard with title, artist, date, medium, collection, license badge (`CC0` / `Public Domain` / open-access CC), and a scannable QR code linking to the official museum record.
- **Living-Room Presentation Craft:** Curated exhibitions, 6 color palettes to match room decor, museum-grade mat styles (Dark Gallery, Warm Linen, Museum White, Charcoal Matte, Fill Screen), automatic Portrait Diptych pairing, evening dimming, optional burn-in-safe ambient clock, and opt-in ambient soundscapes.
- **Accountless Phone Companion:** Optional 4-character pairing code lets anyone search the catalog from their phone browser (`https://artcommonstv.rabblelabs.com/remote`) and send or pin artworks to the TV — no mobile app install or account needed.

### Editorial & Store-Review Guardrails
1. **Never name competing or OEM-owned art services in store listings.** Do not mention Samsung Art Store, LG Gallery+, Meural, Artcast, Loupe, or Frame-exclusive branding in titles, subtitles, descriptions, keywords, or screenshots. Store reviewers reject competitive disparagement and trademark references.
2. **Never claim guaranteed burn-in immunity.** Describe our OLED-considerate defaults accurately (dark gallery mat by default, regular artwork rotation, micro-shifting overlays, full compliance with the TV OS screensaver and dimming policy).
3. **Never promise unauthorized audio or keep-awake overrides.** Ambient sound is strictly off by default and never interrupts system audio unless explicitly enabled by the user. Apps respect the TV's native sleep and screensaver policies.
4. **Be transparent about hardware verification status.** These documents contain submission copy and technical compliance mappings; final portal forms must be populated with real physical-device QA evidence from the release build.

---

## 2. Canonical Publisher & App Metadata

| Field | Value |
| :--- | :--- |
| **Canonical App Name** | Art Commons TV |
| **Localized Brand Titles** | `Art Commons TV` (`en`, `es`, `fr`, `de`, `pt`) · `아트 커먼즈 TV` (`ko`) · `アート・コモンズ TV` (`ja`) · `艺术公地 TV` (`zh`) |
| **Primary Category** | Lifestyle / Entertainment / Art & Culture (varies by storefront) |
| **Price / Monetization** | Free · No In-App Purchases · No Ads · No Subscriptions |
| **Content / Age Rating** | Everyone / All Ages (IARC 3+ / PEGI 3 / USK 0 / E) — museum fine art & nature photography |
| **Website** | `https://artcommonstv.rabblelabs.com` |
| **Live Web Gallery** | `https://artcommonstv.rabblelabs.com/app` |
| **Phone Remote Companion** | `https://artcommonstv.rabblelabs.com/remote` |
| **Privacy Policy URL** | `https://artcommonstv.rabblelabs.com/privacy-policy` |
| **Support Email** | `commons@commonsframe.org` |
| **Open-Source License** | Apache-2.0 |
| **Supported UI Languages (8)** | English (`en`), Korean (`ko`), Spanish (`es`), French (`fr`), German (`de`), Japanese (`ja`), Portuguese (`pt`), Simplified Chinese (`zh`) |

---

## 3. Storefront Matrix

| Storefront | File | Package / App ID(s) | Runtime & OS Floor | Screensaver / Ambient Integration |
| :--- | :--- | :--- | :--- | :--- |
| **LG Seller Lounge (webOS)** | [`lg-webos.md`](lg-webos.md) | `org.commonsframe.tv.classic` (webOS 6–25)<br>`org.commonsframe.tv` (webOS 26 Re:New+) | ES2019 Web App (Classic)<br>Native `flutter-webos` (webOS 26+) | `screenSaverProperties.preferredType = 3`, `useGalleryMode = true` |
| **Samsung Seller Office (Tizen)** | [`samsung-tizen.md`](samsung-tizen.md) | `ArtCommTV1.ArtCommonsTV` | Tizen Web Widget (`.wgt`), Tizen 6.0+ (`tv-samsung`) | Respects native TV screensaver & power-saving timers |
| **Google Play (Android TV / Google TV)** | [`google-tv-android.md`](google-tv-android.md) | `org.artcommonstv.android` | Android APK / AAB, API 24+ (Leanback + WebView) | Native Android TV `DreamService` (`GalleryDreamService`) |
| **Roku Channel Store** | [`roku.md`](roku.md) | Roku Channel Package (`.pkg`) | Native BrightScript / SceneGraph (`rsg_version=1.2`), Roku OS 9.4+ | Native Roku Screensaver (`RunScreenSaver()` entry point) |
| **Amazon Appstore (Fire TV & Vega OS)** | [`amazon-fire-vega.md`](amazon-fire-vega.md) | `org.artcommonstv.android` (Fire OS 6+)<br>`org.commonsframe.tv.vega.main` (Vega OS 2.0) | Android APK (Fire OS) & React Native for Vega `.vpkg` (`aarch64` / `armv7` / `x86_64`) | Respects Fire TV & Vega OS native screensaver / sleep policies |

---

## 4. Screenshot & Visual Asset Caption Plan

Capture all screenshots at native **1920×1080 (16:9 PNG/JPEG)** with clean 10-foot TV safe margins (5% title-safe inset). Avoid overlaying store-specific badges or naming other services.

| Slot | Screen Shown | Purpose | Recommended Caption (EN) |
| :--- | :--- | :--- | :--- |
| **1. Hero Wall** | Full-bleed 16:9 widescreen masterpiece (e.g., Monet or Yosemite) with subtle bottom-corner location pill | Instant aesthetic impact; shows zero clutter | *Turn your TV into a quiet, free museum wall.* |
| **2. Portrait Diptych & Museum Mat** | Two harmonizing portrait artworks framed side-by-side in Warm Linen or Museum White mat | Showcases signature presentation craft | *Curated portrait diptychs and museum-grade mats.* |
| **3. Curated Exhibitions & Color Palettes** | Bottom shelf open showing 12 Curated Exhibitions and 6 Color Palette chips | Highlights discovery & interior-decor matching | *Browse 12 exhibitions or match art to your room's palette.* |
| **4. Museum Placard & QR Provenance** | Artwork placard overlay showing artist, year, medium, `CC0 Public Domain` badge, and scannable QR code | Proves authentic public-domain museum sourcing | *Every work credited with museum provenance and QR source links.* |
| **5. Accountless Phone Remote** | Phone Remote panel on TV showing 4-character pairing code + QR code | Highlights effortless search & "Send to TV" without accounts | *Search and send artworks from your phone — no account required.* |
| **6. Frame Settings & 8 Languages** | Frame Settings row displaying Mat Style, Evening Dimming, Ambient Clock, and 8-language selector | Demonstrates living-room comfort & global accessibility | *Evening dimming, subtle clock, and 8 languages — always free.* |

### Icon & Banner Checklist
- **LG webOS:** 80×80 (`icon.png`), 130×130 (`largeIcon.png`), 1920×1080 splash, Seller Lounge 400×400 app icon.
- **Samsung Tizen:** 512×423 / 1920×1080 TV banner & 512×512 PNG icon.
- **Google Play TV:** 512×512 hi-res icon, 1024×500 feature graphic, 320×180 (`xhdpi`) Android TV launcher banner.
- **Roku:** 540×405 Channel Store poster (HD), 290×218 (SD), 1920×1080 FHD splash.
- **Amazon Fire TV / Vega:** 1280×720 / 1920×1080 background image, 512×512 & 114×114 icons.

---

## 5. Cross-Store Privacy & Data Safety Matrix

Art Commons TV is built on a **privacy-by-architecture** design. Use this matrix to answer privacy questionnaires consistently across every developer portal.

| Question / Category | Answer for Art Commons TV | Technical Basis |
| :--- | :--- | :--- |
| **User Accounts / Login** | **None** | No registration, no OAuth, no email or phone collection. |
| **Personal Data Collected** | **None** | Zero name, email, location, device ID, advertising ID, or voice data collected. |
| **Third-Party Ad / Analytics SDKs** | **None** | Zero tracking pixels, zero crash-telemetry SDKs, zero ad networks. |
| **Data Shared with Third Parties** | **None** | No user data is sold, shared, or transferred to third parties. |
| **Local On-Device Storage** | **Yes (local only)** | Favorites, hidden works, taste weights, and frame settings stay exclusively in TV local storage (`localStorage`, `SharedPreferences`, or Roku Registry) and can be reset anytime in Settings. |
| **Network Traffic (Read-Only Media)** | **HTTPS only** | Fetches public JSON catalog feeds and WebP/JPEG artwork images from `https://media.artcommonstv.rabblelabs.com` (TLS encrypted). |
| **Optional Phone Remote Pairing** | **Ephemeral, anonymous, opt-in** | Only when a user opens *Phone Remote* does the TV request a temporary 4-character pairing code from `/api/pair/create`. Sessions store zero PII and auto-expire after **30 minutes**. |
| **Outbound QR Links** | **User-initiated on phone** | Scanning a Museum Placard QR opens the museum's official page or `/work/<id>` on the user's phone browser under that site's privacy policy. |
| **Children's Privacy (COPPA / GDPR-K)** | **Safe for general audiences** | Collects zero personal data from any user of any age; serves verified museum fine art and nature collections. |
| **Privacy Policy URL** | `https://artcommonstv.rabblelabs.com/privacy-policy` | Publicly accessible bilingual/multilingual privacy notice. |
