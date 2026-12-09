/* Commons Frame Portrait Diptych Pairing Engine (ES2019 UMD for webOS 6-25 / Chromium 79-87) */
(function (root, factory) {
  'use strict';
  var api = factory();
  if (typeof module === 'object' && module.exports) {
    module.exports = api;
  }
  if (root) {
    root.CommonsDiptych = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : (typeof window !== 'undefined' ? window : this), function () {
  'use strict';

  var PORTRAIT_RATIO_THRESHOLD = 1.12;
  var ACHROMATIC_SAT_THRESHOLD = 0.08;

  function isPortrait(artwork) {
    if (!artwork || typeof artwork !== 'object') {
      return false;
    }
    if (artwork.aspect_class === 'portrait') {
      return true;
    }
    if (
      typeof artwork.width === 'number' &&
      typeof artwork.height === 'number' &&
      isFinite(artwork.width) &&
      isFinite(artwork.height) &&
      artwork.width > 0 &&
      artwork.height > 0 &&
      artwork.height / artwork.width > PORTRAIT_RATIO_THRESHOLD
    ) {
      return true;
    }
    return false;
  }

  function parseHexHsl(hex) {
    if (typeof hex !== 'string') return null;
    var trimmed = hex.trim();
    if (!/^#[0-9a-fA-F]{6}$/.test(trimmed)) return null;

    var r = parseInt(trimmed.substring(1, 3), 16) / 255;
    var g = parseInt(trimmed.substring(3, 5), 16) / 255;
    var b = parseInt(trimmed.substring(5, 7), 16) / 255;

    var max = Math.max(r, g, b);
    var min = Math.min(r, g, b);
    var l = (max + min) / 2;
    var s = 0;
    var h = 0;

    if (max !== min) {
      var d = max - min;
      s = l > 0.5 ? d / (2 - max - min) : d / (max + min);
      if (max === r) {
        h = (g - b) / d + (g < b ? 6 : 0);
      } else if (max === g) {
        h = (b - r) / d + 2;
      } else {
        h = (r - g) / d + 4;
      }
      h = (h / 6) * 360;
    }

    return {
      h: h,
      s: s,
      l: l,
      achromatic: s < ACHROMATIC_SAT_THRESHOLD,
    };
  }

  function hueDistance(h1, h2) {
    var diff = Math.abs(h1 - h2) % 360;
    return diff > 180 ? 360 - diff : diff;
  }

  function toExcludeSet(excludeIds, primaryId) {
    var set = new Set();
    if (typeof primaryId === 'string' && primaryId.length > 0) {
      set.add(primaryId);
    }
    if (!excludeIds) return set;
    if (typeof excludeIds.forEach === 'function') {
      excludeIds.forEach(function (id) {
        if (typeof id === 'string' && id.length > 0) {
          set.add(id);
        }
      });
    } else if (Array.isArray(excludeIds)) {
      for (var i = 0; i < excludeIds.length; i += 1) {
        if (typeof excludeIds[i] === 'string' && excludeIds[i].length > 0) {
          set.add(excludeIds[i]);
        }
      }
    }
    return set;
  }

  function countSharedCategories(catsA, catsB) {
    if (!Array.isArray(catsA) || !Array.isArray(catsB) || catsA.length === 0 || catsB.length === 0) {
      return 0;
    }
    var count = 0;
    for (var i = 0; i < catsA.length; i += 1) {
      if (catsB.indexOf(catsA[i]) !== -1) {
        count += 1;
      }
    }
    return count;
  }

  function scoreCandidate(primary, primaryHsl, candidate) {
    var score = 0;

    // 1. Primary affinity: shared category
    var sharedCats = countSharedCategories(primary.categories, candidate.categories);
    if (sharedCats > 0) {
      score += 100 + Math.min(sharedCats, 3) * 15;
    }

    // 2. Secondary affinity: close dominant_hex hue (or paired monochrome)
    var candHsl = parseHexHsl(candidate.dominant_hex);
    if (primaryHsl && candHsl) {
      if (primaryHsl.achromatic && candHsl.achromatic) {
        var lightDist = Math.abs(primaryHsl.l - candHsl.l);
        score += 35 - lightDist * 15;
      } else if (!primaryHsl.achromatic && !candHsl.achromatic) {
        var dist = hueDistance(primaryHsl.h, candHsl.h);
        score += ((180 - dist) / 180) * 40;
      } else {
        score += 8;
      }
    }

    // 3. Subtle mood harmony tie-breaker
    if (primary.mood && candidate.mood && primary.mood === candidate.mood) {
      score += 4;
    }

    return score;
  }

  function findPartner(primary, candidates, excludeIds) {
    if (!primary || typeof primary !== 'object' || typeof primary.id !== 'string' || !primary.id) {
      return null;
    }
    if (!isPortrait(primary)) {
      return null;
    }
    if (!Array.isArray(candidates) || candidates.length === 0) {
      return null;
    }

    var excluded = toExcludeSet(excludeIds, primary.id);
    var primaryHsl = parseHexHsl(primary.dominant_hex);
    var best = null;
    var bestScore = -Infinity;

    for (var i = 0; i < candidates.length; i += 1) {
      var cand = candidates[i];
      if (!cand || typeof cand !== 'object' || typeof cand.id !== 'string' || !cand.id) {
        continue;
      }
      if (excluded.has(cand.id)) {
        continue;
      }
      if (!isPortrait(cand)) {
        continue;
      }

      var s = scoreCandidate(primary, primaryHsl, cand);
      if (s > bestScore) {
        bestScore = s;
        best = cand;
      }
    }

    return best;
  }

  return {
    PORTRAIT_RATIO_THRESHOLD: PORTRAIT_RATIO_THRESHOLD,
    isPortrait: isPortrait,
    parseHexHsl: parseHexHsl,
    hueDistance: hueDistance,
    findPartner: findPartner,
  };
});
