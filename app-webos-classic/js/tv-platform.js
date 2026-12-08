/* Small platform boundary shared by the packaged TV viewers. ES2019. */
(function (root, factory) {
  'use strict';
  if (typeof module === 'object' && module.exports) module.exports = { createPlatform: factory };
  else root.CommonsTVPlatform = factory(root);
})(typeof globalThis !== 'undefined' ? globalThis : this, function (host) {
  'use strict';
  var name = host.COMMONS_TV_PLATFORM || (host.PalmSystem ? 'webos' : 'browser');
  var backHandler = null;
  var vewdKeys = { VK_LEFT: 'ArrowLeft', VK_UP: 'ArrowUp', VK_RIGHT: 'ArrowRight', VK_DOWN: 'ArrowDown', VK_ENTER: 'Enter', VK_BACK: 'Escape', VK_INFO: 'Info' };
  var standard = { 37: 'ArrowLeft', 38: 'ArrowUp', 39: 'ArrowRight', 40: 'ArrowDown', 13: 'Enter', 27: 'Escape', 461: 'Escape', 457: 'Info' };

  function keyName(event) {
    var code = event.keyCode || event.which;
    if (name === 'tivo') {
      var keys = Object.keys(vewdKeys);
      for (var i = 0; i < keys.length; i += 1) {
        if (typeof host[keys[i]] === 'number' && host[keys[i]] === code) return vewdKeys[keys[i]];
      }
    }
    if (name === 'tizen' && code === 10009) return 'Escape';
    if ((name === 'tivo' || name === 'titan') && code === 8) return 'Escape';
    if (name === 'titan' && host.COMMONS_TITAN_SDK) {
      try { if (code === host.COMMONS_TITAN_SDK.deviceInfo.getKeyCodes().BACK.keyCode) return 'Escape'; } catch (_) {}
    }
    if (event.key === 'GoBack' || event.key === 'BrowserBack' || event.key === 'Escape') return 'Escape';
    if (event.key === 'Select') return 'Enter';
    return standard[code] || event.key || '';
  }

  function rootBack() {
    if (name !== 'webos' || !host.PalmSystem || typeof host.PalmSystem.platformBack !== 'function') return false;
    if (host.webOS && typeof host.webOS.platformBack === 'function') host.webOS.platformBack();
    else host.PalmSystem.platformBack();
    return true;
  }

  function exitApp() {
    if (name === 'android' && host.ArtCommonsNative && typeof host.ArtCommonsNative.exitApp === 'function') {
      host.ArtCommonsNative.exitApp(); return;
    }
    if (name === 'vega' && host.ReactNativeWebView && typeof host.ReactNativeWebView.postMessage === 'function') {
      host.ReactNativeWebView.postMessage(JSON.stringify({ type: 'exit' })); return;
    }
    if (name === 'tizen' && host.tizen && host.tizen.application) {
      host.tizen.application.getCurrentApplication().exit(); return;
    }
    if (name === 'titan' && host.SmartTvA_API && typeof host.SmartTvA_API.exit === 'function') {
      host.SmartTvA_API.exit(); return;
    }
    if (typeof host.close === 'function') host.close();
  }

  function dispatchBack() {
    if (!backHandler) return false;
    backHandler();
    return true;
  }

  function setBackHandler(handler) {
    backHandler = typeof handler === 'function' ? handler : null;
  }

  function init() {
    if (name === 'tizen' && host.tizen && host.tizen.tvinputdevice) {
      try { host.tizen.tvinputdevice.registerKey('Info'); } catch (_) {}
    }
  }
  return { name: name, keyName: keyName, rootBack: rootBack, exitApp: exitApp, dispatchBack: dispatchBack, setBackHandler: setBackHandler, init: init };
});
