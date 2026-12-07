# Art Commons TV — 100k-Scale Catalog, Pipeline & Cloudflare D1/R2 Design

**Date:** 2026-12-06  
**Status:** Ready for Approval (Builder-Reviewed)  
**Target Repo:** `/Users/rabble/code/explorations/art-tv-webos`

---

## 1. Intent & Why

Scale Art Commons TV from its current 205-artwork starter catalog to **50,000–100,000+ curated CC0 / Public Domain artworks** while preserving:
- **Zero-friction, instant TV boot** from the bundled [starter-catalog.json](file:///Users/rabble/code/explorations/art-tv-webos/shared/catalog/starter-catalog.json) even when offline.
- **Ultra-low nonprofit operating cost on Cloudflare** (R2 zero image egress + Cloudflare Workers + D1 SQLite, staying free at low traffic and ~$5–$10/month at thousands of active TVs).
- **Smooth performance on constrained LG TVs** (webOS 6–25 Chromium 79–87 in `app-webos-classic/` and native `flutter-webos` in `app-flutter/`), without downloading or caching a ~110 MB monolithic JSON file.
- **Strict commons and curation quality**: verified `CC0 1.0` or `Public Domain` works only, full museum attribution + QR source links, and strict wall-worthiness filtering.

---

## 2. Goals, Non-Goals, and Anti-Goals

### Goals
- **Bulk, resumable museum ingestion (`pipeline/`):** Expand the 7 existing connectors (`met`, `nga`, `cma`, `aic`, `rijksmuseum`, `loc`, `nps`) to support bulk open-data CSV/JSON dumps and full cursor/page traversal, backed by a local SQLite checkpoint database so runs can pause and resume safely across 100k+ items.
- **Disk-bounded parallel transcode & fast R2 publishing:** Stream-download originals concurrently with per-host politeness limits, filter/curate, transcode `display.webp` (max 1920px, q84) + `thumb.webp` (480px, q80), optionally prune raw originals immediately after transcode, and bulk-upload to Cloudflare R2 (`art-commons-tv-media`) without spawning `wrangler` per file.
- **Edge-cached media + D1 feed API (`cloudflare/`):** Store full catalog metadata in Cloudflare D1 with indexed random sampling (`rand_key`), serve `/api/manifest`, `/api/feed`, and `/api/artworks` from the Worker, and configure R2 custom-domain/caching so `/art/*` WebP reads bypass unnecessary Worker invocations where possible.
- **Paginated rolling-pool TV clients (`app-webos-classic/` & `app-flutter/`):** Update both clients to boot from the bundled starter catalog, refresh `/api/manifest`, and stream 60-artwork pages from `/api/feed` into a bounded in-memory pool while keeping `TasteEngine`, lookahead preloading, and `Favorites` working smoothly.
- **Backward compatibility:** Keep `/catalog/manifest.json` and `/catalog/artworks-v1.json` serving a valid curated subset on R2 so any un-updated v1 client continues working.

### Non-Goals
- No user accounts, login, cloud sync of taste profiles, or server-side collaborative filtering (taste scoring stays 100% on-device; zero PII).
- No loosening of `CC0 1.0` / `Public Domain` rules or wall-worthiness exclusions (coins, ceramics, furniture, weapons, manuscripts, blurry scans).
- No adding new unvetted image sources outside the 7 institutions in v2 launch (the existing 7 museum/park open-access programs already exceed 100k qualifying works; the pipeline remains extensible if more are added later).
- No redesign of the 10-foot TV UI, remote keymap, or l10n strings beyond what's needed for paginated loading and displaying total/category stats if desired.

### Anti-Goals
- Running `ORDER BY RANDOM()` over 100k D1 rows (scans the full table and exhausts the 5M row-read/day D1 free tier in ~50 requests).
- Storing 100k records in TV `localStorage` (breaks webOS Classic's ~5 MB storage cap) or holding 100k artwork objects in TV RAM.
- Keeping 250+ GB of uncompressed raw museum downloads alongside 44 GB of built WebPs on local disk.
- Proxying or hotlinking museum IIIF URLs directly on TVs (causes museum rate-limits, slow loads, and CORS failures).

---

## 3. Constraints

- **Cloudflare account & limits:** Existing `Divine` account (`wrangler` authenticated, **Workers Paid $5/mo** tier) with R2 bucket `art-commons-tv-media` and live domains `artcommonstv.rabblelabs.com` and `media.artcommonstv.rabblelabs.com`.
  - R2: 10 GB free then $0.015/GB-month (~$0.51/mo for 44 GB at 100k works), $0 egress, 1M Class A writes/month free.
  - D1 (Workers Paid): 5 GB storage, 25B row reads/month, 50M row writes/month included (single-pass 100k+ seeding supported without daily free-tier write throttling).
  - Workers (Workers Paid): 10M requests/month included ($0.30/million after).
- **webOS Classic (`app-webos-classic/`):** Must remain valid **ES2019** (no optional chaining `?.`, nullish coalescing `??`, etc.) for Chromium 79–87 on webOS 6–25, with `localStorage` footprint kept well under 2 MB.
- **Schema compatibility:** Artwork records returned by `/api/feed` must conform to `$defs.artwork` in [shared/catalog/schema.json](file:///Users/rabble/code/explorations/art-tv-webos/shared/catalog/schema.json) so existing validation, placard, QR, mat color, and `TasteEngine` logic work identically.
- **Single-repo synchronization:** [scripts/deploy-cloudflare.sh](file:///Users/rabble/code/explorations/art-tv-webos/scripts/deploy-cloudflare.sh) copies `app-webos-classic/` into `cloudflare/public/app/`, so Classic client updates automatically update the live web gallery at `https://artcommonstv.rabblelabs.com/app/`.

---

## 4. Approaches Considered

| Approach | Summary | Tradeoffs | Decision |
| :--- | :--- | :--- | :--- |
| **1. Cloudflare Worker + D1 Feed API + R2 Media** | Store 100k metadata rows in Cloudflare D1 with `rand_key` indexes; Worker serves `/api/manifest` and `/api/feed` pages; R2 hosts WebPs with $0 egress. | Global random/filtered sampling across all 100k works in tiny 60-item pages; $0 R2 egress; scales to thousands of TVs for ~$5–$10/mo. Adds D1 schema + API client code in both apps. | **Selected** |
| **2. Pure Static Sharded JSON on R2** | Split catalog into ~250 static JSON shards in R2; TV downloads random shards. | Zero DB ops, trivially portable to any static host, but TVs cannot sample globally across all 100k works in one feed without downloading many shards. | Rejected |
| **3. Bunny Edge Scripting + Bunny Database + Bunny Storage** | Host libSQL DB, Deno edge script, and WebPs on Bunny.net. | Multi-region libSQL is cheap (~$1/mo min), but Bunny CDN charges per-GB image egress (~$30–$300+/mo as TV usage grows vs $0 on R2). | Rejected |
| **4. Hybrid IIIF Hotlinking** | Keep R2 only for non-IIIF sources and hotlink museum IIIF URLs directly. | Saves R2 storage (~$0.35/mo saved), but risks museum rate limits, slow TV loads, and missing CORS headers. | Rejected |

---

## 5. System Architecture & Design Decisions

### 5.1 Bulk, Resumable Ingestion & Publishing Pipeline (`pipeline/`)

#### Local Checkpoint State (`pipeline/.cache/pipeline.sqlite`)
Introduce a lightweight SQLite state database (using Python stdlib `sqlite3`) managing the full lifecycle of each artwork `id`:
- `works` table:
  - `id TEXT PRIMARY KEY`, `institution_slug TEXT NOT NULL`, `status TEXT NOT NULL` (`discovered | rejected | curated | transcoded | uploaded | d1_synced | failed`), `raw_json TEXT`, `curated_json TEXT`, `display_sha256 TEXT`, `thumb_sha256 TEXT`, `r2_uploaded INTEGER DEFAULT 0`, `d1_synced INTEGER DEFAULT 0`, `error TEXT`, `updated_at TEXT`.
- Indexes on `(status, institution_slug)` and `(r2_uploaded, d1_synced)`.
- Every pipeline step is idempotent and resumable: interrupted runs pick up cleanly from the last uncommitted batch without re-fetching APIs or re-uploading already-published WebPs.

#### Source Harvesting Strategy (Targeting 50k–100k+ Wall-Worthy Works)
Upgrade connectors in [pipeline/src/commons_pipeline/sources/](file:///Users/rabble/code/explorations/art-tv-webos/pipeline/src/commons_pipeline/sources/) with dedicated bulk/paginated harvesters (keeping existing `fetch_*` signatures intact for tests and small queries):
1. **National Gallery of Art (`nga.py`) — Bulk Open Data CSV:** Download/stream NGA's official public GitHub open-data CSVs (`objects.csv` + `published_images.csv`), join on `objectid`, filter `openaccess == 1` and wall-worthy classifications (`painting`, `print`, `drawing`, `photograph`) before hitting network. Yields ~40k–55k+ candidates with IIIF UUIDs in seconds.
2. **The Metropolitan Museum of Art (`met.py`) — Bulk CSV Pre-Filter + Concurrent Object Fetch:** Download/stream `MetObjects.csv` from `metmuseum/openaccess`, filter locally for `Is Public Domain == True` AND wall-worthy `Classification`/`Object Name`/`Department` (skipping armor, coins, ceramics, textiles, furniture before making any HTTP call), then fetch `/public/collection/v1/objects/{objectID}` concurrently with polite rate limiting (e.g. ~40–60 req/s max across a controlled semaphore, retrying 429/5xx with backoff) to resolve `primaryImage` URLs.
3. **Cleveland Museum of Art (`cleveland.py`) — Bulk Open Access / Full Cursor Pagination:** Support full paginated sweep (`skip` in chunks of 1000 with `cc0=1&has_image=1`) or local CMA Open Access JSON dump ingestion (~35k+ CC0 objects with images).
4. **Art Institute of Chicago (`artic.py`) — Paginated Public Domain Sweep:** Page through `/api/v1/artworks/search` with `query[term][is_public_domain]=true` and artwork-type filters (using `search_after` or paginated queries by department/type to work around Elasticsearch's 10k deep-pagination window cleanly).
5. **Rijksmuseum (`rijksmuseum.py`) — Linked Art Cursor Pagination:** Walk `data.rijksmuseum.nl/search/collection` `next` links across `painting`, `print`, `drawing`, `photograph` with concurrency and local caching of person/visual-item JSONs to avoid redundant fetches.
6. **Library of Congress & NPS (`loc_nps.py`) — Multi-Page Harvesting:** Paginate through LOC (`sp=1..N`) and NPS NPGallery (`Page=1..N`) across a curated list of landscape/park/wildlife queries and deduplicate by `id`.

#### Parallel Processing, Palette Extraction & Disk Pruning
- Add an async/threaded build runner (`commons-pipeline bulk-build` or enhanced `build` with `--state-db`, `--workers`, `--prune-downloads`, `--prune-uploaded`, `--max-per-source`, `--target`):
  - Balanced source quotas (`--max-per-source`, e.g., `20000` default) so early CSV sources (NGA/Met) do not crowd out CMA, AIC, Rijksmuseum, LOC, and NPS.
  - Per-host concurrency semaphores (e.g., 2–4 concurrent downloads per museum domain, higher total parallelism across hosts) + exponential backoff on HTTP 429/503.
  - Run `is_wall_worthy()` on metadata *before* downloading images whenever dimensions/object types are known.
  - Download to temp file -> verify image + check minimum resolution (`>= 1600px` long edge, `>= 500px` short edge, matching `curate.py`) -> `curate_work()` (palette/mood/categories/location) -> `transcode_artwork()` (`display.webp` + `thumb.webp`) -> delete temp download immediately when `--prune-downloads` is enabled.
  - **Streaming WebP cleanup (`--prune-uploaded`):** When building 50k–100k works locally (~44 GB of WebPs), upload in batches (e.g., 500–1,000 artworks per batch) and delete local `display.webp`/`thumb.webp` files after `r2_uploaded = 1` is committed to `pipeline.sqlite`, keeping local disk footprint under ~1–2 GB.
  - **Wikidata enrichment:** Keep `--wikidata` optional/cached in SQLite (`wikidata_cache` table keyed by normalized `raw_location`) so repeated city/park names are looked up at most once instead of 100,000 times.

#### High-Throughput R2 Upload & D1 Sync
- **R2 Upload (`scripts/publish-r2-bulk.py` / `commons-pipeline publish-r2`):**
  - Replace per-file `wrangler r2 object put` subprocesses with direct **S3-compatible concurrent uploads (`boto3` against `https://<account_id>.r2.cloudflarestorage.com`)** when `R2_ACCESS_KEY_ID` and `R2_SECRET_ACCESS_KEY` are provided, or concurrent Cloudflare R2 REST API calls using the authenticated Wrangler OAuth / Cloudflare API token as fallback, updating `r2_uploaded = 1` in `pipeline.sqlite` in batches.
  - Set `Cache-Control: public, max-age=31536000, immutable` and `Content-Type: image/webp` on all `art/*` objects.
  - Also export and upload `catalog/artworks-v1.json` (a curated ~500-work cross-institution sample) + `catalog/manifest.json` for backward compatibility with v1 clients, and regenerate [shared/catalog/starter-catalog.json](file:///Users/rabble/code/explorations/art-tv-webos/shared/catalog/starter-catalog.json) if desired (keeping starter catalog ~200–250 works so app bundles stay small).
- **D1 Sync (`commons-pipeline sync-d1`):**
  - Generate deterministic batched SQL migration/seed files (e.g. 500–1,000 artworks per `.sql` chunk inside `pipeline/.cache/d1-sql/`) containing:
    - Upserts into `artworks` (with deterministic or freshly assigned uniform `rand_key` in `[0, 2147483647]`).
    - Upserts into `artwork_categories` for every `(category_slug, rand_key, artwork_id)` tuple.
    - Final transaction updating `catalog_meta` (`version`, `generated_at`, `total_count`, `counts_by_category`, `counts_by_institution`).
  - Execute batches against remote D1 via `wrangler d1 execute <db_name> --remote --file=...` in a single resumable pass (under Workers Paid 50M writes/mo allowance), marking `d1_synced = 1` in `pipeline.sqlite` after each batch succeeds.

#### Delivery & Verification Scope
- **Phase A (Code + Tests + Smoke Deploy):** Implement and test all pipeline, Cloudflare D1/Worker, and Classic + Flutter TV client changes, then run a live smoke ingest/upload/D1 seed (~1,000–2,000 balanced artworks across all 7 institutions) and verify `artcommonstv.rabblelabs.com` + `media.artcommonstv.rabblelabs.com` end-to-end.
- **Phase B (Full 50k–100k Backfill):** Using the verified resumable streaming runner (`--prune-downloads --prune-uploaded`), ingest, transcode, upload to R2, and sync to D1 up to the target 50k–100k+ catalog size.

---

### 5.2 Cloudflare Worker & D1 Architecture (`cloudflare/`)

#### D1 Schema (`cloudflare/migrations/0001_init.sql`)
```sql
CREATE TABLE IF NOT EXISTS artworks (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  artist TEXT NOT NULL,
  year TEXT NOT NULL,
  medium TEXT NOT NULL,
  source_institution TEXT NOT NULL,
  institution_slug TEXT NOT NULL,
  license TEXT NOT NULL,
  attribution_text TEXT NOT NULL,
  source_url TEXT NOT NULL,
  categories_json TEXT NOT NULL,
  tags_json TEXT NOT NULL,
  aspect_class TEXT NOT NULL,
  width INTEGER NOT NULL,
  height INTEGER NOT NULL,
  dominant_hex TEXT NOT NULL,
  mood TEXT NOT NULL,
  depicted_location_json TEXT,
  image_url TEXT NOT NULL,
  thumb_url TEXT NOT NULL,
  rand_key INTEGER NOT NULL,
  created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_artworks_rand
  ON artworks(rand_key);

CREATE INDEX IF NOT EXISTS idx_artworks_inst_rand
  ON artworks(institution_slug, rand_key);

CREATE TABLE IF NOT EXISTS artwork_categories (
  category_slug TEXT NOT NULL,
  rand_key INTEGER NOT NULL,
  artwork_id TEXT NOT NULL,
  PRIMARY KEY (category_slug, rand_key, artwork_id)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS catalog_meta (
  key TEXT PRIMARY KEY,
  value_json TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
```

#### Indexed Random Sampling (Avoiding Full-Table Scans)
To keep D1 row reads tiny (~60–150 rows per `/api/feed` call instead of 100,000):
- Every artwork gets a uniform integer `rand_key` in `[0, 2147483647]`.
- When `/api/feed` receives `seed` (or generates a random `seed` in `[0, 2147483647]`):
  - **All / `for_you` / `new_to_you`:** Query `SELECT * FROM artworks WHERE rand_key >= ? ORDER BY rand_key ASC LIMIT ?`. If fewer than `limit` rows return (near top of range), wrap around with `WHERE rand_key < ? ORDER BY rand_key ASC LIMIT ?`.
  - **Single institution (`inst:<slug>`):** Query `WHERE institution_slug = ? AND rand_key >= ? ORDER BY rand_key ASC LIMIT ?` (with wrap-around) using `idx_artworks_inst_rand`.
  - **Single category (`cat:<slug>`):** Query `artwork_categories` (`WHERE category_slug = ? AND rand_key >= ? ORDER BY rand_key ASC LIMIT ?`) joined to `artworks` by `PRIMARY KEY` `id`.
  - **Multi-category (`cats:a,b,...`):** Run indexed range slices per selected slug (`ceil(limit / len(cats))` each, deduplicated by `id` in the Worker) using `DB.batch(...)` in one D1 round-trip.
  - **Pagination (`next_cursor`):** Return `next_cursor = last_rand_key + 1` (wrapping modulo `2147483648`) so sequential page fetches walk without repeating items until wrapping the entire ring.

#### Worker API Endpoints (`cloudflare/src/worker.js`)
Expose CORS-enabled JSON endpoints on both `artcommonstv.rabblelabs.com` and `media.artcommonstv.rabblelabs.com`:
- **`GET /api/manifest`**
  - Reads `catalog_meta` (`version`, `generated_at`, `total_count`, `counts_by_category`, `counts_by_institution`).
  - Cached (`Cache-Control: public, max-age=300`).
- **`GET /api/feed`**
  - Query params:
    - `feed`: `for_you` (default) | `new_to_you` | `cat:<slug>` | `cats:<s1,s2,...>` | `inst:<slug>`
    - `limit`: integer `1..120` (default `60`)
    - `seed`: optional integer `0..2147483647` (default random per request)
    - `cursor`: optional integer `0..2147483647` (overrides `seed` when paging)
  - Returns `{ version, total_count, feed, seed, next_cursor, artworks }` where `artworks` items match [shared/catalog/schema.json](file:///Users/rabble/code/explorations/art-tv-webos/shared/catalog/schema.json) `$defs.artwork` (parsing stored JSON columns into `categories`, `tags`, `depicted_location`).
  - `Cache-Control: no-store` when `seed`/`cursor` omitted (fresh random sample), or `public, max-age=60` when explicit `seed`/`cursor` supplied.
- **`GET /api/artworks`**
  - Query param: `ids=id1,id2,...` (max 50 IDs), returning `{ artworks: [...] }` for hydrating favorites or specific records.

#### Media Serving & Worker Routing
- Keep both `artcommonstv.rabblelabs.com` and `media.artcommonstv.rabblelabs.com` bound to `worker.js` in [wrangler.jsonc](file:///Users/rabble/code/explorations/art-tv-webos/cloudflare/wrangler.jsonc) so there is zero DNS cutover risk and existing `GET /` → `catalog/manifest.json` behavior stays intact.
- Use Cloudflare's Cache API (`caches.default`) inside `worker.js` for `/art/*` and `/api/manifest` responses, backed by the Workers Paid 10M req/month allowance. *(Future optional optimization if traffic exceeds 10M req/month: attach `media.artcommonstv.rabblelabs.com` directly as an R2 Custom Domain with Zone Worker routes on `/api/*` so `/art/*` image reads skip Worker invocations altogether.)*

---

### 5.3 TV Clients (`app-webos-classic/` & `app-flutter/`)

#### Shared Feed Architecture
Both clients move from "replace entire catalog once at startup" to a **bounded rolling feed buffer** backed by `/api/manifest` and `/api/feed`:
1. **Boot immediately (0 ms network wait):** Load bundled `starter-catalog.json` (205 works) + any locally saved favorites snapshot. Render immediately.
2. **Background manifest + initial batch:** Fetch `GET /api/manifest` (3s timeout) and `GET /api/feed?feed=<activeFeedId>&limit=60` (5s timeout).
   - On success, populate the in-memory rolling pool (capped at **300 artworks** per active pool; when appending new pages past 300, drop already-seen items from the front of the buffer while keeping currently displayed, history, and lookahead items).
3. **Top-up on consumption / feed switch:**
   - **Feed switch:** When the user switches to a new category selection or institution (`cat:*`, `cats:*`, `inst:*`, `for_you`, `new_to_you`), if the current pool has fewer than 15 eligible unseen items for that feed, immediately show matching items from what's loaded (or starter catalog) while fetching `/api/feed?feed=<activeFeedId>&limit=60` in the background, then top up `upcomingQueue`.
   - **Low-water top-up:** Whenever eligible unseen artworks in the rolling pool for the active feed drop below **20 items**, automatically fetch the next page using `next_cursor` (filtering out already-seen IDs for `new_to_you` and hidden IDs for all feeds) so playback can run continuously for days across all 100k works.
   - **Offline / error fallback:** Never fail or blank the screen if the network drops; continue cycling through the in-memory pool + starter catalog cleanly.

#### Favorites & `localStorage` Bounds
- **`Favorites` snapshot:** Because a favorited artwork from 3 weeks ago may not appear in the current 60-item `/api/feed` page, both clients persist a compact local **favorites snapshot map** (`commons_frame.favorites_snapshot.v1`, storing full `Artwork` objects for favorited IDs, capped at e.g. 500 most recent favorites) alongside `favorite_ids` in `TasteStore` / `localStorage`. On startup, any missing favorite metadata can also be hydrated from `/api/artworks?ids=...` if needed.
- **Stop caching full remote catalog in `localStorage`:** Do **not** store remote `/api/feed` pages as a giant `commons_frame.cached_catalog.v1` blob, or cap cached fallback to at most the latest 1 page (~60 items, ~70 KB).
- **Bound `recent_seen_micros` in `TasteEngine`:** Since a user running a 100k catalog 24/7 could accumulate thousands of seen IDs over months, cap `recent_seen_micros` at the **2,000 most recent entries** (evicting oldest timestamps on persist) so `commons_frame.taste_profile.v1` stays under ~100 KB forever.
- **Shelf metadata:** Store `total_count` and `counts_by_category` / `counts_by_institution` from `/api/manifest` in memory so the Bottom Shelf can optionally display collection size (e.g., in *About the Commons* or category chips) without changing the existing layout structure.

---

## 6. What's Left to the Builder

- Exact batch sizes and concurrency tuning per museum API (`met.py`, `nga.py`, `cleveland.py`, `artic.py`, `rijksmuseum.py`, `loc_nps.py`) based on observed live rate limits during ingestion runs.
- Choice of Python S3 library (`boto3` vs `httpx` R2 REST API) for bulk upload, plus exact CLI flag names/ergonomics for `commons-pipeline` subcommands.
- Exact rolling-pool constants (`PAGE_SIZE = 60`, `MAX_POOL_SIZE = 300`, `LOW_WATER_MARK = 20`) and LRU eviction helper implementation details in JS and Dart.
- Updating `shared/catalog/schema.json` (adding optional definitions for `api_manifest` and `api_feed` payloads) and regenerating `cloudflare/public/app/` via `scripts/deploy-cloudflare.sh`.
- Unit and integration tests covering: bulk connector CSV/cursor parsers, SQLite checkpoint resume behavior, D1 SQL batch generation, Worker `/api/manifest` + `/api/feed` pagination & wrap-around, and both TV clients' rolling-pool top-up, favorites snapshot, and `recent_seen` cap.

* * *

7\. Builder Review Amendments (2026-12-07)
-------------------------------------------

Found during builder review against the live code and live source data. These amend §5 and take precedence where they conflict.

1. **`rand_key` is deterministic and unique.** `rand_key = int.from_bytes(sha256(id)[:4], "big") & 0x7fffffff`; on a collision with a different id already in `pipeline.sqlite`, linear-probe `+1 mod 2^31` and persist the assignment in the state DB (`works.rand_key INTEGER UNIQUE`). D1 enforces `CREATE UNIQUE INDEX idx_artworks_rand ON artworks(rand_key)`. Re-syncs never orphan `artwork_categories` rows, and the `last + 1` cursor can never skip a tied row.
2. **Category rows are replaced, not upserted.** Each artwork sync emits `DELETE FROM artwork_categories WHERE artwork_id = ?` before reinserting, backed by a new `idx_artcat_artwork ON artwork_categories(artwork_id)` index so the delete does not scan the table.
3. **`cats:` paging is a merge, not a split.** The Worker fetches up to `limit` rows **per slug** (≤16 slugs), merges by `rand_key`, dedupes by `id`, takes the first `limit`, and sets `next_cursor = last_taken.rand_key + 1`. The spec's `ceil(limit / n)` per slug cannot produce one correct cursor; it skips or repeats works.
4. **`catalog_meta` is computed by D1 itself.** After every sync, one SQL statement recomputes `total_count`, `counts_by_category`, and `counts_by_institution` with `COUNT(*)`/`json_group_object` over the live tables, so counts are correct after resumed or partial runs.
5. **D1 seed files contain no `BEGIN`/`COMMIT`.** Remote `wrangler d1 execute --file` wraps the import itself.
6. **`/api/*` is routed before the media-host branch.** That branch currently 404s every key outside `art/` and `catalog/`.
7. **Upgraded clients drop the legacy full-catalog cache.** Classic removes `commons_frame.cached_catalog.v1` and `commons_frame.cached_catalog_sha.v1` on boot. Flutter ignores and clears its cached catalog. Feed pages validate **each artwork individually** and drop bad items instead of rejecting the page.
8. **ID continuity.** Bulk connectors keep the existing `slugify_id(prefix, object_id)` scheme (`nga-50724`, `met-436535`, `rijks-sk-a-2344`), so starter-catalog favorites and seen state carry over. The pipeline gets an `import-catalog` command that loads the published `catalog/artworks-v1.json` (205 works already on R2) into the state DB as `uploaded`, so those works are in D1 too.
9. **Starter catalog served from R2 (done).** `shared/catalog/starter-catalog.json` previously hotlinked `upload.wikimedia.org` and museum hosts. It now points at the identical R2 copies (`https://media.artcommonstv.rabblelabs.com/art/<id>/{display,thumb}.webp`; all 410 URLs verified 200 `image/webp`), so both apps' bundles match the D1 rows for the same ids.
10. **AIC needs no deep-pagination workaround.** The plain listing endpoint `GET /api/v1/artworks?page=N&limit=100` pages through all ~133k records (verified at page 1200), so we use it and filter `is_public_domain` locally instead of using `/search`.
11. **Verified bulk source shapes.** NGA joins `published_images.csv.depictstmsobjectid → objects.csv.objectid`, with `viewtype == "primary"` and `openaccess == "1"` on the **image** row (IIIF `uuid`, `width`, `height` come from the image row). `MetObjects.csv` (341 MB via `media.githubusercontent.com`) has `Object ID`, `Is Public Domain`, `Classification`, `Object Name`, `Department`, `Medium`. CMA reports 41,905 `cc0=1&has_image=1` records.
12. **Deploy gate.** Phase A code is built and verified against `wrangler dev` with a local D1. Creating the remote D1 database, `wrangler deploy` (which replaces the Worker serving live TVs and `/app/`), remote seeding, and the Phase B backfill each need an explicit go-ahead from the owner. R2 S3 credentials (`R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_ACCOUNT_ID`) are not in `.env` yet. Until they are added, `publish-r2` falls back to concurrent `wrangler r2 object put`.
13. **`/api/feed` contract details.** `feed=favorites` returns 400 (favorites stay client-side). `new_to_you` is served identically to `for_you`, and clients filter seen IDs. Unknown category/institution slugs return 400. `next_cursor` is always present (wrapping modulo 2^31). An empty catalog returns `artworks: []`.
14. **Source access quirks (verified live 2026-12-07).**
    - `www.artic.edu/iiif` returns a Cloudflare 403 challenge unless the `AIC-User-Agent` header is sent, and refuses widths above 1686 px (`full/1686,` works; `1920,`, `max` and `!1686,1686` do not). The pipeline downloads AIC at `full/1686,` with that header.
    - `loc.gov` challenges every automated client, so LOC is excluded from bulk runs.
    - Rijksmuseum Linked Art needs 3–4 requests per work, about 1 work/s.
15. **Local and remote D1 sync are tracked separately.** `pipeline.sqlite` has `d1_local_synced` alongside `d1_synced` (remote), so a local smoke sync never marks rows as already sent to remote. `sync-d1 --mode local --include-unuploaded` may seed local D1 with works not yet on R2. Remote sync only ever sends `r2_uploaded = 1` works.
16. **Resolved (2026-12-07): LLM category tagging replaces the `landscapes` fallback.** The owner chose to tag with an LLM and confirm accuracy. `commons-pipeline llm-tag` (glm-5.3-vision via LunaRoute) scored 98% primary-correct vs 63% for the rules on a blind-labelled set of 99 bulk works, with 2 wrongly tagged landscapes vs 32 (`docs/evals/llm-tagging-2026-12-07/`). `sync-d1` holds back untagged bulk works. Throughput (~0.19 works/s at 6 workers, about 6 days for 100k) is the remaining Phase B constraint. Original note: `classify_categories` assigns `landscapes` when no rule matches. In the 99-work smoke build, 27 works (27%, all non-NPS) got their category only from this fallback, and most are not landscapes (portraits, genre scenes, religious panels). At 100k this would pollute `cat:landscapes`. The options are to reject unmatched works, to add rules (e.g. portrait/figure/religious) and then reject what remains, or to accept the fallback. The owner decides.
17. **Production launch (2026-12-07).** The owner approved it, and these steps are done:
    - Created D1 `art-commons-tv-catalog` (`d3d15fc2-765d-4c3d-a98c-3320b990f798`, primary region OC, Divine account) and applied `0001_init.sql` remotely.
    - Seeded the 205 curated works already on R2 via `import-catalog` and `sync-d1 --mode remote`.
    - Deployed Worker version `b356cdf9-44ef-42a4-824a-c7dc7ea10ab8`; the previous version, kept for rollback, is `7c02b179-aa18-4352-9c80-ebde271f5ec3`.
    - Verified live: `/api/*` on both hosts, R2 media, the v1 catalog, the site, and `/app/` loading pages from `/api/feed`.
    - Bulk-built works stay out of production until category tagging is fixed (§7.16).
