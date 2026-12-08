'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const { createPlatform } = require('../js/tv-platform.js');

function host(overrides) { return Object.assign({ close() {}, document: {}, navigator: {} }, overrides); }
test('Samsung Return is Back and confirmed exit calls Tizen once', () => {
  let exits = 0;
  const platform = createPlatform(host({ COMMONS_TV_PLATFORM: 'tizen', tizen: { application: { getCurrentApplication: () => ({ exit: () => exits++ }) } } }));
  assert.equal(platform.keyName({ keyCode: 10009 }), 'Escape');
  assert.equal(platform.rootBack(), false);
  assert.equal(exits, 0);
  platform.exitApp();
  assert.equal(exits, 1);
});
test('LG root Back delegates to the system and never calls confirmed exit', () => {
  let backs = 0, exits = 0;
  const platform = createPlatform(host({ PalmSystem: { platformBack: () => backs++ }, webOS: { platformBack: () => backs++ }, close: () => exits++ }));
  assert.equal(platform.rootBack(), true);
  assert.equal(backs, 1);
  assert.equal(exits, 0);
});
test('Vewd runtime constants map remote actions without hardcoded guesses', () => {
  const platform = createPlatform(host({ COMMONS_TV_PLATFORM: 'tivo', VK_LEFT: 701, VK_ENTER: 702, VK_BACK: 703 }));
  assert.equal(platform.keyName({ keyCode: 701 }), 'ArrowLeft');
  assert.equal(platform.keyName({ keyCode: 702 }), 'Enter');
  assert.equal(platform.keyName({ keyCode: 703 }), 'Escape');
});
test('ordinary browser Backspace keeps text editing semantics', () => {
  const platform = createPlatform(host());
  assert.equal(platform.keyName({ key: 'Backspace', keyCode: 8 }), 'Backspace');
});
test('Android confirmed exit uses the native bridge', () => {
  let exits = 0;
  const platform = createPlatform(host({ COMMONS_TV_PLATFORM: 'android', ArtCommonsNative: { exitApp: () => exits++ } }));
  platform.exitApp();
  assert.equal(exits, 1);
});
test('Vega GoBack opens the shared Back path, confirmed exit sends only the exit message', () => {
  const messages = [];
  const platform = createPlatform(host({ COMMONS_TV_PLATFORM: 'vega', ReactNativeWebView: { postMessage: x => messages.push(JSON.parse(x)) } }));
  assert.equal(platform.keyName({ key: 'GoBack', keyCode: 27 }), 'Escape');
  assert.equal(platform.rootBack(), false);
  assert.deepEqual(messages, []);
  platform.exitApp();
  assert.deepEqual(messages, [{ type: 'exit' }]);
});
test('missing vendor API safely falls back to browser close', () => {
  let closed = 0;
  const platform = createPlatform(host({ COMMONS_TV_PLATFORM: 'tizen', close: () => closed++ }));
  platform.exitApp();
  assert.equal(closed, 1);
});
test('Titan SDK Back code is used when supplied', () => {
  const platform = createPlatform(host({ COMMONS_TV_PLATFORM: 'titan', COMMONS_TITAN_SDK: { deviceInfo: { getKeyCodes: () => ({ BACK: { keyCode: 880 } }) } } }));
  assert.equal(platform.keyName({ keyCode: 880 }), 'Escape');
});
test('native Back is unhandled until the real gallery handler is registered', () => {
  const platform = createPlatform(host({ COMMONS_TV_PLATFORM: 'android' }));
  assert.equal(platform.dispatchBack(), false);
  let backs = 0;
  platform.setBackHandler(() => backs++);
  assert.equal(platform.dispatchBack(), true);
  assert.equal(backs, 1);
});
