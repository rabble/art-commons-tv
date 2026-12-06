import 'dart:convert';

import 'package:commons_frame/models/artwork.dart';
import 'package:commons_frame/models/catalog.dart';
import 'package:commons_frame/services/feed_api_client.dart';
import 'package:commons_frame/services/taste_store.dart';
import 'package:flutter/services.dart';
import 'package:http/http.dart' as http;

/// Boots the gallery instantly from the bundled starter catalog and exposes
/// the D1-backed `/api/feed` client used to top up the rolling pool.
///
/// The full remote catalog is no longer fetched or cached (spec §7.7); any
/// legacy cached copy is cleared on [loadInitial].
class CatalogRepository {
  CatalogRepository({
    String cdnBaseUrl = defaultCdnBaseUrl,
    http.Client? httpClient,
    TasteStore? cacheStore,
    AssetBundle? assetBundle,
    Duration manifestTimeout = defaultManifestTimeout,
    Duration feedTimeout = defaultFeedTimeout,
  })  : _ownsHttpClient = httpClient == null,
        _cacheStore = cacheStore ?? InMemoryTasteStore(),
        _assetBundle = assetBundle ?? rootBundle,
        _httpClient = httpClient ?? http.Client() {
    feedApi = FeedApiClient(
      baseUrl: cdnBaseUrl,
      httpClient: _httpClient,
      manifestTimeout: manifestTimeout,
      feedTimeout: feedTimeout,
    );
  }

  static const String starterAssetPath = 'assets/catalog/starter-catalog.json';
  static const String defaultCdnBaseUrl = String.fromEnvironment(
    'COMMONS_CDN_BASE_URL',
    defaultValue: 'https://media.artcommonstv.rabblelabs.com',
  );

  final bool _ownsHttpClient;
  final http.Client _httpClient;
  final TasteStore _cacheStore;
  final AssetBundle _assetBundle;

  /// `/api/manifest` + `/api/feed` client bound to the CDN base. Disabled
  /// (never fetches) when the base URL is empty.
  late final FeedApiClient feedApi;

  /// Returns the bundled starter catalog without touching the network, after
  /// clearing any legacy cached full catalog left by older builds.
  Future<Catalog> loadInitial() async {
    try {
      await _cacheStore.clearCachedCatalog();
    } catch (_) {
      // Failing to clear stale bytes must never block boot.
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

  /// Loads the persisted favorites snapshot; never throws.
  Future<List<Artwork>> loadFavoritesSnapshot() async {
    try {
      return await _cacheStore.loadFavoritesSnapshot();
    } catch (_) {
      return const <Artwork>[];
    }
  }

  /// Persists the favorites snapshot (capped by the store); never throws.
  Future<void> saveFavoritesSnapshot(List<Artwork> artworks) async {
    try {
      await _cacheStore.saveFavoritesSnapshot(artworks);
    } catch (_) {
      // Persistence failures leave the in-memory pool untouched.
    }
  }

  /// Releases the underlying HTTP client when owned by this repository.
  void dispose() {
    if (_ownsHttpClient) {
      _httpClient.close();
    }
  }
}
