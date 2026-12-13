# Titan OS (Philips, JVC & European Smart TVs) — Submission Pack

## 1. Release Target & Technical Summary

| Field | Value |
| :--- | :--- |
| **Target Ecosystem** | Titan OS Smart TVs (Philips, JVC, and European OEM partner models) |
| **Build Target** | `titan` (`node platforms/build-web.mjs titan` → `build/tv/titan/`, packaged as `art-commons-tv-titan.zip`) |
| **Bundled SDK** | Pinned **`@titan-os/sdk` `1.14.0`** (Apache-2.0, bundled untouched via `platforms/titan-entry.mjs` + `esbuild` into `js/titan-sdk.js`, accompanied by `APACHE-2.0.txt` and `THIRD-PARTY-NOTICES.txt`) |
| **Deployment Model** | Hosted HTTPS ES2019 Web App (1920×1080 logical UI) |
| **Commercial Model** | **Free / Non-Commercial** (select Free in Titan Partner Portal — zero AVOD, zero ads, zero IAP, zero payment SDK) |
| **Languages** | **75 UI languages** with automatic OS/browser locale detection (full pan-European coverage + 5 RTL scripts) |
| **Catalog Scope** | **25 world museums & archives** (including Rijksmuseum, SMK National Gallery of Denmark, Victoria and Albert Museum, Europeana, plus Americas/Asia-Pacific collections) |
| **Publisher** | Rabble Labs Limited |
| **Website / Gallery** | `https://artcommonstv.rabblelabs.com` · `https://artcommonstv.rabblelabs.com/app` |
| **Privacy Policy** | `https://artcommonstv.rabblelabs.com/privacy-policy` |
| **Support Email** | `commons@commonsframe.org` |

### Official Titan OS Developer References
- [Titan OS Introduction & Requirements](https://docs.titanos.tv/introduction)
- [Titan SDK Documentation](https://docs.titanos.tv/titan-sdk)
- [Titan OS Publishing Guide](https://docs.titanos.tv/publishing)

---

## 2. Titan SDK Integration & Technical Compliance

Our `titan` build (`platforms/titan-entry.mjs` + `app-webos-classic/js/tv-platform.js`) integrates `@titan-os/sdk 1.14.0` cleanly without breaking desktop preview or non-Titan browsers:

1. **Partner Bridge Detection:** Checks `window.SmartTvA_API` before invoking `getTitanSDK()`, preventing runtime exceptions in browser previews.
2. **Dynamic Back Key Discovery:** Reads `window.COMMONS_TITAN_SDK.deviceInfo.getKeyCodes().BACK.keyCode` at runtime (in addition to standard Back/`Escape`/key code `8`), ensuring consistent Back behavior across Philips/JVC European remotes.
3. **Clean Platform Exit:** Pressing **Back** dismisses active overlays (Museum Placard, Bottom Shelf, Phone Remote) first; pressing **Back** at gallery root opens the exit confirmation dialog (*Keep Viewing* default), and confirming **Exit** invokes `window.SmartTvA_API.exit()`.
4. **Native Accessibility / TTS Integration:** Subscribes to `sdk.accessibility.isTTSSupported()`, `sdk.accessibility.getTTSSettings()`, and `sdk.accessibility.onTTSSettingsChange()`, automatically toggling `enableNativeReader()` / `disableNativeReader()` when the viewer enables Titan OS's built-in screen reader.
5. **Open-Source License Hygiene:** Both `APACHE-2.0.txt` and `THIRD-PARTY-NOTICES.txt` (documenting `@titan-os/sdk 1.14.0`, unmodified Apache-2.0) are written directly into `build/tv/titan/` on every build.
6. **Free / Non-Commercial Simplification:** Unlike AVOD submissions that require ad SDK integration, TCF/GDPR consent flows, and seller verification, Art Commons TV is **Free / Non-Commercial** with **zero ads, zero tracking, zero cookies for advertising, and zero personal data collection** — simplifying European GDPR compliance and Titan QA review.

---

## 3. Build, Hosted HTTPS Deployment & Reviewer QA Steps

### 3.1 Build & Verify Candidate

```sh
npm ci --prefix platforms
node platforms/build-web.mjs titan
node --test app-webos-classic/tests/*.test.js platforms/tests/*.test.mjs
```

Confirm `build/tv/titan/` contains `index.html` (injecting `window.COMMONS_TV_PLATFORM="titan"` and `<script src="js/titan-sdk.js"></script>`), `js/titan-sdk.js`, `APACHE-2.0.txt`, `THIRD-PARTY-NOTICES.txt`, `css/`, `assets/`, and `build-info.json`.

### 3.2 Hosted HTTPS Deployment Checklist
- Deploy `build/tv/titan/` to a dedicated production/staging HTTPS URL with TLS 1.2+ and a widely trusted certificate chain.
- **Confirm reviewer reachability:** Verify the hosted URL returns HTTP 200 directly from European IP ranges with **no authentication gate, no Cloudflare bot challenge, and no geo-block**.
- Confirm CORS/TLS reachability for `https://media.artcommonstv.rabblelabs.com` (catalog & WebP/JPEG artwork media) and `/api/pair/*` (optional Phone Remote).

### 3.3 Titan OS Reviewer QA Walkthrough (Include in Portal Notes)

Provide these exact steps in the Titan OS publishing portal's reviewer test instructions:

1. **Cold Launch (No Login):** Open Art Commons TV from the Titan launcher. Confirm full-screen museum artwork loads immediately with zero sign-in prompt, zero paywall, and zero advertisements.
2. **Artwork Browsing:** Press **Right** / **Left** to advance and return across artworks. Confirm crisp 1080p/4K framing and automatic side-by-side Portrait Diptych pairing on vertical works.
3. **Museum Placard & QR:** Press **OK / Enter** to display artist, title, date, medium, institution, license badge (`CC0` / `Public Domain` / open-access CC), and QR code to the official museum source. Press **Back** to close.
4. **Favorites & Pin/Hold:** Press **Up** to save/remove Favorite (persists across relaunches). Press **Play/Pause** to pin/hold the current artwork or resume rotation.
5. **Bottom Shelf & European Localization:** Press **Down** to explore 12 Curated Exhibitions, 6 Color Palettes, 25 Museums & Archives, Accountless Phone Remote (`artcommonstv.rabblelabs.com/remote`), and Frame Settings (5 Mat Styles, Auto-Diptych, Evening Dimming, Minimal Clock, Ambient Sound defaulted to Off, and 75-language selector with auto-detection).
6. **Accessibility (TTS):** Enable Titan OS Text-to-Speech in TV settings and confirm Art Commons TV activates `enableNativeReader()` cleanly without errors.
7. **Back & Exit Lifecycle:** Press **Back** inside any overlay to dismiss it first; press **Back** at gallery root to open the exit confirmation dialog; select **Exit** to verify `SmartTvA_API.exit()` returns cleanly to Titan Home.
8. **Offline Resilience:** Disconnect network and confirm bundled offline starter artworks and retry controls remain navigable with zero crash or focus trap.

---

## 4. Review-Safe Store Listing Copy (European Priority Storefronts)

### English (`en-GB` / `en`)
- **App Name:** Art Commons TV
- **Short Description:** Free museum art from 25 world institutions in 75 languages. No ads, no accounts.
- **Full Description:**
  Transform your TV into a calm, living museum wall with Art Commons TV — a completely free, ad-free, open-source cultural gallery showcasing verified public-domain and open-access art, prints, and photography from 25 world museums and cultural archives.

  Open the app directly into full-screen masterpieces with zero sign-in, zero subscriptions, and zero tracking. Enjoy collections from Rijksmuseum, Victoria and Albert Museum, SMK — National Gallery of Denmark, Europeana, The Metropolitan Museum of Art, National Gallery of Art, Art Institute of Chicago, Smithsonian Open Access, Harvard Art Museums, National Museum of Korea, Tokyo & Kyoto National Museums, Te Papa Tongarewa, and more.

  **Crafted for Living Rooms**
  • **12 Curated Exhibitions & 6 Color Palettes:** Discover themed shows (*Quiet Dutch Interiors*, *Edo Rain & Mist*, *Great Seascapes*, *Botanical Plates*) or match art to your interior palette.
  • **Museum Mats & Auto-Diptychs:** Five framing styles (Dark Gallery, Warm Linen, Museum White, Charcoal Matte, Fill Screen) with automatic side-by-side diptych pairing for portrait works.
  • **Evening Comfort & Pin/Hold:** Pin any artwork with Play/Pause, activate auto-dusk dimming, toggle a subtle corner clock, or opt into quiet ambient soundscapes (off by default).
  • **Museum Placard & QR Provenance:** Press OK on any artwork for full attribution, license badge, and a scannable QR code to the official museum record.
  • **Accountless Phone Remote:** Use a temporary 4-character code from your phone browser to search and display works on your TV — no mobile app or account required.
  • **75 Languages & Privacy by Design:** Automatically detects your TV language across 75 languages (including RTL). All favorites and settings stay strictly on your TV.
- **Keywords:** art gallery, museum, public domain, paintings, fine art, culture, free, no ads, wall art

### German (`de-DE`)
- **App Name:** Art Commons TV
- **Short Description:** Kostenlose Museumskunst aus 25 Institutionen in 75 Sprachen. Ohne Werbung oder Konto.
- **Full Description:**
  Verwandeln Sie Ihren Fernseher in eine ruhige Museumswand mit Art Commons TV — einer vollständig kostenlosen, werbefreien Open-Source-Kulturgalerie mit geprüften gemeinfreien Meisterwerken aus 25 Museen und Archiven weltweit (darunter Rijksmuseum, Victoria and Albert Museum, Europeana, Metropolitan Museum of Art und Art Institute of Chicago). Mit 12 kuratierten Ausstellungen, 6 Farbpaletten, 5 Museums-Passepartouts, automatischen Hochformat-Diptychen, Werk-Anheftung, Abend-Dimmung, QR-Werkangaben, Smartphone-Steuerung ohne Konto und 75 automatisch erkannten Sprachen.

### French (`fr-FR`)
- **App Name:** Art Commons TV
- **Short Description:** Art gratuit de 25 musées mondiaux en 75 langues. Sans pub, sans compte, sans abonnement.
- **Full Description:**
  Transformez votre téléviseur en mur de musée apaisant avec Art Commons TV — une galerie culturelle entièrement gratuite, sans publicité et open source réunissant des chefs-d'œuvre vérifiés du domaine public et en libre accès de 25 musées et archives mondiaux (Rijksmuseum, Victoria and Albert Museum, Europeana, Metropolitan Museum of Art, National Gallery of Art…). Inclut 12 expositions curatées, 6 palettes chromatiques, 5 passe-partout de musée, diptyques portrait automatiques, épinglage d'œuvres, atténuation nocturne, cartels vérifiés avec QR code, télécommande mobile sans compte et 75 langues.

### Spanish (`es-ES`)
- **App Name:** Art Commons TV
- **Short Description:** Arte gratis de 25 museos mundiales en 75 idiomas. Sin anuncios, cuentas ni cuotas.
- **Full Description:**
  Convierte tu televisor en una galería serena con Art Commons TV: una galería cultural gratuita, sin anuncios y de código abierto con obras verificadas de dominio público y acceso abierto de 25 museos y archivos del mundo (Rijksmuseum, Victoria and Albert Museum, Europeana, Museo Metropolitano de Arte y más). Incluye 12 exposiciones curadas, 6 paletas de color, 5 paspartús de museo, dípticos verticales automáticos, fijación de obras, atenuación nocturna, ficha con QR oficial, control móvil sin cuenta y 75 idiomas.

### Italian (`it-IT`)
- **App Name:** Art Commons TV
- **Short Description:** Arte gratuita da 25 musei mondiali in 75 lingue. Senza pubblicità né account.
- **Full Description:**
  Trasforma il tuo televisore in una galleria d'arte silenziosa con Art Commons TV: una raccolta gratuita, senza pubblicità e open source di capolavori verificati di pubblico dominio e ad accesso aperto provenienti da 25 musei e archivi culturali del mondo. Include 12 mostre curate, 6 palette cromatiche, 5 cornici museali, dittici verticali automatici, blocco dell'opera, attenuazione serale, scheda opera con QR ufficiale, telecomando da smartphone senza account e 75 lingue rilevate automaticamente.

### Dutch (`nl-NL`)
- **App Name:** Art Commons TV
- **Short Description:** Gratis museumkunst uit 25 wereldmusea in 75 talen. Geen reclame, geen account.
- **Full Description:**
  Verander je televisie in een rustige museumwand met Art Commons TV — een volledig gratis, reclamevrije open-source kunstgalerij met geverifieerde publiek-domein- en open-access-meesterwerken uit 25 musea en archieven wereldwijd, waaronder het Rijksmuseum, Europeana, Victoria and Albert Museum en The Metropolitan Museum of Art. Met 12 gecureerde tentoonstellingen, 6 kleurenpaletten, 5 passe-partouts, automatische staande tweeluiken, avonddimming, QR-bronvermelding, telefoonbediening zonder account en 75 talen.
