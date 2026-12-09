/* ES2019 UMD deterministic color palette classifier for Art Commons TV. */
(function (root, factory) {
  'use strict';
  var api = factory();
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  }
  if (root) {
    root.CommonsPalettes = api;
  }
})(typeof window !== 'undefined' ? window : (typeof globalThis !== 'undefined' ? globalThis : this), function () {
  'use strict';

  var PALETTE_SLUGS = [
    'warm_earth',
    'deep_blues',
    'muted_neutrals',
    'lush_greens',
    'bold_vivid',
    'monochrome_ink',
  ];

  var DEFAULT_PALETTE = 'muted_neutrals';
  var HEX_PATTERN = /^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$/;

  function isValidPalette(slug) {
    if (typeof slug !== 'string') return false;
    for (var i = 0; i < PALETTE_SLUGS.length; i += 1) {
      if (PALETTE_SLUGS[i] === slug) return true;
    }
    return false;
  }

  function hexToHsl(hex) {
    if (typeof hex !== 'string') return null;
    var trimmed = hex.trim();
    var match = HEX_PATTERN.exec(trimmed);
    if (!match) return null;

    var raw = match[1];
    if (raw.length === 3) {
      raw = raw.charAt(0) + raw.charAt(0) + raw.charAt(1) + raw.charAt(1) + raw.charAt(2) + raw.charAt(2);
    }

    var r = parseInt(raw.slice(0, 2), 16) / 255;
    var g = parseInt(raw.slice(2, 4), 16) / 255;
    var b = parseInt(raw.slice(4, 6), 16) / 255;

    var max = Math.max(r, g, b);
    var min = Math.min(r, g, b);
    var l = (max + min) / 2;
    var d = max - min;
    var h = 0;
    var s = 0;

    if (d !== 0) {
      s = l > 0.5 ? d / (2 - max - min) : d / (max + min);
      if (max === r) {
        h = ((g - b) / d + (g < b ? 6 : 0)) * 60;
      } else if (max === g) {
        h = ((b - r) / d + 2) * 60;
      } else {
        h = ((r - g) / d + 4) * 60;
      }
      h = ((h % 360) + 360) % 360;
    }

    return { h: h, s: s, l: l };
  }

  function classifyPalette(hex) {
    var hsl = hexToHsl(hex);
    if (!hsl) return DEFAULT_PALETTE;

    var h = hsl.h;
    var s = hsl.s;
    var l = hsl.l;

    // Low saturation: dark ink / bright paper vs stone neutrals.
    if (s < 0.12) {
      return (l < 0.28 || l > 0.85) ? 'monochrome_ink' : 'muted_neutrals';
    }

    // Moderate-low saturation: muted linen, taupe, parchment, soft grays.
    if (s < 0.24) {
      return 'muted_neutrals';
    }

    // Vivid high saturation: strong blues & greens stay in their color families; others become bold_vivid.
    if (s >= 0.62 && l >= 0.30 && l <= 0.72) {
      if (h >= 195 && h <= 255) return 'deep_blues';
      if (h >= 85 && h <= 165) return 'lush_greens';
      return 'bold_vivid';
    }

    // Standard hue buckets.
    if (h >= 80 && h < 170) return 'lush_greens';
    if (h >= 170 && h < 265) return 'deep_blues';
    if (h >= 265 && h < 330) return s >= 0.35 ? 'bold_vivid' : 'muted_neutrals';
    return 'warm_earth';
  }

  return {
    PALETTE_SLUGS: PALETTE_SLUGS,
    DEFAULT_PALETTE: DEFAULT_PALETTE,
    isValidPalette: isValidPalette,
    hexToHsl: hexToHsl,
    classifyPalette: classifyPalette,
  };
});
