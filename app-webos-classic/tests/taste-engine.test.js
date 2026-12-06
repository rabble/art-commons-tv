'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');

const {
  createTasteEngine,
  parseSelectedCategories,
  toggleCategoryFeedId,
  LIKE_DELTA,
  DWELL_DELTA,
  SKIP_DELTA,
  HIDE_DELTA,
  MIN_TAG_SCORE,
  MAX_TAG_SCORE,
} = require('../js/taste-engine.js');

function createMemoryStorage(initial) {
  const store = Object.assign({}, initial || {});
  return {
    getItem: function (key) {
      return Object.prototype.hasOwnProperty.call(store, key)
        ? store[key]
        : null;
    },
    setItem: function (key, value) {
      store[key] = String(value);
    },
    removeItem: function (key) {
      delete store[key];
    },
    dump: function () {
      return Object.assign({}, store);
    },
  };
}

function createSequenceRng(values) {
  let idx = 0;
  return function () {
    if (!values || values.length === 0) return 0.5;
    const val = values[idx % values.length];
    idx += 1;
    return val;
  };
}

function makeArtwork(overrides) {
  const base = {
    id: 'art-default',
    title: 'Artwork',
    artist: 'Artist One',
    year: '1889',
    medium: 'Oil on canvas',
    source_institution: 'Test Museum',
    institution_slug: 'met',
    license: 'CC0 1.0',
    attribution_text: 'Artist One, Artwork. Test Museum, CC0.',
    source_url: 'https://example.org/art/default',
    categories: ['landscapes'],
    tags: ['mountains', 'sunset'],
    aspect_class: 'widescreen',
    width: 1920,
    height: 1080,
    dominant_hex: '#4a5d4e',
    mood: 'warm',
    depicted_location: {
      en: 'Yosemite Valley, California',
      ko: '캘리포니아 요세미티 밸리',
    },
    image_url: 'https://example.org/art/default/display.webp',
    thumb_url: 'https://example.org/art/default/thumb.webp',
  };
  return Object.assign(base, overrides || {});
}

function approxEqual(actual, expected, eps) {
  const tol = eps || 1e-9;
  assert.ok(
    Math.abs(actual - expected) <= tol,
    'Expected ' + actual + ' to be within ' + tol + ' of ' + expected
  );
}

test('like, dwell, skip, hide adjust tag scores and clamp to [-3.0, +5.0]', function () {
  const storage = createMemoryStorage();
  const engine = createTasteEngine(storage, createSequenceRng([0.9]));
  const art = makeArtwork({
    id: 'art-1',
    artist: 'Albert Bierstadt',
    institution_slug: 'nga',
    categories: ['landscapes'],
    tags: ['alpine', 'sunset'],
    mood: 'warm',
  });

  assert.equal(LIKE_DELTA, 1.5);
  assert.equal(DWELL_DELTA, 0.25);
  assert.equal(SKIP_DELTA, -0.4);
  assert.equal(HIDE_DELTA, -1.2);
  assert.equal(MIN_TAG_SCORE, -3.0);
  assert.equal(MAX_TAG_SCORE, 5.0);

  engine.recordLike(art);
  assert.equal(engine.isFavorite(art.id), true);
  approxEqual(engine.tagScore('alpine'), 1.5);
  approxEqual(engine.tagScore('sunset'), 1.5);
  approxEqual(engine.tagScore('cat:landscapes'), 1.5);
  approxEqual(engine.tagScore('inst:nga'), 1.5);
  approxEqual(engine.tagScore('mood:warm'), 1.5);
  approxEqual(engine.tagScore('artist:albert bierstadt'), 1.5);

  engine.recordDwell(art);
  approxEqual(engine.tagScore('alpine'), 1.75);

  engine.recordSkip(art);
  approxEqual(engine.tagScore('alpine'), 1.35);

  engine.recordHide(art);
  approxEqual(engine.tagScore('alpine'), 0.15);
  assert.equal(engine.isHidden(art.id), true);
  assert.equal(engine.isFavorite(art.id), false);

  const boostArt = makeArtwork({ id: 'art-boost', tags: ['alpine'] });
  for (let i = 0; i < 10; i += 1) {
    engine.recordLike(boostArt);
  }
  assert.equal(engine.tagScore('alpine'), 5.0);

  const penaltyArt = makeArtwork({ id: 'art-penalty', tags: ['gloom'] });
  for (let i = 0; i < 10; i += 1) {
    engine.recordHide(penaltyArt);
  }
  assert.equal(engine.tagScore('gloom'), -3.0);
});

test('permanent hide never reappears and rolling 40% cooldown recycles oldest non-hidden', function () {
  let seed = 42;
  function seededRng() {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 4294967296;
  }

  const engine = createTasteEngine(createMemoryStorage(), seededRng);
  const catalog = [
    makeArtwork({ id: 'a1', artist: 'A1', tags: ['t1'] }),
    makeArtwork({ id: 'a2', artist: 'A2', tags: ['t2'] }),
    makeArtwork({ id: 'a3', artist: 'A3', tags: ['t3'] }),
    makeArtwork({ id: 'a4', artist: 'A4', tags: ['t4'] }),
    makeArtwork({ id: 'a5', artist: 'A5', tags: ['t5'] }),
    makeArtwork({ id: 'a6', artist: 'A6', tags: ['t6'] }),
  ];

  // Hide a1 permanently; remaining 5 items -> 40% cooldown = floor(5 * 0.40) = 2 newest items.
  engine.recordHide(catalog[0]);

  const t0 = Date.UTC(2026, 11, 5, 12, 0, 0) * 1000;
  engine.recordShown(catalog[1], t0);
  engine.recordShown(catalog[2], t0 + 10 * 1000000);
  engine.recordShown(catalog[3], t0 + 20 * 1000000);
  engine.recordShown(catalog[4], t0 + 30 * 1000000);
  engine.recordShown(catalog[5], t0 + 40 * 1000000);

  const firstRecycled = engine.nextArtwork(catalog, {
    feedId: 'for_you',
    current: catalog[5],
  });
  assert.ok(firstRecycled !== null);
  assert.ok(
    firstRecycled.id === 'a2' ||
      firstRecycled.id === 'a3' ||
      firstRecycled.id === 'a4'
  );

  let current = catalog[5];
  const pickedIds = [];
  for (let i = 0; i < 30; i += 1) {
    const next = engine.nextArtwork(catalog, {
      feedId: 'for_you',
      current: current,
    });
    assert.ok(next !== null);
    assert.notEqual(next.id, 'a1');
    assert.notEqual(next.id, current.id);
    pickedIds.push(next.id);
    engine.recordShown(next, t0 + (50 + i * 10) * 1000000);
    current = next;
  }

  const uniquePicked = new Set(pickedIds);
  ['a2', 'a3', 'a4', 'a5', 'a6'].forEach(function (id) {
    assert.equal(uniquePicked.has(id), true);
  });
  assert.equal(uniquePicked.has('a1'), false);
});

test('all-hidden category returns null cleanly without affecting other categories', function () {
  const engine = createTasteEngine(
    createMemoryStorage(),
    createSequenceRng([0.9])
  );
  const catalog = [
    makeArtwork({ id: 'cat-1', categories: ['ukiyo_e'] }),
    makeArtwork({ id: 'cat-2', categories: ['ukiyo_e'] }),
    makeArtwork({ id: 'other-1', categories: ['seascapes'] }),
  ];

  engine.recordHide(catalog[0]);
  engine.recordHide(catalog[1]);

  const exhausted = engine.nextArtwork(catalog, { feedId: 'cat:ukiyo_e' });
  assert.equal(exhausted, null);

  const other = engine.nextArtwork(catalog, { feedId: 'cat:seascapes' });
  assert.ok(other !== null);
  assert.equal(other.id, 'other-1');
});

test('new_to_you strictly excludes all previously seen artworks', function () {
  const engine = createTasteEngine(
    createMemoryStorage(),
    createSequenceRng([0.9])
  );
  const catalog = [
    makeArtwork({ id: 'n1' }),
    makeArtwork({ id: 'n2' }),
    makeArtwork({ id: 'n3' }),
  ];

  engine.recordShown(catalog[0]);
  engine.recordShown(catalog[1]);

  const pick = engine.nextArtwork(catalog, { feedId: 'new_to_you' });
  assert.ok(pick !== null);
  assert.equal(pick.id, 'n3');

  engine.recordShown(pick);
  const exhausted = engine.nextArtwork(catalog, { feedId: 'new_to_you' });
  assert.equal(exhausted, null);
});

test('for_you scoring applies tag affinity, artist diversity penalty, and 20% exploration jitter', function () {
  const loved = makeArtwork({
    id: 'loved',
    artist: 'Monet',
    institution_slug: 'aic',
    categories: ['impressionism'],
    tags: ['water-lilies', 'garden'],
    mood: 'cool',
  });
  const sameArtist = makeArtwork({
    id: 'same-artist',
    artist: 'Monet',
    institution_slug: 'aic',
    categories: ['impressionism'],
    tags: ['water-lilies', 'garden'],
    mood: 'cool',
  });
  const diverseMatch = makeArtwork({
    id: 'diverse-match',
    artist: 'Renoir',
    institution_slug: 'aic',
    categories: ['impressionism'],
    tags: ['water-lilies', 'garden'],
    mood: 'cool',
  });
  const neutral = makeArtwork({
    id: 'neutral',
    artist: 'Vermeer',
    institution_slug: 'rijksmuseum',
    categories: ['dutch_masters'],
    tags: ['interior'],
    mood: 'warm',
  });

  // Exploitation roll (>= 0.20) picks highest affinity + diversity bonus
  const exploitEngine = createTasteEngine(
    createMemoryStorage(),
    createSequenceRng([0.95, 0.0])
  );
  exploitEngine.recordLike(loved);
  exploitEngine.recordShown(loved);

  const picked = exploitEngine.nextArtwork(
    [loved, sameArtist, diverseMatch, neutral],
    { feedId: 'for_you', current: loved }
  );
  assert.ok(picked !== null);
  assert.equal(picked.id, 'diverse-match');
  assert.ok(
    exploitEngine.scoreArtwork(diverseMatch, loved) >
      exploitEngine.scoreArtwork(sameArtist, loved)
  );

  // Exploration roll (< 0.20) selects from eligible candidates uniformly via rng
  // Eligible are [sameArtist, diverseMatch, neutral]; floor(0.70 * 3) = 2 -> neutral
  const exploreEngine = createTasteEngine(
    createMemoryStorage(),
    createSequenceRng([0.1, 0.7])
  );
  exploreEngine.recordLike(loved);
  exploreEngine.recordShown(loved);

  const serendipity = exploreEngine.nextArtwork(
    [loved, sameArtist, diverseMatch, neutral],
    { feedId: 'for_you', current: loved }
  );
  assert.ok(serendipity !== null);
  assert.equal(serendipity.id, 'neutral');
});

test('favorites, institution feeds, toggleFavorite, resetTasteProfile, and corrupt storage recovery', function () {
  const storage = createMemoryStorage({
    'commons_frame.taste_profile.v1': '{broken json',
  });
  const corruptRecovered = createTasteEngine(
    storage,
    createSequenceRng([0.9])
  );
  assert.equal(corruptRecovered.isFavorite('f1'), false);

  const engine = createTasteEngine(storage, createSequenceRng([0.9]));
  const a1 = makeArtwork({ id: 'f1', institution_slug: 'nps' });
  const a2 = makeArtwork({ id: 'f2', institution_slug: 'loc' });

  engine.toggleFavorite(a1);
  assert.equal(engine.isFavorite('f1'), true);
  assert.equal(
    engine.nextArtwork([a1, a2], { feedId: 'favorites' }).id,
    'f1'
  );
  assert.equal(
    engine.nextArtwork([a1, a2], { feedId: 'inst:loc' }).id,
    'f2'
  );

  // Rehydrate from same storage
  const rehydrated = createTasteEngine(storage, createSequenceRng([0.9]));
  assert.equal(rehydrated.isFavorite('f1'), true);
  approxEqual(rehydrated.tagScore('inst:nps'), 1.5);

  // Toggle favorite off removes from favorites
  rehydrated.toggleFavorite(a1);
  assert.equal(rehydrated.isFavorite('f1'), false);
  assert.equal(
    rehydrated.nextArtwork([a1, a2], { feedId: 'favorites' }),
    null
  );

  // Reset clears all state and persists
  rehydrated.recordHide(a2);
  rehydrated.recordShown(a1);
  rehydrated.resetTasteProfile();

  const afterReset = createTasteEngine(storage, createSequenceRng([0.9]));
  assert.equal(afterReset.isHidden('f2'), false);
  assert.equal(afterReset.hasSeen('f1'), false);
  assert.equal(afterReset.isFavorite('f1'), false);
  assert.equal(afterReset.tagScore('inst:nps'), 0.0);
});

test('parseSelectedCategories and toggleCategoryFeedId handle 0/1/2+ categories, dedup, and sorting', function () {
  assert.deepEqual(parseSelectedCategories('for_you'), []);
  assert.deepEqual(parseSelectedCategories('favorites'), []);
  assert.deepEqual(parseSelectedCategories('new_to_you'), []);
  assert.deepEqual(parseSelectedCategories('inst:met'), []);
  assert.deepEqual(parseSelectedCategories(''), []);
  assert.deepEqual(parseSelectedCategories(null), []);
  assert.deepEqual(parseSelectedCategories('cat:'), []);
  assert.deepEqual(parseSelectedCategories('cats:'), []);
  assert.deepEqual(parseSelectedCategories('cats: , , '), []);
  assert.deepEqual(parseSelectedCategories('cat:landscapes'), ['landscapes']);
  assert.deepEqual(
    parseSelectedCategories('cats: ukiyo_e , landscapes , ukiyo_e , '),
    ['landscapes', 'ukiyo_e']
  );

  // 0 -> 1
  assert.equal(toggleCategoryFeedId('for_you', 'ukiyo_e'), 'cat:ukiyo_e');
  assert.equal(toggleCategoryFeedId('favorites', 'landscapes'), 'cat:landscapes');
  assert.equal(toggleCategoryFeedId('inst:met', 'landscapes'), 'cat:landscapes');

  // 1 -> 2 (sorted alphabetically)
  assert.equal(
    toggleCategoryFeedId('cat:ukiyo_e', 'landscapes'),
    'cats:landscapes,ukiyo_e'
  );

  // 2 -> 3 (deduped + sorted)
  assert.equal(
    toggleCategoryFeedId('cats: ukiyo_e , landscapes , ukiyo_e', 'botanical'),
    'cats:botanical,landscapes,ukiyo_e'
  );

  // 2 -> 1
  assert.equal(
    toggleCategoryFeedId('cats:landscapes,ukiyo_e', 'landscapes'),
    'cat:ukiyo_e'
  );

  // 1 -> 0
  assert.equal(toggleCategoryFeedId('cat:ukiyo_e', ' ukiyo_e '), 'for_you');
});

test('nextArtwork filters cats: union pool with affinity, diversity, exploration, and 40% cooldown', function () {
  const land1 = makeArtwork({
    id: 'land-1',
    artist: 'Albert Bierstadt',
    categories: ['landscapes'],
    tags: ['mountains'],
  });
  const land2 = makeArtwork({
    id: 'land-2',
    artist: 'Thomas Moran',
    categories: ['landscapes'],
    tags: ['canyon'],
  });
  const ukiyo1 = makeArtwork({
    id: 'ukiyo-1',
    artist: 'Katsushika Hokusai',
    categories: ['ukiyo_e'],
    tags: ['wave'],
  });
  const ukiyoHidden = makeArtwork({
    id: 'ukiyo-hidden',
    artist: 'Utagawa Hiroshige',
    categories: ['ukiyo_e'],
    tags: ['bridge'],
  });
  const botanical = makeArtwork({
    id: 'botanical-1',
    artist: 'Odilon Redon',
    categories: ['botanical'],
    tags: ['floral'],
  });
  const catalog = [land1, land2, ukiyo1, ukiyoHidden, botanical];

  const engine = createTasteEngine(
    createMemoryStorage(),
    createSequenceRng([0.95, 0.0])
  );
  engine.recordHide(ukiyoHidden);
  engine.recordLike(ukiyo1);

  const picked = engine.nextArtwork(catalog, {
    feedId: 'cats:landscapes,ukiyo_e',
    current: land1,
  });
  assert.ok(picked !== null);
  assert.equal(picked.id, 'ukiyo-1');

  // 40% cooldown blocks ukiyo-1 -> selects land-2
  engine.recordShown(ukiyo1, Date.UTC(2026, 11, 6, 1, 0, 0) * 1000);
  const afterCooldown = engine.nextArtwork(catalog, {
    feedId: 'cats:landscapes,ukiyo_e',
    current: land1,
  });
  assert.ok(afterCooldown !== null);
  assert.equal(afterCooldown.id, 'land-2');

  // Exploration roll (< 0.20) selects from eligible union pool only
  const exploreEngine = createTasteEngine(
    createMemoryStorage(),
    createSequenceRng([0.1, 0.7])
  );
  exploreEngine.recordHide(ukiyoHidden);
  const explored = exploreEngine.nextArtwork(catalog, {
    feedId: 'cats:landscapes,ukiyo_e',
    current: land1,
  });
  assert.ok(explored !== null);
  assert.ok(explored.id === 'land-2' || explored.id === 'ukiyo-1');

  // All hidden returns null
  engine.recordHide(land1);
  engine.recordHide(land2);
  engine.recordHide(ukiyo1);
  assert.equal(
    engine.nextArtwork(catalog, { feedId: 'cats:landscapes,ukiyo_e' }),
    null
  );
});

test('recentSeenMicros is capped at the 2000 newest entries on hydrate and persist', function () {
  const engineModule = require('../js/taste-engine.js');
  assert.equal(engineModule.MAX_RECENT_SEEN, 2000);

  // Hydrate: 2100 stored entries -> keep newest 2000 (drop seen-0..seen-99)
  const seenObj = {};
  for (let i = 0; i < 2100; i += 1) {
    seenObj['seen-' + i] = 1000000 + i;
  }
  const storage = createMemoryStorage({
    'commons_frame.taste_profile.v1': JSON.stringify({
      favorite_ids: [],
      hidden_ids: [],
      recent_seen_micros: seenObj,
      tag_scores: {},
    }),
  });
  const engine = createTasteEngine(storage, createSequenceRng([0.5]));
  assert.equal(engine.hasSeen('seen-0'), false);
  assert.equal(engine.hasSeen('seen-99'), false);
  assert.equal(engine.hasSeen('seen-100'), true);
  assert.equal(engine.hasSeen('seen-2099'), true);

  // Persist: re-showing an old entry refreshes it, so it survives the next eviction
  engine.recordShown(makeArtwork({ id: 'seen-100' }), 5000000);
  engine.recordShown(makeArtwork({ id: 'brand-new' }), 5000001);
  assert.equal(engine.hasSeen('seen-100'), true);
  assert.equal(engine.hasSeen('brand-new'), true);
  assert.equal(engine.hasSeen('seen-101'), false);
  const persisted = JSON.parse(storage.getItem('commons_frame.taste_profile.v1'));
  assert.equal(Object.keys(persisted.recent_seen_micros).length, 2000);
  assert.ok(Object.prototype.hasOwnProperty.call(persisted.recent_seen_micros, 'seen-100'));
  assert.ok(!Object.prototype.hasOwnProperty.call(persisted.recent_seen_micros, 'seen-101'));
});

test('recentSeenMicros cap keeps a re-shown work across 2000 later shows', function () {
  const storage = createMemoryStorage();
  const engine = createTasteEngine(storage, createSequenceRng([0.5]));
  let t = 1000;
  engine.recordShown(makeArtwork({ id: 'A' }), t++);
  for (let i = 0; i < 2000; i += 1) {
    engine.recordShown(makeArtwork({ id: 'other-' + i }), t++);
  }
  // A was evicted as the oldest once the 2001st entry arrived
  assert.equal(engine.hasSeen('A'), false);
  engine.recordShown(makeArtwork({ id: 'A' }), t++);
  engine.recordShown(makeArtwork({ id: 'one-more' }), t++);
  assert.equal(engine.hasSeen('A'), true);
  assert.equal(engine.hasSeen('one-more'), true);
  assert.equal(engine.hasSeen('other-0'), false);
  assert.equal(engine.hasSeen('other-1'), false);
  assert.equal(engine.hasSeen('other-2'), true);
  const persisted = JSON.parse(storage.getItem('commons_frame.taste_profile.v1'));
  assert.equal(Object.keys(persisted.recent_seen_micros).length, 2000);
});
