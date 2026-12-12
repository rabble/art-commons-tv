# Art Commons TV for Apple TV (tvOS)

A native SwiftUI gallery for Apple TV HD and Apple TV 4K (tvOS 17.0+).

## Features
- Instant launch directly into museum art using the bundled 203-work starter catalog (`starter-catalog.json`) while streaming the full 6,600+ artwork collection from `https://media.artcommonstv.rabblelabs.com`.
- Siri Remote native controls:
  - **Left / Right:** Previous / Next artwork (with history stack)
  - **Up:** Save or remove Favorites
  - **Down:** Open Curated Shelf with Pinned Live Preview Filmstrip, Feeds, 12 Curated Exhibitions (with Weekly Pick), Atmosphere & Mood, 20 Categories, 22 Museums, Framing & Mat, Rotation Interval, and Night Dimming
  - **Select:** Open Museum Placard with full artist/date/medium/location/license attribution, Hold on Wall, More by This Artist, Less like this, and a native CoreImage QR code linking to the museum record
  - **Play/Pause:** Toggle Hold on Wall
  - **Menu/Back:** Close overlays first, then return to Apple TV Home
- Layered parallax App Icon (`400×240` + `1280×768`) and Top Shelf banners (`1920×720` + `2320×720`) in `Assets.xcassets`.
- Zero third-party dependencies, zero ads, zero tracking, zero sign-in.

## Build & Archive

```bash
# Regenerate Assets.xcassets + Xcode project and compile-verify for Simulator & arm64 Device
python3 scripts/build-apple-tv.py

# Open in Xcode to sign with your Apple Developer Team & Product → Archive → App Store Connect
open platforms/apple-tv/ArtCommonsTV.xcodeproj
```

See [docs/store-listings/apple-tv.md](../../docs/store-listings/apple-tv.md) for the complete App Store Connect metadata, App Privacy, and review notes pack.
