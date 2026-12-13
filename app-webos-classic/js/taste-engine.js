/* ES2019 UMD deterministic on-device taste scoring engine for Commons Frame Classic. */
(function (root, factory) {
  'use strict';
  var palettesMod = null;
  var exhibitionsData = null;
  var exhibitionsApi = null;
  if (typeof module !== 'undefined' && module.exports && typeof require === 'function') {
    try { palettesMod = require('./palettes.js'); } catch (e1) { palettesMod = null; }
    try { exhibitionsData = require('./exhibitions.generated.js'); } catch (e2) { exhibitionsData = null; }
    try { exhibitionsApi = require('./exhibitions.js'); } catch (e3) { exhibitionsApi = null; }
  }
  var api = factory(
    function () { return palettesMod || (root ? root.CommonsPalettes : null) || null; },
    function () { return exhibitionsData || (root ? root.COMMONS_EXHIBITIONS : null) || null; },
    function () { return exhibitionsApi || (root ? root.CommonsExhibitions : null) || null; }
  );
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  }
  if (root) {
    root.CommonsTasteEngine = api;
  }
})(typeof window !== 'undefined' ? window : globalThis, function (getPalettesMod, getExhibitionsData, getExhibitionsApi) {
  'use strict';

  var STORAGE_KEY = 'commons_frame.taste_profile.v1';
  var LIKE_DELTA = 1.5;
  var DWELL_DELTA = 0.25;
  var SKIP_DELTA = -0.4;
  var HIDE_DELTA = -1.2;
  var MIN_TAG_SCORE = -3.0;
  var MAX_TAG_SCORE = 5.0;
  var RECENCY_WINDOW_RATIO = 0.40;
  var EXPLORATION_RATE = 0.20;
  var SAME_ARTIST_PENALTY = -0.75;
  var DIFFERENT_ARTIST_BONUS = 0.25;
  var MAX_RECENT_SEEN = 2000;
  // tag_scores keeps only the MAX_TAG_SCORES most recently touched tags (least-recently-touched
  // evicted first). Persisted as an ordered [[tag, score], ...] array, oldest first, because a
  // JSON object would hoist integer-like tags (e.g. "1890") to the front and lose the order.
  var MAX_TAG_SCORES = 600;

  function clamp(value, minVal, maxVal) {
    if (value < minVal) return minVal;
    if (value > maxVal) return maxVal;
    return value;
  }

  function normalizeString(value) {
    if (typeof value !== 'string') return '';
    return value.trim();
  }

  function parseSelectedCategories(feedId) {
    if (typeof feedId !== 'string') return [];
    var trimmed = feedId.trim();
    if (trimmed.indexOf('cat:') === 0) {
      var singleSlug = trimmed.substring(4).trim();
      return singleSlug.length > 0 ? [singleSlug] : [];
    }
    if (trimmed.indexOf('cats:') === 0) {
      var parts = trimmed.substring(5).split(',');
      var seen = new Set();
      for (var i = 0; i < parts.length; i += 1) {
        var clean = parts[i].trim();
        if (clean.length > 0) {
          seen.add(clean);
        }
      }
      var list = Array.from(seen);
      list.sort();
      return list;
    }
    return [];
  }

  function toggleCategoryFeedId(currentFeedId, slug) {
    var selected = new Set(parseSelectedCategories(currentFeedId));
    var cleanSlug = normalizeString(slug);
    if (cleanSlug.length > 0) {
      if (selected.has(cleanSlug)) {
        selected.delete(cleanSlug);
      } else {
        selected.add(cleanSlug);
      }
    }
    if (selected.size === 0) {
      return 'for_you';
    }
    var list = Array.from(selected);
    if (list.length === 1) {
      return 'cat:' + list[0];
    }
    list.sort();
    return 'cats:' + list.join(',');
  }

  function getInstitutionSlug(art) {
    if (!art || typeof art !== 'object') return '';
    if (typeof art.institution_slug === 'string') {
      return art.institution_slug.trim().toLowerCase();
    }
    if (typeof art.institutionSlug === 'string') {
      return art.institutionSlug.trim().toLowerCase();
    }
    return '';
  }

  function toMicros(nowOpt, maxSeenMicros) {
    if (nowOpt instanceof Date) {
      return Math.floor(nowOpt.getTime() * 1000);
    }
    if (typeof nowOpt === 'number' && isFinite(nowOpt)) {
      return Math.floor(nowOpt);
    }
    return Math.max(Date.now() * 1000, maxSeenMicros + 1);
  }

  function resolveRng(rng) {
    if (typeof rng === 'function') {
      return rng;
    }
    if (rng && typeof rng.nextDouble === 'function') {
      return function () {
        return rng.nextDouble();
      };
    }
    return Math.random;
  }

  function createTasteEngine(storage, rng, options) {
    var opts = options && typeof options === 'object' ? options : {};
    var persistDelayMs =
      typeof opts.persistDelayMs === 'number' && opts.persistDelayMs > 0
        ? opts.persistDelayMs
        : 0;
    var nextRandom = resolveRng(rng);
    var favoriteIds = new Set();
    var hiddenIds = new Set();
    var recentSeenMicros = new Map();
    var seenSeq = new Map();
    var tagScores = new Map();
    var featureTagCache = typeof WeakMap === 'function' ? new WeakMap() : null;
    var seqCounter = 0;
    var maxSeenMicros = 0;
    var recentSeenOrdered = true;
    var persistDirty = false;
    var persistTimer = null;

    function readRawProfile() {
      if (!storage || typeof storage.getItem !== 'function') {
        return null;
      }
      try {
        var raw = storage.getItem(STORAGE_KEY);
        if (typeof raw !== 'string' || raw.trim().length === 0) {
          return null;
        }
        var parsed = JSON.parse(raw);
        if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
          return null;
        }
        return parsed;
      } catch (err) {
        return null;
      }
    }

    function hydrateFromProfile(profile) {
      favoriteIds.clear();
      hiddenIds.clear();
      recentSeenMicros.clear();
      seenSeq.clear();
      tagScores.clear();
      seqCounter = 0;
      maxSeenMicros = 0;
      recentSeenOrdered = true;

      if (!profile || typeof profile !== 'object') {
        return;
      }

      if (Array.isArray(profile.hidden_ids)) {
        profile.hidden_ids.forEach(function (id) {
          var clean = normalizeString(id);
          if (clean.length > 0) {
            hiddenIds.add(clean);
          }
        });
      }

      if (Array.isArray(profile.favorite_ids)) {
        profile.favorite_ids.forEach(function (id) {
          var clean = normalizeString(id);
          if (clean.length > 0 && !hiddenIds.has(clean)) {
            favoriteIds.add(clean);
          }
        });
      }

      if (
        profile.recent_seen_micros &&
        typeof profile.recent_seen_micros === 'object' &&
        !Array.isArray(profile.recent_seen_micros)
      ) {
        var entries = [];
        Object.keys(profile.recent_seen_micros).forEach(function (key) {
          var val = profile.recent_seen_micros[key];
          if (
            typeof key === 'string' &&
            key.length > 0 &&
            typeof val === 'number' &&
            isFinite(val)
          ) {
            entries.push([key, Math.floor(val)]);
          }
        });
        entries.sort(function (a, b) {
          return a[1] - b[1];
        });
        if (entries.length > MAX_RECENT_SEEN) {
          entries = entries.slice(entries.length - MAX_RECENT_SEEN);
        }
        entries.forEach(function (pair) {
          recentSeenMicros.set(pair[0], pair[1]);
          seqCounter += 1;
          seenSeq.set(pair[0], seqCounter);
          if (pair[1] > maxSeenMicros) {
            maxSeenMicros = pair[1];
          }
        });
      }

      var rawScores = profile.tag_scores;
      if (Array.isArray(rawScores)) {
        rawScores.forEach(function (pair) {
          if (Array.isArray(pair) && pair.length === 2) {
            setTagScore(pair[0], pair[1]);
          }
        });
      } else if (rawScores && typeof rawScores === 'object') {
        // Legacy object form: best-effort order is the object's key order.
        Object.keys(rawScores).forEach(function (key) {
          setTagScore(key, rawScores[key]);
        });
      }
      trimTagScores();
    }

    // Every tag score write goes through here: delete-then-set moves the tag to the end of the
    // Map, so Map insertion order is least- to most-recently touched.
    function setTagScore(key, val) {
      if (typeof key !== 'string' || key.length === 0 || typeof val !== 'number' || !isFinite(val)) {
        return;
      }
      tagScores.delete(key);
      tagScores.set(key, clamp(val, MIN_TAG_SCORE, MAX_TAG_SCORE));
    }

    function serializeProfile() {
      var seenObj = {};
      recentSeenMicros.forEach(function (val, key) {
        seenObj[key] = val;
      });
      var scoresList = [];
      tagScores.forEach(function (val, key) {
        scoresList.push([key, val]);
      });
      return {
        favorite_ids: Array.from(favoriteIds),
        hidden_ids: Array.from(hiddenIds),
        recent_seen_micros: seenObj,
        tag_scores: scoresList,
      };
    }

    // Evict the oldest seen entries (lowest micros, then lowest seq) beyond MAX_RECENT_SEEN.
    function trimRecentSeen() {
      var excess = recentSeenMicros.size - MAX_RECENT_SEEN;
      if (excess <= 0) {
        return;
      }
      if (recentSeenOrdered) {
        var keys = recentSeenMicros.keys();
        for (var k = 0; k < excess; k += 1) {
          var oldestKey = keys.next().value;
          recentSeenMicros.delete(oldestKey);
          seenSeq.delete(oldestKey);
        }
        return;
      }
      var entries = [];
      recentSeenMicros.forEach(function (micros, id) {
        entries.push([id, micros, seenSeq.has(id) ? seenSeq.get(id) : 0]);
      });
      entries.sort(function (a, b) {
        if (a[1] !== b[1]) {
          return a[1] - b[1];
        }
        return a[2] - b[2];
      });
      for (var i = 0; i < excess; i += 1) {
        recentSeenMicros.delete(entries[i][0]);
        seenSeq.delete(entries[i][0]);
      }
    }

    // Evict the least-recently-touched tags (front of the Map) beyond MAX_TAG_SCORES.
    function trimTagScores() {
      var excess = tagScores.size - MAX_TAG_SCORES;
      if (excess <= 0) {
        return;
      }
      var keys = tagScores.keys();
      for (var i = 0; i < excess; i += 1) {
        tagScores.delete(keys.next().value);
      }
    }

    function persistNow() {
      if (persistTimer !== null) {
        clearTimeout(persistTimer);
        persistTimer = null;
      }
      persistDirty = false;
      trimRecentSeen();
      trimTagScores();
      if (!storage || typeof storage.setItem !== 'function') {
        return;
      }
      try {
        storage.setItem(STORAGE_KEY, JSON.stringify(serializeProfile()));
      } catch (err) {
        // Ignore storage quota / private mode failures cleanly
      }
    }

    function persist(immediate) {
      trimRecentSeen();
      trimTagScores();
      if (!storage || typeof storage.setItem !== 'function') {
        return;
      }
      if (immediate || persistDelayMs <= 0 || typeof setTimeout !== 'function') {
        persistNow();
        return;
      }
      persistDirty = true;
      if (persistTimer !== null) {
        clearTimeout(persistTimer);
      }
      persistTimer = setTimeout(function () {
        persistTimer = null;
        if (persistDirty) {
          persistNow();
        }
      }, persistDelayMs);
    }

    function flush() {
      if (persistDirty || persistTimer !== null) {
        persistNow();
      }
    }

    function featureTagsFor(art) {
      if (!art || typeof art !== 'object') {
        return [];
      }
      if (featureTagCache && featureTagCache.has(art)) {
        return featureTagCache.get(art);
      }
      var seen = new Set();
      if (Array.isArray(art.tags)) {
        for (var i = 0; i < art.tags.length; i += 1) {
          var normTag = normalizeString(art.tags[i]).toLowerCase();
          if (normTag.length > 0) {
            seen.add(normTag);
          }
        }
      }
      if (Array.isArray(art.categories)) {
        for (var j = 0; j < art.categories.length; j += 1) {
          var normCat = normalizeString(art.categories[j]).toLowerCase();
          if (normCat.length > 0) {
            seen.add('cat:' + normCat);
          }
        }
      }
      var inst = getInstitutionSlug(art);
      if (inst.length > 0) {
        seen.add('inst:' + inst);
      }
      var mood = normalizeString(art.mood).toLowerCase();
      if (mood.length > 0) {
        seen.add('mood:' + mood);
      }
      var artist = normalizeString(art.artist).toLowerCase();
      if (artist.length > 0 && artist !== 'unknown') {
        seen.add('artist:' + artist);
      }
      var list = Array.from(seen);
      if (featureTagCache) {
        featureTagCache.set(art, list);
      }
      return list;
    }

    function adjustTags(art, delta) {
      var tags = featureTagsFor(art);
      for (var i = 0; i < tags.length; i += 1) {
        var tag = tags[i];
        var current = tagScores.has(tag) ? tagScores.get(tag) : 0.0;
        setTagScore(tag, current + delta);
      }
    }

    function filterPool(catalog, feedId) {
      if (!Array.isArray(catalog)) {
        return [];
      }
      var visible = [];
      for (var i = 0; i < catalog.length; i += 1) {
        var item = catalog[i];
        if (item && typeof item.id === 'string' && !hiddenIds.has(item.id)) {
          visible.push(item);
        }
      }

      if (feedId === 'for_you') {
        return visible;
      }
      if (feedId === 'favorites') {
        return visible.filter(function (a) {
          return favoriteIds.has(a.id);
        });
      }
      if (feedId === 'new_to_you') {
        return visible.filter(function (a) {
          return !recentSeenMicros.has(a.id);
        });
      }
      if (
        typeof feedId === 'string' &&
        (feedId.indexOf('cat:') === 0 || feedId.indexOf('cats:') === 0)
      ) {
        var selectedCats = parseSelectedCategories(feedId);
        if (selectedCats.length === 0) return [];
        return visible.filter(function (a) {
          if (!Array.isArray(a.categories)) return false;
          for (var j = 0; j < selectedCats.length; j += 1) {
            if (a.categories.indexOf(selectedCats[j]) !== -1) {
              return true;
            }
          }
          return false;
        });
      }
      if (typeof feedId === 'string' && feedId.indexOf('inst:') === 0) {
        var instSlug = feedId.substring(5);
        if (instSlug.length === 0) return [];
        return visible.filter(function (a) {
          return getInstitutionSlug(a) === instSlug;
        });
      }
      if (typeof feedId === 'string' && feedId.indexOf('mood:') === 0) {
        var moodSlug = feedId.substring(5).trim().toLowerCase();
        if (moodSlug.length === 0) return [];
        return visible.filter(function (a) {
          return normalizeString(a.mood).toLowerCase() === moodSlug;
        });
      }
      if (typeof feedId === 'string' && feedId.indexOf('artist:') === 0) {
        var artistName = feedId.substring(7).trim().toLowerCase();
        if (artistName.length === 0) return [];
        return visible.filter(function (a) {
          return normalizeString(a.artist).toLowerCase() === artistName;
        });
      }
      if (typeof feedId === 'string' && feedId.indexOf('pal:') === 0) {
        var palSlug = feedId.substring(4);
        if (palSlug.length === 0) return [];
        var palMod = getPalettesMod ? getPalettesMod() : null;
        return visible.filter(function (a) {
          var p = (typeof a.palette === 'string' && a.palette.length > 0)
            ? a.palette
            : (palMod && typeof palMod.classifyPalette === 'function'
              ? palMod.classifyPalette(a.dominant_hex || a.dominantHex)
              : 'muted_neutrals');
          return p === palSlug;
        });
      }
      if (typeof feedId === 'string' && feedId.indexOf('exh:') === 0) {
        var exhSlug = feedId.substring(4).trim();
        if (exhSlug.length === 0) return [];
        var exhList = getExhibitionsData ? getExhibitionsData() : null;
        var exh = null;
        if (Array.isArray(exhList)) {
          for (var ei = 0; ei < exhList.length; ei += 1) {
            if (exhList[ei] && exhList[ei].slug === exhSlug) {
              exh = exhList[ei];
              break;
            }
          }
        }
        if (exh && exh.filter) {
          var flt = exh.filter;
          var palHelper = getPalettesMod ? getPalettesMod() : null;
          return visible.filter(function (a) {
            var cats = Array.isArray(a.categories) ? a.categories : [];
            if (Array.isArray(flt.categories) && flt.categories.length > 0) {
              var catHit = false;
              for (var ci = 0; ci < flt.categories.length; ci += 1) {
                if (cats.indexOf(flt.categories[ci]) !== -1) {
                  catHit = true;
                  break;
                }
              }
              if (!catHit) return false;
            }
            if (Array.isArray(flt.institutions) && flt.institutions.length > 0) {
              if (flt.institutions.indexOf(getInstitutionSlug(a)) === -1) {
                return false;
              }
            }
            if (Array.isArray(flt.palettes) && flt.palettes.length > 0) {
              var ap = (typeof a.palette === 'string' && a.palette.length > 0)
                ? a.palette
                : (palHelper && typeof palHelper.classifyPalette === 'function'
                  ? palHelper.classifyPalette(a.dominant_hex || a.dominantHex)
                  : 'muted_neutrals');
              if (flt.palettes.indexOf(ap) === -1) {
                return false;
              }
            }
            if (Array.isArray(flt.tags) && flt.tags.length > 0) {
              var haystack = ((a.title || '') + ' ' + (a.artist || '') + ' ' + (a.medium || '') + ' ' +
                (Array.isArray(a.tags) ? a.tags.join(' ') : '')).toLowerCase();
              var tagHit = false;
              for (var ti = 0; ti < flt.tags.length; ti += 1) {
                if (haystack.indexOf(String(flt.tags[ti]).toLowerCase()) !== -1) {
                  tagHit = true;
                  break;
                }
              }
              if (!tagHit) return false;
            }
            return true;
          });
        }
        var exhApi = typeof getExhibitionsApi === 'function' ? getExhibitionsApi() : null;
        if (!exhApi || typeof exhApi.matchesExhibition !== 'function') return [];
        return visible.filter(function (a) {
          return exhApi.matchesExhibition(a, exhSlug);
        });
      }
      return [];
    }

    function computeCooldownIds(feedPool) {
      var rawCount = Math.floor(feedPool.length * RECENCY_WINDOW_RATIO);
      var cooldownCount = clamp(rawCount, 1, feedPool.length - 1);
      var seenInPool = feedPool.filter(function (a) {
        return recentSeenMicros.has(a.id);
      });
      if (seenInPool.length === 0) {
        return new Set();
      }
      seenInPool.sort(function (a, b) {
        var aMicros = recentSeenMicros.has(a.id) ? recentSeenMicros.get(a.id) : 0;
        var bMicros = recentSeenMicros.has(b.id) ? recentSeenMicros.get(b.id) : 0;
        if (bMicros !== aMicros) {
          return bMicros - aMicros;
        }
        var aSeq = seenSeq.has(a.id) ? seenSeq.get(a.id) : 0;
        var bSeq = seenSeq.has(b.id) ? seenSeq.get(b.id) : 0;
        return bSeq - aSeq;
      });
      var capped = Math.min(cooldownCount, seenInPool.length);
      var ids = new Set();
      for (var i = 0; i < capped; i += 1) {
        ids.add(seenInPool[i].id);
      }
      return ids;
    }

    function scoreArtworkWithArtist(candidate, curArtist) {
      var tags = featureTagsFor(candidate);
      var avgAffinity = 0.0;
      if (tags.length > 0) {
        var sum = 0.0;
        for (var i = 0; i < tags.length; i += 1) {
          var t = tags[i];
          var val = tagScores.get(t);
          if (val !== undefined) {
            sum += val;
          }
        }
        avgAffinity = sum / tags.length;
      }

      var diversity = 0.0;
      if (curArtist.length > 0 && curArtist !== 'unknown') {
        var candArtist = normalizeString(candidate.artist).toLowerCase();
        if (candArtist.length > 0 && candArtist !== 'unknown') {
          diversity = candArtist === curArtist ? SAME_ARTIST_PENALTY : DIFFERENT_ARTIST_BONUS;
        }
      }

      return avgAffinity + diversity;
    }

    function scoreArtwork(candidate, current) {
      var curArtist =
        current && typeof current === 'object'
          ? normalizeString(current.artist).toLowerCase()
          : '';
      return scoreArtworkWithArtist(candidate, curArtist);
    }

    function selectCandidate(eligible, current) {
      if (eligible.length === 1) {
        return eligible[0];
      }

      if (nextRandom() < EXPLORATION_RATE) {
        var idx = Math.floor(nextRandom() * eligible.length);
        if (idx < 0) idx = 0;
        if (idx >= eligible.length) idx = eligible.length - 1;
        return eligible[idx];
      }

      var curArtist =
        current && typeof current === 'object'
          ? normalizeString(current.artist).toLowerCase()
          : '';
      var best = eligible[0];
      var bestScore = -Infinity;
      for (var i = 0; i < eligible.length; i += 1) {
        var candidate = eligible[i];
        var score = scoreArtworkWithArtist(candidate, curArtist) + nextRandom() * 0.0001;
        if (score > bestScore) {
          bestScore = score;
          best = candidate;
        }
      }
      return best;
    }

    hydrateFromProfile(readRawProfile());

    return {
      isFavorite: function (artworkId) {
        return favoriteIds.has(artworkId);
      },
      isHidden: function (artworkId) {
        return hiddenIds.has(artworkId);
      },
      hasSeen: function (artworkId) {
        return recentSeenMicros.has(artworkId);
      },
      tagScore: function (tag) {
        return tagScores.has(tag) ? tagScores.get(tag) : 0.0;
      },
      getFavoriteIds: function () {
        return Array.from(favoriteIds);
      },
      getHiddenIds: function () {
        return Array.from(hiddenIds);
      },
      featureTagsFor: featureTagsFor,
      scoreArtwork: scoreArtwork,
      flush: flush,
      recordLike: function (art) {
        if (!art || typeof art.id !== 'string') return;
        adjustTags(art, LIKE_DELTA);
        hiddenIds.delete(art.id);
        favoriteIds.add(art.id);
        persist(true);
      },
      toggleFavorite: function (art) {
        if (!art || typeof art.id !== 'string') return false;
        if (favoriteIds.has(art.id)) {
          favoriteIds.delete(art.id);
          persist(true);
          return false;
        }
        adjustTags(art, LIKE_DELTA);
        hiddenIds.delete(art.id);
        favoriteIds.add(art.id);
        persist(true);
        return true;
      },
      recordDwell: function (art) {
        if (!art || typeof art.id !== 'string') return;
        adjustTags(art, DWELL_DELTA);
        persist(false);
      },
      recordSkip: function (art) {
        if (!art || typeof art.id !== 'string') return;
        adjustTags(art, SKIP_DELTA);
        persist(false);
      },
      recordHide: function (art) {
        if (!art || typeof art.id !== 'string') return;
        adjustTags(art, HIDE_DELTA);
        hiddenIds.add(art.id);
        favoriteIds.delete(art.id);
        persist(true);
      },
      recordShown: function (art, nowOpt) {
        if (!art || typeof art.id !== 'string') return;
        var micros = toMicros(nowOpt, maxSeenMicros);
        if (micros >= maxSeenMicros) {
          maxSeenMicros = micros;
          recentSeenMicros.delete(art.id);
          recentSeenMicros.set(art.id, micros);
        } else {
          recentSeenOrdered = false;
          recentSeenMicros.set(art.id, micros);
        }
        seqCounter += 1;
        seenSeq.set(art.id, seqCounter);
        persist(false);
      },
      resetTasteProfile: function () {
        favoriteIds.clear();
        hiddenIds.clear();
        recentSeenMicros.clear();
        seenSeq.clear();
        tagScores.clear();
        seqCounter = 0;
        maxSeenMicros = 0;
        recentSeenOrdered = true;
        persist(true);
      },
      nextArtwork: function (catalog, optionsOrFeedId, currentOpt) {
        var feedId = 'for_you';
        var current = null;
        if (typeof optionsOrFeedId === 'string') {
          feedId = optionsOrFeedId;
          current = currentOpt || null;
        } else if (optionsOrFeedId && typeof optionsOrFeedId === 'object') {
          feedId = typeof optionsOrFeedId.feedId === 'string' ? optionsOrFeedId.feedId : 'for_you';
          current = optionsOrFeedId.current || null;
        }

        var feedPool = filterPool(catalog, feedId);
        if (feedPool.length === 0) {
          return null;
        }

        if (feedId === 'new_to_you') {
          var unseenPool = feedPool;
          if (feedPool.length > 1 && current && typeof current.id === 'string') {
            unseenPool = feedPool.filter(function (a) {
              return a.id !== current.id;
            });
          }
          return selectCandidate(unseenPool, current);
        }

        // Rank and explore among unseen works first. A cooldown alone lets
        // high-affinity repeats starve the rest of the pool, so the feed
        // controller never reaches its low-water mark to fetch another page.
        var freshPool = feedPool.filter(function (a) {
          return !recentSeenMicros.has(a.id) && (!current || a.id !== current.id);
        });
        if (freshPool.length > 0) {
          return selectCandidate(freshPool, current);
        }

        if (feedPool.length === 1) {
          return feedPool[0];
        }

        var cooldownIds = computeCooldownIds(feedPool);
        var currentId = current && typeof current.id === 'string' ? current.id : null;
        var eligible = feedPool.filter(function (a) {
          return !cooldownIds.has(a.id) && a.id !== currentId;
        });

        if (eligible.length === 0 && currentId !== null) {
          eligible = feedPool.filter(function (a) {
            return a.id !== currentId;
          });
        }
        if (eligible.length === 0) {
          eligible = feedPool;
        }

        return selectCandidate(eligible, current);
      },
    };
  }

  return {
    STORAGE_KEY: STORAGE_KEY,
    LIKE_DELTA: LIKE_DELTA,
    DWELL_DELTA: DWELL_DELTA,
    SKIP_DELTA: SKIP_DELTA,
    HIDE_DELTA: HIDE_DELTA,
    MIN_TAG_SCORE: MIN_TAG_SCORE,
    MAX_TAG_SCORE: MAX_TAG_SCORE,
    RECENCY_WINDOW_RATIO: RECENCY_WINDOW_RATIO,
    EXPLORATION_RATE: EXPLORATION_RATE,
    SAME_ARTIST_PENALTY: SAME_ARTIST_PENALTY,
    DIFFERENT_ARTIST_BONUS: DIFFERENT_ARTIST_BONUS,
    MAX_RECENT_SEEN: MAX_RECENT_SEEN,
    MAX_TAG_SCORES: MAX_TAG_SCORES,
    parseSelectedCategories: parseSelectedCategories,
    toggleCategoryFeedId: toggleCategoryFeedId,
    createTasteEngine: createTasteEngine,
  };
});
