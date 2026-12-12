# Google Play (Android TV / Google TV) & Amazon Appstore (Fire TV) Submission Pack — Art Commons TV

**Application ID:** `org.artcommonstv.android`
**Version:** `1.0.0` (`versionCode: 1`)
**Target SDK:** API 36 (Android 16) · **Min SDK:** API 24 (Android 7.0)
**Release Keystore (local, outside git):** `~/.config/art-commons-tv/android-release.jks` (mode `0600` — **back up this keystore + `android-release.env` to 1Password before first store upload!**)

## Release Binaries (Built & Verified)

| Store | Artifact | Size | SHA-256 |
| --- | --- | --- | --- |
| **Google Play (Android TV / Google TV)** | `dist/store/android/art-commons-tv-1.0.0-release.aab` | 118 KB | `f2e7b8eadb25dad32ba00117f90c5778b078ea108afacc5d1ba8aa2b6531a3f8` |
| **Amazon Appstore (Fire TV)** | `dist/store/android/art-commons-tv-1.0.0-release.apk` | 134 KB | `a5bb335b58deb000090dc083097a5100a9cd8656375009d71ee41f3f5bbb16b3` |

- **Build Command:** `./scripts/build-android-release.sh --version-code 1 --version-name 1.0.0`
- **Upload Signing Cert Public SHA-256:** `58:84:D1:80:A5:42:4F:60:ED:19:61:8F:2E:79:96:35:B0:3C:E4:4F:22:32:96:CF:69:81:6C:50:F3:44:22:FB`
- **Verification:** `apksigner verify` passed, `zipalign -c 4` passed, `jarsigner -verify` passed, `bundletool validate` passed.

---

## 1. Store Listing Copy (Copy-Paste Ready)

- **App Name (<= 30 chars):** `Art Commons TV`
- **Short Description (<= 80 chars):**
  `Free 4K museum art gallery from 25 world museums. Zero ads, no login required.`
- **Full Description:**
  Transform your Android TV, Google TV, or Fire TV into a calm, museum-grade art gallery. Art Commons TV streams over 6,600 high-resolution public domain and open-access masterpieces from 25 renowned museums and cultural archives — including The Metropolitan Museum of Art, Art Institute of Chicago, Rijksmuseum, National Gallery of Art, Cleveland Museum of Art, Victoria & Albert Museum, Smithsonian Open Access, Harvard Art Museums, Europeana, and Te Papa New Zealand.

  Built for effortless 10-foot living room viewing:
  • 100% Free & Ad-Free: No subscriptions, no paywalls, no tracking, and no sign-in required.
  • 12 Curated Exhibitions (including a rotating Weekly Pick), Atmosphere & Mood palettes, 18 art categories, and 25 museum filters.
  • Live Visual Filmstrip Dock: Preview upcoming artworks while keeping your gallery visible.
  • Museum Placard & Attribution: Press OK/Select on any artwork to view artist, year, medium, depicted location, open-access license credit, "More by This Artist", Hold on Wall pin toggle, and a scannable QR code linking to the museum record.
  • Gallery Framing & Night Ambience: Automatic diptych pairing for portrait paintings, Dark Gallery Mat, Museum White, Warm Linen, Charcoal Matte, Fill Screen, and Night Dimming (70% / 45%).
  • Remote-First & Bilingual: Instant D-pad navigation, offline starter collection, and full English & Korean UI.

- **Category:** Art & Design (Google Play) / Lifestyle or Entertainment (Amazon Appstore)
- **Tags / Keywords:** `art`, `museum`, `gallery`, `4K`, `paintings`, `public domain`, `ambient`, `screensaver`, `classic art`, `fine art`
- **Website:** `https://artcommonstv.rabblelabs.com`
- **Privacy Policy URL:** `https://artcommonstv.rabblelabs.com/privacy-policy`
- **Support Email:** `rabble@rabblelabs.com`

---

## 2. Google Play Console Specifics (https://play.google.com/console)

1. **Enable Android TV Form Factor:**
   - Go to **Release → Setup → Advanced settings → Form factors → Add form factor → Android TV**.
   - Upload `dist/store/android/art-commons-tv-1.0.0-release.aab` (Google Play App Signing enabled).
2. **Store Graphics (Upload from `docs/store-listings/assets/google-play/` & `screenshots-1080p/`):**
   - App icon (512×512 PNG): `docs/store-listings/assets/google-play/icon-512x512.png`
   - Feature graphic (1024×500 PNG): `docs/store-listings/assets/google-play/feature-graphic-1024x500.png`
   - Android TV banner (1280×720 PNG): `docs/store-listings/assets/google-play/tv-banner-1280x720.png`
   - Android TV screenshots (1920×1080, upload 4–6): `docs/store-listings/assets/screenshots-1080p/01-gallery-hero.png` through `05-diptych-framing.png`
3. **Data Safety Declaration:**
   - Does your app collect or share any of the required user data types? **No.**
   - All favorites, hidden works, and display preferences are stored strictly on-device (`localStorage`). The app makes read-only HTTPS GET requests to `https://media.artcommonstv.rabblelabs.com` for artwork metadata and images, with zero user accounts, zero analytics SDKs, and zero ad SDKs.
4. **App Content Declarations:**
   - **Ads:** No, my app does not contain ads.
   - **App Access:** All functionality is available without special access (no login required).
   - **Content Rating (IARC):** General audiences / Everyone (E / PEGI 3 / USK 0) — classical fine art from public museums (no violence, no user-generated content, no chat, no purchases).
   - **Target Audience:** General audiences (13+ / Everyone, not specifically designed for children under 13 to avoid Families Policy extra checks).
   - **Government / News / Financial / Health:** No to all.

---

## 3. Amazon Appstore Specifics (https://developer.amazon.com/apps-and-games)

1. **Create New App → Android / Fire OS → Select Fire TV devices.**
2. **Upload Binary:** `dist/store/android/art-commons-tv-1.0.0-release.apk`
   - Keep Amazon DRM **disabled** (free open-source app).
3. **Store Graphics (Upload from `docs/store-listings/assets/amazon/` & `screenshots-1080p/`):**
   - Small Icon (114×114 PNG): `docs/store-listings/assets/amazon/icon-114x114.png`
   - Large Icon (512×512 PNG): `docs/store-listings/assets/amazon/icon-512x512.png`
   - Fire TV Background Image (1920×720 PNG): `docs/store-listings/assets/amazon/firetv-background-1920x720.png`
   - Fire TV Screenshots (1920×1080 PNG/JPG): `docs/store-listings/assets/screenshots-1080p/01-gallery-hero.png` through `05-diptych-framing.png`
4. **Testing Instructions for Reviewers:**
   - Launches immediately into full-screen artwork with no sign-in.
   - D-pad Left/Right switches artwork, Up toggles Favorite, Down opens the Curated Shelf + live preview filmstrip, Select/OK opens the Museum Placard with attribution & QR code, Play/Pause pins the artwork, and Back closes overlays before cleanly exiting the app.
