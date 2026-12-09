'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const l10n = require('../js/l10n.generated.js');
const starterCatalog = require('../js/starter-catalog.generated.js');
const {
  loadCatalog,
  resolveLocale,
  resolveLocation,
  resolveCdnUrl,
  validateArtwork,
} = require('../js/catalog.js');
const {
  encodeQrMatrix,
  renderQrSvg,
} = require('../js/qr.js');

function createMemoryStorage(initial) {
  const store = Object.assign({}, initial || {});
  return {
    getItem: function (key) {
      return Object.prototype.hasOwnProperty.call(store, key)
        ? store[key]
        : null;
    },
    setItem: function (key, value) {
      store[key] = String(value);
    },
    removeItem: function (key) {
      delete store[key];
    },
  };
}

function makeSampleArtwork(overrides) {
  const base = {
    id: 'cdn-sample-1',
    title: 'Sample Artwork',
    artist: 'Albert Bierstadt',
    year: '1868',
    medium: 'Oil on canvas',
    source_institution: 'National Gallery of Art',
    institution_slug: 'nga',
    license: 'CC0 1.0',
    attribution_text: 'Albert Bierstadt, Sample Artwork, 1868. NGA, CC0.',
    source_url: 'https://www.nga.gov/collection/art-object-page.166428.html',
    categories: ['landscapes', 'national_parks'],
    tags: ['sierra', 'mountains'],
    aspect_class: 'widescreen',
    width: 1920,
    height: 1080,
    dominant_hex: '#6c6e47',
    mood: 'warm',
    depicted_location: {
      en: 'Yosemite Valley, California',
      ko: '캘리포니아 요세미티 밸리',
    },
    image_url: 'art/cdn-sample-1/display.webp',
    thumb_url: 'art/cdn-sample-1/thumb.webp',
  };
  return Object.assign(base, overrides || {});
}

test('generated l10n and starter catalog contain complete 8 inline locales and 20 categories / 25 institutions', function () {
  var expectedInlineLocales = ['en', 'ko', 'es', 'fr', 'de', 'ja', 'pt', 'zh'];
  assert.deepEqual(l10n.inline_locales, expectedInlineLocales);
  assert.ok(Array.isArray(l10n.locales) && l10n.locales.length >= expectedInlineLocales.length);
  expectedInlineLocales.forEach(function (loc) {
    assert.ok(l10n.locales.indexOf(loc) !== -1, 'expected inline locale in l10n.locales: ' + loc);
  });
  var enUiKeys = Object.keys(l10n.ui.en).sort();
  var enCatKeys = Object.keys(l10n.categories.en).sort();
  var enInstKeys = Object.keys(l10n.institutions.en).sort();
  assert.equal(enCatKeys.length, 20);
  assert.equal(enInstKeys.length, 25);
  expectedInlineLocales.forEach(function (loc) {
    assert.deepEqual(Object.keys(l10n.ui[loc]).sort(), enUiKeys);
    assert.deepEqual(Object.keys(l10n.categories[loc]).sort(), enCatKeys);
    assert.deepEqual(Object.keys(l10n.institutions[loc]).sort(), enInstKeys);
    enUiKeys.forEach(function (k) {
      assert.ok(typeof l10n.ui[loc][k] === 'string' && l10n.ui[loc][k].trim().length > 0);
    });
    enCatKeys.forEach(function (k) {
      assert.ok(typeof l10n.categories[loc][k] === 'string' && l10n.categories[loc][k].trim().length > 0);
    });
    enInstKeys.forEach(function (k) {
      assert.ok(typeof l10n.institutions[loc][k] === 'string' && l10n.institutions[loc][k].trim().length > 0);
    });
  });
  assert.equal(l10n.ui.en.app_title, 'Art Commons TV');
  assert.equal(l10n.ui.ko.app_title, '아트 커먼즈 TV');
  assert.equal(l10n.ui.en.categories_clear, 'Clear');
  assert.equal(l10n.ui.ko.categories_clear, '모두 해제');
  assert.equal(l10n.ui.en.categories_mix_hint, 'Select one or more to mix');
  assert.equal(l10n.ui.ko.categories_mix_hint, '여러 카테고리를 함께 선택할 수 있습니다');

  assert.equal(starterCatalog.version, 1);
  assert.ok(Array.isArray(starterCatalog.artworks));
  assert.ok(starterCatalog.artworks.length >= 16);
  starterCatalog.artworks.forEach(function (art) {
    assert.ok(art.license === 'CC0 1.0' || art.license === 'Public Domain');
  });

  var ccByArt = makeSampleArtwork({
    id: 'npm-taipei-wc-1',
    institution_slug: 'npm_taipei',
    license: 'CC-BY 4.0',
    categories: ['east_asian_ink'],
  });
  var validated = validateArtwork(ccByArt, 'https://media.artcommonstv.rabblelabs.com');
  assert.ok(validated);
  assert.equal(validated.license, 'CC-BY 4.0');

  var ccByNcArt = makeSampleArtwork({
    id: 'vam-o123',
    institution_slug: 'vam_london',
    license: 'CC-BY-NC 4.0',
    categories: ['south_asian'],
  });
  var validatedNc = validateArtwork(ccByNcArt, 'https://media.artcommonstv.rabblelabs.com');
  assert.ok(validatedNc);
  assert.equal(validatedNc.license, 'CC-BY-NC 4.0');

  var ndArt = makeSampleArtwork({ id: 'bad-nd', license: 'CC-BY-ND 4.0' });
  assert.equal(validateArtwork(ndArt, 'https://media.artcommonstv.rabblelabs.com'), null);
});

test('resolveLocale supports BCP-47 locales and falls back truly unsupported locales like eo / xx-ZZ -> en', function () {
  assert.equal(resolveLocale('ko'), 'ko');
  assert.equal(resolveLocale('ko-KR'), 'ko');
  assert.equal(resolveLocale('ko_KR'), 'ko');
  assert.equal(resolveLocale('KO-kr'), 'ko');
  assert.equal(resolveLocale('en'), 'en');
  assert.equal(resolveLocale('en-US'), 'en');
  assert.equal(resolveLocale('es-MX'), 'es');
  assert.equal(resolveLocale('fr-FR'), 'fr');
  assert.equal(resolveLocale('de-DE'), 'de');
  assert.equal(resolveLocale('ja-JP'), 'ja');
  assert.equal(resolveLocale('pt-BR'), 'pt');
  assert.equal(resolveLocale('zh-Hans'), 'zh');
  assert.equal(resolveLocale('sv-SE'), 'sv');
  assert.equal(resolveLocale('pl-PL'), 'pl');
  assert.equal(resolveLocale('eo'), 'en');
  assert.equal(resolveLocale('xx-ZZ'), 'en');
  assert.equal(resolveLocale(''), 'en');
  assert.equal(resolveLocale(null), 'en');
  assert.equal(resolveLocale(undefined), 'en');
});

test('resolveLocation normalizes ko tags, falls back to en, and returns null for blank or absent locations', function () {
  const bilingual = makeSampleArtwork({
    depicted_location: {
      en: 'Sagami Bay, Japan',
      ko: '일본 사가미만',
    },
  });
  assert.equal(resolveLocation(bilingual, 'ko'), '일본 사가미만');
  assert.equal(resolveLocation(bilingual, 'ko-KR'), '일본 사가미만');
  assert.equal(resolveLocation(bilingual, 'ko_KR'), '일본 사가미만');
  assert.equal(resolveLocation(bilingual, 'en-US'), 'Sagami Bay, Japan');
  assert.equal(resolveLocation(bilingual, 'fr-FR'), 'Sagami Bay, Japan');

  const enOnly = makeSampleArtwork({
    depicted_location: {
      en: 'Sierra Nevada, California',
    },
  });
  assert.equal(resolveLocation(enOnly, 'ko'), 'Sierra Nevada, California');
  assert.equal(resolveLocation(enOnly, 'ko-KR'), 'Sierra Nevada, California');

  const blankKo = makeSampleArtwork({
    depicted_location: {
      en: 'Yosemite Valley',
      ko: '   \t  ',
    },
  });
  assert.equal(resolveLocation(blankKo, 'ko'), 'Yosemite Valley');

  const allBlank = makeSampleArtwork({
    depicted_location: {
      en: '   \n\t ',
      ko: '   ',
    },
  });
  assert.equal(resolveLocation(allBlank, 'en'), null);
  assert.equal(resolveLocation(allBlank, 'ko'), null);

  const missing = makeSampleArtwork({ depicted_location: null });
  assert.equal(resolveLocation(missing, 'en'), null);
  assert.equal(resolveLocation(missing, 'ko'), null);
});

test('loadCatalog falls back to starterCatalog on fetch rejection, HTTP 500, malformed JSON, non-CC0, and timeout', async function () {
  // 1. Fetch rejection
  const catReject = await loadCatalog({
    cdnBaseUrl: 'https://commons.b-cdn.net',
    fetchImpl: function () {
      return Promise.reject(new Error('Network offline'));
    },
    storage: createMemoryStorage(),
    starterCatalog: starterCatalog,
  });
  assert.equal(catReject.source, 'bundled');
  assert.equal(catReject.artworks.length, starterCatalog.artworks.length);

  // 2. HTTP 500
  const cat500 = await loadCatalog({
    cdnBaseUrl: 'https://commons.b-cdn.net',
    fetchImpl: function () {
      return Promise.resolve({
        ok: false,
        status: 500,
        text: function () {
          return Promise.resolve('Internal Server Error');
        },
      });
    },
    storage: createMemoryStorage(),
    starterCatalog: starterCatalog,
  });
  assert.equal(cat500.source, 'bundled');

  // 3. Malformed JSON on catalog endpoint
  const catMalformed = await loadCatalog({
    cdnBaseUrl: 'https://commons.b-cdn.net',
    fetchImpl: function (url) {
      if (url.indexOf('manifest.json') !== -1) {
        return Promise.resolve({
          ok: true,
          status: 200,
          text: function () {
            return Promise.resolve(
              JSON.stringify({
                version: 2,
                catalog_url: 'catalog/artworks-v2.json',
                generated_at: '2026-12-05T00:00:00Z',
                artwork_count: 1,
              })
            );
          },
        });
      }
      return Promise.resolve({
        ok: true,
        status: 200,
        text: function () {
          return Promise.resolve('{corrupt-json!!!');
        },
      });
    },
    storage: createMemoryStorage(),
    starterCatalog: starterCatalog,
  });
  assert.equal(catMalformed.source, 'bundled');

  // 4. Non-CC0 / non-PD license rejected cleanly
  const badArtwork = makeSampleArtwork({
    id: 'bad-license',
    license: 'All Rights Reserved',
  });
  const catBadLicense = await loadCatalog({
    cdnBaseUrl: 'https://commons.b-cdn.net',
    fetchImpl: function (url) {
      if (url.indexOf('manifest.json') !== -1) {
        return Promise.resolve({
          ok: true,
          status: 200,
          text: function () {
            return Promise.resolve(
              JSON.stringify({
                version: 2,
                catalog_url: 'catalog/artworks-v2.json',
                generated_at: '2026-12-05T00:00:00Z',
                artwork_count: 1,
              })
            );
          },
        });
      }
      return Promise.resolve({
        ok: true,
        status: 200,
        text: function () {
          return Promise.resolve(
            JSON.stringify({ version: 2, artworks: [badArtwork] })
          );
        },
      });
    },
    storage: createMemoryStorage(),
    starterCatalog: starterCatalog,
  });
  assert.equal(catBadLicense.source, 'bundled');

  // 5. Timeout falls back cleanly without throwing
  const catTimeout = await loadCatalog({
    cdnBaseUrl: 'https://commons.b-cdn.net',
    timeoutMs: 25,
    fetchImpl: function () {
      return new Promise(function () {
        // intentionally never resolves
      });
    },
    storage: createMemoryStorage(),
    starterCatalog: starterCatalog,
  });
  assert.equal(catTimeout.source, 'bundled');
});

test('loadCatalog resolves relative CDN URLs, caches in storage, and falls back to cached copy offline', async function () {
  const storage = createMemoryStorage({
    'commons_frame.cached_catalog.v1': '<<<corrupt cache>>>',
  });

  const remoteArtwork = makeSampleArtwork({
    id: 'remote-1',
    image_url: 'art/remote-1/display.webp',
    thumb_url: '/art/remote-1/thumb.webp',
  });
  const absArtwork = makeSampleArtwork({
    id: 'remote-2',
    image_url: 'https://other.example.org/display.webp',
    thumb_url: 'https://other.example.org/thumb.webp',
  });

  const loaded = await loadCatalog({
    cdnBaseUrl: 'https://commons.b-cdn.net/',
    fetchImpl: function (url) {
      if (url === 'https://commons.b-cdn.net/catalog/manifest.json') {
        return Promise.resolve({
          ok: true,
          status: 200,
          text: function () {
            return Promise.resolve(
              JSON.stringify({
                version: 2,
                catalog_path: 'catalog/artworks-v2.json',
                generated_at: '2026-12-05T01:00:00Z',
                artwork_count: 2,
                sha256: 'a'.repeat(64),
              })
            );
          },
        });
      }
      if (url === 'https://commons.b-cdn.net/catalog/artworks-v2.json') {
        return Promise.resolve({
          ok: true,
          status: 200,
          text: function () {
            return Promise.resolve(
              JSON.stringify({
                version: 2,
                generated_at: '2026-12-05T01:00:00Z',
                artworks: [remoteArtwork, absArtwork],
              })
            );
          },
        });
      }
      return Promise.resolve({ ok: false, status: 404 });
    },
    storage: storage,
    starterCatalog: starterCatalog,
  });

  assert.equal(loaded.source, 'cdn');
  assert.equal(loaded.version, 2);
  assert.equal(loaded.artworks.length, 2);
  assert.equal(
    loaded.artworks[0].image_url,
    'https://commons.b-cdn.net/art/remote-1/display.webp'
  );
  assert.equal(
    loaded.artworks[0].thumb_url,
    'https://commons.b-cdn.net/art/remote-1/thumb.webp'
  );
  assert.equal(
    loaded.artworks[1].image_url,
    'https://other.example.org/display.webp'
  );

  // Offline restart returns cached CDN catalog instead of starter
  const offlineFromCache = await loadCatalog({
    cdnBaseUrl: 'https://commons.b-cdn.net',
    fetchImpl: function () {
      return Promise.reject(new Error('Offline'));
    },
    storage: storage,
    starterCatalog: starterCatalog,
  });
  assert.equal(offlineFromCache.source, 'cache');
  assert.equal(offlineFromCache.version, 2);
  assert.equal(offlineFromCache.artworks[0].id, 'remote-1');
  assert.equal(
    resolveCdnUrl('/art/x.webp', 'https://commons.b-cdn.net/'),
    'https://commons.b-cdn.net/art/x.webp'
  );

  // Invalid resolved image_url / thumb_url schemes are rejected cleanly
  const { validateArtwork } = require('../js/catalog.js');
  assert.equal(
    validateArtwork(
      makeSampleArtwork({ image_url: 'javascript:alert(1)' }),
      ''
    ),
    null
  );
  assert.equal(
    validateArtwork(
      makeSampleArtwork({ thumb_url: 'ftp://example.org/thumb.webp' }),
      ''
    ),
    null
  );
  assert.equal(
    validateArtwork(
      makeSampleArtwork({ image_url: 'art/rel/display.webp' }),
      ''
    ),
    null
  );
});

test('qr.js produces valid QR Code Model 2 matrices and SVG markup that round-trip byte payload', function () {
  const testUrls = [
    'https://www.artic.edu/artworks/77333',
    'https://www.nga.gov/collection/art-object-page.166428.html',
    'https://www.metmuseum.org/art/collection/search/436535?search=sunflowers',
  ];

  testUrls.forEach(function (url) {
    const qr = encodeQrMatrix(url);
    assert.ok(qr.version >= 1 && qr.version <= 14);
    assert.equal(qr.size, 17 + 4 * qr.version);
    assert.equal(qr.modules.length, qr.size);
    assert.equal(qr.modules[0].length, qr.size);

    // Verify all 3 7x7 finder patterns
    function assertFinder(row0, col0) {
      for (let r = 0; r < 7; r += 1) {
        for (let c = 0; c < 7; c += 1) {
          const isBorder = r === 0 || r === 6 || c === 0 || c === 6;
          const isCenter = r >= 2 && r <= 4 && c >= 2 && c <= 4;
          const expected = isBorder || isCenter;
          assert.equal(
            qr.modules[row0 + r][col0 + c],
            expected,
            'Finder mismatch at (' + (row0 + r) + ',' + (col0 + c) + ')'
          );
        }
      }
    }
    assertFinder(0, 0);
    assertFinder(0, qr.size - 7);
    assertFinder(qr.size - 7, 0);

    // Dark module always at (4 * version + 9, 8)
    assert.equal(qr.modules[4 * qr.version + 9][8], true);

    // Timing patterns at row 6 and col 6
    for (let i = 8; i < qr.size - 8; i += 1) {
      assert.equal(qr.modules[6][i], i % 2 === 0);
      assert.equal(qr.modules[i][6], i % 2 === 0);
    }

    // Decode format bits around top-left finder to recover EC level & mask ID
    let fmt = 0;
    for (let i = 0; i <= 5; i += 1) fmt = (fmt << 1) | (qr.modules[8][i] ? 1 : 0);
    fmt = (fmt << 1) | (qr.modules[8][7] ? 1 : 0);
    fmt = (fmt << 1) | (qr.modules[8][8] ? 1 : 0);
    fmt = (fmt << 1) | (qr.modules[7][8] ? 1 : 0);
    for (let i = 5; i >= 0; i -= 1) fmt = (fmt << 1) | (qr.modules[i][8] ? 1 : 0);
    const unmaskedFmt = fmt ^ 0x5412;
    const maskId = (unmaskedFmt >> 10) & 7;

    // Verify SVG output
    const svg = renderQrSvg(url, { size: 136 });
    assert.ok(svg.indexOf('<svg ') !== -1);
    assert.ok(svg.indexOf('xmlns="http://www.w3.org/2000/svg"') !== -1);
    assert.ok(svg.indexOf('viewBox="0 0 ') !== -1);
    assert.ok(svg.indexOf('<path ') !== -1);
    assert.ok(svg.indexOf('</svg>') !== -1);

    // Verify we can read back mode (0100 = byte) and exact URL from the QR matrix!
    assert.ok(qr.mask === maskId);
    assert.equal(decodeBytePayloadFromMatrix(qr), url);
  });
});

function decodeBytePayloadFromMatrix(qr) {
  const size = qr.size;
  const version = qr.version;
  const isFunc = buildFunctionMask(version, size);

  function maskFn(mask, r, c) {
    switch (mask) {
      case 0: return (r + c) % 2 === 0;
      case 1: return r % 2 === 0;
      case 2: return c % 3 === 0;
      case 3: return (r + c) % 3 === 0;
      case 4: return (Math.floor(r / 2) + Math.floor(c / 3)) % 2 === 0;
      case 5: return ((r * c) % 2) + ((r * c) % 3) === 0;
      case 6: return (((r * c) % 2) + ((r * c) % 3)) % 2 === 0;
      case 7: return (((r + c) % 2) + ((r * c) % 3)) % 2 === 0;
      default: return false;
    }
  }

  const bits = [];
  let dirUp = true;
  let col = size - 1;
  while (col > 0) {
    if (col === 6) col -= 1;
    for (let i = 0; i < size; i += 1) {
      const r = dirUp ? size - 1 - i : i;
      for (let dx = 0; dx < 2; dx += 1) {
        const c = col - dx;
        if (!isFunc[r][c]) {
          const raw = qr.modules[r][c];
          bits.push(maskFn(qr.mask, r, c) ? !raw : raw);
        }
      }
    }
    dirUp = !dirUp;
    col -= 2;
  }

  function readBits(offset, count) {
    let val = 0;
    for (let i = 0; i < count; i += 1) {
      val = (val << 1) | (bits[offset + i] ? 1 : 0);
    }
    return val;
  }

  // Note: for multi-block versions (>= 3 at EC M), raw bit order in matrix is
  // interleaved across blocks! Only read raw byte stream directly for 1-block
  // versions (v1..v2 at EC M), or de-interleave via qr.dataCodewords length.
  if (version <= 2) {
    const mode = readBits(0, 4);
    assert.equal(mode, 4, 'Expected byte mode 0100');
    const len = readBits(4, 8);
    const bytes = [];
    for (let i = 0; i < len; i += 1) {
      bytes.push(readBits(12 + i * 8, 8));
    }
    return Buffer.from(bytes).toString('utf8');
  }

  // For multi-block versions, reconstruct interleaved blocks using qr.blockSizes
  assert.ok(Array.isArray(qr.blockDataSizes) && qr.blockDataSizes.length >= 1);
  const totalDataCodewords = qr.blockDataSizes.reduce(function (a, b) {
    return a + b;
  }, 0);
  const allCodewords = [];
  for (let i = 0; i < totalDataCodewords; i += 1) {
    allCodewords.push(readBits(i * 8, 8));
  }
  const blocks = qr.blockDataSizes.map(function () {
    return [];
  });
  const maxLen = Math.max.apply(null, qr.blockDataSizes);
  let cursor = 0;
  for (let colIdx = 0; colIdx < maxLen; colIdx += 1) {
    for (let b = 0; b < qr.blockDataSizes.length; b += 1) {
      if (colIdx < qr.blockDataSizes[b]) {
        blocks[b].push(allCodewords[cursor]);
        cursor += 1;
      }
    }
  }
  const streamBits = [];
  blocks.forEach(function (blk) {
    blk.forEach(function (byteVal) {
      for (let bit = 7; bit >= 0; bit -= 1) {
        streamBits.push(((byteVal >> bit) & 1) === 1);
      }
    });
  });
  function readStream(offset, count) {
    let val = 0;
    for (let i = 0; i < count; i += 1) {
      val = (val << 1) | (streamBits[offset + i] ? 1 : 0);
    }
    return val;
  }
  const mode = readStream(0, 4);
  assert.equal(mode, 4);
  const countBits = version >= 10 ? 16 : 8;
  const len = readStream(4, countBits);
  const bytes = [];
  for (let i = 0; i < len; i += 1) {
    bytes.push(readStream(4 + countBits + i * 8, 8));
  }
  return Buffer.from(bytes).toString('utf8');
}

function buildFunctionMask(version, size) {
  const fn = Array.from({ length: size }, function () {
    return Array(size).fill(false);
  });
  function markRect(r0, c0, h, w) {
    for (let r = r0; r < r0 + h; r += 1) {
      for (let c = c0; c < c0 + w; c += 1) {
        if (r >= 0 && r < size && c >= 0 && c < size) {
          fn[r][c] = true;
        }
      }
    }
  }
  markRect(0, 0, 9, 9);
  markRect(0, size - 8, 9, 8);
  markRect(size - 8, 0, 8, 9);
  for (let i = 0; i < size; i += 1) {
    fn[6][i] = true;
    fn[i][6] = true;
  }
  const alignTable = {
    1: [],
    2: [6, 18],
    3: [6, 22],
    4: [6, 26],
    5: [6, 30],
    6: [6, 34],
    7: [6, 22, 38],
    8: [6, 24, 42],
    9: [6, 26, 46],
    10: [6, 28, 50],
    11: [6, 30, 54],
    12: [6, 32, 58],
    13: [6, 34, 62],
    14: [6, 26, 46, 66],
  };
  const pos = alignTable[version] || [];
  pos.forEach(function (r) {
    pos.forEach(function (c) {
      const overlapsFinder =
        (r <= 8 && c <= 8) ||
        (r <= 8 && c >= size - 8) ||
        (r >= size - 8 && c <= 8);
      if (!overlapsFinder) {
        markRect(r - 2, c - 2, 5, 5);
      }
    });
  });
  if (version >= 7) {
    markRect(0, size - 11, 6, 3);
    markRect(size - 11, 0, 3, 6);
  }
  return fn;
}

test('webOSTV.js bridges PalmSystem.platformBack and PalmServiceBridge without overwriting host webOS', function () {
  const src = fs.readFileSync(path.resolve(__dirname, '../js/webOSTV.js'), 'utf8');

  // 1. Bridges PalmSystem and PalmServiceBridge on webOS 6-25 TVs
  let palmBackCount = 0;
  const calls = [];
  function MockPalmServiceBridge() {
    this.onservicecallback = null;
    this.cancelled = false;
  }
  MockPalmServiceBridge.prototype.call = function (uri, paramsJson) {
    calls.push({ uri: uri, params: JSON.parse(paramsJson), bridge: this });
  };
  MockPalmServiceBridge.prototype.cancel = function () {
    this.cancelled = true;
  };

  const tvSandbox = {
    JSON: JSON,
    Object: Object,
    String: String,
    PalmSystem: {
      platformBack: function () {
        palmBackCount += 1;
      },
    },
    PalmServiceBridge: MockPalmServiceBridge,
    close: function () {
      throw new Error('Should prefer PalmSystem.platformBack');
    },
  };
  tvSandbox.window = tvSandbox;
  tvSandbox.globalThis = tvSandbox;

  vm.runInNewContext(src, tvSandbox, { filename: 'webOSTV.js' });
  assert.ok(tvSandbox.webOS);
  tvSandbox.webOS.platformBack();
  assert.equal(palmBackCount, 1);

  let okPayload = null;
  let failPayload = null;
  tvSandbox.webOS.service.request('luna://com.webos.settingsservice', {
    method: 'getSystemSettings',
    parameters: { keys: ['localeInfo'] },
    onSuccess: function (res) { okPayload = res; },
    onFailure: function (err) { failPayload = err; },
  });
  assert.equal(calls.length, 1);
  assert.equal(calls[0].uri, 'luna://com.webos.settingsservice/getSystemSettings');
  assert.deepEqual(calls[0].params, { keys: ['localeInfo'] });
  calls[0].bridge.onservicecallback(
    JSON.stringify({
      returnValue: true,
      settings: { localeInfo: { locales: { UI: 'ko-KR' } } },
    })
  );
  assert.equal(okPayload.settings.localeInfo.locales.UI, 'ko-KR');
  assert.equal(failPayload, null);
  assert.equal(calls[0].bridge.cancelled, true);

  // Error callback path
  tvSandbox.webOS.service.request('luna://com.webos.settingsservice', {
    method: 'getSystemSettings',
    parameters: { keys: ['localeInfo'] },
    onSuccess: function () { throw new Error('Should not succeed'); },
    onFailure: function (err) { failPayload = err; },
  });
  calls[1].bridge.onservicecallback(JSON.stringify({ returnValue: false, errorCode: 404 }));
  assert.equal(failPayload.errorCode, 404);

  // 2. Desktop browser no-op safety when PalmSystem and PalmServiceBridge are absent
  let closed = 0;
  let desktopFailed = null;
  const desktopSandbox = {
    JSON: JSON,
    Object: Object,
    String: String,
    close: function () { closed += 1; },
  };
  desktopSandbox.window = desktopSandbox;
  desktopSandbox.globalThis = desktopSandbox;
  vm.runInNewContext(src, desktopSandbox, { filename: 'webOSTV.js' });
  desktopSandbox.webOS.platformBack();
  assert.equal(closed, 1);
  const handle = desktopSandbox.webOS.service.request('luna://com.webos.settingsservice', {
    method: 'getSystemSettings',
    onFailure: function (err) { desktopFailed = err; },
  });
  assert.equal(desktopFailed.returnValue, false);
  assert.equal(typeof handle.cancel, 'function');
  handle.cancel();

  // 3. Does NOT overwrite an existing host-provided window.webOS
  const hostWebOS = { customHostMarker: true, platformBack: function () {} };
  const hostSandbox = {
    JSON: JSON,
    Object: Object,
    String: String,
    webOS: hostWebOS,
  };
  hostSandbox.window = hostSandbox;
  hostSandbox.globalThis = hostSandbox;
  vm.runInNewContext(src, hostSandbox, { filename: 'webOSTV.js' });
  assert.equal(hostSandbox.webOS, hostWebOS);
  assert.equal(hostSandbox.webOS.customHostMarker, true);
});

test('ES2019 compatibility guard: app-webos-classic/js/*.js has zero ES2020+ syntax', function () {
  const jsDir = path.resolve(__dirname, '../js');
  const files = fs
    .readdirSync(jsDir)
    .filter(function (f) {
      return f.endsWith('.js');
    })
    .sort();

  assert.ok(files.indexOf('webOSTV.js') !== -1);
  assert.ok(files.indexOf('taste-engine.js') !== -1);
  assert.ok(files.indexOf('catalog.js') !== -1);
  assert.ok(files.indexOf('qr.js') !== -1);
  assert.ok(files.indexOf('app.js') !== -1);

  files.forEach(function (file) {
    const src = fs.readFileSync(path.join(jsDir, file), 'utf8');
    // Strip line/block comments and string literals to avoid false positives in comments/URLs
    const stripped = src
      .replace(/\/\*[\s\S]*?\*\//g, ' ')
      .replace(/\/\/[^\n]*/g, ' ')
      .replace(/'(?:\\.|[^'\\])*'/g, "''")
      .replace(/"(?:\\.|[^"\\])*"/g, '""');

    assert.equal(
      /\?\./.test(stripped),
      false,
      file + ' must not use optional chaining (?.)'
    );
    assert.equal(
      /\?\?/.test(stripped),
      false,
      file + ' must not use nullish coalescing (??)'
    );
    assert.equal(
      /\.replaceAll\s*\(/.test(stripped),
      false,
      file + ' must not use String.prototype.replaceAll'
    );
    assert.equal(
      /\.at\s*\(/.test(stripped),
      false,
      file + ' must not use Array/String.prototype.at'
    );
    assert.equal(
      /\bObject\.hasOwn\s*\(/.test(stripped),
      false,
      file + ' must not use Object.hasOwn'
    );
    assert.equal(
      /(\|\|=|&&=|\?\?=)/.test(stripped),
      false,
      file + ' must not use ES2021 logical assignment'
    );
    assert.equal(
      /\b\d+_\d+\b/.test(stripped),
      false,
      file + ' must not use ES2021 numeric separators'
    );
    new vm.Script(src, { filename: file });
  });
});

test('app.js boots straight to art, handles remote keys, placard QR, Korean shelf, error skip, and desktop Back exit', function () {
  const jsDir = path.resolve(__dirname, '../js');
  const activeTimers = [];
  let timerSeq = 0;

  function makeClassList(el) {
    return {
      add: function (cls) {
        const parts = (el.className || '').split(/\s+/).filter(Boolean);
        if (parts.indexOf(cls) === -1) parts.push(cls);
        el.className = parts.join(' ');
      },
      remove: function (cls) {
        const parts = (el.className || '').split(/\s+/).filter(Boolean);
        el.className = parts.filter(function (c) { return c !== cls; }).join(' ');
      },
      contains: function (cls) {
        return (el.className || '').split(/\s+/).filter(Boolean).indexOf(cls) !== -1;
      },
    };
  }

  function createMockEl(tag, id) {
    const el = {
      tagName: (tag || 'div').toUpperCase(),
      id: id || '',
      className: '',
      style: {},
      attributes: {},
      children: [],
      listeners: {},
      _textContent: '',
      _innerHTML: '',
      scrollTop: 0,
      onload: null,
      onerror: null,
      src: '',
      muted: false,
      loop: false,
      srcObject: null,
      pause: function () {},
      play: function () { return Promise.resolve(); },
      setAttribute: function (k, v) { el.attributes[k] = String(v); },
      getAttribute: function (k) { return el.attributes[k] || null; },
      removeAttribute: function (k) {
        delete el.attributes[k];
        if (k === 'src') el.src = '';
      },
      appendChild: function (child) {
        el.children.push(child);
        return child;
      },
      removeChild: function (child) {
        const idx = el.children.indexOf(child);
        if (idx !== -1) el.children.splice(idx, 1);
      },
      addEventListener: function (evt, fn) {
        if (!el.listeners[evt]) el.listeners[evt] = [];
        el.listeners[evt].push(fn);
      },
      dispatchEvent: function (evt) {
        const list = el.listeners[evt.type] || [];
        list.forEach(function (fn) { fn(evt); });
      },
      click: function () {
        el.dispatchEvent({ type: 'click', stopPropagation: function () {} });
      },
      focus: function () {
        mockDoc.activeElement = el;
      },
      getBoundingClientRect: function () {
        return { left: 10, top: 10, width: 100, height: 40 };
      },
      querySelectorAll: function (sel) {
        const results = [];
        function walk(node) {
          for (let i = 0; i < node.children.length; i += 1) {
            const c = node.children[i];
            if (matchesSel(c, sel)) results.push(c);
            walk(c);
          }
        }
        walk(el);
        return results;
      },
      querySelector: function (sel) {
        const found = el.querySelectorAll(sel);
        return found.length > 0 ? found[0] : null;
      },
    };
    el.classList = makeClassList(el);
    Object.defineProperty(el, 'firstChild', {
      get: function () { return el.children[0] || null; },
    });
    Object.defineProperty(el, 'textContent', {
      get: function () {
        if (el.children.length === 0) return el._textContent;
        return el.children.map(function (c) { return c.textContent; }).join('');
      },
      set: function (val) {
        el.children = [];
        el._textContent = String(val == null ? '' : val);
      },
    });
    Object.defineProperty(el, 'innerHTML', {
      get: function () { return el._innerHTML; },
      set: function (val) {
        el._innerHTML = String(val);
        el.children = [];
        if (el._innerHTML.indexOf('<svg') !== -1) {
          const svgChild = createMockEl('svg', '');
          svgChild._innerHTML = el._innerHTML;
          el.children.push(svgChild);
        }
      },
    });
    return el;
  }

  function matchesSel(node, sel) {
    if (sel === '[data-focusable="true"]') {
      return node.attributes['data-focusable'] === 'true';
    }
    const fidMatch = sel.match(/^\[data-focus-id="([^"]+)"\]$/);
    if (fidMatch) {
      return node.attributes['data-focus-id'] === fidMatch[1];
    }
    if (sel.charAt(0) === '.') {
      return node.classList.contains(sel.substring(1));
    }
    return node.tagName.toLowerCase() === sel.toLowerCase();
  }

  const ids = {};
  const initialClasses = {
    'gallery-root': 'gallery-root',
    'frame-layer-a': 'frame-layer',
    'frame-layer-b': 'frame-layer',
    'frame-img-a': 'frame-img',
    'frame-img-b': 'frame-img',
    'empty-state': 'empty-state is-hidden',
    'location-pill': 'location-pill is-hidden',
    'hover-controls': 'hover-controls',
    'toast-pill': 'toast-pill',
    'placard-overlay': 'overlay-backdrop is-hidden',
    'shelf-overlay': 'overlay-backdrop shelf-backdrop is-hidden',
    'exit-overlay': 'overlay-backdrop is-hidden',
    'keepalive-video': 'keepalive-video',
  };
  Object.keys(initialClasses).forEach(function (id) {
    const el = createMockEl(id.indexOf('img') !== -1 ? 'img' : 'div', id);
    el.className = initialClasses[id];
    ids[id] = el;
  });

  const docListeners = {};
  const mockDoc = {
    title: '',
    activeElement: ids['gallery-root'],
    getElementById: function (id) { return ids[id] || null; },
    createElement: function (tag) { return createMockEl(tag, ''); },
    addEventListener: function (evt, fn) {
      if (!docListeners[evt]) docListeners[evt] = [];
      docListeners[evt].push(fn);
    },
  };

  const deterministicMath = Object.create(Math);
  deterministicMath.random = function () { return 0.9; };

  let platformBackCalls = 0;
  let closeCalls = 0;
  const mockStorage = createMemoryStorage();
  const sandbox = {
    console: console,
    Math: deterministicMath,
    Date: Date,
    JSON: JSON,
    Set: Set,
    Map: Map,
    Array: Array,
    Object: Object,
    String: String,
    Number: Number,
    RegExp: RegExp,
    Error: Error,
    Promise: Promise,
    isFinite: isFinite,
    parseInt: parseInt,
    navigator: { language: 'sv-SE' },
    document: mockDoc,
    localStorage: mockStorage,
    Image: function () {
      return { decoding: '', src: '' };
    },
    setTimeout: function (fn, ms) {
      const id = ++timerSeq;
      activeTimers.push({ id: id, fn: fn, ms: ms, cleared: false });
      return id;
    },
    clearTimeout: function (id) {
      activeTimers.forEach(function (t) {
        if (t.id === id) t.cleared = true;
      });
    },
    setInterval: function (fn, ms) {
      const id = ++timerSeq;
      activeTimers.push({ id: id, fn: fn, ms: ms, cleared: false, interval: true });
      return id;
    },
    clearInterval: function (id) {
      activeTimers.forEach(function (t) {
        if (t.id === id) t.cleared = true;
      });
    },
    webOS: {
      platformBack: function () {
        platformBackCalls += 1;
      },
    },
    close: function () { closeCalls += 1; },
    COMMONS_CDN_BASE_URL: '',
  };
  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;

  const loadOrder = [
    'webOSTV.js', 'tv-platform.js',
    'l10n.generated.js',
    'starter-catalog.generated.js',
    'taste-engine.js',
    'catalog.js',
    'feed-client.js',
    'qr.js',
    'app.js',
  ];
  loadOrder.forEach(function (file) {
    const code = fs.readFileSync(path.join(jsDir, file), 'utf8');
    vm.runInNewContext(code, sandbox, { filename: file });
  });

  function sendKey(keyCode, keyName) {
    let prevented = false;
    (docListeners.keydown || []).forEach(function (fn) {
      fn({
        keyCode: keyCode,
        which: keyCode,
        key: keyName || '',
        preventDefault: function () { prevented = true; },
      });
    });
    return prevented;
  }

  function triggerActiveImageLoad() {
    if (ids['frame-img-a'].onload) ids['frame-img-a'].onload();
    if (ids['frame-img-b'].onload) ids['frame-img-b'].onload();
  }

  // 1. Boots straight into art in English fallback for sv-SE unsupported system locale
  assert.equal(mockDoc.title, 'Art Commons TV');
  const firstSrc = ids['frame-img-a'].src || ids['frame-img-b'].src;
  assert.ok(firstSrc.indexOf('https://') === 0);
  triggerActiveImageLoad();
  assert.equal(ids['location-pill'].classList.contains('is-visible'), true);
  assert.equal(ids['location-pill'].style.left, '38px');

  // 2. Press Up (38) to favorite -> toast shown
  sendKey(38, 'ArrowUp');
  assert.equal(ids['toast-pill'].classList.contains('is-visible'), true);
  assert.equal(ids['toast-pill'].textContent, 'Saved to Favorites');

  // 3. Press OK (13) to open Museum Placard with SVG QR code
  sendKey(13, 'Enter');
  assert.equal(ids['placard-overlay'].classList.contains('is-hidden'), false);
  const qrEl = ids['placard-overlay'].querySelector('.qr-card');
  assert.ok(qrEl && qrEl._innerHTML.indexOf('<svg ') !== -1);
  assert.equal(ids['placard-overlay'].querySelector('.placard-kicker').textContent, 'Artwork Info');

  // 4. Escape (27) closes Placard without Exit dialog
  sendKey(27, 'Escape');
  assert.equal(ids['placard-overlay'].classList.contains('is-hidden'), true);
  assert.equal(ids['exit-overlay'].classList.contains('is-hidden'), true);

  // 5. Down (40) opens Bottom Shelf with 3 smart feeds, 16 categories, 7 institutions
  sendKey(40, 'ArrowDown');
  assert.equal(ids['shelf-overlay'].classList.contains('is-hidden'), false);
  const shelfChips = ids['shelf-overlay'].querySelectorAll('[data-focusable="true"]');
  assert.ok(shelfChips.length >= 3 + 16 + 7 + 6 + 3 + 3 + 3 + 2);

  // Switch to Korean via lang-ko chip
  const koBtn = ids['shelf-overlay'].querySelector('[data-focus-id="lang-ko"]');
  assert.ok(koBtn !== null);
  koBtn.click();
  assert.equal(mockDoc.title, '아트 커먼즈 TV');
  assert.equal(
    ids['shelf-overlay'].querySelector('.shelf-app-title').textContent,
    '아트 커먼즈 TV'
  );

  // 6. Desktop Back closes Shelf -> second Back opens confirmation -> close directly.
  sendKey(461, 'GoBack');
  assert.equal(ids['shelf-overlay'].classList.contains('is-hidden'), true);
  assert.equal(ids['exit-overlay'].classList.contains('is-hidden'), true);

  sendKey(461, 'GoBack');
  assert.equal(ids['exit-overlay'].classList.contains('is-hidden'), false);
  assert.equal(
    ids['exit-overlay'].querySelector('.exit-title').textContent,
    '아트 커먼즈 TV를 종료할까요?'
  );

  const exitConfirm = ids['exit-overlay'].querySelector('[data-focus-id="exit-confirm"]');
  assert.ok(exitConfirm !== null);
  exitConfirm.click();
  assert.equal(closeCalls, 1);
  assert.equal(platformBackCalls, 0);

  // 7. Image onerror silently advances to next artwork without skip penalty and caps loop
  sendKey(27, 'Escape');
  // Expire 12s fast-skip timer on current artwork before manual Next
  activeTimers.forEach(function (t) {
    if (!t.cleared && t.ms === 12000) t.fn();
  });
  sendKey(39, 'ArrowRight');
  const nextImgEl = ids['frame-img-a'].onerror ? ids['frame-img-a'] : ids['frame-img-b'];
  assert.equal(nextImgEl.id, 'frame-img-b');
  const erroredSrc = nextImgEl.src;
  assert.ok(erroredSrc.length > 0);
  nextImgEl.onerror();
  const replacementSrc = nextImgEl.src;
  assert.ok(replacementSrc.length > 0);
  assert.notEqual(replacementSrc, erroredSrc);
  const tasteStored = JSON.parse(mockStorage.getItem('commons_frame.taste_profile.v1'));
  // Ensure no negative skip tag scores were recorded from image onerror
  (tasteStored.tag_scores || []).forEach(function (pair) {
    assert.ok(pair[1] >= 0, 'Unexpected penalty on ' + pair[0]);
  });

  // All remaining artworks failing terminates cleanly in empty-state with new offline copy & Retry
  for (let i = 0; i < starterCatalog.artworks.length; i += 1) {
    const errTarget = ids['frame-img-a'].onerror
      ? ids['frame-img-a']
      : (ids['frame-img-b'].onerror ? ids['frame-img-b'] : null);
    if (!errTarget) break;
    errTarget.onerror();
  }
  assert.equal(ids['empty-state'].classList.contains('is-hidden'), false);
  // Active lang was switched to 'ko' earlier
  assert.equal(
    ids['empty-state'].querySelector('.empty-title').textContent,
    l10n.ui.ko.empty_offline_title
  );
  assert.equal(
    ids['empty-state'].querySelector('.empty-body').textContent,
    l10n.ui.ko.empty_offline_body
  );
  const retryBtn = ids['empty-state'].querySelector('[data-focus-id="empty-retry"]');
  assert.ok(retryBtn !== null);
  assert.equal(retryBtn.textContent, l10n.ui.ko.empty_action_retry);

  // Switch back to English and verifyRetry recovers & openShelf focuses active feed chip
  retryBtn.click();
  triggerActiveImageLoad();
  sendKey(40, 'ArrowDown');
  const langEnBtn = ids['shelf-overlay'].querySelector('[data-focus-id="lang-en"]');
  langEnBtn.click();
  const catLandscapesBtn = ids['shelf-overlay'].querySelector('[data-focus-id="feed-cat:landscapes"]');
  catLandscapesBtn.click();
  triggerActiveImageLoad();
  sendKey(27, 'Escape');
  // Re-opening shelf must focus active feed chip ('feed-cat:landscapes'), not hardcoded 'feed-for_you'
  sendKey(40, 'ArrowDown');
  assert.equal(
    mockDoc.activeElement && mockDoc.activeElement.getAttribute('data-focus-id'),
    'feed-cat:landscapes'
  );
  sendKey(27, 'Escape');
});

test('app.js defers recordShown until onload and guards 1-item manual skip', function () {
  const jsDir = path.resolve(__dirname, '../js');
  const activeTimers = [];
  let timerSeq = 0;
  function createMockEl(tag, id) {
    const el = {
      tagName: (tag || 'div').toUpperCase(),
      id: id || '',
      className: '',
      style: {},
      attributes: {},
      children: [],
      listeners: {},
      _textContent: '',
      _innerHTML: '',
      scrollTop: 0,
      onload: null,
      onerror: null,
      src: '',
      muted: false,
      loop: false,
      srcObject: null,
      pause: function () {},
      play: function () { return Promise.resolve(); },
      setAttribute: function (k, v) { el.attributes[k] = String(v); },
      getAttribute: function (k) { return el.attributes[k] || null; },
      removeAttribute: function (k) {
        delete el.attributes[k];
        if (k === 'src') el.src = '';
      },
      appendChild: function (child) { el.children.push(child); return child; },
      removeChild: function (child) {
        const idx = el.children.indexOf(child);
        if (idx !== -1) el.children.splice(idx, 1);
      },
      addEventListener: function (evt, fn) {
        if (!el.listeners[evt]) el.listeners[evt] = [];
        el.listeners[evt].push(fn);
      },
      dispatchEvent: function (evt) {
        (el.listeners[evt.type] || []).forEach(function (fn) { fn(evt); });
      },
      click: function () {
        el.dispatchEvent({ type: 'click', stopPropagation: function () {} });
      },
      focus: function () { mockDoc.activeElement = el; },
      getBoundingClientRect: function () { return { left: 10, top: 10, width: 100, height: 40 }; },
      querySelectorAll: function (sel) {
        const out = [];
        function walk(n) {
          n.children.forEach(function (c) {
            if (sel === '[data-focusable="true"]' && c.attributes['data-focusable'] === 'true') out.push(c);
            const m = sel.match(/^\[data-focus-id="([^"]+)"\]$/);
            if (m && c.attributes['data-focus-id'] === m[1]) out.push(c);
            if (sel.charAt(0) === '.' && (c.className || '').split(/\s+/).indexOf(sel.substring(1)) !== -1) out.push(c);
            walk(c);
          });
        }
        walk(el);
        return out;
      },
      querySelector: function (sel) {
        const all = el.querySelectorAll(sel);
        return all.length > 0 ? all[0] : null;
      },
    };
    el.classList = {
      add: function (cls) {
        const p = (el.className || '').split(/\s+/).filter(Boolean);
        if (p.indexOf(cls) === -1) p.push(cls);
        el.className = p.join(' ');
      },
      remove: function (cls) {
        el.className = (el.className || '').split(/\s+/).filter(function (c) { return c !== cls; }).join(' ');
      },
      contains: function (cls) {
        return (el.className || '').split(/\s+/).filter(Boolean).indexOf(cls) !== -1;
      },
    };
    Object.defineProperty(el, 'firstChild', { get: function () { return el.children[0] || null; } });
    Object.defineProperty(el, 'textContent', {
      get: function () {
        if (el.children.length === 0) return el._textContent;
        return el.children.map(function (c) { return c.textContent; }).join('');
      },
      set: function (val) {
        el.children = [];
        el._textContent = String(val == null ? '' : val);
      },
    });
    Object.defineProperty(el, 'innerHTML', {
      get: function () { return el._innerHTML; },
      set: function (val) {
        el._innerHTML = String(val);
        el.children = [];
        if (el._innerHTML.indexOf('<svg') !== -1) {
          el.children.push(createMockEl('svg', ''));
        }
      },
    });
    return el;
  }

  const ids = {};
  [
    'gallery-root',
    'frame-layer-a',
    'frame-layer-b',
    'frame-img-a',
    'frame-img-b',
    'empty-state',
    'location-pill',
    'hover-controls',
    'toast-pill',
    'placard-overlay',
    'shelf-overlay',
    'exit-overlay',
    'keepalive-video',
  ].forEach(function (id) {
    ids[id] = createMockEl(id.indexOf('img') !== -1 ? 'img' : 'div', id);
  });
  const docListeners = {};
  const mockDoc = {
    title: '',
    activeElement: ids['gallery-root'],
    getElementById: function (id) { return ids[id] || null; },
    createElement: function (tag) { return createMockEl(tag, ''); },
    addEventListener: function (evt, fn) {
      if (!docListeners[evt]) docListeners[evt] = [];
      docListeners[evt].push(fn);
    },
  };
  const mockStorage = createMemoryStorage();
  const singleWorkCatalog = {
    version: 1,
    generated_at: '2026-12-05T00:00:00Z',
    artworks: [
      makeSampleArtwork({
        id: 'solo-classic',
        tags: ['solo_classic_tag'],
        image_url: 'https://cdn.example.org/art/solo-classic/display.webp',
        thumb_url: 'https://cdn.example.org/art/solo-classic/thumb.webp',
      }),
    ],
  };
  const sandbox = {
    console: console,
    Math: Math,
    Date: Date,
    JSON: JSON,
    Set: Set,
    Map: Map,
    Array: Array,
    Object: Object,
    String: String,
    Number: Number,
    RegExp: RegExp,
    Error: Error,
    Promise: Promise,
    isFinite: isFinite,
    parseInt: parseInt,
    navigator: { language: 'en-US' },
    document: mockDoc,
    localStorage: mockStorage,
    COMMONS_STARTER_CATALOG: singleWorkCatalog,
    Image: function () { return { decoding: '', src: '' }; },
    setTimeout: function (fn, ms) {
      const id = ++timerSeq;
      activeTimers.push({ id: id, fn: fn, ms: ms, cleared: false });
      return id;
    },
    clearTimeout: function (id) {
      activeTimers.forEach(function (t) { if (t.id === id) t.cleared = true; });
    },
    setInterval: function (fn, ms) { return ++timerSeq; },
    clearInterval: function () {},
    close: function () {},
    COMMONS_CDN_BASE_URL: '',
  };
  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;

  ['webOSTV.js', 'tv-platform.js', 'l10n.generated.js', 'taste-engine.js', 'catalog.js', 'feed-client.js', 'qr.js', 'app.js'].forEach(
    function (file) {
      vm.runInNewContext(fs.readFileSync(path.join(jsDir, file), 'utf8'), sandbox, { filename: file });
    }
  );

  // Before onload fires, solo-classic must NOT be marked seen
  assert.equal(mockStorage.getItem('commons_frame.taste_profile.v1'), null);

  // If image fails before onload, it is still NOT marked seen (New to You unaffected)
  const imgEl = ids['frame-img-a'].onerror ? ids['frame-img-a'] : ids['frame-img-b'];
  imgEl.onerror();
  assert.equal(mockStorage.getItem('commons_frame.taste_profile.v1'), null);

  // Retry loads image -> onload marks seen (debounced persist flushes on visibility hide)
  const retryBtn = ids['empty-state'].querySelector('[data-focus-id="empty-retry"]');
  retryBtn.click();
  const loadedImg = ids['frame-img-a'].onload ? ids['frame-img-a'] : ids['frame-img-b'];
  loadedImg.onload();
  mockDoc.hidden = true;
  (docListeners.visibilitychange || []).forEach(function (fn) { fn(); });
  mockDoc.hidden = false;
  (docListeners.visibilitychange || []).forEach(function (fn) { fn(); });
  let stored = JSON.parse(mockStorage.getItem('commons_frame.taste_profile.v1'));
  assert.ok(stored.recent_seen_micros['solo-classic'] > 0);

  // Manual Right on 1-item feed within 12s fast-skip window must NOT record skip penalty
  (docListeners.keydown || []).forEach(function (fn) {
    fn({ keyCode: 39, which: 39, key: 'ArrowRight', preventDefault: function () {} });
  });
  stored = JSON.parse(mockStorage.getItem('commons_frame.taste_profile.v1'));
  assert.ok(Array.isArray(stored.tag_scores));
  assert.equal(new Map(stored.tag_scores).get('solo_classic_tag') || 0, 0);
});

test('app.js supports multi-category toggling in shelf, preserves focus, and clears to for_you', function () {
  const jsDir = path.resolve(__dirname, '../js');
  function createMockEl(tag, id) {
    const el = {
      tagName: (tag || 'div').toUpperCase(),
      id: id || '',
      className: '',
      style: {},
      attributes: {},
      children: [],
      listeners: {},
      _textContent: '',
      _innerHTML: '',
      scrollTop: 0,
      onload: null,
      onerror: null,
      src: '',
      muted: false,
      loop: false,
      srcObject: null,
      pause: function () {},
      play: function () { return Promise.resolve(); },
      setAttribute: function (k, v) { el.attributes[k] = String(v); },
      getAttribute: function (k) { return el.attributes[k] || null; },
      removeAttribute: function (k) {
        delete el.attributes[k];
        if (k === 'src') el.src = '';
      },
      appendChild: function (child) { el.children.push(child); return child; },
      removeChild: function (child) {
        const idx = el.children.indexOf(child);
        if (idx !== -1) el.children.splice(idx, 1);
      },
      addEventListener: function (evt, fn) {
        if (!el.listeners[evt]) el.listeners[evt] = [];
        el.listeners[evt].push(fn);
      },
      dispatchEvent: function (evt) {
        (el.listeners[evt.type] || []).forEach(function (fn) { fn(evt); });
      },
      click: function () {
        el.dispatchEvent({ type: 'click', stopPropagation: function () {} });
      },
      focus: function () { mockDoc.activeElement = el; },
      getBoundingClientRect: function () { return { left: 10, top: 10, width: 100, height: 40 }; },
      querySelectorAll: function (sel) {
        const out = [];
        function walk(n) {
          n.children.forEach(function (c) {
            if (sel === '[data-focusable="true"]' && c.attributes['data-focusable'] === 'true') out.push(c);
            const m = sel.match(/^\[data-focus-id="([^"]+)"\]$/);
            if (m && c.attributes['data-focus-id'] === m[1]) out.push(c);
            if (sel.charAt(0) === '.' && (c.className || '').split(/\s+/).indexOf(sel.substring(1)) !== -1) out.push(c);
            if (sel.charAt(0) !== '.' && sel.charAt(0) !== '[' && c.tagName.toLowerCase() === sel.toLowerCase()) out.push(c);
            walk(c);
          });
        }
        walk(el);
        return out;
      },
      querySelector: function (sel) {
        const all = el.querySelectorAll(sel);
        return all.length > 0 ? all[0] : null;
      },
    };
    el.classList = {
      add: function (cls) {
        const p = (el.className || '').split(/\s+/).filter(Boolean);
        if (p.indexOf(cls) === -1) p.push(cls);
        el.className = p.join(' ');
      },
      remove: function (cls) {
        el.className = (el.className || '').split(/\s+/).filter(function (c) { return c !== cls; }).join(' ');
      },
      contains: function (cls) {
        return (el.className || '').split(/\s+/).filter(Boolean).indexOf(cls) !== -1;
      },
    };
    Object.defineProperty(el, 'firstChild', { get: function () { return el.children[0] || null; } });
    Object.defineProperty(el, 'textContent', {
      get: function () {
        if (el.children.length === 0) return el._textContent;
        return el.children.map(function (c) { return c.textContent; }).join('');
      },
      set: function (val) {
        el.children = [];
        el._textContent = String(val == null ? '' : val);
      },
    });
    Object.defineProperty(el, 'innerHTML', {
      get: function () { return el._innerHTML; },
      set: function (val) {
        el._innerHTML = String(val);
        el.children = [];
        if (el._innerHTML.indexOf('<svg') !== -1) {
          const svgChild = createMockEl('svg', '');
          svgChild._innerHTML = el._innerHTML;
          el.children.push(svgChild);
        }
      },
    });
    return el;
  }

  const ids = {};
  [
    'gallery-root',
    'frame-layer-a',
    'frame-layer-b',
    'frame-img-a',
    'frame-img-b',
    'empty-state',
    'location-pill',
    'hover-controls',
    'toast-pill',
    'placard-overlay',
    'shelf-overlay',
    'exit-overlay',
    'keepalive-video',
  ].forEach(function (id) {
    ids[id] = createMockEl(id.indexOf('img') !== -1 ? 'img' : 'div', id);
  });
  const docListeners = {};
  const mockDoc = {
    title: '',
    activeElement: ids['gallery-root'],
    getElementById: function (id) { return ids[id] || null; },
    createElement: function (tag) { return createMockEl(tag, ''); },
    addEventListener: function (evt, fn) {
      if (!docListeners[evt]) docListeners[evt] = [];
      docListeners[evt].push(fn);
    },
  };
  const mockStorage = createMemoryStorage();
  const deterministicMath = Object.create(Math);
  deterministicMath.random = function () { return 0.9; };
  let timerSeq = 0;

  const sandbox = {
    console: console,
    Math: deterministicMath,
    Date: Date,
    JSON: JSON,
    Set: Set,
    Map: Map,
    Array: Array,
    Object: Object,
    String: String,
    Number: Number,
    RegExp: RegExp,
    Error: Error,
    Promise: Promise,
    isFinite: isFinite,
    parseInt: parseInt,
    navigator: { language: 'en-US' },
    document: mockDoc,
    localStorage: mockStorage,
    Image: function () { return { decoding: '', src: '' }; },
    setTimeout: function () { return ++timerSeq; },
    clearTimeout: function () {},
    setInterval: function () { return ++timerSeq; },
    clearInterval: function () {},
    close: function () {},
    COMMONS_CDN_BASE_URL: '',
  };
  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;

  [
    'webOSTV.js', 'tv-platform.js',
    'l10n.generated.js',
    'starter-catalog.generated.js',
    'taste-engine.js',
    'catalog.js',
    'feed-client.js',
    'qr.js',
    'app.js',
  ].forEach(function (file) {
    vm.runInNewContext(fs.readFileSync(path.join(jsDir, file), 'utf8'), sandbox, { filename: file });
  });

  function sendKey(keyCode, keyName) {
    (docListeners.keydown || []).forEach(function (fn) {
      fn({ keyCode: keyCode, which: keyCode, key: keyName || '', preventDefault: function () {} });
    });
  }

  function hasCheckmark(btn) {
    const svg = btn.querySelector('svg');
    return Boolean(svg && svg._innerHTML.indexOf('20 6 9 17 4 12') !== -1);
  }

  // Open shelf
  sendKey(40, 'ArrowDown');
  assert.equal(ids['shelf-overlay'].classList.contains('is-hidden'), false);
  const hintEl = ids['shelf-overlay'].querySelector('.shelf-section-hint');
  assert.ok(hintEl !== null);
  assert.equal(hintEl.textContent, 'Select one or more to mix');
  assert.equal(ids['shelf-overlay'].querySelector('[data-focus-id="categories-clear"]'), null);

  // 1. Toggle ukiyo_e -> shelf remains open, focus stays on toggled chip, Clear appears
  ids['shelf-overlay'].querySelector('[data-focus-id="feed-cat:ukiyo_e"]').click();
  assert.equal(ids['shelf-overlay'].classList.contains('is-hidden'), false);
  assert.equal(
    JSON.parse(mockStorage.getItem('commons_frame.frame_settings.v1')).active_feed_id,
    'cat:ukiyo_e'
  );
  assert.equal(mockDoc.activeElement.getAttribute('data-focus-id'), 'feed-cat:ukiyo_e');
  const ukiyoBtn1 = ids['shelf-overlay'].querySelector('[data-focus-id="feed-cat:ukiyo_e"]');
  assert.equal(ukiyoBtn1.classList.contains('is-selected'), true);
  assert.equal(hasCheckmark(ukiyoBtn1), true);
  const clearBtn1 = ids['shelf-overlay'].querySelector('[data-focus-id="categories-clear"]');
  assert.ok(clearBtn1 !== null);
  assert.equal(clearBtn1.textContent, 'Clear');

  // 2. Toggle landscapes -> cats:landscapes,ukiyo_e, both selected & checked, focus stays on landscapes
  ids['shelf-overlay'].querySelector('[data-focus-id="feed-cat:landscapes"]').click();
  assert.equal(ids['shelf-overlay'].classList.contains('is-hidden'), false);
  assert.equal(
    JSON.parse(mockStorage.getItem('commons_frame.frame_settings.v1')).active_feed_id,
    'cats:landscapes,ukiyo_e'
  );
  assert.equal(mockDoc.activeElement.getAttribute('data-focus-id'), 'feed-cat:landscapes');
  const ukiyoBtn2 = ids['shelf-overlay'].querySelector('[data-focus-id="feed-cat:ukiyo_e"]');
  const landBtn2 = ids['shelf-overlay'].querySelector('[data-focus-id="feed-cat:landscapes"]');
  assert.equal(ukiyoBtn2.classList.contains('is-selected'), true);
  assert.equal(hasCheckmark(ukiyoBtn2), true);
  assert.equal(landBtn2.classList.contains('is-selected'), true);
  assert.equal(hasCheckmark(landBtn2), true);

  // Canvas updated behind shelf to an artwork matching landscapes or ukiyo_e
  const activeImgSrc = ids['frame-img-a'].src || ids['frame-img-b'].src;
  const matchingUrls = starterCatalog.artworks
    .filter(function (a) {
      return a.categories.indexOf('landscapes') !== -1 || a.categories.indexOf('ukiyo_e') !== -1;
    })
    .map(function (a) { return a.image_url; });
  assert.ok(matchingUrls.indexOf(activeImgSrc) !== -1);

  // Closing and re-opening shelf focuses a selected category chip cleanly
  sendKey(27, 'Escape');
  assert.equal(ids['shelf-overlay'].classList.contains('is-hidden'), true);
  sendKey(40, 'ArrowDown');
  assert.equal(mockDoc.activeElement.getAttribute('data-focus-id'), 'feed-cat:landscapes');

  // 3. Toggle ukiyo_e off -> reverts to cat:landscapes, focus preserved on toggled chip
  ids['shelf-overlay'].querySelector('[data-focus-id="feed-cat:ukiyo_e"]').click();
  assert.equal(
    JSON.parse(mockStorage.getItem('commons_frame.frame_settings.v1')).active_feed_id,
    'cat:landscapes'
  );
  assert.equal(mockDoc.activeElement.getAttribute('data-focus-id'), 'feed-cat:ukiyo_e');
  const ukiyoBtn3 = ids['shelf-overlay'].querySelector('[data-focus-id="feed-cat:ukiyo_e"]');
  const landBtn3 = ids['shelf-overlay'].querySelector('[data-focus-id="feed-cat:landscapes"]');
  assert.equal(ukiyoBtn3.classList.contains('is-selected'), false);
  assert.equal(hasCheckmark(ukiyoBtn3), false);
  assert.equal(landBtn3.classList.contains('is-selected'), true);

  // 4. Click Clear -> resets to for_you, Clear disappears, For You is selected & focused
  ids['shelf-overlay'].querySelector('[data-focus-id="categories-clear"]').click();
  assert.equal(ids['shelf-overlay'].classList.contains('is-hidden'), false);
  assert.equal(
    JSON.parse(mockStorage.getItem('commons_frame.frame_settings.v1')).active_feed_id,
    'for_you'
  );
  assert.equal(ids['shelf-overlay'].querySelector('[data-focus-id="categories-clear"]'), null);
  const forYouBtn = ids['shelf-overlay'].querySelector('[data-focus-id="feed-for_you"]');
  assert.equal(forYouBtn.classList.contains('is-selected'), true);
  assert.equal(mockDoc.activeElement.getAttribute('data-focus-id'), 'feed-for_you');

  // 5. Hide all artworks in cats:east_asian_ink,renaissance -> calm empty-state + Back to For You
  ids['shelf-overlay'].querySelector('[data-focus-id="feed-cat:east_asian_ink"]').click();
  ids['shelf-overlay'].querySelector('[data-focus-id="feed-cat:renaissance"]').click();
  assert.equal(
    JSON.parse(mockStorage.getItem('commons_frame.frame_settings.v1')).active_feed_id,
    'cats:east_asian_ink,renaissance'
  );
  sendKey(27, 'Escape');
  // Hide every item shown in that multi-category view via placard Less like this
  for (let i = 0; i < starterCatalog.artworks.length; i += 1) {
    if (!ids['empty-state'].classList.contains('is-hidden')) break;
    sendKey(13, 'Enter');
    const hideBtn = ids['placard-overlay'].querySelector('[data-focus-id="placard-hide"]');
    if (!hideBtn) break;
    hideBtn.click();
  }
  assert.equal(ids['empty-state'].classList.contains('is-hidden'), false);
  assert.equal(
    ids['empty-state'].querySelector('.empty-title').textContent,
    l10n.ui.en.empty_all_hidden_title
  );
  const backForYouBtn = ids['empty-state'].querySelector('[data-focus-id="empty-for-you"]');
  assert.ok(backForYouBtn !== null);
  assert.equal(backForYouBtn.textContent, l10n.ui.en.empty_action_for_you);
  backForYouBtn.click();
  assert.equal(
    JSON.parse(mockStorage.getItem('commons_frame.frame_settings.v1')).active_feed_id,
    'for_you'
  );
  assert.equal(ids['empty-state'].classList.contains('is-hidden'), true);
});

test('app.js deterministic upcomingQueue preloads exact next artworks before ArrowRight', function () {
  const jsDir = path.resolve(__dirname, '../js');
  function createMockEl(tag, id) {
    const el = {
      tagName: (tag || 'div').toUpperCase(),
      id: id || '',
      className: '',
      style: {},
      attributes: {},
      children: [],
      listeners: {},
      _textContent: '',
      _innerHTML: '',
      scrollTop: 0,
      onload: null,
      onerror: null,
      src: '',
      muted: false,
      loop: false,
      srcObject: null,
      pause: function () {},
      play: function () { return Promise.resolve(); },
      setAttribute: function (k, v) { el.attributes[k] = String(v); },
      getAttribute: function (k) { return el.attributes[k] || null; },
      removeAttribute: function (k) {
        delete el.attributes[k];
        if (k === 'src') el.src = '';
      },
      appendChild: function (child) { el.children.push(child); return child; },
      removeChild: function (child) {
        const idx = el.children.indexOf(child);
        if (idx !== -1) el.children.splice(idx, 1);
      },
      addEventListener: function (evt, fn) {
        if (!el.listeners[evt]) el.listeners[evt] = [];
        el.listeners[evt].push(fn);
      },
      dispatchEvent: function (evt) {
        (el.listeners[evt.type] || []).forEach(function (fn) { fn(evt); });
      },
      click: function () {
        el.dispatchEvent({ type: 'click', stopPropagation: function () {} });
      },
      focus: function () { mockDoc.activeElement = el; },
      getBoundingClientRect: function () { return { left: 10, top: 10, width: 100, height: 40 }; },
      querySelectorAll: function (sel) {
        const out = [];
        function walk(n) {
          n.children.forEach(function (c) {
            if (sel === '[data-focusable="true"]' && c.attributes['data-focusable'] === 'true') out.push(c);
            const m = sel.match(/^\[data-focus-id="([^"]+)"\]$/);
            if (m && c.attributes['data-focus-id'] === m[1]) out.push(c);
            if (sel.charAt(0) === '.' && (c.className || '').split(/\s+/).indexOf(sel.substring(1)) !== -1) out.push(c);
            walk(c);
          });
        }
        walk(el);
        return out;
      },
      querySelector: function (sel) {
        const all = el.querySelectorAll(sel);
        return all.length > 0 ? all[0] : null;
      },
    };
    el.classList = {
      add: function (cls) {
        const p = (el.className || '').split(/\s+/).filter(Boolean);
        if (p.indexOf(cls) === -1) p.push(cls);
        el.className = p.join(' ');
      },
      remove: function (cls) {
        el.className = (el.className || '').split(/\s+/).filter(function (c) { return c !== cls; }).join(' ');
      },
      contains: function (cls) {
        return (el.className || '').split(/\s+/).filter(Boolean).indexOf(cls) !== -1;
      },
    };
    Object.defineProperty(el, 'firstChild', { get: function () { return el.children[0] || null; } });
    Object.defineProperty(el, 'textContent', {
      get: function () {
        if (el.children.length === 0) return el._textContent;
        return el.children.map(function (c) { return c.textContent; }).join('');
      },
      set: function (val) {
        el.children = [];
        el._textContent = String(val == null ? '' : val);
      },
    });
    Object.defineProperty(el, 'innerHTML', {
      get: function () { return el._innerHTML; },
      set: function (val) {
        el._innerHTML = String(val);
        el.children = [];
        if (el._innerHTML.indexOf('<svg') !== -1) {
          el.children.push(createMockEl('svg', ''));
        }
      },
    });
    return el;
  }

  const ids = {};
  [
    'gallery-root',
    'frame-layer-a',
    'frame-layer-b',
    'frame-img-a',
    'frame-img-b',
    'empty-state',
    'location-pill',
    'hover-controls',
    'toast-pill',
    'placard-overlay',
    'shelf-overlay',
    'exit-overlay',
    'keepalive-video',
  ].forEach(function (id) {
    ids[id] = createMockEl(id.indexOf('img') !== -1 ? 'img' : 'div', id);
  });
  const docListeners = {};
  const mockDoc = {
    title: '',
    activeElement: ids['gallery-root'],
    getElementById: function (id) { return ids[id] || null; },
    createElement: function (tag) { return createMockEl(tag, ''); },
    addEventListener: function (evt, fn) {
      if (!docListeners[evt]) docListeners[evt] = [];
      docListeners[evt].push(fn);
    },
  };
  const mockStorage = createMemoryStorage();
  const deterministicMath = Object.create(Math);
  deterministicMath.random = function () { return 0.9; };

  const preloadedUrls = [];
  const preloadInstances = [];
  function MockImage() {
    const imgObj = { decoding: '', _src: '' };
    Object.defineProperty(imgObj, 'src', {
      get: function () { return imgObj._src; },
      set: function (val) {
        imgObj._src = String(val);
        preloadedUrls.push(imgObj._src);
      },
    });
    preloadInstances.push(imgObj);
    return imgObj;
  }

  const lookaheadCatalog = {
    version: 1,
    generated_at: '2026-12-06T00:00:00Z',
    artworks: [1, 2, 3, 4, 5, 6].map(function (n) {
      return makeSampleArtwork({
        id: 'queue-' + n,
        title: 'Queue Artwork ' + n,
        artist: 'Artist ' + n,
        categories: n === 6 ? ['ukiyo_e'] : ['landscapes'],
        tags: ['tag-' + n],
        image_url: 'https://cdn.example.org/art/queue-' + n + '/display.webp',
        thumb_url: 'https://cdn.example.org/art/queue-' + n + '/thumb.webp',
      });
    }),
  };

  let timerSeq = 0;
  const sandbox = {
    console: console,
    Math: deterministicMath,
    Date: Date,
    JSON: JSON,
    Set: Set,
    Map: Map,
    Array: Array,
    Object: Object,
    String: String,
    Number: Number,
    RegExp: RegExp,
    Error: Error,
    Promise: Promise,
    isFinite: isFinite,
    parseInt: parseInt,
    navigator: { language: 'en-US' },
    document: mockDoc,
    localStorage: mockStorage,
    COMMONS_STARTER_CATALOG: lookaheadCatalog,
    Image: MockImage,
    setTimeout: function () { return ++timerSeq; },
    clearTimeout: function () {},
    setInterval: function () { return ++timerSeq; },
    clearInterval: function () {},
    close: function () {},
    COMMONS_CDN_BASE_URL: '',
  };
  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;

  ['webOSTV.js', 'tv-platform.js', 'l10n.generated.js', 'taste-engine.js', 'catalog.js', 'feed-client.js', 'qr.js', 'app.js'].forEach(
    function (file) {
      vm.runInNewContext(fs.readFileSync(path.join(jsDir, file), 'utf8'), sandbox, { filename: file });
    }
  );

  function sendKey(keyCode, keyName) {
    (docListeners.keydown || []).forEach(function (fn) {
      fn({ keyCode: keyCode, which: keyCode, key: keyName || '', preventDefault: function () {} });
    });
  }

  // Initial image starts loading on frame-img-a; lookahead waits until hero loads
  const firstSrc = ids['frame-img-a'].src;
  assert.ok(firstSrc.indexOf('https://cdn.example.org/art/queue-') === 0);
  assert.equal(preloadedUrls.length, 0, 'hero-first: no speculative preload before hero onload');
  ids['frame-img-a'].onload();
  assert.equal(ids['frame-layer-a'].classList.contains('is-active'), true);

  // BEFORE ArrowRight is pressed: upcomingQueue has preloaded 2 distinct next artworks
  assert.equal(preloadedUrls.length, 2);
  assert.equal(new Set(preloadedUrls).size, 2);
  assert.equal(preloadedUrls.indexOf(firstSrc), -1);

  const expectedSecondSrc = preloadedUrls[0];
  const expectedThirdSrc = preloadedUrls[1];

  // Press ArrowRight -> exact preloaded artwork is requested immediately,
  // while frame-layer-a stays active until frame-img-b onload completes!
  sendKey(39, 'ArrowRight');
  assert.equal(ids['frame-img-b'].src, expectedSecondSrc);
  assert.equal(ids['frame-layer-a'].classList.contains('is-active'), true);
  assert.equal(ids['frame-layer-b'].classList.contains('is-active'), false);

  ids['frame-img-b'].onload();
  assert.equal(ids['frame-layer-b'].classList.contains('is-active'), true);
  assert.equal(ids['frame-layer-a'].classList.contains('is-active'), false);
  // Lookahead refilled to 2 ahead after popping expectedSecondSrc (+1 non-empty preload)
  const nonEmptyPreloads = preloadedUrls.filter(Boolean);
  assert.equal(nonEmptyPreloads.length, 3);
  // Evicted preload Image cleared its src to release decoded bitmap memory
  assert.equal(preloadInstances[0].src, '');

  // Second ArrowRight serves exact expectedThirdSrc from upcomingQueue!
  sendKey(39, 'ArrowRight');
  assert.equal(ids['frame-img-a'].src, expectedThirdSrc);
  ids['frame-img-a'].onload();

  // Switching feed clears upcomingQueue and preloads matching ukiyo_e work
  const preFeedNonEmpty = preloadedUrls.filter(Boolean).length;
  sendKey(40, 'ArrowDown');
  ids['shelf-overlay'].querySelector('[data-focus-id="feed-cat:ukiyo_e"]').click();
  assert.equal(
    ids['frame-img-b'].src,
    'https://cdn.example.org/art/queue-6/display.webp'
  );
  assert.equal(preloadedUrls.filter(Boolean).length, preFeedNonEmpty);
});
