'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const Diptych = require('../js/diptych.js');
const AmbientAudio = require('../js/ambient-audio.js');
const starterCatalog = require('../js/starter-catalog.generated.js');

const JS_DIR = path.resolve(__dirname, '../js');
const SETTINGS_KEY = 'commons_frame.frame_settings.v1';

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

function makePortrait(id, overrides) {
  return Object.assign(
    {
      id: id,
      title: 'Portrait ' + id,
      artist: 'Artist ' + id,
      year: '1880',
      medium: 'Oil on canvas',
      source_institution: 'Test Museum',
      institution_slug: 'met',
      license: 'CC0 1.0',
      attribution_text: 'Attribution ' + id,
      source_url: 'https://example.org/' + id,
      categories: ['portraits'],
      tags: ['portrait'],
      aspect_class: 'portrait',
      width: 900,
      height: 1400,
      dominant_hex: '#b03020',
      mood: 'warm',
      depicted_location: null,
      image_url: 'https://media.example.test/art/' + id + '/display.webp',
      thumb_url: 'https://media.example.test/art/' + id + '/thumb.webp',
    },
    overrides || {}
  );
}

function makeLandscape(id, overrides) {
  return Object.assign(
    makePortrait(id, {
      title: 'Landscape ' + id,
      categories: ['landscapes'],
      aspect_class: 'widescreen',
      width: 1920,
      height: 1080,
      dominant_hex: '#225588',
    }),
    overrides || {}
  );
}

function createFakeAudioHost() {
  const stats = {
    ctorReads: 0,
    created: 0,
    closed: 0,
    suspended: 0,
    resumed: 0,
    oscillatorsStarted: 0,
    buffersStarted: 0,
    stoppedNodes: 0,
    contexts: [],
  };

  function FakeAudioContext() {
    stats.created += 1;
    const ctx = {
      sampleRate: 44100,
      currentTime: 0,
      state: 'running',
      destination: { kind: 'destination' },
      createGain: function () {
        return {
          kind: 'gain',
          gain: {
            value: 1,
            cancelScheduledValues: function () {},
            setValueAtTime: function (v) { this.value = v; },
            linearRampToValueAtTime: function (v) { this.value = v; },
          },
          connect: function () {},
          disconnect: function () {},
        };
      },
      createBiquadFilter: function () {
        return {
          kind: 'filter',
          type: 'lowpass',
          frequency: { value: 1000 },
          Q: { value: 1 },
          connect: function () {},
          disconnect: function () {},
        };
      },
      createBuffer: function (channels, length, rate) {
        const buf = new Float32Array(length);
        return {
          numberOfChannels: channels,
          length: length,
          sampleRate: rate,
          getChannelData: function () { return buf; },
        };
      },
      createBufferSource: function () {
        return {
          kind: 'bufferSource',
          buffer: null,
          loop: false,
          connect: function () {},
          disconnect: function () {},
          start: function () { stats.buffersStarted += 1; },
          stop: function () { stats.stoppedNodes += 1; },
        };
      },
      createOscillator: function () {
        return {
          kind: 'oscillator',
          type: 'sine',
          frequency: { value: 440 },
          connect: function () {},
          disconnect: function () {},
          start: function () { stats.oscillatorsStarted += 1; },
          stop: function () { stats.stoppedNodes += 1; },
        };
      },
      suspend: function () {
        ctx.state = 'suspended';
        stats.suspended += 1;
        return Promise.resolve();
      },
      resume: function () {
        ctx.state = 'running';
        stats.resumed += 1;
        return Promise.resolve();
      },
      close: function () {
        ctx.state = 'closed';
        stats.closed += 1;
        return Promise.resolve();
      },
    };
    stats.contexts.push(ctx);
    return ctx;
  }

  const host = {};
  Object.defineProperty(host, 'AudioContext', {
    configurable: true,
    get: function () {
      stats.ctorReads += 1;
      return FakeAudioContext;
    },
  });

  return { host: host, stats: stats, FakeAudioContext: FakeAudioContext };
}

function createMockEl(doc, tag, id) {
  const el = {
    tagName: (tag || 'div').toUpperCase(),
    id: id || '',
    className: '',
    style: {},
    attributes: {},
    children: [],
    listeners: {},
    _textContent: '',
    _innerHTML: '',
    scrollTop: 0,
    onload: null,
    onerror: null,
    src: '',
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
    getBoundingClientRect: function () { return { left: 0, top: 0, width: 100, height: 40 }; },
    querySelectorAll: function (sel) {
      const results = [];
      function walk(node) {
        for (let i = 0; i < node.children.length; i += 1) {
          const c = node.children[i];
          if (matchesSel(c, sel)) results.push(c);
          walk(c);
        }
      }
      walk(el);
      return results;
    },
    querySelector: function (sel) {
      const found = el.querySelectorAll(sel);
      return found.length > 0 ? found[0] : null;
    },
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
    get: function () {
      if (el.children.length === 0) return el._textContent;
      return el.children.map(function (c) { return c.textContent; }).join('');
    },
    set: function (val) { el.children = []; el._textContent = String(val == null ? '' : val); },
  });
  Object.defineProperty(el, 'innerHTML', {
    get: function () { return el._innerHTML; },
    set: function (val) { el._innerHTML = String(val); el.children = []; },
  });
  return el;
}

function matchesSel(node, sel) {
  if (sel === '[data-focusable="true"]') {
    return node.attributes['data-focusable'] === 'true';
  }
  const fidMatch = sel.match(/^\[data-focus-id="([^"]+)"\]$/);
  if (fidMatch) {
    return node.attributes['data-focus-id'] === fidMatch[1];
  }
  if (sel.charAt(0) === '.') {
    return node.classList.contains(sel.substring(1));
  }
  return node.tagName.toLowerCase() === sel.toLowerCase();
}

function bootPresentationApp(options) {
  const opts = options || {};
  const timeouts = [];
  const intervals = [];
  let timerSeq = 0;
  let closeCalls = 0;
  const ids = {};
  const initialClasses = {
    'gallery-root': 'gallery-root',
    'frame-layer-a': 'frame-layer',
    'frame-layer-b': 'frame-layer',
    'frame-img-a': 'frame-img',
    'frame-img-b': 'frame-img',
    'frame-img-a2': 'frame-img',
    'frame-img-b2': 'frame-img',
    'frame-bevel-a2': 'frame-bevel frame-bevel-secondary is-hidden',
    'frame-bevel-b2': 'frame-bevel frame-bevel-secondary is-hidden',
    'ambient-dim-veil': 'ambient-dim-veil',
    'gallery-clock': 'gallery-clock is-hidden',
    'empty-state': 'empty-state is-hidden',
    'artwork-caption': 'artwork-caption',
    'location-pill': 'location-pill is-hidden',
    'hover-controls': 'hover-controls',
    'toast-pill': 'toast-pill',
    'placard-overlay': 'overlay-backdrop is-hidden',
    'shelf-overlay': 'overlay-backdrop shelf-backdrop is-hidden',
    'exit-overlay': 'overlay-backdrop is-hidden',
  };

  const doc = {
    title: '',
    hidden: false,
    activeElement: null,
    getElementById: function (id) { return ids[id] || null; },
    createElement: function (tag) { return createMockEl(doc, tag, ''); },
    listeners: {},
    addEventListener: function (evt, fn) {
      if (!doc.listeners[evt]) doc.listeners[evt] = [];
      doc.listeners[evt].push(fn);
    },
  };
  Object.keys(initialClasses).forEach(function (id) {
    const el = createMockEl(doc, id.indexOf('img') !== -1 ? 'img' : 'div', id);
    el.className = initialClasses[id];
    ids[id] = el;
  });
  doc.activeElement = ids['gallery-root'];

  const audioMock = createFakeAudioHost();
  const winListeners = {};
  const deterministicMath = Object.create(Math);
  deterministicMath.random = function () { return 0.9; };

  const storage = opts.storage || createMemoryStorage();
  const sandbox = {
    console: console,
    Math: deterministicMath,
    Date: Date,
    JSON: JSON,
    Set: Set,
    Map: Map,
    Array: Array,
    Object: Object,
    String: String,
    Number: Number,
    RegExp: RegExp,
    Error: Error,
    Promise: Promise,
    Float32Array: Float32Array,
    Intl: Intl,
    isFinite: isFinite,
    parseInt: parseInt,
    decodeURIComponent: decodeURIComponent,
    URL: URL,
    navigator: { language: 'en-US' },
    location: { search: opts.search || '' },
    document: doc,
    localStorage: storage,
    Image: function () { return { decoding: '', src: '' }; },
    setTimeout: function (fn, ms) {
      const id = ++timerSeq;
      timeouts.push({ id: id, fn: fn, ms: ms, cleared: false });
      return id;
    },
    clearTimeout: function (id) {
      timeouts.forEach(function (t) { if (t.id === id) t.cleared = true; });
    },
    setInterval: function (fn, ms) {
      const id = ++timerSeq;
      intervals.push({ id: id, fn: fn, ms: ms, cleared: false });
      return id;
    },
    clearInterval: function (id) {
      intervals.forEach(function (t) { if (t.id === id) t.cleared = true; });
    },
    addEventListener: function (evt, fn) {
      if (!winListeners[evt]) winListeners[evt] = [];
      winListeners[evt].push(fn);
    },
    close: function () { closeCalls += 1; },
    COMMONS_CDN_BASE_URL: '',
  };

  Object.defineProperty(sandbox, 'AudioContext', {
    configurable: true,
    get: function () {
      audioMock.stats.ctorReads += 1;
      return audioMock.FakeAudioContext;
    },
  });

  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;

  const files = [
    'webOSTV.js',
    'tv-platform.js',
    'l10n.generated.js',
    'starter-catalog.generated.js',
    'taste-engine.js',
    'catalog.js',
    'feed-client.js',
    'qr.js',
    'diptych.js',
    'ambient-audio.js',
  ];

  files.forEach(function (file) {
    vm.runInNewContext(fs.readFileSync(path.join(JS_DIR, file), 'utf8'), sandbox, { filename: file });
  });

  if (opts.artworks) {
    sandbox.COMMONS_STARTER_CATALOG = {
      version: 1,
      generated_at: '2026-12-10T00:00:00Z',
      artworks: opts.artworks,
    };
  }

  vm.runInNewContext(fs.readFileSync(path.join(JS_DIR, 'app.js'), 'utf8'), sandbox, { filename: 'app.js' });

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
    sandbox: sandbox,
    storage: storage,
    audioStats: audioMock.stats,
    timeouts: timeouts,
    intervals: intervals,
    closeCalls: function () { return closeCalls; },
    element: function (id) { return ids[id]; },
    findFocusId: function (containerId, focusId) {
      return findByFocusId(ids[containerId], focusId);
    },
    sendKey: function (keyCode, keyName) {
      (doc.listeners.keydown || []).forEach(function (fn) {
        fn({ keyCode: keyCode, which: keyCode, key: keyName || '', preventDefault: function () {} });
      });
    },
    emitRoot: function (event, payload) {
      (ids['gallery-root'].listeners[event] || []).forEach(function (fn) { fn(payload || {}); });
    },
    setHidden: function (hidden) {
      doc.hidden = !!hidden;
      (doc.listeners.visibilitychange || []).forEach(function (fn) { fn(); });
    },
    emitPageHide: function () {
      (winListeners.pagehide || []).forEach(function (fn) { fn(); });
    },
    loadAllPendingImages: function () {
      ['frame-img-a', 'frame-img-a2', 'frame-img-b', 'frame-img-b2'].forEach(function (id) {
        const img = ids[id];
        if (img && img.src && typeof img.onload === 'function') img.onload();
      });
    },
    activeSlotSuffix: function () {
      return ids['frame-layer-a'].classList.contains('is-active') ? 'a' : 'b';
    },
    activeRotationTimers: function () {
      return timeouts.filter(function (t) { return !t.cleared && t.ms === 90000; });
    },
  };
}

// =====================================================================
// 1. Diptych unit tests
// =====================================================================

test('CommonsDiptych.isPortrait checks aspect_class and height/width > 1.12 threshold', function () {
  assert.equal(Diptych.isPortrait({ aspect_class: 'portrait', width: 1000, height: 1000 }), true);
  assert.equal(Diptych.isPortrait({ aspect_class: 'square', width: 1000, height: 1120 }), false);
  assert.equal(Diptych.isPortrait({ aspect_class: 'square', width: 1000, height: 1121 }), true);
  assert.equal(Diptych.isPortrait({ aspect_class: 'widescreen', width: 1920, height: 1080 }), false);
  assert.equal(Diptych.isPortrait({ width: 0, height: 1200 }), false);
  assert.equal(Diptych.isPortrait(null), false);
});

test('CommonsDiptych.findPartner prevents self-pairing, respects excludeIds, and handles single-portrait fallback', function () {
  const p1 = makePortrait('p1', { categories: ['portraits'], dominant_hex: '#b02020' });
  const l1 = makeLandscape('l1');

  // Single portrait in catalog -> must return null, NEVER self-pair
  assert.equal(Diptych.findPartner(p1, [p1, l1]), null);

  // Landscape primary -> null
  assert.equal(Diptych.findPartner(l1, [p1, makePortrait('p2')]), null);

  // ExcludeIds (both Set and Array) respected
  const p2 = makePortrait('p2', { categories: ['portraits'], dominant_hex: '#b22222' });
  const p3 = makePortrait('p3', { categories: ['botanical'], dominant_hex: '#228833' });
  assert.equal(Diptych.findPartner(p1, [p1, p2, p3], new Set(['p2'])).id, 'p3');
  assert.equal(Diptych.findPartner(p1, [p1, p2], ['p2']), null);
});

test('CommonsDiptych.findPartner prefers shared category first, then closest dominant_hex hue', function () {
  const primary = makePortrait('p-main', {
    categories: ['ukiyo_e', 'portraits'],
    dominant_hex: '#d92626', // hue ~0° (red)
  });

  // Candidate A: different category, exact same hue
  const diffCatSameHue = makePortrait('p-diff-cat', {
    categories: ['botanical'],
    dominant_hex: '#d92626',
  });
  // Candidate B: shared category, opposite hue (cyan)
  const sameCatFarHue = makePortrait('p-same-cat-far', {
    categories: ['ukiyo_e'],
    dominant_hex: '#26d9d9',
  });
  // Candidate C: shared category, close hue (magenta-red wrapping around 360°)
  const sameCatCloseHue = makePortrait('p-same-cat-close', {
    categories: ['ukiyo_e'],
    dominant_hex: '#d92655',
  });

  // Shared category beats closer hue in different category
  assert.equal(
    Diptych.findPartner(primary, [diffCatSameHue, sameCatFarHue]).id,
    'p-same-cat-far'
  );

  // Among shared category candidates, closest hue wins (including 0°/360° wraparound)
  assert.equal(
    Diptych.findPartner(primary, [diffCatSameHue, sameCatFarHue, sameCatCloseHue]).id,
    'p-same-cat-close'
  );
});

// =====================================================================
// 2. Ambient Audio unit tests (strict lazy AudioContext)
// =====================================================================

test('CommonsAmbientAudio NEVER touches or creates AudioContext while mode is off', function () {
  const mock = createFakeAudioHost();
  const ctrl = AmbientAudio.createController({ host: mock.host });

  assert.equal(ctrl.getMode(), 'off');
  assert.equal(ctrl.hasAudioContext(), false);

  ctrl.setMode('off');
  ctrl.suspend();
  ctrl.resume();
  ctrl.setMode('invalid_mode');

  assert.equal(mock.stats.ctorReads, 0, 'AudioContext property must never be accessed while off');
  assert.equal(mock.stats.created, 0, 'AudioContext must never be constructed while off');
  assert.equal(ctrl.hasAudioContext(), false);
});

test('CommonsAmbientAudio lazily initializes on museum_hush / gentle_rain and closes cleanly on off', function () {
  const mock = createFakeAudioHost();
  const ctrl = AmbientAudio.createController({ host: mock.host });

  ctrl.setMode('museum_hush');
  assert.equal(ctrl.getMode(), 'museum_hush');
  assert.equal(ctrl.hasAudioContext(), true);
  assert.equal(mock.stats.created, 1);
  assert.equal(mock.stats.buffersStarted, 1);
  assert.equal(mock.stats.oscillatorsStarted, 2);

  // Switch to gentle_rain reuses context, stops previous nodes, starts rain buffer
  ctrl.setMode('gentle_rain');
  assert.equal(ctrl.getMode(), 'gentle_rain');
  assert.equal(mock.stats.created, 1);
  assert.equal(mock.stats.buffersStarted, 2);
  assert.ok(mock.stats.stoppedNodes >= 3);

  // Suspend & resume on visibility changes
  ctrl.suspend();
  assert.equal(ctrl.isSuspended(), true);
  assert.equal(mock.stats.suspended, 1);

  ctrl.resume();
  assert.equal(ctrl.isSuspended(), false);
  assert.equal(mock.stats.resumed, 1);

  // Turning off closes AudioContext cleanly
  ctrl.setMode('off');
  assert.equal(ctrl.getMode(), 'off');
  assert.equal(ctrl.hasAudioContext(), false);
  assert.equal(mock.stats.closed, 1);
});

test('CommonsAmbientAudio degrades safely when Web Audio API is absent', function () {
  const ctrl = AmbientAudio.createController({ host: {} });
  assert.doesNotThrow(function () {
    ctrl.setMode('gentle_rain');
    ctrl.suspend();
    ctrl.resume();
    ctrl.setMode('off');
  });
  assert.equal(ctrl.hasAudioContext(), false);
});

// =====================================================================
// 3. Pure helpers: Ambient dimming, Clock placement, Screensaver query
// =====================================================================

test('computeDimOpacity computes expected opacity across all modes and autoDusk hours', function () {
  const app = bootPresentationApp();
  const P = app.sandbox.CommonsPresentation;

  // Fixed modes
  assert.equal(P.computeDimOpacity('off', 23), 0);
  assert.equal(P.computeDimOpacity('dim70', 12), 0.3);
  assert.equal(P.computeDimOpacity('dim45', 12), 0.55);

  // autoDusk: 07:00-19:00 -> 0, 19:00-21:00 -> 0.22, 21:00-07:00 -> 0.42
  assert.equal(P.computeDimOpacity('autoDusk', 7), 0);
  assert.equal(P.computeDimOpacity('autoDusk', 13), 0);
  assert.equal(P.computeDimOpacity('autoDusk', 18), 0);
  assert.equal(P.computeDimOpacity('autoDusk', 19), 0.22);
  assert.equal(P.computeDimOpacity('autoDusk', 20), 0.22);
  assert.equal(P.computeDimOpacity('autoDusk', 21), 0.42);
  assert.equal(P.computeDimOpacity('autoDusk', 23), 0.42);
  assert.equal(P.computeDimOpacity('autoDusk', 0), 0.42);
  assert.equal(P.computeDimOpacity('autoDusk', 6), 0.42);

  // Screensaver gentle dim applies only when night_dim === 'off'
  assert.equal(P.computeEffectiveDimOpacity('off', 12, true), 0.2);
  assert.equal(P.computeEffectiveDimOpacity('dim45', 12, true), 0.55);
  assert.equal(P.computeEffectiveDimOpacity('off', 12, false), 0);
});

test('computeClockPlacement rotates through all 4 corners and shifts micro pixel offsets', function () {
  const app = bootPresentationApp();
  const P = app.sandbox.CommonsPresentation;

  const p0 = P.computeClockPlacement(0);
  const p1 = P.computeClockPlacement(1);
  const p2 = P.computeClockPlacement(2);
  const p3 = P.computeClockPlacement(3);
  const p4 = P.computeClockPlacement(4);

  assert.deepEqual(
    [p0.corner, p1.corner, p2.corner, p3.corner, p4.corner],
    ['bottom-right', 'top-right', 'top-left', 'bottom-left', 'bottom-right']
  );
  // Returning to bottom-right on step 4 must shift pixel offset for OLED burn-in safety
  assert.notEqual(p4.right, p0.right);
});

test('parseScreensaverQuery detects mode=screensaver safely', function () {
  const app = bootPresentationApp();
  const P = app.sandbox.CommonsPresentation;

  assert.equal(P.parseScreensaverQuery('?mode=screensaver'), true);
  assert.equal(P.parseScreensaverQuery('?lang=ko&mode=screensaver&v=2'), true);
  assert.equal(P.parseScreensaverQuery('?mode=gallery'), false);
  assert.equal(P.parseScreensaverQuery(''), false);
  assert.equal(P.parseScreensaverQuery(null), false);
});

// =====================================================================
// 4. Full app.js integration tests
// =====================================================================

test('Pin/Hold pauses rotation, toggles via Space/P/Media keys, persists, and recovers from stale pin IDs', function () {
  const a1 = makeLandscape('work-1');
  const a2 = makeLandscape('work-2');
  const storage = createMemoryStorage();
  const app = bootPresentationApp({ storage: storage, artworks: [a1, a2] });
  app.loadAllPendingImages();

  assert.ok(app.activeRotationTimers().length > 0, 'rotation timer armed initially');

  // Press Space (32) to pin current artwork
  app.sendKey(32, ' ');
  const savedAfterPin = JSON.parse(storage.getItem(SETTINGS_KEY));
  assert.ok(savedAfterPin.pinned_artwork_id === a1.id || savedAfterPin.pinned_artwork_id === a2.id);
  const pinnedId = savedAfterPin.pinned_artwork_id;
  assert.equal(app.activeRotationTimers().length, 0, 'rotation timer must pause while pinned');
  assert.equal(app.element('toast-pill').textContent, 'Artwork pinned to wall');

  // Reboot with persisted valid pin -> must boot directly to the pinned artwork with rotation paused
  const rebooted = bootPresentationApp({ storage: storage, artworks: [a1, a2] });
  rebooted.loadAllPendingImages();
  const activeImg = rebooted.element('frame-img-' + rebooted.activeSlotSuffix());
  const expectedUrl = pinnedId === a1.id ? a1.image_url : a2.image_url;
  assert.equal(activeImg.src, expectedUrl, 'reboot restores pinned artwork');
  assert.equal(rebooted.activeRotationTimers().length, 0, 'rotation stays paused after reboot');

  // Press MediaPlayPause (179) to unpin
  rebooted.sendKey(179, 'MediaPlayPause');
  const savedAfterUnpin = JSON.parse(storage.getItem(SETTINGS_KEY));
  assert.equal(savedAfterUnpin.pinned_artwork_id, null);
  assert.ok(rebooted.activeRotationTimers().length > 0, 'rotation resumes after unpin');
  assert.equal(rebooted.element('toast-pill').textContent, 'Artwork unpinned — resuming rotation');

  // Press P (80) and Play (415) / Pause (19) also toggle cleanly
  rebooted.sendKey(80, 'p');
  assert.equal(JSON.parse(storage.getItem(SETTINGS_KEY)).pinned_artwork_id, pinnedId);
  rebooted.sendKey(19, 'MediaPause');
  assert.equal(JSON.parse(storage.getItem(SETTINGS_KEY)).pinned_artwork_id, null);
  rebooted.sendKey(415, 'MediaPlay');
  assert.equal(JSON.parse(storage.getItem(SETTINGS_KEY)).pinned_artwork_id, pinnedId);

  // Stale pin recovery: pin ID absent from catalog must clear gracefully instead of blank screen
  const staleStorage = createMemoryStorage({
    [SETTINGS_KEY]: JSON.stringify({ pinned_artwork_id: 'deleted-artwork-999' }),
  });
  const recovered = bootPresentationApp({ storage: staleStorage, artworks: [a1, a2] });
  recovered.loadAllPendingImages();
  assert.equal(JSON.parse(staleStorage.getItem(SETTINGS_KEY)).pinned_artwork_id, null);
  assert.equal(recovered.element('empty-state').classList.contains('is-hidden'), true);
  const recoveredImg = recovered.element('frame-img-' + recovered.activeSlotSuffix());
  assert.ok(recoveredImg.src === a1.image_url || recoveredImg.src === a2.image_url);
});

test('Auto-Diptych renders side-by-side 2-frame layout, updates caption & placard, and falls back when 1 portrait or widescreen/fullBleed', function () {
  const p1 = makePortrait('p1', { categories: ['portraits'], dominant_hex: '#b03020', title: 'Girl Left' });
  const p2 = makePortrait('p2', { categories: ['portraits'], dominant_hex: '#b43424', title: 'Boy Right' });
  const storage = createMemoryStorage({
    [SETTINGS_KEY]: JSON.stringify({ diptych_mode: 'auto', mat_style: 'darkGallery' }),
  });

  const app = bootPresentationApp({ storage: storage, artworks: [p1, p2] });
  app.loadAllPendingImages();

  const suffix = app.activeSlotSuffix();
  const layer = app.element('frame-layer-' + suffix);
  const img1 = app.element('frame-img-' + suffix);
  const img2 = app.element('frame-img-' + suffix + '2');
  const bevel2 = app.element('frame-bevel-' + suffix + '2');

  assert.equal(layer.classList.contains('is-diptych'), true);
  assert.equal(bevel2.classList.contains('is-hidden'), false);
  assert.ok(img1.src && img2.src);
  assert.notEqual(img1.src, img2.src, 'diptych must never show the same artwork twice');

  // Caption shows both Left Work and Right Work
  app.emitRoot('mousemove');
  const captionText = app.element('artwork-caption').textContent;
  assert.match(captionText, /Left Work:/);
  assert.match(captionText, /Right Work:/);

  // Placard shows both Left Work and companion Right Work + Pin chip
  app.sendKey(13, 'Enter');
  const placardText = app.element('placard-overlay').textContent;
  assert.match(placardText, /Left Work/);
  assert.match(placardText, /Right Work/);
  assert.ok(app.findFocusId('placard-overlay', 'placard-pin'));
  app.sendKey(27, 'Escape');

  // Switching to fullBleed disables diptych cleanly
  app.sendKey(40, 'ArrowDown');
  app.findFocusId('shelf-overlay', 'mat-fullBleed').click();
  app.loadAllPendingImages();
  const fbSuffix = app.activeSlotSuffix();
  assert.equal(app.element('frame-layer-' + fbSuffix).classList.contains('is-diptych'), false);
  assert.equal(app.element('frame-bevel-' + fbSuffix + '2').classList.contains('is-hidden'), true);

  // Single-portrait feed falls back to single-frame without self-pairing
  const singleApp = bootPresentationApp({ artworks: [p1] });
  singleApp.loadAllPendingImages();
  const sSuffix = singleApp.activeSlotSuffix();
  assert.equal(singleApp.element('frame-layer-' + sSuffix).classList.contains('is-diptych'), false);
  assert.equal(singleApp.element('frame-bevel-' + sSuffix + '2').classList.contains('is-hidden'), true);
  assert.equal(singleApp.element('frame-img-' + sSuffix + '2').src, '');
});

test('Auto-Diptych falls back to single-frame cleanly when companion image fails to load', function () {
  const p1 = makePortrait('p1', { categories: ['portraits'] });
  const p2 = makePortrait('p2', { categories: ['portraits'] });
  const app = bootPresentationApp({ artworks: [p1, p2] });

  // Simulate primary succeeding and companion failing
  const imgA = app.element('frame-img-a');
  const imgA2 = app.element('frame-img-a2');
  assert.ok(imgA.src && imgA2.src);
  imgA.onload();
  imgA2.onerror();

  assert.equal(app.element('frame-layer-a').classList.contains('is-active'), true);
  assert.equal(app.element('frame-layer-a').classList.contains('is-diptych'), false);
  assert.equal(app.element('frame-bevel-a2').classList.contains('is-hidden'), true);
  assert.equal(app.element('empty-state').classList.contains('is-hidden'), true);
});

test('Enhanced museum mats, ambient dimming, minimal burn-in-safe clock, and lazy ambient audio work and persist via Shelf', function () {
  const p1 = makeLandscape('l1');
  const storage = createMemoryStorage();
  const app = bootPresentationApp({ storage: storage, artworks: [p1] });
  app.loadAllPendingImages();

  // Default state: darkGallery, dim 0, clock hidden, AudioContext untouched
  assert.equal(app.element('ambient-dim-veil').style.opacity, '0');
  assert.equal(app.element('gallery-clock').classList.contains('is-hidden'), true);
  assert.equal(app.audioStats.ctorReads, 0, 'AudioContext untouched on default boot');
  assert.equal(app.audioStats.created, 0);

  // Open Shelf
  app.sendKey(40, 'ArrowDown');

  // 1. Test new museum mat options
  app.findFocusId('shelf-overlay', 'mat-museumWhite').click();
  assert.equal(app.element('frame-layer-' + app.activeSlotSuffix()).classList.contains('is-museum-white'), true);

  app.findFocusId('shelf-overlay', 'mat-charcoalMatte').click();
  assert.equal(app.element('frame-layer-' + app.activeSlotSuffix()).classList.contains('is-charcoal-matte'), true);

  app.findFocusId('shelf-overlay', 'mat-warmLinen').click();
  assert.equal(app.element('frame-layer-' + app.activeSlotSuffix()).classList.contains('is-warm-linen'), true);

  // 2. Test Ambient Dimming
  app.findFocusId('shelf-overlay', 'dim-dim70').click();
  assert.equal(app.element('ambient-dim-veil').style.opacity, '0.3');

  app.findFocusId('shelf-overlay', 'dim-dim45').click();
  assert.equal(app.element('ambient-dim-veil').style.opacity, '0.55');

  // 3. Test Minimal Gallery Clock & 3-minute corner shift
  app.findFocusId('shelf-overlay', 'clock-minimal').click();
  const clockEl = app.element('gallery-clock');
  assert.equal(clockEl.classList.contains('is-hidden'), false);
  assert.equal(clockEl.getAttribute('data-corner'), 'bottom-right');

  const shiftInterval = app.intervals.find(function (t) { return !t.cleared && t.ms === 180000; });
  assert.ok(shiftInterval, '3-minute burn-in-safe shift interval must be scheduled');
  shiftInterval.fn();
  assert.equal(clockEl.getAttribute('data-corner'), 'top-right');
  shiftInterval.fn();
  assert.equal(clockEl.getAttribute('data-corner'), 'top-left');
  shiftInterval.fn();
  assert.equal(clockEl.getAttribute('data-corner'), 'bottom-left');

  // 4. Test Ambient Audio opt-in lazy creation, visibility suspend/resume, and clean off
  assert.equal(app.audioStats.created, 0, 'Still zero AudioContext before enabling audio');
  app.findFocusId('shelf-overlay', 'audio-gentle_rain').click();
  assert.equal(app.audioStats.created, 1, 'AudioContext created lazily when user enables gentle_rain');

  // Hide app -> suspends audio and stops clock interval
  app.setHidden(true);
  assert.equal(app.audioStats.suspended, 1);
  assert.equal(shiftInterval.cleared, true);

  // Show app -> resumes audio and reschedules clock
  app.setHidden(false);
  assert.equal(app.audioStats.resumed, 1);

  // Verify settings persisted cleanly in commons_frame.frame_settings.v1
  const persisted = JSON.parse(storage.getItem(SETTINGS_KEY));
  assert.equal(persisted.mat_style, 'warmLinen');
  assert.equal(persisted.night_dim, 'dim45');
  assert.equal(persisted.clock_mode, 'minimal');
  assert.equal(persisted.ambient_audio, 'gentle_rain');

  // Turn audio back off -> closes AudioContext
  app.findFocusId('shelf-overlay', 'audio-off').click();
  assert.equal(app.audioStats.closed, 1);
});

test('Screensaver query (?mode=screensaver) applies gentle default dim and suppresses exit dialog', function () {
  const app = bootPresentationApp({ search: '?mode=screensaver', artworks: [makeLandscape('s1')] });
  app.loadAllPendingImages();

  assert.equal(app.element('ambient-dim-veil').style.opacity, '0.2');

  // Back/Escape exits quietly without opening exit confirmation dialog
  app.sendKey(27, 'Escape');
  assert.equal(app.element('exit-overlay').classList.contains('is-hidden'), true);
  assert.equal(app.closeCalls(), 1);
});

test('Settings validation falls back safely on invalid values and diptych respects diptych_mode=off and aspect_filter=widescreen', function () {
  const p1 = makePortrait('p1', { categories: ['portraits'] });
  const p2 = makePortrait('p2', { categories: ['portraits'] });
  const l1 = makeLandscape('l1', { categories: ['landscapes'] });

  // Invalid persisted values fall back cleanly to defaults
  const badStorage = createMemoryStorage({
    [SETTINGS_KEY]: JSON.stringify({
      mat_style: 'neonGold',
      diptych_mode: 'triptych',
      night_dim: 'midnight99',
      clock_mode: 'analog',
      ambient_audio: 'jazz',
      pinned_artwork_id: '   ',
    }),
  });
  const app = bootPresentationApp({ storage: badStorage, artworks: [p1, p2, l1] });
  app.loadAllPendingImages();
  assert.equal(app.audioStats.ctorReads, 0, 'invalid ambient_audio must fall back to off without touching AudioContext');
  assert.equal(app.element('ambient-dim-veil').style.opacity, '0');
  assert.equal(app.element('gallery-clock').classList.contains('is-hidden'), true);

  // Switching diptych_mode to off disables diptych for portraits
  app.sendKey(40, 'ArrowDown');
  app.findFocusId('shelf-overlay', 'diptych-off').click();
  app.loadAllPendingImages();
  const offSuffix = app.activeSlotSuffix();
  assert.equal(app.element('frame-layer-' + offSuffix).classList.contains('is-diptych'), false);
  assert.equal(JSON.parse(badStorage.getItem(SETTINGS_KEY)).diptych_mode, 'off');

  // Re-enable diptych, then switch aspect_filter to widescreen -> no portraits or diptych
  app.findFocusId('shelf-overlay', 'diptych-auto').click();
  app.findFocusId('shelf-overlay', 'aspect-widescreen').click();
  app.loadAllPendingImages();
  const wsSuffix = app.activeSlotSuffix();
  assert.equal(app.element('frame-layer-' + wsSuffix).classList.contains('is-diptych'), false);
  assert.equal(app.element('frame-img-' + wsSuffix).src, l1.image_url);

  // Pin toggle inside Shelf and pagehide audio cleanup
  app.findFocusId('shelf-overlay', 'settings-pin').click();
  assert.equal(JSON.parse(badStorage.getItem(SETTINGS_KEY)).pinned_artwork_id, l1.id);
  app.findFocusId('shelf-overlay', 'audio-museum_hush').click();
  assert.equal(app.audioStats.created, 1);
  app.emitPageHide();
  assert.equal(app.audioStats.suspended, 1);
});
