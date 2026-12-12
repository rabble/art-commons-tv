# Art Commons TV — Multi-Store Release Hub

Everything needed to publish **Art Commons TV v1.0.0** across all 6 major TV app stores — verified release binaries, exact-spec visual assets & 4K/1080p screenshots, and copy-paste store submission packs.

## Store Readiness & Artifacts

| Store | Portal | Release Artifact | Visual Assets | Submission Pack |
| --- | --- | --- | --- | --- |
| **LG Content Store** (webOS 6–25) | https://seller.lgappstv.com | `dist/org.commonsframe.tv.classic_1.0.0_all.ipk` (92 KB, official `ares-package`, ACG-compliant) | `docs/store-listings/assets/lg/` + `docs/lg-store/assets/screenshots/` | [lg-content-store.md](lg-content-store.md) |
| **Google Play** (Android TV / Google TV) | https://play.google.com/console | `dist/store/android/art-commons-tv-1.0.0-release.aab` (118 KB, signed & `bundletool validate` passed) | `docs/store-listings/assets/google-play/` + `screenshots-1080p/` | [google-play-and-amazon.md](google-play-and-amazon.md) |
| **Amazon Appstore** (Fire TV) | https://developer.amazon.com/apps-and-games | `dist/store/android/art-commons-tv-1.0.0-release.apk` (134 KB, release-signed & `apksigner` verified) | `docs/store-listings/assets/amazon/` + `screenshots-1080p/` | [google-play-and-amazon.md](google-play-and-amazon.md) |
| **Apple TV** (tvOS App Store) | https://appstoreconnect.apple.com | `platforms/apple-tv/ArtCommonsTV.xcodeproj` (native SwiftUI, tvOS 17+, compiled for Simulator & `arm64` Device) | `docs/store-listings/assets/apple-tv/` + `screenshots-4k/` | [apple-tv.md](apple-tv.md) |
| **Roku Streaming Store** | https://developer.roku.com | `dist/store/roku/art-commons-tv-1.0.0-roku.zip` (4.0 MB, BrightScript-verified; package `.pkg` on dev-mode Roku) | `docs/store-listings/assets/roku/` + `screenshots-1080p/` | [roku-and-samsung.md](roku-and-samsung.md) |
| **Samsung TV Apps** (Tizen) | https://seller.samsungapps.com | `dist/store/tizen/art-commons-tv-1.0.0-tizen-unsigned.wgt` (95 KB; sign with Tizen Studio cert) | `docs/store-listings/assets/samsung/` + `screenshots-1080p/` | [roku-and-samsung.md](roku-and-samsung.md) |

## Reproducible Release Build Commands

```bash
# 1. Regenerate all store graphics & screenshots
uv run --with pillow python3 scripts/generate-store-assets.py

# 2. LG webOS Classic IPK (official LG ares-package)
npm exec --yes --package @webos-tools/cli -- bash scripts/build-classic-ipk.sh

# 3. Android TV Release APK (Amazon Fire TV) + Release AAB (Google Play)
./scripts/build-android-release.sh --version-code 1 --version-name 1.0.0

# 4. Roku Channel ZIP (tests + BrightScript compile + archive check)
./scripts/build-roku-tv.sh

# 5. Apple TV (tvOS) Xcode project + Simulator & arm64 Device compile verification
python3 scripts/build-apple-tv.py
```

## Signing Keys to Back Up Immediately (Outside Git)

- **Android Upload Keystore:** `~/.config/art-commons-tv/android-release.jks` and `~/.config/art-commons-tv/android-release.env` (`chmod 600`, RSA 4096-bit, valid until 2054). Back up both files into 1Password before uploading to Google Play or Amazon Appstore!
- **Apple TV Signing:** Managed in Xcode via Apple Developer Automatic Signing (`Signing & Capabilities`).
- **Roku Channel Key:** Generated on your Roku device via `Utilities → Packager` (`genkey`) — save the password & key in 1Password.
- **Samsung Tizen Certificate:** Created in Tizen Studio Certificate Manager linked to your Samsung Seller Office account.
