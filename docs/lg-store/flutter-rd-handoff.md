# Art Commons TV — LG R&D Flutter Handoff (`org.commonsframe.tv`)

Prepared for LG webOS R&D native Flutter evaluation on **webOS 26 Re:New+**.

## Package & Identity

| Field | Value |
| --- | --- |
| App ID | `org.commonsframe.tv` |
| Version | `1.0.0+1` |
| Project root | `app-flutter/` |
| Target OS | webOS 26 Re:New+ (native Flutter) |
| Resolution | `1920x1080` logical UI |
| Gallery manifest flags | `screenSaverProperties.preferredType: 3`, `useGalleryMode: true`, `disableBackHistoryAPI: true` |
| `requiredACG` | `[]` (no direct Luna service calls; no display-control or keep-awake bypass) |
| Backend API & CDN | `https://media.artcommonstv.rabblelabs.com` (`/api/manifest`, `/api/feed`, `/art/*/display.webp`) |

## Dependencies & Native Plugin Footprint

`app-flutter/pubspec.yaml` intentionally keeps the native plugin footprint minimal:

- `shared_preferences: ^2.3.2` (currently resolved to `2.5.4`) — **the only native plugin**; used strictly for local viewer settings, taste profile, and offline favorites snapshot (zero PII, zero login).
- Pure Dart packages only for everything else: `http`, `intl`, `qr_flutter`, `flutter_localizations`.
- Unused `path_provider` has already been removed.
- **No private method channels** (no `org.commonsframe.tv/webos` channel); exit uses Flutter's standard `SystemNavigator.pop()`.

## Build & Run

```bash
# 1. Verify tests & static analysis (already green: 99/99 tests, 0 analyzer issues)
cd app-flutter
flutter analyze
flutter test

# 2. Build unsigned release IPK using LG flutter-webos toolchain
./scripts/build-flutter-webos-ipk.sh
# Or inside an existing LG flutter-webos environment:
./scripts/build-flutter-webos-ipk.sh --inside-container
```

Curated manifest & icons live in `app-flutter/webos/` (`appinfo.json`, `icon.png`, `largeIcon.png`, `splash.png`) and are preserved automatically when scaffolding `webos/CMakeLists.txt`.

## TV Performance & Memory Characteristics

- **Image cache cap:** `PaintingBinding.instance.imageCache` bounded to `20` entries / `64 MiB`, with `ResizeImage.resizeIfNeeded` capping decoded dimensions to 1080p / matted display bounds (`<= 1670x940` matted, `<= 1920x1080` widescreen) and `FilterQuality.medium`.
- **Crossfade & rebuild isolation:** `RepaintBoundary` around the artwork canvas and QR card, `ValueListenableBuilder` isolation for pointer hover controls and toasts, and `Isolate.run` JSON decoding in profile/release builds.
- **Lifecycle & memory pressure:** Implements `WidgetsBindingObserver` (`didChangeAppLifecycleState` pauses timers/feed top-ups and flushes debounced taste writes on background; `didHaveMemoryPressure` evicts cached images cleanly).
- **Zero-cost/low-cost API usage:** Quantized 128-bucket first-page seeds (`?seed=`) share Cloudflare edge-cached `/api/feed` responses across devices; hero-first image loading with lookahead queue of 2.

## Verification Requested from LG R&D (webOS 26+ Hardware)

1. **`shared_preferences` registration:** Confirm `shared_preferences` persists settings/favorites cleanly across app close and relaunch on webOS 26+ (or advise if an LG-maintained plugin override is required).
2. **Root Back & exit:** Press Back on the bare gallery canvas → custom Exit confirmation appears → Confirm calls `SystemNavigator.pop()` and returns cleanly to webOS Home/launcher without hanging or double-prompting.
3. **System locale live updates:** With Language set to **System Default** (`localeOverride == null`), changing the TV system language between English and Korean updates UI labels and landscape location pills dynamically.
4. **OLED gallery mode & screensaver:** Confirm `preferredType: 3` + `useGalleryMode: true` triggers LG's native gallery dimming / 30-minute screensaver as intended, and resuming restores timers and D-pad focus cleanly.
5. *(Optional)* Confirm recommended writable cache directory path on webOS 26+ if we later add a small bounded disk cache for offline favorited images.
