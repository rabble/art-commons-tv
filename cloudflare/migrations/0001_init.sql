-- Art Commons TV catalog (Cloudflare D1). See docs/superpowers/specs/2026-12-06-cloudflare-100k-scale-design.md §5.2 and §7.
CREATE TABLE IF NOT EXISTS artworks (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  artist TEXT NOT NULL,
  year TEXT NOT NULL,
  medium TEXT NOT NULL,
  source_institution TEXT NOT NULL,
  institution_slug TEXT NOT NULL,
  license TEXT NOT NULL,
  attribution_text TEXT NOT NULL,
  source_url TEXT NOT NULL,
  categories_json TEXT NOT NULL,
  tags_json TEXT NOT NULL,
  aspect_class TEXT NOT NULL,
  width INTEGER NOT NULL,
  height INTEGER NOT NULL,
  dominant_hex TEXT NOT NULL,
  mood TEXT NOT NULL,
  depicted_location_json TEXT,
  image_url TEXT NOT NULL,
  thumb_url TEXT NOT NULL,
  rand_key INTEGER NOT NULL,
  created_at TEXT NOT NULL
);

-- rand_key is unique so the `next_cursor = last + 1` ring walk never skips a tied row.
CREATE UNIQUE INDEX IF NOT EXISTS idx_artworks_rand ON artworks(rand_key);
CREATE INDEX IF NOT EXISTS idx_artworks_inst_rand ON artworks(institution_slug, rand_key);

CREATE TABLE IF NOT EXISTS artwork_categories (
  category_slug TEXT NOT NULL,
  rand_key INTEGER NOT NULL,
  artwork_id TEXT NOT NULL,
  PRIMARY KEY (category_slug, rand_key, artwork_id)
) WITHOUT ROWID;

-- Lets re-syncs delete an artwork's category rows without a table scan.
CREATE INDEX IF NOT EXISTS idx_artcat_artwork ON artwork_categories(artwork_id);

CREATE TABLE IF NOT EXISTS catalog_meta (
  key TEXT PRIMARY KEY,
  value_json TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
