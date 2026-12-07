import 'dart:async';
import 'dart:convert';

import 'package:commons_frame/models/artwork.dart';
import 'package:commons_frame/services/artwork_pool.dart';
import 'package:commons_frame/services/feed_api_client.dart';
import 'package:commons_frame/services/taste_engine.dart';
import 'package:commons_frame/services/taste_store.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

const String _base = 'https://api.example.test';

Map<String, dynamic> _json(
  String id, {
  List<String> categories = const ['landscapes'],
  String institutionSlug = 'nga',
}) {
  return {
    'id': id,
    'title': 'Artwork $id',
    'artist': 'Artist $id',
    'year': '1875',
    'medium': 'Oil on canvas',
    'source_institution': 'Institution',
    'institution_slug': institutionSlug,
    'license': 'CC0 1.0',
    'attribution_text': 'Artwork $id, CC0.',
    'source_url': 'https://example.test/works/$id',
    'categories': categories,
    'tags': ['tag'],
    'aspect_class': 'widescreen',
    'width': 1920,
    'height': 1080,
    'dominant_hex': '#382b1a',
    'mood': 'warm',
    'depicted_location': null,
    'image_url': 'https://cdn.example.test/art/$id/display.webp',
    'thumb_url': 'https://cdn.example.test/art/$id/thumb.webp',
  };
}

Artwork _art(
  String id, {
  List<String> categories = const ['landscapes'],
  String institutionSlug = 'nga',
}) =>
    Artwork.fromJson(
      _json(id, categories: categories, institutionSlug: institutionSlug),
    );

List<Artwork> _arts(String prefix, int count) =>
    [for (var i = 0; i < count; i++) _art('$prefix-$i')];

http.Response _page(List<String> ids, {int nextCursor = 100}) {
  return http.Response.bytes(
    utf8.encode(jsonEncode({
      'version': 1,
      'total_count': 100000,
      'feed': 'for_you',
      'seed': 1,
      'next_cursor': nextCursor,
      'artworks': [for (final id in ids) _json(id)],
    })),
    200,
  );
}

class _FakeTimer implements Timer {
  _FakeTimer(this.duration, this._callback);

  final Duration duration;
  final void Function() _callback;
  bool _active = true;

  void fire() {
    if (!_active) return;
    _active = false;
    _callback();
  }

  @override
  bool get isActive => _active;

  @override
  int get tick => 0;

  @override
  void cancel() => _active = false;
}

class _Clock {
  DateTime value = DateTime.utc(2026, 12, 7, 12);
  DateTime call() => value;
  void advance(Duration d) => value = value.add(d);
}

void main() {
  group('mergeIntoPool', () {
    bool never(String _) => false;

    test('dedupes and drops hidden incoming works', () {
      final pool = _arts('a', 3);
      final merged = mergeIntoPool(
        pool,
        [_art('a-1'), _art('b-1'), _art('b-1'), _art('hidden-1')],
        isProtected: never,
        isHidden: (id) => id == 'hidden-1',
        hasSeen: never,
        maxSize: 300,
      );
      expect(
        merged.map((a) => a.id),
        equals(['a-0', 'a-1', 'a-2', 'b-1']),
      );
    });

    test('evicts seen unprotected works first, oldest first', () {
      final pool = _arts('old', 10);
      final seen = {'old-2', 'old-5', 'old-7'};
      final merged = mergeIntoPool(
        pool,
        _arts('new', 2),
        isProtected: never,
        isHidden: never,
        hasSeen: seen.contains,
        maxSize: 10,
      );
      expect(merged.length, equals(10));
      expect(merged.any((a) => a.id == 'old-2'), isFalse);
      expect(merged.any((a) => a.id == 'old-5'), isFalse);
      expect(merged.any((a) => a.id == 'old-7'), isTrue);
      expect(merged.last.id, equals('new-1'));
    });

    test('then evicts unseen unprotected works, oldest first', () {
      final merged = mergeIntoPool(
        _arts('old', 5),
        _arts('new', 3),
        isProtected: never,
        isHidden: never,
        hasSeen: never,
        maxSize: 5,
      );
      expect(
        merged.map((a) => a.id),
        equals(['old-3', 'old-4', 'new-0', 'new-1', 'new-2']),
      );
    });

    test('never evicts protected works when the pool exceeds 300', () {
      final pool = _arts('p', 300);
      final protectedIds = {'p-0', 'p-1', 'p-150', 'p-299'};
      final merged = mergeIntoPool(
        pool,
        _arts('n', 60),
        isProtected: protectedIds.contains,
        isHidden: never,
        // Everything already in the pool has been seen.
        hasSeen: (id) => id.startsWith('p-'),
        maxSize: maxPoolSize,
      );
      expect(merged.length, equals(300));
      final ids = merged.map((a) => a.id).toSet();
      expect(ids.containsAll(protectedIds), isTrue);
      expect(ids.containsAll([for (var i = 0; i < 60; i++) 'n-$i']), isTrue);
    });

    test('may exceed maxSize rather than evict protected or incoming works',
        () {
      final merged = mergeIntoPool(
        _arts('fav', 5),
        _arts('n', 3),
        isProtected: (id) => id.startsWith('fav-'),
        isHidden: never,
        hasSeen: never,
        maxSize: 4,
      );
      expect(merged.length, equals(8));
    });
  });

  group('favorites snapshot', () {
    test('reconcile keeps only favorites, moves touched to end, caps at 500',
        () {
      final snapshot = _arts('f', 3);
      final updated = reconcileFavoritesSnapshot(
        snapshot,
        favoriteIds: {'f-0', 'f-2', 'x'},
        touched: _art('x'),
      );
      expect(updated.map((a) => a.id), equals(['f-0', 'f-2', 'x']));

      final retouched = reconcileFavoritesSnapshot(
        updated,
        favoriteIds: {'f-0', 'f-2', 'x'},
        touched: _art('f-0'),
      );
      expect(retouched.map((a) => a.id), equals(['f-2', 'x', 'f-0']));

      final big = _arts('b', 520);
      final capped = reconcileFavoritesSnapshot(
        big,
        favoriteIds: big.map((a) => a.id).toSet(),
      );
      expect(favoritesSnapshotCap, equals(500));
      expect(capped.length, equals(500));
      expect(capped.first.id, equals('b-20'));
      expect(capped.last.id, equals('b-519'));
    });

    test('SharedPreferences store persists under v1 key with 500 cap',
        () async {
      SharedPreferences.setMockInitialValues({});
      final prefs = await SharedPreferences.getInstance();
      final store = SharedPreferencesTasteStore(prefs);
      expect(await store.loadFavoritesSnapshot(), isEmpty);

      await store.saveFavoritesSnapshot(_arts('s', 510));
      final raw = prefs.getString('commons_frame.favorites_snapshot.v1');
      expect(raw, isNotNull);
      final loaded = await store.loadFavoritesSnapshot();
      expect(loaded.length, equals(500));
      expect(loaded.first.id, equals('s-10'));
      expect(loaded.last.id, equals('s-509'));
    });

    test('SharedPreferences store drops invalid snapshot entries', () async {
      SharedPreferences.setMockInitialValues({
        'commons_frame.favorites_snapshot.v1': jsonEncode([
          _json('ok-1'),
          {'id': 'broken'},
          42,
          _json('ok-2'),
        ]),
      });
      final store =
          SharedPreferencesTasteStore(await SharedPreferences.getInstance());
      final loaded = await store.loadFavoritesSnapshot();
      expect(loaded.map((a) => a.id), equals(['ok-1', 'ok-2']));

      SharedPreferences.setMockInitialValues({
        'commons_frame.favorites_snapshot.v1': '{corrupt',
      });
      final corrupt =
          SharedPreferencesTasteStore(await SharedPreferences.getInstance());
      expect(await corrupt.loadFavoritesSnapshot(), isEmpty);
    });

    test('SharedPreferences store clears the legacy cached catalog keys',
        () async {
      SharedPreferences.setMockInitialValues({
        'commons_frame.cached_catalog.v1': '{"version":1}',
        'commons_frame.cached_catalog_sha.v1': 'abc',
      });
      final prefs = await SharedPreferences.getInstance();
      final store = SharedPreferencesTasteStore(prefs);
      await store.clearCachedCatalog();
      expect(prefs.containsKey('commons_frame.cached_catalog.v1'), isFalse);
      expect(prefs.containsKey('commons_frame.cached_catalog_sha.v1'), isFalse);
    });
  });

  group('FeedController', () {
    late TasteEngine engine;
    late List<Artwork> pool;
    late String feedId;
    late _Clock clock;
    late List<Uri> requests;
    late int poolChanges;
    late List<_FakeTimer> timers;

    setUp(() {
      timers = <_FakeTimer>[];
      engine = TasteEngine(store: InMemoryTasteStore());
      pool = _arts('start', 5);
      feedId = 'for_you';
      clock = _Clock();
      requests = <Uri>[];
      poolChanges = 0;
    });

    FeedController buildController(
      Future<http.Response> Function(http.Request req) handler, {
      bool Function(String id)? isProtected,
    }) {
      final controller = FeedController(
        client: FeedApiClient(
          baseUrl: _base,
          httpClient: MockClient((req) {
            requests.add(req.url);
            return handler(req);
          }),
        ),
        engine: engine,
        getFeedId: () => feedId,
        getPool: () => pool,
        setPool: (next) {
          pool = next;
          poolChanges++;
        },
        isProtected: isProtected ?? (_) => false,
        now: clock.call,
        createTimer: (duration, callback) {
          final timer = _FakeTimer(duration, callback);
          timers.add(timer);
          return timer;
        },
      );
      addTearDown(controller.dispose);
      return controller;
    }

    test('constants match the shared contract', () {
      expect(maxPoolSize, equals(300));
      expect(lowWaterMark, equals(20));
      expect(feedRetryBackoff, equals(const Duration(seconds: 60)));
    });

    test('countEligible counts unseen, unhidden works matching the feed', () {
      pool = [
        _art('l-1'),
        _art('l-2'),
        _art('u-1', categories: const ['ukiyo_e']),
        _art('m-1', institutionSlug: 'met'),
      ];
      engine.recordShown(pool[1]);
      engine.recordHide(pool[0]);
      final controller = buildController((_) async => _page(const []));

      feedId = 'for_you';
      expect(controller.countEligible(), equals(2));
      feedId = 'cat:ukiyo_e';
      expect(controller.countEligible(), equals(1));
      feedId = 'cats:landscapes,ukiyo_e';
      expect(controller.countEligible(), equals(2));
      feedId = 'inst:met';
      expect(controller.countEligible(), equals(1));
    });

    test('tops up below the low-water mark and appends merged works',
        () async {
      final controller = buildController(
        (_) async => _page(const ['n-1', 'n-2'], nextCursor: 555),
      );
      expect(await controller.maybeTopUp(), isTrue);
      expect(requests.single.queryParameters['feed'], equals('for_you'));
      expect(requests.single.queryParameters['limit'], equals('60'));
      expect(requests.single.queryParameters.containsKey('cursor'), isFalse);
      final firstSeed = int.tryParse(requests.single.queryParameters['seed'] ?? '');
      expect(firstSeed, isNotNull);
      expect(firstSeed! % feedSeedBucketStride, equals(0));
      expect(firstSeed, inInclusiveRange(0, feedRingSize - 1));
      expect(pool.map((a) => a.id), containsAll(['n-1', 'n-2']));
      expect(poolChanges, equals(1));

      await controller.maybeTopUp();
      expect(requests.last.queryParameters['cursor'], equals('555'));
      expect(requests.last.queryParameters.containsKey('seed'), isFalse);
    });

    test('does not fetch when enough eligible works remain', () async {
      pool = _arts('plenty', 25);
      final controller = buildController((_) async => _page(const ['x']));
      expect(await controller.maybeTopUp(), isFalse);
      expect(requests, isEmpty);
    });

    test('never requests the favorites feed', () async {
      feedId = 'favorites';
      final controller = buildController((_) async => _page(const ['x']));
      expect(await controller.maybeTopUp(), isFalse);
      expect(await controller.fetchNextPage(), isFalse);
      expect(requests, isEmpty);
    });

    test('never issues two concurrent fetches', () async {
      final gate = Completer<http.Response>();
      final controller = buildController((_) => gate.future);

      final first = controller.maybeTopUp();
      final second = controller.maybeTopUp();
      final third = controller.fetchNextPage();
      await Future<void>.delayed(Duration.zero);
      expect(requests.length, equals(1));
      expect(controller.isFetching, isTrue);
      expect(await second, isFalse);
      expect(await third, isFalse);

      gate.complete(_page(const ['late-1']));
      expect(await first, isTrue);
      expect(controller.isFetching, isFalse);
    });

    test('backs off 60 s after a failure, keeping the pool intact', () async {
      var fail = true;
      final controller = buildController((_) async {
        if (fail) return http.Response('<html>502</html>', 502);
        return _page(const ['recovered']);
      });
      final before = List<Artwork>.of(pool);

      expect(await controller.maybeTopUp(), isFalse);
      expect(requests.length, equals(1));
      expect(pool, equals(before));

      fail = false;
      clock.advance(const Duration(seconds: 30));
      expect(await controller.maybeTopUp(), isFalse);
      expect(requests.length, equals(1));

      clock.advance(const Duration(seconds: 31));
      expect(await controller.maybeTopUp(), isTrue);
      expect(requests.length, equals(2));
      expect(pool.any((a) => a.id == 'recovered'), isTrue);
    });

    test('a failure arms exactly one retry timer that tops up when it fires',
        () async {
      var fail = true;
      final controller = buildController((_) async {
        if (fail) return http.Response('offline', 503);
        return _page(const ['recovered']);
      });

      expect(await controller.maybeTopUp(), isFalse);
      expect(timers.length, equals(1));
      expect(timers.single.duration, equals(feedRetryBackoff));

      // Attempts skipped during the backoff never stack more timers.
      expect(await controller.maybeTopUp(), isFalse);
      expect(await controller.fetchNextPage(), isFalse);
      expect(requests.length, equals(1));
      expect(timers.length, equals(1));

      // Firing ends the backoff even if the injected clock did not move
      // (widget tests advance fake timers, not wall-clock time).
      fail = false;
      timers.single.fire();
      await pumpEventQueue();
      expect(requests.length, equals(2));
      expect(pool.any((a) => a.id == 'recovered'), isTrue);
      expect(timers.length, equals(1), reason: 'success arms no new timer');
    });

    test('a repeat failure from the retry re-arms a single timer', () async {
      final controller =
          buildController((_) async => http.Response('offline', 503));
      await controller.maybeTopUp();
      timers.single.fire();
      await pumpEventQueue();
      expect(requests.length, equals(2));
      expect(timers.length, equals(2));
      expect(timers.where((t) => t.isActive).length, equals(1));
      expect(controller.hasPendingRetry, isTrue);
    });

    test('consecutive failures double the backoff up to 15 minutes, success resets',
        () async {
      var fail = true;
      final controller = buildController((_) async {
        if (fail) return http.Response('offline', 503);
        return _page(const ['back-1']);
      });
      await controller.maybeTopUp();
      for (var i = 0; i < 6; i++) {
        timers.last.fire();
        await pumpEventQueue();
      }
      expect(
        timers.map((t) => t.duration.inSeconds).toList(),
        equals([60, 120, 240, 480, 900, 900, 900]),
      );

      fail = false;
      timers.last.fire();
      await pumpEventQueue();
      fail = true;
      clock.advance(const Duration(minutes: 20));
      await controller.fetchNextPage();
      expect(timers.last.duration, equals(feedRetryBackoff));
    });

    test('success and dispose cancel the pending retry timer', () async {
      var fail = true;
      final controller = buildController((_) async {
        if (fail) return http.Response('offline', 503);
        return _page(const ['ok-1']);
      });
      await controller.maybeTopUp();
      expect(timers.single.isActive, isTrue);

      fail = false;
      clock.advance(const Duration(seconds: 61));
      expect(await controller.maybeTopUp(), isTrue);
      expect(timers.single.isActive, isFalse);
      expect(controller.hasPendingRetry, isFalse);

      final other =
          buildController((_) async => http.Response('offline', 503));
      await other.maybeTopUp();
      expect(timers.last.isActive, isTrue);
      other.dispose();
      expect(timers.last.isActive, isFalse);
    });

    test('the retry fetches for the feed that is active when it fires',
        () async {
      var fail = true;
      final controller = buildController((_) async {
        if (fail) return http.Response('offline', 503);
        return _page(const ['ukiyo-1']);
      });
      await controller.maybeTopUp();
      feedId = 'cat:ukiyo_e';
      // A switch during the backoff cannot fetch yet, nor stack a timer.
      expect(await controller.maybeTopUp(), isFalse);
      expect(timers.length, equals(1));

      fail = false;
      timers.single.fire();
      await pumpEventQueue();
      expect(requests.last.queryParameters['feed'], equals('cat:ukiyo_e'));
    });

    test('a network exception also backs off without throwing', () async {
      final controller =
          buildController((_) => Future.error(Exception('offline')));
      expect(await controller.maybeTopUp(), isFalse);
      expect(await controller.maybeTopUp(), isFalse);
      expect(requests.length, equals(1));
    });

    test('resets the cursor when the feed id changes', () async {
      final controller = buildController(
        (req) async => _page(['c-${requests.length}'], nextCursor: 4242),
      );
      await controller.fetchNextPage();
      await controller.fetchNextPage();
      expect(requests[1].queryParameters['cursor'], equals('4242'));

      feedId = 'cat:ukiyo_e';
      await controller.fetchNextPage();
      expect(requests[2].queryParameters['feed'], equals('cat:ukiyo_e'));
      expect(requests[2].queryParameters.containsKey('cursor'), isFalse);
    });

    test('discards a page that arrives after the feed changed', () async {
      final gate = Completer<http.Response>();
      var calls = 0;
      final controller = buildController((_) {
        calls++;
        if (calls == 1) return gate.future;
        return Future.value(_page(const ['for-new-feed']));
      });
      final pending = controller.fetchNextPage();
      await Future<void>.delayed(Duration.zero);
      feedId = 'cat:ukiyo_e';
      gate.complete(_page(const ['stale']));
      expect(await pending, isFalse);
      await Future<void>.delayed(Duration.zero);
      await Future<void>.delayed(Duration.zero);
      expect(pool.any((a) => a.id == 'stale'), isFalse);
      // The controller retries immediately for the new feed.
      expect(requests.length, equals(2));
      expect(requests[1].queryParameters['feed'], equals('cat:ukiyo_e'));
    });

    test('a page that adds nothing new pauses that feed for 60 s only',
        () async {
      pool = [_art('dup-1')];
      final controller = buildController(
        (_) async => _page(const ['dup-1'], nextCursor: 9),
      );
      expect(await controller.maybeTopUp(), isTrue);
      expect(await controller.maybeTopUp(), isFalse);
      expect(requests.length, equals(1));

      feedId = 'cat:landscapes';
      await controller.maybeTopUp();
      expect(requests.length, equals(2), reason: 'other feeds unaffected');

      feedId = 'for_you';
      clock.advance(const Duration(seconds: 61));
      await controller.maybeTopUp();
      expect(requests.length, equals(3));
    });

    test('drops hidden incoming works and protects queued ones', () async {
      engine.recordHide(_art('hid'));
      pool = _arts('seen', 300);
      for (final art in pool) {
        engine.recordShown(art);
      }
      final controller = buildController(
        (_) async => _page(const ['hid', 'fresh-1']),
        isProtected: (id) => id == 'seen-0',
      );
      expect(await controller.maybeTopUp(), isTrue);
      final ids = pool.map((a) => a.id).toSet();
      expect(ids.contains('hid'), isFalse);
      expect(ids.contains('fresh-1'), isTrue);
      expect(ids.contains('seen-0'), isTrue);
      expect(pool.length, equals(300));
    });

    test('loadManifest keeps manifest in memory and tolerates failure',
        () async {
      final ok = buildController((req) async {
        return http.Response(
          jsonEncode({
            'api_version': 2,
            'version': 1,
            'generated_at': 'x',
            'total_count': 9,
            'counts_by_category': {'landscapes': 9},
            'counts_by_institution': {'nga': 9},
          }),
          200,
        );
      });
      await ok.loadManifest();
      expect(ok.manifest?.totalCount, equals(9));

      final bad = buildController((_) async => http.Response('x', 500));
      await bad.loadManifest();
      expect(bad.manifest, isNull);
    });

    test('setPaused suppresses background top-ups until resumed', () async {
      final controller = buildController(
        (_) async => _page(const ['resumed-1']),
      );
      controller.setPaused(true);
      expect(await controller.maybeTopUp(), isFalse);
      expect(await controller.fetchNextPage(), isFalse);
      expect(requests, isEmpty);

      controller.setPaused(false);
      expect(await controller.maybeTopUp(), isTrue);
      expect(requests.length, equals(1));
    });
  });
}
