# Art Commons TV — LG UX scenario working document

| Variant | App ID | Version | Target |
| --- | --- | --- | --- |
| Classic | org.commonsframe.tv.classic | 1.0.0 | webOS 6–25, web app |
| Native Flutter | org.commonsframe.tv | 1.0.0 | webOS 26 Re:New+, native app |

Both use a 1920×1080 logical UI. This document describes the current source behavior for LG testers. Native packaging and physical TV behavior remain to be verified; transfer these scenarios into LG's current submission template with actual results.

## Startup and offline behavior

1. Launch directly into art, with no login or advertising. Restore local preferences, favorites and taste state. Detect system language with English fallback; English and Korean can be selected in Settings.
2. Boot from the bundled 205-work public-domain/CC0 starter plus locally stored favorite metadata. Rescue favorites from the legacy full-catalog cache before removing the legacy cache keys.
3. Fetch /api/manifest in the background (3-second timeout) and /api/feed pages (5-second timeout). Keep a bounded rolling pool and preserve current/queued/history/favorite works when trimming. API failure backs off and leaves local playback available.
4. Offline favorites still display from the local snapshot. Empty feeds and repeated broken images show an actionable fallback rather than an endless blank screen. Test recovery when connectivity returns.

## Remote and pointer scenarios

| Input | Gallery | Overlay |
| --- | --- | --- |
| Left / Right | Previous / next art | Move focus |
| Up | Favorite / unfavorite with toast | Move focus |
| Down | Open collections/settings shelf | Move focus |
| OK / Enter / Info | Open museum placard | Activate focused action |
| Back | Platform-specific root behavior below | Close the open overlay first |
| Magic Remote pointer | Reveal controls; auto-hide after four seconds | Point/click actions; backdrop dismisses overlay |

Every selectable control needs a visible focus/selection state. Verify actual TV key codes, directional focus, pointer interaction, scroll visibility, and return of focus after dismissing each overlay.

## Root Back and exit

Classic TV: with a shelf or placard open, Back closes it. With the gallery or an empty feed visible, Back invokes webOS.platformBack once. The TV owns any Home/exit system UI; the app does not add another confirmation. Test webOS 23–25 against LG's mandatory checklist.

Desktop web preview: root Back/Escape opens the app confirmation with Keep Viewing initially focused. Back/cancel returns to the gallery. Confirm invokes window.close directly; browser restrictions may prevent closing a tab not opened by script.

Native Flutter (webOS 26+): root Back opens the app confirmation. Back/cancel dismisses it; confirm invokes Flutter's SystemNavigator.pop. Verify the LG embedder exits as expected on the device. There is no org.commonsframe.tv/webos method-channel handler claimed by this app.

LG references: [Back guide](https://webostv.developer.lge.com/develop/guides/back-button), [mandatory checklist](https://webostv.developer.lge.com/distribute/app-self-checklist).

## Placard, collections and settings

Placard: pause rotation while open. Display title, artist, year, medium, institution, license badge (CC0 / Public Domain / open-access attribution), full attribution line, verified depicted place when available, and a QR link to the institutional source. Actions include Add to Favorites, Hold on Wall (pin current work), More by This Artist (opens artist solo gallery), Less like this (hides the work and advances), and Close. Test scanning the displayed QR with a phone.

Shelf: pinned live Visual Filmstrip preview dock ("In This Gallery") stays visible while browsing Feeds (For You, Favorites, New to You), 12 Curated Exhibitions (with rotating Weekly Pick), Atmosphere & Mood palettes, 18 categories with multi-category selection, 25 museum/archive filters across 6,600+ works, Display & Framing settings (interval 60/90/120/300/900 seconds or paused; Dark Gallery Mat, Museum White, Warm Linen, Charcoal Matte, or Fill Screen; Night Dimming off/70%/45%; location pill always/fade/off; language system/English/Korean), taste reset, and About. Verify English and Korean. There is no Keep-Awake switch.

Play/Pause / Space: toggles Hold on Wall (pauses/resumes rotation on the current work with a brief toast).

Preferences: interval choices 60/90/120/300/900 seconds or paused; Dark Gallery Mat, Museum White, Warm Linen, Charcoal Matte, or Fill Screen; Night Dimming off/70%/45%; location pill always/fade/off; language system/English/Korean. Ignore legacy keep_awake values while retaining other preferences and favorites.

## OLED gallery and lifecycle tests

Both app manifests set screenSaverProperties.preferredType to 3 and useGalleryMode to true. Follow [LG's gallery screensaver guide](https://webostv.developer.lge.com/develop/guides/screensaver): on supported OLED TVs, the whole image dims gradually and the screensaver starts after 30 minutes without video playback. Rotation and remote input must not be used to defeat that policy. There is no hidden video or private display-service keepalive.

Verify on physical target hardware:

1. Normal 90-second rotation/crossfade; pause while overlays are open; paused art respects system screensaver behavior.
2. Non-widescreen art uses a dark, low-luminance mat by default; location pill alternates corners with pixel offsets. These mitigations do not guarantee absence of burn-in.
3. Observe actual gallery dimming and screensaver timing; record TV model and OS. Resume returns to a usable gallery without duplicate timers or lost focus.
4. Multi-hour soak: stable memory, bounded caches, working remote, no persistent black screen or thermal failure.
5. Home/background/resume, relaunch, offline/reconnect, Favorites persistence and taste reset. Verify native storage/plugin registration on the LG SDK/TV.

## Submission evidence

Capture actual app screenshots for widescreen/portrait framing, placard/QR and English/Korean shelf. Export to formats and dimensions accepted by the current Seller Lounge portal. Include exact package version, supported device/OS results, accurate official self-checklist and privacy URL. Capture pending results rather than describing intended behavior as verified.
