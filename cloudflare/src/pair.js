/**
 * Accountless Phone-to-TV Pairing API over Cloudflare D1.
 *
 * Ephemeral 4-character pairing codes (30-minute TTL, zero PII, no accounts).
 * Routes:
 *   POST /api/pair/create          -> create a new pairing session
 *   GET  /api/pair/:code?since=seq -> poll queued commands for an active session
 *   POST /api/pair/:code/command   -> enqueue an allowlisted remote command
 */

export const CODE_ALPHABET = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789';
export const CODE_LENGTH = 4;
export const CODE_PATTERN = /^[A-HJ-KM-NP-Z2-9]{4}$/;
export const SESSION_TTL_SECONDS = 1800; // 30 minutes
export const POLL_INTERVAL_MS = 3000;
export const MAX_BODY_BYTES = 2048;
export const MAX_COMMANDS_PER_SESSION = 50;
export const REMOTE_BASE_URL = 'https://artcommonstv.rabblelabs.com/remote?code=';

export const ALLOWED_COMMAND_TYPES = new Set([
  'pin_artwork',
  'unpin',
  'set_feed',
  'set_exhibition',
  'set_palette',
  'set_category',
  'set_settings',
  'next',
  'prev',
]);

export const PAIR_CORS_HEADERS = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
  'Access-Control-Allow-Headers': 'Content-Type',
  'Access-Control-Max-Age': '86400',
};

const SINCE_PATTERN = /^\d{1,12}$/;
const MAX_CODE_ATTEMPTS = 12;

function nowSeconds(env) {
  const ms = env && typeof env.NOW === 'function' ? env.NOW() : Date.now();
  return Math.floor(ms / 1000);
}

function pairJson(payload, status) {
  return new Response(JSON.stringify(payload), {
    status,
    headers: {
      ...PAIR_CORS_HEADERS,
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'no-store',
    },
  });
}

function isPlainObject(value) {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}

function safeParseJson(text) {
  if (typeof text !== 'string') return null;
  try {
    const parsed = JSON.parse(text);
    return parsed === null || isPlainObject(parsed) ? parsed : null;
  } catch {
    return null;
  }
}

/** Generate an unbiased 4-character code from CODE_ALPHABET using crypto.getRandomValues. */
export function generatePairCode() {
  const alphabetLen = CODE_ALPHABET.length; // 31
  const maxValid = Math.floor(256 / alphabetLen) * alphabetLen; // 248
  const chars = [];
  const buf = new Uint8Array(16);
  while (chars.length < CODE_LENGTH) {
    crypto.getRandomValues(buf);
    for (let i = 0; i < buf.length && chars.length < CODE_LENGTH; i += 1) {
      if (buf[i] < maxValid) {
        chars.push(CODE_ALPHABET[buf[i] % alphabetLen]);
      }
    }
  }
  return chars.join('');
}

async function pruneExpiredSessions(db, nowSec) {
  await db
    .prepare('DELETE FROM pair_commands WHERE code IN (SELECT code FROM pair_sessions WHERE expires_at <= ?1)')
    .bind(nowSec)
    .run();
  await db
    .prepare('DELETE FROM pair_sessions WHERE expires_at <= ?1')
    .bind(nowSec)
    .run();
}

async function handleCreate(db, env) {
  const nowSec = nowSeconds(env);
  await pruneExpiredSessions(db, nowSec);
  const expiresAt = nowSec + SESSION_TTL_SECONDS;

  for (let attempt = 0; attempt < MAX_CODE_ATTEMPTS; attempt += 1) {
    const code = generatePairCode();
    const res = await db
      .prepare('INSERT OR IGNORE INTO pair_sessions (code, created_at, expires_at) VALUES (?1, ?2, ?3)')
      .bind(code, nowSec, expiresAt)
      .run();
    const changes = res && res.meta ? res.meta.changes : 0;
    if (changes === 1) {
      return pairJson(
        {
          code,
          expires_at: expiresAt,
          poll_interval_ms: POLL_INTERVAL_MS,
          remote_url: `${REMOTE_BASE_URL}${code}`,
        },
        201
      );
    }
  }

  return pairJson({ error: 'could not allocate pairing code' }, 503);
}

async function handlePoll(db, env, rawCode, url) {
  const code = rawCode.toUpperCase();
  if (!CODE_PATTERN.test(code)) {
    return pairJson({ error: 'invalid pairing code' }, 400);
  }

  const rawSince = url.searchParams.get('since');
  let since = 0;
  if (rawSince !== null && rawSince !== '') {
    if (!SINCE_PATTERN.test(rawSince)) {
      return pairJson({ error: 'since must be a non-negative integer' }, 400);
    }
    since = Number(rawSince);
  }

  const nowSec = nowSeconds(env);
  const session = await db
    .prepare('SELECT code, created_at, expires_at FROM pair_sessions WHERE code = ?1')
    .bind(code)
    .first();

  if (!session || Number(session.expires_at) <= nowSec) {
    if (session) {
      await db.prepare('DELETE FROM pair_commands WHERE code = ?1').bind(code).run();
      await db.prepare('DELETE FROM pair_sessions WHERE code = ?1').bind(code).run();
    }
    return pairJson({ error: 'pairing session not found or expired' }, 404);
  }

  const { results } = await db
    .prepare(
      'SELECT seq, type, payload_json, created_at FROM pair_commands WHERE code = ?1 AND seq > ?2 ORDER BY seq ASC LIMIT ?3'
    )
    .bind(code, since, MAX_COMMANDS_PER_SESSION)
    .all();

  const commands = (results || []).map((row) => ({
    seq: Number(row.seq),
    type: row.type,
    payload: safeParseJson(row.payload_json),
    created_at: Number(row.created_at),
  }));

  return pairJson(
    {
      code: session.code,
      active: true,
      expires_at: Number(session.expires_at),
      commands,
    },
    200
  );
}

async function handleCommand(request, db, env, rawCode) {
  const code = rawCode.toUpperCase();
  if (!CODE_PATTERN.test(code)) {
    return pairJson({ error: 'invalid pairing code' }, 400);
  }

  const contentLength = request.headers.get('Content-Length');
  if (contentLength !== null && /^\d+$/.test(contentLength) && Number(contentLength) > MAX_BODY_BYTES) {
    return pairJson({ error: 'payload too large' }, 413);
  }

  const rawBuffer = await request.arrayBuffer();
  if (rawBuffer.byteLength > MAX_BODY_BYTES) {
    return pairJson({ error: 'payload too large' }, 413);
  }

  let body;
  try {
    const text = new TextDecoder().decode(rawBuffer);
    body = JSON.parse(text);
  } catch {
    return pairJson({ error: 'invalid json body' }, 400);
  }

  if (!isPlainObject(body)) {
    return pairJson({ error: 'body must be a JSON object' }, 400);
  }

  if (typeof body.type !== 'string' || !ALLOWED_COMMAND_TYPES.has(body.type)) {
    return pairJson({ error: 'unsupported command type' }, 400);
  }

  const payload = body.payload === undefined ? null : body.payload;
  if (payload !== null && !isPlainObject(payload)) {
    return pairJson({ error: 'payload must be a plain object or null' }, 400);
  }

  const nowSec = nowSeconds(env);
  const session = await db
    .prepare('SELECT code, expires_at FROM pair_sessions WHERE code = ?1')
    .bind(code)
    .first();

  if (!session || Number(session.expires_at) <= nowSec) {
    if (session) {
      await db.prepare('DELETE FROM pair_commands WHERE code = ?1').bind(code).run();
      await db.prepare('DELETE FROM pair_sessions WHERE code = ?1').bind(code).run();
    }
    return pairJson({ error: 'pairing session not found or expired' }, 404);
  }

  // Keep queue bounded to MAX_COMMANDS_PER_SESSION by pruning oldest entries before insert.
  await db
    .prepare(
      `DELETE FROM pair_commands
       WHERE code = ?1 AND seq NOT IN (
         SELECT seq FROM pair_commands WHERE code = ?1 ORDER BY seq DESC LIMIT ?2
       )`
    )
    .bind(code, MAX_COMMANDS_PER_SESSION - 1)
    .run();

  const inserted = await db
    .prepare(
      'INSERT INTO pair_commands (code, type, payload_json, created_at) VALUES (?1, ?2, ?3, ?4) RETURNING seq'
    )
    .bind(code, body.type, JSON.stringify(payload), nowSec)
    .first();

  const seq = inserted ? Number(inserted.seq) : 0;
  return pairJson({ ok: true, seq }, 202);
}

/** Entry point for `/api/pair` and `/api/pair/*`. Never cached at edge. Never throws. */
export async function handlePairRequest(request, env, url) {
  if (request.method === 'OPTIONS') {
    return new Response(null, {
      status: 204,
      headers: {
        ...PAIR_CORS_HEADERS,
        'Cache-Control': 'no-store',
      },
    });
  }

  const db = env && env.DB;
  if (!db) {
    return pairJson({ error: 'pairing database unavailable' }, 503);
  }

  try {
    const pathname = url.pathname.replace(/\/+$/, '');
    if (pathname === '/api/pair/create') {
      if (request.method !== 'POST') {
        return pairJson({ error: 'method not allowed' }, 405);
      }
      return await handleCreate(db, env);
    }

    const parts = pathname.split('/').filter(Boolean);
    // Expected: ['api', 'pair', ':code'] or ['api', 'pair', ':code', 'command']
    if (parts.length === 3 && parts[0] === 'api' && parts[1] === 'pair') {
      if (request.method !== 'GET') {
        return pairJson({ error: 'method not allowed' }, 405);
      }
      return await handlePoll(db, env, parts[2], url);
    }

    if (parts.length === 4 && parts[0] === 'api' && parts[1] === 'pair' && parts[3] === 'command') {
      if (request.method !== 'POST') {
        return pairJson({ error: 'method not allowed' }, 405);
      }
      return await handleCommand(request, db, env, parts[2]);
    }

    return pairJson({ error: 'not found' }, 404);
  } catch (err) {
    console.error('pair api error', err);
    return pairJson({ error: 'pairing service temporarily unavailable' }, 503);
  }
}
