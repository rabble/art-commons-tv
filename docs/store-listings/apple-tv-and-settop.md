# Set-Top Boxes & Phase 2 Platforms — Submission & Roadmap Pack

This guide documents:
1. **Major set-top boxes & smart TVs already covered** by our Tier-1 Google Play TV submission (zero additional store submission needed), and
2. **Phase 2 platforms** — **Apple TV / tvOS**, **Comcast Entertainment OS** (Xumo TV, Xumo Stream Box, Sky Glass, Sky Stream), **Xbox**, and **PlayStation** — with portal, technical, legal-entity, and review-safe store copy plans.

---

## 1. Set-Top Boxes & TVs Already Covered by Google Play TV

Our single zero-GMS **Android TV / Google TV** submission (`org.artcommonstv.android`, API 24+, Leanback UI, native `LocaleList` 75-language bridge, and native `GalleryDreamService` TV screensaver — see [`google-tv-android.md`](google-tv-android.md)) **already covers** all of the following set-top boxes and TV ecosystems with no separate store account or build:

| Device / Ecosystem | Coverage Status | Key Capabilities Out of the Box |
| :--- | :--- | :--- |
| **NVIDIA Shield TV & Shield TV Pro** | **Covered (Google Play TV)** | Full 4K gallery, native `DreamService` TV screensaver, D-pad/Shield remote, zero background audio hijack (Spotify/Plex/Cast music keeps playing), 75 languages, 25 museums, Phone Remote. |
| **Chromecast with Google TV (HD & 4K) & Google TV Streamer** | **Covered (Google Play TV)** | Full Google TV launcher discovery, native screensaver support, bundled 200+ offline starter catalog, Auto-Diptych, Pin/Hold, Phone Remote. |
| **Walmart `onn.` Google TV (HD, 4K, 4K Pro)** | **Covered (Google Play TV)** | Full Google Play TV distribution. *(Note: Walmart `onn.` TVs powered by VIZIO OS use VIZIO SmartCast instead — see [`vizio-smartcast.md`](vizio-smartcast.md).)* |
| **Sony Bravia (Google TV / Android TV)** | **Covered (Google Play TV)** | Full 4K Bravia OLED/Mini-LED framing with OLED-considerate Dark Gallery Mat default, Evening Dimming, and native screensaver. |
| **TCL (Google TV / Android TV models)** | **Covered (Google Play TV)** | Direct Google Play distribution across global TCL Google TV & Android TV lines. *(TCL Roku TVs are covered by [`roku.md`](roku.md).)* |
| **Xiaomi TV Box S / Mi Box & Xiaomi TV (Google TV / Android TV)** | **Covered (Google Play TV)** | Full international coverage across 75 languages (including RTL and Asian/European scripts) with zero GMS dependency. |

---

## 2. Apple TV / tvOS (Apple App Store) — Phase 2 Native Track

### 2.1 Technical & App Store Requirements

| Field | Value |
| :--- | :--- |
| **Apple Developer Entity** | **Rabble Labs Limited** (Apple Developer Program Organization enrollment, D-U-N-S verified) |
| **Proposed Bundle ID** | `com.rabblelabs.artcommonstv` (or `org.commonsframe.tv.appletv`) |
| **Runtime Requirement** | **Native Swift / SwiftUI (tvOS 16+)** — tvOS does not provide `WKWebView`, so Apple TV requires a thin native Swift client consuming Art Commons TV's existing HTTPS catalog/media API (`https://media.artcommonstv.rabblelabs.com`), `/api/pair/*` Phone Remote API, and shared 75-language JSON locale bundles + 200+ offline starter catalog. |
| **Top Shelf Integration** | Implement `TVTopShelfContentProvider` (`TVTopShelfSectionedContent` or `TVTopShelfCarouselContent`) so placing Art Commons TV in the Apple TV Top Row displays curated museum masterpieces directly on the Home Screen. |
| **Siri Remote & Focus Engine** | Native tvOS Focus Engine support for clickpad/swipe, Play/Pause to Pin/Hold current artwork, Menu/Back to dismiss overlays before returning to tvOS Home. |
| **Audio & Screensaver Policy** | Never interrupt Apple Music/AirPlay/Spotify background audio (`AVAudioSession` ambient mix only if user explicitly opts into ambient soundscapes; default **Off**). Respect tvOS native Aerial screensaver and sleep timers. |
| **Monetization** | Free · No In-App Purchases · No Subscriptions · No Ads · No Sign in with Apple required (no accounts exist) |
| **App Store Assets** | Layered Parallax App Icon (`.lsr` 400×240 & 1280×768), Top Shelf wide banner (1920×720 / 2320×720), 4K/1080p screenshots (3840×2160 or 1920×1080). |

### 2.2 Apple App Store Privacy Nutrition Label

Declare **Data Not Collected** in App Store Connect → **App Privacy**:
- **Data Used to Track You:** None (zero App Tracking Transparency / ATT prompt needed).
- **Data Linked to You:** None (no accounts, no Apple ID, no email).
- **Data Not Linked to You:** None (zero analytics, zero crash SDKs, zero advertising SDKs).
- **Local Storage Note:** Favorites, taste profile, pinned work, and frame settings reside solely in `UserDefaults` / on-device storage. Optional Phone Remote uses an anonymous, ephemeral 4-character pairing code expiring in 30 minutes with zero PII.
- **Privacy Policy URL:** `https://artcommonstv.rabblelabs.com/privacy-policy`

### 2.3 Review-Safe Apple TV App Store Copy (`en-US`)

- **App Name (≤ 30 chars):** Art Commons TV
- **Subtitle (≤ 30 chars):** Free Public-Domain Museum Art
- **Promotional Text (≤ 170 chars):** Turn your Apple TV into a quiet, free museum wall with masterpieces from 25 world institutions in 75 languages — no ads, no accounts, no subscriptions.
- **Keywords (≤ 100 chars):** `art,museum,gallery,paintings,public domain,fine art,wall art,ambient,photography,free`
- **Description:**
  Turn your Apple TV into a calm, living museum wall with Art Commons TV — a completely free, ad-free, open-source gallery showcasing verified public-domain and open-access paintings, prints, and photography from 25 world museums and cultural archives.

  Open the app directly into full-screen art with no sign-in, no paywall, and no tracking. Explore masterpieces from The Metropolitan Museum of Art, Rijksmuseum, National Gallery of Art, Art Institute of Chicago, Cleveland Museum of Art, Smithsonian Open Access, Harvard Art Museums, Victoria and Albert Museum, Europeana, National Museum of Korea, Tokyo & Kyoto National Museums, Te Papa Tongarewa, the U.S. National Park Service, and more.

  **Designed for Apple TV & Living Rooms**
  • **Apple TV Top Shelf:** Place Art Commons TV in your Top Row to preview rotating museum masterpieces right from the Home Screen.
  • **12 Curated Exhibitions & 6 Color Palettes:** Browse themed shows (*Edo Rain & Mist*, *Quiet Dutch Interiors*, *National Parks at Golden Hour*, *Great Seascapes*) or filter by room-matching color palettes.
  • **Museum Framing & Auto-Diptychs:** Choose Dark Gallery Mat, Warm Linen, Museum White, Charcoal Matte, or Fill Screen, with automatic side-by-side diptych pairing for vertical works.
  • **Pin/Hold & Evening Comfort:** Press Play/Pause on your Siri Remote to hold a favorite artwork, enable auto-dusk dimming, show a subtle corner clock, or opt into quiet ambient soundscapes (off by default — never interrupts your background music).
  • **Museum Placard & QR Provenance:** Click to inspect artist, date, medium, collection, license badge, and a scannable QR code linking to the official museum record.
  • **Accountless Phone Remote:** Use a temporary 4-character pairing code in your phone browser (`artcommonstv.rabblelabs.com/remote`) to search and send artworks to your TV — no mobile app or account needed.
  • **75 Languages & Zero Data Collected:** Automatically matches your Apple TV language across 75 languages (including RTL). All favorites and settings stay strictly on your Apple TV.

---

## 3. Comcast Entertainment OS (Xumo TV, Xumo Stream Box, Sky Glass, Sky Stream)

Comcast Entertainment OS unifies **Xumo TV**, **Xumo Stream Box** (U.S.), **Sky Glass**, and **Sky Stream** (UK/Europe) under a shared HTML5/Lightning/web application platform.

- **Official References:**
  - [Comcast Developer Platform Introduction](https://docs.developer.comcast.com/docs)
  - [Development Stack & Tools](https://docs.developer.comcast.com/docs/development-stack-tools)
  - [Partner Onboarding Process](https://docs.developer.comcast.com/docs/onboarding-process)
- **Technical Path:** Reuse Art Commons TV's ES2019 hosted HTML5 viewer (low RAM footprint, 75 languages including UK/EU/US locales, 25 museums including V&A, Rijksmuseum, Europeana, Met, and Smithsonian). Confirm whether Comcast's current certification track accepts our hosted ES2019 HTML5 viewer directly or requires Firebolt / Lightning SDK lifecycle hooks (`Lifecycle.ready()`, `Lifecycle.close()`).
- **Onboarding & Distribution Steps:**
  1. Request a partner introduction under **Rabble Labs Limited** and confirm eligible territories and devices (Xumo U.S. + Sky Glass / Sky Stream UK & Europe).
  2. Accept Comcast's portal invitation to access SDK documentation, device provisioning, and the Xfinity/Xumo/Sky distribution agreement.
  3. Emphasize **100% Free, Ad-Free, Non-Commercial Cultural Commons** positioning to avoid ad-sales/revenue-share bottlenecks.
  4. Complete Comcast Entertainment OS certification (remote Back/Exit, focus visibility, memory ceiling, standby/resume, and accessibility checks).

---

## 4. Xbox (Microsoft Store / Partner Center)

Microsoft supports media and cultural display apps on **Xbox Series X|S** and **Xbox One** via the Microsoft Store (Partner Center).

- **Official References:**
  - [Xbox Media App Architecture (UWP / Hosted WebView)](https://learn.microsoft.com/en-us/windows/uwp/apps-for-xbox/application-architecture)
  - [Xbox App Publishing FAQ](https://learn.microsoft.com/en-us/previous-versions/windows/uwp/xbox-apps/frequently-asked-questions)
- **Technical Path:**
  - Package our ES2019 gallery inside a lightweight UWP / WinUI hosted WebView shell (or confirm Microsoft Store's current WebView2 / EdgeHTML runtime on Xbox) with the bundled 200+ offline starter catalog.
  - **Controller & Media Remote Mapping:**
    - `D-Pad` / `Left Stick` → Previous/Next artwork, Favorite (`Up`), Bottom Shelf (`Down`)
    - `A` → OK / Museum Placard
    - `B` → Back (dismiss overlay first, then Exit confirmation)
    - `X` or `Play/Pause` (Media Remote) → Pin/Hold current artwork
    - `View` / `Menu` → Quick open Bottom Shelf / Frame Settings
  - Respect Xbox TV-safe bounds (10-foot overscan margins) and disable Xbox mouse-pointer emulation mode (`RequiresPointerMode = WhenRequested`) so D-pad/controller focus feels native.
- **Pre-Engineering Gate:** Verify **Rabble Labs Limited** Microsoft Partner Center organization verification, confirm Xbox app submission category eligibility (*Entertainment* / *Photo & Video* / *Lifestyle*), and smoke-test WebView rendering & controller input on a physical Xbox in Developer Mode before scheduling full packaging.

---

## 5. PlayStation (PlayStation Partners)

- **Official Portal:** [PlayStation Partners](https://partners.playstation.net/)
- **Status:** Exploratory Phase 2 partner track. Media and non-game applications on PS5 / PS4 require direct approval from Sony Interactive Entertainment through PlayStation Partners.
- **Pre-Engineering Gate:**
  1. Apply/inquire under **Rabble Labs Limited** for **PlayStation Media / Lifestyle App** enrollment and confirm eligible markets.
  2. Confirm whether Sony's current PS5 Media App SDK supports an HTML5 web runtime wrapper or requires a native client.
  3. Verify DualSense & PlayStation Media Remote compliance, zero background audio conflict (Spotify/Apple Music on PS5), and non-commercial free cultural app eligibility before allocating engineering resources.

---

## 6. Phase 2 Prioritization Summary

| Platform | Engineering Effort | Distribution Reach | Recommended Order |
| :--- | :--- | :--- | :--- |
| **Apple TV / tvOS** | Medium (thin native SwiftUI client + Top Shelf) | High-value living-room & OLED audience globally | **1st** (highest ROI & clear self-serve App Store path) |
| **Comcast Entertainment OS (Xumo / Sky)** | Low–Medium (hosted HTML5 + Firebolt lifecycle) | Major U.S. (Xumo) & UK/EU (Sky Glass/Stream) footprint | **2nd** (start partner intro immediately) |
| **Xbox** | Low (UWP/WebView shell + controller map) | Large living-room console install base; self-serve Partner Center | **3rd** (quick win once Partner Center is verified) |
| **PlayStation** | High (strict partner approval & SDK gate) | Large console base, gated media-app approval | **4th** (pursue after partner media-app confirmation) |
