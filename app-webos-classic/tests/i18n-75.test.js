'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const CatalogModule = require('../js/catalog.js');
const localesMeta = JSON.parse(
  fs.readFileSync(path.resolve(__dirname, '../../shared/l10n/locales-meta.json'), 'utf8')
);
const starterCatalog = require('../js/starter-catalog.generated.js');

const JS_DIR = path.resolve(__dirname, '../js');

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

function matchesSelector(el, selector) {
  if (!el || !selector) return false;
  var attrMatch = selector.match(/^\[([a-zA-Z0-9_-]+)="([^"]*)"\]$/);
  if (attrMatch) {
    return el.getAttribute(attrMatch[1]) === attrMatch[2];
  }
  if (selector.charAt(0) === '.') {
    return el.classList.contains(selector.substring(1));
  }
  return el.tagName === selector.toUpperCase();
}

function findAll(root, selector, out) {
  var results = out || [];
  if (!root || !Array.isArray(root.children)) return results;
  for (var i = 0; i < root.children.length; i += 1) {
    var child = root.children[i];
    if (matchesSelector(child, selector)) {
      results.push(child);
    }
    findAll(child, selector, results);
  }
  return results;
}

function collectText(el) {
  if (!el) return '';
  var out = el._textContent || '';
  if (Array.isArray(el.children)) {
    for (var i = 0; i < el.children.length; i += 1) {
      out += ' ' + collectText(el.children[i]);
    }
  }
  return out;
}

function createMockEl(doc, tag, id) {
  var el = {
    tagName: (tag || 'div').toUpperCase(),
    id: id || '',
    className: '',
    style: {},
    attributes: {},
    children: [],
    listeners: {},
    _textContent: '',
    _innerHTML: '',
    onload: null,
    onerror: null,
    src: '',
    async: false,
    scrollTop: 0,
    setAttribute: function (k, v) { el.attributes[k] = String(v); },
    getAttribute: function (k) {
      return Object.prototype.hasOwnProperty.call(el.attributes, k) ? el.attributes[k] : null;
    },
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
      var idx = el.children.indexOf(child);
      if (idx !== -1) el.children.splice(idx, 1);
    },
    addEventListener: function (evt, fn) {
      if (!el.listeners[evt]) el.listeners[evt] = [];
      el.listeners[evt].push(fn);
    },
    focus: function () { doc.activeElement = el; },
    click: function () {
      (el.listeners.click || []).forEach(function (fn) {
        fn({ stopPropagation: function () {}, target: el });
      });
    },
    getBoundingClientRect: function () { return { left: 0, top: 0, width: 100, height: 40 }; },
    querySelectorAll: function (sel) { return findAll(el, sel, []); },
    querySelector: function (sel) {
      var hits = findAll(el, sel, []);
      return hits.length > 0 ? hits[0] : null;
    },
  };
  el.classList = {
    add: function (cls) {
      var parts = el.className.split(/\s+/).filter(Boolean);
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

function bootApp(opts) {
  var options = opts || {};
  var docListeners = {};
  var ids = {};
  var doc = {
    title: '',
    hidden: false,
    activeElement: null,
    documentElement: null,
    head: null,
    body: null,
    getElementById: function (id) { return ids[id] || null; },
    createElement: function (tag) { return createMockEl(doc, tag, ''); },
    addEventListener: function (evt, fn) {
      if (!docListeners[evt]) docListeners[evt] = [];
      docListeners[evt].push(fn);
    },
  };
  doc.documentElement = createMockEl(doc, 'html', '');
  doc.documentElement.lang = 'en';
  doc.documentElement.dir = 'ltr';
  doc.head = createMockEl(doc, 'head', '');
  doc.body = createMockEl(doc, 'body', '');

  [
    'gallery-root',
    'frame-stage',
    'frame-layer-a',
    'frame-layer-b',
    'frame-img-a',
    'frame-img-b',
    'frame-img-a2',
    'frame-img-b2',
    'frame-bevel-a2',
    'frame-bevel-b2',
    'ambient-dim-veil',
    'gallery-clock',
    'empty-state',
    'location-pill',
    'artwork-caption',
    'hover-controls',
    'toast-pill',
    'placard-overlay',
    'shelf-overlay',
    'language-overlay',
    'exit-overlay',
  ].forEach(function (id) {
    ids[id] = createMockEl(doc, 'div', id);
    if (id.indexOf('overlay') !== -1) {
      ids[id].className = 'overlay-backdrop is-hidden';
    }
  });

  var storage = createMemoryStorage(options.storage || {});
  var nav = options.navigator || { language: 'en-US', languages: ['en-US'] };
  var sandbox = {
    console: console,
    document: doc,
    localStorage: storage,
    navigator: nav,
    location: { search: '' },
    URL: URL,
    Set: Set,
    Map: Map,
    JSON: JSON,
    Math: Math,
    Date: Date,
    Intl: Intl,
    Object: Object,
    Array: Array,
    String: String,
    Number: Number,
    Boolean: Boolean,
    RegExp: RegExp,
    Promise: Promise,
    isFinite: isFinite,
    parseInt: parseInt,
    decodeURIComponent: decodeURIComponent,
    setTimeout: function () { return 1; },
    clearTimeout: function () {},
    setInterval: function () { return 1; },
    clearInterval: function () {},
    Image: function () { return createMockEl(doc, 'img', ''); },
    fetch: function () { return Promise.reject(new Error('offline')); },
    COMMONS_CDN_BASE_URL: 'https://media.example.test',
    COMMONS_STARTER_CATALOG: starterCatalog,
  };
  if (options.nativeLocales !== undefined) {
    sandbox.COMMONS_NATIVE_LOCALES = options.nativeLocales;
  }
  if (options.pendingLocales !== undefined) {
    sandbox.__COMMONS_PENDING_LOCALES__ = options.pendingLocales;
  }
  if (options.webOS !== undefined) {
    sandbox.webOS = options.webOS;
  }
  if (options.tizen !== undefined) {
    sandbox.tizen = options.tizen;
  }

  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;
  sandbox.self = sandbox;

  var scripts = [
    'webOSTV.js',
    'tv-platform.js',
    'l10n.generated.js',
    'palettes.js',
    'exhibitions.generated.js',
    'taste-engine.js',
    'catalog.js',
    'feed-client.js',
    'qr.js',
    'diptych.js',
    'app.js',
  ];
  scripts.forEach(function (file) {
    var src = fs.readFileSync(path.join(JS_DIR, file), 'utf8');
    vm.runInNewContext(src, sandbox, { filename: file });
  });

  function sendKey(keyCode, keyName) {
    var ev = {
      keyCode: keyCode,
      which: keyCode,
      key: keyName || '',
      preventDefault: function () {},
    };
    (docListeners.keydown || []).forEach(function (fn) { fn(ev); });
  }

  function injectedLocaleScripts() {
    return doc.head.children.filter(function (child) {
      return child.tagName === 'SCRIPT' && child.src && child.src.indexOf('js/l10n/') === 0;
    });
  }

  return {
    sandbox: sandbox,
    doc: doc,
    ids: ids,
    storage: storage,
    sendKey: sendKey,
    injectedLocaleScripts: injectedLocaleScripts,
  };
}

test('CatalogModule supports all 75 locales from locales-meta.json with RTL set and native names', function () {
  assert.equal(localesMeta.locales.length, 75);
  assert.equal(CatalogModule.SUPPORTED_LOCALE_LIST.length, 75);
  assert.deepEqual(CatalogModule.SUPPORTED_LOCALE_LIST, localesMeta.locales);

  localesMeta.locales.forEach(function (code) {
    assert.ok(CatalogModule.SUPPORTED_LOCALES.has(code), 'missing in SUPPORTED_LOCALES: ' + code);
    assert.equal(CatalogModule.resolveLocale(code), code, 'resolveLocale round-trip failed for ' + code);
    assert.ok(
      typeof CatalogModule.LOCALE_NAMES[code] === 'string' && CatalogModule.LOCALE_NAMES[code].trim().length > 0,
      'missing native name for ' + code
    );
  });

  assert.deepEqual(Array.from(CatalogModule.RTL_LOCALES).sort(), ['ar', 'fa', 'he', 'ps', 'ur']);
});

test('resolveLocale & isRtlLocale handle BCP-47, script tags, legacy aliases, and Tizen POSIX tags', function () {
  var resolveLocale = CatalogModule.resolveLocale;
  var isRtlLocale = CatalogModule.isRtlLocale;

  // Traditional vs Simplified Chinese
  assert.equal(resolveLocale('zh-TW'), 'zh_TW');
  assert.equal(resolveLocale('zh_TW'), 'zh_TW');
  assert.equal(resolveLocale('zh-HK'), 'zh_TW');
  assert.equal(resolveLocale('zh-MO'), 'zh_TW');
  assert.equal(resolveLocale('zh-Hant'), 'zh_TW');
  assert.equal(resolveLocale('zh-Hant-TW'), 'zh_TW');
  assert.equal(resolveLocale('zh_TW.UTF-8'), 'zh_TW');
  assert.equal(resolveLocale('zh_HK.utf8'), 'zh_TW');
  assert.equal(resolveLocale('zh-CN'), 'zh');
  assert.equal(resolveLocale('zh-SG'), 'zh');
  assert.equal(resolveLocale('zh-Hans'), 'zh');
  assert.equal(resolveLocale('zh-Hans-TW'), 'zh');
  assert.equal(resolveLocale('zh_CN.UTF-8'), 'zh');
  assert.equal(resolveLocale('zh'), 'zh');

  // Tizen POSIX tags (.UTF-8, .utf8, @modifier)
  assert.equal(resolveLocale('ko_KR.UTF-8'), 'ko');
  assert.equal(resolveLocale('es_ES.utf8'), 'es');
  assert.equal(resolveLocale('fr_FR.ISO-8859-1@euro'), 'fr');
  assert.equal(resolveLocale('sr_RS@latin'), 'sr');
  assert.equal(resolveLocale('he_IL.UTF-8'), 'he');
  assert.equal(resolveLocale('ar_SA.UTF-8'), 'ar');

  // Legacy aliases & script subtags
  assert.equal(resolveLocale('no'), 'nb');
  assert.equal(resolveLocale('no-NO'), 'nb');
  assert.equal(resolveLocale('nn'), 'nb');
  assert.equal(resolveLocale('nn-NO'), 'nb');
  assert.equal(resolveLocale('nb-NO'), 'nb');
  assert.equal(resolveLocale('tl'), 'fil');
  assert.equal(resolveLocale('tl-PH'), 'fil');
  assert.equal(resolveLocale('fil-PH'), 'fil');
  assert.equal(resolveLocale('iw'), 'he');
  assert.equal(resolveLocale('iw-IL'), 'he');
  assert.equal(resolveLocale('in'), 'id');
  assert.equal(resolveLocale('in-ID'), 'id');
  assert.equal(resolveLocale('mo'), 'ro');
  assert.equal(resolveLocale('mo-MD'), 'ro');
  assert.equal(resolveLocale('sh'), 'hr');
  assert.equal(resolveLocale('sh-HR'), 'hr');
  assert.equal(resolveLocale('sr-Latn'), 'sr');
  assert.equal(resolveLocale('sr-Cyrl'), 'sr');
  assert.equal(resolveLocale('sr-Latn-RS'), 'sr');

  // Truly unsupported -> en
  assert.equal(resolveLocale('eo'), 'en');
  assert.equal(resolveLocale('xx-ZZ'), 'en');
  assert.equal(resolveLocale(''), 'en');
  assert.equal(resolveLocale(null), 'en');

  // RTL detection
  ['ar', 'ar-EG', 'he', 'iw-IL', 'he_IL.UTF-8', 'fa', 'fa-IR', 'ur', 'ur-PK', 'ps', 'ps-AF'].forEach(function (tag) {
    assert.equal(isRtlLocale(tag), true, 'expected RTL for ' + tag);
  });
  ['en', 'ko', 'fr-FR', 'zh_TW', 'sv-SE', 'eo', '', null].forEach(function (tag) {
    assert.equal(isRtlLocale(tag), false, 'expected LTR for ' + tag);
  });
});

test('detectSystemLocale prioritizes ordered language list then fallbackTag then en', function () {
  var detectSystemLocale = CatalogModule.detectSystemLocale;

  assert.equal(detectSystemLocale(['eo', 'xx-ZZ', 'zh-HK', 'fr-FR'], 'de-DE'), 'zh_TW');
  assert.equal(detectSystemLocale(['eo', 'xx'], 'ko_KR.UTF-8'), 'ko');
  assert.equal(detectSystemLocale(['eo', 'xx'], 'zz-YY'), 'en');
  assert.equal(detectSystemLocale(null, 'ar-AE'), 'ar');
  assert.equal(detectSystemLocale([], 'iw-IL'), 'he');
});

test('app.js detects COMMONS_NATIVE_LOCALES, sets RTL dir, lazy-loads script once, and re-renders on __COMMONS_REGISTER_LOCALE__', function () {
  var env = bootApp({
    nativeLocales: ['eo', 'ar-SA'],
    navigator: { languages: ['fr-FR'], language: 'fr-FR' },
  });

  // Immediately sets RTL & lang="ar" on boot
  assert.equal(env.doc.documentElement.lang, 'ar');
  assert.equal(env.doc.documentElement.dir, 'rtl');
  assert.equal(env.ids['gallery-root'].classList.contains('is-rtl'), true);

  // Injects js/l10n/ar.js exactly once
  var scripts = env.injectedLocaleScripts();
  assert.equal(scripts.length, 1);
  assert.equal(scripts[0].src, 'js/l10n/ar.js');
  assert.equal(scripts[0].async, true);

  // Open shelf before ar.js finishes -> English fallback strings shown
  env.sendKey(40, 'ArrowDown');
  assert.equal(env.ids['shelf-overlay'].classList.contains('is-hidden'), false);
  assert.ok(collectText(env.ids['shelf-overlay']).indexOf('Frame Settings') !== -1);

  // Execute the real generated ar.js pack in the sandbox -> triggers __COMMONS_REGISTER_LOCALE__
  var arSrc = fs.readFileSync(path.join(JS_DIR, 'l10n/ar.js'), 'utf8');
  vm.runInNewContext(arSrc, env.sandbox, { filename: 'ar.js' });

  // Shelf immediately re-rendered with Arabic strings without reopening!
  var shelfText = collectText(env.ids['shelf-overlay']);
  assert.ok(shelfText.indexOf('إعدادات الإطار') !== -1, 'expected Arabic Frame Settings heading');
  assert.ok(shelfText.indexOf('مختارات لك') !== -1, 'expected Arabic For You label');
  assert.equal(env.doc.documentElement.dir, 'rtl');

  // Re-selecting auto does not inject a duplicate script for ar
  env.ids['shelf-overlay'].querySelector('[data-focus-id="lang-auto"]').click();
  assert.equal(env.injectedLocaleScripts().length, 1);
});

test('app.js flushes __COMMONS_PENDING_LOCALES__ on startup without duplicate script injection', function () {
  var hePack = require('../js/l10n/he.js');
  var env = bootApp({
    navigator: { languages: ['iw-IL'], language: 'iw-IL' },
    pendingLocales: { he: hePack },
  });

  assert.equal(env.doc.documentElement.lang, 'he');
  assert.equal(env.doc.documentElement.dir, 'rtl');
  assert.equal(env.ids['gallery-root'].classList.contains('is-rtl'), true);
  assert.equal(env.injectedLocaleScripts().length, 0);

  env.sendKey(40, 'ArrowDown');
  var shelfText = collectText(env.ids['shelf-overlay']);
  assert.ok(shelfText.indexOf(hePack.ui.shelf_settings) !== -1);
});

test('app.js detects Samsung Tizen POSIX locale via tizen.systeminfo.getPropertyValue("LOCALE")', function () {
  var tizenCallback = null;
  var requestedKey = null;
  var env = bootApp({
    navigator: { languages: ['en-US'], language: 'en-US' },
    tizen: {
      systeminfo: {
        getPropertyValue: function (key, onSuccess) {
          requestedKey = key;
          tizenCallback = onSuccess;
        },
      },
    },
  });

  assert.equal(requestedKey, 'LOCALE');
  assert.equal(typeof tizenCallback, 'function');
  assert.equal(env.doc.documentElement.lang, 'en');
  assert.equal(env.doc.documentElement.dir, 'ltr');

  // Simulate async Tizen callback returning Persian POSIX locale
  tizenCallback({ language: 'fa_IR.UTF-8' });
  assert.equal(env.doc.documentElement.lang, 'fa');
  assert.equal(env.doc.documentElement.dir, 'rtl');
  assert.equal(env.ids['gallery-root'].classList.contains('is-rtl'), true);

  var scripts = env.injectedLocaleScripts();
  assert.equal(scripts.length, 1);
  assert.equal(scripts[0].src, 'js/l10n/fa.js');
});

test('app.js detects LG webOS locale asynchronously and resolves zh-Hant-TW to zh_TW', function () {
  var webosSuccess = null;
  var env = bootApp({
    navigator: { languages: ['en-US'], language: 'en-US' },
    webOS: {
      service: {
        request: function (uri, opts) {
          if (uri === 'luna://com.webos.settingsservice' && opts && opts.onSuccess) {
            webosSuccess = opts.onSuccess;
          }
        },
      },
    },
  });

  assert.equal(typeof webosSuccess, 'function');
  webosSuccess({
    settings: { localeInfo: { locales: { UI: 'zh-Hant-TW' } } },
  });

  assert.equal(env.doc.documentElement.lang, 'zh-TW');
  assert.equal(env.doc.documentElement.dir, 'ltr');
  assert.equal(env.ids['gallery-root'].classList.contains('is-rtl'), false);

  var scripts = env.injectedLocaleScripts();
  assert.equal(scripts.length, 1);
  assert.equal(scripts[0].src, 'js/l10n/zh_TW.js');
});

test('app.js handles dynamic script onerror gracefully (Vega fallback to English without errors)', function () {
  var env = bootApp({
    navigator: { languages: ['pl-PL'], language: 'pl-PL' },
  });

  var scripts = env.injectedLocaleScripts();
  assert.equal(scripts.length, 1);
  assert.equal(scripts[0].src, 'js/l10n/pl.js');

  // Simulate Vega blocking file:// sibling script load
  assert.doesNotThrow(function () {
    scripts[0].onerror(new Error('blocked'));
  });

  env.sendKey(40, 'ArrowDown');
  var shelfText = collectText(env.ids['shelf-overlay']);
  assert.ok(shelfText.indexOf('Frame Settings') !== -1);
  assert.equal(env.injectedLocaleScripts().length, 1);
});

test('10-foot 75-language picker overlay opens from shelf, restores focus on Back/Escape, and selects any of 75 locales', function () {
  var env = bootApp({
    navigator: { languages: ['en-US'], language: 'en-US' },
  });

  // Open shelf
  env.sendKey(40, 'ArrowDown');
  var shelf = env.ids['shelf-overlay'];
  var pickerOverlay = env.ids['language-overlay'];
  assert.equal(shelf.classList.contains('is-hidden'), false);
  assert.equal(pickerOverlay.classList.contains('is-hidden'), true);

  // Quick chips + All 75 Languages chip present
  assert.ok(shelf.querySelector('[data-focus-id="lang-auto"]'));
  assert.ok(shelf.querySelector('[data-focus-id="lang-en"]'));
  assert.ok(shelf.querySelector('[data-focus-id="lang-ko"]'));
  var allPickerChip = shelf.querySelector('[data-focus-id="lang-all-picker"]');
  assert.ok(allPickerChip);
  assert.ok(collectText(allPickerChip).indexOf('All 75 Languages') !== -1);
  assert.ok(collectText(allPickerChip).indexOf('English') !== -1);

  // Click All 75 Languages -> opens #language-overlay with System Default + all 75 locales
  allPickerChip.click();
  assert.equal(pickerOverlay.classList.contains('is-hidden'), false);
  assert.ok(pickerOverlay.querySelector('[data-focus-id="lang-pick-auto"]'));

  localesMeta.locales.forEach(function (code) {
    var btn = pickerOverlay.querySelector('[data-focus-id="lang-pick-' + code + '"]');
    assert.ok(btn, 'missing picker chip for locale: ' + code);
    assert.ok(
      collectText(btn).indexOf(CatalogModule.LOCALE_NAMES[code]) !== -1,
      'missing native name for ' + code
    );
  });

  // Escape closes #language-overlay and restores focus to lang-all-picker in shelf (shelf stays open!)
  env.sendKey(27, 'Escape');
  assert.equal(pickerOverlay.classList.contains('is-hidden'), true);
  assert.equal(shelf.classList.contains('is-hidden'), false);
  assert.equal(env.doc.activeElement.getAttribute('data-focus-id'), 'lang-all-picker');

  // Re-open picker and test webOS Back (461) closes picker and restores focus to lang-all-picker
  shelf.querySelector('[data-focus-id="lang-all-picker"]').click();
  assert.equal(pickerOverlay.classList.contains('is-hidden'), false);
  env.sendKey(461, 'GoBack');
  assert.equal(pickerOverlay.classList.contains('is-hidden'), true);
  assert.equal(shelf.classList.contains('is-hidden'), false);
  assert.equal(env.doc.activeElement.getAttribute('data-focus-id'), 'lang-all-picker');

  // Re-open picker and select Arabic ('ar')
  shelf.querySelector('[data-focus-id="lang-all-picker"]').click();
  pickerOverlay.querySelector('[data-focus-id="lang-pick-ar"]').click();

  // Closes picker, restores focus to lang-all-picker, switches dir=rtl, persists override, injects ar.js
  assert.equal(pickerOverlay.classList.contains('is-hidden'), true);
  assert.equal(shelf.classList.contains('is-hidden'), false);
  assert.equal(env.doc.activeElement.getAttribute('data-focus-id'), 'lang-all-picker');
  assert.equal(env.doc.documentElement.lang, 'ar');
  assert.equal(env.doc.documentElement.dir, 'rtl');
  assert.equal(env.ids['gallery-root'].classList.contains('is-rtl'), true);
  assert.ok(collectText(shelf.querySelector('[data-focus-id="lang-all-picker"]')).indexOf('العربية') !== -1);

  var saved = JSON.parse(env.storage.getItem('commons_frame.frame_settings.v1'));
  assert.equal(saved.locale_override, 'ar');

  var scripts = env.injectedLocaleScripts();
  assert.equal(scripts.length, 1);
  assert.equal(scripts[0].src, 'js/l10n/ar.js');

  // Reloading app with persisted locale_override = 'zh_TW' restores it cleanly
  var env2 = bootApp({
    navigator: { languages: ['en-US'], language: 'en-US' },
    storage: {
      'commons_frame.frame_settings.v1': JSON.stringify({ locale_override: 'zh_TW' }),
    },
  });
  assert.equal(env2.doc.documentElement.lang, 'zh-TW');
  assert.equal(env2.doc.documentElement.dir, 'ltr');
  assert.equal(env2.injectedLocaleScripts().length, 1);
  assert.equal(env2.injectedLocaleScripts()[0].src, 'js/l10n/zh_TW.js');
});
