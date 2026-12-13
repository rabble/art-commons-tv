# Art Commons TV — Partner Outreach & Portal Submission Pack

Copy-paste-ready partner intake answers, developer support emails, and portal submission notes for **Art Commons TV** (`Rabble Labs Limited`).

Before sending any message:
- Replace every `[FILL IN: ...]` placeholder with the authorized contact details and live hosted preview URL.
- Attach a PDF export of [`CONTENT-RIGHTS-DECLARATION.md`](CONTENT-RIGHTS-DECLARATION.md) whenever a partner requests proof of content distribution rights.
- Never reference competing or OEM-owned art services in partner outreach or portal notes.

---

## 1. VIZIO Content Partners — Airtable Intake Form

**Form URL:** https://airtable.com/appJT61WgvnIrJPD5/shrxrU1N32YcnSNKL  
**Partner Info:** https://www.vizio.com/en/content-partners  
**Developer Docs:** https://docs.developer.vizio.com/  

| Form Field | Copy-Paste Value |
| :--- | :--- |
| **Applicant type** | App |
| **Company** | Rabble Labs Limited |
| **Contact Name** | `[FILL IN: Full Name]` |
| **Contact Email** | `[FILL IN: Corporate Email]` |
| **Website** | https://artcommonstv.rabblelabs.com |
| **Business model** | 100% Free, Non-Commercial. Zero ads, zero in-app purchases, zero subscriptions, and zero user accounts. |
| **Other platforms** | Live Web Gallery (`https://artcommonstv.rabblelabs.com/app/`), LG webOS, Google TV / Android TV, Amazon Fire TV (Fire OS & Vega OS), Samsung Tizen, Roku, Whale TV, and Titan OS. |
| **Company overview** | Rabble Labs Limited builds Art Commons TV, a free, ad-free, open-source (Apache-2.0) living-room museum gallery. Art Commons TV launches directly into full-screen open-access and public-domain masterpieces and national park photography from 25 world museums (including The Met, Art Institute of Chicago, National Gallery of Art, Rijksmuseum, Smithsonian, and U.S. National Park Service). Viewers need zero accounts, enjoy 75 UI languages, museum-grade mats, automatic portrait diptychs, on-screen Museum Placards with QR provenance links, and an optional accountless phone remote companion. |
| **Developer request** | We have a hosted HTML5 CastOS candidate (`[FILL IN: hosted preview URL]`) passing Chromium smoke checks and ready for TV Labs SmartCast device verification. We are requesting access to the current SmartCast companion SDK, confirmation of supported VIZIO OS and Walmart `onn.` powered by VIZIO models, a provisioned testing path, and the app certification route. |

---

## 2. Xperi / TiVo OS (Vewd Core) — Developer Support Email

**Portal / Contact:** https://developers.tivo.com/  
**Docs:** https://developers.tivo.com/smart-tv/intro · https://developers.tivo.com/smart-tv/core-developer-guide  
**Attachments:** 4–6 clean 1080p screenshots (Hero Art Wall, Auto-Diptych, Museum Placard with QR, Bottom Shelf) + PDF export of `CONTENT-RIGHTS-DECLARATION.md`  

**Subject:** Art Commons TV (Rabble Labs Limited) — TiVo OS / Vewd Core Hosted App Onboarding & Test Launcher Request

```text
Hello Xperi / TiVo OS Developer Support Team,

I am writing from Rabble Labs Limited regarding publishing Art Commons TV on TiVo OS / Vewd Core Smart TVs.

About Art Commons TV:
- Product: A 100% free, ad-free, open-source (Apache-2.0) museum gallery app bringing open-access and public-domain fine art and natural heritage photography from 25 global museums (The Met, Art Institute of Chicago, Rijksmuseum, National Gallery of Art, Smithsonian, SMK Denmark, V&A, and more) directly to living-room TVs.
- Business Model: Free / Non-Commercial — zero ads, zero IAP, zero subscriptions, zero user accounts, and zero personal data collection.
- Global Reach: Localized in 75 UI languages (including full RTL support), with verified museum attribution and QR provenance links on every work.
- Web & Privacy Policy: https://artcommonstv.rabblelabs.com | https://artcommonstv.rabblelabs.com/privacy-policy

Technical Readiness (Vewd Core):
- Our static HTTPS hosted candidate is built on vanilla ES2019 HTML/CSS/JS with zero heavy WebGL/Canvas overhead and passes automated Chromium remote-control smoke checks.
- Remote navigation implements runtime Vewd VK_* key constants (directional navigation, Select/OK, Back overlay dismissal, and Exit handling) and defers cleanly to native TV power-saving and screensaver policies.
- Hosted Preview URL (unauthenticated HTTPS): [FILL IN: hosted preview URL]

What We Need Next:
1. Confirmation of eligible TiVo OS / Vewd Core target devices, markets, and firmware / Vewd Core versions for a free cultural gallery app.
2. Access to the current partner test launcher or emulator route (we noticed the public Vewd Submission Portal redirects to TiVo for Business without a public emulator installer).
3. Your current submission and certification checklist so we can complete real-device QA and provide full test evidence.

Screenshots from our build and our formal Content Rights & Open-Access Licensing Attestation are attached. Thank you for your time and guidance.

Best regards,
[FILL IN: Full Name]
[FILL IN: Title], Rabble Labs Limited
[FILL IN: Contact Email]
https://artcommonstv.rabblelabs.com
```

---

## 3. Roku Partner Success — Cloud Emulator & Signing Support Ticket

**Portal:** https://developer.roku.com  
**Reference Docs:** https://developer.roku.com/dev/docs/rce · https://developer.roku.com/dev/docs/packaging-channels  

**Subject:** Art Commons TV (Rabble Labs Limited) — Roku Cloud Emulator Access & Store Package Signing Guidance

```text
Hello Roku Partner Success Team,

We are preparing to submit Art Commons TV (published by Rabble Labs Limited) to the Roku Channel Store and are requesting access to the Roku Cloud Emulator (or guidance on remote .pkg signing and screenshot capture) so we can complete final packaging and hardware QA.

Channel Overview:
- App Name: Art Commons TV
- Architecture: Native BrightScript / SceneGraph (rsg_version=1.2) targeting Roku OS 9.4+
- Dual Entry Point: Full interactive TV Channel PLUS native Roku Screensaver (RunScreenSaver()), turning idle TVs into a curated public-domain museum wall
- Business Model: 100% Free, Non-Commercial — zero ads (no RAF integration needed), zero subscriptions or Roku Pay billing, zero user accounts, and zero third-party tracking
- Global Accessibility: 75 supported UI languages and 25 public museums & cultural archives (The Met, AIC, CMA, NGA, Rijksmuseum, Smithsonian, U.S. National Park Service, and more), all verified CC0 1.0 / Public Domain / open-access with on-screen Museum Placards and QR provenance links
- Website & Privacy Policy: https://artcommonstv.rabblelabs.com | https://artcommonstv.rabblelabs.com/privacy-policy

Current Build Status:
- Our BrightScript / SceneGraph channel and screensaver sideload ZIP builds cleanly and passes automated catalog and manifest validation locally.
- Publisher Account Email: [FILL IN: verified Roku developer email]

Request:
1. Please enable Roku Cloud Emulator access for our developer account (if eligible) so we can verify both the main Channel and native RunScreenSaver() behavior, generate a signed store .pkg, and capture native 1080p Roku screenshots.
2. If physical Roku hardware is required for .pkg generation and final Screensaver certification, please confirm any specific certification requirements for dual Channel + Screensaver submissions with zero monetization.

We can also provide our formal Content Rights & Open-Access Licensing Attestation upon request. Thank you!

Best regards,
[FILL IN: Full Name]
[FILL IN: Title], Rabble Labs Limited
[FILL IN: Contact Email]
```

---

## 4. VIDAA / Hisense — Partner Onboarding Request

**Developer Portal:** https://developer.vidaa.com/  
**Support:** https://www.vidaa.com/support/  

**Subject:** Art Commons TV (Rabble Labs Limited) — VIDAA / HomeOS Partner Onboarding & Hosted App Testing Request

```text
Hello VIDAA / Hisense Developer Relations Team,

Rabble Labs Limited would like to bring Art Commons TV to Hisense and Toshiba Smart TVs running VIDAA / HomeOS.

About Art Commons TV:
- A 100% free, ad-free, open-source (Apache-2.0) public-domain art gallery transforming living-room TVs into a quiet museum wall.
- Curated from 25 global public museums and heritage archives (The Met, Art Institute of Chicago, Rijksmuseum, National Gallery of Art, SMK Denmark, V&A London, National Museum of Korea, Tokyo National Museum, Smithsonian, and more) with verified CC0 / Public Domain / open non-commercial rights.
- Zero user accounts, zero ads, zero IAP/subscriptions, zero personal data collection, and 75 UI languages ready for global VIDAA markets.
- Website: https://artcommonstv.rabblelabs.com | Privacy Policy: https://artcommonstv.rabblelabs.com/privacy-policy

Technical Readiness:
- Built on our lightweight vanilla ES2019 HTML5 viewer (shared with our LG webOS Classic IPK for broad Smart TV browser compatibility and low memory footprint).
- Ready to deploy from a clean, unauthenticated HTTPS origin: [FILL IN: hosted preview URL]
- Full TV D-pad navigation, Back overlay handling, OLED-considerate dark gallery mats, and native TV screensaver compliance.

Request:
1. Partner onboarding into the VIDAA Developer Portal for Rabble Labs Limited.
2. Partner test/sideload instructions to validate our hosted HTTPS build on target VIDAA / HomeOS firmware.
3. Confirmation of eligible device families and regional markets for a 75-language free cultural gallery app.

Our formal Content Rights & Open-Access Licensing Attestation is available on request (attached if submitting via email). We look forward to working with your team.

Best regards,
[FILL IN: Full Name]
[FILL IN: Title], Rabble Labs Limited
[FILL IN: Contact Email]
```

---

## 5. Titan OS Partner Portal — Submission Notes

**Portal / Docs:** https://docs.titanos.tv/publishing · https://docs.titanos.tv/introduction  
**Publisher Account:** `Rabble Labs Limited` (existing publisher account from Divine TV)  
**Monetization Selection:** **Free / Non-Commercial** *(explicitly DO NOT select AVOD)*  

```text
=== TITAN OS PORTAL SUBMISSION NOTES ===

Publisher: Rabble Labs Limited
App Name: Art Commons TV
Monetization Tier: Free / Non-Commercial (Zero Ads, Zero IAP, Zero Subscriptions — NOT AVOD)
Hosted Production / QA URL: [FILL IN: hosted Titan preview URL]
Website: https://artcommonstv.rabblelabs.com
Privacy Policy: https://artcommonstv.rabblelabs.com/privacy-policy
Support Email: commons@commonsframe.org
Supported Languages: 75 UI languages (auto-detected from system locale, selectable in Frame Settings)

SDK & Technical Compliance:
- Integrates the pinned official @titan-os/sdk 1.14.0 (Apache-2.0) for documented Back key behavior and native accessibility integration.
- Lightweight ES2019 HTML5 viewer; zero external ad networks, zero analytics trackers, HTTPS-only media from https://media.artcommonstv.rabblelabs.com.
- Respects Titan OS native screensaver, dimming, and standby policies.

Reviewer Walkthrough (No Login Credentials Needed):
1. Launch Art Commons TV. The app opens immediately into a full-screen public-domain artwork with zero sign-in wall.
2. Press Left / Right on the remote to browse artworks.
3. Press Up to favorite/unfavorite an artwork (saved locally on device; persists across relaunch).
4. Press OK / Enter to open the Museum Placard showing artist, title, date, holding institution, open-access license badge, and a scannable QR provenance code. Press Back to close.
5. Press Down to open the Bottom Shelf: browse Curated Exhibitions, 6 Color Palettes, 25 Museums, Phone Remote pairing (optional 4-character code, no account), and Frame Settings (Mat Style, Evening Dimming, Ambient Clock, Language selector).
6. Press Back repeatedly: each press closes the active overlay first; root Back delegates cleanly to Titan OS exit handling.

Content Rights:
- All artworks are sourced from 25 public museums and cultural archives under CC0 1.0, Public Domain, or open non-commercial licenses. Formal Content Rights Declaration is attached.
```

---

## 6. Whale TV Partner Portal — Submission Notes

**Portal Login:** https://developer.whaletv.com/partnerportal/pnrportal/login.do  
**Whale OS 10 Specs:** https://developer.whaletv.com/partnerportal/WhaleOS10/index.jhtml  
**Publisher Account:** Existing `Rabble Labs Limited` portal login from Divine TV  

```text
=== WHALE TV PORTAL SUBMISSION NOTES ===

Publisher: Rabble Labs Limited
App Name: Art Commons TV
Package ID (Whale OS 10 APK): org.artcommonstv.android
Target Runtime:
- Primary: Whale OS 10 (Android 13 ARM — T962D4 4K & T950D4 2K) via distribution-signed zero-GMS APK (ARMv7 + ARM64, API 24+, zero Google Play Services dependencies).
- Fallback (Earlier Whale OS): Hosted ES2019 HTML5 viewer available at [FILL IN: hosted Whale HTML5 preview URL] for legacy Whale OS browser models.

Monetization & Accounts:
- 100% Free, Zero Ads, Zero In-App Purchases, Zero Subscriptions.
- Zero User Accounts / Zero Login Credentials Required: Art Commons TV is designed exclusively for immediate guest viewing — launching directly into full-screen public-domain museum artwork with no login screen or account requirement.

Reviewer Walkthrough:
1. Install and launch Art Commons TV from the Whale TV launcher. Verify the launcher banner and immediate cold boot into full-screen artwork.
2. Navigate artworks with D-pad Left / Right. Press Up to save a favorite (persisted locally via Android storage; survives force-close and relaunch).
3. Press OK / Enter to toggle the Museum Placard (artist, title, institution, license badge, QR source link).
4. Press Down to open the Bottom Shelf (Curated Exhibitions, 6 Color Palettes, 25 Museums, Frame Settings, and optional accountless Phone Remote pairing).
5. Press Back to dismiss open overlays and return to the launcher from root. Press Home and relaunch to confirm clean lifecycle resume.
6. Disconnect and reconnect Wi-Fi to verify graceful fallback to bundled starter catalog and clean recovery.

Privacy & Rights:
- Privacy Policy: https://artcommonstv.rabblelabs.com/privacy-policy (zero personal data collected, zero third-party tracking).
- Content Rights: Verified CC0 1.0, Public Domain, and open non-commercial museum collections from 25 global institutions (formal declaration attached).
```

---

## 7. Samsung Seller Office — Global Partner Seller Agreement Request

**Portal:** https://seller.samsungapps.com  
**Membership Guide:** https://developer.samsung.com/tv-seller-office/guides/membership/becoming-seller-office-member.html  

**Subject:** Partner Seller Agreement Request — Art Commons TV (Rabble Labs Limited) for Global Distribution

```text
Hello Samsung TV Seller Office Team,

Rabble Labs Limited is preparing to publish Art Commons TV (App ID: ArtCommTV1.ArtCommonsTV, Tizen 6.0+ Web Application) on Samsung Smart TVs. We are requesting enrollment in the Samsung Partner Seller Agreement so that we can distribute Art Commons TV globally beyond the United States.

Application Summary:
- Publisher: Rabble Labs Limited
- Legal Entity Details / DUNS: [FILL IN: Corporate Registration & DUNS Number]
- Website: https://artcommonstv.rabblelabs.com
- Privacy Policy: https://artcommonstv.rabblelabs.com/privacy-policy
- Business Model: 100% Free, Non-Commercial (zero ads, zero in-app purchases, zero subscriptions, zero user accounts, and zero personal data collection).
- Global Localization: Built from day one in 75 UI languages (including European, East Asian, South Asian, Latin American, and RTL languages) with open-access masterpieces from 25 museums worldwide (including Europe, Asia, the Americas, Oceania, and Africa).

Technical & Compliance Readiness:
- Lightweight ES2019 Tizen Web Widget (.wgt) packaged and signed with our Samsung Author and Distributor certificates via Tizen Studio.
- Full Samsung remote support (D-pad navigation, Enter/OK placard view, Return overlay dismissal and exit confirmation) and full compliance with native Tizen power-saving and screensaver timers.
- Verified public-domain and open non-commercial content rights across all 25 cultural institutions (formal Content Rights & Open-Access Licensing Attestation attached).

Please let us know the next steps and required corporate verification documents to activate our Partner Seller Agreement for worldwide distribution.

Thank you,
[FILL IN: Full Name]
[FILL IN: Title], Rabble Labs Limited
[FILL IN: Contact Email]
```

---

## 8. Comcast Entertainment OS (Xumo TV / Xumo Stream Box / Sky Glass / Sky Stream) — Partner Intro Email

**Developer Docs:** https://docs.developer.comcast.com/docs · https://docs.developer.comcast.com/docs/onboarding-process  

**Subject:** Partner Introduction — Art Commons TV (Rabble Labs Limited) for Comcast Entertainment OS (Xumo & Sky)

```text
Hello Comcast Entertainment OS Partner Team,

I am reaching out from Rabble Labs Limited to request a partner introduction for bringing Art Commons TV to Comcast Entertainment OS devices — including Xumo TV, Xumo Stream Box, Sky Glass, and Sky Stream.

About Art Commons TV:
- Art Commons TV is a 100% free, ad-free, open-source (Apache-2.0) living-room museum gallery that turns Smart TVs and streaming boxes into a quiet showcase of verified open-access and public-domain masterpieces and national park photography.
- Content Catalog: Curated from 25 world-renowned public institutions — including The Metropolitan Museum of Art, Art Institute of Chicago, National Gallery of Art, Rijksmuseum, Victoria and Albert Museum (V&A), SMK Denmark, Smithsonian Open Access, U.S. National Park Service, and national museums across Asia, Latin America, and Oceania.
- Viewer Experience: Launches directly into full-screen art with zero accounts, zero ads, zero subscriptions, 75 UI languages, curated exhibitions, 6 room-matching color palettes, automatic portrait diptychs, on-screen Museum Placards with QR source links, and an optional accountless phone remote companion.
- Website & Privacy Policy: https://artcommonstv.rabblelabs.com | https://artcommonstv.rabblelabs.com/privacy-policy

Technical Fit for Entertainment OS:
- Built on a featherweight vanilla ES2019 HTML5 client engineered for Smart TV browsers with minimal memory usage, smooth 10-foot D-pad ergonomics, and strict compliance with platform screensaver and sleep policies.
- Live Web Preview: https://artcommonstv.rabblelabs.com/app/ (dedicated hosted TV candidate: [FILL IN: hosted preview URL])

Next Steps Requested:
1. Confirmation of which Entertainment OS footprints and territories (Xumo US/global, Sky UK/Europe) are the best fit for a free, non-commercial cultural gallery app.
2. Invitation to the Comcast developer portal and overview of the partner agreement and certification process.

We have attached our formal Content Rights & Open-Access Licensing Attestation for your review. Thank you for considering Art Commons TV.

Best regards,
[FILL IN: Full Name]
[FILL IN: Title], Rabble Labs Limited
[FILL IN: Contact Email]
https://artcommonstv.rabblelabs.com
```
