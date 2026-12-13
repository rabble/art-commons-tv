/**
 * Curated exhibitions and deterministic color palette classification for the Cloudflare Worker.
 * Mirrors shared/catalog/palettes.js and shared/catalog/exhibitions.json.
 */

export const PALETTE_SLUGS = [
  'warm_earth',
  'deep_blues',
  'muted_neutrals',
  'lush_greens',
  'bold_vivid',
  'monochrome_ink',
];

export const PALETTE_SET = new Set(PALETTE_SLUGS);

const DEFAULT_PALETTE = 'muted_neutrals';
const HEX_PATTERN = /^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$/;

export function classifyPalette(hex) {
  if (typeof hex !== 'string') return DEFAULT_PALETTE;
  const match = HEX_PATTERN.exec(hex.trim());
  if (!match) return DEFAULT_PALETTE;

  let raw = match[1];
  if (raw.length === 3) {
    raw = raw[0] + raw[0] + raw[1] + raw[1] + raw[2] + raw[2];
  }

  const r = parseInt(raw.slice(0, 2), 16) / 255;
  const g = parseInt(raw.slice(2, 4), 16) / 255;
  const b = parseInt(raw.slice(4, 6), 16) / 255;

  const max = Math.max(r, g, b);
  const min = Math.min(r, g, b);
  const l = (max + min) / 2;
  const d = max - min;
  let h = 0;
  let s = 0;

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

  if (s < 0.12) {
    return l < 0.28 || l > 0.85 ? 'monochrome_ink' : 'muted_neutrals';
  }
  if (s < 0.24) {
    return 'muted_neutrals';
  }
  if (s >= 0.62 && l >= 0.30 && l <= 0.72) {
    if (h >= 195 && h <= 255) return 'deep_blues';
    if (h >= 85 && h <= 165) return 'lush_greens';
    return 'bold_vivid';
  }
  if (h >= 80 && h < 170) return 'lush_greens';
  if (h >= 170 && h < 265) return 'deep_blues';
  if (h >= 265 && h < 330) return s >= 0.35 ? 'bold_vivid' : 'muted_neutrals';
  return 'warm_earth';
}

export const EXHIBITIONS = [
  {
    slug: 'iconic_masterpieces',
    title_key: 'exh_iconic_masterpieces',
    subtitle: "Signature paintings from the world's great museum collections",
    filter: {
      categories: ['impressionism', 'renaissance', 'dutch_masters'],
      institutions: ['met', 'aic', 'nga', 'rijksmuseum', 'cma'],
    },
  },
  {
    slug: 'edo_rain_mist',
    title_key: 'exh_edo_rain_mist',
    subtitle: 'Atmospheric Japanese woodblock prints and East Asian ink scrolls',
    filter: {
      categories: ['ukiyo_e', 'east_asian_ink'],
    },
  },
  {
    slug: 'parks_golden_hour',
    title_key: 'exh_parks_golden_hour',
    subtitle: 'Wild national parks, wide horizons, and sunlit skies',
    filter: {
      categories: ['national_parks', 'skies_sunsets', 'landscapes'],
      palettes: ['warm_earth', 'lush_greens'],
    },
  },
  {
    slug: 'quiet_dutch_interiors',
    title_key: 'exh_quiet_dutch_interiors',
    subtitle: 'Calm Golden Age rooms, still lifes, and northern light',
    filter: {
      categories: ['dutch_masters', 'still_life'],
      institutions: ['rijksmuseum', 'nga', 'met', 'smk_denmark'],
    },
  },
  {
    slug: 'great_seascapes',
    title_key: 'exh_great_seascapes',
    subtitle: 'Oceans, harbors, storm waves, and coastal light',
    filter: {
      categories: ['seascapes'],
      palettes: ['deep_blues', 'muted_neutrals'],
    },
  },
  {
    slug: 'night_candlelight',
    title_key: 'exh_night_candlelight',
    subtitle: 'Moonlit nocturnes, starry skies, and shadowy glow',
    filter: {
      categories: ['night_nocturnes'],
    },
  },
  {
    slug: 'botanical_plates',
    title_key: 'exh_botanical_plates',
    subtitle: 'Fine flora, botanical engravings, and garden studies',
    filter: {
      categories: ['botanical', 'still_life'],
      palettes: ['lush_greens', 'warm_earth', 'muted_neutrals'],
    },
  },
  {
    slug: 'modern_abstraction',
    title_key: 'exh_modern_abstraction',
    subtitle: 'Geometric form, bold color fields, and modern vision',
    filter: {
      categories: ['abstract_modern'],
    },
  },
  {
    slug: 'sacred_architecture',
    title_key: 'exh_sacred_architecture',
    subtitle: 'Cathedrals, temples, domes, and timeless stonework',
    filter: {
      categories: ['architecture', 'islamic_persian'],
    },
  },
  {
    slug: 'global_portraits',
    title_key: 'exh_global_portraits',
    subtitle: 'Human presence across centuries and continents',
    filter: {
      categories: ['portraits', 'south_asian', 'latin_american', 'african_oceanic'],
    },
  },
  {
    slug: 'winter_snow',
    title_key: 'exh_winter_snow',
    subtitle: 'Hushed snowfalls, frost, and crisp monochrome calm',
    filter: {
      categories: ['landscapes', 'ukiyo_e', 'east_asian_ink', 'dutch_masters', 'national_parks'],
      palettes: ['monochrome_ink', 'muted_neutrals', 'deep_blues'],
      tags: ['snow', 'winter', 'ice', 'frost'],
    },
  },
  {
    slug: 'autumn_gold',
    title_key: 'exh_autumn_gold',
    subtitle: 'Warm ochre foliage, harvest light, and amber horizons',
    filter: {
      categories: ['landscapes', 'impressionism', 'national_parks', 'skies_sunsets'],
      palettes: ['warm_earth', 'bold_vivid'],
    },
  },
];

const EXHIBITION_BY_SLUG = new Map(EXHIBITIONS.map((e) => [e.slug, e]));

export function getExhibition(slug) {
  if (typeof slug !== 'string') return null;
  return EXHIBITION_BY_SLUG.get(slug.trim()) || null;
}

export function matchesExhibition(artwork, exhibition) {
  if (!artwork || !exhibition || !exhibition.filter) return false;
  const f = exhibition.filter;

  if (Array.isArray(f.categories) && f.categories.length > 0) {
    const cats = Array.isArray(artwork.categories) ? artwork.categories : [];
    const catHit = f.categories.some((c) => cats.includes(c));
    if (!catHit) return false;
  }

  if (Array.isArray(f.institutions) && f.institutions.length > 0) {
    if (!f.institutions.includes(artwork.institution_slug)) return false;
  }

  if (Array.isArray(f.palettes) && f.palettes.length > 0) {
    const pal = artwork.palette && PALETTE_SET.has(artwork.palette)
      ? artwork.palette
      : classifyPalette(artwork.dominant_hex);
    if (!f.palettes.includes(pal)) return false;
  }

  if (typeof f.aspect === 'string' && f.aspect) {
    if (artwork.aspect_class !== f.aspect) return false;
  }

  if (Array.isArray(f.tags) && f.tags.length > 0) {
    const titleLower = typeof artwork.title === 'string' ? artwork.title.toLowerCase() : '';
    const tagsLower = Array.isArray(artwork.tags)
      ? artwork.tags.map((t) => String(t).toLowerCase())
      : [];
    const tagHit = f.tags.some((needle) => {
      const q = String(needle).toLowerCase();
      return titleLower.includes(q) || tagsLower.some((t) => t.includes(q));
    });
    if (!tagHit) return false;
  }

  return true;
}

/** Deterministic ISO-week index so "Exhibition of the Week" rotates every Monday globally. */
export function getWeeklyExhibitionSlug(now = new Date()) {
  const d = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate()));
  const dayNum = d.getUTCDay() || 7;
  d.setUTCDate(d.getUTCDate() + 4 - dayNum);
  const yearStart = new Date(Date.UTC(d.getUTCFullYear(), 0, 1));
  const weekNo = Math.ceil((((d - yearStart) / 86400000) + 1) / 7);
  const idx = Math.abs(d.getUTCFullYear() * 53 + weekNo) % EXHIBITIONS.length;
  return EXHIBITIONS[idx].slug;
}
