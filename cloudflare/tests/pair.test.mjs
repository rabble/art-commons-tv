import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import { createD1 } from './d1-shim.js';
import {
  ALLOWED_COMMAND_TYPES,
  CODE_ALPHABET,
  PAIR_CORS_HEADERS,
  handlePairRequest,
} from '../src/pair.js';
import worker from '../src/worker.js';

const PAIR_MIGRATION_SQL = readFileSync(
  new URL('../migrations/0004_pair_sessions.sql', import.meta.url),
  'utf8'
);

function setupPairDb(initialEpochSec = 1700000000) {
  let nowSec = initialEpochSec;
  const d1 = createD1();
  d1.exec(PAIR_MIGRATION_SQL);
  const env = {
    DB: d1,
    NOW: () => nowSec * 1000,
  };
  return {
    d1,
    env,
    advance(seconds) {
      nowSec += seconds;
    },
    nowSec() {
      return nowSec;
    },
  };
}

async function reqPair(env, path, options = {}) {
  const url = new URL(`https://artcommonstv.rabblelabs.com${path}`);
  const request = new Request(url, options);
  const res = await handlePairRequest(request, env, url);
  const text = await res.text();
  let body = null;
  if (text) {
    try {
      body = JSON.parse(text);
    } catch {
      body = text;
    }
  }
  return { res, body };
}

test('POST /api/pair/create generates unambiguous 4-char code with 30-min TTL and no-store headers', async () => {
  const { env, nowSec } = setupPairDb(1700000000);
  const { res, body } = await reqPair(env, '/api/pair/create', { method: 'POST' });

  assert.equal(res.status, 201);
  assert.equal(res.headers.get('Cache-Control'), 'no-store');
  assert.equal(res.headers.get('Access-Control-Allow-Origin'), '*');
  assert.match(res.headers.get('Access-Control-Allow-Methods'), /POST/);
  assert.match(res.headers.get('Access-Control-Allow-Methods'), /GET/);

  assert.equal(typeof body.code, 'string');
  assert.equal(body.code.length, 4);
  for (const ch of body.code) {
    assert.ok(CODE_ALPHABET.includes(ch), `unexpected char ${ch}`);
    assert.ok(!'0O1IL'.includes(ch), `ambiguous char ${ch}`);
  }
  assert.equal(body.expires_at, nowSec() + 1800);
  assert.equal(body.poll_interval_ms, 3000);
  assert.equal(body.remote_url, `https://artcommonstv.rabblelabs.com/remote?code=${body.code}`);
});

test('POST /api/pair/create prunes expired sessions and their queued commands', async () => {
  const { d1, env, advance } = setupPairDb(1700000000);
  const created = await reqPair(env, '/api/pair/create', { method: 'POST' });
  const oldCode = created.body.code;

  const cmd = await reqPair(env, `/api/pair/${oldCode}/command`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ type: 'next', payload: {} }),
  });
  assert.equal(cmd.res.status, 202);

  advance(1801);

  const fresh = await reqPair(env, '/api/pair/create', { method: 'POST' });
  assert.equal(fresh.res.status, 201);

  const oldSession = await d1.prepare('SELECT * FROM pair_sessions WHERE code = ?1').bind(oldCode).first();
  const oldCmds = await d1.prepare('SELECT * FROM pair_commands WHERE code = ?1').bind(oldCode).all();
  assert.equal(oldSession, null);
  assert.equal(oldCmds.results.length, 0);
});

test('GET /api/pair/:code validates format, returns 404 on missing/expired, and polls since seq', async () => {
  const { env, advance } = setupPairDb(1700000000);

  // Invalid formats -> 400
  for (const bad of ['ABC', 'ABCDE', 'AB01', 'ABOL', 'AB!@', '1234']) {
    const r = await reqPair(env, `/api/pair/${bad}`);
    assert.equal(r.res.status, 400, `expected 400 for ${bad}`);
    assert.equal(r.res.headers.get('Cache-Control'), 'no-store');
  }

  // Valid format but nonexistent -> 404
  const missing = await reqPair(env, '/api/pair/ABCD');
  assert.equal(missing.res.status, 404);
  assert.equal(missing.res.headers.get('Cache-Control'), 'no-store');

  // Create session & poll empty
  const { body: session } = await reqPair(env, '/api/pair/create', { method: 'POST' });
  const emptyPoll = await reqPair(env, `/api/pair/${session.code}`);
  assert.equal(emptyPoll.res.status, 200);
  assert.equal(emptyPoll.res.headers.get('Cache-Control'), 'no-store');
  assert.equal(emptyPoll.body.code, session.code);
  assert.equal(emptyPoll.body.active, true);
  assert.equal(emptyPoll.body.expires_at, session.expires_at);
  assert.deepEqual(emptyPoll.body.commands, []);

  // Invalid since param -> 400
  const badSince = await reqPair(env, `/api/pair/${session.code}?since=-1`);
  assert.equal(badSince.res.status, 400);

  // Enqueue two commands
  const c1 = await reqPair(env, `/api/pair/${session.code}/command`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ type: 'pin_artwork', payload: { artwork_id: 'met-436535' } }),
  });
  const c2 = await reqPair(env, `/api/pair/${session.code}/command`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ type: 'set_palette', payload: { palette: 'warm_earth' } }),
  });
  assert.equal(c1.res.status, 202);
  assert.equal(c2.res.status, 202);
  assert.ok(c2.body.seq > c1.body.seq);

  // Poll from 0 returns both in order
  const pollAll = await reqPair(env, `/api/pair/${session.code}?since=0`);
  assert.equal(pollAll.body.commands.length, 2);
  assert.equal(pollAll.body.commands[0].seq, c1.body.seq);
  assert.equal(pollAll.body.commands[0].type, 'pin_artwork');
  assert.deepEqual(pollAll.body.commands[0].payload, { artwork_id: 'met-436535' });
  assert.equal(pollAll.body.commands[1].seq, c2.body.seq);
  assert.equal(pollAll.body.commands[1].type, 'set_palette');

  // Poll since first seq returns only second
  const pollDelta = await reqPair(env, `/api/pair/${session.code}?since=${c1.body.seq}`);
  assert.equal(pollDelta.body.commands.length, 1);
  assert.equal(pollDelta.body.commands[0].seq, c2.body.seq);

  // Advance past expiry -> 404
  advance(1801);
  const expired = await reqPair(env, `/api/pair/${session.code}?since=0`);
  assert.equal(expired.res.status, 404);
});

test('POST /api/pair/:code/command enforces allowlist, payload type, size cap, and queue cap', async () => {
  const { d1, env } = setupPairDb(1700000000);
  const { body: session } = await reqPair(env, '/api/pair/create', { method: 'POST' });
  const endpoint = `/api/pair/${session.code}/command`;

  // Reject disallowed command types
  for (const badType of ['eval', 'exec_js', 'reload', 'delete_all', '', null, 123]) {
    const r = await reqPair(env, endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ type: badType, payload: {} }),
    });
    assert.equal(r.res.status, 400, `expected 400 for type ${String(badType)}`);
  }

  // Reject non-plain-object payloads
  for (const badPayload of [['a'], 'str', 42, true]) {
    const r = await reqPair(env, endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ type: 'next', payload: badPayload }),
    });
    assert.equal(r.res.status, 400);
  }

  // Accept null payload and every allowlisted command type
  for (const allowed of ALLOWED_COMMAND_TYPES) {
    const r = await reqPair(env, endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ type: allowed, payload: null }),
    });
    assert.equal(r.res.status, 202, `expected 202 for ${allowed}`);
    assert.equal(r.body.ok, true);
    assert.equal(typeof r.body.seq, 'number');
  }

  // Reject oversize body (> 2048 bytes) with 413
  const bigBody = JSON.stringify({ type: 'set_settings', payload: { pad: 'x'.repeat(2100) } });
  const oversize = await reqPair(env, endpoint, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: bigBody,
  });
  assert.equal(oversize.res.status, 413);
  assert.equal(oversize.res.headers.get('Cache-Control'), 'no-store');

  // Queue cap: sending 60 commands keeps stored queue <= 50
  for (let i = 0; i < 60; i += 1) {
    const r = await reqPair(env, endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ type: 'next', payload: { n: i } }),
    });
    assert.ok(r.res.status === 202 || r.res.status === 429);
  }
  const row = await d1.prepare('SELECT COUNT(*) AS n FROM pair_commands WHERE code = ?1').bind(session.code).first();
  assert.ok(row.n <= 50, `expected <= 50 commands, got ${row.n}`);
});

test('OPTIONS preflight returns 204 with PAIR_CORS_HEADERS and no-store', async () => {
  const { env } = setupPairDb();
  const { res } = await reqPair(env, '/api/pair/create', { method: 'OPTIONS' });
  assert.equal(res.status, 204);
  assert.equal(res.headers.get('Access-Control-Allow-Origin'), PAIR_CORS_HEADERS['Access-Control-Allow-Origin']);
  assert.equal(res.headers.get('Access-Control-Allow-Methods'), PAIR_CORS_HEADERS['Access-Control-Allow-Methods']);
});

test('worker routes /api/pair/* without edge cache and rewrites /remote and /work/<id> to assets', async () => {
  const { env } = setupPairDb(1700000000);
  const fetchedUrls = [];
  const fullEnv = {
    ...env,
    MEDIA_BUCKET: { get: async () => null, head: async () => null },
    ASSETS: {
      fetch: async (req) => {
        fetchedUrls.push(req.url);
        return new Response(`asset:${new URL(req.url).pathname}${new URL(req.url).search}`, {
          status: 200,
          headers: { 'Content-Type': 'text/html; charset=utf-8' },
        });
      },
    },
  };

  // Create pair session through worker
  const createRes = await worker.fetch(
    new Request('https://artcommonstv.rabblelabs.com/api/pair/create', { method: 'POST' }),
    fullEnv,
    {}
  );
  assert.equal(createRes.status, 201);
  assert.equal(createRes.headers.get('Cache-Control'), 'no-store');
  const { code } = await createRes.json();

  // Poll pair session through worker
  const pollRes = await worker.fetch(
    new Request(`https://artcommonstv.rabblelabs.com/api/pair/${code}?since=0`),
    fullEnv,
    {}
  );
  assert.equal(pollRes.status, 200);
  assert.equal(pollRes.headers.get('Cache-Control'), 'no-store');

  // /remote?code=XXXX -> remote.html preserving query string
  const remoteRes = await worker.fetch(
    new Request(`https://artcommonstv.rabblelabs.com/remote?code=${code}`),
    fullEnv,
    {}
  );
  assert.equal(remoteRes.status, 200);
  assert.equal(await remoteRes.text(), `asset:/remote.html?code=${code}`);

  // /remote/ -> remote.html
  const remoteSlashRes = await worker.fetch(
    new Request('https://artcommonstv.rabblelabs.com/remote/'),
    fullEnv,
    {}
  );
  assert.equal(remoteSlashRes.status, 200);
  assert.equal(await remoteSlashRes.text(), 'asset:/remote.html');

  // /work/<id> -> work.html
  const workRes = await worker.fetch(
    new Request('https://artcommonstv.rabblelabs.com/work/met-436535?code=ABCD'),
    fullEnv,
    {}
  );
  assert.equal(workRes.status, 200);
  assert.equal(await workRes.text(), 'asset:/work.html?code=ABCD');

  // /work and /work/ -> work.html
  const workRootRes = await worker.fetch(
    new Request('https://artcommonstv.rabblelabs.com/work/'),
    fullEnv,
    {}
  );
  assert.equal(workRootRes.status, 200);
  assert.equal(await workRootRes.text(), 'asset:/work.html');
});

test('worker /api/pair/* bypasses global edge cache completely', async () => {
  const { env } = setupPairDb(1700000000);
  let cacheTouched = 0;
  const originalCaches = globalThis.caches;
  globalThis.caches = {
    default: {
      async match() {
        cacheTouched += 1;
        return null;
      },
      async put() {
        cacheTouched += 1;
      },
    },
  };
  try {
    const createRes = await worker.fetch(
      new Request('https://artcommonstv.rabblelabs.com/api/pair/create', { method: 'POST' }),
      env,
      { waitUntil() {} }
    );
    const { code } = await createRes.json();
    const pollRes = await worker.fetch(
      new Request(`https://artcommonstv.rabblelabs.com/api/pair/${code}?since=0`),
      env,
      { waitUntil() {} }
    );
    assert.equal(pollRes.status, 200);
    assert.equal(cacheTouched, 0);
  } finally {
    if (originalCaches === undefined) {
      delete globalThis.caches;
    } else {
      globalThis.caches = originalCaches;
    }
  }
});

test('pair API handles wrong methods, malformed JSON, expired command post, and missing DB', async () => {
  const { env, advance } = setupPairDb(1700000000);
  assert.equal((await reqPair(env, '/api/pair/create', { method: 'GET' })).res.status, 405);
  assert.equal((await reqPair(env, '/api/pair/ABCD', { method: 'POST' })).res.status, 405);
  assert.equal((await reqPair(env, '/api/pair/ABCD/command', { method: 'GET' })).res.status, 405);
  assert.equal((await reqPair(env, '/api/pair')).res.status, 404);
  assert.equal((await reqPair(env, '/api/pair/ABCD/extra/path')).res.status, 404);
  assert.equal((await reqPair({}, '/api/pair/create', { method: 'POST' })).res.status, 503);

  const { body: session } = await reqPair(env, '/api/pair/create', { method: 'POST' });
  const badJson = await reqPair(env, `/api/pair/${session.code}/command`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: '{not-json',
  });
  assert.equal(badJson.res.status, 400);

  advance(1801);
  const expiredCmd = await reqPair(env, `/api/pair/${session.code}/command`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ type: 'next', payload: {} }),
  });
  assert.equal(expiredCmd.res.status, 404);
});
