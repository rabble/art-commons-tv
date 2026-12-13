# VIZIO OS / SmartCast & Walmart `onn.` (VIZIO OS) — Submission Pack

## 1. Release Target & Technical Summary

| Field | Value |
| :--- | :--- |
| **Target Platforms** | VIZIO OS / SmartCast TVs & Walmart `onn.` TVs powered by VIZIO OS |
| **Build Target** | `vizio` (`node platforms/build-web.mjs vizio` → `build/tv/vizio/`, packaged as `art-commons-tv-vizio.zip`) |
| **Architecture** | Hosted HTTPS ES2019 HTML5 Web App (Chromium 79+ baseline, zero external JS frameworks) |
| **Resolution** | 1920×1080 logical UI (responsive scaling for 720p/1080p/4K panels) |
| **Languages** | **75 UI languages** with automatic browser/OS locale detection and full **5-script RTL support** (`ar`, `he`, `fa`, `ur`, `ps`) |
| **Catalog Scope** | **25 world museums & cultural archives** · 200+ bundled offline starter artworks · 12 Curated Exhibitions · 6 Color Palettes |
| **Monetization** | 100% Free · No Ads · No Subscriptions · No In-App Purchases · No Account |
| **Publisher** | Rabble Labs Limited |
| **Website / Gallery** | `https://artcommonstv.rabblelabs.com` · `https://artcommonstv.rabblelabs.com/app` |
| **Phone Remote** | `https://artcommonstv.rabblelabs.com/remote` (ephemeral 4-character pairing code, zero PII, 30-min expiry) |
| **Privacy Policy** | `https://artcommonstv.rabblelabs.com/privacy-policy` |
| **Support Email** | `commons@commonsframe.org` |

> **Critical Platform Distinction:** Walmart sells two separate `onn.` TV product lines:
> - **`onn.` TVs powered by VIZIO OS** run VIZIO's hosted HTML5 CastOS runtime and are covered by this submission pack. **Do not attempt to sideload an Android APK onto VIZIO OS / SmartCast.**
> - **`onn.` Google TV streaming boxes and TVs** run Google TV / Android TV and are already covered by our Google Play TV submission ([`google-tv-android.md`](google-tv-android.md)).

---

## 2. Build, Hosting & TV Labs SmartCast Smoke Testing

Adapted from Divine TV's real-world SmartCast QA workflow, the hosted CastOS candidate can be exercised on physical SmartCast hardware via **TV Labs** before VIZIO partner certification:

### 2.1 Build & Stage Over HTTPS

From the repository root (Node.js 22+):

```sh
npm ci --prefix platforms
node platforms/build-web.mjs vizio
node --test app-webos-classic/tests/*.test.js platforms/tests/*.test.mjs
```

Deploy the contents of `build/tv/vizio/` (or the extracted `art-commons-tv-vizio.zip` from the Team Test Kit) to the root of a publicly reachable **HTTPS** test origin with a valid TLS certificate:
- Serve `index.html`, `css/`, `js/`, `assets/`, and `build-info.json` at their packaged paths.
- **No staff authentication wall:** An interactive login/SSO page in front of the origin prevents SmartCast TVs and TV Labs sessions from launching the viewer.
- Ensure `https://media.artcommonstv.rabblelabs.com` (artwork images & live catalog JSON) and `/api/pair/*` (optional Phone Remote) are reachable from the test TV's network.

### 2.2 TV Labs Physical SmartCast Smoke Runner

TV Labs supports reserving a physical SmartCast TV over ChromeDriver / SmartCast WebDriver, launching an HTTPS app URL, sending real remote commands, and capturing session video for layout and focus review:
- [SmartCast WebDriver Guide](https://docs.tvlabs.ai/platform/integrations/appium/smartcast-webdriver)
- [TV Labs Getting Started](https://docs.tvlabs.ai/platform/integrations/appium/getting-started)
- [SmartCast Local Development (HTTP Tunneling)](https://docs.tvlabs.ai/platform/platforms/smartcast)

With a TV Labs workspace authorized for SmartCast devices, export `TVLABS_API_KEY` from your secret store and set `ART_COMMONS_TEST_URL` to the deployed HTTPS viewer URL, then execute a smoke flow that verifies:
1. **Cold launch (zero account):** App opens directly to full-screen artwork within seconds, no login prompt, no ad gate.
2. **D-Pad navigation:** Press **Right** and **Left** to verify smooth crossfade between artworks and proper aspect-ratio framing (including automatic Portrait Diptych pairing).
3. **Museum Placard & QR:** Press **OK / Select** to open the Museum Placard; confirm legible artist, title, date, medium, institution, license badge, and scannable QR code; press **Back** to dismiss and restore focus.
4. **Favorites & Pin/Hold:** Press **Up** to save/remove Favorite (confirm toast); press **Play/Pause** to Pin/Hold the current artwork and verify rotation pauses.
5. **Bottom Shelf & 75 Languages:** Press **Down** to open the Bottom Shelf; navigate across Feeds, 12 Curated Exhibitions, 6 Color Palettes, 25 Museums & Archives, Phone Remote, and Frame Settings (Mat Styles, Auto-Diptych, Evening Dimming, Ambient Clock, Language selector).
6. **Clean Back & Exit:** Press **Back** to dismiss the shelf; press **Back** at gallery root to verify the Exit confirmation dialog (*Keep Viewing* focused by default) and clean exit handling.
7. **Session Video Review:** Inspect the TV Labs recording for 10-foot safe margins (5% inset), focus ring contrast, dark gallery mat rendering, and smooth transitions. For interactive debugging without a hosted HTTPS origin, TV Labs also supports forwarding a local HTTP server into a reserved SmartCast session.

---

## 3. VIZIO Partner Portal, Companion SDK & Airtable Intake Checklist

VIZIO SmartCast distribution and the **VIZIO SmartCast Companion SDK** require partner approval through VIZIO's content partner intake flow:
- [VIZIO Content Partners](https://www.vizio.com/en/content-partners)
- [VIZIO Developer Portal & Specs](https://docs.developer.vizio.com/)
- [VIZIO App Partner Intake Form (Airtable)](https://airtable.com/appJT61WgvnIrJPD5/shrxrU1N32YcnSNKL)

### Ready-to-Submit Partner Intake Draft

| Intake Field | Value for Art Commons TV |
| :--- | :--- |
| **Applicant Type** | App |
| **Company / Legal Entity** | Rabble Labs Limited |
| **App Name** | Art Commons TV |
| **Website** | `https://artcommonstv.rabblelabs.com` |
| **Live Demo URL** | `https://artcommonstv.rabblelabs.com/app` |
| **Business Model** | 100% Free public-interest cultural gallery. Zero ads, zero subscriptions, zero in-app purchases, zero user tracking. |
| **Other Platforms** | Packaged for LG webOS, Samsung Tizen, Google TV / Android TV, Roku, Amazon Fire TV / Vega OS, VIDAA, Whale TV, Titan OS, and TiVo OS. |
| **Company & App Overview** | Art Commons TV brings verified public-domain and open-access art, prints, and photography from 25 world museums and archives directly to living-room TVs. It launches straight into full-screen art with zero sign-in, supports 75 languages (including RTL), curated exhibitions, room-matching color palettes, museum mats, automatic portrait diptychs, and an optional accountless Phone Remote. |
| **Developer Request** | Requesting access to the current SmartCast Companion SDK, instructions for testing on a provisioned SmartCast TV, the supported VIZIO and `onn.` powered by VIZIO device matrix, and the VIZIO OS app certification route. |

### Companion SDK Integration Checklist (Post-Approval)
- [ ] Confirm required SmartCast Companion SDK script/bridge version and app-exit API for VIZIO OS certification.
- [ ] Verify VIZIO remote hardware key codes (`Back`, `Exit`, `Play/Pause`, `Info`) on provisioned VIZIO and `onn.` VIZIO OS firmware.
- [ ] Confirm icon, tile, and hero banner artwork dimensions from the current VIZIO Partner Asset Guide.
- [ ] Confirm VIZIO TV native screensaver / power-save compliance (Art Commons TV uses zero wake-locks and zero hidden video loops).

---

## 4. Remote, Focus & Presentation QA Checklist

Record TV model, VIZIO OS / SmartCast firmware version, Chromium engine version, hosted candidate SHA-256, and pass/fail per check:

| Check | Expected Result |
| :--- | :--- |
| **Cold start & offline resilience** | Full-screen artwork renders promptly; bundled 200+ starter catalog prevents blank failure if live catalog refresh is slow. |
| **D-Pad focus & navigation** | High-contrast 10-foot focus indicators on every control; Left/Right switch artwork, Up toggles Favorite, OK opens Museum Placard, Down opens Bottom Shelf. |
| **Portrait Auto-Diptych & Mats** | Vertical works automatically pair side-by-side in Auto-Diptych mode; all 5 mat styles (Dark Gallery, Warm Linen, Museum White, Charcoal Matte, Fill Screen) frame cleanly without clipping. |
| **Pin/Hold & Evening Comfort** | Play/Pause pins current artwork across relaunches; Evening Dimming (`Auto at Dusk`, `70%`, `45%`) and burn-in-safe Ambient Clock work smoothly. |
| **75 Languages & RTL** | Auto-detects TV locale; manual switch in Frame Settings updates UI immediately; RTL layouts (`ar`, `he`, `fa`, `ur`, `ps`) mirror cleanly without overlapping text. |
| **Accountless Phone Remote** | Opening Phone Remote displays a 4-character ephemeral pairing code and QR code; sending/pinning an artwork from a phone browser updates the TV in real time; cancelling/disconnecting cleans up state. |
| **Audio & Screensaver policy** | Ambient soundscapes default strictly to **Off**; app never hijacks audio focus and never blocks VIZIO's native screensaver or eco-power timers. |
| **Back & Exit lifecycle** | Back dismisses active overlays first; Back at root opens exit confirmation (*Keep Viewing* default); confirming Exit returns cleanly to VIZIO Home. |

---

## 5. Review-Safe Store Listing Copy

### English (`en-US`)
- **App Title:** Art Commons TV
- **Short Description:** Free museum art from 25 world institutions. 75 languages. No ads, no accounts.
- **Full Description:**
  Turn your VIZIO TV into a calm, living museum wall with Art Commons TV — a completely free, ad-free, open-source gallery showcasing verified public-domain and open-access art, prints, and photography from 25 world museums and cultural archives.

  Open the app and enjoy full-screen art immediately — with zero sign-in, zero subscriptions, and zero tracking. Explore masterpieces from The Metropolitan Museum of Art, Rijksmuseum, National Gallery of Art, Art Institute of Chicago, Cleveland Museum of Art, Smithsonian Open Access, Harvard Art Museums, Victoria and Albert Museum, Europeana, National Museum of Korea, Tokyo & Kyoto National Museums, Te Papa Tongarewa, the U.S. National Park Service, and more.

  **Designed for Living Rooms**
  • **12 Curated Exhibitions & 6 Color Palettes:** Browse themed shows (*Edo Rain & Mist*, *Quiet Dutch Interiors*, *National Parks at Golden Hour*, *Great Seascapes*) or filter by room-matching color palettes (*Warm Earth*, *Deep Blues*, *Monochrome & Ink*).
  • **Museum Mats & Auto-Diptychs:** Choose Dark Gallery Mat, Warm Linen, Museum White, Charcoal Matte, or Fill Screen — with automatic side-by-side diptych pairing for portrait works.
  • **Pin/Hold & Evening Comfort:** Press Play/Pause to pin a favorite work to your screen, enable auto-dusk evening dimming, add a subtle corner clock, or opt into gentle ambient soundscapes (off by default).
  • **Museum Placard & QR Provenance:** Press OK on any work for artist, date, medium, collection, license badge, and a scannable QR code linking to the official museum record.
  • **Accountless Phone Remote:** Enter a temporary 4-character pairing code in your phone browser (`artcommonstv.rabblelabs.com/remote`) to search the catalog and send or pin artworks to your TV — no mobile app or account needed.
  • **75 Languages & Private by Design:** Automatically adapts to your TV's language across 75 languages (including RTL scripts). Favorites and settings stay strictly on your TV.
- **Keywords:** art gallery, museum, public domain, paintings, wall art, fine art, photography, ambient, free, no ads

### Spanish (`es-MX` / `es-US`)
- **App Title:** Art Commons TV
- **Short Description:** Arte gratis de 25 museos mundiales en 75 idiomas. Sin anuncios ni cuentas.
- **Full Description:**
  Convierte tu televisor VIZIO en una galería serena con Art Commons TV: una colección gratuita, sin anuncios y de código abierto con obras maestras verificadas de dominio público y acceso abierto de 25 museos y archivos culturales de todo el mundo.

  Se abre directamente en pantalla completa sin registro, sin suscripciones y sin rastreo. Incluye 12 exposiciones curadas, 6 paletas de color, 5 estilos de paspartú de museo, dípticos verticales automáticos, fijación de obras, atenuación nocturna, ficha de obra con código QR oficial, control móvil sin cuenta y soporte automático para 75 idiomas.

### French (`fr-CA`)
- **App Title:** Art Commons TV
- **Short Description:** Art gratuit de 25 musées mondiaux en 75 langues. Sans pub, compte ni abonnement.
- **Full Description:**
  Transformez votre téléviseur VIZIO en mur de musée apaisant avec Art Commons TV — une galerie entièrement gratuite, sans publicité et open source réunissant des chefs-d'œuvre vérifiés du domaine public et en libre accès provenant de 25 musées et archives du monde entier.

  Démarrez directement en plein écran sans compte, sans abonnement et sans suivi. Profitez de 12 expositions thématiques, 6 palettes chromatiques, 5 passe-partout de musée, diptyques portrait automatiques, épinglage d'œuvres, atténuation nocturne, cartels vérifiés avec code QR, télécommande mobile sans compte et 75 langues détectées automatiquement.
