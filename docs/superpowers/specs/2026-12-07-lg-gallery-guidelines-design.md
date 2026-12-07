# Follow LG gallery and exit behavior

The owner requested LG's documented behavior for full release. Use the gallery configuration in https://webostv.developer.lge.com/develop/guides/screensaver: screenSaverProperties.preferredType = 3 and useGalleryMode = true in both app manifests. Allow LG's dimming and 30-minute screensaver. Remove hidden-video keepalive and the user-facing keep-awake switch from both clients; old persisted keep_awake values are ignored without losing other preferences.

Classic closes app overlays first, then delegates root Back on TV to webOS.platformBack, allowing the installed OS to choose its system behavior. The desktop web preview retains its custom confirmation and closes directly after confirmation. This avoids duplicate confirmation dialogs. LG's checklist and Back guide differ on OS-specific root behavior, so delegate to the platform rather than infer a version map. Sources: https://webostv.developer.lge.com/develop/guides/back-button and https://webostv.developer.lge.com/distribute/app-self-checklist.

Flutter retains its custom confirmation (permitted by the Back guide for webOS 6+; native target is 26+) and uses Flutter's standard platform exit and locale interfaces, removing the unimplemented private app method channel and keep-awake calls. Verify actual SDK exit/locale behavior on hardware before claiming readiness. LG's official webOS implementations of path_provider and shared_preferences still need integration/build verification for native release; do not claim native packaging is proven.

Approach: platform-owned gallery and TV exit behavior. Bypasses and private display-service calls are excluded by the owner's direction. No catalog, API, deployment, or museum pipeline behavior changes. Keep English/Korean behavior and stored favorites intact.

Update release documents to match the 205-work starter plus rolling feed, actual evidence, and remaining native build/physical-TV testing. The local checklist is working material; LG's official filled checklist is required for submission. No store submission or deployment in this change.

Declare requiredACG as settings.query for the existing Classic locale read, and an empty array for native until plugin integration changes its needs. The LG CLI packaging warning and official ACG map establish this requirement; no new Luna API use is introduced.
