# Art Commons TV — LG release readiness

Release candidate: 1.0.0. Classic ID: org.commonsframe.tv.classic (webOS 6–25). Native Flutter ID: org.commonsframe.tv (webOS 26 Re:New+).

This is engineering working material, **not a completed LG submission checklist**. Before submission, fill LG's official current form with actual test results. Automated tests do not establish hardware readiness.

## LG requirements used

- [Screensaver guide](https://webostv.developer.lge.com/develop/guides/screensaver): both manifests select Type 3 and useGalleryMode. On supported OLED TVs, the system gradually dims the entire image and starts the screensaver after 30 minutes. There is no screensaver suppression toggle or hidden video.
- [Back guide](https://webostv.developer.lge.com/develop/guides/back-button): close app overlays first. Classic TV root Back delegates to webOS.platformBack; let webOS choose the system UI. Desktop preview uses a custom confirmation and window.close directly, avoiding a second system prompt.
- [Self-checklist](https://webostv.developer.lge.com/distribute/app-self-checklist): navigation, pointer selection, content and privacy checks must pass. The checklist's webOS 23–25 Home requirement differs from the general Back guide's popup wording; test the actual system behavior on those releases rather than implementing a guessed version table.
- [Flutter guide](https://webostv.developer.lge.com/develop/guides/flutter-for-webos): native development uses LG's Ubuntu toolchain and webOS 26 Re:New+ devices. Use LG's supported plugins and required ACG declarations when integrating Luna services.
- [Approval process](https://webostv.developer.lge.com/distribute/app-approval-process): submit the IPK, listing assets, accurate UX scenario, and the official self-checklist; LG QA and approval follow submission.

Classic declares requiredACG = [settings.query] for its existing getSystemSettings locale read; native currently declares an empty array because it makes no direct Luna requests. Re-evaluate declarations when native plugins are integrated. See [LG’s ACG mapping](https://webostv.developer.lge.com/develop/guides/acg-guide). No display-control permission is requested.

## Current implementation and evidence boundaries

| Area | Implemented | Release evidence still needed |
| --- | --- | --- |
| Gallery display | 90-second rotation, crossfades, dark mat, moving location pill, bounded image/rolling catalog pools | Multi-hour physical OLED soak, memory/thermal behavior, dimming and screensaver timing |
| Startup and feeds | Bundled 205-work starter, local favorites snapshot, paged D1 API, offline/error recovery | Cold boot, disconnect/reconnect, feed switching, broken images and full favorites upgrade scenario on TV |
| Classic remote | D-pad and pointer controls; overlays close before platform-owned root Back | Magic Remote pointer ergonomics, Home/foreground/background/resume and other OS families; physical Back/Info/exit cancellation passed on tested webOS 6.6 TV |
| Native platform | Standard Flutter platform locale and SystemNavigator.pop after the custom confirmation; no private app channel or display-service bypass | Verify native embedder exit/locale behavior, storage persistence and LG plugin registration on TV |
| Localization | English/Korean generated from shared strings; no keep-awake UI | Korean glyphs, focus, clipping and readability at TV distance |
| Media | CC0/Public Domain validation, museum attribution and QR links | Visual content review and correct listing/age classification for the release catalog; check QR scanning on TV |
| Store material | Icons, splash, bilingual policy and UX working document exist | Current listing copy, support/publisher details, screenshots in portal-accepted formats, official forms |
| Packages | Classic packaging script exists; native Docker/SDK script exists | Fresh Classic package via LG ares-package, native release IPK build and install/launch tests |

At the start of the 2026-12-07 inspection, only an older Classic IPK existed; no native release IPK or built LG Docker image was present. After the gallery alignment, Classic was rebuilt successfully with LG ares-package 3.2.6. The packed manifest was inspected for Type 3, useGalleryMode and settings.query, and packaging finished without the missing-ACG warning. Native packaging and TV installation remain pending. Native path_provider/shared_preferences support must be checked against [LG's plugins](https://github.com/lg-flutter-webos/plugins/blob/main/doc/plugin-list.md); ordinary desktop dependencies alone do not prove TV registration. A successful fallback Debian package is not evidence that LG ares validation ran.

## Local validation for the gallery alignment (2026-12-07)

- Classic: node --test app-webos-classic/tests/*.test.js — 70 passed.
- Flutter: flutter test --no-pub — 95 passed, including changing System Default from English to Korean while open. The locale override remains null for System Default so Flutter follows later system changes.
- Flutter static analysis: flutter analyze --no-pub — no issues found.
- Shared catalog/localization: uv run --with pytest pytest shared/tests/ -q — 4 passed. ES2019 syntax checks passed.
- Packaging: npm exec --yes --package @webos-tools/cli -- bash scripts/build-classic-ipk.sh — official ares-package 3.2.6 succeeded; packed manifest inspected.
- Dependency recovery: the prior lock referenced shared_preferences 2.5.6, missing from the local cache and unavailable during the initial fetch. Offline resolution selected 2.5.4 within the existing ^2.3.2 constraint. Tests cover the selected version; native plugin registration still needs verification.

## Classic physical-device results (2026-12-08)

See [the device QA report](classic-device-qa-2026-12-08.md) for the NanoCell/webOS 6.6 test, captured TV rendering, persistence/offline checks and the navigation bug found and fixed. This LCD test does not establish OLED timing, every OS-family behavior or multi-hour stability. The owner confirmed the physical OK/Info → Back → Back → cancel sequence on this TV; pointer ergonomics and broader device coverage remain separate from inspector input. Flutter physical-device QA is waiting for LG's app per owner direction; Classic can progress independently.

## Release sequence

- [ ] Run current automated suites and inspect results; record the exact release commit and toolchain versions.
- [ ] Build Classic using LG ares-package and native using LG flutter-webos --release in Ubuntu/DevContainer; inspect both packed manifests.
- [ ] Install on physical target TVs. Complete the remote, lifecycle, offline, persistence and multi-hour OLED checks above. Record model, OS version, timing, result and any limitations.
- [ ] Finish the staged catalog build/tagging, inspect its content and category balance, choose the release set, upload images, sync D1 and refresh the legacy catalog. Keep an identified known-good catalog for rollback.
- [ ] Verify the deployed feed, image URLs, website and privacy page from the app. Check the exact deployed client/version rather than assuming the local branch is live.
- [ ] Capture current screenshots, finish the official LG checklist and UX submission, and confirm account, publisher, support, countries, languages and supported versions in Seller Lounge.
- [ ] Submit the final packages and documents after owner go-ahead; address LG QA findings and verify the approved listing and installation.

Do not mark the native package, TV soak, screenshots, Seller Lounge submission or approval complete based on this document or unit tests. The catalog expansion is independently resumable and must not be restarted by a client release build.
