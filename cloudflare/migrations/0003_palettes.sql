-- Color palette classification column and index for palette-filtered feeds (?palette=warm_earth).
ALTER TABLE artworks ADD COLUMN palette TEXT NOT NULL DEFAULT 'muted_neutrals';
CREATE INDEX IF NOT EXISTS idx_artworks_palette_rand ON artworks(palette, rand_key);
