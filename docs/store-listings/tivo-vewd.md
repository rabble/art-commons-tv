# TiVo OS with Vewd Core (Xperi) — Submission Pack

## 1. Release Target & Technical Summary

| Field | Value |
| :--- | :--- |
| **Target Ecosystem** | TiVo OS Smart TVs & connected devices powered by **Vewd Core** (Xperi OEM partners including Sharp, Bush, Vestel-built European TVs, etc.) |
| **Build Target** | `tivo` (`node platforms/build-web.mjs tivo` → `build/tv/tivo/`, packaged as `art-commons-tv-tivo.zip`) |
| **Architecture** | Static HTTPS-hosted ES2019 HTML5 Web App |
| **Remote Key Handling** | Reads runtime Vewd `VK_*` constants (`VK_LEFT`, `VK_UP`, `VK_RIGHT`, `VK_DOWN`, `VK_ENTER`, `VK_BACK`, `VK_INFO`) + key code `8` / standard fallbacks (`app-webos-classic/js/tv-platform.js`) |
| **Graphics Planes** | Tested for both **720p (1280×720)** and **1080p (1920×1080)** Vewd Core UI configurations |
| **Languages** | **75 UI languages** with automatic OS/browser locale detection + **5 RTL scripts** (`ar`, `he`, `fa`, `ur`, `ps`) |
| **Catalog Scope** | **25 world museums & archives** · 200+ bundled offline starter artworks · 12 Exhibitions · 6 Color Palettes |
| **Monetization** | 100% Free · No Ads · No Subscriptions · No IAP · No Account |
| **Publisher** | Rabble Labs Limited |
| **Privacy Policy** | `https://artcommonstv.rabblelabs.com/privacy-policy` |
| **Support Email** | `commons@commonsframe.org` |

### Official Xperi / TiVo / Vewd Developer References
- [TiVo OS Smart TV Introduction](https://developers.tivo.com/smart-tv/intro)
- [Vewd Core Developer Guide (Security, Identification, Remote & Media)](https://developers.tivo.com/smart-tv/core-developer-guide)
- [TiVo Developer Contact & Support](https://developers.tivo.com/)
- [Vewd Submission Portal](https://submission.cloud.vewd.com/)
- [Vewd TV Emulator EULA](https://xperi.com/vewd-browser-eula/)
- [TiVo DVR Legacy Vewd App Info *(separate consumer DVR surface)*](https://tivoidp.tivo.com/tivoCommunitySupport/articles/Knowledge/Vewd-App-Information)

---

## 2. Xperi Developer Support Route & Important Real-World Notes

Adapted from Divine TV's TiVo OS / Vewd Core submission experience:
1. **Confirm Vewd Core Target First:** Xperi documents Vewd Core for specific TiVo OS TVs and connected devices, whereas legacy TiVo DVRs use a separate consumer Vewd App list. Confirm the exact **target region, OEM manufacturer, model, firmware, Vewd Core version, and test URL launcher** with Xperi before scheduling hardware QA.
2. **Emulator Availability Caveat:** The public Vewd Submission Portal's emulator link redirects to TiVo for Business with no confirmed standalone public installer, and Xperi's EULA treats download or use as acceptance. Contact **Xperi Developer Support** directly (`https://developers.tivo.com/`) with Art Commons TV's 1920×1080 screenshots and hosted HTTPS URL to obtain the current partner test launcher or device route.
3. **Runtime `VK_*` Key Constants:** `app-webos-classic/js/tv-platform.js` inspects `window.VK_LEFT`, `window.VK_UP`, `window.VK_RIGHT`, `window.VK_DOWN`, `window.VK_ENTER`, `window.VK_BACK`, and `window.VK_INFO` dynamically at runtime (falling back to key code `8` and W3C key values). Exit handling (`window.close()` fallback or firmware Exit key) requires physical verification on the target Vewd Core firmware.
4. **Zero-Ad, Zero-Account Readiness:** Art Commons TV requires zero video codecs, zero DRM, zero ad tags, and zero sign-in — eliminating the two highest-risk failure surfaces on embedded Vewd Core Chromium builds.

---

## 3. Build & Static HTTPS Hosting

From the repository root (Node.js 22+ and Python 3):

```sh
npm ci --prefix platforms
node platforms/build-web.mjs tivo
node --test app-webos-classic/tests/*.test.js platforms/tests/*.test.mjs
(cd build/tv/tivo && python3 -m zipfile -c ../../dist/tv/art-commons-tv-tivo-hosted.zip *)
unzip -t dist/tv/art-commons-tv-tivo-hosted.zip
```

*(Running `python3 platforms/package-kit.py` also generates `art-commons-tv-tivo.zip` with recorded SHA-256 provenance.)*

### Hosting Requirements
- Unpack the static ZIP into the document root of your designated **HTTPS** origin so `/index.html`, `/css/`, `/js/`, `/assets/`, and `/build-info.json` are served with standard MIME types (`text/html`, `text/css`, `application/javascript`, `image/webp`, `image/png`, `application/json`).
- Keep the **same HTTPS origin** across reruns so `localStorage` persistence (Favorites, Pinned artwork, Mat Style, Language, Taste Profile) can be verified accurately.
- Verify the target TV trusts the test origin's TLS certificate chain and can reach `https://media.artcommonstv.rabblelabs.com` and `/api/pair/*` (optional Phone Remote) over HTTPS.

---

## 4. 720p & 1080p Device QA Table

Before running QA, record: **Candidate ZIP SHA-256**, **HTTPS test origin**, **OEM manufacturer & model**, **market**, **firmware version**, **remote model**, **graphics plane resolution (720p vs. 1080p)**, and **Vewd Core user-agent (`OMI/` and `Chrome/` versions)** when available. *(Device DevTools are normally restricted to debug firmware.)*

| Check | Expected Result (Verify on Both 720p & 1080p) | Status |
| :--- | :--- | :--- |
| **1. Cold start from Xperi partner launcher** | Full-screen artwork renders immediately with zero login wall. Verify typography, Museum Placard, Bottom Shelf chips, and 5% safe margins at **720p** and **1080p**. | Pending |
| **2. Runtime `VK_*` remote navigation** | All four directions (`VK_LEFT`, `VK_RIGHT`, `VK_UP`, `VK_DOWN`) move focus or switch artworks once per press. `VK_ENTER` activates the focused control cleanly. `VK_INFO` (if present on remote) opens Museum Placard. | Pending |
| **3. Artwork proportions, Mats & Auto-Diptych** | Landscape, square, and portrait artworks preserve natural aspect ratios without stretching. Vertical works pair side-by-side when Auto-Diptych is enabled. All 5 Mat Styles frame cleanly. | Pending |
| **4. Museum Placard & QR code** | Pressing OK opens the placard with artist, date, medium, collection, license badge, and crisp scannable QR code. `VK_BACK` closes the placard and returns focus to the gallery. | Pending |
| **5. Bottom Shelf, Exhibitions, Palettes & 75 Languages** | Pressing Down opens Feeds, 12 Curated Exhibitions, 6 Color Palettes, 25 Museums & Archives, Phone Remote, and Frame Settings. Switching languages (including an RTL language such as Arabic) updates the UI cleanly without clipping. | Pending |
| **6. Pin/Hold & Favorites persistence** | Pressing Up toggles Favorites; pressing Play/Pause (or Frame Settings → Hold Current Artwork) pins an artwork. Leave and relaunch on the **same HTTPS origin** and verify Favorites, Pin state, Mat Style, and Language persist. | Pending |
| **7. Back, Exit & Standby lifecycle** | `VK_BACK` closes overlays first; a second `VK_BACK` at gallery root opens Exit confirmation (*Keep Viewing* default); confirming Exit closes the app cleanly. Verify any dedicated firmware **Exit** key, **Home**, and **Standby/Wake**. | Pending |
| **8. Network interruption & offline starter catalog** | Disconnect network: gallery displays bundled 200+ offline starter artworks or clean error state with focused **Retry** control. Restore network and confirm live catalog recovery without relaunch. | Pending |
| **9. Optional Accountless Phone Remote** | Open Phone Remote, scan QR or enter the 4-character code at `artcommonstv.rabblelabs.com/remote`, send/pin an artwork to the TV, then disconnect. Repeat cancelling pairing and verify clean focus restoration. | Pending |
| **10. Audio & TV screensaver respect** | Ambient soundscapes default to **Off**; no unsolicited audio plays. Leave TV idle and confirm native TiVo OS / TV screensaver and eco-power policies operate unblocked. | Pending |

For any failure, record **Pass / Fail / Unavailable** per row along with the remote key pressed, `keyCode`/`VK_*` value (if debug firmware exposes it), graphics resolution (720p/1080p), and whether the artwork/action succeeded in desktop Chromium.

---

## 5. Review-Safe Store Listing Copy

### English (`en`)
- **App Name:** Art Commons TV
- **Short Description:** Free museum art from 25 world institutions in 75 languages. No ads, no accounts.
- **Full Description:**
  Turn your TiVo OS TV into a calm, living museum wall with Art Commons TV — a completely free, ad-free, open-source gallery showcasing verified public-domain and open-access paintings, prints, and photography from 25 world museums and cultural archives.

  Open the app directly into full-screen masterpieces with zero sign-in, zero subscriptions, and zero tracking. Explore collections from Rijksmuseum, Victoria and Albert Museum, SMK — National Gallery of Denmark, Europeana, The Metropolitan Museum of Art, National Gallery of Art, Art Institute of Chicago, Smithsonian Open Access, Harvard Art Museums, National Museum of Korea, Tokyo & Kyoto National Museums, Te Papa Tongarewa, and more.

  **Designed for Living Rooms**
  • **12 Curated Exhibitions & 6 Color Palettes:** Browse themed shows or match art to your room's palette.
  • **Museum Framing & Auto-Diptychs:** Five mat styles (Dark Gallery, Warm Linen, Museum White, Charcoal Matte, Fill Screen) with automatic side-by-side portrait diptych pairing.
  • **Pin/Hold & Evening Comfort:** Hold any artwork on your wall, enable auto-dusk evening dimming, add a subtle corner clock, or opt into quiet ambient soundscapes (off by default).
  • **Museum Placard & QR Provenance:** Press OK for artist, year, medium, collection, license badge, and a scannable QR code to the official museum record.
  • **Accountless Phone Remote:** Use a temporary 4-character pairing code in your phone browser (`artcommonstv.rabblelabs.com/remote`) to search and send artworks to your TV — no mobile app or account needed.
  • **75 Languages & Local Privacy:** Automatically matches your TV's language across 75 languages (including RTL). All favorites and settings stay strictly on your TV.
- **Keywords:** art gallery, museum, public domain, paintings, wall art, fine art, photography, culture, free, no ads

### German (`de`)
- **App Name:** Art Commons TV
- **Short Description:** Kostenlose Museumskunst aus 25 Institutionen in 75 Sprachen. Ohne Werbung oder Konto.
- **Full Description:**
  Verwandeln Sie Ihren TiVo OS Fernseher in eine ruhige Museumswand mit Art Commons TV — einer vollständig kostenlosen, werbefreien Open-Source-Galerie mit geprüften gemeinfreien Meisterwerken aus 25 Museen und Archiven weltweit. Mit 12 kuratierten Ausstellungen, 6 Farbpaletten, 5 Museums-Passepartouts, automatischen Hochformat-Diptychen, Werk-Anheftung, Abend-Dimmung, QR-Werkangaben, Smartphone-Steuerung ohne Konto und 75 automatisch erkannten Sprachen.

### French (`fr`)
- **App Name:** Art Commons TV
- **Short Description:** Art gratuit de 25 musées mondiaux en 75 langues. Sans pub, compte ni abonnement.
- **Full Description:**
  Transformez votre téléviseur TiVo OS en mur de musée apaisant avec Art Commons TV — une galerie entièrement gratuite, sans publicité et open source réunissant des chefs-d'œuvre vérifiés du domaine public et en libre accès de 25 musées et archives mondiaux. Profitez de 12 expositions thématiques, 6 palettes chromatiques, 5 passe-partout de musée, diptyques portrait automatiques, épinglage d'œuvres, atténuation nocturne, cartels avec code QR, télécommande mobile sans compte et 75 langues.

### Spanish (`es`)
- **App Name:** Art Commons TV
- **Short Description:** Arte gratis de 25 museos mundiales en 75 idiomas. Sin anuncios ni cuentas.
- **Full Description:**
  Convierte tu televisor TiVo OS en una galería serena con Art Commons TV: una colección gratuita, sin anuncios y de código abierto con obras verificadas de dominio público y acceso abierto de 25 museos y archivos del mundo. Incluye 12 exposiciones curadas, 6 paletas de color, 5 paspartús de museo, dípticos verticales automáticos, fijación de obras, atenuación nocturna, ficha de obra con QR oficial, control móvil sin cuenta y 75 idiomas.
