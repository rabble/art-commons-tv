# Amazon Appstore (Fire TV / Fire OS & Vega OS) — Submission Pack

## 1. Release Targets & Technical Summary

| Field | Fire OS Build | Vega OS Build |
| :--- | :--- | :--- |
| **Package / Component ID** | `org.artcommonstv.android` | `org.commonsframe.tv.vega.main` |
| **Target OS** | Fire OS 6+ (Android API 24+, **Zero GMS dependency**) | Vega OS 2.0 (`aarch64`, `armv7`, `x86_64`) |
| **Artifact** | Signed Zero-GMS Android APK (`art-commons-tv-android.apk`) | 3-Arch Signed Vega Packages (`.vpkg` via Vega SDK 2.0.15159 / CLI 1.4.10) |
| **Architecture** | Bundled ES2019 viewer inside secure Android WebView (`WebViewAssetLoader`) | React Native 0.83 for Vega shell loading inlined `file:///pkg/assets/index.html` |
| **Languages** | **75 UI languages** (5 RTL scripts) via native Android `LocaleList` bridge | **75 UI languages** (5 RTL scripts) via browser/OS locale auto-detection |
| **Catalog Scope** | **25 world museums & archives** · 200+ offline starter works · 12 Exhibitions · 6 Palettes | Identical 25-museum catalog |
| **Category** | Lifestyle / Entertainment (Art & Culture) | Lifestyle / Entertainment (Art & Culture) |
| **Monetization** | Free · No Amazon IAP · No Ads · No Login with Amazon | Free · No Amazon IAP · No Ads · No Login with Amazon |
| **Publisher** | Rabble Labs Limited | Rabble Labs Limited |
| **Privacy Policy** | `https://artcommonstv.rabblelabs.com/privacy-policy` | `https://artcommonstv.rabblelabs.com/privacy-policy` |
| **Support Email** | `commons@commonsframe.org` | `commons@commonsframe.org` |

---

## 2. Real Fire TV Stick & Vega Hardware QA Notes

Before marking the Amazon Appstore submission ready for production release, complete physical-hardware verification beyond emulator/headless virtual-device evidence:
1. **Fire OS Physical Fire TV Stick / Cube Check (`adb connect TV_IP:5555`):**
   - Android API level alone does not prove WebView parity — inspect and record the Fire TV device's exact **Fire OS version** (6/7/8) and **Amazon System WebView version** (verify Chromium 79+ ES2019 baseline).
   - Confirm crisp launcher icon/banner, full D-pad & Fire TV Alexa Voice Remote ergonomics (`Up`/`Down`/`Left`/`Right`, `Select`, `Play/Pause` for Pin/Hold, `Back`, `Home`), **Auto-Diptych** portrait framing, **75-language** auto-detection (including RTL), and **Accountless Phone Remote** pairing.
   - **Screensaver note on Fire OS:** While `org.artcommonstv.android` bundles `GalleryDreamService` for AOSP/Android TV compatibility, newer Fire OS builds lock the system screensaver selector to Amazon's built-in experience. On Fire TV, verify launching Art Commons TV from the Apps row and confirm the TV's native sleep and screensaver policies operate cleanly without wake-locks.
2. **Vega OS Physical Hardware Check (Beyond Headless Virtual Device):**
   - Vega SDK 2.0.15159 / CLI 1.4.10 validated all three Release `.vpkg` packages (`aarch64`, `armv7`, `x86_64`), and ARM64 checks passed on the Vega Virtual Device (install, artwork rendering, D-pad, Back, Cancel, and verified `{"type":"exit"}` bridge to `BackHandler.exitApp()`).
   - Complete a real physical Vega Fire TV Stick pass (`vega run-app dist/tv/art-commons-tv-vega-aarch64.vpkg org.commonsframe.tv.vega.main -d DEVICE_SERIAL`) verifying visible 1080p/4K rendering, hardware remote keys, offline startup, Home/resume lifecycle, and idle screensaver behavior.

---

## 3. Fire TV & Vega OS Submission & Compliance Notes

1. **Fire TV Remote & Back Handling:**
   - Full D-pad navigation (`Up`, `Down`, `Left`, `Right`, `Select/OK`, `Play/Pause`, `Back/GoBack`) with clear high-contrast 10-foot focus indicators.
   - **Overlay-first Back:** Pressing **Back** while the Museum Placard, Bottom Shelf, or Phone Remote panel is open dismisses that overlay cleanly.
   - **Clean Root Exit:** Pressing **Back** from the gallery opens the app's exit confirmation dialog (*Keep Viewing* focused by default). Confirming *Exit* cleanly closes the app (`finish()` on Fire OS; verified `{"type":"exit"}` bridge to `BackHandler.exitApp()` on Vega OS after confirming trusted bundled page load).
2. **WebView Security & Navigation Lock:**
   - Both Fire OS and Vega OS lock WebView navigation strictly to the bundled gallery page; artwork metadata and WebP images load only over HTTPS from `https://media.artcommonstv.rabblelabs.com`.
   - Zero arbitrary web browsing inside the TV app; QR codes open official museum records on the viewer's personal phone.
3. **System Screensaver & Power Compliance:**
   - Uses default Fire TV and Vega OS screensaver, sleep, and background-lifecycle policies — no wake-locks and no hidden video loops.
   - Review-safe copy strictly avoids naming competing or OEM-owned art services.
4. **Zero Audio Focus Conflict:**
   - Optional ambient soundscapes default strictly to **Off** so background music apps continue playing uninterrupted.
5. **Privacy & Accountless Design:**
   - No Login with Amazon, no account creation, no ads, and zero personal data collected or shared. Optional *Phone Remote* uses ephemeral, anonymous 4-character pairing codes that auto-expire after 30 minutes.

---

## 4. Localized Store Listings (8 Core Storefront Languages; 75 Languages Inside App)

*(Amazon Appstore requires a Title, Short Description, Long Description, 3–10 Key Product Feature bullets, and Keywords.)*

### English (`en-US` / `en-GB` / `en-CA`)
- **Title:** Art Commons TV
- **Short Description:** Free museum art from 25 world institutions in 75 languages. No ads, no accounts.
- **Long Description:**
  Turn your Fire TV into a calm, living museum wall with Art Commons TV — a completely free, ad-free, open-source gallery showcasing verified public-domain and open-access masterpieces from 25 world museums and cultural archives.

  Open the app and enjoy full-screen art immediately — with no sign-in, no subscription, and no tracking. Explore thousands of paintings, Japanese woodblock prints, botanical plates, historic architecture, and national park photographs from The Metropolitan Museum of Art, Rijksmuseum, National Gallery of Art, Art Institute of Chicago, Cleveland Museum of Art, Smithsonian Open Access, Harvard Art Museums, Victoria and Albert Museum, SMK — National Gallery of Denmark, Europeana, National Museum of Korea, Tokyo & Kyoto National Museums, Te Papa Tongarewa, the U.S. National Park Service, and more.

  Designed from the ground up for Fire TV remotes and living-room viewing, Art Commons TV features 12 curated exhibitions, 6 room-matching color palettes, 5 museum-grade mat styles, automatic side-by-side portrait diptychs, Play/Pause artwork pinning, evening dimming, a subtle burn-in-safe corner clock, 75 automatically detected languages (including RTL scripts), and an accountless Phone Remote so you can search and send artworks straight to your TV from any phone browser.
- **Key Product Features (Bullets):**
  - 100% free forever — zero ads, zero subscriptions, zero accounts, zero tracking.
  - Verified public-domain & open-access masterpieces from 25 world museums and cultural archives.
  - 12 curated exhibitions and 6 color palettes to match any room or mood.
  - Museum-grade mat styles (Dark Gallery, Warm Linen, Museum White, Charcoal Matte, Fill Screen) and automatic portrait Auto-Diptychs.
  - Play/Pause Pin/Hold, evening dimming, subtle corner clock, and opt-in ambient soundscapes (off by default).
  - Press Select on any artwork for full museum provenance, license badge, and a scannable QR code to the official collection record.
  - Accountless Phone Remote: enter a temporary 4-character code in your phone browser (`artcommonstv.rabblelabs.com/remote`) to search and display works on your Fire TV.
  - Built-in offline starter collection and 75 UI languages with native OS auto-detection and full RTL support.
- **Keywords:** art gallery, museum, public domain, paintings, wall art, fine art, photography, ambient, free, no ads

### Korean (`ko-KR`)
- **Title:** 아트 커먼즈 TV
- **Short Description:** Fire TV를 위한 25개 세계 미술관 무료 명화 갤러리 · 75개 언어 · 광고·구독 없음.
- **Long Description:**
  아트 커먼즈 TV로 Fire TV를 고요하고 우아한 거실 미술관으로 바꿔보세요. 전 세계 25개 공공 미술관과 문화 아카이브의 검증된 퍼블릭 도메인 및 오픈 액세스 명작을 무료·무광고로 감상하는 오픈소스 갤러리입니다.

  로그인, 유료 구독, 추적 없이 실행 즉시 전체 화면 명화로 시작합니다. 국립중앙박물관, 메트로폴리탄 미술관, 암스테르담 국립미술관, 시카고 미술관, 미국 국립미술관, 스미스소니언, 하버드 미술관, 도쿄·교토 국립박물관, 빅토리아 앨버트 박물관, 유로피아나, 미국 국립공원관리청 등의 소장품을 12개 큐레이션 특별전과 6가지 색상 팔레트로 만나보세요.
- **Key Product Features (Bullets):**
  - 평생 무료 — 광고, 구독, 회원가입, 개인정보 추적 일절 없음.
  - 전 세계 25개 공공 미술관·아카이브의 검증된 퍼블릭 도메인 및 오픈 액세스 명작 수록.
  - 12개 큐레이션 특별전과 6가지 색상 팔레트로 공간 분위기에 맞춘 작품 탐색.
  - 다크 갤러리·웜 리넨·뮤지엄 화이트·차콜 매트·전체 화면 및 세로 작품 자동 2분할 디프티크 지원.
  - Play/Pause 작품 고정, 저녁 자동 밝기 조절, 미니멀 시계, 선택형 환경음(기본 꺼짐).
  - 확인(Select) 키로 작가·연도·기법·소장처·라이선스 및 박물관 원문 QR 코드 확인.
  - 계정 없는 스마트폰 리모컨으로 4자리 임시 코드를 통해 휴대폰에서 바로 작품 검색 및 TV 전송.
  - 내장 오프라인 컬렉션 및 TV 언어 자동 인식 75개 언어(RTL 포함) 지원.
- **Keywords:** 미술관, 명화, 갤러리, 퍼블릭 도메인, 무료, 무광고, 인테리어, 풍경화, 예술

### Spanish (`es-ES` / `es-MX`)
- **Title:** Art Commons TV
- **Short Description:** Arte gratis de 25 museos mundiales para Fire TV en 75 idiomas. Sin anuncios ni cuentas.
- **Long Description:**
  Convierte tu Fire TV en una galería serena con Art Commons TV: una colección gratuita, sin anuncios y de código abierto con obras maestras verificadas de dominio público y acceso abierto de 25 museos y archivos de todo el mundo.

  Se abre directamente en pantalla completa sin registro, sin cuotas y sin rastreo. Explora miles de pinturas, grabados japoneses, láminas botánicas y paisajes naturales del Museo Metropolitano de Arte, Rijksmuseum, Galería Nacional de Arte, Instituto de Arte de Chicago, Smithsonian, Harvard Art Museums, Museo Victoria y Alberto, Europeana y muchas más instituciones.
- **Key Product Features (Bullets):**
  - 100 % gratis para siempre — sin anuncios, sin suscripciones, sin cuentas y sin rastreo.
  - Obras verificadas de dominio público y acceso abierto de 25 museos y archivos mundiales.
  - 12 exposiciones curadas y 6 paletas cromáticas para combinar con cualquier estancia.
  - Paspartús de museo (Galería oscuro, Lino cálido, Blanco museo, Mate carbón, Llenar pantalla) y dípticos verticales automáticos.
  - Fijación de obras con Play/Pausa, atenuación nocturna, reloj minimalista y sonido ambiental opcional (desactivado por defecto).
  - Ficha de museo completa con código QR hacia la fuente institucional oficial.
  - Control móvil sin cuenta mediante código temporal de 4 caracteres desde cualquier navegador.
  - Colección sin conexión integrada y 75 idiomas con detección automática (incluidos RTL).
- **Keywords:** arte, museo, galería, pinturas, dominio público, gratis, sin anuncios, cultura, fotografía

### French (`fr-FR` / `fr-CA`)
- **Title:** Art Commons TV
- **Short Description:** Art gratuit de 25 musées mondiaux pour Fire TV en 75 langues. Sans pub ni compte.
- **Long Description:**
  Transformez votre Fire TV en mur de musée apaisant avec Art Commons TV — une galerie entièrement gratuite, sans publicité et open source réunissant des chefs-d'œuvre vérifiés du domaine public et en libre accès de 25 musées et archives du monde entier.

  Démarrez directement en plein écran sans inscription, sans abonnement et sans suivi. Explorez des tableaux, estampes japonaises, planches botaniques et grands paysages du Metropolitan Museum of Art, du Rijksmuseum, de la National Gallery of Art, de l'Art Institute of Chicago, du Smithsonian, des Harvard Art Museums, du Victoria and Albert Museum, d'Europeana et bien d'autres collections.
- **Key Product Features (Bullets):**
  - 100 % gratuit — sans publicité, sans abonnement, sans compte et sans suivi.
  - Œuvres vérifiées du domaine public et en libre accès issues de 25 musées et archives.
  - 12 expositions thématiques et 6 palettes chromatiques adaptées à chaque ambiance.
  - Passe-partout de musée (Galerie sombre, Lin chaud, Blanc musée, Mat anthracite, Plein écran) et diptyques portrait automatiques.
  - Épinglage d'œuvre (Lecture/Pause), atténuation nocturne, horloge discrète et ambiances sonores optionnelles (désactivées par défaut).
  - Cartel d'œuvre détaillé avec QR code vers la fiche officielle du musée.
  - Télécommande mobile sans compte via un code éphémère à 4 caractères dans le navigateur de votre téléphone.
  - Collection hors ligne intégrée et 75 langues détectées automatiquement (dont RTL).
- **Keywords:** art, musée, galerie, peinture, domaine public, gratuit, sans pub, culture, ambiance

### German (`de-DE`)
- **Title:** Art Commons TV
- **Short Description:** Kostenlose Kunst aus 25 Museen für Fire TV in 75 Sprachen. Ohne Werbung oder Abo.
- **Long Description:**
  Verwandeln Sie Ihren Fire TV in eine ruhige Museumswand mit Art Commons TV — einer vollständig kostenlosen, werbefreien Open-Source-Galerie mit geprüften gemeinfreien und Open-Access-Meisterwerken aus 25 Museen und Archiven weltweit.

  Direkter Start im Vollbild ohne Konto, ohne Abo und ohne Tracking. Entdecken Sie tausende Gemälde, japanische Holzschnitte, botanische Tafeln und Naturfotografie aus dem Metropolitan Museum of Art, dem Rijksmuseum, der National Gallery of Art, dem Art Institute of Chicago, Smithsonian Open Access, Harvard Art Museums, Victoria and Albert Museum, Europeana und weiteren Sammlungen.
- **Key Product Features (Bullets):**
  - Dauerhaft 100 % kostenlos — keine Werbung, kein Abo, kein Konto, kein Tracking.
  - Geprüfte gemeinfreie und Open-Access-Meisterwerke aus 25 Museen und Archiven weltweit.
  - 12 kuratierte Ausstellungen und 6 Farbpaletten passend zu jedem Raum.
  - Museums-Passepartouts (Dunkle Galerie, Warmes Leinen, Museumsweiß, Anthrazit matt, Vollbild) und automatische Hochformat-Diptychen.
  - Werk-Anheftung per Play/Pause, Abend-Dimmung, dezente Eck-Uhr und optionaler Raumklang (standardmäßig aus).
  - Vollständige Werkangaben mit QR-Code zur offiziellen Museumsseite.
  - Smartphone-Steuerung ohne Konto per temporärem 4-stelligem Code im mobilen Browser.
  - Integrierte Offline-Startsammlung und 75 automatisch erkannte Sprachen (inklusive RTL).
- **Keywords:** Kunst, Museum, Galerie, Gemälde, gemeinfrei, kostenlos, werbefrei, Wohnzimmer, Kultur

### Japanese (`ja-JP`)
- **Title:** アート・コモンズ TV
- **Short Description:** Fire TV向け・世界25美術館の無料ギャラリー（75言語対応）。広告・課金なし。
- **Long Description:**
  アート・コモンズ TV で Fire TV を静謐なリビング美術館に。世界25の美術館や文化アーカイブが公開するパブリックドメインおよびオープンアクセスの名作を、無料・広告なしで楽しめるオープンソースのギャラリーアプリです。

  ログイン、月額課金、トラッキング一切なし。メトロポリタン美術館、アムステルダム国立美術館、シカゴ美術館、ワシントン・ナショナル・ギャラリー、スミソニアン、ハーバード美術館、東京・京都国立博物館、韓国国立中央博物館、ヴィクトリア&アルバート博物館、ヨーロピアナなどの絵画、浮世絵、植物図譜、国立公園の写真を全画面で鑑賞できます。
- **Key Product Features (Bullets):**
  - 完全無料 — 広告なし、サブスクリプションなし、アカウント不要、追跡なし。
  - 世界25の美術館・アーカイブから厳選した検証済みパブリックドメイン・オープンアクセス作品を収録。
  - 12の企画展と6つのカラーパレットで空間の雰囲気に合わせて作品を切り替え。
  - 美術館仕様のマット（ダークギャラリー、ウォームリネン、ミュージアムホワイト、チャコール、全画面）と縦長2面ディプティク自動表示。
  - 再生/一時停止での作品固定、夜間減光、ミニマル時計、任意で選べる環境音（初期設定オフ）。
  - 決定ボタンで作家・年代・技法・所蔵館・公式ページへのQRコードを表示。
  - アカウント不要のスマホリモコン：4文字の一時コードでスマホから検索してFire TVに送信可能。
  - オフライン内蔵コレクションおよび75言語自動認識（RTL対応）。
- **Keywords:** 美術館, 名画, ギャラリー, 絵画, 浮世絵, パブリックドメイン, 無料, 広告なし, インテリア

### Portuguese (`pt-BR` / `pt-PT`)
- **Title:** Art Commons TV
- **Short Description:** Arte grátis de 25 museus mundiais para Fire TV em 75 idiomas. Sem anúncios ou contas.
- **Long Description:**
  Transforme seu Fire TV em uma galeria serena com o Art Commons TV — uma galeria totalmente gratuita, sem anúncios e de código aberto com obras-primas verificadas em domínio público e acesso aberto de 25 museus e arquivos do mundo inteiro.

  Abre direto em tela cheia, sem cadastro, sem assinatura e sem rastreamento. Explore pinturas, xilogravuras japonesas, pranchas botânicas e paisagens do Museu Metropolitano de Arte, Rijksmuseum, Galeria Nacional de Arte, Instituto de Arte de Chicago, Smithsonian Open Access, Harvard Art Museums, Museu Victoria e Albert, Europeana, Pinacoteca de São Paulo e outras instituições.
- **Key Product Features (Bullets):**
  - 100% gratuito para sempre — sem anúncios, sem assinatura, sem conta e sem rastreamento.
  - Obras verificadas em domínio público e acesso aberto de 25 museus e arquivos globais.
  - 12 exposições curadas e 6 paletas de cores para combinar com qualquer ambiente.
  - Passe-partout de museu (Galeria escuro, Linho quente, Branco museu, Fosco carvão, Preencher tela) e dípticos verticais automáticos.
  - Fixação de obra via Play/Pause, escurecimento noturno, relógio minimalista e som ambiente opcional (desativado por padrão).
  - Ficha completa da obra com código QR para o registro oficial do museu.
  - Controle pelo celular sem conta com código temporário de 4 caracteres no navegador.
  - Coleção inicial offline integrada e 75 idiomas com detecção automática (incluindo RTL).
- **Keywords:** arte, museu, galeria, pinturas, domínio público, grátis, sem anúncios, cultura, decoração

### Simplified Chinese (`zh-CN`)
- **Title:** 艺术公地 TV
- **Short Description:** 适用于 Fire TV 的全球 25 座博物馆免费画廊 · 75 种语言 · 无广告免账号零订阅。
- **Long Description:**
  使用艺术公地 TV，将您的 Fire TV 化作静谧的客厅美术馆。这是一款完全免费、无广告的开源画廊应用，呈现全球 25 座公共博物馆与文化档案馆的权威开放获取与公共领域传世名作。

  无需账号、无需付费、零追踪，打开即进入纯净全屏画廊。汇聚大都会艺术博物馆、阿姆斯特丹国立博物馆、芝加哥艺术博物馆、美国国家美术馆、史密森尼学会、哈佛艺术博物馆、台北故宫博物院、故宫博物院、东京与京都国立博物馆、维多利亚与阿尔伯特博物馆及欧洲数字图书馆的油画、浮世绘、东亚水墨、植物图谱与国家公园风光。
- **Key Product Features (Bullets):**
  - 永久完全免费 — 无广告、无订阅、免账号、零隐私追踪。
  - 精选全球 25 座公共博物馆与档案馆的公共领域与开放获取权威藏品。
  - 12 场策展特展与 6 大色彩调色板，随心契合客厅风格与心境。
  - 多种博物馆卡纸装裱风格（深色画廊、暖色亚麻、博物馆纯白、炭黑哑光、铺满屏幕）及竖幅双联自动配对。
  - 支持播放/暂停键定格画作、黄昏自动调暗、边角极简时钟与可选静谧环境音（默认关闭）。
  - 按确认键查看完整作品铭牌与官方馆藏二维码。
  - 免账号手机遥控：手机浏览器输入 4 位临时配对码即可搜索并推送作品到 Fire TV。
  - 内置离线精选作品并支持 75 种语言自动检测（含 RTL）。
- **Keywords:** 艺术, 博物馆, 画廊, 名画, 公共领域, 免费, 无广告, 客厅画框, 文化
