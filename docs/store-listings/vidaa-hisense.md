# VIDAA / HomeOS (Hisense & Toshiba TVs) — Submission Pack

## 1. Release Target & Technical Summary

| Field | Value |
| :--- | :--- |
| **Target Ecosystem** | VIDAA / HomeOS Smart TVs (Hisense, Toshiba, and VIDAA OEM partners) |
| **Build Target** | `vidaa` (`node platforms/build-web.mjs vidaa` → `build/tv/vidaa/`, packaged as `art-commons-tv-vidaa.zip`) |
| **Architecture** | Hosted HTTPS ES2019 HTML5 Web App (Chromium 79+ baseline, zero external JS frameworks) |
| **Resolution** | 1920×1080 logical UI (adaptive scaling for 720p/1080p/4K displays) |
| **Languages** | **75 UI languages** with automatic OS/browser locale detection and full **5-script RTL support** (`ar`, `he`, `fa`, `ur`, `ps`) |
| **Catalog Scope** | **25 world museums & archives** · 200+ bundled offline starter artworks · 12 Curated Exhibitions · 6 Color Palettes |
| **Monetization** | 100% Free · No Ads · No Subscriptions · No In-App Purchases · No Account |
| **Publisher** | Rabble Labs Limited |
| **Website / Gallery** | `https://artcommonstv.rabblelabs.com` · `https://artcommonstv.rabblelabs.com/app` |
| **Privacy Policy** | `https://artcommonstv.rabblelabs.com/privacy-policy` |
| **Support Email** | `commons@commonsframe.org` |

- **Official VIDAA Developer Portal:** `https://developer.vidaa.com/`

---

## 2. LG webOS Compatibility & Sideloading Guidance

Art Commons TV's `vidaa` target is built from the exact same featherweight ES2019 viewer (`app-webos-classic`) that runs on LG webOS 6–25 TVs:
- **Why webOS parity helps:** Both VIDAA and LG webOS run Chromium-based TV web engines with constrained living-room RAM budgets, 1920×1080 graphics planes, and standard D-pad/Back remote events (`37/38/39/40/13/27/461`). Our zero-framework ES2019 CSS/JS bundle avoids modern WebGL/WASM bloat and runs smoothly on mid-range Hisense/Toshiba hardware.
- **Important engineering guardrail:** Desktop browser previews and prior LG webOS physical QA do **not** prove VIDAA firmware compliance. Confirm exact remote Back/Exit key codes, TLS root trust, memory limits, and focus restoration on actual VIDAA hardware through Hisense/VIDAA's partner installation and test-launcher route before requesting store sign-off.
- **Zero-Ad Onboarding Advantage:** Unlike ad-supported video apps on VIDAA (which require cleared ad inventory, VAST/SSAI approval, and revenue-share reporting before launch), Art Commons TV is **100% free and ad-free** — allowing direct cultural/lifestyle app review with zero ad-ops dependencies.

---

## 3. VIDAA Onboarding & Hosting Workflow

### 3.1 Build & Stage Over HTTPS

```sh
npm ci --prefix platforms
node platforms/build-web.mjs vidaa
node --test app-webos-classic/tests/*.test.js platforms/tests/*.test.mjs
```

Unpack `art-commons-tv-vidaa.zip` (or copy `build/tv/vidaa/`) to the root of a publicly reachable **HTTPS** staging/production origin:
- Serve `index.html`, `css/`, `js/`, `assets/`, and `build-info.json` over TLS 1.2+ with no login wall or bot-challenge interstitial.
- Verify outbound HTTPS access to `https://media.artcommonstv.rabblelabs.com` (artwork images & catalog feeds) and `/api/pair/*` (optional Phone Remote).

### 3.2 Partner Portal Onboarding Checklist (`developer.vidaa.com`)
1. Register/sign in as **Rabble Labs Limited** on `https://developer.vidaa.com/`.
2. Confirm target **markets** (North America, Europe, UK, LATAM, MENA, APAC, Australia/NZ) and **VIDAA OS versions** with your VIDAA partner manager.
3. Submit the hosted HTTPS test URL and request partner test-launcher / sideloading instructions for your Hisense or Toshiba test unit.
4. Upload store icons, hero banners, and 1920×1080 screenshots (5% title-safe margins, zero competitor brand references).
5. Complete VIDAA QA self-test and submit for certification.

---

## 4. Target Market & Device QA Matrix

Populate this matrix during Hisense / Toshiba hardware QA and attach it to the VIDAA submission:

| Region / Market | OEM Brand | Model | VIDAA / HomeOS Version | Chromium / UA Engine | Resolution | Remote Test (D-Pad / Back / Exit) | Result |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| North America | Hisense | *(record model)* | VIDAA U6 / U7 / U8 | *(record Chrome/ver)* | 1920×1080 / 4K | Pending physical TV | Pending |
| Europe / UK | Hisense / Toshiba | *(record model)* | VIDAA U6 / U7 / U8 | *(record Chrome/ver)* | 1920×1080 / 4K | Pending physical TV | Pending |
| MENA / Global (RTL) | Hisense | *(record model)* | VIDAA U7 / U8 | *(record Chrome/ver)* | 1920×1080 | RTL layout + locale check | Pending |
| Entry-Tier 2K | Toshiba / OEM | *(record model)* | VIDAA U5 / U6 | *(record Chrome/ver)* | 1280×720 / 1080p | Low-RAM & 720p legibility | Pending |

### Functional QA Checklist
- [ ] Cold launch loads full-screen artwork directly with zero login prompt and crisp aspect-ratio preservation.
- [ ] `Right`/`Left` advance/return artworks; `Up` saves/removes Favorites (persists across exit and relaunch on same HTTPS origin).
- [ ] `OK` opens Museum Placard with artist, date, medium, institution, license badge, and scannable QR code.
- [ ] `Play/Pause` pins/unpins current artwork; `Down` opens Bottom Shelf (12 Exhibitions, 6 Palettes, 25 Museums, Phone Remote, Frame Settings, 75 Languages).
- [ ] Portrait artworks pair automatically into balanced side-by-side **Auto-Diptychs**; all 5 Mat Styles render cleanly.
- [ ] `Back` dismisses open overlays first; `Back` at root opens exit confirmation (*Keep Viewing* default) and cleanly exits to VIDAA Home.
- [ ] Network disconnect falls back cleanly to bundled 200+ starter artworks and offers a focused Retry button on recovery.
- [ ] Ambient audio defaults strictly to **Off**; TV's own dimming, eco-sensor, and screensaver remain unblocked.

---

## 5. Review-Safe Store Listing Copy

### English (`en`)
- **App Name:** Art Commons TV
- **Short Description:** Free museum art from 25 world institutions in 75 languages. No ads, no accounts.
- **Full Description:**
  Turn your Hisense or Toshiba VIDAA TV into a calm, living museum wall with Art Commons TV — a completely free, ad-free, open-source gallery showcasing verified public-domain and open-access paintings, prints, and photography from 25 world museums and cultural archives.

  Open the app directly into full-screen art with no sign-in, no subscription, and no tracking. Explore collections from The Metropolitan Museum of Art, Rijksmuseum, National Gallery of Art, Art Institute of Chicago, Cleveland Museum of Art, Smithsonian Open Access, Harvard Art Museums, Victoria and Albert Museum, Europeana, National Museum of Korea, Tokyo & Kyoto National Museums, Te Papa Tongarewa, the U.S. National Park Service, and more.

  **Designed for Living Rooms**
  • **12 Curated Exhibitions & 6 Color Palettes:** Browse themed shows or match art to your interior palette.
  • **Museum Framing & Auto-Diptychs:** Five mat styles (Dark Gallery, Warm Linen, Museum White, Charcoal Matte, Fill Screen) with automatic portrait diptych pairing.
  • **Pin/Hold & Evening Comfort:** Press Play/Pause to hold a favorite artwork, enable auto-dusk dimming, add a subtle corner clock, or opt into quiet ambient soundscapes (off by default).
  • **Museum Placard & QR Provenance:** Press OK for artist, year, medium, collection, license badge, and a scannable QR link to the official museum record.
  • **Accountless Phone Remote:** Enter a temporary 4-character pairing code on your phone browser (`artcommonstv.rabblelabs.com/remote`) to search and send artworks to your TV — no app install or login needed.
  • **75 Languages & Full RTL Support:** Auto-detects your TV language across 75 languages including Arabic, Hebrew, Persian, Urdu, and Pashto. All favorites and preferences stay locally on your TV.
- **Keywords:** art gallery, museum, public domain, paintings, wall art, fine art, photography, ambient, free, no ads

### German (`de`)
- **App Name:** Art Commons TV
- **Short Description:** Kostenlose Museumskunst aus 25 Institutionen in 75 Sprachen. Ohne Werbung oder Konto.
- **Full Description:**
  Verwandeln Sie Ihren VIDAA-Fernseher in eine ruhige Museumswand mit Art Commons TV — einer vollständig kostenlosen, werbefreien Open-Source-Galerie mit geprüften gemeinfreien Meisterwerken aus 25 Museen und Archiven weltweit. Mit 12 kuratierten Ausstellungen, 6 Farbpaletten, 5 Museums-Passepartouts, automatischen Hochformat-Diptychen, Werk-Anheftung, Abend-Dimmung, QR-Werkangaben, Smartphone-Steuerung ohne Konto und 75 automatisch erkannten Sprachen.

### Spanish (`es`)
- **App Name:** Art Commons TV
- **Short Description:** Arte gratis de 25 museos mundiales en 75 idiomas. Sin anuncios ni cuentas.
- **Full Description:**
  Convierte tu televisor VIDAA en una galería serena con Art Commons TV: una colección gratuita, sin anuncios y de código abierto con obras verificadas de dominio público y acceso abierto de 25 museos y archivos del mundo. Incluye 12 exposiciones curadas, 6 paletas de color, 5 paspartús de museo, dípticos verticales automáticos, fijación de obras, atenuación nocturna, ficha de obra con QR oficial, control móvil sin cuenta y 75 idiomas detectados automáticamente.

### French (`fr`)
- **App Name:** Art Commons TV
- **Short Description:** Art gratuit de 25 musées mondiaux en 75 langues. Sans pub, compte ni abonnement.
- **Full Description:**
  Transformez votre téléviseur VIDAA en mur de musée apaisant avec Art Commons TV — une galerie entièrement gratuite, sans publicité et open source réunissant des chefs-d'œuvre vérifiés du domaine public et en libre accès provenant de 25 musées et archives du monde entier. Profitez de 12 expositions thématiques, 6 palettes chromatiques, 5 passe-partout de musée, diptyques portrait automatiques, épinglage d'œuvres, atténuation nocturne, cartels avec code QR, télécommande mobile sans compte et 75 langues.

### Arabic (`ar` — RTL Showcase Storefront)
- **App Name:** Art Commons TV
- **Short Description:** معرض فني مجاني من 25 متحفاً عالمياً بـ 75 لغة. بلا إعلانات أو حسابات.
- **Full Description:**
  حوّل تلفاز VIDAA إلى جدار متحف هادئ مع Art Commons TV — معرض مفتوح المصدر ومجاني تماماً وخالٍ من الإعلانات يعرض روائع فنية موثّقة من الملكية العامة والوصول المفتوح من 25 متحفاً وأرشيفاً ثقافياً حول العالم، بما في ذلك متحف المتروبوليتان، ومتحف ريكز، ومتحف الفن الإسلامي والمخطوطات الفارسية، ومتحف فيكتوريا وألبرت، ومتحف سميثسونيان. يضم 12 معرضاً منسقاً، و6 لوحات لونية، و5 أنماط إطارات متحفية، وعرضاً ثنائياً تلقائياً للأعمال الرأسية، وتعتيماً مسائياً، وبطاقة تعريف مع رمز QR للمصدر الرسمي، وتحكماً عبر الهاتف دون حساب، ودعماً كاملاً للغة العربية و75 لغة عالمية.
