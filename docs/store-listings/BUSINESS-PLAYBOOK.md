# Art Commons TV — TV App Store Business Playbook

**Publisher:** Rabble Labs Limited  
**Product:** Art Commons TV  
**Website:** https://artcommonstv.rabblelabs.com  
**Live Web Gallery:** https://artcommonstv.rabblelabs.com/app/  
**Phone Remote Companion:** https://artcommonstv.rabblelabs.com/remote  
**Privacy Policy:** https://artcommonstv.rabblelabs.com/privacy-policy  
**Team Test Kit:** https://artcommonstv.rabblelabs.com/test-kit/  
**Open-Source License:** Apache-2.0  
**Business Model:** 100% Free, Zero Ads, Zero In-App Purchases, Zero Subscriptions, Zero User Accounts  

---

## 1. Publisher Identity & Legal Profile

Use these canonical values across every TV app store portal, partner onboarding form, legal agreement, and compliance questionnaire so publisher identity stays consistent across all 14 ecosystems:

| Field | Canonical Value |
| :--- | :--- |
| **Legal Entity / Publisher Name** | Rabble Labs Limited |
| **App Name** | Art Commons TV |
| **Primary Website** | https://artcommonstv.rabblelabs.com |
| **Hosted Web Gallery** | https://artcommonstv.rabblelabs.com/app/ |
| **Phone Remote Companion** | https://artcommonstv.rabblelabs.com/remote |
| **Privacy Policy URL** | https://artcommonstv.rabblelabs.com/privacy-policy |
| **Media & Catalog Origin** | https://media.artcommonstv.rabblelabs.com (Cloudflare R2 + Workers, HTTPS only) |
| **Support Email** | `commons@commonsframe.org` (or Rabble Labs partner contact where portal requires corporate domain) |
| **Source Code License** | Apache-2.0 |
| **Monetization Model** | **100% Free / Non-Commercial** — zero ads, zero IAP, zero subscriptions, zero affiliate links, zero data monetization |
| **Authentication / Accounts** | **None** — instant cold launch into full-screen artwork; optional ephemeral 4-character Phone Remote pairing expires after 30 minutes with zero PII |
| **Age / Content Rating** | Everyone / All Ages (IARC 3+ / PEGI 3 / USK 0 / ESRB E) — verified museum fine art and public-domain nature photography |
| **Localization Footprint** | **75 UI languages** (`shared/l10n/locales-meta.json`: 8 inline core + 67 lazy-loaded locales, including 5 RTL languages `ar`, `he`, `fa`, `ur`, `ps`) |
| **Content Provenance** | 25 public museums & cultural archives (`CC0 1.0`, `Public Domain`, and open non-commercial Creative Commons / KOGL licenses); formal attestation in [`CONTENT-RIGHTS-DECLARATION.md`](CONTENT-RIGHTS-DECLARATION.md) |

### Editorial & Review-Safety Guardrails
- **Never name competing or OEM-owned art services** in store metadata, screenshots, reviewer notes, or partner outreach. Position Art Commons TV positively as a free, open-access global cultural gallery.
- **Never claim guaranteed OLED burn-in immunity.** Accurately describe our OLED-considerate defaults (Dark Gallery Mat, 90s default rotation, subtle micro-shifted overlays, and full deferral to each TV OS's native dimming/screensaver policies).
- **Never misstate hardware QA status.** Clearly distinguish build checks, browser/emulator smoke tests, and real physical-TV verification in every submission note.

---

## 2. Strategic Lessons Applied from Divine TV

Rabble Labs already ran a full multi-OS TV launch campaign for **Divine TV** (`divine-tv-flutter`), surfacing concrete portal policies, SDK bottlenecks, and OEM approval behaviors. Art Commons TV inherits every operational lesson while starting from a dramatically simpler compliance posture.

### 2.1 Friction Art Commons TV Avoids vs. Divine TV

| Certification Bottleneck (Divine TV) | Why Art Commons TV Bypasses It |
| :--- | :--- |
| **AVOD / RAF / `app-ads.txt` certification** | Art Commons TV is **100% ad-free**. No Roku Advertising Framework (RAF), no `app-ads.txt` hosting, no demand-partner vetting, no ad-break resume QA, and no ad-revenue share negotiation. |
| **User-Generated Content (UGC) moderation queues** | Every artwork is curated from verified institutional museum and heritage archives. No user uploads, no comments, no reporting/blocking UX required by LG/Samsung/Google/Apple UGC rules. |
| **Account-linking, Keycast & reviewer test credentials** | Zero user accounts and zero sign-in walls. Reviewers launch directly into art; no expiring test accounts, no OAuth/QR login failure loops, and no Whale/VIZIO guest-vs-signed-in policy disputes. |
| **Creator video copyright clearance** | No third-party creator video rights or music sync licensing. All media is verified `CC0 1.0`, `Public Domain`, or open non-commercial museum licensing (backed by [`CONTENT-RIGHTS-DECLARATION.md`](CONTENT-RIGHTS-DECLARATION.md)). |
| **Paid-app tax, banking & merchant verification** | Zero IAP and zero subscriptions eliminate merchant account waits, tax-withholding holds, and platform billing SDK integrations across Roku Pay, Google Play Billing, Amazon IAP, and Samsung Checkout. |

### 2.2 Platform-Specific Lessons That Still Apply

1. **LG webOS (Seller Lounge):**
   - *Divine TV lesson:* LG explicitly warned that large native Flutter bundles can hit memory/performance limits on resource-constrained entry-level webOS TVs, and native ARM IPK eligibility requires coordination with LG contacts and Seller Lounge firmware confirmation.
   - *Art Commons TV strategy:* Ship the featherweight vanilla ES2019 **Classic web IPK (`org.commonsframe.tv.classic`)** first to secure fast, broad approval across **webOS 6–25+**, while continuing the flagship **`flutter-webos` (`org.commonsframe.tv`)** build on the **webOS 26 Re:New+ R&D showcase track**. Both builds configure `screenSaverProperties.preferredType = 3` and `useGalleryMode = true`.

2. **Samsung Tizen (Seller Office):**
   - *Divine TV lesson:* Basic Samsung Seller Office membership enables initial enrollment and U.S. testing, but **global distribution outside the U.S. requires the Samsung Partner Seller Agreement** (corporate business verification / DUNS check), plus proper **Tizen Studio Author + Distributor certificate signing** (`.wgt` files packaged without a Samsung certificate cannot be submitted or installed on retail TVs).
   - *Art Commons TV strategy:* Package the ES2019 Tizen web widget (`ArtCommTV1.ArtCommonsTV`) cleanly with Tizen Studio certificates, request the Partner Seller Agreement immediately so our 75-language catalog can ship globally, and strictly avoid referencing any OEM art service by name.

3. **Roku Channel Store:**
   - *Divine TV lesson:* Local SceneGraph sideload ZIPs **cannot** be submitted to the Roku Channel Store. Publishing requires generating a signed `.pkg` using a **linked physical Roku device or Roku Cloud Emulator access granted by Roku Partner Success**, plus real-device screenshots captured during hardware QA.
   - *Art Commons TV strategy:* Open a Roku Partner Success ticket immediately requesting Cloud Emulator / signing guidance (see [`PARTNER-OUTREACH.md`](PARTNER-OUTREACH.md)). Emphasize our dual-value native BrightScript/SceneGraph **Channel + native `RunScreenSaver()` entry point** with zero RAF and zero billing dependencies.

4. **VIZIO OS / SmartCast (also covers Walmart `onn.` TVs powered by VIZIO):**
   - *Divine TV lesson:* SmartCast does not accept sideloaded Android APKs. Onboarding starts with the **VIZIO Content Partners Airtable intake**, requires VIZIO partner approval for the **SmartCast companion SDK**, and uses **TV Labs** (`TVLABS_API_KEY` + ChromeDriver) to run real-device smoke tests against an unauthenticated HTTPS test origin.
   - *Art Commons TV strategy:* Submit the VIZIO Airtable intake right away (pre-drafted in [`PARTNER-OUTREACH.md`](PARTNER-OUTREACH.md)) highlighting free public-domain cultural content, then run our hosted CastOS build through TV Labs once a SmartCast device slot is reserved.

5. **Whale TV (Whale OS 10 & Legacy Whale HTML5):**
   - *Divine TV lesson:* **Whale OS 10 runs Android 13 on ARM** (T962D4 4K / T950D4 2K hardware) and accepts **zero-GMS APKs** through the Whale TV App Store. Rabble Labs already has an active publisher portal login at https://developer.whaletv.com/partnerportal/pnrportal/login.do from Divine TV. Earlier Whale OS versions use the hosted HTML5 viewer and Whale Linux emulator.
   - *Art Commons TV strategy:* Reuse the existing Rabble Labs publisher portal login to submit our zero-GMS Android APK (`org.artcommonstv.android`, API 24+, ARMv7 + ARM64) for Whale OS 10, noting clearly that guest viewing requires zero login credentials. Keep the hosted HTML5 candidate ready for older Whale OS models.

6. **Titan OS (Philips & JVC Europe):**
   - *Divine TV lesson:* A publisher account for **Rabble Labs Limited** already exists on Titan OS from Divine TV. Titan validates hosted web apps against its own browser runtime and requires the official SDK.
   - *Art Commons TV strategy:* Our hosted Titan candidate already bundles pinned **`@titan-os/sdk` `1.14.0`** (Apache-2.0) for documented Back key and accessibility handling. Submit under the existing `Rabble Labs Limited` publisher account and select **Free / Non-Commercial** (explicitly **NOT** AVOD).

7. **VIDAA / HomeOS (Hisense & Toshiba):**
   - *Divine TV lesson:* Web apps that pass on LG webOS generally run cleanly on VIDAA/HomeOS and can be sideloaded on Hisense TVs for testing, but commercial release requires the **VIDAA Developer Portal** (https://developer.vidaa.com/), an unauthenticated HTTPS hosted origin, and a confirmed **device and market matrix** with Hisense.
   - *Art Commons TV strategy:* Submit our ES2019 hosted VIDAA build (`build/tv/vidaa`) through the Hisense partner portal and request partner test access + eligible model/market confirmation.

8. **TiVo OS with Vewd Core (Xperi):**
   - *Divine TV lesson:* The public Vewd Submission Portal points to an emulator page that redirects to TiVo for Business, with **no public emulator installer available**. Certification requires direct outreach to **Xperi developer support** (https://developers.tivo.com/) with screenshots, hosted HTTPS URL, and a request for the partner test launcher and eligible device matrix.
   - *Art Commons TV strategy:* Our hosted Vewd candidate already maps runtime `VK_*` key constants. Send the Xperi developer support package (screenshots + HTTPS origin + `CONTENT-RIGHTS-DECLARATION.md`) to obtain the test launcher and confirm target models/firmware.

9. **Amazon Fire TV (Fire OS + Vega OS):**
   - *Divine TV lesson:* The same **zero-GMS Android APK (API 24+)** covers Fire OS 6+, while **Vega OS 2.0** requires React Native for Vega `.vpkg` release builds across all three architectures (`aarch64`, `armv7`, `x86_64`). Vega Virtual Device works headless for install/launch checks, but **Amazon recommends physical Fire TV Stick hardware QA** for reliable certification results.
   - *Art Commons TV strategy:* Submit the zero-GMS APK for Fire OS immediately via Amazon Appstore while finalizing 3-arch Vega `.vpkg` (`org.commonsframe.tv.vega.main`) visual playback QA on Fire TV hardware.

10. **Google Play TV (Google TV / Android TV):**
    - *Divine TV lesson:* One single Google Play TV submission unlocks the broadest hardware footprint in one stroke: **Google TV, Android TV, NVIDIA Shield, Chromecast with Google TV, Walmart `onn.` Google TV, Sony Bravia, TCL, Hisense Google TV, and Xiaomi TV Box**.
    - *Art Commons TV strategy:* Ship our distribution-signed Android App Bundle (`.aab`, `org.artcommonstv.android`, Leanback TV manifest) showcasing two standout native capabilities: the **`DreamService` (`GalleryDreamService`) native Android TV screensaver** and automatic **`LocaleList` 75-language detection**.

---

## 3. Three-Wave Launch Roadmap

### Wave 1 — Self-Serve Global Scale (Target: Weeks 1–3)
Fastest path to public store availability with zero partner-gate waiting:
1. **Google Play TV** (`.aab`, `org.artcommonstv.android`) — Covers Google TV, Android TV, Shield, Sony, TCL, Hisense Google TV, `onn.` Google TV, Xiaomi.
2. **Amazon Appstore — Fire OS & Vega OS** (`.apk` + 3-arch `.vpkg`) — Covers Fire TV Sticks, Fire TV Cube, Fire TV Smart TVs, and Vega OS 2.0 devices.
3. **LG Seller Lounge — Classic Web IPK** (`.ipk`, `org.commonsframe.tv.classic`) — Covers webOS 6–25+ immediately; `flutter-webos` (`org.commonsframe.tv`) runs in parallel on the webOS 26 R&D track.
4. **Roku Channel Store** (signed `.pkg`, Channel + `RunScreenSaver()`) — Submit as soon as Roku Partner Success confirms Cloud Emulator or physical-device `.pkg` signing.
5. **Samsung Seller Office** (signed `.wgt`, `ArtCommTV1.ArtCommonsTV`) — Launch U.S. via basic Seller Office while Partner Seller Agreement unlocks global markets.

### Wave 2 — Partner-Gated Smart TV OEMs (Target: Weeks 3–8)
Initiate outreach on Day 1 (using [`PARTNER-OUTREACH.md`](PARTNER-OUTREACH.md)) so partner approvals run in parallel with Wave 1:
6. **Whale TV** — Leverage existing `Rabble Labs Limited` portal login; submit Whale OS 10 zero-GMS APK + hosted HTML5 fallback.
7. **Titan OS** — Leverage existing `Rabble Labs Limited` portal account; submit Free / Non-Commercial hosted build with `@titan-os/sdk 1.14.0`.
8. **VIZIO OS / SmartCast (incl. `onn.` VIZIO)** — Submit Airtable intake, acquire SmartCast SDK access, run TV Labs smoke pass.
9. **VIDAA / HomeOS (Hisense & Toshiba)** — Register on `developer.vidaa.com`, confirm hosted HTTPS origin and device/market matrix.
10. **TiVo OS with Vewd Core (Xperi)** — Contact Xperi developer support for test launcher and eligible device matrix.

### Wave 3 — Set-Top Boxes & Consoles (Target: Post-Wave 2)
Expand once Wave 1–2 galleries are live and generating install traction:
11. **Apple TV / tvOS** — Native SwiftUI / tvOS client (App Store Connect; requires Apple Developer Program & Apple TV 4K QA).
12. **Comcast Entertainment OS (Xumo TV, Xumo Stream Box, Sky Glass, Sky Stream)** — Partner introduction via `docs.developer.comcast.com`; HTML5 app certification path.
13. **Xbox (Microsoft Partner Center)** — Hosted WebView UWP / Xbox media app; verify Partner Center access and Edge/WebView rendering on Xbox hardware.
14. **PlayStation (PlayStation Partners)** — Confirm media-app partner enrollment, eligible markets, and SDK access via `partners.playstation.net`.

---

## 4. Master Submission Tracker (All 14 Platforms)

| Wave | Platform | Package / Host Format | Portal URL | Existing Account / Relationship Status | Signing / Cert Requirement | Hardware QA Requirement | Blocking Business Dependencies | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1** | **Google Play TV** (Google TV, Android TV, Shield, Sony, TCL, Hisense, `onn.`, Xiaomi) | Signed `.aab` (`org.artcommonstv.android`, API 24+, Leanback + `DreamService`) | https://play.google.com/console | Active Google Play Console account (`Rabble Labs Limited`) | Play App Signing + Upload Keystore (JKS/PKCS12) | Physical Google TV / Android TV device check + API 31/33 TV AVD | Release upload keystore + 1080p device screenshots | Ready to package & submit |
| **1** | **Amazon Fire TV (Fire OS + Vega OS)** | Zero-GMS `.apk` (Fire OS 6+) + 3-arch `.vpkg` (`aarch64`, `armv7`, `x86_64`, `org.commonsframe.tv.vega.main`) | https://developer.amazon.com/apps-and-games | Active Amazon Developer account | Amazon Appstore signing (Fire OS) + Vega release signing | Physical Fire TV Stick (Amazon recommended) + Vega Virtual Device | Physical Fire TV Stick smoke + Vega visible playback check | Ready for Fire OS; Vega QA in progress |
| **1** | **LG webOS** (Classic 6–25+ & R&D 26+) | Signed/submitted `.ipk` (`org.commonsframe.tv.classic` web IPK; `org.commonsframe.tv` `flutter-webos`) | https://seller.lgappstv.com | Active LG Seller Lounge & LG R&D collaboration | Unsigned `.ipk` uploaded to Seller Lounge (LG signs for store) | Real LG webOS TV (Magic Remote, D-pad, Back, Gallery screensaver) | Confirm target webOS 6–25 model coverage; `flutter-webos` on webOS 26 track | Classic IPK ready for QA & submission |
| **1** | **Roku Channel Store** | Signed `.pkg` (BrightScript / SceneGraph `rsg_version=1.2`, Channel + `RunScreenSaver()`) | https://developer.roku.com | Active Roku developer account (email verified) | Roku device-generated `.pkg` signing key (`genkey`) | Physical Roku device or Roku Cloud Emulator (via Partner Success) | Partner Success Cloud Emulator access or linked physical Roku + screenshots | Outreach ready; awaiting signing device/RCE |
| **1** | **Samsung Tizen** | Signed `.wgt` (`ArtCommTV1.ArtCommonsTV`, Tizen 6.0+) | https://seller.samsungapps.com | Basic Seller Office enrollment | Tizen Studio Author + Distributor certificates (Samsung profile) | Physical Samsung Tizen TV (Developer Mode) + Tizen TV Emulator | **Partner Seller Agreement** (DUNS / corporate verification) for non-U.S. markets | U.S. build ready; global agreement pending |
| **2** | **Whale TV** (Whale OS 10 + Legacy) | Zero-GMS `.apk` (Whale OS 10 / Android 13 ARM) + hosted HTML5 fallback | https://developer.whaletv.com/partnerportal/pnrportal/login.do | **Existing publisher login** from Divine TV | Distribution-signed Android APK (same key across `versionCode` updates) | Physical Whale OS 10 TV (T962D4/T950D4) + Whale Linux Emulator for HTML5 | Confirm Whale OS 10 QA install path; confirm zero-credential guest policy | Portal active; ready to draft listing |
| **2** | **Titan OS** (Philips / JVC Europe) | Hosted HTTPS web app bundling `@titan-os/sdk` `1.14.0` | https://docs.titanos.tv/publishing | **Existing `Rabble Labs Limited` publisher account** from Divine TV | HTTPS TLS certificate on production origin | Titan partner test route / Titan OS browser runtime validation | Confirm **Free / Non-Commercial** tier (not AVOD) + reviewer URL check | Portal active; ready to submit |
| **2** | **VIZIO OS / SmartCast** (incl. `onn.` VIZIO) | Hosted HTTPS web app + SmartCast companion SDK | https://www.vizio.com/en/content-partners | Prior Divine TV intake submitted; new intake needed for Art Commons TV | HTTPS origin + VIZIO partner-provisioned app token/SDK | **TV Labs** SmartCast device (`TVLABS_API_KEY` + ChromeDriver) | VIZIO Content Partner Airtable approval + SmartCast SDK access | Outreach draft ready |
| **2** | **VIDAA / HomeOS** (Hisense & Toshiba) | Hosted HTTPS web app (`build/tv/vidaa`) | https://developer.vidaa.com/ | Needs Hisense/VIDAA partner onboarding | HTTPS origin + Hisense partner manifest | Sideload/partner test on Hisense VIDAA TV (high LG webOS parity) | Partner portal onboarding + approved device/market matrix | Outreach draft ready |
| **2** | **TiVo OS with Vewd Core** (Xperi) | Hosted HTTPS web app with Vewd `VK_*` key adapter | https://developers.tivo.com/ | Direct Xperi developer support contact initiated for Divine TV | HTTPS origin (valid CA trusted by Vewd Core) | Confirmed Vewd Core device via Xperi partner test launcher | Xperi support reply with test launcher & eligible model/region matrix | Outreach draft ready |
| **3** | **Apple TV / tvOS** | Native tvOS app (`.ipa` via Xcode / TestFlight) | https://appstoreconnect.apple.com | Apple Developer Program account required | Apple Distribution Certificate + Provisioning Profile | Physical Apple TV 4K (Siri Remote swipe/click + Top Shelf) | Native tvOS client build not yet started | Planned (Wave 3) |
| **3** | **Comcast Entertainment OS** (Xumo TV, Xumo Stream Box, Sky Glass, Sky Stream) | Hosted HTML5 app (Comcast Entertainment OS stack) | https://docs.developer.comcast.com/docs/onboarding-process | Needs partner introduction | HTTPS origin + Comcast distribution agreement | Comcast-provisioned Xumo / Sky test hardware | Partner introduction, commercial agreement & market scope | Outreach draft ready (Wave 3) |
| **3** | **Xbox** | UWP / hosted WebView media app (`.msixbundle`) | https://partner.microsoft.com | Verify `Rabble Labs Limited` Partner Center access | Microsoft Store signing (Partner Center) | Physical Xbox Series S/X (gamepad D-pad + 4K overscan) | Confirm Partner Center media-app eligibility & WebView compatibility | Planned (Wave 3) |
| **3** | **PlayStation** | PlayStation media app SDK package | https://partners.playstation.net/ | Unconfirmed media-app enrollment | Sony PlayStation partner signing toolchain | PlayStation devkit / testkit | Media-app partner approval & target territory confirmation | Planned (Wave 3) |

---

## 5. Signing Keys & Release Credentials Checklist

> **Security Rule:** Never commit keystores, `.p12`/`.jks` files, Roku `.pkg` signing keys, Tizen certificate passwords, or API tokens into git or team test kits. Store all production signing materials in Rabble Labs Limited's encrypted password manager / hardware-backed secret vault with at least two authorized maintainers able to recover them.

| Ecosystem | Credential / Key Type | Backup & Rotation Rules | Operational Notes |
| :--- | :--- | :--- | :--- |
| **Google Play TV / Android TV** | Android Upload Keystore (`.jks` / `.p12`) + Play App Signing enrollment | **Critical — back up encrypted copy + keystore/key passwords + SHA-256 fingerprint immediately.** Enroll in Google Play App Signing so Google holds the final app signing key and an upload key can be reset if ever compromised. | Configure via local `android/key.properties` (gitignored). Never ship debug-signed builds to Play Console. |
| **Amazon Fire OS & Whale OS 10** | Distribution Android Signing Keystore (`.jks` / `.p12`) | **Critical — losing this key breaks in-place updates forever on Whale OS 10** (Whale matches updates by package ID + signing certificate). Keep an immutable offline backup. | Fire OS can use Amazon Appstore signing or self-signing; Whale OS 10 requires consistent self-signing across every `versionCode` bump. |
| **Amazon Vega OS** | Vega Release Signing Certificate / Profile | Store certificate, private key, and passphrase in the corporate vault; record SHA-256 in release logs. | Required to sign all 3 release `.vpkg` architectures (`aarch64`, `armv7`, `x86_64`). |
| **Roku Channel Store** | Roku Developer Device Signing Key (`genkey` password + `.pkg` key) | **Irreplaceable — losing the Roku signing key prevents updating the published Channel ID.** Back up the exact signing password and re-keying archive (`pkg` key backup) immediately after first `genkey`. | Must be generated on a linked physical Roku or Roku Cloud Emulator; cannot be synthesized offline. |
| **Samsung Tizen** | Samsung Author Certificate (`author.p12`) + Distributor Certificate (`distributor.p12`) + `profiles.xml` | Back up both `.p12` files, passwords, and DUID list. **Never regenerate the Author certificate** for an existing `ArtCommTV1.ArtCommonsTV` app ID, or Samsung Seller Office will reject updates. | Distributor certificates can be re-issued for new test TV DUIDs; Author certificate is permanent per app ID. |
| **LG webOS** | Seller Lounge Publisher Account + LG Developer Mode Keyphrase (for local TV QA only) | Seller Lounge handles production `.ipk` store signing automatically; protect Seller Lounge credentials with MFA. | Local Dev Mode passphrase rotates when Dev Mode timer expires (not a store-signing key). |
| **Hosted Web Platforms** (Titan, VIZIO, VIDAA, TiVo/Vewd, Comcast) | Production TLS Certificate (Cloudflare Managed SSL on `artcommonstv.rabblelabs.com` & `media.artcommonstv.rabblelabs.com`) + `TVLABS_API_KEY` | Ensure TLS certificates use widely trusted root CAs (older Vewd Core / VIDAA / SmartCast firmware can reject niche CAs). Rotate `TVLABS_API_KEY` periodically via secret store. | Hosted test URLs must load without HTTP Basic Auth or staff login gates so TV firmware and automated QA runners can boot cleanly. |
| **Apple TV / Xbox / PlayStation** (Wave 3) | Apple Distribution Cert + App Store Connect API Key; Microsoft Partner Center MFA; PlayStation Partner certs | Keep encrypted backups and track annual Apple certificate expiration dates in calendar reminders. | Provision only when Wave 3 builds begin. |

---

## 6. Visual Asset & Screenshot Production Checklist

### 6.1 Automated Icon, Banner & Store Graphic Generation
- Run `scripts/generate-store-assets.py` (when added by the asset pipeline) alongside `uv run --with pillow python3 scripts/generate-icons.py` to produce exact pixel dimensions for every storefront without manual cropping errors:
  - **LG webOS:** `80×80` (`icon.png`), `130×130` (`largeIcon.png`), `400×400` Seller Lounge icon, `1920×1080` splash.
  - **Samsung Tizen:** `512×512` PNG app icon, `512×423` & `1920×1080` TV banners.
  - **Google Play TV:** `512×512` hi-res icon, `1024×500` feature graphic, `320×180` (`xhdpi`) Android TV launcher banner.
  - **Roku:** `540×405` HD poster, `290×218` SD poster, `1920×1080` FHD splash.
  - **Amazon Fire TV / Vega:** `512×512` & `114×114` icons, `1280×720` & `1920×1080` background graphics.
  - **Whale / Titan / VIZIO / VIDAA / TiVo:** Keep master `1920×1080` 16:9 key art, `512×512` square icon, and transparent wordmark ready for partner portal crop ratios.

### 6.2 Real-Device 1080p / 4K Screenshot Capture Guidelines
Every storefront (especially Roku, LG Seller Lounge, Samsung Seller Office, and Google Play TV) expects genuine screenshots from the release build — never placeholder art, wireframe mockups, or unlicensed images:

1. **Resolution & Safe Margins:** Capture at native **1920×1080** (or **3840×2160** downsampled cleanly to 1920×1080 PNG/JPEG) with a **5% TV title-safe inset** so no text or focus ring touches the screen edges.
2. **Cleared CC0 / Public-Domain Works Only:** Use exclusively verified `CC0 1.0` or `Public Domain` masterpieces in store screenshots (for example, works from The Metropolitan Museum of Art, Art Institute of Chicago, Cleveland Museum of Art, National Gallery of Art, Rijksmuseum, or U.S. National Park Service) so store promotional reuse rights are 100% unencumbered.
3. **Required 5-Shot Storyboard (Capture on Real TV Hardware):**
   - **Shot 1 — 4K Full-Bleed Art Wall:** Crisp widescreen `16:9` masterpiece or Yosemite/national-park landscape in full-bleed mode with subtle corner location pill — proves instant zero-clutter beauty on cold launch.
   - **Shot 2 — Automatic Portrait Diptych & Museum Mat:** Two harmonizing vertical masterpieces displayed side-by-side in Warm Linen or Museum White mat — highlights signature gallery presentation craft.
   - **Shot 3 — Museum Placard with QR Provenance:** Artwork detail overlay open showing Title, Artist, Date, Medium, Institution, `CC0 1.0` / `Public Domain` badge, and crisp scannable QR code — demonstrates authentic museum sourcing.
   - **Shot 4 — Bottom Shelf (Exhibitions, Palettes & 25 Museums):** D-pad focus clearly visible on the Bottom Shelf showing curated exhibitions, 6 room-matching color palettes, and museum collections.
   - **Shot 5 — Accountless Phone Remote Pairing (+ Settings/Languages):** Phone Remote overlay displaying the ephemeral 4-character pairing code + QR to `https://artcommonstv.rabblelabs.com/remote` (plus an optional Shot 6 showing Frame Settings: Evening Dimming, Ambient Clock, Mat Styles, and 75-language selector).
4. **No Competitor Marks or Store Badges:** Never include another platform's remote icon, OEM logo, or competitor brand name in any screenshot. Use platform-accurate captures for Roku, Google Play TV, LG, and Samsung so button hints match each TV's remote.
