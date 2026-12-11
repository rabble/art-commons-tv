/* ES2019 UMD curated museum exhibitions & ISO-week featured exhibition helper. */
(function (root, factory) {
  'use strict';
  var api = factory();
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  }
  if (root) {
    root.CommonsExhibitions = api;
  }
})(typeof window !== 'undefined' ? window : globalThis, function () {
  'use strict';

  var EXHIBITIONS = [
    {
      slug: 'iconic_masterpieces',
      title_key: 'exh_iconic_masterpieces',
      categories: ['impressionism', 'dutch_masters', 'renaissance'],
    },
    {
      slug: 'edo_rain_mist',
      title_key: 'exh_edo_rain_mist',
      categories: ['ukiyo_e', 'east_asian_ink'],
    },
    {
      slug: 'parks_golden_hour',
      title_key: 'exh_parks_golden_hour',
      categories: ['national_parks', 'skies_sunsets', 'landscapes'],
      moods: ['warm', 'bright'],
    },
    {
      slug: 'great_seascapes',
      title_key: 'exh_great_seascapes',
      categories: ['seascapes'],
    },
    {
      slug: 'night_candlelight',
      title_key: 'exh_night_candlelight',
      categories: ['night_nocturnes'],
    },
    {
      slug: 'quiet_dutch_interiors',
      title_key: 'exh_quiet_dutch_interiors',
      categories: ['dutch_masters', 'still_life'],
    },
    {
      slug: 'botanical_plates',
      title_key: 'exh_botanical_plates',
      categories: ['botanical'],
    },
    {
      slug: 'silk_road_miniatures',
      title_key: 'exh_silk_road_miniatures',
      categories: ['islamic_persian', 'south_asian'],
    },
    {
      slug: 'sacred_architecture',
      title_key: 'exh_sacred_architecture',
      categories: ['architecture'],
    },
    {
      slug: 'impressionist_light',
      title_key: 'exh_impressionist_light',
      categories: ['impressionism'],
    },
    {
      slug: 'global_horizons',
      title_key: 'exh_global_horizons',
      categories: ['latin_american', 'african_oceanic'],
    },
    {
      slug: 'modern_abstraction',
      title_key: 'exh_modern_abstraction',
      categories: ['abstract_modern'],
    },
  ];

  var BY_SLUG = {};
  for (var i = 0; i < EXHIBITIONS.length; i += 1) {
    BY_SLUG[EXHIBITIONS[i].slug] = EXHIBITIONS[i];
  }

  function getExhibition(slug) {
    if (typeof slug !== 'string') return null;
    return Object.prototype.hasOwnProperty.call(BY_SLUG, slug) ? BY_SLUG[slug] : null;
  }

  function getWeeklyExhibitionSlug(nowOpt) {
    var src = nowOpt instanceof Date ? nowOpt : new Date();
    var d = new Date(Date.UTC(src.getUTCFullYear(), src.getUTCMonth(), src.getUTCDate()));
    var dayNum = d.getUTCDay() || 7;
    d.setUTCDate(d.getUTCDate() + 4 - dayNum);
    var yearStart = new Date(Date.UTC(d.getUTCFullYear(), 0, 1));
    var weekNo = Math.ceil((((d - yearStart) / 86400000) + 1) / 7);
    var idx = Math.abs(d.getUTCFullYear() * 53 + weekNo) % EXHIBITIONS.length;
    return EXHIBITIONS[idx].slug;
  }

  function getOrderedExhibitions(nowOpt) {
    var weekly = getWeeklyExhibitionSlug(nowOpt);
    var out = [];
    var i;
    for (i = 0; i < EXHIBITIONS.length; i += 1) {
      if (EXHIBITIONS[i].slug === weekly) {
        out.push(EXHIBITIONS[i]);
      }
    }
    for (i = 0; i < EXHIBITIONS.length; i += 1) {
      if (EXHIBITIONS[i].slug !== weekly) {
        out.push(EXHIBITIONS[i]);
      }
    }
    return out;
  }

  function matchesExhibition(art, slug) {
    var exh = getExhibition(slug);
    if (!exh || !art || !Array.isArray(art.categories)) return false;
    var catMatch = false;
    for (var i = 0; i < exh.categories.length; i += 1) {
      if (art.categories.indexOf(exh.categories[i]) !== -1) {
        catMatch = true;
        break;
      }
    }
    if (!catMatch) return false;
    if (Array.isArray(exh.moods) && exh.moods.length > 0) {
      if (typeof art.mood !== 'string' || exh.moods.indexOf(art.mood) === -1) {
        return false;
      }
    }
    return true;
  }

  return {
    EXHIBITIONS: EXHIBITIONS,
    getExhibition: getExhibition,
    getWeeklyExhibitionSlug: getWeeklyExhibitionSlug,
    getOrderedExhibitions: getOrderedExhibitions,
    matchesExhibition: matchesExhibition,
  };
});
