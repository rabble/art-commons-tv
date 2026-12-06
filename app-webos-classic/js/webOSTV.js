/* Apache-2.0 — Clean-room lightweight webOSTV.js bridge shim (ES2019). */
(function (root, factory) {
  'use strict';
  var bridge = factory(root);
  if (root && (typeof root.webOS === 'undefined' || root.webOS === null)) {
    root.webOS = bridge;
  }
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
      createWebOSBridge: factory,
      webOS: root && root.webOS ? root.webOS : bridge,
    };
  }
})(typeof window !== 'undefined' ? window : globalThis, function (root) {
  'use strict';

  function hasOwn(obj, key) {
    return Object.prototype.hasOwnProperty.call(obj, key);
  }

  function buildServiceUri(uri, method) {
    var base = typeof uri === 'string' ? uri.replace(/\/+$/, '') : '';
    var meth = typeof method === 'string' ? method.replace(/^\/+/, '') : '';
    if (!meth) {
      return base;
    }
    return base + '/' + meth;
  }

  function buildPayload(parameters, subscribe) {
    var payload = {};
    if (parameters && typeof parameters === 'object' && !Array.isArray(parameters)) {
      Object.keys(parameters).forEach(function (k) {
        payload[k] = parameters[k];
      });
    }
    if (typeof subscribe === 'boolean' && !hasOwn(payload, 'subscribe')) {
      payload.subscribe = subscribe;
    }
    return payload;
  }

  function platformBack() {
    try {
      if (root && root.PalmSystem && typeof root.PalmSystem.platformBack === 'function') {
        root.PalmSystem.platformBack();
        return;
      }
      if (root && typeof root.close === 'function') {
        root.close();
      }
    } catch (err) {
      // Ignore desktop browser window.close() restrictions
    }
  }

  function request(uri, options) {
    var opts = options && typeof options === 'object' ? options : {};
    var fullUri = buildServiceUri(uri, opts.method);
    var payload = buildPayload(opts.parameters, opts.subscribe);
    var BridgeCtor =
      root && typeof root.PalmServiceBridge === 'function'
        ? root.PalmServiceBridge
        : null;

    if (!BridgeCtor) {
      var unavailableErr = {
        returnValue: false,
        errorCode: -1,
        errorText: 'PalmServiceBridge unavailable',
      };
      if (typeof opts.onFailure === 'function') {
        opts.onFailure(unavailableErr);
      }
      if (typeof opts.onComplete === 'function') {
        opts.onComplete(unavailableErr);
      }
      return {
        cancel: function () {},
      };
    }

    var cancelled = false;
    var bridge = null;
    try {
      bridge = new BridgeCtor();
      bridge.onservicecallback = function (msg) {
        if (cancelled) return;
        var parsed;
        try {
          parsed = typeof msg === 'string' ? JSON.parse(msg) : msg;
        } catch (err) {
          parsed = {
            returnValue: false,
            errorCode: -1,
            errorText: 'Invalid service response',
          };
        }

        if (parsed && (parsed.returnValue === false || parsed.errorCode !== undefined)) {
          if (typeof opts.onFailure === 'function') {
            opts.onFailure(parsed);
          }
        } else if (typeof opts.onSuccess === 'function') {
          opts.onSuccess(parsed || {});
        }

        if (typeof opts.onComplete === 'function') {
          opts.onComplete(parsed);
        }

        if (!opts.subscribe && bridge && typeof bridge.cancel === 'function') {
          try {
            bridge.cancel();
          } catch (err) {
            // Ignore bridge cancel cleanup errors
          }
        }
      };
      bridge.call(fullUri, JSON.stringify(payload));
    } catch (err) {
      var callErr = {
        returnValue: false,
        errorCode: -1,
        errorText: err && err.message ? String(err.message) : 'Service request failed',
      };
      if (typeof opts.onFailure === 'function') {
        opts.onFailure(callErr);
      }
      if (typeof opts.onComplete === 'function') {
        opts.onComplete(callErr);
      }
    }

    return {
      cancel: function () {
        cancelled = true;
        if (bridge && typeof bridge.cancel === 'function') {
          try {
            bridge.cancel();
          } catch (err) {
            // Ignore cancel errors
          }
        }
      },
    };
  }

  return {
    platformBack: platformBack,
    service: {
      request: request,
    },
  };
});
