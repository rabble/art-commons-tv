# Roku Streaming Store & Samsung TV Apps (Tizen) Submission Pack — Art Commons TV

---

## 1. Roku Streaming Store (`https://developer.roku.com`)

- **Channel Name:** `Art Commons TV`
- **Version:** `1.0.1` (`major_version=1`, `minor_version=0`, `build_version=1`)
- **Development / Sideload Package:** `dist/store/roku/art-commons-tv-1.0.0-roku.zip` (4.0 MB, SHA-256 `ba02ba6a865c571f04d608e82cfd3f5c8573664d04d0658afde190a92a8fe837`, built & BrightScript-verified via `./scripts/build-roku-tv.sh`)
- **Category:** Photo & Art / Lifestyle (or Arts & Culture / Screensavers)
- **Price:** Free (no in-channel purchases, no ads, no account)
- **Privacy Policy URL:** `https://artcommonstv.rabblelabs.com/privacy-policy`
- **Support Contact:** `rabble@rabblelabs.com`
- **Short Description:**
  `Free 4K public domain art gallery from 25 world museums. Zero ads, no login.`
- **Full Description:**
  Turn your Roku TV into a calm, ad-free museum gallery. Art Commons TV displays thousands of high-resolution public domain and open-access paintings and prints from 25 leading museums worldwide — including the Metropolitan Museum of Art, Art Institute of Chicago, Rijksmuseum, National Gallery of Art, Cleveland Museum of Art, Victoria & Albert Museum, Smithsonian, and Harvard Art Museums.

  Press Left/Right to browse artworks, Up to save Favorites, OK to read the museum placard with artist/date/medium/attribution details, Down to pick categories and rotation timing, and Play/Pause to hold any painting on screen. Includes an offline starter gallery and English & Korean language support.

### Roku Visual Assets
| Asset | File Path | Dimensions |
| --- | --- | --- |
| Channel Poster (HD) | `docs/store-listings/assets/roku/poster-hd-540x405.png` | 540×405 PNG |
| Channel Poster (SD) | `docs/store-listings/assets/roku/poster-sd-290x218.png` | 290×218 PNG |
| Screenshots (1–6) | `docs/store-listings/assets/screenshots-1080p/01-gallery-hero.jpg` through `06-korean-locale.jpg` | 1920×1080 JPG/PNG |

### Signing `.pkg` for Roku Streaming Store Submission
Roku requires public channels to be packaged as a `.pkg` signed with a developer key generated on a physical Roku device in Developer Mode (https://developer.roku.com/dev/docs/packaging-channels):
1. Enable Developer Mode on any Roku device (`Home ×3, Up ×2, Right, Left, Right, Left, Right`).
2. Upload `dist/store/roku/art-commons-tv-1.0.0-roku.zip` via the Roku Development Application Installer (`http://<roku-ip>`).
3. Open **Utilities → Packager**, generate/enter your signing key password (save the `genkey` credentials in 1Password!), and click **Package** to download the signed `art-commons-tv-1.0.0.pkg`.
4. Upload the signed `.pkg` in **Roku Developer Dashboard → My Channels → Add Channel → Public Channel**, run Roku's **Static Analysis Tool** & **Channel Behavior Analysis**, and submit for certification.

---

## 2. Samsung TV Apps — Tizen Seller Office (`https://seller.samsungapps.com`)

- **App Name:** `Art Commons TV`
- **Tizen Package ID:** `ArtCommTV1` (`ArtCommTV1.ArtCommonsTV`, `required_version: 6.0`, `tv-samsung` profile)
- **Version:** `1.0.0`
- **Unsigned Candidate Package:** `dist/store/tizen/art-commons-tv-1.0.0-tizen-unsigned.wgt` (95 KB, SHA-256 `de182ed88ca4e7aa5cba44dbb9b5b1967be613911e471fe11c81962114230d25`, and unpacked web bundle in `build/tv/tizen/` with `config.xml`)
- **Category:** Lifestyle / Entertainment
- **Price:** Free · **Ads:** None · **Login:** None
- **Privacy Policy URL:** `https://artcommonstv.rabblelabs.com/privacy-policy`
- **Support Email:** `rabble@rabblelabs.com`

### Samsung Visual Assets
| Asset | File Path | Dimensions |
| --- | --- | --- |
| Samsung TV App Icon | `docs/store-listings/assets/samsung/icon-512x423.png` | 512×423 PNG |
| Screenshots (1–6) | `docs/store-listings/assets/screenshots-1080p/01-gallery-hero.png` through `06-korean-locale.png` | 1920×1080 PNG |

### Signing `.wgt` for Samsung Seller Office
Samsung requires `.wgt` packages to be signed with a **Samsung Tizen Distributor + Author Certificate** via Tizen Studio (https://developer.samsung.com/smarttv/develop/getting-started/setting-up-sdk/installing-tv-sdk.html):
1. Install **Tizen Studio** with the **Samsung TV Extensions** & **Samsung Certificate Extension** packages.
2. Create a Samsung Author + Public Distributor certificate profile (e.g., `artcommonstv`) linked to your Samsung Seller Office account (`rabble@rabblelabs.com`).
3. Sign the staged build in `build/tv/tizen/`:
   ```bash
   tizen package -t wgt -s artcommonstv -- build/tv/tizen -o dist/store/tizen
   ```
4. Upload the signed `.wgt` to **Samsung Seller Office → Applications → App Registration**, attach the `512×423` icon and `1920×1080` screenshots, and submit for Samsung TV QA.
