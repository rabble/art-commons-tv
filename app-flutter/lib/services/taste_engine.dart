import 'dart:async';
import 'dart:math';

import 'package:commons_frame/models/artwork.dart';
import 'package:commons_frame/models/frame_settings.dart';
import 'package:commons_frame/services/taste_store.dart';

/// Deterministic on-device taste scoring and feed selection engine.
///
/// Zero network calls, zero PII: tracks favorites, permanent hides, rolling
/// recency cooldown (`40%`), clamped per-tag affinity weights `[-3.0, +5.0]`,
/// artist diversity bonus, and `20%` exploration serendipity.
class TasteEngine {
  TasteEngine({
    TasteStore? store,
    Random? random,
    Duration persistDebounce = Duration.zero,
  })  : _store = store ?? InMemoryTasteStore(),
        _random = random ?? Random(),
        _persistDebounce = persistDebounce {
    _hydrateFromProfile(_store.readProfileSync());
  }

  static const double likeDelta = 1.5;
  static const double dwellDelta = 0.25;
  static const double skipDelta = -0.4;
  static const double hideDelta = -1.2;
  static const double minTagScore = -3.0;
  static const double maxTagScore = 5.0;
  static const double recencyWindowRatio = 0.40;
  static const double explorationRate = 0.20;
  static const double sameArtistPenalty = -0.75;
  static const double differentArtistBonus = 0.25;

  /// Newest `recent_seen_micros` entries kept in memory and on disk so the
  /// persisted profile stays bounded while cycling a 100k catalog for months.
  static const int maxRecentSeen = 2000;

  /// Most-recently-touched `tag_scores` entries kept so free-form tag and
  /// artist keys cannot grow the persisted profile without bound. The map's
  /// insertion order is its recency order (every write re-inserts the key),
  /// and that order survives jsonEncode/jsonDecode. Mirrors Classic.
  static const int maxTagScores = 600;

  final TasteStore _store;
  final Random _random;
  final Duration _persistDebounce;

  final Set<String> _favoriteIds = <String>{};
  final Set<String> _hiddenIds = <String>{};
  final Map<String, int> _recentSeenMicros = <String, int>{};
  final Map<String, int> _seenSeq = <String, int>{};
  final Map<String, double> _tagScores = <String, double>{};
  final Expando<Set<String>> _featureTagCache = Expando<Set<String>>();

  int _seqCounter = 0;
  int _maxSeenMicros = 0;
  bool _recentSeenOrdered = true;
  bool _isSaving = false;
  bool _persistDirty = false;
  Timer? _persistTimer;
  TasteProfile? _queuedSnapshot;
  Future<void> _pendingPersist = Future<void>.value();

  Set<String> get favoriteIds => Set<String>.unmodifiable(_favoriteIds);
  Set<String> get hiddenIds => Set<String>.unmodifiable(_hiddenIds);
  Map<String, double> get tagScores =>
      Map<String, double>.unmodifiable(_tagScores);

  Map<String, DateTime> get recentSeen => Map<String, DateTime>.unmodifiable({
        for (final entry in _recentSeenMicros.entries)
          entry.key:
              DateTime.fromMicrosecondsSinceEpoch(entry.value, isUtc: true),
      });

  bool isFavorite(String artworkId) => _favoriteIds.contains(artworkId);
  bool isHidden(String artworkId) => _hiddenIds.contains(artworkId);
  bool hasSeen(String artworkId) => _recentSeenMicros.containsKey(artworkId);
  double tagScore(String tag) => _tagScores[tag] ?? 0.0;

  /// Reloads taste profile from an asynchronous [TasteStore].
  Future<void> load() async {
    final profile = await _store.loadProfile();
    _hydrateFromProfile(profile);
  }

  /// Waits for any debounced or queued persistence write to finish.
  Future<void> flush() {
    if (_persistDirty || _persistTimer != null) {
      _persistTimer?.cancel();
      _persistTimer = null;
      _persistDirty = false;
      _enqueuePersistNow();
    }
    return _pendingPersist;
  }

  /// Cancels any pending debounce timer without dropping queued in-flight saves.
  void dispose() {
    _persistTimer?.cancel();
    _persistTimer = null;
  }

  /// Extracts all normalized taste feature tags for [art] across subject tags,
  /// categories, institution, mood, and artist (cached per [Artwork] instance).
  Set<String> featureTagsFor(Artwork art) {
    final cached = _featureTagCache[art];
    if (cached != null) return cached;

    final tags = <String>{};
    for (final raw in art.tags) {
      final norm = raw.trim().toLowerCase();
      if (norm.isNotEmpty) {
        tags.add(norm);
      }
    }
    for (final cat in art.categories) {
      final norm = cat.trim().toLowerCase();
      if (norm.isNotEmpty) {
        tags.add('cat:$norm');
      }
    }
    final inst = art.institutionSlug.trim().toLowerCase();
    if (inst.isNotEmpty) {
      tags.add('inst:$inst');
    }
    final mood = art.mood.trim().toLowerCase();
    if (mood.isNotEmpty) {
      tags.add('mood:$mood');
    }
    final artist = art.artist.trim().toLowerCase();
    if (artist.isNotEmpty && artist != 'unknown') {
      tags.add('artist:$artist');
    }
    final unmodifiable = Set<String>.unmodifiable(tags);
    _featureTagCache[art] = unmodifiable;
    return unmodifiable;
  }

  /// Records an explicit Like (`Up` key): `+1.5` tag boost and adds to Favorites.
  void recordLike(Artwork art) {
    _adjustTags(art, likeDelta);
    _hiddenIds.remove(art.id);
    _favoriteIds.add(art.id);
    _schedulePersist(immediate: true);
  }

  /// Toggles favorite membership: likes when absent, unfavorites when present.
  void toggleFavorite(Artwork art) {
    if (_favoriteIds.contains(art.id)) {
      _favoriteIds.remove(art.id);
      _schedulePersist(immediate: true);
      return;
    }
    recordLike(art);
  }

  /// Records a passive Dwell (`>= 75%` interval viewed): `+0.25` tag boost.
  void recordDwell(Artwork art) {
    _adjustTags(art, dwellDelta);
    _schedulePersist();
  }

  /// Records a fast manual Skip (`< 12s`): `-0.4` tag penalty.
  void recordSkip(Artwork art) {
    _adjustTags(art, skipDelta);
    _schedulePersist();
  }

  /// Records "Less like this" (`hide`): `-1.2` tag penalty, permanently hides
  /// [art], and removes it from Favorites.
  void recordHide(Artwork art) {
    _adjustTags(art, hideDelta);
    _hiddenIds.add(art.id);
    _favoriteIds.remove(art.id);
    _schedulePersist(immediate: true);
  }

  /// Marks [art] as shown at [now] (or monotonic current UTC time) for rolling
  /// cooldown recycling and strict `new_to_you` exclusion.
  void recordShown(Artwork art, {DateTime? now}) {
    final micros = now != null
        ? now.toUtc().microsecondsSinceEpoch
        : max(
            DateTime.now().toUtc().microsecondsSinceEpoch, _maxSeenMicros + 1);
    if (micros >= _maxSeenMicros) {
      _maxSeenMicros = micros;
      // Re-inserting keeps LinkedHashMap ordered oldest-to-newest for O(1) eviction.
      _recentSeenMicros.remove(art.id);
      _recentSeenMicros[art.id] = micros;
    } else {
      _recentSeenOrdered = false;
      _recentSeenMicros[art.id] = micros;
    }
    _seenSeq[art.id] = ++_seqCounter;
    _schedulePersist();
  }

  /// Clears all likes, permanent hides, seen history, and learned tag scores.
  void resetTasteProfile() {
    _favoriteIds.clear();
    _hiddenIds.clear();
    _recentSeenMicros.clear();
    _seenSeq.clear();
    _tagScores.clear();
    _seqCounter = 0;
    _maxSeenMicros = 0;
    _recentSeenOrdered = true;
    _schedulePersist(immediate: true);
  }

  double _scoreArtworkWithArtist(Artwork candidate, String curArtist) {
    final tags = featureTagsFor(candidate);
    var avgAffinity = 0.0;
    if (tags.isNotEmpty) {
      var sum = 0.0;
      for (final tag in tags) {
        sum += _tagScores[tag] ?? 0.0;
      }
      avgAffinity = sum / tags.length;
    }

    var diversity = 0.0;
    if (curArtist.isNotEmpty && curArtist != 'unknown') {
      final candArtist = candidate.artist.trim().toLowerCase();
      if (candArtist.isNotEmpty && candArtist != 'unknown') {
        diversity =
            candArtist == curArtist ? sameArtistPenalty : differentArtistBonus;
      }
    }

    return avgAffinity + diversity;
  }

  /// Computes deterministic affinity + artist-diversity score for [candidate].
  double scoreArtwork(Artwork candidate, {Artwork? current}) {
    final curArtist = current?.artist.trim().toLowerCase() ?? '';
    return _scoreArtworkWithArtist(candidate, curArtist);
  }

  /// Selects the next artwork from [catalog] for [feedId] (`for_you`,
  /// `favorites`, `new_to_you`, `cat:<slug>`, `cats:<slug1>,<slug2>,...`,
  /// `inst:<slug>`), returning `null` cleanly if no eligible items exist.
  Artwork? nextArtwork(
    List<Artwork> catalog, {
    required String feedId,
    Artwork? current,
  }) {
    final feedPool = _filterPool(catalog, feedId);
    if (feedPool.isEmpty) {
      return null;
    }

    if (feedId == 'new_to_you') {
      final unseenPool = feedPool.length > 1 && current != null
          ? feedPool.where((a) => a.id != current.id).toList(growable: false)
          : feedPool;
      return _selectCandidate(unseenPool, current: current);
    }

    if (feedPool.length == 1) {
      return feedPool.first;
    }

    final cooldownIds = _computeCooldownIds(feedPool);
    var eligible = feedPool
        .where((a) => !cooldownIds.contains(a.id) && a.id != current?.id)
        .toList(growable: false);

    if (eligible.isEmpty && current != null) {
      eligible =
          feedPool.where((a) => a.id != current.id).toList(growable: false);
    }
    if (eligible.isEmpty) {
      eligible = feedPool;
    }

    return _selectCandidate(eligible, current: current);
  }

  void _hydrateFromProfile(TasteProfile profile) {
    _favoriteIds
      ..clear()
      ..addAll(profile.favoriteIds);
    _hiddenIds
      ..clear()
      ..addAll(profile.hiddenIds);
    _favoriteIds.removeAll(_hiddenIds);

    _recentSeenMicros.clear();
    _seenSeq.clear();
    _seqCounter = 0;
    _maxSeenMicros = 0;
    _recentSeenOrdered = true;

    var sortedEntries = profile.recentSeenMicros.entries.toList()
      ..sort((a, b) => a.value.compareTo(b.value));
    if (sortedEntries.length > maxRecentSeen) {
      sortedEntries =
          sortedEntries.sublist(sortedEntries.length - maxRecentSeen);
    }
    for (final entry in sortedEntries) {
      _recentSeenMicros[entry.key] = entry.value;
      _seenSeq[entry.key] = ++_seqCounter;
      if (entry.value > _maxSeenMicros) {
        _maxSeenMicros = entry.value;
      }
    }

    _tagScores
      ..clear()
      ..addAll(profile.tagScores);
    _trimTagScores();
  }

  void _adjustTags(Artwork art, double delta) {
    for (final tag in featureTagsFor(art)) {
      // Remove + re-insert moves the key to the newest end (LRU order).
      final current = _tagScores.remove(tag) ?? 0.0;
      _tagScores[tag] = (current + delta).clamp(minTagScore, maxTagScore);
    }
  }

  /// Evicts the oldest seen entries (by timestamp, then sequence) beyond
  /// [maxRecentSeen].
  void _trimRecentSeen() {
    final excess = _recentSeenMicros.length - maxRecentSeen;
    if (excess <= 0) return;
    if (_recentSeenOrdered) {
      final toRemove = _recentSeenMicros.keys.take(excess).toList(growable: false);
      for (final id in toRemove) {
        _recentSeenMicros.remove(id);
        _seenSeq.remove(id);
      }
      return;
    }
    final oldest = _recentSeenMicros.keys.toList()
      ..sort((a, b) {
        final cmp = _recentSeenMicros[a]!.compareTo(_recentSeenMicros[b]!);
        if (cmp != 0) return cmp;
        return (_seenSeq[a] ?? 0).compareTo(_seenSeq[b] ?? 0);
      });
    for (final id in oldest.take(excess)) {
      _recentSeenMicros.remove(id);
      _seenSeq.remove(id);
    }
  }

  /// Drops the least-recently-touched (first-inserted) tag scores beyond
  /// [maxTagScores].
  void _trimTagScores() {
    final excess = _tagScores.length - maxTagScores;
    if (excess <= 0) return;
    for (final key in _tagScores.keys.take(excess).toList(growable: false)) {
      _tagScores.remove(key);
    }
  }

  void _schedulePersist({bool immediate = false}) {
    _trimRecentSeen();
    _trimTagScores();
    if (immediate || _persistDebounce <= Duration.zero) {
      _persistTimer?.cancel();
      _persistTimer = null;
      _persistDirty = false;
      _enqueuePersistNow();
      return;
    }
    _persistDirty = true;
    _persistTimer?.cancel();
    _persistTimer = Timer(_persistDebounce, () {
      _persistTimer = null;
      if (_persistDirty) {
        _persistDirty = false;
        _enqueuePersistNow();
      }
    });
  }

  void _enqueuePersistNow() {
    final snapshot = TasteProfile(
      favoriteIds: Set<String>.unmodifiable(_favoriteIds),
      hiddenIds: Set<String>.unmodifiable(_hiddenIds),
      recentSeenMicros: Map<String, int>.unmodifiable(_recentSeenMicros),
      tagScores: Map<String, double>.unmodifiable(_tagScores),
    );
    if (_isSaving) {
      _queuedSnapshot = snapshot;
      return;
    }
    _pendingPersist = _runPersist(snapshot);
  }

  Future<void> _runPersist(TasteProfile initial) async {
    _isSaving = true;
    try {
      TasteProfile? next = initial;
      while (next != null) {
        final current = next;
        _queuedSnapshot = null;
        await _store.saveProfile(current);
        next = _queuedSnapshot;
      }
    } finally {
      _queuedSnapshot = null;
      _isSaving = false;
    }
  }

  List<Artwork> _filterPool(List<Artwork> catalog, String feedId) {
    final visible = catalog.where((a) => !_hiddenIds.contains(a.id));
    if (feedId == 'for_you') {
      return visible.toList(growable: false);
    }
    if (feedId == 'favorites') {
      return visible
          .where((a) => _favoriteIds.contains(a.id))
          .toList(growable: false);
    }
    if (feedId == 'new_to_you') {
      return visible
          .where((a) => !_recentSeenMicros.containsKey(a.id))
          .toList(growable: false);
    }
    if (feedId.startsWith('cat:') || feedId.startsWith('cats:')) {
      final selectedCats = parseSelectedCategories(feedId);
      if (selectedCats.isEmpty) return const [];
      return visible
          .where((a) => a.categories.any(selectedCats.contains))
          .toList(growable: false);
    }
    if (feedId.startsWith('inst:')) {
      final slug = feedId.substring(5);
      if (slug.isEmpty) return const [];
      return visible
          .where((a) => a.institutionSlug == slug)
          .toList(growable: false);
    }
    return const [];
  }

  Set<String> _computeCooldownIds(List<Artwork> feedPool) {
    final cooldownCount = (feedPool.length * recencyWindowRatio)
        .floor()
        .clamp(1, feedPool.length - 1);

    final seenInPool = feedPool
        .where((a) => _recentSeenMicros.containsKey(a.id))
        .toList(growable: true);
    if (seenInPool.isEmpty) {
      return const {};
    }

    seenInPool.sort((a, b) {
      final microsCmp = (_recentSeenMicros[b.id] ?? 0).compareTo(
        _recentSeenMicros[a.id] ?? 0,
      );
      if (microsCmp != 0) return microsCmp;
      return (_seenSeq[b.id] ?? 0).compareTo(_seenSeq[a.id] ?? 0);
    });

    final capped = min(cooldownCount, seenInPool.length);
    return {for (var i = 0; i < capped; i++) seenInPool[i].id};
  }

  Artwork _selectCandidate(List<Artwork> eligible, {Artwork? current}) {
    if (eligible.length == 1) {
      return eligible.first;
    }

    if (_random.nextDouble() < explorationRate) {
      return eligible[_random.nextInt(eligible.length)];
    }

    final curArtist = current?.artist.trim().toLowerCase() ?? '';
    var best = eligible.first;
    var bestScore = double.negativeInfinity;
    for (final candidate in eligible) {
      final score = _scoreArtworkWithArtist(candidate, curArtist) +
          _random.nextDouble() * 0.0001;
      if (score > bestScore) {
        bestScore = score;
        best = candidate;
      }
    }
    return best;
  }
}
