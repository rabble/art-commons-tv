# Apple TV (tvOS App Store Connect) Submission Pack — Art Commons TV

**Portal:** https://appstoreconnect.apple.com
**Xcode Project:** `platforms/apple-tv/ArtCommonsTV.xcodeproj` (native SwiftUI, zero external dependencies)
**Bundle ID:** `com.rabblelabs.artcommonstv` (editable in Signing & Capabilities)
**Version:** `1.0.0` (Build `1`) · **Deployment Target:** tvOS 17.0+ (built on Xcode 26.4 / `appletvos26.4`)

---

## 1. Archive & Upload to App Store Connect (2 Minutes in Xcode)

1. Open the Xcode project:
   ```bash
   open platforms/apple-tv/ArtCommonsTV.xcodeproj
   ```
2. Select target **ArtCommonsTV → Signing & Capabilities**, choose your Apple Developer Team (e.g., Rabble Labs / Verse Communications / personal team), and verify **Automatically manage signing** is checked.
3. Set destination to **Any tvOS Device (arm64)**.
4. Click **Product → Archive**.
5. In Xcode Organizer, click **Distribute App → App Store Connect → Upload**.
   *(Or CLI archive + export once your `DEVELOPMENT_TEAM` is set: `xcodebuild -project platforms/apple-tv/ArtCommonsTV.xcodeproj -scheme ArtCommonsTV -configuration Release -sdk appletvos DEVELOPMENT_TEAM=<TEAM_ID> -archivePath dist/store/apple-tv/ArtCommonsTV.xcarchive archive`)*

---

## 2. App Store Connect Listing Metadata (Copy-Paste Ready)

- **Name (<= 30 chars):** `Art Commons TV`
- **Subtitle (<= 30 chars):** `Free 4K Museum Art Gallery`
- **Promotional Text (<= 170 chars):**
  `Transform your Apple TV into a tranquil 4K museum gallery. 6,600+ public domain masterpieces from 25 world museums — free, ad-free, and no login required.`
- **Description:**
  Turn your living room into a museum. Art Commons TV brings over 6,600 high-resolution public domain and open-access artworks from 25 of the world's greatest museums and cultural archives directly to your Apple TV — including The Metropolitan Museum of Art, Art Institute of Chicago, Rijksmuseum, National Gallery of Art, Cleveland Museum of Art, Victoria & Albert Museum, Smithsonian Open Access, Harvard Art Museums, Europeana, and Te Papa New Zealand.

  Designed natively for Apple TV and Siri Remote:
  • Completely Free & Ad-Free: Zero subscriptions, zero ads, zero tracking, and no account required — launches directly into art.
  • 12 Curated Exhibitions (including a rotating Weekly Pick), Atmosphere & Mood palettes, 20 art categories, and 22 museum filters.
  • Pinned Live Preview Filmstrip: Browse upcoming paintings while keeping the gallery in view.
  • Museum Placard & Scannable QR: Click Select on any work for artist, date, medium, depicted location, open-access credit line, "More by This Artist" solo gallery, Hold on Wall pin toggle, and a native QR code linking to the museum's official collection record.
  • Gallery Mats & Night Ambience: Dark Gallery Mat, Museum White, Warm Linen, Charcoal Matte, Fill Screen, and Evening (70%) / Night (45%) dimming.
  • Offline Starter Gallery: Includes 200+ bundled masterpieces ready immediately on launch.

- **Keywords (<= 100 chars):**
  `art,museum,gallery,paintings,4k,public domain,ambient,wall art,fine art,impressionism,classic,decor`
- **Primary Category:** Entertainment (or Reference / Lifestyle)
- **Secondary Category:** Lifestyle
- **Support URL:** `https://artcommonstv.rabblelabs.com`
- **Marketing URL:** `https://artcommonstv.rabblelabs.com/explore`
- **Privacy Policy URL:** `https://artcommonstv.rabblelabs.com/privacy-policy`
- **Copyright:** `© 2026 Rabble Labs / Art Commons TV Contributors (Apache-2.0)`
- **Price:** Free ($0.00)

---

## 3. App Privacy & App Review Declarations

- **App Privacy ("Nutrition Label"):** **Data Not Collected**
  - Favorites, hidden works, and display settings are stored locally on Apple TV (`UserDefaults`).
  - Zero user accounts, zero analytics SDKs, zero advertising SDKs, zero third-party tracking.
- **Export Compliance:** Uses standard HTTPS (`URLSession`) only → Select **No** (or exempt standard OS encryption).
- **Age Rating:** **4+** (classical museum fine art; no violence, no UGC, no unrestricted web browsing, no purchases).
- **App Review Notes (Paste into App Store Connect):**
  > Art Commons TV requires no sign-in or subscription. On launch, it immediately displays curated public domain and open-access museum artworks from our read-only catalog API (`https://media.artcommonstv.rabblelabs.com`) with an offline starter catalog bundled inside the app.
  >
  > Siri Remote controls:
  > • Swipe/Click Left or Right: Previous / Next artwork
  > • Swipe/Click Up: Save or remove Favorite
  > • Swipe/Click Down: Open Curated Shelf (Visual Filmstrip, Exhibitions, Moods, Categories, Museums, Framing, Rotation & Night Dimming)
  > • Click Select: Open Museum Placard (metadata, license credit, Hold on Wall, More by This Artist, and QR code to original museum source)
  > • Play/Pause: Toggle Hold on Wall
  > • Menu/Back: Dismisses overlays first, then returns to Apple TV Home from root gallery.

---

## 4. Apple TV Visual Assets (Already Bundled in `Assets.xcassets` + Ready for App Store Connect)

| Asset | File Path | Dimensions |
| --- | --- | --- |
| Layered App Icon (Home Screen) | `platforms/apple-tv/ArtCommonsTV/Assets.xcassets/App Icon & Top Shelf Image.brandassets/App Icon.imagestack` | 400×240 (Back + Front) |
| Layered App Icon (App Store) | `docs/store-listings/assets/apple-tv/app-icon-1280x768.png` (+ Back/Front layers in `.xcassets`) | 1280×768 |
| Top Shelf Image | `docs/store-listings/assets/apple-tv/top-shelf-1920x720.png` | 1920×720 |
| Top Shelf Wide Image | `docs/store-listings/assets/apple-tv/top-shelf-wide-2320x720.png` | 2320×720 |
| 4K Apple TV Screenshots (1–5) | `docs/store-listings/assets/screenshots-4k/01-gallery-hero.png` through `05-diptych-framing.png` | 3840×2160 PNG |
| 1080p Apple TV Screenshots (1–5) | `docs/store-listings/assets/screenshots-1080p/01-gallery-hero.png` through `05-diptych-framing.png` | 1920×1080 PNG |
