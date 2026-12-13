/**
 * Art Commons TV catalog API over Cloudflare D1.
 *
 * Every feed query is an indexed range scan on `rand_key` with a LIMIT, so a page reads
 * roughly `limit` rows (x number of slugs for `cats:`), never the whole table.
 * See docs/superpowers/specs/2026-12-06-cloudflare-100k-scale-design.md §5.2 and §7.
 */

import {
  EXHIBITIONS,
  PALETTE_SLUGS,
  PALETTE_SET,
  classifyPalette,
  getExhibition,
  getWeeklyExhibitionSlug,
  matchesExhibition,
} from './exhibitions.js';

export { EXHIBITIONS, PALETTE_SLUGS, classifyPalette, getWeeklyExhibitionSlug };

export const RING_SIZE = 2147483648; // rand_key ∈ [0, 2^31)
export const DEFAULT_LIMIT = 60;
export const MAX_LIMIT = 120;
export const MAX_IDS = 50;
export const DEFAULT_SEARCH_LIMIT = 24;
export const MAX_SEARCH_LIMIT = 48;
export const MAX_SEARCH_QUERY_LENGTH = 100;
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
const ARTWORK_COLUMNS_WITH_PALETTE = [...ARTWORK_COLUMNS, 'palette'];
const COLS = ARTWORK_COLUMNS.join(', ');
const A_COLS = ARTWORK_COLUMNS.map((c) => `a.${c}`).join(', ');
const COLS_PAL = ARTWORK_COLUMNS_WITH_PALETTE.join(', ');
const A_COLS_PAL = ARTWORK_COLUMNS_WITH_PALETTE.map((c) => `a.${c}`).join(', ');

// Cache per-D1-instance schema capability so unmigrated DBs never crash and migrated DBs pay 0 overhead.
const dbHasPaletteColumn = new WeakMap();

function isMissingPaletteColumnError(err) {
  const msg = String((err && err.message) || err || '').toLowerCase();
  return msg.includes('no such column') && msg.includes('palette');
}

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

/** Map a D1 row to a shared/catalog/schema.json `$defs.artwork` object plus deterministic `palette`. */
export function rowToArtwork(row) {
  const loc = parseJson(row.depicted_location_json, null);
  const palette = row.palette && PALETTE_SET.has(row.palette)
    ? row.palette
    : classifyPalette(row.dominant_hex);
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
    palette,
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
  let feedExhibition = null;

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
    feedExhibition = exh;
    slugs = (exh.filter && Array.isArray(exh.filter.categories) ? exh.filter.categories : []).slice();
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

  const rawPalette = (searchParams.get('palette') || '').trim().toLowerCase();
  let palette = null;
  if (rawPalette && rawPalette !== 'all') {
    if (!PALETTE_SET.has(rawPalette)) {
      throw new ApiError(400, `unknown palette: ${rawPalette}`);
    }
    palette = rawPalette;
  }

  const rawExhibition = (searchParams.get('exhibition') || '').trim().toLowerCase();
  let exhibition = feedExhibition;
  if (rawExhibition) {
    const paramExh = getExhibition(rawExhibition);
    if (!paramExh) {
      throw new ApiError(400, `unknown exhibition: ${rawExhibition}`);
    }
    exhibition = paramExh;
  }

  const cursor = parseRingInt(searchParams, 'cursor');
  const seed = parseRingInt(searchParams, 'seed');
  const explicit = cursor !== null || seed !== null;
  const resolvedSeed = seed !== null ? seed : cursor !== null ? cursor : randomSeed();
  const start = cursor !== null ? cursor : resolvedSeed;
  return {
    feed,
    kind,
    slugs,
    aspect,
    media,
    mood,
    palette,
    exhibition,
    limit,
    start,
    seed: resolvedSeed,
    explicit,
  };
}

function resolveEffectiveFilters(params) {
  const exhFilter = params.exhibition ? params.exhibition.filter : null;

  let effectiveAspect = params.aspect;
  if (exhFilter && exhFilter.aspect) {
    if (effectiveAspect && effectiveAspect !== exhFilter.aspect) {
      return { impossible: true };
    }
    effectiveAspect = exhFilter.aspect;
  }

  let effectiveMood = params.kind === 'mood' ? params.slugs[0] : params.mood;
  if (params.kind === 'mood' && params.mood && params.mood !== params.slugs[0]) {
    return { impossible: true };
  }

  const effectiveArtist = params.kind === 'artist' ? params.slugs[0] : null;
  const effectiveMedia = params.media;

  let effectiveCategories = null;
  if (params.kind === 'cat' || params.kind === 'cats') {
    effectiveCategories = params.slugs;
    if (exhFilter && Array.isArray(exhFilter.categories) && exhFilter.categories.length > 0) {
      const allowed = new Set(exhFilter.categories);
      effectiveCategories = effectiveCategories.filter((s) => allowed.has(s));
      if (effectiveCategories.length === 0) return { impossible: true };
    }
  } else if (exhFilter && Array.isArray(exhFilter.categories) && exhFilter.categories.length > 0) {
    effectiveCategories = exhFilter.categories;
  }

  let effectiveInstitutions = null;
  if (params.kind === 'inst') {
    effectiveInstitutions = [params.slugs[0]];
    if (exhFilter && Array.isArray(exhFilter.institutions) && exhFilter.institutions.length > 0) {
      if (!exhFilter.institutions.includes(params.slugs[0])) return { impossible: true };
    }
  } else if (exhFilter && Array.isArray(exhFilter.institutions) && exhFilter.institutions.length > 0) {
    effectiveInstitutions = exhFilter.institutions;
  }

  let effectivePalettes = null;
  if (params.palette && exhFilter && Array.isArray(exhFilter.palettes) && exhFilter.palettes.length > 0) {
    if (!exhFilter.palettes.includes(params.palette)) return { impossible: true };
    effectivePalettes = [params.palette];
  } else if (params.palette) {
    effectivePalettes = [params.palette];
  } else if (exhFilter && Array.isArray(exhFilter.palettes) && exhFilter.palettes.length > 0) {
    effectivePalettes = exhFilter.palettes;
  }

  const effectiveTags = exhFilter && Array.isArray(exhFilter.tags) && exhFilter.tags.length > 0
    ? exhFilter.tags
    : null;

  return {
    impossible: false,
    effectiveAspect,
    effectiveMedia,
    effectiveMood,
    effectiveArtist,
    effectiveCategories,
    effectiveInstitutions,
    effectivePalettes,
    effectiveTags,
  };
}

function appendInClause(clauses, bindings, column, values) {
  if (!values || values.length === 0) return;
  if (values.length === 1) {
    clauses.push(`${column} = ?${bindings.length + 1}`);
    bindings.push(values[0]);
    return;
  }
  const placeholders = values.map((_, idx) => `?${bindings.length + idx + 1}`).join(', ');
  clauses.push(`${column} IN (${placeholders})`);
  bindings.push(...values);
}

function appendCommonWorkFilters(clauses, bindings, filters, prefix) {
  if (filters.effectiveAspect) {
    clauses.push(`${prefix}aspect_class = ?${bindings.length + 1}`);
    bindings.push(filters.effectiveAspect);
  }
  if (filters.effectiveMedia) {
    clauses.push(`${prefix}media_type = ?${bindings.length + 1}`);
    bindings.push(filters.effectiveMedia);
  }
  if (filters.effectiveMood) {
    clauses.push(`${prefix}mood = ?${bindings.length + 1}`);
    bindings.push(filters.effectiveMood);
  }
  if (filters.effectiveArtist) {
    clauses.push(`${prefix}artist = ?${bindings.length + 1} COLLATE NOCASE`);
    bindings.push(filters.effectiveArtist);
  }
}

/**
 * Build the per-slice statements for one half of the ring.
 * `forward` = rand_key >= start; otherwise the wrap-around half rand_key < start.
 */
function buildFeedStatements(db, filters, start, forward, limit, { hasPalette, useSqlPalette }) {
  const op = forward ? '>=' : '<';
  const cols = hasPalette ? COLS_PAL : COLS;
  const aCols = hasPalette ? A_COLS_PAL : A_COLS;
  const {
    effectiveCategories,
    effectiveInstitutions,
    effectivePalettes,
  } = filters;

  if (effectiveCategories && effectiveCategories.length > 0) {
    return effectiveCategories.map((slug) => {
      const clauses = ['c.category_slug = ?1'];
      const bindings = [slug];
      appendInClause(clauses, bindings, 'a.institution_slug', effectiveInstitutions);
      appendCommonWorkFilters(clauses, bindings, filters, 'a.');
      if (useSqlPalette && effectivePalettes) {
        appendInClause(clauses, bindings, 'a.palette', effectivePalettes);
      }
      clauses.push(`c.rand_key ${op} ?${bindings.length + 1}`);
      bindings.push(start);
      const limitIdx = bindings.length + 1;
      bindings.push(limit);
      return db.prepare(
        `SELECT ${aCols} FROM artwork_categories c JOIN artworks a ON a.id = c.artwork_id
         WHERE ${clauses.join(' AND ')} ORDER BY c.rand_key LIMIT ?${limitIdx}`
      ).bind(...bindings);
    });
  }

  if (effectiveInstitutions && effectiveInstitutions.length > 0) {
    return effectiveInstitutions.map((inst) => {
      const clauses = ['institution_slug = ?1'];
      const bindings = [inst];
      appendCommonWorkFilters(clauses, bindings, filters, '');
      if (useSqlPalette && effectivePalettes) {
        appendInClause(clauses, bindings, 'palette', effectivePalettes);
      }
      clauses.push(`rand_key ${op} ?${bindings.length + 1}`);
      bindings.push(start);
      const limitIdx = bindings.length + 1;
      bindings.push(limit);
      return db.prepare(
        `SELECT ${cols} FROM artworks WHERE ${clauses.join(' AND ')} ORDER BY rand_key LIMIT ?${limitIdx}`
      ).bind(...bindings);
    });
  }

  if (useSqlPalette && effectivePalettes && effectivePalettes.length > 0) {
    return effectivePalettes.map((pal) => {
      const clauses = ['palette = ?1'];
      const bindings = [pal];
      appendCommonWorkFilters(clauses, bindings, filters, '');
      clauses.push(`rand_key ${op} ?${bindings.length + 1}`);
      bindings.push(start);
      const limitIdx = bindings.length + 1;
      bindings.push(limit);
      return db.prepare(
        `SELECT ${cols} FROM artworks WHERE ${clauses.join(' AND ')} ORDER BY rand_key LIMIT ?${limitIdx}`
      ).bind(...bindings);
    });
  }

  const clauses = [];
  const bindings = [];
  appendCommonWorkFilters(clauses, bindings, filters, '');
  clauses.push(`rand_key ${op} ?${bindings.length + 1}`);
  bindings.push(start);
  const limitIdx = bindings.length + 1;
  bindings.push(limit);
  return [
    db.prepare(
      `SELECT ${cols} FROM artworks WHERE ${clauses.join(' AND ')} ORDER BY rand_key LIMIT ?${limitIdx}`
    ).bind(...bindings),
  ];
}

function mergeSlices(results, limit, seenIds, predicate) {
  const rows = [];
  for (const r of results) rows.push(...(r.results || []));
  rows.sort((a, b) => a.rand_key - b.rand_key);
  const out = [];
  for (const row of rows) {
    if (out.length >= limit) break;
    if (seenIds.has(row.id)) continue;
    if (predicate) {
      const matched = predicate(row);
      if (!matched) continue;
      seenIds.add(row.id);
      out.push(matched === true ? row : matched);
    } else {
      seenIds.add(row.id);
      out.push(row);
    }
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
    counts_by_palette: counts(meta.counts_by_palette),
  };
}

function buildRowPredicate(params, filters, { checkPalette }) {
  if (!checkPalette && !filters.effectiveTags) return null;
  return (row) => {
    let resolvedRow = row;
    if (checkPalette && filters.effectivePalettes) {
      const computedPalette = classifyPalette(row.dominant_hex);
      if (!filters.effectivePalettes.includes(computedPalette)) return false;
      resolvedRow = { ...row, palette: computedPalette };
    }
    if (filters.effectiveTags && params.exhibition) {
      const art = rowToArtwork(resolvedRow);
      if (!matchesExhibition(art, params.exhibition)) return false;
    }
    return resolvedRow;
  };
}

async function runFeedPass(db, params, filters, { hasPalette, useSqlPalette }) {
  const checkPalette = !useSqlPalette && Boolean(filters.effectivePalettes);
  const needsJsFilter = checkPalette || Boolean(filters.effectiveTags);
  const fetchLimit = needsJsFilter ? Math.min(Math.max(params.limit * 8, 240), 1000) : params.limit;
  const predicate = buildRowPredicate(params, filters, { checkPalette });

  const forwardStmts = buildFeedStatements(db, filters, params.start, true, fetchLimit, {
    hasPalette,
    useSqlPalette,
  });
  const [metaResult, ...forwardResults] = await db.batch([db.prepare(FEED_META_SQL), ...forwardStmts]);
  const seenIds = new Set();
  const rows = mergeSlices(forwardResults, params.limit, seenIds, predicate);

  if (rows.length < params.limit && params.start > 0) {
    const remaining = params.limit - rows.length;
    const wrapLimit = needsJsFilter ? Math.min(Math.max(remaining * 8, 240), 1000) : remaining;
    const wrapStmts = buildFeedStatements(db, filters, params.start, false, wrapLimit, {
      hasPalette,
      useSqlPalette,
    });
    const wrapResults = await db.batch(wrapStmts);
    rows.push(...mergeSlices(wrapResults, remaining, seenIds, predicate));
  }

  return { metaResult, rows };
}

async function handleFeed(db, url) {
  const params = parseFeedParams(url.searchParams);
  const filters = resolveEffectiveFilters(params);
  const cacheControl = params.explicit
    ? 'public, max-age=300, stale-while-revalidate=600'
    : 'no-store';

  if (filters.impossible) {
    const metaResult = await db.prepare(FEED_META_SQL).all();
    const meta = metaFromRows(metaResult.results);
    const body = {
      version: meta.version,
      total_count: meta.total_count,
      feed: params.feed,
      seed: params.seed,
      next_cursor: params.start,
      artworks: [],
    };
    if (params.palette) body.palette = params.palette;
    if (params.exhibition) body.exhibition = params.exhibition.slug;
    return json(body, 200, cacheControl);
  }

  let hasPalette = dbHasPaletteColumn.get(db) !== false;
  let result;
  try {
    result = await runFeedPass(db, params, filters, {
      hasPalette,
      useSqlPalette: hasPalette,
    });
    if (hasPalette) dbHasPaletteColumn.set(db, true);
  } catch (err) {
    if (hasPalette && isMissingPaletteColumnError(err)) {
      dbHasPaletteColumn.set(db, false);
      hasPalette = false;
      result = await runFeedPass(db, params, filters, {
        hasPalette: false,
        useSqlPalette: false,
      });
    } else {
      throw err;
    }
  }

  // Graceful fallback if the migrated `palette` column exists but has not been backfilled yet.
  if (hasPalette && filters.effectivePalettes && result.rows.length === 0) {
    result = await runFeedPass(db, params, filters, {
      hasPalette: true,
      useSqlPalette: false,
    });
  }

  const meta = metaFromRows(result.metaResult.results);
  const { rows } = result;
  const nextCursor = rows.length > 0 ? (rows[rows.length - 1].rand_key + 1) % RING_SIZE : params.start;
  const body = {
    version: meta.version,
    total_count: meta.total_count,
    feed: params.feed,
    seed: params.seed,
    next_cursor: nextCursor,
    artworks: rows.map(rowToArtwork),
  };
  if (params.palette) body.palette = params.palette;
  if (params.exhibition) body.exhibition = params.exhibition.slug;
  return json(body, 200, cacheControl);
}

async function handleManifest(db) {
  const { results } = await db.prepare(META_SQL).all();
  const meta = metaFromRows(results);

  if (Object.keys(meta.counts_by_palette).length === 0 && dbHasPaletteColumn.get(db) !== false) {
    try {
      const grouped = await db
        .prepare('SELECT palette, COUNT(*) AS n FROM artworks GROUP BY palette')
        .all();
      dbHasPaletteColumn.set(db, true);
      const computed = {};
      for (const row of grouped.results || []) {
        if (row.palette && PALETTE_SET.has(row.palette)) {
          computed[row.palette] = Number(row.n);
        }
      }
      meta.counts_by_palette = computed;
    } catch (err) {
      if (isMissingPaletteColumnError(err)) {
        dbHasPaletteColumn.set(db, false);
      } else {
        throw err;
      }
    }
  }

  return json({ api_version: API_VERSION, ...meta }, 200, 'public, max-age=900, stale-while-revalidate=3600');
}

function handleExhibitions() {
  const featured = getWeeklyExhibitionSlug();
  return json(
    {
      api_version: API_VERSION,
      featured_weekly: featured,
      exhibitions: EXHIBITIONS,
    },
    200,
    'public, max-age=300'
  );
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
  let hasPalette = dbHasPaletteColumn.get(db) !== false;
  let results;
  try {
    ({ results } = await db
      .prepare(`SELECT ${hasPalette ? COLS_PAL : COLS} FROM artworks WHERE id IN (${placeholders})`)
      .bind(...ids)
      .all());
    if (hasPalette) dbHasPaletteColumn.set(db, true);
  } catch (err) {
    if (hasPalette && isMissingPaletteColumnError(err)) {
      dbHasPaletteColumn.set(db, false);
      ({ results } = await db
        .prepare(`SELECT ${COLS} FROM artworks WHERE id IN (${placeholders})`)
        .bind(...ids)
        .all());
    } else {
      throw err;
    }
  }
  const byId = new Map((results || []).map((r) => [r.id, r]));
  const artworks = ids.filter((id) => byId.has(id)).map((id) => rowToArtwork(byId.get(id)));
  return json({ artworks }, 200, 'public, max-age=900, stale-while-revalidate=3600');
}

function escapeLikePattern(query) {
  return query.replace(/[\\%_]/g, '\\$&');
}

function parseSearchParams(searchParams) {
  const q = (searchParams.get('q') || '').trim();
  if (q.length > MAX_SEARCH_QUERY_LENGTH) {
    throw new ApiError(400, `q must be at most ${MAX_SEARCH_QUERY_LENGTH} characters`);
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

  const rawPalette = (searchParams.get('palette') || '').trim().toLowerCase();
  let palette = null;
  if (rawPalette && rawPalette !== 'all') {
    if (!PALETTE_SET.has(rawPalette)) {
      throw new ApiError(400, `unknown palette: ${rawPalette}`);
    }
    palette = rawPalette;
  }

  const rawCategory = (searchParams.get('category') || '').trim().toLowerCase();
  let category = null;
  if (rawCategory && rawCategory !== 'all') {
    if (!CATEGORY_SLUGS.has(rawCategory)) {
      throw new ApiError(400, `unknown category: ${rawCategory}`);
    }
    category = rawCategory;
  }

  const rawInstitution = (searchParams.get('institution') || '').trim().toLowerCase();
  let institution = null;
  if (rawInstitution && rawInstitution !== 'all') {
    if (!INSTITUTION_SLUGS.has(rawInstitution)) {
      throw new ApiError(400, `unknown institution: ${rawInstitution}`);
    }
    institution = rawInstitution;
  }

  const artist = (searchParams.get('artist') || '').trim().slice(0, 140) || null;

  let limit = DEFAULT_SEARCH_LIMIT;
  const rawLimit = searchParams.get('limit');
  if (rawLimit !== null && rawLimit !== '') {
    if (!INT_PATTERN.test(rawLimit)) {
      throw new ApiError(400, `limit must be an integer in [1, ${MAX_SEARCH_LIMIT}]`);
    }
    const parsed = Number(rawLimit);
    if (parsed < 1) {
      throw new ApiError(400, `limit must be an integer in [1, ${MAX_SEARCH_LIMIT}]`);
    }
    limit = Math.min(parsed, MAX_SEARCH_LIMIT);
  }

  let offset = 0;
  const rawOffset = searchParams.get('offset');
  if (rawOffset !== null && rawOffset !== '') {
    if (!INT_PATTERN.test(rawOffset)) {
      throw new ApiError(400, 'offset must be a non-negative integer');
    }
    offset = Math.min(Number(rawOffset), 5000);
  }

  return { q, aspect, media, mood, palette, category, institution, artist, limit, offset };
}

async function runSearchQuery(db, params, { hasPalette, useSqlPalette }) {
  const aCols = hasPalette ? A_COLS_PAL : A_COLS;
  const clauses = [];
  const bindings = [];

  let fromSql = 'FROM artworks a';
  if (params.category) {
    fromSql = 'FROM artwork_categories c JOIN artworks a ON a.id = c.artwork_id';
    clauses.push(`c.category_slug = ?${bindings.length + 1}`);
    bindings.push(params.category);
  }
  if (params.aspect) {
    clauses.push(`a.aspect_class = ?${bindings.length + 1}`);
    bindings.push(params.aspect);
  }
  if (params.media) {
    clauses.push(`a.media_type = ?${bindings.length + 1}`);
    bindings.push(params.media);
  }
  if (params.mood) {
    clauses.push(`a.mood = ?${bindings.length + 1}`);
    bindings.push(params.mood);
  }
  if (params.institution) {
    clauses.push(`a.institution_slug = ?${bindings.length + 1}`);
    bindings.push(params.institution);
  }
  if (params.artist) {
    clauses.push(`a.artist = ?${bindings.length + 1} COLLATE NOCASE`);
    bindings.push(params.artist);
  }
  if (useSqlPalette && params.palette) {
    clauses.push(`a.palette = ?${bindings.length + 1}`);
    bindings.push(params.palette);
  }
  if (params.q) {
    const pattern = `%${escapeLikePattern(params.q.toLowerCase())}%`;
    const p1 = bindings.length + 1;
    const p2 = bindings.length + 2;
    const p3 = bindings.length + 3;
    const p4 = bindings.length + 4;
    const p5 = bindings.length + 5;
    clauses.push(
      `(LOWER(a.title) LIKE ?${p1} ESCAPE '\\' OR LOWER(a.artist) LIKE ?${p2} ESCAPE '\\' `
      + `OR LOWER(a.source_institution) LIKE ?${p3} ESCAPE '\\' OR LOWER(a.tags_json) LIKE ?${p4} ESCAPE '\\' `
      + `OR LOWER(IFNULL(a.depicted_location_json, '')) LIKE ?${p5} ESCAPE '\\')`
    );
    bindings.push(pattern, pattern, pattern, pattern, pattern);
  }

  const checkPaletteInJs = !useSqlPalette && Boolean(params.palette);
  const sqlLimit = checkPaletteInJs ? Math.min(params.limit * 8, 384) : params.limit + 1;
  const whereSql = clauses.length > 0 ? `WHERE ${clauses.join(' AND ')}` : '';
  const limitIdx = bindings.length + 1;
  const offsetIdx = bindings.length + 2;
  bindings.push(sqlLimit, params.offset);

  const { results } = await db
    .prepare(`SELECT ${aCols} ${fromSql} ${whereSql} ORDER BY a.rand_key LIMIT ?${limitIdx} OFFSET ?${offsetIdx}`)
    .bind(...bindings)
    .all();

  const rows = [];
  for (const row of results || []) {
    if (rows.length > params.limit) break;
    if (checkPaletteInJs) {
      const computed = classifyPalette(row.dominant_hex);
      if (computed !== params.palette) continue;
      rows.push({ ...row, palette: computed });
    } else {
      rows.push(row);
    }
  }
  const hasMore = rows.length > params.limit;
  return { rows: hasMore ? rows.slice(0, params.limit) : rows, hasMore };
}

async function handleSearch(db, url) {
  const params = parseSearchParams(url.searchParams);
  let hasPalette = dbHasPaletteColumn.get(db) !== false;
  let result;
  try {
    result = await runSearchQuery(db, params, {
      hasPalette,
      useSqlPalette: hasPalette,
    });
    if (hasPalette) dbHasPaletteColumn.set(db, true);
  } catch (err) {
    if (hasPalette && isMissingPaletteColumnError(err)) {
      dbHasPaletteColumn.set(db, false);
      hasPalette = false;
      result = await runSearchQuery(db, params, {
        hasPalette: false,
        useSqlPalette: false,
      });
    } else {
      throw err;
    }
  }

  if (hasPalette && params.palette && result.rows.length === 0) {
    result = await runSearchQuery(db, params, {
      hasPalette: true,
      useSqlPalette: false,
    });
  }

  const artworks = result.rows.map(rowToArtwork);
  return json(
    {
      api_version: API_VERSION,
      query: params.q,
      offset: params.offset,
      has_more: result.hasMore,
      count: artworks.length,
      artworks,
    },
    200,
    'public, max-age=120'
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

  const path = url.pathname.replace(/\/+$/, '');
  if (path === '/api/exhibitions') {
    return handleExhibitions();
  }

  const db = env && env.DB;
  if (!db) return json({ error: 'catalog database unavailable' }, 503, 'no-store');

  try {
    switch (path) {
      case '/api/feed':
        return await handleFeed(db, url);
      case '/api/manifest':
        return await handleManifest(db);
      case '/api/artworks':
        return await handleArtworks(db, url);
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
