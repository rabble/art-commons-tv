-- Dedicated indexed media_type column ('painting' | 'photo') for Painting vs. Photo filtering (?media=painting|photo).
ALTER TABLE artworks ADD COLUMN media_type TEXT NOT NULL DEFAULT 'painting';

UPDATE artworks
SET media_type = 'photo'
WHERE
  institution_slug IN ('nps', 'loc', 'nasa_images', 'esa_eso', 'usgs_earth', 'wp_photos', 'wiki_loves')
  OR categories_json LIKE '%"photography"%'
  OR (
    institution_slug = 'wikimedia_featured'
    AND categories_json NOT LIKE '%"impressionism"%'
    AND categories_json NOT LIKE '%"dutch_masters"%'
    AND categories_json NOT LIKE '%"renaissance"%'
    AND categories_json NOT LIKE '%"ukiyo_e"%'
    AND categories_json NOT LIKE '%"east_asian_ink"%'
    AND categories_json NOT LIKE '%"south_asian"%'
    AND categories_json NOT LIKE '%"islamic_persian"%'
    AND categories_json NOT LIKE '%"latin_american"%'
    AND categories_json NOT LIKE '%"african_oceanic"%'
    AND lower(title) NOT LIKE '%painting%'
    AND lower(tags_json) NOT LIKE '%painting%'
  )
  OR (
    lower(medium) != 'photography & fine art'
    AND (
      lower(medium) LIKE '%photograph%'
      OR lower(medium) LIKE '%daguerreotype%'
      OR lower(medium) LIKE '%albumen%'
      OR lower(medium) LIKE '%gelatin silver%'
      OR lower(medium) LIKE '%silver gelatin%'
      OR lower(medium) LIKE '%cyanotype%'
      OR lower(medium) LIKE '%tintype%'
      OR lower(medium) LIKE '%ambrotype%'
      OR lower(medium) LIKE '%chromogenic%'
      OR lower(medium) LIKE '%waxed paper negative%'
      OR lower(medium) LIKE '%salted paper print%'
      OR lower(medium) LIKE '%photogravure%'
      OR lower(medium) LIKE '%satellite earth imagery%'
      OR lower(medium) LIKE '%telescope imaging%'
      OR lower(medium) LIKE '%space imaging%'
    )
  );

CREATE INDEX IF NOT EXISTS idx_artworks_media_rand ON artworks(media_type, rand_key);
CREATE INDEX IF NOT EXISTS idx_artworks_media_aspect_rand ON artworks(media_type, aspect_class, rand_key);
