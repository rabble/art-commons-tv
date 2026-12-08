# Art Commons TV on Vega OS

The React Native for Vega shell opens the packaged Classic gallery on Vega OS 2.0. The HTML includes the gallery code and styles. Artwork and catalog updates use the same HTTPS endpoints as the browser gallery.

The WebView gives the gallery initial focus and sends remote Back to the page as `GoBack` (legacy key code 27). The gallery handles its panels and exit confirmation. Confirming exit sends `{"type":"exit"}` through `window.ReactNativeWebView.postMessage`. The shell accepts that message after `file:///pkg/assets/index.html` has loaded and calls `BackHandler.exitApp()`. The WebView can omit the message URL, so the shell tracks completion of the trusted page load. Navigation in the WebView is limited to the bundled page. The shell uses the platform’s default background behavior and screensaver settings. [Amazon WebView guide](https://developer.amazon.com/docs/vega/2.0/develop-your-app-with-webview)

## Build

Install [Vega Developer Tools](https://developer.amazon.com/docs/vega/2.0/install-vega-sdk), SDK 2.0.15159, and Node.js 22.18 or later. Put `vega` on `PATH`, then run from the repository root.

```sh
./scripts/build-vega-tv.sh
```

The script rebuilds the shared gallery and uses the checked-in npm lockfile, React Native 0.83, and the Vega SDK’s Release build. It uses the Vega system modules for React Native and WebView. `vpt` validates each package and checks that it contains the freshly generated gallery. The script copies the results to `dist/tv/art-commons-tv-vega-aarch64.vpkg`, `dist/tv/art-commons-tv-vega-armv7.vpkg`, and `dist/tv/art-commons-tv-vega-x86_64.vpkg`.

To check the shell after installing dependencies, run `npm test` and `npm run typecheck` inside `platforms/vega`.

## Install and test

For a Vega Fire TV, [enable Developer Mode](https://developer.amazon.com/docs/vega/2.0/developer-mode), connect the device and use `vega device list` to locate its VDA serial. Choose the build for the device architecture. This example uses ARM64.

```sh
vega run-app dist/tv/art-commons-tv-vega-aarch64.vpkg org.commonsframe.tv.vega.main -d DEVICE_SERIAL
```

On an Apple Silicon Mac with Vega Virtual Device installed, use the ARM64 package. [Amazon’s install and launch guide](https://developer.amazon.com/docs/vega/2.0/run-apps)

```sh
vega virtual-device start --no-gui
vega run-app dist/tv/art-commons-tv-vega-aarch64.vpkg org.commonsframe.tv.vega.main -d VirtualDevice
vega device running-apps --device VirtualDevice
```

Check the startup screen without a connection, online artwork, favorites after relaunch, every D-pad direction, Back from a panel, cancel and confirm on the exit dialog, and Home followed by relaunch. Check that the system screensaver can activate when idle.

## Verification

Vega SDK 2.0.15159 and CLI 1.4.10 built and validated all three Release packages. Each package contained the inlined gallery, launcher icon, and React Native bundle. Shell unit tests cover the allowed page and exit message. The ARM64 Release package installed and launched on the headless Vega Virtual Device. Its app and the WebView renderer appeared in the running component list. An ARM64 Debug build of the same shell displayed artwork and responded to simulated remote input at 1280×720. Down opened the shelf, Back closed the shelf and then opened the exit dialog, Keep Viewing dismissed the dialog, and confirming Exit stopped the app. Physical Fire TV installation, remote behavior, and screensaver behavior still need device verification.
