/* ES2019 UMD self-contained QR Code Model 2 (Byte Mode, EC Level M) SVG generator. */
(function (root, factory) {
  'use strict';
  var api = factory();
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  }
  if (root) {
    root.CommonsQR = api;
  }
})(typeof window !== 'undefined' ? window : globalThis, function () {
  'use strict';

  // Alignment pattern coordinates for Versions 1..14 (ISO/IEC 18004 Table E.1)
  var ALIGNMENT_POSITIONS = {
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

  // Error Correction Level M parameters (Versions 1..14, ISO/IEC 18004 Table 9):
  // [ecPerBlock, g1Count, g1DataCodewords, g2Count, g2DataCodewords]
  var EC_TABLE_M = {
    1: [10, 1, 16, 0, 0],
    2: [16, 1, 28, 0, 0],
    3: [26, 1, 44, 0, 0],
    4: [18, 2, 32, 0, 0],
    5: [24, 2, 43, 0, 0],
    6: [16, 4, 27, 0, 0],
    7: [18, 4, 31, 0, 0],
    8: [22, 2, 38, 2, 39],
    9: [22, 3, 36, 2, 37],
    10: [26, 4, 43, 1, 44],
    11: [30, 1, 50, 4, 51],
    12: [22, 6, 36, 2, 37],
    13: [22, 8, 37, 1, 38],
    14: [24, 4, 40, 5, 41],
  };

  // GF(256) log / antilog tables with primitive polynomial 0x11D
  var GF_EXP = new Array(512);
  var GF_LOG = new Array(256);
  (function initGalois() {
    var x = 1;
    for (var i = 0; i < 255; i += 1) {
      GF_EXP[i] = x;
      GF_EXP[i + 255] = x;
      GF_LOG[x] = i;
      x = x << 1;
      if (x & 256) {
        x = x ^ 0x11d;
      }
    }
    GF_LOG[0] = 0;
  })();

  function gfMul(a, b) {
    if (a === 0 || b === 0) return 0;
    return GF_EXP[GF_LOG[a] + GF_LOG[b]];
  }

  function rsGeneratorPoly(degree) {
    var poly = [1];
    for (var i = 0; i < degree; i += 1) {
      var next = new Array(poly.length + 1).fill(0);
      var factor = GF_EXP[i];
      for (var j = 0; j < poly.length; j += 1) {
        next[j] ^= poly[j];
        next[j + 1] ^= gfMul(poly[j], factor);
      }
      poly = next;
    }
    return poly;
  }

  function rsComputeRemainder(data, ecCount) {
    var gen = rsGeneratorPoly(ecCount);
    var res = new Array(ecCount).fill(0);
    for (var i = 0; i < data.length; i += 1) {
      var factor = data[i] ^ res[0];
      res.shift();
      res.push(0);
      if (factor !== 0) {
        for (var j = 0; j < ecCount; j += 1) {
          res[j] ^= gfMul(gen[j + 1], factor);
        }
      }
    }
    return res;
  }

  function toUtf8Bytes(text) {
    var str = typeof text === 'string' ? text : String(text || '');
    var bytes = [];
    for (var i = 0; i < str.length; i += 1) {
      var code = str.charCodeAt(i);
      if (code < 0x80) {
        bytes.push(code);
      } else if (code < 0x800) {
        bytes.push(0xc0 | (code >> 6));
        bytes.push(0x80 | (code & 0x3f));
      } else if (code >= 0xd800 && code <= 0xdbff && i + 1 < str.length) {
        var next = str.charCodeAt(i + 1);
        if (next >= 0xdc00 && next <= 0xdfff) {
          var cp = 0x10000 + (((code - 0xd800) << 10) | (next - 0xdc00));
          bytes.push(0xf0 | (cp >> 18));
          bytes.push(0x80 | ((cp >> 12) & 0x3f));
          bytes.push(0x80 | ((cp >> 6) & 0x3f));
          bytes.push(0x80 | (cp & 0x3f));
          i += 1;
        } else {
          bytes.push(0xe0 | (code >> 12));
          bytes.push(0x80 | ((code >> 6) & 0x3f));
          bytes.push(0x80 | (code & 0x3f));
        }
      } else {
        bytes.push(0xe0 | (code >> 12));
        bytes.push(0x80 | ((code >> 6) & 0x3f));
        bytes.push(0x80 | (code & 0x3f));
      }
    }
    return bytes;
  }

  function selectVersion(byteCount) {
    for (var v = 1; v <= 14; v += 1) {
      var row = EC_TABLE_M[v];
      var totalDataBytes = row[1] * row[2] + row[3] * row[4];
      var headerBits = 4 + (v >= 10 ? 16 : 8);
      var maxPayloadBytes = Math.floor((totalDataBytes * 8 - headerBits) / 8);
      if (byteCount <= maxPayloadBytes) {
        return v;
      }
    }
    throw new Error('QR payload exceeds supported Version 14 capacity');
  }

  function pushBits(bits, val, bitLen) {
    for (var i = bitLen - 1; i >= 0; i -= 1) {
      bits.push(((val >> i) & 1) === 1);
    }
  }

  function buildCodewords(bytes, version) {
    var row = EC_TABLE_M[version];
    var ecPerBlock = row[0];
    var g1Count = row[1];
    var g1Data = row[2];
    var g2Count = row[3];
    var g2Data = row[4];
    var totalDataBytes = g1Count * g1Data + g2Count * g2Data;
    var totalDataBits = totalDataBytes * 8;

    var bits = [];
    // Mode indicator: 0100 (Byte mode)
    pushBits(bits, 4, 4);
    // Character count indicator: 8 bits (v1..9) or 16 bits (v10..14)
    pushBits(bits, bytes.length, version >= 10 ? 16 : 8);
    for (var i = 0; i < bytes.length; i += 1) {
      pushBits(bits, bytes[i], 8);
    }

    // Terminator (up to 4 zero bits)
    var terminatorLen = Math.min(4, totalDataBits - bits.length);
    for (var t = 0; t < terminatorLen; t += 1) {
      bits.push(false);
    }
    while (bits.length % 8 !== 0) {
      bits.push(false);
    }

    var dataBytes = [];
    for (var b = 0; b < bits.length; b += 8) {
      var byteVal = 0;
      for (var k = 0; k < 8; k += 1) {
        byteVal = (byteVal << 1) | (bits[b + k] ? 1 : 0);
      }
      dataBytes.push(byteVal);
    }

    var padToggle = true;
    while (dataBytes.length < totalDataBytes) {
      dataBytes.push(padToggle ? 0xec : 0x11);
      padToggle = !padToggle;
    }

    var blocks = [];
    var ecBlocks = [];
    var blockDataSizes = [];
    var offset = 0;

    for (var b1 = 0; b1 < g1Count; b1 += 1) {
      var slice1 = dataBytes.slice(offset, offset + g1Data);
      offset += g1Data;
      blocks.push(slice1);
      ecBlocks.push(rsComputeRemainder(slice1, ecPerBlock));
      blockDataSizes.push(g1Data);
    }
    for (var b2 = 0; b2 < g2Count; b2 += 1) {
      var slice2 = dataBytes.slice(offset, offset + g2Data);
      offset += g2Data;
      blocks.push(slice2);
      ecBlocks.push(rsComputeRemainder(slice2, ecPerBlock));
      blockDataSizes.push(g2Data);
    }

    var interleaved = [];
    var maxDataLen = Math.max(g1Data, g2Data);
    for (var col = 0; col < maxDataLen; col += 1) {
      for (var blk = 0; blk < blocks.length; blk += 1) {
        if (col < blocks[blk].length) {
          interleaved.push(blocks[blk][col]);
        }
      }
    }
    for (var ecCol = 0; ecCol < ecPerBlock; ecCol += 1) {
      for (var ecBlk = 0; ecBlk < ecBlocks.length; ecBlk += 1) {
        interleaved.push(ecBlocks[ecBlk][ecCol]);
      }
    }

    return {
      codewords: interleaved,
      blockDataSizes: blockDataSizes,
    };
  }

  function createGrid(size, fillVal) {
    var grid = new Array(size);
    for (var r = 0; r < size; r += 1) {
      grid[r] = new Array(size).fill(fillVal);
    }
    return grid;
  }

  function drawFinder(modules, isFunc, row0, col0, size) {
    for (var dr = -1; dr <= 7; dr += 1) {
      for (var dc = -1; dc <= 7; dc += 1) {
        var r = row0 + dr;
        var c = col0 + dc;
        if (r < 0 || r >= size || c < 0 || c >= size) continue;
        var dark = false;
        if (dr >= 0 && dr <= 6 && dc >= 0 && dc <= 6) {
          var isBorder = dr === 0 || dr === 6 || dc === 0 || dc === 6;
          var isCenter = dr >= 2 && dr <= 4 && dc >= 2 && dc <= 4;
          dark = isBorder || isCenter;
        }
        modules[r][c] = dark;
        isFunc[r][c] = true;
      }
    }
  }

  function drawAlignment(modules, isFunc, centerR, centerC) {
    for (var dr = -2; dr <= 2; dr += 1) {
      for (var dc = -2; dc <= 2; dc += 1) {
        var dist = Math.max(Math.abs(dr), Math.abs(dc));
        modules[centerR + dr][centerC + dc] = dist !== 1;
        isFunc[centerR + dr][centerC + dc] = true;
      }
    }
  }

  function drawFunctionPatterns(version, size) {
    var modules = createGrid(size, false);
    var isFunc = createGrid(size, false);

    // Three 7x7 finders + 1-module white separators
    drawFinder(modules, isFunc, 0, 0, size);
    drawFinder(modules, isFunc, 0, size - 7, size);
    drawFinder(modules, isFunc, size - 7, 0, size);

    // Timing patterns
    for (var i = 8; i < size - 8; i += 1) {
      var dark = i % 2 === 0;
      modules[6][i] = dark;
      isFunc[6][i] = true;
      modules[i][6] = dark;
      isFunc[i][6] = true;
    }

    // Alignment patterns
    var coords = ALIGNMENT_POSITIONS[version] || [];
    for (var ri = 0; ri < coords.length; ri += 1) {
      for (var ci = 0; ci < coords.length; ci += 1) {
        var r = coords[ri];
        var c = coords[ci];
        var overlapsFinder =
          (r <= 8 && c <= 8) ||
          (r <= 8 && c >= size - 8) ||
          (r >= size - 8 && c <= 8);
        if (!overlapsFinder) {
          drawAlignment(modules, isFunc, r, c);
        }
      }
    }

    // Reserve format info modules + dark module
    for (var f = 0; f <= 8; f += 1) {
      if (f !== 6) {
        isFunc[8][f] = true;
        isFunc[f][8] = true;
      }
    }
    for (var f2 = size - 8; f2 < size; f2 += 1) {
      isFunc[8][f2] = true;
      isFunc[f2][8] = true;
    }
    modules[4 * version + 9][8] = true;
    isFunc[4 * version + 9][8] = true;

    // Reserve and write version info for Version >= 7
    if (version >= 7) {
      var rem = version;
      for (var vb = 0; vb < 12; vb += 1) {
        rem = (rem << 1) ^ ((rem >> 11) * 0x1f25);
      }
      var verBits = (version << 12) | rem;
      for (var idx = 0; idx < 18; idx += 1) {
        var bit = ((verBits >> idx) & 1) === 1;
        var a = size - 11 + (idx % 3);
        var b = Math.floor(idx / 3);
        modules[b][a] = bit;
        isFunc[b][a] = true;
        modules[a][b] = bit;
        isFunc[a][b] = true;
      }
    }

    return { modules: modules, isFunc: isFunc };
  }

  function writeFormatBits(modules, size, mask) {
    // EC Level M indicator = 00
    var data = (0 << 3) | mask;
    var rem = data;
    for (var i = 0; i < 10; i += 1) {
      rem = (rem << 1) ^ ((rem >> 9) * 0x537);
    }
    var bits = ((data << 10) | rem) ^ 0x5412;

    for (var j = 0; j <= 5; j += 1) {
      modules[8][j] = ((bits >> (14 - j)) & 1) === 1;
    }
    modules[8][7] = ((bits >> 8) & 1) === 1;
    modules[8][8] = ((bits >> 7) & 1) === 1;
    modules[7][8] = ((bits >> 6) & 1) === 1;
    for (var k = 0; k <= 5; k += 1) {
      modules[5 - k][8] = ((bits >> (5 - k)) & 1) === 1;
    }

    for (var m = 0; m <= 6; m += 1) {
      modules[size - 1 - m][8] = ((bits >> (14 - m)) & 1) === 1;
    }
    for (var n = 0; n <= 7; n += 1) {
      modules[8][size - 8 + n] = ((bits >> (7 - n)) & 1) === 1;
    }
  }

  function placeCodewords(modules, isFunc, codewords, size) {
    var bitStream = [];
    for (var i = 0; i < codewords.length; i += 1) {
      pushBits(bitStream, codewords[i], 8);
    }

    var bitIdx = 0;
    var dirUp = true;
    var col = size - 1;
    while (col > 0) {
      if (col === 6) col -= 1;
      for (var rowOffset = 0; rowOffset < size; rowOffset += 1) {
        var r = dirUp ? size - 1 - rowOffset : rowOffset;
        for (var dx = 0; dx < 2; dx += 1) {
          var c = col - dx;
          if (!isFunc[r][c]) {
            var bit = bitIdx < bitStream.length ? bitStream[bitIdx] : false;
            modules[r][c] = bit;
            bitIdx += 1;
          }
        }
      }
      dirUp = !dirUp;
      col -= 2;
    }
  }

  function maskBit(maskId, r, c) {
    switch (maskId) {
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

  function cloneAndApplyMask(baseModules, isFunc, size, maskId) {
    var grid = createGrid(size, false);
    for (var r = 0; r < size; r += 1) {
      for (var c = 0; c < size; c += 1) {
        var val = baseModules[r][c];
        if (!isFunc[r][c] && maskBit(maskId, r, c)) {
          val = !val;
        }
        grid[r][c] = val;
      }
    }
    writeFormatBits(grid, size, maskId);
    return grid;
  }

  function scorePenalty(modules, size) {
    var penalty = 0;
    var r;
    var c;

    // N1: 5+ consecutive same-color modules in row or column
    for (r = 0; r < size; r += 1) {
      var runColorR = modules[r][0];
      var runLenR = 1;
      for (c = 1; c < size; c += 1) {
        if (modules[r][c] === runColorR) {
          runLenR += 1;
        } else {
          if (runLenR >= 5) penalty += 3 + (runLenR - 5);
          runColorR = modules[r][c];
          runLenR = 1;
        }
      }
      if (runLenR >= 5) penalty += 3 + (runLenR - 5);
    }

    for (c = 0; c < size; c += 1) {
      var runColorC = modules[0][c];
      var runLenC = 1;
      for (r = 1; r < size; r += 1) {
        if (modules[r][c] === runColorC) {
          runLenC += 1;
        } else {
          if (runLenC >= 5) penalty += 3 + (runLenC - 5);
          runColorC = modules[r][c];
          runLenC = 1;
        }
      }
      if (runLenC >= 5) penalty += 3 + (runLenC - 5);
    }

    // N2: 2x2 blocks of same color
    for (r = 0; r < size - 1; r += 1) {
      for (c = 0; c < size - 1; c += 1) {
        var v = modules[r][c];
        if (
          modules[r][c + 1] === v &&
          modules[r + 1][c] === v &&
          modules[r + 1][c + 1] === v
        ) {
          penalty += 3;
        }
      }
    }

    // N3: 1:1:3:1:1 finder-like pattern with 4 light modules on either side
    function checkLineN3(getBit) {
      var count = 0;
      for (var i = 0; i <= size - 11; i += 1) {
        var patA =
          getBit(i) &&
          !getBit(i + 1) &&
          getBit(i + 2) &&
          getBit(i + 3) &&
          getBit(i + 4) &&
          !getBit(i + 5) &&
          getBit(i + 6) &&
          !getBit(i + 7) &&
          !getBit(i + 8) &&
          !getBit(i + 9) &&
          !getBit(i + 10);
        var patB =
          !getBit(i) &&
          !getBit(i + 1) &&
          !getBit(i + 2) &&
          !getBit(i + 3) &&
          getBit(i + 4) &&
          !getBit(i + 5) &&
          getBit(i + 6) &&
          getBit(i + 7) &&
          getBit(i + 8) &&
          !getBit(i + 9) &&
          getBit(i + 10);
        if (patA || patB) count += 40;
      }
      return count;
    }

    for (r = 0; r < size; r += 1) {
      penalty += checkLineN3(function (idx) {
        return modules[r][idx];
      });
    }
    for (c = 0; c < size; c += 1) {
      penalty += checkLineN3(function (idx) {
        return modules[idx][c];
      });
    }

    // N4: dark module proportion balance
    var darkCount = 0;
    for (r = 0; r < size; r += 1) {
      for (c = 0; c < size; c += 1) {
        if (modules[r][c]) darkCount += 1;
      }
    }
    var total = size * size;
    var k = Math.floor(Math.abs(darkCount * 20 - total * 10) / total);
    penalty += k * 10;

    return penalty;
  }

  function encodeQrMatrix(text) {
    var bytes = toUtf8Bytes(text);
    var version = selectVersion(bytes.length);
    var size = 17 + 4 * version;
    var cw = buildCodewords(bytes, version);
    var base = drawFunctionPatterns(version, size);
    placeCodewords(base.modules, base.isFunc, cw.codewords, size);

    var bestMask = 0;
    var bestGrid = null;
    var bestPenalty = Infinity;
    for (var mask = 0; mask < 8; mask += 1) {
      var candidate = cloneAndApplyMask(base.modules, base.isFunc, size, mask);
      var penalty = scorePenalty(candidate, size);
      if (penalty < bestPenalty) {
        bestPenalty = penalty;
        bestMask = mask;
        bestGrid = candidate;
      }
    }

    return {
      version: version,
      size: size,
      mask: bestMask,
      modules: bestGrid,
      blockDataSizes: cw.blockDataSizes,
    };
  }

  function renderQrSvg(text, options) {
    var opts = options || {};
    var margin = typeof opts.margin === 'number' && opts.margin >= 0 ? opts.margin : 2;
    var sizePx = typeof opts.size === 'number' && opts.size > 0 ? opts.size : 136;
    var bgColor = typeof opts.background === 'string' ? opts.background : '#F3EFE6';
    var fgColor = typeof opts.color === 'string' ? opts.color : '#111216';

    var qr = encodeQrMatrix(text);
    var viewSize = qr.size + margin * 2;
    var parts = [];
    for (var r = 0; r < qr.size; r += 1) {
      var c = 0;
      while (c < qr.size) {
        if (!qr.modules[r][c]) {
          c += 1;
          continue;
        }
        var runStart = c;
        while (c < qr.size && qr.modules[r][c]) {
          c += 1;
        }
        var runLen = c - runStart;
        parts.push(
          'M' +
            (runStart + margin) +
            ',' +
            (r + margin) +
            'h' +
            runLen +
            'v1h-' +
            runLen +
            'z'
        );
      }
    }

    return (
      '<svg xmlns="http://www.w3.org/2000/svg" width="' +
      sizePx +
      '" height="' +
      sizePx +
      '" viewBox="0 0 ' +
      viewSize +
      ' ' +
      viewSize +
      '" shape-rendering="crispEdges" role="img" aria-label="QR Code">' +
      '<rect width="100%" height="100%" fill="' +
      bgColor +
      '"/>' +
      '<path d="' +
      parts.join('') +
      '" fill="' +
      fgColor +
      '"/>' +
      '</svg>'
    );
  }

  return {
    encodeQrMatrix: encodeQrMatrix,
    renderQrSvg: renderQrSvg,
  };
});
