sub Main()
    TestCatalogAndOfflineQueue()
    TestLivePool()
    TestFavorites()
    TestPreferencesBackwardCompatibility()
    TestPinAndStaleRecovery()
    TestColorPalettes()
    TestCuratedExhibitions()
    TestPresentationAndScreensaver()
    TestLocaleResolutionAndPacks()
    TestRemote()
    print "Roku gallery fixtures passed"
end sub

sub TestCatalogAndOfflineQueue()
    payload = ParseJSON(ReadAsciiFile("pkg:/assets/starter-catalog.json"))
    starter = ArtworkRows(payload, 203)
    Assert(starter.count() = 203, "shared catalog accepts all 203 licensed artworks")
    Assert(starter[0].id = "aic-77333", "keeps shared opening artwork")
    Assert(starter[0].source_url = "https://www.artic.edu/artworks/77333", "preserves original record")
    Assert(starter[0].depicted_location.ko = "일본 사가미만과 후지산", "preserves localized location")
    Assert(starter[0].dominant_hex = "#989687", "preserves dominant hex for mat and palette")
    Assert(starter[0].tags.count() > 0, "preserves artwork tags for curated exhibitions")
    Assert(IsValidPalette(starter[0].palette), "assigns a canonical palette slug to each artwork")

    invalidRow = {id: starter[0].id, title: starter[0].title, image_url: starter[0].image_url, license: "All rights reserved"}
    looseUrl = {id: "bad-url", title: "Untrusted image", image_url: "https://media.artcommonstv.rabblelabs.com.example.test/art/bad-url/display.webp", license: "Public Domain"}
    mixed = ArtworkRows({artworks: [invalidRow, looseUrl, 0, starter[0], starter[0]]}, 5)
    Assert(mixed.count() = 1, "rejects unsupported licenses, foreign media, malformed rows and duplicates")

    local = { "aic-77333": true }
    localView = GalleryQueue(starter, [], [], "for_you", local, true, {})
    Assert(localView.count() = 1 and localView[0].id = "aic-77333", "offline gallery selects only packaged art")
    view = GalleryQueue(starter, [], [], "cat:seascapes", local, false, { "aic-77333": true })
    Assert(view.count() = 19, "category matches starter and excludes failed artwork")
    first = view[0].id
    last = view[view.count() - 1].id
    Assert(NextArtwork(view, first, -1).id = last, "wraps backward from the first artwork")
    Assert(NextArtwork(view, last, 1).id = first, "wraps forward from the final artwork")
    Assert(NextArtwork([], first, 1) = invalid, "returns no selection from an empty feed")
end sub

sub TestLivePool()
    page = ParseJSON(ReadAsciiFile("pkg:/assets/api-feed-page.json"))
    rows = ArtworkRows(page, 30)
    Assert(rows.count() > 0, "accepts the shared production-shaped feed fixture")
    Assert(PageCursor(page, "") = "1255703992", "preserves a numeric cursor for the next request")
    Assert(PageCursor(page, "1255703992") = "", "terminates a repeated cursor")
    Assert(PageCursor({next_cursor: -2}, "") = "", "rejects a negative cursor")

    a = {id: "one", title: "First"}
    b = {id: "two", title: "Second"}
    c = {id: "three", title: "Third"}
    d = {id: "four", title: "Fourth"}
    pool = MergeLiveRows([a, b], [b, c, d, c], 3)
    Assert(pool.count() = 3, "bounds the deduplicated live pool")
    Assert(pool[0].id = "two" and pool[1].id = "three" and pool[2].id = "four", "keeps the newest distinct live works")
    queue = GalleryQueue([a, b, c], [d, a], [], "for_you", {one: true, two: true}, false, {})
    Assert(queue[0].id = "one" and queue[1].id = "four" and queue.count() = 4, "keeps local art first and surfaces live art before the other starter works")
end sub

sub TestFavorites()
    page = ParseJSON(ReadAsciiFile("pkg:/assets/api-feed-page.json"))
    artwork = ArtworkRows(page, 1)[0]
    preferences = GalleryPreferences(invalid)
    Assert(preferences.interval = 60 and preferences.language = "en", "defaults to a one-minute rotation and English")
    Assert(GalleryPreferences({interval: -1, language: "bad"}).interval = 60, "repairs invalid saved settings")
    preferences.interval = 0
    preferences.language = "ko"
    preferences.favorites = ToggleFavorite(preferences.favorites, artwork)
    restarted = GalleryPreferences(ParseJSON(FormatJSON(preferences)))
    Assert(restarted.interval = 0 and restarted.language = "ko", "round-trips pause and Korean across launch")
    Assert(restarted.favorites[0].title = artwork.title, "round-trips a saved live artwork outside the starter")
    view = GalleryQueue([], [], restarted.favorites, "favorites", {}, false, {})
    Assert(view.count() = 1, "saved live artwork is immediately in Favorites")
    Assert(ToggleFavorite(view, artwork).count() = 0, "toggling an existing favorite removes it")
end sub

sub TestPreferencesBackwardCompatibility()
    legacyJson = FormatJSON({interval: 120, language: "ko", favorites: []})
    migrated = GalleryPreferences(ParseJSON(legacyJson))
    Assert(migrated.interval = 120 and migrated.language = "ko", "preserves legacy interval and language")
    Assert(migrated.pinnedArtworkId = "", "defaults missing pinnedArtworkId to empty")
    Assert(migrated.matStyle = "darkGallery", "defaults missing matStyle to OLED-safe darkGallery")
    Assert(migrated.nightDim = "off", "defaults missing nightDim to off")
    Assert(migrated.clockMode = "off", "defaults missing clockMode to off")

    corrupted = GalleryPreferences({
        interval: 999
        language: "xx"
        pinnedArtworkId: 42
        matStyle: "neonPink"
        nightDim: "dim99"
        clockMode: "giant"
    })
    Assert(corrupted.interval = 60, "repairs invalid interval")
    Assert(corrupted.language = "en", "repairs invalid language")
    Assert(corrupted.pinnedArtworkId = "", "repairs non-string pinnedArtworkId")
    Assert(corrupted.matStyle = "darkGallery", "repairs unknown matStyle")
    Assert(corrupted.nightDim = "off", "repairs unknown nightDim")
    Assert(corrupted.clockMode = "off", "repairs unknown clockMode")

    migrated.pinnedArtworkId = "aic-77333"
    migrated.matStyle = "warmLinen"
    migrated.nightDim = "dim70"
    migrated.clockMode = "minimal"
    roundTrip = GalleryPreferences(ParseJSON(FormatJSON(migrated)))
    Assert(roundTrip.pinnedArtworkId = "aic-77333", "persists pinnedArtworkId")
    Assert(roundTrip.matStyle = "warmLinen", "persists matStyle")
    Assert(roundTrip.nightDim = "dim70", "persists nightDim")
    Assert(roundTrip.clockMode = "minimal", "persists clockMode")
end sub

sub TestPinAndStaleRecovery()
    payload = ParseJSON(ReadAsciiFile("pkg:/assets/starter-catalog.json"))
    starter = ArtworkRows(payload, 20)
    prefs = GalleryPreferences(invalid)

    Assert(ShouldAutoRotate(prefs, "", true), "auto-rotation runs when unpinned and interval > 0")
    pinned = TogglePin(prefs, starter[1].id)
    Assert(pinned and prefs.pinnedArtworkId = starter[1].id, "TogglePin activates pin for current artwork")
    Assert(IsArtworkPinned(prefs, starter[1].id), "IsArtworkPinned matches pinned id")
    Assert(not ShouldAutoRotate(prefs, "", true), "auto-rotation pauses while an artwork is pinned")

    chosen = ResolveInitialArtwork(starter, prefs)
    Assert(chosen <> invalid and chosen.id = starter[1].id, "launches directly on pinned artwork when present in catalog")

    unpinned = TogglePin(prefs, starter[1].id)
    Assert(not unpinned and prefs.pinnedArtworkId = "", "second TogglePin unpins current artwork")
    Assert(ShouldAutoRotate(prefs, "", true), "auto-rotation resumes after unpinning")

    stalePrefs = GalleryPreferences({interval: 60, pinnedArtworkId: "deleted-artwork-999"})
    recovered = ResolveInitialArtwork(starter, stalePrefs)
    Assert(recovered <> invalid and recovered.id = starter[0].id, "falls back to opening artwork when pinned id is missing")
    Assert(stalePrefs.pinnedArtworkId = "", "clears stale pinnedArtworkId gracefully")
    Assert(ShouldAutoRotate(stalePrefs, "", true), "restores auto-rotation after clearing stale pin")
end sub

sub TestColorPalettes()
    slugs = PaletteSlugs()
    Assert(slugs.count() = 6, "exposes the 6 canonical palette slugs")
    Assert(ClassifyPalette("#935E3A") = "warm_earth", "classifies warm ochre/terracotta as warm_earth")
    Assert(ClassifyPalette("#3B5C78") = "deep_blues", "classifies indigo/cobalt as deep_blues")
    Assert(ClassifyPalette("#989687") = "muted_neutrals", "classifies desaturated stone as muted_neutrals")
    Assert(ClassifyPalette("#6C6E47") = "lush_greens", "classifies olive/foliage as lush_greens")
    Assert(ClassifyPalette("#E63946") = "bold_vivid", "classifies saturated crimson as bold_vivid")
    Assert(ClassifyPalette("#222222") = "monochrome_ink", "classifies charcoal/ink as monochrome_ink")
    Assert(ClassifyPalette("#D8DAD5") = "monochrome_ink", "classifies near-achromatic paper as monochrome_ink")
    Assert(ClassifyPalette("") = "muted_neutrals", "falls back to muted_neutrals for empty hex")
    Assert(ClassifyPalette("not-a-color") = "muted_neutrals", "falls back to muted_neutrals for malformed hex")

    payload = ParseJSON(ReadAsciiFile("pkg:/assets/starter-catalog.json"))
    starter = ArtworkRows(payload, 203)
    for each slug in slugs
        matches = FilterByPalette(starter, slug)
        Assert(matches.count() > 0, "starter catalog contains artworks for palette " + slug)
        queued = GalleryQueue(starter, [], [], "pal:" + slug, {}, false, {})
        Assert(queued.count() = matches.count(), "GalleryQueue filters pal:" + slug + " consistently")
    end for
end sub

sub TestCuratedExhibitions()
    exhibitions = CuratedExhibitions()
    Assert(exhibitions.count() = 12, "exposes all 12 canonical curated exhibitions")
    payload = ParseJSON(ReadAsciiFile("pkg:/assets/starter-catalog.json"))
    starter = ArtworkRows(payload, 203)

    offlineDisk = {
        "aic-77333": true
        "aic-27992": true
        "aic-20684": true
        "met-436535": true
        "met-436528": true
        "met-435882": true
        "cma-148810": true
        "cma-143278": true
        "cma-122351": true
        "nga-50724": true
        "nga-166428": true
        "nga-1225": true
        "nga-132261": true
        "rijks-sk-a-2344": true
        "rijks-sk-c-5": true
        "rijks-sk-a-1718": true
        "nps-crater-lake-milky-way": true
        "nps-delicate-arch-sunset": true
        "loc-glacier-national-park": true
        "met-435729": true
    }

    for each exh in exhibitions
        Assert(Left(exh.titleKey, 4) = "exh_", "exhibition uses canonical exh_ key for " + exh.slug)
        onlineQueue = GalleryQueue(starter, [], [], "exh:" + exh.slug, offlineDisk, false, {})
        Assert(onlineQueue.count() > 0, "exhibition " + exh.slug + " has artworks online/starter")
        offlineQueue = GalleryQueue(starter, [], [], "exh:" + exh.slug, offlineDisk, true, {})
        Assert(offlineQueue.count() > 0, "exhibition " + exh.slug + " works offline with bundled JPEGs")
    end for

    winterMatches = FilterByExhibition(starter, "winter_snow")
    Assert(ArtworkIndex(winterMatches, "rijks-sk-a-1718") >= 0, "winter_snow includes Avercamp winter skaters")
    Assert(ArtworkIndex(winterMatches, "met-435729") < 0, "winter_snow avoids substring false positives")

    autumnMatches = FilterByExhibition(starter, "autumn_gold")
    Assert(ArtworkIndex(autumnMatches, "nps-delicate-arch-sunset") >= 0, "autumn_gold includes Delicate Arch sunset")
    Assert(ArtworkIndex(autumnMatches, "rijks-sk-a-2344") < 0, "autumn_gold does not misclassify Dutch Golden Age interior")
end sub

sub TestPresentationAndScreensaver()
    warm = MatPaletteColors("warmLinen", "#123456")
    Assert(warm.outer = "0xEAE2D3FF", "warmLinen renders #EAE2D3 mat")
    white = MatPaletteColors("museumWhite", "#123456")
    Assert(white.outer = "0xF4F2ECFF", "museumWhite renders #F4F2EC mat")
    charcoal = MatPaletteColors("charcoalMatte", "#123456")
    Assert(charcoal.outer = "0x1E1F22FF", "charcoalMatte renders #1E1F22 mat")
    darkFallback = MatPaletteColors("darkGallery", "")
    Assert(darkFallback.outer = "0x1C1814FF", "darkGallery falls back cleanly when dominant hex missing")
    darkTinted = MatPaletteColors("darkGallery", "#804020")
    Assert(Len(darkTinted.outer) = 10 and Left(darkTinted.outer, 2) = "0x" and Right(darkTinted.outer, 2) = "FF", "darkGallery generates valid SceneGraph RGBA tint")
    Assert(IsLightMat("warmLinen") and IsLightMat("museumWhite"), "identifies light mats for contrast")
    Assert(not IsLightMat("darkGallery") and not IsLightMat("charcoalMatte"), "identifies dark mats for contrast")

    Assert(EffectiveDimOpacity("off", false) = 0.0, "normal mode with dim off has 0.0 veil")
    Assert(EffectiveDimOpacity("off", true) > 0.0 and EffectiveDimOpacity("off", true) < 0.30, "screensaver mode applies gentle OLED dim when nightDim is off")
    Assert(EffectiveDimOpacity("dim70", false) = 0.30, "dim70 applies 30% veil")
    Assert(EffectiveDimOpacity("dim45", true) = 0.55, "dim45 applies 55% veil in screensaver too")

    c0 = ClockCornerPosition(0)
    c1 = ClockCornerPosition(1)
    c2 = ClockCornerPosition(2)
    c3 = ClockCornerPosition(3)
    c4 = ClockCornerPosition(4)
    Assert(c0.x <> c1.x and c1.y <> c2.y and c2.x <> c3.x, "minimal clock shifts across all 4 corners")
    Assert(c0.x <> c4.x or c0.y <> c4.y, "minimal clock adds pixel micro-drift across cycles")
    Assert(FormatClockTime(9, 5) = "09:05" and FormatClockTime(21, 30) = "21:30", "formats minimal clock cleanly")

    payload = ParseJSON(ReadAsciiFile("pkg:/assets/starter-catalog.json"))
    ssState = BuildStartupState({
        catalog: payload
        offline: {"aic-77333": true, "rijks-sk-a-1718": true}
        saved: invalid
        screensaverMode: true
    })
    Assert(ssState.screensaverMode = true, "BuildStartupState preserves screensaverMode")
    Assert(ssState.initialArtwork <> invalid and ssState.initialArtwork.id = "aic-77333", "screensaver launches offline with bundled artwork when registry is missing")
    Assert(ssState.dimOpacity > 0.0, "screensaver enables gentle dim by default")
    Assert(not ssState.showHintsOnLaunch, "screensaver hides remote hint bar on startup")

    staleState = BuildStartupState({
        catalog: payload
        offline: {"aic-77333": true}
        saved: {pinnedArtworkId: "missing-offline-work", nightDim: "off"}
        screensaverMode: true
    })
    Assert(staleState.initialArtwork <> invalid and staleState.initialArtwork.id = "aic-77333", "screensaver recovers from stale pin offline")
    Assert(staleState.pinCleared = true and staleState.preferences.pinnedArtworkId = "", "screensaver clears stale pin")
end sub

sub TestLocaleResolutionAndPacks()
    meta = ParseJSON(ReadAsciiFile("pkg:/assets/locales-meta.json"))
    rokuStrings = ParseJSON(ReadAsciiFile("pkg:/assets/strings-roku.json"))
    Assert(type(meta) = "roAssociativeArray" and type(meta.locales) = "roArray", "loads bundled locales-meta.json")
    Assert(meta.locales.count() >= 40, "bundled locales-meta.json exposes full locale catalog")

    ' Build a superset meta including nb & fil so alias tests pass both before and after all 75 packs are generated
    fullLocales = []
    for each code in meta.locales
        fullLocales.push(code)
    end for
    fullLocales.push("nb")
    fullLocales.push("fil")
    fullMeta = {
        locales: fullLocales
        rtl_locales: meta.rtl_locales
        aliases: meta.aliases
        locale_names: meta.locale_names
    }

    Assert(ResolveRokuLocale("es_ES", meta) = "es", "resolves es_ES to es")
    Assert(ResolveRokuLocale("fr_CA", meta) = "fr", "resolves fr_CA to fr")
    Assert(ResolveRokuLocale("de_DE", meta) = "de", "resolves de_DE to de")
    Assert(ResolveRokuLocale("pt_BR", meta) = "pt", "resolves pt_BR to pt")
    Assert(ResolveRokuLocale("it_IT", meta) = "it", "resolves it_IT to it")
    Assert(ResolveRokuLocale("ja_JP", meta) = "ja", "resolves ja_JP to ja")
    Assert(ResolveRokuLocale("ko_KR", meta) = "ko", "resolves ko_KR to ko")
    Assert(ResolveRokuLocale("zh_TW", meta) = "zh_TW", "resolves zh_TW to zh_TW")
    Assert(ResolveRokuLocale("zh_HK", meta) = "zh_TW", "resolves zh_HK alias to zh_TW")
    Assert(ResolveRokuLocale("zh_MO", meta) = "zh_TW", "resolves zh_MO alias to zh_TW")
    Assert(ResolveRokuLocale("zh-Hant-TW", meta) = "zh_TW", "resolves zh-Hant-TW BCP-47 script tag to zh_TW")
    Assert(ResolveRokuLocale("zh_CN", meta) = "zh", "resolves zh_CN alias to zh")
    Assert(ResolveRokuLocale("zh-Hans-CN", meta) = "zh", "resolves zh-Hans-CN BCP-47 script tag to zh")
    Assert(ResolveRokuLocale("ar_AE", meta) = "ar", "resolves ar_AE to ar")
    Assert(ResolveRokuLocale("hi_IN", meta) = "hi", "resolves hi_IN to hi")
    Assert(ResolveRokuLocale("iw_IL", meta) = "he", "resolves legacy iw_IL alias to he")
    Assert(ResolveRokuLocale("in_ID", meta) = "id", "resolves legacy in_ID alias to id")
    Assert(ResolveRokuLocale("no_NO", fullMeta) = "nb", "resolves no_NO alias to nb")
    Assert(ResolveRokuLocale("nn_NO", fullMeta) = "nb", "resolves nn_NO alias to nb")
    Assert(ResolveRokuLocale("tl_PH", fullMeta) = "fil", "resolves tl_PH alias to fil")
    Assert(ResolveRokuLocale("en_US.UTF-8", meta) = "en", "strips encoding suffix from en_US.UTF-8")
    Assert(ResolveRokuLocale("de_DE@euro", meta) = "de", "strips modifier suffix from de_DE@euro")
    Assert(ResolveRokuLocale("xx_ZZ", meta) = "en", "falls back unsupported xx_ZZ to en")
    Assert(ResolveRokuLocale("", meta) = "en", "falls back empty tag to en")
    Assert(ResolveRokuLocale(invalid, meta) = "en", "falls back invalid tag to en")

    Assert(LocaleDisplayName("ko", meta) = "한국어", "returns native script label for Korean")
    Assert(LocaleDisplayName("zh_TW", meta) = "繁體中文", "returns native script label for Traditional Chinese")
    Assert(IsRtlLocale("ar", meta) and IsRtlLocale("he", meta), "identifies RTL locales")
    Assert(not IsRtlLocale("en", meta) and not IsRtlLocale("es", meta), "identifies LTR locales")

    enPack = LoadLocalePack("en")
    esPack = LoadLocalePack("es")
    zhTwPack = LoadLocalePack("zh_TW")
    missingPack = LoadLocalePack("xx_nonexistent")
    Assert(type(enPack) = "roAssociativeArray", "loads English locale pack")
    Assert(type(esPack) = "roAssociativeArray", "loads Spanish locale pack")
    Assert(type(zhTwPack) = "roAssociativeArray", "loads Traditional Chinese locale pack")
    Assert(missingPack = invalid, "missing locale pack returns invalid cleanly")

    Assert(TranslateUI("feed_for_you", esPack, enPack, rokuStrings, "es") = "Para ti", "translates UI from loaded locale pack")
    Assert(TranslateUI("settings_language", zhTwPack, enPack, rokuStrings, "zh_TW") <> "Language", "translates UI for zh_TW")
    Assert(TranslateUI("loading_artwork", esPack, enPack, rokuStrings, "es") = "Loading artwork…", "falls back Roku-only key to strings-roku.json en")
    Assert(TranslateUI("loading_artwork", invalid, enPack, rokuStrings, "ko") = "작품을 불러오는 중…", "uses Korean strings-roku.json for Roku-only key")
    Assert(TranslateUI("feed_for_you", {ui: {}}, enPack, rokuStrings, "es") = "For You", "falls back missing UI key to English pack")
    Assert(TranslateCategory("landscapes", esPack, enPack) = "Paisajes", "translates category from loaded locale pack")
    Assert(TranslateCategory("landscapes", {categories: {}}, enPack) = "Landscapes", "falls back missing category to English pack")
    Assert(TranslateInstitution("met", esPack, enPack, "Fallback Met") = "Museo Metropolitano de Arte (The Met)", "translates institution from loaded locale pack")
    Assert(TranslateInstitution("met", {institutions: {}}, enPack, "Fallback Met") = "The Metropolitan Museum of Art", "falls back missing institution to English pack")
    Assert(TranslateInstitution("unknown_museum", esPack, enPack, "Fallback Met") = "Fallback Met", "falls back unknown institution to source_institution")

    autoPrefs = GalleryPreferences(invalid, "es_ES", meta)
    Assert(autoPrefs.localeOverride = invalid and autoPrefs.language = "es", "auto-detects TV OS locale when localeOverride is unset")

    overridePrefs = GalleryPreferences({interval: 60, localeOverride: "ja"}, "es_ES", meta)
    Assert(overridePrefs.localeOverride = "ja" and overridePrefs.language = "ja", "applies explicit localeOverride over systemLocale")
    roundTripped = GalleryPreferences(ParseJSON(FormatJSON(overridePrefs)), "es_ES", meta)
    Assert(roundTripped.localeOverride = "ja" and roundTripped.language = "ja", "persists localeOverride across JSON round-trip")

    overridePrefs.localeOverride = invalid
    overridePrefs.language = "es"
    autoRoundTrip = GalleryPreferences(ParseJSON(FormatJSON(overridePrefs)), "fr_CA", meta)
    Assert(autoRoundTrip.localeOverride = invalid and autoRoundTrip.language = "fr", "persists System Default Auto and follows TV OS locale")

    repairedOverride = GalleryPreferences({localeOverride: "xx_ZZ"}, "de_DE", meta)
    Assert(repairedOverride.localeOverride = invalid and repairedOverride.language = "de", "repairs invalid localeOverride back to detected OS locale")

    payload = ParseJSON(ReadAsciiFile("pkg:/assets/starter-catalog.json"))
    localizedStartup = BuildStartupState({
        catalog: payload
        offline: {"aic-77333": true}
        localesMeta: meta
        systemLocale: "pt_BR"
        saved: invalid
    })
    Assert(localizedStartup.detectedLocale = "pt" and localizedStartup.preferences.language = "pt", "BuildStartupState auto-detects Roku OS locale")
    Assert(localizedStartup.preferences.localeOverride = invalid, "BuildStartupState defaults localeOverride to invalid (System Default)")
end sub

sub TestRemote()
    Assert(GalleryKey("back", true, "", true) = "", "root Back delegates to Roku")
    Assert(GalleryKey("back", true, "", true, true) = "", "screensaver root Back exits cleanly via Roku")
    Assert(GalleryKey("back", true, "placard", true) = "close", "Back closes an open placard")
    Assert(GalleryKey("back", true, "categories", true) = "menu", "Back returns from categories to the main menu")
    Assert(GalleryKey("back", true, "exhibitions", true) = "menu", "Back returns from exhibitions to the main menu")
    Assert(GalleryKey("back", true, "palettes", true) = "menu", "Back returns from palettes to the main menu")
    Assert(GalleryKey("back", true, "mat", true) = "menu", "Back returns from mat style to the main menu")
    Assert(GalleryKey("back", true, "nightDim", true) = "menu", "Back returns from night dim to the main menu")
    Assert(GalleryKey("back", true, "clock", true) = "menu", "Back returns from clock to the main menu")
    Assert(GalleryKey("down", true, "", false) = "menu", "menu remains reachable from an empty gallery")
    Assert(GalleryKey("down", true, "menu", true) = "", "native menu keeps directional focus")
    Assert(GalleryKey("OK", true, "", true) = "placard", "OK opens the placard from the artwork")
    Assert(GalleryKey("OK", true, "", false) = "", "OK cannot open empty metadata")
    Assert(GalleryKey("play", true, "", true) = "pin", "Play toggles Pin / Hold artwork")
    Assert(GalleryKey("play", true, "", false) = "", "Play does nothing when no artwork is loaded")
    Assert(GalleryKey("right", true, "", true) = "next", "Right advances")
    Assert(GalleryKey("rewind", true, "", true) = "previous", "Rewind goes back")
    Assert(GalleryKey("up", false, "", true) = "", "key release has no action")
end sub

sub Assert(condition as Boolean, message as String)
    if not condition
        print "FAILED: " + message
        stop
    end if
end sub
