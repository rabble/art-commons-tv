/* Commons Frame Opt-In Ambient Audio Synthesizer (ES2019 UMD for webOS 6-25 / Chromium 79-87) */
/* CRITICAL: Never creates or touches AudioContext while mode is 'off'. */
(function (root, factory) {
  'use strict';
  var api = factory(root);
  if (typeof module === 'object' && module.exports) {
    module.exports = api;
  }
  if (root) {
    root.CommonsAmbientAudio = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : (typeof window !== 'undefined' ? window : this), function (globalRoot) {
  'use strict';

  var VALID_MODES = ['off', 'museum_hush', 'gentle_rain'];
  var FADE_IN_SECONDS = 0.9;
  var FADE_OUT_SECONDS = 0.4;

  function normalizeMode(mode) {
    if (typeof mode === 'string' && VALID_MODES.indexOf(mode) !== -1) {
      return mode;
    }
    return 'off';
  }

  function createNoiseBuffer(ctx, kind, durationSec) {
    var sampleRate = (ctx && typeof ctx.sampleRate === 'number' && ctx.sampleRate > 0) ? ctx.sampleRate : 44100;
    var length = Math.max(1024, Math.floor(sampleRate * durationSec));
    var buffer = ctx.createBuffer(1, length, sampleRate);
    var data = buffer.getChannelData(0);

    // Deterministic gentle pseudo-random stream (Lehmer LCG) for smooth ambient synthesis
    var seed = kind === 'rain' ? 133791 : 424247;
    function nextWhite() {
      seed = (seed * 16807) % 2147483647;
      return (seed / 1073741823.5) - 1;
    }

    if (kind === 'rain') {
      // Paul Kellet pink noise approximation (warm, rain-like spectrum)
      var b0 = 0;
      var b1 = 0;
      var b2 = 0;
      var b3 = 0;
      var b4 = 0;
      var b5 = 0;
      var b6 = 0;
      for (var i = 0; i < length; i += 1) {
        var white = nextWhite();
        b0 = 0.99886 * b0 + white * 0.0555179;
        b1 = 0.99332 * b1 + white * 0.0750759;
        b2 = 0.96900 * b2 + white * 0.1538520;
        b3 = 0.86650 * b3 + white * 0.3104856;
        b4 = 0.55000 * b4 + white * 0.5329522;
        b5 = -0.7616 * b5 - white * 0.0168980;
        var pink = (b0 + b1 + b2 + b3 + b4 + b5 + b6 + white * 0.5362) * 0.11;
        b6 = white * 0.115926;
        data[i] = Math.max(-1, Math.min(1, pink));
      }
    } else {
      // Soft brown noise for quiet gallery room hush
      var lastOut = 0;
      for (var j = 0; j < length; j += 1) {
        var w = nextWhite();
        lastOut = (lastOut + 0.02 * w) / 1.02;
        data[j] = Math.max(-1, Math.min(1, lastOut * 2.5));
      }
    }

    // Apply short crossfade at loop boundary so buffer loops seamlessly without clicks
    var edgeSamples = Math.min(Math.floor(sampleRate * 0.08), Math.floor(length / 4));
    for (var k = 0; k < edgeSamples; k += 1) {
      var ratio = k / edgeSamples;
      data[k] = data[k] * ratio + data[length - edgeSamples + k] * (1 - ratio);
    }

    return buffer;
  }

  function safeRampGain(gainParam, now, target, durationSec) {
    if (!gainParam) return;
    try {
      if (typeof gainParam.cancelScheduledValues === 'function') {
        gainParam.cancelScheduledValues(now);
      }
      if (typeof gainParam.setValueAtTime === 'function') {
        var currentVal = typeof gainParam.value === 'number' ? gainParam.value : 0;
        gainParam.setValueAtTime(currentVal, now);
      }
      if (typeof gainParam.linearRampToValueAtTime === 'function') {
        gainParam.linearRampToValueAtTime(target, now + durationSec);
      } else {
        gainParam.value = target;
      }
    } catch (err) {
      try {
        gainParam.value = target;
      } catch (_) {}
    }
  }

  function createController(options) {
    var host = (options && options.host) || globalRoot || null;
    var mode = 'off';
    var audioCtx = null;
    var masterGain = null;
    var activeNodes = [];
    var isSuspended = false;

    function stopActiveNodes() {
      for (var i = 0; i < activeNodes.length; i += 1) {
        var node = activeNodes[i];
        try {
          if (node && typeof node.stop === 'function') {
            node.stop();
          }
        } catch (_) {}
        try {
          if (node && typeof node.disconnect === 'function') {
            node.disconnect();
          }
        } catch (_) {}
      }
      activeNodes = [];
    }

    function closeContext() {
      stopActiveNodes();
      if (masterGain) {
        try {
          masterGain.disconnect();
        } catch (_) {}
        masterGain = null;
      }
      if (audioCtx) {
        var ctx = audioCtx;
        audioCtx = null;
        try {
          if (typeof ctx.close === 'function') {
            var closeRes = ctx.close();
            if (closeRes && typeof closeRes.catch === 'function') {
              closeRes.catch(function () {});
            }
          } else if (typeof ctx.suspend === 'function') {
            var suspRes = ctx.suspend();
            if (suspRes && typeof suspRes.catch === 'function') {
              suspRes.catch(function () {});
            }
          }
        } catch (_) {}
      }
      isSuspended = false;
    }

    function ensureAudioContext() {
      if (audioCtx) return audioCtx;
      if (!host) return null;
      var Ctor = host.AudioContext || host.webkitAudioContext;
      if (typeof Ctor !== 'function') return null;
      try {
        audioCtx = new Ctor();
        masterGain = audioCtx.createGain();
        var now = typeof audioCtx.currentTime === 'number' ? audioCtx.currentTime : 0;
        if (masterGain.gain && typeof masterGain.gain.setValueAtTime === 'function') {
          masterGain.gain.setValueAtTime(0, now);
        } else if (masterGain.gain) {
          masterGain.gain.value = 0;
        }
        masterGain.connect(audioCtx.destination);
        return audioCtx;
      } catch (err) {
        audioCtx = null;
        masterGain = null;
        return null;
      }
    }

    function buildGraphForMode(nextMode) {
      var ctx = ensureAudioContext();
      if (!ctx || !masterGain) return;

      stopActiveNodes();

      var now = typeof ctx.currentTime === 'number' ? ctx.currentTime : 0;
      var targetMasterGain = nextMode === 'gentle_rain' ? 0.045 : 0.032;

      if (nextMode === 'gentle_rain') {
        var rainSource = ctx.createBufferSource();
        rainSource.buffer = createNoiseBuffer(ctx, 'rain', 3);
        rainSource.loop = true;

        var hp = ctx.createBiquadFilter();
        hp.type = 'highpass';
        hp.frequency.value = 180;

        var lp = ctx.createBiquadFilter();
        lp.type = 'lowpass';
        lp.frequency.value = 1150;
        if (lp.Q) lp.Q.value = 0.6;

        rainSource.connect(hp);
        hp.connect(lp);
        lp.connect(masterGain);
        rainSource.start(0);

        activeNodes.push(rainSource, hp, lp);
      } else if (nextMode === 'museum_hush') {
        // Ultra-soft low-passed room air
        var hushSource = ctx.createBufferSource();
        hushSource.buffer = createNoiseBuffer(ctx, 'hush', 3);
        hushSource.loop = true;

        var hushFilter = ctx.createBiquadFilter();
        hushFilter.type = 'lowpass';
        hushFilter.frequency.value = 260;

        var hushGain = ctx.createGain();
        hushGain.gain.value = 0.7;

        hushSource.connect(hushFilter);
        hushFilter.connect(hushGain);
        hushGain.connect(masterGain);
        hushSource.start(0);
        activeNodes.push(hushSource, hushFilter, hushGain);

        // Warm subtle architectural harmonic bed (110Hz + 165Hz fifth)
        var freqs = [110, 165];
        for (var i = 0; i < freqs.length; i += 1) {
          var osc = ctx.createOscillator();
          osc.type = 'sine';
          osc.frequency.value = freqs[i];

          var oscGain = ctx.createGain();
          oscGain.gain.value = i === 0 ? 0.14 : 0.08;

          osc.connect(oscGain);
          oscGain.connect(masterGain);
          osc.start(0);
          activeNodes.push(osc, oscGain);
        }
      }

      if (typeof ctx.resume === 'function' && ctx.state === 'suspended') {
        try {
          var res = ctx.resume();
          if (res && typeof res.catch === 'function') {
            res.catch(function () {});
          }
        } catch (_) {}
      }
      isSuspended = false;
      safeRampGain(masterGain.gain, now, targetMasterGain, FADE_IN_SECONDS);
    }

    function setMode(nextMode) {
      var normalized = normalizeMode(nextMode);
      mode = normalized;

      if (normalized === 'off') {
        // CRITICAL: If no AudioContext exists, do nothing at all.
        if (audioCtx) {
          var now = typeof audioCtx.currentTime === 'number' ? audioCtx.currentTime : 0;
          if (masterGain && masterGain.gain) {
            safeRampGain(masterGain.gain, now, 0, FADE_OUT_SECONDS);
          }
          closeContext();
        }
        return;
      }

      buildGraphForMode(normalized);
    }

    function suspend() {
      // Never initialize AudioContext on suspend.
      if (!audioCtx) return;
      isSuspended = true;
      var now = typeof audioCtx.currentTime === 'number' ? audioCtx.currentTime : 0;
      if (masterGain && masterGain.gain) {
        safeRampGain(masterGain.gain, now, 0, FADE_OUT_SECONDS);
      }
      if (typeof audioCtx.suspend === 'function') {
        try {
          var p = audioCtx.suspend();
          if (p && typeof p.catch === 'function') {
            p.catch(function () {});
          }
        } catch (_) {}
      }
    }

    function resume() {
      // Never initialize AudioContext while off.
      if (mode === 'off') return;
      if (!audioCtx) {
        buildGraphForMode(mode);
        return;
      }
      isSuspended = false;
      if (typeof audioCtx.resume === 'function') {
        try {
          var p = audioCtx.resume();
          if (p && typeof p.catch === 'function') {
            p.catch(function () {});
          }
        } catch (_) {}
      }
      var now = typeof audioCtx.currentTime === 'number' ? audioCtx.currentTime : 0;
      var targetGain = mode === 'gentle_rain' ? 0.045 : 0.032;
      if (masterGain && masterGain.gain) {
        safeRampGain(masterGain.gain, now, targetGain, FADE_IN_SECONDS);
      }
    }

    function destroy() {
      mode = 'off';
      closeContext();
    }

    function getMode() {
      return mode;
    }

    function hasAudioContext() {
      return audioCtx !== null;
    }

    function getSuspended() {
      return isSuspended;
    }

    return {
      setMode: setMode,
      getMode: getMode,
      suspend: suspend,
      resume: resume,
      destroy: destroy,
      hasAudioContext: hasAudioContext,
      isSuspended: getSuspended,
    };
  }

  var defaultController = createController({ host: globalRoot });

  return {
    VALID_MODES: VALID_MODES,
    createController: createController,
    setMode: defaultController.setMode,
    getMode: defaultController.getMode,
    suspend: defaultController.suspend,
    resume: defaultController.resume,
    destroy: defaultController.destroy,
    hasAudioContext: defaultController.hasAudioContext,
    isSuspended: defaultController.isSuspended,
  };
});
