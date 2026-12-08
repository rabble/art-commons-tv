# Multi-TV team test-kit release — 2026-12-08

The owner requested the same OS-based sideload download kit as Divine TV. Published
at https://artcommonstv.rabblelabs.com/test-kit/ with 13 individual artifacts, seven
hosted web previews, setup guides, SHA-256 checksums, a machine-readable manifest,
and a complete 5,949,073-byte ZIP. The homepage links to the kit.

This is a team-testing release. It does not establish store approval or support
on every model sold under a TV brand. Choose the operating system, not the brand.

## Evidence by platform

| Platform | Delivered | Verified here | Still needed |
| --- | --- | --- | --- |
| Android / Google TV | Debug-signed APK, TV launcher/banners, secure bundled WebView | Android TV API 33 ARM64 emulator, WebView 101: artwork, D-pad, placard/QR, shelf, Back/cancel/exit, fresh offline retry UI, and native Back fallback when adapter is missing | Physical Android/Google TV models; older WebView compatibility |
| Fire OS | Same Android APK candidate | Native APK validation; common viewer tests | Fire OS hardware and its actual WebView engine; Android API level alone is insufficient |
| Vega OS 2.0 | Official SDK Release VPKGs for ARM64, ARMv7, x86-64 | VPT validation and extracted HTML comparisons; ARM64 Release predecessor installed/launched; final Debug bridge rendered artwork and passed D-pad, Back, cancel and native exit on owned headless VVD | Final Release on physical Fire TV; persistence/lifecycle/soak and screensaver checks |
| LG webOS | Fresh official ares-package web IPK and web source ZIP | Existing LG physical QA, preserved system Back regression, current package generation | Current adapter device recheck; native Flutter package awaits LG support |
| Roku OS 9.4+ | SceneGraph sideload ZIP, 20 offline images across 16 categories, en/ko UI/font | BrighterScript compile, BrightScript interpreter/model fixtures, package/image checks, live feed paging | RokuOS install/rendering/remote/favorites/screensaver checks |
| Samsung Tizen | Unsigned web WGT and preview | Target/config isolation, Return routing, live artwork and overlay/root Back in browser | Samsung signing profile, emulator and physical-device validation |
| VIDAA / HomeOS | HTTPS-hostable ZIP and preview | Common gallery rendering/navigation | Partner install route, actual firmware/remote/lifecycle tests |
| VIZIO / SmartCast | Hosted candidate ZIP and preview | Common gallery rendering/navigation | Vendor SDK/partner access and provisioned TV |
| Whale | Android-based OS 10 APK candidate and earlier-OS hosted ZIP | Android/common viewer evidence above | Actual OS generation, WebView and Whale device/partner validation |
| Titan OS | Hosted ZIP with public Titan SDK 1.14.0 and preview | SDK bundling, common gallery and Back fallback | Real SDK bridge, native accessibility and partner-TV lifecycle/remote tests |
| TiVo / Vewd Core | Hosted ZIP and preview using runtime VK_* keys | Runtime-key normalization, gallery and Back in browser | Confirm Vewd Core target; partner firmware tests and submission |

Roku currently uses a single category, dark mat and source URL placard. It does not
have Classic's mixed categories, museum filters, QR codes, alternative mats or taste
personalization. Its guide records bounds and offline-favorite limitations. Apple
TV/tvOS and Cast/AirPlay are separate future workstreams, outside the supplied kit list.

## Validation and integrity

- 108 tests passed: 81 Classic, six web-build/packaging, and 21 Worker/API tests.
- Vega shell tests/type checking and Roku compiler/interpreter/package checks passed.
- ES2019 syntax, Python/shell checks, official LG packaging and real Wrangler dry run passed.
- Seven actual browser previews displayed artwork and passed placard Back, root exit
  confirmation and explicit target checks. The kit has no mobile horizontal overflow.
  Browser checks used disposable contexts; the user's native viewport was preserved.
- Android native Back could trap a broken/unready gallery. A reproduction failed
  before the fix; the fallback now returns to the launcher, with normal gallery
  confirmation behavior retained. The test signing certificate is stable across
  worktrees, stored in the shared Git directory and excluded from artifacts.
- Vega omits URL on message events. The shell requires a completed trusted bundled
  page, rejects supplied foreign URLs, and accepts only the exact exit message.
- Kit assembly validates in fresh temporary staging before replacing the last kit.
  Deployment validates hosted files against the complete archive before and after
  copying. Website-only deploys restore the latest published kit; a new kit requires
  the explicit --with-local-test-kit mode. The deployment regression uses a temporary
  checkout and cannot overwrite real public assets.
- Assembly revision and each artifact's source provenance are separate. Native
  build sidecars bind source state to actual output hashes; unknown/dirty sources
  are not represented as exact source revisions. Missing packages have no download
  link or false architecture/package-availability claim.
- Every published artifact and the complete ZIP were downloaded and matched by
  SHA-256; the complete ZIP CRC passed. Homepage → test kit → Samsung preview loaded
  live artwork. All 11 OS rows rendered on the live desktop/mobile page.

Independent read-only review approved df5496816c8979696b4923c8c93338fed694d9e7 after
release-integrity corrections. Native outputs identify clean source
04e93a32726d3a2683585ee0ec944aa4d6e3b2e6; web previews and assembly identify df54968.
Worker release 39146bb0-ce75-445b-82a2-b95b00f0e9de serves the kit. No store submission,
external message or new physical-device installation occurred in this task.

Local evidence and downloaded verification copies are in
pipeline/.cache/runs/tv-platforms-20261208. Native build scripts, OS setup instructions
and source are under platforms and scripts. Owned Android/Vega emulators and the
local preview server were stopped after testing. No Git remote is configured;
implementation and evidence documents are committed locally.
