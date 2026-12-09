'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const CommonsRemotePair = require('../js/remote-pair.js');

function createFakeTimers() {
  let nextId = 1;
  const timers = new Map();
  return {
    setTimeout(fn, delay) {
      const id = nextId++;
      timers.set(id, { fn, delay });
      return id;
    },
    clearTimeout(id) {
      timers.delete(id);
    },
    count() {
      return timers.size;
    },
    lastDelay() {
      const entries = Array.from(timers.values());
      return entries.length > 0 ? entries[entries.length - 1].delay : null;
    },
    flushNext() {
      const iter = timers.entries().next();
      if (iter.done) return false;
      const [id, entry] = iter.value;
      timers.delete(id);
      entry.fn();
      return true;
    },
  };
}

function createFakeDocument(initiallyHidden = false) {
  const listeners = new Set();
  const doc = {
    hidden: initiallyHidden,
    addEventListener(type, fn) {
      if (type === 'visibilitychange') listeners.add(fn);
    },
    removeEventListener(type, fn) {
      if (type === 'visibilitychange') listeners.delete(fn);
    },
    listenerCount() {
      return listeners.size;
    },
    setHidden(val) {
      doc.hidden = val;
      for (const fn of Array.from(listeners)) fn();
    },
  };
  return doc;
}

function jsonResponse(status, body) {
  return {
    ok: status >= 200 && status < 300,
    status,
    async json() {
      return body;
    },
  };
}

test('createSession creates a pairing session and initializes state', async () => {
  const calls = [];
  const client = CommonsRemotePair.createClient({
    fetch: async (url, init) => {
      calls.push({ url, method: init.method });
      return jsonResponse(201, {
        code: 'K7MP',
        expires_at: 1700001800,
        poll_interval_ms: 3000,
        remote_url: 'https://artcommonstv.rabblelabs.com/remote?code=K7MP',
      });
    },
    now: () => 1700000000 * 1000,
    document: createFakeDocument(false),
  });

  const state = await client.createSession('https://artcommonstv.rabblelabs.com/');
  assert.equal(calls.length, 1);
  assert.equal(calls[0].url, 'https://artcommonstv.rabblelabs.com/api/pair/create');
  assert.equal(calls[0].method, 'POST');
  assert.equal(state.status, 'active');
  assert.equal(state.code, 'K7MP');
  assert.equal(state.expiresAt, 1700001800);
  assert.equal(state.pollIntervalMs, 3000);
  assert.equal(state.lastSeq, 0);
  assert.equal(state.remoteUrl, 'https://artcommonstv.rabblelabs.com/remote?code=K7MP');
});

test('startPolling polls with since=<lastSeq>, deduplicates commands, advances lastSeq, and filters unknown types', async () => {
  const timers = createFakeTimers();
  const doc = createFakeDocument(false);
  const pollUrls = [];
  let pollStep = 0;

  const client = CommonsRemotePair.createClient({
    fetch: async (url) => {
      if (url.endsWith('/api/pair/create')) {
        return jsonResponse(201, {
          code: 'ABCD',
          expires_at: 1700001800,
          poll_interval_ms: 3000,
          remote_url: 'https://artcommonstv.rabblelabs.com/remote?code=ABCD',
        });
      }
      pollUrls.push(url);
      pollStep += 1;
      if (pollStep === 1) {
        return jsonResponse(200, {
          code: 'ABCD',
          active: true,
          expires_at: 1700001800,
          commands: [
            { seq: 1, type: 'pin_artwork', payload: { artwork_id: 'met-436535' }, created_at: 1700000010 },
            { seq: 2, type: 'evil_cmd', payload: {}, created_at: 1700000011 },
            { seq: 3, type: 'next', payload: {}, created_at: 1700000012 },
          ],
        });
      }
      // Second poll repeats seq 3 (must be deduped) and adds seq 4
      return jsonResponse(200, {
        code: 'ABCD',
        active: true,
        expires_at: 1700001800,
        commands: [
          { seq: 3, type: 'next', payload: {}, created_at: 1700000012 },
          { seq: 4, type: 'set_palette', payload: { palette: 'deep_blues' }, created_at: 1700000015 },
        ],
      });
    },
    setTimeout: timers.setTimeout,
    clearTimeout: timers.clearTimeout,
    now: () => 1700000000 * 1000,
    document: doc,
  });

  await client.createSession('https://artcommonstv.rabblelabs.com');
  const received = [];
  client.startPolling((cmd) => received.push(cmd));

  assert.equal(timers.lastDelay(), 3000);
  timers.flushNext();
  await new Promise((r) => setImmediate(r));

  assert.equal(pollUrls[0], 'https://artcommonstv.rabblelabs.com/api/pair/ABCD?since=0');
  assert.equal(received.length, 2);
  assert.equal(received[0].type, 'pin_artwork');
  assert.equal(received[1].type, 'next');
  assert.equal(client.getState().lastSeq, 3);

  timers.flushNext();
  await new Promise((r) => setImmediate(r));

  assert.equal(pollUrls[1], 'https://artcommonstv.rabblelabs.com/api/pair/ABCD?since=3');
  assert.equal(received.length, 3);
  assert.equal(received[2].seq, 4);
  assert.equal(received[2].type, 'set_palette');
  assert.equal(client.getState().lastSeq, 4);

  client.stop();
  assert.equal(timers.count(), 0);
  assert.equal(doc.listenerCount(), 0);
  assert.equal(client.getState().status, 'stopped');
});

test('polling stops automatically on 404 and notifies state listener', async () => {
  const timers = createFakeTimers();
  const doc = createFakeDocument(false);
  const states = [];

  const client = CommonsRemotePair.createClient({
    fetch: async (url) => {
      if (url.endsWith('/api/pair/create')) {
        return jsonResponse(201, {
          code: 'WXYZ',
          expires_at: 1700001800,
          poll_interval_ms: 3000,
          remote_url: 'https://artcommonstv.rabblelabs.com/remote?code=WXYZ',
        });
      }
      return jsonResponse(404, { error: 'expired' });
    },
    setTimeout: timers.setTimeout,
    clearTimeout: timers.clearTimeout,
    now: () => 1700000000 * 1000,
    document: doc,
  });

  await client.createSession('https://artcommonstv.rabblelabs.com');
  client.startPolling(() => {}, (s) => states.push(s.status));

  timers.flushNext();
  await new Promise((r) => setImmediate(r));

  assert.equal(client.getState().status, 'expired');
  assert.equal(timers.count(), 0);
  assert.equal(doc.listenerCount(), 0);
  assert.ok(states.includes('expired'));
});

test('polling stops automatically when local clock passes expiresAt', async () => {
  const timers = createFakeTimers();
  const doc = createFakeDocument(false);
  let nowSec = 1700000000;
  let pollFetches = 0;

  const client = CommonsRemotePair.createClient({
    fetch: async (url) => {
      if (url.endsWith('/api/pair/create')) {
        return jsonResponse(201, {
          code: 'EFGH',
          expires_at: 1700001800,
          poll_interval_ms: 3000,
          remote_url: 'https://artcommonstv.rabblelabs.com/remote?code=EFGH',
        });
      }
      pollFetches += 1;
      return jsonResponse(200, { code: 'EFGH', active: true, expires_at: 1700001800, commands: [] });
    },
    setTimeout: timers.setTimeout,
    clearTimeout: timers.clearTimeout,
    now: () => nowSec * 1000,
    document: doc,
  });

  await client.createSession('https://artcommonstv.rabblelabs.com');
  client.startPolling(() => {});

  nowSec = 1700001805;
  timers.flushNext();
  await new Promise((r) => setImmediate(r));

  assert.equal(pollFetches, 0);
  assert.equal(client.getState().status, 'expired');
  assert.equal(timers.count(), 0);
  assert.equal(doc.listenerCount(), 0);
});

test('document.hidden pauses polling and visibility restore resumes polling', async () => {
  const timers = createFakeTimers();
  const doc = createFakeDocument(false);
  let pollCount = 0;

  const client = CommonsRemotePair.createClient({
    fetch: async (url) => {
      if (url.endsWith('/api/pair/create')) {
        return jsonResponse(201, {
          code: 'MNPR',
          expires_at: 1700001800,
          poll_interval_ms: 3000,
          remote_url: 'https://artcommonstv.rabblelabs.com/remote?code=MNPR',
        });
      }
      pollCount += 1;
      return jsonResponse(200, { code: 'MNPR', active: true, expires_at: 1700001800, commands: [] });
    },
    setTimeout: timers.setTimeout,
    clearTimeout: timers.clearTimeout,
    now: () => 1700000000 * 1000,
    document: doc,
  });

  await client.createSession('https://artcommonstv.rabblelabs.com');
  const states = [];
  client.startPolling(() => {}, (s) => states.push(s.status));
  assert.equal(timers.count(), 1);

  // Hide document -> timer cleared, state paused
  doc.setHidden(true);
  assert.equal(timers.count(), 0);
  assert.equal(client.getState().status, 'paused');

  // Show document -> resumes immediately with a poll and reschedules timer
  doc.setHidden(false);
  await new Promise((r) => setImmediate(r));
  assert.equal(client.getState().status, 'active');
  assert.equal(pollCount, 1);
  assert.equal(timers.count(), 1);

  client.stop();
});

test('top-level CommonsRemotePair exposes createSession, startPolling, stop, getState', () => {
  assert.equal(typeof CommonsRemotePair.createSession, 'function');
  assert.equal(typeof CommonsRemotePair.startPolling, 'function');
  assert.equal(typeof CommonsRemotePair.stop, 'function');
  assert.equal(typeof CommonsRemotePair.getState, 'function');
  assert.equal(CommonsRemotePair.getState().status, 'idle');
});
