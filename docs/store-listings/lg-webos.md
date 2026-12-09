# LG Seller Lounge (webOS) — Submission Pack

## 1. Release Targets & Technical Summary

| Field | Classic Build | Native Flutter Build |
| :--- | :--- | :--- |
| **App ID** | `org.commonsframe.tv.classic` | `org.commonsframe.tv` |
| **Target OS** | LG webOS 6.0 – 25 | LG webOS 26 Re:New+ |
| **Package Type** | Web App (`.ipk`, ES2019 Vanilla JS/CSS) | Native `flutter-webos` (`.ipk`) |
| **Resolution** | 1920×1080 logical UI (`resolution: "1920x1080"`) | 1920×1080 logical UI |
| **Screensaver Config** | `screenSaverProperties.preferredType = 3`, `useGalleryMode = true` | `screenSaverProperties.preferredType = 3`, `useGalleryMode = true` |
| **ACG Declarations** | `["settings.query"]` (reads system UI locale via `getSystemSettings`) | `[]` (uses Flutter platform locale) |
| **Category** | Entertainment / Lifestyle (Art & Culture) | Entertainment / Lifestyle (Art & Culture) |
| **Monetization** | Free · No Ads · No In-App Purchases · No Account | Free · No Ads · No In-App Purchases · No Account |
| **Privacy Policy** | `https://artcommonstv.rabblelabs.com/privacy-policy` | `https://artcommonstv.rabblelabs.com/privacy-policy` |
| **Support Email** | `commons@commonsframe.org` | `commons@commonsframe.org` |

> **Engineering Evidence Reference:** Pair this listing copy with the working UX scenario, device QA logs, and self-checklist in [`docs/lg-store/`](../lg-store/).

---

## 2. OLED, Gallery Mode & webOS Compliance Notes for LG QA

1. **Official LG Gallery Screensaver Policy:** Both manifests declare `screenSaverProperties.preferredType: 3` and `useGalleryMode: true`. On supported OLED TVs, webOS gradually dims the screen and activates the system screensaver after 30 minutes without video playback. The app includes **no keep-awake switch**, **no hidden video loop**, and **no display-service bypass**.
2. **OLED-Considerate Defaults:** Launches in **Dark Gallery Mat** (low-luminance framing) with 90-second gentle crossfade rotation. Optional Landscape Location Pill and Ambient Clock periodically shift corners with pixel micro-offsets. Evening Dimming (`Auto at Dusk`, `70%`, `45%`) lets viewers further soften evening luminance.
3. **Back Button & Magic Remote Ergonomics:**
   - Pressing **Back** while the Museum Placard, Bottom Shelf, or Phone Remote panel is open closes the overlay first and restores focus.
   - At root on Classic webOS, **Back** calls `webOS.platformBack()` once so webOS presents the native exit/Home UX (no duplicate confirmation dialog).
   - Magic Remote pointer movement reveals minimal corner controls and auto-hides after 4 seconds; clicking outside an overlay dismisses it cleanly.
4. **Offline & Cold-Boot Resilience:** Boots immediately from a bundled 200+ artwork public-domain starter catalog so artwork appears immediately even before network refresh completes.
5. **Audio Respect:** Optional ambient soundscapes (*Museum Hush*, *Gentle Rain*) default to **Off** and never initialize audio unless explicitly selected by the user.

---

## 3. Localized Store Listings (8 Languages)

### English (`en`)
- **Title:** Art Commons TV
- **Short Description:** Free public-domain museum art for your TV. No ads, no accounts, no subscriptions.
- **Full Description:**
  Turn your LG TV into a calm, living museum wall with Art Commons TV — a completely free, ad-free, open-source gallery of verified public-domain and open-access masterpieces from museums and archives around the world.

  Launch directly into full-screen art with no sign-in, no paywall, and no tracking. Explore thousands of paintings, woodblock prints, botanical plates, historic architecture, and national park photographs from institutions including The Metropolitan Museum of Art, Rijksmuseum, National Gallery of Art, Art Institute of Chicago, Cleveland Museum of Art, National Museum of Korea, Tokyo & Kyoto National Museums, Victoria and Albert Museum, and more.

  **Designed for Living Rooms & OLED TVs**
  • **12 Curated Exhibitions & 6 Color Palettes:** Match your room's mood with themed exhibitions (*Edo Rain & Mist*, *Quiet Dutch Interiors*, *National Parks at Golden Hour*, *Great Seascapes*) or filter by color palette (*Warm Earth*, *Deep Blues*, *Monochrome & Ink*).
  • **Museum Framing & Portrait Diptychs:** Choose Dark Gallery Mat (OLED-friendly default), Warm Linen, Museum White, Charcoal Matte, or Fill Screen — and automatically pair vertical works into balanced side-by-side diptychs.
  • **Evening Comfort:** Optional auto-dusk evening dimming, subtle burn-in-safe corner clock, and opt-in gentle ambient soundscapes.
  • **Museum Placard & QR Provenance:** Press OK on any artwork to view artist, date, medium, collection, license badge, and a scannable QR code to the official museum record.
  • **Accountless Phone Remote:** Scan a temporary 4-character pairing code from your phone browser to search the collection and send or pin artworks to your TV — no mobile app or account needed.
  • **Private by Design:** Your favorites and on-device taste profile stay strictly on your TV.
- **Keywords:** art gallery, museum, public domain, paintings, wall art, ambient, fine art, nature, free, no ads

### Korean (`ko`)
- **Title:** 아트 커먼즈 TV
- **Short Description:** 광고·계정·구독 없는 무료 퍼블릭 도메인 TV 미술관.
- **Full Description:**
  아트 커먼즈 TV와 함께 LG TV를 고요하고 품격 있는 거실 미술관으로 바꿔보세요. 전 세계 공공 미술관과 문화 아카이브의 검증된 퍼블릭 도메인 및 오픈 액세스 명작을 무료·무광고로 감상할 수 있는 오픈소스 갤러리입니다.

  로그인, 유료 구독, 광고 없이 실행 즉시 전체 화면 명화로 시작합니다. 국립중앙박물관, 메트로폴리탄 미술관, 암스테르담 국립미술관, 시카고 미술관, 미국 국립미술관, 도쿄·교토 국립박물관, 빅토리아 앨버트 박물관, 미국 국립공원관리청 등 세계 유수 기관의 회화, 우키요에, 수묵화, 식물도감, 대자연 사진을 만나보세요.

  **거실과 OLED TV를 위한 세심한 설계**
  • **12개 큐레이션 특별전 & 6가지 색상 팔레트:** *에도의 비와 안개*, *고요한 네덜란드 실내화*, *황금빛 국립공원* 등 테마 전시와 *따뜻한 대지*, *깊은 푸른빛*, *모노크롬과 수묵* 팔레트로 공간 분위기에 꼭 맞는 작품을 고르세요.
  • **뮤지엄 액자 매트 & 세로 2분할 전시:** OLED에 편안한 다크 갤러리 매트(기본값), 웜 리넨, 뮤지엄 화이트, 차콜 매트, 화면 가득 채우기를 지원하며 세로 작품을 조화로운 2폭 디프티크로 자동 배치합니다.
  • **저녁 시간의 편안함:** 해 질 녘 자동 밝기 조절, 번인 방지 미세 이동 미니멀 시계, 선택형 고요한 미술관·빗소리 환경음을 제공합니다.
  • **작품 설명 카드 & QR 출처 확인:** 확인(OK) 버튼을 누르면 작가, 연도, 기법, 소장처, 라이선스 배지, 그리고 박물관 원문으로 연결되는 QR 코드를 바로 확인할 수 있습니다.
  • **계정 없는 스마트폰 리모컨:** 별도 앱이나 로그인 없이 4자리 임시 코드로 휴대폰에서 작품을 검색해 TV에 띄우거나 고정할 수 있습니다.
  • **완벽한 개인정보 보호:** 즐겨찾기와 취향 학습 데이터는 오직 이 TV 내부에만 저장됩니다.
- **Keywords:** 미술관, 명화, 갤러리, 액자, 퍼블릭 도메인, 무료, 무광고, 인테리어, 풍경화, 예술

### Spanish (`es`)
- **Title:** Art Commons TV
- **Short Description:** Arte de museos en dominio público gratis para tu TV. Sin anuncios ni cuentas.
- **Full Description:**
  Convierte tu televisor LG en una galería serena con Art Commons TV: una colección gratuita, sin anuncios y de código abierto con obras maestras verificadas de dominio público y acceso abierto de museos y archivos de todo el mundo.

  Se abre directamente en pantalla completa sin registro, sin suscripciones y sin rastreo. Explora miles de pinturas, grabados japoneses, láminas botánicas, arquitectura histórica y fotografías de parques nacionales del Museo Metropolitano de Arte, el Rijksmuseum, la Galería Nacional de Arte, el Instituto de Arte de Chicago, el Museo Victoria y Alberto, el Museo Nacional de Corea y muchas más instituciones.

  **Pensado para el salón y pantallas OLED**
  • **12 exposiciones curadas y 6 paletas de color:** Elige colecciones temáticas (*Lluvia y niebla de Edo*, *Interiores neerlandeses serenos*, *Grandes marinas*) o filtra por paleta cromática (*Tierras cálidas*, *Azules profundos*, *Monocromo y tinta*) para armonizar con tu espacio.
  • **Paspartús de museo y dípticos verticales:** Selecciona Paspartú galería oscuro (predeterminado para OLED), Lino cálido, Blanco museo, Mate carbón o Llenar pantalla, con emparejamiento automático de obras verticales en díptico.
  • **Confort nocturno:** Atenuación automática al anochecer, reloj minimalista con desplazamiento discreto y sonido ambiental opcional.
  • **Ficha de obra con QR:** Pulsa OK para ver artista, fecha, técnica, colección, licencia y un código QR al registro oficial del museo.
  • **Control móvil sin cuenta:** Usa un código temporal de 4 caracteres desde el navegador de tu teléfono para buscar y enviar o fijar obras en tu TV.
  • **Privacidad total:** Tus favoritos y preferencias permanecen exclusivamente en tu televisor.
- **Keywords:** arte, museo, galería, pinturas, dominio público, cuadro, gratis, sin anuncios, decoración, cultura

### French (`fr`)
- **Title:** Art Commons TV
- **Short Description:** L'art des musées du domaine public gratuit sur votre TV. Sans pub ni compte.
- **Full Description:**
  Transformez votre téléviseur LG en un mur de musée apaisant avec Art Commons TV — une galerie entièrement gratuite, sans publicité et open source réunissant des chefs-d'œuvre vérifiés du domaine public et en libre accès issus de musées et d'archives du monde entier.

  L'application s'ouvre immédiatement sur l'art en plein écran, sans création de compte, sans abonnement et sans suivi. Parcourez des milliers de tableaux, estampes japonaises, planches botaniques, architectures historiques et paysages de parcs nationaux provenant du Metropolitan Museum of Art, du Rijksmuseum, de la National Gallery of Art, de l'Art Institute of Chicago, du Victoria and Albert Museum, du Musée national de Corée et bien d'autres institutions.

  **Conçu pour le salon et les écrans OLED**
  • **12 expositions thématiques et 6 palettes chromatiques :** Explorez des parcours curatés (*Pluie et brume d'Edo*, *Intérieurs hollandais paisibles*, *Grandes marines*) ou accordez les œuvres aux teintes de votre pièce (*Terres chaudes*, *Bleus profonds*, *Monochrome et encre*).
  • **Passe-partout de musée et diptyques portrait :** Choisissez Galerie sombre (par défaut pour OLED), Lin chaud, Blanc musée, Mat anthracite ou Plein écran, avec association automatique en diptyque des œuvres verticales.
  • **Confort en soirée :** Atténuation automatique au crépuscule, horloge discrète à léger décalage anti-marquage et ambiances sonores optionnelles.
  • **Cartel d'œuvre et QR source :** Appuyez sur OK pour consulter l'artiste, la date, la technique, la collection, la licence et le QR code vers la fiche officielle du musée.
  • **Télécommande mobile sans compte :** Saisissez un code éphémère à 4 caractères dans le navigateur de votre téléphone pour rechercher et afficher ou épingler une œuvre sur votre TV.
  • **Respect absolu de la vie privée :** Vos favoris et affinités restent strictement sur votre téléviseur.
- **Keywords:** art, musée, galerie, peinture, domaine public, cadre, gratuit, sans pub, culture, ambiance

### German (`de`)
- **Title:** Art Commons TV
- **Short Description:** Kostenlose gemeinfreie Museumskunst fürs Wohnzimmer. Ohne Werbung und Konto.
- **Full Description:**
  Verwandeln Sie Ihren LG Fernseher in eine ruhige Museumswand mit Art Commons TV — einer vollständig kostenlosen, werbefreien Open-Source-Galerie mit geprüften gemeinfreien und Open-Access-Meisterwerken aus Museen und Archiven weltweit.

  Starten Sie direkt im Vollbild ohne Anmeldung, ohne Abo und ohne Tracking. Entdecken Sie tausende Gemälde, japanische Holzschnitte, botanische Tafeln, historische Architektur und Nationalpark-Fotografien aus dem Metropolitan Museum of Art, dem Rijksmuseum, der National Gallery of Art, dem Art Institute of Chicago, dem Victoria and Albert Museum, dem Nationalmuseum von Korea und weiteren Sammlungen.

  **Entwickelt für Wohnzimmer und OLED-Fernseher**
  • **12 kuratierte Ausstellungen & 6 Farbpaletten:** Genießen Sie thematische Ausstellungen (*Regen & Nebel von Edo*, *Stille niederländische Interieurs*, *Große Seestücke*) oder stimmen Sie Farben (*Warme Erdtöne*, *Tiefes Blau*, *Monochrom & Tusche*) auf Ihren Raum ab.
  • **Museums-Passepartouts & Hochformat-Diptychen:** Wählen Sie Dunkles Galerie-Passepartout (OLED-schonender Standard), Warmes Leinen, Museumsweiß, Anthrazit matt oder Vollbild — inklusive automatischer Paarung von Hochformatwerken.
  • **Angenehm am Abend:** Optionale Dimmung ab Dämmerung, dezente Eck-Uhr mit sanfter Positionsverschiebung und optionaler Raumklang.
  • **Werkangaben & QR-Nachweis:** Drücken Sie OK für Künstler, Datierung, Technik, Sammlung, Lizenz und QR-Code zur offiziellen Museumsseite.
  • **Smartphone-Steuerung ohne Konto:** Scannen Sie einen temporären 4-stelligen Code im Smartphone-Browser, um Werke zu suchen und an den Fernseher zu senden oder anzuheften.
  • **Datenschutz ab Werk:** Favoriten und Geschmacksprofil bleiben ausschließlich lokal auf Ihrem Fernseher.
- **Keywords:** Kunst, Museum, Galerie, Gemälde, gemeinfrei, kostenlos, werbefrei, Wohnzimmer, Bilderrahmen, Kultur

### Japanese (`ja`)
- **Title:** アート・コモンズ TV
- **Short Description:** 広告・アカウント・課金なし。世界の美術館の名画を無料で楽しめるTVギャラリー。
- **Full Description:**
  アート・コモンズ TV は、世界中の美術館や文化アーカイブが公開するパブリックドメインおよびオープンアクセスの名作を、無料・広告なしで楽しめるオープンソースのギャラリーアプリです。

  ログイン、月額課金、トラッキングは一切不要。起動するとすぐに全画面で美しい作品が広がります。メトロポリタン美術館、アムステルダム国立美術館、シカゴ美術館、ワシントン・ナショナル・ギャラリー、東京・京都国立博物館、韓国国立中央博物館、ヴィクトリア&アルバート博物館、米国国立公園局などから厳選された絵画、浮世絵、水墨画、ボタニカル図譜、大自然の写真を収蔵しています。

  **リビングとOLEDテレビに寄り添う設計**
  • **12の企画展と6つのカラーパレット：** *江戸の雨と霧*、*静謐なオランダの室内画*、*黄金色の国立公園* などのテーマ展や、お部屋の雰囲気に合わせた色彩フィルター（*温かな大地*、*深い青*、*モノクロと水墨* など）で作品を選べます。
  • **美術館仕様のマットと2面展示：** OLEDに配慮したダークギャラリーマット（初期設定）、ウォームリネン、ミュージアムホワイト、チャコールマット、全画面表示から選択可能。縦長作品は美しい2面ディプティクとして自動ペアリングできます。
  • **夜間のくつろぎ：** 夕暮れからの自動減光、焼き付き配慮のミニマル時計、任意でオンにできる静かな環境音を搭載。
  • **作品解説とQRコード：** 決定キーを押すと作家・制作年・技法・所蔵館・ライセンス表示と、公式所蔵ページへアクセスできるQRコードを表示します。
  • **アカウント不要のスマホリモコン：** 4文字の一時コードでスマホのブラウザから作品を検索し、テレビに表示・固定できます。
  • **プライバシー重視：** お気に入りや好みの学習データはすべてテレビ本体のみに保存されます。
- **Keywords:** 美術館, 名画, ギャラリー, 絵画, 浮世絵, パブリックドメイン, 無料, 広告なし, インテリア, アート

### Portuguese (`pt`)
- **Title:** Art Commons TV
- **Short Description:** Arte de museus em domínio público grátis para sua TV. Sem anúncios ou contas.
- **Full Description:**
  Transforme sua TV LG em uma galeria serena com o Art Commons TV — uma galeria totalmente gratuita, sem anúncios e de código aberto com obras-primas verificadas em domínio público e acesso aberto de museus e arquivos do mundo inteiro.

  Abre diretamente em tela cheia, sem cadastro, sem assinatura e sem rastreamento. Explore milhares de pinturas, xilogravuras japonesas, pranchas botânicas, arquitetura histórica e fotografias de parques nacionais do Museu Metropolitano de Arte, Rijksmuseum, Galeria Nacional de Arte, Instituto de Arte de Chicago, Museu Victoria e Albert, Pinacoteca de São Paulo e outras instituições.

  **Projetado para salas de estar e TVs OLED**
  • **12 exposições curadas e 6 paletas de cores:** Descubra mostras temáticas (*Chuva e névoa de Edo*, *Interiores holandeses serenos*, *Grandes marinhas*) ou combine obras com a paleta do ambiente (*Terras quentes*, *Azuis profundos*, *Monocromático e nanquim*).
  • **Passe-partout de museu e dípticos verticais:** Escolha Galeria escuro (padrão ideal para OLED), Linho quente, Branco museu, Fosco carvão ou Preencher tela, com pareamento automático de obras verticais lado a lado.
  • **Conforto noturno:** Escurecimento automático ao anoitecer, relógio minimalista com microdeslocamento e sons ambientes opcionais.
  • **Ficha da obra e QR oficial:** Pressione OK para ver artista, data, técnica, coleção, licença e um código QR para o registro oficial do museu.
  • **Controle pelo celular sem conta:** Use um código temporário de 4 caracteres no navegador do celular para pesquisar e enviar ou fixar obras na TV.
  • **Privacidade por padrão:** Seus favoritos e preferências ficam salvos exclusivamente na sua TV.
- **Keywords:** arte, museu, galeria, pinturas, domínio público, quadro, grátis, sem anúncios, decoração, cultura

### Simplified Chinese (`zh`)
- **Title:** 艺术公地 TV
- **Short Description:** 免费公共领域博物馆艺术画廊，无广告、免账号、零订阅。
- **Full Description:**
  使用艺术公地 TV，将你的 LG 电视化作静谧的客厅美术馆。这是一款完全免费、无广告的开源画廊应用，汇聚全球公共博物馆与文化档案馆的权威开放获取与公共领域名作。

  无需登录、无需付费、无追踪，打开即全屏呈现传世艺术。浏览来自大都会艺术博物馆、阿姆斯特丹国立博物馆、芝加哥艺术博物馆、美国国家美术馆、台北故宫博物院、故宫博物院、东京与京都国立博物馆、韩国国立中央博物馆及维多利亚与阿尔伯特博物馆的数千幅油画、浮世绘、东亚水墨、博物植物图谱与国家公园风光摄影。

  **专为客厅与 OLED 电视匠心打造**
  • **12 场策展特展与 6 大色彩调色板：** 随心漫步*江户烟雨*、*静谧荷兰室内画*、*黄金时刻国家公园*等策展专题，或按*暖土与赭石*、*深蓝与夜曲*、*黑白与水墨*等色系搭配家居氛围。
  • **博物馆卡纸装裱与竖幅双联展陈：** 提供深色画廊卡纸（OLED 友好默认项）、暖色亚麻、博物馆纯白、炭黑哑光及铺满屏幕风格，并可将竖幅作品自动配对为均衡双联画。
  • **夜间柔和体验：** 支持黄昏自动调暗、防烧屏微移极简时钟及可选静谧环境音。
  • **作品铭牌与官方二维码：** 按确认键即可查看艺术家、年代、媒材、馆藏机构、许可标识，并扫码直达博物馆官方藏品页。
  • **免账号手机遥控：** 手机浏览器输入 4 位临时配对码，即可搜索并将心仪作品推送或定格在电视屏幕上。
  • **本地隐私优先：** 你的收藏与品味偏好仅保存在这台电视本地。
- **Keywords:** 艺术, 博物馆, 画廊, 名画, 公共领域, 免费, 无广告, 客厅画框, 壁纸, 文化
