# Art Commons TV for Roku

A native SceneGraph gallery and Roku screensaver for Art Commons TV. The gallery
opens on The Great Wave (or your pinned artwork), then rotates through the
collection every minute by default. It targets Roku OS 9.4 and later, where
[SceneGraph Poster supports WebP](https://developer.roku.com/dev/docs/poster).
The package includes the shared 203-work starter catalog and 20 display-sized
offline JPEGs across all 16 starter categories for viewing without a connection.
The live feed runs in a background Task, adds up to 80 works per active feed,
and uses the same public Art Commons TV API as the web gallery.

## Screensaver support (`RunScreenSaver`)

`source/main.brs` exports Roku's official `RunScreenSaver(params)` entry point
alongside `Main()`. Both call the shared `LaunchGallery(screensaverMode)` helper
so the screensaver shares your saved Roku registry preferences (favorites,
mat style, night dim, minimal clock, rotation interval, language, and pin) and
falls back cleanly to bundled offline JPEGs if networking or registry storage is
unavailable.

When launched as a Roku screensaver:
- Remote hints stay hidden on startup for a quiet gallery canvas.
- A gentle OLED-safe dimming veil is applied automatically when Night Dim is `Off`.
- Pressing **Back** or **Home** exits the screensaver cleanly with no exit confirmation dialog.

To activate on a Roku device after sideloading, open **Settings → Theme → Screensavers**
and select **Art Commons TV**.

## Build and sideload

Run from the repository root with Node.js, npm, and Python 3.

```sh
./scripts/build-roku-tv.sh
```

The script installs the locked compiler and interpreter, runs the BrightScript
fixtures, compiles the SceneGraph app, and verifies
`dist/tv/art-commons-tv-roku.zip`. The ZIP is ready for the Development
Application Installer. Follow [Roku's developer-mode and sideload instructions](https://developer.roku.com/dev/docs/developer-setup).
On an account with access, [Roku Cloud Emulator](https://developer.roku.com/dev/docs/rce)
also accepts the ZIP. Roku uses a separate signed package for the Streaming Store.
[Roku packaging guide](https://developer.roku.com/dev/docs/packaging-channels).

## Remote controls

| Button | Action |
| --- | --- |
| Left or Rewind | Previous artwork |
| Right or Fast Forward | Next artwork |
| OK | Open the artwork placard (with Favorite and Pin/Hold actions) |
| Up | Add or remove the current artwork in Favorites |
| Down | Open the gallery menu (For You, Curated Exhibitions, Color Palettes, Favorites, Categories, Pin/Hold, Mat Style, Night Dim, Minimal Clock, Rotation Interval, and Language) |
| Play/Pause | Pin / hold the current artwork (pauses auto-rotation) or unpin to resume |
| Back | Go back one menu level, close an overlay, or let Roku exit cleanly |

## Living-room presentation & curation parity

- **12 Curated Exhibitions:** Iconic Masterpieces, Edo Rain & Mist, National Parks Golden Hour, Quiet Dutch Interiors, Great Seascapes, Night & Candlelight, Botanical Plates & Florals, Modern Abstraction, Sacred & Historic Architecture, Global Portraits, Winter & Snow, and Autumn Gold & Sunset — each backed by local filter rules so exhibitions work both online and offline.
- **6 Color Palettes:** Warm Earth, Deep Blues, Muted Neutrals, Lush Greens, Bold & Vivid, and Monochrome & Ink, classified deterministically from each artwork's dominant color.
- **Pin / Hold Artwork:** Press **Play/Pause** (or choose Pin in the menu/placard) to hold the current artwork across launches; stale pins absent from an offline or filtered queue clear automatically instead of stalling.
- **Frame & Mat Styles:** Dark Gallery Mat (OLED-safe dominant-hue dark tint, default), Warm Linen Mat (`#EAE2D3`), Museum White Mat (`#F4F2EC`), and Charcoal Matte (`#1E1F22`).
- **Night Dim:** Off, 70% Brightness, or 45% Brightness via a smooth dimming veil, plus automatic gentle dimming in screensaver mode.
- **Minimal Clock:** Optional burn-in-safe clock (`Off` by default) that periodically shifts corners and adds pixel micro-drift.

The placard shows the artwork title, artist, year, medium, collection, location
when provided, license, and the museum record URL. Favorites, pin state,
presentation settings, rotation interval, and English/Korean language preference
stay strictly in the local Roku registry with safe backward-compatible defaults.
Favorites hold up to 40 works, subject to the registry storage budget. Choose
**Retry** when the gallery menu offers it to recheck connectivity.

## Verification and device checks

Build verification covers BrightScript and component compilation, archive layout
and references, the `RunScreenSaver` entry point, the shared catalog and
translations, and the packaged images. The interpreter exercises catalog
validation, deduplication and bounds, offline/category/exhibition/palette
filtering, paging, pin and stale-pin recovery, mat/dim/clock presentation
helpers, backward-compatible preferences serialization, navigation, and Back
routing. RokuOS installation, rendering, image decoding, remote focus, and
registry persistence still need a Roku device or Cloud Emulator session.

1. Sideload on Roku OS 9.4 or later. Check the startup artwork, proportions of
   landscape and portrait works, and the next artwork after one minute.
2. Press **Play/Pause** to pin an artwork, verify the toast and paused rotation,
   relaunch, and confirm the pinned artwork returns.
3. Open the menu with **Down** and test Curated Exhibitions, Color Palettes,
   Mat Style (`Warm Linen`, `Museum White`, `Charcoal Matte`, `Dark Gallery`),
   Night Dim (`70%`, `45%`), and Minimal Clock.
4. Select **Art Commons TV** under **Settings → Theme → Screensavers**, preview
   the screensaver both online and with networking disconnected, and verify Back
   and Home exit cleanly.

## Asset provenance

The offline JPEGs are aspect-preserving derivatives of the display URLs in
`shared/catalog/starter-catalog.json`. Their filenames correspond to the catalog
artwork IDs, where source institution URLs and licenses are recorded. Icons and
splash images are resized from the repository's LG store assets.

The package includes a regular-weight TrueType subset of Noto Sans KR, built with
FontTools 4.61.1 for Hangul and Latin UI text. Its SIL Open Font License is included
in the archive. [Upstream source snapshot](https://github.com/google/fonts/tree/b38c5c93af322c45f633e17ac440ec1e6c94d489/ofl/notosanskr).
