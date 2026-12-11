# Roku Channel Store — Submission Pack

## 1. Release Target & Technical Summary

| Field | Value |
| :--- | :--- |
| **Runtime** | Native BrightScript / SceneGraph (`rsg_version=1.2`), `ui_resolutions=fhd` |
| **Target OS** | Roku OS 9.4+ (WebP `Poster` support) |
| **Dual Entry Points** | **Channel (`Main`)** + **Built-in Roku Screensaver (`RunScreenSaver`)** |
| **Languages** | **75 UI languages** via `roDeviceInfo.GetCurrentLocale()` + **75 packaged JSON locale packs** (`pkg:/assets/l10n/<locale>.json` + `locales-meta.json`) |
| **Catalog Scope** | **25 world museums & archives** · 203-work starter catalog + 20 bundled FHD offline JPEGs · 12 Curated Exhibitions · 6 Color Palettes |
| **Category** | Lifestyle / Screensavers & Art (Channel + Screensaver) |
| **Monetization** | Completely Free · **Zero Roku Pay / ICP** · **Zero Ads / Zero RAF / Zero `app-ads.txt`** |
| **Account Requirement** | None (Zero Sign-In / Zero Link Code Required to View) |
| **Persistence** | Local Roku Registry (`roRegistrySection`) — Favorites, Rotation Interval, Mat Style, Pin/Hold, Night Dim, Clock, Language |
| **Publisher** | Rabble Labs Limited |
| **Privacy Policy** | `https://artcommonstv.rabblelabs.com/privacy-policy` |
| **Support Email** | `commons@commonsframe.org` |

---

## 2. Roku Packaging, Signing & Certification Learnings (Divine TV Lesson)

Key real-world operational realities learned during Divine TV's Roku Channel Store submission:
1. **Physical Roku Device or Roku Cloud Emulator Required for `.pkg` Signing & Screenshots:**
   - `./scripts/build-roku-tv.sh` produces a verified sideload ZIP (`dist/tv/art-commons-tv-roku.zip`), but the Roku Streaming Store requires a cryptographically signed **`.pkg`** generated on a developer-mode Roku device (via the device's Packager utility with a persistent `genkey` signing key) or via **Roku Cloud Emulator (RCE)**.
   - If no physical Roku hardware is on hand, request **Roku Cloud Emulator** access and remote package-signing guidance directly from **Roku Partner Success** once the publisher account email is verified. Capture all official Channel Store screenshots from the real device / RCE session during device QA.
   - Official guides: [Roku Developer Setup](https://developer.roku.com/dev/docs/developer-setup) · [Roku Packaging Channels](https://developer.roku.com/dev/docs/packaging-channels) · [Roku Cloud Emulator](https://developer.roku.com/dev/docs/rce)
2. **Zero RAF, Zero `app-ads.txt`, Zero Roku Pay Needed:**
   - Unlike ad-supported or subscription Roku channels that must pass Roku Advertising Framework (RAF) certification, host a verified `app-ads.txt` URL, and integrate Roku Pay billing, **Art Commons TV is 100% free, ad-free, and non-transactional**. Declare *No Ads*, *No In-Channel Purchases*, and *No Subscription* in the Roku Developer Dashboard to bypass RAF / `app-ads.txt` / Roku Pay certification gates completely.

---

## 3. Roku Certification & Review Notes

1. **Both a Channel and a Native Screensaver (`RunScreenSaver`):**
   - `source/main.brs` exports both `Main()` and `RunScreenSaver(params)`. Installing Art Commons TV makes it available on the Roku Home screen AND under **Settings → Theme → Screensavers**.
   - Both entry points share the same local Roku Registry preferences (Pinned artwork, Mat Style, Night Dimming, Minimal Clock, Language, Favorites) and 20 bundled FHD offline JPEGs, so the screensaver starts cleanly even with zero internet connectivity.
2. **75 Packaged Languages & Native Locale Detection:**
   - On launch, `source/main.brs` calls `roDeviceInfo.GetCurrentLocale()`, resolves regional aliases via `pkg:/assets/locales-meta.json`, and loads the matching pack from the **75 packaged JSON locale files** under `pkg:/assets/l10n/`. Users can also switch languages manually in the gallery menu.
3. **Fast Launch & Performance Certification:**
   - Launches straight into full-screen artwork in under 2 seconds from bundled local assets while refreshing the live 25-museum catalog asynchronously in a background `Task` node.
   - Bounded memory pool and clean poster cleanup protect lower-RAM Roku sticks and Express models.
4. **Standard Roku Remote Mapping:**
   - `Left` / `Rewind`: Previous artwork
   - `Right` / `Fast Forward`: Next artwork
   - `OK`: Toggle Museum Placard (title, artist, year, medium, collection, depicted location, license, museum record URL, plus Favorite & Pin/Hold actions)
   - `Up`: Save / Remove Favorite (saved to Roku Registry)
   - `Down`: Open Gallery Menu (For You, 12 Curated Exhibitions, 6 Color Palettes, Favorites, Categories, Pin/Hold, Mat Style, Night Dim, Minimal Clock, Rotation Interval, and 75-Language Selector)
   - `Play/Pause`: Pin / Hold current artwork (persists across launches) or resume rotation
   - `Back`: Steps back one menu level, closes placard/overlay, or exits cleanly to Roku Home from the gallery root (exits screensaver immediately without exit dialog)
5. **Zero Billing, Zero Ads, Zero Audio Hijack:**
   - No Roku Pay, no subscriptions, no RAF ad integrations, and zero audio playback so music channels continue undisturbed.
   - Safe for general audiences; no personal data collected or transmitted.

---

## 4. Localized Store Listings (8 Core Storefront Languages; 75 Languages Inside App)

*(Roku Channel Store actively supports localized storefronts in English, Spanish, French, German, and Portuguese; Korean, Japanese, and Simplified Chinese are included for parity and future storefront expansion.)*

### English (`en-US` / `en-GB` / `en-CA`)
- **Channel Title:** Art Commons TV
- **Short Description:** Free museum art from 25 world institutions & built-in Roku screensaver in 75 languages. No ads, no account.
- **Full Description:**
  Transform your Roku TV or streaming player into a quiet, living museum wall — and use it as your built-in Roku Screensaver — with Art Commons TV. Completely free, ad-free, and open source, Art Commons TV brings verified public-domain and open-access masterpieces from 25 world museums and cultural archives straight to your screen.

  Launch immediately into full-screen art with zero accounts, zero subscriptions, and zero ads. Explore paintings, Japanese woodblock prints, botanical illustrations, historic architecture, and national park photography from The Metropolitan Museum of Art, Rijksmuseum, National Gallery of Art, Art Institute of Chicago, Cleveland Museum of Art, Smithsonian Open Access, Harvard Art Museums, Victoria and Albert Museum, SMK — National Gallery of Denmark, Europeana, National Museum of Korea, Tokyo & Kyoto National Museums, Te Papa Tongarewa, and more.

  **Channel + Built-In Roku Screensaver**
  • **Includes a Native Roku Screensaver:** Select Art Commons TV in *Settings → Theme → Screensavers* to turn idle screens into a rotating fine-art gallery — even offline.
  • **12 Curated Exhibitions & 6 Color Palettes:** Browse themed exhibitions or filter artworks by color palette to match your living room.
  • **Museum Framing & Pin/Hold:** Choose Dark Gallery, Warm Linen, Museum White, or Charcoal Matte, and press Play/Pause anytime to pin a favorite artwork to your wall.
  • **Evening Comfort:** Optional evening dimming and subtle burn-in-safe corner clock for relaxed nighttime viewing.
  • **Verified Museum Placards:** Press OK on any work to read artist, date, medium, collection, license, and official museum source credit.
  • **75 Languages, Private & Offline-Ready:** Automatically matches your Roku's language across 75 languages. Favorites and preferences stay locally on your Roku device, with bundled offline artworks so your gallery never goes blank.
- **Keywords:** art, museum, screensaver, paintings, gallery, public domain, free, no ads, fine art, nature

### Spanish (`es-MX` / `es-ES`)
- **Channel Title:** Art Commons TV
- **Short Description:** Arte de 25 museos mundiales y salvapantallas Roku gratis en 75 idiomas. Sin anuncios ni cuentas.
- **Full Description:**
  Convierte tu Roku TV o reproductor en una galería de museo — y úsala como salvapantallas integrado de Roku — con Art Commons TV. Totalmente gratuita, sin anuncios y de código abierto, presenta obras maestras verificadas de dominio público y acceso abierto de 25 museos y archivos de todo el mundo.

  Inicia directamente en arte a pantalla completa sin registro, sin suscripciones y sin anuncios. Descubre pinturas, grabados japoneses, láminas botánicas y paisajes del Museo Metropolitano de Arte, Rijksmuseum, Galería Nacional de Arte, Instituto de Arte de Chicago, Smithsonian, Harvard Art Museums, Museo Victoria y Alberto, Europeana y más instituciones.

  **Canal + Salvapantallas integrado para Roku**
  • **Salvapantallas nativo de Roku:** Selecciónalo en *Configuración → Tema → Protectores de pantalla* para disfrutar arte incluso sin conexión.
  • **12 exposiciones curadas y 6 paletas de color:** Explora muestras temáticas o elige colores que armonicen con tu habitación.
  • **Paspartús de museo y fijar obra:** Alterna entre Paspartú galería oscuro, Lino cálido, Blanco museo y Mate carbón, y pulsa Reproducir/Pausa para fijar tu obra favorita.
  • **Confort nocturno:** Atenuación nocturna opcional y reloj minimalista en la esquina.
  • **Fichas de museo verificadas:** Pulsa OK para ver artista, fecha, técnica, colección, licencia y fuente oficial.
  • **75 idiomas, privado y listo sin conexión:** Se adapta automáticamente al idioma de tu Roku. Tus favoritos y ajustes se guardan localmente en tu dispositivo.
- **Keywords:** arte, museo, salvapantallas, pinturas, galería, dominio público, gratis, sin anuncios, cultura

### French (`fr-CA` / `fr-FR`)
- **Channel Title:** Art Commons TV
- **Short Description:** Galerie de 25 musées mondiaux et écran de veille Roku gratuit en 75 langues. Sans pub ni compte.
- **Full Description:**
  Transformez votre téléviseur ou lecteur Roku en mur de musée — et utilisez l'application comme écran de veille intégré Roku — avec Art Commons TV. Entièrement gratuite, sans publicité et open source, elle rassemble des chefs-d'œuvre vérifiés du domaine public et en libre accès issus de 25 grands musées mondiaux.

  Ouvrez immédiatement la galerie en plein écran, sans compte, sans abonnement et sans publicité. Parcourez tableaux, estampes japonaises, planches botaniques et grands paysages du Metropolitan Museum of Art, du Rijksmuseum, de la National Gallery of Art, de l'Art Institute of Chicago, du Smithsonian, des Harvard Art Museums, du Victoria and Albert Museum et d'Europeana.

  **Chaîne + Écran de veille Roku intégré**
  • **Écran de veille natif Roku :** Activez Art Commons TV dans *Paramètres → Thème → Écrans de veille*, fonctionnel même hors ligne.
  • **12 expositions curatées et 6 palettes chromatiques :** Découvrez des expositions thématiques ou accordez les couleurs à votre salon.
  • **Passe-partout et épinglage :** Choisissez Galerie sombre, Lin chaud, Blanc musée ou Mat anthracite, et appuyez sur Lecture/Pause pour maintenir une œuvre à l'écran.
  • **Confort en soirée :** Atténuation nocturne et horloge discrète en option.
  • **Cartels muséaux vérifiés :** Appuyez sur OK pour consulter artiste, date, technique, collection, licence et source officielle.
  • **75 langues et confidentialité locale :** Détecte automatiquement la langue de votre Roku. Vos favoris et réglages restent stockés localement.
- **Keywords:** art, musée, écran de veille, peinture, galerie, domaine public, gratuit, sans pub, culture

### German (`de-DE`)
- **Channel Title:** Art Commons TV
- **Short Description:** Kostenlose Kunst aus 25 Museen & Roku-Bildschirmschoner in 75 Sprachen. Ohne Werbung oder Konto.
- **Full Description:**
  Verwandeln Sie Ihren Roku TV oder Streaming-Player in eine ruhige Museumswand — inklusive integriertem Roku-Bildschirmschoner. Art Commons TV ist vollständig kostenlos, werbefrei und Open Source und zeigt geprüfte gemeinfreie Meisterwerke aus 25 Museen und Archiven weltweit.

  Direkter Start im Vollbild ohne Konto, ohne Abo und ohne Werbung. Entdecken Sie Gemälde, japanische Holzschnitte, botanische Tafeln und Naturfotografie aus dem Metropolitan Museum of Art, dem Rijksmuseum, der National Gallery of Art, dem Art Institute of Chicago, Smithsonian, Harvard Art Museums, Victoria and Albert Museum und Europeana.

  **Kanal + Integrierter Roku-Bildschirmschoner**
  • **Nativer Roku-Bildschirmschoner:** Aktivieren Sie Art Commons TV unter *Einstellungen → Design → Bildschirmschoner* — auch offline nutzbar.
  • **12 kuratierte Ausstellungen & 6 Farbpaletten:** Thematische Ausstellungen und passende Farbwelten für Ihr Wohnzimmer.
  • **Museums-Passepartout & Anheften:** Wählen Sie Dunkles Galerie-Passepartout, Warmes Leinen, Museumsweiß oder Anthrazit matt und drücken Sie Play/Pause zum Festhalten eines Werks.
  • **Abend-Komfort:** Optionale Abend-Dimmung und dezente Eck-Uhr.
  • **Geprüfte Werkangaben:** Mit OK sehen Sie Künstler, Datierung, Technik, Sammlung, Lizenz und offizielle Quelle.
  • **75 Sprachen, lokal & offlinefähig:** Erkennt automatisch Ihre Roku-Sprache. Favoriten und Einstellungen bleiben lokal auf Ihrem Roku-Gerät gespeichert.
- **Keywords:** Kunst, Museum, Bildschirmschoner, Gemälde, Galerie, gemeinfrei, kostenlos, werbefrei, Kultur

### Portuguese (`pt-BR` / `pt-PT`)
- **Channel Title:** Art Commons TV
- **Short Description:** Arte de 25 museus mundiais e proteção de tela Roku grátis em 75 idiomas. Sem anúncios ou conta.
- **Full Description:**
  Transforme sua Roku TV ou dispositivo de streaming em uma galeria serena — com proteção de tela nativa do Roku incluída — usando o Art Commons TV. Totalmente gratuito, sem anúncios e de código aberto, traz obras-primas verificadas em domínio público e acesso aberto de 25 museus e arquivos do mundo todo.

  Inicia direto em tela cheia, sem conta, sem assinatura e sem anúncios. Explore pinturas, xilogravuras japonesas, pranchas botânicas e paisagens do Museu Metropolitano de Arte, Rijksmuseum, Galeria Nacional de Arte, Instituto de Arte de Chicago, Smithsonian, Harvard Art Museums, Pinacoteca de São Paulo e mais acervos.

  **Canal + Proteção de Tela Integrada no Roku**
  • **Proteção de tela nativa:** Selecione Art Commons TV em *Configurações → Tema → Protetores de tela* — funciona até offline.
  • **12 exposições curadas e 6 paletas de cores:** Mostras temáticas e paletas cromáticas para harmonizar com seu espaço.
  • **Passe-partout e fixação:** Alterne entre Galeria escuro, Linho quente, Branco museu e Fosco carvão, e use Play/Pause para fixar uma obra na tela.
  • **Conforto noturno:** Escurecimento noturno opcional e relógio minimalista.
  • **Fichas de museu verificadas:** Pressione OK para conferir artista, data, técnica, coleção, licença e fonte oficial.
  • **75 idiomas, privado e pronto offline:** Detecta automaticamente o idioma do seu Roku. Favoritos e preferências ficam salvos apenas no dispositivo.
- **Keywords:** arte, museu, proteção de tela, pinturas, galeria, domínio público, grátis, sem anúncios, cultura

### Korean (`ko-KR`)
- **Channel Title:** 아트 커먼즈 TV
- **Short Description:** 세계 25개 미술관 무료 명화 갤러리 & Roku 기본 화면 보호기 · 75개 언어 · 광고·구독 없음.
- **Full Description:**
  Roku TV와 스트리밍 기기를 고요한 미술관으로 바꾸고, 내장 Roku 화면 보호기로도 활용하세요. 아트 커먼즈 TV는 전 세계 25개 공공 미술관의 검증된 퍼블릭 도메인·오픈 액세스 명작을 75개 언어로 무료·무광고 제공하는 오픈소스 갤러리입니다.

  계정, 구독, 광고 없이 실행 즉시 전체 화면 명화를 감상할 수 있으며, 오프라인 번들 작품이 포함되어 네트워크가 끊겨도 화면 보호기가 매끄럽게 동작합니다. 12개 큐레이션 특별전, 6가지 색상 팔레트, 뮤지엄 매트, Play/Pause 작품 고정, 저녁 밝기 조절, 미니멀 시계, 작품 설명 카드를 지원하며 모든 즐겨찾기와 설정은 Roku 기기 내부에만 안전하게 저장됩니다.
- **Keywords:** 미술관, 명화, 화면 보호기, 갤러리, 퍼블릭 도메인, 무료, 무광고

### Japanese (`ja-JP`)
- **Channel Title:** アート・コモンズ TV
- **Short Description:** 世界25美術館の無料名画＆Roku内蔵スクリーンセーバー・75言語対応。広告・課金なし。
- **Full Description:**
  Roku TV やストリーミングプレーヤーを静かな美術館に変え、内蔵 Roku スクリーンセーバーとしても利用できる無料・広告なしのオープンソースギャラリーです。世界25の公共美術館のパブリックドメイン・オープンアクセス名作を75言語で鑑賞できます。

  ログインや課金なしで起動直後から全画面表示。オフライン同梱作品を備えているため、ネットワーク未接続時でもスクリーンセーバーが安定して動作します。12の企画展、6つのカラーパレット、美術館マット、再生/一時停止キーによる作品固定、夜間減光、ミニマル時計、作品解説に対応し、お気に入りや設定は Roku 本体のみに保存されます。
- **Keywords:** 美術館, 名画, スクリーンセーバー, ギャラリー, パブリックドメイン, 無料, 広告なし

### Simplified Chinese (`zh-CN`)
- **Channel Title:** 艺术公地 TV
- **Short Description:** 全球 25 座博物馆免费画廊与 Roku 原生屏保 · 75 种语言 · 无广告免账号零订阅。
- **Full Description:**
  将您的 Roku 电视或流媒体设备化作静谧的客厅美术馆，并可直接设为内置 Roku 屏保。艺术公地 TV 是一款完全免费、无广告的开源画廊，支持 75 种语言并呈现全球 25 座公共博物馆与档案馆的公共领域与开放获取名作。

  无需账号、无需订阅、无广告，内置离线精选作品确保断网时屏保也能流畅展示。支持 12 场策展特展、6 大色彩调色板、博物馆卡纸、播放/暂停键定格画作、夜间调暗、边角极简时钟与作品铭牌，所有收藏与设置均仅保存在 Roku 设备本地。
- **Keywords:** 艺术, 博物馆, 屏保, 画廊, 公共领域, 免费, 无广告
