import 'dart:convert';

import 'package:commons_frame/models/artwork.dart';
import 'package:commons_frame/models/frame_settings.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Serializable local taste state stored strictly on-device.
class TasteProfile {
  const TasteProfile({
    required this.favoriteIds,
    required this.hiddenIds,
    required this.recentSeenMicros,
    required this.tagScores,
  });

  factory TasteProfile.empty() {
    return const TasteProfile(
      favoriteIds: {},
      hiddenIds: {},
      recentSeenMicros: {},
      tagScores: {},
    );
  }

  final Set<String> favoriteIds;
  final Set<String> hiddenIds;
  final Map<String, int> recentSeenMicros;
  final Map<String, double> tagScores;

  Map<String, dynamic> toJson() {
    return {
      'favorite_ids': favoriteIds.toList(growable: false),
      'hidden_ids': hiddenIds.toList(growable: false),
      'recent_seen_micros': recentSeenMicros,
      'tag_scores': tagScores,
    };
  }

  /// Parses persisted taste profile JSON defensively, ignoring invalid entries
  /// and clamping tag scores to `[-3.0, +5.0]`.
  factory TasteProfile.fromJson(Map<String, dynamic> json) {
    final favoriteIds = _parseStringSet(json['favorite_ids']);
    final hiddenIds = _parseStringSet(json['hidden_ids']);
    favoriteIds.removeAll(hiddenIds);

    final recentSeen = <String, int>{};
    final rawSeen = json['recent_seen_micros'];
    if (rawSeen is Map) {
      for (final entry in rawSeen.entries) {
        final key = entry.key;
        final val = entry.value;
        if (key is String && key.isNotEmpty && val is int) {
          recentSeen[key] = val;
        }
      }
    }

    final tagScores = <String, double>{};
    final rawScores = json['tag_scores'];
    if (rawScores is Map) {
      for (final entry in rawScores.entries) {
        final key = entry.key;
        final val = entry.value;
        if (key is String && key.isNotEmpty && val is num && val.isFinite) {
          tagScores[key] = val.toDouble().clamp(-3.0, 5.0);
        }
      }
    }

    return TasteProfile(
      favoriteIds: Set<String>.unmodifiable(favoriteIds),
      hiddenIds: Set<String>.unmodifiable(hiddenIds),
      recentSeenMicros: Map<String, int>.unmodifiable(recentSeen),
      tagScores: Map<String, double>.unmodifiable(tagScores),
    );
  }

  static Set<String> _parseStringSet(dynamic raw) {
    if (raw is! List) return <String>{};
    final out = <String>{};
    for (final item in raw) {
      if (item is String && item.trim().isNotEmpty) {
        out.add(item.trim());
      }
    }
    return out;
  }
}

/// Most-recent favorites persisted in the favorites snapshot.
const int favoritesSnapshotStoreCap = 500;

List<Artwork> _capSnapshot(List<Artwork> artworks) {
  if (artworks.length <= favoritesSnapshotStoreCap) {
    return List<Artwork>.unmodifiable(artworks);
  }
  return List<Artwork>.unmodifiable(
    artworks.sublist(artworks.length - favoritesSnapshotStoreCap),
  );
}

/// Persistence abstraction for on-device taste state, settings, the favorites
/// snapshot, and clearing the legacy cached CDN catalog.
abstract interface class TasteStore {
  TasteProfile readProfileSync();
  Future<TasteProfile> loadProfile();
  Future<void> saveProfile(TasteProfile profile);

  FrameSettings readSettingsSync();
  Future<FrameSettings> loadSettings();
  Future<void> saveSettings(FrameSettings settings);

  /// Full [Artwork] records for favorited ids (most recent last, capped at
  /// [favoritesSnapshotStoreCap]) so favorites survive rolling-pool eviction.
  Future<List<Artwork>> loadFavoritesSnapshot();
  Future<void> saveFavoritesSnapshot(List<Artwork> artworks);

  /// Legacy full-catalog cache (pre-100k builds). Read once at boot to rescue
  /// favorites into the snapshot, then cleared; new builds never write it.
  Future<String?> loadCachedCatalogJson();
  Future<void> clearCachedCatalog();
}

/// Pure in-memory [TasteStore] for fast, deterministic unit and widget tests.
class InMemoryTasteStore implements TasteStore {
  InMemoryTasteStore({
    TasteProfile? initialProfile,
    FrameSettings? initialSettings,
    String? initialCatalogJson,
    List<Artwork>? initialFavoritesSnapshot,
  })  : _profile = initialProfile ?? TasteProfile.empty(),
        _settings = initialSettings ?? const FrameSettings(),
        _cachedCatalogJson = initialCatalogJson,
        _favoritesSnapshot =
            _capSnapshot(initialFavoritesSnapshot ?? const <Artwork>[]);

  TasteProfile _profile;
  FrameSettings _settings;
  String? _cachedCatalogJson;
  List<Artwork> _favoritesSnapshot;

  @override
  TasteProfile readProfileSync() => _profile;

  @override
  Future<TasteProfile> loadProfile() async => _profile;

  @override
  Future<void> saveProfile(TasteProfile profile) async {
    _profile = profile;
  }

  @override
  FrameSettings readSettingsSync() => _settings;

  @override
  Future<FrameSettings> loadSettings() async => _settings;

  @override
  Future<void> saveSettings(FrameSettings settings) async {
    _settings = settings;
  }

  @override
  Future<List<Artwork>> loadFavoritesSnapshot() async => _favoritesSnapshot;

  @override
  Future<void> saveFavoritesSnapshot(List<Artwork> artworks) async {
    _favoritesSnapshot = _capSnapshot(artworks);
  }

  @override
  Future<String?> loadCachedCatalogJson() async => _cachedCatalogJson;

  @override
  Future<void> clearCachedCatalog() async {
    _cachedCatalogJson = null;
  }
}

/// [SharedPreferences]-backed [TasteStore] storing all data locally on the TV.
class SharedPreferencesTasteStore implements TasteStore {
  SharedPreferencesTasteStore(this._prefs);

  static const String _profileKey = 'commons_frame.taste_profile.v1';
  static const String _settingsKey = 'commons_frame.frame_settings.v1';
  static const String _catalogKey = 'commons_frame.cached_catalog.v1';
  static const String _catalogShaKey = 'commons_frame.cached_catalog_sha.v1';
  static const String favoritesSnapshotKey =
      'commons_frame.favorites_snapshot.v1';

  final SharedPreferences _prefs;

  static Future<SharedPreferencesTasteStore> create() async {
    final prefs = await SharedPreferences.getInstance();
    return SharedPreferencesTasteStore(prefs);
  }

  @override
  TasteProfile readProfileSync() {
    final raw = _prefs.getString(_profileKey);
    if (raw == null || raw.isEmpty) return TasteProfile.empty();
    try {
      final decoded = jsonDecode(raw);
      if (decoded is Map<String, dynamic>) {
        return TasteProfile.fromJson(decoded);
      }
      if (decoded is Map) {
        return TasteProfile.fromJson(Map<String, dynamic>.from(decoded));
      }
    } catch (_) {
      // Corrupt stored preference falls back cleanly to empty taste profile.
    }
    return TasteProfile.empty();
  }

  @override
  Future<TasteProfile> loadProfile() async => readProfileSync();

  @override
  Future<void> saveProfile(TasteProfile profile) async {
    await _prefs.setString(_profileKey, jsonEncode(profile.toJson()));
  }

  @override
  FrameSettings readSettingsSync() {
    final raw = _prefs.getString(_settingsKey);
    if (raw == null || raw.isEmpty) return const FrameSettings();
    try {
      final decoded = jsonDecode(raw);
      if (decoded is Map<String, dynamic>) {
        return FrameSettings.fromJson(decoded);
      }
      if (decoded is Map) {
        return FrameSettings.fromJson(Map<String, dynamic>.from(decoded));
      }
    } catch (_) {
      // Corrupt stored settings fall back cleanly to defaults.
    }
    return const FrameSettings();
  }

  @override
  Future<FrameSettings> loadSettings() async => readSettingsSync();

  @override
  Future<void> saveSettings(FrameSettings settings) async {
    await _prefs.setString(_settingsKey, jsonEncode(settings.toJson()));
  }

  @override
  Future<List<Artwork>> loadFavoritesSnapshot() async {
    final raw = _prefs.getString(favoritesSnapshotKey);
    if (raw == null || raw.isEmpty) return const <Artwork>[];
    Object? decoded;
    try {
      decoded = jsonDecode(raw);
    } catch (_) {
      return const <Artwork>[];
    }
    if (decoded is! List) return const <Artwork>[];
    final out = <Artwork>[];
    final ids = <String>{};
    for (final item in decoded) {
      if (item is! Map) continue;
      try {
        final art = Artwork.fromJson(Map<String, dynamic>.from(item));
        if (ids.add(art.id)) out.add(art);
      } catch (_) {
        // Drop individual corrupt entries; keep the rest.
      }
    }
    return _capSnapshot(out);
  }

  @override
  Future<void> saveFavoritesSnapshot(List<Artwork> artworks) async {
    final capped = _capSnapshot(artworks);
    await _prefs.setString(
      favoritesSnapshotKey,
      jsonEncode(capped.map((a) => a.toJson()).toList(growable: false)),
    );
  }

  @override
  Future<String?> loadCachedCatalogJson() async {
    return _prefs.getString(_catalogKey);
  }

  @override
  Future<void> clearCachedCatalog() async {
    if (_prefs.containsKey(_catalogKey)) await _prefs.remove(_catalogKey);
    if (_prefs.containsKey(_catalogShaKey)) await _prefs.remove(_catalogShaKey);
  }
}
