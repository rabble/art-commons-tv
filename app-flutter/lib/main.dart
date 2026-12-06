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

/// Resolves device/override locales to the supported set (`en`, `ko`), falling
/// back cleanly to English (`en`) for any unsupported locale such as `fr-FR` or
/// `de-DE`.
Locale resolveSupportedLocale(
  Locale? locale,
  Iterable<Locale> supportedLocales,
) {
  if (locale != null) {
    final languageCode = locale.languageCode.toLowerCase();
    for (final supported in supportedLocales) {
      if (supported.languageCode.toLowerCase() == languageCode) {
        return supported;
      }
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
  late final WebOSPlatform _webOSPlatform;

  late FrameSettings _settings;
  Locale? _detectedSystemLocale;
  bool _hydrated = false;

  @override
  void initState() {
    super.initState();
    configureImageCache();

    _tasteStore = widget.tasteStore ?? InMemoryTasteStore();
    _ownsCatalogRepository = widget.catalogRepository == null;
    _catalogRepository =
        widget.catalogRepository ?? CatalogRepository(cacheStore: _tasteStore);
    _tasteEngine = widget.tasteEngine ??
        TasteEngine(store: _tasteStore, random: widget.tasteEngineRandom);
    _webOSPlatform = widget.webOSPlatform ?? WebOSPlatform();
    _settings = _tasteStore.readSettingsSync();

    unawaited(_hydratePlatformAndState());
  }

  Future<void> _hydratePlatformAndState() async {
    final loadedSettings = await _tasteStore.loadSettings();
    await _tasteEngine.load();
    final detectedLocale = await _webOSPlatform.detectSystemLocale();
    await _webOSPlatform.enableKeepAwake(enabled: loadedSettings.keepAwake);

    if (!mounted) return;
    setState(() {
      _settings = loadedSettings;
      _detectedSystemLocale = detectedLocale;
      _hydrated = true;
    });
  }

  @override
  void dispose() {
    if (_ownsCatalogRepository) {
      _catalogRepository.dispose();
    }
    super.dispose();
  }

  void _handleUpdateSettings(FrameSettings updated) {
    final keepAwakeChanged = updated.keepAwake != _settings.keepAwake;
    setState(() {
      _settings = updated;
    });
    unawaited(_tasteStore.saveSettings(updated));
    if (keepAwakeChanged) {
      unawaited(_webOSPlatform.enableKeepAwake(enabled: updated.keepAwake));
    }
  }

  Locale? get _effectiveLocale {
    final override = _settings.localeOverride;
    if (override != null && override.isNotEmpty) {
      return WebOSPlatform.parseLocaleTag(override);
    }
    return _detectedSystemLocale;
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
      home: _hydrated
          ? GalleryScreen(
              catalogRepository: _catalogRepository,
              tasteEngine: _tasteEngine,
              webOSPlatform: _webOSPlatform,
              settings: _settings,
              onUpdateSettings: _handleUpdateSettings,
              imageProviderBuilder:
                  widget.imageProviderBuilder ?? defaultImageProviderBuilder,
            )
          : const ColoredBox(color: CommonsTheme.canvasBackground),
    );
  }
}
