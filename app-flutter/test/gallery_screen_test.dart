import 'dart:async';
import 'dart:convert';
import 'dart:math';
import 'dart:ui' as ui
    show Codec, ImmutableBuffer, KeyData, KeyEventType, PointerDeviceKind;

import 'package:commons_frame/l10n/generated/app_localizations.dart';
import 'package:commons_frame/main.dart';
import 'package:commons_frame/models/artwork.dart';
import 'package:commons_frame/models/catalog.dart';
import 'package:commons_frame/models/frame_settings.dart';
import 'package:commons_frame/services/catalog_repository.dart';
import 'package:commons_frame/services/taste_engine.dart';
import 'package:commons_frame/services/taste_store.dart';
import 'package:commons_frame/services/webos_platform.dart';
import 'package:commons_frame/ui/artwork_frame.dart';
import 'package:commons_frame/ui/bottom_shelf.dart';
import 'package:commons_frame/ui/exit_dialog.dart';
import 'package:commons_frame/ui/gallery_screen.dart';
import 'package:commons_frame/ui/landscape_location_pill.dart';
import 'package:commons_frame/ui/museum_placard.dart';
import 'package:commons_frame/ui/theme.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:qr_flutter/qr_flutter.dart';

/// Valid 1x1 dark charcoal PNG bytes for deterministic offline widget testing.
final Uint8List _validPngBytes = Uint8List.fromList(<int>[
  137,
  80,
  78,
  71,
  13,
  10,
  26,
  10,
  0,
  0,
  0,
  13,
  73,
  72,
  68,
  82,
  0,
  0,
  0,
  1,
  0,
  0,
  0,
  1,
  8,
  6,
  0,
  0,
  0,
  31,
  21,
  196,
  137,
  0,
  0,
  0,
  13,
  73,
  68,
  65,
  84,
  120,
  156,
  99,
  80,
  80,
  80,
  248,
  15,
  0,
  2,
  36,
  1,
  96,
  251,
  160,
  90,
  138,
  0,
  0,
  0,
  0,
  73,
  69,
  78,
  68,
  174,
  66,
  96,
  130,
]);

/// Invalid bytes that cause Flutter's image decoder to invoke Image.errorBuilder.
final Uint8List _invalidImageBytes = Uint8List.fromList(<int>[1, 2, 3, 4, 5]);

class _FixedRandom implements Random {
  _FixedRandom({this.doubleValue = 0.9, this.intValue = 0});

  final double doubleValue;
  final int intValue;

  @override
  bool nextBool() => doubleValue >= 0.5;

  @override
  double nextDouble() => doubleValue;

  @override
  int nextInt(int max) => max <= 0 ? 0 : intValue % max;
}

class _FakeWebOSPlatform extends WebOSPlatform {
  int exitAppCalls = 0;

  @override
  Future<void> exitApp() async {
    exitAppCalls++;
  }
}

Artwork _makeArtwork({
  required String id,
  required String title,
  String artist = 'Albert Bierstadt',
  String year = '1868',
  String medium = 'Oil on canvas',
  String sourceInstitution = 'National Gallery of Art',
  String institutionSlug = 'nga',
  String license = 'CC0 1.0',
  List<String> categories = const <String>['landscapes'],
  List<String> tags = const <String>['mountains', 'valley'],
  String aspectClass = 'widescreen',
  int width = 1920,
  int height = 1080,
  String dominantHex = '#68745a',
  String mood = 'warm',
  Map<String, String>? depictedLocation = const <String, String>{
    'en': 'Yosemite Valley, California',
    'ko': '캘리포니아 요세미티 밸리',
  },
}) {
  return Artwork(
    id: id,
    title: title,
    artist: artist,
    year: year,
    medium: medium,
    sourceInstitution: sourceInstitution,
    institutionSlug: institutionSlug,
    license: license,
    attributionText: '$artist, $title ($year). $sourceInstitution, $license.',
    sourceUrl: 'https://example.org/works/$id',
    categories: categories,
    tags: tags,
    aspectClass: aspectClass,
    width: width,
    height: height,
    dominantHex: dominantHex,
    mood: mood,
    depictedLocation: depictedLocation,
    imageUrl: 'https://cdn.example.org/art/$id/display.webp',
    thumbUrl: 'https://cdn.example.org/art/$id/thumb.webp',
  );
}

Catalog _buildMixedCatalog() {
  return Catalog(
    version: 1,
    generatedAt: '2026-12-05T00:00:00Z',
    source: CatalogSource.cache,
    artworks: <Artwork>[
      _makeArtwork(
        id: 'land-yosemite',
        title: 'Among the Sierra Nevada',
        artist: 'Albert Bierstadt',
        sourceInstitution: 'National Gallery of Art',
        institutionSlug: 'nga',
        categories: const <String>['landscapes', 'national_parks'],
        tags: const <String>['sierra', 'mountains', 'yosemite'],
        aspectClass: 'widescreen',
        dominantHex: '#7d8a69',
        depictedLocation: const <String, String>{
          'en': 'Yosemite Valley, California',
          'ko': '캘리포니아 요세미티 밸리',
        },
      ),
      _makeArtwork(
        id: 'land-giverny',
        title: 'Water Lilies at Giverny',
        artist: 'Claude Monet',
        sourceInstitution: 'Art Institute of Chicago',
        institutionSlug: 'aic',
        categories: const <String>['landscapes', 'impressionism'],
        tags: const <String>['water-lilies', 'pond', 'giverny'],
        aspectClass: 'standard',
        width: 1600,
        height: 1200,
        dominantHex: '#4f6d7a',
        depictedLocation: const <String, String>{
          'en': 'Giverny, Normandy, France',
          'ko': '프랑스 노르망디 지베르니',
        },
      ),
      _makeArtwork(
        id: 'portrait-milkmaid',
        title: 'The Milkmaid',
        artist: 'Johannes Vermeer',
        sourceInstitution: 'Rijksmuseum',
        institutionSlug: 'rijksmuseum',
        categories: const <String>['dutch_masters', 'portraits'],
        tags: const <String>['vermeer', 'interior'],
        aspectClass: 'portrait',
        width: 1200,
        height: 1600,
        dominantHex: '#d4af37',
        depictedLocation: null,
      ),
      _makeArtwork(
        id: 'ukiyo-wave',
        title: 'The Great Wave',
        artist: 'Katsushika Hokusai',
        sourceInstitution: 'The Metropolitan Museum of Art',
        institutionSlug: 'met',
        categories: const <String>['ukiyo_e', 'seascapes'],
        tags: const <String>['wave', 'fuji', 'ocean'],
        aspectClass: 'standard',
        width: 1600,
        height: 1120,
        dominantHex: '#2c4c6b',
        depictedLocation: const <String, String>{
          'en': '   ',
        },
      ),
      _makeArtwork(
        id: 'extra-1',
        title: 'Nocturne in Black and Gold',
        artist: 'James McNeill Whistler',
        sourceInstitution: 'Cleveland Museum of Art',
        institutionSlug: 'cma',
        categories: const <String>['night_nocturnes'],
        tags: const <String>['night', 'fireworks'],
        aspectClass: 'portrait',
        width: 1200,
        height: 1600,
        dominantHex: '#1c2430',
        depictedLocation: null,
      ),
      _makeArtwork(
        id: 'extra-2',
        title: 'Water Lilies',
        artist: 'Odilon Redon',
        sourceInstitution: 'The Metropolitan Museum of Art',
        institutionSlug: 'met',
        categories: const <String>['botanical'],
        tags: const <String>['floral'],
        aspectClass: 'standard',
        width: 1600,
        height: 1200,
        dominantHex: '#3c5a4c',
        depictedLocation: null,
      ),
      _makeArtwork(
        id: 'extra-3',
        title: 'Grand Canyon Sunset',
        artist: 'Thomas Moran',
        sourceInstitution: 'U.S. National Park Service',
        institutionSlug: 'nps',
        categories: const <String>['national_parks'],
        tags: const <String>['canyon'],
        aspectClass: 'widescreen',
        dominantHex: '#7e4a32',
        depictedLocation: const <String, String>{
          'en': 'Grand Canyon, Arizona',
          'ko': '애리조나 그랜드 캐니언',
        },
      ),
      _makeArtwork(
        id: 'extra-4',
        title: 'Blue Ridge Mist',
        artist: 'Carol M. Highsmith',
        sourceInstitution: 'Library of Congress',
        institutionSlug: 'loc',
        categories: const <String>['skies_sunsets'],
        tags: const <String>['mist'],
        aspectClass: 'widescreen',
        dominantHex: '#435b73',
        depictedLocation: const <String, String>{
          'en': 'Blue Ridge Mountains, Virginia',
        },
      ),
    ],
  );
}

/// Serves [json] as the bundled starter catalog so widget tests boot from a
/// deterministic catalog through the real [CatalogRepository.loadInitial].
class _StarterCatalogBundle extends CachingAssetBundle {
  _StarterCatalogBundle(this.json);

  final String json;

  @override
  Future<ByteData> load(String key) async {
    final bytes = Uint8List.fromList(utf8.encode(json));
    return ByteData.view(bytes.buffer);
  }

  @override
  Future<String> loadString(String key, {bool cache = true}) async => json;
}

({
  InMemoryTasteStore store,
  CatalogRepository repo,
  TasteEngine engine,
  _FakeWebOSPlatform platform,
}) _createHarness({
  Catalog? catalog,
  FrameSettings initialSettings = const FrameSettings(),
  String cdnBaseUrl = '',
  http.Client? httpClient,
  TasteProfile? initialProfile,
  List<Artwork>? favoritesSnapshot,
  String? legacyCatalogJson,
}) {
  final effectiveCatalog = catalog ?? _buildMixedCatalog();
  final store = InMemoryTasteStore(
    initialSettings: initialSettings,
    initialProfile: initialProfile,
    initialFavoritesSnapshot: favoritesSnapshot,
    initialCatalogJson: legacyCatalogJson,
  );
  final repo = CatalogRepository(
    cdnBaseUrl: cdnBaseUrl,
    cacheStore: store,
    assetBundle: _StarterCatalogBundle(jsonEncode(effectiveCatalog.toJson())),
    httpClient:
        httpClient ?? MockClient((_) async => http.Response('unused', 500)),
  );
  final engine = TasteEngine(
    store: store,
    random: _FixedRandom(doubleValue: 0.9, intValue: 0),
  );
  final platform = _FakeWebOSPlatform();
  return (store: store, repo: repo, engine: engine, platform: platform);
}

void _configureTvViewport(WidgetTester tester) {
  tester.view.physicalSize = const Size(1920, 1080);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.reset);
}

Future<void> _pumpGallery(
  WidgetTester tester, {
  required CatalogRepository repo,
  required InMemoryTasteStore store,
  required TasteEngine engine,
  required _FakeWebOSPlatform platform,
  ImageProviderBuilder? imageProviderBuilder,
  Key? appKey,
}) async {
  await tester.pumpWidget(
    CommonsFrameApp(
      key: appKey,
      catalogRepository: repo,
      tasteStore: store,
      tasteEngine: engine,
      webOSPlatform: platform,
      imageProviderBuilder:
          imageProviderBuilder ?? (_) => MemoryImage(_validPngBytes),
    ),
  );
  await tester.pump();
  await tester.pump(const Duration(milliseconds: 50));
  for (var i = 0; i < 10; i++) {
    await tester
        .runAsync(() => Future<void>.delayed(const Duration(milliseconds: 20)));
    await tester.pump();
    await tester.pump();
    if (imageProviderBuilder != null) break;
    final rawImages = tester.widgetList<RawImage>(
      find.descendant(
        of: find.byType(ArtworkFrame),
        matching: find.byType(RawImage),
      ),
    );
    if (rawImages.isEmpty || rawImages.first.image != null) break;
  }
}

Future<void> _sendGoBack(WidgetTester tester) async {
  tester.binding.platformDispatcher.onKeyData?.call(
    ui.KeyData(
      type: ui.KeyEventType.down,
      physical: PhysicalKeyboardKey.browserBack.usbHidUsage,
      logical: LogicalKeyboardKey.goBack.keyId,
      timeStamp: Duration.zero,
      character: null,
      synthesized: true,
    ),
  );
  tester.binding.platformDispatcher.onKeyData?.call(
    ui.KeyData(
      type: ui.KeyEventType.up,
      physical: PhysicalKeyboardKey.browserBack.usbHidUsage,
      logical: LogicalKeyboardKey.goBack.keyId,
      timeStamp: Duration.zero,
      character: null,
      synthesized: true,
    ),
  );
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('CommonsFrame Gallery UI & 10-Foot Remote UX', () {
    testWidgets('New to You revisits history without treating seen work as new', (tester) async {
      _configureTvViewport(tester);
      final h = _createHarness(initialSettings: const FrameSettings(activeFeedId: 'new_to_you', rotationSeconds: 0));
      await _pumpGallery(tester, repo: h.repo, store: h.store, engine: h.engine, platform: h.platform);
      final first = tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork;
      expect(h.engine.hasSeen(first.id), isTrue);
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 1300));
      final second = tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork;
      expect(second.id, isNot(first.id));
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowLeft);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 1300));
      expect(tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id, first.id);
      expect(h.engine.hasSeen(first.id), isTrue);
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 1300));
      final next = tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork;
      expect(next.id, isNot(first.id));
      expect(next.id, isNot(second.id));
    });

    testWidgets('System Default follows a changed TV language', (tester) async {
      _configureTvViewport(tester);
      tester.binding.platformDispatcher.localesTestValue = [
        const Locale('en', 'US')
      ];
      addTearDown(tester.binding.platformDispatcher.clearLocalesTestValue);
      final h = _createHarness();
      await tester.pumpWidget(CommonsFrameApp(
        catalogRepository: h.repo,
        tasteStore: h.store,
        tasteEngine: h.engine,
        webOSPlatform: WebOSPlatform(),
        imageProviderBuilder: (_) => MemoryImage(_validPngBytes),
      ));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 50));
      expect(
          Localizations.localeOf(tester.element(find.byType(GalleryScreen)))
              .languageCode,
          'en');
      tester.binding.platformDispatcher.localesTestValue = [
        const Locale('ko', 'KR')
      ];
      await tester.pump();
      await tester.pump();
      expect(
          Localizations.localeOf(tester.element(find.byType(GalleryScreen)))
              .languageCode,
          'ko');
    });

    testWidgets('legacy keep-awake does not expose a screensaver bypass',
        (tester) async {
      _configureTvViewport(tester);
      final h = _createHarness(
          initialSettings: FrameSettings.fromJson({
        'keep_awake': true,
        'rotation_seconds': 300,
      }));
      await _pumpGallery(tester,
          repo: h.repo, store: h.store, engine: h.engine, platform: h.platform);
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowDown);
      await tester.pump();
      expect(find.text('OLED Keep-Awake'), findsNothing);
      expect(h.store.readSettingsSync().rotationSeconds, 300);
      expect(h.store.readSettingsSync().toJson().containsKey('keep_awake'),
          isFalse);
    });

    test(
        'platform exit uses the Flutter platform interface without a private app channel',
        () async {
      final privateCalls = <String>[];
      final platformCalls = <String>[];
      final messenger =
          TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
      const privateChannel = MethodChannel('org.commonsframe.tv/webos');
      messenger.setMockMethodCallHandler(privateChannel, (call) async {
        privateCalls.add(call.method);
        return null;
      });
      messenger.setMockMethodCallHandler(SystemChannels.platform, (call) async {
        platformCalls.add(call.method);
        return null;
      });
      addTearDown(() {
        messenger.setMockMethodCallHandler(privateChannel, null);
        messenger.setMockMethodCallHandler(SystemChannels.platform, null);
      });
      await WebOSPlatform().exitApp();
      expect(privateCalls, isEmpty);
      expect(platformCalls, contains('SystemNavigator.pop'));
    });

    testWidgets('launches_straight_into_artwork_with_no_login',
        (WidgetTester tester) async {
      _configureTvViewport(tester);
      final h = _createHarness();

      await _pumpGallery(
        tester,
        repo: h.repo,
        store: h.store,
        engine: h.engine,
        platform: h.platform,
      );

      // Straight-to-art: zero login/sign-in prompts, ArtworkFrame + Pill visible.
      expect(find.textContaining('Sign in'), findsNothing);
      expect(find.textContaining('Log in'), findsNothing);
      expect(find.byType(ArtworkFrame), findsOneWidget);
      expect(find.byType(LandscapeLocationPill), findsOneWidget);
      expect(find.text('Yosemite Valley, California'), findsOneWidget);

      // Multi-hour 4K OLED TV imageCache safety caps are enforced.
      expect(PaintingBinding.instance.imageCache.maximumSize, equals(20));
      expect(
        PaintingBinding.instance.imageCache.maximumSizeBytes,
        equals(128 << 20),
      );

      // Dark Gallery Mat computes low-luminance OLED-safe tint (HSL L <= 0.10).
      final matColor = computeDarkGalleryMatColor('#ffffff');
      expect(HSLColor.fromColor(matColor).lightness, lessThanOrEqualTo(0.10));
    });

    testWidgets('location_pill_alternates_corners_and_hides_for_non_landscapes',
        (WidgetTester tester) async {
      _configureTvViewport(tester);
      final h = _createHarness();

      await _pumpGallery(
        tester,
        repo: h.repo,
        store: h.store,
        engine: h.engine,
        platform: h.platform,
      );

      // Artwork 1 (Yosemite): corner 0 -> bottomLeft
      expect(find.byType(LandscapeLocationPill), findsOneWidget);
      expect(find.text('Yosemite Valley, California'), findsOneWidget);
      final align1 = tester.widget<Align>(
        find.descendant(
          of: find.byType(LandscapeLocationPill),
          matching: find.byType(Align),
        ),
      );
      expect(align1.alignment, equals(Alignment.bottomLeft));

      // Wait past 12s fast-skip threshold so shared tags are not penalized,
      // then press Right -> Artwork 2 (Giverny): corner 1 -> bottomRight
      await tester.pump(const Duration(seconds: 13));
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 50));

      expect(find.byType(LandscapeLocationPill), findsOneWidget);
      expect(find.text('Giverny, Normandy, France'), findsOneWidget);
      final align2 = tester.widget<Align>(
        find.descendant(
          of: find.byType(LandscapeLocationPill),
          matching: find.byType(Align),
        ),
      );
      expect(align2.alignment, equals(Alignment.bottomRight));

      // Press Right -> Artwork 3 (The Milkmaid, depictedLocation == null): zero pill
      await tester.pump(const Duration(seconds: 13));
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 50));

      final frame3 = tester.widget<ArtworkFrame>(find.byType(ArtworkFrame));
      expect(frame3.artwork.id, equals('portrait-milkmaid'));
      expect(find.byType(LandscapeLocationPill), findsNothing);

      // Press Right -> Artwork 4 (whitespace-only depictedLocation): zero pill
      await tester.pump(const Duration(seconds: 13));
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 50));

      final frame4 = tester.widget<ArtworkFrame>(find.byType(ArtworkFrame));
      expect(frame4.artwork.id, equals('ukiyo-wave'));
      expect(find.byType(LandscapeLocationPill), findsNothing);
    });

    testWidgets(
        'remote_ok_toggles_museum_placard_with_cc0_badge_and_hide_action',
        (WidgetTester tester) async {
      _configureTvViewport(tester);
      final h = _createHarness();

      await _pumpGallery(
        tester,
        repo: h.repo,
        store: h.store,
        engine: h.engine,
        platform: h.platform,
      );

      final initialFrame =
          tester.widget<ArtworkFrame>(find.byType(ArtworkFrame));
      final firstArtwork = initialFrame.artwork;

      // Press Up to Favorite/Like on bare canvas
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowUp);
      await tester.pump();
      expect(h.engine.isFavorite(firstArtwork.id), isTrue);
      expect(find.text('Saved to Favorites'), findsOneWidget);

      // Press OK/Enter to open Museum Placard
      await tester.sendKeyEvent(LogicalKeyboardKey.enter);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));

      expect(find.byType(MuseumPlacard), findsOneWidget);
      expect(find.text(firstArtwork.title), findsOneWidget);
      expect(find.text(firstArtwork.sourceInstitution), findsOneWidget);
      expect(find.text('CC0 Public Domain'), findsOneWidget);
      expect(find.byType(QrImageView), findsOneWidget);
      expect(find.text('Less like this'), findsOneWidget);

      // Tap "Less like this" -> hides artwork, closes placard, advances immediately
      await tester.tap(find.text('Less like this'));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));

      expect(h.engine.isHidden(firstArtwork.id), isTrue);
      expect(h.engine.isFavorite(firstArtwork.id), isFalse);
      expect(find.byType(MuseumPlacard), findsNothing);

      final nextFrame = tester.widget<ArtworkFrame>(find.byType(ArtworkFrame));
      expect(nextFrame.artwork.id, isNot(equals(firstArtwork.id)));
    });

    testWidgets('remote_down_opens_shelf_with_16_categories_and_korean_switch',
        (WidgetTester tester) async {
      _configureTvViewport(tester);
      final h = _createHarness();

      await _pumpGallery(
        tester,
        repo: h.repo,
        store: h.store,
        engine: h.engine,
        platform: h.platform,
      );

      // Press ArrowDown to open Bottom Shelf
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowDown);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));

      expect(find.byType(BottomShelf), findsOneWidget);

      // Smart feeds present
      expect(find.text('For You'), findsOneWidget);
      expect(find.text('Favorites'), findsOneWidget);
      expect(find.text('New to You'), findsOneWidget);

      // All 22 categories rendered
      final expectedCategoryLabels = <String>[
        'Landscapes',
        'National Parks & Wild Nature',
        'Seascapes & Oceans',
        'Skies, Clouds & Sunsets',
        'Night & Nocturnes',
        'Impressionism',
        'Japanese Woodblock Prints (Ukiyo-e)',
        'East Asian Ink & Scrolls',
        'South Asian & Indian Art',
        'Islamic, Persian & Ottoman Art',
        'Latin American Art',
        'African & Oceanic Art',
        'Dutch & Flemish Masters',
        'Renaissance & Classical',
        'Architecture & Historic Cities',
        'Botanical & Floral',
        'Animals & Wildlife',
        'Still Life',
        'Abstract, Modern & Geometric',
        'Portraits & Figures',
        'Space & Cosmos',
        'Photography',
      ];
      expect(expectedCategoryLabels.length,
          equals(Artwork.validCategorySlugs.length));
      for (final label in expectedCategoryLabels) {
        expect(find.text(label), findsOneWidget);
      }

      // Global & core institutions rendered
      for (final inst in <String>[
        'National Palace Museum (Taipei)',
        'National Museum of Korea',
        'National Museum, New Delhi',
        'Museo Nacional de Arte (Mexico)',
        'Auckland Art Gallery & Te Papa (NZ)',
        'SMK — National Gallery of Denmark',
        'The Metropolitan Museum of Art',
        'Art Institute of Chicago',
        'Cleveland Museum of Art',
        'National Gallery of Art',
        'Rijksmuseum',
        'U.S. National Park Service',
        'Library of Congress',
      ]) {
        expect(find.text(inst), findsOneWidget);
      }

      // Scroll to and tap Korean language chip ('한국어')
      await tester.ensureVisible(find.text('한국어'));
      await tester.tap(find.text('한국어'));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));

      // Shelf UI switches immediately to Korean
      expect(find.text('추천 작품'), findsOneWidget);
      expect(find.text('카테고리'), findsOneWidget);
      expect(find.text('여러 카테고리를 함께 선택할 수 있습니다'), findsOneWidget);
      expect(find.text('미술관 및 아카이브'), findsOneWidget);
      expect(find.text('액자 설정'), findsOneWidget);

      // Close shelf and verify landscape location pill updates to Korean
      await tester.sendKeyEvent(LogicalKeyboardKey.escape);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));

      expect(find.byType(BottomShelf), findsNothing);
      expect(find.text('캘리포니아 요세미티 밸리'), findsOneWidget);
    });

    testWidgets('unsupported_system_locale_falls_back_to_english',
        (WidgetTester tester) async {
      _configureTvViewport(tester);
      tester.binding.platformDispatcher.localesTestValue = [
        const Locale('eo')
      ];
      addTearDown(tester.binding.platformDispatcher.clearLocalesTestValue);
      final h = _createHarness();

      await _pumpGallery(
        tester,
        repo: h.repo,
        store: h.store,
        engine: h.engine,
        platform: h.platform,
      );

      // Unsupported system locale (eo) resolves cleanly to English UI & English location
      expect(find.text('Yosemite Valley, California'), findsOneWidget);
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowDown);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));
      expect(find.text('For You'), findsOneWidget);
      expect(find.text('Frame Settings'), findsOneWidget);

      // Direct unit check on localeResolutionCallback helper across supported and unsupported locales
      expect(
        resolveSupportedLocale(
          const Locale('xx', 'ZZ'),
          AppLocalizations.supportedLocales,
        ),
        equals(const Locale('en')),
      );
      expect(
        resolveSupportedLocale(
          const Locale('eo'),
          AppLocalizations.supportedLocales,
        ),
        equals(const Locale('en')),
      );
      expect(
        resolveSupportedLocale(
          const Locale('de', 'DE'),
          AppLocalizations.supportedLocales,
        ),
        equals(const Locale('de')),
      );
      expect(
        resolveSupportedLocale(
          const Locale('fr', 'FR'),
          AppLocalizations.supportedLocales,
        ),
        equals(const Locale('fr')),
      );
      expect(
        resolveSupportedLocale(
          const Locale('ko', 'KR'),
          AppLocalizations.supportedLocales,
        ),
        equals(const Locale('ko')),
      );
    });

    test('resolveSupportedLocale handles zh_HK -> zh_TW, iw_IL -> he, and aliases', () {
      const full75Sample = <Locale>[
        Locale('en'),
        Locale('ko'),
        Locale('zh'),
        Locale('zh', 'TW'),
        Locale('he'),
        Locale('id'),
        Locale('nb'),
        Locale('fil'),
        Locale('ro'),
        Locale('hr'),
        Locale('sr'),
        Locale('sv'),
        Locale('pl'),
        Locale('ar'),
      ];

      expect(
        resolveSupportedLocale(const Locale('zh', 'HK'), full75Sample),
        equals(const Locale('zh', 'TW')),
      );
      expect(
        resolveSupportedLocale(const Locale('zh', 'MO'), full75Sample),
        equals(const Locale('zh', 'TW')),
      );
      expect(
        resolveSupportedLocale(const Locale('zh', 'TW'), full75Sample),
        equals(const Locale('zh', 'TW')),
      );
      expect(
        resolveSupportedLocale(
          const Locale.fromSubtags(languageCode: 'zh', scriptCode: 'Hant'),
          full75Sample,
        ),
        equals(const Locale('zh', 'TW')),
      );
      expect(
        resolveSupportedLocale(const Locale('zh', 'CN'), full75Sample),
        equals(const Locale('zh')),
      );
      expect(
        resolveSupportedLocale(
          const Locale.fromSubtags(languageCode: 'zh', scriptCode: 'Hans'),
          full75Sample,
        ),
        equals(const Locale('zh')),
      );
      expect(
        resolveSupportedLocale(const Locale('iw', 'IL'), full75Sample),
        equals(const Locale('he')),
      );
      expect(
        resolveSupportedLocale(const Locale('in', 'ID'), full75Sample),
        equals(const Locale('id')),
      );
      expect(
        resolveSupportedLocale(const Locale('no', 'NO'), full75Sample),
        equals(const Locale('nb')),
      );
      expect(
        resolveSupportedLocale(const Locale('nn', 'NO'), full75Sample),
        equals(const Locale('nb')),
      );
      expect(
        resolveSupportedLocale(const Locale('tl', 'PH'), full75Sample),
        equals(const Locale('fil')),
      );
      expect(
        resolveSupportedLocale(const Locale('mo', 'MD'), full75Sample),
        equals(const Locale('ro')),
      );
      expect(
        resolveSupportedLocale(const Locale('sh', 'HR'), full75Sample),
        equals(const Locale('hr')),
      );
      expect(
        resolveSupportedLocale(
          const Locale.fromSubtags(
            languageCode: 'sr',
            scriptCode: 'Latn',
            countryCode: 'RS',
          ),
          full75Sample,
        ),
        equals(const Locale('sr')),
      );
      expect(
        resolveSupportedLocale(const Locale('sv', 'SE'), full75Sample),
        equals(const Locale('sv')),
      );
      expect(
        resolveSupportedLocale(const Locale('pl', 'PL'), full75Sample),
        equals(const Locale('pl')),
      );
      expect(
        resolveSupportedLocale(const Locale('eo'), full75Sample),
        equals(const Locale('en')),
      );
      expect(
        resolveSupportedLocale(const Locale('xx', 'ZZ'), full75Sample),
        equals(const Locale('en')),
      );
    });

    testWidgets('remote_back_closes_overlays_before_exit_dialog',
        (WidgetTester tester) async {
      _configureTvViewport(tester);
      final h = _createHarness();

      await _pumpGallery(
        tester,
        repo: h.repo,
        store: h.store,
        engine: h.engine,
        platform: h.platform,
      );

      // 1. Open Placard -> Escape closes Placard without ExitDialog
      await tester.sendKeyEvent(LogicalKeyboardKey.enter);
      await tester.pump();
      expect(find.byType(MuseumPlacard), findsOneWidget);

      await tester.sendKeyEvent(LogicalKeyboardKey.escape);
      await tester.pump();
      expect(find.byType(MuseumPlacard), findsNothing);
      expect(find.byType(ExitDialog), findsNothing);

      // 2. Open Bottom Shelf -> GoBack closes Bottom Shelf without ExitDialog
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowDown);
      await tester.pump();
      expect(find.byType(BottomShelf), findsOneWidget);

      await _sendGoBack(tester);
      await tester.pump();
      expect(find.byType(BottomShelf), findsNothing);
      expect(find.byType(ExitDialog), findsNothing);

      // 3. Bare canvas -> GoBack opens LG-required ExitDialog
      await _sendGoBack(tester);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));

      expect(find.byType(ExitDialog), findsOneWidget);
      expect(find.text('Exit Art Commons TV?'), findsOneWidget);
      expect(h.platform.exitAppCalls, equals(0));

      // Cancel keeps viewing
      await tester.tap(find.text('Keep Viewing'));
      await tester.pump();
      expect(find.byType(ExitDialog), findsNothing);
      expect(h.platform.exitAppCalls, equals(0));

      // Re-open with Escape and confirm Exit invokes WebOSPlatform.exitApp()
      await tester.sendKeyEvent(LogicalKeyboardKey.escape);
      await tester.pump();
      expect(find.byType(ExitDialog), findsOneWidget);

      await tester.tap(find.text('Exit'));
      await tester.pump();
      expect(h.platform.exitAppCalls, equals(1));
    });

    testWidgets(
        'rapid_next_does_not_stack_timers_and_all_hidden_shows_calm_empty_state',
        (WidgetTester tester) async {
      _configureTvViewport(tester);
      final h = _createHarness(
        initialSettings: const FrameSettings(
          rotationSeconds: 90,
          activeFeedId: 'cat:ukiyo_e',
        ),
      );

      // Start on cat:ukiyo_e (1 item) or let's build a 4-item landscapes catalog
      final catCatalog = Catalog(
        version: 1,
        generatedAt: '2026-12-05T00:00:00Z',
        source: CatalogSource.cache,
        artworks: <Artwork>[
          _makeArtwork(id: 'art-1', title: 'One', artist: 'A1'),
          _makeArtwork(id: 'art-2', title: 'Two', artist: 'A2'),
          _makeArtwork(id: 'art-3', title: 'Three', artist: 'A3'),
          _makeArtwork(id: 'art-4', title: 'Four', artist: 'A4'),
        ],
      );
      final h2 = _createHarness(
        catalog: catCatalog,
        initialSettings: const FrameSettings(
          rotationSeconds: 90,
          activeFeedId: 'for_you',
        ),
      );

      await _pumpGallery(
        tester,
        repo: h2.repo,
        store: h2.store,
        engine: h2.engine,
        platform: h2.platform,
      );

      final firstId =
          tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id;

      // Rapidly press Right 5 times in < 1 second
      final shownOrder = <String>[firstId];
      for (var i = 0; i < 5; i++) {
        await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
        await tester.pump(const Duration(milliseconds: 100));
        shownOrder.add(
          tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id,
        );
      }

      // Back-history stack returns cleanly to previous artwork on ArrowLeft
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowLeft);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 50));
      final afterLeftId =
          tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id;
      expect(afterLeftId, equals(shownOrder[shownOrder.length - 2]));

      // At 89s, single timer has NOT fired yet (if stacked timers existed, earlier ones would fire!)
      await tester.pump(const Duration(seconds: 89));
      expect(
        tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id,
        equals(afterLeftId),
      );

      // Crossing 90s fires exactly once and advances
      await tester.pump(const Duration(seconds: 2));
      await tester.pump(const Duration(milliseconds: 50));
      final afterRotateId =
          tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id;
      expect(afterRotateId, isNot(equals(afterLeftId)));

      // Switch to a 1-item category ('cat:ukiyo_e' from mixed catalog or test category)
      // Use mixed catalog where 'ukiyo_e' has 1 artwork ('ukiyo-wave')
      // Actually hide all 4 works in current catalog via placard on 'cat:landscapes'
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowDown);
      await tester.pump();
      await tester.ensureVisible(find.text('Landscapes'));
      await tester.tap(find.text('Landscapes'));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 50));

      // Close shelf
      await tester.sendKeyEvent(LogicalKeyboardKey.escape);
      await tester.pump();

      // Hide all 4 artworks in 'cat:landscapes'
      for (var i = 0; i < 4; i++) {
        await tester.sendKeyEvent(LogicalKeyboardKey.enter);
        await tester.pump();
        expect(find.byType(MuseumPlacard), findsOneWidget);
        await tester.tap(find.text('Less like this'));
        await tester.pump();
        await tester.pump(const Duration(milliseconds: 50));
      }

      // Calm empty state shown with "Back to For You"
      expect(find.text('Nothing Left in This View'), findsOneWidget);
      expect(find.text('Back to For You'), findsOneWidget);
      expect(find.text('Reset Taste Profile'), findsOneWidget);

      // Tapping "Reset Taste Profile" or "Back to For You" restores calm viewing
      // Here let's verify "Back to For You" updates feed (after un-hiding or if mixed)
      // Since all 4 were hidden globally, tap "Reset Taste Profile" or switch feed:
      // Let's also verify "Back to For You" switches activeFeedId to 'for_you'
      await tester.tap(find.text('Back to For You'));
      await tester.pump();
      expect(h2.store.readSettingsSync().activeFeedId, equals('for_you'));

      // Now Reset Taste Profile restores artworks cleanly
      await tester.tap(find.text('Reset Taste Profile'));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 50));
      expect(find.byType(ArtworkFrame), findsOneWidget);

      // Keep h referenced to avoid unused warning if needed
      expect(h.engine.favoriteIds, isEmpty);
    });

    testWidgets(
        'broken_image_silently_advances_without_skip_penalty_and_caps_loop',
        (WidgetTester tester) async {
      _configureTvViewport(tester);
      final cat = Catalog(
        version: 1,
        generatedAt: '2026-12-05T00:00:00Z',
        source: CatalogSource.cache,
        artworks: <Artwork>[
          _makeArtwork(
            id: 'broken-1',
            title: 'Broken One',
            tags: const <String>['broken_tag'],
          ),
          _makeArtwork(
            id: 'healthy-2',
            title: 'Healthy Two',
            tags: const <String>['healthy_tag'],
          ),
        ],
      );
      final h = _createHarness(catalog: cat);

      await _pumpGallery(
        tester,
        repo: h.repo,
        store: h.store,
        engine: h.engine,
        platform: h.platform,
        imageProviderBuilder: (art) => MemoryImage(
          art.id == 'broken-1' ? _invalidImageBytes : _validPngBytes,
        ),
      );

      // Allow async image decode failure & post-frame silent advance
      await tester.pump(const Duration(milliseconds: 100));
      await tester.pump(const Duration(milliseconds: 100));

      final currentFrame =
          tester.widget<ArtworkFrame>(find.byType(ArtworkFrame));
      expect(currentFrame.artwork.id, equals('healthy-2'));

      // Crucial: NO skip penalty recorded on broken-1!
      expect(h.engine.tagScore('broken_tag'), equals(0.0));

      // All-broken catalog must cap auto-advances at catalog.length (zero infinite loop)
      var buildCalls = 0;
      final hAllBroken = _createHarness(catalog: cat);
      await _pumpGallery(
        tester,
        repo: hAllBroken.repo,
        store: hAllBroken.store,
        engine: hAllBroken.engine,
        platform: hAllBroken.platform,
        imageProviderBuilder: (_) {
          buildCalls++;
          return MemoryImage(_invalidImageBytes);
        },
      );
      await tester.pump(const Duration(milliseconds: 200));
      await tester.pump(const Duration(milliseconds: 200));
      await tester.pump(const Duration(milliseconds: 200));

      expect(buildCalls, lessThanOrEqualTo(cat.artworks.length * 4));
      expect(hAllBroken.engine.tagScore('broken_tag'), equals(0.0));
      expect(hAllBroken.engine.tagScore('healthy_tag'), equals(0.0));
    });

    testWidgets('pointer_hover_reveals_controls_and_autohides_after_4s',
        (WidgetTester tester) async {
      _configureTvViewport(tester);
      final h = _createHarness();

      await _pumpGallery(
        tester,
        repo: h.repo,
        store: h.store,
        engine: h.engine,
        platform: h.platform,
      );

      // Initially hidden
      expect(find.byKey(const Key('hover_controls')), findsNothing);

      // Move Magic Remote pointer over the gallery canvas
      final gesture =
          await tester.createGesture(kind: ui.PointerDeviceKind.mouse);
      await gesture.addPointer(location: Offset.zero);
      addTearDown(gesture.removePointer);
      await tester.pump();
      await gesture.moveTo(const Offset(500, 400));
      await tester.pump();

      expect(find.byKey(const Key('hover_controls')), findsOneWidget);
      expect(find.byTooltip('Previous'), findsOneWidget);
      expect(find.byTooltip('Next'), findsOneWidget);

      // Stillness for 4 seconds hides the controls
      await tester.pump(const Duration(seconds: 4));
      await tester.pump(const Duration(milliseconds: 300));
      expect(find.byKey(const Key('hover_controls')), findsNothing);
    });

    testWidgets('dwell_and_fast_skip_record_exact_taste_signals',
        (WidgetTester tester) async {
      _configureTvViewport(tester);
      final cat = Catalog(
        version: 1,
        generatedAt: '2026-12-05T00:00:00Z',
        source: CatalogSource.cache,
        artworks: <Artwork>[
          _makeArtwork(
            id: 'art-dwell',
            title: 'Dwell Work',
            tags: const <String>['dwell_tag'],
          ),
          _makeArtwork(
            id: 'art-skip',
            title: 'Skip Work',
            tags: const <String>['skip_tag'],
          ),
        ],
      );
      final h = _createHarness(
        catalog: cat,
        initialSettings: const FrameSettings(rotationSeconds: 60),
      );

      await _pumpGallery(
        tester,
        repo: h.repo,
        store: h.store,
        engine: h.engine,
        platform: h.platform,
      );

      expect(
        tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id,
        equals('art-dwell'),
      );

      // 75% of 60s = 45s -> records passive dwell (+0.25)
      await tester.pump(const Duration(seconds: 46));
      expect(
        h.engine.tagScore('dwell_tag'),
        closeTo(TasteEngine.dwellDelta, 1e-9),
      );

      // Auto-rotates at 60s to art-skip
      await tester.pump(const Duration(seconds: 15));
      await tester.pump(const Duration(milliseconds: 50));
      expect(
        tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id,
        equals('art-skip'),
      );

      // Manual Next within 12s records skip (-0.4)
      await tester.pump(const Duration(seconds: 3));
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
      await tester.pump();
      expect(
        h.engine.tagScore('skip_tag'),
        closeTo(TasteEngine.skipDelta, 1e-9),
      );
    });

    testWidgets('location_pill_respects_fade15s_and_off_modes',
        (WidgetTester tester) async {
      _configureTvViewport(tester);
      final h = _createHarness(
        initialSettings: const FrameSettings(
          locationPillMode: LocationPillMode.fade15s,
        ),
      );

      await _pumpGallery(
        tester,
        repo: h.repo,
        store: h.store,
        engine: h.engine,
        platform: h.platform,
      );

      // Initially opacity 1.0
      final opacityBefore = tester.widget<AnimatedOpacity>(
        find.descendant(
          of: find.byType(LandscapeLocationPill),
          matching: find.byType(AnimatedOpacity),
        ),
      );
      expect(opacityBefore.opacity, equals(1.0));

      // After 15s, fades to 0.0
      await tester.pump(const Duration(seconds: 15));
      await tester.pump(const Duration(milliseconds: 100));
      final opacityAfter = tester.widget<AnimatedOpacity>(
        find.descendant(
          of: find.byType(LandscapeLocationPill),
          matching: find.byType(AnimatedOpacity),
        ),
      );
      expect(opacityAfter.opacity, equals(0.0));

      // Switch Location Pill to Off via Bottom Shelf
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowDown);
      await tester.pump();
      await tester.ensureVisible(find.text('Off'));
      await tester.tap(find.text('Off'));
      await tester.pump();
      await tester.sendKeyEvent(LogicalKeyboardKey.escape);
      await tester.pump();
      expect(find.byType(LandscapeLocationPill), findsNothing);
    });

    testWidgets('framing_applies_oled_dark_mat_warm_linen_and_full_bleed',
        (WidgetTester tester) async {
      _configureTvViewport(tester);
      final portraitOnly = Catalog(
        version: 1,
        generatedAt: '2026-12-05T00:00:00Z',
        source: CatalogSource.cache,
        artworks: <Artwork>[
          _makeArtwork(
            id: 'portrait-test',
            title: 'Portrait Work',
            aspectClass: 'portrait',
            width: 1200,
            height: 1600,
            dominantHex: '#c87032',
            depictedLocation: null,
          ),
        ],
      );
      final h = _createHarness(catalog: portraitOnly);

      await _pumpGallery(
        tester,
        repo: h.repo,
        store: h.store,
        engine: h.engine,
        platform: h.platform,
      );

      // Default darkGallery mat uses darkened dominant color (HSL L <= 0.10).
      final darkMatColors = tester
          .widgetList<ColoredBox>(
            find.descendant(
              of: find.byType(ArtworkFrame),
              matching: find.byType(ColoredBox),
            ),
          )
          .map((c) => c.color)
          .where((c) => c != CommonsTheme.canvasBackground)
          .toList();
      expect(darkMatColors, isNotEmpty);
      expect(
        HSLColor.fromColor(darkMatColors.first).lightness,
        lessThanOrEqualTo(0.10),
      );

      // Switch to Warm Linen Mat via Bottom Shelf.
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowDown);
      await tester.pump();
      await tester.ensureVisible(find.text('Warm Linen Mat'));
      await tester.tap(find.text('Warm Linen Mat'));
      await tester.pump();
      expect(
        h.store.readSettingsSync().matStyle,
        equals(MatStyle.warmLinen),
      );
      await tester.sendKeyEvent(LogicalKeyboardKey.escape);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 650));

      final linenColors = tester
          .widgetList<ColoredBox>(
            find.descendant(
              of: find.byType(ArtworkFrame),
              matching: find.byType(ColoredBox),
            ),
          )
          .map((c) => c.color)
          .where((color) => color == CommonsTheme.warmLinenMat)
          .toList();
      expect(linenColors, isNotEmpty);

      // Switch to Fill Screen (fullBleed).
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowDown);
      await tester.pump();
      await tester.ensureVisible(find.text('Fill Screen'));
      await tester.tap(find.text('Fill Screen'));
      await tester.pump();
      expect(
        h.store.readSettingsSync().matStyle,
        equals(MatStyle.fullBleed),
      );
    });

    test('webos_platform_locale_parsing', () {
      expect(WebOSPlatform.parseLocaleTag('ko-KR'),
          equals(const Locale('ko', 'KR')));
      expect(WebOSPlatform.parseLocaleTag('en_US'),
          equals(const Locale('en', 'US')));
      expect(WebOSPlatform.parseLocaleTag('fr'), equals(const Locale('fr')));
      expect(WebOSPlatform.parseLocaleTag('  '), isNull);
      expect(WebOSPlatform.parseLocaleTag(null), isNull);
    });

    testWidgets(
        'dpad_navigation_and_activation_works_inside_placard_shelf_and_exit_dialog',
        (WidgetTester tester) async {
      _configureTvViewport(tester);
      final h = _createHarness();

      await _pumpGallery(
        tester,
        repo: h.repo,
        store: h.store,
        engine: h.engine,
        platform: h.platform,
      );

      final firstArtwork =
          tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork;

      // 1. MuseumPlacard: Enter opens placard (Close focused) -> ArrowUp
      // traverses to Add to Favorites; Enter activates Favorite; ArrowDown
      // traverses to Less like this; GameButtonA activates Less like this.
      await tester.sendKeyEvent(LogicalKeyboardKey.enter);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));
      expect(find.byType(MuseumPlacard), findsOneWidget);

      await tester.sendKeyEvent(LogicalKeyboardKey.arrowUp);
      await tester.pump();
      await tester.sendKeyEvent(LogicalKeyboardKey.enter);
      await tester.pump();

      expect(h.engine.isFavorite(firstArtwork.id), isTrue);
      expect(find.text('In Favorites'), findsOneWidget);

      // ArrowDown returns via directional history to Close, then ArrowLeft
      // moves to Less like this, and GameButtonA activates it.
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowDown);
      await tester.pump();
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowLeft);
      await tester.pump();
      await tester.sendKeyEvent(LogicalKeyboardKey.gameButtonA);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));

      expect(h.engine.isHidden(firstArtwork.id), isTrue);
      expect(find.byType(MuseumPlacard), findsNothing);

      // 2. BottomShelf: ArrowDown opens shelf -> ArrowRight navigates to
      // Favorites -> ArrowRight to New to You -> ArrowDown to National Parks
      // & Wild Nature -> Select key activates cat:national_parks feed.
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowDown);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));
      expect(find.byType(BottomShelf), findsOneWidget);

      await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
      await tester.pump();
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
      await tester.pump();
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowDown);
      await tester.pump();
      await tester.sendKeyEvent(LogicalKeyboardKey.select);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 50));

      expect(
        h.store.readSettingsSync().activeFeedId,
        equals('cat:national_parks'),
      );

      // Close shelf via Escape.
      await tester.sendKeyEvent(LogicalKeyboardKey.escape);
      await tester.pump();
      expect(find.byType(BottomShelf), findsNothing);

      // 3. ExitDialog: Escape opens dialog (Keep Viewing focused) ->
      // ArrowRight focuses Exit -> Enter confirms exitApp().
      await tester.sendKeyEvent(LogicalKeyboardKey.escape);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));
      expect(find.byType(ExitDialog), findsOneWidget);
      expect(h.platform.exitAppCalls, equals(0));

      await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
      await tester.pump();
      await tester.sendKeyEvent(LogicalKeyboardKey.enter);
      await tester.pump();
      expect(h.platform.exitAppCalls, equals(1));
    });

    testWidgets(
        'restores_tv_remote_focus_after_recovering_from_empty_feed_view',
        (WidgetTester tester) async {
      _configureTvViewport(tester);
      // Start on cat:landscapes (2 works: land-yosemite, land-giverny) while
      // mixed catalog has 6 other works in for_you.
      final h = _createHarness(
        initialSettings: const FrameSettings(
          activeFeedId: 'cat:landscapes',
        ),
      );

      await _pumpGallery(
        tester,
        repo: h.repo,
        store: h.store,
        engine: h.engine,
        platform: h.platform,
      );

      // Hide both landscape artworks using D-pad navigation inside MuseumPlacard.
      for (var i = 0; i < 2; i++) {
        await tester.sendKeyEvent(LogicalKeyboardKey.enter);
        await tester.pump();
        expect(find.byType(MuseumPlacard), findsOneWidget);
        await tester.sendKeyEvent(LogicalKeyboardKey.arrowLeft);
        await tester.pump();
        await tester.sendKeyEvent(LogicalKeyboardKey.enter);
        await tester.pump();
        await tester.pump(const Duration(milliseconds: 50));
      }

      expect(find.text('Nothing Left in This View'), findsOneWidget);
      expect(find.text('Back to For You'), findsOneWidget);

      // Activate focused "Back to For You" chip via D-pad Enter (not tap).
      await tester.sendKeyEvent(LogicalKeyboardKey.enter);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 50));

      expect(find.byType(ArtworkFrame), findsOneWidget);
      expect(h.store.readSettingsSync().activeFeedId, equals('for_you'));

      // Verify remote keys work immediately after recovering from _EmptyFeedView!
      final recoveredId =
          tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id;
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 50));
      final nextId =
          tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id;
      expect(nextId, isNot(equals(recoveredId)));

      await tester.sendKeyEvent(LogicalKeyboardKey.arrowDown);
      await tester.pump();
      expect(find.byType(BottomShelf), findsOneWidget);
    });

    testWidgets(
        'restores_tv_remote_focus_after_resetting_taste_from_empty_feed_view',
        (WidgetTester tester) async {
      _configureTvViewport(tester);
      final singleCat = Catalog(
        version: 1,
        generatedAt: '2026-12-05T00:00:00Z',
        source: CatalogSource.cache,
        artworks: <Artwork>[
          _makeArtwork(id: 'solo-1', title: 'Solo One', artist: 'Artist 1'),
          _makeArtwork(id: 'solo-2', title: 'Solo Two', artist: 'Artist 2'),
        ],
      );
      final hReset = _createHarness(catalog: singleCat);
      await _pumpGallery(
        tester,
        repo: hReset.repo,
        store: hReset.store,
        engine: hReset.engine,
        platform: hReset.platform,
      );
      for (var i = 0; i < 2; i++) {
        await tester.sendKeyEvent(LogicalKeyboardKey.enter);
        await tester.pump();
        await tester.sendKeyEvent(LogicalKeyboardKey.arrowLeft);
        await tester.pump();
        await tester.sendKeyEvent(LogicalKeyboardKey.enter);
        await tester.pump();
        await tester.pump(const Duration(milliseconds: 50));
      }
      expect(find.text('Reset Taste Profile'), findsOneWidget);
      await tester.sendKeyEvent(LogicalKeyboardKey.enter);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 50));

      expect(find.byType(ArtworkFrame), findsOneWidget);
      final resetId =
          tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id;
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 50));
      expect(
        tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id,
        isNot(equals(resetId)),
      );
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowDown);
      await tester.pump();
      expect(find.byType(BottomShelf), findsOneWidget);
    });

    testWidgets(
        'all_images_failed_clears_location_pill_shows_offline_card_and_retry_recovers',
        (WidgetTester tester) async {
      _configureTvViewport(tester);
      final cat = Catalog(
        version: 1,
        generatedAt: '2026-12-05T00:00:00Z',
        source: CatalogSource.cache,
        artworks: <Artwork>[
          _makeArtwork(
            id: 'off-1',
            title: 'Offline One',
            artist: 'Artist 1',
            categories: const <String>['landscapes'],
            depictedLocation: const <String, String>{
              'en': 'Yosemite Valley, California',
            },
          ),
          _makeArtwork(
            id: 'off-2',
            title: 'Offline Two',
            artist: 'Artist 2',
            categories: const <String>['landscapes'],
            depictedLocation: const <String, String>{
              'en': 'Sierra Nevada, California',
            },
          ),
        ],
      );
      final h = _createHarness(
        catalog: cat,
        initialSettings: const FrameSettings(activeFeedId: 'cat:landscapes'),
      );
      var failImages = true;

      await _pumpGallery(
        tester,
        repo: h.repo,
        store: h.store,
        engine: h.engine,
        platform: h.platform,
        imageProviderBuilder: (_) =>
            MemoryImage(failImages ? _invalidImageBytes : _validPngBytes),
      );

      // Let both artworks fail and trigger allImagesFailed state.
      await tester.pump(const Duration(milliseconds: 100));
      await tester.pump(const Duration(milliseconds: 100));
      await tester.pump(const Duration(milliseconds: 100));

      expect(find.byType(ArtworkFrame), findsNothing);
      expect(find.byType(LandscapeLocationPill), findsNothing);
      expect(find.text('Unable to Load Artworks'), findsOneWidget);
      expect(find.text('Retry'), findsOneWidget);
      expect(find.text('Back to For You'), findsOneWidget);

      // None of the failed images should be marked as seen in TasteEngine.
      expect(h.engine.hasSeen('off-1'), isFalse);
      expect(h.engine.hasSeen('off-2'), isFalse);

      // Restore network/images and press Enter on focused Retry chip.
      failImages = false;
      await tester.sendKeyEvent(LogicalKeyboardKey.enter);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));

      expect(find.byType(ArtworkFrame), findsOneWidget);
      expect(find.byType(LandscapeLocationPill), findsOneWidget);
      expect(find.text('Unable to Load Artworks'), findsNothing);

      // Verify remote keys work immediately after Retry recovery!
      final firstRecoveredId =
          tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id;
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 50));
      expect(
        tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id,
        isNot(equals(firstRecoveredId)),
      );
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowDown);
      await tester.pump();
      expect(find.byType(BottomShelf), findsOneWidget);
    });

    testWidgets(
        'record_shown_waits_for_image_load_and_1item_next_never_records_skip',
        (WidgetTester tester) async {
      _configureTvViewport(tester);
      final mixedFail = Catalog(
        version: 1,
        generatedAt: '2026-12-05T00:00:00Z',
        source: CatalogSource.cache,
        artworks: <Artwork>[
          _makeArtwork(
            id: 'broken-only',
            title: 'Broken Only',
            tags: const <String>['broken_only_tag'],
          ),
          _makeArtwork(
            id: 'good-only',
            title: 'Good Only',
            tags: const <String>['good_only_tag'],
          ),
        ],
      );
      final h = _createHarness(catalog: mixedFail);

      await _pumpGallery(
        tester,
        repo: h.repo,
        store: h.store,
        engine: h.engine,
        platform: h.platform,
        imageProviderBuilder: (art) => MemoryImage(
          art.id == 'broken-only' ? _invalidImageBytes : _validPngBytes,
        ),
      );
      await tester.pump(const Duration(milliseconds: 100));
      await tester.pump(const Duration(milliseconds: 100));

      // Failed broken-only was NOT marked seen, while loaded good-only WAS.
      expect(h.engine.hasSeen('broken-only'), isFalse);
      expect(h.engine.hasSeen('good-only'), isTrue);

      // 1-item feed manual Next within 12s must NOT record a skip penalty!
      final singleItem = Catalog(
        version: 1,
        generatedAt: '2026-12-05T00:00:00Z',
        source: CatalogSource.cache,
        artworks: <Artwork>[
          _makeArtwork(
            id: 'single-work',
            title: 'Single Work',
            tags: const <String>['solo_tag'],
          ),
        ],
      );
      final hSingle = _createHarness(catalog: singleItem);
      await _pumpGallery(
        tester,
        repo: hSingle.repo,
        store: hSingle.store,
        engine: hSingle.engine,
        platform: hSingle.platform,
      );

      await tester.pump(const Duration(seconds: 2));
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
      await tester.pump();
      expect(hSingle.engine.tagScore('solo_tag'), equals(0.0));
    });

    testWidgets('open_overlays_pause_dwell_timer_until_closed',
        (WidgetTester tester) async {
      _configureTvViewport(tester);
      final cat = Catalog(
        version: 1,
        generatedAt: '2026-12-05T00:00:00Z',
        source: CatalogSource.cache,
        artworks: <Artwork>[
          _makeArtwork(
            id: 'dwell-paused-1',
            title: 'Dwell Paused One',
            tags: const <String>['paused_dwell_tag'],
          ),
        ],
      );
      final h = _createHarness(
        catalog: cat,
        initialSettings: const FrameSettings(rotationSeconds: 60),
      );

      await _pumpGallery(
        tester,
        repo: h.repo,
        store: h.store,
        engine: h.engine,
        platform: h.platform,
      );

      // View for 10s, then open MuseumPlacard and wait 50s (past 45s dwell).
      await tester.pump(const Duration(seconds: 10));
      await tester.sendKeyEvent(LogicalKeyboardKey.enter);
      await tester.pump();
      expect(find.byType(MuseumPlacard), findsOneWidget);

      await tester.pump(const Duration(seconds: 50));
      expect(h.engine.tagScore('paused_dwell_tag'), equals(0.0));

      // Close placard -> dwell timer re-arms and fires after 45s.
      await tester.sendKeyEvent(LogicalKeyboardKey.escape);
      await tester.pump();
      expect(find.byType(MuseumPlacard), findsNothing);

      await tester.pump(const Duration(seconds: 46));
      expect(
        h.engine.tagScore('paused_dwell_tag'),
        closeTo(TasteEngine.dwellDelta, 1e-9),
      );
    });

    testWidgets(
        'multi_category_selection_in_bottom_shelf_mixes_feeds_and_clears',
        (WidgetTester tester) async {
      _configureTvViewport(tester);
      final h = _createHarness();
      final seededEngine = TasteEngine(
        store: h.store,
        random: Random(42),
      );

      await _pumpGallery(
        tester,
        repo: h.repo,
        store: h.store,
        engine: seededEngine,
        platform: h.platform,
      );

      // Open Bottom Shelf from For You
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowDown);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));
      expect(find.byType(BottomShelf), findsOneWidget);

      // Quiet subtitle visible; Clear absent when 0 categories selected
      expect(find.text('Select one or more to mix'), findsOneWidget);
      expect(find.text('Clear'), findsNothing);
      expect(find.byIcon(Icons.check), findsNothing);

      Finder chipForLabel(String label) => find.ancestor(
            of: find.text(label),
            matching: find.byType(CommonsFocusChip),
          );

      // 1. Toggle Landscapes -> shelf stays open, activeFeedId = cat:landscapes
      await tester.ensureVisible(find.text('Landscapes'));
      await tester.tap(find.text('Landscapes'));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));

      expect(find.byType(BottomShelf), findsOneWidget);
      expect(
        h.store.readSettingsSync().activeFeedId,
        equals('cat:landscapes'),
      );
      expect(find.text('Clear'), findsOneWidget);
      expect(
        tester.widget<CommonsFocusChip>(chipForLabel('Landscapes')).selected,
        isTrue,
      );
      expect(
        find.descendant(
          of: chipForLabel('Landscapes'),
          matching: find.byIcon(Icons.check),
        ),
        findsOneWidget,
      );

      // 2. Toggle Ukiyo-e -> shelf stays open, activeFeedId = cats:landscapes,ukiyo_e
      await tester.ensureVisible(
        find.text('Japanese Woodblock Prints (Ukiyo-e)'),
      );
      await tester.tap(find.text('Japanese Woodblock Prints (Ukiyo-e)'));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));

      expect(find.byType(BottomShelf), findsOneWidget);
      expect(
        h.store.readSettingsSync().activeFeedId,
        equals('cats:landscapes,ukiyo_e'),
      );
      expect(
        tester.widget<CommonsFocusChip>(chipForLabel('Landscapes')).selected,
        isTrue,
      );
      expect(
        tester
            .widget<CommonsFocusChip>(
              chipForLabel('Japanese Woodblock Prints (Ukiyo-e)'),
            )
            .selected,
        isTrue,
      );
      expect(
        find.descendant(
          of: chipForLabel('Landscapes'),
          matching: find.byIcon(Icons.check),
        ),
        findsOneWidget,
      );
      expect(
        find.descendant(
          of: chipForLabel('Japanese Woodblock Prints (Ukiyo-e)'),
          matching: find.byIcon(Icons.check),
        ),
        findsOneWidget,
      );

      // Canvas behind shelf immediately updates to an artwork in selected union
      final firstMixed =
          tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork;
      expect(
        firstMixed.categories.any((c) => c == 'landscapes' || c == 'ukiyo_e'),
        isTrue,
      );

      // Close shelf and cycle across artworks -> serves works from BOTH categories
      await tester.sendKeyEvent(LogicalKeyboardKey.escape);
      await tester.pump();
      expect(find.byType(BottomShelf), findsNothing);

      final seenIds = <String>{firstMixed.id};
      final seenCategories = <String>{...firstMixed.categories};
      for (var i = 0; i < 8; i++) {
        await tester.pump(const Duration(seconds: 13));
        await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
        await tester.pump();
        await tester.pump(const Duration(milliseconds: 50));
        final art =
            tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork;
        expect(
          art.categories.any((c) => c == 'landscapes' || c == 'ukiyo_e'),
          isTrue,
        );
        seenIds.add(art.id);
        seenCategories.addAll(art.categories);
      }
      expect(seenIds,
          containsAll(['land-yosemite', 'land-giverny', 'ukiyo-wave']));
      expect(seenCategories, containsAll(['landscapes', 'ukiyo_e']));

      // Previous navigation inside cats: feed returns to previous matching item
      final currentBeforeLeft =
          tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id;
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowLeft);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 50));
      expect(
        tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id,
        isNot(equals(currentBeforeLeft)),
      );

      // 3. Re-open shelf and tap Clear -> resets to for_you without closing shelf
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowDown);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));
      expect(find.byType(BottomShelf), findsOneWidget);
      expect(find.text('Clear'), findsOneWidget);

      await tester.ensureVisible(find.text('Clear'));
      await tester.tap(find.text('Clear'));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));

      expect(find.byType(BottomShelf), findsOneWidget);
      expect(h.store.readSettingsSync().activeFeedId, equals('for_you'));
      expect(find.text('Clear'), findsNothing);
      expect(find.byIcon(Icons.check), findsNothing);
      expect(
        tester.widget<CommonsFocusChip>(chipForLabel('For You')).selected,
        isTrue,
      );

      // 4. EmptyFeedView for cats:... feed shows localized empty state + Back to For You
      await tester.ensureVisible(find.text('East Asian Ink & Scrolls'));
      await tester.tap(find.text('East Asian Ink & Scrolls'));
      await tester.pump();
      await tester.ensureVisible(find.text('Renaissance & Classical'));
      await tester.tap(find.text('Renaissance & Classical'));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));

      expect(
        h.store.readSettingsSync().activeFeedId,
        equals('cats:east_asian_ink,renaissance'),
      );
      await tester.sendKeyEvent(LogicalKeyboardKey.escape);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));

      expect(find.text('Nothing Left in This View'), findsOneWidget);
      expect(find.text('Back to For You'), findsOneWidget);
      await tester.tap(find.text('Back to For You'));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 50));
      expect(h.store.readSettingsSync().activeFeedId, equals('for_you'));
      expect(find.byType(ArtworkFrame), findsOneWidget);
    });

    testWidgets('slow_next_image_keeps_current_artwork_visible_until_decoded',
        (WidgetTester tester) async {
      _configureTvViewport(tester);
      PaintingBinding.instance.imageCache.clear();
      PaintingBinding.instance.imageCache.clearLiveImages();
      addTearDown(() {
        PaintingBinding.instance.imageCache.clear();
        PaintingBinding.instance.imageCache.clearLiveImages();
      });

      final slowCodecCompleter = Completer<ui.Codec>();
      final cat = Catalog(
        version: 1,
        generatedAt: '2026-12-06T00:00:00Z',
        source: CatalogSource.cache,
        artworks: <Artwork>[
          _makeArtwork(
            id: 'fast-1',
            title: 'Fast First',
            artist: 'Artist One',
            depictedLocation: const <String, String>{'en': 'Location Alpha'},
          ),
          _makeArtwork(
            id: 'slow-2',
            title: 'Slow Second',
            artist: 'Artist Two',
            depictedLocation: const <String, String>{'en': 'Location Beta'},
          ),
        ],
      );
      final h = _createHarness(catalog: cat);

      await _pumpGallery(
        tester,
        repo: h.repo,
        store: h.store,
        engine: h.engine,
        platform: h.platform,
        imageProviderBuilder: (art) {
          if (art.id == 'slow-2') {
            return _DelayedCodecImageProvider(
              id: art.id,
              codecFuture: slowCodecCompleter.future,
            );
          }
          return MemoryImage(_validPngBytes);
        },
      );

      // Ensure fast-1's MemoryImage finishes all async native decode hops
      // cleanly even on a cold imageCache before pressing ArrowRight.
      for (var i = 0; i < 10; i++) {
        final rawImages = tester.widgetList<RawImage>(
          find.descendant(
            of: find.byType(ArtworkFrame),
            matching: find.byType(RawImage),
          ),
        );
        if (rawImages.isNotEmpty && rawImages.first.image != null) {
          break;
        }
        await tester.runAsync(
          () => Future<void>.delayed(const Duration(milliseconds: 20)),
        );
        await tester.pump();
      }
      await tester.pump(const Duration(milliseconds: 300));

      expect(
        tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id,
        equals('fast-1'),
      );
      expect(find.text('Location Alpha'), findsOneWidget);
      expect(
        tester
            .widget<RawImage>(
              find.descendant(
                of: find.byType(ArtworkFrame),
                matching: find.byType(RawImage),
              ),
            )
            .image,
        isNotNull,
      );

      // Press ArrowRight while slow-2 has not decoded yet.
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 250));

      // Current artwork (fast-1) stays visible with zero black blanking!
      expect(
        tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id,
        equals('fast-1'),
      );
      expect(find.text('Location Alpha'), findsOneWidget);
      expect(find.text('Location Beta'), findsNothing);
      expect(
        tester
            .widget<RawImage>(
              find.descendant(
                of: find.byType(ArtworkFrame),
                matching: find.byType(RawImage),
              ),
            )
            .image,
        isNotNull,
      );
      final pendingHidden = tester
          .widgetList<AnimatedOpacity>(
            find.descendant(
              of: find.byType(ArtworkFrame),
              matching: find.byType(AnimatedOpacity),
            ),
          )
          .where((w) => w.opacity == 0.0);
      expect(pendingHidden, isEmpty);

      // Complete slow-2's codec -> swaps cleanly without a blank frame.
      final codec = await tester.runAsync(() async {
        final buffer = await ui.ImmutableBuffer.fromUint8List(_validPngBytes);
        return PaintingBinding.instance.instantiateImageCodecWithSize(buffer);
      });
      slowCodecCompleter.complete(codec!);
      for (var i = 0; i < 10; i++) {
        await tester.pump();
        if (tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id ==
            'slow-2') {
          break;
        }
        await tester.runAsync(
          () => Future<void>.delayed(const Duration(milliseconds: 20)),
        );
      }
      await tester.pump(const Duration(milliseconds: 50));

      expect(
        tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id,
        equals('slow-2'),
      );
      expect(find.text('Location Beta'), findsOneWidget);
      final swappedImages = tester
          .widgetList<RawImage>(
            find.descendant(
              of: find.byType(ArtworkFrame),
              matching: find.byType(RawImage),
            ),
          )
          .toList();
      expect(swappedImages, isNotEmpty);
      expect(swappedImages.every((raw) => raw.image != null), isTrue);
      final swappedHidden = tester
          .widgetList<AnimatedOpacity>(
            find.descendant(
              of: find.byType(ArtworkFrame),
              matching: find.byType(AnimatedOpacity),
            ),
          )
          .where((w) => w.opacity == 0.0);
      expect(swappedHidden, isEmpty);
    });

    testWidgets('lookahead_queue_precaches_exact_next_artwork_before_advance',
        (WidgetTester tester) async {
      _configureTvViewport(tester);
      PaintingBinding.instance.imageCache.clear();
      PaintingBinding.instance.imageCache.clearLiveImages();
      addTearDown(() {
        PaintingBinding.instance.imageCache.clear();
        PaintingBinding.instance.imageCache.clearLiveImages();
      });

      final requestedIds = <String>[];
      final h = _createHarness();

      await _pumpGallery(
        tester,
        repo: h.repo,
        store: h.store,
        engine: h.engine,
        platform: h.platform,
        imageProviderBuilder: (art) {
          requestedIds.add(art.id);
          return MemoryImage(_validPngBytes);
        },
      );

      final firstId =
          tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id;
      final requestedBeforeAdvance = List<String>.of(requestedIds);
      final preloadedOthersBeforeAdvance =
          requestedBeforeAdvance.where((id) => id != firstId).toSet();

      // Lookahead queue of length 2 preloads 2 distinct upcoming artworks before ArrowRight.
      expect(preloadedOthersBeforeAdvance.length, equals(2));

      await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 50));

      final secondId =
          tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id;
      expect(secondId, isNot(equals(firstId)));
      expect(
        requestedBeforeAdvance,
        contains(secondId),
        reason:
            'Exact next artwork ($secondId) must be preloaded before ArrowRight',
      );
    });
  });

  group('Rolling pool (/api/feed top-up)', () {
    const apiBase = 'https://api.example.test';

    http.Response feedResponse(List<Object?> artworks, {int nextCursor = 5}) {
      return http.Response.bytes(
        utf8.encode(jsonEncode({
          'version': 1,
          'total_count': 100000,
          'feed': 'x',
          'seed': 1,
          'next_cursor': nextCursor,
          'artworks': artworks,
        })),
        200,
      );
    }

    http.Response manifestResponse() {
      return http.Response(
        jsonEncode({
          'api_version': 2,
          'version': 1,
          'generated_at': '2026-12-07T00:00:00Z',
          'total_count': 100000,
          'counts_by_category': {'wildlife': 1},
          'counts_by_institution': {'nga': 1},
        }),
        200,
      );
    }

    testWidgets('fills_an_empty_category_feed_from_the_first_api_page',
        (WidgetTester tester) async {
      _configureTvViewport(tester);
      final requests = <Uri>[];
      final heron = _makeArtwork(
        id: 'api-heron',
        title: 'Great Blue Heron',
        categories: const <String>['wildlife'],
      );
      final h = _createHarness(
        initialSettings: const FrameSettings(activeFeedId: 'cat:wildlife'),
        cdnBaseUrl: apiBase,
        httpClient: MockClient((req) async {
          requests.add(req.url);
          if (req.url.path == '/api/manifest') return manifestResponse();
          return feedResponse(<Object?>[
            heron.toJson(),
            <String, Object?>{'id': 'broken-item'},
          ]);
        }),
      );

      await _pumpGallery(
        tester,
        repo: h.repo,
        store: h.store,
        engine: h.engine,
        platform: h.platform,
      );
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 50));

      expect(find.byType(ArtworkFrame), findsOneWidget);
      expect(
        tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id,
        equals('api-heron'),
      );
      final feedRequests =
          requests.where((u) => u.path == '/api/feed').toList();
      expect(feedRequests, isNotEmpty);
      expect(
          feedRequests.first.queryParameters['feed'], equals('cat:wildlife'));
      expect(feedRequests.first.queryParameters['limit'], equals('60'));
      expect(
        feedRequests.first.queryParameters.containsKey('cursor'),
        isFalse,
      );
      expect(
          requests.where((u) => u.path == '/api/manifest').length, equals(1));
    });

    testWidgets('api_outage_keeps_playing_the_local_pool_without_retry_storm',
        (WidgetTester tester) async {
      _configureTvViewport(tester);
      var feedRequests = 0;
      final h = _createHarness(
        cdnBaseUrl: apiBase,
        httpClient: MockClient((req) async {
          if (req.url.path == '/api/feed') feedRequests++;
          return http.Response('<html>502 Bad Gateway</html>', 502);
        }),
      );

      await _pumpGallery(
        tester,
        repo: h.repo,
        store: h.store,
        engine: h.engine,
        platform: h.platform,
      );
      expect(find.byType(ArtworkFrame), findsOneWidget);

      final shown = <String>{
        tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id,
      };
      for (var i = 0; i < 4; i++) {
        await tester.sendKeyEvent(LogicalKeyboardKey.arrowRight);
        await tester.pump();
        await tester.pump(const Duration(milliseconds: 50));
        expect(find.byType(ArtworkFrame), findsOneWidget);
        shown.add(
          tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id,
        );
      }
      expect(shown.length, greaterThan(1));
      expect(feedRequests, equals(1), reason: 'failure backs off for 60 s');
    });

    testWidgets('favorites_snapshot_restores_api_favorites_and_tracks_toggles',
        (WidgetTester tester) async {
      _configureTvViewport(tester);
      final apiFavorite = _makeArtwork(
        id: 'api-fav-owl',
        title: 'Snowy Owl',
        categories: const <String>['wildlife'],
      );
      final h = _createHarness(
        initialSettings: const FrameSettings(activeFeedId: 'favorites'),
        initialProfile: const TasteProfile(
          favoriteIds: <String>{'api-fav-owl'},
          hiddenIds: <String>{},
          recentSeenMicros: <String, int>{},
          tagScores: <String, double>{},
        ),
        favoritesSnapshot: <Artwork>[apiFavorite],
      );

      await _pumpGallery(
        tester,
        repo: h.repo,
        store: h.store,
        engine: h.engine,
        platform: h.platform,
      );

      expect(
        tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id,
        equals('api-fav-owl'),
      );

      // Unfavoriting removes it from the persisted snapshot.
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowUp);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 50));
      expect(await h.store.loadFavoritesSnapshot(), isEmpty);

      // Favoriting a starter work adds it to the snapshot.
      final h2 = _createHarness();
      await _pumpGallery(
        tester,
        repo: h2.repo,
        store: h2.store,
        engine: h2.engine,
        platform: h2.platform,
        appKey: const ValueKey<String>('second-app'),
      );
      final current =
          tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id;
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowUp);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 50));
      final snapshot = await h2.store.loadFavoritesSnapshot();
      expect(snapshot.map((a) => a.id), equals(<String>[current]));
    });

    testWidgets('a favorite only in the legacy cached catalog survives boot',
        (WidgetTester tester) async {
      _configureTvViewport(tester);
      final legacyOwl = _makeArtwork(
        id: 'legacy-owl',
        title: 'Legacy Owl',
        categories: const <String>['wildlife'],
      );
      final legacyJson = jsonEncode(<String, Object?>{
        'version': 1,
        'artworks': <Object?>[
          legacyOwl.toJson(),
          _makeArtwork(id: 'legacy-not-fav', title: 'Not Fav').toJson(),
        ],
      });
      final h = _createHarness(
        initialSettings: const FrameSettings(activeFeedId: 'favorites'),
        initialProfile: const TasteProfile(
          favoriteIds: <String>{'legacy-owl'},
          hiddenIds: <String>{},
          recentSeenMicros: <String, int>{},
          tagScores: <String, double>{},
        ),
        legacyCatalogJson: legacyJson,
      );

      await _pumpGallery(
        tester,
        repo: h.repo,
        store: h.store,
        engine: h.engine,
        platform: h.platform,
      );

      expect(
        tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id,
        equals('legacy-owl'),
      );
      final snapshot = await h.store.loadFavoritesSnapshot();
      expect(snapshot.map((a) => a.id), equals(<String>['legacy-owl']));
      expect(await h.store.loadCachedCatalogJson(), isNull);
    });

    testWidgets(
        'retries after backoff when a failed fetch leaves nothing displayed',
        (WidgetTester tester) async {
      _configureTvViewport(tester);
      var online = false;
      var feedRequests = 0;
      final h = _createHarness(
        // The mixed starter catalog has no wildlife works.
        initialSettings: const FrameSettings(activeFeedId: 'cat:wildlife'),
        cdnBaseUrl: apiBase,
        httpClient: MockClient((req) async {
          if (req.url.path == '/api/manifest') return manifestResponse();
          feedRequests++;
          if (!online) return http.Response('offline', 503);
          // Enough works that displaying one triggers no further top-up.
          return feedResponse(<Object?>[
            for (var i = 0; i < 25; i++)
              _makeArtwork(
                id: 'api-bird-$i',
                title: 'Bird $i',
                artist: 'Artist $i',
                categories: const <String>['wildlife'],
              ).toJson(),
          ]);
        }),
      );

      await _pumpGallery(
        tester,
        repo: h.repo,
        store: h.store,
        engine: h.engine,
        platform: h.platform,
      );
      expect(feedRequests, equals(1));
      expect(find.byType(ArtworkFrame), findsNothing);

      online = true;
      await tester.pump(const Duration(seconds: 30));
      expect(feedRequests, equals(1), reason: 'still backing off');

      await tester.pump(const Duration(seconds: 31));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 50));
      expect(feedRequests, equals(2), reason: 'exactly one retry');
      expect(find.byType(ArtworkFrame), findsOneWidget);
      expect(
        tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id,
        startsWith('api-bird-'),
      );
    });

    testWidgets(
        'switching offline to a feed whose starter works were evicted '
        'restores a starter work', (WidgetTester tester) async {
      _configureTvViewport(tester);
      final starter = Catalog(
        version: 1,
        generatedAt: '2026-12-07T00:00:00Z',
        artworks: <Artwork>[
          for (var i = 0; i < 7; i++)
            _makeArtwork(
              id: 'starter-land-$i',
              title: 'Land $i',
              artist: 'Land Artist $i',
            ),
          _makeArtwork(
            id: 'starter-renaissance',
            title: 'Annunciation',
            artist: 'Fra Angelico',
            categories: const <String>['renaissance'],
          ),
        ],
      );
      var online = true;
      final h = _createHarness(
        catalog: starter,
        cdnBaseUrl: apiBase,
        httpClient: MockClient((req) async {
          if (req.url.path == '/api/manifest') return manifestResponse();
          if (!online) return http.Response('offline', 503);
          // 8 starters + 320 fetched > 300: unprotected starters are evicted.
          return feedResponse(<Object?>[
            for (var i = 0; i < 320; i++)
              _makeArtwork(
                id: 'api-land-$i',
                title: 'Api $i',
                artist: 'Api Artist $i',
              ).toJson(),
          ]);
        }),
      );

      await _pumpGallery(
        tester,
        repo: h.repo,
        store: h.store,
        engine: h.engine,
        platform: h.platform,
      );
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 50));
      expect(find.byType(ArtworkFrame), findsOneWidget);

      online = false;
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowDown);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));
      tester
          .widget<BottomShelf>(find.byType(BottomShelf))
          .onSelectFeed('cat:renaissance');
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 50));
      await tester.sendKeyEvent(LogicalKeyboardKey.escape);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 50));

      expect(
        h.store.readSettingsSync().activeFeedId,
        equals('cat:renaissance'),
      );
      expect(find.byType(ArtworkFrame), findsOneWidget);
      expect(
        tester.widget<ArtworkFrame>(find.byType(ArtworkFrame)).artwork.id,
        equals('starter-renaissance'),
      );
    });

    test('defaultImageProviderBuilder downscales oversized matted portraits via ResizeImage',
        () {
      final widescreen = _makeArtwork(
        id: 'wide-1080p',
        title: 'Wide',
        aspectClass: 'widescreen',
        width: 1920,
        height: 1080,
      );
      expect(defaultImageProviderBuilder(widescreen), isA<NetworkImage>());

      final portrait = _makeArtwork(
        id: 'portrait-2600h',
        title: 'Tall 4K Portrait',
        aspectClass: 'portrait',
        width: 1800,
        height: 2600,
      );
      final provider = defaultImageProviderBuilder(portrait);
      expect(provider, isA<ResizeImage>());
      final resized = provider as ResizeImage;
      expect(resized.height, equals(1880));
      expect(resized.width, isNull);

      final extremeScroll = _makeArtwork(
        id: 'scroll-ribbon',
        title: 'Ultra Wide Scroll',
        aspectClass: 'widescreen',
        width: 1920,
        height: 59,
      );
      expect(extremeScroll.canFillScreen, isFalse);
      expect(extremeScroll.canSafeCover, isFalse);
      expect(widescreen.canFillScreen, isTrue);
      expect(widescreen.canSafeCover, isTrue);
    });
  });
}

class _DelayedCodecImageProvider
    extends ImageProvider<_DelayedCodecImageProvider> {
  const _DelayedCodecImageProvider({
    required this.id,
    required this.codecFuture,
  });

  final String id;
  final Future<ui.Codec> codecFuture;

  @override
  Future<_DelayedCodecImageProvider> obtainKey(
    ImageConfiguration configuration,
  ) {
    return SynchronousFuture<_DelayedCodecImageProvider>(this);
  }

  @override
  ImageStreamCompleter loadImage(
    _DelayedCodecImageProvider key,
    ImageDecoderCallback decode,
  ) {
    return MultiFrameImageStreamCompleter(
      codec: codecFuture,
      scale: 1.0,
    );
  }

  @override
  bool operator ==(Object other) {
    return other is _DelayedCodecImageProvider &&
        other.id == id &&
        identical(other.codecFuture, codecFuture);
  }

  @override
  int get hashCode => Object.hash(id, identityHashCode(codecFuture));
}
