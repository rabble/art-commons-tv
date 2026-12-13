# Google Play (Android TV & Google TV) — Submission Pack

## 1. Release Target & Technical Summary

| Field | Value |
| :--- | :--- |
| **Application ID** | `org.artcommonstv.android` |
| **Minimum SDK** | Android API 24 (Android 7.0+) · TV Leanback (`android.software.leanback`, `touchscreen` not required) |
| **Google Play Services (GMS)** | **Zero GMS dependency** — pure AOSP Android + system WebView (`WebViewAssetLoader`) |
| **Main Launcher Activity** | `.GalleryActivity` (`CATEGORY_LEANBACK_LAUNCHER`) |
| **Native TV Screensaver** | `.GalleryDreamService` (`android.service.dreams.DreamService` with `BIND_DREAM_SERVICE`) |
| **Languages** | **75 UI languages** (5 RTL scripts) via native Android **`LocaleList`** bridge (`GalleryWebViewHost` injects `config.getLocales()` into `window.COMMONS_NATIVE_LOCALES`) |
| **Catalog Scope** | **25 world museums & archives** · 200+ bundled offline starter works · 12 Curated Exhibitions · 6 Color Palettes |
| **Category** | Art & Design / Lifestyle (Google TV / Android TV) |
| **Price & Monetization** | Free · Contains Ads: **No** · In-App Purchases: **No** |
| **Content Rating (IARC)** | Everyone / PEGI 3 / USK 0 / All Ages |
| **Publisher** | Rabble Labs Limited |
| **Privacy Policy URL** | `https://artcommonstv.rabblelabs.com/privacy-policy` |
| **Support Email** | `commons@commonsframe.org` |

### Automatic Set-Top Box & OEM Hardware Coverage
Because `org.artcommonstv.android` declares standard Android TV Leanback compatibility with **zero Google Mobile Services (GMS) dependency**, this single Google Play TV submission automatically covers:
- **NVIDIA Shield TV & Shield TV Pro**
- **Chromecast with Google TV (HD & 4K) & Google TV Streamer**
- **Walmart `onn.` Google TV (HD, 4K, 4K Pro)** *(note: Walmart `onn.` TVs powered by VIZIO OS use [`vizio-smartcast.md`](vizio-smartcast.md) instead)*
- **Sony Bravia (Google TV / Android TV)**
- **TCL (Google TV / Android TV models)**
- **Xiaomi TV Box S / Mi Box & Xiaomi TV (Google TV / Android TV)**
- Plus the same zero-GMS APK runs cleanly on **Amazon Fire OS 6+** ([`amazon-fire-vega.md`](amazon-fire-vega.md)) and **Whale OS 10** ([`whale-tv.md`](whale-tv.md))!

---

## 2. Google Play Data Safety Form Answers

Use these exact responses in Google Play Console → **App content → Data safety**:

| Form Prompt | Answer | Explanation |
| :--- | :--- | :--- |
| **Does your app collect or share any of the required user data types?** | **No** | Zero personal info, financial info, location, device/advertising IDs, or usage telemetry collected or shared. |
| **Is all of the user data collected by your app encrypted in transit?** | *(N/A — no user data collected; all catalog/artwork traffic uses HTTPS/TLS)* | All catalog JSON and artwork image requests go over HTTPS to `https://media.artcommonstv.rabblelabs.com`. |
| **Does your app provide a way for users to request that their data is deleted?** | *(N/A — no accounts or server-side user profiles)* | Local favorites and taste preferences can be erased anytime on-device via *Frame Settings → Reset Taste Profile*. |
| **Does your app use accounts or login?** | **No** | Launches straight into artwork. Optional *Phone Remote* uses an anonymous, ephemeral 4-character code that auto-expires after 30 minutes and stores zero PII. |
| **Contains Ads?** | **No** | Zero ad SDKs or sponsored placements. |

---

## 3. Android TV / Google TV Quality, Locale Bridge & Screensaver Compliance Notes

1. **Native Android TV Screensaver (`DreamService`):**
   - `GalleryDreamService` registers via `android.service.dreams.DreamService` and `res/xml/gallery_dream.xml`, letting users set **Art Commons TV** directly under **Settings → System → Ambient mode / Screen saver**.
   - Loads `https://appassets.androidplatform.net/gallery/index.html?mode=screensaver` through `WebViewAssetLoader` with a strict Content Security Policy (rejecting arbitrary origins and path traversal).
   - Tears down the WebView cleanly in `onDetachedFromWindow()` to avoid memory leaks.
2. **Native Android `LocaleList` Bridge (75 Languages + RTL):**
   - `GalleryWebViewHost` reads `Resources.getConfiguration().getLocales()` (sanitizing up to 8 BCP-47 tags) and injects `window.COMMONS_NATIVE_LOCALES` before the gallery boots — ensuring immediate auto-detection across all **75 languages** and **5 RTL scripts** (`ar`, `he`, `fa`, `ur`, `ps`) even on TV WebViews whose `navigator.languages` only exposes a single fallback tag.
3. **Never Hijacks Background Audio:**
   - WebView sets `setMediaPlaybackRequiresUserGesture(true)` and never requests `AudioManager` audio focus — so Spotify, YouTube Music, Plex, Cast, or podcasts continue playing undisturbed while Art Commons TV displays artwork or runs as a screensaver.
   - Optional ambient soundscapes default strictly to **Off**.
4. **10-Foot Leanback D-Pad Quality:**
   - Every control is reachable purely via TV D-pad (`Left`, `Right`, `Up`, `Down`, `DPAD_CENTER` / `Enter`, `Play/Pause` for Pin/Hold, `Back`) with visible focus rings and zero touchscreen dependency.
   - Supports 4K UHD displays with crisp vector UI, 5 museum-grade mat styles, and automatic side-by-side **Auto-Diptych** pairing for vertical works.
5. **Offline Resilience:**
   - Bundles the 200+ artwork offline starter catalog inside APK assets so first launch and screensaver activation never fail on a blank error screen.

---

## 4. Localized Store Listings (8 Core Storefront Languages; 75 Languages Inside App)

*(All Titles strictly ≤ 30 chars; all Short Descriptions strictly ≤ 80 chars for Google Play Console limits.)*

### English (`en-US`)
- **Title:** Art Commons TV
- **Short Description:** Free 4K art from 25 world museums & TV screensaver. 75 languages, zero ads.
- **Full Description:**
  Turn your Android TV or Google TV into a calm, 4K museum wall — and use it as your native TV Screensaver — with Art Commons TV. Completely free, ad-free, and open source, Art Commons TV showcases verified public-domain and open-access masterpieces from 25 world museums and cultural archives.

  No account, no subscription, and no tracking. Open the app or select Art Commons TV in your TV's Screensaver settings to enjoy full-screen paintings, woodblock prints, botanical plates, historic architecture, and national park photography from The Metropolitan Museum of Art, Rijksmuseum, National Gallery of Art, Art Institute of Chicago, Cleveland Museum of Art, Smithsonian Open Access, Harvard Art Museums, Victoria and Albert Museum, SMK — National Gallery of Denmark, Europeana, National Museum of Korea, Tokyo & Kyoto National Museums, Te Papa Tongarewa, and more.

  **Built for Android TV, Google TV & Set-Top Boxes**
  • **Native TV Screensaver (DreamService):** Set Art Commons TV as your Android TV / Google TV / Shield screensaver so idle screens become an ever-changing gallery.
  • **Music-Friendly:** Never interrupts background music or podcasts — optional ambient sound is off by default.
  • **12 Curated Exhibitions & 6 Color Palettes:** Browse themed shows (*Edo Rain & Mist*, *Quiet Dutch Interiors*, *National Parks at Golden Hour*, *Great Seascapes*) or filter by room-matching color palettes (*Warm Earth*, *Deep Blues*, *Monochrome & Ink*).
  • **Museum Mats & Auto-Diptychs:** Choose Dark Gallery Mat, Warm Linen, Museum White, Charcoal Matte, or Fill Screen, with automatic side-by-side diptych pairing for vertical works.
  • **Pin/Hold, Evening Dimming & Ambient Clock:** Press Play/Pause to hold any artwork on your wall, enable auto-dusk dimming, and toggle a burn-in-safe corner clock.
  • **Museum Placards & QR Links:** Press OK to inspect artist, date, medium, collection, license badge, and a scannable QR code to the official museum record.
  • **Accountless Phone Remote:** Enter a temporary 4-character pairing code on your phone browser (`artcommonstv.rabblelabs.com/remote`) to search the catalog and send or pin artworks to your TV.
  • **75 Languages & Zero Data Collected:** Auto-detects your TV language across 75 languages (including RTL scripts). Favorites and preferences stay strictly on your TV.

### Korean (`ko-KR`)
- **Title:** 아트 커먼즈 TV
- **Short Description:** 25개 세계 미술관 4K 명화 & TV 화면 보호기. 75개 언어, 광고·구독 없음.
- **Full Description:**
  아트 커먼즈 TV로 Android TV와 Google TV를 고요한 4K 거실 미술관으로 꾸며보세요. 기본 TV 화면 보호기(DreamService)로도 바로 설정할 수 있는 무료·무광고 오픈소스 갤러리입니다.

  계정, 구독, 추적 없이 실행 즉시 전 세계 25개 공공 미술관의 검증된 퍼블릭 도메인 및 오픈 액세스 명작을 감상하세요. 국립중앙박물관, 메트로폴리탄 미술관, 암스테르담 국립미술관, 시카고 미술관, 미국 국립미술관, 스미스소니언, 하버드 미술관, 도쿄·교토 국립박물관, 빅토리아 앨버트 박물관, 유로피아나, 미국 국립공원관리청 등의 소장품을 제공합니다.

  **Android TV · Google TV 맞춤 기능**
  • **기본 TV 화면 보호기 지원:** TV 설정에서 아트 커먼즈 TV를 화면 보호기로 지정해 대기 화면을 미술관으로 전환하세요.
  • **배경 음악 방해 없음:** Spotify나 음악 앱 재생을 끊지 않으며, 선택형 환경음은 기본 꺼짐 상태입니다.
  • **12개 큐레이션 특별전 & 6가지 색상 팔레트:** 테마 전시와 색채 팔레트로 공간 분위기에 어울리는 작품을 탐색하세요.
  • **뮤지엄 매트 & 세로 자동 디프티크:** 다크 갤러리, 웜 리넨, 뮤지엄 화이트, 차콜 매트, 전체 화면 및 세로 작품 자동 디프티크 배치 지원.
  • **작품 고정, 저녁 밝기 조절 & 미니멀 시계:** Play/Pause로 작품을 고정하고, 해 질 녘 자동 감광과 번인 방지 미세 이동 시계를 활용하세요.
  • **작품 설명 카드 & QR 출처:** 확인(OK) 키로 작가, 연도, 기법, 소장처, 라이선스 및 공식 박물관 QR 코드를 확인하세요.
  • **계정 없는 스마트폰 리모컨:** 휴대폰 브라우저에서 4자리 임시 코드로 작품을 검색하고 TV에 띄우거나 고정할 수 있습니다.
  • **75개 언어 자동 인식 & 수집 데이터 없음:** TV 시스템 언어에 자동 대응하며(RTL 포함 75개 언어), 즐겨찾기와 설정은 오직 이 TV에만 저장됩니다.

### Spanish (`es-ES` / `es-419`)
- **Title:** Art Commons TV
- **Short Description:** Arte 4K de 25 museos y salvapantallas gratis. 75 idiomas, sin anuncios.
- **Full Description:**
  Convierte tu Android TV o Google TV en una galería 4K — y úsala como salvapantallas nativo del televisor — con Art Commons TV. Totalmente gratuita, sin anuncios y de código abierto, reúne obras maestras verificadas de dominio público y acceso abierto de 25 museos y archivos de todo el mundo.

  Sin cuentas, sin suscripciones y sin rastreo. Disfruta de pinturas, grabados japoneses, láminas botánicas y paisajes del Museo Metropolitano de Arte, Rijksmuseum, Galería Nacional de Arte, Instituto de Arte de Chicago, Smithsonian, Harvard Art Museums, Museo Victoria y Alberto, Europeana, Museo Nacional de Corea y más instituciones.

  **Diseñada para Android TV y Google TV**
  • **Salvapantallas nativo (DreamService):** Configura Art Commons TV como salvapantallas del sistema en tu televisor.
  • **Compatible con tu música:** Nunca interrumpe música ni pódcasts de fondo; el sonido ambiental opcional viene desactivado.
  • **12 exposiciones curadas y 6 paletas de color:** Elige muestras temáticas o armoniza las obras con la paleta de tu salón.
  • **Paspartús de museo y dípticos automáticos:** Cinco estilos de encuadre y emparejamiento automático de obras verticales.
  • **Fijar obra y confort nocturno:** Pulsa Play/Pausa para fijar una obra, con atenuación automática al anochecer y reloj minimalista opcional.
  • **Ficha de obra con QR:** Pulsa OK para ver todos los créditos y escanear el enlace oficial del museo.
  • **Control móvil sin cuenta:** Usa un código temporal de 4 caracteres desde tu navegador móvil para buscar y enviar obras al TV.
  • **75 idiomas y cero recopilación de datos:** Detección automática del idioma del televisor (incluidos RTL). Favoritos y preferencias permanecen únicamente en tu televisor.

### French (`fr-FR`)
- **Title:** Art Commons TV
- **Short Description:** Art 4K de 25 musées et écran de veille gratuit. 75 langues, sans pub.
- **Full Description:**
  Transformez votre Android TV ou Google TV en galerie 4K — et en écran de veille natif — avec Art Commons TV. Entièrement gratuite, sans publicité et open source, l'application réunit des chefs-d'œuvre vérifiés du domaine public et en libre accès issus de 25 grands musées et archives du monde.

  Sans compte, sans abonnement et sans suivi. Explorez des tableaux, estampes japonaises, planches botaniques et grands paysages du Metropolitan Museum of Art, du Rijksmuseum, de la National Gallery of Art, de l'Art Institute of Chicago, du Smithsonian, des Harvard Art Museums, du Victoria and Albert Museum, d'Europeana et bien d'autres collections.

  **Conçue pour Android TV et Google TV**
  • **Écran de veille natif (DreamService) :** Définissez Art Commons TV comme écran de veille système de votre téléviseur.
  • **Respecte votre musique :** N'interrompt jamais la lecture audio en arrière-plan ; les ambiances sonores sont désactivées par défaut.
  • **12 expositions thématiques et 6 palettes chromatiques :** Parcourez des sélections curatées ou adaptez les teintes à votre pièce.
  • **Passe-partout de musée et diptyques automatiques :** Cinq styles d'encadrement et association automatique des œuvres verticales.
  • **Épinglage et confort nocturne :** Lecture/Pause pour épingler une œuvre, atténuation au crépuscule et horloge minimaliste optionnelle.
  • **Cartel d'œuvre et QR code :** Appuyez sur OK pour accéder aux crédits et à la fiche officielle du musée.
  • **Télécommande mobile sans compte :** Utilisez un code temporaire à 4 caractères sur votre téléphone pour rechercher et afficher une œuvre.
  • **75 langues et aucune donnée collectée :** Détection automatique de la langue système (dont RTL). Vos favoris et réglages restent strictement sur votre téléviseur.

### German (`de-DE`)
- **Title:** Art Commons TV
- **Short Description:** 4K-Kunst aus 25 Museen & TV-Bildschirmschoner. 75 Sprachen, werbefrei.
- **Full Description:**
  Verwandeln Sie Ihren Android TV oder Google TV in eine ruhige 4K-Museumswand — und nutzen Sie die App direkt als nativen TV-Bildschirmschoner. Art Commons TV ist vollständig kostenlos, werbefrei und Open Source und zeigt geprüfte gemeinfreie Meisterwerke aus 25 Museen und Archiven weltweit.

  Ohne Konto, ohne Abo und ohne Tracking. Entdecken Sie Gemälde, japanische Holzschnitte, botanische Tafeln und Naturfotografie aus dem Metropolitan Museum of Art, dem Rijksmuseum, der National Gallery of Art, dem Art Institute of Chicago, Smithsonian Open Access, Harvard Art Museums, Victoria and Albert Museum, Europeana und weiteren Sammlungen.

  **Gemacht für Android TV & Google TV**
  • **Nativer TV-Bildschirmschoner (DreamService):** Wählen Sie Art Commons TV direkt in den TV-Bildschirmschoner-Einstellungen aus.
  • **Musikfreundlich:** Unterbricht niemals laufende Musik oder Podcasts — optionaler Raumklang ist standardmäßig aus.
  • **12 kuratierte Ausstellungen & 6 Farbpaletten:** Thematische Ausstellungen und abgestimmte Farbwelten für Ihr Wohnzimmer.
  • **Museums-Passepartouts & Auto-Diptychen:** Fünf Rahmenstile und automatische Diptychon-Paarung für Hochformate.
  • **Anheften & Abend-Komfort:** Play/Pause zum Festhalten eines Werks, automatische Dimmung ab Dämmerung und optionale dezente Eck-Uhr.
  • **Werkangaben & QR-Nachweis:** Mit OK öffnen Sie Künstler, Datierung, Sammlung, Lizenz und QR-Code zur offiziellen Quelle.
  • **Smartphone-Steuerung ohne Konto:** Mit einem 4-stelligen Einmalcode im Browser Werke suchen und an den TV senden.
  • **75 Sprachen & keine Datenerhebung:** Automatische Erkennung der TV-Sprache (inklusive RTL). Favoriten und Einstellungen bleiben lokal auf Ihrem Fernseher.

### Japanese (`ja-JP`)
- **Title:** アート・コモンズ TV
- **Short Description:** 世界25美術館の無料4K名画＆TVスクリーンセーバー。75言語・広告なし。
- **Full Description:**
  アート・コモンズ TV は、Android TV・Google TV を静謐な4K美術館に変える無料・広告なしのオープンソースギャラリーです。ネイティブのTVスクリーンセーバー（DreamService）にも対応しています。

  アカウント登録、サブスクリプション、データ収集は一切不要。メトロポリタン美術館、アムステルダム国立美術館、シカゴ美術館、ワシントン・ナショナル・ギャラリー、スミソニアン、ハーバード美術館、東京・京都国立博物館、韓国国立中央博物館、ヴィクトリア&アルバート博物館、ヨーロピアナなど世界25館のパブリックドメイン名作を全画面で楽しめます。

  **Android TV・Google TV に最適化**
  • **ネイティブTVスクリーンセーバー対応：** テレビ本体のスクリーンセーバー設定からそのまま利用できます。
  • **音楽再生を妨げない設計：** バックグラウンド再生中の音楽やポッドキャストを止めません（環境音は初期設定オフ）。
  • **12の企画展と6つのカラーパレット：** テーマ展や空間に合う色彩で作品を簡単に切り替え。
  • **美術館マットと縦長自動2面展示：** 5種類の額装スタイルと縦長作品の自動2面ディプティク表示。
  • **作品固定・夜間減光・ミニマル時計：** 再生/一時停止で作品を固定でき、夕暮れからの自動減光と焼き付き配慮の時計表示を搭載。
  • **作品解説と公式QRコード：** 決定キーでクレジットと所蔵館ページへのQRコードを表示。
  • **アカウント不要のスマホリモコン：** 4文字の一時コードでスマホから作品を検索してテレビに送れます。
  • **75言語自動対応＆データ収集ゼロ：** テレビの言語設定に自動対応（RTL含む75言語）。お気に入りや設定はすべてテレビ本体のみに保存されます。

### Portuguese (`pt-BR` / `pt-PT`)
- **Title:** Art Commons TV
- **Short Description:** Arte 4K de 25 museus e proteção de tela grátis. 75 idiomas, sem anúncios.
- **Full Description:**
  Transforme sua Android TV ou Google TV em uma galeria 4K — e use o app como proteção de tela nativa da TV — com o Art Commons TV. Totalmente gratuito, sem anúncios e de código aberto, reúne obras-primas verificadas em domínio público e acesso aberto de 25 grandes museus e arquivos do mundo.

  Sem conta, sem assinatura e sem rastreamento. Explore pinturas, xilogravuras japonesas, pranchas botânicas e paisagens do Museu Metropolitano de Arte, Rijksmuseum, Galeria Nacional de Arte, Instituto de Arte de Chicago, Smithsonian Open Access, Harvard Art Museums, Museu Victoria e Albert, Europeana, Pinacoteca de São Paulo e outros acervos.

  **Feito para Android TV e Google TV**
  • **Proteção de tela nativa (DreamService):** Configure o Art Commons TV diretamente como proteção de tela do sistema.
  • **Respeita sua música:** Nunca interrompe músicas ou podcasts em segundo plano; sons ambientes vêm desativados por padrão.
  • **12 exposições curadas e 6 paletas de cores:** Descubra mostras temáticas ou filtre por cores que harmonizam com sua sala.
  • **Passe-partout de museu e dípticos automáticos:** Cinco estilos de moldura e pareamento automático de obras verticais.
  • **Fixar obra e conforto noturno:** Play/Pause para fixar uma obra, escurecimento automático ao anoitecer e relógio minimalista opcional.
  • **Ficha da obra com QR:** Pressione OK para conferir créditos completos e o link oficial do museu.
  • **Controle pelo celular sem conta:** Use um código temporário de 4 caracteres no navegador do celular para pesquisar e enviar obras à TV.
  • **75 idiomas e zero coleta de dados:** Detecta automaticamente o idioma da TV (incluindo RTL). Favoritos e ajustes ficam somente na sua TV.

### Simplified Chinese (`zh-CN`)
- **Title:** 艺术公地 TV
- **Short Description:** 全球 25 座博物馆免费 4K 画廊与电视屏保，75 种语言，无广告免账号。
- **Full Description:**
  使用艺术公地 TV，将您的 Android TV 或 Google TV 变成静谧的 4K 博物馆墙面，并支持直接设为系统原生电视屏保（DreamService）。完全免费、无广告、开源，汇聚全球 25 座公共博物馆与档案馆的公共领域与开放获取名作。

  无需账号、无需付费、零追踪。欣赏来自大都会艺术博物馆、阿姆斯特丹国立博物馆、芝加哥艺术博物馆、美国国家美术馆、史密森尼学会、哈佛艺术博物馆、台北故宫博物院、故宫博物院、东京与京都国立博物馆、维多利亚与阿尔伯特博物馆及欧洲数字图书馆的传世绘画、浮世绘、植物图谱与自然摄影。

  **专为 Android TV 与 Google TV 打造**
  • **原生电视屏保（DreamService）：** 在系统屏保设置中选择艺术公地 TV，让闲置屏幕自动呈现艺术佳作。
  • **不打断背景音乐：** 绝不抢占系统音频焦点，可边听音乐边赏画（环境音默认关闭）。
  • **12 场策展特展与 6 大色彩调色板：** 浏览主题特展或按色彩风格搭配客厅格调。
  • **博物馆卡纸装裱与竖幅自动双联：** 五种画框风格，自动将竖幅名作配对为双联展陈。
  • **定格画作、夜间柔光与极简时钟：** 播放/暂停键即可定格作品，支持黄昏自动调暗与防烧屏边角时钟。
  • **作品铭牌与官方二维码：** 按确认键查看完整署名与官方藏品页二维码。
  • **免账号手机遥控：** 手机浏览器输入 4 位临时配对码，轻松搜索并将画作推送或定格到电视。
  • **75 种语言自动适配与零数据收集：** 自动跟随电视系统语言（含 RTL）。所有收藏与设置仅保留在您的电视本地。
