import 'dart:convert';

import 'package:commons_frame/models/catalog.dart';
import 'package:commons_frame/services/taste_store.dart';
import 'package:flutter/services.dart';
import 'package:http/http.dart' as http;

/// Loads the initial artwork catalog immediately from local cache or bundled
/// starter asset, and refreshes asynchronously from Bunny CDN without throwing.
class CatalogRepository {
  CatalogRepository({
    String cdnBaseUrl = defaultCdnBaseUrl,
    http.Client? httpClient,
    TasteStore? cacheStore,
    AssetBundle? assetBundle,
    Duration timeout = defaultTimeout,
  })  : _cdnBaseUrl = cdnBaseUrl.trim().replaceAll(RegExp(r'/+$'), ''),
        _ownsHttpClient = httpClient == null,
        _httpClient = httpClient ?? http.Client(),
        _cacheStore = cacheStore ?? InMemoryTasteStore(),
        _assetBundle = assetBundle ?? rootBundle,
        _timeout = timeout;

  static const String starterAssetPath = 'assets/catalog/starter-catalog.json';
  static const String defaultCdnBaseUrl = String.fromEnvironment(
    'COMMONS_CDN_BASE_URL',
    defaultValue: 'https://media.artcommonstv.rabblelabs.com',
  );
  static const Duration defaultTimeout = Duration(seconds: 3);

  final String _cdnBaseUrl;
  final bool _ownsHttpClient;
  final http.Client _httpClient;
  final TasteStore _cacheStore;
  final AssetBundle _assetBundle;
  final Duration _timeout;

  /// Returns a valid catalog immediately without waiting on the network:
  /// prefers a previously validated cached CDN copy and falls back cleanly
  /// to the bundled starter catalog.
  Future<Catalog> loadInitial() async {
    final cachedJson = await _cacheStore.loadCachedCatalogJson();
    if (cachedJson != null && cachedJson.trim().isNotEmpty) {
      final cachedCatalog = _tryParseCatalog(
        cachedJson,
        source: CatalogSource.cache,
        cdnBaseUrl: _cdnBaseUrl,
      );
      if (cachedCatalog != null) {
        return cachedCatalog;
      }
      await _cacheStore.clearCachedCatalog();
    }

    final starterRaw = await _assetBundle.loadString(starterAssetPath);
    final decoded = jsonDecode(starterRaw);
    if (decoded is! Map) {
      throw const FormatException('Bundled starter catalog must be a JSON map');
    }
    return Catalog.fromJson(
      Map<String, dynamic>.from(decoded),
      source: CatalogSource.bundled,
    );
  }

  /// Attempts to fetch `catalog/manifest.json` and the referenced catalog from
  /// Bunny CDN within [_timeout] (3s default). Returns `null` on missing CDN
  /// config, unchanged SHA-256 cache hit, network errors, timeouts, non-200
  /// status codes, or invalid JSON—never throwing.
  Future<Catalog?> refreshFromCdn() async {
    if (_cdnBaseUrl.isEmpty) {
      return null;
    }

    try {
      return await _fetchFromCdn(_cdnBaseUrl).timeout(_timeout);
    } catch (_) {
      return null;
    }
  }

  Future<Catalog?> _fetchFromCdn(String base) async {
    final manifestUri = Uri.parse('$base/catalog/manifest.json');
    final manifestResp = await _httpClient.get(manifestUri);
    if (manifestResp.statusCode != 200) {
      return null;
    }

    final manifestDecoded = jsonDecode(utf8.decode(manifestResp.bodyBytes));
    if (manifestDecoded is! Map) {
      return null;
    }
    final manifest = CatalogManifest.fromJson(
      Map<String, dynamic>.from(manifestDecoded),
      cdnBaseUrl: base,
    );

    if (manifest.sha256 != null) {
      final cachedSha = await _cacheStore.loadCachedCatalogSha();
      if (cachedSha == manifest.sha256) {
        final cachedJson = await _cacheStore.loadCachedCatalogJson();
        if (cachedJson != null &&
            _tryParseCatalog(
                  cachedJson,
                  source: CatalogSource.cache,
                  cdnBaseUrl: _cdnBaseUrl,
                ) !=
                null) {
          return null;
        }
      }
    }

    final catalogUri = Uri.tryParse(manifest.catalogUrl);
    if (catalogUri == null ||
        !(catalogUri.scheme == 'https' || catalogUri.scheme == 'http') ||
        catalogUri.host.isEmpty) {
      return null;
    }

    final catalogResp = await _httpClient.get(catalogUri);
    if (catalogResp.statusCode != 200) {
      return null;
    }

    final catalogBody = utf8.decode(catalogResp.bodyBytes);
    final catalog = _tryParseCatalog(
      catalogBody,
      source: CatalogSource.cdn,
      cdnBaseUrl: _cdnBaseUrl,
    );
    if (catalog == null) {
      return null;
    }

    await _cacheStore.saveCachedCatalogJson(
      jsonEncode(catalog.toJson()),
      manifestSha256: manifest.sha256,
    );
    return catalog;
  }

  /// Releases the underlying HTTP client when owned by this repository.
  void dispose() {
    if (_ownsHttpClient) {
      _httpClient.close();
    }
  }

  Catalog? _tryParseCatalog(
    String rawJson, {
    required CatalogSource source,
    required String cdnBaseUrl,
  }) {
    try {
      final decoded = jsonDecode(rawJson);
      if (decoded is! Map) return null;
      return Catalog.fromJson(
        Map<String, dynamic>.from(decoded),
        source: source,
        cdnBaseUrl: cdnBaseUrl,
      );
    } catch (_) {
      return null;
    }
  }
}
