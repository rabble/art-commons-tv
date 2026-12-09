'use strict';

// Boots the real app.js in a vm sandbox with a mock DOM to check the rolling-pool wiring:
// legacy cache removal, offline boot from the starter catalog, favorites snapshot pooling,
// and background /api/feed top-up.

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const starterCatalog = require('../js/starter-catalog.generated.js');

const JS_DIR = path.resolve(__dirname, '../js');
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
      source_institution: 'Test Institution',
      institution_slug: 'nga',
      license: 'CC0 1.0',
      attribution_text: 'Attribution ' + id,
      source_url: 'https://example.org/' + id,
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

function createMockEl(doc, tag, id) {
  const el = {
    tagName: (tag || 'div').toUpperCase(),
    id: id || '',
    className: id === 'exit-overlay' ? 'overlay-backdrop is-hidden' : '',
    style: {},
    attributes: {},
    children: [],
    listeners: {},
    _textContent: '',
    _innerHTML: '',
    onload: null,
    onerror: null,
    src: '',
    pause: function () {},
    play: function () { return Promise.resolve(); },
    setAttribute: function (k, v) { el.attributes[k] = String(v); },
    getAttribute: function (k) { return el.attributes[k] || null; },
    removeAttribute: function (k) {
      delete el.attributes[k];
      if (k === 'src') el.src = '';
    },
    appendChild: function (child) {
      el.children.push(child);
      if (child) child.parentNode = el;
      return child;
    },
    removeChild: function (child) {
      const idx = el.children.indexOf(child);
      if (idx !== -1) el.children.splice(idx, 1);
    },
    addEventListener: function (evt, fn) {
      if (!el.listeners[evt]) el.listeners[evt] = [];
      el.listeners[evt].push(fn);
    },
    focus: function () { doc.activeElement = el; },
    click: function () {
      (el.listeners.click || []).forEach(function (fn) { fn({ stopPropagation: function () {} }); });
    },
    getBoundingClientRect: function () { return { left: 0, top: 0, width: 10, height: 10 }; },
    querySelectorAll: function () { return []; },
    querySelector: function () { return null; },
  };
  el.classList = {
    add: function (cls) {
      const parts = el.className.split(/\s+/).filter(Boolean);
      if (parts.indexOf(cls) === -1) parts.push(cls);
      el.className = parts.join(' ');
    },
    remove: function (cls) {
      el.className = el.className.split(/\s+/).filter(function (c) { return c && c !== cls; }).join(' ');
    },
    contains: function (cls) {
      return el.className.split(/\s+/).indexOf(cls) !== -1;
    },
  };
  Object.defineProperty(el, 'firstChild', { get: function () { return el.children[0] || null; } });
  Object.defineProperty(el, 'textContent', {
    get: function () { return el._textContent; },
    set: function (val) { el.children = []; el._textContent = String(val == null ? '' : val); },
  });
  Object.defineProperty(el, 'innerHTML', {
    get: function () { return el._innerHTML; },
    set: function (val) { el._innerHTML = String(val); el.children = []; },
  });
  return el;
}

function bootApp(options) {
  const timers = [];
  const createdTags = [];
  const ids = {};
  const doc = {
    title: '',
    activeElement: null,
    getElementById: function (id) {
      if (!ids[id]) ids[id] = createMockEl(doc, id.indexOf('img') !== -1 ? 'img' : 'div', id);
      return ids[id];
    },
    createElement: function (tag) { createdTags.push(tag); return createMockEl(doc, tag, ''); },
    listeners: {},
    addEventListener: function (evt, fn) {
      if (!doc.listeners[evt]) doc.listeners[evt] = [];
      doc.listeners[evt].push(fn);
    },
  };
  const deterministicMath = Object.create(Math);
  deterministicMath.random = function () { return 0.9; };
  const sandbox = {
    console: console,
    Math: deterministicMath,
    navigator: { language: 'en-US' },
    document: doc,
    localStorage: options.storage,
    Image: function () { return { decoding: '', src: '' }; },
    setTimeout: function (fn, ms) {
      timers.push({ fn: fn, ms: ms });
      return timers.length;
    },
    clearTimeout: function () {},
    setInterval: function () { return 0; },
    clearInterval: function () {},
    close: function () {},
    COMMONS_CDN_BASE_URL: options.base,
  };
  if (options.platformBack) sandbox.PalmSystem = { platformBack: options.platformBack };
  if (options.platform) sandbox.COMMONS_TV_PLATFORM = options.platform;
  if (options.close) sandbox.close = options.close;
  if (options.fetch) sandbox.fetch = options.fetch;
  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;
  [
    'webOSTV.js',
    'tv-platform.js',
    'l10n.generated.js',
    'starter-catalog.generated.js',
    'taste-engine.js',
    'catalog.js',
    'feed-client.js',
    'qr.js',
    'app.js',
  ].forEach(function (file) {
    vm.runInNewContext(fs.readFileSync(path.join(JS_DIR, file), 'utf8'), sandbox, { filename: file });
  });
  function findByFocusId(node, focusId) {
    if (!node) return null;
    if (node.attributes && node.attributes['data-focus-id'] === focusId) return node;
    for (let i = 0; i < node.children.length; i += 1) {
      const found = findByFocusId(node.children[i], focusId);
      if (found) return found;
    }
    return null;
  }
  return {
    document: doc,
    element: function (id) { return ids[id]; },
    emit: function (el, event, values) {
      (el.listeners[event] || []).forEach(function (fn) { fn(values || {}); });
    },
    timers: timers,
    createdTags: createdTags,
    activeSrc: function () {
      return ids['frame-layer-a'].className.indexOf('is-active') !== -1
        ? ids['frame-img-a'].src : ids['frame-img-b'].src;
    },
    hasShelfAction: function (id) { return !!findByFocusId(ids['shelf-overlay'], id); },
    exitVisible: function () { return ids['exit-overlay'].className.indexOf('is-hidden') === -1; },
    sendKey: function (keyCode, keyName) {
      (doc.listeners.keydown || []).forEach(function (fn) {
        fn({ keyCode: keyCode, which: keyCode, key: keyName, preventDefault: function () {} });
      });
    },
    clickEmptyStateAction: function (focusId) {
      const btn = findByFocusId(ids['empty-state'], focusId);
      assert.ok(btn, 'empty-state action ' + focusId + ' missing');
      (btn.listeners.click || []).forEach(function (fn) { fn({ stopPropagation: function () {} }); });
    },
    // Fire onload for the image currently being displayed (records it as seen).
    loadCurrentImage: function () {
      ['frame-img-a', 'frame-img-b'].forEach(function (id) {
        const img = ids[id];
        if (img.src && typeof img.onload === 'function') img.onload();
      });
    },
    displayedSrc: function () {
      return ids['frame-img-a'].src || ids['frame-img-b'].src || '';
    },
    setHidden: function (hidden) {
      doc.hidden = !!hidden;
      (doc.listeners.visibilitychange || []).forEach(function (fn) { fn(); });
    },
    emptyStateVisible: function () {
      return ids['empty-state'].className.indexOf('is-hidden') === -1;
    },
  };
}

function flush() {
  return new Promise(function (resolve) { setImmediate(resolve); }).then(function () {
    return new Promise(function (resolve) { setImmediate(resolve); });
  });
}

test('pointer controls stay visible while hovered, then hide after leaving', async function () {
  const app = bootApp({ storage: createMemoryStorage(), base: BASE });
  await flush();
  const bar = app.element('hover-controls');
  app.emit(app.element('gallery-root'), 'mousemove');
  assert.match(bar.className, /is-visible/);
  const hide = app.timers.filter(function (timer) { return timer.ms === 4000; }).at(-1);
  app.emit(bar, 'mouseenter');
  hide.fn();
  assert.match(bar.className, /is-visible/, 'a stationary pointer must not lose its target');
  app.emit(bar, 'mouseleave');
  app.timers.filter(function (timer) { return timer.ms === 4000; }).at(-1).fn();
  assert.doesNotMatch(bar.className, /is-visible/);
});

test('Enter activates the keyboard-focused toolbar action instead of artwork info', async function () {
  const app = bootApp({ storage: createMemoryStorage(), base: BASE });
  await flush();
  app.emit(app.element('gallery-root'), 'mousemove');
  const favorite = app.element('hover-controls').children[1];
  favorite.focus();
  app.sendKey(13, 'Enter');
  assert.match(app.element('hover-controls').children[1].className, /is-liked/);
  assert.equal(app.element('placard-overlay').children.length, 0, 'info must stay closed');
  assert.equal(app.document.activeElement, app.element('hover-controls').children[1]);
});

test('a pointer click does not pin the toolbar forever after the pointer leaves', async function () {
  const app = bootApp({ storage: createMemoryStorage(), base: BASE });
  await flush();
  const bar = app.element('hover-controls');
  app.emit(app.element('gallery-root'), 'mousemove');
  app.emit(bar, 'mouseenter');
  bar.children[1].focus();
  bar.children[1].click();
  app.emit(bar, 'mouseleave');
  app.timers.filter(function (timer) { return timer.ms === 4000; }).at(-1).fn();
  assert.doesNotMatch(bar.className, /is-visible/);
  assert.equal(app.document.activeElement, app.element('gallery-root'));
});

test('pointer selection updates Enter target even inside the movement throttle', async function () {
  const app = bootApp({ storage: createMemoryStorage(), base: BASE });
  await flush();
  const root = app.element('gallery-root');
  app.emit(root, 'mousemove');
  const bar = app.element('hover-controls');
  app.emit(root, 'mousemove', { target: bar.children[1] });
  assert.equal(app.document.activeElement, bar.children[1]);
  app.sendKey(13, 'Enter');
  assert.equal(bar.children[1].getAttribute('aria-pressed'), 'true');
  app.sendKey(39, 'ArrowRight');
  assert.equal(app.document.activeElement, bar.children[2]);
  app.emit(root, 'mousemove', { target: bar.children[1] });
  assert.equal(app.document.activeElement, bar.children[1]);
});

test('interaction shows current artwork details and hides them with the controls', async function () {
  const app = bootApp({ storage: createMemoryStorage(), base: '' });
  await flush();
  app.loadCurrentImage();
  const caption = app.element('artwork-caption');
  assert.ok(caption, 'caption is part of the viewer');
  assert.doesNotMatch(caption.className, /is-visible/);
  app.emit(app.element('gallery-root'), 'mousemove');
  assert.match(caption.className, /is-visible/);
  const art = starterCatalog.artworks.find(function (item) { return item.image_url === app.activeSrc(); });
  assert.equal(caption.children[0].textContent, art.title);
  assert.equal(caption.children[1].textContent, art.artist + ' · ' + art.year);
  assert.ok(caption.children[2].textContent.length > 0, 'collection is included');
  app.timers.filter(function (timer) { return timer.ms === 4000; }).at(-1).fn();
  assert.doesNotMatch(caption.className, /is-visible/);
  assert.equal(caption.getAttribute('aria-hidden'), 'true');
});

test('Next and Previous change the artwork without revealing hidden controls or caption', async function () {
  const app = bootApp({ storage: createMemoryStorage(), base: '' });
  await flush();
  app.loadCurrentImage();
  const firstSrc = app.activeSrc();
  app.sendKey(39, 'ArrowRight');
  app.loadCurrentImage();
  assert.notEqual(app.activeSrc(), firstSrc);
  assert.doesNotMatch(app.element('hover-controls').className, /is-visible/);
  assert.doesNotMatch(app.element('artwork-caption').className, /is-visible/);
  app.sendKey(37, 'ArrowLeft');
  app.loadCurrentImage();
  assert.equal(app.activeSrc(), firstSrc);
  assert.doesNotMatch(app.element('hover-controls').className, /is-visible/);
  assert.doesNotMatch(app.element('artwork-caption').className, /is-visible/);
  app.sendKey(9, 'Tab');
  assert.match(app.element('hover-controls').className, /is-visible/, 'Tab explicitly reveals keyboard controls');
  assert.match(app.element('artwork-caption').className, /is-visible/);
});

test('pointer and click reveal details that stay synchronized during navigation', async function () {
  const app = bootApp({ storage: createMemoryStorage(), base: '' });
  await flush();
  app.loadCurrentImage();
  const first = starterCatalog.artworks.find(function (art) { return art.image_url === app.activeSrc(); });
  const caption = app.element('artwork-caption');
  app.emit(app.element('gallery-root'), 'mousemove');
  app.sendKey(39, 'ArrowRight');
  assert.match(caption.className, /is-visible/);
  assert.equal(caption.children[0].textContent, first.title, 'keep details of displayed art while next loads');
  app.loadCurrentImage();
  const second = starterCatalog.artworks.find(function (art) { return art.image_url === app.activeSrc(); });
  assert.notEqual(first.id, second.id);
  assert.equal(caption.children[0].textContent, second.title);
  app.sendKey(13, 'Enter');
  assert.doesNotMatch(caption.className, /is-visible/, 'full info dialog replaces the compact caption');
  app.sendKey(27, 'Escape');
  app.emit(app.element('gallery-root'), 'click');
  assert.match(caption.className, /is-visible/, 'touch/click also reveals artwork details');
});

test('an empty feed clears the old caption before another feed starts loading', async function () {
  const first = starterCatalog.artworks[0];
  const app = bootApp({ base: '', storage: createMemoryStorage({
    'commons_frame.frame_settings.v1': JSON.stringify({ active_feed_id: 'favorites' }),
    'commons_frame.taste_profile.v1': JSON.stringify({ favorite_ids: [first.id] }),
  }) });
  await flush();
  app.loadCurrentImage();
  app.emit(app.element('gallery-root'), 'mousemove');
  const caption = app.element('artwork-caption');
  assert.match(caption.className, /is-visible/);
  app.sendKey(38, 'ArrowUp'); // Removing the only favorite empties this feed.
  assert.equal(app.emptyStateVisible(), true);
  app.clickEmptyStateAction('empty-for-you');
  assert.doesNotMatch(caption.className, /is-visible/, 'no caption over a cleared/loading canvas');
  app.loadCurrentImage();
  assert.match(caption.className, /is-visible/);
  assert.notEqual(caption.children[0].textContent, first.title);
});

test('boot drops the legacy cache and plays the starter catalog when the API is unreachable', async function () {
  const cachedOnly = makeArtwork('cached-only');
  const storage = createMemoryStorage({
    'commons_frame.cached_catalog.v1': JSON.stringify({ version: 1, artworks: [cachedOnly] }),
    'commons_frame.cached_catalog_sha.v1': 'deadbeef',
  });
  const urls = [];
  const app = bootApp({
    storage: storage,
    base: BASE,
    fetch: function (url) {
      urls.push(url);
      return Promise.reject(new TypeError('Failed to fetch'));
    },
  });

  assert.equal(storage.getItem('commons_frame.cached_catalog.v1'), null);
  assert.equal(storage.getItem('commons_frame.cached_catalog_sha.v1'), null);
  const starterUrls = new Set(starterCatalog.artworks.map(function (a) { return a.image_url; }));
  assert.ok(starterUrls.has(app.displayedSrc()), 'boots from starter, got ' + app.displayedSrc());

  await flush();
  assert.ok(urls.indexOf(BASE + '/api/manifest') !== -1);
  assert.ok(urls.some(function (u) {
    return u.indexOf(BASE + '/api/feed?feed=for_you&limit=60&seed=') === 0;
  }));
  // Network failure never blanks the screen, and exactly one >= 60 s retry is armed.
  assert.ok(starterUrls.has(app.displayedSrc()));
  assert.equal(app.emptyStateVisible(), false);
  const retries = app.timers.filter(function (t) { return t.ms === 61000; });
  assert.equal(retries.length, 1);
});

test('boot pools the favorites snapshot so offline favorites still play', function () {
  const snap = makeArtwork('snap-1', { institution_slug: 'loc' });
  const storage = createMemoryStorage({
    'commons_frame.frame_settings.v1': JSON.stringify({ active_feed_id: 'favorites' }),
    'commons_frame.taste_profile.v1': JSON.stringify({ favorite_ids: ['snap-1'] }),
    'commons_frame.favorites_snapshot.v1': JSON.stringify([snap]),
  });
  const app = bootApp({ storage: storage, base: '' });
  assert.equal(app.displayedSrc(), snap.image_url);
});

test('a fetched feed page is merged into the pool and fills an empty feed', async function () {
  const storage = createMemoryStorage({
    'commons_frame.frame_settings.v1': JSON.stringify({ active_feed_id: 'inst:zz-test' }),
  });
  const urls = [];
  const page = [];
  for (let i = 0; i < 60; i += 1) page.push(makeArtwork('api-' + i, { institution_slug: 'zz-test' }));
  page[5] = Object.assign({}, page[5], { license: 'All rights reserved' });
  const app = bootApp({
    storage: storage,
    base: BASE,
    fetch: function (url) {
      urls.push(url);
      if (url.indexOf('/api/manifest') !== -1) {
        return Promise.resolve(jsonResponse({
          api_version: 2, version: 2, generated_at: '', total_count: 90000,
          counts_by_category: {}, counts_by_institution: {},
        }));
      }
      return Promise.resolve(jsonResponse({
        version: 2, total_count: 90000, feed: 'inst:zz-test', seed: 1, next_cursor: 77, artworks: page,
      }));
    },
  });
  assert.equal(app.displayedSrc(), '');
  assert.equal(app.emptyStateVisible(), true);

  await flush();
  assert.ok(urls.some(function (u) {
    return u.indexOf(BASE + '/api/feed?feed=inst%3Azz-test&limit=60&seed=') === 0;
  }));
  const src = app.displayedSrc();
  assert.ok(/\/art\/api-\d+\/display\.webp$/.test(src), 'displays fetched art, got ' + src);
  assert.notEqual(src, page[5].image_url);
  assert.equal(app.emptyStateVisible(), false);
  // 58 eligible works remain (>= low-water mark), so displaying did not trigger another fetch.
  assert.equal(urls.filter(function (u) { return u.indexOf('/api/feed') !== -1; }).length, 1);
});

function starterIds(predicate) {
  return starterCatalog.artworks.filter(predicate).map(function (a) { return a.id; });
}

test('For You consumes unseen art and advances API pages instead of looping in the starter pool', async function () {
  let pages = 0;
  const app = bootApp({
    storage: createMemoryStorage(),
    base: BASE,
    fetch: function (url) {
      if (url.indexOf('/api/manifest') !== -1) {
        return Promise.resolve(jsonResponse({ api_version: 2, version: 2, total_count: 4792 }));
      }
      const page = Array.from({ length: 60 }, function (_, i) {
        return makeArtwork('page-' + pages + '-' + i);
      });
      pages += 1;
      return Promise.resolve(jsonResponse({ version: 2, total_count: 4792, feed: 'for_you',
        next_cursor: pages * 100, artworks: page }));
    },
  });
  await flush();
  const displayed = new Set();
  for (let i = 0; i < 600; i += 1) {
    app.loadCurrentImage();
    await flush();
    const src = app.activeSrc();
    assert.ok(!displayed.has(src), 'premature repeat at display ' + (i + 1) + ': ' + src);
    displayed.add(src);
    const dwell = app.timers.filter(function (timer) { return timer.ms === 45000; }).at(-1);
    if (dwell) dwell.fn();
    app.sendKey(39, 'ArrowRight');
  }
  assert.ok(pages >= 6, 'viewing should keep fetching beyond the initial API page');
});

test('fresh API arrivals replace already-seen lookahead picks before Next', async function () {
  const old = Array.from({ length: 3 }, function (_, i) {
    return makeArtwork('old-' + i, { institution_slug: 'zz-test' });
  });
  const first = makeArtwork('first-unseen', { institution_slug: 'zz-test' });
  const fresh = makeArtwork('fresh-arrival', { institution_slug: 'zz-test' });
  const storage = createMemoryStorage({
    'commons_frame.frame_settings.v1': JSON.stringify({ active_feed_id: 'inst:zz-test' }),
    'commons_frame.taste_profile.v1': JSON.stringify({ recent_seen_micros: { 'old-0': 1, 'old-1': 2, 'old-2': 3 } }),
  });
  let pages = 0;
  let resolveNext;
  const nextPage = new Promise(function (resolve) { resolveNext = resolve; });
  const app = bootApp({ storage: storage, base: BASE, fetch: function (url) {
    if (url.indexOf('/api/manifest') !== -1) {
      return Promise.resolve(jsonResponse({ api_version: 2, version: 2, total_count: 4792 }));
    }
    pages += 1;
    if (pages > 1) return nextPage;
    return Promise.resolve(jsonResponse({ version: 2, total_count: 4792, next_cursor: 99, artworks: old.concat([first]) }));
  } });
  await flush();
  app.loadCurrentImage();
  await flush();
  assert.equal(app.activeSrc(), first.image_url);
  assert.equal(pages, 2);
  resolveNext(jsonResponse({ version: 2, total_count: 4792, next_cursor: 199, artworks: [fresh] }));
  await flush();
  app.sendKey(39, 'ArrowRight');
  app.loadCurrentImage();
  assert.equal(app.activeSrc(), fresh.image_url, 'preloaded repeats must yield to newly fetched unseen art');
});

test('favoriting and unfavoriting the current work keeps the favorites snapshot in sync', function () {
  const storage = createMemoryStorage();
  const app = bootApp({ storage: storage, base: '' });
  const src = app.displayedSrc();
  const current = starterCatalog.artworks.find(function (a) { return a.image_url === src; });
  assert.ok(current);
  app.sendKey(38, 'ArrowUp');
  const snap = JSON.parse(storage.getItem('commons_frame.favorites_snapshot.v1'));
  assert.deepEqual(snap.map(function (a) { return a.id; }), [current.id]);
  assert.equal(snap[0].image_url, current.image_url);
  app.sendKey(38, 'ArrowUp');
  assert.equal(storage.getItem('commons_frame.favorites_snapshot.v1'), null);
});

test('displaying below the low-water mark fetches the next page with next_cursor', async function () {
  const storage = createMemoryStorage({
    'commons_frame.frame_settings.v1': JSON.stringify({ active_feed_id: 'inst:zz-test' }),
  });
  const urls = [];
  const app = bootApp({
    storage: storage,
    base: BASE,
    fetch: function (url) {
      urls.push(url);
      if (url.indexOf('/api/manifest') !== -1) return Promise.reject(new Error('manifest down'));
      const n = urls.filter(function (u) { return u.indexOf('/api/feed') !== -1; }).length;
      const arts = [];
      for (let i = 0; i < 20; i += 1) arts.push(makeArtwork('p' + n + '-' + i, { institution_slug: 'zz-test' }));
      return Promise.resolve(jsonResponse({
        version: 2, total_count: 500, feed: 'inst:zz-test', seed: 1, next_cursor: 77 * n, artworks: arts,
      }));
    },
  });
  await flush();
  const feedUrls = function () { return urls.filter(function (u) { return u.indexOf('/api/feed') !== -1; }); };
  assert.equal(feedUrls().length, 1);
  // First fetched work displayed; once it loads it is seen, the next display drops to 19 eligible.
  app.loadCurrentImage();
  app.sendKey(39, 'ArrowRight');
  app.loadCurrentImage();
  await flush();
  assert.equal(feedUrls().length, 2);
  assert.ok(feedUrls()[0].indexOf(BASE + '/api/feed?feed=inst%3Azz-test&limit=60&seed=') === 0);
  assert.equal(feedUrls()[1], BASE + '/api/feed?feed=inst%3Azz-test&limit=60&cursor=77');
});

test('starter works evicted by a large favorites snapshot come back for a feed with no pool matches', function () {
  const seascapes = starterIds(function (a) { return a.categories.indexOf('seascapes') !== -1; });
  assert.ok(seascapes.length > 0);
  const favs = [];
  for (let i = 0; i < 400; i += 1) favs.push(makeArtwork('fav-' + i, { categories: ['landscapes'] }));
  const storage = createMemoryStorage({
    'commons_frame.frame_settings.v1': JSON.stringify({ active_feed_id: 'cat:seascapes' }),
    'commons_frame.taste_profile.v1': JSON.stringify({ favorite_ids: favs.map(function (a) { return a.id; }) }),
    'commons_frame.favorites_snapshot.v1': JSON.stringify(favs),
  });
  const app = bootApp({ storage: storage, base: '' });
  const src = app.displayedSrc();
  const shown = starterCatalog.artworks.find(function (a) { return a.image_url === src; });
  assert.ok(shown && seascapes.indexOf(shown.id) !== -1, 'expected a starter seascape, got ' + src);
  assert.equal(app.emptyStateVisible(), false);
});

test('reset taste profile restores a fully hidden feed after a restart', function () {
  const nps = starterIds(function (a) { return a.institution_slug === 'nps'; });
  assert.ok(nps.length > 0);
  const storage = createMemoryStorage({
    'commons_frame.frame_settings.v1': JSON.stringify({ active_feed_id: 'inst:nps' }),
    'commons_frame.taste_profile.v1': JSON.stringify({ hidden_ids: nps, favorite_ids: ['snap-x'] }),
    'commons_frame.favorites_snapshot.v1': JSON.stringify([makeArtwork('snap-x', { institution_slug: 'loc' })]),
  });
  const app = bootApp({ storage: storage, base: '' });
  assert.equal(app.displayedSrc(), '');
  assert.equal(app.emptyStateVisible(), true);
  app.clickEmptyStateAction('empty-reset');
  const src = app.displayedSrc();
  const shown = starterCatalog.artworks.find(function (a) { return a.image_url === src; });
  assert.ok(shown && shown.institution_slug === 'nps', 'expected an nps work, got ' + src);
  // Reset clears favorites, so the snapshot is cleared too.
  assert.equal(storage.getItem('commons_frame.favorites_snapshot.v1'), null);
});

test('favorites only present in the legacy cached catalog survive the upgrade into the snapshot', function () {
  const legacyFav = makeArtwork('legacy-fav', { institution_slug: 'loc' });
  const legacyOther = makeArtwork('legacy-other', { institution_slug: 'loc' });
  const snapFav = makeArtwork('snap-fav', { institution_slug: 'loc' });
  const storage = createMemoryStorage({
    'commons_frame.frame_settings.v1': JSON.stringify({ active_feed_id: 'favorites' }),
    'commons_frame.taste_profile.v1': JSON.stringify({ favorite_ids: ['snap-fav', 'legacy-fav'] }),
    'commons_frame.favorites_snapshot.v1': JSON.stringify([snapFav]),
    'commons_frame.cached_catalog.v1': JSON.stringify({
      version: 1,
      generated_at: '2026-01-01T00:00:00Z',
      artworks: [legacyOther, legacyFav],
    }),
    'commons_frame.cached_catalog_sha.v1': 'deadbeef',
  });
  const app = bootApp({ storage: storage, base: '' });

  assert.equal(storage.getItem('commons_frame.cached_catalog.v1'), null);
  assert.equal(storage.getItem('commons_frame.cached_catalog_sha.v1'), null);
  const snap = JSON.parse(storage.getItem('commons_frame.favorites_snapshot.v1'));
  const ids = snap.map(function (a) { return a.id; });
  assert.deepEqual(ids.slice().sort(), ['legacy-fav', 'snap-fav']);
  assert.ok(ids.indexOf('legacy-other') === -1);
  const rescued = snap.find(function (a) { return a.id === 'legacy-fav'; });
  assert.equal(rescued.image_url, legacyFav.image_url);
  assert.equal(rescued.title, legacyFav.title);

  // The favorites feed plays only favorites, now including the rescued one.
  const favSrcs = new Set([legacyFav.image_url, snapFav.image_url]);
  assert.ok(favSrcs.has(app.displayedSrc()), 'expected a favorite, got ' + app.displayedSrc());
  const seen = new Set([app.displayedSrc()]);
  for (let i = 0; i < 6; i += 1) {
    app.loadCurrentImage();
    app.sendKey(39, 'ArrowRight');
    seen.add(app.displayedSrc());
  }
  assert.ok(seen.has(legacyFav.image_url), 'rescued favorite plays in the favorites feed');
  assert.ok(!seen.has(legacyOther.image_url));
});

test('a malformed legacy cache entry does not block rescuing the other favorites', function () {
  const good = makeArtwork('legacy-good', { institution_slug: 'loc' });
  const broken = makeArtwork('legacy-broken', { license: 'All rights reserved' });
  const storage = createMemoryStorage({
    'commons_frame.frame_settings.v1': JSON.stringify({ active_feed_id: 'favorites' }),
    'commons_frame.taste_profile.v1': JSON.stringify({ favorite_ids: ['legacy-good', 'legacy-broken'] }),
    'commons_frame.cached_catalog.v1': JSON.stringify({ version: 1, artworks: [broken, good] }),
  });
  const app = bootApp({ storage: storage, base: '' });
  assert.equal(storage.getItem('commons_frame.cached_catalog.v1'), null);
  const snap = JSON.parse(storage.getItem('commons_frame.favorites_snapshot.v1'));
  assert.deepEqual(snap.map(function (a) { return a.id; }), ['legacy-good']);
  assert.equal(app.displayedSrc(), good.image_url);
});


test('TV root Back delegates once to webOS without an app exit popup', function () {
  let systemBacks = 0;
  const app = bootApp({ storage: createMemoryStorage(), base: '', platformBack: function () { systemBacks += 1; } });
  app.sendKey(461, 'GoBack');
  assert.equal(systemBacks, 1);
  assert.equal(app.exitVisible(), false);
});

test('TV Back closes app overlays before delegating from the gallery', function () {
  let systemBacks = 0;
  const app = bootApp({ storage: createMemoryStorage(), base: '', platformBack: function () { systemBacks += 1; } });
  app.sendKey(40, 'ArrowDown');
  app.sendKey(461, 'GoBack');
  assert.equal(systemBacks, 0);
  app.sendKey(13, 'Enter');
  app.sendKey(461, 'GoBack');
  assert.equal(systemBacks, 0);
  app.sendKey(461, 'GoBack');
  assert.equal(systemBacks, 1);
});

test('desktop gallery keeps a cancellable exit confirmation', function () {
  let closes = 0;
  const app = bootApp({ storage: createMemoryStorage(), base: '', close: function () { closes += 1; } });
  app.sendKey(27, 'Escape');
  assert.equal(app.exitVisible(), true);
  assert.equal(closes, 0);
  app.sendKey(27, 'Escape');
  assert.equal(app.exitVisible(), false);
  assert.equal(closes, 0);
});

test('Samsung Return closes the shelf before showing the cancellable root exit', function () {
  const app = bootApp({ storage: createMemoryStorage(), base: '', platform: 'tizen' });
  app.sendKey(40, 'ArrowDown');
  app.sendKey(10009, 'Unidentified');
  assert.equal(app.exitVisible(), false);
  app.sendKey(10009, 'Unidentified');
  assert.equal(app.exitVisible(), true);
  app.sendKey(10009, 'Unidentified');
  assert.equal(app.exitVisible(), false);
});

test('legacy keep_awake preference cannot start a video bypass or expose its switch', function () {
  const storage = createMemoryStorage({
    'commons_frame.frame_settings.v1': JSON.stringify({ keep_awake: true, rotation_seconds: 300 }),
  });
  const app = bootApp({ storage: storage, base: '' });
  assert.equal(app.createdTags.includes('canvas'), false);
  app.sendKey(40, 'ArrowDown');
  assert.equal(app.hasShelfAction('settings-keepawake'), false);
  app.loadCurrentImage();
  assert.ok(app.timers.some(function (timer) { return timer.ms === 300000; }));
});


test('New to You can revisit session history without selecting seen works as new', function () {
  const storage = createMemoryStorage({
    'commons_frame.frame_settings.v1': JSON.stringify({ active_feed_id: 'new_to_you', rotation_seconds: 0 }),
  });
  const app = bootApp({ storage: storage, base: '' });
  app.loadCurrentImage();
  const first = app.activeSrc();
  app.sendKey(39, 'ArrowRight');
  app.loadCurrentImage();
  const second = app.activeSrc();
  assert.notEqual(second, first);
  app.sendKey(37, 'ArrowLeft');
  app.loadCurrentImage();
  assert.equal(app.activeSrc(), first, 'Left returns to the previous artwork even after it is seen');
  const firstWork = starterCatalog.artworks.find(function (art) { return art.image_url === first; });
  // Hiding the app flushes debounced taste persistence to localStorage.
  app.setHidden(true);
  app.setHidden(false);
  const profile = JSON.parse(storage.getItem('commons_frame.taste_profile.v1'));
  assert.ok(Object.prototype.hasOwnProperty.call(profile.recent_seen_micros, firstWork.id), 'history does not erase seen state');
  app.sendKey(39, 'ArrowRight');
  app.loadCurrentImage();
  assert.notEqual(app.activeSrc(), first);
  assert.notEqual(app.activeSrc(), second, 'new selections still exclude already-seen works');
});
