import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';

import { createD1, applyMigrations } from './d1-shim.js';
import { handleApiRequest, parseFeedParams, RING_SIZE } from '../src/api.js';
import worker from '../src/worker.js';

const schema = JSON.parse(
  readFileSync(new URL('../../shared/catalog/schema.json', import.meta.url), 'utf8')
);
const ARTWORK_KEYS = [...schema.$defs.artwork.required, 'palette'].sort();

const CATS = ['landscapes', 'seascapes', 'portraits'];
const INSTS = ['met', 'nga'];

function randKey(id) {
  return createHash('sha256').update(id).digest().readUInt32BE(0) & 0x7fffffff;
}

function seed(d1, count = 300, { withMeta = true } = {}) {
  const insArt = d1.raw.prepare(`INSERT INTO artworks (id, title, artist, year, medium,
    source_institution, institution_slug, license, attribution_text, source_url, categories_json,
    tags_json, aspect_class, width, height, dominant_hex, mood, depicted_location_json, image_url,
    thumb_url, rand_key, created_at, media_type) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)`);
  const insCat = d1.raw.prepare(
    'INSERT INTO artwork_categories (category_slug, rand_key, artwork_id) VALUES (?,?,?)'
  );
  const rows = [];
  for (let i = 0; i < count; i += 1) {
    const id = `test-${i}`;
    const rk = randKey(id);
    const inst = INSTS[i % 2];
    const mediaType = i % 3 === 0 ? 'photo' : 'painting';
    // Every artwork is in one category; every 5th is also in a second one (tests cats: dedupe).
    const cats = i % 5 === 0 ? [CATS[i % 3], CATS[(i + 1) % 3]] : [CATS[i % 3]];
    const loc = i % 4 === 0 ? JSON.stringify({ en: 'Paris, France', ko: '프랑스 파리' }) : null;
    insArt.run(id, `Title ${i} — l'été`, 'Artist', '1890', mediaType === 'photo' ? 'Digital Photography' : 'Oil on canvas',
      inst === 'met' ? 'The Metropolitan Museum of Art' : 'National Gallery of Art', inst,
      'CC0 1.0', 'Attribution, CC0.', `https://example.org/${id}`, JSON.stringify(cats),
      JSON.stringify(['tag-a', 'tag-b']), 'widescreen', 1920, 1080, '#336699', 'cool', loc,
      `https://media.example/art/${id}/display.webp`, `https://media.example/art/${id}/thumb.webp`,
      rk, '2026-12-07T00:00:00Z', mediaType);
    for (const c of cats) insCat.run(c, rk, id);
    rows.push({ id, rk, inst, cats, mediaType });
  }
  if (withMeta) {
    d1.exec(`
      INSERT INTO catalog_meta (key, value_json, updated_at)
        SELECT 'total_count', json(COUNT(*)), '2026-12-07T00:00:00Z' FROM artworks;
      INSERT INTO catalog_meta (key, value_json, updated_at) VALUES
        ('version', '3', '2026-12-07T00:00:00Z'),
        ('generated_at', '"2026-12-07T00:00:00Z"', '2026-12-07T00:00:00Z');
      INSERT INTO catalog_meta (key, value_json, updated_at)
        SELECT 'counts_by_category', json_group_object(category_slug, n), '2026-12-07T00:00:00Z'
        FROM (SELECT category_slug, COUNT(*) AS n FROM artwork_categories GROUP BY category_slug);
      INSERT INTO catalog_meta (key, value_json, updated_at)
        SELECT 'counts_by_institution', json_group_object(institution_slug, n), '2026-12-07T00:00:00Z'
        FROM (SELECT institution_slug, COUNT(*) AS n FROM artworks GROUP BY institution_slug);
    `);
  }
  return rows.sort((a, b) => a.rk - b.rk);
}

function setup(count, opts) {
  const d1 = createD1();
  applyMigrations(d1);
  const rows = seed(d1, count, opts);
  return { env: { DB: d1 }, rows };
}

async function call(env, path) {
  const url = new URL(`https://media.artcommonstv.rabblelabs.com${path}`);
  const res = await handleApiRequest(new Request(url), env, url);
  const body = await res.json();
  return { res, body };
}

test('for_you page from cursor 0 is the first 60 rand_keys ascending with next_cursor = last + 1', async () => {
  const { env, rows } = setup(300);
  const { res, body } = await call(env, '/api/feed?feed=for_you&limit=60&cursor=0');
  assert.equal(res.status, 200);
  assert.equal(body.artworks.length, 60);
  assert.deepEqual(body.artworks.map((a) => a.id), rows.slice(0, 60).map((r) => r.id));
  assert.equal(body.next_cursor, rows[59].rk + 1);
  assert.equal(body.total_count, 300);
  assert.equal(body.version, 3);
  assert.equal(body.feed, 'for_you');
  assert.equal(res.headers.get('Cache-Control'), 'public, max-age=300, stale-while-revalidate=600');
  assert.equal(res.headers.get('Access-Control-Allow-Origin'), '*');
});

test('cursor near the top of the ring wraps around to fill the page without duplicates', async () => {
  const { env, rows } = setup(300);
  const start = rows[290].rk; // 10 rows at/after start, 50 must wrap from rand_key 0
  const { body } = await call(env, `/api/feed?limit=60&cursor=${start}`);
  const ids = body.artworks.map((a) => a.id);
  assert.equal(ids.length, 60);
  assert.equal(new Set(ids).size, 60);
  assert.deepEqual(ids, [...rows.slice(290), ...rows.slice(0, 50)].map((r) => r.id));
  assert.equal(body.next_cursor, rows[49].rk + 1);
});

test('walking pages from cursor 0 visits every artwork exactly once per ring pass', async () => {
  const { env, rows } = setup(300);
  const seen = [];
  let cursor = 0;
  for (let page = 0; page < 5; page += 1) {
    const { body } = await call(env, `/api/feed?limit=60&cursor=${cursor}`);
    seen.push(...body.artworks.map((a) => a.id));
    cursor = body.next_cursor;
  }
  assert.equal(seen.length, 300);
  assert.equal(new Set(seen).size, 300);
  assert.deepEqual(new Set(seen), new Set(rows.map((r) => r.id)));
});

test('catalog smaller than limit returns each artwork once', async () => {
  const { env } = setup(25);
  const { body } = await call(env, '/api/feed?limit=60&cursor=123456');
  assert.equal(body.artworks.length, 25);
  assert.equal(new Set(body.artworks.map((a) => a.id)).size, 25);
});

test('cat: feed returns only matching works in rand_key order', async () => {
  const { env, rows } = setup(300);
  const expected = rows.filter((r) => r.cats.includes('seascapes')).slice(0, 40).map((r) => r.id);
  const { body } = await call(env, '/api/feed?feed=cat:seascapes&limit=40&cursor=0');
  assert.deepEqual(body.artworks.map((a) => a.id), expected);
  for (const a of body.artworks) assert.ok(a.categories.includes('seascapes'));
});

test('inst: feed returns only that institution', async () => {
  const { env, rows } = setup(300);
  const expected = rows.filter((r) => r.inst === 'nga').slice(0, 30).map((r) => r.id);
  const { body } = await call(env, '/api/feed?feed=inst:nga&limit=30&cursor=0');
  assert.deepEqual(body.artworks.map((a) => a.id), expected);
});

test('cats: feed is a merged, deduped, correctly cursored walk of the category union', async () => {
  const { env, rows } = setup(300);
  const union = rows
    .filter((r) => r.cats.includes('landscapes') || r.cats.includes('portraits'))
    .map((r) => r.id);
  const seen = [];
  let cursor = 0;
  while (seen.length < union.length) {
    const { body } = await call(env, `/api/feed?feed=cats:landscapes,portraits&limit=50&cursor=${cursor}`);
    assert.equal(new Set(body.artworks.map((a) => a.id)).size, body.artworks.length);
    seen.push(...body.artworks.map((a) => a.id));
    cursor = body.next_cursor;
  }
  assert.deepEqual(seen.slice(0, union.length), union);
});

test('single-slug cats: behaves like cat:', async () => {
  const { env } = setup(100);
  const a = await call(env, '/api/feed?feed=cats:portraits&limit=20&cursor=0');
  const b = await call(env, '/api/feed?feed=cat:portraits&limit=20&cursor=0');
  assert.deepEqual(a.body.artworks, b.body.artworks);
});

test('artworks conform to the shared schema artwork shape', async () => {
  const { env } = setup(40);
  const { body } = await call(env, '/api/feed?limit=40&cursor=0');
  for (const art of body.artworks) {
    assert.deepEqual(Object.keys(art).sort(), ARTWORK_KEYS);
    assert.ok(Array.isArray(art.categories) && art.categories.length > 0);
    assert.ok(Array.isArray(art.tags));
    assert.equal(typeof art.width, 'number');
    assert.ok(art.depicted_location === null || typeof art.depicted_location.en === 'string');
  }
  const withLoc = body.artworks.find((a) => a.id === 'test-0');
  assert.deepEqual(withLoc.depicted_location, { en: 'Paris, France', ko: '프랑스 파리' });
  assert.equal(withLoc.title, "Title 0 — l'été");
});

test('omitting seed and cursor returns a random page with no-store caching', async () => {
  const { env } = setup(300);
  const { res, body } = await call(env, '/api/feed');
  assert.equal(res.status, 200);
  assert.equal(body.artworks.length, 60);
  assert.ok(Number.isInteger(body.seed) && body.seed >= 0 && body.seed < RING_SIZE);
  assert.equal(res.headers.get('Cache-Control'), 'no-store');
});

test('explicit seed is echoed and used as the start', async () => {
  const { env, rows } = setup(300);
  const { body } = await call(env, `/api/feed?seed=${rows[10].rk}&limit=5`);
  assert.equal(body.seed, rows[10].rk);
  assert.deepEqual(body.artworks.map((a) => a.id), rows.slice(10, 15).map((r) => r.id));
});

test('next_cursor wraps modulo 2^31', async () => {
  const d1 = createD1();
  applyMigrations(d1);
  d1.exec(`INSERT INTO artworks VALUES ('edge-1','T','A','Y','M','Inst','met','CC0 1.0','Attr',
    'https://x.org','["landscapes"]','["t"]','standard',10,10,'#000000','moody',NULL,
    'https://m/a.webp','https://m/t.webp',2147483647,'now','painting')`);
  const { body } = await call({ DB: d1 }, '/api/feed?limit=1&cursor=2147483647');
  assert.equal(body.artworks.length, 1);
  assert.equal(body.next_cursor, 0);
});

test('empty catalog returns an empty page, not an error', async () => {
  const d1 = createD1();
  applyMigrations(d1);
  const { res, body } = await call({ DB: d1 }, '/api/feed?cursor=5');
  assert.equal(res.status, 200);
  assert.deepEqual(body.artworks, []);
  assert.equal(body.total_count, 0);
  assert.equal(body.next_cursor, 5);
});

test('invalid feed parameters return 400', async () => {
  const { env } = setup(10);
  for (const q of [
    'feed=favorites',
    'feed=bogus',
    'feed=cat:nope',
    'feed=inst:louvre',
    'feed=cats:',
    'feed=cats:landscapes,nope',
    'limit=0',
    'limit=121',
    'limit=abc',
    'cursor=-1',
    'cursor=2147483648',
    'seed=1.5',
  ]) {
    const { res, body } = await call(env, `/api/feed?${q}`);
    assert.equal(res.status, 400, q);
    assert.equal(typeof body.error, 'string', q);
    assert.equal(res.headers.get('Access-Control-Allow-Origin'), '*');
  }
});

test('parseFeedParams normalises cats: ordering and duplicates', () => {
  const p = parseFeedParams(new URLSearchParams('feed=cats:portraits,landscapes,portraits'));
  assert.equal(p.kind, 'cats');
  assert.deepEqual(p.slugs, ['portraits', 'landscapes']);
  assert.equal(p.limit, 60);
});

test('/api/artworks hydrates ids in request order and omits unknown ids', async () => {
  const { env } = setup(20);
  const { res, body } = await call(env, '/api/artworks?ids=test-3,missing-1,test-1');
  assert.equal(res.status, 200);
  assert.deepEqual(body.artworks.map((a) => a.id), ['test-3', 'test-1']);
});

test('/api/artworks rejects more than 50 ids or malformed ids', async () => {
  const { env } = setup(5);
  const many = Array.from({ length: 51 }, (_, i) => `test-${i}`).join(',');
  assert.equal((await call(env, `/api/artworks?ids=${many}`)).res.status, 400);
  assert.equal((await call(env, '/api/artworks?ids=Bad_ID')).res.status, 400);
  assert.equal((await call(env, '/api/artworks')).res.status, 400);
});

test('/api/manifest reports counts from catalog_meta', async () => {
  const { env, rows } = setup(300);
  const { res, body } = await call(env, '/api/manifest');
  assert.equal(res.status, 200);
  assert.equal(body.api_version, 2);
  assert.equal(body.version, 3);
  assert.equal(body.total_count, 300);
  assert.equal(body.counts_by_institution.met + body.counts_by_institution.nga, 300);
  const landscapes = rows.filter((r) => r.cats.includes('landscapes')).length;
  assert.equal(body.counts_by_category.landscapes, landscapes);
  assert.equal(res.headers.get('Cache-Control'), 'public, max-age=900, stale-while-revalidate=3600');
});

test('/api/manifest on an unseeded database returns zero counts', async () => {
  const d1 = createD1();
  applyMigrations(d1);
  const { body } = await call({ DB: d1 }, '/api/manifest');
  assert.equal(body.total_count, 0);
  assert.deepEqual(body.counts_by_category, {});
});

test('unknown /api path is a JSON 404; missing DB binding is a 503', async () => {
  const { env } = setup(1);
  assert.equal((await call(env, '/api/nope')).res.status, 404);
  assert.equal((await call({}, '/api/feed')).res.status, 503);
});

test('worker routes /api/* before the media host R2 branch on both hostnames', async () => {
  const { env } = setup(10);
  const fullEnv = {
    ...env,
    MEDIA_BUCKET: { get: async () => null, head: async () => null },
    ASSETS: { fetch: async () => new Response('asset') },
  };
  for (const host of ['media.artcommonstv.rabblelabs.com', 'artcommonstv.rabblelabs.com']) {
    const res = await worker.fetch(new Request(`https://${host}/api/feed?cursor=0&limit=3`), fullEnv, {});
    assert.equal(res.status, 200, host);
    assert.equal((await res.json()).artworks.length, 3);
  }
  const preflight = await worker.fetch(
    new Request('https://media.artcommonstv.rabblelabs.com/api/feed', { method: 'OPTIONS' }),
    fullEnv,
    {}
  );
  assert.equal(preflight.status, 204);
  const media = await worker.fetch(
    new Request('https://media.artcommonstv.rabblelabs.com/art/x/display.webp'),
    fullEnv,
    {}
  );
  assert.equal(media.status, 404);
});

test('aspect=widescreen filters for_you, cat:, and inst: feeds and rejects invalid aspect', async () => {
  const { env } = setup(60);
  const allWs = await call(env, '/api/feed?feed=for_you&aspect=widescreen&cursor=0&limit=60');
  assert.equal(allWs.res.status, 200);
  assert.ok(allWs.body.artworks.length > 0);
  assert.ok(allWs.body.artworks.every((a) => a.aspect_class === 'widescreen'));

  const catWs = await call(env, '/api/feed?feed=cat:landscapes&aspect=widescreen&cursor=0&limit=60');
  assert.equal(catWs.res.status, 200);
  assert.ok(catWs.body.artworks.every((a) => a.aspect_class === 'widescreen' && a.categories.includes('landscapes')));

  const instWs = await call(env, '/api/feed?feed=inst:met&aspect=widescreen&cursor=0&limit=60');
  assert.equal(instWs.res.status, 200);
  assert.ok(instWs.body.artworks.every((a) => a.aspect_class === 'widescreen' && a.institution_slug === 'met'));

  const badAspect = await call(env, '/api/feed?feed=for_you&aspect=panoramic&cursor=0');
  assert.equal(badAspect.res.status, 400);
});

test('/api/exhibitions returns 12 exhibitions and a deterministic featured_weekly slug', async () => {
  const { env } = setup(20);
  const { res, body } = await call(env, '/api/exhibitions');
  assert.equal(res.status, 200);
  assert.equal(body.exhibitions.length, 12);
  assert.ok(body.exhibitions.some((e) => e.slug === body.featured_weekly));
});

test('exh:, mood:, and artist: feeds filter accurately and reject invalid inputs', async () => {
  const { env } = setup(60);
  const exh = await call(env, '/api/feed?feed=exh:great_seascapes&cursor=0&limit=60');
  assert.equal(exh.res.status, 200);
  assert.ok(exh.body.artworks.every((a) => a.categories.includes('seascapes')));

  const badExh = await call(env, '/api/feed?feed=exh:does_not_exist&cursor=0');
  assert.equal(badExh.res.status, 400);

  const mood = await call(env, '/api/feed?feed=mood:cool&cursor=0&limit=60');
  assert.equal(mood.res.status, 200);
  assert.ok(mood.body.artworks.length > 0);
  assert.ok(mood.body.artworks.every((a) => a.mood === 'cool'));

  const badMood = await call(env, '/api/feed?feed=mood:chaotic&cursor=0');
  assert.equal(badMood.res.status, 400);

  const artist = await call(env, '/api/feed?feed=artist:artist&cursor=0&limit=60');
  assert.equal(artist.res.status, 200);
  assert.ok(artist.body.artworks.length > 0);
  assert.ok(artist.body.artworks.every((a) => a.artist.toLowerCase() === 'artist'));
});

test('/api/search filters by text query, aspect, mood, category, institution, and pagination', async () => {
  const { env } = setup(60);
  const res1 = await call(env, '/api/search?q=Title%201&aspect=widescreen&limit=10');
  assert.equal(res1.res.status, 200);
  assert.ok(res1.body.artworks.length > 0);
  assert.ok(res1.body.artworks.every((a) => a.aspect_class === 'widescreen'));
  assert.ok(res1.body.artworks.every((a) => /title 1/i.test(a.title)));

  const res2 = await call(env, '/api/search?institution=met&mood=cool&limit=5&offset=0');
  assert.equal(res2.res.status, 200);
  assert.ok(res2.body.artworks.length > 0);
  assert.ok(res2.body.artworks.every((a) => a.institution_slug === 'met' && a.mood === 'cool'));

  const badCat = await call(env, '/api/search?category=nope');
  assert.equal(badCat.res.status, 400);
});

test('new space_cosmos, photography categories and 7 open-photography institution slugs are accepted', () => {
  for (const cat of ['space_cosmos', 'photography']) {
    const p = parseFeedParams(new URLSearchParams(`feed=cat:${cat}`));
    assert.equal(p.kind, 'cat');
    assert.deepEqual(p.slugs, [cat]);
  }
  for (const inst of [
    'nasa_images', 'esa_eso', 'usgs_earth', 'wp_photos', 'wiki_loves', 'wellcome', 'japan_search',
  ]) {
    const p = parseFeedParams(new URLSearchParams(`feed=inst:${inst}`));
    assert.equal(p.kind, 'inst');
    assert.deepEqual(p.slugs, [inst]);
  }
});

test('media=painting and media=photo filter /api/feed and /api/search accurately and reject invalid media', async () => {
  const { env } = setup(60);
  const paintings = await call(env, '/api/feed?feed=for_you&media=painting&cursor=0&limit=60');
  assert.equal(paintings.res.status, 200);
  assert.equal(paintings.body.artworks.length, 40);
  assert.ok(paintings.body.artworks.every((a) => a.medium === 'Oil on canvas'));

  const photos = await call(env, '/api/feed?feed=for_you&media=photo&cursor=0&limit=60');
  assert.equal(photos.res.status, 200);
  assert.equal(photos.body.artworks.length, 20);
  assert.ok(photos.body.artworks.every((a) => a.medium === 'Digital Photography'));

  const catPhotos = await call(env, '/api/feed?feed=cat:landscapes&media=photo&cursor=0&limit=60');
  assert.equal(catPhotos.res.status, 200);
  assert.ok(catPhotos.body.artworks.length > 0);
  assert.ok(catPhotos.body.artworks.every((a) => a.medium === 'Digital Photography' && a.categories.includes('landscapes')));

  const searchPaintings = await call(env, '/api/search?media=painting&limit=60');
  assert.equal(searchPaintings.res.status, 200);
  assert.equal(searchPaintings.body.artworks.length, 40);

  assert.equal((await call(env, '/api/feed?media=sculpture')).res.status, 400);
  assert.equal((await call(env, '/api/search?media=sculpture')).res.status, 400);
});
