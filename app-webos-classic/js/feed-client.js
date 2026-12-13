/* ES2019 UMD rolling-pool feed client for the /api/manifest + /api/feed Worker API. */
(function (root, factory) {
  'use strict';
  var catalogApi = null;
  if (typeof module !== 'undefined' && module.exports && typeof require === 'function') {
    catalogApi = require('./catalog.js');
  }
  var api = factory(function () {
    return catalogApi || (root ? root.CommonsCatalog : null) || null;
  });
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  }
  if (root) {
    root.CommonsFeed = api;
  }
})(typeof window !== 'undefined' ? window : globalThis, function (getCatalogApi) {
  'use strict';

  var PAGE_SIZE = 60;
  var MAX_POOL_SIZE = 300;
  var LOW_WATER_MARK = 20;
  var MAX_FEED_LIMIT = 120;
  var RING_SIZE = 2147483648;
  var SEED_BUCKETS = 128;
  var SEED_BUCKET_STRIDE = 16777216; // RING_SIZE / SEED_BUCKETS (2^24)
  var SNAPSHOT_KEY = 'commons_frame.favorites_snapshot.v1';
  var SNAPSHOT_CAP = 500;
  var MANIFEST_TIMEOUT_MS = 3000;
  var FEED_TIMEOUT_MS = 5000;
  var RETRY_BACKOFF_MS = 60000;
  var MAX_RETRY_BACKOFF_MS = 15 * 60000;
  var RETRY_TIMER_SLACK_MS = 1000;

  function normalizeBase(base) {
    return typeof base === 'string' ? base.trim().replace(/\/+$/, '') : '';
  }

  function isNonNegativeInt(value) {
    return typeof value === 'number' && isFinite(value) && value >= 0 && Math.floor(value) === value;
  }

  function parseCategorySlugs(raw) {
    var parts = raw.split(',');
    var seen = new Set();
    for (var i = 0; i < parts.length; i += 1) {
      var clean = parts[i].trim();
      if (clean.length > 0) {
        seen.add(clean);
      }
    }
    var list = Array.from(seen);
    list.sort();
    return list;
  }

  // Client feed ids -> API `feed` param. `favorites` stays client-side (the API returns 400 for it).
  function apiFeedParam(feedId) {
    if (typeof feedId !== 'string') return null;
    var trimmed = feedId.trim();
    if (trimmed === 'for_you' || trimmed === 'new_to_you') {
      return trimmed;
    }
    var slugs = null;
    if (trimmed.indexOf('cats:') === 0) {
      slugs = parseCategorySlugs(trimmed.substring(5));
    } else if (trimmed.indexOf('cat:') === 0) {
      slugs = parseCategorySlugs(trimmed.substring(4));
    }
    if (slugs !== null) {
      if (slugs.length === 0) return null;
      if (slugs.length === 1) return 'cat:' + slugs[0];
      return 'cats:' + slugs.join(',');
    }
    if (trimmed.indexOf('inst:') === 0) {
      var inst = trimmed.substring(5).trim();
      return inst.length > 0 ? 'inst:' + inst : null;
    }
    if (trimmed.indexOf('pal:') === 0) {
      var pal = trimmed.substring(4).trim();
      return pal.length > 0 ? 'pal:' + pal : null;
    }
    if (trimmed.indexOf('exh:') === 0) {
      var exh = trimmed.substring(4).trim();
      return exh.length > 0 ? 'exh:' + exh : null;
    }
    if (trimmed.indexOf('mood:') === 0) {
      var mood = trimmed.substring(5).trim().toLowerCase();
      return mood.length > 0 ? 'mood:' + mood : null;
    }
    if (trimmed.indexOf('artist:') === 0) {
      var artist = trimmed.substring(7).trim();
      return artist.length > 0 ? 'artist:' + artist : null;
    }
    return null;
  }

  function clampLimit(limit) {
    if (!isNonNegativeInt(limit) || limit < 1) return PAGE_SIZE;
    return limit > MAX_FEED_LIMIT ? MAX_FEED_LIMIT : limit;
  }

  function pickBucketedSeed(rng) {
    var r = typeof rng === 'function' ? rng() : Math.random();
    if (typeof r !== 'number' || !isFinite(r) || r < 0) r = 0;
    var bucket = Math.floor(r * SEED_BUCKETS);
    if (bucket >= SEED_BUCKETS) bucket = SEED_BUCKETS - 1;
    return bucket * SEED_BUCKET_STRIDE;
  }

  function buildFeedUrl(base, feedParam, options) {
    var opts = options || {};
    var queryFeed = feedParam;
    var extraQuery = '';
    if (typeof feedParam === 'string' && feedParam.indexOf('pal:') === 0) {
      queryFeed = 'for_you';
      extraQuery = '&palette=' + encodeURIComponent(feedParam.substring(4));
    } else if (typeof feedParam === 'string' && feedParam.indexOf('exh:') === 0) {
      queryFeed = 'for_you';
      extraQuery = '&exhibition=' + encodeURIComponent(feedParam.substring(4));
    }
    var url = normalizeBase(base) + '/api/feed?feed=' + encodeURIComponent(queryFeed) +
      extraQuery + '&limit=' + clampLimit(opts.limit);
    if (opts.aspect === 'widescreen' || opts.aspect === 'standard' || opts.aspect === 'portrait') {
      url += '&aspect=' + encodeURIComponent(opts.aspect);
    }
    if (opts.media === 'painting' || opts.media === 'photo') {
      url += '&media=' + encodeURIComponent(opts.media);
    }
    if (isNonNegativeInt(opts.cursor)) {
      url += '&cursor=' + opts.cursor;
    } else if (isNonNegativeInt(opts.seed)) {
      url += '&seed=' + opts.seed;
    }
    return url;
  }

  function fetchJson(fetchImpl, url, timeoutMs) {
    var catalog = getCatalogApi();
    if (!catalog || typeof catalog.fetchJsonWithTimeout !== 'function') {
      return Promise.reject(new Error('CommonsCatalog unavailable'));
    }
    return catalog.fetchJsonWithTimeout(fetchImpl, url, timeoutMs);
  }

  function isPlainObject(value) {
    return !!value && typeof value === 'object' && !Array.isArray(value);
  }

  function countMap(raw) {
    var out = {};
    if (!isPlainObject(raw)) return out;
    Object.keys(raw).forEach(function (key) {
      if (isNonNegativeInt(raw[key])) {
        out[key] = raw[key];
      }
    });
    return out;
  }

  function fetchManifest(fetchImpl, base, timeoutMs) {
    var cleanBase = normalizeBase(base);
    if (typeof fetchImpl !== 'function' || cleanBase.length === 0) {
      return Promise.resolve(null);
    }
    var ms = typeof timeoutMs === 'number' && timeoutMs > 0 ? timeoutMs : MANIFEST_TIMEOUT_MS;
    return fetchJson(fetchImpl, cleanBase + '/api/manifest', ms)
      .then(function (payload) {
        if (!isPlainObject(payload) || !isNonNegativeInt(payload.total_count)) {
          return null;
        }
        return {
          api_version: typeof payload.api_version === 'number' ? payload.api_version : null,
          version: typeof payload.version === 'number' ? payload.version : null,
          generated_at: typeof payload.generated_at === 'string' ? payload.generated_at : '',
          total_count: payload.total_count,
          counts_by_category: countMap(payload.counts_by_category),
          counts_by_institution: countMap(payload.counts_by_institution),
        };
      })
      .catch(function () {
        return null;
      });
  }

  // Validates each artwork individually and drops bad items instead of rejecting the page.
  function fetchFeedPage(fetchImpl, base, feedParam, options) {
    var opts = options || {};
    var cleanBase = normalizeBase(base);
    if (typeof fetchImpl !== 'function' || cleanBase.length === 0 || typeof feedParam !== 'string') {
      return Promise.resolve(null);
    }
    var ms = typeof opts.timeoutMs === 'number' && opts.timeoutMs > 0 ? opts.timeoutMs : FEED_TIMEOUT_MS;
    var url = buildFeedUrl(cleanBase, feedParam, {
      limit: opts.limit,
      cursor: opts.cursor,
      seed: opts.seed,
    });
    return fetchJson(fetchImpl, url, ms)
      .then(function (payload) {
        if (!isPlainObject(payload) || !Array.isArray(payload.artworks)) {
          return null;
        }
        var catalog = getCatalogApi();
        var artworks = [];
        var ids = new Set();
        for (var i = 0; i < payload.artworks.length; i += 1) {
          var valid = catalog.validateArtwork(payload.artworks[i], cleanBase);
          if (valid && !ids.has(valid.id)) {
            ids.add(valid.id);
            artworks.push(valid);
          }
        }
        return {
          artworks: artworks,
          nextCursor: isNonNegativeInt(payload.next_cursor) ? payload.next_cursor : null,
          totalCount: isNonNegativeInt(payload.total_count) ? payload.total_count : null,
        };
      })
      .catch(function () {
        return null;
      });
  }

  function hasValidId(art) {
    return !!art && typeof art === 'object' && typeof art.id === 'string' && art.id.length > 0;
  }

  function alwaysFalse() {
    return false;
  }

  // Dedupe (existing objects win), drop hidden works, then evict down to maxSize:
  // seen+unprotected oldest-first, then unseen+unprotected oldest-first. Protected works and
  // works newly added by this merge are never evicted, so the pool may exceed maxSize when
  // there are more protected works (e.g. up to 500 favorites) than the cap.
  function mergeIntoPool(pool, incoming, options) {
    var opts = options || {};
    var isProtected = typeof opts.isProtected === 'function' ? opts.isProtected : alwaysFalse;
    var isHidden = typeof opts.isHidden === 'function' ? opts.isHidden : alwaysFalse;
    var hasSeen = typeof opts.hasSeen === 'function' ? opts.hasSeen : alwaysFalse;
    var maxSize = typeof opts.maxSize === 'number' && opts.maxSize > 0 ? opts.maxSize : MAX_POOL_SIZE;

    var out = [];
    var ids = new Set();
    var existingCount = 0;
    var source = Array.isArray(pool) ? pool : [];
    for (var i = 0; i < source.length; i += 1) {
      var art = source[i];
      if (!hasValidId(art) || ids.has(art.id)) continue;
      if (isHidden(art.id) && !isProtected(art.id)) continue;
      ids.add(art.id);
      out.push(art);
    }
    existingCount = out.length;
    var additions = Array.isArray(incoming) ? incoming : [];
    for (var j = 0; j < additions.length; j += 1) {
      var add = additions[j];
      if (!hasValidId(add) || ids.has(add.id) || isHidden(add.id)) continue;
      ids.add(add.id);
      out.push(add);
    }

    var excess = out.length - maxSize;
    if (excess <= 0) {
      return out;
    }
    var evicted = new Set();
    var protectedCache = {};
    function protectedAt(idx) {
      var id = out[idx].id;
      if (!Object.prototype.hasOwnProperty.call(protectedCache, id)) {
        protectedCache[id] = !!isProtected(id);
      }
      return protectedCache[id];
    }
    for (var k = 0; k < existingCount && excess > 0; k += 1) {
      if (!protectedAt(k) && hasSeen(out[k].id)) {
        evicted.add(k);
        excess -= 1;
      }
    }
    for (var m = 0; m < existingCount && excess > 0; m += 1) {
      if (!evicted.has(m) && !protectedAt(m)) {
        evicted.add(m);
        excess -= 1;
      }
    }
    if (evicted.size === 0) {
      return out;
    }
    return out.filter(function (_, idx) {
      return !evicted.has(idx);
    });
  }

  function dedupeKeepLast(artworks) {
    var lastIndex = {};
    for (var i = 0; i < artworks.length; i += 1) {
      lastIndex[artworks[i].id] = i;
    }
    return artworks.filter(function (art, idx) {
      return lastIndex[art.id] === idx;
    });
  }

  function readFavoritesSnapshot(storage) {
    if (!storage || typeof storage.getItem !== 'function') return [];
    var raw = null;
    try {
      raw = storage.getItem(SNAPSHOT_KEY);
    } catch (err) {
      return [];
    }
    if (typeof raw !== 'string' || raw.trim().length === 0) return [];
    var parsed = null;
    try {
      parsed = JSON.parse(raw);
    } catch (err2) {
      return [];
    }
    if (!Array.isArray(parsed)) return [];
    var catalog = getCatalogApi();
    if (!catalog) return [];
    var out = [];
    for (var i = 0; i < parsed.length; i += 1) {
      var valid = catalog.validateArtwork(parsed[i], '');
      if (valid) out.push(valid);
    }
    out = dedupeKeepLast(out);
    return out.length > SNAPSHOT_CAP ? out.slice(out.length - SNAPSHOT_CAP) : out;
  }

  // Most recent favorites last; keeps only the newest SNAPSHOT_CAP entries.
  function writeFavoritesSnapshot(storage, artworks) {
    if (!storage) return;
    var list = dedupeKeepLast((Array.isArray(artworks) ? artworks : []).filter(hasValidId));
    if (list.length > SNAPSHOT_CAP) {
      list = list.slice(list.length - SNAPSHOT_CAP);
    }
    try {
      if (list.length === 0) {
        if (typeof storage.removeItem === 'function') storage.removeItem(SNAPSHOT_KEY);
        return;
      }
      if (typeof storage.setItem === 'function') {
        storage.setItem(SNAPSHOT_KEY, JSON.stringify(list));
      }
    } catch (err) {
      // Ignore storage quota / private mode failures
    }
  }

  function defaultMatchesFeed(art, feedId) {
    if (feedId === 'for_you' || feedId === 'new_to_you') return true;
    var param = apiFeedParam(feedId);
    if (!param) return false;
    if (param.indexOf('inst:') === 0) {
      return typeof art.institution_slug === 'string' && art.institution_slug === param.substring(5);
    }
    var slugs = param.indexOf('cats:') === 0
      ? param.substring(5).split(',')
      : [param.substring(4)];
    if (!Array.isArray(art.categories)) return false;
    for (var i = 0; i < slugs.length; i += 1) {
      if (art.categories.indexOf(slugs[i]) !== -1) return true;
    }
    return false;
  }

  function createFeedController(options) {
    var opts = options || {};
    var fetchImpl = typeof opts.fetchImpl === 'function' ? opts.fetchImpl : null;
    var base = normalizeBase(opts.base);
    var getFeedId = typeof opts.getFeedId === 'function' ? opts.getFeedId : function () { return 'for_you'; };
    var getAspectFilter = typeof opts.getAspectFilter === 'function' ? opts.getAspectFilter : function () { return 'all'; };
    var getMediaFilter = typeof opts.getMediaFilter === 'function' ? opts.getMediaFilter : function () { return 'all'; };
    var getPool = typeof opts.getPool === 'function' ? opts.getPool : function () { return []; };
    var setPool = typeof opts.setPool === 'function' ? opts.setPool : function () {};
    var engine = opts.engine || {};
    var isHidden = typeof engine.isHidden === 'function'
      ? function (id) { return engine.isHidden(id); }
      : alwaysFalse;
    var hasSeen = typeof engine.hasSeen === 'function'
      ? function (id) { return engine.hasSeen(id); }
      : alwaysFalse;
    var isProtected = typeof opts.isProtected === 'function' ? opts.isProtected : alwaysFalse;
    var matchesFeed = typeof opts.matchesFeed === 'function' ? opts.matchesFeed : defaultMatchesFeed;
    var now = typeof opts.now === 'function' ? opts.now : function () { return Date.now(); };
    var random = typeof opts.random === 'function' ? opts.random : Math.random;
    var onPoolChanged = typeof opts.onPoolChanged === 'function' ? opts.onPoolChanged : function () {};
    var setTimer = typeof opts.setTimer === 'function' ? opts.setTimer : null;
    var enabled = fetchImpl !== null && base.length > 0;

    var inFlight = null;
    var cursorFeed = null;
    var cursor = null;
    var paused = false;
    // Network/API failures back off globally: 60 s, doubling per consecutive failure, max 15 min.
    var backoffUntil = -Infinity;
    var consecutiveFailures = 0;
    // A page that added nothing unseen backs off only that feed param for 60 s.
    var exhaustedParam = null;
    var exhaustedUntil = -Infinity;
    var retryTimerArmed = false;
    var manifest = null;

    function countEligible() {
      var feedId = getFeedId();
      var pool = getPool();
      if (!Array.isArray(pool)) return 0;
      var count = 0;
      for (var i = 0; i < pool.length; i += 1) {
        var art = pool[i];
        if (
          hasValidId(art) &&
          !isHidden(art.id) &&
          !hasSeen(art.id) &&
          matchesFeed(art, feedId)
        ) {
          count += 1;
        }
      }
      return count;
    }

    function recordFailure(force) {
      consecutiveFailures += 1;
      var delay = RETRY_BACKOFF_MS * Math.pow(2, Math.min(consecutiveFailures - 1, 8));
      if (delay > MAX_RETRY_BACKOFF_MS) delay = MAX_RETRY_BACKOFF_MS;
      backoffUntil = now() + delay;
      // One retry timer so empty-state screens (no display events) still recover.
      if (!setTimer || retryTimerArmed) return;
      retryTimerArmed = true;
      try {
        setTimer(function () {
          retryTimerArmed = false;
          maybeTopUp({ force: force });
        }, delay + RETRY_TIMER_SLACK_MS);
      } catch (err) {
        retryTimerArmed = false;
      }
    }

    function normalizedAspect() {
      var raw = getAspectFilter();
      return raw === 'widescreen' ? 'widescreen' : 'all';
    }

    function normalizedMedia() {
      var raw = getMediaFilter();
      return raw === 'painting' || raw === 'photo' ? raw : 'all';
    }

    function cursorKey(param, aspect, media) {
      var key = param;
      if (aspect === 'widescreen') key += '|widescreen';
      if (media === 'painting' || media === 'photo') key += '|' + media;
      return key;
    }

    function applyPage(page, param, aspect, media) {
      var activeParam = apiFeedParam(getFeedId());
      var activeAspect = normalizedAspect();
      var activeMedia = normalizedMedia();
      var key = cursorKey(param, aspect, media);
      var stillActive = activeParam === param && activeAspect === aspect && activeMedia === media;
      if (stillActive) {
        cursorFeed = key;
        cursor = page.nextCursor;
      } else {
        cursorFeed = null;
        cursor = null;
      }

      var before = getPool();
      var beforeIds = new Set();
      if (Array.isArray(before)) {
        for (var i = 0; i < before.length; i += 1) {
          if (hasValidId(before[i])) beforeIds.add(before[i].id);
        }
      }
      var merged = mergeIntoPool(before, page.artworks, {
        isProtected: isProtected,
        isHidden: isHidden,
        hasSeen: hasSeen,
        maxSize: MAX_POOL_SIZE,
      });
      var added = 0;
      var gainedUnseen = 0;
      for (var j = 0; j < merged.length; j += 1) {
        if (!beforeIds.has(merged[j].id)) {
          added += 1;
          if (!hasSeen(merged[j].id)) gainedUnseen += 1;
        }
      }
      if (gainedUnseen === 0) {
        // Small or exhausted feeds: don't refetch on every display.
        exhaustedParam = key;
        exhaustedUntil = now() + RETRY_BACKOFF_MS;
      }
      if (added > 0) {
        setPool(merged);
        try {
          onPoolChanged();
        } catch (err) {
          // UI refresh errors must not be treated as network failures
        }
      }
      return stillActive;
    }

    function maybeTopUp(callOptions) {
      var force = !!(callOptions && callOptions.force);
      if (!enabled || paused || inFlight) return Promise.resolve(false);
      var param = apiFeedParam(getFeedId());
      if (!param) return Promise.resolve(false);
      var aspect = normalizedAspect();
      var media = normalizedMedia();
      var key = cursorKey(param, aspect, media);
      if (now() < backoffUntil) return Promise.resolve(false);
      if (key === exhaustedParam && now() < exhaustedUntil) return Promise.resolve(false);
      if (!force && countEligible() >= LOW_WATER_MARK) return Promise.resolve(false);
      if (cursorFeed !== key) {
        cursorFeed = key;
        cursor = null;
      }

      // Quantized first-page seed lets Cloudflare edge-cache both page 1 and the
      // deterministic cursor chain across all TVs instead of hitting D1 per boot.
      var seed = cursor === null ? pickBucketedSeed(random) : null;
      var request = fetchFeedPage(fetchImpl, base, param, {
        limit: PAGE_SIZE,
        aspect: aspect === 'widescreen' ? 'widescreen' : null,
        media: media === 'painting' || media === 'photo' ? media : null,
        cursor: cursor,
        seed: seed,
        timeoutMs: FEED_TIMEOUT_MS,
      }).then(function (page) {
        var feedChanged = false;
        var ok = false;
        if (!page) {
          recordFailure(force);
        } else {
          ok = true;
          consecutiveFailures = 0;
          feedChanged = !applyPage(page, param, aspect, media);
        }
        inFlight = null;
        if (feedChanged) {
          maybeTopUp();
        }
        return ok;
      }, function () {
        inFlight = null;
        recordFailure(force);
        return false;
      });
      inFlight = request;
      return request;
    }

    function start() {
      if (!enabled) return Promise.resolve(null);
      var manifestPromise = fetchManifest(fetchImpl, base, MANIFEST_TIMEOUT_MS).then(function (m) {
        if (m) manifest = m;
        return m;
      });
      maybeTopUp({ force: true });
      return manifestPromise;
    }

    return {
      start: start,
      maybeTopUp: maybeTopUp,
      countEligible: countEligible,
      setPaused: function (nextPaused) {
        paused = !!nextPaused;
      },
      getManifest: function () {
        return manifest;
      },
      idle: function () {
        return inFlight || Promise.resolve(false);
      },
      isEnabled: function () {
        return enabled;
      },
    };
  }

  return {
    PAGE_SIZE: PAGE_SIZE,
    MAX_POOL_SIZE: MAX_POOL_SIZE,
    LOW_WATER_MARK: LOW_WATER_MARK,
    RING_SIZE: RING_SIZE,
    SEED_BUCKETS: SEED_BUCKETS,
    SEED_BUCKET_STRIDE: SEED_BUCKET_STRIDE,
    SNAPSHOT_KEY: SNAPSHOT_KEY,
    SNAPSHOT_CAP: SNAPSHOT_CAP,
    MANIFEST_TIMEOUT_MS: MANIFEST_TIMEOUT_MS,
    FEED_TIMEOUT_MS: FEED_TIMEOUT_MS,
    RETRY_BACKOFF_MS: RETRY_BACKOFF_MS,
    apiFeedParam: apiFeedParam,
    pickBucketedSeed: pickBucketedSeed,
    buildFeedUrl: buildFeedUrl,
    fetchManifest: fetchManifest,
    fetchFeedPage: fetchFeedPage,
    mergeIntoPool: mergeIntoPool,
    readFavoritesSnapshot: readFavoritesSnapshot,
    writeFavoritesSnapshot: writeFavoritesSnapshot,
    createFeedController: createFeedController,
  };
});
