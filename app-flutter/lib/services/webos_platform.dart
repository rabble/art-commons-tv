import 'dart:ui';

import 'package:flutter/services.dart';

/// Uses Flutter's platform exit interface supplied by the TV embedder.
/// Screensaver behavior belongs to LG's gallery configuration in appinfo.json.
class WebOSPlatform {
  static final RegExp _localeSplitPattern = RegExp(r'[-_]');

  /// Called after the app's native confirmation. Verify on the target LG SDK/TV.
  Future<void> exitApp() => SystemNavigator.pop();

  /// Parses BCP-47 or POSIX locale strings (e.g. `ko-KR`, `en_US`, `fr`) into
  /// a [Locale].
  static Locale? parseLocaleTag(String? raw) {
    if (raw == null) return null;
    final trimmed = raw.trim();
    if (trimmed.isEmpty) return null;
    final parts = trimmed
        .split(_localeSplitPattern)
        .where((part) => part.isNotEmpty)
        .toList(growable: false);
    if (parts.isEmpty) return null;
    final languageCode = parts.first.toLowerCase();
    if (parts.length >= 2) {
      return Locale(languageCode, parts[1].toUpperCase());
    }
    return Locale(languageCode);
  }
}
