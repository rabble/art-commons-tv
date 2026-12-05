import 'dart:convert';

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

/// Persistence abstraction for on-device taste state, settings, and cached
/// CDN catalogs.
abstract interface class TasteStore {
  TasteProfile readProfileSync();
  Future<TasteProfile> loadProfile();
  Future<void> saveProfile(TasteProfile profile);

  FrameSettings readSettingsSync();
  Future<FrameSettings> loadSettings();
  Future<void> saveSettings(FrameSettings settings);

  Future<String?> loadCachedCatalogJson();
  Future<String?> loadCachedCatalogSha();
  Future<void> saveCachedCatalogJson(String json, {String? manifestSha256});
  Future<void> clearCachedCatalog();
}

/// Pure in-memory [TasteStore] for fast, deterministic unit and widget tests.
class InMemoryTasteStore implements TasteStore {
  InMemoryTasteStore({
    TasteProfile? initialProfile,
    FrameSettings? initialSettings,
    String? initialCatalogJson,
    String? initialCatalogSha,
  })  : _profile = initialProfile ?? TasteProfile.empty(),
        _settings = initialSettings ?? const FrameSettings(),
        _cachedCatalogJson = initialCatalogJson,
        _cachedCatalogSha = initialCatalogSha;

  TasteProfile _profile;
  FrameSettings _settings;
  String? _cachedCatalogJson;
  String? _cachedCatalogSha;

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
  Future<String?> loadCachedCatalogJson() async => _cachedCatalogJson;

  @override
  Future<String?> loadCachedCatalogSha() async => _cachedCatalogSha;

  @override
  Future<void> saveCachedCatalogJson(
    String json, {
    String? manifestSha256,
  }) async {
    _cachedCatalogJson = json;
    _cachedCatalogSha = manifestSha256;
  }

  @override
  Future<void> clearCachedCatalog() async {
    _cachedCatalogJson = null;
    _cachedCatalogSha = null;
  }
}

/// [SharedPreferences]-backed [TasteStore] storing all data locally on the TV.
class SharedPreferencesTasteStore implements TasteStore {
  SharedPreferencesTasteStore(this._prefs);

  static const String _profileKey = 'commons_frame.taste_profile.v1';
  static const String _settingsKey = 'commons_frame.frame_settings.v1';
  static const String _catalogKey = 'commons_frame.cached_catalog.v1';
  static const String _catalogShaKey = 'commons_frame.cached_catalog_sha.v1';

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
  Future<String?> loadCachedCatalogJson() async {
    return _prefs.getString(_catalogKey);
  }

  @override
  Future<String?> loadCachedCatalogSha() async {
    return _prefs.getString(_catalogShaKey);
  }

  @override
  Future<void> saveCachedCatalogJson(
    String json, {
    String? manifestSha256,
  }) async {
    await _prefs.setString(_catalogKey, json);
    if (manifestSha256 != null && manifestSha256.isNotEmpty) {
      await _prefs.setString(_catalogShaKey, manifestSha256);
    } else {
      await _prefs.remove(_catalogShaKey);
    }
  }

  @override
  Future<void> clearCachedCatalog() async {
    await _prefs.remove(_catalogKey);
    await _prefs.remove(_catalogShaKey);
  }
}
