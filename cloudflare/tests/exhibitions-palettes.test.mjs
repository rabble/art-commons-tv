import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';

import { createD1, applyMigrations } from './d1-shim.js';
import { handleApiRequest, CATEGORY_SLUGS, INSTITUTION_SLUGS, ASPECT_CLASSES } from '../src/api.js';
import {
  PALETTE_SLUGS,
  EXHIBITIONS,
  classifyPalette,
  getExhibition,
  matchesExhibition,
} from '../src/exhibitions.js';

const require = createRequire(import.meta.url);
const sharedPalettes = require('../../shared/catalog/palettes.js');
const sharedExhibitions = JSON.parse(
  readFileSync(new URL('../../shared/catalog/exhibitions.json', import.meta.url), 'utf8')
);
const migration0002 = readFileSync(new URL('../migrations/0002_aspect_index.sql', import.meta.url), 'utf8');
const migration0003 = readFileSync(new URL('../migrations/0003_palettes.sql', import.meta.url), 'utf8');

const CANONICAL_PALETTES = [
  'warm_earth',
  'deep_blues',
  'muted_neutrals',
  'lush_greens',
  'bold_vivid',
  'monochrome_ink',
];

const CANONICAL_EXHIBITION_SLUGS = [
  'iconic_masterpieces',
  'edo_rain_mist',
  'parks_golden_hour',
  'quiet_dutch_interiors',
  'great_seascapes',
  'night_candlelight',
  'botanical_plates',
  'modern_abstraction',
  'sacred_architecture',
  'global_portraits',
  'winter_snow',
  'autumn_gold',
];

function randKey(id) {
  return createHash('sha256').update(id).digest().readUInt32BE(0) & 0x7fffffff;
}

async function call(env, path) {
  const url = new URL(`https://media.artcommonstv.rabblelabs.com${path}`);
  const res = await handleApiRequest(new Request(url), env, url);
  const body = await res.json();
  return { res, body };
}

function buildSampleArtworks() {
  return [
    {
      id: 'monet-waterlilies',
      title: 'Water Lilies at Giverny',
      artist: 'Claude Monet',
      institution: 'met',
      institutionName: 'The Metropolitan Museum of Art',
      categories: ['impressionism', 'botanical'],
      tags: ['impressionism', 'garden', 'pond'],
      aspect: 'widescreen',
      hex: '#2d6a4f', // lush_greens
    },
    {
      id: 'hiroshige-rain',
      title: 'Sudden Shower over Shin-Ohashi Bridge',
      artist: 'Utagawa Hiroshige',
      institution: 'met',
      institutionName: 'The Metropolitan Museum of Art',
      categories: ['ukiyo_e', 'landscapes'],
      tags: ['ukiyo-e', 'rain', 'edo'],
      aspect: 'portrait',
      hex: '#1a3a6b', // deep_blues
    },
    {
      id: 'nps-yosemite-gold',
      title: 'Golden Hour at Yosemite Valley',
      artist: 'National Park Service',
      institution: 'nps',
      institutionName: 'U.S. National Park Service',
      categories: ['national_parks', 'skies_sunsets', 'landscapes'],
      tags: ['yosemite', 'sunset', 'golden'],
      aspect: 'widescreen',
      hex: '#c88a3b', // warm_earth
    },
    {
      id: 'vermeer-interior',
      title: 'Woman Reading a Letter in Blue',
      artist: 'Johannes Vermeer',
      institution: 'rijksmuseum',
      institutionName: 'Rijksmuseum',
      categories: ['dutch_masters', 'portraits'],
      tags: ['dutch-masters', 'interior', 'quiet'],
      aspect: 'portrait',
      hex: '#b8b0a4', // muted_neutrals
    },
    {
      id: 'turner-seascape',
      title: 'Stormy Sea off Margate',
      artist: 'J. M. W. Turner',
      institution: 'nga',
      institutionName: 'National Gallery of Art',
      categories: ['seascapes'],
      tags: ['ocean', 'waves', 'storm'],
      aspect: 'widescreen',
      hex: '#336699', // deep_blues
    },
    {
      id: 'whistler-nocturne',
      title: 'Nocturne in Blue and Silver',
      artist: 'James McNeill Whistler',
      institution: 'nga',
      institutionName: 'National Gallery of Art',
      categories: ['night_nocturnes'],
      tags: ['night', 'moonlight', 'river'],
      aspect: 'standard',
      hex: '#121826', // deep_blues / dark
    },
    {
      id: 'redoute-botanical',
      title: 'Rosa Gallica Officinalis',
      artist: 'Pierre-Joseph Redoute',
      institution: 'nga',
      institutionName: 'National Gallery of Art',
      categories: ['botanical'],
      tags: ['flora', 'rose', 'botanical'],
      aspect: 'portrait',
      hex: '#4f7a44', // lush_greens
    },
    {
      id: 'kandinsky-abstract',
      title: 'Composition VIII',
      artist: 'Wassily Kandinsky',
      institution: 'aic',
      institutionName: 'Art Institute of Chicago',
      categories: ['abstract_modern'],
      tags: ['geometric', 'modern', 'vivid'],
      aspect: 'widescreen',
      hex: '#e63946', // bold_vivid
    },
    {
      id: 'canaletto-arch',
      title: 'Santa Maria della Salute',
      artist: 'Canaletto',
      institution: 'cma',
      institutionName: 'Cleveland Museum of Art',
      categories: ['architecture'],
      tags: ['cathedral', 'venice', 'dome'],
      aspect: 'widescreen',
      hex: '#a89f91', // muted_neutrals
    },
    {
      id: 'avercamp-winter',
      title: 'Winter Landscape with Ice Skaters',
      artist: 'Hendrick Avercamp',
      institution: 'rijksmuseum',
      institutionName: 'Rijksmuseum',
      categories: ['dutch_masters', 'landscapes'],
      tags: ['winter', 'snow', 'ice'],
      aspect: 'widescreen',
      hex: '#111111', // monochrome_ink
    },
    {
      id: 'hokusai-snow',
      title: 'Tea House at Koishikawa after Snowfall',
      artist: 'Katsushika Hokusai',
      institution: 'met',
      institutionName: 'The Metropolitan Museum of Art',
      categories: ['ukiyo_e', 'landscapes'],
      tags: ['snow', 'fuji', 'ukiyo-e'],
      aspect: 'widescreen',
      hex: '#f4f4f4', // monochrome_ink
    },
    {
      id: 'cole-autumn',
      title: 'Autumn Twilight in the Catskills',
      artist: 'Thomas Cole',
      institution: 'met',
      institutionName: 'The Metropolitan Museum of Art',
      categories: ['landscapes', 'skies_sunsets'],
      tags: ['autumn', 'foliage', '100%_pure'],
      aspect: 'widescreen',
      hex: '#8b5a2b', // warm_earth
    },
  ];
}

function seedCatalog(d1, { migrated = false, backfillPalette = true, withPaletteMeta = false } = {}) {
  applyMigrations(d1);
  if (migrated) {
    d1.exec(migration0002);
    d1.exec(migration0003);
  }
  const items = buildSampleArtworks();
  const insCat = d1.raw.prepare(
    'INSERT INTO artwork_categories (category_slug, rand_key, artwork_id) VALUES (?,?,?)'
  );

  const palCounts = {};
  for (const item of items) {
    const rk = randKey(item.id);
    const pal = classifyPalette(item.hex);
    palCounts[pal] = (palCounts[pal] || 0) + 1;

    if (migrated && backfillPalette) {
      d1.raw.prepare(`INSERT INTO artworks (id, title, artist, year, medium,
        source_institution, institution_slug, license, attribution_text, source_url, categories_json,
        tags_json, aspect_class, width, height, dominant_hex, mood, depicted_location_json, image_url,
        thumb_url, rand_key, created_at, palette) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)`).run(
        item.id, item.title, item.artist, '1890', 'Oil on canvas',
        item.institutionName, item.institution, 'CC0 1.0', `${item.artist}, CC0.`,
        `https://example.org/${item.id}`, JSON.stringify(item.categories), JSON.stringify(item.tags),
        item.aspect, 1920, 1080, item.hex, 'warm', null,
        `https://media.example/art/${item.id}/display.webp`,
        `https://media.example/art/${item.id}/thumb.webp`,
        rk, '2026-12-09T00:00:00Z', pal
      );
    } else {
      d1.raw.prepare(`INSERT INTO artworks (id, title, artist, year, medium,
        source_institution, institution_slug, license, attribution_text, source_url, categories_json,
        tags_json, aspect_class, width, height, dominant_hex, mood, depicted_location_json, image_url,
        thumb_url, rand_key, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)`).run(
        item.id, item.title, item.artist, '1890', 'Oil on canvas',
        item.institutionName, item.institution, 'CC0 1.0', `${item.artist}, CC0.`,
        `https://example.org/${item.id}`, JSON.stringify(item.categories), JSON.stringify(item.tags),
        item.aspect, 1920, 1080, item.hex, 'warm', null,
        `https://media.example/art/${item.id}/display.webp`,
        `https://media.example/art/${item.id}/thumb.webp`,
        rk, '2026-12-09T00:00:00Z'
      );
    }

    for (const c of item.categories) insCat.run(c, rk, item.id);
  }

  d1.exec(`
    INSERT INTO catalog_meta (key, value_json, updated_at)
      SELECT 'total_count', json(COUNT(*)), '2026-12-09T00:00:00Z' FROM artworks;
    INSERT INTO catalog_meta (key, value_json, updated_at) VALUES
      ('version', '4', '2026-12-09T00:00:00Z'),
      ('generated_at', '"2026-12-09T00:00:00Z"', '2026-12-09T00:00:00Z');
  `);

  if (withPaletteMeta) {
    d1.raw
      .prepare("INSERT INTO catalog_meta (key, value_json, updated_at) VALUES ('counts_by_palette', ?, '2026-12-09T00:00:00Z')")
      .run(JSON.stringify(palCounts));
  }

  return { env: { DB: d1 }, items, palCounts };
}

test('shared/catalog/palettes.js and worker exhibitions.js export canonical 6 palettes with identical classification', () => {
  assert.deepEqual(sharedPalettes.PALETTE_SLUGS, CANONICAL_PALETTES);
  assert.deepEqual(PALETTE_SLUGS, CANONICAL_PALETTES);

  const cases = [
    ['#111111', 'monochrome_ink'],
    ['#000', 'monochrome_ink'],
    ['#f5f5f5', 'monochrome_ink'],
    ['#fff', 'monochrome_ink'],
    ['#888888', 'muted_neutrals'],
    ['#b8b0a4', 'muted_neutrals'],
    ['#a08e7c', 'muted_neutrals'],
    ['#8b5a2b', 'warm_earth'],
    ['#c88a3b', 'warm_earth'],
    ['#a64b2a', 'warm_earth'],
    ['#1a3a6b', 'deep_blues'],
    ['#1e64c8', 'deep_blues'],
    ['#336699', 'deep_blues'],
    ['#2d6a4f', 'lush_greens'],
    ['#22aa44', 'lush_greens'],
    ['#4f7a44', 'lush_greens'],
    ['#e63946', 'bold_vivid'],
    ['#ff8800', 'bold_vivid'],
    ['#9b26b6', 'bold_vivid'],
    ['#7a4b8a', 'muted_neutrals'],
    ['#7e3894', 'bold_vivid'],
    ['  #1A3A6B  ', 'deep_blues'],
    ['#f00', 'bold_vivid'],
    ['', 'muted_neutrals'],
    ['invalid', 'muted_neutrals'],
    ['#12345', 'muted_neutrals'],
    [null, 'muted_neutrals'],
    [undefined, 'muted_neutrals'],
    [42, 'muted_neutrals'],
  ];

  for (const [hex, expected] of cases) {
    assert.equal(sharedPalettes.classifyPalette(hex), expected, `shared classifyPalette(${String(hex)})`);
    assert.equal(classifyPalette(hex), expected, `worker classifyPalette(${String(hex)})`);
  }
});

test('shared/catalog/exhibitions.json has exact 12 canonical exhibitions and matches worker copy', () => {
  assert.equal(sharedExhibitions.length, 12);
  assert.deepEqual(
    sharedExhibitions.map((e) => e.slug),
    CANONICAL_EXHIBITION_SLUGS
  );
  assert.deepEqual(EXHIBITIONS, sharedExhibitions);

  for (const exh of sharedExhibitions) {
    assert.equal(exh.title_key, `exh_${exh.slug}`);
    assert.equal(typeof exh.subtitle, 'string');
    assert.ok(exh.subtitle.length > 0);
    assert.equal(typeof exh.filter, 'object');
    if (exh.filter.categories) {
      for (const c of exh.filter.categories) assert.ok(CATEGORY_SLUGS.has(c), `invalid cat ${c}`);
    }
    if (exh.filter.institutions) {
      for (const i of exh.filter.institutions) assert.ok(INSTITUTION_SLUGS.has(i), `invalid inst ${i}`);
    }
    if (exh.filter.palettes) {
      for (const p of exh.filter.palettes) assert.ok(PALETTE_SLUGS.includes(p), `invalid palette ${p}`);
    }
    if (exh.filter.aspect) {
      assert.ok(ASPECT_CLASSES.has(exh.filter.aspect), `invalid aspect ${exh.filter.aspect}`);
    }
  }

  assert.equal(getExhibition('edo_rain_mist').slug, 'edo_rain_mist');
  assert.equal(getExhibition('unknown_exhibition'), null);
});

test('matchesExhibition evaluates categories, institutions, palettes, aspect, and tags', () => {
  const snowWork = {
    title: 'Winter Landscape with Ice Skaters',
    institution_slug: 'rijksmuseum',
    categories: ['dutch_masters', 'landscapes'],
    tags: ['winter', 'snow'],
    aspect_class: 'widescreen',
    dominant_hex: '#111111',
  };
  assert.equal(matchesExhibition(snowWork, getExhibition('winter_snow')), true);
  assert.equal(matchesExhibition(snowWork, getExhibition('modern_abstraction')), false);

  const nonSnowDutch = {
    ...snowWork,
    title: 'Quiet Canal at Noon',
    tags: ['canal', 'boats'],
  };
  assert.equal(matchesExhibition(nonSnowDutch, getExhibition('winter_snow')), false);
  assert.equal(matchesExhibition(nonSnowDutch, getExhibition('quiet_dutch_interiors')), true);
});

test('GET /api/exhibitions returns 12 exhibitions with public max-age=300 caching', async () => {
  const { res, body } = await call({}, '/api/exhibitions');
  assert.equal(res.status, 200);
  assert.equal(res.headers.get('Cache-Control'), 'public, max-age=300');
  assert.equal(res.headers.get('Access-Control-Allow-Origin'), '*');
  assert.equal(body.exhibitions.length, 12);
  assert.deepEqual(
    body.exhibitions.map((e) => e.slug),
    CANONICAL_EXHIBITION_SLUGS
  );
});

test('GET /api/feed?palette=<slug> works on migrated backfilled D1 schema', async () => {
  const { env } = seedCatalog(createD1(), { migrated: true, backfillPalette: true });

  for (const slug of CANONICAL_PALETTES) {
    const { res, body } = await call(env, `/api/feed?palette=${slug}&cursor=0&limit=60`);
    assert.equal(res.status, 200, slug);
    assert.equal(body.palette, slug);
    assert.ok(body.artworks.length > 0, `expected artworks for ${slug}`);
    assert.ok(body.artworks.every((a) => a.palette === slug), `all artworks match ${slug}`);
  }
});

test('GET /api/feed?palette=<slug> gracefully falls back on migrated UNBACKFILLED schema', async () => {
  const { env } = seedCatalog(createD1(), { migrated: true, backfillPalette: false });

  const blue = await call(env, '/api/feed?palette=deep_blues&cursor=0&limit=60');
  assert.equal(blue.res.status, 200);
  assert.ok(blue.body.artworks.length >= 2);
  assert.ok(blue.body.artworks.every((a) => a.palette === 'deep_blues'));

  const earth = await call(env, '/api/feed?palette=warm_earth&cursor=0&limit=60');
  assert.equal(earth.res.status, 200);
  assert.ok(earth.body.artworks.length >= 2);
  assert.ok(earth.body.artworks.every((a) => a.palette === 'warm_earth'));
});

test('GET /api/feed?palette=<slug> works cleanly on unmigrated standard D1 schema (0001_init only)', async () => {
  const { env } = seedCatalog(createD1(), { migrated: false });

  const green = await call(env, '/api/feed?palette=lush_greens&cursor=0&limit=60');
  assert.equal(green.res.status, 200);
  assert.deepEqual(
    green.body.artworks.map((a) => a.id).sort(),
    ['monet-waterlilies', 'redoute-botanical']
  );
  assert.ok(green.body.artworks.every((a) => a.palette === 'lush_greens'));

  const mono = await call(env, '/api/feed?palette=monochrome_ink&cursor=0&limit=60');
  assert.equal(mono.res.status, 200);
  assert.deepEqual(
    mono.body.artworks.map((a) => a.id).sort(),
    ['avercamp-winter', 'hokusai-snow']
  );
});

test('GET /api/feed?exhibition=<slug> filters correctly across migrated and unmigrated schemas', async () => {
  for (const migrated of [true, false]) {
    const { env } = seedCatalog(createD1(), { migrated, backfillPalette: true });

    const edo = await call(env, '/api/feed?exhibition=edo_rain_mist&cursor=0&limit=60');
    assert.equal(edo.res.status, 200);
    assert.equal(edo.body.exhibition, 'edo_rain_mist');
    assert.deepEqual(
      edo.body.artworks.map((a) => a.id).sort(),
      ['hiroshige-rain', 'hokusai-snow']
    );

    const snow = await call(env, '/api/feed?exhibition=winter_snow&cursor=0&limit=60');
    assert.equal(snow.res.status, 200);
    assert.deepEqual(
      snow.body.artworks.map((a) => a.id).sort(),
      ['avercamp-winter', 'hokusai-snow']
    );

    const dutch = await call(env, '/api/feed?exhibition=quiet_dutch_interiors&cursor=0&limit=60');
    assert.equal(dutch.res.status, 200);
    assert.deepEqual(
      dutch.body.artworks.map((a) => a.id).sort(),
      ['avercamp-winter', 'vermeer-interior']
    );

    const vividModern = await call(env, '/api/feed?exhibition=modern_abstraction&palette=bold_vivid&cursor=0');
    assert.equal(vividModern.res.status, 200);
    assert.deepEqual(vividModern.body.artworks.map((a) => a.id), ['kandinsky-abstract']);

    // Impossible palette intersection returns empty list cleanly
    const empty = await call(env, '/api/feed?exhibition=great_seascapes&palette=warm_earth&cursor=0');
    assert.equal(empty.res.status, 200);
    assert.deepEqual(empty.body.artworks, []);
  }
});

test('GET /api/feed rejects unknown palette or exhibition with 400', async () => {
  const { env } = seedCatalog(createD1(), { migrated: true });
  const badPal = await call(env, '/api/feed?palette=neon_pink');
  assert.equal(badPal.res.status, 400);
  assert.match(badPal.body.error, /palette/i);

  const badExh = await call(env, '/api/feed?exhibition=not_a_show');
  assert.equal(badExh.res.status, 400);
  assert.match(badExh.body.error, /exhibition/i);
});

test('GET /api/manifest includes counts_by_palette from meta, migrated table fallback, or safe empty object', async () => {
  // 1. From catalog_meta directly
  const fromMeta = seedCatalog(createD1(), { migrated: true, backfillPalette: true, withPaletteMeta: true });
  const r1 = await call(fromMeta.env, '/api/manifest');
  assert.equal(r1.res.status, 200);
  assert.deepEqual(r1.body.counts_by_palette, fromMeta.palCounts);

  // 2. Computed safely from migrated artworks table when absent from catalog_meta
  const computed = seedCatalog(createD1(), { migrated: true, backfillPalette: true, withPaletteMeta: false });
  const r2 = await call(computed.env, '/api/manifest');
  assert.equal(r2.res.status, 200);
  assert.deepEqual(r2.body.counts_by_palette, computed.palCounts);

  // 3. Safe empty object on unmigrated DB
  const unmigrated = seedCatalog(createD1(), { migrated: false, withPaletteMeta: false });
  const r3 = await call(unmigrated.env, '/api/manifest');
  assert.equal(r3.res.status, 200);
  assert.deepEqual(r3.body.counts_by_palette, {});
});

test('GET /api/search supports q, palette, category, institution, LIKE escaping, limit cap, and validation', async () => {
  for (const migrated of [true, false]) {
    const { env } = seedCatalog(createD1(), { migrated, backfillPalette: true });

    // Match artist case-insensitively
    const byArtist = await call(env, '/api/search?q=monet');
    assert.equal(byArtist.res.status, 200);
    assert.equal(byArtist.body.count, 1);
    assert.equal(byArtist.body.artworks[0].id, 'monet-waterlilies');

    // Match institution name
    const byInstName = await call(env, '/api/search?q=rijksmuseum');
    assert.equal(byInstName.res.status, 200);
    assert.equal(byInstName.body.count, 2);

    // Match tag + SQL LIKE literal % and _ escaping
    const byEscaped = await call(env, '/api/search?q=100%25_pure');
    assert.equal(byEscaped.res.status, 200);
    assert.deepEqual(byEscaped.body.artworks.map((a) => a.id), ['cole-autumn']);

    // Filter by palette + category + institution
    const filtered = await call(env, '/api/search?palette=lush_greens&category=botanical&institution=nga');
    assert.equal(filtered.res.status, 200);
    assert.deepEqual(filtered.body.artworks.map((a) => a.id), ['redoute-botanical']);

    // Limit > 48 is capped at 48 without error
    const capped = await call(env, '/api/search?limit=99');
    assert.equal(capped.res.status, 200);
    assert.ok(capped.body.artworks.length <= 48);
    assert.equal(capped.body.count, capped.body.artworks.length);

    // Reject q > 100 chars, invalid palette/category/institution/limit
    const longQ = 'a'.repeat(101);
    assert.equal((await call(env, `/api/search?q=${longQ}`)).res.status, 400);
    assert.equal((await call(env, '/api/search?palette=bogus')).res.status, 400);
    assert.equal((await call(env, '/api/search?category=bogus')).res.status, 400);
    assert.equal((await call(env, '/api/search?institution=bogus')).res.status, 400);
    assert.equal((await call(env, '/api/search?limit=0')).res.status, 400);
    assert.equal((await call(env, '/api/search?limit=abc')).res.status, 400);
  }
});

test('GET /api/search enforces hard LIMIT <= 48 and GET /api/feed?palette wraps around the ring without duplicates', async () => {
  const d1 = createD1();
  applyMigrations(d1);
  d1.exec(migration0002);
  d1.exec(migration0003);

  const insArt = d1.raw.prepare(`INSERT INTO artworks (id, title, artist, year, medium,
    source_institution, institution_slug, license, attribution_text, source_url, categories_json,
    tags_json, aspect_class, width, height, dominant_hex, mood, depicted_location_json, image_url,
    thumb_url, rand_key, created_at, palette) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)`);
  const rks = [];
  for (let i = 0; i < 65; i += 1) {
    const id = `bulk-blue-${i}`;
    const rk = randKey(id);
    rks.push(rk);
    insArt.run(
      id, `Blue Horizon ${i}`, 'Ocean Master', '1900', 'Oil on canvas',
      'National Gallery of Art', 'nga', 'CC0 1.0', 'CC0.', `https://example.org/${id}`,
      '["seascapes"]', '["blue","horizon"]', 'widescreen', 1920, 1080, '#1a3a6b', 'cool', null,
      `https://media.example/art/${id}/display.webp`, `https://media.example/art/${id}/thumb.webp`,
      rk, '2026-12-09T00:00:00Z', 'deep_blues'
    );
  }
  rks.sort((a, b) => a - b);

  const env = { DB: d1 };

  // Hard cap at 48 even when limit=100 and 65 rows match
  const search = await call(env, '/api/search?q=horizon&palette=deep_blues&limit=100');
  assert.equal(search.res.status, 200);
  assert.equal(search.body.artworks.length, 48);
  assert.equal(search.body.count, 48);

  // Ring wrap-around starting near top of rand_key ring
  const start = rks[60]; // 5 rows forward, 15 must wrap from start of ring
  const wrapped = await call(env, `/api/feed?palette=deep_blues&cursor=${start}&limit=20`);
  assert.equal(wrapped.res.status, 200);
  assert.equal(wrapped.body.artworks.length, 20);
  assert.equal(new Set(wrapped.body.artworks.map((a) => a.id)).size, 20);
  assert.equal(wrapped.body.next_cursor, rks[14] + 1);
});
