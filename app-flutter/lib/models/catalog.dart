import 'package:commons_frame/models/artwork.dart';

/// Indicates where an active [Catalog] instance originated.
enum CatalogSource {
  bundled,
  cache,
  cdn,
}

/// Remote catalog manifest published at `catalog/manifest.json` on Bunny CDN.
class CatalogManifest {
  const CatalogManifest({
    required this.version,
    required this.catalogUrl,
    required this.generatedAt,
    required this.artworkCount,
    this.sha256,
  });

  final int version;
  final String catalogUrl;
  final String generatedAt;
  final int artworkCount;
  final String? sha256;

  /// Parses a [CatalogManifest] from decoded JSON, supporting both canonical
  /// `catalog_url` (per `shared/catalog/schema.json`) and relative
  /// `catalog_path` resolved against [cdnBaseUrl].
  factory CatalogManifest.fromJson(
    Map<String, dynamic> json, {
    String cdnBaseUrl = '',
  }) {
    final version = json['version'];
    if (version is! int || version < 1) {
      throw const FormatException('Manifest version must be an integer >= 1');
    }

    final rawCatalogRef = json['catalog_url'] ?? json['catalog_path'];
    if (rawCatalogRef is! String || rawCatalogRef.trim().isEmpty) {
      throw const FormatException('Manifest missing catalog_url/catalog_path');
    }
    final catalogUrl = resolveCdnUrl(rawCatalogRef, cdnBaseUrl);

    final rawGeneratedAt = json['generated_at'];
    if (rawGeneratedAt != null && rawGeneratedAt is! String) {
      throw const FormatException('Manifest generated_at must be a string');
    }
    final generatedAt = (rawGeneratedAt as String?)?.trim() ?? '';

    final artworkCount = json['artwork_count'];
    if (artworkCount is! int || artworkCount < 0) {
      throw const FormatException('Manifest artwork_count must be an int >= 0');
    }

    final rawSha = json['sha256'];
    String? sha256;
    if (rawSha != null) {
      if (rawSha is! String) {
        throw const FormatException('Manifest sha256 must be a string');
      }
      final trimmed = rawSha.trim();
      if (trimmed.isNotEmpty) {
        sha256 = trimmed;
      }
    }

    return CatalogManifest(
      version: version,
      catalogUrl: catalogUrl,
      generatedAt: generatedAt,
      artworkCount: artworkCount,
      sha256: sha256,
    );
  }
}

/// Curated artwork catalog loaded from the bundled starter asset, local cache,
/// or Bunny CDN.
class Catalog {
  const Catalog({
    required this.version,
    required this.generatedAt,
    required this.artworks,
    this.source = CatalogSource.bundled,
  });

  final int version;
  final String generatedAt;
  final List<Artwork> artworks;
  final CatalogSource source;

  /// Parses and validates a catalog payload, requiring an integer `version >= 1`
  /// and a non-empty list of valid [Artwork] records.
  factory Catalog.fromJson(
    Map<String, dynamic> json, {
    CatalogSource source = CatalogSource.cdn,
    String cdnBaseUrl = '',
  }) {
    final version = json['version'];
    if (version is! int || version < 1) {
      throw const FormatException('Catalog version must be an integer >= 1');
    }

    final rawGeneratedAt = json['generated_at'];
    if (rawGeneratedAt != null && rawGeneratedAt is! String) {
      throw const FormatException('Catalog generated_at must be a string');
    }
    final generatedAt = (rawGeneratedAt as String?)?.trim() ?? '';

    final rawArtworks = json['artworks'];
    if (rawArtworks is! List || rawArtworks.isEmpty) {
      throw const FormatException('Catalog artworks must be a non-empty list');
    }

    final artworks = <Artwork>[];
    for (final item in rawArtworks) {
      if (item is! Map<String, dynamic>) {
        if (item is Map) {
          artworks.add(
            Artwork.fromJson(
              Map<String, dynamic>.from(item),
              cdnBaseUrl: cdnBaseUrl,
            ),
          );
          continue;
        }
        throw const FormatException(
            'Catalog artwork entry must be a JSON object');
      }
      artworks.add(Artwork.fromJson(item, cdnBaseUrl: cdnBaseUrl));
    }

    return Catalog(
      version: version,
      generatedAt: generatedAt,
      artworks: List<Artwork>.unmodifiable(artworks),
      source: source,
    );
  }

  /// Serializes this catalog to canonical JSON format.
  Map<String, dynamic> toJson() {
    return {
      'version': version,
      if (generatedAt.isNotEmpty) 'generated_at': generatedAt,
      'artworks': artworks.map((a) => a.toJson()).toList(growable: false),
    };
  }
}
