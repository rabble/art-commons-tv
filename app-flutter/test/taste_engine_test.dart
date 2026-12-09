import 'dart:async';
import 'dart:convert';
import 'dart:math';

import 'package:commons_frame/l10n/generated/app_localizations.dart';
import 'package:commons_frame/models/artwork.dart';
import 'package:commons_frame/models/frame_settings.dart';
import 'package:commons_frame/services/taste_engine.dart';
import 'package:commons_frame/services/taste_store.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

class _FixedRandom implements Random {
  _FixedRandom(this.doubleValues, {this.intValue = 0});

  final List<double> doubleValues;
  final int intValue;
  int _doubleIdx = 0;

  @override
  bool nextBool() => nextDouble() >= 0.5;

  @override
  double nextDouble() {
    if (doubleValues.isEmpty) return 0.5;
    final val = doubleValues[_doubleIdx % doubleValues.length];
    _doubleIdx++;
    return val;
  }

  @override
  int nextInt(int max) => max <= 0 ? 0 : intValue % max;
}

Artwork _makeArtwork({
  required String id,
  String artist = 'Artist One',
  String institutionSlug = 'met',
  List<String> categories = const ['landscapes'],
  List<String> tags = const ['mountains', 'sunset'],
  String mood = 'warm',
  Map<String, String>? depictedLocation = const {
    'en': 'Yosemite Valley, California',
    'ko': '캘리포니아 요세미티 밸리',
  },
}) {
  return Artwork(
    id: id,
    title: 'Artwork $id',
    artist: artist,
    year: '1889',
    medium: 'Oil on canvas',
    sourceInstitution: 'Test Museum',
    institutionSlug: institutionSlug,
    license: 'CC0 1.0',
    attributionText: '$artist, Artwork $id. Test Museum, CC0.',
    sourceUrl: 'https://example.org/art/$id',
    categories: categories,
    tags: tags,
    aspectClass: 'widescreen',
    width: 1920,
    height: 1080,
    dominantHex: '#4a5d4e',
    mood: mood,
    depictedLocation: depictedLocation,
    imageUrl: 'https://example.org/art/$id/display.webp',
    thumbUrl: 'https://example.org/art/$id/thumb.webp',
  );
}

void main() {
  group('TasteEngine & Core Models', () {
    test('test_like_dwell_skip_hide_adjust_clamped_tag_scores', () {
      final store = InMemoryTasteStore();
      final engine = TasteEngine(store: store, random: _FixedRandom([0.9]));
      final art = _makeArtwork(
        id: 'art-1',
        artist: 'Albert Bierstadt',
        institutionSlug: 'nga',
        categories: const ['landscapes'],
        tags: const ['alpine', 'sunset'],
        mood: 'warm',
      );

      // Like: +1.5 and added to favorites
      engine.recordLike(art);
      expect(engine.isFavorite(art.id), isTrue);
      expect(engine.tagScore('alpine'), closeTo(1.5, 1e-9));
      expect(engine.tagScore('sunset'), closeTo(1.5, 1e-9));
      expect(engine.tagScore('cat:landscapes'), closeTo(1.5, 1e-9));
      expect(engine.tagScore('inst:nga'), closeTo(1.5, 1e-9));
      expect(engine.tagScore('mood:warm'), closeTo(1.5, 1e-9));
      expect(engine.tagScore('artist:albert bierstadt'), closeTo(1.5, 1e-9));

      // Dwell: +0.25 -> 1.75
      engine.recordDwell(art);
      expect(engine.tagScore('alpine'), closeTo(1.75, 1e-9));

      // Skip: -0.4 -> 1.35
      engine.recordSkip(art);
      expect(engine.tagScore('alpine'), closeTo(1.35, 1e-9));

      // Hide: -1.2 -> 0.15, permanently hidden, and removed from favorites
      engine.recordHide(art);
      expect(engine.tagScore('alpine'), closeTo(0.15, 1e-9));
      expect(engine.isHidden(art.id), isTrue);
      expect(engine.isFavorite(art.id), isFalse);

      // Upper clamp at +5.0
      final boostArt = _makeArtwork(id: 'art-boost', tags: const ['alpine']);
      for (var i = 0; i < 10; i++) {
        engine.recordLike(boostArt);
      }
      expect(engine.tagScore('alpine'), equals(5.0));

      // Lower clamp at -3.0
      final penaltyArt = _makeArtwork(id: 'art-penalty', tags: const ['gloom']);
      for (var i = 0; i < 10; i++) {
        engine.recordHide(penaltyArt);
      }
      expect(engine.tagScore('gloom'), equals(-3.0));
    });

    test('test_hidden_items_never_reappear_even_when_pool_recycles', () {
      final engine = TasteEngine(
        store: InMemoryTasteStore(),
        random: Random(42),
      );
      final catalog = [
        _makeArtwork(id: 'a1', artist: 'A1', tags: const ['t1']),
        _makeArtwork(id: 'a2', artist: 'A2', tags: const ['t2']),
        _makeArtwork(id: 'a3', artist: 'A3', tags: const ['t3']),
        _makeArtwork(id: 'a4', artist: 'A4', tags: const ['t4']),
        _makeArtwork(id: 'a5', artist: 'A5', tags: const ['t5']),
        _makeArtwork(id: 'a6', artist: 'A6', tags: const ['t6']),
      ];

      // Permanently hide a1. Remaining pool has 5 artworks ->
      // rolling 40% cooldown blocks floor(5 * 0.4) = 2 most recently seen items.
      engine.recordHide(catalog.first);

      final t0 = DateTime.utc(2026, 12, 5, 12, 0, 0);
      engine.recordShown(catalog[1], now: t0);
      engine.recordShown(catalog[2], now: t0.add(const Duration(seconds: 10)));
      engine.recordShown(catalog[3], now: t0.add(const Duration(seconds: 20)));
      engine.recordShown(catalog[4], now: t0.add(const Duration(seconds: 30)));
      engine.recordShown(catalog[5], now: t0.add(const Duration(seconds: 40)));

      // Immediately after seeing all 5 non-hidden items, the 2 newest (a5, a6)
      // are in the 40% cooldown window, while oldest seen (a2, a3, a4) recycle.
      final firstRecycled = engine.nextArtwork(
        catalog,
        feedId: 'for_you',
        current: catalog[5],
      );
      expect(firstRecycled, isNotNull);
      expect(firstRecycled!.id, anyOf('a2', 'a3', 'a4'));

      Artwork? current = catalog[5];
      final pickedIds = <String>[];
      for (var i = 0; i < 30; i++) {
        final next = engine.nextArtwork(
          catalog,
          feedId: 'for_you',
          current: current,
        );
        expect(next, isNotNull);
        expect(next!.id, isNot('a1'));
        expect(next.id, isNot(current!.id));
        pickedIds.add(next.id);
        engine.recordShown(
          next,
          now: t0.add(Duration(seconds: 50 + i * 10)),
        );
        current = next;
      }

      // All non-hidden artworks recycle smoothly while hidden a1 never returns.
      expect(pickedIds.toSet(), containsAll(['a2', 'a3', 'a4', 'a5', 'a6']));
      expect(pickedIds, isNot(contains('a1')));
    });

    test('test_all_hidden_category_returns_null_without_looping', () {
      final engine = TasteEngine(
        store: InMemoryTasteStore(),
        random: _FixedRandom([0.9]),
      );
      final catalog = [
        _makeArtwork(id: 'cat-1', categories: const ['ukiyo_e']),
        _makeArtwork(id: 'cat-2', categories: const ['ukiyo_e']),
        _makeArtwork(id: 'other-1', categories: const ['seascapes']),
      ];

      engine.recordHide(catalog[0]);
      engine.recordHide(catalog[1]);

      final nextInCategory = engine.nextArtwork(
        catalog,
        feedId: 'cat:ukiyo_e',
      );
      expect(nextInCategory, isNull);

      // Other categories remain unaffected.
      final nextOther = engine.nextArtwork(
        catalog,
        feedId: 'cat:seascapes',
      );
      expect(nextOther?.id, equals('other-1'));
    });

    test('test_new_to_you_strictly_excludes_all_seen_items', () {
      final engine = TasteEngine(
        store: InMemoryTasteStore(),
        random: _FixedRandom([0.9]),
      );
      final catalog = [
        _makeArtwork(id: 'n1'),
        _makeArtwork(id: 'n2'),
        _makeArtwork(id: 'n3'),
      ];

      engine.recordShown(catalog[0]);
      engine.recordShown(catalog[1]);

      final pick = engine.nextArtwork(catalog, feedId: 'new_to_you');
      expect(pick?.id, equals('n3'));

      engine.recordShown(pick!);
      final exhausted = engine.nextArtwork(catalog, feedId: 'new_to_you');
      expect(exhausted, isNull);
    });

    test('test_localized_location_falls_back_to_en_and_rejects_blank', () {
      final onlyEn = Artwork.fromJson({
        'id': 'loc-en-only',
        'title': 'Sierra Nevada',
        'artist': 'Albert Bierstadt',
        'year': '1868',
        'medium': 'Oil on canvas',
        'source_institution': 'National Gallery of Art',
        'institution_slug': 'nga',
        'license': 'CC0 1.0',
        'attribution_text': 'Bierstadt, Sierra Nevada. NGA, CC0.',
        'source_url': 'https://www.nga.gov/collection/art-object-page.1.html',
        'categories': ['landscapes'],
        'tags': ['sierra', 'mountains'],
        'aspect_class': 'widescreen',
        'width': 1920,
        'height': 1080,
        'dominant_hex': '#6c6e47',
        'mood': 'warm',
        'depicted_location': {'en': 'Sierra Nevada, California'},
        'image_url': 'https://example.org/img.webp',
        'thumb_url': 'https://example.org/thumb.webp',
      });

      expect(
          onlyEn.localizedLocation('ko'), equals('Sierra Nevada, California'));
      expect(onlyEn.localizedLocation('ko_KR'),
          equals('Sierra Nevada, California'));
      expect(onlyEn.localizedLocation('fr-FR'),
          equals('Sierra Nevada, California'));
      expect(
          onlyEn.localizedLocation('en'), equals('Sierra Nevada, California'));

      final bilingual = _makeArtwork(
        id: 'loc-ko',
        depictedLocation: const {
          'en': 'Sagami Bay, Japan',
          'ko': '일본 사가미만',
        },
      );
      expect(bilingual.localizedLocation('ko'), equals('일본 사가미만'));
      expect(bilingual.localizedLocation('ko_KR'), equals('일본 사가미만'));
      expect(bilingual.localizedLocation('ko-KR'), equals('일본 사가미만'));
      expect(bilingual.localizedLocation('en_US'), equals('Sagami Bay, Japan'));
      expect(bilingual.localizedLocation('de-DE'), equals('Sagami Bay, Japan'));

      final blankLocation = _makeArtwork(
        id: 'loc-blank',
        depictedLocation: const {'en': '   \t\n  ', 'ko': '   '},
      );
      expect(blankLocation.localizedLocation('en'), isNull);
      expect(blankLocation.localizedLocation('ko'), isNull);

      final blankKoWithValidEn = _makeArtwork(
        id: 'loc-blank-ko',
        depictedLocation: const {'en': 'Yosemite Valley', 'ko': '   '},
      );
      expect(blankKoWithValidEn.localizedLocation('ko'),
          equals('Yosemite Valley'));

      final nullLocation = _makeArtwork(
        id: 'loc-null',
        depictedLocation: null,
      );
      expect(nullLocation.localizedLocation('en'), isNull);
      expect(nullLocation.localizedLocation('ko'), isNull);
    });

    test(
        'for_you scoring applies tag affinity, artist diversity penalty, and 20% exploration jitter',
        () {
      final loved = _makeArtwork(
        id: 'loved',
        artist: 'Monet',
        institutionSlug: 'aic',
        categories: const ['impressionism'],
        tags: const ['water-lilies', 'garden'],
        mood: 'cool',
      );
      final sameArtist = _makeArtwork(
        id: 'same-artist',
        artist: 'Monet',
        institutionSlug: 'aic',
        categories: const ['impressionism'],
        tags: const ['water-lilies', 'garden'],
        mood: 'cool',
      );
      final diverseMatch = _makeArtwork(
        id: 'diverse-match',
        artist: 'Renoir',
        institutionSlug: 'aic',
        categories: const ['impressionism'],
        tags: const ['water-lilies', 'garden'],
        mood: 'cool',
      );
      final neutral = _makeArtwork(
        id: 'neutral',
        artist: 'Vermeer',
        institutionSlug: 'rijksmuseum',
        categories: const ['dutch_masters'],
        tags: const ['interior'],
        mood: 'warm',
      );

      // Exploitation roll (>= 0.20) selects highest affinity + diversity candidate.
      final engineExploit = TasteEngine(
        store: InMemoryTasteStore(),
        random: _FixedRandom([0.95, 0.0]),
      );
      engineExploit.recordLike(loved);
      engineExploit.recordShown(loved);

      final picked = engineExploit.nextArtwork(
        [loved, sameArtist, diverseMatch, neutral],
        feedId: 'for_you',
        current: loved,
      );
      expect(picked?.id, equals('diverse-match'));
      expect(
        engineExploit.scoreArtwork(diverseMatch, current: loved),
        greaterThan(engineExploit.scoreArtwork(sameArtist, current: loved)),
      );

      // Exploration roll (< 0.20) triggers serendipity selection from eligible items.
      final engineExplore = TasteEngine(
        store: InMemoryTasteStore(),
        random: _FixedRandom([0.10], intValue: 2),
      );
      engineExplore.recordLike(loved);
      engineExplore.recordShown(loved);

      // Eligible items are [sameArtist, diverseMatch, neutral]; intValue=2 selects neutral.
      final serendipityPick = engineExplore.nextArtwork(
        [loved, sameArtist, diverseMatch, neutral],
        feedId: 'for_you',
        current: loved,
      );
      expect(serendipityPick?.id, equals('neutral'));
    });

    test(
        'favorites, institution feeds, toggleFavorite, and resetTasteProfile persist via TasteStore',
        () async {
      final store = InMemoryTasteStore();
      final engine = TasteEngine(store: store, random: _FixedRandom([0.9]));
      final a1 = _makeArtwork(id: 'f1', institutionSlug: 'nps');
      final a2 = _makeArtwork(id: 'f2', institutionSlug: 'loc');

      engine.toggleFavorite(a1);
      expect(engine.isFavorite('f1'), isTrue);
      expect(
          engine.nextArtwork([a1, a2], feedId: 'favorites')?.id, equals('f1'));
      expect(
          engine.nextArtwork([a1, a2], feedId: 'inst:loc')?.id, equals('f2'));

      // Re-hydrating a fresh TasteEngine from the same store restores favorites/scores.
      final rehydrated = TasteEngine(store: store, random: _FixedRandom([0.9]));
      await rehydrated.load();
      expect(rehydrated.isFavorite('f1'), isTrue);
      expect(rehydrated.tagScore('inst:nps'), closeTo(1.5, 1e-9));

      // Toggling favorite off removes from favoriteIds.
      rehydrated.toggleFavorite(a1);
      expect(rehydrated.isFavorite('f1'), isFalse);
      expect(rehydrated.nextArtwork([a1, a2], feedId: 'favorites'), isNull);

      // Reset clears everything and persists.
      rehydrated.recordHide(a2);
      rehydrated.recordShown(a1);
      rehydrated.resetTasteProfile();
      await rehydrated.flush();

      expect(rehydrated.favoriteIds, isEmpty);
      expect(rehydrated.hiddenIds, isEmpty);
      expect(rehydrated.recentSeen, isEmpty);
      expect(rehydrated.tagScores, isEmpty);
    });

    test('FrameSettings exposes spec defaults and serializes cleanly', () {
      const defaults = FrameSettings();
      expect(defaults.rotationSeconds, equals(90));
      expect(defaults.matStyle, equals(MatStyle.darkGallery));
      expect(defaults.locationPillMode, equals(LocationPillMode.always));
      expect(defaults.localeOverride, isNull);
      expect(defaults.activeFeedId, equals('for_you'));
      expect(FrameSettings.validRotationChoices,
          equals([60, 90, 120, 300, 900, 0]));

      final updated = defaults.copyWith(
        rotationSeconds: 300,
        matStyle: MatStyle.warmLinen,
        locationPillMode: LocationPillMode.fade15s,
        localeOverride: 'ko',
        activeFeedId: 'cat:ukiyo_e',
      );
      final roundTrip = FrameSettings.fromJson(updated.toJson());
      expect(roundTrip, equals(updated));

      final clearedLocale = updated.copyWith(clearLocaleOverride: true);
      expect(clearedLocale.localeOverride, isNull);

      // Unknown or invalid JSON values fall back cleanly to defaults.
      final recovered = FrameSettings.fromJson({
        'rotation_seconds': 42,
        'mat_style': 'nonexistent',
        'location_pill_mode': 'invalid',
        'active_feed_id': '',
      });
      expect(recovered.rotationSeconds, equals(90));
      expect(recovered.matStyle, equals(MatStyle.darkGallery));
      expect(recovered.locationPillMode, equals(LocationPillMode.always));
      expect(recovered.activeFeedId, equals('for_you'));
    });

    test(
        'SharedPreferencesTasteStore persists taste and settings and recovers from corrupt JSON',
        () async {
      SharedPreferences.setMockInitialValues({
        'commons_frame.taste_profile.v1': '{broken json',
        'commons_frame.frame_settings.v1': 'not-json',
      });

      final store = await SharedPreferencesTasteStore.create();
      expect(store.readProfileSync().favoriteIds, isEmpty);
      expect(store.readSettingsSync(), equals(const FrameSettings()));

      final engine = TasteEngine(store: store, random: _FixedRandom([0.9]));
      final art = _makeArtwork(id: 'persisted-1');
      engine.recordLike(art);
      engine.recordShown(art, now: DateTime.utc(2026, 12, 5, 10));
      await engine.flush();

      await store.saveSettings(
        const FrameSettings(
          rotationSeconds: 120,
          localeOverride: 'ko',
          matStyle: MatStyle.fullBleed,
        ),
      );

      final store2 = await SharedPreferencesTasteStore.create();
      final engine2 = TasteEngine(store: store2, random: _FixedRandom([0.9]));
      expect(engine2.isFavorite('persisted-1'), isTrue);
      expect(engine2.hasSeen('persisted-1'), isTrue);
      expect(engine2.tagScore('mountains'), closeTo(1.5, 1e-9));
      final loadedSettings = await store2.loadSettings();
      expect(loadedSettings.rotationSeconds, equals(120));
      expect(loadedSettings.localeOverride, equals('ko'));
      expect(loadedSettings.matStyle, equals(MatStyle.fullBleed));
    });

    test('generated AppLocalizations resolves all 8 locales cleanly',
        () async {
      final en = await AppLocalizations.delegate.load(const Locale('en'));
      final ko = await AppLocalizations.delegate.load(const Locale('ko'));
      expect(en.appTitle, equals('Art Commons TV'));
      expect(ko.appTitle, equals('아트 커먼즈 TV'));
      expect(en.catNationalParks, equals('National Parks & Wild Nature'));
      expect(ko.catNationalParks, equals('국립공원과 대자연'));
      expect(en.emptyOfflineTitle, equals('Unable to Load Artworks'));
      expect(ko.emptyOfflineTitle, equals('작품을 불러올 수 없습니다'));
      expect(en.emptyActionRetry, equals('Retry'));
      expect(ko.emptyActionRetry, equals('다시 시도'));
      expect(en.categoriesClear, equals('Clear'));
      expect(ko.categoriesClear, equals('모두 해제'));
      expect(en.categoriesMixHint, equals('Select one or more to mix'));
      expect(ko.categoriesMixHint, equals('여러 카테고리를 함께 선택할 수 있습니다'));

      for (final code in const ['en', 'ko', 'es', 'fr', 'de', 'ja', 'pt', 'zh']) {
        final loc = await AppLocalizations.delegate.load(Locale(code));
        expect(loc.appTitle.trim(), isNotEmpty);
        expect(loc.shelfExhibitions.trim(), isNotEmpty);
        expect(loc.shelfPalettes.trim(), isNotEmpty);
        expect(loc.shelfRemote.trim(), isNotEmpty);
        expect(loc.languageEs, equals('Español'));
        expect(loc.languageFr, equals('Français'));
        expect(loc.languageDe, equals('Deutsch'));
        expect(loc.languageJa, equals('日本語'));
        expect(loc.languagePt, equals('Português'));
        expect(loc.languageZh, equals('中文'));
      }
    });

    test('Artwork.fromJson validates resolved image_url and thumb_url schemes',
        () {
      Map<String, dynamic> rawArtwork({
        required String imageUrl,
        required String thumbUrl,
      }) =>
          {
            'id': 'url-check-1',
            'title': 'URL Check',
            'artist': 'Albert Bierstadt',
            'year': '1868',
            'medium': 'Oil on canvas',
            'source_institution': 'National Gallery of Art',
            'institution_slug': 'nga',
            'license': 'CC0 1.0',
            'attribution_text': 'Bierstadt, URL Check. NGA, CC0.',
            'source_url': 'https://www.nga.gov/collection/art-object-page.1.html',
            'categories': ['landscapes'],
            'tags': ['sierra'],
            'aspect_class': 'widescreen',
            'width': 1920,
            'height': 1080,
            'dominant_hex': '#6c6e47',
            'mood': 'warm',
            'depicted_location': null,
            'image_url': imageUrl,
            'thumb_url': thumbUrl,
          };

      expect(
        () => Artwork.fromJson(
          rawArtwork(
            imageUrl: 'javascript:alert(1)',
            thumbUrl: 'https://cdn.example.org/thumb.webp',
          ),
        ),
        throwsFormatException,
      );
      expect(
        () => Artwork.fromJson(
          rawArtwork(
            imageUrl: 'https://cdn.example.org/display.webp',
            thumbUrl: 'ftp://cdn.example.org/thumb.webp',
          ),
        ),
        throwsFormatException,
      );
      expect(
        () => Artwork.fromJson(
          rawArtwork(
            imageUrl: 'art/rel/display.webp',
            thumbUrl: 'art/rel/thumb.webp',
          ),
        ),
        throwsFormatException,
      );

      final resolved = Artwork.fromJson(
        rawArtwork(
          imageUrl: 'art/rel/display.webp',
          thumbUrl: '/art/rel/thumb.webp',
        ),
        cdnBaseUrl: 'https://commons.b-cdn.net/',
      );
      expect(
        resolved.imageUrl,
        equals('https://commons.b-cdn.net/art/rel/display.webp'),
      );
      expect(
        resolved.thumbUrl,
        equals('https://commons.b-cdn.net/art/rel/thumb.webp'),
      );
    });

    test('TasteEngine clears queued snapshot when saveProfile throws', () async {
      final firstCallStarted = Completer<void>();
      final firstCallGate = Completer<void>();
      var saveAttempts = 0;
      TasteProfile? lastSaved;

      final store = _FlakyTasteStore(
        onSave: (profile) async {
          saveAttempts++;
          if (saveAttempts == 1) {
            firstCallStarted.complete();
            await firstCallGate.future;
            throw StateError('disk full');
          }
          lastSaved = profile;
        },
      );

      final engine = TasteEngine(store: store, random: _FixedRandom([0.9]));
      final a1 = _makeArtwork(id: 'fail-1');
      final a2 = _makeArtwork(id: 'queued-2');
      final a3 = _makeArtwork(id: 'ok-3');

      engine.recordLike(a1);
      await firstCallStarted.future;

      // Queue a second snapshot while the first save is in flight.
      engine.recordLike(a2);
      firstCallGate.complete();

      await expectLater(engine.flush(), throwsStateError);
      expect(saveAttempts, equals(1));

      // A subsequent save succeeds cleanly with exactly 1 save call (not 2 from
      // a stale leftover _queuedSnapshot).
      engine.recordLike(a3);
      await engine.flush();
      expect(saveAttempts, equals(2));
      expect(lastSaved?.favoriteIds, containsAll(['fail-1', 'queued-2', 'ok-3']));
    });

    test(
        'parseSelectedCategories and toggleCategoryFeedId handle 0/1/2+ categories, dedup, and sorting',
        () {
      expect(parseSelectedCategories('for_you'), isEmpty);
      expect(parseSelectedCategories('favorites'), isEmpty);
      expect(parseSelectedCategories('new_to_you'), isEmpty);
      expect(parseSelectedCategories('inst:met'), isEmpty);
      expect(parseSelectedCategories(''), isEmpty);
      expect(parseSelectedCategories('cat:'), isEmpty);
      expect(parseSelectedCategories('cats:'), isEmpty);
      expect(parseSelectedCategories('cats: , , '), isEmpty);
      expect(parseSelectedCategories('cat:landscapes'), equals({'landscapes'}));
      expect(
        parseSelectedCategories('cats: ukiyo_e , landscapes , ukiyo_e , '),
        equals({'landscapes', 'ukiyo_e'}),
      );

      // 0 -> 1
      expect(
        toggleCategoryFeedId('for_you', 'ukiyo_e'),
        equals('cat:ukiyo_e'),
      );
      expect(
        toggleCategoryFeedId('favorites', 'landscapes'),
        equals('cat:landscapes'),
      );
      expect(
        toggleCategoryFeedId('inst:met', 'landscapes'),
        equals('cat:landscapes'),
      );

      // 1 -> 2 (sorted alphabetically)
      expect(
        toggleCategoryFeedId('cat:ukiyo_e', 'landscapes'),
        equals('cats:landscapes,ukiyo_e'),
      );

      // 2 -> 3 (sorted + deduped from messy input)
      expect(
        toggleCategoryFeedId('cats: ukiyo_e , landscapes , ukiyo_e', 'botanical'),
        equals('cats:botanical,landscapes,ukiyo_e'),
      );

      // 2 -> 1
      expect(
        toggleCategoryFeedId('cats:landscapes,ukiyo_e', 'landscapes'),
        equals('cat:ukiyo_e'),
      );

      // 1 -> 0 (falls back to for_you)
      expect(
        toggleCategoryFeedId('cat:ukiyo_e', ' ukiyo_e '),
        equals('for_you'),
      );
    });

    test(
        'TasteEngine nextArtwork filters cats: union pool and applies affinity, diversity, exploration, and cooldown',
        () {
      final land1 = _makeArtwork(
        id: 'land-1',
        artist: 'Albert Bierstadt',
        categories: const ['landscapes'],
        tags: const ['mountains'],
      );
      final land2 = _makeArtwork(
        id: 'land-2',
        artist: 'Thomas Moran',
        categories: const ['landscapes'],
        tags: const ['canyon'],
      );
      final ukiyo1 = _makeArtwork(
        id: 'ukiyo-1',
        artist: 'Katsushika Hokusai',
        categories: const ['ukiyo_e'],
        tags: const ['wave'],
      );
      final ukiyoHidden = _makeArtwork(
        id: 'ukiyo-hidden',
        artist: 'Utagawa Hiroshige',
        categories: const ['ukiyo_e'],
        tags: const ['bridge'],
      );
      final botanical = _makeArtwork(
        id: 'botanical-1',
        artist: 'Odilon Redon',
        categories: const ['botanical'],
        tags: const ['floral'],
      );
      final catalog = [land1, land2, ukiyo1, ukiyoHidden, botanical];

      // Affinity + diversity selection within cats:landscapes,ukiyo_e
      final engine = TasteEngine(
        store: InMemoryTasteStore(),
        random: _FixedRandom([0.95, 0.0]),
      );
      engine.recordHide(ukiyoHidden);
      engine.recordLike(ukiyo1);

      final picked = engine.nextArtwork(
        catalog,
        feedId: 'cats:landscapes,ukiyo_e',
        current: land1,
      );
      expect(picked?.id, equals('ukiyo-1'));

      // 40% cooldown on 3 visible union artworks = floor(3 * 0.4) = 1.
      // Marking ukiyo-1 as most recently shown and land-1 as current forces land-2.
      engine.recordShown(ukiyo1, now: DateTime.utc(2026, 12, 6, 1, 0, 0));
      final afterCooldown = engine.nextArtwork(
        catalog,
        feedId: 'cats:landscapes,ukiyo_e',
        current: land1,
      );
      expect(afterCooldown?.id, equals('land-2'));

      // Exploration roll (< 0.20) selects within eligible union pool (never botanical/hidden).
      final exploreEngine = TasteEngine(
        store: InMemoryTasteStore(),
        random: _FixedRandom([0.05], intValue: 1),
      );
      exploreEngine.recordHide(ukiyoHidden);
      final explored = exploreEngine.nextArtwork(
        catalog,
        feedId: 'cats:landscapes,ukiyo_e',
        current: land1,
      );
      expect(explored, isNotNull);
      expect(explored!.id, anyOf('land-2', 'ukiyo-1'));

      // Exhausted multi-category feed returns null cleanly.
      engine.recordHide(land1);
      engine.recordHide(land2);
      engine.recordHide(ukiyo1);
      expect(
        engine.nextArtwork(catalog, feedId: 'cats:landscapes,ukiyo_e'),
        isNull,
      );
    });

    test('recent seen is capped at the 2000 newest entries on load and persist',
        () async {
      expect(TasteEngine.maxRecentSeen, equals(2000));
      final base = DateTime.utc(2026, 1, 1).microsecondsSinceEpoch;

      // Hydrating an oversized persisted profile keeps the newest 2000.
      final oversized = <String, int>{
        for (var i = 0; i < 2500; i++) 'old-$i': base + i,
      };
      final store = InMemoryTasteStore(
        initialProfile: TasteProfile(
          favoriteIds: const {},
          hiddenIds: const {},
          recentSeenMicros: oversized,
          tagScores: const {},
        ),
      );
      final engine = TasteEngine(store: store);
      expect(engine.recentSeen.length, equals(2000));
      expect(engine.hasSeen('old-499'), isFalse);
      expect(engine.hasSeen('old-500'), isTrue);
      expect(engine.hasSeen('old-2499'), isTrue);

      // Recording more shows evicts the oldest and persists a capped map.
      engine.recordShown(
        _makeArtwork(id: 'fresh-1'),
        now: DateTime.fromMicrosecondsSinceEpoch(base + 10000, isUtc: true),
      );
      engine.recordShown(
        _makeArtwork(id: 'fresh-2'),
        now: DateTime.fromMicrosecondsSinceEpoch(base + 10001, isUtc: true),
      );
      await engine.flush();
      final persisted = await store.loadProfile();
      expect(persisted.recentSeenMicros.length, equals(2000));
      expect(persisted.recentSeenMicros.containsKey('old-500'), isFalse);
      expect(persisted.recentSeenMicros.containsKey('old-501'), isFalse);
      expect(persisted.recentSeenMicros.containsKey('old-502'), isTrue);
      expect(persisted.recentSeenMicros.containsKey('fresh-2'), isTrue);
      expect(engine.hasSeen('old-500'), isFalse);
      expect(engine.recentSeen.length, equals(2000));
    });

    test('tag scores keep the last 600 in stored order on load', () {
      expect(TasteEngine.maxTagScores, equals(600));
      String pad(int i) => i.toString().padLeft(3, '0');
      // Round-trip through JSON so the stored (insertion) order is what
      // jsonDecode yields, as with SharedPreferences.
      final raw = jsonEncode(<String, Object?>{
        'tag_scores': <String, double>{
          for (var i = 0; i < 700; i++) 'k-${pad(i)}': i.isEven ? 5.0 : -0.25,
        },
      });
      final profile =
          TasteProfile.fromJson(jsonDecode(raw) as Map<String, dynamic>);
      final engine = TasteEngine(
        store: InMemoryTasteStore(initialProfile: profile),
      );

      expect(
        engine.tagScores.keys.toList(),
        equals([for (var i = 100; i < 700; i++) 'k-${pad(i)}']),
      );
    });

    test('a new tag survives a persist when 600 strong tags exist; the '
        'least-recently-touched tags are evicted', () async {
      String pad(int i) => i.toString().padLeft(3, '0');
      final store = InMemoryTasteStore(
        initialProfile: TasteProfile(
          favoriteIds: const {},
          hiddenIds: const {},
          recentSeenMicros: const {},
          tagScores: {for (var i = 0; i < 600; i++) 'strong-${pad(i)}': 5.0},
        ),
      );
      final engine = TasteEngine(store: store);

      // One dwell writes 5 brand-new feature keys at +0.25.
      engine.recordDwell(_makeArtwork(id: 'fresh', tags: const ['fresh']));
      await engine.flush();

      const newKeys = [
        'fresh',
        'cat:landscapes',
        'inst:met',
        'mood:warm',
        'artist:artist one',
      ];
      final persisted = (await store.loadProfile()).tagScores;
      expect(persisted.length, equals(600));
      expect(engine.tagScores.length, equals(600));
      for (final key in newKeys) {
        expect(persisted[key], equals(0.25), reason: key);
      }
      for (var i = 0; i < 5; i++) {
        expect(persisted.containsKey('strong-${pad(i)}'), isFalse);
      }
      expect(persisted.containsKey('strong-005'), isTrue);
      // Persisted order is recency order: newest touches last.
      expect(persisted.keys.skip(595).toSet(), equals(newKeys.toSet()));
    });

    test('re-touching an old tag protects it from eviction', () async {
      String pad(int i) => i.toString().padLeft(3, '0');
      final store = InMemoryTasteStore(
        initialProfile: TasteProfile(
          favoriteIds: const {},
          hiddenIds: const {},
          recentSeenMicros: const {},
          tagScores: {for (var i = 0; i < 600; i++) 'k-${pad(i)}': 1.0},
        ),
      );
      final engine = TasteEngine(store: store);

      // 'k-000' is the oldest key; touching it moves it to the newest end.
      // The other 4 feature keys are new, so 4 old keys are evicted.
      engine.recordDwell(_makeArtwork(id: 'retouch', tags: const ['k-000']));
      await engine.flush();

      final persisted = (await store.loadProfile()).tagScores;
      expect(persisted.length, equals(600));
      expect(persisted['k-000'], equals(1.25));
      for (var i = 1; i <= 4; i++) {
        expect(persisted.containsKey('k-${pad(i)}'), isFalse);
      }
      expect(persisted.containsKey('k-005'), isTrue);
      expect(engine.tagScore('k-000'), equals(1.25));
    });

    test('debounced persistence coalesces rapid recordShown calls and flushes immediately on demand',
        () async {
      var saveCalls = 0;
      TasteProfile? lastSaved;
      final store = _FlakyTasteStore(
        onSave: (profile) async {
          saveCalls++;
          lastSaved = profile;
        },
      );
      final engine = TasteEngine(
        store: store,
        persistDebounce: const Duration(seconds: 5),
      );
      addTearDown(engine.dispose);

      engine.recordShown(_makeArtwork(id: 'a1'));
      engine.recordShown(_makeArtwork(id: 'a2'));
      engine.recordDwell(_makeArtwork(id: 'a2'));
      expect(saveCalls, equals(0), reason: 'debounced writes wait for idle');

      await engine.flush();
      expect(saveCalls, equals(1), reason: 'coalesced into a single flash write');
      expect(lastSaved?.recentSeenMicros.keys, containsAll(['a1', 'a2']));

      // Explicit user actions (like/hide/reset) still persist immediately.
      engine.recordLike(_makeArtwork(id: 'a2'));
      await engine.flush();
      expect(saveCalls, equals(2));
      expect(lastSaved?.favoriteIds, contains('a2'));
    });
  });
}

class _FlakyTasteStore extends InMemoryTasteStore {
  _FlakyTasteStore({required this.onSave});

  final Future<void> Function(TasteProfile profile) onSave;

  @override
  Future<void> saveProfile(TasteProfile profile) => onSave(profile);
}
