# Roku Channel Store — Submission Pack

## 1. Release Target & Technical Summary

| Field | Value |
| :--- | :--- |
| **Runtime** | Native BrightScript / SceneGraph (`rsg_version=1.2`), `ui_resolutions=fhd` |
| **Target OS** | Roku OS 9.4+ (WebP `Poster` support) |
| **Dual Entry Points** | **Channel (`Main`)** + **Built-in Roku Screensaver (`RunScreenSaver`)** |
| **Category** | Lifestyle / Screensavers & Art (Channel + Screensaver) |
| **Monetization** | Completely Free · No Roku Pay / In-Channel Purchases · No Ads / No RAF |
| **Account Requirement** | None (Zero Sign-In / Zero Link Code Required to View) |
| **Offline Bundle** | Shared 200+ work starter catalog + 20 bundled FHD offline JPEGs across categories |
| **Persistence** | Local Roku Registry (`roRegistrySection`) — Favorites, Rotation Interval, Mat Style, Pin/Hold, Night Dim, Clock, Language |
| **Privacy Policy** | `https://artcommonstv.rabblelabs.com/privacy-policy` |
| **Support Email** | `commons@commonsframe.org` |

---

## 2. Roku Certification & Review Notes

1. **Both a Channel and a Native Screensaver (`RunScreenSaver`):**
   - Installing Art Commons TV automatically makes it available both on the Roku Home screen AND under **Settings → Theme → Screensavers**.
   - Both entry points share the same local Roku Registry preferences (Pinned artwork, Mat Style, Night Dimming, Minimal Clock, Language, Favorites) and offline bundled JPEGs, so the screensaver starts cleanly even with zero internet connectivity.
2. **Fast Launch & Performance Certification:**
   - Launches straight into full-screen artwork in under 2 seconds from bundled local assets while refreshing the live catalog asynchronously in a background `Task` node.
   - Bounded memory pool and clean poster cleanup protect lower-RAM Roku sticks and Express models.
3. **Standard Roku Remote Mapping:**
   - `Left` / `Rewind`: Previous artwork
   - `Right` / `Fast Forward`: Next artwork
   - `OK`: Toggle Museum Placard (title, artist, year, medium, collection, depicted location, license, museum record URL)
   - `Up`: Save / Remove Favorite (saved to Roku Registry)
   - `Down`: Open Gallery Menu (Feeds, Curated Exhibitions, Color Palettes, Categories, Rotation Interval, Mat Style, Night Dimming, Ambient Clock, Language)
   - `Play/Pause`: Pin / Hold current artwork (persists across launches) or resume rotation
   - `Back`: Steps back one menu level, closes placard/overlay, or exits cleanly to Roku Home from the gallery root
4. **Zero Billing, Zero Ads, Zero Audio Hijack:**
   - No Roku Pay, no subscriptions, no RAF ad integrations, and zero audio playback so music channels continue undisturbed.
   - Safe for general audiences; no personal data collected or transmitted.

---

## 3. Localized Store Listings (8 Languages)

*(Roku Channel Store actively supports localized storefronts in English, Spanish, French, German, and Portuguese; Korean, Japanese, and Simplified Chinese are included for complete 8-language parity and future storefront expansion.)*

### English (`en-US` / `en-GB` / `en-CA`)
- **Channel Title:** Art Commons TV
- **Short Description:** Free public-domain museum art gallery & built-in Roku screensaver. No ads, no account, no subscription.
- **Full Description:**
  Transform your Roku TV or streaming player into a quiet, living museum wall — and use it as your built-in Roku Screensaver — with Art Commons TV. Completely free, ad-free, and open source, Art Commons TV brings verified public-domain and open-access masterpieces from the world's great museums straight to your screen.

  Launch immediately into full-screen art with zero accounts, zero subscriptions, and zero ads. Explore paintings, Japanese woodblock prints, botanical illustrations, historic architecture, and national park photography from The Metropolitan Museum of Art, Rijksmuseum, National Gallery of Art, Art Institute of Chicago, Cleveland Museum of Art, National Museum of Korea, Tokyo & Kyoto National Museums, Victoria and Albert Museum, and more.

  **Channel + Built-In Roku Screensaver**
  • **Includes a Native Roku Screensaver:** Select Art Commons TV in *Settings → Theme → Screensavers* to turn idle screens into a rotating fine-art gallery — even offline.
  • **Curated Exhibitions & Color Palettes:** Browse themed exhibitions or filter artworks by color palette to match your living room.
  • **Museum Framing & Pin/Hold:** Switch between Dark Gallery Mat and Warm Linen Mat, and press Play/Pause anytime to pin a favorite artwork to your wall.
  • **Evening Comfort:** Optional evening dimming and subtle corner clock for relaxed nighttime viewing.
  • **Verified Museum Placards:** Press OK on any work to read artist, date, medium, collection, license, and official museum source credit.
  • **Private & Offline-Ready:** Favorites and preferences stay locally on your Roku device, with bundled offline artworks so your gallery never goes blank.
- **Keywords:** art, museum, screensaver, paintings, gallery, public domain, free, no ads, fine art, nature

### Spanish (`es-MX` / `es-ES`)
- **Channel Title:** Art Commons TV
- **Short Description:** Galería de arte de museos y salvapantallas Roku gratis. Sin anuncios, cuenta ni suscripción.
- **Full Description:**
  Convierte tu Roku TV o reproductor en una galería de museo — y úsala como salvapantallas integrado de Roku — con Art Commons TV. Totalmente gratuita, sin anuncios y de código abierto, presenta obras maestras verificadas de dominio público y acceso abierto de museos de todo el mundo.

  Inicia directamente en arte a pantalla completa sin registro, sin suscripciones y sin anuncios. Descubre pinturas, grabados japoneses, láminas botánicas y paisajes del Museo Metropolitano de Arte, Rijksmuseum, Galería Nacional de Arte, Instituto de Arte de Chicago, Museo Victoria y Alberto y más instituciones.

  **Canal + Salvapantallas integrado para Roku**
  • **Salvapantallas nativo de Roku:** Selecciónalo en *Configuración → Tema → Protectores de pantalla* para disfrutar arte incluso sin conexión.
  • **Exposiciones curadas y paletas de color:** Explora muestras temáticas o elige colores que armonicen con tu habitación.
  • **Paspartús de museo y fijar obra:** Alterna entre Paspartú galería oscuro y Lino cálido, y pulsa Reproducir/Pausa para fijar tu obra favorita.
  • **Confort nocturno:** Atenuación nocturna opcional y reloj minimalista en la esquina.
  • **Fichas de museo verificadas:** Pulsa OK para ver artista, fecha, técnica, colección, licencia y fuente oficial.
  • **Privado y listo sin conexión:** Tus favoritos y ajustes se guardan localmente en tu dispositivo Roku.
- **Keywords:** arte, museo, salvapantallas, pinturas, galería, dominio público, gratis, sin anuncios, cultura

### French (`fr-CA` / `fr-FR`)
- **Channel Title:** Art Commons TV
- **Short Description:** Galerie d'art de musées et écran de veille Roku gratuit. Sans pub, compte ni abonnement.
- **Full Description:**
  Transformez votre téléviseur ou lecteur Roku en mur de musée — et utilisez l'application comme écran de veille intégré Roku — avec Art Commons TV. Entièrement gratuite, sans publicité et open source, elle rassemble des chefs-d'œuvre vérifiés du domaine public et en libre accès issus de grands musées mondiaux.

  Ouvrez immédiatement la galerie en plein écran, sans compte, sans abonnement et sans publicité. Parcourez tableaux, estampes japonaises, planches botaniques et grands paysages du Metropolitan Museum of Art, du Rijksmuseum, de la National Gallery of Art, de l'Art Institute of Chicago et du Victoria and Albert Museum.

  **Chaîne + Écran de veille Roku intégré**
  • **Écran de veille natif Roku :** Activez Art Commons TV dans *Paramètres → Thème → Écrans de veille*, fonctionnel même hors ligne.
  • **Expositions curatées et palettes chromatiques :** Découvrez des expositions thématiques ou accordez les couleurs à votre salon.
  • **Passe-partout et épinglage :** Choisissez Galerie sombre ou Lin chaud, et appuyez sur Lecture/Pause pour maintenir une œuvre à l'écran.
  • **Confort en soirée :** Atténuation nocturne et horloge discrète en option.
  • **Cartels muséaux vérifiés :** Appuyez sur OK pour consulter artiste, date, technique, collection, licence et source officielle.
  • **Confidentialité locale :** Vos favoris et réglages restent stockés localement sur votre appareil Roku.
- **Keywords:** art, musée, écran de veille, peinture, galerie, domaine public, gratuit, sans pub, culture

### German (`de-DE`)
- **Channel Title:** Art Commons TV
- **Short Description:** Kostenlose Museumskunst-Galerie & Roku-Bildschirmschoner. Ohne Werbung, Konto oder Abo.
- **Full Description:**
  Verwandeln Sie Ihren Roku TV oder Streaming-Player in eine ruhige Museumswand — inklusive integriertem Roku-Bildschirmschoner. Art Commons TV ist vollständig kostenlos, werbefrei und Open Source und zeigt geprüfte gemeinfreie Meisterwerke weltweiter Museen.

  Direkter Start im Vollbild ohne Konto, ohne Abo und ohne Werbung. Entdecken Sie Gemälde, japanische Holzschnitte, botanische Tafeln und Naturfotografie aus dem Metropolitan Museum of Art, dem Rijksmuseum, der National Gallery of Art, dem Art Institute of Chicago und weiteren Sammlungen.

  **Kanal + Integrierter Roku-Bildschirmschoner**
  • **Nativer Roku-Bildschirmschoner:** Aktivieren Sie Art Commons TV unter *Einstellungen → Design → Bildschirmschoner* — auch offline nutzbar.
  • **Kuratierte Ausstellungen & Farbpaletten:** Thematische Ausstellungen und passende Farbwelten für Ihr Wohnzimmer.
  • **Museums-Passepartout & Anheften:** Wählen Sie Dunkles Galerie-Passepartout oder Warmes Leinen und drücken Sie Play/Pause zum Festhalten eines Werks.
  • **Abend-Komfort:** Optionale Abend-Dimmung und dezente Eck-Uhr.
  • **Geprüfte Werkangaben:** Mit OK sehen Sie Künstler, Datierung, Technik, Sammlung, Lizenz und offizielle Quelle.
  • **Lokal & offlinefähig:** Favoriten und Einstellungen bleiben lokal auf Ihrem Roku-Gerät gespeichert.
- **Keywords:** Kunst, Museum, Bildschirmschoner, Gemälde, Galerie, gemeinfrei, kostenlos, werbefrei, Kultur

### Portuguese (`pt-BR` / `pt-PT`)
- **Channel Title:** Art Commons TV
- **Short Description:** Galeria de arte de museus e proteção de tela Roku grátis. Sem anúncios, conta ou assinatura.
- **Full Description:**
  Transforme sua Roku TV ou dispositivo de streaming em uma galeria serena — com proteção de tela nativa do Roku incluída — usando o Art Commons TV. Totalmente gratuito, sem anúncios e de código aberto, traz obras-primas verificadas em domínio público e acesso aberto de museus do mundo todo.

  Inicia direto em tela cheia, sem conta, sem assinatura e sem anúncios. Explore pinturas, xilogravuras japonesas, pranchas botânicas e paisagens do Museu Metropolitano de Arte, Rijksmuseum, Galeria Nacional de Arte, Instituto de Arte de Chicago, Pinacoteca de São Paulo e mais acervos.

  **Canal + Proteção de Tela Integrada no Roku**
  • **Proteção de tela nativa:** Selecione Art Commons TV em *Configurações → Tema → Protetores de tela* — funciona até offline.
  • **Exposições curadas e paletas de cores:** Mostras temáticas e paletas cromáticas para harmonizar com seu espaço.
  • **Passe-partout e fixação:** Alterne entre Galeria escuro e Linho quente, e use Play/Pause para fixar uma obra na tela.
  • **Conforto noturno:** Escurecimento noturno opcional e relógio minimalista.
  • **Fichas de museu verificadas:** Pressione OK para conferir artista, data, técnica, coleção, licença e fonte oficial.
  • **Privado e pronto para uso offline:** Favoritos e preferências ficam salvos apenas no seu dispositivo Roku.
- **Keywords:** arte, museu, proteção de tela, pinturas, galeria, domínio público, grátis, sem anúncios, cultura

### Korean (`ko-KR`)
- **Channel Title:** 아트 커먼즈 TV
- **Short Description:** 무료 퍼블릭 도메인 명화 갤러리 & Roku 기본 화면 보호기. 광고·계정·구독 없음.
- **Full Description:**
  Roku TV와 스트리밍 기기를 고요한 미술관으로 바꾸고, 내장 Roku 화면 보호기로도 활용하세요. 아트 커먼즈 TV는 전 세계 공공 미술관의 검증된 퍼블릭 도메인·오픈 액세스 명작을 무료·무광고로 제공하는 오픈소스 갤러리입니다.

  계정, 구독, 광고 없이 실행 즉시 전체 화면 명화를 감상할 수 있으며, 오프라인 번들 작품이 포함되어 네트워크가 끊겨도 화면 보호기가 매끄럽게 동작합니다. 큐레이션 특별전, 색상 팔레트, 다크/웜 리넨 매트, Play/Pause 작품 고정, 저녁 밝기 조절, 미니멀 시계, 작품 설명 카드를 지원하며 모든 즐겨찾기와 설정은 Roku 기기 내부에만 안전하게 저장됩니다.
- **Keywords:** 미술관, 명화, 화면 보호기, 갤러리, 퍼블릭 도메인, 무료, 무광고

### Japanese (`ja-JP`)
- **Channel Title:** アート・コモンズ TV
- **Short Description:** 無料パブリックドメイン美術館＆Roku内蔵スクリーンセーバー。広告・アカウント・課金なし。
- **Full Description:**
  Roku TV やストリーミングプレーヤーを静かな美術館に変え、内蔵 Roku スクリーンセーバーとしても利用できる無料・広告なしのオープンソースギャラリーです。

  ログインや課金なしで起動直後から世界の美術館の名作を全画面表示。オフライン同梱作品を備えているため、ネットワーク未接続時でもスクリーンセーバーが安定して動作します。企画展、カラーパレット、美術館マット、再生/一時停止キーによる作品固定、夜間減光、ミニマル時計、作品解説に対応し、お気に入りや設定は Roku 本体のみに保存されます。
- **Keywords:** 美術館, 名画, スクリーンセーバー, ギャラリー, パブリックドメイン, 無料, 広告なし

### Simplified Chinese (`zh-CN`)
- **Channel Title:** 艺术公地 TV
- **Short Description:** 免费公共领域博物馆画廊与 Roku 原生屏保，无广告、免账号、零订阅。
- **Full Description:**
  将您的 Roku 电视或流媒体设备化作静谧的客厅美术馆，并可直接设为内置 Roku 屏保。艺术公地 TV 是一款完全免费、无广告的开源画廊，呈现全球公共博物馆的公共领域与开放获取名作。

  无需账号、无需订阅、无广告，内置离线精选作品确保断网时屏保也能流畅展示。支持策展特展、色彩调色板、博物馆卡纸、播放/暂停键定格画作、夜间调暗、边角极简时钟与作品铭牌，所有收藏与设置均仅保存在 Roku 设备本地。
- **Keywords:** 艺术, 博物馆, 屏保, 画廊, 公共领域, 免费, 无广告
