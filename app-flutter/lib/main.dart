import 'dart:async';
import 'dart:math';

import 'package:commons_frame/l10n/generated/app_localizations.dart';
import 'package:commons_frame/models/frame_settings.dart';
import 'package:commons_frame/services/catalog_repository.dart';
import 'package:commons_frame/services/taste_engine.dart';
import 'package:commons_frame/services/taste_store.dart';
import 'package:commons_frame/services/webos_platform.dart';
import 'package:commons_frame/ui/artwork_frame.dart';
import 'package:commons_frame/ui/gallery_screen.dart';
import 'package:commons_frame/ui/theme.dart';
import 'package:flutter/material.dart';

const Map<String, String> _localeAliases = <String, String>{
  'no': 'nb',
  'nn': 'nb',
  'tl': 'fil',
  'iw': 'he',
  'in': 'id',
  'mo': 'ro',
  'sh': 'hr',
};

/// Resolves device/override locales across all supported locales (up to 75
/// languages, including Traditional Chinese `zh_TW` for `zh_HK`/`zh_MO`/`zh_Hant`
/// and legacy BCP-47/Android aliases), falling back cleanly to English (`en`)
/// only for truly unsupported locales such as `eo` or `xx`.
Locale resolveSupportedLocale(
  Locale? locale,
  Iterable<Locale> supportedLocales,
) {
  if (locale != null) {
    final rawLang = locale.languageCode.toLowerCase();
    final script = locale.scriptCode?.toLowerCase() ?? '';
    final country = locale.countryCode?.toUpperCase() ?? '';

    if (rawLang == 'zh') {
      final isTraditional = script == 'hant' ||
          (script != 'hans' &&
              (country == 'TW' || country == 'HK' || country == 'MO'));
      if (isTraditional) {
        for (final supported in supportedLocales) {
          if (supported.languageCode.toLowerCase() == 'zh' &&
              (supported.countryCode?.toUpperCase() ?? '') == 'TW') {
            return supported;
          }
        }
      }
      for (final supported in supportedLocales) {
        if (supported.languageCode.toLowerCase() == 'zh' &&
            (supported.countryCode == null || supported.countryCode!.isEmpty)) {
          return supported;
        }
      }
      for (final supported in supportedLocales) {
        if (supported.languageCode.toLowerCase() == 'zh') {
          return supported;
        }
      }
    } else {
      final languageCode = _localeAliases[rawLang] ?? rawLang;
      if (country.isNotEmpty) {
        for (final supported in supportedLocales) {
          if (supported.languageCode.toLowerCase() == languageCode &&
              (supported.countryCode?.toUpperCase() ?? '') == country) {
            return supported;
          }
        }
      }
      Locale? fallbackRegional;
      for (final supported in supportedLocales) {
        if (supported.languageCode.toLowerCase() == languageCode) {
          if (supported.countryCode == null || supported.countryCode!.isEmpty) {
            return supported;
          }
          fallbackRegional ??= supported;
        }
      }
      if (fallbackRegional != null) {
        return fallbackRegional;
      }
    }
  }
  for (final supported in supportedLocales) {
    if (supported.languageCode.toLowerCase() == 'en') {
      return supported;
    }
  }
  return const Locale('en');
}

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  configureImageCache();
  final store = await SharedPreferencesTasteStore.create();
  final platform = WebOSPlatform();
  runApp(
    CommonsFrameApp(
      tasteStore: store,
      webOSPlatform: platform,
    ),
  );
}

/// Root widget for the Art Commons TV flagship Flutter app.
///
/// Accepts injectable [catalogRepository], [tasteStore], [tasteEngine],
/// [webOSPlatform], and [imageProviderBuilder] for deterministic widget tests.
class CommonsFrameApp extends StatefulWidget {
  const CommonsFrameApp({
    super.key,
    this.catalogRepository,
    this.tasteStore,
    this.tasteEngine,
    this.webOSPlatform,
    this.imageProviderBuilder,
    this.tasteEngineRandom,
  });

  final CatalogRepository? catalogRepository;
  final TasteStore? tasteStore;
  final TasteEngine? tasteEngine;
  final WebOSPlatform? webOSPlatform;
  final ImageProviderBuilder? imageProviderBuilder;
  final Random? tasteEngineRandom;

  @override
  State<CommonsFrameApp> createState() => _CommonsFrameAppState();
}

class _CommonsFrameAppState extends State<CommonsFrameApp> {
  late final TasteStore _tasteStore;
  late final CatalogRepository _catalogRepository;
  late final bool _ownsCatalogRepository;
  late final TasteEngine _tasteEngine;
  late final bool _ownsTasteEngine;
  late final WebOSPlatform _webOSPlatform;
  late final ValueNotifier<FrameSettings> _settingsNotifier;

  String? _localeOverride;

  @override
  void initState() {
    super.initState();
    configureImageCache();

    _tasteStore = widget.tasteStore ?? InMemoryTasteStore();
    _ownsCatalogRepository = widget.catalogRepository == null;
    _catalogRepository =
        widget.catalogRepository ?? CatalogRepository(cacheStore: _tasteStore);
    _ownsTasteEngine = widget.tasteEngine == null;
    _tasteEngine = widget.tasteEngine ??
        TasteEngine(
          store: _tasteStore,
          random: widget.tasteEngineRandom,
          persistDebounce: const Duration(seconds: 3),
        );
    _webOSPlatform = widget.webOSPlatform ?? WebOSPlatform();

    // SharedPreferencesTasteStore and InMemoryTasteStore are synchronously
    // hydrated at construction, so mount GalleryScreen on frame 1 with zero
    // blank splash delay or redundant double JSON parsing.
    final initialSettings = _tasteStore.readSettingsSync();
    _settingsNotifier = ValueNotifier<FrameSettings>(initialSettings);
    _localeOverride = initialSettings.localeOverride;
  }

  @override
  void dispose() {
    _settingsNotifier.dispose();
    if (_ownsTasteEngine) {
      unawaited(_tasteEngine.flush());
      _tasteEngine.dispose();
    }
    if (_ownsCatalogRepository) {
      _catalogRepository.dispose();
    }
    super.dispose();
  }

  void _handleUpdateSettings(FrameSettings updated) {
    final prevLocale = _localeOverride;
    _settingsNotifier.value = updated;
    if (updated.localeOverride != prevLocale) {
      setState(() {
        _localeOverride = updated.localeOverride;
      });
    }
    unawaited(_tasteStore.saveSettings(updated));
  }

  Locale? get _effectiveLocale {
    final override = _localeOverride;
    if (override != null && override.isNotEmpty) {
      return WebOSPlatform.parseLocaleTag(override);
    }
    // Null lets Flutter follow system language changes while the app is alive.
    return null;
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      onGenerateTitle: (ctx) =>
          AppLocalizations.of(ctx)?.appTitle ?? 'Art Commons TV',
      debugShowCheckedModeBanner: false,
      theme: CommonsTheme.darkTheme,
      localizationsDelegates: AppLocalizations.localizationsDelegates,
      supportedLocales: AppLocalizations.supportedLocales,
      locale: _effectiveLocale,
      localeResolutionCallback: resolveSupportedLocale,
      home: ValueListenableBuilder<FrameSettings>(
        valueListenable: _settingsNotifier,
        builder: (context, settings, _) {
          return GalleryScreen(
            catalogRepository: _catalogRepository,
            tasteEngine: _tasteEngine,
            webOSPlatform: _webOSPlatform,
            settings: settings,
            onUpdateSettings: _handleUpdateSettings,
            imageProviderBuilder:
                widget.imageProviderBuilder ?? defaultImageProviderBuilder,
          );
        },
      ),
    );
  }
}
