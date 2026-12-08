-- Composite indexes for aspect_class filtered feeds (?aspect=widescreen).
CREATE INDEX IF NOT EXISTS idx_artworks_aspect_rand ON artworks(aspect_class, rand_key);
CREATE INDEX IF NOT EXISTS idx_artworks_inst_aspect_rand ON artworks(institution_slug, aspect_class, rand_key);
