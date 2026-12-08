# Art Commons TV for Roku

A native SceneGraph gallery for the Art Commons TV team test kit. The gallery opens
on The Great Wave, then rotates through the collection every minute by default. It
targets Roku OS 9.4 and later, where [SceneGraph Poster supports WebP](https://developer.roku.com/dev/docs/poster).
The package includes the shared 203-work starter catalog and 20 display-sized
copies across all 16 categories for viewing without a connection. The live feed
runs in a background Task, adds up to 80 works per active feed, and uses the same
public Art Commons TV API as the web gallery.

## Build and sideload

Run from the repository root with Node.js, npm, and Python 3.

```sh
./scripts/build-roku-tv.sh
```

The script installs the locked compiler and interpreter, runs the BrightScript
fixtures, compiles the SceneGraph app, and verifies
`dist/tv/art-commons-tv-roku.zip`. The ZIP is ready for the Development
Application Installer. Follow [Roku's developer-mode and sideload instructions](https://developer.roku.com/dev/docs/developer-setup).
On an account with access, [Roku Cloud Emulator](https://developer.roku.com/dev/docs/rce)
also accepts the ZIP. Roku uses a separate signed package for the Streaming Store.
[Roku packaging guide](https://developer.roku.com/dev/docs/packaging-channels).

## Remote controls

| Button | Action |
| --- | --- |
| Left or Rewind | Previous artwork |
| Right or Fast Forward | Next artwork |
| OK | Open the artwork placard |
| Up | Add or remove the current artwork in Favorites |
| Down | Open the gallery menu with For You, Favorites, Categories, Rotation Interval, and Language |
| Play/Pause | Pause rotation or resume the last interval. After a paused relaunch, this resumes at one minute |
| Back | Go back one menu level, close an overlay, or let Roku exit from the gallery |

The placard shows the artwork title, artist, year, medium, collection, location
when provided, license, and the museum record URL. Favorites, rotation interval,
and English/Korean language preference stay in the local Roku registry. Favorites
hold up to 40 works, subject to the registry storage budget. Offline Favorites
can display works whose image is in the package. Choose **Retry** when the gallery
menu offers it to recheck connectivity.

The Roku app uses one category at a time and a dark mat. The Classic viewer also
offers museum filters, mixed categories, QR codes, additional frame styles, and
personalization. Roku manages the device screensaver.

## Verification and device checks

Build verification covers BrightScript and component compilation, archive layout
and references, the shared catalog and translations, and the packaged images.
The interpreter exercises catalog validation, deduplication and bounds, offline
and category filtering, paging, favorite/settings serialization, navigation, and
Back routing. RokuOS installation, rendering, image decoding, remote focus, and
registry persistence still need a Roku device or Cloud Emulator session. A
physical device is needed to check the remote and screensaver behavior.

1. Sideload on Roku OS 9.4 or later. Check the startup artwork, proportions of
   landscape and portrait works, and the next artwork after one minute.
2. Use Left and Right, open the placard, then check Back from the placard and from
   a category submenu. Verify that root Back returns to Roku Home.
3. Save two favorites, change the interval, switch to Korean, and relaunch. Check
   the rendered glyphs and that the preferences and favorites return.
4. Relaunch with networking disconnected. Browse several categories and verify
   that packaged art still rotates. Restore networking and verify that live
   artwork appears. Check the Roku screensaver with the gallery idle.

## Asset provenance

The offline JPEGs are aspect-preserving derivatives of the display URLs in
`shared/catalog/starter-catalog.json`. Their filenames correspond to the catalog
artwork IDs, where source institution URLs and licenses are recorded. Icons and
splash images are resized from the repository's LG store assets.

The package includes a regular-weight TrueType subset of Noto Sans KR, built with
FontTools 4.61.1 for Hangul and Latin UI text. Its SIL Open Font License is included
in the archive. [Upstream source snapshot](https://github.com/google/fonts/tree/b38c5c93af322c45f633e17ac440ec1e6c94d489/ofl/notosanskr).
