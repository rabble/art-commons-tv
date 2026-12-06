import 'dart:convert';

import 'package:commons_frame/models/artwork.dart';
import 'package:commons_frame/models/catalog.dart';
import 'package:commons_frame/services/catalog_repository.dart';
import 'package:commons_frame/services/taste_store.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

Map<String, dynamic> _sampleArtworkJson({
  required String id,
  required String imageUrl,
  required String thumbUrl,
  Map<String, dynamic>? depictedLocation = const {
    'en': 'Yosemite Valley, California',
    'ko': '캘리포니아 요세미티 밸리',
  },
}) {
  return {
    'id': id,
    'title': 'Artwork $id',
    'artist': 'Albert Bierstadt',
    'year': '1875',
    'medium': 'Oil on canvas',
    'source_institution': 'National Gallery of Art',
    'institution_slug': 'nga',
    'license': 'CC0 1.0',
    'attribution_text': 'Albert Bierstadt, Artwork $id. NGA, CC0.',
    'source_url': 'https://www.nga.gov/collection/art-object-page.166428.html',
    'categories': ['landscapes', 'national_parks'],
    'tags': ['sierra-nevada', 'mountains'],
    'aspect_class': 'widescreen',
    'width': 1920,
    'height': 1080,
    'dominant_hex': '#382b1a',
    'mood': 'warm',
    'depicted_location': depictedLocation,
    'image_url': imageUrl,
    'thumb_url': thumbUrl,
  };
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('CatalogRepository', () {
    test(
        'loadInitial loads bundled starter catalog immediately when cache is empty',
        () async {
      final store = InMemoryTasteStore();
      final repo = CatalogRepository(
        cdnBaseUrl: 'https://commons.b-cdn.net',
        cacheStore: store,
        httpClient: MockClient((_) async => http.Response('unexpected', 500)),
      );

      final catalog = await repo.loadInitial();
      expect(catalog.source, equals(CatalogSource.bundled));
      expect(catalog.version, equals(1));
      expect(catalog.artworks.length, greaterThanOrEqualTo(150));

      final allCategories =
          catalog.artworks.expand((a) => a.categories).toSet();
      final allInstitutions =
          catalog.artworks.map((a) => a.institutionSlug).toSet();
      expect(allCategories.length, equals(16));
      expect(allInstitutions.length, equals(7));
    });


    test(
        'loadInitial ignores and clears the legacy cached full catalog (spec 7.7)',
        () async {
      final legacy = jsonEncode({
        'version': 2,
        'generated_at': '2026-12-05T01:00:00Z',
        'artworks': [
          _sampleArtworkJson(
            id: 'legacy-cdn',
            imageUrl: 'https://commons.b-cdn.net/art/legacy/display.webp',
            thumbUrl: 'https://commons.b-cdn.net/art/legacy/thumb.webp',
          ),
        ],
      });
      final store = InMemoryTasteStore(initialCatalogJson: legacy);
      var requests = 0;
      final repo = CatalogRepository(
        cdnBaseUrl: 'https://commons.b-cdn.net',
        cacheStore: store,
        httpClient: MockClient((_) async {
          requests++;
          return http.Response('offline', 503);
        }),
      );

      final initial = await repo.loadInitial();
      expect(initial.source, equals(CatalogSource.bundled));
      expect(initial.artworks.any((a) => a.id == 'legacy-cdn'), isFalse);
      expect(await store.loadCachedCatalogJson(), isNull);
      expect(requests, equals(0), reason: 'boot never waits on the network');
      repo.dispose();
    });

    test(
        'loadInitial rescues legacy-cached favorites into the favorites '
        'snapshot before clearing the legacy keys', () async {
      final legacy = jsonEncode({
        'version': 2,
        'generated_at': '2026-12-05T01:00:00Z',
        'artworks': [
          _sampleArtworkJson(
            id: 'legacy-fav',
            // Older builds cached raw CDN JSON with relative asset paths.
            imageUrl: 'art/legacy-fav/display.webp',
            thumbUrl: 'art/legacy-fav/thumb.webp',
          ),
          _sampleArtworkJson(
            id: 'legacy-other',
            imageUrl: 'https://commons.b-cdn.net/art/o/display.webp',
            thumbUrl: 'https://commons.b-cdn.net/art/o/thumb.webp',
          ),
          {'id': 'broken-fav'},
          _sampleArtworkJson(
            id: 'snap-fav',
            imageUrl: 'https://commons.b-cdn.net/art/stale/display.webp',
            thumbUrl: 'https://commons.b-cdn.net/art/stale/thumb.webp',
          ),
        ],
      });
      final snapFav = Artwork.fromJson(_sampleArtworkJson(
        id: 'snap-fav',
        imageUrl: 'https://commons.b-cdn.net/art/snap/display.webp',
        thumbUrl: 'https://commons.b-cdn.net/art/snap/thumb.webp',
      ));
      SharedPreferences.setMockInitialValues(<String, Object>{
        'commons_frame.cached_catalog.v1': legacy,
        'commons_frame.cached_catalog_sha.v1': 'abc123',
      });
      final prefs = await SharedPreferences.getInstance();
      final store = SharedPreferencesTasteStore(prefs);
      await store.saveFavoritesSnapshot(<Artwork>[snapFav]);
      final repo = CatalogRepository(
        cdnBaseUrl: 'https://commons.b-cdn.net/',
        cacheStore: store,
        httpClient: MockClient((_) async => http.Response('offline', 503)),
      );

      await repo.loadInitial(
        favoriteIds: const {'legacy-fav', 'broken-fav', 'snap-fav'},
      );

      final snapshot = await store.loadFavoritesSnapshot();
      expect(snapshot.map((a) => a.id), equals(['legacy-fav', 'snap-fav']));
      expect(
        snapshot.first.imageUrl,
        equals('https://commons.b-cdn.net/art/legacy-fav/display.webp'),
      );
      // The existing snapshot copy wins over the stale legacy copy.
      expect(snapshot.last.imageUrl, equals(snapFav.imageUrl));
      expect(prefs.containsKey('commons_frame.cached_catalog.v1'), isFalse);
      expect(prefs.containsKey('commons_frame.cached_catalog_sha.v1'), isFalse);
      repo.dispose();
    });

    test('loadInitial keeps the legacy cache when rescued favorites fail to '
        'save, so the next boot can retry', () async {
      final legacy = jsonEncode({
        'version': 1,
        'artworks': [
          _sampleArtworkJson(
            id: 'legacy-fav',
            imageUrl: 'https://commons.b-cdn.net/art/l/display.webp',
            thumbUrl: 'https://commons.b-cdn.net/art/l/thumb.webp',
          ),
        ],
      });
      final store = _FailingSnapshotStore(initialCatalogJson: legacy);
      final repo = CatalogRepository(cdnBaseUrl: '', cacheStore: store);
      final initial = await repo.loadInitial(favoriteIds: const {'legacy-fav'});
      expect(initial.source, equals(CatalogSource.bundled));
      expect(await store.loadCachedCatalogJson(), equals(legacy));
    });

    test('exposes a feed API client bound to the CDN base and shared client',
        () async {
      Uri? requested;
      final repo = CatalogRepository(
        cdnBaseUrl: 'https://media.example.test/',
        cacheStore: InMemoryTasteStore(),
        httpClient: MockClient((req) async {
          requested = req.url;
          return http.Response('nope', 500);
        }),
      );
      expect(repo.feedApi.isEnabled, isTrue);
      expect(await repo.feedApi.fetchManifest(), isNull);
      expect(requested.toString(),
          equals('https://media.example.test/api/manifest'));

      final offline = CatalogRepository(
        cdnBaseUrl: '',
        cacheStore: InMemoryTasteStore(),
        httpClient:
            MockClient((_) => Future.error(Exception('Should not fetch'))),
      );
      expect(offline.feedApi.isEnabled, isFalse);
      expect(await offline.feedApi.fetchFeedPage('for_you', limit: 60), isNull);
    });

    test('round-trips the favorites snapshot through the taste store',
        () async {
      final store = InMemoryTasteStore();
      final repo = CatalogRepository(cdnBaseUrl: '', cacheStore: store);
      final starter = await repo.loadInitial();
      expect(await repo.loadFavoritesSnapshot(), isEmpty);

      await repo.saveFavoritesSnapshot(starter.artworks.take(2).toList());
      final loaded = await repo.loadFavoritesSnapshot();
      expect(loaded.map((a) => a.id),
          equals(starter.artworks.take(2).map((a) => a.id)));
    });
  });
}

class _FailingSnapshotStore extends InMemoryTasteStore {
  _FailingSnapshotStore({super.initialCatalogJson});

  @override
  Future<void> saveFavoritesSnapshot(List<Artwork> artworks) async {
    throw StateError('quota exceeded');
  }
}
