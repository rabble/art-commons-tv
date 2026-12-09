# Gallery pointer controls — 2026-12-09

Live web gallery source: `5370cbfeb3d1cf3a1b78950ba50681a8cf54e3c9`.
Cloudflare version: `b1a2d521-91ff-4bb8-b0a8-7568901ea36b`.

The toolbar uses 64px buttons at 1920px viewport width and 128px at 3840px, compared with the previous 42px. Compact windows use 44px targets. A bright fill, gold outline and immediate localized label identify the selected action. Pointer activity synchronizes the Enter target; keyboard input takes over visual selection until the pointer moves again. Pointer movement retains the existing throttle without rebuilding controls each time.

Controls remain visible while hovered or actively keyboard-focused. After leaving in pointer mode, they hide after four seconds and return focus to the gallery. Rebuilding after favorite changes preserves the selected button and updates its pressed state. Narrow artwork placards stack metadata, wrap text and scroll to every action and the source QR.

Verification:

- `node --test app-webos-classic/tests/*.test.js`: 85 passed.
- `node --test cloudflare/tests/`: 22 passed.
- Headless Chromium checked the deployed gallery at 320×700, 768×900, 1280×720, 1920×1080 and 3840×2160, plus Korean at 1920×1080.
- Each viewport passed selection color/label visibility, five-second hover pin, pointed Enter favorite activation, stationary-pointer keyboard selection, Info activation, placard horizontal bounds and reachable Close, and four-second hide after leaving.
- Separate mixed-input check confirmed moving within the formerly hovered Favorite restores pointer focus after keyboard selection moved to Info. Regression was reproduced before fixing it.
- Independent read-only review approved the final source SHA after fixing that input-switching defect.
- Live CSS and JS bytes match the committed files. Website-only deployment restored and validated all 13 existing test-kit artifacts and complete-kit contents. The live release manifest matches staging (SHA256 `acf3cb1f8c0a12dcad0d7bf4045c7b2b85d8b38ad507a37b840c761becc34944`).

Physical TV validation and rebuilt native test-kit packages were not part of this web release. Flutter source is unchanged. An exploratory Flutter test was blocked by the selected Xcode installation's pending license agreement; the scoped Classic and Worker suites both passed. All owned browser contexts and the local test server were closed. Later browser checks used a separate headless browser to avoid interrupting the owner's browser.
