# Samsung Seller Office (Tizen TV) — Submission Pack

## 1. Release Target & Technical Summary

| Field | Value |
| :--- | :--- |
| **Application ID** | `ArtCommTV1.ArtCommonsTV` |
| **Package ID** | `ArtCommTV1` |
| **Target Profile** | `tv-samsung`, Tizen 6.0+ (`required_version="6.0"`) |
| **Package Format** | Signed Tizen Web Widget (`.wgt`) built from shared ES2019 viewer (`node platforms/build-web.mjs tizen`) |
| **Declared Privileges** | `http://tizen.org/privilege/internet`, `http://tizen.org/privilege/tv.inputdevice` |
| **Allowed Network Origin** | `https://media.artcommonstv.rabblelabs.com` |
| **Languages** | **75 UI languages** (5 RTL scripts) with native `tizen.systeminfo.getPropertyValue('LOCALE', ...)` auto-detection |
| **Catalog Scope** | **25 world museums & archives** · 200+ offline starter works · 12 Curated Exhibitions · 6 Color Palettes |
| **Category** | Lifestyle / Information / Art & Culture |
| **Monetization** | Free · No Samsung Checkout · No Ads · No Account |
| **Publisher** | Rabble Labs Limited |
| **Privacy Policy** | `https://artcommonstv.rabblelabs.com/privacy-policy` |
| **Support Email** | `commons@commonsframe.org` |

---

## 2. Samsung Seller Office Membership, Certificate Signing & Global Distribution

Key real-world requirements verified during Divine TV's Samsung Tizen release preparation:
1. **Partner Seller Agreement for Non-U.S. Global Markets:** A standard Samsung Seller Office member account can publish to the U.S. storefront, whereas **global distribution outside the U.S. requires executing Samsung's Partner Seller Agreement** (Partner-level membership) in Samsung Seller Office. Apply for Partner Seller status early under **Rabble Labs Limited**. [Becoming a Samsung Seller Office Member](https://developer.samsung.com/tv-seller-office/guides/membership/becoming-seller-office-member.html)
2. **Tizen Author & Distributor Certificate Signing:** The Team Test Kit's `art-commons-tv-tizen.unsigned.wgt` is an **unsigned web widget source archive**, not an installable TV package. Before installing on a physical Samsung TV (in TV Developer Mode) or uploading to Samsung Seller Office, import `build/tv/tizen` into Tizen Studio, configure a **Samsung TV Author + Distributor Certificate Profile** (matching the target TV DUID for test installs, or public distribution profile for Seller Office), and sign/package via:
   ```sh
   tizen package -t wgt -s YOUR_PROFILE -- build/tv/tizen
   ```
   [Samsung Smart TV Quick-Start Guide](https://developer.samsung.com/smarttv/develop/getting-started/quick-start-guide.html)
3. **Native Tizen System Locale Auto-Detection (`tizen.systeminfo`):** On startup, `app-webos-classic/js/app.js` queries `window.tizen.systeminfo.getPropertyValue('LOCALE', ...)` (falling back to `navigator.languages`) and maps the TV's system locale automatically to any of our **75 supported languages** (including 5 RTL scripts: Arabic, Hebrew, Persian, Urdu, Pashto), with manual override in Frame Settings.

---

## 3. Samsung Seller Office Review & Compliance Notes

1. **Positioning & Brand Safety:** Present Art Commons TV strictly as an open-access cultural commons and public-domain museum archive viewer. **Never reference OEM-owned art subscription services or specific TV model lines in store copy or screenshots.**
2. **Return & Exit Key Policy (Mandatory Samsung QA):**
   - When any overlay (Museum Placard, Bottom Shelf, Phone Remote panel) is open, pressing **Return** (key code `10009`) closes that overlay and restores focus to the gallery.
   - When at the gallery root, pressing **Return** opens the app's clean exit confirmation dialog (*Exit Art Commons TV?* / *Keep Viewing* focused by default). Confirming calls `tizen.application.getCurrentApplication().exit()`.
   - Pressing **Exit** exits directly per Tizen TV guidelines.
   - Registers the `Info` hardware key via `tizen.tvinputdevice.registerKey('Info')` so pressing **Info** opens the Museum Placard cleanly.
3. **Minimal Privileges & Power Compliance:**
   - Only `internet` and `tv.inputdevice` are declared in `config.xml`.
   - `background-support="disable"` — the app never runs hidden background processes or intercepts TV power/ambient states.
   - Respects Samsung TV's native auto-dimming, screen saver, and eco-sensor behavior without keep-awake workarounds.
4. **Offline Startup & Network Recovery:**
   - Bundles a 200+ artwork public-domain starter catalog so first-launch artwork displays immediately even if network refresh times out.
   - Network failures degrade gracefully with an actionable Retry option and never freeze the UI or trap focus.
5. **Reviewer Test Walkthrough:**
   - Launch → confirm immediate full-screen artwork with zero login prompt and auto-detected TV language.
   - Press **Left / Right** → smooth previous/next artwork crossfade (including automatic **Auto-Diptych** pairing for vertical works).
   - Press **Up** → saves/removes Favorites with confirmation toast (persists across relaunch).
   - Press **Play/Pause** → pins/unpins the current artwork (persists across relaunch).
   - Press **Enter / OK** (or **Info**) → opens Museum Placard with full attribution, license badge, and QR code.
   - Press **Down** → opens Bottom Shelf (Feeds, 12 Curated Exhibitions, 6 Color Palettes, Categories, 25 Museums & Archives, Accountless Phone Remote, Frame Settings, 75 Languages).
   - Press **Return** from overlay → closes overlay; press **Return** from gallery → opens exit confirmation; confirm Exit → returns cleanly to Samsung Smart Hub.

---

## 4. Localized Store Listings (8 Core Storefront Languages; 75 Languages Inside App)

### English (`en`)
- **Title:** Art Commons TV
- **Short Description:** Free art from 25 world museums in 75 languages. No ads, no accounts, no subscriptions.
- **Full Description:**
  Bring the world's public museums into your living room with Art Commons TV — a free, ad-free, open-source cultural gallery featuring verified public-domain and open-access paintings, prints, and photography from 25 world museums and cultural archives.

  Open the app and start enjoying full-screen art immediately — with no sign-in, no subscription, and no tracking. Discover curated works from The Metropolitan Museum of Art, Rijksmuseum, National Gallery of Art, Art Institute of Chicago, Cleveland Museum of Art, Smithsonian Open Access, Harvard Art Museums, Victoria and Albert Museum, SMK — National Gallery of Denmark, Europeana, National Museum of Korea, Tokyo & Kyoto National Museums, Te Papa Tongarewa, the U.S. National Park Service, and more.

  **Highlights**
  • **12 Curated Exhibitions & 6 Color Palettes:** Explore themed shows (*Edo Rain & Mist*, *Quiet Dutch Interiors*, *National Parks at Golden Hour*, *Great Seascapes*) or choose a color palette (*Warm Earth*, *Deep Blues*, *Monochrome & Ink*) that complements your space.
  • **Museum Framing & Auto-Diptychs:** Switch between Dark Gallery Mat, Warm Linen, Museum White, Charcoal Matte, and Fill Screen. Vertical artworks pair automatically into side-by-side diptychs.
  • **Pin/Hold & Evening Comfort:** Press Play/Pause to hold any artwork on your wall, enable auto-dusk evening dimming, add a subtle corner clock, or opt into gentle ambient soundscapes (off by default).
  • **Verified Museum Placards & QR Codes:** Press OK on any artwork for artist, year, medium, institution, license badge, and a scannable QR code linking to the official museum collection record.
  • **Accountless Phone Remote:** Enter a temporary 4-character pairing code in your phone browser (`artcommonstv.rabblelabs.com/remote`) to search the catalog and display or pin works on your TV.
  • **75 Languages & 100% Local Privacy:** Automatically matches your TV's system language across 75 languages (including RTL scripts). Favorites and preferences stay strictly on your TV.
- **Keywords:** public domain art, museum gallery, fine art, paintings, photography, free, no ads, culture, ambient

### Korean (`ko`)
- **Title:** 아트 커먼즈 TV
- **Short Description:** 세계 25개 공공 미술관의 무료 명화 갤러리 · 75개 언어 · 광고·계정·구독 없음.
- **Full Description:**
  아트 커먼즈 TV로 세계 25개 공공 미술관을 거실로 초대하세요. 검증된 퍼블릭 도메인 및 오픈 액세스 회화, 판화, 사진을 무료·무광고로 감상할 수 있는 오픈소스 문화 갤러리입니다.

  회원가입, 유료 구독, 광고 없이 실행 즉시 전체 화면 명화를 감상할 수 있습니다. 국립중앙박물관, 메트로폴리탄 미술관, 암스테르담 국립미술관, 시카고 미술관, 미국 국립미술관, 스미스소니언, 하버드 미술관, 도쿄·교토 국립박물관, 빅토리아 앨버트 박물관, 유로피아나, 미국 국립공원관리청 등 전 세계 문화 기관의 소장품을 한곳에서 만나보세요.

  **주요 기능**
  • **12개 큐레이션 특별전 & 6가지 색상 팔레트:** *에도의 비와 안개*, *고요한 네덜란드 실내화*, *황금빛 국립공원* 등 테마 전시와 공간에 어울리는 색채 팔레트를 선택하세요.
  • **뮤지엄 매트 & 세로 자동 디프티크:** 다크 갤러리, 웜 리넨, 뮤지엄 화이트, 차콜 매트, 화면 가득 채우기 스타일을 지원하며 세로 작품을 자동으로 2폭 디프티크로 배치합니다.
  • **작품 고정 & 저녁 시간의 편안한 감상:** Play/Pause로 작품을 화면에 고정하고, 해 질 녘 자동 밝기 조절, 미니멀 시계, 선택형 환경음(기본 꺼짐)을 제공합니다.
  • **작품 설명 카드 & QR 출처:** 확인(OK) 키로 작가, 연도, 기법, 소장처, 라이선스 및 공식 박물관 출처 QR 코드를 확인하세요.
  • **계정 없는 스마트폰 리모컨:** 휴대폰 브라우저에서 4자리 임시 코드로 작품을 검색하고 TV에 바로 띄우거나 고정할 수 있습니다.
  • **75개 언어 자동 인식 & 로컬 개인정보 보호:** TV 언어를 자동으로 감지해 75개 언어(RTL 포함)를 지원하며 모든 즐겨찾기와 설정은 이 TV 안에만 저장됩니다.
- **Keywords:** 미술관, 명화, 퍼블릭 도메인, 무료 갤러리, 예술, 풍경화, 무광고, 문화, 인테리어

### Spanish (`es`)
- **Title:** Art Commons TV
- **Short Description:** Arte gratis de 25 museos mundiales en 75 idiomas. Sin anuncios ni cuentas.
- **Full Description:**
  Lleva 25 grandes museos públicos del mundo a tu salón con Art Commons TV: una galería cultural gratuita, sin anuncios y de código abierto dedicada al arte y la fotografía de dominio público y acceso abierto.

  Inicia directamente en obras a pantalla completa, sin registro, sin cuotas y sin rastreo. Explora pinturas, grabados japoneses, láminas botánicas, arquitectura histórica y paisajes naturales del Museo Metropolitano de Arte, Rijksmuseum, Galería Nacional de Arte, Instituto de Arte de Chicago, Smithsonian, Harvard Art Museums, Museo Victoria y Alberto, Europeana, Museo Nacional de Corea y más archivos públicos.

  **Características principales**
  • **12 exposiciones curadas y 6 paletas de color:** Navega colecciones temáticas o filtra por armonía cromática (*Tierras cálidas*, *Azules profundos*, *Monocromo y tinta*).
  • **Paspartús de museo y dípticos verticales automáticos:** Elige entre Paspartú galería oscuro, Lino cálido, Blanco museo, Mate carbón o Llenar pantalla, con emparejamiento automático de obras verticales.
  • **Fijar obra y confort nocturno:** Pulsa Play/Pausa para mantener tu obra favorita, activa la atenuación automática al anochecer, reloj discreto y sonido ambiental opcional (desactivado por defecto).
  • **Ficha de museo con QR:** Pulsa OK para ver autor, fecha, técnica, colección, licencia y enlace QR al archivo oficial.
  • **Control móvil sin cuenta:** Usa un código temporal de 4 caracteres desde tu navegador móvil para buscar y enviar obras a tu TV.
  • **75 idiomas y privacidad local:** Detecta automáticamente el idioma de tu televisor entre 75 idiomas (incluidos RTL). Favoritos y ajustes se guardan únicamente en tu televisor.
- **Keywords:** arte, museos, dominio público, galería gratis, pinturas, cultura, sin anuncios, fotografía

### French (`fr`)
- **Title:** Art Commons TV
- **Short Description:** Art gratuit de 25 musées mondiaux en 75 langues. Sans pub ni compte.
- **Full Description:**
  Invitez 25 grands musées publics du monde dans votre salon avec Art Commons TV — une galerie culturelle gratuite, sans publicité et open source dédiée aux œuvres et photographies du domaine public et en libre accès.

  Lancez l'application directement en plein écran, sans compte, sans abonnement et sans suivi. Découvrez des tableaux, estampes japonaises, planches botaniques, architectures historiques et paysages naturels du Metropolitan Museum of Art, du Rijksmuseum, de la National Gallery of Art, de l'Art Institute of Chicago, du Smithsonian, des Harvard Art Museums, du Victoria and Albert Museum, d'Europeana et de nombreux autres musées.

  **Points forts**
  • **12 expositions thématiques et 6 palettes chromatiques :** Parcourez des expositions curatées ou choisissez une palette de couleurs adaptée à votre intérieur.
  • **Passe-partout de musée et diptyques portrait automatiques :** Galerie sombre, Lin chaud, Blanc musée, Mat anthracite ou Plein écran, avec présentation automatique en diptyque des formats verticaux.
  • **Épinglage et confort en soirée :** Maintenez une œuvre avec Lecture/Pause, activez l'atténuation automatique au crépuscule, horloge minimaliste et ambiances sonores optionnelles (désactivées par défaut).
  • **Cartels vérifiés et QR codes :** Appuyez sur OK pour consulter la fiche complète et scanner le lien vers la source muséale officielle.
  • **Télécommande mobile sans compte :** Associez votre téléphone par un code temporaire à 4 caractères pour chercher et envoyer des œuvres sur votre TV.
  • **75 langues et confidentialité locale :** Détecte automatiquement la langue système parmi 75 langues (dont RTL). Vos favoris et réglages restent uniquement sur votre téléviseur.
- **Keywords:** art, musée, domaine public, galerie gratuite, peinture, culture, sans pub, photographie

### German (`de`)
- **Title:** Art Commons TV
- **Short Description:** Kostenlose Kunst aus 25 Weltmuseen in 75 Sprachen. Ohne Werbung oder Abo.
- **Full Description:**
  Holen Sie 25 große öffentliche Museen der Welt in Ihr Wohnzimmer mit Art Commons TV — einer kostenlosen, werbefreien Open-Source-Kulturgalerie für geprüfte gemeinfreie und Open-Access-Kunst und Fotografie.

  Direkter Start im Vollbild ohne Registrierung, ohne Abonnement und ohne Tracking. Entdecken Sie Gemälde, japanische Holzschnitte, botanische Tafeln, historische Architektur und Naturfotografie aus dem Metropolitan Museum of Art, dem Rijksmuseum, der National Gallery of Art, dem Art Institute of Chicago, Smithsonian Open Access, Harvard Art Museums, Victoria and Albert Museum, Europeana und vielen weiteren Institutionen.

  **Highlights**
  • **12 kuratierte Ausstellungen & 6 Farbpaletten:** Thematische Ausstellungen und abgestimmte Farbwelten (*Warme Erdtöne*, *Tiefes Blau*, *Monochrom & Tusche*).
  • **Museums-Passepartouts & Auto-Diptychen:** Dunkles Galerie-Passepartout, Warmes Leinen, Museumsweiß, Anthrazit matt oder Vollbild sowie automatische Diptychon-Paarung.
  • **Anheften & Abend-Komfort:** Mit Play/Pause jedes Werk festhalten; automatische Dimmung ab Dämmerung, dezente Uhr und optionaler Raumklang (standardmäßig aus).
  • **Werkangaben mit QR-Code:** Mit OK erscheinen Künstler, Datierung, Technik, Sammlung, Lizenz und QR-Link zur offiziellen Museumsseite.
  • **Smartphone-Steuerung ohne Konto:** Mit einem 4-stelligen Einmalcode im Browser Werke suchen und an den Fernseher senden oder anheften.
  • **75 Sprachen & lokaler Datenschutz:** Automatische Erkennung Ihrer TV-Sprache aus 75 Sprachen (inklusive RTL). Favoriten und Einstellungen verbleiben ausschließlich auf Ihrem Fernseher.
- **Keywords:** Kunst, Museum, gemeinfrei, Galerie kostenlos, Gemälde, Kultur, werbefrei, Fotografie

### Japanese (`ja`)
- **Title:** アート・コモンズ TV
- **Short Description:** 世界25美術館の名作を無料で楽しむTVギャラリー・75言語対応。広告・課金なし。
- **Full Description:**
  アート・コモンズ TV は、世界25の公共美術館や文化アーカイブが公開するパブリックドメイン・オープンアクセスの絵画や写真を、無料・広告なしで鑑賞できるオープンソースの文化ギャラリーです。

  ログイン、サブスクリプション、トラッキングなしで起動と同時に全画面で名作を表示。メトロポリタン美術館、アムステルダム国立美術館、シカゴ美術館、ワシントン・ナショナル・ギャラリー、スミソニアン、ハーバード美術館、東京・京都国立博物館、韓国国立中央博物館、ヴィクトリア&アルバート博物館、ヨーロピアナなどの作品を堪能できます。

  **主な特徴**
  • **12の企画展と6つのカラーパレット：** テーマ別の企画展や、空間に調和する色彩パレットで作品を選べます。
  • **美術館マットと縦長自動2面展示：** ダークギャラリー、ウォームリネン、ミュージアムホワイト、チャコールマット、全画面表示に加え、縦長作品の自動2面ディプティク表示に対応。
  • **作品固定と夜間のやさしい鑑賞環境：** 再生/一時停止で作品を固定でき、夕暮れからの自動減光、ミニマル時計、任意で選べる環境音（初期設定オフ）を搭載。
  • **作品解説と公式QRコード：** 決定キーで作家、年代、技法、所蔵館、ライセンス、公式アーカイブへのQRコードを表示します。
  • **アカウント不要のスマホリモコン：** ブラウザから4文字の一時コードで作品を検索し、テレビに送信・固定できます。
  • **75言語自動認識＆ローカル完結のプライバシー：** テレビのシステム言語に自動対応（RTL含む75言語）。お気に入りと設定はこのテレビ本体のみに保存されます。
- **Keywords:** 美術館, 名画, パブリックドメイン, 無料ギャラリー, 絵画, 浮世絵, 広告なし, 文化

### Portuguese (`pt`)
- **Title:** Art Commons TV
- **Short Description:** Arte grátis de 25 museus mundiais em 75 idiomas. Sem anúncios ou contas.
- **Full Description:**
  Traga 25 grandes museus públicos do mundo para sua sala com o Art Commons TV — uma galeria cultural gratuita, sem anúncios e de código aberto com pinturas, gravuras e fotografias verificadas em domínio público e acesso aberto.

  Inicia direto em tela cheia sem login, sem assinatura e sem rastreamento. Explore acervos do Museu Metropolitano de Arte, Rijksmuseum, Galeria Nacional de Arte, Instituto de Arte de Chicago, Smithsonian Open Access, Harvard Art Museums, Museu Victoria e Albert, Europeana, Pinacoteca de São Paulo e outras instituições públicas.

  **Destaques**
  • **12 exposições curadas e 6 paletas de cores:** Descubra mostras temáticas ou escolha paletas cromáticas que combinam com seu ambiente.
  • **Passe-partout de museu e dípticos verticais automáticos:** Galeria escuro, Linho quente, Branco museu, Fosco carvão ou Preencher tela, com pareamento automático de obras verticais.
  • **Fixar obra e conforto noturno:** Use Play/Pause para fixar uma obra, escurecimento automático ao anoitecer, relógio minimalista e sons ambientes opcionais (desativados por padrão).
  • **Ficha da obra com QR:** Pressione OK para conferir artista, data, técnica, coleção, licença e QR code para a fonte oficial do museu.
  • **Controle pelo celular sem conta:** Digite um código temporário de 4 caracteres no navegador do celular para pesquisar e enviar obras à TV.
  • **75 idiomas e privacidade local:** Detecta automaticamente o idioma da TV entre 75 idiomas (incluindo RTL). Favoritos e ajustes permanecem apenas na sua TV.
- **Keywords:** arte, museu, domínio público, galeria grátis, pinturas, cultura, sem anúncios, fotografia

### Simplified Chinese (`zh`)
- **Title:** 艺术公地 TV
- **Short Description:** 全球 25 座博物馆免费艺术画廊 · 支持 75 种语言 · 无广告免账号零订阅。
- **Full Description:**
  用艺术公地 TV 将全球 25 座公共博物馆请进客厅——这是一款免费、无广告的开源文化画廊应用，严选全球博物馆与档案馆的公共领域及开放获取绘画、版画与摄影佳作。

  无需注册、无需订阅、无追踪，启动即进入纯净全屏艺术世界。精选大都会艺术博物馆、阿姆斯特丹国立博物馆、芝加哥艺术博物馆、美国国家美术馆、史密森尼学会、哈佛艺术博物馆、台北故宫博物院、故宫博物院、东京与京都国立博物馆、韩国国立中央博物馆、维多利亚与阿尔伯特博物馆与欧洲数字图书馆等馆藏。

  **核心亮点**
  • **12 场策展特展与 6 大色彩调色板：** 浏览精选主题特展，或按色彩调色板匹配室内风格。
  • **博物馆卡纸装裱与竖幅自动双联：** 支持深色画廊、暖色亚麻、博物馆纯白、炭黑哑光及铺满屏幕，竖幅画作可自动配对双联展示。
  • **定格画作与夜间舒缓模式：** 按播放/暂停键即可定格心仪作品，支持黄昏自动调暗、边角极简时钟及可选环境音（默认关闭）。
  • **权威铭牌与二维码出处：** 按确认键查看艺术家、年代、媒材、馆藏与许可标识，扫码直达博物馆官方记录。
  • **免账号手机遥控：** 手机浏览器输入 4 位临时配对码，随时搜索并将作品推送或定格在电视上。
  • **75 种语言自动适配与本地隐私保护：** 自动匹配电视系统语言并支持 75 种语言（含 RTL）。所有收藏与设置均仅保存在电视本地。
- **Keywords:** 艺术, 博物馆, 公共领域, 免费画廊, 名画, 文化, 无广告, 摄影
