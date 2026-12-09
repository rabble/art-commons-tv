# Premature gallery repeats — 2026-12-09

The live manifest reported 4,792 works. Manifest and feed requests returned HTTP 200. The defect was in local selection: the 40% recency cooldown allowed previously seen, high-affinity works to outrank unseen candidates. Because unseen candidates remained in the pool, the feed controller did not reach its low-water mark and fetch more pages.

Reproductions before the fix:

- Real starter catalog and production taste engine: repeat at selection 86, with 118 unseen works remaining out of 203.
- Controller/engine integration with paginated responses: repeat at display 108.
- Delayed API page: already-seen lookahead picks remained queued after a fresh unseen work arrived.

The chooser now ranks and explores unseen candidates first in normal feeds. Once the matching pool is exhausted, the existing cooldown allows finite/offline collections to continue rotating. Queue eligibility rechecks newly available unseen candidates, so preloaded repeats yield to fresh arrivals. Previous remains an explicit history action. Hidden, collection and display-fit filtering remain in force.

Validated source: `b058e6e` in the isolated worktree; root commit `9ceede6` has the identical Git tree (`06be4f4be87e705901996def9ad8b3935bd5b4f1`). The change was integrated by applying and staging only its patch, preserving concurrent, unstaged museum-source work. Deployment ran from the clean, reviewed worktree.

Verification:

- All 88 Classic tests and 22 Worker tests passed in the isolated checkout.
- The integration regression recorded 600 unique loaded artwork URLs and at least six feed pages.
- Independent read-only review approved the fix, including filtering, offline recycling, delayed arrivals and Previous behavior.
- Headless Chromium on the deployed viewer recorded 400 distinct artwork IDs, fetched five live API pages, and received only HTTP 200 API responses. This accelerated state test used deterministic SVG image responses; metadata, selection, paging and image-load handling were real production code.
- A separate unmodified live browser smoke loaded five distinct real artwork images successfully.
- Live `app.js` and `taste-engine.js` bytes matched the reviewed build. The existing 13-artifact test kit was restored and validated; its release manifest SHA256 remains `acf3cb1f8c0a12dcad0d7bf4045c7b2b85d8b38ad507a37b840c761becc34944`.

Cloudflare version: `625f2c67-dbdb-4fcd-b9bc-09519c967041`.

Seen history remains bounded to the latest 2,000 works; this change does not promise a permanent never-repeat history over the entire catalog. A narrow collection can repeat after its unseen matching works are exhausted. Flutter and packaged native test-kit binaries were not updated. Owned test browsers and the local server were closed.
