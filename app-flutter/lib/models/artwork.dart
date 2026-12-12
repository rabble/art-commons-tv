final RegExp _trailingSlashesPattern = RegExp(r'/+$');
final RegExp _leadingSlashesPattern = RegExp(r'^/+');
final RegExp _localeSeparatorPattern = RegExp(r'[-_]');

/// Resolves relative catalog or asset URLs against [cdnBaseUrl] while leaving
/// absolute HTTP/HTTPS URLs untouched.
String resolveCdnUrl(String rawUrl, String cdnBaseUrl) {
  final trimmed = rawUrl.trim();
  if (trimmed.isEmpty) return trimmed;
  if (trimmed.startsWith('https://') || trimmed.startsWith('http://')) {
    return trimmed;
  }
  final base = cdnBaseUrl.trim().replaceAll(_trailingSlashesPattern, '');
  if (base.isEmpty) return trimmed;
  final rel = trimmed.replaceFirst(_leadingSlashesPattern, '');
  return '$base/$rel';
}

/// Canonical artwork record matching `shared/catalog/schema.json`.
class Artwork {
  const Artwork({
    required this.id,
    required this.title,
    required this.artist,
    required this.year,
    required this.medium,
    required this.sourceInstitution,
    required this.institutionSlug,
    required this.license,
    required this.attributionText,
    required this.sourceUrl,
    required this.categories,
    required this.tags,
    required this.aspectClass,
    required this.width,
    required this.height,
    required this.dominantHex,
    required this.mood,
    required this.depictedLocation,
    required this.imageUrl,
    required this.thumbUrl,
  });

  static const Set<String> validLicenses = {
    'CC0 1.0',
    'Public Domain',
    'CC-BY 4.0',
    'CC-BY 3.0',
    'CC-BY-SA 4.0',
    'CC-BY-SA 3.0',
    'CC-BY-NC 4.0',
    'CC-BY-NC 3.0',
    'CC-BY-NC-SA 4.0',
    'CC-BY-NC-SA 3.0',
    'KOGL Type 1',
    'KOGL Type 2',
    'Open Non-Commercial',
  };
  static const Set<String> validAspectClasses = {
    'widescreen',
    'standard',
    'portrait',
  };
  static const Set<String> validMoods = {'warm', 'cool', 'moody', 'bright'};
  static final RegExp _hexColorPattern = RegExp(r'^#[0-9a-fA-F]{6}$');
  static const Set<String> validInstitutionSlugs = {
    'wikimedia_featured',
    'nasa_images',
    'esa_eso',
    'usgs_earth',
    'wp_photos',
    'wiki_loves',
    'wellcome',
    'japan_search',
    'vam_london',
    'harvard_art',
    'smithsonian',
    'europeana',
    'tepapa_nz',
    'npm_taipei',
    'palace_beijing',
    'tnm_japan',
    'nmk_korea',
    'nm_delhi',
    'mia_doha',
    'munal_mexico',
    'pinacoteca_sp',
    'mnba_argentina',
    'auckland_art',
    'african_commons',
    'rijksmuseum',
    'smk_denmark',
    'met',
    'aic',
    'cma',
    'nga',
    'nps',
    'loc',
  };
  static const Set<String> validCategorySlugs = {
    'landscapes',
    'national_parks',
    'seascapes',
    'skies_sunsets',
    'night_nocturnes',
    'impressionism',
    'ukiyo_e',
    'east_asian_ink',
    'south_asian',
    'islamic_persian',
    'latin_american',
    'african_oceanic',
    'dutch_masters',
    'renaissance',
    'architecture',
    'botanical',
    'wildlife',
    'still_life',
    'abstract_modern',
    'portraits',
    'space_cosmos',
    'photography',
  };

  final String id;
  final String title;
  final String artist;
  final String year;
  final String medium;
  final String sourceInstitution;
  final String institutionSlug;
  final String license;
  final String attributionText;
  final String sourceUrl;
  final List<String> categories;
  final List<String> tags;
  final String aspectClass;
  final int width;
  final int height;
  final String dominantHex;
  final String mood;
  final Map<String, String>? depictedLocation;
  final String imageUrl;
  final String thumbUrl;

  bool get isCc0 => license == 'CC0 1.0';
  bool get isWidescreen => aspectClass == 'widescreen';

  static const Set<String> _photoInstitutionSlugs = {
    'nps',
    'loc',
    'nasa_images',
    'esa_eso',
    'usgs_earth',
    'wp_photos',
    'wiki_loves',
  };

  static const Set<String> _fineArtStyleCategories = {
    'impressionism',
    'dutch_masters',
    'renaissance',
    'ukiyo_e',
    'east_asian_ink',
    'south_asian',
    'islamic_persian',
    'latin_american',
    'african_oceanic',
  };

  static final RegExp _photoMediumPattern = RegExp(
    r'(?:photograph|daguerreotype|albumen|gelatin\s+silver|silver\s+gelatin|'
    r'cyanotype|tintype|ambrotype|chromogenic|waxed\s+paper\s+negative|'
    r'salted\s+paper\s+print|photogravure|satellite\s+earth\s+imagery|'
    r'telescope\s+imaging|space\s+imaging)',
    caseSensitive: false,
  );

  /// True when this work is a photograph, orbital/telescope image, or satellite
  /// capture rather than a painting, print, drawing, or traditional fine art.
  bool get isPhotograph {
    if (_photoInstitutionSlugs.contains(institutionSlug)) return true;
    if (categories.contains('photography')) return true;
    if (institutionSlug == 'wikimedia_featured') {
      if (categories.any(_fineArtStyleCategories.contains)) return false;
      final titleAndTags = '$title ${tags.join(' ')}'.toLowerCase();
      return !titleAndTags.contains('painting');
    }
    final med = medium.trim().toLowerCase();
    if (med.isNotEmpty &&
        med != 'photography & fine art' &&
        _photoMediumPattern.hasMatch(med)) {
      return true;
    }
    return false;
  }

  /// True when the artwork's real pixel dimensions naturally fill a 16:9 TV
  /// screen edge-to-edge without heavy cropping or low-res vertical upscaling.
  bool get canFillScreen {
    if (width <= 0 || height <= 0) return false;
    final ratio = width / height;
    final minEdge = width < height ? width : height;
    return ratio >= 1.42 && ratio <= 2.25 && minEdge >= 600;
  }

  /// True when `BoxFit.cover` in Fill Screen mode crops at most ~25% instead
  /// of zooming into a thin strip of an extreme portrait or handscroll.
  bool get canSafeCover {
    if (width <= 0 || height <= 0) return false;
    final ratio = width / height;
    final minEdge = width < height ? width : height;
    return ratio >= 1.25 && ratio <= 2.35 && minEdge >= 600;
  }

  bool get hasVerifiedLocation => localizedLocation('en') != null;

  /// Returns a localized depicted location string for [langCode], normalizing
  /// locale tags (e.g. `ko_KR` / `ko-KR` -> `ko`), falling back to `en` if the
  /// requested language is absent or blank, and returning `null` when absent or
  /// whitespace-only.
  String? localizedLocation(String langCode) {
    final loc = depictedLocation;
    if (loc == null || loc.isEmpty) return null;

    final normalized = langCode
        .trim()
        .toLowerCase()
        .split(_localeSeparatorPattern)
        .firstWhere((part) => part.isNotEmpty, orElse: () => '');

    if (normalized.isNotEmpty) {
      final direct = loc[normalized]?.trim();
      if (direct != null && direct.isNotEmpty) {
        return direct;
      }
    }

    final fallback = loc['en']?.trim();
    if (fallback != null && fallback.isNotEmpty) {
      return fallback;
    }

    return null;
  }

  /// Parses an [Artwork] from decoded JSON, validating required schema fields
  /// and optionally resolving relative URLs against [cdnBaseUrl].
  factory Artwork.fromJson(
    Map<String, dynamic> json, {
    String cdnBaseUrl = '',
  }) {
    final id = _requireString(json, 'id');
    final title = _requireString(json, 'title');
    final artist = _requireString(json, 'artist');
    final year = _requireString(json, 'year');
    final medium = _requireString(json, 'medium');
    final sourceInstitution = _requireString(json, 'source_institution');
    final institutionSlug = _requireString(json, 'institution_slug');
    final license = _requireString(json, 'license');
    if (!validLicenses.contains(license)) {
      throw FormatException('Unsupported license "$license" on artwork "$id"');
    }
    final attributionText = _requireString(json, 'attribution_text');
    final sourceUrl = _requireString(json, 'source_url');
    if (!_isHttpUrl(sourceUrl)) {
      throw FormatException(
        'Invalid source_url "$sourceUrl" on artwork "$id"',
      );
    }

    final categories = _requireStringList(json, 'categories', id);
    final tags = _requireStringList(json, 'tags', id);

    final aspectClass = _requireString(json, 'aspect_class');
    if (!validAspectClasses.contains(aspectClass)) {
      throw FormatException(
        'Invalid aspect_class "$aspectClass" on artwork "$id"',
      );
    }

    final width = _requirePositiveInt(json, 'width', id);
    final height = _requirePositiveInt(json, 'height', id);
    final dominantHex = _requireString(json, 'dominant_hex');
    if (!_hexColorPattern.hasMatch(dominantHex)) {
      throw FormatException(
        'Invalid dominant_hex "$dominantHex" on artwork "$id"',
      );
    }
    final mood = _requireString(json, 'mood');
    if (!validMoods.contains(mood)) {
      throw FormatException('Invalid mood "$mood" on artwork "$id"');
    }

    final depictedLocation = _parseLocation(json['depicted_location'], id);
    final rawImageUrl = _requireString(json, 'image_url');
    final rawThumbUrl = _requireString(json, 'thumb_url');
    final imageUrl = resolveCdnUrl(rawImageUrl, cdnBaseUrl);
    final thumbUrl = resolveCdnUrl(rawThumbUrl, cdnBaseUrl);
    if (!_isHttpUrl(imageUrl)) {
      throw FormatException(
        'Invalid image_url "$imageUrl" on artwork "$id"',
      );
    }
    if (!_isHttpUrl(thumbUrl)) {
      throw FormatException(
        'Invalid thumb_url "$thumbUrl" on artwork "$id"',
      );
    }

    return Artwork(
      id: id,
      title: title,
      artist: artist,
      year: year,
      medium: medium,
      sourceInstitution: sourceInstitution,
      institutionSlug: institutionSlug,
      license: license,
      attributionText: attributionText,
      sourceUrl: sourceUrl,
      categories: List<String>.unmodifiable(categories),
      tags: List<String>.unmodifiable(tags),
      aspectClass: aspectClass,
      width: width,
      height: height,
      dominantHex: dominantHex,
      mood: mood,
      depictedLocation: depictedLocation,
      imageUrl: imageUrl,
      thumbUrl: thumbUrl,
    );
  }

  /// Serializes this artwork to the canonical JSON format defined in
  /// `shared/catalog/schema.json`.
  Map<String, dynamic> toJson() {
    Map<String, String>? serializedLocation;
    if (depictedLocation != null) {
      final cleaned = <String, String>{};
      depictedLocation!.forEach((k, v) {
        final trimmed = v.trim();
        if (trimmed.isNotEmpty) {
          cleaned[k] = trimmed;
        }
      });
      if (cleaned.isNotEmpty) {
        serializedLocation = cleaned;
      }
    }

    return {
      'id': id,
      'title': title,
      'artist': artist,
      'year': year,
      'medium': medium,
      'source_institution': sourceInstitution,
      'institution_slug': institutionSlug,
      'license': license,
      'attribution_text': attributionText,
      'source_url': sourceUrl,
      'categories': categories,
      'tags': tags,
      'aspect_class': aspectClass,
      'width': width,
      'height': height,
      'dominant_hex': dominantHex,
      'mood': mood,
      'depicted_location': serializedLocation,
      'image_url': imageUrl,
      'thumb_url': thumbUrl,
    };
  }

  Artwork copyWith({
    String? imageUrl,
    String? thumbUrl,
    Map<String, String>? depictedLocation,
  }) {
    return Artwork(
      id: id,
      title: title,
      artist: artist,
      year: year,
      medium: medium,
      sourceInstitution: sourceInstitution,
      institutionSlug: institutionSlug,
      license: license,
      attributionText: attributionText,
      sourceUrl: sourceUrl,
      categories: categories,
      tags: tags,
      aspectClass: aspectClass,
      width: width,
      height: height,
      dominantHex: dominantHex,
      mood: mood,
      depictedLocation: depictedLocation ?? this.depictedLocation,
      imageUrl: imageUrl ?? this.imageUrl,
      thumbUrl: thumbUrl ?? this.thumbUrl,
    );
  }

  static bool _isHttpUrl(String value) =>
      value.startsWith('https://') || value.startsWith('http://');

  static String _requireString(Map<String, dynamic> json, String key) {
    final value = json[key];
    if (value is! String || value.trim().isEmpty) {
      throw FormatException('Missing or empty string field "$key"');
    }
    return value.trim();
  }

  static int _requirePositiveInt(
    Map<String, dynamic> json,
    String key,
    String id,
  ) {
    final value = json[key];
    if (value is! int || value <= 0) {
      throw FormatException(
        'Field "$key" must be a positive integer on artwork "$id"',
      );
    }
    return value;
  }

  static List<String> _requireStringList(
    Map<String, dynamic> json,
    String key,
    String id,
  ) {
    final raw = json[key];
    if (raw is! List || raw.isEmpty) {
      throw FormatException(
        'Field "$key" must be a non-empty list on artwork "$id"',
      );
    }
    final out = <String>[];
    for (final entry in raw) {
      if (entry is! String || entry.trim().isEmpty) {
        throw FormatException(
          'Invalid string item in "$key" on artwork "$id"',
        );
      }
      out.add(entry.trim());
    }
    return out;
  }

  static Map<String, String>? _parseLocation(dynamic raw, String id) {
    if (raw == null) return null;
    if (raw is! Map) {
      throw FormatException('Invalid depicted_location on artwork "$id"');
    }
    final parsed = <String, String>{};
    for (final entry in raw.entries) {
      final k = entry.key;
      final v = entry.value;
      if (k is String && v is String) {
        final keyNorm = k.trim().toLowerCase();
        final valTrimmed = v.trim();
        if (keyNorm.isNotEmpty && valTrimmed.isNotEmpty) {
          parsed[keyNorm] = valTrimmed;
        }
      }
    }
    return parsed.isEmpty ? null : Map<String, String>.unmodifiable(parsed);
  }
}
