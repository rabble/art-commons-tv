# LG Seller Lounge (webOS) — Submission Pack

## 1. Release Targets & Technical Summary

| Field | Classic Build *(Submit First)* | Native Flutter Build *(webOS 26 Track)* |
| :--- | :--- | :--- |
| **App ID** | `org.commonsframe.tv.classic` | `org.commonsframe.tv` |
| **Target OS** | LG webOS 6.0 – 25+ (broad fleet coverage) | LG webOS 26 Re:New+ |
| **Package Type** | Featherweight Web App (`.ipk`, ES2019 Vanilla JS/CSS) | Native `flutter-webos` (`.ipk`) |
| **Resolution** | 1920×1080 logical UI (`resolution: "1920x1080"`) | 1920×1080 logical UI |
| **Languages** | **75 UI languages** (5 RTL scripts) via `getSystemSettings` (`localeInfo`) auto-detection | **75 UI languages** via Flutter platform locale |
| **Catalog Scope** | **25 world museums & archives** · 200+ offline starter works · 12 Exhibitions · 6 Palettes | Identical 25-museum catalog |
| **Screensaver Config** | `screenSaverProperties.preferredType = 3`, `useGalleryMode = true` | `screenSaverProperties.preferredType = 3`, `useGalleryMode = true` |
| **ACG Declarations** | `["settings.query"]` (reads system UI locale via `getSystemSettings`) | `[]` (uses Flutter platform locale) |
| **Category** | Entertainment / Lifestyle (Art & Culture) | Entertainment / Lifestyle (Art & Culture) |
| **Monetization** | Free · No Ads · No In-App Purchases · No Account | Free · No Ads · No In-App Purchases · No Account |
| **Publisher** | Rabble Labs Limited | Rabble Labs Limited |
| **Privacy Policy** | `https://artcommonstv.rabblelabs.com/privacy-policy` | `https://artcommonstv.rabblelabs.com/privacy-policy` |
| **Support Email** | `commons@commonsframe.org` | `commons@commonsframe.org` |

> **Engineering Evidence Reference:** Pair this listing copy with the working UX scenario, device QA logs, and self-checklist in [`docs/lg-store/`](../lg-store/). Official LG references: [LG web engine versions](https://webostv.developer.lge.com/develop/specifications/web-api-and-web-engine) · [LG app approval](https://webostv.developer.lge.com/distribute/app-approval-process) · [LG self-checklist](https://webostv.developer.lge.com/distribute/app-self-checklist).

---

## 2. Release Sequencing Lesson (Divine TV LG R&D Learning)

From Divine TV's hands-on LG webOS hardware validation and Seller Lounge R&D:
- **Submit the featherweight Classic web IPK (`org.commonsframe.tv.classic`) first.** Our zero-framework ES2019 web IPK launches fast, stays well within strict webOS 6–25 RAM ceilings, passes LG Seller Lounge standard web-app certification cleanly across the widest installed base of LG OLED, QNED, and UHD TVs, and already has physical LG TV QA heritage.
- **Advance native `flutter-webos` (`org.commonsframe.tv`) on webOS 26 Re:New+ as a parallel track.** Native ARM IPK eligibility, supported firmware tiers, and LG toolchain handoff require explicit confirmation with LG Seller Lounge contacts before broad store submission. Shipping the Classic web IPK first ensures zero delay reaching LG households today while keeping the native `flutter-webos` upgrade path ready for webOS 26+.

---

## 3. OLED, Gallery Mode & webOS Compliance Notes for LG QA

1. **Official LG Gallery Screensaver Policy:** Both manifests declare `screenSaverProperties.preferredType: 3` and `useGalleryMode: true`. On supported OLED TVs, webOS gradually dims the screen and activates the system screensaver after 30 minutes without video playback. The app includes **no keep-awake switch**, **no hidden video loop**, and **no display-service bypass**.
2. **OLED-Considerate Defaults:** Launches in **Dark Gallery Mat** (low-luminance framing) with 90-second gentle crossfade rotation. Optional Landscape Location Pill and Ambient Clock periodically shift corners with pixel micro-offsets. Evening Dimming (`Auto at Dusk`, `70%`, `45%`) lets viewers further soften evening luminance.
3. **75 Languages & Native webOS Locale Detection:** Queries `luna://com.webos.settingsservice` (`getSystemSettings` with `keys: ["localeInfo"]`, declared via ACG `settings.query`) to match the TV's system language automatically across **75 languages** (including 5 RTL scripts: Arabic, Hebrew, Persian, Urdu, Pashto), with manual override in Frame Settings.
4. **Back Button & Magic Remote Ergonomics:**
   - Pressing **Back** while the Museum Placard, Bottom Shelf, or Phone Remote panel is open closes the overlay first and restores focus.
   - At root on Classic webOS, **Back** calls `webOS.platformBack()` once so webOS presents the native exit/Home UX (no duplicate confirmation dialog).
   - Magic Remote pointer movement reveals minimal corner controls and auto-hides after 4 seconds; clicking outside an overlay dismisses it cleanly.
   - Pressing **Play/Pause** pins or unpins the current artwork across launches; portrait artworks pair automatically into balanced side-by-side **Auto-Diptychs**.
5. **Offline & Cold-Boot Resilience:** Boots immediately from a bundled 200+ artwork public-domain starter catalog so artwork appears immediately even before network refresh completes.
6. **Audio Respect:** Optional ambient soundscapes (*Museum Hush*, *Gentle Rain*) default to **Off** and never initialize audio unless explicitly selected by the user.

---

## 4. Localized Store Listings (8 Core Storefront Languages; 75 Languages Inside App)

### English (`en`)
- **Title:** Art Commons TV
- **Short Description:** Free museum art from 25 world institutions in 75 languages. No ads, no accounts.
- **Full Description:**
  Turn your LG TV into a calm, living museum wall with Art Commons TV — a completely free, ad-free, open-source gallery of verified public-domain and open-access masterpieces from 25 world museums and cultural archives.

  Launch directly into full-screen art with no sign-in, no paywall, and no tracking. Explore thousands of paintings, woodblock prints, botanical plates, historic architecture, and national park photographs from The Metropolitan Museum of Art, Rijksmuseum, National Gallery of Art, Art Institute of Chicago, Cleveland Museum of Art, Smithsonian Open Access, Harvard Art Museums, Victoria and Albert Museum, SMK — National Gallery of Denmark, Europeana, National Museum of Korea, Tokyo & Kyoto National Museums, Te Papa Tongarewa, the U.S. National Park Service, and more.

  **Designed for Living Rooms & OLED TVs**
  • **12 Curated Exhibitions & 6 Color Palettes:** Match your room's mood with themed exhibitions (*Edo Rain & Mist*, *Quiet Dutch Interiors*, *National Parks at Golden Hour*, *Great Seascapes*) or filter by color palette (*Warm Earth*, *Deep Blues*, *Monochrome & Ink*).
  • **Museum Framing & Auto-Diptychs:** Choose Dark Gallery Mat (OLED-friendly default), Warm Linen, Museum White, Charcoal Matte, or Fill Screen — and automatically pair vertical works into balanced side-by-side diptychs.
  • **Pin/Hold & Evening Comfort:** Press Play/Pause to pin any work to your wall, enable auto-dusk evening dimming, show a subtle burn-in-safe corner clock, or opt into gentle ambient soundscapes (off by default).
  • **Museum Placard & QR Provenance:** Press OK on any artwork to view artist, date, medium, collection, license badge, and a scannable QR code to the official museum record.
  • **Accountless Phone Remote:** Scan a temporary 4-character pairing code from your phone browser (`artcommonstv.rabblelabs.com/remote`) to search the collection and send or pin artworks to your TV — no mobile app or account needed.
  • **75 Languages & Private by Design:** Automatically matches your LG TV's language across 75 languages (including RTL scripts). Your favorites and on-device taste profile stay strictly on your TV.
- **Keywords:** art gallery, museum, public domain, paintings, wall art, ambient, fine art, nature, free, no ads

### Korean (`ko`)
- **Title:** 아트 커먼즈 TV
- **Short Description:** 전 세계 25개 미술관의 무료 명화 갤러리 · 75개 언어 지원 · 광고·계정·구독 없음.
- **Full Description:**
  아트 커먼즈 TV와 함께 LG TV를 고요하고 품격 있는 거실 미술관으로 바꿔보세요. 전 세계 25개 공공 미술관과 문화 아카이브의 검증된 퍼블릭 도메인 및 오픈 액세스 명작을 무료·무광고로 감상할 수 있는 오픈소스 갤러리입니다.

  로그인, 유료 구독, 광고 없이 실행 즉시 전체 화면 명화로 시작합니다. 국립중앙박물관, 메트로폴리탄 미술관, 암스테르담 국립미술관, 시카고 미술관, 미국 국립미술관, 스미스소니언, 하버드 미술관, 도쿄·교토 국립박물관, 빅토리아 앨버트 박물관, 유로피아나, 테 파파 통가레와, 미국 국립공원관리청 등 세계 유수 기관의 회화, 우키요에, 수묵화, 식물도감, 대자연 사진을 만나보세요.

  **거실과 OLED TV를 위한 세심한 설계**
  • **12개 큐레이션 특별전 & 6가지 색상 팔레트:** *에도의 비와 안개*, *고요한 네덜란드 실내화*, *황금빛 국립공원* 등 테마 전시와 *따뜻한 대지*, *깊은 푸른빛*, *모노크롬과 수묵* 팔레트로 공간 분위기에 꼭 맞는 작품을 고르세요.
  • **뮤지엄 액자 매트 & 세로 자동 디프티크:** OLED에 편안한 다크 갤러리 매트(기본값), 웜 리넨, 뮤지엄 화이트, 차콜 매트, 화면 가득 채우기를 지원하며 세로 작품을 조화로운 2폭 디프티크로 자동 배치합니다.
  • **작품 고정 & 저녁 시간의 편안함:** Play/Pause로 원하는 작품을 화면에 고정하고, 해 질 녘 자동 밝기 조절, 번인 방지 미세 이동 미니멀 시계, 선택형 고요한 미술관·빗소리 환경음을 제공합니다.
  • **작품 설명 카드 & QR 출처 확인:** 확인(OK) 버튼을 누르면 작가, 연도, 기법, 소장처, 라이선스 배지, 그리고 박물관 원문으로 연결되는 QR 코드를 바로 확인할 수 있습니다.
  • **계정 없는 스마트폰 리모컨:** 별도 앱이나 로그인 없이 4자리 임시 코드로 휴대폰에서 작품을 검색해 TV에 띄우거나 고정할 수 있습니다.
  • **75개 언어 자동 인식 & 완벽한 개인정보 보호:** TV 시스템 언어를 자동으로 감지해 75개 언어(RTL 포함)를 지원하며, 즐겨찾기와 설정은 오직 이 TV 내부에만 저장됩니다.
- **Keywords:** 미술관, 명화, 갤러리, 액자, 퍼블릭 도메인, 무료, 무광고, 인테리어, 풍경화, 예술

### Spanish (`es`)
- **Title:** Art Commons TV
- **Short Description:** Arte gratis de 25 museos mundiales en 75 idiomas. Sin anuncios ni cuentas.
- **Full Description:**
  Convierte tu televisor LG en una galería serena con Art Commons TV: una colección gratuita, sin anuncios y de código abierto con obras maestras verificadas de dominio público y acceso abierto de 25 museos y archivos de todo el mundo.

  Se abre directamente en pantalla completa sin registro, sin suscripciones y sin rastreo. Explora miles de pinturas, grabados japoneses, láminas botánicas, arquitectura histórica y fotografías de parques nacionales del Museo Metropolitano de Arte, el Rijksmuseum, la Galería Nacional de Arte, el Instituto de Arte de Chicago, el Smithsonian, los Museos de Arte de Harvard, el Museo Victoria y Alberto, Europeana, el Museo Nacional de Corea y muchas más instituciones.

  **Pensado para el salón y pantallas OLED**
  • **12 exposiciones curadas y 6 paletas de color:** Elige colecciones temáticas (*Lluvia y niebla de Edo*, *Interiores neerlandeses serenos*, *Grandes marinas*) o filtra por paleta cromática (*Tierras cálidas*, *Azules profundos*, *Monocromo y tinta*) para armonizar con tu espacio.
  • **Paspartús de museo y dípticos verticales automáticos:** Selecciona Paspartú galería oscuro (predeterminado para OLED), Lino cálido, Blanco museo, Mate carbón o Llenar pantalla, con emparejamiento automático de obras verticales en díptico.
  • **Fijar obra y confort nocturno:** Pulsa Play/Pausa para fijar una obra en tu pared, activa la atenuación automática al anochecer, el reloj minimalista con desplazamiento discreto y el sonido ambiental opcional.
  • **Ficha de obra con QR:** Pulsa OK para ver artista, fecha, técnica, colección, licencia y un código QR al registro oficial del museo.
  • **Control móvil sin cuenta:** Usa un código temporal de 4 caracteres desde el navegador de tu teléfono para buscar y enviar o fijar obras en tu TV.
  • **75 idiomas y privacidad total:** Detecta automáticamente el idioma de tu TV entre 75 idiomas (incluidos idiomas RTL). Tus favoritos y preferencias permanecen exclusivamente en tu televisor.
- **Keywords:** arte, museo, galería, pinturas, dominio público, cuadro, gratis, sin anuncios, decoración, cultura

### French (`fr`)
- **Title:** Art Commons TV
- **Short Description:** Art gratuit de 25 musées mondiaux en 75 langues. Sans pub, compte ni abonnement.
- **Full Description:**
  Transformez votre téléviseur LG en un mur de musée apaisant avec Art Commons TV — une galerie entièrement gratuite, sans publicité et open source réunissant des chefs-d'œuvre vérifiés du domaine public et en libre accès issus de 25 musées et archives du monde entier.

  L'application s'ouvre immédiatement sur l'art en plein écran, sans création de compte, sans abonnement et sans suivi. Parcourez des milliers de tableaux, estampes japonaises, planches botaniques, architectures historiques et paysages de parcs nationaux provenant du Metropolitan Museum of Art, du Rijksmuseum, de la National Gallery of Art, de l'Art Institute of Chicago, du Smithsonian, des Harvard Art Museums, du Victoria and Albert Museum, d'Europeana, du Musée national de Corée et bien d'autres institutions.

  **Conçu pour le salon et les écrans OLED**
  • **12 expositions thématiques et 6 palettes chromatiques :** Explorez des parcours curatés (*Pluie et brume d'Edo*, *Intérieurs hollandais paisibles*, *Grandes marines*) ou accordez les œuvres aux teintes de votre pièce (*Terres chaudes*, *Bleus profonds*, *Monochrome et encre*).
  • **Passe-partout de musée et diptyques portrait automatiques :** Choisissez Galerie sombre (par défaut pour OLED), Lin chaud, Blanc musée, Mat anthracite ou Plein écran, avec association automatique en diptyque des œuvres verticales.
  • **Épinglage et confort en soirée :** Appuyez sur Lecture/Pause pour maintenir une œuvre à l'écran, activez l'atténuation automatique au crépuscule, l'horloge discrète anti-marquage et les ambiances sonores optionnelles.
  • **Cartel d'œuvre et QR source :** Appuyez sur OK pour consulter l'artiste, la date, la technique, la collection, la licence et le QR code vers la fiche officielle du musée.
  • **Télécommande mobile sans compte :** Saisissez un code éphémère à 4 caractères dans le navigateur de votre téléphone pour rechercher et afficher ou épingler une œuvre sur votre TV.
  • **75 langues et respect absolu de la vie privée :** Détection automatique de la langue de votre téléviseur parmi 75 langues (dont l'écriture de droite à gauche). Vos favoris et affinités restent strictement sur votre téléviseur.
- **Keywords:** art, musée, galerie, peinture, domaine public, cadre, gratuit, sans pub, culture, ambiance

### German (`de`)
- **Title:** Art Commons TV
- **Short Description:** Kostenlose Kunst aus 25 Weltmuseen in 75 Sprachen. Ohne Werbung und Konto.
- **Full Description:**
  Verwandeln Sie Ihren LG Fernseher in eine ruhige Museumswand mit Art Commons TV — einer vollständig kostenlosen, werbefreien Open-Source-Galerie mit geprüften gemeinfreien und Open-Access-Meisterwerken aus 25 Museen und Archiven weltweit.

  Starten Sie direkt im Vollbild ohne Anmeldung, ohne Abo und ohne Tracking. Entdecken Sie tausende Gemälde, japanische Holzschnitte, botanische Tafeln, historische Architektur und Nationalpark-Fotografien aus dem Metropolitan Museum of Art, dem Rijksmuseum, der National Gallery of Art, dem Art Institute of Chicago, Smithsonian Open Access, Harvard Art Museums, Victoria and Albert Museum, Europeana, Nationalmuseum von Korea und weiteren Sammlungen.

  **Entwickelt für Wohnzimmer und OLED-Fernseher**
  • **12 kuratierte Ausstellungen & 6 Farbpaletten:** Genießen Sie thematische Ausstellungen (*Regen & Nebel von Edo*, *Stille niederländische Interieurs*, *Große Seestücke*) oder stimmen Sie Farben (*Warme Erdtöne*, *Tiefes Blau*, *Monochrom & Tusche*) auf Ihren Raum ab.
  • **Museums-Passepartouts & Auto-Diptychen:** Wählen Sie Dunkles Galerie-Passepartout (OLED-schonender Standard), Warmes Leinen, Museumsweiß, Anthrazit matt oder Vollbild — inklusive automatischer Paarung von Hochformatwerken.
  • **Anheften & angenehm am Abend:** Mit Play/Pause halten Sie jedes Werk fest; optionale Dimmung ab Dämmerung, dezente Eck-Uhr mit sanfter Positionsverschiebung und optionaler Raumklang.
  • **Werkangaben & QR-Nachweis:** Drücken Sie OK für Künstler, Datierung, Technik, Sammlung, Lizenz und QR-Code zur offiziellen Museumsseite.
  • **Smartphone-Steuerung ohne Konto:** Scannen Sie einen temporären 4-stelligen Code im Smartphone-Browser, um Werke zu suchen und an den Fernseher zu senden oder anzuheften.
  • **75 Sprachen & Datenschutz ab Werk:** Erkennt automatisch die Sprache Ihres Fernsehers aus 75 Sprachen (inklusive RTL-Schriften). Favoriten und Geschmacksprofil bleiben ausschließlich lokal auf Ihrem Fernseher.
- **Keywords:** Kunst, Museum, Galerie, Gemälde, gemeinfrei, kostenlos, werbefrei, Wohnzimmer, Bilderrahmen, Kultur

### Japanese (`ja`)
- **Title:** アート・コモンズ TV
- **Short Description:** 世界25美術館の無料名画ギャラリー・75言語対応。広告・アカウント・課金なし。
- **Full Description:**
  アート・コモンズ TV は、世界25の美術館や文化アーカイブが公開するパブリックドメインおよびオープンアクセスの名作を、無料・広告なしで楽しめるオープンソースのギャラリーアプリです。

  ログイン、月額課金、トラッキングは一切不要。起動するとすぐに全画面で美しい作品が広がります。メトロポリタン美術館、アムステルダム国立美術館、シカゴ美術館、ワシントン・ナショナル・ギャラリー、スミソニアン、ハーバード美術館、東京・京都国立博物館、韓国国立中央博物館、ヴィクトリア&アルバート博物館、ヨーロピアナ、テ・パパ国立博物館、米国国立公園局などから厳選された絵画、浮世絵、水墨画、ボタニカル図譜、大自然の写真を収蔵しています。

  **リビングとOLEDテレビに寄り添う設計**
  • **12の企画展と6つのカラーパレット：** *江戸の雨と霧*、*静謐なオランダの室内画*、*黄金色の国立公園* などのテーマ展や、お部屋の雰囲気に合わせた色彩フィルターで作品を選べます。
  • **美術館仕様のマットと自動2面ディプティク：** OLEDに配慮したダークギャラリーマット（初期設定）、ウォームリネン、ミュージアムホワイト、チャコールマット、全画面表示から選択可能。縦長作品は美しい2面ディプティクとして自動ペアリングします。
  • **作品固定と夜間のくつろぎ：** 再生/一時停止で作品を画面に固定でき、夕暮れからの自動減光、焼き付き配慮のミニマル時計、任意でオンにできる静かな環境音を搭載。
  • **作品解説とQRコード：** 決定キーを押すと作家・制作年・技法・所蔵館・ライセンス表示と、公式所蔵ページへアクセスできるQRコードを表示します。
  • **アカウント不要のスマホリモコン：** 4文字の一時コードでスマホのブラウザから作品を検索し、テレビに表示・固定できます。
  • **75言語の自動切替＆プライバシー重視：** テレビの言語設定に自動で対応（RTL含む75言語）。お気に入りや設定はすべてテレビ本体のみに保存されます。
- **Keywords:** 美術館, 名画, ギャラリー, 絵画, 浮世絵, パブリックドメイン, 無料, 広告なし, インテリア, アート

### Portuguese (`pt`)
- **Title:** Art Commons TV
- **Short Description:** Arte grátis de 25 museus mundiais em 75 idiomas. Sem anúncios ou contas.
- **Full Description:**
  Transforme sua TV LG em uma galeria serena com o Art Commons TV — uma galeria totalmente gratuita, sem anúncios e de código aberto com obras-primas verificadas em domínio público e acesso aberto de 25 museus e arquivos do mundo inteiro.

  Abre diretamente em tela cheia, sem cadastro, sem assinatura e sem rastreamento. Explore milhares de pinturas, xilogravuras japonesas, pranchas botânicas, arquitetura histórica e fotografias de parques nacionais do Museu Metropolitano de Arte, Rijksmuseum, Galeria Nacional de Arte, Instituto de Arte de Chicago, Smithsonian Open Access, Harvard Art Museums, Museu Victoria e Albert, Europeana, Pinacoteca de São Paulo e outras instituições.

  **Projetado para salas de estar e TVs OLED**
  • **12 exposições curadas e 6 paletas de cores:** Descubra mostras temáticas (*Chuva e névoa de Edo*, *Interiores holandeses serenos*, *Grandes marinhas*) ou combine obras com a paleta do ambiente (*Terras quentes*, *Azules profundos*, *Monocromático e nanquim*).
  • **Passe-partout de museu e dípticos verticais automáticos:** Escolha Galeria escuro (padrão ideal para OLED), Linho quente, Branco museu, Fosco carvão ou Preencher tela, com pareamento automático de obras verticais lado a lado.
  • **Fixar obra e conforto noturno:** Pressione Play/Pause para fixar uma obra, ative o escurecimento automático ao anoitecer, relógio minimalista com microdeslocamento e sons ambientes opcionais.
  • **Ficha da obra e QR oficial:** Pressione OK para ver artista, data, técnica, coleção, licença e um código QR para o registro oficial do museu.
  • **Controle pelo celular sem conta:** Use um código temporário de 4 caracteres no navegador do celular para pesquisar e enviar ou fixar obras na TV.
  • **75 idiomas e privacidade por padrão:** Detecta automaticamente o idioma da sua TV entre 75 idiomas (incluindo RTL). Seus favoritos e preferências ficam salvos exclusivamente na sua TV.
- **Keywords:** arte, museu, galeria, pinturas, domínio público, quadro, grátis, sem anúncios, decoração, cultura

### Simplified Chinese (`zh`)
- **Title:** 艺术公地 TV
- **Short Description:** 全球 25 座博物馆免费名画画廊 · 支持 75 种语言 · 无广告免账号零订阅。
- **Full Description:**
  使用艺术公地 TV，将你的 LG 电视化作静谧的客厅美术馆。这是一款完全免费、无广告的开源画廊应用，汇聚全球 25 座公共博物馆与文化档案馆的权威开放获取与公共领域名作。

  无需登录、无需付费、无追踪，打开即全屏呈现传世艺术。浏览来自大都会艺术博物馆、阿姆斯特丹国立博物馆、芝加哥艺术博物馆、美国国家美术馆、史密森尼学会、哈佛艺术博物馆、台北故宫博物院、故宫博物院、东京与京都国立博物馆、韩国国立中央博物馆、维多利亚与阿尔伯特博物馆及欧洲数字图书馆的数千幅油画、浮世绘、东亚水墨、博物植物图谱与国家公园风光摄影。

  **专为客厅与 OLED 电视匠心打造**
  • **12 场策展特展与 6 大色彩调色板：** 随心漫步*江户烟雨*、*静谧荷兰室内画*、*黄金时刻国家公园*等策展专题，或按*暖土与赭石*、*深蓝与夜曲*、*黑白与水墨*等色系搭配家居氛围。
  • **博物馆卡纸装裱与竖幅自动双联：** 提供深色画廊卡纸（OLED 友好默认项）、暖色亚麻、博物馆纯白、炭黑哑光及铺满屏幕风格，并可将竖幅作品自动配对为均衡双联画。
  • **定格画作与夜间柔和体验：** 按播放/暂停键即可将喜爱的作品定格墙面，支持黄昏自动调暗、防烧屏微移极简时钟及可选静谧环境音。
  • **作品铭牌与官方二维码：** 按确认键即可查看艺术家、年代、媒材、馆藏机构、许可标识，并扫码直达博物馆官方藏品页。
  • **免账号手机遥控：** 手机浏览器输入 4 位临时配对码，即可搜索并将心仪作品推送或定格在电视屏幕上。
  • **75 种语言自动适配与本地隐私优先：** 自动识别电视系统语言并支持 75 种语言（含从右到左文字）。你的收藏与品味偏好仅保存在这台电视本地。
- **Keywords:** 艺术, 博物馆, 画廊, 名画, 公共领域, 免费, 无广告, 客厅画框, 壁纸, 文化
