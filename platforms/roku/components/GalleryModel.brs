function ArtworkRows(payload as Dynamic, limit as Integer) as Object
    rows = []
    if type(payload) <> "roAssociativeArray" then return rows
    if type(payload.artworks) <> "roArray" then return rows
    ids = {}
    for each row in payload.artworks
        art = ReadArtwork(row)
        if art <> invalid
            if not ids.doesExist(art.id)
                rows.push(art)
                ids[art.id] = true
                if rows.count() = limit then exit for
            end if
        end if
    end for
    return rows
end function

function ReadArtwork(row as Dynamic) as Dynamic
    if type(row) <> "roAssociativeArray" then return invalid
    id = RokuText(row.id)
    title = RokuText(row.title)
    image = RokuText(row.image_url)
    license = RokuText(row.license)
    if id = "" or title = "" or not IsArtMedia(image) then return invalid
    if license <> "CC0 1.0" and license <> "Public Domain" then return invalid

    categories = []
    if type(row.categories) = "roArray"
        for each slug in row.categories
            if RokuText(slug) <> "" then categories.push(slug)
            if categories.count() >= 16 then exit for
        end for
    end if
    sourceUrl = RokuText(row.source_url)
    if Left(sourceUrl, 8) <> "https://" then sourceUrl = ""
    thumbUrl = RokuText(row.thumb_url)
    if not IsArtMedia(thumbUrl) then thumbUrl = ""
    location = invalid
    if type(row.depicted_location) = "roAssociativeArray"
        location = {en: RokuText(row.depicted_location.en), ko: RokuText(row.depicted_location.ko)}
    end if
    return {
        id: id
        title: title
        artist: RokuText(row.artist)
        year: RokuText(row.year)
        medium: RokuText(row.medium)
        source_institution: RokuText(row.source_institution)
        institution_slug: RokuText(row.institution_slug)
        license: license
        source_url: sourceUrl
        categories: categories
        depicted_location: location
        image_url: image
        thumb_url: thumbUrl
    }
end function

function RokuText(value as Dynamic) as String
    if type(value) = "String" or type(value) = "roString" then return value
    return ""
end function

function IsArtMedia(url as String) as Boolean
    origin = "https://media.artcommonstv.rabblelabs.com/art/"
    return Left(url, Len(origin)) = origin and Len(url) > Len(origin)
end function

function PageCursor(payload as Object, previous as String) as String
    cursor = payload.next_cursor
    kind = type(cursor)
    if kind <> "Integer" and kind <> "LongInteger" and kind <> "roInt" and kind <> "roLongInteger" then return ""
    if cursor < 0 then return ""
    nextCursor = FormatJSON(cursor)
    if nextCursor = previous then return ""
    return nextCursor
end function

function MergeLiveRows(existing as Object, page as Object, limit as Integer) as Object
    union = []
    ids = {}
    for each batch in [existing, page]
        for each art in batch
            if not ids.doesExist(art.id)
                union.push(art)
                ids[art.id] = true
            end if
        end for
    end for
    if union.count() <= limit then return union

    recent = []
    for index = union.count() - limit to union.count() - 1
        recent.push(union[index])
    end for
    return recent
end function

function GalleryQueue(starter as Object, live as Object, favorites as Object, feed as String, disk as Object, offline as Boolean, failed as Object) as Object
    batches = [starter]
    if feed = "favorites"
        batches = [favorites]
    else if not offline
        batches = [live, starter]
        for each art in starter
            if disk.doesExist(art.id) and ArtworkInFeed(art, feed) and not failed.doesExist(art.id)
                batches.unshift([art])
                exit for
            end if
        end for
    end if
    queue = []
    ids = {}
    for each batch in batches
        for each art in batch
            if not ids.doesExist(art.id) and not failed.doesExist(art.id)
                if (not offline or disk.doesExist(art.id)) and ArtworkInFeed(art, feed)
                    queue.push(art)
                    ids[art.id] = true
                end if
            end if
        end for
    end for
    return queue
end function

function ArtworkInFeed(art as Object, feed as String) as Boolean
    if Left(feed, 4) <> "cat:" then return true
    category = Mid(feed, 5)
    for each slug in art.categories
        if slug = category then return true
    end for
    return false
end function

function ArtworkIndex(rows as Object, id as String) as Integer
    for i = 0 to rows.count() - 1
        if rows[i].id = id then return i
    end for
    return -1
end function

function NextArtwork(rows as Object, id as String, direction as Integer) as Dynamic
    count = rows.count()
    if count = 0 then return invalid
    index = ArtworkIndex(rows, id)
    if index < 0 and direction > 0 then return rows[0]
    if index < 0 then return rows[count - 1]
    return rows[(index + direction + count) mod count]
end function

function RotationIntervals() as Object
    return [60, 90, 120, 300, 900, 0]
end function

function GalleryPreferences(saved as Dynamic) as Object
    preferences = {interval: 60, language: "en", favorites: []}
    if type(saved) <> "roAssociativeArray" then return preferences
    kind = type(saved.interval)
    if kind = "Integer" or kind = "roInt"
        for each duration in RotationIntervals()
            if saved.interval = duration then preferences.interval = duration
        end for
    end if
    if RokuText(saved.language) = "ko" then preferences.language = "ko"
    preferences.favorites = ArtworkRows({artworks: saved.favorites}, 40)
    return preferences
end function

function ToggleFavorite(favorites as Object, art as Object) as Object
    result = []
    found = false
    for each favorite in favorites
        if favorite.id = art.id
            found = true
        else
            result.push(favorite)
        end if
    end for
    if not found then result.push(art)
    return result
end function

function GalleryKey(key as String, press as Boolean, overlay as String, hasArtwork as Boolean) as String
    if not press then return ""
    key = LCase(key)
    if overlay <> ""
        if key <> "back" then return ""
        if overlay = "placard" or overlay = "menu" then return "close"
        return "menu"
    end if
    if key = "down" then return "menu"
    if not hasArtwork then return ""
    if key = "left" or key = "rewind" then return "previous"
    if key = "right" or key = "fastforward" then return "next"
    if key = "up" then return "favorite"
    if key = "ok" then return "placard"
    if key = "play" then return "pause"
    return ""
end function
