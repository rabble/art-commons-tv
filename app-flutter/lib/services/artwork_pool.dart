import 'dart:async';
import 'dart:math';

import 'package:commons_frame/models/artwork.dart';
import 'package:commons_frame/models/frame_settings.dart';
import 'package:commons_frame/services/feed_api_client.dart';
import 'package:commons_frame/services/taste_engine.dart';

/// Soft cap on the in-memory rolling artwork pool.
const int maxPoolSize = 300;

/// Top up when fewer eligible unseen works than this remain for the feed.
const int lowWaterMark = 20;

/// Most-recent favorites kept in the local favorites snapshot.
const int favoritesSnapshotCap = 500;

/// Minimum wait before retrying `/api/feed` after a failed request.
const Duration feedRetryBackoff = Duration(seconds: 60);

/// Ceiling for the doubling failure backoff (matches the Classic client), so a
/// fleet of TVs never hammers an unavailable API.
const Duration feedMaxRetryBackoff = Duration(minutes: 15);

/// Whether [art] belongs to [feedId] (`for_you`, `favorites`, `new_to_you`,
/// `cat:`, `cats:`, `inst:`). Hidden filtering is the caller's job.
bool artworkMatchesFeed(
  Artwork art,
  String feedId, {
  required bool Function(String id) isFavorite,
  required bool Function(String id) hasSeen,
}) {
  if (feedId == 'for_you') return true;
  if (feedId == 'favorites') return isFavorite(art.id);
  if (feedId == 'new_to_you') return !hasSeen(art.id);
  if (feedId.startsWith('cat:') || feedId.startsWith('cats:')) {
    final selected = parseSelectedCategories(feedId);
    return selected.isNotEmpty && art.categories.any(selected.contains);
  }
  if (feedId.startsWith('inst:')) {
    return art.institutionSlug == feedId.substring(5);
  }
  return false;
}

/// Appends [incoming] to [pool] (deduped by id, hidden works dropped) and, when
/// the result exceeds [maxSize], evicts from the front (oldest first):
/// seen or hidden unprotected works first, then unseen unprotected works.
///
/// Protected works and works added by this call are never evicted, so the
/// pool may exceed [maxSize] when they alone exceed it.
List<Artwork> mergeIntoPool(
  List<Artwork> pool,
  List<Artwork> incoming, {
  required bool Function(String id) isProtected,
  required bool Function(String id) isHidden,
  required bool Function(String id) hasSeen,
  int maxSize = maxPoolSize,
}) {
  final ids = <String>{};
  final merged = <Artwork>[];
  for (final art in pool) {
    if (ids.add(art.id)) merged.add(art);
  }
  final added = <String>{};
  for (final art in incoming) {
    if (isHidden(art.id) || !ids.add(art.id)) continue;
    merged.add(art);
    added.add(art.id);
  }

  var overflow = merged.length - maxSize;
  if (overflow <= 0) return merged;

  bool evictable(Artwork art) =>
      !added.contains(art.id) && !isProtected(art.id);

  final evicted = <String>{};
  void evictWhere(bool Function(Artwork art) predicate) {
    for (final art in merged) {
      if (overflow <= 0) return;
      if (evicted.contains(art.id) || !evictable(art) || !predicate(art)) {
        continue;
      }
      evicted.add(art.id);
      overflow--;
    }
  }

  evictWhere((art) => hasSeen(art.id) || isHidden(art.id));
  evictWhere((_) => true);
  return merged
      .where((art) => !evicted.contains(art.id))
      .toList(growable: true);
}

/// Returns the favorites snapshot restricted to [favoriteIds], with [touched]
/// moved to the end when it is a favorite, capped to the newest [cap] entries.
List<Artwork> reconcileFavoritesSnapshot(
  List<Artwork> snapshot, {
  required Set<String> favoriteIds,
  Artwork? touched,
  int cap = favoritesSnapshotCap,
}) {
  final seen = <String>{};
  final out = <Artwork>[];
  for (final art in snapshot) {
    if (art.id == touched?.id) continue;
    if (!favoriteIds.contains(art.id) || !seen.add(art.id)) continue;
    out.add(art);
  }
  if (touched != null && favoriteIds.contains(touched.id)) {
    out.add(touched);
  }
  if (out.length > cap) {
    out.removeRange(0, out.length - cap);
  }
  return out;
}

/// Keeps the rolling pool topped up from `/api/feed` for the active feed.
///
/// Issues at most one request at a time, backs off [retryBackoff] after a
/// failure, resets the cursor when the feed id changes, and never touches the
/// pool on failure (so playback continues offline). A page that adds no new
/// works pauses top-ups for that feed for [retryBackoff].
///
/// Each failure arms a single retry timer (never more than one pending) that
/// ends the backoff and tops up whichever feed is active when it fires, so an
/// empty screen with no display events still recovers once the network is
/// back. Success and [dispose] cancel it.
class FeedController {
  FeedController({
    required FeedApiClient client,
    required TasteEngine engine,
    required String Function() getFeedId,
    AspectFilter Function()? getAspectFilter,
    MediaFilter Function()? getMediaFilter,
    required List<Artwork> Function() getPool,
    required void Function(List<Artwork> pool) setPool,
    required bool Function(String id) isProtected,
    DateTime Function()? now,
    Timer Function(Duration duration, void Function() callback)? createTimer,
    Random? random,
    this.pageSize = feedPageSize,
    this.maxSize = maxPoolSize,
    this.lowWater = lowWaterMark,
    this.retryBackoff = feedRetryBackoff,
  })  : _client = client,
        _engine = engine,
        _getFeedId = getFeedId,
        _getAspectFilter = getAspectFilter ?? _defaultAspectFilter,
        _getMediaFilter = getMediaFilter ?? _defaultMediaFilter,
        _getPool = getPool,
        _setPool = setPool,
        _isProtected = isProtected,
        _now = now ?? DateTime.now,
        _createTimer = createTimer ?? Timer.new,
        _random = random ?? Random();

  static AspectFilter _defaultAspectFilter() => AspectFilter.all;
  static MediaFilter _defaultMediaFilter() => MediaFilter.all;

  final FeedApiClient _client;
  final TasteEngine _engine;
  final String Function() _getFeedId;
  final AspectFilter Function() _getAspectFilter;
  final MediaFilter Function() _getMediaFilter;
  final List<Artwork> Function() _getPool;
  final void Function(List<Artwork> pool) _setPool;
  final bool Function(String id) _isProtected;
  final DateTime Function() _now;
  final Timer Function(Duration duration, void Function() callback)
      _createTimer;
  final Random _random;

  final int pageSize;
  final int maxSize;
  final int lowWater;
  final Duration retryBackoff;

  bool _inFlight = false;
  bool _disposed = false;
  bool _paused = false;
  DateTime? _retryAfter;
  Timer? _retryTimer;
  int _consecutiveFailures = 0;

  /// 60 s, doubling per consecutive failure, capped at [feedMaxRetryBackoff].
  Duration get _currentBackoff {
    final doublings = _consecutiveFailures <= 1 ? 0 : _consecutiveFailures - 1;
    final scaled = retryBackoff * (1 << (doublings > 8 ? 8 : doublings));
    return scaled > feedMaxRetryBackoff ? feedMaxRetryBackoff : scaled;
  }
  String? _idleFeedId;
  DateTime? _idleUntil;
  String? _cursorFeedId;
  int? _cursor;
  FeedManifest? _manifest;

  bool get isFetching => _inFlight;

  /// Whether a post-failure retry timer is pending.
  bool get hasPendingRetry => _retryTimer?.isActive ?? false;
  FeedManifest? get manifest => _manifest;

  /// Fetches `/api/manifest` and keeps it in memory; failures are ignored.
  Future<FeedManifest?> loadManifest() async {
    final manifest = await _client.fetchManifest();
    if (!_disposed && manifest != null) {
      _manifest = manifest;
    }
    return manifest;
  }

  /// Eligible unseen, unhidden works in the pool for the active feed.
  int countEligible() {
    final feedId = _getFeedId();
    final widescreenOnly = _getAspectFilter() == AspectFilter.widescreen;
    final mediaFilter = _getMediaFilter();
    var count = 0;
    for (final art in _getPool()) {
      if (_engine.isHidden(art.id) || _engine.hasSeen(art.id)) continue;
      if (widescreenOnly && !art.canFillScreen) continue;
      if (mediaFilter == MediaFilter.photo && !art.isPhotograph) continue;
      if (mediaFilter == MediaFilter.painting && art.isPhotograph) continue;
      if (artworkMatchesFeed(
        art,
        feedId,
        isFavorite: _engine.isFavorite,
        hasSeen: _engine.hasSeen,
      )) {
        count++;
      }
    }
    return count;
  }

  /// Pauses or resumes background top-ups and retry timers when the TV hides
  /// or restores the app.
  void setPaused(bool paused) {
    _paused = paused;
  }

  /// Fetches the next page when eligible works drop below [lowWater].
  Future<bool> maybeTopUp() {
    if (_disposed || _paused || _inFlight) return Future<bool>.value(false);
    if (countEligible() >= lowWater) return Future<bool>.value(false);
    return fetchNextPage();
  }

  /// Fetches and merges the next page for the active feed. Returns `true` when
  /// a page was merged into the pool.
  Future<bool> fetchNextPage() async {
    if (_disposed || _paused || _inFlight || !_client.isEnabled) return false;
    final feedId = _getFeedId();
    final aspectFilter = _getAspectFilter();
    final mediaFilter = _getMediaFilter();
    final aspectParam =
        aspectFilter == AspectFilter.widescreen ? 'widescreen' : null;
    final mediaParam = switch (mediaFilter) {
      MediaFilter.painting => 'painting',
      MediaFilter.photo => 'photo',
      MediaFilter.all => null,
    };
    final param = apiFeedParam(feedId);
    if (param == null) return false;
    final feedKey = [
      feedId,
      if (aspectParam != null) aspectParam,
      if (mediaParam != null) mediaParam,
    ].join('|');
    final retryAfter = _retryAfter;
    if (retryAfter != null && _now().isBefore(retryAfter)) return false;
    final idleUntil = _idleUntil;
    if (_idleFeedId == feedKey &&
        idleUntil != null &&
        _now().isBefore(idleUntil)) {
      return false;
    }

    if (_cursorFeedId != feedKey) {
      _cursorFeedId = feedKey;
      _cursor = null;
    }

    _inFlight = true;
    FeedPage? page;
    try {
      final seed = _cursor == null ? pickBucketedSeed(_random) : null;
      page = await _client.fetchFeedPage(
        param,
        limit: pageSize,
        aspect: aspectParam,
        media: mediaParam,
        cursor: _cursor,
        seed: seed,
      );
    } catch (_) {
      page = null;
    } finally {
      _inFlight = false;
    }
    if (_disposed) return false;

    if (page == null) {
      _consecutiveFailures += 1;
      _retryAfter = _now().add(_currentBackoff);
      _armRetryTimer();
      return false;
    }
    _consecutiveFailures = 0;
    _retryAfter = null;
    _cancelRetryTimer();

    if (_getFeedId() != feedId ||
        _getAspectFilter() != aspectFilter ||
        _getMediaFilter() != mediaFilter) {
      // The user switched feeds, aspect, or media filter mid-flight: drop the
      // stale page and fetch for the new selection instead.
      unawaited(maybeTopUp());
      return false;
    }

    _cursor = page.nextCursor;
    final pool = _getPool();
    final known = {for (final art in pool) art.id};
    final hasNew = page.artworks
        .any((art) => !known.contains(art.id) && !_engine.isHidden(art.id));
    if (!hasNew) {
      // Small or exhausted feed (ring wrapped onto works we already hold):
      // pause this feed so consumption does not turn into a request loop.
      _idleFeedId = feedKey;
      _idleUntil = _now().add(retryBackoff);
    }
    _setPool(mergeIntoPool(
      pool,
      page.artworks,
      isProtected: _isProtected,
      isHidden: _engine.isHidden,
      hasSeen: _engine.hasSeen,
      maxSize: maxSize,
    ));
    return true;
  }

  void _armRetryTimer() {
    if (_disposed || hasPendingRetry) return;
    _retryTimer = _createTimer(_currentBackoff, _onRetryTimer);
  }

  void _cancelRetryTimer() {
    _retryTimer?.cancel();
    _retryTimer = null;
  }

  void _onRetryTimer() {
    _retryTimer = null;
    if (_disposed) return;
    // The backoff has elapsed by definition; clearing it here keeps the retry
    // independent of wall-clock drift (and of fake time in tests).
    _retryAfter = null;
    unawaited(maybeTopUp());
  }

  /// Stops applying results and cancels any pending retry; in-flight
  /// requests are ignored on completion.
  void dispose() {
    _disposed = true;
    _cancelRetryTimer();
  }
}
