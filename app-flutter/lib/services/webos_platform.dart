import 'dart:ui';

import 'package:flutter/services.dart';

/// Adapter over LG `flutter-webos` Display/Luna method channels with clean
/// desktop and widget-test fallbacks.
class WebOSPlatform {
  WebOSPlatform({MethodChannel? channel})
      : _channel = channel ?? const MethodChannel(channelName);

  static const String channelName = 'org.commonsframe.tv/webos';

  final MethodChannel _channel;

  /// Requests the host TV to suppress its OLED screensaver while displaying
  /// gallery art. No-ops cleanly on desktop or test harnesses.
  Future<void> enableKeepAwake({bool enabled = true}) async {
    try {
      await _channel.invokeMethod<void>(
        'enableKeepAwake',
        <String, dynamic>{'enabled': enabled},
      );
    } on MissingPluginException {
      // Desktop / test fallback when native webOS channel is unavailable.
    } on PlatformException {
      // Non-fatal on hosts without keep-awake support.
    }
  }

  /// Queries the native webOS system locale if available, returning `null`
  /// when unavailable so Flutter's platform dispatcher locale applies.
  Future<Locale?> detectSystemLocale() async {
    try {
      final raw = await _channel.invokeMethod<String>('getSystemLocale');
      final parsed = parseLocaleTag(raw);
      if (parsed != null) {
        return parsed;
      }
    } on MissingPluginException {
      // Desktop / test fallback to Flutter's PlatformDispatcher locale.
    } on PlatformException {
      // Non-fatal fallback to Flutter's PlatformDispatcher locale.
    }
    return null;
  }

  /// Terminates the application cleanly via webOS App Manager or
  /// [SystemNavigator.pop] on desktop/mobile hosts.
  Future<void> exitApp() async {
    try {
      await _channel.invokeMethod<void>('exitApp');
      return;
    } on MissingPluginException {
      // Desktop / test fallback below.
    } on PlatformException {
      // Desktop / test fallback below.
    }
    await SystemNavigator.pop();
  }

  /// Parses BCP-47 or POSIX locale strings (e.g. `ko-KR`, `en_US`, `fr`) into
  /// a [Locale].
  static Locale? parseLocaleTag(String? raw) {
    if (raw == null) return null;
    final trimmed = raw.trim();
    if (trimmed.isEmpty) return null;
    final parts = trimmed
        .split(RegExp(r'[-_]'))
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
