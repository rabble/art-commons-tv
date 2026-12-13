# Whale TV (Whale OS 10 & Earlier Whale OS) — Submission Pack

## 1. Release Targets & Technical Summary

Whale TV ships two distinct runtime generations across partner OEM televisions (RCA, JVC, Sharp, Philips regional lines, and independent European/LATAM/APAC brands). Submit the matching artifact for each OS generation:

| Field | Whale OS 10 (Android 13 ARM) | Earlier Whale OS (Linux / HTML5) |
| :--- | :--- | :--- |
| **Artifact** | Zero-GMS Android APK (`dist/tv/art-commons-tv-android.apk`) | Hosted ES2019 HTML5 viewer (`build/tv/whale/` → `art-commons-tv-whale.zip`) |
| **Package / App ID** | `org.artcommonstv.android` (Android API 24+, ARMv7/ARM64 compatible) | Hosted HTTPS origin served to Whale browser runtime |
| **Target Hardware** | Whale OS 10 Android 13 TVs (documented T962D4 4K & T950D4 2K families; Android product `WhaleTV`) | Legacy Linux-based Whale OS TVs with HTML5 app launcher |
| **Google Play Services** | **None (Zero GMS dependency)** | N/A |
| **Locale Auto-Detection** | Native Android `LocaleList` bridge (`GalleryWebViewHost`) across **75 languages + 5 RTL scripts** | Browser `navigator.languages` auto-detection across **75 languages + 5 RTL scripts** |
| **Catalog Scope** | **25 museums & archives** · 200+ bundled offline starter artworks · 12 Exhibitions · 6 Palettes | Identical shared viewer & 25-museum catalog |
| **Monetization** | 100% Free · No Ads · No IAP · No Login / No Credentials | 100% Free · No Ads · No IAP · No Login / No Credentials |
| **Publisher** | Rabble Labs Limited | Rabble Labs Limited |
| **Privacy Policy** | `https://artcommonstv.rabblelabs.com/privacy-policy` | `https://artcommonstv.rabblelabs.com/privacy-policy` |
| **Support Email** | `commons@commonsframe.org` | `commons@commonsframe.org` |

> **Zero Ad / Zero Login Review Advantage (Divine TV Lesson):** During Divine TV's Whale TV partner review, ad-supported guest viewing triggered credential/monetization verification questions. **Art Commons TV has zero ads, zero login walls, zero user accounts, and zero monetization** — eliminating credential review friction completely. State explicitly in the Whale Partner Portal reviewer notes: *"No account, no login credentials, and no ads exist anywhere in this app; it launches straight into public-domain museum art."*

---

## 2. Whale Partner Portal & Developer References

- **Partner Portal Login:** `https://developer.whaletv.com/partnerportal/pnrportal/login.do`
- **Whale OS 10 Specifications:** `https://developer.whaletv.com/partnerportal/WhaleOS10/index.jhtml`
- **Whale Linux Emulator (HTML5 viewer):** `https://developer.whaletv.com/partnerportal/WhaleEmulator/index.jhtml`
- **Remote Control Key Assignments:** `https://developer.whaletv.com/partnerportal/RemoteControl/index.jhtml`
- **Development Tools & App Requirements:** `https://developer.whaletv.com/partnerportal/DevelopmentTools/index.jhtml`
- **Whale App Store Update Behavior:** `https://developer.whaletv.com/partnerportal/InAppAppUpdate/index.jhtml`
- **Resource Center & Device Validation Services:** `https://developer.whaletv.com/partnerportal/Resource%20Center/index.jhtml`

---

## 3. Build, Pre-QA & Physical Device Installation

### 3.1 Build Both Whale Targets

```sh
# 1. Build the Whale OS 10 Android APK (zero GMS, bundles 75 languages + offline starter art)
./scripts/build-android-tv.sh
# Output: dist/tv/art-commons-tv-android.apk

# 2. Build the Earlier Whale OS hosted HTML5 viewer
npm ci --prefix platforms
node platforms/build-web.mjs whale
# Output: build/tv/whale/ (packaged into art-commons-tv-whale.zip by platforms/package-kit.py)
```

For Whale App Store production submission of the Whale OS 10 APK, sign with your release distribution keystore (never the local team-test debug key) and verify with `apksigner verify` and `zipalign -c 4`.

### 3.2 Pre-Validation on Android TV 13 (API 33) ARM64 Emulator

Before submitting to Whale device validation, run a full smoke test on an **Android TV API 33 ARM64 AVD** (matching Whale OS 10's Android 13 ARM baseline):

```sh
adb devices -l
adb -s DEVICE_SERIAL install -r dist/tv/art-commons-tv-android.apk
adb -s DEVICE_SERIAL shell am start -W -n org.artcommonstv.android/.GalleryActivity
```

Verify the TV's system WebView meets the Chromium 79+ ES2019 baseline and confirm that the Leanback launcher banner (`320×180` xhdpi) displays cleanly in the launcher grid.

### 3.3 Physical Whale OS 10 & Earlier Whale OS Verification

1. **Confirm OS generation & firmware:** Record exact TV model, Whale OS version (Whale OS 10 Android 13 vs. earlier Linux HTML5 Whale OS), hardware family (`T962D4` 4K / `T950D4` 2K), and system WebView version.
2. **Whale OS 10 APK install & upgrade check:**
   - Sign in to the authorized Whale publisher account and follow the supported partner test-install method (or ADB where permitted on debug units).
   - Verify **Art Commons TV** appears in the Whale TV launcher with its banner and opens smoothly from the remote.
   - **Store update continuity check:** Install a higher `versionCode` signed with the exact same release key and confirm saved Favorites, Pinned artwork, Mat Style, and Language preference persist intact.
3. **Earlier Whale OS hosted viewer check:**
   - Host `build/tv/whale/` over HTTPS with valid TLS and no login gate.
   - Smoke test in the **Whale Linux Emulator** first, then verify on physical earlier-generation Whale hardware via Whale's partner device validation service.

---

## 4. Launcher Banner, Remote & Feature QA Checklist

| Check | Expected Result |
| :--- | :--- |
| **Launcher Banner & Icon** | Crisp `320×180` TV banner and `512×512` icon render cleanly without cropping or jagged scaling on Whale Home. |
| **Zero-Friction Launch** | Launches directly into full-screen museum artwork with zero sign-in, zero ad pre-roll, and zero onboarding wall. |
| **D-Pad & Remote Keys** | `Left`/`Right` change artwork, `Up` toggles Favorite, `OK`/`Select` opens Museum Placard + QR, `Down` opens Bottom Shelf, `Play/Pause` pins/unpins artwork. |
| **Back & Home Lifecycle** | `Back` closes overlays first; `Back` from gallery root opens Exit confirmation (*Keep Viewing* default) and cleanly returns to Whale launcher on confirm. Pressing `Home` and relaunching restores state cleanly. |
| **Auto-Diptych & Mat Styles** | Portrait works pair automatically side-by-side; Dark Gallery, Warm Linen, Museum White, Charcoal Matte, and Fill Screen frame cleanly. |
| **75 Languages & RTL** | Automatically matches TV OS locale via native `LocaleList` (Whale OS 10) or `navigator.languages` (HTML5); RTL languages (`ar`, `he`, `fa`, `ur`, `ps`) align cleanly. |
| **Accountless Phone Remote** | Temporary 4-character pairing code + QR works from any phone browser (`artcommonstv.rabblelabs.com/remote`) with zero account and 30-minute auto-expiry. |
| **Offline & Network Recovery** | Bundled 200+ starter catalog keeps gallery usable offline; disconnecting/reconnecting network recovers cleanly with focused Retry button. |
| **Audio & Screensaver Safety** | Ambient soundscapes default strictly to **Off**; zero audio focus hijack; respects Whale OS power-save and screensaver settings. |

---

## 5. Review-Safe Store Listing Copy

*(Tailored for Whale TV's primary international footprint across Europe, Latin America, North America, and Asia-Pacific.)*

### English (`en`)
- **App Name:** Art Commons TV
- **Short Description:** Free museum art gallery from 25 world institutions in 75 languages. No ads, no accounts.
- **Full Description:**
  Turn your Whale TV into a calm, living museum wall with Art Commons TV — a completely free, ad-free, open-source gallery of verified public-domain and open-access masterpieces from 25 world museums and cultural archives.

  Launch directly into full-screen artwork with no sign-in, no subscription, and no tracking. Explore paintings, woodblock prints, botanical plates, historic architecture, and national park photography from The Metropolitan Museum of Art, Rijksmuseum, National Gallery of Art, Art Institute of Chicago, Cleveland Museum of Art, Smithsonian Open Access, Harvard Art Museums, Victoria and Albert Museum, Europeana, National Museum of Korea, Tokyo & Kyoto National Museums, Te Papa Tongarewa, and more.

  **Highlights**
  • **12 Curated Exhibitions & 6 Color Palettes:** Explore themed shows or match artworks to your room's color palette.
  • **Museum Framing & Auto-Diptychs:** Five mat styles (Dark Gallery, Warm Linen, Museum White, Charcoal Matte, Fill Screen) plus automatic side-by-side pairing for portrait works.
  • **Pin/Hold & Evening Comfort:** Press Play/Pause to pin any artwork, enable auto-dusk dimming, show a subtle corner clock, or opt into quiet ambient soundscapes (off by default).
  • **Museum Placard & QR Provenance:** Press OK for artist, year, medium, collection, license badge, and a scannable QR code to the official museum page.
  • **Accountless Phone Remote:** Enter a temporary 4-character pairing code on your phone browser to search and display artworks on your TV — no app install or login needed.
  • **75 Languages & Local Privacy:** Auto-detects your TV language across 75 languages (including RTL). All favorites and settings stay strictly on your TV.
- **Keywords:** art, museum, gallery, paintings, public domain, free, no ads, fine art, culture, wall art

### Spanish (`es`)
- **App Name:** Art Commons TV
- **Short Description:** Galería gratuita de 25 museos mundiales en 75 idiomas. Sin anuncios ni cuentas.
- **Full Description:**
  Convierte tu Whale TV en una galería serena con Art Commons TV: una colección gratuita, sin anuncios y de código abierto con obras verificadas de dominio público y acceso abierto de 25 museos y archivos del mundo. Incluye 12 exposiciones curadas, 6 paletas de color, 5 paspartús de museo, dípticos verticales automáticos, fijación de obras, atenuación nocturna, fichas con código QR oficial, control móvil sin cuenta y 75 idiomas detectados automáticamente.

### German (`de`)
- **App Name:** Art Commons TV
- **Short Description:** Kostenlose Museumskunst aus 25 Institutionen in 75 Sprachen. Ohne Werbung oder Konto.
- **Full Description:**
  Verwandeln Sie Ihren Whale TV in eine ruhige Museumswand mit Art Commons TV — einer kostenlosen, werbefreien Open-Source-Galerie mit geprüften gemeinfreien Meisterwerken aus 25 Museen und Archiven weltweit. Mit 12 kuratierten Ausstellungen, 6 Farbpaletten, 5 Museums-Passepartouts, automatischen Hochformat-Diptychen, Werk-Anheftung, Abend-Dimmung, Werkangaben mit QR-Code, Smartphone-Steuerung ohne Konto und automatischer Erkennung von 75 Sprachen.

### Portuguese (`pt`)
- **App Name:** Art Commons TV
- **Short Description:** Galeria gratuita de 25 museus mundiais em 75 idiomas. Sem anúncios ou contas.
- **Full Description:**
  Transforme sua Whale TV em uma galeria serena com o Art Commons TV — uma coleção gratuita, sem anúncios e de código aberto com obras verificadas em domínio público e acesso aberto de 25 museus e arquivos globais. Inclui 12 exposições curadas, 6 paletas de cores, 5 estilos de passe-partout, dípticos verticais automáticos, fixação de obras, escurecimento noturno, fichas com QR oficial, controle pelo celular sem conta e suporte automático a 75 idiomas.
