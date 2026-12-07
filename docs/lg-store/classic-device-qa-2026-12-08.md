# Classic physical-device QA — 2026-12-08

## Device and artifact

- LG 65NANO86VPA; webOS SDK 6.6.0; firmware 03.60.96; app runtime Chromium 79.0.3945.79; viewport 1920×1080. Queried with LG CLI 3.2.6.
- This is an [LED/LCD NanoCell model](https://www.lg.com/nz/tv-soundbars/65nano86vpa/). OLED-specific dimming cannot be validated on this device.
- App: org.commonsframe.tv.classic 1.0.0. Initial gallery-alignment package installed, then updated to include the New to You history fix in the same change as this report. Official ares-package 3.2.6 used for both packages.
- Updated IPK SHA256: 1b8466bbc7054c845ac931550384642874be7cfd1c0433ae80c180cd598cfbb0.
- Owner confirmed artwork was visible and the app appeared to work. Rendering screenshots and runtime state were also captured directly from the physical TV through LG's remote inspector. These are not desktop-browser renders.

## Results and evidence boundaries

| Check | Result | Evidence / limit |
| --- | --- | --- |
| Install and launch | Passed | LG ares-install and ares-launch succeeded on the physical target |
| Update and settings | Passed for settings | Updated installed app and relaunched; System Default language, 60-second rotation and New to You remained selected. Existing favorites were empty at update; nonempty favorites across package update are not claimed |
| Art rendering | Passed for sampled works | TV screenshots and natural image dimensions; current app ready and gallery visible. Owner visually confirmed |
| Placard and QR rendering | Passed | Inspector-delivered OK opened metadata and SVG QR with Close focused; phone scanning remains pending |
| Overlay Back/focus and root exit | Passed on tested TV | Inspector verified overlay dismissal/focus; owner confirmed physical OK/Info, Back, native LG exit prompt and cancellation sequence below |
| English/Korean | Passed for app override | Korean characters rendered without missing-glyph boxes in TV capture. Korean override and paused rotation persisted across actual close/relaunch; then original preferences restored |
| Favorite persistence | Passed across close/relaunch | Added one test favorite, observed snapshot and 1920px image, closed/relaunched app with LG CLI; favorite and image returned. Test favorite removed afterward |
| Offline/reconnect | Passed for cached favorite | CDP app-scoped offline emulation: navigator.onLine false, API request failed ERR_INTERNET_DISCONNECTED, cached favorite stayed visible after reload. Restoring network and reloading returned online art. TV-wide network disconnect and an uncached-image cold boot remain separate checks |
| Next/Previous | Bug found, fixed, retested | New to You previously refused session history because the unseen-only gate rejected every viewed item. Regression tests failed in both clients, then passed. Updated physical TV package advanced on Right and restored the exact previous loaded image on Left |
| Fresh unseen selection | Automated tests passed | Both regressions verify seen state is retained and new picks exclude previously seen works. Other feed and hidden filters remain intact |
| Pointer controls | Passed via inspector mouse input | Controls appeared and hid after their timeout. Actual Magic Remote pointer ergonomics still need manual confirmation |
| OLED screensaver | Not covered by this LCD device | Manifest Type 3/useGalleryMode inspected. No hidden video, keep-awake switch or display-control bypass. Do not infer OLED timing from this test |
| Multi-hour soak | Pending | Interactive QA and debugger attachment do not establish unattended, multi-hour memory/lifecycle/screensaver stability |
| Native Flutter hardware | Waiting for LG-provided app | Owner explicitly said hardware testing cannot proceed until LG sends their app. Keep this separate from Classic results |

## Physical remote confirmation

Passed on the physical remote, confirmed by the owner on 2026-12-08: OK/Info opens the placard; Back closes it; root Back opens LG's system exit prompt; cancelling returns to the gallery. This is owner-observed physical-device evidence in addition to the inspector checks. It covers this sequence on the tested webOS 6.6 TV; actual Magic Remote pointer ergonomics, other OS families and unattended soak remain separate checks.

## Fix validation

- Classic full suite: 71 passed.
- Flutter full suite: 96 passed; static analysis: no issues. This is software parity coverage, not native TV validation.
- ES2019 syntax check passed. Official LG packaging succeeded.
- Fresh read-only review recommended APPROVE with no actionable findings; native hardware and longer soak remain outside that review.

## TV state after automated checks

Online; System Default language, 60-second rotation, Dark Gallery Mat, location pill always, New to You. No test favorites remain. Normal seen/affinity state can advance during QA as it does during ordinary viewing. No taste reset or app uninstall was performed.

Local screenshots and detailed inspector records are retained under pipeline/.cache/runs/classic-tv-qa-20261208 (not committed). Use the exact package/commit and actual hardware results when completing LG's official submission forms.
