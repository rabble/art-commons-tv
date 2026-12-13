/// Parses category slugs encoded in [feedId] (`cat:<slug>` or
/// `cats:<slug1>,<slug2>,...`), returning an unmodifiable sorted set, or an
/// empty set for non-category feeds such as `for_you`, `favorites`,
/// `new_to_you`, or `inst:<slug>`.
Set<String> parseSelectedCategories(String feedId) {
  final trimmed = feedId.trim();
  if (trimmed.startsWith('cat:')) {
    final slug = trimmed.substring(4).trim();
    if (slug.isEmpty) return const <String>{};
    return Set<String>.unmodifiable(<String>{slug});
  }
  if (trimmed.startsWith('cats:')) {
    final parts = trimmed.substring(5).split(',');
    final parsed = <String>{};
    for (final raw in parts) {
      final clean = raw.trim();
      if (clean.isNotEmpty) {
        parsed.add(clean);
      }
    }
    if (parsed.isEmpty) return const <String>{};
    final sorted = parsed.toList(growable: false)..sort();
    return Set<String>.unmodifiable(sorted);
  }
  return const <String>{};
}

/// Toggles [slug] inside the category selection parsed from [currentFeedId],
/// returning `'for_you'` when empty, `'cat:<only>'` when one category remains,
/// or `'cats:<sorted-csv>'` when two or more categories are selected.
String toggleCategoryFeedId(String currentFeedId, String slug) {
  final selected = parseSelectedCategories(currentFeedId).toSet();
  final cleanSlug = slug.trim();
  if (cleanSlug.isNotEmpty) {
    if (!selected.remove(cleanSlug)) {
      selected.add(cleanSlug);
    }
  }
  if (selected.isEmpty) {
    return FrameSettings.defaultFeedId;
  }
  if (selected.length == 1) {
    return 'cat:${selected.first}';
  }
  final sorted = selected.toList(growable: false)..sort();
  return 'cats:${sorted.join(',')}';
}

/// Display framing and mat options for artworks.
enum MatStyle {
  darkGallery,
  warmLinen,
  fullBleed,
}

/// Optional screen-fit filter limiting playback to full-screen 16:9 artworks.
enum AspectFilter {
  all,
  widescreen,
}

/// Optional medium filter choosing all works, paintings/fine art, or photos.
enum MediaFilter {
  all,
  painting,
  photo,
}

/// Visibility behavior for the landscape depicted-location pill.
enum LocationPillMode {
  always,
  fade15s,
  off,
}

/// Persistent viewer preferences stored locally on the TV.
class FrameSettings {
  const FrameSettings({
    this.rotationSeconds = defaultRotationSeconds,
    this.matStyle = MatStyle.darkGallery,
    this.aspectFilter = AspectFilter.all,
    this.mediaFilter = MediaFilter.all,
    this.locationPillMode = LocationPillMode.always,
    this.localeOverride,
    this.activeFeedId = defaultFeedId,
  });

  static const int defaultRotationSeconds = 90;
  static const String defaultFeedId = 'for_you';
  static const List<int> validRotationChoices = [60, 90, 120, 300, 900, 0];

  final int rotationSeconds;
  final MatStyle matStyle;
  final AspectFilter aspectFilter;
  final MediaFilter mediaFilter;
  final LocationPillMode locationPillMode;
  final String? localeOverride;
  final String activeFeedId;

  FrameSettings copyWith({
    int? rotationSeconds,
    MatStyle? matStyle,
    AspectFilter? aspectFilter,
    MediaFilter? mediaFilter,
    LocationPillMode? locationPillMode,
    String? localeOverride,
    bool clearLocaleOverride = false,
    String? activeFeedId,
  }) {
    return FrameSettings(
      rotationSeconds: rotationSeconds ?? this.rotationSeconds,
      matStyle: matStyle ?? this.matStyle,
      aspectFilter: aspectFilter ?? this.aspectFilter,
      mediaFilter: mediaFilter ?? this.mediaFilter,
      locationPillMode: locationPillMode ?? this.locationPillMode,
      localeOverride:
          clearLocaleOverride ? null : (localeOverride ?? this.localeOverride),
      activeFeedId: activeFeedId ?? this.activeFeedId,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'rotation_seconds': rotationSeconds,
      'mat_style': matStyle.name,
      'aspect_filter': aspectFilter.name,
      'media_filter': mediaFilter.name,
      'location_pill_mode': locationPillMode.name,
      'locale_override': localeOverride,
      'active_feed_id': activeFeedId,
    };
  }

  /// Parses settings from JSON, falling back to safe defaults for any unknown
  /// or invalid fields.
  factory FrameSettings.fromJson(Map<String, dynamic> json) {
    final rawRotation = json['rotation_seconds'];
    final rotationSeconds =
        rawRotation is int && validRotationChoices.contains(rawRotation)
            ? rawRotation
            : defaultRotationSeconds;

    final rawMat = json['mat_style'];
    final matStyle = MatStyle.values.firstWhere(
      (style) => style.name == rawMat,
      orElse: () => MatStyle.darkGallery,
    );

    final rawAspect = json['aspect_filter'];
    final aspectFilter = AspectFilter.values.firstWhere(
      (mode) => mode.name == rawAspect,
      orElse: () => AspectFilter.all,
    );

    final rawMedia = json['media_filter'];
    final mediaFilter = MediaFilter.values.firstWhere(
      (mode) => mode.name == rawMedia,
      orElse: () => MediaFilter.all,
    );

    final rawPill = json['location_pill_mode'];
    final locationPillMode = LocationPillMode.values.firstWhere(
      (mode) => mode.name == rawPill,
      orElse: () => LocationPillMode.always,
    );

    final rawLocale = json['locale_override'];
    final localeOverride = rawLocale is String && rawLocale.trim().isNotEmpty
        ? rawLocale.trim()
        : null;

    final rawFeed = json['active_feed_id'];
    final activeFeedId = rawFeed is String && rawFeed.trim().isNotEmpty
        ? rawFeed.trim()
        : defaultFeedId;

    return FrameSettings(
      rotationSeconds: rotationSeconds,
      matStyle: matStyle,
      aspectFilter: aspectFilter,
      mediaFilter: mediaFilter,
      locationPillMode: locationPillMode,
      localeOverride: localeOverride,
      activeFeedId: activeFeedId,
    );
  }

  @override
  bool operator ==(Object other) {
    if (identical(this, other)) return true;
    return other is FrameSettings &&
        other.rotationSeconds == rotationSeconds &&
        other.matStyle == matStyle &&
        other.aspectFilter == aspectFilter &&
        other.mediaFilter == mediaFilter &&
        other.locationPillMode == locationPillMode &&
        other.localeOverride == localeOverride &&
        other.activeFeedId == activeFeedId;
  }

  @override
  int get hashCode => Object.hash(
        rotationSeconds,
        matStyle,
        aspectFilter,
        mediaFilter,
        locationPillMode,
        localeOverride,
        activeFeedId,
      );
}
