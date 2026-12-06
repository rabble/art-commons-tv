import 'dart:convert';

import 'package:commons_frame/models/catalog.dart';
import 'package:commons_frame/services/catalog_repository.dart';
import 'package:commons_frame/services/taste_store.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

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

    test('test_catalog_repository_falls_back_on_network_error_or_corrupt_json',
        () async {
      // Case 1: HTTP 500 on manifest
      final repo500 = CatalogRepository(
        cdnBaseUrl: 'https://commons.b-cdn.net',
        cacheStore: InMemoryTasteStore(),
        httpClient: MockClient((_) async => http.Response('Server Error', 500)),
      );
      final starterFrom500 = await repo500.loadInitial();
      expect(starterFrom500.source, equals(CatalogSource.bundled));
      expect(await repo500.refreshFromCdn(), isNull);

      // Case 2: Corrupt non-JSON body
      final repoCorrupt = CatalogRepository(
        cdnBaseUrl: 'https://commons.b-cdn.net',
        cacheStore: InMemoryTasteStore(),
        httpClient: MockClient((req) async {
          if (req.url.path.endsWith('manifest.json')) {
            return http.Response(
              jsonEncode({
                'version': 2,
                'catalog_url':
                    'https://commons.b-cdn.net/catalog/artworks-v2.json',
                'generated_at': '2026-12-05T00:00:00Z',
                'artwork_count': 1,
              }),
              200,
            );
          }
          return http.Response('{not valid json!!!', 200);
        }),
      );
      expect(await repoCorrupt.refreshFromCdn(), isNull);
      expect((await repoCorrupt.loadInitial()).source,
          equals(CatalogSource.bundled));

      // Case 3: Empty artworks array fails validation
      final repoEmpty = CatalogRepository(
        cdnBaseUrl: 'https://commons.b-cdn.net',
        cacheStore: InMemoryTasteStore(),
        httpClient: MockClient((req) async {
          if (req.url.path.endsWith('manifest.json')) {
            return http.Response(
              jsonEncode({
                'version': 2,
                'catalog_url':
                    'https://commons.b-cdn.net/catalog/artworks-v2.json',
                'generated_at': '2026-12-05T00:00:00Z',
                'artwork_count': 0,
              }),
              200,
            );
          }
          return http.Response(
            jsonEncode({'version': 2, 'artworks': []}),
            200,
          );
        }),
      );
      expect(await repoEmpty.refreshFromCdn(), isNull);

      // Case 4: Network exception never throws
      final repoSocketErr = CatalogRepository(
        cdnBaseUrl: 'https://commons.b-cdn.net',
        cacheStore: InMemoryTasteStore(),
        httpClient: MockClient(
            (_) => Future<http.Response>.error(Exception('DNS failed'))),
      );
      expect(await repoSocketErr.refreshFromCdn(), isNull);

      // Case 5: Timeout never throws
      final repoTimeout = CatalogRepository(
        cdnBaseUrl: 'https://commons.b-cdn.net',
        cacheStore: InMemoryTasteStore(),
        timeout: const Duration(milliseconds: 25),
        httpClient: MockClient((_) async {
          await Future<void>.delayed(const Duration(milliseconds: 200));
          return http.Response('{}', 200);
        }),
      );
      expect(await repoTimeout.refreshFromCdn(), isNull);
    });

    test(
        'refreshFromCdn validates UTF-8 JSON, resolves relative URLs, caches copy, and recovers from corrupt cache',
        () async {
      final store = InMemoryTasteStore();
      await store.saveCachedCatalogJson('<<<corrupt cached json>>>');

      final client = MockClient((req) async {
        if (req.url.toString() ==
            'https://commons.b-cdn.net/catalog/manifest.json') {
          return http.Response.bytes(
            utf8.encode(
              jsonEncode({
                'version': 2,
                'catalog_path': 'catalog/artworks-v2.json',
                'generated_at': '2026-12-05T01:00:00Z',
                'artwork_count': 2,
                'sha256': 'a' * 64,
              }),
            ),
            200,
          );
        }
        if (req.url.toString() ==
            'https://commons.b-cdn.net/catalog/artworks-v2.json') {
          return http.Response.bytes(
            utf8.encode(
              jsonEncode({
                'version': 2,
                'generated_at': '2026-12-05T01:00:00Z',
                'artworks': [
                  _sampleArtworkJson(
                    id: 'cdn-rel',
                    imageUrl: 'art/cdn-rel/display.webp',
                    thumbUrl: '/art/cdn-rel/thumb.webp',
                  ),
                  _sampleArtworkJson(
                    id: 'cdn-abs',
                    imageUrl: 'https://other-host.example.org/full.jpg',
                    thumbUrl: 'https://other-host.example.org/thumb.jpg',
                  ),
                ],
              }),
            ),
            200,
          );
        }
        return http.Response('Not Found', 404);
      });

      final repo = CatalogRepository(
        cdnBaseUrl: 'https://commons.b-cdn.net',
        cacheStore: store,
        httpClient: client,
      );

      // Corrupt cache is ignored cleanly and falls back to bundled starter.
      final initial = await repo.loadInitial();
      expect(initial.source, equals(CatalogSource.bundled));

      // Refresh from CDN downloads, resolves relative URLs, keeps https untouched, and preserves UTF-8.
      final refreshed = await repo.refreshFromCdn();
      expect(refreshed, isNotNull);
      expect(refreshed!.source, equals(CatalogSource.cdn));
      expect(refreshed.version, equals(2));
      expect(refreshed.artworks[0].imageUrl,
          equals('https://commons.b-cdn.net/art/cdn-rel/display.webp'));
      expect(refreshed.artworks[0].thumbUrl,
          equals('https://commons.b-cdn.net/art/cdn-rel/thumb.webp'));
      expect(refreshed.artworks[0].localizedLocation('ko'),
          equals('캘리포니아 요세미티 밸리'));
      expect(refreshed.artworks[1].imageUrl,
          equals('https://other-host.example.org/full.jpg'));
      expect(refreshed.artworks[1].thumbUrl,
          equals('https://other-host.example.org/thumb.jpg'));

      // Next cold start loads cached CDN catalog immediately without network.
      final nextRepo = CatalogRepository(
        cdnBaseUrl: 'https://commons.b-cdn.net',
        cacheStore: store,
        httpClient: MockClient((_) async => http.Response('offline', 503)),
      );
      final fromCache = await nextRepo.loadInitial();
      expect(fromCache.source, equals(CatalogSource.cache));
      expect(fromCache.version, equals(2));
      expect(fromCache.artworks.length, equals(2));
      expect(fromCache.artworks[0].imageUrl,
          equals('https://commons.b-cdn.net/art/cdn-rel/display.webp'));

      nextRepo.dispose();
    });

    test(
        'refreshFromCdn skips download on empty cdnBaseUrl or matching manifest sha256 and rejects non-CC0 items',
        () async {
      final emptyCdnRepo = CatalogRepository(
        cdnBaseUrl: '   ',
        cacheStore: InMemoryTasteStore(),
        httpClient:
            MockClient((_) => Future.error(Exception('Should not fetch'))),
      );
      expect(await emptyCdnRepo.refreshFromCdn(), isNull);

      final store = InMemoryTasteStore();
      var catalogRequests = 0;
      final client = MockClient((req) async {
        if (req.url.path.endsWith('manifest.json')) {
          return http.Response(
            jsonEncode({
              'version': 2,
              'catalog_url':
                  'https://commons.b-cdn.net/catalog/artworks-v2.json',
              'generated_at': '2026-12-05T02:00:00Z',
              'artwork_count': 1,
              'sha256': 'b' * 64,
            }),
            200,
          );
        }
        catalogRequests++;
        return http.Response.bytes(
          utf8.encode(
            jsonEncode({
              'version': 2,
              'generated_at': '2026-12-05T02:00:00Z',
              'artworks': [
                _sampleArtworkJson(
                  id: 'cdn-1',
                  imageUrl: 'art/cdn-1/display.webp',
                  thumbUrl: 'art/cdn-1/thumb.webp',
                ),
              ],
            }),
          ),
          200,
        );
      });

      final repo = CatalogRepository(
        cdnBaseUrl: 'https://commons.b-cdn.net',
        cacheStore: store,
        httpClient: client,
      );
      expect(await repo.refreshFromCdn(), isNotNull);
      expect(catalogRequests, equals(1));

      // Second refresh with matching sha256 skips re-downloading catalog JSON.
      expect(await repo.refreshFromCdn(), isNull);
      expect(catalogRequests, equals(1));

      // Non-CC0 / non-PD license artwork is rejected cleanly without throwing.
      final invalidLicenseRepo = CatalogRepository(
        cdnBaseUrl: 'https://commons.b-cdn.net',
        cacheStore: InMemoryTasteStore(),
        httpClient: MockClient((req) async {
          if (req.url.path.endsWith('manifest.json')) {
            return http.Response(
              jsonEncode({
                'version': 3,
                'catalog_url':
                    'https://commons.b-cdn.net/catalog/artworks-v3.json',
                'generated_at': '2026-12-05T03:00:00Z',
                'artwork_count': 1,
              }),
              200,
            );
          }
          final badArt = _sampleArtworkJson(
            id: 'bad-lic',
            imageUrl: 'https://example.org/a.webp',
            thumbUrl: 'https://example.org/b.webp',
          )..['license'] = 'All Rights Reserved';
          return http.Response(
            jsonEncode({
              'version': 3,
              'artworks': [badArt]
            }),
            200,
          );
        }),
      );
      expect(await invalidLicenseRepo.refreshFromCdn(), isNull);
    });
  });
}
