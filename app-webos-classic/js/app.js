/* Commons Frame Classic TV Controller (ES2019 for webOS 6-25 / Chromium 79-87) */
(function () {
  'use strict';

  var SETTINGS_KEY = 'commons_frame.frame_settings.v1';
  var VALID_ROTATION_CHOICES = [60, 90, 120, 300, 900, 0];
  var VALID_MAT_STYLES = ['darkGallery', 'warmLinen', 'museumWhite', 'charcoalMatte', 'fullBleed'];
  var VALID_ASPECT_FILTERS = ['all', 'widescreen'];
  var VALID_MEDIA_FILTERS = ['all', 'painting', 'photo'];
  var PHOTO_INSTITUTION_SLUGS = {
    nps: true,
    loc: true,
    nasa_images: true,
    esa_eso: true,
    usgs_earth: true,
    wp_photos: true,
    wiki_loves: true,
  };
  var FINE_ART_STYLE_CATEGORIES = {
    impressionism: true,
    dutch_masters: true,
    renaissance: true,
    ukiyo_e: true,
    east_asian_ink: true,
    south_asian: true,
    islamic_persian: true,
    latin_american: true,
    african_oceanic: true,
  };
  var PHOTO_MEDIUM_RE = /(?:photograph|daguerreotype|albumen|gelatin\s+silver|silver\s+gelatin|cyanotype|tintype|ambrotype|chromogenic|waxed\s+paper\s+negative|salted\s+paper\s+print|photogravure|satellite\s+earth\s+imagery|telescope\s+imaging|space\s+imaging)/i;
  var VALID_PILL_MODES = ['always', 'fade15s', 'off'];
  var MOOD_SLUGS = ['warm', 'cool', 'moody', 'bright'];
  var VALID_DIPTYCH_MODES = ['auto', 'off'];
  var VALID_NIGHT_DIMS = ['off', 'autoDusk', 'dim70', 'dim45'];
  var VALID_CLOCK_MODES = ['off', 'minimal'];
  var VALID_AMBIENT_AUDIO = ['off', 'museum_hush', 'gentle_rain'];
  var PALETTE_SLUGS = [
    'warm_earth',
    'deep_blues',
    'muted_neutrals',
    'lush_greens',
    'bold_vivid',
    'monochrome_ink',
  ];
  var CATEGORY_SLUGS = [
    'landscapes',
    'national_parks',
    'seascapes',
    'skies_sunsets',
    'night_nocturnes',
    'impressionism',
    'ukiyo_e',
    'east_asian_ink',
    'south_asian',
    'islamic_persian',
    'latin_american',
    'african_oceanic',
    'dutch_masters',
    'renaissance',
    'architecture',
    'botanical',
    'wildlife',
    'still_life',
    'abstract_modern',
    'portraits',
    'space_cosmos',
    'photography',
  ];
  var INSTITUTION_SLUGS = [
    'wikimedia_featured',
    'nasa_images',
    'esa_eso',
    'usgs_earth',
    'wp_photos',
    'wiki_loves',
    'wellcome',
    'japan_search',
    'vam_london',
    'harvard_art',
    'smithsonian',
    'europeana',
    'tepapa_nz',
    'npm_taipei',
    'palace_beijing',
    'tnm_japan',
    'nmk_korea',
    'nm_delhi',
    'mia_doha',
    'munal_mexico',
    'pinacoteca_sp',
    'mnba_argentina',
    'auckland_art',
    'african_commons',
    'rijksmuseum',
    'smk_denmark',
    'met',
    'aic',
    'cma',
    'nga',
    'nps',
    'loc',
  ];

  var MAX_HISTORY_LENGTH = 50;
  var LOOKAHEAD_QUEUE_LENGTH = 2;
  var FAST_SKIP_MS = 12000;
  var HOVER_HIDE_MS = 4000;
  var POINTER_THROTTLE_MS = 250;
  var CROSSFADE_MS = 1250;
  var TASTE_PERSIST_DEBOUNCE_MS = 1500;
  var MAX_QR_CACHE_ENTRIES = 40;
  var CLOCK_TICK_MS = 30000;
  var CLOCK_SHIFT_MS = 180000;
  var NIGHT_DIM_CHECK_MS = 60000;
  var SCREENSAVER_DEFAULT_DIM = 0.2;

  var L10N = window.COMMONS_L10N || { ui: {}, categories: {}, institutions: {} };
  var ExhibitionsModule = window.CommonsExhibitions || null;
  var STARTER_CATALOG = window.COMMONS_STARTER_CATALOG;
  var TasteEngineModule = window.CommonsTasteEngine;
  var CatalogModule = window.CommonsCatalog;
  var VALID_LOCALES = (
    CatalogModule &&
    Array.isArray(CatalogModule.SUPPORTED_LOCALE_LIST) &&
    CatalogModule.SUPPORTED_LOCALE_LIST.length > 0
  )
    ? CatalogModule.SUPPORTED_LOCALE_LIST.slice()
    : ['en', 'ko', 'es', 'fr', 'de', 'ja', 'pt', 'zh'];
  var QUICK_LANG_CHIPS = ['en', 'ko'];
  var FeedModule = window.CommonsFeed || null;
  var QrModule = window.CommonsQR;
  var TVPlatform = window.CommonsTVPlatform;
  var DiptychModule = window.CommonsDiptych || null;
  var AmbientAudioModule = window.CommonsAmbientAudio || null;
  var PalettesModule = window.CommonsPalettes || null;
  var ExhibitionsList = Array.isArray(window.COMMONS_EXHIBITIONS) ? window.COMMONS_EXHIBITIONS : [];
  var RemotePairModule = window.CommonsRemotePair || null;
  var REMOTE_API_BASE = (typeof window.COMMONS_CDN_BASE_URL === 'string' && window.COMMONS_CDN_BASE_URL.trim().length > 0)
    ? window.COMMONS_CDN_BASE_URL.trim().replace(/\/+$/, '')
    : 'https://media.artcommonstv.rabblelabs.com';

  var KEY_LEFT = 37;
  var KEY_UP = 38;
  var KEY_RIGHT = 39;
  var KEY_DOWN = 40;
  var KEY_ENTER = 13;
  var KEY_ESC = 27;
  var KEY_SPACE = 32;
  var KEY_P = 80;
  var KEY_MEDIA_PAUSE = 19;
  var KEY_MEDIA_PLAY_PAUSE = 179;
  var KEY_MEDIA_PLAY = 415;
  var KEY_WEBOS_BACK = 461;
  var KEY_WEBOS_INFO = 457;

  var FALLBACK_L10N_EN = {
    mat_museum_white: 'Museum White Mat',
    mat_charcoal_matte: 'Charcoal Matte',
    settings_diptych: 'Portrait Diptych',
    diptych_auto: 'Auto Side-by-Side',
    diptych_off: 'Single Frame',
    settings_night_dim: 'Ambient Dimming',
    dim_off: 'Off',
    dim_auto_dusk: 'Auto Dusk',
    dim_70: 'Soft (70%)',
    dim_45: 'Dim (45%)',
    settings_clock: 'Gallery Clock',
    clock_off: 'Off',
    clock_minimal: 'Minimal (Burn-in Safe)',
    settings_ambient_audio: 'Ambient Sound',
    audio_off: 'Off',
    audio_museum_hush: 'Museum Hush',
    audio_gentle_rain: 'Gentle Rain',
    settings_pin_artwork: 'Pin Current Artwork',
    pin_active: 'Pinned (Hold)',
    pin_off: 'Auto-Rotating',
    toast_pinned: 'Artwork pinned to wall',
    toast_unpinned: 'Resumed gallery rotation',
    toast_screensaver_mode: 'Ambient Screensaver Mode',
    placard_diptych_left: 'Left Frame',
    placard_diptych_right: 'Right Frame',
    language_all_picker: 'All 75 Languages...',
  };

  var rootEl = document.getElementById('gallery-root');
  var layerA = document.getElementById('frame-layer-a');
  var layerB = document.getElementById('frame-layer-b');
  var imgA = document.getElementById('frame-img-a');
  var imgB = document.getElementById('frame-img-b');
  var imgA2 = document.getElementById('frame-img-a2');
  var imgB2 = document.getElementById('frame-img-b2');
  var bevelA2 = document.getElementById('frame-bevel-a2');
  var bevelB2 = document.getElementById('frame-bevel-b2');
  var ambientDimVeilEl = document.getElementById('ambient-dim-veil');
  var galleryClockEl = document.getElementById('gallery-clock');
  var emptyStateEl = document.getElementById('empty-state');
  var nightDimVeilEl = document.getElementById('night-dim-veil');
  var locationPillEl = document.getElementById('location-pill');
  var artworkCaptionEl = document.getElementById('artwork-caption');
  var hoverControlsEl = document.getElementById('hover-controls');
  var toastPillEl = document.getElementById('toast-pill');
  var placardOverlayEl = document.getElementById('placard-overlay');
  var shelfOverlayEl = document.getElementById('shelf-overlay');
  var languageOverlayEl = document.getElementById('language-overlay');
  var exitOverlayEl = document.getElementById('exit-overlay');

  var storageRef = null;
  try {
    storageRef = window.localStorage;
  } catch (err) {
    storageRef = null;
  }

  var state = {
    catalog: null,
    currentArtwork: null,
    displayedArtwork: null,
    currentPartner: null,
    displayedPartner: null,
    activeSlot: -1,
    transitionIndex: -1,
    loadToken: 0,
    history: [],
    failedArtworkIdsInStreak: new Set(),
    consecutiveImageErrors: 0,
    allImagesFailed: false,
    showPlacard: false,
    showShelf: false,
    showLanguagePicker: false,
    showExitDialog: false,
    showHoverControls: false,
    pointerOverControls: false,
    controlsUseKeyboard: false,
    withinFastSkipWindow: false,
    dwellRecordedForCurrent: false,
    detectedLang: detectInitialSystemLocale(),
    settings: loadSettings(),
    isScreensaverMode: false,
    clockShiftIndex: 0,
    timers: {
      rotation: null,
      dwell: null,
      skipWindow: null,
      pillFade: null,
      hoverHide: null,
      toast: null,
      cleanupSlot: null,
      clockTick: null,
      clockShift: null,
      nightDim: null,
    },
    upcomingQueue: [],
    preloadCache: {},
    feedController: null,
    manifest: null,
    favoritesSnapshot: [],
    starterArtworks: [],
    isAppHidden: false,
    lastPointerActivityMs: 0,
    shelfRenderedLang: null,
  };

  var darkMatColorCache = {};
  var qrSvgCache = new Map();
  var svgTemplateCache = {};
  var localeLoadState = {};

  var tasteEngine = TasteEngineModule.createTasteEngine(storageRef, null, {
    persistDelayMs: TASTE_PERSIST_DEBOUNCE_MS,
  });

  function hasOwn(obj, key) {
    return Object.prototype.hasOwnProperty.call(obj, key);
  }

  function detectInitialSystemLocale() {
    var prefs = [];
    if (typeof window !== 'undefined' && window.COMMONS_NATIVE_LOCALES) {
      if (Array.isArray(window.COMMONS_NATIVE_LOCALES)) {
        for (var i = 0; i < window.COMMONS_NATIVE_LOCALES.length; i += 1) {
          prefs.push(window.COMMONS_NATIVE_LOCALES[i]);
        }
      } else if (typeof window.COMMONS_NATIVE_LOCALES === 'string') {
        prefs.push(window.COMMONS_NATIVE_LOCALES);
      }
    }
    var fallbackTag = 'en';
    if (typeof navigator !== 'undefined' && navigator) {
      if (navigator.languages && typeof navigator.languages.length === 'number') {
        for (var j = 0; j < navigator.languages.length; j += 1) {
          prefs.push(navigator.languages[j]);
        }
      }
      fallbackTag = navigator.language || navigator.userLanguage || 'en';
    }
    if (CatalogModule && typeof CatalogModule.detectSystemLocale === 'function') {
      return CatalogModule.detectSystemLocale(prefs, fallbackTag);
    }
    return CatalogModule.resolveLocale(prefs.length > 0 ? prefs[0] : fallbackTag);
  }

  function toBcp47LangAttr(lang) {
    if (typeof lang !== 'string' || lang.length === 0) return 'en';
    return lang.replace(/_/g, '-');
  }

  function localeDisplayName(code) {
    if (
      CatalogModule &&
      CatalogModule.LOCALE_NAMES &&
      hasOwn(CatalogModule.LOCALE_NAMES, code)
    ) {
      return CatalogModule.LOCALE_NAMES[code];
    }
    if (L10N && L10N.locale_names && hasOwn(L10N.locale_names, code)) {
      return L10N.locale_names[code];
    }
    return code;
  }

  function applyDocumentDirectionAndLang(lang) {
    var isRtl = !!(
      CatalogModule &&
      typeof CatalogModule.isRtlLocale === 'function' &&
      CatalogModule.isRtlLocale(lang)
    );
    if (typeof document !== 'undefined' && document.documentElement) {
      document.documentElement.lang = toBcp47LangAttr(lang);
      document.documentElement.dir = isRtl ? 'rtl' : 'ltr';
    }
    if (rootEl && rootEl.classList) {
      if (isRtl) {
        rootEl.classList.add('is-rtl');
      } else {
        rootEl.classList.remove('is-rtl');
      }
    }
  }

  function isLocalePackLoaded(lang) {
    return !!(L10N && L10N.ui && hasOwn(L10N.ui, lang) && L10N.ui[lang]);
  }

  function getFocusedIdIn(container) {
    if (!container || typeof document === 'undefined' || !document.activeElement) {
      return null;
    }
    var el = document.activeElement;
    if (typeof el.getAttribute === 'function') {
      var fid = el.getAttribute('data-focus-id');
      if (fid) return fid;
    }
    return null;
  }

  function applyLocaleEffects(options) {
    var opts = options || {};
    var activeLang = getActiveLang();
    applyDocumentDirectionAndLang(activeLang);
    document.title = t('app_title');
    renderLocationPill();
    if (state.settings.clockMode === 'minimal') {
      renderGalleryClock();
    }
    if (state.showHoverControls) {
      renderHoverControls();
    }
    if (!state.currentArtwork) {
      renderEmptyState();
    }
    if (state.showPlacard) {
      renderPlacard(getFocusedIdIn(placardOverlayEl));
    }
    if (state.showShelf) {
      if (opts.forceShelfRebuild) {
        state.shelfRenderedLang = null;
      }
      if (!state.showLanguagePicker) {
        renderShelf(opts.shelfFocusId || getFocusedIdIn(shelfOverlayEl));
      } else {
        state.shelfRenderedLang = null;
      }
    }
    if (state.showLanguagePicker) {
      renderLanguagePicker(getFocusedIdIn(languageOverlayEl));
    }
    if (state.showExitDialog) {
      renderExitDialog();
    }
  }

  function registerLocalePack(locale, pack) {
    if (typeof locale !== 'string' || locale.length === 0 || !pack || typeof pack !== 'object') {
      return;
    }
    if (!L10N || typeof L10N !== 'object') {
      L10N = { ui: {}, categories: {}, institutions: {} };
    }
    if (!L10N.ui) L10N.ui = {};
    if (!L10N.categories) L10N.categories = {};
    if (!L10N.institutions) L10N.institutions = {};

    if (pack.ui && typeof pack.ui === 'object') {
      L10N.ui[locale] = pack.ui;
    }
    if (pack.categories && typeof pack.categories === 'object') {
      L10N.categories[locale] = pack.categories;
    }
    if (pack.institutions && typeof pack.institutions === 'object') {
      L10N.institutions[locale] = pack.institutions;
    }
    localeLoadState[locale] = 'loaded';

    if (locale === getActiveLang()) {
      applyLocaleEffects({ forceShelfRebuild: true });
    }
  }

  function initLocaleLoader() {
    if (typeof window === 'undefined') return;
    window.__COMMONS_REGISTER_LOCALE__ = registerLocalePack;
    if (
      window.__COMMONS_PENDING_LOCALES__ &&
      typeof window.__COMMONS_PENDING_LOCALES__ === 'object'
    ) {
      var pending = window.__COMMONS_PENDING_LOCALES__;
      var keys = Object.keys(pending);
      for (var i = 0; i < keys.length; i += 1) {
        registerLocalePack(keys[i], pending[keys[i]]);
      }
      window.__COMMONS_PENDING_LOCALES__ = {};
    }
  }

  function ensureLocaleLoaded(lang) {
    if (typeof lang !== 'string' || lang.length === 0) return false;
    if (VALID_LOCALES.indexOf(lang) === -1) return false;
    if (isLocalePackLoaded(lang)) {
      localeLoadState[lang] = 'loaded';
      return false;
    }
    if (
      localeLoadState[lang] === 'loading' ||
      localeLoadState[lang] === 'loaded' ||
      localeLoadState[lang] === 'failed'
    ) {
      return false;
    }
    if (typeof document === 'undefined' || typeof document.createElement !== 'function') {
      return false;
    }
    var target = document.head || document.body || document.documentElement;
    if (!target || typeof target.appendChild !== 'function') {
      return false;
    }
    localeLoadState[lang] = 'loading';
    try {
      var script = document.createElement('script');
      script.async = true;
      script.src = 'js/l10n/' + lang + '.js';
      if (typeof script.setAttribute === 'function') {
        script.setAttribute('data-commons-locale', lang);
      }
      script.onerror = function () {
        localeLoadState[lang] = 'failed';
      };
      target.appendChild(script);
      return true;
    } catch (err) {
      localeLoadState[lang] = 'failed';
      return false;
    }
  }

  function applyDetectedSystemLocale(resolved) {
    if (!resolved || resolved === state.detectedLang) return;
    state.detectedLang = resolved;
    if (state.settings.localeOverride === null) {
      applyLocaleEffects({ forceShelfRebuild: true });
      ensureLocaleLoaded(resolved);
    }
  }

  function defaultSettings() {
    return {
      rotationSeconds: 90,
      matStyle: 'darkGallery',
      aspectFilter: 'all',
      mediaFilter: 'all',
      nightDim: 'off',
      pinnedArtworkId: null,
      locationPillMode: 'always',
      localeOverride: null,
      activeFeedId: 'for_you',
      diptychMode: 'auto',
      nightDim: 'off',
      clockMode: 'off',
      ambientAudio: 'off',
      pinnedArtworkId: null,
    };
  }

  function loadSettings() {
    var defaults = defaultSettings();
    try {
      if (!storageRef) return defaults;
      var raw = storageRef.getItem(SETTINGS_KEY);
      if (typeof raw !== 'string' || raw.trim().length === 0) return defaults;
      var json = JSON.parse(raw);
      if (!json || typeof json !== 'object' || Array.isArray(json)) return defaults;

      var rot = typeof json.rotation_seconds === 'number' &&
        VALID_ROTATION_CHOICES.indexOf(json.rotation_seconds) !== -1
        ? json.rotation_seconds
        : defaults.rotationSeconds;
      var mat = typeof json.mat_style === 'string' &&
        VALID_MAT_STYLES.indexOf(json.mat_style) !== -1
        ? json.mat_style
        : defaults.matStyle;
      var aspect = typeof json.aspect_filter === 'string' &&
        VALID_ASPECT_FILTERS.indexOf(json.aspect_filter) !== -1
        ? json.aspect_filter
        : defaults.aspectFilter;
      var media = typeof json.media_filter === 'string' &&
        VALID_MEDIA_FILTERS.indexOf(json.media_filter) !== -1
        ? json.media_filter
        : defaults.mediaFilter;
      var nightDim = typeof json.night_dim === 'string' &&
        VALID_NIGHT_DIMS.indexOf(json.night_dim) !== -1
        ? json.night_dim
        : defaults.nightDim;
      var pinnedId = typeof json.pinned_artwork_id === 'string' &&
        json.pinned_artwork_id.trim().length > 0
        ? json.pinned_artwork_id.trim()
        : null;
      var pill = typeof json.location_pill_mode === 'string' &&
        VALID_PILL_MODES.indexOf(json.location_pill_mode) !== -1
        ? json.location_pill_mode
        : defaults.locationPillMode;
      var locOv = typeof json.locale_override === 'string' &&
        VALID_LOCALES.indexOf(json.locale_override) !== -1
        ? json.locale_override
        : null;
      var feed = typeof json.active_feed_id === 'string' &&
        json.active_feed_id.trim().length > 0
        ? json.active_feed_id.trim()
        : defaults.activeFeedId;
      var diptych = typeof json.diptych_mode === 'string' &&
        VALID_DIPTYCH_MODES.indexOf(json.diptych_mode) !== -1
        ? json.diptych_mode
        : defaults.diptychMode;
      var nightDim = typeof json.night_dim === 'string' &&
        VALID_NIGHT_DIMS.indexOf(json.night_dim) !== -1
        ? json.night_dim
        : defaults.nightDim;
      var clockMode = typeof json.clock_mode === 'string' &&
        VALID_CLOCK_MODES.indexOf(json.clock_mode) !== -1
        ? json.clock_mode
        : defaults.clockMode;
      var ambientAudio = typeof json.ambient_audio === 'string' &&
        VALID_AMBIENT_AUDIO.indexOf(json.ambient_audio) !== -1
        ? json.ambient_audio
        : defaults.ambientAudio;
      var pinnedId = typeof json.pinned_artwork_id === 'string' &&
        json.pinned_artwork_id.trim().length > 0
        ? json.pinned_artwork_id.trim()
        : null;

      return {
        rotationSeconds: rot,
        matStyle: mat,
        aspectFilter: aspect,
        mediaFilter: media,
        nightDim: nightDim,
        pinnedArtworkId: pinnedId,
        locationPillMode: pill,
        localeOverride: locOv,
        activeFeedId: feed,
        diptychMode: diptych,
        nightDim: nightDim,
        clockMode: clockMode,
        ambientAudio: ambientAudio,
        pinnedArtworkId: pinnedId,
      };
    } catch (err) {
      return defaults;
    }
  }

  function saveSettings(settings) {
    try {
      if (!storageRef) return;
      storageRef.setItem(
        SETTINGS_KEY,
        JSON.stringify({
          rotation_seconds: settings.rotationSeconds,
          mat_style: settings.matStyle,
          aspect_filter: settings.aspectFilter,
          media_filter: settings.mediaFilter,
          night_dim: settings.nightDim,
          pinned_artwork_id: settings.pinnedArtworkId,
          location_pill_mode: settings.locationPillMode,
          locale_override: settings.localeOverride,
          active_feed_id: settings.activeFeedId,
          diptych_mode: settings.diptychMode,
          night_dim: settings.nightDim,
          clock_mode: settings.clockMode,
          ambient_audio: settings.ambientAudio,
          pinned_artwork_id: settings.pinnedArtworkId,
        })
      );
    } catch (err) {
      // Ignore quota / privacy mode errors
    }
  }

  function getActiveLang() {
    if (typeof state.settings.localeOverride === 'string' &&
      VALID_LOCALES.indexOf(state.settings.localeOverride) !== -1) {
      return state.settings.localeOverride;
    }
    return state.detectedLang;
  }

  function t(key) {
    var lang = getActiveLang();
    if (L10N && L10N.ui && L10N.ui[lang] && hasOwn(L10N.ui[lang], key)) {
      return L10N.ui[lang][key];
    }
    if (L10N && L10N.ui && L10N.ui.en && hasOwn(L10N.ui.en, key)) {
      return L10N.ui.en[key];
    }
    if (hasOwn(FALLBACK_L10N_EN, key)) {
      return FALLBACK_L10N_EN[key];
    }
    return key;
  }

  function tCategory(slug) {
    var lang = getActiveLang();
    if (L10N && L10N.categories && L10N.categories[lang] && hasOwn(L10N.categories[lang], slug)) {
      return L10N.categories[lang][slug];
    }
    if (L10N && L10N.categories && L10N.categories.en && hasOwn(L10N.categories.en, slug)) {
      return L10N.categories.en[slug];
    }
    return slug;
  }

  function tInstitution(slug, fallbackName) {
    var lang = getActiveLang();
    if (lang !== 'en' && L10N && L10N.institutions && L10N.institutions[lang] && hasOwn(L10N.institutions[lang], slug)) {
      return L10N.institutions[lang][slug];
    }
    if (lang === 'en' && fallbackName) {
      return fallbackName;
    }
    if (L10N && L10N.institutions && L10N.institutions[lang] && hasOwn(L10N.institutions[lang], slug)) {
      return L10N.institutions[lang][slug];
    }
    if (L10N && L10N.institutions && L10N.institutions.en && hasOwn(L10N.institutions.en, slug)) {
      return L10N.institutions.en[slug];
    }
    return fallbackName || slug;
  }

  function intervalLabel(seconds) {
    return t('interval_' + seconds);
  }

  function matStyleLabel(style) {
    if (style === 'darkGallery') return t('mat_dark_gallery');
    if (style === 'warmLinen') return t('mat_warm_linen');
    if (style === 'museumWhite') return t('mat_museum_white');
    if (style === 'charcoalMatte') return t('mat_charcoal_matte');
    return t('mat_full_bleed');
  }

  function diptychModeLabel(mode) {
    return mode === 'off' ? t('diptych_off') : t('diptych_auto');
  }

  function nightDimLabel(mode) {
    if (mode === 'autoDusk') return t('dim_auto_dusk');
    if (mode === 'dim70') return t('dim_70');
    if (mode === 'dim45') return t('dim_45');
    return t('dim_off');
  }

  function applyNightDim() {
    if (typeof applyAmbientDim === 'function') {
      applyAmbientDim();
    }
    if (!nightDimVeilEl) return;
    var mode = state.settings.nightDim;
    nightDimVeilEl.className = 'night-dim-veil' +
      (mode === 'dim70' ? ' is-dim-70' : mode === 'dim45' ? ' is-dim-45' : '');
  }

  function clockModeLabel(mode) {
    return mode === 'minimal' ? t('clock_minimal') : t('clock_off');
  }

  function ambientAudioLabel(mode) {
    if (mode === 'museum_hush') return t('audio_museum_hush');
    if (mode === 'gentle_rain') return t('audio_gentle_rain');
    return t('audio_off');
  }

  /* Pure presentation helpers (also exposed on window.CommonsPresentation for testing) */
  function computeDimOpacity(mode, hour) {
    if (mode === 'dim70') return 0.3;
    if (mode === 'dim45') return 0.55;
    if (mode === 'autoDusk') {
      var h = typeof hour === 'number' && isFinite(hour) ? hour : new Date().getHours();
      h = ((h % 24) + 24) % 24;
      if (h >= 7 && h < 19) return 0;
      if (h >= 19 && h < 21) return 0.22;
      return 0.42;
    }
    return 0;
  }

  function computeEffectiveDimOpacity(mode, hour, screensaver) {
    var base = computeDimOpacity(mode, hour);
    if (screensaver && mode === 'off') {
      return SCREENSAVER_DEFAULT_DIM;
    }
    return base;
  }

  function computeClockPlacement(stepIndex) {
    var idx = Math.max(
      0,
      Math.floor(typeof stepIndex === 'number' && isFinite(stepIndex) ? stepIndex : 0)
    );
    var corners = ['bottom-right', 'top-right', 'top-left', 'bottom-left'];
    var corner = corners[idx % 4];
    var cycle = Math.floor(idx / 4);
    var dx = (cycle % 5) * 3;
    var dy = (Math.floor(cycle / 5) % 4) * 3;
    var baseX = 40;
    var baseY = 34;
    var pos = {
      corner: corner,
      top: 'auto',
      right: 'auto',
      bottom: 'auto',
      left: 'auto',
      dx: dx,
      dy: dy,
    };
    if (corner === 'bottom-right') {
      pos.bottom = baseY + dy + 'px';
      pos.right = baseX + dx + 'px';
    } else if (corner === 'top-right') {
      pos.top = baseY + dy + 'px';
      pos.right = baseX + dx + 'px';
    } else if (corner === 'top-left') {
      pos.top = baseY + dy + 'px';
      pos.left = baseX + dx + 'px';
    } else {
      pos.bottom = baseY + dy + 'px';
      pos.left = baseX + dx + 'px';
    }
    return pos;
  }

  function pad2(n) {
    return n < 10 ? '0' + n : String(n);
  }

  function formatClockParts(dateObj, lang) {
    var d = dateObj instanceof Date ? dateObj : new Date();
    var locale = lang === 'ko'
      ? 'ko-KR'
      : (lang && lang !== 'en' ? toBcp47LangAttr(lang) : 'en-US');
    var timeStr = pad2(d.getHours()) + ':' + pad2(d.getMinutes());
    var weekdays = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
    var months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    var dateStr = weekdays[d.getDay()] + ', ' + months[d.getMonth()] + ' ' + d.getDate();

    try {
      if (typeof Intl !== 'undefined' && typeof Intl.DateTimeFormat === 'function') {
        timeStr = new Intl.DateTimeFormat(locale, {
          hour: '2-digit',
          minute: '2-digit',
        }).format(d);
        dateStr = new Intl.DateTimeFormat(locale, {
          weekday: 'short',
          month: 'short',
          day: 'numeric',
        }).format(d);
      }
    } catch (err) {
      // Keep manual fallback strings
    }

    return { time: timeStr, date: dateStr };
  }

  function parseScreensaverQuery(searchStr) {
    if (typeof searchStr !== 'string' || searchStr.length === 0) return false;
    var trimmed = searchStr.charAt(0) === '?' ? searchStr.substring(1) : searchStr;
    if (!trimmed) return false;
    var pairs = trimmed.split('&');
    for (var i = 0; i < pairs.length; i += 1) {
      var part = pairs[i];
      if (!part) continue;
      var eq = part.indexOf('=');
      var k = eq === -1 ? part : part.substring(0, eq);
      var v = eq === -1 ? '' : part.substring(eq + 1);
      try {
        k = decodeURIComponent(k);
        v = decodeURIComponent(v);
      } catch (err) {
        // Ignore malformed URI escape
      }
      if (k === 'mode' && v === 'screensaver') {
        return true;
      }
    }
    return false;
  }

  window.CommonsPresentation = {
    computeDimOpacity: computeDimOpacity,
    computeEffectiveDimOpacity: computeEffectiveDimOpacity,
    computeClockPlacement: computeClockPlacement,
    formatClockParts: formatClockParts,
    parseScreensaverQuery: parseScreensaverQuery,
  };

  function pillModeLabel(mode) {
    if (mode === 'always') return t('location_always');
    if (mode === 'fade15s') return t('location_fade15s');
    return t('location_off');
  }

  /* OLED-safe low-luminance mat tint matching Flutter computeDarkGalleryMatColor */
  function computeDarkGalleryMatColor(dominantHex) {
    var fallback = '#121318';
    if (typeof dominantHex !== 'string') return fallback;
    var trimmed = dominantHex.trim();
    if (hasOwn(darkMatColorCache, trimmed)) {
      return darkMatColorCache[trimmed];
    }
    if (!/^#[0-9a-fA-F]{6}$/.test(trimmed)) return fallback;

    var r = parseInt(trimmed.substring(1, 3), 16) / 255;
    var g = parseInt(trimmed.substring(3, 5), 16) / 255;
    var b = parseInt(trimmed.substring(5, 7), 16) / 255;

    var max = Math.max(r, g, b);
    var min = Math.min(r, g, b);
    var h = 0;
    var s = 0;
    var l = (max + min) / 2;

    if (max !== min) {
      var d = max - min;
      s = l > 0.5 ? d / (2 - max - min) : d / (max + min);
      if (max === r) {
        h = (g - b) / d + (g < b ? 6 : 0);
      } else if (max === g) {
        h = (b - r) / d + 2;
      } else {
        h = (r - g) / d + 4;
      }
      h /= 6;
    }

    var clampedL = Math.max(0.03, Math.min(0.095, l));
    var clampedS = Math.min(s, 0.35);

    function hueToRgb(p, q, tVal) {
      var tt = tVal;
      if (tt < 0) tt += 1;
      if (tt > 1) tt -= 1;
      if (tt < 1 / 6) return p + (q - p) * 6 * tt;
      if (tt < 1 / 2) return q;
      if (tt < 2 / 3) return p + (q - p) * (2 / 3 - tt) * 6;
      return p;
    }

    var outR;
    var outG;
    var outB;
    if (clampedS === 0) {
      outR = clampedL;
      outG = clampedL;
      outB = clampedL;
    } else {
      var q = clampedL < 0.5
        ? clampedL * (1 + clampedS)
        : clampedL + clampedS - clampedL * clampedS;
      var p = 2 * clampedL - q;
      outR = hueToRgb(p, q, h + 1 / 3);
      outG = hueToRgb(p, q, h);
      outB = hueToRgb(p, q, h - 1 / 3);
    }

    var result =
      'rgb(' +
      Math.round(outR * 255) +
      ', ' +
      Math.round(outG * 255) +
      ', ' +
      Math.round(outB * 255) +
      ')';
    if (Object.keys(darkMatColorCache).length > 512) {
      darkMatColorCache = {};
    }
    darkMatColorCache[trimmed] = result;
    return result;
  }

  function svgIcon(name, className) {
    var cls = className ? ' class="' + className + '"' : '';
    var open = '<svg' + cls + ' viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">';
    var paths = {
      pin: '<path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"></path><circle cx="12" cy="10" r="3"></circle>',
      heart: '<path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"></path>',
      heartFilled: '<path fill="currentColor" d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"></path>',
      info: '<circle cx="12" cy="12" r="10"></circle><line x1="12" y1="16" x2="12" y2="12"></line><line x1="12" y1="8" x2="12.01" y2="8"></line>',
      tune: '<line x1="4" y1="21" x2="4" y2="14"></line><line x1="4" y1="10" x2="4" y2="3"></line><line x1="12" y1="21" x2="12" y2="12"></line><line x1="12" y1="8" x2="12" y2="3"></line><line x1="20" y1="21" x2="20" y2="16"></line><line x1="20" y1="12" x2="20" y2="3"></line><line x1="1" y1="14" x2="7" y2="14"></line><line x1="9" y1="8" x2="15" y2="8"></line><line x1="17" y1="16" x2="23" y2="16"></line>',
      left: '<polyline points="15 18 9 12 15 6"></polyline>',
      right: '<polyline points="9 18 15 12 9 6"></polyline>',
      close: '<line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line>',
      check: '<polyline points="20 6 9 17 4 12"></polyline>',
      globe: '<circle cx="12" cy="12" r="10"></circle><line x1="2" y1="12" x2="22" y2="12"></line><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"></path>',
      eyeOff: '<path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"></path><line x1="1" y1="1" x2="23" y2="23"></line>',
      refresh: '<polyline points="23 4 23 10 17 10"></polyline><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"></path>',
      museum: '<path d="M3 22h18"></path><path d="M6 18v-7"></path><path d="M10 18v-7"></path><path d="M14 18v-7"></path><path d="M18 18v-7"></path><polygon points="12 2 20 7 4 7 12 2"></polygon>',
      sparkle: '<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon>',
      compass: '<circle cx="12" cy="12" r="10"></circle><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"></polygon>',
      moon: '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path>',
      gallery: '<rect x="3" y="3" width="18" height="18" rx="2" ry="2"></rect><circle cx="8.5" cy="8.5" r="1.5"></circle><polyline points="21 15 16 10 5 21"></polyline>',
      lock: '<rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect><path d="M7 11V7a5 5 0 0 1 10 0v4"></path>',
      unlock: '<rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect><path d="M7 11V7a5 5 0 0 1 9.9-1"></path>',
      user: '<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle>',
      palette: '<circle cx="13.5" cy="6.5" r=".5"></circle><circle cx="17.5" cy="10.5" r=".5"></circle><circle cx="8.5" cy="7.5" r=".5"></circle><circle cx="6.5" cy="12.5" r=".5"></circle><path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10c.926 0 1.648-.746 1.648-1.688 0-.437-.18-.835-.437-1.125-.29-.289-.438-.652-.438-1.125a1.64 1.64 0 0 1 1.668-1.668h1.996c3.051 0 5.555-2.503 5.555-5.554C21.965 6.012 17.461 2 12 2z"></path>',
      wifiOff: '<line x1="1" y1="1" x2="23" y2="23"></line><path d="M16.72 11.06A10.94 10.94 0 0 1 19 12.55"></path><path d="M5 12.55a10.94 10.94 0 0 1 5.17-2.39"></path><path d="M10.71 5.05A16 16 0 0 1 22.58 9"></path><path d="M1.42 9a15.91 15.91 0 0 1 4.7-2.88"></path><path d="M8.53 16.11a6 6 0 0 1 6.95 0"></path><line x1="12" y1="20" x2="12.01" y2="20"></line>',
      pinHold: '<rect x="6" y="4" width="4" height="16" rx="1"></rect><rect x="14" y="4" width="4" height="16" rx="1"></rect>',
      play: '<polygon points="6 4 20 12 6 20 6 4"></polygon>',
      clock: '<circle cx="12" cy="12" r="10"></circle><polyline points="12 6 12 12 16 14"></polyline>',
      volume: '<polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"></polygon><path d="M15.54 8.46a5 5 0 0 1 0 7.07"></path>',
    };
    return open + (paths[name] || '') + '</svg>';
  }

  function clearEl(el) {
    while (el.firstChild) {
      el.removeChild(el.firstChild);
    }
  }

  function appendSvgIcon(parent, name, className) {
    var cacheKey = name + '|' + (className || '');
    var cached = hasOwn(svgTemplateCache, cacheKey) ? svgTemplateCache[cacheKey] : null;
    if (cached && typeof cached.cloneNode === 'function') {
      parent.appendChild(cached.cloneNode(true));
      return;
    }
    var span = document.createElement('span');
    span.innerHTML = svgIcon(name, className);
    if (span.firstChild) {
      if (typeof span.firstChild.cloneNode === 'function') {
        svgTemplateCache[cacheKey] = span.firstChild;
        parent.appendChild(span.firstChild.cloneNode(true));
      } else {
        parent.appendChild(span.firstChild);
      }
    }
  }

  function getCachedQrSvg(url) {
    if (qrSvgCache.has(url)) {
      var hit = qrSvgCache.get(url);
      qrSvgCache.delete(url);
      qrSvgCache.set(url, hit);
      return hit;
    }
    var svg = QrModule.renderQrSvg(url, { size: 136 });
    if (qrSvgCache.size >= MAX_QR_CACHE_ENTRIES) {
      var oldest = qrSvgCache.keys().next().value;
      qrSvgCache.delete(oldest);
    }
    qrSvgCache.set(url, svg);
    return svg;
  }

  function makeChip(options) {
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'chip';
    if (options.selected) btn.className += ' is-selected';
    if (options.destructive) btn.className += ' is-destructive';
    btn.setAttribute('data-focusable', 'true');
    if (options.focusId) btn.setAttribute('data-focus-id', options.focusId);

    if (options.icon) {
      appendSvgIcon(btn, options.icon, 'chip-icon');
    }
    var labelSpan = document.createElement('span');
    labelSpan.textContent = options.label;
    btn.appendChild(labelSpan);

    if (options.badge) {
      var badgeSpan = document.createElement('span');
      badgeSpan.className = 'chip-badge';
      badgeSpan.textContent = options.badge;
      btn.appendChild(badgeSpan);
    }

    btn.addEventListener('click', function (e) {
      e.stopPropagation();
      options.onClick();
    });
    return btn;
  }

  function isCurrentArtworkPinned() {
    return !!(
      state.currentArtwork &&
      state.settings.pinnedArtworkId &&
      state.settings.pinnedArtworkId === state.currentArtwork.id
    );
  }

  function applyAmbientDim(hourOverride) {
    if (!ambientDimVeilEl) return;
    var opacity = computeEffectiveDimOpacity(
      state.settings.nightDim,
      hourOverride,
      state.isScreensaverMode
    );
    ambientDimVeilEl.style.opacity = String(opacity);
  }

  function stopNightDimScheduler() {
    if (state.timers.nightDim !== null) {
      clearInterval(state.timers.nightDim);
      state.timers.nightDim = null;
    }
  }

  function syncNightDimScheduler() {
    stopNightDimScheduler();
    applyAmbientDim();
    if (state.settings.nightDim === 'autoDusk' && !state.isAppHidden) {
      state.timers.nightDim = setInterval(function () {
        applyAmbientDim();
      }, NIGHT_DIM_CHECK_MS);
    }
  }

  function renderGalleryClock(dateOverride) {
    if (!galleryClockEl) return;
    if (state.settings.clockMode !== 'minimal') {
      galleryClockEl.className = 'gallery-clock is-hidden';
      clearEl(galleryClockEl);
      return;
    }

    var placement = computeClockPlacement(state.clockShiftIndex);
    var parts = formatClockParts(dateOverride, getActiveLang());
    galleryClockEl.style.top = placement.top;
    galleryClockEl.style.right = placement.right;
    galleryClockEl.style.bottom = placement.bottom;
    galleryClockEl.style.left = placement.left;
    galleryClockEl.setAttribute('data-corner', placement.corner);

    var isLeft = placement.corner === 'top-left' || placement.corner === 'bottom-left';
    galleryClockEl.className = 'gallery-clock' + (isLeft ? ' is-left' : '');

    clearEl(galleryClockEl);
    var timeEl = document.createElement('div');
    timeEl.className = 'gallery-clock-time';
    timeEl.textContent = parts.time;
    var dateEl = document.createElement('div');
    dateEl.className = 'gallery-clock-date';
    dateEl.textContent = parts.date;
    galleryClockEl.appendChild(timeEl);
    galleryClockEl.appendChild(dateEl);
  }

  function stopClockScheduler() {
    if (state.timers.clockTick !== null) {
      clearInterval(state.timers.clockTick);
      state.timers.clockTick = null;
    }
    if (state.timers.clockShift !== null) {
      clearInterval(state.timers.clockShift);
      state.timers.clockShift = null;
    }
  }

  function syncClockScheduler() {
    stopClockScheduler();
    renderGalleryClock();
    if (state.settings.clockMode === 'minimal' && !state.isAppHidden) {
      state.timers.clockTick = setInterval(function () {
        renderGalleryClock();
      }, CLOCK_TICK_MS);
      state.timers.clockShift = setInterval(function () {
        state.clockShiftIndex += 1;
        renderGalleryClock();
      }, CLOCK_SHIFT_MS);
    }
  }

  function hasOpenOverlay() {
    return (
      state.showPlacard ||
      state.showShelf ||
      state.showLanguagePicker ||
      state.showExitDialog
    );
  }

  function cancelGalleryTimers() {
    if (state.timers.rotation !== null) {
      clearTimeout(state.timers.rotation);
      state.timers.rotation = null;
    }
    if (state.timers.dwell !== null) {
      clearTimeout(state.timers.dwell);
      state.timers.dwell = null;
    }
    if (state.timers.skipWindow !== null) {
      clearTimeout(state.timers.skipWindow);
      state.timers.skipWindow = null;
    }
  }

  function armTimersForCurrent() {
    cancelGalleryTimers();
    if (!state.currentArtwork || state.isAppHidden) return;

    if (state.withinFastSkipWindow) {
      state.timers.skipWindow = setTimeout(function () {
        state.withinFastSkipWindow = false;
      }, FAST_SKIP_MS);
    }

    var intervalSec = state.settings.rotationSeconds;
    if (!state.dwellRecordedForCurrent) {
      var dwellSec = intervalSec > 0 ? Math.round(intervalSec * 0.75) : 60;
      var targetArt = state.currentArtwork;
      state.timers.dwell = setTimeout(function () {
        if (
          state.currentArtwork &&
          state.currentArtwork.id === targetArt.id &&
          !state.dwellRecordedForCurrent
        ) {
          state.dwellRecordedForCurrent = true;
          tasteEngine.recordDwell(targetArt);
        }
      }, dwellSec * 1000);
    }

    if (intervalSec > 0 && !hasOpenOverlay() && !isCurrentArtworkPinned()) {
      state.timers.rotation = setTimeout(function () {
        if (!hasOpenOverlay() && !isCurrentArtworkPinned()) {
          goNext(false);
        }
      }, intervalSec * 1000);
    }
  }

  function aspectFilterLabel(mode) {
    return mode === 'widescreen' ? t('aspect_widescreen') : t('aspect_all');
  }

  function mediaFilterLabel(mode) {
    if (mode === 'painting') return t('media_painting');
    if (mode === 'photo') return t('media_photo');
    return t('media_all');
  }

  function isPhotoArtwork(artwork) {
    if (!artwork || typeof artwork !== 'object') return false;
    var slug = typeof artwork.institution_slug === 'string' ? artwork.institution_slug : '';
    if (hasOwn(PHOTO_INSTITUTION_SLUGS, slug)) return true;
    var cats = Array.isArray(artwork.categories) ? artwork.categories : [];
    if (cats.indexOf('photography') !== -1) return true;
    if (slug === 'wikimedia_featured') {
      for (var i = 0; i < cats.length; i += 1) {
        if (hasOwn(FINE_ART_STYLE_CATEGORIES, cats[i])) return false;
      }
      var titleTags = (String(artwork.title || '') + ' ' + (Array.isArray(artwork.tags) ? artwork.tags.join(' ') : '')).toLowerCase();
      return titleTags.indexOf('painting') === -1;
    }
    var med = typeof artwork.medium === 'string' ? artwork.medium.trim().toLowerCase() : '';
    if (med && med !== 'photography & fine art' && PHOTO_MEDIUM_RE.test(med)) {
      return true;
    }
    return false;
  }

  function matchesMediaFilter(artwork) {
    var mode = state.settings.mediaFilter;
    if (mode === 'photo') return isPhotoArtwork(artwork);
    if (mode === 'painting') return !isPhotoArtwork(artwork);
    return true;
  }

  function canFillScreen(artwork) {
    if (!artwork || typeof artwork.width !== 'number' || typeof artwork.height !== 'number') {
      return false;
    }
    if (artwork.width <= 0 || artwork.height <= 0) return false;
    var ratio = artwork.width / artwork.height;
    return ratio >= 1.42 && ratio <= 2.25 && Math.min(artwork.width, artwork.height) >= 600;
  }

  function canSafeCover(artwork) {
    if (!artwork || typeof artwork.width !== 'number' || typeof artwork.height !== 'number') {
      return false;
    }
    if (artwork.width <= 0 || artwork.height <= 0) return false;
    var ratio = artwork.width / artwork.height;
    return ratio >= 1.25 && ratio <= 2.35 && Math.min(artwork.width, artwork.height) >= 600;
  }

  function matchesAspectFilter(artwork) {
    return state.settings.aspectFilter !== 'widescreen' || canFillScreen(artwork);
  }

  function matchesActiveFilters(artwork) {
    return matchesAspectFilter(artwork) && matchesMediaFilter(artwork);
  }

  function getFilteredPool(artworks) {
    if (!Array.isArray(artworks)) return [];
    if (state.settings.aspectFilter !== 'widescreen' && state.settings.mediaFilter === 'all') {
      return artworks;
    }
    return artworks.filter(matchesActiveFilters);
  }

  function shouldUseDiptychFor(artwork) {
    if (!DiptychModule || !artwork) return false;
    if (state.settings.diptychMode !== 'auto') return false;
    if (state.settings.aspectFilter === 'widescreen') return false;
    if (state.settings.matStyle === 'fullBleed') return false;
    return DiptychModule.isPortrait(artwork);
  }

  function findDiptychPartner(primary) {
    if (!shouldUseDiptychFor(primary)) return null;
    if (!state.catalog || !Array.isArray(state.catalog.artworks)) return null;
    var feedId = state.settings.activeFeedId;
    var candidates = state.catalog.artworks.filter(function (art) {
      return (
        art &&
        typeof art.id === 'string' &&
        art.id !== primary.id &&
        !tasteEngine.isHidden(art.id) &&
        !state.failedArtworkIdsInStreak.has(art.id) &&
        matchesFeed(art, feedId)
      );
    });
    return DiptychModule.findPartner(primary, candidates, state.failedArtworkIdsInStreak);
  }

  function applyLayerFraming(layerEl, artwork, isDiptych) {
    layerEl.classList.remove('is-full-bleed');
    layerEl.classList.remove('is-full-bleed-contain');
    layerEl.classList.remove('is-warm-linen');
    layerEl.classList.remove('is-museum-white');
    layerEl.classList.remove('is-charcoal-matte');
    if (isDiptych) {
      layerEl.classList.add('is-diptych');
    } else {
      layerEl.classList.remove('is-diptych');
    }

    var matStyle = state.settings.matStyle;
    var wantsFullBleed = matStyle === 'fullBleed';

    if (wantsFullBleed) {
      if (canSafeCover(artwork)) {
        layerEl.classList.add('is-full-bleed');
      } else {
        // Extreme portraits or wide scrolls in Fill Screen mode stay uncropped on pure black
        // instead of zooming 10x-35x with object-fit: cover.
        layerEl.classList.add('is-full-bleed-contain');
      }
      layerEl.style.backgroundColor = '#08080a';
      return;
    }

    if (matStyle === 'warmLinen') {
      layerEl.classList.add('is-warm-linen');
      layerEl.style.backgroundColor = '#DDD5C7';
      return;
    }

    if (matStyle === 'museumWhite') {
      layerEl.classList.add('is-museum-white');
      layerEl.style.backgroundColor = '#ECEAE4';
      return;
    }

    if (matStyle === 'charcoalMatte') {
      layerEl.classList.add('is-charcoal-matte');
      layerEl.style.backgroundColor = '#1D1F24';
      return;
    }

    if (!isDiptych && canFillScreen(artwork)) {
      layerEl.classList.add('is-full-bleed');
      layerEl.style.backgroundColor = '#08080a';
      return;
    }

    layerEl.style.backgroundColor = computeDarkGalleryMatColor(artwork.dominant_hex);
  }

  function refreshActiveLayerFraming() {
    if (!state.currentArtwork || state.activeSlot < 0) return;
    var activeLayer = state.activeSlot === 0 ? layerA : layerB;
    applyLayerFraming(activeLayer, state.currentArtwork, !!state.currentPartner);
  }

  function releaseInactiveSlot(inactiveImg) {
    if (!inactiveImg) return;
    inactiveImg.onload = null;
    inactiveImg.onerror = null;
    inactiveImg.removeAttribute('src');
  }

  function releasePreloadImage(img) {
    if (!img) return;
    img.onload = null;
    img.onerror = null;
    if (typeof img.removeAttribute === 'function') {
      img.removeAttribute('src');
    } else {
      img.src = '';
    }
  }

  function clearUpcomingQueue() {
    Object.keys(state.preloadCache).forEach(function (cachedId) {
      releasePreloadImage(state.preloadCache[cachedId]);
    });
    state.upcomingQueue = [];
    state.preloadCache = {};
  }

  function isEligibleForQueue(art) {
    if (!art || typeof art.id !== 'string') return false;
    if (tasteEngine.isHidden(art.id)) return false;
    if (state.failedArtworkIdsInStreak.has(art.id)) return false;
    if (!matchesFeed(art, state.settings.activeFeedId)) return false;
    if (state.currentArtwork && state.currentArtwork.id === art.id) return false;
    if (state.currentPartner && state.currentPartner.id === art.id) return false;
    // A page can arrive after an offline/exhausted pool already queued repeats.
    // Revalidate lookahead so newly available unseen works take precedence.
    if (tasteEngine.hasSeen(art.id) && state.catalog && state.catalog.artworks.some(function (candidate) {
      return candidate &&
        (!state.currentArtwork || candidate.id !== state.currentArtwork.id) &&
        !tasteEngine.hasSeen(candidate.id) &&
        !tasteEngine.isHidden(candidate.id) &&
        !state.failedArtworkIdsInStreak.has(candidate.id) &&
        matchesFeed(candidate, state.settings.activeFeedId);
    })) return false;
    return true;
  }

  function syncPreloadCache() {
    var queuedIds = new Set();
    for (var i = 0; i < state.upcomingQueue.length; i += 1) {
      queuedIds.add(state.upcomingQueue[i].id);
    }
    Object.keys(state.preloadCache).forEach(function (cachedId) {
      if (!queuedIds.has(cachedId)) {
        releasePreloadImage(state.preloadCache[cachedId]);
        delete state.preloadCache[cachedId];
      }
    });
    for (var j = 0; j < state.upcomingQueue.length; j += 1) {
      var queued = state.upcomingQueue[j];
      if (!hasOwn(state.preloadCache, queued.id)) {
        var img = new Image();
        img.decoding = 'async';
        img.src = queued.image_url;
        state.preloadCache[queued.id] = img;
      }
    }
  }

  function fillUpcomingQueue() {
    if (!state.catalog || !Array.isArray(state.catalog.artworks)) return;

    var seenQueued = new Set();
    state.upcomingQueue = state.upcomingQueue.filter(function (art) {
      if (!isEligibleForQueue(art)) return false;
      if (seenQueued.has(art.id)) return false;
      seenQueued.add(art.id);
      return true;
    });

    var excludedIds = new Set();
    if (state.currentArtwork && typeof state.currentArtwork.id === 'string') {
      excludedIds.add(state.currentArtwork.id);
    }
    if (state.currentPartner && typeof state.currentPartner.id === 'string') {
      excludedIds.add(state.currentPartner.id);
    }
    state.failedArtworkIdsInStreak.forEach(function (failedId) {
      excludedIds.add(failedId);
    });
    for (var i = 0; i < state.upcomingQueue.length; i += 1) {
      excludedIds.add(state.upcomingQueue[i].id);
    }

    var lastRef = state.upcomingQueue.length > 0
      ? state.upcomingQueue[state.upcomingQueue.length - 1]
      : state.currentArtwork;

    if (state.upcomingQueue.length < LOOKAHEAD_QUEUE_LENGTH) {
      var feedId = state.settings.activeFeedId;
      var basePool = state.catalog.artworks.filter(function (art) {
        return (
          art &&
          typeof art.id === 'string' &&
          !excludedIds.has(art.id) &&
          !tasteEngine.isHidden(art.id) &&
          matchesFeed(art, feedId)
        );
      });

      while (state.upcomingQueue.length < LOOKAHEAD_QUEUE_LENGTH && basePool.length > 0) {
        var pool = basePool.filter(function (art) {
          return !excludedIds.has(art.id);
        });
        if (pool.length === 0) break;

        var next = tasteEngine.nextArtwork(pool, {
          feedId: feedId,
          current: lastRef,
        });
        if (!next || excludedIds.has(next.id)) break;

        state.upcomingQueue.push(next);
        excludedIds.add(next.id);
        lastRef = next;
      }
    }

    syncPreloadCache();
  }

  function renderLocationPill() {
    if (state.timers.pillFade !== null) {
      clearTimeout(state.timers.pillFade);
      state.timers.pillFade = null;
    }

    var art = state.currentArtwork;
    var mode = state.settings.locationPillMode;
    var location = art ? CatalogModule.resolveLocation(art, getActiveLang()) : null;

    if (!art || mode === 'off' || location === null) {
      locationPillEl.className = 'location-pill is-hidden';
      clearEl(locationPillEl);
      return;
    }

    var idx = Math.max(0, state.transitionIndex);
    var isBottomLeft = idx % 2 === 0;
    var dx = (idx % 3) * 4;
    var dy = (Math.floor(idx / 2) % 3) * 3;

    locationPillEl.style.bottom = 32 + dy + 'px';
    if (isBottomLeft) {
      locationPillEl.style.left = 38 + dx + 'px';
      locationPillEl.style.right = 'auto';
    } else {
      locationPillEl.style.right = 38 + dx + 'px';
      locationPillEl.style.left = 'auto';
    }

    clearEl(locationPillEl);
    appendSvgIcon(locationPillEl, 'pin', 'location-pill-icon');
    var textSpan = document.createElement('span');
    textSpan.className = 'location-pill-text';
    textSpan.textContent = location;
    locationPillEl.appendChild(textSpan);
    locationPillEl.className = 'location-pill is-visible';

    if (mode === 'fade15s') {
      state.timers.pillFade = setTimeout(function () {
        locationPillEl.className = 'location-pill';
      }, 15000);
    }
  }

  function renderArtworkCaption() {
    // Older cached HTML can briefly coexist with the newer script during an update.
    if (!artworkCaptionEl) return;
    var art = state.displayedArtwork;
    var partner = state.displayedPartner;
    var visible = state.showHoverControls && !hasOpenOverlay() && state.currentArtwork && art;
    artworkCaptionEl.className = 'artwork-caption' + (visible ? ' is-visible' : '');
    artworkCaptionEl.setAttribute('aria-hidden', visible ? 'false' : 'true');
    if (!visible) return;

    clearEl(artworkCaptionEl);
    var details;
    if (partner) {
      var leftSummary = t('placard_diptych_left') + ': ' + art.title + (art.artist ? ' — ' + art.artist : '');
      var rightSummary = t('placard_diptych_right') + ': ' + partner.title + (partner.artist ? ' — ' + partner.artist : '');
      var instLeft = tInstitution(art.institution_slug, art.source_institution);
      var instRight = tInstitution(partner.institution_slug, partner.source_institution);
      var instLine = instLeft === instRight ? instLeft : [instLeft, instRight].filter(Boolean).join(' · ');
      details = [
        ['artwork-caption-title', leftSummary],
        ['artwork-caption-artist', rightSummary],
        ['artwork-caption-collection', instLine],
      ];
    } else {
      details = [
        ['artwork-caption-title', art.title],
        ['artwork-caption-artist', [art.artist, art.year].filter(Boolean).join(' · ')],
        ['artwork-caption-collection', tInstitution(art.institution_slug, art.source_institution)],
      ];
    }
    details.forEach(function (detail) {
      if (!detail[1]) return;
      var line = document.createElement('p');
      line.className = detail[0];
      line.textContent = detail[1];
      artworkCaptionEl.appendChild(line);
    });
  }

  function renderHoverControls() {
    renderArtworkCaption();
    if (!state.showHoverControls || hasOpenOverlay() || !state.currentArtwork) {
      hoverControlsEl.className = 'hover-controls';
      state.pointerOverControls = false;
      return;
    }
    var focusedIndex = Array.prototype.indexOf.call(hoverControlsEl.children, document.activeElement);
    var isFav = tasteEngine.isFavorite(state.currentArtwork.id);
    var isPinned = isCurrentArtworkPinned();
    clearEl(hoverControlsEl);

    var buttons = [
      { icon: 'left', title: t('hint_prev'), action: goPrevious },
      {
        icon: isFav ? 'heartFilled' : 'heart',
        title: isFav ? t('placard_liked') : t('placard_like'),
        cls: isFav ? 'is-liked' : '',
        pressed: isFav,
        action: toggleFavorite,
      },
      {
        icon: isPinned ? 'lock' : 'unlock',
        title: isPinned ? t('placard_unpin') : t('placard_pin'),
        cls: isPinned ? 'is-pinned' : '',
        pressed: isPinned,
        action: togglePinCurrentArtwork,
      },
      { icon: 'info', title: t('hint_ok_info'), action: openPlacard },
      {
        icon: isPinned ? 'play' : 'pinHold',
        title: isPinned ? t('pin_active') : t('settings_pin_artwork'),
        cls: isPinned ? 'is-pinned' : '',
        pressed: isPinned,
        action: togglePinCurrentArtwork,
      },
      { icon: 'tune', title: t('hint_down_menu'), action: openShelf },
      { icon: 'right', title: t('hint_next'), action: function () { goNext(true); } },
    ];

    buttons.forEach(function (spec) {
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'hover-btn' + (spec.cls ? ' ' + spec.cls : '');
      btn.setAttribute('aria-label', spec.title);
      if (typeof spec.pressed === 'boolean') btn.setAttribute('aria-pressed', String(spec.pressed));
      btn.innerHTML = svgIcon(spec.icon);
      var label = document.createElement('span');
      label.className = 'hover-btn-label';
      label.setAttribute('aria-hidden', 'true');
      label.textContent = spec.title;
      btn.appendChild(label);
      btn.addEventListener('click', function (e) {
        e.stopPropagation();
        spec.action();
      });
      hoverControlsEl.appendChild(btn);
    });

    hoverControlsEl.className = 'hover-controls is-visible' + (state.controlsUseKeyboard ? ' is-keyboard' : '');
    if (focusedIndex !== -1) hoverControlsEl.children[focusedIndex].focus();
  }

  function renderEmptyState() {
    if (state.currentArtwork || !state.catalog) {
      emptyStateEl.className = 'empty-state is-hidden';
      clearEl(emptyStateEl);
      return;
    }

    var feedId = state.settings.activeFeedId;
    var isFav = feedId === 'favorites';
    var isNew = feedId === 'new_to_you';

    var title = state.allImagesFailed
      ? t('empty_offline_title')
      : (isFav
        ? t('empty_favorites_title')
        : (isNew ? t('empty_new_to_you_title') : t('empty_all_hidden_title')));
    var body = state.allImagesFailed
      ? t('empty_offline_body')
      : (isFav
        ? t('empty_favorites_body')
        : (isNew ? t('empty_new_to_you_body') : t('empty_all_hidden_body')));

    clearEl(emptyStateEl);
    var card = document.createElement('div');
    card.className = 'empty-card';

    var iconWrap = document.createElement('div');
    iconWrap.innerHTML = svgIcon(
      state.allImagesFailed ? 'wifiOff' : (isFav ? 'heart' : 'gallery'),
      'empty-icon'
    );
    card.appendChild(iconWrap.firstChild);

    var h2 = document.createElement('h2');
    h2.className = 'empty-title';
    h2.textContent = title;
    card.appendChild(h2);

    var p = document.createElement('p');
    p.className = 'empty-body';
    p.textContent = body;
    card.appendChild(p);

    var actions = document.createElement('div');
    actions.className = 'chip-wrap';

    if (state.allImagesFailed) {
      actions.appendChild(
        makeChip({
          label: t('empty_action_retry'),
          icon: 'refresh',
          selected: true,
          focusId: 'empty-retry',
          onClick: function () {
            state.failedArtworkIdsInStreak.clear();
            state.consecutiveImageErrors = 0;
            state.allImagesFailed = false;
            selectInitialForActiveFeed();
            restoreCanvasFocus();
          },
        })
      );
      if (feedId !== 'for_you') {
        actions.appendChild(
          makeChip({
            label: t('empty_action_for_you'),
            selected: false,
            focusId: 'empty-for-you',
            onClick: function () {
              selectFeed('for_you');
            },
          })
        );
      }
    } else {
      if (feedId !== 'for_you') {
        actions.appendChild(
          makeChip({
            label: t('empty_action_for_you'),
            selected: true,
            focusId: 'empty-for-you',
            onClick: function () {
              selectFeed('for_you');
            },
          })
        );
      }

      if (!isFav && !isNew) {
        actions.appendChild(
          makeChip({
            label: t('empty_action_reset_taste'),
            destructive: true,
            focusId: 'empty-reset',
            onClick: handleResetTasteProfile,
          })
        );
      }
    }

    card.appendChild(actions);
    emptyStateEl.appendChild(card);
    emptyStateEl.className = 'empty-state';

    var firstBtn = emptyStateEl.querySelector('[data-focusable="true"]');
    if (firstBtn && !hasOpenOverlay()) {
      firstBtn.focus();
    }
  }

  function showToast(message, iconName) {
    if (state.timers.toast !== null) {
      clearTimeout(state.timers.toast);
    }
    clearEl(toastPillEl);
    if (iconName) {
      appendSvgIcon(toastPillEl, iconName, 'toast-icon');
    }
    var toastSpan = document.createElement('span');
    toastSpan.className = 'toast-text';
    toastSpan.textContent = message;
    toastPillEl.appendChild(toastSpan);
    toastPillEl.className = 'toast-pill is-visible';

    state.timers.toast = setTimeout(function () {
      toastPillEl.className = 'toast-pill';
      state.timers.toast = null;
    }, 2000);
  }

  function displayArtwork(next, options) {
    var pushHistory = !options || options.pushCurrentToHistory !== false;
    var previous = state.currentArtwork;
    if (
      pushHistory &&
      previous &&
      previous.id !== next.id &&
      !tasteEngine.isHidden(previous.id)
    ) {
      state.history.push(previous);
      if (state.history.length > MAX_HISTORY_LENGTH) {
        state.history.shift();
      }
    }

    var targetSlot = state.activeSlot === 0 ? 1 : 0;
    var nextLayer = targetSlot === 0 ? layerA : layerB;
    var nextImg = targetSlot === 0 ? imgA : imgB;
    var nextImg2 = targetSlot === 0 ? imgA2 : imgB2;
    var nextBevel2 = targetSlot === 0 ? bevelA2 : bevelB2;
    var prevLayer = targetSlot === 0 ? layerB : layerA;
    var prevImg = targetSlot === 0 ? imgB : imgA;
    var prevImg2 = targetSlot === 0 ? imgB2 : imgA2;
    var prevBevel2 = targetSlot === 0 ? bevelB2 : bevelA2;

    var partner = nextImg2 ? findDiptychPartner(next) : null;

    cancelGalleryTimers();
    state.withinFastSkipWindow = true;
    state.dwellRecordedForCurrent = false;
    state.allImagesFailed = false;
    state.upcomingQueue = state.upcomingQueue.filter(function (item) {
      return item.id !== next.id && (!partner || item.id !== partner.id);
    });
    state.currentArtwork = next;
    state.currentPartner = partner;
    state.transitionIndex += 1;

    emptyStateEl.className = 'empty-state is-hidden';
    if (!previous && !hasOpenOverlay()) {
      restoreCanvasFocus();
    }
    renderLocationPill();
    renderHoverControls();
    if (state.showShelf) {
      refreshShelfFilmstrip();
    }
    armTimersForCurrent();

    state.loadToken += 1;
    var myToken = state.loadToken;

    if (state.timers.cleanupSlot !== null) {
      clearTimeout(state.timers.cleanupSlot);
      state.timers.cleanupSlot = null;
    }

    releaseInactiveSlot(nextImg);
    releaseInactiveSlot(nextImg2);
    applyLayerFraming(nextLayer, next, !!partner);
    if (nextBevel2) {
      if (partner) {
        nextBevel2.classList.remove('is-hidden');
      } else {
        nextBevel2.classList.add('is-hidden');
      }
    }

    var primaryReady = false;
    var partnerReady = !partner;
    var committed = false;

    function commitLoadedLayer() {
      if (state.loadToken !== myToken || committed) return;
      if (!primaryReady || !partnerReady) return;
      committed = true;

      state.failedArtworkIdsInStreak.clear();
      state.consecutiveImageErrors = 0;
      tasteEngine.recordShown(next);
      if (partner) {
        tasteEngine.recordShown(partner);
      }
      state.displayedArtwork = next;
      state.displayedPartner = partner;
      renderArtworkCaption();

      nextLayer.classList.add('is-active');
      prevLayer.classList.remove('is-active');
      state.activeSlot = targetSlot;

      if (state.timers.cleanupSlot !== null) {
        clearTimeout(state.timers.cleanupSlot);
      }
      state.timers.cleanupSlot = setTimeout(function () {
        if (state.activeSlot === targetSlot) {
          releaseInactiveSlot(prevImg);
          releaseInactiveSlot(prevImg2);
          if (prevBevel2) {
            prevBevel2.classList.add('is-hidden');
          }
          prevLayer.classList.remove('is-diptych');
        }
        state.timers.cleanupSlot = null;
      }, CROSSFADE_MS);

      // Queue lookahead preloads & pool top-up after the hero image is ready
      // so speculative preloads never contend with the active artwork's download.
      fillUpcomingQueue();
      maybeTopUpPool();
    }

    function onPrimaryDecoded() {
      if (state.loadToken !== myToken) return;
      primaryReady = true;
      commitLoadedLayer();
    }

    nextImg.onload = function () {
      if (state.loadToken !== myToken) return;
      nextImg.onload = null;
      nextImg.onerror = null;
      if (typeof nextImg.decode === 'function') {
        nextImg.decode().then(onPrimaryDecoded, onPrimaryDecoded);
      } else {
        onPrimaryDecoded();
      }
    };

    nextImg.onerror = function () {
      if (state.loadToken !== myToken) return;
      releaseInactiveSlot(nextImg);
      releaseInactiveSlot(nextImg2);
      if (nextBevel2) nextBevel2.classList.add('is-hidden');
      nextLayer.classList.remove('is-diptych');
      state.currentPartner = null;
      handleImageError(next);
    };

    if (partner && nextImg2) {
      var onPartnerDecoded = function () {
        if (state.loadToken !== myToken) return;
        partnerReady = true;
        commitLoadedLayer();
      };

      nextImg2.onload = function () {
        if (state.loadToken !== myToken) return;
        nextImg2.onload = null;
        nextImg2.onerror = null;
        if (typeof nextImg2.decode === 'function') {
          nextImg2.decode().then(onPartnerDecoded, onPartnerDecoded);
        } else {
          onPartnerDecoded();
        }
      };

      nextImg2.onerror = function () {
        if (state.loadToken !== myToken) return;
        // Companion image failed: gracefully fall back to single-frame for primary artwork.
        state.failedArtworkIdsInStreak.add(partner.id);
        partner = null;
        state.currentPartner = null;
        releaseInactiveSlot(nextImg2);
        if (nextBevel2) nextBevel2.classList.add('is-hidden');
        applyLayerFraming(nextLayer, next, false);
        partnerReady = true;
        commitLoadedLayer();
      };

      nextImg2.src = partner.image_url;
    }

    nextImg.src = next.image_url;
  }

  function applySelectedArtwork(next, options) {
    if (!next) {
      clearUpcomingQueue();
      cancelGalleryTimers();
      state.currentArtwork = null;
      state.displayedArtwork = null;
      state.currentPartner = null;
      state.displayedPartner = null;
      layerA.classList.remove('is-active');
      layerB.classList.remove('is-active');
      layerA.classList.remove('is-diptych');
      layerB.classList.remove('is-diptych');
      if (bevelA2) bevelA2.classList.add('is-hidden');
      if (bevelB2) bevelB2.classList.add('is-hidden');
      releaseInactiveSlot(imgA);
      releaseInactiveSlot(imgB);
      releaseInactiveSlot(imgA2);
      releaseInactiveSlot(imgB2);
      renderLocationPill();
      renderHoverControls();
      renderEmptyState();
      maybeTopUpPool();
      return;
    }
    displayArtwork(next, options);
  }

  function handleImageError(failed) {
    if (!state.catalog || !state.currentArtwork || state.currentArtwork.id !== failed.id) {
      return;
    }

    if (state.settings.pinnedArtworkId === failed.id) {
      updateSettings({ pinnedArtworkId: null });
    }

    state.failedArtworkIdsInStreak.add(failed.id);
    if (hasOwn(state.preloadCache, failed.id)) {
      releasePreloadImage(state.preloadCache[failed.id]);
      delete state.preloadCache[failed.id];
    }
    state.upcomingQueue = state.upcomingQueue.filter(function (art) {
      return art.id !== failed.id && !state.failedArtworkIdsInStreak.has(art.id);
    });
    state.consecutiveImageErrors += 1;

    // Cap error skips at catalog size and never record a skip taste penalty.
    if (state.consecutiveImageErrors >= state.catalog.artworks.length) {
      state.allImagesFailed = true;
      applySelectedArtwork(null, { pushCurrentToHistory: false });
      return;
    }

    var next = null;
    while (state.upcomingQueue.length > 0) {
      var queued = state.upcomingQueue.shift();
      if (isEligibleForQueue(queued) && queued.id !== failed.id) {
        next = queued;
        break;
      }
    }

    if (!next) {
      var remainingPool = getFilteredPool(state.catalog.artworks).filter(function (art) {
        return !state.failedArtworkIdsInStreak.has(art.id);
      });
      if (remainingPool.length === 0) {
        state.allImagesFailed = true;
        applySelectedArtwork(null, { pushCurrentToHistory: false });
        return;
      }

      next = tasteEngine.nextArtwork(remainingPool, {
        feedId: state.settings.activeFeedId,
        current: failed,
      });
    }
    if (!next || next.id === failed.id || state.failedArtworkIdsInStreak.has(next.id)) {
      state.allImagesFailed = true;
      applySelectedArtwork(null, { pushCurrentToHistory: false });
      return;
    }

    displayArtwork(next, { pushCurrentToHistory: false });
  }

  function matchesFeed(art, feedId) {
    if (!matchesActiveFilters(art)) return false;
    if (feedId === 'for_you') return true;
    if (feedId === 'favorites') return tasteEngine.isFavorite(art.id);
    if (feedId === 'new_to_you') return !tasteEngine.hasSeen(art.id);
    if (
      typeof feedId === 'string' &&
      (feedId.indexOf('cat:') === 0 || feedId.indexOf('cats:') === 0)
    ) {
      var selectedCats = TasteEngineModule.parseSelectedCategories(feedId);
      if (selectedCats.length === 0 || !Array.isArray(art.categories)) return false;
      for (var i = 0; i < selectedCats.length; i += 1) {
        if (art.categories.indexOf(selectedCats[i]) !== -1) {
          return true;
        }
      }
      return false;
    }
    if (typeof feedId === 'string' && feedId.indexOf('inst:') === 0) {
      return art.institution_slug === feedId.substring(5);
    }
    if (typeof feedId === 'string' && feedId.indexOf('mood:') === 0) {
      return typeof art.mood === 'string' && art.mood.toLowerCase() === feedId.substring(5).trim().toLowerCase();
    }
    if (typeof feedId === 'string' && feedId.indexOf('artist:') === 0) {
      var targetArtist = feedId.substring(7).trim().toLowerCase();
      return targetArtist.length > 0 && typeof art.artist === 'string' && art.artist.trim().toLowerCase() === targetArtist;
    }
    if (typeof feedId === 'string' && feedId.indexOf('pal:') === 0) {
      var palSlug = feedId.substring(4);
      var artPal = (typeof art.palette === 'string' && art.palette.length > 0)
        ? art.palette
        : (PalettesModule && typeof PalettesModule.classifyPalette === 'function'
          ? PalettesModule.classifyPalette(art.dominant_hex)
          : 'muted_neutrals');
      return artPal === palSlug;
    }
    if (typeof feedId === 'string' && feedId.indexOf('exh:') === 0) {
      var exhSlug = feedId.substring(4).trim();
      for (var ei = 0; ei < ExhibitionsList.length; ei += 1) {
        var exh = ExhibitionsList[ei];
        if (!exh || exh.slug !== exhSlug || !exh.filter) continue;
        var flt = exh.filter;
        if (Array.isArray(flt.categories) && flt.categories.length > 0) {
          var cats = Array.isArray(art.categories) ? art.categories : [];
          var catHit = false;
          for (var ci = 0; ci < flt.categories.length; ci += 1) {
            if (cats.indexOf(flt.categories[ci]) !== -1) { catHit = true; break; }
          }
          if (!catHit) return false;
        }
        if (Array.isArray(flt.institutions) && flt.institutions.length > 0) {
          if (flt.institutions.indexOf(art.institution_slug) === -1) return false;
        }
        if (Array.isArray(flt.palettes) && flt.palettes.length > 0) {
          var ap = (typeof art.palette === 'string' && art.palette.length > 0)
            ? art.palette
            : (PalettesModule && typeof PalettesModule.classifyPalette === 'function'
              ? PalettesModule.classifyPalette(art.dominant_hex)
              : 'muted_neutrals');
          if (flt.palettes.indexOf(ap) === -1) return false;
        }
        if (Array.isArray(flt.tags) && flt.tags.length > 0) {
          var hay = ((art.title || '') + ' ' + (art.artist || '') + ' ' + (art.medium || '') + ' ' +
            (Array.isArray(art.tags) ? art.tags.join(' ') : '')).toLowerCase();
          var tagHit = false;
          for (var ti = 0; ti < flt.tags.length; ti += 1) {
            if (hay.indexOf(String(flt.tags[ti]).toLowerCase()) !== -1) { tagHit = true; break; }
          }
          if (!tagHit) return false;
        }
        return true;
      }
      return !!(ExhibitionsModule && ExhibitionsModule.matchesExhibition(art, exhSlug));
    }
    return false;
  }

  // Works that must never be evicted from the rolling pool.
  function isProtectedArtworkId(id) {
    if (state.currentArtwork && state.currentArtwork.id === id) return true;
    if (state.currentPartner && state.currentPartner.id === id) return true;
    if (state.settings.pinnedArtworkId && state.settings.pinnedArtworkId === id) return true;
    if (tasteEngine.isFavorite(id)) return true;
    var i;
    for (i = 0; i < state.upcomingQueue.length; i += 1) {
      if (state.upcomingQueue[i].id === id) return true;
    }
    for (i = 0; i < state.history.length; i += 1) {
      if (state.history[i].id === id) return true;
    }
    return false;
  }

  function maybeTopUpPool() {
    if (state.feedController) {
      state.feedController.maybeTopUp();
    }
  }

  // Called by the feed controller after a fetched page was merged into state.catalog.artworks.
  function handlePoolChanged() {
    if (!state.catalog) return;
    if (state.showShelf) {
      refreshShelfFilmstrip();
    }
    if (state.currentArtwork) {
      fillUpcomingQueue();
      return;
    }
    var next = tasteEngine.nextArtwork(getFilteredPool(state.catalog.artworks), {
      feedId: state.settings.activeFeedId,
    });
    if (next) {
      state.allImagesFailed = false;
      state.failedArtworkIdsInStreak.clear();
      state.consecutiveImageErrors = 0;
      applySelectedArtwork(next, { pushCurrentToHistory: false });
    }
  }

  // Keep the favorites snapshot (full artwork objects, newest last) in step with the taste engine.
  function syncFavoritesSnapshot(changedArt) {
    if (!FeedModule) return;
    var favIds = new Set(tasteEngine.getFavoriteIds());
    var changedId = changedArt && typeof changedArt.id === 'string' ? changedArt.id : null;
    var list = state.favoritesSnapshot.filter(function (art) {
      return favIds.has(art.id) && art.id !== changedId;
    });
    if (changedId !== null && favIds.has(changedId)) {
      list.push(changedArt);
    }
    if (list.length > FeedModule.SNAPSHOT_CAP) {
      list = list.slice(list.length - FeedModule.SNAPSHOT_CAP);
    }
    state.favoritesSnapshot = list;
    FeedModule.writeFavoritesSnapshot(storageRef, list);
  }

  // Upgrade path: pull favorites out of the legacy full-catalog cache, then drop the cache.
  // The blob is cleared before the snapshot is written so its size can't make that write fail.
  function takeLegacyFavorites(cdnBaseUrl) {
    var rescued = [];
    if (typeof CatalogModule.readLegacyCachedArtworks === 'function') {
      var favIds = new Set(tasteEngine.getFavoriteIds());
      if (favIds.size > 0) {
        rescued = CatalogModule.readLegacyCachedArtworks(storageRef, cdnBaseUrl).filter(function (art) {
          return favIds.has(art.id) && !tasteEngine.isHidden(art.id);
        });
      }
    }
    if (typeof CatalogModule.clearLegacyCache === 'function') {
      CatalogModule.clearLegacyCache(storageRef);
    }
    return rescued;
  }

  // Boot: pool = starter catalog + favorites snapshot. Backfills favorites found in the starter
  // or in the legacy cache (legacyFavorites) that the snapshot is missing.
  function initFavoritesPool(legacyFavorites) {
    if (!FeedModule || !state.catalog) return;
    var favIds = new Set(tasteEngine.getFavoriteIds());
    var stored = FeedModule.readFavoritesSnapshot(storageRef);
    var snapshot = stored.filter(function (art) {
      return favIds.has(art.id) && !tasteEngine.isHidden(art.id);
    });
    var snapshotIds = new Set(snapshot.map(function (art) { return art.id; }));
    var backfill = state.catalog.artworks.filter(function (art) {
      return favIds.has(art.id) && !snapshotIds.has(art.id);
    });
    var backfillIds = new Set(backfill.map(function (art) { return art.id; }));
    (Array.isArray(legacyFavorites) ? legacyFavorites : []).forEach(function (art) {
      if (
        favIds.has(art.id) &&
        !tasteEngine.isHidden(art.id) &&
        !snapshotIds.has(art.id) &&
        !backfillIds.has(art.id)
      ) {
        backfillIds.add(art.id);
        backfill.push(art);
      }
    });
    snapshot = backfill.concat(snapshot);
    if (snapshot.length > FeedModule.SNAPSHOT_CAP) {
      snapshot = snapshot.slice(snapshot.length - FeedModule.SNAPSHOT_CAP);
    }
    state.favoritesSnapshot = snapshot;
    if (backfill.length > 0 || snapshot.length !== stored.length) {
      FeedModule.writeFavoritesSnapshot(storageRef, snapshot);
    }
    state.catalog.artworks = FeedModule.mergeIntoPool(state.catalog.artworks, snapshot, {
      isProtected: isProtectedArtworkId,
      isHidden: tasteEngine.isHidden,
      hasSeen: tasteEngine.hasSeen,
      maxSize: FeedModule.MAX_POOL_SIZE,
    });
  }

  function startFeedController(baseUrl) {
    if (!FeedModule) return;
    var fetchImpl = typeof window.fetch === 'function'
      ? function (url, opts) { return window.fetch(url, opts); }
      : null;
    state.feedController = FeedModule.createFeedController({
      fetchImpl: fetchImpl,
      base: baseUrl,
      getFeedId: function () { return state.settings.activeFeedId; },
      getAspectFilter: function () { return state.settings.aspectFilter; },
      getMediaFilter: function () { return state.settings.mediaFilter; },
      getPool: function () { return state.catalog ? state.catalog.artworks : []; },
      setPool: function (pool) {
        if (state.catalog) {
          state.catalog.artworks = pool;
        }
      },
      engine: tasteEngine,
      isProtected: isProtectedArtworkId,
      matchesFeed: matchesFeed,
      now: function () { return Date.now(); },
      setTimer: function (fn, ms) { return setTimeout(fn, ms); },
      onPoolChanged: handlePoolChanged,
    });
    // Background manifest (3s) + first page (5s); failures leave the starter pool playing.
    state.feedController.start().then(function (manifest) {
      if (manifest) {
        state.manifest = manifest;
      }
    });
  }

  // The starter catalog stays the offline fallback even after its works were evicted from the
  // rolling pool (or dropped while hidden): re-add starter works matching the active feed.
  function restoreStarterForActiveFeed() {
    if (!FeedModule || !state.catalog || state.starterArtworks.length === 0) return false;
    var feedId = state.settings.activeFeedId;
    var inPool = new Set(state.catalog.artworks.map(function (art) { return art.id; }));
    var matching = state.starterArtworks.filter(function (art) {
      return !inPool.has(art.id) && !tasteEngine.isHidden(art.id) && matchesFeed(art, feedId);
    });
    if (matching.length === 0) return false;
    state.catalog.artworks = FeedModule.mergeIntoPool(state.catalog.artworks, matching, {
      isProtected: isProtectedArtworkId,
      isHidden: tasteEngine.isHidden,
      hasSeen: tasteEngine.hasSeen,
      maxSize: FeedModule.MAX_POOL_SIZE,
    });
    return true;
  }

  function nextFromPool(current) {
    var options = { feedId: state.settings.activeFeedId, current: current || null };
    var next = tasteEngine.nextArtwork(getFilteredPool(state.catalog.artworks), options);
    if (!next && restoreStarterForActiveFeed()) {
      next = tasteEngine.nextArtwork(getFilteredPool(state.catalog.artworks), options);
    }
    return next;
  }

  function findPinnedArtworkInPool(pinnedId) {
    if (!pinnedId || !state.catalog || !Array.isArray(state.catalog.artworks)) return null;
    for (var i = 0; i < state.catalog.artworks.length; i += 1) {
      var art = state.catalog.artworks[i];
      if (
        art &&
        art.id === pinnedId &&
        !tasteEngine.isHidden(art.id) &&
        matchesAspectFilter(art) &&
        (state.settings.activeFeedId === 'new_to_you' ||
          matchesFeed(art, state.settings.activeFeedId))
      ) {
        return art;
      }
    }
    return null;
  }

  function selectInitialForActiveFeed() {
    if (!state.catalog) return;
    state.allImagesFailed = false;
    var next = null;
    if (state.settings.pinnedArtworkId) {
      next = findPinnedArtworkInPool(state.settings.pinnedArtworkId);
      if (!next && restoreStarterForActiveFeed()) {
        next = findPinnedArtworkInPool(state.settings.pinnedArtworkId);
      }
      if (!next) {
        // Stale pin (artwork absent from available catalog/feed): clear gracefully.
        updateSettings({ pinnedArtworkId: null });
      }
    }
    if (!next) {
      next = nextFromPool(null);
    }
    applySelectedArtwork(next, { pushCurrentToHistory: false });
  }

  function goNext(manual) {
    if (!state.catalog) return;
    if (!manual && isCurrentArtworkPinned()) return;
    var current = state.currentArtwork;

    if (manual) {
      if (state.settings.pinnedArtworkId) {
        updateSettings({ pinnedArtworkId: null });
      }
      state.failedArtworkIdsInStreak.clear();
      state.consecutiveImageErrors = 0;
      state.allImagesFailed = false;
      if (state.settings.pinnedArtworkId !== null) {
        updateSettings({ pinnedArtworkId: null });
      }
    }

    var next = null;
    while (state.upcomingQueue.length > 0) {
      var candidate = state.upcomingQueue.shift();
      if (isEligibleForQueue(candidate)) {
        next = candidate;
        break;
      }
    }

    if (!next) {
      next = nextFromPool(current);
    }

    if (
      manual &&
      current &&
      next &&
      next.id !== current.id &&
      state.withinFastSkipWindow &&
      !state.dwellRecordedForCurrent
    ) {
      tasteEngine.recordSkip(current);
    }

    if (current && next && next.id === current.id) {
      armTimersForCurrent();
      fillUpcomingQueue();
      return;
    }
    applySelectedArtwork(next, { pushCurrentToHistory: true });
  }

  function goPrevious() {
    if (state.settings.pinnedArtworkId) {
      updateSettings({ pinnedArtworkId: null });
    }
    state.failedArtworkIdsInStreak.clear();
    state.consecutiveImageErrors = 0;
    if (state.settings.pinnedArtworkId !== null) {
      updateSettings({ pinnedArtworkId: null });
    }
    while (state.history.length > 0) {
      var candidate = state.history.pop();
      if (
        !tasteEngine.isHidden(candidate.id) &&
        // The unseen-only rule applies to new picks, not session history.
        (state.settings.activeFeedId === 'new_to_you' ||
          matchesFeed(candidate, state.settings.activeFeedId))
      ) {
        displayArtwork(candidate, { pushCurrentToHistory: false });
        return;
      }
    }
  }

  function updatePlacardLikeChip(isNowFav) {
    var btn = placardOverlayEl.querySelector('[data-focus-id="placard-like"]');
    if (!btn) {
      renderPlacard('placard-like');
      return;
    }
    if (isNowFav) {
      btn.classList.add('is-selected');
    } else {
      btn.classList.remove('is-selected');
    }
    clearEl(btn);
    appendSvgIcon(btn, isNowFav ? 'heartFilled' : 'heart', 'chip-icon');
    var labelSpan = document.createElement('span');
    labelSpan.textContent = isNowFav ? t('placard_liked') : t('placard_like');
    btn.appendChild(labelSpan);
    btn.focus();
  }

  function toggleFavorite() {
    var current = state.currentArtwork;
    if (!current) return;
    var isNowFav = tasteEngine.toggleFavorite(current);
    syncFavoritesSnapshot(current);
    showToast(
      isNowFav ? t('toast_favorited') : t('toast_unfavorited'),
      isNowFav ? 'heartFilled' : 'heart'
    );
    if (state.showPlacard) {
      updatePlacardLikeChip(isNowFav);
    }
    renderHoverControls();
    if (!isNowFav && state.settings.activeFeedId === 'favorites') {
      goNext(false);
    } else if (state.settings.activeFeedId === 'favorites') {
      fillUpcomingQueue();
    }
  }

  function togglePinCurrentArtwork() {
    var current = state.currentArtwork;
    if (!current) return;
    var currentlyPinned = isCurrentArtworkPinned();
    if (currentlyPinned) {
      updateSettings({ pinnedArtworkId: null });
      showToast(t('toast_unpinned'), 'play');
    } else {
      updateSettings({ pinnedArtworkId: current.id });
      showToast(t('toast_pinned'), 'pinHold');
    }
    renderHoverControls();
    if (state.showPlacard) {
      renderPlacard('placard-pin');
    }
    if (state.showShelf) {
      renderShelf('settings-pin');
    }
  }

  function hideCurrentArtwork() {
    var current = state.currentArtwork;
    if (!current) return;
    if (state.settings.pinnedArtworkId === current.id) {
      updateSettings({ pinnedArtworkId: null });
    }
    tasteEngine.recordHide(current);
    syncFavoritesSnapshot(current);
    state.history = state.history.filter(function (item) {
      return item.id !== current.id;
    });
    clearUpcomingQueue();
    state.failedArtworkIdsInStreak.clear();
    state.consecutiveImageErrors = 0;
    closePlacard();
    showToast(t('toast_hidden'), 'eyeOff');

    if (!state.catalog) return;
    var next = nextFromPool(current);
    applySelectedArtwork(next, { pushCurrentToHistory: false });
  }

  function defaultShelfFocusId() {
    var feedId = state.settings.activeFeedId;
    if (typeof feedId === 'string' && feedId.indexOf('cats:') === 0) {
      var selected = TasteEngineModule.parseSelectedCategories(feedId);
      for (var i = 0; i < CATEGORY_SLUGS.length; i += 1) {
        if (selected.indexOf(CATEGORY_SLUGS[i]) !== -1) {
          return 'feed-cat:' + CATEGORY_SLUGS[i];
        }
      }
      return 'feed-for_you';
    }
    return 'feed-' + feedId;
  }

  function togglePinCurrentArtwork() {
    var current = state.currentArtwork;
    if (!current) return;
    var isNowPinned = state.settings.pinnedArtworkId !== current.id;
    updateSettings({ pinnedArtworkId: isNowPinned ? current.id : null });
    showToast(
      isNowPinned ? t('toast_pinned') : t('toast_unpinned'),
      isNowPinned ? 'lock' : 'unlock'
    );
    if (state.showPlacard) {
      renderPlacard('placard-pin');
    }
    renderHoverControls();
  }

  function exploreCurrentArtist() {
    var current = state.currentArtwork;
    if (!current || !current.artist || current.artist.toLowerCase() === 'unknown') return;
    var artistFeed = 'artist:' + current.artist;
    closePlacard();
    showToast(t('toast_artist_feed') + ': ' + current.artist, 'user');
    selectFeed(artistFeed);
  }

  function selectArtworkFromFilmstrip(art) {
    if (!art || typeof art.id !== 'string') return;
    if (state.settings.pinnedArtworkId !== null && state.settings.pinnedArtworkId !== art.id) {
      updateSettings({ pinnedArtworkId: null });
    }
    closeShelf();
    if (!state.currentArtwork || state.currentArtwork.id !== art.id) {
      displayArtwork(art, { pushCurrentToHistory: true });
    }
  }

  function selectFeed(feedId, preserveFocusId) {
    clearUpcomingQueue();
    state.failedArtworkIdsInStreak.clear();
    state.consecutiveImageErrors = 0;
    state.allImagesFailed = false;
    state.history = [];
    var patch = {};
    var changed = false;
    if (state.settings.activeFeedId !== feedId) {
      patch.activeFeedId = feedId;
      changed = true;
    }
    if (state.settings.pinnedArtworkId) {
      patch.pinnedArtworkId = null;
      changed = true;
    }
    if (changed) {
      updateSettings(patch);
    }
    selectInitialForActiveFeed();
    maybeTopUpPool();
    if (state.showShelf) {
      renderShelf(preserveFocusId || defaultShelfFocusId());
    } else {
      restoreCanvasFocus();
    }
  }

  function handleResetTasteProfile() {
    tasteEngine.resetTasteProfile();
    syncFavoritesSnapshot(null);
    clearUpcomingQueue();
    state.history = [];
    state.failedArtworkIdsInStreak.clear();
    state.consecutiveImageErrors = 0;
    state.allImagesFailed = false;
    showToast(t('toast_taste_reset'), 'refresh');
    selectInitialForActiveFeed();
    if (state.showShelf) {
      renderShelf('settings-reset');
    } else {
      restoreCanvasFocus();
    }
  }

  function updateSettings(patch) {
    var prev = state.settings;
    var next = {
      rotationSeconds: hasOwn(patch, 'rotationSeconds') ? patch.rotationSeconds : prev.rotationSeconds,
      matStyle: hasOwn(patch, 'matStyle') ? patch.matStyle : prev.matStyle,
      aspectFilter: hasOwn(patch, 'aspectFilter') ? patch.aspectFilter : prev.aspectFilter,
      mediaFilter: hasOwn(patch, 'mediaFilter') ? patch.mediaFilter : prev.mediaFilter,
      nightDim: hasOwn(patch, 'nightDim') ? patch.nightDim : prev.nightDim,
      pinnedArtworkId: hasOwn(patch, 'pinnedArtworkId') ? patch.pinnedArtworkId : prev.pinnedArtworkId,
      locationPillMode: hasOwn(patch, 'locationPillMode') ? patch.locationPillMode : prev.locationPillMode,
      localeOverride: hasOwn(patch, 'localeOverride') ? patch.localeOverride : prev.localeOverride,
      activeFeedId: hasOwn(patch, 'activeFeedId') ? patch.activeFeedId : prev.activeFeedId,
      diptychMode: hasOwn(patch, 'diptychMode') ? patch.diptychMode : prev.diptychMode,
      nightDim: hasOwn(patch, 'nightDim') ? patch.nightDim : prev.nightDim,
      clockMode: hasOwn(patch, 'clockMode') ? patch.clockMode : prev.clockMode,
      ambientAudio: hasOwn(patch, 'ambientAudio') ? patch.ambientAudio : prev.ambientAudio,
      pinnedArtworkId: hasOwn(patch, 'pinnedArtworkId') ? patch.pinnedArtworkId : prev.pinnedArtworkId,
    };
    state.settings = next;
    saveSettings(next);

    if (prev.rotationSeconds !== next.rotationSeconds || prev.pinnedArtworkId !== next.pinnedArtworkId) {
      armTimersForCurrent();
    }
    if (prev.matStyle !== next.matStyle) {
      var crossedFullBleed = (prev.matStyle === 'fullBleed') !== (next.matStyle === 'fullBleed');
      if (
        crossedFullBleed &&
        state.currentArtwork &&
        DiptychModule &&
        DiptychModule.isPortrait(state.currentArtwork)
      ) {
        displayArtwork(state.currentArtwork, { pushCurrentToHistory: false });
      } else {
        refreshActiveLayerFraming();
      }
    }
    if (prev.diptychMode !== next.diptychMode) {
      clearUpcomingQueue();
      if (state.currentArtwork && DiptychModule && DiptychModule.isPortrait(state.currentArtwork)) {
        displayArtwork(state.currentArtwork, { pushCurrentToHistory: false });
      } else {
        fillUpcomingQueue();
      }
    }
    if (prev.nightDim !== next.nightDim) {
      applyNightDim();
    }
    if (prev.aspectFilter !== next.aspectFilter || prev.mediaFilter !== next.mediaFilter) {
      clearUpcomingQueue();
      if (state.feedController) {
        state.feedController.maybeTopUp({ force: true });
      }
      if (!state.currentArtwork || !matchesActiveFilters(state.currentArtwork)) {
        selectInitialForActiveFeed();
      } else if (
        next.aspectFilter !== 'widescreen' &&
        state.currentArtwork &&
        DiptychModule &&
        DiptychModule.isPortrait(state.currentArtwork)
      ) {
        displayArtwork(state.currentArtwork, { pushCurrentToHistory: false });
      } else {
        fillUpcomingQueue();
      }
      if (state.showShelf) {
        refreshShelfFilmstrip();
      }
    }
    if (prev.nightDim !== next.nightDim) {
      syncNightDimScheduler();
    }
    if (prev.clockMode !== next.clockMode) {
      syncClockScheduler();
    }
    if (prev.ambientAudio !== next.ambientAudio) {
      if (AmbientAudioModule && typeof AmbientAudioModule.setMode === 'function') {
        AmbientAudioModule.setMode(next.ambientAudio);
      }
    }
    if (prev.localeOverride !== next.localeOverride) {
      applyLocaleEffects({ forceShelfRebuild: true });
      ensureLocaleLoaded(getActiveLang());
    } else if (prev.locationPillMode !== next.locationPillMode) {
      renderLocationPill();
    }
  }

  /* Museum Placard */
  function renderPlacard(preserveFocusId) {
    var art = state.currentArtwork;
    if (!state.showPlacard || !art) {
      placardOverlayEl.className = 'overlay-backdrop is-hidden';
      clearEl(placardOverlayEl);
      return;
    }

    var lang = getActiveLang();
    var loc = CatalogModule.resolveLocation(art, lang);
    var instDisplay = tInstitution(art.institution_slug, art.source_institution);
    var licenseLabel =
      art.license === 'CC0 1.0'
        ? t('placard_cc0_badge')
        : art.license === 'Public Domain'
          ? t('placard_pd_badge')
          : art.license;
    var isFav = tasteEngine.isFavorite(art.id);
    var isPinned = isCurrentArtworkPinned();
    var partner = state.currentPartner;

    clearEl(placardOverlayEl);
    var card = document.createElement('div');
    card.className = 'placard-card';
    card.addEventListener('click', function (e) {
      e.stopPropagation();
    });

    var layout = document.createElement('div');
    layout.className = 'placard-layout';

    var metaCol = document.createElement('div');
    metaCol.className = 'placard-meta-col';

    var headerRow = document.createElement('div');
    headerRow.className = 'placard-header-row';
    var kicker = document.createElement('span');
    kicker.className = 'placard-kicker';
    kicker.textContent = partner
      ? t('placard_title') + ' · ' + t('placard_diptych_left')
      : t('placard_title');
    headerRow.appendChild(kicker);

    var badge = document.createElement('span');
    badge.className = 'license-badge';
    appendSvgIcon(badge, 'globe');
    var badgeText = document.createElement('span');
    badgeText.textContent = licenseLabel;
    badge.appendChild(badgeText);
    headerRow.appendChild(badge);
    metaCol.appendChild(headerRow);

    var h2 = document.createElement('h2');
    h2.className = 'placard-title';
    h2.textContent = art.title;
    metaCol.appendChild(h2);

    var rows = [
      [t('placard_artist'), art.artist],
      [t('placard_year'), art.year],
      [t('placard_medium'), art.medium],
    ];
    if (loc !== null) {
      rows.push([t('placard_location'), loc]);
    }
    rows.push([t('placard_institution'), instDisplay]);

    rows.forEach(function (pair) {
      var rowEl = document.createElement('div');
      rowEl.className = 'meta-row';
      var lbl = document.createElement('div');
      lbl.className = 'meta-label';
      lbl.textContent = pair[0];
      var val = document.createElement('div');
      val.className = 'meta-value';
      val.textContent = pair[1];
      rowEl.appendChild(lbl);
      rowEl.appendChild(val);
      metaCol.appendChild(rowEl);
    });

    var attrP = document.createElement('p');
    attrP.className = 'placard-attribution';
    attrP.textContent = art.attribution_text;
    metaCol.appendChild(attrP);

    if (partner) {
      var companionBox = document.createElement('div');
      companionBox.className = 'placard-diptych-companion';

      var compHeader = document.createElement('div');
      compHeader.className = 'placard-header-row';
      var compKicker = document.createElement('span');
      compKicker.className = 'placard-kicker';
      compKicker.textContent = t('placard_diptych_right');
      compHeader.appendChild(compKicker);
      companionBox.appendChild(compHeader);

      var compTitle = document.createElement('h3');
      compTitle.className = 'placard-diptych-companion-title';
      compTitle.textContent = partner.title;
      companionBox.appendChild(compTitle);

      var compRows = [
        [t('placard_artist'), partner.artist],
        [t('placard_year'), partner.year],
        [t('placard_institution'), tInstitution(partner.institution_slug, partner.source_institution)],
      ];
      compRows.forEach(function (pair) {
        if (!pair[1]) return;
        var rowEl = document.createElement('div');
        rowEl.className = 'meta-row';
        var lbl = document.createElement('div');
        lbl.className = 'meta-label';
        lbl.textContent = pair[0];
        var val = document.createElement('div');
        val.className = 'meta-value';
        val.textContent = pair[1];
        rowEl.appendChild(lbl);
        rowEl.appendChild(val);
        companionBox.appendChild(rowEl);
      });

      metaCol.appendChild(companionBox);
    }

    var actions = document.createElement('div');
    actions.className = 'chip-wrap';
    var isPinned = state.settings.pinnedArtworkId === art.id;
    actions.appendChild(
      makeChip({
        label: isFav ? t('placard_liked') : t('placard_like'),
        icon: isFav ? 'heartFilled' : 'heart',
        selected: isFav,
        focusId: 'placard-like',
        onClick: toggleFavorite,
      })
    );
    actions.appendChild(
      makeChip({
        label: isPinned ? t('pin_active') : t('settings_pin_artwork'),
        icon: isPinned ? 'play' : 'pinHold',
        selected: isPinned,
        focusId: 'placard-pin',
        onClick: togglePinCurrentArtwork,
      })
    );
    if (art.artist && art.artist.toLowerCase() !== 'unknown') {
      actions.appendChild(
        makeChip({
          label: t('placard_more_by_artist'),
          icon: 'user',
          selected: state.settings.activeFeedId === 'artist:' + art.artist,
          focusId: 'placard-artist',
          onClick: exploreCurrentArtist,
        })
      );
    }
    actions.appendChild(
      makeChip({
        label: t('placard_less_like_this'),
        icon: 'eyeOff',
        destructive: true,
        focusId: 'placard-hide',
        onClick: hideCurrentArtwork,
      })
    );
    actions.appendChild(
      makeChip({
        label: t('placard_close'),
        icon: 'close',
        focusId: 'placard-close',
        onClick: closePlacard,
      })
    );
    metaCol.appendChild(actions);

    var qrCol = document.createElement('div');
    qrCol.className = 'placard-qr-col';
    var qrBox = document.createElement('div');
    qrBox.className = 'qr-card';
    try {
      qrBox.innerHTML = getCachedQrSvg(art.source_url);
    } catch (err) {
      qrBox.textContent = art.source_url;
    }
    qrCol.appendChild(qrBox);

    var qrHint = document.createElement('p');
    qrHint.className = 'qr-hint';
    qrHint.textContent = t('placard_qr_hint');
    qrCol.appendChild(qrHint);

    if (art.source_url && art.source_url.indexOf('https://') === 0) {
      var sourceHost = '';
      try {
        sourceHost = new URL(art.source_url).hostname.replace(/^www\./, '');
      } catch (err) {
        sourceHost = '';
      }
      var sourceLink = document.createElement('a');
      sourceLink.className = 'placard-source-link';
      sourceLink.href = art.source_url;
      sourceLink.target = '_blank';
      sourceLink.rel = 'noopener noreferrer';
      sourceLink.textContent = t('placard_open_source') + ' \u2197';
      qrCol.appendChild(sourceLink);
      if (sourceHost) {
        var hostP = document.createElement('p');
        hostP.className = 'placard-source-host';
        hostP.textContent = sourceHost;
        qrCol.appendChild(hostP);
      }
    }

    layout.appendChild(metaCol);
    layout.appendChild(qrCol);
    card.appendChild(layout);
    placardOverlayEl.appendChild(card);
    placardOverlayEl.className = 'overlay-backdrop';

    focusById(placardOverlayEl, preserveFocusId || 'placard-close');
  }

  function openPlacard() {
    if (!state.currentArtwork || hasOpenOverlay()) return;
    state.showPlacard = true;
    state.showHoverControls = false;
    cancelGalleryTimers();
    renderHoverControls();
    renderPlacard('placard-close');
  }

  function closePlacard() {
    if (!state.showPlacard) return;
    state.showPlacard = false;
    renderPlacard();
    armTimersForCurrent();
    restoreCanvasFocus();
  }

  /* Bottom Shelf */
  var shelfChipsById = {};
  var shelfCatHeaderRow = null;
  var shelfFilmstripEl = null;
  var shelfPreviewActiveEl = null;
  var lastFilmstripFeedId = null;

  function activeFeedDisplayName() {
    var feedId = state.settings.activeFeedId;
    if (feedId === 'for_you') return t('feed_for_you');
    if (feedId === 'favorites') return t('feed_favorites');
    if (feedId === 'new_to_you') return t('feed_new_to_you');
    if (typeof feedId === 'string' && feedId.indexOf('exh:') === 0) {
      var exh = ExhibitionsModule ? ExhibitionsModule.getExhibition(feedId.substring(4)) : null;
      return exh ? t(exh.title_key) : feedId.substring(4);
    }
    if (typeof feedId === 'string' && feedId.indexOf('mood:') === 0) {
      return t('mood_' + feedId.substring(5));
    }
    if (typeof feedId === 'string' && feedId.indexOf('artist:') === 0) {
      return feedId.substring(7);
    }
    if (typeof feedId === 'string' && feedId.indexOf('inst:') === 0) {
      return tInstitution(feedId.substring(5));
    }
    if (typeof feedId === 'string' && (feedId.indexOf('cat:') === 0 || feedId.indexOf('cats:') === 0)) {
      var cats = TasteEngineModule.parseSelectedCategories(feedId);
      return cats.map(tCategory).join(' + ');
    }
    return '';
  }

  function buildFilmstripCandidates(maxCount) {
    var limit = typeof maxCount === 'number' && maxCount > 0 ? maxCount : 16;
    var out = [];
    var seen = new Set();
    var feedId = state.settings.activeFeedId;

    function pushIfValid(art) {
      if (!art || typeof art.id !== 'string' || seen.has(art.id)) return;
      if (tasteEngine.isHidden(art.id)) return;
      if (!matchesFeed(art, feedId) && (!state.currentArtwork || state.currentArtwork.id !== art.id)) return;
      seen.add(art.id);
      out.push(art);
    }

    if (state.currentArtwork) {
      pushIfValid(state.currentArtwork);
    }
    var i;
    for (i = 0; i < state.upcomingQueue.length && out.length < limit; i += 1) {
      pushIfValid(state.upcomingQueue[i]);
    }
    if (state.catalog && Array.isArray(state.catalog.artworks)) {
      for (i = 0; i < state.catalog.artworks.length && out.length < limit; i += 1) {
        pushIfValid(state.catalog.artworks[i]);
      }
    }
    return out;
  }

  function refreshShelfFilmstrip() {
    if (!shelfFilmstripEl) return;
    if (shelfPreviewActiveEl) {
      shelfPreviewActiveEl.textContent = activeFeedDisplayName();
    }
    var feedChanged = lastFilmstripFeedId !== state.settings.activeFeedId;
    lastFilmstripFeedId = state.settings.activeFeedId;
    clearEl(shelfFilmstripEl);
    var items = buildFilmstripCandidates(16);
    var currentId = state.currentArtwork ? state.currentArtwork.id : null;
    items.forEach(function (art, idx) {
      var card = document.createElement('button');
      card.type = 'button';
      card.className = 'filmstrip-card' + (art.id === currentId ? ' is-current' : '');
      card.setAttribute('data-focusable', 'true');
      card.setAttribute('data-focus-id', 'filmstrip-' + idx);
      card.setAttribute('aria-label', art.title + ' — ' + art.artist);

      var thumbWrap = document.createElement('div');
      thumbWrap.className = 'filmstrip-thumb-wrap';
      var img = document.createElement('img');
      img.className = 'filmstrip-thumb';
      img.alt = '';
      img.decoding = 'async';
      img.src = art.thumb_url || art.image_url;
      thumbWrap.appendChild(img);
      card.appendChild(thumbWrap);

      var meta = document.createElement('div');
      meta.className = 'filmstrip-meta';
      var titleEl = document.createElement('div');
      titleEl.className = 'filmstrip-title';
      titleEl.textContent = art.title;
      var artistEl = document.createElement('div');
      artistEl.className = 'filmstrip-artist';
      artistEl.textContent = art.artist;
      meta.appendChild(titleEl);
      meta.appendChild(artistEl);
      card.appendChild(meta);

      card.addEventListener('click', function (e) {
        e.stopPropagation();
        selectArtworkFromFilmstrip(art);
      });
      shelfFilmstripEl.appendChild(card);
    });
    if (feedChanged) {
      shelfFilmstripEl.scrollLeft = 0;
    }
  }

  function setChipSelected(btn, isSelected) {
    if (!btn) return;
    if (isSelected) {
      btn.classList.add('is-selected');
    } else {
      btn.classList.remove('is-selected');
    }
  }

  function syncShelfInPlace(preserveFocusId) {
    var feedId = state.settings.activeFeedId;
    var selectedCategories = TasteEngineModule.parseSelectedCategories(feedId);
    var selectedCatSet = new Set(selectedCategories);

    ['for_you', 'favorites', 'new_to_you'].forEach(function (id) {
      setChipSelected(shelfChipsById['feed-' + id], feedId === id);
    });

    ExhibitionsList.forEach(function (exh) {
      var exhFeedId = 'exh:' + exh.slug;
      setChipSelected(shelfChipsById['feed-' + exhFeedId], feedId === exhFeedId);
    });

    MOOD_SLUGS.forEach(function (moodSlug) {
      var moodFeedId = 'mood:' + moodSlug;
      setChipSelected(shelfChipsById['feed-' + moodFeedId], feedId === moodFeedId);
    });

    PALETTE_SLUGS.forEach(function (slug) {
      var palFeedId = 'pal:' + slug;
      setChipSelected(shelfChipsById['feed-' + palFeedId], feedId === palFeedId);
    });

    refreshShelfFilmstrip();

    CATEGORY_SLUGS.forEach(function (slug) {
      var fid = 'feed-cat:' + slug;
      var btn = shelfChipsById[fid];
      if (!btn) return;
      var isSel = selectedCatSet.has(slug);
      var wasSel = btn.classList.contains('is-selected');
      if (isSel !== wasSel) {
        setChipSelected(btn, isSel);
        clearEl(btn);
        if (isSel) {
          appendSvgIcon(btn, 'check', 'chip-icon');
        }
        var labelSpan = document.createElement('span');
        labelSpan.textContent = tCategory(slug);
        btn.appendChild(labelSpan);
      }
    });

    if (shelfCatHeaderRow) {
      var existingClear = shelfChipsById['categories-clear'] || null;
      if (selectedCategories.length > 0 && !existingClear) {
        var clearBtn = makeChip({
          label: t('categories_clear'),
          icon: 'close',
          focusId: 'categories-clear',
          onClick: function () {
            selectFeed('for_you', 'feed-for_you');
          },
        });
        shelfCatHeaderRow.appendChild(clearBtn);
        shelfChipsById['categories-clear'] = clearBtn;
      } else if (selectedCategories.length === 0 && existingClear) {
        shelfCatHeaderRow.removeChild(existingClear);
        delete shelfChipsById['categories-clear'];
      }
    }

    INSTITUTION_SLUGS.forEach(function (slug) {
      var instFeedId = 'inst:' + slug;
      setChipSelected(shelfChipsById['feed-' + instFeedId], feedId === instFeedId);
    });

    VALID_ROTATION_CHOICES.forEach(function (sec) {
      setChipSelected(shelfChipsById['rot-' + sec], state.settings.rotationSeconds === sec);
    });

    VALID_MAT_STYLES.forEach(function (style) {
      setChipSelected(shelfChipsById['mat-' + style], state.settings.matStyle === style);
    });

    VALID_DIPTYCH_MODES.forEach(function (mode) {
      setChipSelected(shelfChipsById['diptych-' + mode], state.settings.diptychMode === mode);
    });

    VALID_NIGHT_DIMS.forEach(function (mode) {
      setChipSelected(shelfChipsById['dim-' + mode], state.settings.nightDim === mode);
    });

    VALID_CLOCK_MODES.forEach(function (mode) {
      setChipSelected(shelfChipsById['clock-' + mode], state.settings.clockMode === mode);
    });

    VALID_AMBIENT_AUDIO.forEach(function (mode) {
      setChipSelected(shelfChipsById['audio-' + mode], state.settings.ambientAudio === mode);
    });

    var pinBtn = shelfChipsById['settings-pin'];
    if (pinBtn) {
      var pinnedNow = isCurrentArtworkPinned();
      setChipSelected(pinBtn, pinnedNow);
      clearEl(pinBtn);
      appendSvgIcon(pinBtn, pinnedNow ? 'play' : 'pinHold', 'chip-icon');
      var pinLabelSpan = document.createElement('span');
      pinLabelSpan.textContent = pinnedNow ? t('pin_active') : t('pin_off');
      pinBtn.appendChild(pinLabelSpan);
    }

    VALID_ASPECT_FILTERS.forEach(function (mode) {
      setChipSelected(shelfChipsById['aspect-' + mode], state.settings.aspectFilter === mode);
    });

    VALID_MEDIA_FILTERS.forEach(function (mode) {
      setChipSelected(shelfChipsById['media-' + mode], state.settings.mediaFilter === mode);
    });

    VALID_NIGHT_DIMS.forEach(function (mode) {
      setChipSelected(shelfChipsById['dim-' + mode], state.settings.nightDim === mode);
    });

    VALID_PILL_MODES.forEach(function (mode) {
      setChipSelected(shelfChipsById['pill-' + mode], state.settings.locationPillMode === mode);
    });

    setChipSelected(shelfChipsById['lang-auto'], state.settings.localeOverride === null);
    QUICK_LANG_CHIPS.forEach(function (code) {
      setChipSelected(shelfChipsById['lang-' + code], state.settings.localeOverride === code);
    });
    var allPickerBtn = shelfChipsById['lang-all-picker'];
    if (allPickerBtn) {
      var isNonQuickOverride =
        state.settings.localeOverride !== null &&
        QUICK_LANG_CHIPS.indexOf(state.settings.localeOverride) === -1;
      setChipSelected(allPickerBtn, isNonQuickOverride);
      var pickerSpans = allPickerBtn.querySelectorAll('span');
      if (pickerSpans && pickerSpans.length > 0) {
        pickerSpans[pickerSpans.length - 1].textContent =
          t('language_all_picker') + ' (' + localeDisplayName(getActiveLang()) + ')';
      }
    }

    focusById(shelfOverlayEl, preserveFocusId || defaultShelfFocusId());
  }

  function renderShelf(preserveFocusId) {
    if (!state.showShelf) {
      shelfOverlayEl.className = 'overlay-backdrop shelf-backdrop is-hidden';
      clearEl(shelfOverlayEl);
      state.shelfRenderedLang = null;
      shelfChipsById = {};
      shelfCatHeaderRow = null;
      shelfFilmstripEl = null;
      shelfPreviewActiveEl = null;
      lastFilmstripFeedId = null;
      return;
    }

    var activeLang = getActiveLang();
    if (
      state.shelfRenderedLang === activeLang &&
      shelfOverlayEl.firstChild &&
      shelfChipsById['feed-for_you']
    ) {
      syncShelfInPlace(preserveFocusId);
      return;
    }

    var activeScrollTop = 0;
    var prevScroll = shelfOverlayEl.querySelector('.shelf-scroll');
    if (prevScroll) {
      activeScrollTop = prevScroll.scrollTop;
    }

    clearEl(shelfOverlayEl);
    shelfChipsById = {};
    shelfCatHeaderRow = null;
    shelfFilmstripEl = null;
    shelfPreviewActiveEl = null;
    lastFilmstripFeedId = null;
    state.shelfRenderedLang = activeLang;

    function makeShelfChip(options) {
      var btn = makeChip(options);
      if (options.focusId) {
        shelfChipsById[options.focusId] = btn;
      }
      return btn;
    }
    var panel = document.createElement('div');
    panel.className = 'shelf-panel';
    panel.addEventListener('click', function (e) {
      e.stopPropagation();
    });

    // Header
    var header = document.createElement('div');
    header.className = 'shelf-header';
    var titleWrap = document.createElement('div');
    var titleEl = document.createElement('h2');
    titleEl.className = 'shelf-app-title';
    titleEl.textContent = t('app_title');
    var taglineEl = document.createElement('p');
    taglineEl.className = 'shelf-app-tagline';
    taglineEl.textContent = t('app_tagline');
    titleWrap.appendChild(titleEl);
    titleWrap.appendChild(taglineEl);
    header.appendChild(titleWrap);
    header.appendChild(
      makeShelfChip({
        label: t('placard_close'),
        icon: 'close',
        focusId: 'shelf-close',
        onClick: closeShelf,
      })
    );
    panel.appendChild(header);

    // Pinned live visual thumbnail strip — stays visible as you scroll feeds/categories/museums.
    var previewDock = document.createElement('div');
    previewDock.className = 'shelf-preview-dock';
    var previewHead = document.createElement('div');
    previewHead.className = 'shelf-preview-head';
    var previewTitle = document.createElement('h3');
    previewTitle.className = 'shelf-section-title';
    previewTitle.textContent = t('shelf_browse_feed');
    var previewActive = document.createElement('span');
    previewActive.className = 'shelf-preview-active';
    shelfPreviewActiveEl = previewActive;
    previewHead.appendChild(previewTitle);
    previewHead.appendChild(previewActive);
    previewDock.appendChild(previewHead);
    var stripEl = document.createElement('div');
    stripEl.className = 'shelf-filmstrip';
    shelfFilmstripEl = stripEl;
    refreshShelfFilmstrip();
    previewDock.appendChild(stripEl);
    panel.appendChild(previewDock);

    var scroll = document.createElement('div');
    scroll.className = 'shelf-scroll';

    function makeSection(titleKey) {
      var sec = document.createElement('section');
      sec.className = 'shelf-section';
      var h = document.createElement('h3');
      h.className = 'shelf-section-title';
      h.textContent = t(titleKey);
      sec.appendChild(h);
      return sec;
    }

    // 1. Smart Feeds
    var feedsSec = makeSection('shelf_feeds');
    var feedsWrap = document.createElement('div');
    feedsWrap.className = 'chip-wrap';
    [
      { id: 'for_you', label: t('feed_for_you'), icon: 'sparkle' },
      { id: 'favorites', label: t('feed_favorites'), icon: 'heart' },
      { id: 'new_to_you', label: t('feed_new_to_you'), icon: 'compass' },
    ].forEach(function (f) {
      feedsWrap.appendChild(
        makeShelfChip({
          label: f.label,
          icon: f.icon,
          selected: state.settings.activeFeedId === f.id,
          focusId: 'feed-' + f.id,
          onClick: function () {
            selectFeed(f.id);
          },
        })
      );
    });
    feedsSec.appendChild(feedsWrap);
    scroll.appendChild(feedsSec);

    // 1a. Artwork Type filter (All / Paintings & Art / Photos & Pictures)
    var mediaSec = makeSection('settings_media_filter');
    var mediaWrap = document.createElement('div');
    mediaWrap.className = 'chip-wrap';
    VALID_MEDIA_FILTERS.forEach(function (mode) {
      var fid = 'media-' + mode;
      mediaWrap.appendChild(
        makeShelfChip({
          label: mediaFilterLabel(mode),
          icon: mode === 'painting' ? 'palette' : mode === 'photo' ? 'gallery' : null,
          selected: state.settings.mediaFilter === mode,
          focusId: fid,
          onClick: function () {
            updateSettings({ mediaFilter: mode });
            renderShelf(fid);
          },
        })
      );
    });
    mediaSec.appendChild(mediaWrap);
    scroll.appendChild(mediaSec);

    // 1b. Curated Exhibitions (canonical 12 exhibitions, highlighting Weekly Pick)
    if (ExhibitionsList.length > 0) {
      var exhSec = makeSection('shelf_exhibitions');
      var exhWrap = document.createElement('div');
      exhWrap.className = 'chip-wrap';
      var weeklySlug =
        ExhibitionsModule && typeof ExhibitionsModule.getWeeklyExhibitionSlug === 'function'
          ? ExhibitionsModule.getWeeklyExhibitionSlug()
          : null;
      ExhibitionsList.forEach(function (exh) {
        var exhFeedId = 'exh:' + exh.slug;
        exhWrap.appendChild(
          makeShelfChip({
            label: t(exh.title_key || ('exh_' + exh.slug)),
            icon: 'sparkle',
            badge: exh.slug === weeklySlug ? t('exhibition_weekly_badge') : null,
            selected: state.settings.activeFeedId === exhFeedId,
            focusId: 'feed-' + exhFeedId,
            onClick: function () {
              selectFeed(exhFeedId);
            },
          })
        );
      });
      exhSec.appendChild(exhWrap);
      scroll.appendChild(exhSec);
    }

    // 1c. Color Palettes
    var palSec = makeSection('shelf_palettes');
    var palWrap = document.createElement('div');
    palWrap.className = 'chip-wrap';
    PALETTE_SLUGS.forEach(function (slug) {
      var palFeedId = 'pal:' + slug;
      palWrap.appendChild(
        makeShelfChip({
          label: t('palette_' + slug),
          selected: state.settings.activeFeedId === palFeedId,
          focusId: 'feed-' + palFeedId,
          onClick: function () {
            selectFeed(palFeedId);
          },
        })
      );
    });
    palSec.appendChild(palWrap);
    scroll.appendChild(palSec);

    // 1d. Atmosphere & Mood
    var moodSec = makeSection('shelf_moods');
    var moodWrap = document.createElement('div');
    moodWrap.className = 'chip-wrap';
    MOOD_SLUGS.forEach(function (moodSlug) {
      var moodFeedId = 'mood:' + moodSlug;
      moodWrap.appendChild(
        makeShelfChip({
          label: t('mood_' + moodSlug),
          icon: 'palette',
          selected: state.settings.activeFeedId === moodFeedId,
          focusId: 'feed-' + moodFeedId,
          onClick: function () {
            selectFeed(moodFeedId);
          },
        })
      );
    });
    moodSec.appendChild(moodWrap);
    scroll.appendChild(moodSec);

    // 2. 16 Categories (multi-select)
    var selectedCategories = TasteEngineModule.parseSelectedCategories(
      state.settings.activeFeedId
    );
    var catSec = document.createElement('section');
    catSec.className = 'shelf-section';
    var catHeaderRow = document.createElement('div');
    catHeaderRow.className = 'shelf-section-header-row';
    shelfCatHeaderRow = catHeaderRow;
    var catTitle = document.createElement('h3');
    catTitle.className = 'shelf-section-title';
    catTitle.textContent = t('shelf_categories');
    catHeaderRow.appendChild(catTitle);
    var catHint = document.createElement('span');
    catHint.className = 'shelf-section-hint';
    catHint.textContent = t('categories_mix_hint');
    catHeaderRow.appendChild(catHint);
    if (selectedCategories.length > 0) {
      catHeaderRow.appendChild(
        makeShelfChip({
          label: t('categories_clear'),
          icon: 'close',
          focusId: 'categories-clear',
          onClick: function () {
            selectFeed('for_you', 'feed-for_you');
          },
        })
      );
    }
    catSec.appendChild(catHeaderRow);

    var catWrap = document.createElement('div');
    catWrap.className = 'chip-wrap';
    CATEGORY_SLUGS.forEach(function (slug) {
      var isSelected = selectedCategories.indexOf(slug) !== -1;
      var focusId = 'feed-cat:' + slug;
      catWrap.appendChild(
        makeShelfChip({
          label: tCategory(slug),
          icon: isSelected ? 'check' : null,
          selected: isSelected,
          focusId: focusId,
          onClick: function () {
            selectFeed(
              TasteEngineModule.toggleCategoryFeedId(
                state.settings.activeFeedId,
                slug
              ),
              focusId
            );
          },
        })
      );
    });
    catSec.appendChild(catWrap);
    scroll.appendChild(catSec);

    // 3. 7 Institutions
    var instSec = makeSection('shelf_institutions');
    var instWrap = document.createElement('div');
    instWrap.className = 'chip-wrap';
    INSTITUTION_SLUGS.forEach(function (slug) {
      var feedId = 'inst:' + slug;
      instWrap.appendChild(
        makeShelfChip({
          label: tInstitution(slug),
          icon: 'museum',
          selected: state.settings.activeFeedId === feedId,
          focusId: 'feed-' + feedId,
          onClick: function () {
            selectFeed(feedId);
          },
        })
      );
    });
    instSec.appendChild(instWrap);
    scroll.appendChild(instSec);

    // 4. Frame Settings
    var settingsSec = makeSection('shelf_settings');

    function addSettingGroup(labelKey, buildWrap) {
      var grp = document.createElement('div');
      grp.className = 'setting-group';
      var lbl = document.createElement('div');
      lbl.className = 'setting-group-label';
      lbl.textContent = t(labelKey);
      grp.appendChild(lbl);
      var wrap = document.createElement('div');
      wrap.className = 'chip-wrap';
      buildWrap(wrap);
      grp.appendChild(wrap);
      settingsSec.appendChild(grp);
    }

    addSettingGroup('settings_rotation', function (wrap) {
      VALID_ROTATION_CHOICES.forEach(function (sec) {
        var fid = 'rot-' + sec;
        wrap.appendChild(
          makeShelfChip({
            label: intervalLabel(sec),
            selected: state.settings.rotationSeconds === sec,
            focusId: fid,
            onClick: function () {
              updateSettings({ rotationSeconds: sec });
              renderShelf(fid);
            },
          })
        );
      });
    });

    addSettingGroup('settings_mat_style', function (wrap) {
      VALID_MAT_STYLES.forEach(function (style) {
        var fid = 'mat-' + style;
        wrap.appendChild(
          makeShelfChip({
            label: matStyleLabel(style),
            selected: state.settings.matStyle === style,
            focusId: fid,
            onClick: function () {
              updateSettings({ matStyle: style });
              renderShelf(fid);
            },
          })
        );
      });
    });

    addSettingGroup('settings_diptych', function (wrap) {
      VALID_DIPTYCH_MODES.forEach(function (mode) {
        var fid = 'diptych-' + mode;
        wrap.appendChild(
          makeShelfChip({
            label: diptychModeLabel(mode),
            selected: state.settings.diptychMode === mode,
            focusId: fid,
            onClick: function () {
              updateSettings({ diptychMode: mode });
              renderShelf(fid);
            },
          })
        );
      });
    });

    addSettingGroup('settings_night_dim', function (wrap) {
      VALID_NIGHT_DIMS.forEach(function (mode) {
        var fid = 'dim-' + mode;
        wrap.appendChild(
          makeShelfChip({
            label: nightDimLabel(mode),
            icon: mode === 'autoDusk' ? 'moon' : null,
            selected: state.settings.nightDim === mode,
            focusId: fid,
            onClick: function () {
              updateSettings({ nightDim: mode });
              renderShelf(fid);
            },
          })
        );
      });
    });

    addSettingGroup('settings_clock', function (wrap) {
      VALID_CLOCK_MODES.forEach(function (mode) {
        var fid = 'clock-' + mode;
        wrap.appendChild(
          makeShelfChip({
            label: clockModeLabel(mode),
            icon: mode === 'minimal' ? 'clock' : null,
            selected: state.settings.clockMode === mode,
            focusId: fid,
            onClick: function () {
              updateSettings({ clockMode: mode });
              renderShelf(fid);
            },
          })
        );
      });
    });

    addSettingGroup('settings_ambient_audio', function (wrap) {
      VALID_AMBIENT_AUDIO.forEach(function (mode) {
        var fid = 'audio-' + mode;
        wrap.appendChild(
          makeShelfChip({
            label: ambientAudioLabel(mode),
            icon: mode !== 'off' ? 'volume' : null,
            selected: state.settings.ambientAudio === mode,
            focusId: fid,
            onClick: function () {
              updateSettings({ ambientAudio: mode });
              renderShelf(fid);
            },
          })
        );
      });
    });

    addSettingGroup('settings_pin_artwork', function (wrap) {
      var pinnedNow = isCurrentArtworkPinned();
      wrap.appendChild(
        makeShelfChip({
          label: pinnedNow ? t('pin_active') : t('pin_off'),
          icon: pinnedNow ? 'play' : 'pinHold',
          selected: pinnedNow,
          focusId: 'settings-pin',
          onClick: function () {
            togglePinCurrentArtwork();
          },
        })
      );
    });

    addSettingGroup('settings_aspect_filter', function (wrap) {
      VALID_ASPECT_FILTERS.forEach(function (mode) {
        var fid = 'aspect-' + mode;
        wrap.appendChild(
          makeShelfChip({
            label: aspectFilterLabel(mode),
            selected: state.settings.aspectFilter === mode,
            focusId: fid,
            onClick: function () {
              updateSettings({ aspectFilter: mode });
              renderShelf(fid);
            },
          })
        );
      });
    });

    addSettingGroup('settings_night_dim', function (wrap) {
      VALID_NIGHT_DIMS.forEach(function (mode) {
        var fid = 'dim-' + mode;
        wrap.appendChild(
          makeShelfChip({
            label: nightDimLabel(mode),
            icon: mode === 'off' ? null : 'moon',
            selected: state.settings.nightDim === mode,
            focusId: fid,
            onClick: function () {
              updateSettings({ nightDim: mode });
              renderShelf(fid);
            },
          })
        );
      });
    });

    addSettingGroup('settings_location_pill', function (wrap) {
      VALID_PILL_MODES.forEach(function (mode) {
        var fid = 'pill-' + mode;
        wrap.appendChild(
          makeShelfChip({
            label: pillModeLabel(mode),
            selected: state.settings.locationPillMode === mode,
            focusId: fid,
            onClick: function () {
              updateSettings({ locationPillMode: mode });
              renderShelf(fid);
            },
          })
        );
      });
    });

    addSettingGroup('settings_language', function (wrap) {
      var langOpts = [{ val: null, label: t('language_auto'), fid: 'lang-auto' }];
      QUICK_LANG_CHIPS.forEach(function (code) {
        langOpts.push({ val: code, label: localeDisplayName(code), fid: 'lang-' + code });
      });
      langOpts.forEach(function (opt) {
        wrap.appendChild(
          makeShelfChip({
            label: opt.label,
            selected: state.settings.localeOverride === opt.val,
            focusId: opt.fid,
            onClick: function () {
              updateSettings({ localeOverride: opt.val });
              renderShelf(opt.fid);
            },
          })
        );
      });
      var isNonQuickOverride =
        state.settings.localeOverride !== null &&
        QUICK_LANG_CHIPS.indexOf(state.settings.localeOverride) === -1;
      wrap.appendChild(
        makeShelfChip({
          label: t('language_all_picker') + ' (' + localeDisplayName(getActiveLang()) + ')',
          icon: 'globe',
          selected: isNonQuickOverride,
          focusId: 'lang-all-picker',
          onClick: function () {
            openLanguagePicker();
          },
        })
      );
    });

    // Reset taste row
    var resetRow = document.createElement('div');
    resetRow.className = 'setting-action-row';
    var resetInfo = document.createElement('div');
    resetInfo.className = 'setting-action-info';
    var resetTitle = document.createElement('div');
    resetTitle.className = 'setting-action-title';
    resetTitle.textContent = t('settings_reset_taste');
    var resetDesc = document.createElement('div');
    resetDesc.className = 'setting-action-desc';
    resetDesc.textContent = t('settings_reset_taste_desc');
    resetInfo.appendChild(resetTitle);
    resetInfo.appendChild(resetDesc);
    resetRow.appendChild(resetInfo);
    resetRow.appendChild(
      makeShelfChip({
        label: t('settings_reset_confirm'),
        icon: 'refresh',
        destructive: true,
        focusId: 'settings-reset',
        onClick: handleResetTasteProfile,
      })
    );
    settingsSec.appendChild(resetRow);

    scroll.appendChild(settingsSec);

    // 4b. Phone Remote (Accountless Pairing)
    if (RemotePairModule) {
      var remoteSec = makeSection('shelf_remote');
      var remoteBox = document.createElement('div');
      remoteBox.className = 'remote-pair-box';
      var remoteInfo = document.createElement('div');
      remoteInfo.className = 'remote-pair-info';
      var remoteSub = document.createElement('p');
      remoteSub.className = 'about-body';
      remoteSub.textContent = t('remote_subtitle');
      remoteInfo.appendChild(remoteSub);

      var pairState = RemotePairModule.getState ? RemotePairModule.getState() : { active: false, code: null };
      var statusEl = document.createElement('div');
      statusEl.className = 'remote-pair-status';
      if (pairState && pairState.active && pairState.code) {
        statusEl.textContent = t('remote_code_label') + ': ' + pairState.code + ' — ' + t('remote_connected');
      } else {
        statusEl.textContent = t('remote_disconnected');
      }
      remoteInfo.appendChild(statusEl);

      var remoteActions = document.createElement('div');
      remoteActions.className = 'chip-wrap';
      remoteActions.appendChild(
        makeShelfChip({
          label: t('remote_new_code'),
          focusId: 'remote-new-code',
          onClick: function () {
            startPhoneRemotePairing();
          },
        })
      );
      if (pairState && pairState.active) {
        remoteActions.appendChild(
          makeShelfChip({
            label: t('remote_disconnect'),
            focusId: 'remote-disconnect',
            onClick: function () {
              stopPhoneRemotePairing();
            },
          })
        );
      }
      remoteInfo.appendChild(remoteActions);
      remoteBox.appendChild(remoteInfo);

      if (pairState && pairState.active && pairState.remoteUrl && QrModule && typeof QrModule.renderQrSvg === 'function') {
        var qrWrap = document.createElement('div');
        qrWrap.className = 'remote-pair-qr';
        qrWrap.innerHTML = QrModule.renderQrSvg(pairState.remoteUrl, { size: 132 });
        var qrHint = document.createElement('div');
        qrHint.className = 'remote-pair-qr-hint';
        qrHint.textContent = t('remote_scan_hint');
        qrWrap.appendChild(qrHint);
        remoteBox.appendChild(qrWrap);
      }
      remoteSec.appendChild(remoteBox);
      scroll.appendChild(remoteSec);
    }

    // 5. About the Commons
    var aboutSec = makeSection('shelf_about');
    var aboutBox = document.createElement('div');
    aboutBox.className = 'about-box';
    var aboutTitleEl = document.createElement('h4');
    aboutTitleEl.className = 'about-title';
    aboutTitleEl.textContent = t('about_title');
    var aboutBodyEl = document.createElement('p');
    aboutBodyEl.className = 'about-body';
    aboutBodyEl.textContent = t('about_body');
    var aboutLicEl = document.createElement('p');
    aboutLicEl.className = 'about-license';
    aboutLicEl.textContent = t('about_license_note');
    var aboutPrivEl = document.createElement('p');
    aboutPrivEl.className = 'about-privacy';
    aboutPrivEl.textContent = t('about_privacy_note');
    aboutBox.appendChild(aboutTitleEl);
    aboutBox.appendChild(aboutBodyEl);
    aboutBox.appendChild(aboutLicEl);
    aboutBox.appendChild(aboutPrivEl);
    aboutSec.appendChild(aboutBox);
    scroll.appendChild(aboutSec);

    panel.appendChild(scroll);
    shelfOverlayEl.appendChild(panel);
    shelfOverlayEl.className = 'overlay-backdrop shelf-backdrop';

    scroll.scrollTop = activeScrollTop;
    focusById(shelfOverlayEl, preserveFocusId || defaultShelfFocusId());
  }

  function handleRemoteCommand(cmd) {
    if (!cmd || typeof cmd.type !== 'string') return;
    var payload = cmd.payload && typeof cmd.payload === 'object' ? cmd.payload : {};
    if (cmd.type === 'next') {
      goNext(true);
      return;
    }
    if (cmd.type === 'prev') {
      goPrevious();
      return;
    }
    if (cmd.type === 'unpin') {
      if (state.settings.pinnedArtworkId !== null) {
        updateSettings({ pinnedArtworkId: null });
        showToast(t('toast_unpinned'));
      }
      return;
    }
    if (cmd.type === 'pin_artwork' && typeof payload.artwork_id === 'string') {
      var targetId = payload.artwork_id.trim();
      if (!targetId) return;
      var localMatch = findArtworkById(targetId);
      if (localMatch) {
        updateSettings({ pinnedArtworkId: localMatch.id });
        applySelectedArtwork(localMatch, { pushCurrentToHistory: true });
        showToast(t('toast_pinned'));
        return;
      }
      if (typeof fetch === 'function') {
        fetch(REMOTE_API_BASE + '/api/artworks?ids=' + encodeURIComponent(targetId))
          .then(function (res) { return res.ok ? res.json() : null; })
          .then(function (data) {
            if (!data || !Array.isArray(data.artworks) || data.artworks.length === 0) return;
            var art = CatalogModule && typeof CatalogModule.validateArtwork === 'function'
              ? CatalogModule.validateArtwork(data.artworks[0], REMOTE_API_BASE)
              : data.artworks[0];
            if (!art) return;
            if (state.catalog && Array.isArray(state.catalog.artworks) && !findArtworkById(art.id)) {
              state.catalog.artworks.push(art);
            }
            updateSettings({ pinnedArtworkId: art.id });
            applySelectedArtwork(art, { pushCurrentToHistory: true });
            showToast(t('toast_pinned'));
          })
          .catch(function () {});
      }
      return;
    }
    if (cmd.type === 'set_feed' && typeof payload.feed_id === 'string') {
      selectFeed(payload.feed_id);
      return;
    }
    if (cmd.type === 'set_exhibition' && typeof payload.slug === 'string') {
      selectFeed('exh:' + payload.slug);
      return;
    }
    if (cmd.type === 'set_palette' && typeof payload.slug === 'string') {
      selectFeed('pal:' + payload.slug);
      return;
    }
    if (cmd.type === 'set_category' && typeof payload.slug === 'string') {
      selectFeed('cat:' + payload.slug);
      return;
    }
    if (cmd.type === 'set_settings') {
      var patch = {};
      if (VALID_MAT_STYLES.indexOf(payload.mat_style) !== -1) patch.matStyle = payload.mat_style;
      if (VALID_DIPTYCH_MODES.indexOf(payload.diptych_mode) !== -1) patch.diptychMode = payload.diptych_mode;
      if (VALID_NIGHT_DIMS.indexOf(payload.night_dim) !== -1) patch.nightDim = payload.night_dim;
      if (VALID_CLOCK_MODES.indexOf(payload.clock_mode) !== -1) patch.clockMode = payload.clock_mode;
      if (VALID_AMBIENT_AUDIO.indexOf(payload.ambient_audio) !== -1) patch.ambientAudio = payload.ambient_audio;
      if (VALID_ASPECT_FILTERS.indexOf(payload.aspect_filter) !== -1) patch.aspectFilter = payload.aspect_filter;
      if (VALID_ROTATION_CHOICES.indexOf(payload.rotation_seconds) !== -1) patch.rotationSeconds = payload.rotation_seconds;
      if (Object.keys(patch).length > 0) {
        updateSettings(patch);
      }
    }
  }

  function startPhoneRemotePairing() {
    if (!RemotePairModule || typeof RemotePairModule.createSession !== 'function') return;
    RemotePairModule.stop();
    RemotePairModule.createSession(REMOTE_API_BASE)
      .then(function () {
        RemotePairModule.startPolling(handleRemoteCommand, function () {
          if (state.showShelf) {
            renderShelf('remote-new-code');
          }
        });
        if (state.showShelf) {
          renderShelf('remote-new-code');
        }
      })
      .catch(function () {
        if (state.showShelf) {
          renderShelf('remote-new-code');
        }
      });
  }

  function stopPhoneRemotePairing() {
    if (!RemotePairModule || typeof RemotePairModule.stop !== 'function') return;
    RemotePairModule.stop();
    if (state.showShelf) {
      renderShelf('remote-new-code');
    }
  }

  function openShelf() {
    if (state.showShelf || state.showExitDialog) return;
    state.showPlacard = false;
    renderPlacard();
    state.showShelf = true;
    state.showHoverControls = false;
    cancelGalleryTimers();
    renderHoverControls();
    renderShelf(defaultShelfFocusId());
  }

  function closeShelf() {
    if (!state.showShelf) return;
    if (state.showLanguagePicker) {
      state.showLanguagePicker = false;
      renderLanguagePicker();
    }
    state.showShelf = false;
    renderShelf();
    armTimersForCurrent();
    restoreCanvasFocus();
  }

  /* 10-Foot 75-Language Picker Overlay */
  function renderLanguagePicker(preserveFocusId) {
    if (!languageOverlayEl) return;
    if (!state.showLanguagePicker) {
      languageOverlayEl.className = 'overlay-backdrop language-backdrop is-hidden';
      clearEl(languageOverlayEl);
      return;
    }

    clearEl(languageOverlayEl);
    var card = document.createElement('div');
    card.className = 'language-card';
    card.addEventListener('click', function (e) {
      e.stopPropagation();
    });

    var header = document.createElement('div');
    header.className = 'language-header';
    var titleWrap = document.createElement('div');
    var titleEl = document.createElement('h2');
    titleEl.className = 'language-title';
    titleEl.textContent = t('settings_language');
    var subEl = document.createElement('p');
    subEl.className = 'language-subtitle';
    subEl.textContent =
      localeDisplayName(getActiveLang()) + ' · ' + VALID_LOCALES.length;
    titleWrap.appendChild(titleEl);
    titleWrap.appendChild(subEl);
    header.appendChild(titleWrap);
    header.appendChild(
      makeChip({
        label: t('placard_close'),
        icon: 'close',
        focusId: 'lang-picker-close',
        onClick: function () {
          closeLanguagePicker('lang-all-picker');
        },
      })
    );
    card.appendChild(header);

    var scroll = document.createElement('div');
    scroll.className = 'language-scroll';

    var autoRow = document.createElement('div');
    autoRow.className = 'language-auto-row';
    autoRow.appendChild(
      makeChip({
        label: t('language_auto') + ' (' + localeDisplayName(state.detectedLang) + ')',
        icon: 'globe',
        selected: state.settings.localeOverride === null,
        focusId: 'lang-pick-auto',
        onClick: function () {
          updateSettings({ localeOverride: null });
          closeLanguagePicker('lang-all-picker');
        },
      })
    );
    scroll.appendChild(autoRow);

    var grid = document.createElement('div');
    grid.className = 'language-grid';
    VALID_LOCALES.forEach(function (code) {
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'chip' + (state.settings.localeOverride === code ? ' is-selected' : '');
      btn.setAttribute('data-focusable', 'true');
      btn.setAttribute('data-focus-id', 'lang-pick-' + code);
      btn.setAttribute('data-locale', code);

      var nameSpan = document.createElement('span');
      nameSpan.setAttribute('lang', toBcp47LangAttr(code));
      nameSpan.textContent = localeDisplayName(code);
      btn.appendChild(nameSpan);

      var codeSpan = document.createElement('span');
      codeSpan.className = 'chip-code';
      codeSpan.textContent = toBcp47LangAttr(code);
      btn.appendChild(codeSpan);

      btn.addEventListener('click', function (e) {
        e.stopPropagation();
        updateSettings({ localeOverride: code });
        closeLanguagePicker('lang-all-picker');
      });
      grid.appendChild(btn);
    });
    scroll.appendChild(grid);
    card.appendChild(scroll);

    languageOverlayEl.appendChild(card);
    languageOverlayEl.className = 'overlay-backdrop language-backdrop';

    var defaultFocus = state.settings.localeOverride
      ? 'lang-pick-' + state.settings.localeOverride
      : 'lang-pick-auto';
    focusById(languageOverlayEl, preserveFocusId || defaultFocus);
  }

  function openLanguagePicker() {
    if (!languageOverlayEl || state.showLanguagePicker || state.showExitDialog) return;
    state.showLanguagePicker = true;
    state.showHoverControls = false;
    cancelGalleryTimers();
    renderHoverControls();
    renderLanguagePicker();
  }

  function closeLanguagePicker(restoreFocusId) {
    if (!state.showLanguagePicker) return;
    state.showLanguagePicker = false;
    renderLanguagePicker();
    if (state.showShelf) {
      renderShelf(restoreFocusId || 'lang-all-picker');
    } else {
      armTimersForCurrent();
      restoreCanvasFocus();
    }
  }

  /* Exit Dialog */
  function renderExitDialog() {
    if (!state.showExitDialog) {
      exitOverlayEl.className = 'overlay-backdrop is-hidden';
      clearEl(exitOverlayEl);
      return;
    }
    clearEl(exitOverlayEl);
    var card = document.createElement('div');
    card.className = 'exit-card';
    card.addEventListener('click', function (e) {
      e.stopPropagation();
    });

    var h2 = document.createElement('h2');
    h2.className = 'exit-title';
    h2.textContent = t('exit_dialog_title');
    card.appendChild(h2);

    var p = document.createElement('p');
    p.className = 'exit-message';
    p.textContent = t('exit_dialog_message');
    card.appendChild(p);

    var actions = document.createElement('div');
    actions.className = 'chip-wrap';
    actions.appendChild(
      makeChip({
        label: t('exit_dialog_cancel'),
        selected: true,
        focusId: 'exit-cancel',
        onClick: closeExitDialog,
      })
    );
    actions.appendChild(
      makeChip({
        label: t('exit_dialog_confirm'),
        destructive: true,
        focusId: 'exit-confirm',
        onClick: exitApp,
      })
    );
    card.appendChild(actions);

    exitOverlayEl.appendChild(card);
    exitOverlayEl.className = 'overlay-backdrop';
    focusById(exitOverlayEl, 'exit-cancel');
  }

  function openExitDialog() {
    if (state.showExitDialog) return;
    state.showExitDialog = true;
    state.showHoverControls = false;
    cancelGalleryTimers();
    renderHoverControls();
    renderExitDialog();
  }

  function closeExitDialog() {
    if (!state.showExitDialog) return;
    state.showExitDialog = false;
    renderExitDialog();
    armTimersForCurrent();
    restoreCanvasFocus();
  }

  function exitApp() {
    tasteEngine.flush();
    try {
      TVPlatform.exitApp();
    } catch (err) {
      // Browsers may restrict closing a preview tab.
    }
  }

  function restoreCanvasFocus() {
    if (!hasOpenOverlay()) {
      if (!state.currentArtwork) {
        var firstEmpty = emptyStateEl.querySelector('[data-focusable="true"]');
        if (firstEmpty) {
          firstEmpty.focus();
          return;
        }
      }
      rootEl.focus();
    }
  }

  function focusById(container, focusId) {
    var target = null;
    if (focusId) {
      target = container.querySelector('[data-focus-id="' + focusId + '"]');
    }
    if (!target) {
      target = container.querySelector('[data-focusable="true"]');
    }
    if (target) {
      target.focus();
    }
  }

  function getActiveFocusContainer() {
    if (state.showExitDialog) return exitOverlayEl;
    if (state.showLanguagePicker) return languageOverlayEl;
    if (state.showShelf) return shelfOverlayEl;
    if (state.showPlacard) return placardOverlayEl;
    if (!state.currentArtwork) return emptyStateEl;
    return null;
  }

  /* Spatial D-pad navigation inside open overlays & empty state */
  function moveFocus(direction) {
    var container = getActiveFocusContainer();
    if (!container) return;

    var nodes = Array.prototype.slice.call(
      container.querySelectorAll('[data-focusable="true"]')
    );
    if (nodes.length === 0) return;

    var current = document.activeElement;
    if (!current || nodes.indexOf(current) === -1) {
      nodes[0].focus();
      return;
    }

    var curRect = current.getBoundingClientRect();
    var curCx = curRect.left + curRect.width / 2;
    var curCy = curRect.top + curRect.height / 2;

    var bestNode = null;
    var bestScore = Infinity;

    for (var i = 0; i < nodes.length; i += 1) {
      var cand = nodes[i];
      if (cand === current) continue;
      var r = cand.getBoundingClientRect();
      if (r.width === 0 || r.height === 0) continue;

      var cx = r.left + r.width / 2;
      var cy = r.top + r.height / 2;
      var dx = cx - curCx;
      var dy = cy - curCy;

      var isCandidate = false;
      var primary = 0;
      var secondary = 0;

      if (direction === 'left' && dx < -4) {
        isCandidate = true;
        primary = -dx;
        secondary = Math.abs(dy);
      } else if (direction === 'right' && dx > 4) {
        isCandidate = true;
        primary = dx;
        secondary = Math.abs(dy);
      } else if (direction === 'up' && dy < -4) {
        isCandidate = true;
        primary = -dy;
        secondary = Math.abs(dx);
      } else if (direction === 'down' && dy > 4) {
        isCandidate = true;
        primary = dy;
        secondary = Math.abs(dx);
      }

      if (!isCandidate) continue;
      var score = primary + secondary * 2.5;
      if (score < bestScore) {
        bestScore = score;
        bestNode = cand;
      }
    }

    if (bestNode) {
      bestNode.focus();
      if (typeof bestNode.scrollIntoView === 'function') {
        bestNode.scrollIntoView({ block: 'nearest', inline: 'nearest' });
      }
    }
  }

  function detectWebOSLocaleAsync() {
    try {
      if (window.webOS && window.webOS.service && typeof window.webOS.service.request === 'function') {
        window.webOS.service.request('luna://com.webos.settingsservice', {
          method: 'getSystemSettings',
          parameters: { keys: ['localeInfo'] },
          onSuccess: function (res) {
            if (res && res.settings && res.settings.localeInfo && res.settings.localeInfo.locales) {
              var uiLocale = res.settings.localeInfo.locales.UI;
              if (uiLocale) {
                var resolved = CatalogModule.resolveLocale(uiLocale);
                applyDetectedSystemLocale(resolved);
              }
            }
          },
          onFailure: function () {},
        });
      }
    } catch (err) {
      // Ignore outside webOS runtime
    }
  }

  function detectTizenLocaleAsync() {
    try {
      if (
        window.tizen &&
        window.tizen.systeminfo &&
        typeof window.tizen.systeminfo.getPropertyValue === 'function'
      ) {
        window.tizen.systeminfo.getPropertyValue(
          'LOCALE',
          function (info) {
            if (info && typeof info.language === 'string' && info.language.trim().length > 0) {
              var resolved = CatalogModule.resolveLocale(info.language);
              applyDetectedSystemLocale(resolved);
            }
          },
          function () {}
        );
      }
    } catch (err) {
      // Ignore outside Tizen runtime
    }
  }

  function handleBackPressed() {
    if (state.showExitDialog) {
      closeExitDialog();
      return;
    }
    if (state.showLanguagePicker) {
      closeLanguagePicker('lang-all-picker');
      return;
    }
    if (state.showShelf) {
      closeShelf();
      return;
    }
    if (state.showPlacard) {
      closePlacard();
      return;
    }
    if (TVPlatform.name === 'webos' && window.PalmSystem && typeof window.PalmSystem.platformBack === 'function') {
      tasteEngine.flush();
      TVPlatform.rootBack();
      return;
    }
    if (state.isScreensaverMode) {
      exitApp();
      return;
    }
    openExitDialog();
  }

  function handleVisibilityChange() {
    var hidden = !!document.hidden;
    if (hidden === state.isAppHidden) return;
    state.isAppHidden = hidden;
    if (hidden) {
      cancelGalleryTimers();
      stopClockScheduler();
      stopNightDimScheduler();
      if (state.timers.hoverHide !== null) {
        clearTimeout(state.timers.hoverHide);
        state.timers.hoverHide = null;
      }
      if (state.feedController && typeof state.feedController.setPaused === 'function') {
        state.feedController.setPaused(true);
      }
      if (AmbientAudioModule && typeof AmbientAudioModule.suspend === 'function') {
        AmbientAudioModule.suspend();
      }
      tasteEngine.flush();
    } else {
      if (state.feedController && typeof state.feedController.setPaused === 'function') {
        state.feedController.setPaused(false);
      }
      syncNightDimScheduler();
      syncClockScheduler();
      if (
        state.settings.ambientAudio !== 'off' &&
        AmbientAudioModule &&
        typeof AmbientAudioModule.resume === 'function'
      ) {
        AmbientAudioModule.resume();
      }
      armTimersForCurrent();
      maybeTopUpPool();
    }
  }

  function armHoverHide() {
    if (state.timers.hoverHide !== null) clearTimeout(state.timers.hoverHide);
    state.timers.hoverHide = setTimeout(function () {
      state.timers.hoverHide = null;
      var focusedControl = Array.prototype.indexOf.call(hoverControlsEl.children, document.activeElement);
      if (state.pointerOverControls || (state.controlsUseKeyboard && focusedControl !== -1)) return;
      if (focusedControl !== -1) rootEl.focus();
      state.showHoverControls = false;
      renderHoverControls();
    }, HOVER_HIDE_MS);
  }

  function showInteractionControls() {
    if (hasOpenOverlay() || !state.currentArtwork) return;
    if (!state.showHoverControls) {
      state.showHoverControls = true;
      renderHoverControls();
    }
    armHoverHide();
  }

  function onPointerActivity(e) {
    if (hasOpenOverlay() || !state.currentArtwork) return;
    // Switch the visual selection immediately, even inside the movement throttle.
    if (state.controlsUseKeyboard) {
      state.controlsUseKeyboard = false;
      hoverControlsEl.classList.remove('is-keyboard');
    }
    // Magic Remote OK and keyboard Enter should activate the pointed-at action.
    var pointerTarget = e && e.target;
    while (pointerTarget && pointerTarget !== rootEl) {
      if (pointerTarget.parentNode === hoverControlsEl) {
        if (document.activeElement !== pointerTarget) pointerTarget.focus();
        break;
      }
      pointerTarget = pointerTarget.parentNode;
    }
    var nowMs = Date.now();
    if (state.showHoverControls && nowMs - state.lastPointerActivityMs < POINTER_THROTTLE_MS) {
      return;
    }
    state.lastPointerActivityMs = nowMs;
    showInteractionControls();
  }

  function handleKeyDown(e) {
    var code = e.keyCode || e.which;
    var keyName = TVPlatform.keyName(e);
    state.controlsUseKeyboard = true;
    hoverControlsEl.classList.add('is-keyboard');

    if (
      code === KEY_WEBOS_BACK ||
      code === KEY_ESC ||
      keyName === 'Escape' ||
      keyName === 'GoBack' ||
      keyName === 'BrowserBack'
    ) {
      e.preventDefault();
      handleBackPressed();
      return;
    }

    if (hasOpenOverlay()) {
      if (code === KEY_LEFT || keyName === 'ArrowLeft') {
        e.preventDefault();
        moveFocus('left');
      } else if (code === KEY_RIGHT || keyName === 'ArrowRight') {
        e.preventDefault();
        moveFocus('right');
      } else if (code === KEY_UP || keyName === 'ArrowUp') {
        e.preventDefault();
        moveFocus('up');
      } else if (code === KEY_DOWN || keyName === 'ArrowDown') {
        e.preventDefault();
        moveFocus('down');
      } else if (code === KEY_ENTER || keyName === 'Enter') {
        if (document.activeElement && typeof document.activeElement.click === 'function') {
          e.preventDefault();
          document.activeElement.click();
        }
      }
      return;
    }

    if (!state.currentArtwork) {
      if (code === KEY_DOWN || keyName === 'ArrowDown') {
        e.preventDefault();
        openShelf();
      } else if (code === KEY_LEFT || keyName === 'ArrowLeft') {
        e.preventDefault();
        moveFocus('left');
      } else if (code === KEY_RIGHT || keyName === 'ArrowRight') {
        e.preventDefault();
        moveFocus('right');
      } else if (code === KEY_ENTER || keyName === 'Enter') {
        if (document.activeElement && typeof document.activeElement.click === 'function') {
          e.preventDefault();
          document.activeElement.click();
        }
      }
      return;
    }

    // Tab explicitly enters the toolbar; artwork shortcuts keep the canvas quiet.
    if (code === 9 || keyName === 'Tab') showInteractionControls();
    var focusedControl = Array.prototype.indexOf.call(hoverControlsEl.children, document.activeElement);
    if (state.showHoverControls && focusedControl !== -1) {
      if (code === KEY_ENTER || keyName === 'Enter') {
        e.preventDefault();
        document.activeElement.click();
        return;
      }
      if (code === KEY_LEFT || keyName === 'ArrowLeft' || code === KEY_RIGHT || keyName === 'ArrowRight') {
        e.preventDefault();
        var direction = (code === KEY_LEFT || keyName === 'ArrowLeft') ? -1 : 1;
        var nextControl = Math.max(0, Math.min(hoverControlsEl.children.length - 1, focusedControl + direction));
        hoverControlsEl.children[nextControl].focus();
        return;
      }
    }

    if (code === KEY_RIGHT || keyName === 'ArrowRight') {
      e.preventDefault();
      goNext(true);
    } else if (code === KEY_LEFT || keyName === 'ArrowLeft') {
      e.preventDefault();
      goPrevious();
    } else if (code === KEY_UP || keyName === 'ArrowUp') {
      e.preventDefault();
      toggleFavorite();
    } else if (code === KEY_DOWN || keyName === 'ArrowDown') {
      e.preventDefault();
      openShelf();
    } else if (code === 32 || keyName === ' ' || keyName === 'MediaPlayPause') {
      e.preventDefault();
      togglePinCurrentArtwork();
    } else if (
      code === KEY_MEDIA_PLAY ||
      code === KEY_MEDIA_PAUSE ||
      code === KEY_MEDIA_PLAY_PAUSE ||
      code === KEY_SPACE ||
      code === KEY_P ||
      keyName === 'MediaPlayPause' ||
      keyName === 'MediaPlay' ||
      keyName === 'MediaPause' ||
      keyName === ' ' ||
      keyName === 'p' ||
      keyName === 'P'
    ) {
      e.preventDefault();
      togglePinCurrentArtwork();
    } else if (
      code === KEY_ENTER ||
      code === KEY_WEBOS_INFO ||
      keyName === 'Enter'
    ) {
      e.preventDefault();
      openPlacard();
    }
  }

  function wireEvents() {
    document.addEventListener('keydown', handleKeyDown);
    document.addEventListener('visibilitychange', handleVisibilityChange);
    rootEl.addEventListener('click', onPointerActivity);
    hoverControlsEl.addEventListener('mouseenter', function () {
      state.pointerOverControls = true;
    });
    hoverControlsEl.addEventListener('mouseleave', function () {
      state.pointerOverControls = false;
      armHoverHide();
    });
    hoverControlsEl.addEventListener('focusout', armHoverHide);
    if (typeof window.addEventListener === 'function') {
      window.addEventListener('pagehide', function () {
        stopClockScheduler();
        stopNightDimScheduler();
        if (AmbientAudioModule && typeof AmbientAudioModule.suspend === 'function') {
          AmbientAudioModule.suspend();
        }
        tasteEngine.flush();
      });
    }
    if (typeof window.PointerEvent === 'function') {
      rootEl.addEventListener('pointermove', onPointerActivity);
    } else {
      rootEl.addEventListener('mousemove', onPointerActivity);
    }

    placardOverlayEl.addEventListener('click', function () {
      closePlacard();
    });
    shelfOverlayEl.addEventListener('click', function () {
      closeShelf();
    });
    if (languageOverlayEl) {
      languageOverlayEl.addEventListener('click', function () {
        closeLanguagePicker('lang-all-picker');
      });
    }
    exitOverlayEl.addEventListener('click', function () {
      closeExitDialog();
    });
  }

  function readQueryParams() {
    var out = {};
    try {
      var raw = window.location && typeof window.location.search === 'string' ? window.location.search : '';
      if (!raw || raw.charAt(0) !== '?') return out;
      var parts = raw.substring(1).split('&');
      for (var i = 0; i < parts.length; i += 1) {
        var eq = parts[i].indexOf('=');
        if (eq === -1) continue;
        var k = decodeURIComponent(parts[i].substring(0, eq).replace(/\+/g, ' '));
        var v = decodeURIComponent(parts[i].substring(eq + 1).replace(/\+/g, ' '));
        if (k) out[k] = v;
      }
    } catch (err) {
      return out;
    }
    return out;
  }

  function hydrateDeepLinkWork(cdnBaseUrl, workId) {
    if (!workId || !/^[a-z0-9-]{1,128}$/.test(workId)) return;
    if (state.catalog && Array.isArray(state.catalog.artworks)) {
      for (var i = 0; i < state.catalog.artworks.length; i += 1) {
        if (state.catalog.artworks[i].id === workId) {
          displayArtwork(state.catalog.artworks[i], { pushCurrentToHistory: false });
          return;
        }
      }
    }
    if (typeof window.fetch !== 'function' || !CatalogModule || typeof CatalogModule.fetchJsonWithTimeout !== 'function') {
      return;
    }
    var url = cdnBaseUrl.replace(/\/+$/, '') + '/api/artworks?ids=' + encodeURIComponent(workId);
    CatalogModule.fetchJsonWithTimeout(
      function (u, opts) { return window.fetch(u, opts); },
      url,
      5000
    )
      .then(function (payload) {
        if (!payload || !Array.isArray(payload.artworks) || payload.artworks.length === 0) return;
        var art = payload.artworks[0];
        if (!art || typeof art.id !== 'string') return;
        if (FeedModule && state.catalog) {
          state.catalog.artworks = FeedModule.mergeIntoPool(state.catalog.artworks, [art], {
            isProtected: isProtectedArtworkId,
            isHidden: tasteEngine.isHidden,
            hasSeen: tasteEngine.hasSeen,
            maxSize: FeedModule.MAX_POOL_SIZE,
          });
        }
        displayArtwork(art, { pushCurrentToHistory: false });
      })
      .catch(function () {
        // Leave initial artwork displaying cleanly on network error.
      });
  }

  function boot() {
    initLocaleLoader();
    applyDocumentDirectionAndLang(getActiveLang());
    document.title = t('app_title');
    ensureLocaleLoaded(getActiveLang());
    var searchStr = (typeof window !== 'undefined' && window.location && typeof window.location.search === 'string')
      ? window.location.search
      : '';
    state.isScreensaverMode = parseScreensaverQuery(searchStr);

    TVPlatform.init();
    applyNightDim();
    wireEvents();
    detectWebOSLocaleAsync();
    detectTizenLocaleAsync();
    syncNightDimScheduler();
    syncClockScheduler();
    // CRITICAL: Never touch AmbientAudioModule / AudioContext when mode is 'off'.
    if (
      state.settings.ambientAudio !== 'off' &&
      AmbientAudioModule &&
      typeof AmbientAudioModule.setMode === 'function'
    ) {
      AmbientAudioModule.setMode(state.settings.ambientAudio);
    }
    rootEl.focus();

    var queryParams = readQueryParams();
    if (typeof queryParams.feed === 'string' && queryParams.feed.trim().length > 0) {
      updateSettings({ activeFeedId: queryParams.feed.trim(), pinnedArtworkId: null });
    }

    var cdnBaseUrl = typeof window.COMMONS_CDN_BASE_URL === 'string'
      ? window.COMMONS_CDN_BASE_URL
      : 'https://media.artcommonstv.rabblelabs.com';

    // Rescue favorites from the legacy full-catalog cache and drop it, then boot with zero
    // network wait from the bundled starter catalog plus the favorites snapshot.
    var legacyFavorites = takeLegacyFavorites(cdnBaseUrl);
    state.catalog = CatalogModule.loadInitialCatalog({
      cdnBaseUrl: cdnBaseUrl,
      storage: storageRef,
      starterCatalog: STARTER_CATALOG,
    });
    state.starterArtworks = state.catalog.artworks.slice();
    initFavoritesPool(legacyFavorites);
    selectInitialForActiveFeed();

    if (typeof queryParams.work === 'string' && queryParams.work.trim().length > 0) {
      hydrateDeepLinkWork(cdnBaseUrl, queryParams.work.trim());
    }

    // Rolling pool: /api/manifest + /api/feed pages, topped up after each display and feed switch.
    startFeedController(cdnBaseUrl);
    TVPlatform.setBackHandler(handleBackPressed);
  }

  boot();
})();
