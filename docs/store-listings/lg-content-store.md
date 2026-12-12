# LG Content Store (Seller Lounge) Submission Pack — Art Commons TV

**Portal:** https://seller.lgappstv.com
**App ID (Classic webOS 6–25):** `org.commonsframe.tv.classic`
**Version:** `1.0.0`
**Release Package:** `dist/org.commonsframe.tv.classic_1.0.0_all.ipk` (92 KB, built with official LG `@webos-tools/cli` `ares-package`)
**Package SHA-256:** `e78b1482e6588e66728253b17357772005fd4a42950a91c1b265a6b67e689635`
**Manifest Highlights:**
- `type`: `web`
- `resolution`: `1920x1080`
- `screenSaverProperties.preferredType`: `3` (OLED Gallery Mode compliant)
- `useGalleryMode`: `true`
- `disableBackHistoryAPI`: `true`
- `requiredACG`: `["settings.query"]` (compliant with LG's March 2027 mandatory ACG requirement; used strictly for `luna://com.webos.settingsservice/getSystemSettings` system locale detection)

---

## 1. App Information (English)

- **App Name:** `Art Commons TV`
- **Short Description (<= 80 chars):**
  `Free 4K public domain art gallery from 25 world museums. Zero ads, no login.`
- **Full Description:**
  Turn your LG TV into a serene, museum-grade art gallery. Art Commons TV streams over 6,600 high-resolution public domain and open-access masterpieces from 25 of the world's great museums and archives — including the Metropolitan Museum of Art, Art Institute of Chicago, Rijksmuseum, National Gallery of Art, Cleveland Museum of Art, Victoria & Albert Museum, Smithsonian Open Access, Harvard Art Museums, Europeana, Te Papa New Zealand, and East Asian national museums.

  Designed from the ground up for large-screen living rooms and LG OLED TVs:
  • Zero cost, zero ads, zero subscriptions, and no account required — opens straight into art.
  • 12 Curated Exhibitions (including a rotating Weekly Pick), Atmosphere & Mood palettes, 18 art categories, and 25 museum filters.
  • Live Visual Filmstrip preview dock so you can browse upcoming paintings while keeping the gallery in view.
  • Museum Placard on every work with full artist, date, medium, license attribution, "More by This Artist" solo gallery, Hold on Wall pin toggle, and a scannable QR code linking directly to the museum's official record.
  • Flexible framing & ambience: automatic diptych pairing for portrait works, Dark Gallery Mat, Museum White, Warm Linen, Charcoal Matte, Fill Screen, and Night Dimming (70% / 45%).
  • OLED Gallery Guidelines compliant (Type 3 screensaver + `useGalleryMode`), full D-pad and Magic Remote pointer support, offline starter collection, and English & Korean localization.

- **Category:** Entertainment / Lifestyle (or Art & Culture if available in Seller Lounge)
- **Price:** Free
- **In-App Purchases:** No
- **Advertisements:** No
- **Account / Sign-In Required:** No
- **Age Rating / Content Classification:** Everyone / All Ages (0+) — classical & historical fine art museum collections.
- **Privacy Policy URL:** `https://artcommonstv.rabblelabs.com/privacy-policy`
- **Support Email:** `rabble@rabblelabs.com`
- **Website URL:** `https://artcommonstv.rabblelabs.com`
- **Languages Supported:** English (`en`), Korean (`ko`)
- **Supported webOS Versions:** webOS 6.0 through webOS 25 (Classic web package; ES2019-verified for Chromium 79+)

---

## 2. App Information (Korean — 한국어)

- **앱 이름:** `아트 커먼즈 TV`
- **짧은 설명:**
  `전 세계 25개 미술관의 6,600여 점 명화를 광고와 로그인 없이 무료 4K로 감상하세요.`
- **상세 설명:**
  LG TV를 고요하고 품격 있는 미술관으로 바꾸어 보세요. 아트 커먼즈 TV는 메트로폴리탄 미술관, 시카고 미술관, 암스테르담 국립미술관, 워싱턴 내셔널 갤러리, 빅토리아 앤 앨버트 박물관, 스미소니언, 하버드 미술관, 국립중앙박물관, 도쿄·교토 국립박물관 등 전 세계 25개 기관의 6,600여 점 퍼블릭 도메인 및 오픈 액세스 명화를 선명한 고화질로 제공합니다.

  • 완전 무료, 광고 없음, 구독 없음, 로그인 불필요 — 실행 즉시 작품 감상 시작
  • 매주 추천 전시를 포함한 12개 큐레이션 전시, 분위기별 팔레트, 18개 장르, 25개 미술관 필터
  • 갤러리 하단 실시간 작품 미리보기 필름스트립
  • 모든 작품의 작가, 제작 연도, 재료, 저작권 출처, 동일 작가 작품 모아보기, 화면 고정(Hold on Wall), 원소장 기관 QR 코드 제공
  • 세로 작품 자동 2분할(Diptych) 액자 배치, 다크 갤러리 매트·뮤지엄 화이트·웜 리넨·차콜 매트·전체 화면, 야간 밝기 조절(70% / 45%)
  • LG OLED 갤러리 가이드라인(Type 3 / `useGalleryMode`) 준수, 방향키 및 매직 리모컨 포인터 완벽 지원, 한국어·영어 완벽 지원

---

## 3. Store Visual Assets (Ready to Upload)

All files are generated at exact Seller Lounge dimensions under `docs/store-listings/assets/lg/` and `docs/lg-store/assets/screenshots/`:

| Asset | File Path | Dimensions |
| --- | --- | --- |
| App Icon (400×400) | `docs/store-listings/assets/lg/icon-400x400.png` | 400×400 PNG |
| Large Icon (130×130) | `docs/store-listings/assets/lg/icon-130x130.png` | 130×130 PNG |
| Splash Screen | `docs/store-listings/assets/lg/splash-1920x1080.png` | 1920×1080 PNG |
| Screenshot 1 (Hero) | `docs/lg-store/assets/screenshots/01-gallery-hero.png` (`.jpg`) | 1920×1080 |
| Screenshot 2 (Shelf + Filmstrip) | `docs/lg-store/assets/screenshots/02-curated-shelf.png` (`.jpg`) | 1920×1080 |
| Screenshot 3 (Museum Placard + QR) | `docs/lg-store/assets/screenshots/03-museum-placard.png` (`.jpg`) | 1920×1080 |
| Screenshot 4 (Gallery Mat Framing) | `docs/lg-store/assets/screenshots/04-gallery-mat-framing.png` (`.jpg`) | 1920×1080 |
| Screenshot 5 (Diptych Pairing) | `docs/lg-store/assets/screenshots/05-diptych-framing.png` (`.jpg`) | 1920×1080 |
| Screenshot 6 (Korean Locale) | `docs/lg-store/assets/screenshots/06-korean-locale.png` (`.jpg`) | 1920×1080 |

---

## 4. Reviewer / QA Notes (Paste into Seller Lounge Test Description)

- **No Login / No Test Account Needed:** App launches straight into the art gallery with bundled starter artworks and live HTTPS API streaming from `https://media.artcommonstv.rabblelabs.com`.
- **Remote Navigation:**
  - `Left / Right`: Previous / Next artwork
  - `Up`: Favorite / Unfavorite current artwork
  - `Down`: Open Curated Shelf (pinned live preview filmstrip, Exhibitions, Moods, Categories, Museums, Framing, Night Dimming, Interval, Language)
  - `OK / Enter / Info`: Open Museum Placard (metadata, attribution, Hold on Wall, More by This Artist, QR code)
  - `Play/Pause`: Toggle Hold on Wall (pause/resume rotation)
  - `Back`: Closes open overlay first; on root gallery calls `webOS.platformBack()` once so webOS presents native exit/Home handling without duplicate popups.
- **OLED Gallery Screensaver Compliance:** Declares `screenSaverProperties.preferredType: 3` and `useGalleryMode: true`. Contains zero hidden videos, zero keep-awake switches, and zero screensaver suppression hacks.
- **ACG Declaration:** Declares `"requiredACG": ["settings.query"]` solely to read system locale via `luna://com.webos.settingsservice/getSystemSettings`.
- **Attached Working Docs:** Upload updated `docs/lg-store/ux-scenario.md` (exported to PDF/DOCX if required by Seller Lounge) and complete LG's official Excel Self-Checklist using verified results from `docs/lg-store/classic-device-qa-2026-12-08.md`.
