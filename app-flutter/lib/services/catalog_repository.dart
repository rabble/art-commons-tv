import 'dart:convert';
import 'dart:isolate';

import 'package:commons_frame/models/artwork.dart';
import 'package:commons_frame/models/catalog.dart';
import 'package:commons_frame/services/feed_api_client.dart';
import 'package:commons_frame/services/taste_store.dart';
import 'package:flutter/foundation.dart' show kProfileMode, kReleaseMode;
import 'package:flutter/services.dart';
import 'package:http/http.dart' as http;

const int _starterIsolateThresholdBytes = 32768;

Catalog _parseStarterCatalogString(String raw) {
  final decoded = jsonDecode(raw);
  if (decoded is! Map) {
    throw const FormatException('Bundled starter catalog must be a JSON map');
  }
  return Catalog.fromJson(
    Map<String, dynamic>.from(decoded),
    source: CatalogSource.bundled,
  );
}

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
    this.offloadLargeJson = kReleaseMode || kProfileMode,
  })  : _cdnBaseUrl = cdnBaseUrl,
        _ownsHttpClient = httpClient == null,
        _cacheStore = cacheStore ?? InMemoryTasteStore(),
        _assetBundle = assetBundle ?? rootBundle,
        _httpClient = httpClient ?? http.Client() {
    feedApi = FeedApiClient(
      baseUrl: cdnBaseUrl,
      httpClient: _httpClient,
      manifestTimeout: manifestTimeout,
      feedTimeout: feedTimeout,
      offloadLargeJson: offloadLargeJson,
    );
  }

  final bool offloadLargeJson;

  static const String starterAssetPath = 'assets/catalog/starter-catalog.json';
  static const String defaultCdnBaseUrl = String.fromEnvironment(
    'COMMONS_CDN_BASE_URL',
    defaultValue: 'https://media.artcommonstv.rabblelabs.com',
  );

  final String _cdnBaseUrl;
  final bool _ownsHttpClient;
  final http.Client _httpClient;
  final TasteStore _cacheStore;
  final AssetBundle _assetBundle;

  /// `/api/manifest` + `/api/feed` client bound to the CDN base. Disabled
  /// (never fetches) when the base URL is empty.
  late final FeedApiClient feedApi;

  /// Returns the bundled starter catalog without touching the network, after
  /// clearing any legacy cached full catalog left by older builds.
  ///
  /// Works in [favoriteIds] that exist only in that legacy cache are first
  /// rescued into the favorites snapshot (oldest end) so upgrading never
  /// loses a favorite's metadata. If that save fails the legacy cache is kept
  /// so the next boot can retry.
  Future<Catalog> loadInitial({
    Set<String> favoriteIds = const <String>{},
  }) async {
    var clearLegacy = true;
    try {
      clearLegacy = await _rescueLegacyFavorites(favoriteIds);
    } catch (_) {
      // A corrupt legacy cache is simply dropped.
    }
    if (clearLegacy) {
      try {
        await _cacheStore.clearCachedCatalog();
      } catch (_) {
        // Failing to clear stale bytes must never block boot.
      }
    }

    final starterRaw = await _assetBundle.loadString(starterAssetPath);
    if (offloadLargeJson && starterRaw.length > _starterIsolateThresholdBytes) {
      return Isolate.run(() => _parseStarterCatalogString(starterRaw));
    }
    return _parseStarterCatalogString(starterRaw);
  }

  /// Merges favorited works from the legacy cached catalog into the stored
  /// favorites snapshot. Returns `false` only when rescued favorites could
  /// not be persisted (so the legacy cache must not be cleared yet).
  Future<bool> _rescueLegacyFavorites(Set<String> favoriteIds) async {
    if (favoriteIds.isEmpty) return true;
    final raw = await _cacheStore.loadCachedCatalogJson();
    if (raw == null || raw.trim().isEmpty) return true;
    final decoded = jsonDecode(raw);
    if (decoded is! Map || decoded['artworks'] is! List) return true;

    final snapshot = await _cacheStore.loadFavoritesSnapshot();
    final known = {for (final art in snapshot) art.id};
    final rescued = <Artwork>[];
    for (final item in decoded['artworks'] as List) {
      if (item is! Map) continue;
      final id = item['id'];
      if (id is! String || !favoriteIds.contains(id) || known.contains(id)) {
        continue;
      }
      try {
        final art = Artwork.fromJson(
          Map<String, dynamic>.from(item),
          cdnBaseUrl: _cdnBaseUrl,
        );
        if (known.add(art.id)) rescued.add(art);
      } catch (_) {
        // Drop individual corrupt entries; keep the rest.
      }
    }
    if (rescued.isEmpty) return true;
    try {
      await _cacheStore.saveFavoritesSnapshot(<Artwork>[...rescued, ...snapshot]);
      return true;
    } catch (_) {
      return false;
    }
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
