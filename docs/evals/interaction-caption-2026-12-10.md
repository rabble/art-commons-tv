# Artwork caption on interaction — 2026-12-10

Source: `b352ef9`.
Live Worker version: `f6d95d1d-11d1-4c98-b1df-6aed2251a4e4`.

The Classic web gallery now pairs its floating controls with a bottom-left caption containing the artwork title, artist, date and localized collection. Mouse movement, canvas click/touch and explicit Tab navigation reveal it. Next and Previous shortcuts change artwork without revealing hidden overlays; an already visible caption still updates with the image. It shares the controls' four-second inactivity timer and remains visible while the controls are hovered or keyboard-focused. Full dialogs replace the compact caption. The existing location pill is temporarily suppressed while the caption is visible to prevent overlap.

Caption content follows the last successfully loaded image, preserving its details while the next image loads. Clearing the canvas also clears that reference, so recovering from an empty feed cannot show stale details over an unloaded image. Text uses textContent and bounded wrapping; title/artist/collection each allow up to two lines.

Verification:

- 91 Classic tests and 22 Worker tests passed in the isolated checkout; whitespace check passed.
- Independent review approved the final change after reproducing and fixing the empty-feed recovery case.
- Headless Chromium checked 320×568, 768×900, 1280×720, 1920×1080, 3840×2160 and Korean at 1920×1080. All passed pointer/remote/touch reveal, image/title synchronization, shared timeout, hover pinning, full-dialog suppression and location-pill suppression.
- Long metadata fixtures (839-character title and 200-character artist) stayed within viewport and caption bounds at 320, 768 and 1920 widths.
- Live site smoke passed at 320 and 1920 widths and Korean at 1920, including real image loads, remote Next/title changes, touch, timeout and dialog suppression.
- Live HTML, CSS and app.js bytes matched the reviewed build. The published test kit was preserved and validated; release manifest SHA256 remains `acf3cb1f8c0a12dcad0d7bf4045c7b2b85d8b38ad507a37b840c761becc34944`.

The change was committed separately from concurrent museum-source work and deployed from the clean isolated checkout. Flutter and packaged native test-kit binaries are unchanged. No physical TV validation was performed for this web release. Owned test browsers and local server were closed.

Follow-up correction `70c808b` removes automatic overlay reveal on artwork shortcuts. All 92 Classic tests passed, independent review approved, and browser checks verified quiet Next/Previous, pointer reveal, visible-caption synchronization and Tab focus. Live Next/Previous/pointer smoke passed on Worker version `a21b8f9e-a015-4f4b-b782-fda3237240df`.
