/* ES2019 UMD TV-side accountless phone remote pairing client. */
(function (root, factory) {
  'use strict';
  var api = factory(root);
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  }
  if (root) {
    root.CommonsRemotePair = api;
  }
})(typeof window !== 'undefined' ? window : globalThis, function (root) {
  'use strict';

  var DEFAULT_POLL_INTERVAL_MS = 3000;
  var MIN_POLL_INTERVAL_MS = 1000;
  var ALLOWED_COMMAND_TYPES = {
    pin_artwork: true,
    unpin: true,
    set_feed: true,
    set_exhibition: true,
    set_palette: true,
    set_category: true,
    set_settings: true,
    next: true,
    prev: true
  };

  function normalizeBase(base) {
    if (typeof base !== 'string') return '';
    return base.trim().replace(/\/+$/, '');
  }

  function isPlainObject(value) {
    return !!value && typeof value === 'object' && !Array.isArray(value);
  }

  function resolveFetch(deps) {
    if (deps && typeof deps.fetch === 'function') return deps.fetch;
    if (root && typeof root.fetch === 'function') return root.fetch.bind(root);
    if (typeof fetch === 'function') return fetch;
    return null;
  }

  function resolveDocument(deps) {
    if (deps && deps.document !== undefined) return deps.document;
    if (root && root.document) return root.document;
    if (typeof document !== 'undefined') return document;
    return null;
  }

  function createClient(deps) {
    var options = deps || {};
    var setTimer = typeof options.setTimeout === 'function' ? options.setTimeout : setTimeout;
    var clearTimer = typeof options.clearTimeout === 'function' ? options.clearTimeout : clearTimeout;
    var nowFn = typeof options.now === 'function' ? options.now : function () { return Date.now(); };

    var state = {
      status: 'idle',
      code: null,
      remoteUrl: null,
      expiresAt: null,
      pollIntervalMs: DEFAULT_POLL_INTERVAL_MS,
      lastSeq: 0,
      apiBase: '',
      error: null
    };

    var generation = 0;
    var pollTimerId = null;
    var polling = false;
    var inFlight = false;
    var commandHandler = null;
    var stateHandler = null;
    var visibilityDoc = null;
    var visibilityListener = null;

    function snapshot() {
      return {
        status: state.status,
        code: state.code,
        remoteUrl: state.remoteUrl,
        expiresAt: state.expiresAt,
        pollIntervalMs: state.pollIntervalMs,
        lastSeq: state.lastSeq,
        apiBase: state.apiBase,
        error: state.error
      };
    }

    function emitState() {
      if (typeof stateHandler !== 'function') return;
      try {
        stateHandler(snapshot());
      } catch (e) {
        // Never allow a listener exception to break the pairing lifecycle.
      }
    }

    function clearPendingTimer() {
      if (pollTimerId !== null) {
        clearTimer(pollTimerId);
        pollTimerId = null;
      }
    }

    function detachVisibility() {
      if (visibilityDoc && visibilityListener && typeof visibilityDoc.removeEventListener === 'function') {
        visibilityDoc.removeEventListener('visibilitychange', visibilityListener);
      }
      visibilityDoc = null;
      visibilityListener = null;
    }

    function isExpiredNow() {
      if (typeof state.expiresAt !== 'number' || !isFinite(state.expiresAt)) return false;
      return Math.floor(nowFn() / 1000) >= state.expiresAt;
    }

    function finishExpired() {
      generation += 1;
      polling = false;
      inFlight = false;
      clearPendingTimer();
      detachVisibility();
      state.status = 'expired';
      state.error = null;
      emitState();
    }

    function scheduleNext(delayMs) {
      clearPendingTimer();
      if (!polling) return;
      if (visibilityDoc && visibilityDoc.hidden) return;
      var gen = generation;
      var wait = typeof delayMs === 'number' && delayMs >= 0 ? delayMs : state.pollIntervalMs;
      pollTimerId = setTimer(function () {
        pollTimerId = null;
        if (gen !== generation || !polling) return;
        pollOnce();
      }, wait);
    }

    function pollOnce() {
      if (!polling || inFlight || !state.code) return Promise.resolve(snapshot());
      if (visibilityDoc && visibilityDoc.hidden) {
        if (state.status !== 'paused') {
          state.status = 'paused';
          emitState();
        }
        return Promise.resolve(snapshot());
      }
      if (isExpiredNow()) {
        finishExpired();
        return Promise.resolve(snapshot());
      }

      var fetchImpl = resolveFetch(options);
      if (!fetchImpl) {
        state.error = 'fetch unavailable';
        emitState();
        scheduleNext(state.pollIntervalMs);
        return Promise.resolve(snapshot());
      }

      var gen = generation;
      inFlight = true;
      var url = state.apiBase + '/api/pair/' + encodeURIComponent(state.code) + '?since=' + state.lastSeq;

      return Promise.resolve()
        .then(function () {
          return fetchImpl(url, { method: 'GET', cache: 'no-store' });
        })
        .then(function (res) {
          if (gen !== generation) return null;
          if (!res) throw new Error('empty response');
          if (res.status === 404 || res.status === 410) {
            finishExpired();
            return null;
          }
          if (!res.ok) {
            throw new Error('HTTP ' + res.status);
          }
          return res.json();
        })
        .then(function (data) {
          inFlight = false;
          if (gen !== generation || !polling || !data) return snapshot();

          if (data.active === false) {
            finishExpired();
            return snapshot();
          }

          if (typeof data.expires_at === 'number' && isFinite(data.expires_at)) {
            state.expiresAt = data.expires_at;
          }
          if (state.error !== null) {
            state.error = null;
          }

          var commands = Array.isArray(data.commands) ? data.commands : [];
          for (var i = 0; i < commands.length; i += 1) {
            var cmd = commands[i];
            if (!isPlainObject(cmd)) continue;
            var seq = Number(cmd.seq);
            if (!isFinite(seq) || seq <= state.lastSeq) continue;
            state.lastSeq = seq;
            if (typeof cmd.type !== 'string' || !ALLOWED_COMMAND_TYPES[cmd.type]) continue;
            if (typeof commandHandler === 'function') {
              try {
                commandHandler({
                  seq: seq,
                  type: cmd.type,
                  payload: cmd.payload === undefined ? null : cmd.payload,
                  created_at: cmd.created_at
                });
              } catch (e) {
                // Keep polling other commands even if a handler throws.
              }
            }
          }

          if (isExpiredNow()) {
            finishExpired();
            return snapshot();
          }

          if (polling && !(visibilityDoc && visibilityDoc.hidden)) {
            scheduleNext(state.pollIntervalMs);
          }
          return snapshot();
        })
        .catch(function (err) {
          inFlight = false;
          if (gen !== generation || !polling) return snapshot();
          state.error = err && err.message ? err.message : 'poll failed';
          emitState();
          if (isExpiredNow()) {
            finishExpired();
          } else if (polling && !(visibilityDoc && visibilityDoc.hidden)) {
            scheduleNext(state.pollIntervalMs);
          }
          return snapshot();
        });
    }

    function attachVisibility() {
      detachVisibility();
      var doc = resolveDocument(options);
      if (!doc || typeof doc.addEventListener !== 'function') return;
      visibilityDoc = doc;
      visibilityListener = function () {
        if (!polling) return;
        if (doc.hidden) {
          clearPendingTimer();
          if (state.status !== 'paused') {
            state.status = 'paused';
            emitState();
          }
        } else {
          if (isExpiredNow()) {
            finishExpired();
            return;
          }
          if (state.status !== 'active') {
            state.status = 'active';
            emitState();
          }
          if (!inFlight) {
            pollOnce();
          }
        }
      };
      doc.addEventListener('visibilitychange', visibilityListener);
    }

    function stop() {
      var prevHandler = stateHandler;
      generation += 1;
      polling = false;
      inFlight = false;
      clearPendingTimer();
      detachVisibility();
      commandHandler = null;
      stateHandler = null;
      state.status = 'stopped';
      state.error = null;
      if (typeof prevHandler === 'function') {
        try {
          prevHandler(snapshot());
        } catch (e) {
          // ignore
        }
      }
      return snapshot();
    }

    function createSession(apiBase) {
      generation += 1;
      var gen = generation;
      polling = false;
      inFlight = false;
      clearPendingTimer();
      detachVisibility();

      state.apiBase = normalizeBase(apiBase);
      state.status = 'creating';
      state.code = null;
      state.remoteUrl = null;
      state.expiresAt = null;
      state.pollIntervalMs = DEFAULT_POLL_INTERVAL_MS;
      state.lastSeq = 0;
      state.error = null;
      emitState();

      var fetchImpl = resolveFetch(options);
      if (!fetchImpl) {
        state.status = 'error';
        state.error = 'fetch unavailable';
        emitState();
        return Promise.reject(new Error('fetch unavailable'));
      }

      var url = state.apiBase + '/api/pair/create';
      return Promise.resolve()
        .then(function () {
          return fetchImpl(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
          });
        })
        .then(function (res) {
          if (gen !== generation) return null;
          if (!res || !res.ok) {
            throw new Error('pair create failed: HTTP ' + (res ? res.status : 'unknown'));
          }
          return res.json();
        })
        .then(function (data) {
          if (gen !== generation || !data) return snapshot();
          if (typeof data.code !== 'string' || !data.code) {
            throw new Error('invalid pairing response');
          }
          var interval = Number(data.poll_interval_ms);
          state.code = data.code;
          state.remoteUrl = typeof data.remote_url === 'string'
            ? data.remote_url
            : 'https://artcommonstv.rabblelabs.com/remote?code=' + encodeURIComponent(data.code);
          state.expiresAt = typeof data.expires_at === 'number' && isFinite(data.expires_at)
            ? data.expires_at
            : null;
          state.pollIntervalMs = isFinite(interval) && interval >= MIN_POLL_INTERVAL_MS
            ? interval
            : DEFAULT_POLL_INTERVAL_MS;
          state.lastSeq = 0;
          state.status = 'active';
          state.error = null;
          emitState();
          return snapshot();
        })
        .catch(function (err) {
          if (gen === generation) {
            state.status = 'error';
            state.error = err && err.message ? err.message : 'pair create failed';
            emitState();
          }
          throw err;
        });
    }

    function startPolling(onCommand, onStateChange) {
      commandHandler = typeof onCommand === 'function' ? onCommand : null;
      stateHandler = typeof onStateChange === 'function' ? onStateChange : null;

      if (!state.code) {
        return snapshot();
      }
      if (isExpiredNow()) {
        finishExpired();
        return snapshot();
      }

      generation += 1;
      polling = true;
      inFlight = false;
      clearPendingTimer();
      attachVisibility();

      if (visibilityDoc && visibilityDoc.hidden) {
        state.status = 'paused';
        emitState();
        return snapshot();
      }

      state.status = 'active';
      emitState();
      scheduleNext(state.pollIntervalMs);
      return snapshot();
    }

    return {
      createSession: createSession,
      startPolling: startPolling,
      stop: stop,
      getState: snapshot,
      pollOnce: pollOnce
    };
  }

  var defaultClient = createClient();

  return {
    DEFAULT_POLL_INTERVAL_MS: DEFAULT_POLL_INTERVAL_MS,
    ALLOWED_COMMAND_TYPES: Object.keys(ALLOWED_COMMAND_TYPES),
    createClient: createClient,
    createSession: defaultClient.createSession,
    startPolling: defaultClient.startPolling,
    stop: defaultClient.stop,
    getState: defaultClient.getState
  };
});
