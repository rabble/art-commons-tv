# Multi-platform TV team test kit

The owner requested support for other TV platforms using the Divine TV device-build
kit as the explicit reference: OS-specific sideload downloads, a complete kit,
browser previews, setup links, and precise build/test limitations. This authorizes
building and publishing a team-testing kit, not store submission or certification.

## Approach

Reuse the working Classic HTML gallery as the common viewer for Samsung Tizen,
Android/Google TV, Fire OS, Vega WebView, VIDAA/HomeOS, VIZIO/SmartCast, older Whale,
Titan and TiVo/Vewd. Android-based Whale OS uses the Android build where compatible.
Keep existing LG clients. Roku needs a SceneGraph/BrightScript client sharing the
catalog and product behavior. This reuses the remote navigation, bounded feed pool,
favorites, English/Korean localization and attribution already built.

Alternatives are separate native apps everywhere (substantially more maintenance)
or claiming a browser URL as device support (insufficient evidence). Thin platform
shells plus a common viewer are the implementer's recommended implementation of
the owner's chosen Divine TV kit model. Apple TV, which is absent from the supplied
kit list, remains a separate native tvOS workstream and must not be advertised as
supported by these packages.

## Contracts

Keep app-webos-classic as the canonical web viewer. Add a platform adapter loaded
before app.js. Default behavior preserves existing webOS and browser semantics.
Packaged variants set window.COMMONS_TV_PLATFORM to an explicit target, never claim
hardware support by brand detection. Adapter handles platform Back and confirmed
exit; LG root Back continues to delegate to LG. No screensaver bypasses.

Android bridge contract: window.ArtCommonsNative.exitApp(), called only after the
gallery's exit confirmation. Native Back calls window.CommonsTVPlatform.dispatchBack().
Vega WebView bridge will be confirmed from its supported SDK and documented; do not
invent vendor methods. Other platform capabilities must be feature detected.

platforms/build-web.mjs builds a selected viewer into build/tv/<target> or an
explicit --out directory. It excludes LG package metadata from other targets and
emits explicit config. Native wrappers bundle this output for offline startup.
The catalog/API stays unchanged. Physical-device claims require new platform tests.

## Deliverables

Native Android APK with TV launcher/remote behavior; Vega packages where the local
SDK permits; Roku sideload ZIP; Samsung web widget source/unsigned WGT with honest
signing requirement; hosted/ZIP candidates for the remaining listed systems.
No private signing credentials, partner SDK secrets, or unrelated Divine branding.
Check vendor SDK licensing before bundling. Native LG remains awaiting LG build
support; do not substitute a fake native artifact.

Generate a versioned manifest and SHA-256 checksums from artifacts that actually
exist. A styled /test-kit/ page shows OS choice, preview/download/setup actions and
readiness. Omit artifact links for unbuilt targets. Include a complete ZIP and a
concise physical remote/offline/lifecycle test guide. Preserve the main website's
museum identity and primary gallery action; link to the team kit separately.

## Verification

Test platform key/exit routing and existing LG/browser regressions, package contents
and self-contained startup, host preview behavior and every published download.
Run real build tools where installed. Record built/compiled, simulator install,
visible rendering and physical remote validation as separate states. Do not use
the user's live browser for viewport emulation; create disposable test contexts.

Reference: local Divine TV perf-smooth worktree team-test-kit and platform build
scripts; current official Samsung, Android, Amazon Vega and Roku documentation.
