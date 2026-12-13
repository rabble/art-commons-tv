# Art Commons TV for Android-based TVs

This debug-signed APK is for sideload testing on Android TV, Google TV, Fire OS and Android-based Whale OS 10. The APK requires Android API 24 or newer. Fire OS 6 and later meet that Android version requirement, but each TV also needs a system WebView compatible with the gallery's ES2019 and Chromium 79 baseline. Check the WebView on older or vendor-managed TVs. Vega-based Fire TV and earlier Whale browser targets have separate builds. [Fire OS versions](https://developer.amazon.com/docs/fire-tv/fire-os-overview) · [Whale OS 10 device specifications](https://developer.whaletv.com/partnerportal/WhaleOS10/index.jhtml)

The APK bundles the Classic viewer and starter catalog. It can open the gallery, controls and connection fallback without internet on a fresh install. Artwork images and the live catalog use the Art Commons TV media service.

## Install

Install Android SDK Platform-Tools and make `adb` available on your `PATH`. Start an Android TV or Google TV emulator, or enable debugging on your test TV. On Android TV devices with Wireless debugging, pair using the IP address and pairing port shown by the TV, then use the TV's connection port if ADB has not discovered the device. [Android TV emulator setup](https://developer.android.com/training/tv/get-started/create) · [Android wireless debugging](https://developer.android.com/tools/adb#connect-to-a-device-over-wi-fi)

```sh
adb pair TV_IP:PAIRING_PORT
adb connect TV_IP:DEBUG_PORT
```

For Fire OS, enable ADB Debugging in Developer Options, then run `adb connect TV_IP:5555` and accept the prompt on the TV. Whale OS 10 device setup varies. Confirm the test-install route with Whale or your device partner before attempting ADB. [Fire TV ADB setup](https://developer.amazon.com/docs/fire-tv/connecting-adb-to-device.html) · [Whale TV developer services](https://developer.whaletv.com/partnerportal/Resource%20Center/index.jhtml)

From the extracted kit's APK directory, replace `DEVICE_SERIAL` with the device shown by the first command.

```sh
adb devices -l
adb -s DEVICE_SERIAL install -r art-commons-tv-android.apk
adb -s DEVICE_SERIAL shell am start -W -n org.artcommonstv.android/.GalleryActivity
```

From the repository, pass `dist/tv/art-commons-tv-android.apk` to `adb install`. You can also open **Art Commons TV** from the TV launcher. An update with `install -r` requires the same signing key as the installed copy.

## Screensaver (`DreamService`)

The APK also registers `org.artcommonstv.android/.GalleryDreamService`, an Android `DreamService` screensaver for Android TV, Google TV, and compatible Fire TV / AOSP TV devices.

- **Living-room presentation:** Runs fullscreen and interactive with gentle ambient brightness (`setScreenBright(false)`), loading `index.html?mode=screensaver` through the same HTTPS-only, strict-CSP `GalleryWebViewHost` used by `GalleryActivity`.
- **Background audio safety:** The WebView sets `setMediaPlaybackRequiresUserGesture(true)` and never requests Android `AudioManager` audio focus, so Spotify, Cast, AirPlay, and other background music keep playing uninterrupted while artwork rotates.
- **TV settings setup:** On Android TV / Google TV, open **Settings → Device Preferences → Screen saver** (or **Settings → System → Screen saver**), choose **Art Commons TV**, and adjust the idle delay. Selecting the screensaver's settings entry launches `GalleryActivity` directly. (Some newer Fire OS devices lock the system screen saver selector to Amazon Ambient Experience; on those devices, launch Art Commons TV from the launcher.)

Select and preview the screensaver over ADB:

```sh
adb -s DEVICE_SERIAL shell settings put secure screensaver_components org.artcommonstv.android/.GalleryDreamService
adb -s DEVICE_SERIAL shell settings put secure screensaver_enabled 1
adb -s DEVICE_SERIAL shell cmd dreams start-dreaming
```

On older Android TV or Fire OS builds without `cmd dreams`, start the system screensaver host directly:

```sh
adb -s DEVICE_SERIAL shell am start -n com.android.systemui/.Somnambulator
```

## Build locally

Use Node.js, a JDK with `javac` and `keytool`, Android SDK Platform 36, Android Build Tools 36.1.0 and `zip`. Run this command from the repository root.

```sh
scripts/build-android-tv.sh
```

The script writes `dist/tv/art-commons-tv-android.apk`. Set `ANDROID_HOME` if the SDK is outside the usual Android Studio install location. You can override the build-tools version with `ANDROID_TV_BUILD_TOOLS_VERSION`.

The default kit-only debug key lives at `art-commons-tv-test-signing/debug.keystore` inside the Git common directory, so worktrees of the same clone can sign compatible updates. The script copies an existing `build/tv/android-signing/debug.keystore` from the current worktree when it first initializes the shared key. A source copy outside Git uses `build/tv/android-signing/debug.keystore`. Set `ANDROID_TV_DEBUG_KEYSTORE` to reuse an existing test debug key with the standard Android debug alias and passwords.

## Verification

The APK passed `apksigner verify`, `zipalign -c 4` and Android manifest inspection. An Android TV API 33 ARM64 emulator with WebView 101.0.4951.74 installed the APK, resolved the TV launcher activity and displayed artwork from the live service. D-pad Right advanced the artwork, Center opened its attribution and QR code, and Down opened the shelf. Back closed overlays and opened exit confirmation from the gallery. D-pad Right and Center confirmed exit and returned to the Android TV launcher.

With the emulator's outgoing web requests blocked and app data cleared, the gallery cold-launched to **Unable to Load Artworks** with **Retry** focused. The shelf and exit confirmation still opened from the remote.

In a separate test APK with the platform adapter deliberately missing, Back returned to the launcher even though the gallery did not start.

Physical Android TV, Google TV, Fire OS and Whale OS 10 devices still need testing. Check launcher discovery, artwork loading, D-pad navigation and Back on the model you are testing. Record its firmware and WebView version with the results.
