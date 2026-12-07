'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');

const Feed = require('../js/feed-client.js');
const Catalog = require('../js/catalog.js');

const BASE = 'https://media.example.test';

function createMemoryStorage(initial) {
  const store = Object.assign({}, initial || {});
  return {
    store: store,
    getItem: function (key) {
      return Object.prototype.hasOwnProperty.call(store, key) ? store[key] : null;
    },
    setItem: function (key, value) {
      store[key] = String(value);
    },
    removeItem: function (key) {
      delete store[key];
    },
  };
}

function makeArtwork(id, overrides) {
  return Object.assign(
    {
      id: id,
      title: 'Title ' + id,
      artist: 'Artist ' + id,
      year: '1870',
      medium: 'Oil on canvas',
      source_institution: 'National Gallery of Art',
      institution_slug: 'nga',
      license: 'CC0 1.0',
      attribution_text: 'Attribution ' + id,
      source_url: 'https://www.nga.gov/collection/' + id,
      categories: ['landscapes'],
      tags: ['mountains'],
      aspect_class: 'widescreen',
      width: 1920,
      height: 1080,
      dominant_hex: '#6c6e47',
      mood: 'warm',
      depicted_location: null,
      image_url: BASE + '/art/' + id + '/display.webp',
      thumb_url: BASE + '/art/' + id + '/thumb.webp',
    },
    overrides || {}
  );
}

function makeIds(prefix, n) {
  const out = [];
  for (let i = 0; i < n; i += 1) out.push(prefix + i);
  return out;
}

function jsonResponse(body, status) {
  const code = status || 200;
  return {
    ok: code >= 200 && code < 300,
    status: code,
    text: function () {
      return Promise.resolve(typeof body === 'string' ? body : JSON.stringify(body));
    },
  };
}

function feedBody(ids, nextCursor, overrides) {
  return Object.assign(
    {
      version: 3,
      total_count: 5000,
      feed: 'for_you',
      seed: 1234,
      next_cursor: nextCursor,
      artworks: ids.map(function (id) {
        return makeArtwork(id);
      }),
    },
    overrides || {}
  );
}

function deferred() {
  let resolve;
  let reject;
  const promise = new Promise(function (res, rej) {
    resolve = res;
    reject = rej;
  });
  return { promise: promise, resolve: resolve, reject: reject };
}

test('constants match the frozen contract', function () {
  assert.equal(Feed.PAGE_SIZE, 60);
  assert.equal(Feed.MAX_POOL_SIZE, 300);
  assert.equal(Feed.LOW_WATER_MARK, 20);
  assert.equal(Feed.SNAPSHOT_KEY, 'commons_frame.favorites_snapshot.v1');
  assert.equal(Feed.SNAPSHOT_CAP, 500);
  assert.equal(Feed.RETRY_BACKOFF_MS, 60000);
});

test('apiFeedParam maps client feed ids to API feed params and never requests favorites', function () {
  assert.equal(Feed.apiFeedParam('favorites'), null);
  assert.equal(Feed.apiFeedParam('for_you'), 'for_you');
  assert.equal(Feed.apiFeedParam('new_to_you'), 'new_to_you');
  assert.equal(Feed.apiFeedParam('cat:landscapes'), 'cat:landscapes');
  assert.equal(Feed.apiFeedParam('cats:seascapes,landscapes'), 'cats:landscapes,seascapes');
  assert.equal(Feed.apiFeedParam('cats:landscapes'), 'cat:landscapes');
  assert.equal(Feed.apiFeedParam('cats:b, a ,b'), 'cats:a,b');
  assert.equal(Feed.apiFeedParam('inst:nga'), 'inst:nga');
  assert.equal(Feed.apiFeedParam('cat:'), null);
  assert.equal(Feed.apiFeedParam('cats:'), null);
  assert.equal(Feed.apiFeedParam('inst:'), null);
  assert.equal(Feed.apiFeedParam(''), null);
  assert.equal(Feed.apiFeedParam('bogus'), null);
  assert.equal(Feed.apiFeedParam(null), null);
});

test('buildFeedUrl encodes feed, limit and optional cursor', function () {
  assert.equal(
    Feed.buildFeedUrl(BASE + '/', 'for_you', { limit: 60 }),
    BASE + '/api/feed?feed=for_you&limit=60'
  );
  assert.equal(
    Feed.buildFeedUrl(BASE, 'cats:a,b', { limit: 60, cursor: 42 }),
    BASE + '/api/feed?feed=cats%3Aa%2Cb&limit=60&cursor=42'
  );
  assert.equal(
    Feed.buildFeedUrl(BASE, 'cat:x', { limit: 999, cursor: 0 }),
    BASE + '/api/feed?feed=cat%3Ax&limit=120&cursor=0'
  );
  assert.equal(
    Feed.buildFeedUrl(BASE, 'for_you', { cursor: null }),
    BASE + '/api/feed?feed=for_you&limit=60'
  );
  assert.equal(
    Feed.buildFeedUrl(BASE, 'for_you', { limit: 60, seed: 33554432 }),
    BASE + '/api/feed?feed=for_you&limit=60&seed=33554432'
  );
  // Explicit cursor takes precedence over seed
  assert.equal(
    Feed.buildFeedUrl(BASE, 'for_you', { limit: 60, cursor: 99, seed: 33554432 }),
    BASE + '/api/feed?feed=for_you&limit=60&cursor=99'
  );
  // Bucketed seeds are quantized to 128 ring buckets for Cloudflare edge caching
  assert.equal(Feed.SEED_BUCKETS, 128);
  assert.equal(Feed.pickBucketedSeed(function () { return 0; }), 0);
  assert.equal(Feed.pickBucketedSeed(function () { return 0.5; }), 64 * Feed.SEED_BUCKET_STRIDE);
  assert.equal(Feed.pickBucketedSeed(function () { return 0.999999; }), 127 * Feed.SEED_BUCKET_STRIDE);
});

test('fetchFeedPage drops one malformed artwork and keeps the other 59', async function () {
  const ids = makeIds('nga-', 60);
  const body = feedBody(ids, 777);
  body.artworks[17] = Object.assign({}, body.artworks[17], { license: 'CC BY 4.0' });
  const urls = [];
  const page = await Feed.fetchFeedPage(
    function (url) {
      urls.push(url);
      return Promise.resolve(jsonResponse(body));
    },
    BASE,
    'for_you',
    { limit: 60, timeoutMs: 5000 }
  );
  assert.equal(urls[0], BASE + '/api/feed?feed=for_you&limit=60');
  assert.ok(page);
  assert.equal(page.artworks.length, 59);
  assert.equal(page.nextCursor, 777);
  assert.equal(page.totalCount, 5000);
  assert.ok(page.artworks.every(function (a) { return a.id !== 'nga-17'; }));
});

test('fetchFeedPage returns null on 5xx, HTML bodies, rejects, bad shapes, and timeouts', async function () {
  const cases = [
    function () { return Promise.resolve(jsonResponse({ error: 'boom' }, 503)); },
    function () { return Promise.resolve(jsonResponse('<html>Bad gateway</html>')); },
    function () { return Promise.reject(new Error('offline')); },
    function () { return Promise.resolve(jsonResponse({ artworks: 'nope' })); },
    function () { return new Promise(function () {}); },
  ];
  for (const fetchImpl of cases) {
    const page = await Feed.fetchFeedPage(fetchImpl, BASE, 'for_you', { limit: 60, timeoutMs: 20 });
    assert.equal(page, null);
  }
});

test('fetchManifest returns parsed manifest or null on failure', async function () {
  const manifest = await Feed.fetchManifest(
    function (url) {
      assert.equal(url, BASE + '/api/manifest');
      return Promise.resolve(
        jsonResponse({
          api_version: 2,
          version: 9,
          generated_at: '2026-12-07T00:00:00Z',
          total_count: 81234,
          counts_by_category: { landscapes: 9000 },
          counts_by_institution: { nga: 40000 },
        })
      );
    },
    BASE,
    3000
  );
  assert.equal(manifest.total_count, 81234);
  assert.equal(manifest.counts_by_category.landscapes, 9000);
  assert.equal(manifest.counts_by_institution.nga, 40000);

  assert.equal(
    await Feed.fetchManifest(function () { return Promise.reject(new Error('x')); }, BASE, 3000),
    null
  );
  assert.equal(
    await Feed.fetchManifest(function () { return Promise.resolve(jsonResponse('<html>')); }, BASE, 3000),
    null
  );
  assert.equal(
    await Feed.fetchManifest(function () { return Promise.resolve(jsonResponse({ api_version: 2 })); }, BASE, 3000),
    null
  );
});

test('mergeIntoPool dedupes, drops hidden incoming works, and appends new works', function () {
  const pool = [makeArtwork('a'), makeArtwork('b')];
  const originalA = pool[0];
  const merged = Feed.mergeIntoPool(
    pool,
    [makeArtwork('a'), makeArtwork('c'), makeArtwork('h'), makeArtwork('d')],
    {
      isProtected: function () { return false; },
      isHidden: function (id) { return id === 'h'; },
      hasSeen: function () { return false; },
      maxSize: 300,
    }
  );
  assert.notEqual(merged, pool);
  assert.deepEqual(merged.map(function (a) { return a.id; }), ['a', 'b', 'c', 'd']);
  assert.equal(merged[0], originalA);
});

test('mergeIntoPool over 300 evicts seen unprotected first, oldest first, and never protected', function () {
  const pool = makeIds('p', 300).map(function (id) { return makeArtwork(id); });
  const incoming = makeIds('n', 60).map(function (id) { return makeArtwork(id); });
  // Protected: current (p0), history (p1..p9), queue (p10..p12), favorite (p13)
  const protectedIds = new Set(makeIds('p', 14));
  // Everything protected is also seen; p14..p39 are seen and unprotected (26 works)
  const seenIds = new Set(makeIds('p', 40));
  const merged = Feed.mergeIntoPool(pool, incoming, {
    isProtected: function (id) { return protectedIds.has(id); },
    isHidden: function () { return false; },
    hasSeen: function (id) { return seenIds.has(id); },
    maxSize: 300,
  });
  assert.equal(merged.length, 300);
  const mergedIds = new Set(merged.map(function (a) { return a.id; }));
  protectedIds.forEach(function (id) { assert.ok(mergedIds.has(id), 'protected ' + id + ' evicted'); });
  // All 26 seen+unprotected are evicted first
  for (let i = 14; i < 40; i += 1) assert.ok(!mergedIds.has('p' + i), 'p' + i + ' should be evicted');
  // Then 34 oldest unseen unprotected (p40..p73)
  for (let i = 40; i < 74; i += 1) assert.ok(!mergedIds.has('p' + i), 'p' + i + ' should be evicted');
  assert.ok(mergedIds.has('p74'));
  incoming.forEach(function (a) { assert.ok(mergedIds.has(a.id)); });
});

test('mergeIntoPool never evicts protected works even when protected alone exceed maxSize', function () {
  const pool = makeIds('fav', 350).map(function (id) { return makeArtwork(id); });
  pool.push(makeArtwork('old-unprotected'));
  const incoming = makeIds('n', 60).map(function (id) { return makeArtwork(id); });
  const merged = Feed.mergeIntoPool(pool, incoming, {
    isProtected: function (id) { return id.indexOf('fav') === 0; },
    isHidden: function () { return false; },
    hasSeen: function () { return false; },
    maxSize: 300,
  });
  const mergedIds = new Set(merged.map(function (a) { return a.id; }));
  for (let i = 0; i < 350; i += 1) assert.ok(mergedIds.has('fav' + i));
  assert.ok(!mergedIds.has('old-unprotected'));
  // A freshly fetched page always survives its own merge
  incoming.forEach(function (a) { assert.ok(mergedIds.has(a.id)); });
});

test('favorites snapshot round-trips, drops invalid entries, and caps at 500 keeping most recent', function () {
  const storage = createMemoryStorage();
  assert.deepEqual(Feed.readFavoritesSnapshot(storage), []);
  const arts = makeIds('f', 520).map(function (id) { return makeArtwork(id); });
  Feed.writeFavoritesSnapshot(storage, arts);
  const read = Feed.readFavoritesSnapshot(storage);
  assert.equal(read.length, 500);
  assert.equal(read[0].id, 'f20');
  assert.equal(read[499].id, 'f519');

  const corrupt = createMemoryStorage({ 'commons_frame.favorites_snapshot.v1': '<<<' });
  assert.deepEqual(Feed.readFavoritesSnapshot(corrupt), []);

  const mixed = createMemoryStorage({
    'commons_frame.favorites_snapshot.v1': JSON.stringify([makeArtwork('ok'), { id: 'bad' }]),
  });
  assert.deepEqual(Feed.readFavoritesSnapshot(mixed).map(function (a) { return a.id; }), ['ok']);

  const throwing = {
    getItem: function () { throw new Error('denied'); },
    setItem: function () { throw new Error('quota'); },
  };
  assert.deepEqual(Feed.readFavoritesSnapshot(throwing), []);
  Feed.writeFavoritesSnapshot(throwing, arts);
});

function makeEngine(opts) {
  const seen = (opts && opts.seen) || new Set();
  const hidden = (opts && opts.hidden) || new Set();
  return {
    hasSeen: function (id) { return seen.has(id); },
    isHidden: function (id) { return hidden.has(id); },
    isFavorite: function () { return false; },
  };
}

function makeController(fetchImpl, overrides) {
  const ctx = {
    pool: [],
    feedId: 'for_you',
    nowMs: 1000000,
    changes: 0,
  };
  const options = Object.assign(
    {
      fetchImpl: fetchImpl,
      base: BASE,
      getFeedId: function () { return ctx.feedId; },
      getPool: function () { return ctx.pool; },
      setPool: function (p) { ctx.pool = p; },
      engine: makeEngine(),
      isProtected: function () { return false; },
      now: function () { return ctx.nowMs; },
      onPoolChanged: function () { ctx.changes += 1; },
    },
    overrides || {}
  );
  ctx.controller = Feed.createFeedController(options);
  return ctx;
}

test('controller never issues two concurrent fetches', async function () {
  const pending = deferred();
  let calls = 0;
  const ctx = makeController(function () {
    calls += 1;
    return pending.promise;
  });
  const p1 = ctx.controller.maybeTopUp();
  const p2 = ctx.controller.maybeTopUp();
  ctx.controller.maybeTopUp({ force: true });
  assert.equal(calls, 1);
  pending.resolve(jsonResponse(feedBody(makeIds('w', 60), 100)));
  await p1;
  await p2;
  assert.equal(ctx.pool.length, 60);
  assert.equal(ctx.changes, 1);
});

test('controller pages with next_cursor, sends bucketed seed on first page, and resets cursor on feed change', async function () {
  const urls = [];
  let n = 0;
  const ctx = makeController(function (url) {
    urls.push(url);
    n += 1;
    return Promise.resolve(jsonResponse(feedBody(makeIds('w' + n + '-', 60), 500 + n)));
  }, {
    random: function () { return 0.25; },
  });
  const expectedSeed = 32 * Feed.SEED_BUCKET_STRIDE;
  await ctx.controller.maybeTopUp({ force: true });
  await ctx.controller.maybeTopUp({ force: true });
  ctx.feedId = 'cats:seascapes,landscapes';
  await ctx.controller.maybeTopUp({ force: true });
  await ctx.controller.maybeTopUp({ force: true });
  assert.deepEqual(urls, [
    BASE + '/api/feed?feed=for_you&limit=60&seed=' + expectedSeed,
    BASE + '/api/feed?feed=for_you&limit=60&cursor=501',
    BASE + '/api/feed?feed=cats%3Alandscapes%2Cseascapes&limit=60&seed=' + expectedSeed,
    BASE + '/api/feed?feed=cats%3Alandscapes%2Cseascapes&limit=60&cursor=503',
  ]);
});

test('controller only tops up below the low-water mark unless forced', async function () {
  let calls = 0;
  const ctx = makeController(function () {
    calls += 1;
    return Promise.resolve(jsonResponse(feedBody(makeIds('x' + calls + '-', 60), 1)));
  });
  ctx.pool = makeIds('u', 25).map(function (id) { return makeArtwork(id); });
  assert.equal(ctx.controller.countEligible(), 25);
  assert.equal(await ctx.controller.maybeTopUp(), false);
  assert.equal(calls, 0);
  ctx.pool = ctx.pool.slice(0, 19);
  assert.equal(await ctx.controller.maybeTopUp(), true);
  assert.equal(calls, 1);
});

test('countEligible excludes hidden, seen, and non-matching works', function () {
  const ctx = makeController(function () {}, {
    engine: makeEngine({ seen: new Set(['s']), hidden: new Set(['h']) }),
  });
  ctx.pool = [
    makeArtwork('s'),
    makeArtwork('h'),
    makeArtwork('ok'),
    makeArtwork('sea', { categories: ['seascapes'] }),
    makeArtwork('met', { institution_slug: 'met' }),
  ];
  assert.equal(ctx.controller.countEligible(), 3);
  ctx.feedId = 'cat:seascapes';
  assert.equal(ctx.controller.countEligible(), 1);
  ctx.feedId = 'inst:met';
  assert.equal(ctx.controller.countEligible(), 1);
  ctx.feedId = 'cats:landscapes,seascapes';
  assert.equal(ctx.controller.countEligible(), 3);
});

test('controller backs off 60 s after a failure, then retries', async function () {
  let calls = 0;
  let fail = true;
  const ctx = makeController(function () {
    calls += 1;
    if (fail) return Promise.resolve(jsonResponse('<html>502</html>', 502));
    return Promise.resolve(jsonResponse(feedBody(makeIds('ok', 60), 9)));
  });
  assert.equal(await ctx.controller.maybeTopUp(), false);
  assert.equal(calls, 1);
  ctx.nowMs += 30000;
  assert.equal(await ctx.controller.maybeTopUp(), false);
  assert.equal(await ctx.controller.maybeTopUp({ force: true }), false);
  assert.equal(calls, 1);
  ctx.nowMs += 30001;
  fail = false;
  assert.equal(await ctx.controller.maybeTopUp(), true);
  assert.equal(calls, 2);
  assert.equal(ctx.pool.length, 60);
});

test('controller arms a single retry timer only after a failed fetch', async function () {
  const timers = [];
  const ctx = makeController(
    function () { return Promise.reject(new Error('offline')); },
    {
      setTimer: function (fn, ms) {
        timers.push({ fn: fn, ms: ms });
        return timers.length;
      },
    }
  );
  await ctx.controller.maybeTopUp();
  await ctx.controller.maybeTopUp();
  assert.equal(timers.length, 1);
  assert.ok(timers[0].ms >= 60000);
});

test('controller backs off when a successful page adds no new eligible works', async function () {
  let calls = 0;
  const ids = makeIds('tiny', 10);
  const ctx = makeController(function () {
    calls += 1;
    return Promise.resolve(jsonResponse(feedBody(ids, 5)));
  });
  assert.equal(await ctx.controller.maybeTopUp(), true);
  assert.equal(calls, 1);
  // Same 10 works again: no gain -> backoff
  assert.equal(await ctx.controller.maybeTopUp(), true);
  assert.equal(calls, 2);
  assert.equal(await ctx.controller.maybeTopUp(), false);
  assert.equal(calls, 2);
  ctx.nowMs += 60001;
  await ctx.controller.maybeTopUp();
  assert.equal(calls, 3);
});

test('controller is a no-op for favorites, empty base, or missing fetch', async function () {
  let calls = 0;
  const fetchImpl = function () {
    calls += 1;
    return Promise.resolve(jsonResponse(feedBody(['a'], 1)));
  };
  const fav = makeController(fetchImpl);
  fav.feedId = 'favorites';
  assert.equal(await fav.controller.maybeTopUp({ force: true }), false);
  const noBase = makeController(fetchImpl, { base: '' });
  assert.equal(await noBase.controller.maybeTopUp({ force: true }), false);
  assert.equal(await noBase.controller.start(), null);
  const noFetch = makeController(null);
  assert.equal(await noFetch.controller.maybeTopUp({ force: true }), false);
  assert.equal(calls, 0);
});

test('feed change during an in-flight request does not apply the stale cursor and re-tops up the new feed', async function () {
  const urls = [];
  const first = deferred();
  let n = 0;
  const ctx = makeController(function (url) {
    urls.push(url);
    n += 1;
    if (n === 1) return first.promise;
    return Promise.resolve(jsonResponse(feedBody(makeIds('s' + n + '-', 60), 900 + n)));
  }, {
    random: function () { return 0; },
  });
  const p = ctx.controller.maybeTopUp({ force: true });
  ctx.feedId = 'cat:seascapes';
  first.resolve(jsonResponse(feedBody(makeIds('old', 60), 111)));
  await p;
  await new Promise(function (r) { setTimeout(r, 0); });
  await ctx.controller.idle();
  assert.equal(urls.length, 2);
  assert.equal(urls[1], BASE + '/api/feed?feed=cat%3Aseascapes&limit=60&seed=0');
  await ctx.controller.maybeTopUp({ force: true });
  assert.equal(urls[2], BASE + '/api/feed?feed=cat%3Aseascapes&limit=60&cursor=902');
});

test('start fetches manifest and forces the first page even when the pool is full of unseen works', async function () {
  const urls = [];
  const ctx = makeController(function (url) {
    urls.push(url);
    if (url.indexOf('/api/manifest') !== -1) {
      return Promise.resolve(
        jsonResponse({
          api_version: 2,
          version: 4,
          generated_at: '',
          total_count: 80000,
          counts_by_category: {},
          counts_by_institution: {},
        })
      );
    }
    return Promise.resolve(jsonResponse(feedBody(makeIds('fresh', 60), 3)));
  });
  ctx.pool = makeIds('starter', 205).map(function (id) { return makeArtwork(id); });
  const manifest = await ctx.controller.start();
  await ctx.controller.idle();
  assert.equal(manifest.total_count, 80000);
  assert.equal(ctx.controller.getManifest().total_count, 80000);
  assert.ok(urls.some(function (u) { return u.indexOf('/api/feed?feed=for_you&limit=60') !== -1; }));
  assert.equal(ctx.pool.length, 265);
});

test('clearLegacyCache removes both legacy keys and leaves others', function () {
  const storage = createMemoryStorage({
    'commons_frame.cached_catalog.v1': '{"big":"blob"}',
    'commons_frame.cached_catalog_sha.v1': 'abc',
    'commons_frame.taste_profile.v1': '{}',
  });
  Catalog.clearLegacyCache(storage);
  assert.equal(storage.getItem('commons_frame.cached_catalog.v1'), null);
  assert.equal(storage.getItem('commons_frame.cached_catalog_sha.v1'), null);
  assert.equal(storage.getItem('commons_frame.taste_profile.v1'), '{}');
  Catalog.clearLegacyCache(null);
  Catalog.clearLegacyCache({ removeItem: function () { throw new Error('denied'); } });
  const initial = Catalog.loadInitialCatalog({ cdnBaseUrl: BASE, storage: storage });
  assert.equal(initial.source, 'bundled');
});

test('zero-gain backoff applies only to that feed, not the next one', async function () {
  const urls = [];
  const ctx = makeController(function (url) {
    urls.push(url);
    return Promise.resolve(jsonResponse(feedBody(makeIds('same', 5), 1)));
  }, {
    random: function () { return 0; },
  });
  await ctx.controller.maybeTopUp();
  await ctx.controller.maybeTopUp();
  assert.equal(urls.length, 2);
  assert.equal(await ctx.controller.maybeTopUp(), false);
  ctx.feedId = 'cat:seascapes';
  assert.equal(await ctx.controller.maybeTopUp(), true);
  assert.equal(urls.length, 3);
  assert.equal(urls[2], BASE + '/api/feed?feed=cat%3Aseascapes&limit=60&seed=0');
});

test('consecutive failures grow the backoff and success resets it', async function () {
  let calls = 0;
  let fail = true;
  const timers = [];
  const ctx = makeController(
    function () {
      calls += 1;
      if (fail) return Promise.reject(new Error('down'));
      return Promise.resolve(jsonResponse(feedBody(makeIds('back' + calls + '-', 60), 1)));
    },
    { setTimer: function (fn, ms) { timers.push(ms); return timers.length; } }
  );
  await ctx.controller.maybeTopUp();
  assert.equal(timers[0], 61000);
  ctx.nowMs += 60001;
  await ctx.controller.maybeTopUp();
  assert.equal(calls, 2);
  // Second consecutive failure: 120 s. A timer is already armed, so no second timer.
  ctx.nowMs += 60001;
  assert.equal(await ctx.controller.maybeTopUp(), false);
  assert.equal(calls, 2);
  ctx.nowMs += 60000;
  fail = false;
  assert.equal(await ctx.controller.maybeTopUp(), true);
  assert.equal(calls, 3);
  fail = true;
  ctx.pool = [];
  await ctx.controller.maybeTopUp();
  ctx.nowMs += 60001;
  await ctx.controller.maybeTopUp();
  assert.equal(calls, 5, 'backoff reset to 60 s after a success');
});

test('a real /api/feed page from the pipeline + wrangler dev passes per-item validation intact', async function () {
  // Captured from `wrangler dev` + local D1 seeded by the bulk pipeline (shared/catalog/fixtures).
  const fixture = require('../../shared/catalog/fixtures/api-feed-page.json');
  const page = await Feed.fetchFeedPage(
    function () {
      return Promise.resolve(jsonResponse(fixture));
    },
    BASE,
    'for_you',
    { limit: 120, timeoutMs: 5000 }
  );
  assert.ok(page);
  assert.equal(page.artworks.length, fixture.artworks.length);
  assert.equal(page.nextCursor, fixture.next_cursor);
});

// Resolves to 'pending' if `promise` has not settled after a few macrotask turns, so a
// regression that never settles fails the assertion instead of hanging the suite.
function settleState(promise) {
  let state = 'pending';
  promise.then(
    function (v) { state = { value: v }; },
    function (e) { state = { error: e }; }
  );
  return new Promise(function (resolve) {
    let turns = 0;
    (function spin() {
      if (state !== 'pending' || turns >= 5) return resolve(state);
      turns += 1;
      setImmediate(spin);
    })();
  });
}

function stalledBodyResponse() {
  return {
    ok: true,
    status: 200,
    text: function () { return new Promise(function () {}); },
  };
}

test('fetchJsonWithTimeout times out a response whose body never arrives and aborts it', async function (t) {
  t.mock.timers.enable({ apis: ['setTimeout'] });
  let signal = null;
  const p = Catalog.fetchJsonWithTimeout(function (url, opts) {
    signal = opts && opts.signal;
    return Promise.resolve(stalledBodyResponse());
  }, BASE + '/api/feed', 250);
  assert.equal(await settleState(p), 'pending');
  t.mock.timers.tick(250);
  const state = await settleState(p);
  assert.notEqual(state, 'pending', 'stalled body must reject after timeoutMs');
  assert.ok(state.error instanceof Error);
  assert.match(state.error.message, /timed out/);
  assert.ok(signal && signal.aborted, 'request is aborted on timeout');
});

test('fetchJsonWithTimeout settles once: a body arriving after the timeout is ignored', async function (t) {
  t.mock.timers.enable({ apis: ['setTimeout'] });
  const body = deferred();
  const p = Catalog.fetchJsonWithTimeout(function () {
    return Promise.resolve({ ok: true, status: 200, text: function () { return body.promise; } });
  }, BASE + '/api/feed', 100);
  // Headers arrived; the body is still in flight when the timeout fires.
  assert.equal(await settleState(p), 'pending');
  t.mock.timers.tick(100);
  body.resolve(JSON.stringify({ artworks: [] }));
  const state = await settleState(p);
  assert.ok(state.error && /timed out/.test(state.error.message));
});

test('fetchJsonWithTimeout clears its timer after a body is read, parsed, or fails', async function (t) {
  const armed = [];
  const cleared = new Set();
  const realSetTimeout = globalThis.setTimeout;
  const realClearTimeout = globalThis.clearTimeout;
  t.mock.method(globalThis, 'setTimeout', function (fn, ms) {
    const id = realSetTimeout(fn, ms);
    if (ms === 4321) armed.push(id);
    return id;
  });
  t.mock.method(globalThis, 'clearTimeout', function (id) {
    cleared.add(id);
    return realClearTimeout(id);
  });
  const ok = await Catalog.fetchJsonWithTimeout(function () {
    return Promise.resolve(jsonResponse({ a: 1 }));
  }, BASE + '/x', 4321);
  assert.deepEqual(ok, { a: 1 });
  const bad = await settleState(Catalog.fetchJsonWithTimeout(function () {
    return Promise.resolve(jsonResponse('<html>nope</html>'));
  }, BASE + '/x', 4321));
  assert.ok(bad.error instanceof SyntaxError);
  const http = await settleState(Catalog.fetchJsonWithTimeout(function () {
    return Promise.resolve(jsonResponse({}, 503));
  }, BASE + '/x', 4321));
  assert.match(http.error.message, /503/);
  const offline = await settleState(Catalog.fetchJsonWithTimeout(function () {
    return Promise.reject(new Error('offline'));
  }, BASE + '/x', 4321));
  assert.match(offline.error.message, /offline/);
  assert.equal(armed.length, 4);
  armed.forEach(function (id) { assert.ok(cleared.has(id), 'timeout timer was cleared'); });
});

test('a stalled /api/feed body times out, backs off, and the controller can fetch again', async function (t) {
  t.mock.timers.enable({ apis: ['setTimeout'] });
  let calls = 0;
  let stall = true;
  const signals = [];
  const retryTimers = [];
  const ctx = makeController(function (url, opts) {
    calls += 1;
    signals.push(opts && opts.signal);
    if (stall) return Promise.resolve(stalledBodyResponse());
    return Promise.resolve(jsonResponse(feedBody(makeIds('ok', 60), 9)));
  }, {
    setTimer: function (fn, ms) { retryTimers.push({ fn: fn, ms: ms }); return retryTimers.length; },
  });
  const first = ctx.controller.maybeTopUp();
  assert.equal(await settleState(first), 'pending');
  t.mock.timers.tick(Feed.FEED_TIMEOUT_MS);
  const state = await settleState(first);
  assert.notEqual(state, 'pending', 'in-flight request must settle after FEED_TIMEOUT_MS');
  assert.equal(state.value, false);
  assert.ok(signals[0] && signals[0].aborted);
  assert.deepEqual(retryTimers.map(function (r) { return r.ms; }), [61000]);

  // Inside the failure backoff window: no new fetch.
  ctx.nowMs += 30000;
  assert.equal(await ctx.controller.maybeTopUp({ force: true }), false);
  assert.equal(calls, 1);

  // After the 60 s backoff the armed retry fires and the controller is no longer stuck in-flight.
  ctx.nowMs += 31000;
  stall = false;
  retryTimers[0].fn();
  assert.equal(calls, 2);
  assert.equal(await ctx.controller.idle(), true);
  assert.equal(ctx.pool.length, 60);
});
