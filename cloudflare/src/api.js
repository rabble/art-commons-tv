/**
 * Art Commons TV catalog API over Cloudflare D1.
 *
 * Every feed query is an indexed range scan on `rand_key` with a LIMIT, so a page reads
 * roughly `limit` rows (x number of slugs for `cats:`), never the whole table.
 * See docs/superpowers/specs/2026-12-06-cloudflare-100k-scale-design.md §5.2 and §7.
 */

import { EXHIBITIONS, getExhibition, getWeeklyExhibitionSlug } from './exhibitions.js';

export const RING_SIZE = 2147483648; // rand_key ∈ [0, 2^31)
export const DEFAULT_LIMIT = 60;
export const MAX_LIMIT = 120;
export const MAX_IDS = 50;
export const MAX_SEARCH_LIMIT = 60;
export const API_VERSION = 2;

export const CATEGORY_SLUGS = new Set([
  'landscapes', 'national_parks', 'seascapes', 'skies_sunsets', 'night_nocturnes',
  'impressionism', 'ukiyo_e', 'east_asian_ink', 'south_asian', 'islamic_persian',
  'latin_american', 'african_oceanic', 'dutch_masters', 'renaissance',
  'architecture', 'botanical', 'wildlife', 'still_life', 'abstract_modern', 'portraits',
  'space_cosmos', 'photography',
]);
export const INSTITUTION_SLUGS = new Set([
  'met', 'aic', 'cma', 'nga', 'rijksmuseum', 'nps', 'loc',
  'npm_taipei', 'palace_beijing', 'tnm_japan', 'nmk_korea', 'nm_delhi',
  'mia_doha', 'munal_mexico', 'pinacoteca_sp', 'mnba_argentina',
  'auckland_art', 'african_commons', 'smk_denmark',
  'vam_london', 'wikimedia_featured',
  'harvard_art', 'smithsonian', 'europeana', 'tepapa_nz',
  'nasa_images', 'esa_eso', 'usgs_earth', 'wp_photos', 'wiki_loves', 'wellcome', 'japan_search',
]);

export const ASPECT_CLASSES = new Set(['widescreen', 'standard', 'portrait']);
export const MEDIA_TYPES = new Set(['painting', 'photo']);
export const MOOD_SLUGS = new Set(['warm', 'cool', 'moody', 'bright']);

export const CORS_HEADERS = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'GET, HEAD, OPTIONS',
  'Access-Control-Allow-Headers': 'Content-Type, If-None-Match',
  'Access-Control-Max-Age': '86400',
};

const ID_PATTERN = /^[a-z0-9-]{1,128}$/;
const INT_PATTERN = /^\d{1,10}$/;

const ARTWORK_COLUMNS = [
  'id', 'title', 'artist', 'year', 'medium', 'source_institution', 'institution_slug', 'license',
  'attribution_text', 'source_url', 'categories_json', 'tags_json', 'aspect_class', 'width',
  'height', 'dominant_hex', 'mood', 'depicted_location_json', 'image_url', 'thumb_url', 'rand_key',
];
const COLS = ARTWORK_COLUMNS.join(', ');
const A_COLS = ARTWORK_COLUMNS.map((c) => `a.${c}`).join(', ');

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

function json(payload, status, cacheControl) {
  return new Response(JSON.stringify(payload), {
    status,
    headers: {
      ...CORS_HEADERS,
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': cacheControl,
    },
  });
}

function parseJson(text, fallback) {
  if (text === null || text === undefined) return fallback;
  try {
    return JSON.parse(text);
  } catch {
    return fallback;
  }
}

/** Map a D1 row to a shared/catalog/schema.json `$defs.artwork` object. */
export function rowToArtwork(row) {
  const loc = parseJson(row.depicted_location_json, null);
  return {
    id: row.id,
    title: row.title,
    artist: row.artist,
    year: row.year,
    medium: row.medium,
    source_institution: row.source_institution,
    institution_slug: row.institution_slug,
    license: row.license,
    attribution_text: row.attribution_text,
    source_url: row.source_url,
    categories: parseJson(row.categories_json, []),
    tags: parseJson(row.tags_json, []),
    aspect_class: row.aspect_class,
    width: Number(row.width),
    height: Number(row.height),
    dominant_hex: row.dominant_hex,
    mood: row.mood,
    depicted_location: loc && typeof loc === 'object' && typeof loc.en === 'string' ? loc : null,
    image_url: row.image_url,
    thumb_url: row.thumb_url,
  };
}

function parseRingInt(searchParams, name) {
  const raw = searchParams.get(name);
  if (raw === null || raw === '') return null;
  if (!INT_PATTERN.test(raw)) throw new ApiError(400, `${name} must be an integer in [0, 2147483647]`);
  const value = Number(raw);
  if (value >= RING_SIZE) throw new ApiError(400, `${name} must be an integer in [0, 2147483647]`);
  return value;
}

export function randomSeed() {
  const buf = new Uint32Array(1);
  crypto.getRandomValues(buf);
  return buf[0] & 0x7fffffff;
}

/** Validate `/api/feed` query params. Throws ApiError(400) on anything malformed. */
export function parseFeedParams(searchParams) {
  const feed = (searchParams.get('feed') || 'for_you').trim();
  let kind;
  let slugs = [];
  if (feed === 'for_you' || feed === 'new_to_you') {
    kind = 'all';
  } else if (feed.startsWith('cat:') || feed.startsWith('cats:')) {
    const list = feed.slice(feed.indexOf(':') + 1).split(',').map((s) => s.trim()).filter(Boolean);
    slugs = [...new Set(list)];
    if (slugs.length === 0) throw new ApiError(400, 'category feed needs at least one slug');
    if (feed.startsWith('cat:') && slugs.length !== 1) throw new ApiError(400, 'cat: takes one slug');
    for (const s of slugs) {
      if (!CATEGORY_SLUGS.has(s)) throw new ApiError(400, `unknown category: ${s}`);
    }
    kind = slugs.length === 1 ? 'cat' : 'cats';
  } else if (feed.startsWith('inst:')) {
    const slug = feed.slice(5).trim();
    if (!INSTITUTION_SLUGS.has(slug)) throw new ApiError(400, `unknown institution: ${slug}`);
    kind = 'inst';
    slugs = [slug];
  } else if (feed.startsWith('exh:')) {
    const slug = feed.slice(4).trim();
    const exh = getExhibition(slug);
    if (!exh) throw new ApiError(400, `unknown exhibition: ${slug}`);
    kind = 'exh';
    slugs = exh.categories.slice();
  } else if (feed.startsWith('mood:')) {
    const m = feed.slice(5).trim().toLowerCase();
    if (!MOOD_SLUGS.has(m)) throw new ApiError(400, `unknown mood: ${m}`);
    kind = 'mood';
    slugs = [m];
  } else if (feed.startsWith('artist:')) {
    const artistName = feed.slice(7).trim();
    if (!artistName || artistName.length > 140) {
      throw new ApiError(400, 'artist name must be 1..140 characters');
    }
    kind = 'artist';
    slugs = [artistName];
  } else {
    throw new ApiError(400, `unsupported feed: ${feed}`);
  }

  let limit = DEFAULT_LIMIT;
  const rawLimit = searchParams.get('limit');
  if (rawLimit !== null && rawLimit !== '') {
    if (!INT_PATTERN.test(rawLimit)) throw new ApiError(400, 'limit must be an integer in [1, 120]');
    limit = Number(rawLimit);
    if (limit < 1 || limit > MAX_LIMIT) throw new ApiError(400, 'limit must be an integer in [1, 120]');
  }

  const rawAspect = (searchParams.get('aspect') || '').trim().toLowerCase();
  let aspect = null;
  if (rawAspect && rawAspect !== 'all') {
    if (!ASPECT_CLASSES.has(rawAspect)) {
      throw new ApiError(400, `unsupported aspect: ${rawAspect}`);
    }
    aspect = rawAspect;
  }

  const rawMedia = (searchParams.get('media') || '').trim().toLowerCase();
  let media = null;
  if (rawMedia && rawMedia !== 'all') {
    if (!MEDIA_TYPES.has(rawMedia)) {
      throw new ApiError(400, `unsupported media: ${rawMedia}`);
    }
    media = rawMedia;
  }

  const rawMood = (searchParams.get('mood') || '').trim().toLowerCase();
  let mood = null;
  if (rawMood && rawMood !== 'all') {
    if (!MOOD_SLUGS.has(rawMood)) {
      throw new ApiError(400, `unsupported mood: ${rawMood}`);
    }
    mood = rawMood;
  }
  const exhibition = kind === 'exh' ? getExhibition(feed.slice(4).trim()) : null;

  const cursor = parseRingInt(searchParams, 'cursor');
  const seed = parseRingInt(searchParams, 'seed');
  const explicit = cursor !== null || seed !== null;
  const resolvedSeed = seed !== null ? seed : cursor !== null ? cursor : randomSeed();
  const start = cursor !== null ? cursor : resolvedSeed;
  return { feed, kind, slugs, aspect, media, mood, exhibition, limit, start, seed: resolvedSeed, explicit };
}

/**
 * Build the per-slice statements for one half of the ring.
 * `forward` = rand_key >= start; otherwise the wrap-around half rand_key < start.
 */
function sliceStatements(db, params, forward, limit) {
  const op = forward ? '>=' : '<';
  const { kind, slugs, aspect, media, mood, exhibition, start } = params;

  if (kind === 'all' || kind === 'inst' || kind === 'mood' || kind === 'artist') {
    const conds = [];
    const binds = [];
    if (kind === 'inst') {
      conds.push(`institution_slug = ?${binds.length + 1}`);
      binds.push(slugs[0]);
    } else if (kind === 'mood') {
      conds.push(`mood = ?${binds.length + 1}`);
      binds.push(slugs[0]);
    } else if (kind === 'artist') {
      conds.push(`artist = ?${binds.length + 1} COLLATE NOCASE`);
      binds.push(slugs[0]);
    }
    if (aspect) {
      conds.push(`aspect_class = ?${binds.length + 1}`);
      binds.push(aspect);
    }
    if (media) {
      conds.push(`media_type = ?${binds.length + 1}`);
      binds.push(media);
    }
    if (mood && kind !== 'mood') {
      conds.push(`mood = ?${binds.length + 1}`);
      binds.push(mood);
    }
    conds.push(`rand_key ${op} ?${binds.length + 1}`);
    binds.push(start);
    const limitIdx = binds.length + 1;
    binds.push(limit);
    return [
      db
        .prepare(`SELECT ${COLS} FROM artworks WHERE ${conds.join(' AND ')} ORDER BY rand_key LIMIT ?${limitIdx}`)
        .bind(...binds),
    ];
  }

  // cat / cats / exh: one indexed range per category slug, merged by caller.
  const exhMoods =
    exhibition && Array.isArray(exhibition.moods) && exhibition.moods.length > 0 && !mood
      ? exhibition.moods
      : null;

  return slugs.map((slug) => {
    const conds = ['c.category_slug = ?1'];
    const binds = [slug];
    if (aspect) {
      conds.push(`a.aspect_class = ?${binds.length + 1}`);
      binds.push(aspect);
    }
    if (media) {
      conds.push(`a.media_type = ?${binds.length + 1}`);
      binds.push(media);
    }
    if (mood) {
      conds.push(`a.mood = ?${binds.length + 1}`);
      binds.push(mood);
    } else if (exhMoods) {
      const mPh = exhMoods.map((_, i) => `?${binds.length + i + 1}`).join(', ');
      conds.push(`a.mood IN (${mPh})`);
      binds.push(...exhMoods);
    }
    conds.push(`c.rand_key ${op} ?${binds.length + 1}`);
    binds.push(start);
    const limitIdx = binds.length + 1;
    binds.push(limit);
    return db
      .prepare(
        `SELECT ${A_COLS} FROM artwork_categories c JOIN artworks a ON a.id = c.artwork_id
         WHERE ${conds.join(' AND ')} ORDER BY c.rand_key LIMIT ?${limitIdx}`
      )
      .bind(...binds);
  });
}

function mergeSlices(results, limit, seenIds) {
  const rows = [];
  for (const r of results) rows.push(...(r.results || []));
  rows.sort((a, b) => a.rand_key - b.rand_key);
  const out = [];
  for (const row of rows) {
    if (out.length >= limit) break;
    if (seenIds.has(row.id)) continue;
    seenIds.add(row.id);
    out.push(row);
  }
  return out;
}

const META_SQL = 'SELECT key, value_json FROM catalog_meta';
const FEED_META_SQL = "SELECT key, value_json FROM catalog_meta WHERE key IN ('version', 'total_count')";

function metaFromRows(rows) {
  const meta = {};
  for (const row of rows || []) meta[row.key] = parseJson(row.value_json, null);
  const counts = (v) => (v && typeof v === 'object' && !Array.isArray(v) ? v : {});
  return {
    version: Number.isInteger(meta.version) && meta.version >= 1 ? meta.version : 1,
    generated_at: typeof meta.generated_at === 'string' ? meta.generated_at : '',
    total_count: Number.isInteger(meta.total_count) ? meta.total_count : 0,
    counts_by_category: counts(meta.counts_by_category),
    counts_by_institution: counts(meta.counts_by_institution),
    counts_by_aspect: counts(meta.counts_by_aspect),
    counts_by_media: counts(meta.counts_by_media),
  };
}

async function handleFeed(db, url) {
  const params = parseFeedParams(url.searchParams);
  const forward = sliceStatements(db, params, true, params.limit);
  const [metaResult, ...forwardResults] = await db.batch([db.prepare(FEED_META_SQL), ...forward]);
  const seenIds = new Set();
  const rows = mergeSlices(forwardResults, params.limit, seenIds);

  if (rows.length < params.limit && params.start > 0) {
    const remaining = params.limit - rows.length;
    const wrapResults = await db.batch(sliceStatements(db, params, false, remaining));
    rows.push(...mergeSlices(wrapResults, remaining, seenIds));
  }

  const meta = metaFromRows(metaResult.results);
  const nextCursor = rows.length > 0 ? (rows[rows.length - 1].rand_key + 1) % RING_SIZE : params.start;
  return json(
    {
      version: meta.version,
      total_count: meta.total_count,
      feed: params.feed,
      seed: params.seed,
      next_cursor: nextCursor,
      artworks: rows.map(rowToArtwork),
    },
    200,
    params.explicit ? 'public, max-age=300, stale-while-revalidate=600' : 'no-store'
  );
}

async function handleManifest(db) {
  const { results } = await db.prepare(META_SQL).all();
  return json({ api_version: API_VERSION, ...metaFromRows(results) }, 200, 'public, max-age=900, stale-while-revalidate=3600');
}

async function handleArtworks(db, url) {
  const raw = (url.searchParams.get('ids') || '').split(',').map((s) => s.trim()).filter(Boolean);
  const ids = [...new Set(raw)];
  if (ids.length === 0) throw new ApiError(400, 'ids is required');
  if (ids.length > MAX_IDS) throw new ApiError(400, `at most ${MAX_IDS} ids per request`);
  for (const id of ids) {
    if (!ID_PATTERN.test(id)) throw new ApiError(400, `invalid id: ${id}`);
  }
  const placeholders = ids.map((_, i) => `?${i + 1}`).join(', ');
  const { results } = await db
    .prepare(`SELECT ${COLS} FROM artworks WHERE id IN (${placeholders})`)
    .bind(...ids)
    .all();
  const byId = new Map((results || []).map((r) => [r.id, r]));
  const artworks = ids.filter((id) => byId.has(id)).map((id) => rowToArtwork(byId.get(id)));
  return json({ artworks }, 200, 'public, max-age=900, stale-while-revalidate=3600');
}

async function handleExhibitions() {
  const featured = getWeeklyExhibitionSlug();
  return json(
    {
      api_version: API_VERSION,
      featured_weekly: featured,
      exhibitions: EXHIBITIONS,
    },
    200,
    'public, max-age=900, stale-while-revalidate=3600'
  );
}

async function handleSearch(db, url) {
  const sp = url.searchParams;
  const q = (sp.get('q') || '').trim().slice(0, 120);
  const rawAspect = (sp.get('aspect') || '').trim().toLowerCase();
  const rawMedia = (sp.get('media') || '').trim().toLowerCase();
  const rawMood = (sp.get('mood') || '').trim().toLowerCase();
  const rawCategory = (sp.get('category') || '').trim();
  const rawInstitution = (sp.get('institution') || '').trim();
  const rawArtist = (sp.get('artist') || '').trim().slice(0, 140);

  let aspect = null;
  if (rawAspect && rawAspect !== 'all') {
    if (!ASPECT_CLASSES.has(rawAspect)) throw new ApiError(400, `unsupported aspect: ${rawAspect}`);
    aspect = rawAspect;
  }
  let media = null;
  if (rawMedia && rawMedia !== 'all') {
    if (!MEDIA_TYPES.has(rawMedia)) throw new ApiError(400, `unsupported media: ${rawMedia}`);
    media = rawMedia;
  }
  let mood = null;
  if (rawMood && rawMood !== 'all') {
    if (!MOOD_SLUGS.has(rawMood)) throw new ApiError(400, `unsupported mood: ${rawMood}`);
    mood = rawMood;
  }
  let category = null;
  if (rawCategory && rawCategory !== 'all') {
    if (!CATEGORY_SLUGS.has(rawCategory)) throw new ApiError(400, `unknown category: ${rawCategory}`);
    category = rawCategory;
  }
  let institution = null;
  if (rawInstitution && rawInstitution !== 'all') {
    if (!INSTITUTION_SLUGS.has(rawInstitution)) {
      throw new ApiError(400, `unknown institution: ${rawInstitution}`);
    }
    institution = rawInstitution;
  }

  let limit = 24;
  const rawLimit = sp.get('limit');
  if (rawLimit !== null && rawLimit !== '') {
    if (!INT_PATTERN.test(rawLimit)) throw new ApiError(400, `limit must be an integer in [1, ${MAX_SEARCH_LIMIT}]`);
    limit = Number(rawLimit);
    if (limit < 1 || limit > MAX_SEARCH_LIMIT) {
      throw new ApiError(400, `limit must be an integer in [1, ${MAX_SEARCH_LIMIT}]`);
    }
  }

  let offset = 0;
  const rawOffset = sp.get('offset');
  if (rawOffset !== null && rawOffset !== '') {
    if (!INT_PATTERN.test(rawOffset)) throw new ApiError(400, 'offset must be a non-negative integer');
    offset = Math.min(Number(rawOffset), 5000);
  }

  const conds = [];
  const binds = [];
  let fromClause = 'FROM artworks a';
  if (category) {
    fromClause = 'FROM artwork_categories c JOIN artworks a ON a.id = c.artwork_id';
    conds.push(`c.category_slug = ?${binds.length + 1}`);
    binds.push(category);
  }
  if (aspect) {
    conds.push(`a.aspect_class = ?${binds.length + 1}`);
    binds.push(aspect);
  }
  if (media) {
    conds.push(`a.media_type = ?${binds.length + 1}`);
    binds.push(media);
  }
  if (mood) {
    conds.push(`a.mood = ?${binds.length + 1}`);
    binds.push(mood);
  }
  if (institution) {
    conds.push(`a.institution_slug = ?${binds.length + 1}`);
    binds.push(institution);
  }
  if (rawArtist) {
    conds.push(`a.artist = ?${binds.length + 1} COLLATE NOCASE`);
    binds.push(rawArtist);
  }
  if (q) {
    const like = `%${q.replace(/[%_]/g, '')}%`;
    const p = binds.length + 1;
    conds.push(
      `(a.title LIKE ?${p} COLLATE NOCASE OR a.artist LIKE ?${p} COLLATE NOCASE OR a.source_institution LIKE ?${p} COLLATE NOCASE OR a.tags_json LIKE ?${p} COLLATE NOCASE OR IFNULL(a.depicted_location_json, '') LIKE ?${p} COLLATE NOCASE)`
    );
    binds.push(like);
  }

  const whereClause = conds.length > 0 ? `WHERE ${conds.join(' AND ')}` : '';
  const limitIdx = binds.length + 1;
  const offsetIdx = binds.length + 2;
  binds.push(limit + 1, offset);

  const { results } = await db
    .prepare(`SELECT ${A_COLS} ${fromClause} ${whereClause} ORDER BY a.rand_key LIMIT ?${limitIdx} OFFSET ?${offsetIdx}`)
    .bind(...binds)
    .all();

  const rows = results || [];
  const hasMore = rows.length > limit;
  const page = hasMore ? rows.slice(0, limit) : rows;

  return json(
    {
      api_version: API_VERSION,
      query: q,
      offset,
      has_more: hasMore,
      artworks: page.map(rowToArtwork),
    },
    200,
    'public, max-age=180, stale-while-revalidate=600'
  );
}

/** Entry point for every `/api/*` request. Never throws. */
export async function handleApiRequest(request, env, url) {
  if (request.method === 'OPTIONS') {
    return new Response(null, { status: 204, headers: CORS_HEADERS });
  }
  if (request.method !== 'GET' && request.method !== 'HEAD') {
    return json({ error: 'method not allowed' }, 405, 'no-store');
  }
  const db = env && env.DB;
  if (!db) return json({ error: 'catalog database unavailable' }, 503, 'no-store');

  try {
    switch (url.pathname.replace(/\/+$/, '')) {
      case '/api/feed':
        return await handleFeed(db, url);
      case '/api/manifest':
        return await handleManifest(db);
      case '/api/artworks':
        return await handleArtworks(db, url);
      case '/api/exhibitions':
        return await handleExhibitions();
      case '/api/search':
        return await handleSearch(db, url);
      default:
        return json({ error: 'not found' }, 404, 'no-store');
    }
  } catch (err) {
    if (err instanceof ApiError) return json({ error: err.message }, err.status, 'no-store');
    console.error('api error', err);
    return json({ error: 'catalog temporarily unavailable' }, 503, 'no-store');
  }
}
