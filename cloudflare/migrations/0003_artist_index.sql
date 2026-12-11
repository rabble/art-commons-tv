-- Case-insensitive artist index + mood index for instant "More by This Artist"
-- and mood-filtered gallery feeds.
CREATE INDEX IF NOT EXISTS idx_artworks_artist_nocase_rand
  ON artworks (artist COLLATE NOCASE, rand_key);

CREATE INDEX IF NOT EXISTS idx_artworks_mood_rand
  ON artworks (mood, rand_key);
