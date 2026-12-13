import 'dart:convert';
import 'dart:io';

import 'package:commons_frame/models/artwork.dart';
import 'package:commons_frame/models/frame_settings.dart';
import 'package:commons_frame/services/feed_api_client.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

const String _base = 'https://api.example.test';

Map<String, dynamic> _artworkJson(String id, {String? imageUrl}) {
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
    'source_url': 'https://www.nga.gov/collection/art-object-page.1.html',
    'categories': ['landscapes'],
    'tags': ['mountains'],
    'aspect_class': 'widescreen',
    'width': 1920,
    'height': 1080,
    'dominant_hex': '#382b1a',
    'mood': 'warm',
    'depicted_location': {
      'en': 'Yosemite Valley, California',
      'ko': '캘리포니아 요세미티 밸리',
    },
    'image_url': imageUrl ?? 'https://cdn.example.test/art/$id/display.webp',
    'thumb_url': 'https://cdn.example.test/art/$id/thumb.webp',
  };
}

http.Response _jsonResponse(Object body, [int status = 200]) {
  return http.Response.bytes(
    utf8.encode(jsonEncode(body)),
    status,
    headers: {'content-type': 'application/json; charset=utf-8'},
  );
}

Map<String, dynamic> _feedBody(
  List<Object?> artworks, {
  int nextCursor = 12345,
  String feed = 'for_you',
}) {
  return {
    'version': 3,
    'total_count': 100000,
    'feed': feed,
    'seed': 42,
    'next_cursor': nextCursor,
    'artworks': artworks,
  };
}

void main() {
  group('apiFeedParam', () {
    test('maps app feed ids to API feed params', () {
      expect(apiFeedParam('for_you'), equals('for_you'));
      expect(apiFeedParam('new_to_you'), equals('new_to_you'));
      expect(apiFeedParam('cat:landscapes'), equals('cat:landscapes'));
      expect(apiFeedParam('inst:nga'), equals('inst:nga'));
      expect(
        apiFeedParam('cats:ukiyo_e,landscapes'),
        equals('cats:landscapes,ukiyo_e'),
      );
      // A single-slug multi-select collapses to the cat: form.
      expect(apiFeedParam('cats:landscapes'), equals('cat:landscapes'));
    });

    test('returns null for favorites and malformed feeds', () {
      expect(apiFeedParam('favorites'), isNull);
      expect(apiFeedParam('cat:'), isNull);
      expect(apiFeedParam('cats:'), isNull);
      expect(apiFeedParam('inst:'), isNull);
      expect(apiFeedParam('bogus'), isNull);
      expect(apiFeedParam(''), isNull);
    });
  });

  group('buildFeedUri', () {
    test('omits cursor on the first page and includes it afterwards', () {
      final first = buildFeedUri(_base, 'cats:landscapes,ukiyo_e', limit: 60);
      expect(first.path, equals('/api/feed'));
      expect(first.queryParameters['feed'], equals('cats:landscapes,ukiyo_e'));
      expect(first.queryParameters['limit'], equals('60'));
      expect(first.queryParameters.containsKey('cursor'), isFalse);

      final next = buildFeedUri('$_base/', 'for_you', limit: 60, cursor: 77);
      expect(next.toString(), startsWith('$_base/api/feed?'));
      expect(next.queryParameters['cursor'], equals('77'));
      expect(next.queryParameters.containsKey('seed'), isFalse);

      final seeded = buildFeedUri(
        _base,
        'for_you',
        limit: 60,
        seed: feedSeedBucketStride * 3,
      );
      expect(seeded.queryParameters['seed'], equals('${feedSeedBucketStride * 3}'));
      expect(seeded.queryParameters.containsKey('cursor'), isFalse);

      final both = buildFeedUri(
        _base,
        'for_you',
        limit: 60,
        cursor: 77,
        seed: feedSeedBucketStride * 3,
      );
      expect(both.queryParameters['cursor'], equals('77'));
      expect(both.queryParameters.containsKey('seed'), isFalse);
    });

    test('clamps limit into 1..120', () {
      expect(
        buildFeedUri(_base, 'for_you', limit: 0).queryParameters['limit'],
        equals('1'),
      );
      expect(
        buildFeedUri(_base, 'for_you', limit: 500).queryParameters['limit'],
        equals('120'),
      );
    });
  });

  group('FeedApiClient.fetchFeedPage', () {
    test('a real /api/feed page from the pipeline + wrangler dev parses intact',
        () async {
      // Captured from `wrangler dev` + local D1 seeded by the bulk pipeline.
      final body = File('../shared/catalog/fixtures/api-feed-page.json')
          .readAsStringSync();
      final fixture = jsonDecode(body) as Map<String, dynamic>;
      final client = FeedApiClient(
        baseUrl: _base,
        offloadLargeJson: true,
        httpClient: MockClient((req) async => http.Response.bytes(
              utf8.encode(body),
              200,
              headers: {'content-type': 'application/json; charset=utf-8'},
            )),
      );

      final page = await client.fetchFeedPage('for_you', limit: 120);
      expect(page, isNotNull);
      expect(page!.artworks.length,
          equals((fixture['artworks'] as List<dynamic>).length));
      expect(page.nextCursor, equals(fixture['next_cursor']));
    });

    test('drops one malformed artwork and keeps the other 59', () async {
      final items = <Object?>[
        for (var i = 0; i < 60; i++) _artworkJson('nga-$i'),
      ];
      items[17] = (_artworkJson('nga-17')..['license'] = 'All Rights Reserved');
      Uri? requested;
      final client = FeedApiClient(
        baseUrl: _base,
        httpClient: MockClient((req) async {
          requested = req.url;
          return _jsonResponse(_feedBody(items, nextCursor: 999));
        }),
      );

      final page = await client.fetchFeedPage('for_you', limit: 60);
      expect(page, isNotNull);
      expect(page!.artworks.length, equals(59));
      expect(page.artworks.any((a) => a.id == 'nga-17'), isFalse);
      expect(page.nextCursor, equals(999));
      expect(page.totalCount, equals(100000));
      expect(requested!.queryParameters.containsKey('cursor'), isFalse);
    });

    test('drops non-object items and resolves relative urls against base',
        () async {
      final client = FeedApiClient(
        baseUrl: _base,
        httpClient: MockClient((req) async => _jsonResponse(_feedBody([
              'not-an-object',
              null,
              _artworkJson('rel', imageUrl: 'art/rel/display.webp'),
            ]))),
      );
      final page = await client.fetchFeedPage('for_you', limit: 60);
      expect(page!.artworks.single.imageUrl,
          equals('$_base/art/rel/display.webp'));
      expect(page.artworks.single.localizedLocation('ko'),
          equals('캘리포니아 요세미티 밸리'));
    });

    test('sends cursor when given', () async {
      Uri? requested;
      final client = FeedApiClient(
        baseUrl: _base,
        httpClient: MockClient((req) async {
          requested = req.url;
          return _jsonResponse(_feedBody(const []));
        }),
      );
      await client.fetchFeedPage('inst:nga', limit: 60, cursor: 31337);
      expect(requested!.queryParameters['cursor'], equals('31337'));
      expect(requested!.queryParameters['feed'], equals('inst:nga'));
    });

    test('returns null on 5xx, 400, HTML, bad shape, errors, and timeouts',
        () async {
      Future<FeedPage?> fetchWith(
        Future<http.Response> Function(http.Request) handler, {
        Duration timeout = const Duration(seconds: 5),
      }) {
        return FeedApiClient(
          baseUrl: _base,
          httpClient: MockClient(handler),
          feedTimeout: timeout,
        ).fetchFeedPage('for_you', limit: 60);
      }

      expect(await fetchWith((_) async => http.Response('oops', 503)), isNull);
      expect(
        await fetchWith((_) async => _jsonResponse({'error': 'bad'}, 400)),
        isNull,
      );
      expect(
        await fetchWith(
          (_) async => http.Response('<html><body>Gateway</body></html>', 200),
        ),
        isNull,
      );
      expect(
        await fetchWith((_) async => _jsonResponse(['not', 'a', 'map'])),
        isNull,
      );
      expect(
        await fetchWith(
          (_) async => _jsonResponse({'artworks': [], 'total_count': 0}),
        ),
        isNull,
        reason: 'missing next_cursor',
      );
      expect(
        await fetchWith(
          (_) async => _jsonResponse({'next_cursor': 1, 'artworks': 'nope'}),
        ),
        isNull,
      );
      expect(
        await fetchWith((_) => Future.error(Exception('DNS failed'))),
        isNull,
      );
      expect(
        await fetchWith(
          (_) async {
            await Future<void>.delayed(const Duration(milliseconds: 200));
            return _jsonResponse(_feedBody(const []));
          },
          timeout: const Duration(milliseconds: 20),
        ),
        isNull,
      );
    });

    test('never requests when base url is empty', () async {
      final client = FeedApiClient(
        baseUrl: '  ',
        httpClient: MockClient((_) => Future.error(Exception('no fetch'))),
      );
      expect(client.isEnabled, isFalse);
      expect(await client.fetchFeedPage('for_you', limit: 60), isNull);
      expect(await client.fetchManifest(), isNull);
    });

    test('uses 3 s manifest and 5 s feed timeouts by default', () {
      final client = FeedApiClient(
        baseUrl: _base,
        httpClient: MockClient((_) async => http.Response('', 500)),
      );
      expect(client.manifestTimeout, equals(const Duration(seconds: 3)));
      expect(client.feedTimeout, equals(const Duration(seconds: 5)));
      expect(feedPageSize, equals(60));
    });
  });

  group('FeedApiClient.fetchManifest', () {
    test('parses manifest counts', () async {
      Uri? requested;
      final client = FeedApiClient(
        baseUrl: _base,
        httpClient: MockClient((req) async {
          requested = req.url;
          return _jsonResponse({
            'api_version': 2,
            'version': 7,
            'generated_at': '2026-12-07T00:00:00Z',
            'total_count': 51234,
            'counts_by_category': {'landscapes': 9000, 'ukiyo_e': 1200},
            'counts_by_institution': {'nga': 20000},
          });
        }),
      );
      final manifest = await client.fetchManifest();
      expect(requested.toString(), equals('$_base/api/manifest'));
      expect(manifest, isNotNull);
      expect(manifest!.apiVersion, equals(2));
      expect(manifest.version, equals(7));
      expect(manifest.totalCount, equals(51234));
      expect(manifest.countsByCategory['ukiyo_e'], equals(1200));
      expect(manifest.countsByInstitution['nga'], equals(20000));
    });

    test('returns null on failure', () async {
      final bad = FeedApiClient(
        baseUrl: _base,
        httpClient: MockClient((_) async => http.Response('nope', 500)),
      );
      expect(await bad.fetchManifest(), isNull);

      final slow = FeedApiClient(
        baseUrl: _base,
        manifestTimeout: const Duration(milliseconds: 20),
        httpClient: MockClient((_) async {
          await Future<void>.delayed(const Duration(milliseconds: 200));
          return _jsonResponse({'total_count': 1});
        }),
      );
      expect(await slow.fetchManifest(), isNull);

      final garbage = FeedApiClient(
        baseUrl: _base,
        httpClient: MockClient((_) async => http.Response('{not json', 200)),
      );
      expect(await garbage.fetchManifest(), isNull);
    });
  });

  group('MediaFilter (painting vs photo)', () {
    test('buildFeedUri includes media=painting and media=photo', () {
      final paint = buildFeedUri(_base, 'for_you', media: 'painting', cursor: 0);
      final photo = buildFeedUri(_base, 'for_you', media: 'photo', cursor: 0);
      final all = buildFeedUri(_base, 'for_you', media: 'all', cursor: 0);
      expect(paint.queryParameters['media'], equals('painting'));
      expect(photo.queryParameters['media'], equals('photo'));
      expect(all.queryParameters.containsKey('media'), isFalse);
    });

    test('Artwork.isPhotograph distinguishes fine art paintings from photographs', () {
      final painting = Artwork.fromJson(_artworkJson('nga-1'));
      final photo = Artwork.fromJson(<String, dynamic>{
        ..._artworkJson('wp-1'),
        'institution_slug': 'wp_photos',
        'medium': 'Digital Photography',
        'categories': <String>['photography', 'landscapes'],
      });
      final nasa = Artwork.fromJson(<String, dynamic>{
        ..._artworkJson('nasa-1'),
        'institution_slug': 'nasa_images',
        'medium': 'Astronomical Space Imaging',
        'categories': <String>['space_cosmos'],
      });
      expect(painting.isPhotograph, isFalse);
      expect(photo.isPhotograph, isTrue);
      expect(nasa.isPhotograph, isTrue);
    });

    test('FrameSettings serializes and restores mediaFilter', () {
      const settings = FrameSettings(mediaFilter: MediaFilter.photo);
      final restored = FrameSettings.fromJson(settings.toJson());
      expect(restored.mediaFilter, equals(MediaFilter.photo));
      expect(
        FrameSettings.fromJson(const {'media_filter': 'unknown'}).mediaFilter,
        equals(MediaFilter.all),
      );
    });
  });
}
