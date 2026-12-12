import 'dart:async';

import 'package:commons_frame/l10n/generated/app_localizations.dart';
import 'package:commons_frame/models/artwork.dart';
import 'package:commons_frame/models/catalog.dart';
import 'package:commons_frame/models/frame_settings.dart';
import 'package:commons_frame/services/artwork_pool.dart';
import 'package:commons_frame/services/catalog_repository.dart';
import 'package:commons_frame/services/taste_engine.dart';
import 'package:commons_frame/services/webos_platform.dart';
import 'package:commons_frame/ui/artwork_frame.dart';
import 'package:commons_frame/ui/bottom_shelf.dart';
import 'package:commons_frame/ui/exit_dialog.dart';
import 'package:commons_frame/ui/landscape_location_pill.dart';
import 'package:commons_frame/ui/museum_placard.dart';
import 'package:commons_frame/ui/theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter/scheduler.dart';
import 'package:flutter/services.dart';

/// Main 10-foot TV gallery canvas launching straight into full-screen art with
/// OLED-safe rotation, timing-based taste signals, remote D-pad navigation,
/// Magic Remote hover controls, placard, bottom shelf, and exit dialog.
class GalleryScreen extends StatefulWidget {
  const GalleryScreen({
    super.key,
    required this.catalogRepository,
    required this.tasteEngine,
    required this.webOSPlatform,
    required this.settings,
    required this.onUpdateSettings,
    required this.imageProviderBuilder,
  });

  final CatalogRepository catalogRepository;
  final TasteEngine tasteEngine;
  final WebOSPlatform webOSPlatform;
  final FrameSettings settings;
  final ValueChanged<FrameSettings> onUpdateSettings;
  final ImageProviderBuilder imageProviderBuilder;

  @override
  State<GalleryScreen> createState() => _GalleryScreenState();
}

class _GalleryScreenState extends State<GalleryScreen>
    with WidgetsBindingObserver {
  static const int _maxHistoryLength = 50;
  static const int _lookaheadQueueLength = 2;
  static const Duration _fastSkipThreshold = Duration(seconds: 12);
  static const Duration _hoverHideDuration = Duration(seconds: 4);
  static const Duration _pointerThrottle = Duration(milliseconds: 250);

  final FocusNode _rootFocusNode = FocusNode(debugLabel: 'gallery_root');
  final FocusScopeNode _emptyFocusScopeNode =
      FocusScopeNode(debugLabel: 'empty_feed');
  final ValueNotifier<bool> _hoverControlsVisible = ValueNotifier<bool>(false);
  final ValueNotifier<({String message, IconData? icon})?> _toastNotifier =
      ValueNotifier<({String message, IconData? icon})?>(null);
  final List<Artwork> _history = <Artwork>[];
  final List<Artwork> _upcomingQueue = <Artwork>[];
  final Set<String> _precachedIds = <String>{};
  final Set<String> _failedArtworkIdsInStreak = <String>{};
  final Set<VoidCallback> _deferredImageCleanups = <VoidCallback>{};

  /// Rolling pool: `_catalog.artworks` holds the starter catalog, favorites
  /// snapshot, and `/api/feed` pages, bounded by [FeedController].
  Catalog? _catalog;
  FeedController? _feedController;
  List<Artwork> _favoritesSnapshot = const <Artwork>[];

  /// Bundled starter works: the offline fallback re-added to the pool when
  /// the active feed has nothing eligible (they may have been evicted).
  List<Artwork> _starterArtworks = const <Artwork>[];
  Artwork? _currentArtwork;
  Artwork? _pendingArtwork;
  int _transitionIndex = -1;
  int _pendingLoadToken = 0;
  ImageStream? _pendingImageStream;
  ImageStreamListener? _pendingImageListener;
  ImageConfiguration _imageConfiguration = ImageConfiguration.empty;
  bool _didChangeDepsCalled = false;
  int _consecutiveImageErrors = 0;
  bool _allImagesFailed = false;

  bool _showPlacard = false;
  bool _showBottomShelf = false;
  bool _showExitDialog = false;
  bool _isAppBackgrounded = false;
  DateTime? _lastPointerActivityAt;

  Timer? _rotationTimer;
  Timer? _dwellTimer;
  Timer? _skipWindowTimer;
  Timer? _hoverHideTimer;
  Timer? _toastTimer;

  bool _withinFastSkipWindow = false;
  bool _dwellRecordedForCurrent = false;
  bool _shownRecordedForCurrent = false;

  bool get _hasOpenOverlay =>
      _showPlacard || _showBottomShelf || _showExitDialog;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _bootGallery();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    final backgrounded = state != AppLifecycleState.resumed;
    if (backgrounded == _isAppBackgrounded) return;
    _isAppBackgrounded = backgrounded;
    if (backgrounded) {
      _cancelGalleryTimers();
      _hoverHideTimer?.cancel();
      _hoverHideTimer = null;
      _feedController?.setPaused(true);
      unawaited(widget.tasteEngine.flush());
    } else {
      _feedController?.setPaused(false);
      _armTimersForCurrent();
      _maybeTopUp();
    }
  }

  @override
  void didHaveMemoryPressure() {
    PaintingBinding.instance.imageCache.clear();
    _precachedIds.clear();
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _imageConfiguration = createLocalImageConfiguration(context);
    _didChangeDepsCalled = true;
  }

  @override
  void didUpdateWidget(covariant GalleryScreen oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.settings.rotationSeconds != widget.settings.rotationSeconds) {
      _rearmTimersForCurrent();
    }
    if ((oldWidget.settings.activeFeedId != widget.settings.activeFeedId ||
            oldWidget.settings.aspectFilter != widget.settings.aspectFilter ||
            oldWidget.settings.mediaFilter != widget.settings.mediaFilter) &&
        _catalog != null) {
      final filterChangedOnly =
          oldWidget.settings.activeFeedId == widget.settings.activeFeedId;
      _cancelPendingImageLoad();
      _clearUpcomingQueue();
      _failedArtworkIdsInStreak.clear();
      _consecutiveImageErrors = 0;
      _allImagesFailed = false;
      final currentStillMatches = _currentArtwork != null &&
          _matchesActiveFilters(_currentArtwork!);
      if (filterChangedOnly && currentStillMatches) {
        _fillUpcomingQueue();
        final ctrl = _feedController;
        if (ctrl != null) {
          unawaited(ctrl.fetchNextPage());
        } else {
          _maybeTopUp();
        }
      } else {
        _selectInitialForActiveFeed();
        if (filterChangedOnly) {
          final ctrl = _feedController;
          if (ctrl != null) {
            unawaited(ctrl.fetchNextPage());
          }
        }
      }
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _feedController?.dispose();
    _feedController = null;
    _cancelPendingImageLoad();
    for (final cleanup in List<VoidCallback>.of(_deferredImageCleanups)) {
      cleanup();
    }
    _deferredImageCleanups.clear();
    _cancelGalleryTimers();
    _hoverHideTimer?.cancel();
    _toastTimer?.cancel();
    _hoverControlsVisible.dispose();
    _toastNotifier.dispose();
    _emptyFocusScopeNode.dispose();
    _rootFocusNode.dispose();
    super.dispose();
  }

  Future<void> _bootGallery() async {
    final repo = widget.catalogRepository;
    final initial =
        await repo.loadInitial(favoriteIds: widget.tasteEngine.favoriteIds);
    final snapshot = await repo.loadFavoritesSnapshot();
    if (!mounted) return;

    final engine = widget.tasteEngine;
    _favoritesSnapshot = reconcileFavoritesSnapshot(
      snapshot,
      favoriteIds: engine.favoriteIds,
    );
    // Boot pool = starter catalog + favorites snapshot; nothing is evicted
    // at boot so every favorite stays playable offline.
    final pool = mergeIntoPool(
      initial.artworks,
      _favoritesSnapshot,
      isProtected: (_) => true,
      isHidden: engine.isHidden,
      hasSeen: engine.hasSeen,
    );

    _starterArtworks = initial.artworks;
    setState(() {
      _catalog = Catalog(
        version: initial.version,
        generatedAt: initial.generatedAt,
        artworks: List<Artwork>.unmodifiable(pool),
        source: initial.source,
      );
    });
    _selectInitialForActiveFeed();
    _startFeedTopUps();
  }

  /// Starts background `/api/manifest` + first `/api/feed` page; later pages
  /// are pulled by [_maybeTopUp] as the active feed is consumed.
  void _startFeedTopUps() {
    final api = widget.catalogRepository.feedApi;
    if (!api.isEnabled) return;
    final controller = FeedController(
      client: api,
      engine: widget.tasteEngine,
      getFeedId: () => widget.settings.activeFeedId,
      getAspectFilter: () => widget.settings.aspectFilter,
      getMediaFilter: () => widget.settings.mediaFilter,
      getPool: () => _catalog?.artworks ?? const <Artwork>[],
      setPool: _applyPool,
      isProtected: _isPoolProtected,
    );
    _feedController = controller;
    unawaited(controller.loadManifest());
    unawaited(controller.fetchNextPage());
  }

  void _maybeTopUp() {
    final controller = _feedController;
    if (controller == null || !mounted) return;
    unawaited(controller.maybeTopUp());
  }

  /// Current, pending, history, lookahead, and favorited works are never
  /// evicted from the rolling pool.
  bool _isPoolProtected(String id) {
    return id == _currentArtwork?.id ||
        id == _pendingArtwork?.id ||
        widget.tasteEngine.isFavorite(id) ||
        _upcomingQueue.any((art) => art.id == id) ||
        _history.any((art) => art.id == id);
  }

  void _applyPool(List<Artwork> pool) {
    final catalog = _catalog;
    if (!mounted || catalog == null) return;
    setState(() {
      _catalog = Catalog(
        version: catalog.version,
        generatedAt: catalog.generatedAt,
        artworks: List<Artwork>.unmodifiable(pool),
        source: CatalogSource.cdn,
      );
    });
    if (_currentArtwork == null &&
        _pendingArtwork == null &&
        !_allImagesFailed) {
      // e.g. a category with no starter works: show the first fetched work.
      // No top-up here, so an empty feed cannot become a request loop.
      _selectInitialForActiveFeed(topUp: false);
    } else {
      _fillUpcomingQueue();
    }
  }

  void _updateFavoritesSnapshot({Artwork? touched}) {
    final next = reconcileFavoritesSnapshot(
      _favoritesSnapshot,
      favoriteIds: widget.tasteEngine.favoriteIds,
      touched: touched,
    );
    final changed = touched != null ||
        next.length != _favoritesSnapshot.length;
    _favoritesSnapshot = next;
    if (changed) {
      unawaited(widget.catalogRepository.saveFavoritesSnapshot(next));
    }
  }

  /// Re-adds non-hidden starter works matching the active feed that are no
  /// longer in the pool (evicted, or dropped while hidden). Returns `true`
  /// when the pool changed. Mirrors Classic `restoreStarterForActiveFeed`.
  bool _restoreStarterForActiveFeed() {
    final catalog = _catalog;
    if (catalog == null || _starterArtworks.isEmpty) return false;
    final engine = widget.tasteEngine;
    final feedId = widget.settings.activeFeedId;
    final inPool = {for (final art in catalog.artworks) art.id};
    final matching = _starterArtworks
        .where(
          (art) =>
              !inPool.contains(art.id) &&
              !engine.isHidden(art.id) &&
              _matchesFeed(art, feedId),
        )
        .toList(growable: false);
    if (matching.isEmpty) return false;
    final pool = mergeIntoPool(
      catalog.artworks,
      matching,
      isProtected: _isPoolProtected,
      isHidden: engine.isHidden,
      hasSeen: engine.hasSeen,
    );
    // Callers immediately select/display, which rebuilds.
    _catalog = Catalog(
      version: catalog.version,
      generatedAt: catalog.generatedAt,
      artworks: List<Artwork>.unmodifiable(pool),
      source: catalog.source,
    );
    return true;
  }

  bool _matchesActiveFilters(Artwork art) {
    if (widget.settings.aspectFilter == AspectFilter.widescreen &&
        !art.canFillScreen) {
      return false;
    }
    if (widget.settings.mediaFilter == MediaFilter.photo && !art.isPhotograph) {
      return false;
    }
    if (widget.settings.mediaFilter == MediaFilter.painting &&
        art.isPhotograph) {
      return false;
    }
    return true;
  }

  List<Artwork> _filteredPool(List<Artwork> source) {
    if (widget.settings.aspectFilter != AspectFilter.widescreen &&
        widget.settings.mediaFilter == MediaFilter.all) {
      return source;
    }
    return source.where(_matchesActiveFilters).toList(growable: false);
  }

  /// Picks the next work for the active feed from the pool, falling back to
  /// restored starter works so the screen never blanks while offline.
  Artwork? _nextFromPool({Artwork? current}) {
    final catalog = _catalog;
    if (catalog == null) return null;
    final feedId = widget.settings.activeFeedId;
    final engine = widget.tasteEngine;
    var next = engine.nextArtwork(
      _filteredPool(catalog.artworks),
      feedId: feedId,
      current: current,
    );
    if (next == null && _restoreStarterForActiveFeed()) {
      next = engine.nextArtwork(
        _filteredPool(_catalog!.artworks),
        feedId: feedId,
        current: current,
      );
    }
    return next;
  }

  void _selectInitialForActiveFeed({bool topUp = true}) {
    if (_catalog == null) return;

    final next = _nextFromPool();
    _applySelectedArtwork(next, pushCurrentToHistory: false);
    if (topUp) _maybeTopUp();
  }

  void _cancelPendingImageLoad() {
    _pendingLoadToken++;
    _pendingArtwork = null;
    final stream = _pendingImageStream;
    final listener = _pendingImageListener;
    _pendingImageStream = null;
    _pendingImageListener = null;
    if (stream != null && listener != null) {
      stream.removeListener(listener);
    }
  }

  void _clearUpcomingQueue() {
    _upcomingQueue.clear();
    _precachedIds.clear();
  }

  void _applySelectedArtwork(
    Artwork? next, {
    required bool pushCurrentToHistory,
  }) {
    if (next == null) {
      _cancelPendingImageLoad();
      _clearUpcomingQueue();
      _cancelGalleryTimers();
      setState(() {
        _currentArtwork = null;
      });
      _restoreCanvasFocus();
      return;
    }
    _displayArtwork(next, pushCurrentToHistory: pushCurrentToHistory);
  }

  void _commitArtwork(
    Artwork next, {
    required bool pushCurrentToHistory,
  }) {
    if (!mounted) return;
    final previous = _currentArtwork;
    if (pushCurrentToHistory &&
        previous != null &&
        previous.id != next.id &&
        !widget.tasteEngine.isHidden(previous.id)) {
      _history.add(previous);
      if (_history.length > _maxHistoryLength) {
        _history.removeAt(0);
      }
    }

    _upcomingQueue.removeWhere((art) => art.id == next.id);
    _cancelGalleryTimers();
    _withinFastSkipWindow = true;
    _dwellRecordedForCurrent = false;
    _shownRecordedForCurrent = false;
    _allImagesFailed = false;
    _pendingArtwork = null;

    setState(() {
      _currentArtwork = next;
      _transitionIndex++;
    });

    if (previous == null) {
      _restoreCanvasFocus();
    }

    _armTimersForCurrent();
    if (previous != null) {
      // Subsequent artworks were already pre-decoded before commit, so lookahead
      // can refill immediately; on cold boot (previous == null) wait until the
      // hero image renders so speculative preloads never contend with it.
      _fillUpcomingQueue();
      _maybeTopUp();
    }
  }

  void _displayArtwork(
    Artwork next, {
    bool pushCurrentToHistory = true,
  }) {
    _cancelPendingImageLoad();
    _upcomingQueue.removeWhere((art) => art.id == next.id);

    if (_currentArtwork == null) {
      _commitArtwork(next, pushCurrentToHistory: pushCurrentToHistory);
      return;
    }

    final token = _pendingLoadToken;
    _pendingArtwork = next;
    final stream =
        widget.imageProviderBuilder(next).resolve(_imageConfiguration);

    late final ImageStreamListener listener;
    listener = ImageStreamListener(
      (ImageInfo imageInfo, bool synchronousCall) {
        if (!mounted || token != _pendingLoadToken) {
          imageInfo.dispose();
          stream.removeListener(listener);
          return;
        }

        if (identical(_pendingImageStream, stream) &&
            identical(_pendingImageListener, listener)) {
          _pendingImageStream = null;
          _pendingImageListener = null;
        }

        var cleanedUp = false;
        void cleanup() {
          if (cleanedUp) return;
          cleanedUp = true;
          imageInfo.dispose();
          stream.removeListener(listener);
        }

        _deferredImageCleanups.add(cleanup);
        WidgetsBinding.instance.addPostFrameCallback((_) {
          _deferredImageCleanups.remove(cleanup);
          cleanup();
        });

        _commitArtwork(next, pushCurrentToHistory: pushCurrentToHistory);
      },
      onError: (Object error, StackTrace? stackTrace) {
        stream.removeListener(listener);
        if (!mounted || token != _pendingLoadToken) {
          return;
        }
        if (identical(_pendingImageStream, stream) &&
            identical(_pendingImageListener, listener)) {
          _pendingImageStream = null;
          _pendingImageListener = null;
        }
        _pendingArtwork = null;
        _advanceAfterImageError(
          next,
          pushCurrentToHistory: pushCurrentToHistory,
        );
      },
    );

    _pendingImageStream = stream;
    _pendingImageListener = listener;
    stream.addListener(listener);

    if (mounted && token == _pendingLoadToken && _pendingArtwork != null) {
      _fillUpcomingQueue();
    }
  }

  void _cancelGalleryTimers() {
    _rotationTimer?.cancel();
    _rotationTimer = null;
    _dwellTimer?.cancel();
    _dwellTimer = null;
    _skipWindowTimer?.cancel();
    _skipWindowTimer = null;
  }

  void _armTimersForCurrent() {
    _rotationTimer?.cancel();
    _rotationTimer = null;
    _dwellTimer?.cancel();
    _dwellTimer = null;
    _skipWindowTimer?.cancel();
    _skipWindowTimer = null;

    if (_currentArtwork == null || _isAppBackgrounded) return;

    if (_withinFastSkipWindow) {
      _skipWindowTimer = Timer(_fastSkipThreshold, () {
        _withinFastSkipWindow = false;
      });
    }

    final intervalSeconds = widget.settings.rotationSeconds;
    if (!_dwellRecordedForCurrent) {
      final dwellSeconds =
          intervalSeconds > 0 ? (intervalSeconds * 0.75).round() : 60;
      _dwellTimer = Timer(Duration(seconds: dwellSeconds), _onDwellReached);
    }

    if (intervalSeconds > 0 && !_hasOpenOverlay) {
      _rotationTimer = Timer(
        Duration(seconds: intervalSeconds),
        _onAutoRotateTick,
      );
    }
  }

  void _rearmTimersForCurrent() {
    if (_currentArtwork == null || _isAppBackgrounded) return;
    _armTimersForCurrent();
  }

  void _onDwellReached() {
    final current = _currentArtwork;
    if (!mounted || current == null || _dwellRecordedForCurrent) return;
    _dwellRecordedForCurrent = true;
    widget.tasteEngine.recordDwell(current);
  }

  void _onAutoRotateTick() {
    if (!mounted || _hasOpenOverlay) return;
    _goNext(manual: false);
  }

  bool _isEligibleForQueue(Artwork art) {
    return !widget.tasteEngine.isHidden(art.id) &&
        !_failedArtworkIdsInStreak.contains(art.id) &&
        _matchesFeed(art, widget.settings.activeFeedId) &&
        art.id != _currentArtwork?.id &&
        art.id != _pendingArtwork?.id;
  }

  void _fillUpcomingQueue() {
    final catalog = _catalog;
    if (!mounted || catalog == null) return;

    final seenQueued = <String>{};
    _upcomingQueue.removeWhere((art) {
      if (!seenQueued.add(art.id)) return true;
      return !_isEligibleForQueue(art);
    });

    final excludedIds = <String>{
      if (_currentArtwork != null) _currentArtwork!.id,
      if (_pendingArtwork != null) _pendingArtwork!.id,
      ..._failedArtworkIdsInStreak,
      ..._upcomingQueue.map((art) => art.id),
    };

    var lastRef = _upcomingQueue.isNotEmpty
        ? _upcomingQueue.last
        : (_pendingArtwork ?? _currentArtwork);

    if (_upcomingQueue.length < _lookaheadQueueLength) {
      final feedId = widget.settings.activeFeedId;
      final basePool = catalog.artworks
          .where(
            (art) =>
                !excludedIds.contains(art.id) &&
                !widget.tasteEngine.isHidden(art.id) &&
                _matchesFeed(art, feedId),
          )
          .toList(growable: false);

      while (_upcomingQueue.length < _lookaheadQueueLength &&
          basePool.isNotEmpty) {
        final pool = basePool
            .where((art) => !excludedIds.contains(art.id))
            .toList(growable: false);
        if (pool.isEmpty) break;

        final next = widget.tasteEngine.nextArtwork(
          pool,
          feedId: feedId,
          current: lastRef,
        );
        if (next == null || excludedIds.contains(next.id)) break;

        _upcomingQueue.add(next);
        excludedIds.add(next.id);
        lastRef = next;
      }
    }

    final activeIds = <String>{
      if (_currentArtwork != null) _currentArtwork!.id,
      if (_pendingArtwork != null) _pendingArtwork!.id,
      ..._upcomingQueue.map((art) => art.id),
    };
    _precachedIds.removeWhere((id) => !activeIds.contains(id));

    for (final art in _upcomingQueue) {
      if (!_precachedIds.contains(art.id)) {
        _schedulePrecacheArtwork(art);
      }
    }
  }

  void _schedulePrecacheArtwork(Artwork art) {
    if (_precachedIds.contains(art.id)) return;
    _precachedIds.add(art.id);

    void runPrecache() {
      if (!mounted || !_precachedIds.contains(art.id)) return;
      precacheImage(
        widget.imageProviderBuilder(art),
        context,
        onError: (_, __) {},
      );
    }

    if (_didChangeDepsCalled &&
        SchedulerBinding.instance.schedulerPhase == SchedulerPhase.idle) {
      runPrecache();
    } else {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        runPrecache();
      });
    }
  }

  bool _matchesFeed(Artwork art, String feedId) {
    if (!_matchesActiveFilters(art)) {
      return false;
    }
    return artworkMatchesFeed(
      art,
      feedId,
      isFavorite: widget.tasteEngine.isFavorite,
      hasSeen: widget.tasteEngine.hasSeen,
    );
  }

  void _goNext({required bool manual}) {
    if (_catalog == null) return;
    final current = _currentArtwork;

    if (manual) {
      _failedArtworkIdsInStreak.clear();
      _consecutiveImageErrors = 0;
      _allImagesFailed = false;
    }

    Artwork? next;
    while (_upcomingQueue.isNotEmpty) {
      final candidate = _upcomingQueue.removeAt(0);
      if (_isEligibleForQueue(candidate)) {
        next = candidate;
        break;
      }
    }

    next ??= _nextFromPool(current: current);

    if (manual &&
        current != null &&
        next != null &&
        next.id != current.id &&
        _withinFastSkipWindow &&
        !_dwellRecordedForCurrent) {
      widget.tasteEngine.recordSkip(current);
    }

    if (current != null && next != null && next.id == current.id) {
      _armTimersForCurrent();
      _fillUpcomingQueue();
      return;
    }

    _applySelectedArtwork(next, pushCurrentToHistory: true);
  }

  void _goPrevious() {
    _failedArtworkIdsInStreak.clear();
    _consecutiveImageErrors = 0;
    _allImagesFailed = false;

    while (_history.isNotEmpty) {
      final candidate = _history.removeLast();
      if (!widget.tasteEngine.isHidden(candidate.id) &&
          // The unseen-only rule applies to new picks, not session history.
          (widget.settings.activeFeedId == 'new_to_you' ||
              _matchesFeed(candidate, widget.settings.activeFeedId))) {
        _displayArtwork(candidate, pushCurrentToHistory: false);
        return;
      }
    }
  }

  void _toggleFavorite() {
    final current = _currentArtwork;
    if (current == null) return;
    final l10n = AppLocalizations.of(context)!;

    widget.tasteEngine.toggleFavorite(current);
    final isNowFavorite = widget.tasteEngine.isFavorite(current.id);
    _updateFavoritesSnapshot(touched: current);
    setState(() {});

    _showToast(
      isNowFavorite ? l10n.toastFavorited : l10n.toastUnfavorited,
      icon: isNowFavorite ? Icons.favorite : Icons.favorite_border,
    );

    if (!isNowFavorite && widget.settings.activeFeedId == 'favorites') {
      _goNext(manual: false);
    } else if (widget.settings.activeFeedId == 'favorites') {
      _fillUpcomingQueue();
    }
  }

  void _hideCurrentArtwork() {
    final current = _currentArtwork;
    if (current == null) return;
    final l10n = AppLocalizations.of(context)!;

    widget.tasteEngine.recordHide(current);
    _updateFavoritesSnapshot();
    _history.removeWhere((item) => item.id == current.id);
    _cancelPendingImageLoad();
    _clearUpcomingQueue();
    _failedArtworkIdsInStreak.clear();
    _consecutiveImageErrors = 0;
    _allImagesFailed = false;

    setState(() {
      _showPlacard = false;
    });
    _restoreCanvasFocus();
    _showToast(l10n.toastHidden, icon: Icons.visibility_off_outlined);

    if (_catalog == null) return;

    final next = _nextFromPool(current: current);
    _applySelectedArtwork(next, pushCurrentToHistory: false);
  }

  void _handleImageLoaded(Artwork artwork) {
    if (!mounted || _currentArtwork?.id != artwork.id) return;
    _failedArtworkIdsInStreak.clear();
    _consecutiveImageErrors = 0;
    _allImagesFailed = false;
    if (!_shownRecordedForCurrent) {
      _shownRecordedForCurrent = true;
      widget.tasteEngine.recordShown(artwork);
      // Kick off lookahead precaching & pool top-up once the hero image is on screen.
      _fillUpcomingQueue();
      _maybeTopUp();
    }
  }

  void _enterAllImagesFailedState() {
    _cancelPendingImageLoad();
    _clearUpcomingQueue();
    _cancelGalleryTimers();
    setState(() {
      _allImagesFailed = true;
      _currentArtwork = null;
    });
    _restoreCanvasFocus();
  }

  void _handleImageError(Artwork failed) {
    if (!mounted || _currentArtwork?.id != failed.id) return;
    _advanceAfterImageError(failed, pushCurrentToHistory: false);
  }

  void _advanceAfterImageError(
    Artwork failed, {
    required bool pushCurrentToHistory,
  }) {
    final catalog = _catalog;
    if (!mounted || catalog == null) return;

    _failedArtworkIdsInStreak.add(failed.id);
    _precachedIds.remove(failed.id);
    _upcomingQueue.removeWhere(
      (art) => art.id == failed.id || _failedArtworkIdsInStreak.contains(art.id),
    );
    _consecutiveImageErrors++;

    // Cap silent advances at catalog length so an offline / all-broken catalog
    // never loops infinitely, and never record a skip penalty for load errors.
    if (_consecutiveImageErrors >= catalog.artworks.length) {
      _enterAllImagesFailedState();
      return;
    }

    Artwork? next;
    while (_upcomingQueue.isNotEmpty) {
      final candidate = _upcomingQueue.removeAt(0);
      if (_isEligibleForQueue(candidate) && candidate.id != failed.id) {
        next = candidate;
        break;
      }
    }

    if (next == null) {
      final remainingPool = _filteredPool(catalog.artworks)
          .where((art) => !_failedArtworkIdsInStreak.contains(art.id))
          .toList(growable: false);
      if (remainingPool.isEmpty) {
        _enterAllImagesFailedState();
        return;
      }

      next = widget.tasteEngine.nextArtwork(
        remainingPool,
        feedId: widget.settings.activeFeedId,
        current: failed,
      );
    }

    if (next == null ||
        next.id == failed.id ||
        _failedArtworkIdsInStreak.contains(next.id)) {
      _enterAllImagesFailedState();
      return;
    }

    _displayArtwork(next, pushCurrentToHistory: pushCurrentToHistory);
  }

  void _handleSelectFeed(String feedId) {
    _cancelPendingImageLoad();
    _clearUpcomingQueue();
    _failedArtworkIdsInStreak.clear();
    _consecutiveImageErrors = 0;
    _allImagesFailed = false;
    _history.clear();
    if (feedId == widget.settings.activeFeedId) {
      _selectInitialForActiveFeed();
      _restoreCanvasFocus();
      return;
    }
    widget.onUpdateSettings(widget.settings.copyWith(activeFeedId: feedId));
    _restoreCanvasFocus();
  }

  void _handleResetTasteProfile() {
    final l10n = AppLocalizations.of(context)!;
    widget.tasteEngine.resetTasteProfile();
    _updateFavoritesSnapshot();
    _history.clear();
    _cancelPendingImageLoad();
    _clearUpcomingQueue();
    _failedArtworkIdsInStreak.clear();
    _consecutiveImageErrors = 0;
    _allImagesFailed = false;
    _showToast(l10n.toastTasteReset, icon: Icons.refresh);
    _selectInitialForActiveFeed();
    _restoreCanvasFocus();
  }

  void _handleRetry() {
    _cancelPendingImageLoad();
    _clearUpcomingQueue();
    _failedArtworkIdsInStreak.clear();
    _consecutiveImageErrors = 0;
    _allImagesFailed = false;
    _selectInitialForActiveFeed();
    _restoreCanvasFocus();
  }

  void _openPlacard() {
    if (_currentArtwork == null || _hasOpenOverlay) return;
    _cancelPendingImageLoad();
    _hoverControlsVisible.value = false;
    setState(() {
      _showPlacard = true;
    });
    _cancelGalleryTimers();
  }

  void _closePlacard() {
    if (!_showPlacard) return;
    setState(() {
      _showPlacard = false;
    });
    _rearmTimersForCurrent();
    _restoreCanvasFocus();
  }

  void _openBottomShelf() {
    if (_showBottomShelf || _showExitDialog) return;
    _hoverControlsVisible.value = false;
    setState(() {
      _showPlacard = false;
      _showBottomShelf = true;
    });
    _cancelGalleryTimers();
  }

  void _closeBottomShelf() {
    if (!_showBottomShelf) return;
    setState(() {
      _showBottomShelf = false;
    });
    _rearmTimersForCurrent();
    _restoreCanvasFocus();
  }

  void _openExitDialog() {
    if (_showExitDialog) return;
    _hoverControlsVisible.value = false;
    setState(() {
      _showExitDialog = true;
    });
    _cancelGalleryTimers();
  }

  void _closeExitDialog() {
    if (!_showExitDialog) return;
    setState(() {
      _showExitDialog = false;
    });
    _rearmTimersForCurrent();
    _restoreCanvasFocus();
  }

  void _handleBackPressed() {
    if (_showExitDialog) {
      _closeExitDialog();
      return;
    }
    if (_showBottomShelf) {
      _closeBottomShelf();
      return;
    }
    if (_showPlacard) {
      _closePlacard();
      return;
    }
    _openExitDialog();
  }

  void _restoreCanvasFocus() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted || _hasOpenOverlay) return;
      if (_currentArtwork != null) {
        _rootFocusNode.requestFocus();
        return;
      }
      final focusedChild = _emptyFocusScopeNode.focusedChild;
      if (focusedChild != null && focusedChild.canRequestFocus) {
        _emptyFocusScopeNode.requestFocus();
        return;
      }
      final descendants =
          _emptyFocusScopeNode.traversalDescendants.toList(growable: false);
      if (descendants.isNotEmpty) {
        descendants.first.requestFocus();
      } else {
        _emptyFocusScopeNode.requestFocus();
      }
    });
  }

  void _onPointerActivity() {
    if (_hasOpenOverlay || _currentArtwork == null) return;
    final now = DateTime.now();
    if (_hoverControlsVisible.value &&
        _lastPointerActivityAt != null &&
        now.difference(_lastPointerActivityAt!) < _pointerThrottle) {
      return;
    }
    _lastPointerActivityAt = now;
    if (!_hoverControlsVisible.value) {
      _hoverControlsVisible.value = true;
    }
    _hoverHideTimer?.cancel();
    _hoverHideTimer = Timer(_hoverHideDuration, () {
      if (mounted && _hoverControlsVisible.value) {
        _hoverControlsVisible.value = false;
      }
    });
  }

  void _showToast(String message, {IconData? icon}) {
    _toastTimer?.cancel();
    _toastNotifier.value = (message: message, icon: icon);
    _toastTimer = Timer(const Duration(seconds: 2), () {
      if (mounted) {
        _toastNotifier.value = null;
      }
    });
  }

  KeyEventResult _handleKeyEvent(FocusNode node, KeyEvent event) {
    if (event is! KeyDownEvent) {
      return KeyEventResult.ignored;
    }
    final key = event.logicalKey;

    if (key == LogicalKeyboardKey.escape ||
        key == LogicalKeyboardKey.goBack ||
        key == LogicalKeyboardKey.browserBack) {
      _handleBackPressed();
      return KeyEventResult.handled;
    }

    if (_hasOpenOverlay) {
      return KeyEventResult.ignored;
    }

    if (_currentArtwork == null) {
      if (key == LogicalKeyboardKey.arrowDown) {
        _openBottomShelf();
        return KeyEventResult.handled;
      }
      return KeyEventResult.ignored;
    }

    if (key == LogicalKeyboardKey.arrowRight) {
      _goNext(manual: true);
      return KeyEventResult.handled;
    }
    if (key == LogicalKeyboardKey.arrowLeft) {
      _goPrevious();
      return KeyEventResult.handled;
    }
    if (key == LogicalKeyboardKey.arrowUp) {
      _toggleFavorite();
      return KeyEventResult.handled;
    }
    if (key == LogicalKeyboardKey.arrowDown) {
      _openBottomShelf();
      return KeyEventResult.handled;
    }
    if (key == LogicalKeyboardKey.enter ||
        key == LogicalKeyboardKey.numpadEnter ||
        key == LogicalKeyboardKey.select ||
        key == LogicalKeyboardKey.gameButtonA ||
        key == LogicalKeyboardKey.info) {
      _openPlacard();
      return KeyEventResult.handled;
    }

    return KeyEventResult.ignored;
  }

  @override
  Widget build(BuildContext context) {
    final langCode = Localizations.localeOf(context).languageCode;
    final artwork = _currentArtwork;
    final showPill = artwork != null &&
        widget.settings.locationPillMode != LocationPillMode.off &&
        artwork.localizedLocation(langCode) != null;

    return Shortcuts(
      shortcuts: const <ShortcutActivator, Intent>{
        SingleActivator(LogicalKeyboardKey.select): ActivateIntent(),
        SingleActivator(LogicalKeyboardKey.gameButtonA): ActivateIntent(),
      },
      child: PopScope(
        canPop: false,
        onPopInvokedWithResult: (didPop, _) {
          if (!didPop) {
            _handleBackPressed();
          }
        },
        child: Focus(
          focusNode: _rootFocusNode,
          autofocus: true,
          onKeyEvent: _handleKeyEvent,
          child: Scaffold(
            backgroundColor: CommonsTheme.canvasBackground,
            body: MouseRegion(
              onHover: (_) => _onPointerActivity(),
              onEnter: (_) => _onPointerActivity(),
              child: Stack(
                fit: StackFit.expand,
                children: <Widget>[
                  if (artwork != null)
                    ArtworkFrame(
                      artwork: artwork,
                      matStyle: widget.settings.matStyle,
                      transitionIndex: _transitionIndex,
                      imageProviderBuilder: widget.imageProviderBuilder,
                      onImageError: _handleImageError,
                      onImageLoaded: _handleImageLoaded,
                    )
                  else if (_catalog != null)
                    _EmptyFeedView(
                      feedId: widget.settings.activeFeedId,
                      allImagesFailed: _allImagesFailed,
                      focusScopeNode: _emptyFocusScopeNode,
                      autofocus: !_hasOpenOverlay,
                      onBackToForYou: () => _handleSelectFeed('for_you'),
                      onResetTaste: _handleResetTasteProfile,
                      onRetry: _handleRetry,
                    )
                  else
                    const ColoredBox(color: CommonsTheme.canvasBackground),
                  if (showPill)
                    LandscapeLocationPill(
                      artwork: artwork,
                      langCode: langCode,
                      mode: widget.settings.locationPillMode,
                      transitionIndex: _transitionIndex,
                    ),
                  if (!_hasOpenOverlay && artwork != null)
                    ValueListenableBuilder<bool>(
                      valueListenable: _hoverControlsVisible,
                      builder: (context, visible, _) {
                        if (!visible) return const SizedBox.shrink();
                        return _HoverControlsBar(
                          isFavorite: widget.tasteEngine.isFavorite(artwork.id),
                          onPrev: _goPrevious,
                          onToggleFavorite: _toggleFavorite,
                          onOpenInfo: _openPlacard,
                          onOpenShelf: _openBottomShelf,
                          onNext: () => _goNext(manual: true),
                        );
                      },
                    ),
                  ValueListenableBuilder<({String message, IconData? icon})?>(
                    valueListenable: _toastNotifier,
                    builder: (context, toast, _) {
                      if (toast == null) return const SizedBox.shrink();
                      return _ToastPill(
                        message: toast.message,
                        icon: toast.icon,
                      );
                    },
                  ),
                  if (_showPlacard && artwork != null)
                    MuseumPlacard(
                      artwork: artwork,
                      langCode: langCode,
                      isFavorite: widget.tasteEngine.isFavorite(artwork.id),
                      onToggleFavorite: _toggleFavorite,
                      onHideArtwork: _hideCurrentArtwork,
                      onClose: _closePlacard,
                    ),
                  if (_showBottomShelf)
                    BottomShelf(
                      settings: widget.settings,
                      onSelectFeed: _handleSelectFeed,
                      onUpdateSettings: widget.onUpdateSettings,
                      onResetTasteProfile: _handleResetTasteProfile,
                      onClose: _closeBottomShelf,
                    ),
                  if (_showExitDialog)
                    ExitDialog(
                      onConfirmExit: () {
                        unawaited(widget.tasteEngine.flush());
                        widget.webOSPlatform.exitApp();
                      },
                      onCancel: _closeExitDialog,
                    ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _HoverControlsBar extends StatelessWidget {
  const _HoverControlsBar({
    required this.isFavorite,
    required this.onPrev,
    required this.onToggleFavorite,
    required this.onOpenInfo,
    required this.onOpenShelf,
    required this.onNext,
  });

  final bool isFavorite;
  final VoidCallback onPrev;
  final VoidCallback onToggleFavorite;
  final VoidCallback onOpenInfo;
  final VoidCallback onOpenShelf;
  final VoidCallback onNext;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;

    return SafeArea(
      child: Align(
        alignment: Alignment.topRight,
        child: Padding(
          padding: const EdgeInsets.only(top: 28, right: 36),
          child: Container(
            key: const Key('hover_controls'),
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
            decoration: BoxDecoration(
              color: CommonsTheme.surfacePill,
              borderRadius: BorderRadius.circular(999),
              border: Border.all(color: CommonsTheme.borderSubtle),
              boxShadow: <BoxShadow>[
                BoxShadow(
                  color: Colors.black.withValues(alpha: 0.42),
                  blurRadius: 18,
                  offset: const Offset(0, 4),
                ),
              ],
            ),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: <Widget>[
                _HoverIconButton(
                  icon: Icons.chevron_left,
                  tooltip: l10n.hintPrev,
                  onTap: onPrev,
                ),
                _HoverIconButton(
                  icon: isFavorite ? Icons.favorite : Icons.favorite_border,
                  color: isFavorite ? CommonsTheme.accentGold : null,
                  tooltip: isFavorite ? l10n.placardLiked : l10n.placardLike,
                  onTap: onToggleFavorite,
                ),
                _HoverIconButton(
                  icon: Icons.info_outline,
                  tooltip: l10n.hintOkInfo,
                  onTap: onOpenInfo,
                ),
                _HoverIconButton(
                  icon: Icons.tune,
                  tooltip: l10n.hintDownMenu,
                  onTap: onOpenShelf,
                ),
                _HoverIconButton(
                  icon: Icons.chevron_right,
                  tooltip: l10n.hintNext,
                  onTap: onNext,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _HoverIconButton extends StatelessWidget {
  const _HoverIconButton({
    required this.icon,
    required this.tooltip,
    required this.onTap,
    this.color,
  });

  final IconData icon;
  final String tooltip;
  final VoidCallback onTap;
  final Color? color;

  @override
  Widget build(BuildContext context) {
    return Tooltip(
      message: tooltip,
      child: Material(
        color: Colors.transparent,
        child: InkWell(
          borderRadius: BorderRadius.circular(999),
          canRequestFocus: false,
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.all(10),
            child: Icon(
              icon,
              size: 22,
              color: color ?? CommonsTheme.textPrimary,
            ),
          ),
        ),
      ),
    );
  }
}

class _ToastPill extends StatelessWidget {
  const _ToastPill({
    required this.message,
    this.icon,
  });

  final String message;
  final IconData? icon;

  @override
  Widget build(BuildContext context) {
    return IgnorePointer(
      child: SafeArea(
        child: Align(
          alignment: Alignment.topCenter,
          child: Padding(
            padding: const EdgeInsets.only(top: 32),
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 10),
              decoration: BoxDecoration(
                color: CommonsTheme.surfaceDark,
                borderRadius: BorderRadius.circular(999),
                border: Border.all(color: CommonsTheme.borderSubtle),
                boxShadow: <BoxShadow>[
                  BoxShadow(
                    color: Colors.black.withValues(alpha: 0.45),
                    blurRadius: 16,
                    offset: const Offset(0, 4),
                  ),
                ],
              ),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: <Widget>[
                  if (icon != null) ...<Widget>[
                    Icon(icon, size: 17, color: CommonsTheme.accentGold),
                    const SizedBox(width: 8),
                  ],
                  Text(
                    message,
                    style: const TextStyle(
                      fontSize: 15,
                      fontWeight: FontWeight.w500,
                      color: CommonsTheme.textPrimary,
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _EmptyFeedView extends StatelessWidget {
  const _EmptyFeedView({
    required this.feedId,
    required this.allImagesFailed,
    required this.focusScopeNode,
    required this.autofocus,
    required this.onBackToForYou,
    required this.onResetTaste,
    required this.onRetry,
  });

  final String feedId;
  final bool allImagesFailed;
  final FocusScopeNode focusScopeNode;
  final bool autofocus;
  final VoidCallback onBackToForYou;
  final VoidCallback onResetTaste;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final isFavorites = feedId == 'favorites';
    final isNewToYou = feedId == 'new_to_you';

    final title = allImagesFailed
        ? l10n.emptyOfflineTitle
        : (isFavorites
            ? l10n.emptyFavoritesTitle
            : (isNewToYou ? l10n.emptyNewToYouTitle : l10n.emptyAllHiddenTitle));
    final body = allImagesFailed
        ? l10n.emptyOfflineBody
        : (isFavorites
            ? l10n.emptyFavoritesBody
            : (isNewToYou ? l10n.emptyNewToYouBody : l10n.emptyAllHiddenBody));
    final iconData = allImagesFailed
        ? Icons.wifi_off_outlined
        : (isFavorites
            ? Icons.favorite_border
            : Icons.photo_library_outlined);

    return FocusScope(
      node: focusScopeNode,
      autofocus: autofocus,
      child: ColoredBox(
        color: CommonsTheme.canvasBackground,
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 560),
            child: Padding(
              padding: const EdgeInsets.all(32),
              child: Container(
                padding: const EdgeInsets.all(34),
                decoration: BoxDecoration(
                  color: CommonsTheme.surfaceDark,
                  borderRadius: BorderRadius.circular(22),
                  border: Border.all(color: CommonsTheme.borderSubtle),
                ),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: <Widget>[
                    Icon(
                      iconData,
                      size: 36,
                      color: CommonsTheme.accentGold,
                    ),
                    const SizedBox(height: 16),
                    Text(
                      title,
                      style: const TextStyle(
                        fontSize: 26,
                        fontWeight: FontWeight.w600,
                        color: CommonsTheme.textPrimary,
                      ),
                    ),
                    const SizedBox(height: 10),
                    Text(
                      body,
                      style: const TextStyle(
                        fontSize: 16,
                        height: 1.45,
                        color: CommonsTheme.textSecondary,
                      ),
                    ),
                    const SizedBox(height: 26),
                    Wrap(
                      spacing: 12,
                      runSpacing: 12,
                      children: <Widget>[
                        if (allImagesFailed) ...<Widget>[
                          CommonsFocusChip(
                            label: l10n.emptyActionRetry,
                            icon: Icons.refresh,
                            selected: true,
                            autofocus: true,
                            onPressed: onRetry,
                          ),
                          if (feedId != 'for_you')
                            CommonsFocusChip(
                              label: l10n.emptyActionForYou,
                              onPressed: onBackToForYou,
                            ),
                        ] else ...<Widget>[
                          if (feedId != 'for_you')
                            CommonsFocusChip(
                              label: l10n.emptyActionForYou,
                              selected: true,
                              autofocus: true,
                              onPressed: onBackToForYou,
                            ),
                          if (!isFavorites && !isNewToYou)
                            CommonsFocusChip(
                              label: l10n.emptyActionResetTaste,
                              destructive: true,
                              autofocus: feedId == 'for_you',
                              onPressed: onResetTaste,
                            ),
                        ],
                      ],
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
