# Google Play (Android TV / Google TV) & Amazon Appstore (Fire TV) Submission Pack — Art Commons TV

**Application ID:** `org.artcommonstv.android`
**Version:** `1.0.2` (`versionCode: 3`, submitted to Google Play Production on 2026-12-24; script auto-bumps next `versionCode`)
**Target SDK:** API 36 (Android 16) · **Min SDK:** API 24 (Android 7.0)
**Enrolled Play Upload Keystore (local, outside git):** `~/.artcommonstv-signing/art-commons-tv-release.keystore` (`~/.artcommonstv-signing/keystore.properties`, alias `artcommonstv`)

## Release Binaries & Automated Publishing

- **Build Command:** `./scripts/build-android-release.sh --version-code 3 --version-name 1.0.2`
- **One-Command Automated Build + Google Play Publish:**
  ```bash
  uv run --with google-api-python-client --with google-auth \
    python3 scripts/publish-google-play.py \
      --build \
      --version-name 1.0.3 \
      --update-icon docs/store-listings/assets/google-play/icon-512x512.png \
      --notes "Release notes here"
  ```
- **Enrolled Upload Signing Cert Fingerprint:**
  - `SHA1: 1F:88:C8:57:6B:7E:A5:B7:C0:E9:1A:7A:79:97:4E:64:7F:89:09:70`
  - `SHA256: 62:FA:2F:09:FC:A3:57:86:63:E5:D7:0A:25:C4:F6:1F:2B:12:C9:3D:8B:95:B8:C0:2E:95:AD:6B:E0:78:B4:98`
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
   - Upload `dist/store/android/art-commons-tv-1.0.2-release.aab` (Google Play App Signing enabled).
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
2. **Upload Binary:** `dist/store/android/art-commons-tv-1.0.2-release.apk`
   - Keep Amazon DRM **disabled** (free open-source app).
3. **Store Graphics (Upload from `docs/store-listings/assets/amazon/` & `screenshots-1080p/`):**
   - Small Icon (114×114 PNG): `docs/store-listings/assets/amazon/icon-114x114.png`
   - Large Icon (512×512 PNG): `docs/store-listings/assets/amazon/icon-512x512.png`
   - Fire TV Background Image (1920×720 PNG): `docs/store-listings/assets/amazon/firetv-background-1920x720.png`
   - Fire TV Screenshots (1920×1080 PNG/JPG): `docs/store-listings/assets/screenshots-1080p/01-gallery-hero.png` through `05-diptych-framing.png`
4. **Testing Instructions for Reviewers:**
   - Launches immediately into full-screen artwork with no sign-in.
   - D-pad Left/Right switches artwork, Up toggles Favorite, Down opens the Curated Shelf + live preview filmstrip, Select/OK opens the Museum Placard with attribution & QR code, Play/Pause pins the artwork, and Back closes overlays before cleanly exiting the app.
