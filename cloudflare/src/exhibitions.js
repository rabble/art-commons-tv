/**
 * Curated museum exhibitions and deterministic ISO-week "Exhibition of the Week" selector.
 * Shared across Worker API (/api/exhibitions, /api/feed?feed=exh:<slug>) and web discovery.
 */

export const EXHIBITIONS = [
  {
    slug: 'iconic_masterpieces',
    title_key: 'exh_iconic_masterpieces',
    title_en: 'Iconic Masterpieces',
    title_ko: '시대의 걸작선',
    subtitle_en: 'Celebrated canvases from the world’s great museums',
    subtitle_ko: '세계 주요 미술관의 대표 걸작 컬렉션',
    categories: ['impressionism', 'dutch_masters', 'renaissance'],
  },
  {
    slug: 'edo_rain_mist',
    title_key: 'exh_edo_rain_mist',
    title_en: 'Edo Rain, Mist & Ink',
    title_ko: '에도의 비와 수묵 산수',
    subtitle_en: 'Ukiyo-e woodblocks, hanging scrolls, and ink mountains',
    subtitle_ko: '우키요에 판화와 동아시아 수묵화',
    categories: ['ukiyo_e', 'east_asian_ink'],
  },
  {
    slug: 'parks_golden_hour',
    title_key: 'exh_parks_golden_hour',
    title_en: 'Wild Horizons & Golden Hour',
    title_ko: '대자연과 황금빛 하늘',
    subtitle_en: 'Widescreen national parks, skies, and sweeping valleys',
    subtitle_ko: '와이드스크린 국립공원과 석양 풍경',
    categories: ['national_parks', 'skies_sunsets', 'landscapes'],
    moods: ['warm', 'bright'],
  },
  {
    slug: 'great_seascapes',
    title_key: 'exh_great_seascapes',
    title_en: 'Oceans, Harbors & Stormy Seas',
    title_ko: '바다와 항구의 파노라마',
    subtitle_en: 'Maritime voyages, sunlit coasts, and windswept waves',
    subtitle_ko: '범선과 해안, 파도가 살아 숨 쉬는 해양화',
    categories: ['seascapes'],
  },
  {
    slug: 'night_candlelight',
    title_key: 'exh_night_candlelight',
    title_en: 'Nocturnes & Moonlight',
    title_ko: '야경과 달빛 녹턴',
    subtitle_en: 'Starlit skies, lantern glow, and quiet evening calm',
    subtitle_ko: '별빛과 등불이 어우러진 고요한 밤의 풍경',
    categories: ['night_nocturnes'],
  },
  {
    slug: 'quiet_dutch_interiors',
    title_key: 'exh_quiet_dutch_interiors',
    title_en: 'Northern Light & Still Life',
    title_ko: '북유럽의 빛과 정물',
    subtitle_en: 'Dutch Golden Age & Nordic light, tables, and quiet rooms',
    subtitle_ko: '네덜란드 황금기와 북유럽 거장들의 빛과 정물',
    categories: ['dutch_masters', 'still_life'],
  },
  {
    slug: 'botanical_plates',
    title_key: 'exh_botanical_plates',
    title_en: 'Botanical Studies & Florals',
    title_ko: '식물 도감과 꽃의 정원',
    subtitle_en: 'Luminous flower paintings and archival botanical art',
    subtitle_ko: '섬세한 식물화와 화훼 컬렉션',
    categories: ['botanical'],
  },
  {
    slug: 'silk_road_miniatures',
    title_key: 'exh_silk_road_miniatures',
    title_en: 'Silk Road, Persian & South Asian',
    title_ko: '실크로드 · 페르시아 · 인도 미술',
    subtitle_en: 'Illuminated folios, miniatures, and vibrant court art',
    subtitle_ko: '페르시아와 남아시아의 세밀화 · 궁정 예술',
    categories: ['islamic_persian', 'south_asian'],
  },
  {
    slug: 'sacred_architecture',
    title_key: 'exh_sacred_architecture',
    title_en: 'Grand Cities & Architecture',
    title_ko: '위대한 도시와 건축',
    subtitle_en: 'Historic skylines, bridges, temples, and sunlit courtyards',
    subtitle_ko: '역사적인 도시 풍경, 다리, 사원과 건축미',
    categories: ['architecture'],
  },
  {
    slug: 'impressionist_light',
    title_key: 'exh_impressionist_light',
    title_en: 'Impressionist Light & Air',
    title_ko: '인상주의의 빛과 공기',
    subtitle_en: 'Plein-air brushwork, gardens, rivers, and shifting color',
    subtitle_ko: '야외 사생의 빛과 색채가 살아 있는 인상파 회화',
    categories: ['impressionism'],
  },
  {
    slug: 'global_horizons',
    title_key: 'exh_global_horizons',
    title_en: 'Americas, Africa & Pacific',
    title_ko: '아메리카 · 아프리카 · 오세아니아',
    subtitle_en: 'Vibrant traditions from Mexico, Brazil, Africa, and Aotearoa',
    subtitle_ko: '라틴아메리카, 아프리카, 태평양의 예술 유산',
    categories: ['latin_american', 'african_oceanic'],
  },
  {
    slug: 'modern_abstraction',
    title_key: 'exh_modern_abstraction',
    title_en: 'Abstract, Modern & Geometry',
    title_ko: '추상 · 현대 · 기하학',
    subtitle_en: 'Bold form, modernist color fields, and graphic clarity',
    subtitle_ko: '대담한 색면과 조형미가 돋보이는 추상 · 현대 미술',
    categories: ['abstract_modern'],
  },
];

export const EXHIBITION_BY_SLUG = new Map(EXHIBITIONS.map((e) => [e.slug, e]));

export function getExhibition(slug) {
  return EXHIBITION_BY_SLUG.get(slug) || null;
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
