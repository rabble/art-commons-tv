import 'dart:async';
import 'dart:convert';
import 'dart:isolate';
import 'dart:math';

import 'package:commons_frame/models/artwork.dart';
import 'package:commons_frame/models/frame_settings.dart';
import 'package:flutter/foundation.dart' show kProfileMode, kReleaseMode;
import 'package:http/http.dart' as http;

/// Artworks requested per `/api/feed` page.
const int feedPageSize = 60;

/// Inclusive `limit` bounds accepted by `/api/feed`.
const int minFeedLimit = 1;
const int maxFeedLimit = 120;

/// Ring size and quantized seed buckets shared with the Worker API and Classic
/// client so first-page and follow-up `/api/feed` requests share Cloudflare
/// edge cache entries instead of hitting D1 per TV boot.
const int feedRingSize = 2147483648;
const int feedSeedBuckets = 128;
const int feedSeedBucketStride = 16777216; // 2^31 / 128 = 2^24

const Duration defaultManifestTimeout = Duration(seconds: 3);
const Duration defaultFeedTimeout = Duration(seconds: 5);
const int _isolateDecodeThresholdBytes = 32768;

final RegExp _slugPattern = RegExp(r'^[a-z0-9_\-]+$');
final RegExp _trailingSlashesPattern = RegExp(r'/+$');

/// Picks a quantized random ring seed in `[0, feedRingSize)` across
/// [feedSeedBuckets] evenly spaced buckets.
int pickBucketedSeed([Random? random]) {
  final rng = random ?? Random();
  return rng.nextInt(feedSeedBuckets) * feedSeedBucketStride;
}

/// Maps an app feed id to the `/api/feed?feed=` parameter, or `null` when the
/// feed is served client-side only (`favorites`) or malformed.
///
/// Multi-category selections (`cats:a,b`) are emitted sorted; a single-slug
/// selection collapses to `cat:<slug>`.
String? apiFeedParam(String feedId) {
  final id = feedId.trim();
  if (id == 'for_you' || id == 'new_to_you') return id;
  if (id.startsWith('cat:') || id.startsWith('cats:')) {
    final slugs = parseSelectedCategories(id)
        .where(_slugPattern.hasMatch)
        .toList(growable: false)
      ..sort();
    if (slugs.isEmpty) return null;
    if (slugs.length == 1) return 'cat:${slugs.single}';
    return 'cats:${slugs.join(',')}';
  }
  if (id.startsWith('inst:')) {
    final slug = id.substring(5).trim();
    if (slug.isEmpty || !_slugPattern.hasMatch(slug)) return null;
    return 'inst:$slug';
  }
  return null;
}

String _trimBase(String base) =>
    base.trim().replaceAll(_trailingSlashesPattern, '');

/// Builds `{base}/api/feed?feed=..&limit=..[&cursor=..|&seed=..]`. When
/// [cursor] is provided it takes precedence over [seed].
Uri buildFeedUri(
  String baseUrl,
  String feedParam, {
  int limit = feedPageSize,
  String? aspect,
  String? media,
  int? cursor,
  int? seed,
}) {
  final clamped = limit.clamp(minFeedLimit, maxFeedLimit);
  final cleanAspect = aspect?.trim().toLowerCase();
  final includeAspect = cleanAspect == 'widescreen' ||
      cleanAspect == 'standard' ||
      cleanAspect == 'portrait';
  final cleanMedia = media?.trim().toLowerCase();
  final includeMedia = cleanMedia == 'painting' || cleanMedia == 'photo';
  return Uri.parse('${_trimBase(baseUrl)}/api/feed').replace(
    queryParameters: <String, String>{
      'feed': feedParam,
      'limit': '$clamped',
      if (includeAspect) 'aspect': cleanAspect!,
      if (includeMedia) 'media': cleanMedia!,
      if (cursor != null) 'cursor': '$cursor' else if (seed != null) 'seed': '$seed',
    },
  );
}

FeedPage? _parseFeedPageBytes(List<int> bodyBytes, String baseUrl) {
  final decoded = jsonDecode(utf8.decode(bodyBytes));
  if (decoded is! Map) return null;
  final nextCursor = decoded['next_cursor'];
  final rawArtworks = decoded['artworks'];
  if (nextCursor is! int || rawArtworks is! List) return null;
  final totalCount = decoded['total_count'];

  final artworks = <Artwork>[];
  var dropped = 0;
  for (final item in rawArtworks) {
    if (item is! Map) {
      dropped++;
      continue;
    }
    try {
      artworks.add(Artwork.fromJson(
        Map<String, dynamic>.from(item),
        cdnBaseUrl: baseUrl,
      ));
    } catch (_) {
      dropped++;
    }
  }
  return FeedPage(
    artworks: List<Artwork>.unmodifiable(artworks),
    nextCursor: nextCursor,
    totalCount: totalCount is int ? totalCount : 0,
    droppedCount: dropped,
  );
}

/// In-memory `/api/manifest` metadata (collection size for the shelf).
class FeedManifest {
  const FeedManifest({
    required this.apiVersion,
    required this.version,
    required this.generatedAt,
    required this.totalCount,
    required this.countsByCategory,
    required this.countsByInstitution,
  });

  final int apiVersion;
  final int version;
  final String generatedAt;
  final int totalCount;
  final Map<String, int> countsByCategory;
  final Map<String, int> countsByInstitution;

  /// Parses a manifest, throwing [FormatException] when `total_count` is
  /// missing; count maps tolerate junk entries.
  factory FeedManifest.fromJson(Map<String, dynamic> json) {
    final total = json['total_count'];
    if (total is! int || total < 0) {
      throw const FormatException('manifest total_count must be an int >= 0');
    }
    final apiVersion = json['api_version'];
    final version = json['version'];
    final generatedAt = json['generated_at'];
    return FeedManifest(
      apiVersion: apiVersion is int ? apiVersion : 0,
      version: version is int ? version : 0,
      generatedAt: generatedAt is String ? generatedAt : '',
      totalCount: total,
      countsByCategory: _parseCounts(json['counts_by_category']),
      countsByInstitution: _parseCounts(json['counts_by_institution']),
    );
  }

  static Map<String, int> _parseCounts(dynamic raw) {
    final out = <String, int>{};
    if (raw is Map) {
      raw.forEach((key, value) {
        if (key is String && value is int) out[key] = value;
      });
    }
    return Map<String, int>.unmodifiable(out);
  }
}

/// One validated `/api/feed` page. Invalid artworks are already dropped.
class FeedPage {
  const FeedPage({
    required this.artworks,
    required this.nextCursor,
    required this.totalCount,
    this.droppedCount = 0,
  });

  final List<Artwork> artworks;
  final int nextCursor;
  final int totalCount;
  final int droppedCount;
}

/// Thin, never-throwing client for the D1-backed `/api/manifest` and
/// `/api/feed` endpoints served from the CDN base.
class FeedApiClient {
  FeedApiClient({
    required String baseUrl,
    required http.Client httpClient,
    this.manifestTimeout = defaultManifestTimeout,
    this.feedTimeout = defaultFeedTimeout,
    this.offloadLargeJson = kReleaseMode || kProfileMode,
  })  : baseUrl = _trimBase(baseUrl),
        _httpClient = httpClient;

  final String baseUrl;
  final Duration manifestTimeout;
  final Duration feedTimeout;
  final bool offloadLargeJson;
  final http.Client _httpClient;

  /// False when no CDN base is configured; every fetch then returns `null`.
  bool get isEnabled => baseUrl.isNotEmpty;

  /// `GET {base}/api/manifest` within [manifestTimeout]; `null` on any failure.
  Future<FeedManifest?> fetchManifest() async {
    if (!isEnabled) return null;
    try {
      final decoded = await _getJson(
        Uri.parse('$baseUrl/api/manifest'),
        manifestTimeout,
      );
      if (decoded is! Map) return null;
      return FeedManifest.fromJson(Map<String, dynamic>.from(decoded));
    } catch (_) {
      return null;
    }
  }

  /// `GET {base}/api/feed` within [feedTimeout]. Returns `null` on network
  /// errors, timeouts, non-200 responses, non-JSON bodies, or a malformed
  /// envelope. Individual malformed artworks are dropped, not fatal.
  Future<FeedPage?> fetchFeedPage(
    String feedParam, {
    int limit = feedPageSize,
    String? aspect,
    String? media,
    int? cursor,
    int? seed,
  }) async {
    if (!isEnabled) return null;
    try {
      final response = await _httpClient.get(
        buildFeedUri(
          baseUrl,
          feedParam,
          limit: limit,
          aspect: aspect,
          media: media,
          cursor: cursor,
          seed: seed,
        ),
        headers: const {'accept': 'application/json'},
      ).timeout(feedTimeout);
      if (response.statusCode != 200) return null;
      final bytes = response.bodyBytes;
      final base = baseUrl;
      if (offloadLargeJson && bytes.length > _isolateDecodeThresholdBytes) {
        return await Isolate.run(() => _parseFeedPageBytes(bytes, base));
      }
      return _parseFeedPageBytes(bytes, base);
    } catch (_) {
      return null;
    }
  }

  Future<Object?> _getJson(Uri uri, Duration timeout) async {
    final response = await _httpClient
        .get(uri, headers: const {'accept': 'application/json'}).timeout(
            timeout);
    if (response.statusCode != 200) return null;
    return jsonDecode(utf8.decode(response.bodyBytes));
  }
}
