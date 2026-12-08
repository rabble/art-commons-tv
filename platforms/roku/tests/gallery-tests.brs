sub Main()
    TestCatalogAndOfflineQueue()
    TestLivePool()
    TestFavorites()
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

sub TestRemote()
    Assert(GalleryKey("back", true, "", true) = "", "root Back delegates to Roku")
    Assert(GalleryKey("back", true, "placard", true) = "close", "Back closes an open placard")
    Assert(GalleryKey("back", true, "categories", true) = "menu", "Back returns from categories to the main menu")
    Assert(GalleryKey("down", true, "", false) = "menu", "menu remains reachable from an empty gallery")
    Assert(GalleryKey("down", true, "menu", true) = "", "native menu keeps directional focus")
    Assert(GalleryKey("OK", true, "", true) = "placard", "OK opens the placard from the artwork")
    Assert(GalleryKey("OK", true, "", false) = "", "OK cannot open empty metadata")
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
