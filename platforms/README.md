# Art Commons TV device test builds

These are team-testing candidates, not approved store releases. Select the operating
system shown in the TV's settings: one TV brand can ship several different systems.
The common viewer is app-webos-classic; generated platform copies are build outputs.

## Build the common viewers

```sh
npm ci --prefix platforms
node platforms/build-web.mjs all
node --test app-webos-classic/tests/*.test.js platforms/tests/*.test.mjs
```

Output is build/tv/<target>. Android and Vega have native wrapper build scripts;
Roku has its own runtime. Run their README instructions, then assemble the download
kit with `python3 platforms/package-kit.py`. The assembler includes only real files,
checksums and source/build identifiers. It does not infer hardware test results.
Assembly runs in a fresh temporary directory and preserves the previous kit if
an input or validation fails. The manifest records assembly revision separately
from preview/native provenance; older artifacts without verified build metadata
have an unknown source revision rather than inheriting the assembly checkout.

To publish a new kit, use `bash scripts/deploy-cloudflare.sh --with-local-test-kit`
after assembly. A normal website-only deployment always restores the latest live
kit into fresh staging, preserving its downloads even if the checkout has an old
local kit. Both modes verify all hosted files against the complete archive before
deployment. `--dry-run` may follow `--with-local-test-kit` for a local-kit rehearsal.

## Platform installation

- **Samsung Tizen:** import build/tv/tizen into Tizen Studio as a TV Web Application.
  Create your own Samsung author/distributor certificate profile and sign/package
  it with `tizen package -t wgt -s YOUR_PROFILE -- build/tv/tizen`. The kit's unsigned
  .wgt is a web widget source archive, not a signed, installable store package.
  Enable TV Developer Mode, permit the test computer, then install your signed
  widget with Samsung's tools. Start with Tizen 6.0+ candidates and verify the
  actual firmware/browser. Return closes overlays before the exit confirmation.
  [Samsung setup](https://developer.samsung.com/smarttv/develop/getting-started/quick-start-guide.html)
- **VIDAA / HomeOS:** host the extracted ZIP over HTTPS and use the Hisense/VIDAA
  partner installation route. A desktop preview does not prove firmware behavior.
  [VIDAA developer portal](https://developer.vidaa.com/)
- **VIZIO OS / SmartCast:** hosted browser candidate; deployment requires the vendor
  SDK, partner registration and a provisioned test device. Do not sideload an APK
  onto this OS. [VIZIO content partners](https://www.vizio.com/en/content-partners)
- **Earlier Whale OS:** use its hosted HTML viewer and partner emulator/device route.
  Android-based Whale OS 10 candidates use the Android APK instead; verify OS and
  WebView first. [Whale tools](https://developer.whaletv.com/partnerportal/WhaleEmulator/index.jhtml)
- **Titan OS:** the hosted candidate bundles the public Titan SDK 1.14.0 (Apache-2.0)
  for documented Back keys and native accessibility. Actual vendor bridge/remote/
  lifecycle checks and partner submission are pending.
  [Titan SDK](https://docs.titanos.tv/titan-sdk)
- **TiVo OS with Vewd Core:** the adapter reads runtime VK_* constants for remote
  navigation. Host over HTTPS and confirm the target uses Vewd Core before testing
  or submission. Exit still needs a device pass.
  [Vewd documentation](https://developer.vewd.com/)
- **LG webOS:** use the web IPK with Developer Mode. Native Flutter webOS remains
  a separate build awaiting LG's supported toolchain/app handoff. Existing LG
  physical QA does not establish a new platform's readiness.

Android, Vega and Roku have their own README files beside the platform source.
The kit includes those setup documents for the builds it contains. No signing
credentials, partner-only SDKs or app-store accounts are included.

## Test on each OS

1. Launch and check the artwork's proportions, legibility and source attribution.
2. Right advances; Left returns. Up saves a favorite that survives close/relaunch.
3. Down opens feeds/categories/settings. OK opens the placard; scan the museum QR
   where implemented. Back dismisses overlays before any platform exit.
4. Background and resume. Disconnect/reconnect the network and distinguish cached
   or bundled art from an uncached first launch. Report failures and recovery.
5. Leave the TV's own dimming/screensaver protection enabled. Check real remote
   behavior and unattended use on each device, not just a desktop key simulation.

Report OS, model, firmware, package checksum, steps, expected behavior and result.
Build success, emulator install, visible rendering and physical-device checks are
separate evidence. Roku's initial client has its own parity limits documented in
its README; Apple TV/tvOS and Cast/AirPlay are separate future workstreams.
