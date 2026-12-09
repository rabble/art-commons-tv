/**
 * Art Commons TV catalog API over Cloudflare D1.
 *
 * Every feed query is an indexed range scan on `rand_key` with a LIMIT, so a page reads
 * roughly `limit` rows (x number of slugs for `cats:`), never the whole table.
 * See docs/superpowers/specs/2026-12-06-cloudflare-100k-scale-design.md §5.2 and §7.
 */

export const RING_SIZE = 2147483648; // rand_key ∈ [0, 2^31)
export const DEFAULT_LIMIT = 60;
export const MAX_LIMIT = 120;
export const MAX_IDS = 50;
export const API_VERSION = 2;

export const CATEGORY_SLUGS = new Set([
  'landscapes', 'national_parks', 'seascapes', 'skies_sunsets', 'night_nocturnes',
  'impressionism', 'ukiyo_e', 'east_asian_ink', 'south_asian', 'islamic_persian',
  'latin_american', 'african_oceanic', 'dutch_masters', 'renaissance',
  'architecture', 'botanical', 'wildlife', 'still_life', 'abstract_modern', 'portraits',
]);
export const INSTITUTION_SLUGS = new Set([
  'met', 'aic', 'cma', 'nga', 'rijksmuseum', 'nps', 'loc',
  'npm_taipei', 'palace_beijing', 'tnm_japan', 'nmk_korea', 'nm_delhi',
  'mia_doha', 'munal_mexico', 'pinacoteca_sp', 'mnba_argentina',
  'auckland_art', 'african_commons', 'smk_denmark',
  'vam_london', 'wikimedia_featured',
  'harvard_art', 'smithsonian', 'europeana', 'tepapa_nz',
]);

export const ASPECT_CLASSES = new Set(['widescreen', 'standard', 'portrait']);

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

  const cursor = parseRingInt(searchParams, 'cursor');
  const seed = parseRingInt(searchParams, 'seed');
  const explicit = cursor !== null || seed !== null;
  const resolvedSeed = seed !== null ? seed : cursor !== null ? cursor : randomSeed();
  const start = cursor !== null ? cursor : resolvedSeed;
  return { feed, kind, slugs, aspect, limit, start, seed: resolvedSeed, explicit };
}

/**
 * Build the per-slice statements for one half of the ring.
 * `forward` = rand_key >= start; otherwise the wrap-around half rand_key < start.
 */
function sliceStatements(db, params, forward, limit) {
  const op = forward ? '>=' : '<';
  const { kind, slugs, aspect, start } = params;
  if (kind === 'all') {
    if (aspect) {
      return [
        db.prepare(
          `SELECT ${COLS} FROM artworks WHERE aspect_class = ?1 AND rand_key ${op} ?2
           ORDER BY rand_key LIMIT ?3`
        ).bind(aspect, start, limit),
      ];
    }
    return [
      db.prepare(`SELECT ${COLS} FROM artworks WHERE rand_key ${op} ?1 ORDER BY rand_key LIMIT ?2`)
        .bind(start, limit),
    ];
  }
  if (kind === 'inst') {
    if (aspect) {
      return [
        db.prepare(
          `SELECT ${COLS} FROM artworks WHERE institution_slug = ?1 AND aspect_class = ?2 AND rand_key ${op} ?3
           ORDER BY rand_key LIMIT ?4`
        ).bind(slugs[0], aspect, start, limit),
      ];
    }
    return [
      db.prepare(
        `SELECT ${COLS} FROM artworks WHERE institution_slug = ?1 AND rand_key ${op} ?2
         ORDER BY rand_key LIMIT ?3`
      ).bind(slugs[0], start, limit),
    ];
  }
  // cat / cats: one indexed range per slug, each capped at `limit`; merged by the caller.
  if (aspect) {
    return slugs.map((slug) =>
      db.prepare(
        `SELECT ${A_COLS} FROM artwork_categories c JOIN artworks a ON a.id = c.artwork_id
         WHERE c.category_slug = ?1 AND a.aspect_class = ?2 AND c.rand_key ${op} ?3
         ORDER BY c.rand_key LIMIT ?4`
      ).bind(slug, aspect, start, limit)
    );
  }
  return slugs.map((slug) =>
    db.prepare(
      `SELECT ${A_COLS} FROM artwork_categories c JOIN artworks a ON a.id = c.artwork_id
       WHERE c.category_slug = ?1 AND c.rand_key ${op} ?2 ORDER BY c.rand_key LIMIT ?3`
    ).bind(slug, start, limit)
  );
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
      default:
        return json({ error: 'not found' }, 404, 'no-store');
    }
  } catch (err) {
    if (err instanceof ApiError) return json({ error: err.message }, err.status, 'no-store');
    console.error('api error', err);
    return json({ error: 'catalog temporarily unavailable' }, 503, 'no-store');
  }
}
