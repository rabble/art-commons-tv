# Art Commons TV — LG Seller Lounge UX Scenario

**Applications Covered:**

| Variant | App ID | Version | Package Type | Target Platform | Resolution | Main Entry | `disableBackHistoryAPI` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Art Commons TV (Flagship)** | `org.commonsframe.tv` | `1.0.0` | `native` (`flutter-webos`) | LG webOS 26 Re:New+ | `1920×1080` | `commons_frame` | `true` |
| **Art Commons TV Classic** | `org.commonsframe.tv.classic` | `1.0.0` | `web` (ES2019 + `webOSTV.js`) | LG webOS 6–25 | `1920×1080` | `index.html` | `true` |

Both applications share an identical 10-foot gallery experience, remote control mapping, localization (`en` / `ko`), on-device taste scoring, and OLED burn-in safeguards.

---

## 1. Launch-to-Art Flow (Cold Start & Zero-Friction Boot)

1. **Splash Screen:** TV displays the OLED-safe dark charcoal splash (`#121214`, `1920×1080`) featuring the minimalist gallery frame emblem.
2. **Immediate Canvas Boot (Zero Login, Zero Ads):**
   - No onboarding wizard, login gate, subscription nag, or splash advertisement appears.
   - The app immediately hydrates local preferences (`commons_frame.frame_settings.v1`) and local taste state (`commons_frame.taste_profile.v1`), detects the TV system language (`en` or `ko`, defaulting to `en` for other locales), and enables OLED Keep-Awake (`keepAwake: true` by default).
   - The app boots straight into full-screen art using either the locally cached CDN catalog (`commons_frame.cached_catalog.v1`) or the bundled 20-artwork CC0/Public Domain starter catalog.
3. **Background CDN Refresh:**
   - When configured with a Bunny CDN base URL (`COMMONS_CDN_BASE_URL`), the app asynchronously fetches `catalog/manifest.json` with a strict **3-second timeout**.
   - If the remote SHA-256 matches the cached copy, no extra download occurs. If updated, `catalog/artworks-v1.json` is fetched, validated, and cached locally without interrupting the currently displayed artwork.
   - If the TV is offline or CDN is unreachable, the app continues seamlessly with the cached or bundled collection.

---

## 2. Screen Flow & Navigation Hierarchy

```text
[TV Launcher]
      │
      ▼
[Splash Screen (#121214)]
      │
      ▼ (Immediate boot — active feed, default "For You")
┌──────────────────────────────────────────────────────────┐
│                 Full-Screen Art Canvas                   │
│  • Artwork (full-bleed widescreen OR OLED-safe mat)      │
│  • Landscape Location Pill (alternating bottom corners)  │
│  • Magic Remote Hover Controls (on pointer move, 4s TTL) │
└───┬──────────────────────┬───────────────────────┬───────┘
    │ OK / Enter / Info    │ Down                  │ Back (bare canvas)
    ▼                      ▼                       ▼
[Museum Placard]    [Bottom Shelf Drawer]   [Exit Confirmation Dialog]
• Title, Artist     • 3 Smart Feeds         • "Keep Viewing" (focused)
• Date, Medium      • 16 Categories         • "Exit" -> exits app
• Depicted Place    • 7 Institutions
• Collection        • Frame Settings
• CC0 / PD Badge    • About the Commons
• QR -> Museum URL
• Like / Less / Close
    │                      │                       │
    └─────── Back ─────────┴──────── Back ─────────┴───► Returns to Art Canvas
```

### Strict `Back` Key Hierarchy (`461` / `GoBack` / `BrowserBack` / `Escape`)

Because `disableBackHistoryAPI` is `true` in both `appinfo.json` files (and Flutter wraps the root in `PopScope(canPop: false)`), pressing `Back` always follows this deterministic stack:

1. **Exit Confirmation Dialog open:** Closes Exit Dialog and resumes gallery viewing.
2. **Bottom Shelf open:** Closes Bottom Shelf, re-arms rotation timer, and returns D-pad focus to the gallery canvas.
3. **Museum Placard open:** Closes Museum Placard, re-arms rotation timer, and returns D-pad focus to the gallery canvas.
4. **Bare Gallery Canvas (or Empty Feed view):** Opens the **Exit Confirmation Dialog** (`"Exit Art Commons TV?"` / `"아트 커먼즈 TV를 종료할까요?"`) with `"Keep Viewing"` focused by default and `"Exit"` beside it. Selecting `"Exit"` terminates the app cleanly:
   - Flagship (`org.commonsframe.tv`): Invokes `org.commonsframe.tv/webos` method `exitApp` (falling back to `SystemNavigator.pop()`).
   - Classic (`org.commonsframe.tv.classic`): Invokes `window.webOS.platformBack()` (or `PalmSystem.platformBack()` / `window.close()`).

---

## 3. Remote Control & Magic Remote Mapping

| Input | Bare Gallery Canvas | Overlay Open (Placard / Bottom Shelf / Exit Dialog) |
| :--- | :--- | :--- |
| **D-Pad Left** (`ArrowLeft` / `37`) | Show previous artwork from session history (up to 50 steps) | Move focus left among interactive chips |
| **D-Pad Right** (`ArrowRight` / `39`) | Advance to next artwork (within 12s without dwell records a mild local skip `-0.4`) | Move focus right among interactive chips |
| **D-Pad Up** (`ArrowUp` / `38`) | Toggle **Favorite / Heart** (`+1.5` tag affinity boost + brief toast pill) | Move focus up (auto-scrolls Bottom Shelf smoothly) |
| **D-Pad Down** (`ArrowDown` / `40`) | Open **Bottom Shelf** (Collections, Museums, Settings, About) | Move focus down (auto-scrolls Bottom Shelf smoothly) |
| **OK / Enter / Select / Info** (`13` / `457`) | Open **Museum Placard** for the current artwork | Activate focused chip/button |
| **Back** (`461` / `GoBack` / `27`) | Open **Exit Confirmation Dialog** | Close active overlay and return to art canvas |
| **Magic Remote Pointer Move** | Reveals translucent top-right hover bar (`Prev`, `Like`, `Info`, `Menu`, `Next`); auto-hides after **4 seconds** of stillness | Clicking backdrop outside overlay card dismisses the overlay |

### Focus & 10-Foot Ergonomics Check

- All interactive chips inside overlays display an unmistakable warm gold focus border (`#D4AF6A`) and elevated chip highlight.
- Opening the Museum Placard auto-focuses `Close`; opening the Bottom Shelf auto-focuses `For You`; opening the Exit Dialog auto-focuses `Keep Viewing`.
- When closing any overlay via `Back`, `Close`, or backdrop tap, keyboard/D-pad focus is immediately restored to the gallery root so `Left`/`Right`/`Up`/`Down`/`OK`/`Back` continue working without extra clicks.

---

## 4. Museum Placard & Attribution Scenario

1. While viewing any artwork, press **`OK`**, **`Enter`**, or **`Info`** (or click the info icon in the Magic Remote hover bar).
2. Auto-rotation pauses while the placard is open.
3. Verify the placard displays:
   - Kicker (`Artwork Info` / `작품 정보`) + Commons License Pill (`CC0 Public Domain` or `Public Domain`)
   - Artwork Title, Artist, Date, Medium, Depicted Place (when verified), and Collection/Institution name (localized in `ko` when Korean is active)
   - Full institutional attribution line
   - **Action chips:** `Add to Favorites` / `In Favorites`, `Less like this` (permanently hides artwork with `-1.2` tag penalty and immediately advances to the next work), and `Close`
   - **Scannable QR Code:** Encodes the official museum/archive `source_url` on a high-contrast warm card (`#F3EFE6` background, `#111216` modules) so viewers can inspect the record on a phone.

---

## 5. Bottom Shelf (Feeds, Categories, Museums, Frame Settings & About)

Press **`Down`** from the gallery canvas to open the dark frosted Bottom Shelf:

1. **Feeds (3 Smart Feeds):**
   - `For You` (`for_you`): Ranked by on-device tag affinity, artist diversity, and 20% exploration serendipity.
   - `Favorites` (`favorites`): Works liked with `Up` or the placard heart button.
   - `New to You` (`new_to_you`): Strictly unseen works not yet recorded in local history.
2. **Categories (16 Curated Themes):**
   - `Landscapes` (`풍경화`)
   - `National Parks & Wild Nature` (`국립공원과 대자연`)
   - `Seascapes & Oceans` (`바다와 해양 풍경`)
   - `Skies, Clouds & Sunsets` (`하늘, 구름과 노을`)
   - `Night & Nocturnes` (`밤과 야경`)
   - `Impressionism` (`인상주의`)
   - `Japanese Woodblock Prints (Ukiyo-e)` (`일본 목판화 (우키요에)`)
   - `East Asian Ink & Scrolls` (`동아시아 수묵화와 두루마리`)
   - `Dutch & Flemish Masters` (`네덜란드 · 플랑드르 거장`)
   - `Renaissance & Classical` (`르네상스와 고전`)
   - `Architecture & Historic Cities` (`건축과 역사 도시`)
   - `Botanical & Floral` (`식물과 꽃`)
   - `Animals & Wildlife` (`동물과 야생`)
   - `Still Life` (`정물화`)
   - `Abstract, Modern & Geometric` (`추상 · 현대 · 기하학`)
   - `Portraits & Figures` (`초상화와 인물`)
3. **Museums & Archives (7 Commons Institutions):**
   - The Metropolitan Museum of Art (`met`)
   - Art Institute of Chicago (`aic`)
   - Cleveland Museum of Art (`cma`)
   - National Gallery of Art (`nga`)
   - Rijksmuseum (`rijksmuseum`)
   - U.S. National Park Service (`nps`)
   - Library of Congress (`loc`)
4. **Frame Settings (Persisted Locally on TV):**
   - **Rotation Interval:** `1 minute` (`60s`), `90 seconds` (`90s`, default), `2 minutes` (`120s`), `5 minutes` (`300s`), `15 minutes` (`900s`), `Paused` (`0`)
   - **Frame & Mat Style:** `Dark Gallery Mat` (default), `Warm Linen Mat`, `Fill Screen`
   - **Landscape Location Pill:** `Always on landscapes` (default), `Fade after 15s`, `Off`
   - **Language:** `System Default`, `English`, `한국어`
   - **OLED Keep-Awake:** Toggle on/off (default on)
   - **Reset Taste Profile:** `Reset Now` wipes local favorites, hidden works, seen history, and learned tag weights
5. **About the Commons:**
   - Displays nonprofit mission statement, CC0 1.0 / Public Domain verification note, Apache-2.0 source license note, and local-only privacy assurance.

---

## 6. OLED Burn-In Safety & Multi-Hour Stability

QA testers should verify all five OLED safety mechanisms:

1. **Automatic Rotation:** Artworks rotate every **90 seconds** by default with a smooth **1.2-second crossfade** (`1200ms` in Flutter, `1250ms` double-buffered transition in Classic). Rotation pauses cleanly whenever an overlay is open.
2. **Dark Gallery Mat by Default:** Non-widescreen works (`4:3`, portrait) sit inside an adaptive dark charcoal mat derived from the artwork's dominant hue, with HSL lightness strictly clamped to **`0.03–0.095`** (under 10% luminance) and saturation capped at `0.35` (fallback `#121318`). Widescreen (`16:9` / `3:2`) works display edge-to-edge full-bleed.
3. **Alternating Landscape Location Pill:** When an artwork has a verified `depicted_location`, the translucent location pill alternates between **bottom-left** (even transitions) and **bottom-right** (odd transitions) and applies micro pixel offsets (`dx = (idx % 3) * 4px`, `dy = (floor(idx / 2) % 3) * 3px`) so no bright pixels remain stationary.
4. **Screensaver Suppression:**
   - Flagship (`org.commonsframe.tv`): Invokes `org.commonsframe.tv/webos` `enableKeepAwake`.
   - Classic (`org.commonsframe.tv.classic`): Runs a configurable 2×2 canvas `captureStream` muted looping `<video>` keepalive when enabled.
5. **Bounded Memory & Zero-Black-Screen Transitions:**
   - Flagship configures Flutter's `PaintingBinding.instance.imageCache` (`maximumSize = 20`, `maximumSizeBytes = 64 MiB`), maintains a deterministic 3-item lookahead queue (`_upcomingQueue`), and decodes the next artwork before crossfading so slow connections never show a blank frame.
   - Classic clears inactive `<img>` `src` attributes after crossfades (`releaseInactiveSlot`), maintains a deterministic 3-item lookahead queue (`upcomingQueue`) in `preloadCache`, and waits for `nextImg.onload` before crossfading.

---

## 7. Offline, Empty State & Broken-Image Fallback

- **Offline Boot:** Disconnecting network before launch still shows full-screen art immediately from cached CDN catalog or the bundled 20-work starter catalog.
- **Broken Artwork Image:** If a single image URL fails to load (`errorBuilder` / `onerror`), the client silently advances to the next candidate without recording a user skip penalty.
- **All-Broken / Offline Uncached Assets:** Consecutive load errors are capped at `catalog.artworks.length` so neither client loops infinitely; the app settles on a calm fallback state with focusable recovery actions (`Back to For You` / `Reset Now` / retry).
- **Empty Filtered Feeds:** Opening `Favorites` before liking any work, exhausting `New to You`, or hiding all items in a collection displays a localized empty-state card with a focused `Back to For You` (or `Reset Taste Profile`) chip.
