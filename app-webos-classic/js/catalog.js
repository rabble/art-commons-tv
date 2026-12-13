/* ES2019 UMD catalog loader, validator, locale resolver, and location resolver. */
(function (root, factory) {
  'use strict';
  var api = factory();
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  }
  if (root) {
    root.CommonsCatalog = api;
  }
})(typeof window !== 'undefined' ? window : globalThis, function () {
  'use strict';

  var CACHE_KEY = 'commons_frame.cached_catalog.v1';
  var CACHE_SHA_KEY = 'commons_frame.cached_catalog_sha.v1';
  var DEFAULT_TIMEOUT_MS = 3000;
  var VALID_LICENSES = new Set([
    'CC0 1.0',
    'Public Domain',
    'CC-BY 4.0',
    'CC-BY 3.0',
    'CC-BY-SA 4.0',
    'CC-BY-SA 3.0',
    'CC-BY-NC 4.0',
    'CC-BY-NC 3.0',
    'CC-BY-NC-SA 4.0',
    'CC-BY-NC-SA 3.0',
    'KOGL Type 1',
    'KOGL Type 2',
    'Open Non-Commercial',
  ]);
  var VALID_ASPECT_CLASSES = new Set(['widescreen', 'standard', 'portrait']);
  var VALID_MOODS = new Set(['warm', 'cool', 'moody', 'bright']);
  var HEX_PATTERN = /^#[0-9a-fA-F]{6}$/;

  function hasOwn(obj, key) {
    return Object.prototype.hasOwnProperty.call(obj, key);
  }

  function isHttpUrl(url) {
    return typeof url === 'string' && (url.indexOf('https://') === 0 || url.indexOf('http://') === 0);
  }

  function resolveCdnUrl(rawUrl, cdnBaseUrl) {
    if (typeof rawUrl !== 'string') return '';
    var trimmed = rawUrl.trim();
    if (trimmed.length === 0) return trimmed;
    if (trimmed.indexOf('https://') === 0 || trimmed.indexOf('http://') === 0) {
      return trimmed;
    }
    var base = typeof cdnBaseUrl === 'string' ? cdnBaseUrl.trim().replace(/\/+$/, '') : '';
    if (base.length === 0) return trimmed;
    var rel = trimmed.replace(/^\/+/, '');
    return base + '/' + rel;
  }

  var SUPPORTED_LOCALE_LIST = [
    'en', 'ko', 'es', 'fr', 'de', 'ja', 'pt', 'zh',
    'it', 'nl', 'sv', 'da', 'nb', 'fi', 'is', 'ca', 'eu', 'gl', 'cy',
    'pl', 'cs', 'sk', 'hu', 'ro', 'bg', 'el', 'hr', 'sr', 'sl', 'bs', 'sq',
    'ru', 'uk', 'be', 'lt', 'lv', 'et', 'mk', 'ka', 'hy', 'az', 'kk', 'uz',
    'tr', 'ar', 'he', 'fa', 'ur', 'ps', 'af', 'sw', 'am', 'zu',
    'hi', 'bn', 'pa', 'mr', 'gu', 'ta', 'te', 'kn', 'ml', 'si', 'ne',
    'zh_TW', 'vi', 'th', 'id', 'ms', 'fil', 'my', 'km', 'lo', 'mn', 'ga',
  ];
  var SUPPORTED_LOCALES = new Set(SUPPORTED_LOCALE_LIST);
  var RTL_LOCALES = new Set(['ar', 'he', 'fa', 'ur', 'ps']);
  var LOCALE_ALIASES = {
    no: 'nb',
    nn: 'nb',
    tl: 'fil',
    iw: 'he',
    in: 'id',
    mo: 'ro',
    sh: 'hr',
  };
  var LOCALE_NAMES = {
    en: 'English',
    ko: '한국어',
    es: 'Español',
    fr: 'Français',
    de: 'Deutsch',
    ja: '日本語',
    pt: 'Português',
    zh: '简体中文',
    zh_TW: '繁體中文',
    it: 'Italiano',
    nl: 'Nederlands',
    sv: 'Svenska',
    da: 'Dansk',
    nb: 'Norsk (Bokmål)',
    fi: 'Suomi',
    is: 'Íslenska',
    ca: 'Català',
    eu: 'Euskara',
    gl: 'Galego',
    cy: 'Cymraeg',
    ga: 'Gaeilge',
    pl: 'Polski',
    cs: 'Čeština',
    sk: 'Slovenčina',
    hu: 'Magyar',
    ro: 'Română',
    bg: 'Български',
    el: 'Ελληνικά',
    hr: 'Hrvatski',
    sr: 'Српски',
    sl: 'Slovenščina',
    bs: 'Bosanski',
    sq: 'Shqip',
    ru: 'Русский',
    uk: 'Українська',
    be: 'Беларуская',
    lt: 'Lietuvių',
    lv: 'Latviešu',
    et: 'Eesti',
    mk: 'Македонски',
    ka: 'ქართული',
    hy: 'Հայերեն',
    az: 'Azərbaycan',
    kk: 'Қазақша',
    uz: 'Oʻzbekcha',
    tr: 'Türkçe',
    ar: 'العربية',
    he: 'עברית',
    fa: 'فارسی',
    ur: 'اردو',
    ps: 'پښتو',
    af: 'Afrikaans',
    sw: 'Kiswahili',
    am: 'አማርኛ',
    zu: 'isiZulu',
    hi: 'हिन्दी',
    bn: 'বাংলা',
    pa: 'ਪੰਜਾਬੀ',
    mr: 'मराठी',
    gu: 'ગુજરાતી',
    ta: 'தமிழ்',
    te: 'తెలుగు',
    kn: 'ಕನ್ನಡ',
    ml: 'മലയാളം',
    si: 'සිංහල',
    ne: 'नेपाली',
    vi: 'Tiếng Việt',
    th: 'ไทย',
    id: 'Bahasa Indonesia',
    ms: 'Bahasa Melayu',
    fil: 'Filipino',
    my: 'မြန်မာဘာသာ',
    km: 'ភាសាខ្មែរ',
    lo: 'ລາວ',
    mn: 'Монгол',
  };

  function stripPosixSuffix(tag) {
    if (typeof tag !== 'string') return '';
    var trimmed = tag.trim();
    if (trimmed.length === 0) return '';
    var dotIdx = trimmed.indexOf('.');
    var atIdx = trimmed.indexOf('@');
    var cutIdx = -1;
    if (dotIdx !== -1 && atIdx !== -1) {
      cutIdx = Math.min(dotIdx, atIdx);
    } else if (dotIdx !== -1) {
      cutIdx = dotIdx;
    } else if (atIdx !== -1) {
      cutIdx = atIdx;
    }
    return cutIdx !== -1 ? trimmed.substring(0, cutIdx).trim() : trimmed;
  }

  function normalizeLangTag(tag) {
    var cleaned = stripPosixSuffix(tag);
    if (cleaned.length === 0) return '';
    var parts = cleaned.toLowerCase().split(/[-_]/);
    for (var i = 0; i < parts.length; i += 1) {
      if (parts[i].length > 0) {
        return parts[i];
      }
    }
    return '';
  }

  function matchSupportedLocale(tag) {
    var cleaned = stripPosixSuffix(tag);
    if (cleaned.length === 0) return null;

    var rawParts = cleaned.toLowerCase().split(/[-_]+/);
    var parts = [];
    for (var i = 0; i < rawParts.length; i += 1) {
      if (rawParts[i].length > 0) {
        parts.push(rawParts[i]);
      }
    }
    if (parts.length === 0) return null;

    var primary = parts[0];

    if (primary === 'zh') {
      var hasHant = false;
      var hasHans = false;
      var hasTradRegion = false;
      for (var z = 1; z < parts.length; z += 1) {
        var sub = parts[z];
        if (sub === 'hant') {
          hasHant = true;
        } else if (sub === 'hans') {
          hasHans = true;
        } else if (sub === 'tw' || sub === 'hk' || sub === 'mo') {
          hasTradRegion = true;
        }
      }
      if (hasHant || (!hasHans && hasTradRegion)) {
        return 'zh_TW';
      }
      return 'zh';
    }

    if (hasOwn(LOCALE_ALIASES, primary)) {
      primary = LOCALE_ALIASES[primary];
    }

    if (parts.length >= 2) {
      var regional = primary + '_' + parts[1].toUpperCase();
      if (SUPPORTED_LOCALES.has(regional)) {
        return regional;
      }
    }

    if (SUPPORTED_LOCALES.has(primary)) {
      return primary;
    }

    return null;
  }

  function resolveLocale(tag) {
    var matched = matchSupportedLocale(tag);
    return matched || 'en';
  }

  function detectSystemLocale(languagesList, fallbackTag) {
    if (
      languagesList &&
      typeof languagesList !== 'string' &&
      typeof languagesList.length === 'number'
    ) {
      for (var i = 0; i < languagesList.length; i += 1) {
        var matched = matchSupportedLocale(languagesList[i]);
        if (matched) {
          return matched;
        }
      }
    }
    var fallbackMatched = matchSupportedLocale(fallbackTag);
    return fallbackMatched || 'en';
  }

  function isRtlLocale(code) {
    var matched = matchSupportedLocale(code);
    return matched !== null && RTL_LOCALES.has(matched);
  }

  function resolveLocation(art, langCode) {
    if (!art || typeof art !== 'object') return null;
    var loc = art.depicted_location || art.depictedLocation;
    if (!loc || typeof loc !== 'object' || Array.isArray(loc)) {
      return null;
    }

    var candidates = [];
    var matched = matchSupportedLocale(langCode);
    if (matched) {
      candidates.push(matched.toLowerCase());
    }
    var normalized = normalizeLangTag(langCode);
    if (normalized.length > 0 && candidates.indexOf(normalized) === -1) {
      candidates.push(normalized);
    }

    for (var i = 0; i < candidates.length; i += 1) {
      var key = candidates[i];
      if (hasOwn(loc, key) && typeof loc[key] === 'string') {
        var direct = loc[key].trim();
        if (direct.length > 0) {
          return direct;
        }
      }
    }

    if (hasOwn(loc, 'en') && typeof loc.en === 'string') {
      var fallback = loc.en.trim();
      if (fallback.length > 0) {
        return fallback;
      }
    }

    return null;
  }

  function requireNonEmptyString(obj, key) {
    if (!hasOwn(obj, key) || typeof obj[key] !== 'string') {
      return null;
    }
    var trimmed = obj[key].trim();
    return trimmed.length > 0 ? trimmed : null;
  }

  function requireStringList(obj, key) {
    if (!hasOwn(obj, key) || !Array.isArray(obj[key]) || obj[key].length === 0) {
      return null;
    }
    var out = [];
    for (var i = 0; i < obj[key].length; i += 1) {
      var item = obj[key][i];
      if (typeof item !== 'string') return null;
      var trimmed = item.trim();
      if (trimmed.length === 0) return null;
      out.push(trimmed);
    }
    return out;
  }

  function parseLocationMap(raw) {
    if (raw === null || raw === undefined) return null;
    if (typeof raw !== 'object' || Array.isArray(raw)) return undefined;
    var parsed = {};
    var count = 0;
    Object.keys(raw).forEach(function (k) {
      var v = raw[k];
      if (typeof k === 'string' && typeof v === 'string') {
        var keyNorm = k.trim().toLowerCase();
        var valTrim = v.trim();
        if (keyNorm.length > 0 && valTrim.length > 0) {
          parsed[keyNorm] = valTrim;
          count += 1;
        }
      }
    });
    return count > 0 ? parsed : null;
  }

  function validateArtwork(raw, cdnBaseUrl) {
    if (!raw || typeof raw !== 'object' || Array.isArray(raw)) {
      return null;
    }
    var id = requireNonEmptyString(raw, 'id');
    var title = requireNonEmptyString(raw, 'title');
    var artist = requireNonEmptyString(raw, 'artist');
    var year = requireNonEmptyString(raw, 'year');
    var medium = requireNonEmptyString(raw, 'medium');
    var sourceInstitution = requireNonEmptyString(raw, 'source_institution');
    var institutionSlug = requireNonEmptyString(raw, 'institution_slug');
    var license = requireNonEmptyString(raw, 'license');
    var attributionText = requireNonEmptyString(raw, 'attribution_text');
    var sourceUrl = requireNonEmptyString(raw, 'source_url');
    var aspectClass = requireNonEmptyString(raw, 'aspect_class');
    var dominantHex = requireNonEmptyString(raw, 'dominant_hex');
    var mood = requireNonEmptyString(raw, 'mood');
    var rawImageUrl = requireNonEmptyString(raw, 'image_url');
    var rawThumbUrl = requireNonEmptyString(raw, 'thumb_url');
    var categories = requireStringList(raw, 'categories');
    var tags = requireStringList(raw, 'tags');

    if (
      !id ||
      !title ||
      !artist ||
      !year ||
      !medium ||
      !sourceInstitution ||
      !institutionSlug ||
      !license ||
      !attributionText ||
      !sourceUrl ||
      !aspectClass ||
      !dominantHex ||
      !mood ||
      !rawImageUrl ||
      !rawThumbUrl ||
      !categories ||
      !tags
    ) {
      return null;
    }

    if (!VALID_LICENSES.has(license)) return null;
    if (!isHttpUrl(sourceUrl)) {
      return null;
    }
    if (!VALID_ASPECT_CLASSES.has(aspectClass)) return null;
    if (!HEX_PATTERN.test(dominantHex)) return null;
    if (!VALID_MOODS.has(mood)) return null;
    if (
      typeof raw.width !== 'number' ||
      !isFinite(raw.width) ||
      raw.width <= 0 ||
      Math.floor(raw.width) !== raw.width
    ) {
      return null;
    }
    if (
      typeof raw.height !== 'number' ||
      !isFinite(raw.height) ||
      raw.height <= 0 ||
      Math.floor(raw.height) !== raw.height
    ) {
      return null;
    }

    var depictedLocation = parseLocationMap(raw.depicted_location);
    if (depictedLocation === undefined) return null;

    var resolvedImageUrl = resolveCdnUrl(rawImageUrl, cdnBaseUrl);
    var resolvedThumbUrl = resolveCdnUrl(rawThumbUrl, cdnBaseUrl);
    if (!isHttpUrl(resolvedImageUrl) || !isHttpUrl(resolvedThumbUrl)) {
      return null;
    }

    return {
      id: id,
      title: title,
      artist: artist,
      year: year,
      medium: medium,
      source_institution: sourceInstitution,
      institution_slug: institutionSlug,
      license: license,
      attribution_text: attributionText,
      source_url: sourceUrl,
      categories: categories,
      tags: tags,
      aspect_class: aspectClass,
      width: raw.width,
      height: raw.height,
      dominant_hex: dominantHex,
      mood: mood,
      depicted_location: depictedLocation,
      image_url: resolvedImageUrl,
      thumb_url: resolvedThumbUrl,
    };
  }

  function validateCatalog(payload, cdnBaseUrl, sourceLabel) {
    if (!payload || typeof payload !== 'object' || Array.isArray(payload)) {
      return null;
    }
    if (
      typeof payload.version !== 'number' ||
      !isFinite(payload.version) ||
      payload.version < 1 ||
      Math.floor(payload.version) !== payload.version
    ) {
      return null;
    }
    if (
      payload.generated_at !== undefined &&
      payload.generated_at !== null &&
      typeof payload.generated_at !== 'string'
    ) {
      return null;
    }
    if (!Array.isArray(payload.artworks) || payload.artworks.length === 0) {
      return null;
    }

    var artworks = [];
    for (var i = 0; i < payload.artworks.length; i += 1) {
      var valid = validateArtwork(payload.artworks[i], cdnBaseUrl);
      if (!valid) {
        return null;
      }
      artworks.push(valid);
    }

    return {
      version: payload.version,
      generated_at: typeof payload.generated_at === 'string' ? payload.generated_at.trim() : '',
      artworks: artworks,
      source: sourceLabel || 'cdn',
    };
  }

  function validateManifest(payload, cdnBaseUrl) {
    if (!payload || typeof payload !== 'object' || Array.isArray(payload)) {
      return null;
    }
    if (
      typeof payload.version !== 'number' ||
      !isFinite(payload.version) ||
      payload.version < 1 ||
      Math.floor(payload.version) !== payload.version
    ) {
      return null;
    }
    var rawRef = typeof payload.catalog_url === 'string'
      ? payload.catalog_url
      : (typeof payload.catalog_path === 'string' ? payload.catalog_path : '');
    if (rawRef.trim().length === 0) {
      return null;
    }
    var catalogUrl = resolveCdnUrl(rawRef, cdnBaseUrl);
    if (catalogUrl.indexOf('https://') !== 0 && catalogUrl.indexOf('http://') !== 0) {
      return null;
    }
    if (
      typeof payload.artwork_count !== 'number' ||
      !isFinite(payload.artwork_count) ||
      payload.artwork_count < 0 ||
      Math.floor(payload.artwork_count) !== payload.artwork_count
    ) {
      return null;
    }
    var sha = null;
    if (typeof payload.sha256 === 'string' && payload.sha256.trim().length > 0) {
      sha = payload.sha256.trim();
    }
    return {
      version: payload.version,
      catalog_url: catalogUrl,
      artwork_count: payload.artwork_count,
      sha256: sha,
    };
  }

  function safeStorageGet(storage, key) {
    if (!storage || typeof storage.getItem !== 'function') return null;
    try {
      return storage.getItem(key);
    } catch (err) {
      return null;
    }
  }

  function safeStorageSet(storage, key, value) {
    if (!storage || typeof storage.setItem !== 'function') return;
    try {
      storage.setItem(key, value);
    } catch (err) {
      // Ignore storage quota errors
    }
  }

  function safeStorageRemove(storage, key) {
    if (!storage || typeof storage.removeItem !== 'function') return;
    try {
      storage.removeItem(key);
    } catch (err) {
      // Ignore storage errors
    }
  }

  // The rolling /api/feed pool replaced the full-catalog cache; drop the legacy blob on boot.
  function clearLegacyCache(storage) {
    safeStorageRemove(storage, CACHE_KEY);
    safeStorageRemove(storage, CACHE_SHA_KEY);
  }

  // Non-destructive read of the legacy cached catalog for the upgrade path: validates each
  // artwork on its own so one bad entry cannot drop the rest. Returns [] when absent/corrupt.
  function readLegacyCachedArtworks(storage, cdnBaseUrl) {
    var raw = safeStorageGet(storage, CACHE_KEY);
    if (typeof raw !== 'string' || raw.trim().length === 0) {
      return [];
    }
    var parsed = null;
    try {
      parsed = JSON.parse(raw);
    } catch (err) {
      return [];
    }
    if (!parsed || typeof parsed !== 'object' || !Array.isArray(parsed.artworks)) {
      return [];
    }
    var out = [];
    var ids = new Set();
    for (var i = 0; i < parsed.artworks.length; i += 1) {
      var valid = validateArtwork(parsed.artworks[i], cdnBaseUrl);
      if (valid && !ids.has(valid.id)) {
        ids.add(valid.id);
        out.push(valid);
      }
    }
    return out;
  }

  function readCachedCatalog(storage, cdnBaseUrl) {
    var raw = safeStorageGet(storage, CACHE_KEY);
    if (typeof raw !== 'string' || raw.trim().length === 0) {
      return null;
    }
    try {
      var parsed = JSON.parse(raw);
      var catalog = validateCatalog(parsed, cdnBaseUrl, 'cache');
      if (!catalog) {
        safeStorageRemove(storage, CACHE_KEY);
        safeStorageRemove(storage, CACHE_SHA_KEY);
        return null;
      }
      return catalog;
    } catch (err) {
      safeStorageRemove(storage, CACHE_KEY);
      safeStorageRemove(storage, CACHE_SHA_KEY);
      return null;
    }
  }

  function readResponseJson(resp) {
    if (!resp) {
      throw new Error('Empty response');
    }
    if (typeof resp.ok === 'boolean' && !resp.ok) {
      throw new Error('HTTP error ' + resp.status);
    }
    if (typeof resp.status === 'number' && (resp.status < 200 || resp.status >= 300)) {
      throw new Error('HTTP status ' + resp.status);
    }
    if (typeof resp.text === 'function') {
      return resp.text().then(function (bodyText) {
        return JSON.parse(bodyText);
      });
    }
    if (typeof resp.json === 'function') {
      return resp.json();
    }
    throw new Error('Unsupported response object');
  }

  // The timeout covers headers AND body: a stalled body read aborts and rejects too.
  // Settles exactly once; a body that arrives after the timeout is ignored.
  function fetchJsonWithTimeout(fetchImpl, url, timeoutMs) {
    var controller = typeof AbortController === 'function' ? new AbortController() : null;

    return new Promise(function (resolve, reject) {
      var settled = false;
      var timerId = null;

      function finish(settle, value) {
        if (settled) return;
        settled = true;
        if (timerId !== null) clearTimeout(timerId);
        settle(value);
      }

      timerId = setTimeout(function () {
        timerId = null;
        if (settled) return;
        if (controller) {
          try {
            controller.abort();
          } catch (err) {
            // Ignore abort errors
          }
        }
        finish(reject, new Error('Request timed out'));
      }, timeoutMs);

      var request;
      try {
        var opts = controller ? { signal: controller.signal } : undefined;
        request = Promise.resolve(fetchImpl(url, opts));
      } catch (err) {
        finish(reject, err);
        return;
      }
      request.then(readResponseJson).then(
        function (payload) {
          finish(resolve, payload);
        },
        function (err) {
          finish(reject, err);
        }
      );
    });
  }

  function resolveStarterCatalog(starterCatalog) {
    var source = starterCatalog;
    if (!source && typeof window !== 'undefined' && window.COMMONS_STARTER_CATALOG) {
      source = window.COMMONS_STARTER_CATALOG;
    }
    var validated = validateCatalog(source, '', 'bundled');
    if (validated) {
      return validated;
    }
    return {
      version: 1,
      generated_at: '',
      artworks: [],
      source: 'bundled',
    };
  }

  function loadInitialCatalog(options) {
    var opts = options || {};
    var base = typeof opts.cdnBaseUrl === 'string'
      ? opts.cdnBaseUrl.trim().replace(/\/+$/, '')
      : '';
    var cached = readCachedCatalog(opts.storage, base);
    if (cached) {
      return cached;
    }
    return resolveStarterCatalog(opts.starterCatalog);
  }

  function loadCatalog(options) {
    var opts = options || {};
    var base = typeof opts.cdnBaseUrl === 'string'
      ? opts.cdnBaseUrl.trim().replace(/\/+$/, '')
      : '';
    var storage = opts.storage || null;
    var timeoutMs = typeof opts.timeoutMs === 'number' && opts.timeoutMs > 0
      ? opts.timeoutMs
      : DEFAULT_TIMEOUT_MS;
    var fetchImpl = opts.fetchImpl || (typeof fetch === 'function' ? fetch : null);
    var cached = readCachedCatalog(storage, base);
    var cachedSha = safeStorageGet(storage, CACHE_SHA_KEY);

    function fallback() {
      if (cached) {
        return cached;
      }
      return resolveStarterCatalog(opts.starterCatalog);
    }

    if (base.length === 0 || typeof fetchImpl !== 'function') {
      return Promise.resolve(fallback());
    }

    var manifestUrl = base + '/catalog/manifest.json';
    return fetchJsonWithTimeout(fetchImpl, manifestUrl, timeoutMs)
      .then(function (manifestJson) {
        var manifest = validateManifest(manifestJson, base);
        if (!manifest) {
          return fallback();
        }
        if (manifest.sha256 && cachedSha === manifest.sha256 && cached) {
          return cached;
        }
        return fetchJsonWithTimeout(fetchImpl, manifest.catalog_url, timeoutMs)
          .then(function (catalogJson) {
            var remote = validateCatalog(catalogJson, base, 'cdn');
            if (!remote) {
              return fallback();
            }
            var toStore = {
              version: remote.version,
              generated_at: remote.generated_at,
              artworks: remote.artworks,
            };
            safeStorageSet(storage, CACHE_KEY, JSON.stringify(toStore));
            if (manifest.sha256) {
              safeStorageSet(storage, CACHE_SHA_KEY, manifest.sha256);
            } else {
              safeStorageRemove(storage, CACHE_SHA_KEY);
            }
            return remote;
          });
      })
      .catch(function () {
        return fallback();
      });
  }

  return {
    CACHE_KEY: CACHE_KEY,
    CACHE_SHA_KEY: CACHE_SHA_KEY,
    DEFAULT_TIMEOUT_MS: DEFAULT_TIMEOUT_MS,
    SUPPORTED_LOCALES: SUPPORTED_LOCALES,
    SUPPORTED_LOCALE_LIST: SUPPORTED_LOCALE_LIST,
    RTL_LOCALES: RTL_LOCALES,
    LOCALE_NAMES: LOCALE_NAMES,
    resolveCdnUrl: resolveCdnUrl,
    matchSupportedLocale: matchSupportedLocale,
    resolveLocale: resolveLocale,
    detectSystemLocale: detectSystemLocale,
    isRtlLocale: isRtlLocale,
    resolveLocation: resolveLocation,
    validateArtwork: validateArtwork,
    validateCatalog: validateCatalog,
    loadInitialCatalog: loadInitialCatalog,
    loadCatalog: loadCatalog,
    clearLegacyCache: clearLegacyCache,
    readLegacyCachedArtworks: readLegacyCachedArtworks,
    fetchJsonWithTimeout: fetchJsonWithTimeout,
  };
});
