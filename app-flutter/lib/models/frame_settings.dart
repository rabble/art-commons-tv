/// Display framing and mat options for artworks.
enum MatStyle {
  darkGallery,
  warmLinen,
  fullBleed,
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
    this.locationPillMode = LocationPillMode.always,
    this.localeOverride,
    this.activeFeedId = defaultFeedId,
    this.keepAwake = true,
  });

  static const int defaultRotationSeconds = 90;
  static const String defaultFeedId = 'for_you';
  static const List<int> validRotationChoices = [60, 90, 120, 300, 900, 0];

  final int rotationSeconds;
  final MatStyle matStyle;
  final LocationPillMode locationPillMode;
  final String? localeOverride;
  final String activeFeedId;
  final bool keepAwake;

  FrameSettings copyWith({
    int? rotationSeconds,
    MatStyle? matStyle,
    LocationPillMode? locationPillMode,
    String? localeOverride,
    bool clearLocaleOverride = false,
    String? activeFeedId,
    bool? keepAwake,
  }) {
    return FrameSettings(
      rotationSeconds: rotationSeconds ?? this.rotationSeconds,
      matStyle: matStyle ?? this.matStyle,
      locationPillMode: locationPillMode ?? this.locationPillMode,
      localeOverride:
          clearLocaleOverride ? null : (localeOverride ?? this.localeOverride),
      activeFeedId: activeFeedId ?? this.activeFeedId,
      keepAwake: keepAwake ?? this.keepAwake,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'rotation_seconds': rotationSeconds,
      'mat_style': matStyle.name,
      'location_pill_mode': locationPillMode.name,
      'locale_override': localeOverride,
      'active_feed_id': activeFeedId,
      'keep_awake': keepAwake,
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

    final rawKeepAwake = json['keep_awake'];
    final keepAwake = rawKeepAwake is bool ? rawKeepAwake : true;

    return FrameSettings(
      rotationSeconds: rotationSeconds,
      matStyle: matStyle,
      locationPillMode: locationPillMode,
      localeOverride: localeOverride,
      activeFeedId: activeFeedId,
      keepAwake: keepAwake,
    );
  }

  @override
  bool operator ==(Object other) {
    if (identical(this, other)) return true;
    return other is FrameSettings &&
        other.rotationSeconds == rotationSeconds &&
        other.matStyle == matStyle &&
        other.locationPillMode == locationPillMode &&
        other.localeOverride == localeOverride &&
        other.activeFeedId == activeFeedId &&
        other.keepAwake == keepAwake;
  }

  @override
  int get hashCode => Object.hash(
        rotationSeconds,
        matStyle,
        locationPillMode,
        localeOverride,
        activeFeedId,
        keepAwake,
      );
}
