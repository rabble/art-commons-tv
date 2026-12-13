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
    tags = []
    if type(row.tags) = "roArray"
        for each tag in row.tags
            cleanTag = LCase(RokuText(tag).trim())
            if cleanTag <> "" then tags.push(cleanTag)
            if tags.count() >= 32 then exit for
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
    dominantHex = RokuText(row.dominant_hex)
    palette = RokuText(row.palette)
    if not IsValidPalette(palette)
        palette = ClassifyPalette(dominantHex)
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
        tags: tags
        aspect_class: RokuText(row.aspect_class)
        dominant_hex: dominantHex
        mood: RokuText(row.mood)
        palette: palette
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
    if Left(feed, 4) = "cat:"
        category = Mid(feed, 5)
        return HasAnyCategory(art, [category])
    else if Left(feed, 4) = "pal:"
        return ArtworkPalette(art) = Mid(feed, 5)
    else if Left(feed, 4) = "exh:"
        return ArtworkInExhibition(art, Mid(feed, 5))
    end if
    return true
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

function PaletteSlugs() as Object
    return ["warm_earth", "deep_blues", "muted_neutrals", "lush_greens", "bold_vivid", "monochrome_ink"]
end function

function IsValidPalette(slug as String) as Boolean
    for each candidate in PaletteSlugs()
        if candidate = slug then return true
    end for
    return false
end function

function ParseHexNibble(ch as String) as Integer
    code = Asc(UCase(ch))
    if code >= 48 and code <= 57 then return code - 48
    if code >= 65 and code <= 70 then return code - 55
    return -1
end function

function ParseHexByte(pair as String) as Integer
    if Len(pair) <> 2 then return -1
    hi = ParseHexNibble(Mid(pair, 1, 1))
    lo = ParseHexNibble(Mid(pair, 2, 1))
    if hi < 0 or lo < 0 then return -1
    return hi * 16 + lo
end function

function ParseHexColor(hex as String) as Dynamic
    clean = hex.trim()
    if Left(clean, 1) = "#" then clean = Mid(clean, 2)
    if Len(clean) <> 6 then return invalid
    r = ParseHexByte(Mid(clean, 1, 2))
    g = ParseHexByte(Mid(clean, 3, 2))
    b = ParseHexByte(Mid(clean, 5, 2))
    if r < 0 or g < 0 or b < 0 then return invalid
    return {r: r, g: g, b: b}
end function

function ClassifyPalette(hex as String) as String
    rgb = ParseHexColor(hex)
    if rgb = invalid then return "muted_neutrals"

    r = rgb.r / 255.0
    g = rgb.g / 255.0
    b = rgb.b / 255.0

    maxC = r
    if g > maxC then maxC = g
    if b > maxC then maxC = b
    minC = r
    if g < minC then minC = g
    if b < minC then minC = b

    l = (maxC + minC) / 2.0
    delta = maxC - minC
    s = 0.0
    h = 0.0
    if delta > 0.0
        if l > 0.5
            s = delta / (2.0 - maxC - minC)
        else
            s = delta / (maxC + minC)
        end if
        if maxC = r
            h = (g - b) / delta
            if g < b then h = h + 6.0
        else if maxC = g
            h = (b - r) / delta + 2.0
        else
            h = (r - g) / delta + 4.0
        end if
        h = h * 60.0
    end if

    if s < 0.07 or (l < 0.12 and s < 0.20) or (l > 0.88 and s < 0.10) then return "monochrome_ink"
    if s < 0.16 then return "muted_neutrals"
    if s >= 0.45 and l >= 0.20 and l <= 0.78 then return "bold_vivid"
    if h < 55.0 or h >= 330.0 then return "warm_earth"
    if h >= 55.0 and h < 175.0 then return "lush_greens"
    if h >= 175.0 and h < 275.0 then return "deep_blues"
    if s >= 0.30 then return "bold_vivid"
    return "muted_neutrals"
end function

function ArtworkPalette(art as Object) as String
    if type(art) <> "roAssociativeArray" then return "muted_neutrals"
    palette = RokuText(art.palette)
    if IsValidPalette(palette) then return palette
    return ClassifyPalette(RokuText(art.dominant_hex))
end function

function FilterByPalette(rows as Object, palette as String) as Object
    result = []
    if not IsValidPalette(palette) then return result
    for each art in rows
        if ArtworkPalette(art) = palette then result.push(art)
    end for
    return result
end function

function ExhibitionSlugs() as Object
    return [
        "iconic_masterpieces",
        "edo_rain_mist",
        "parks_golden_hour",
        "quiet_dutch_interiors",
        "great_seascapes",
        "night_candlelight",
        "botanical_plates",
        "modern_abstraction",
        "sacred_architecture",
        "global_portraits",
        "winter_snow",
        "autumn_gold"
    ]
end function

function CuratedExhibitions() as Object
    items = []
    for each slug in ExhibitionSlugs()
        items.push({slug: slug, titleKey: "exh_" + slug})
    end for
    return items
end function

function HasAnyCategory(art as Object, targets as Object) as Boolean
    if type(art) <> "roAssociativeArray" or type(art.categories) <> "roArray" then return false
    for each slug in art.categories
        for each target in targets
            if slug = target then return true
        end for
    end for
    return false
end function

function ArtworkTokens(art as Object) as Object
    tokens = {}
    if type(art) <> "roAssociativeArray" then return tokens
    parts = [RokuText(art.title), RokuText(art.artist)]
    if type(art.tags) = "roArray"
        for each tag in art.tags
            parts.push(RokuText(tag))
        end for
    end if
    for each part in parts
        lower = LCase(part)
        word = ""
        for i = 1 to Len(lower)
            ch = Mid(lower, i, 1)
            code = Asc(ch)
            if (code >= 97 and code <= 122) or (code >= 48 and code <= 57)
                word = word + ch
            else if word <> ""
                tokens[word] = true
                word = ""
            end if
        end for
        if word <> "" then tokens[word] = true
    end for
    return tokens
end function

function HasAnyToken(art as Object, words as Object) as Boolean
    tokens = ArtworkTokens(art)
    for each word in words
        if tokens.doesExist(word) then return true
    end for
    return false
end function

function ArtworkInExhibition(art as Object, slug as String) as Boolean
    if type(art) <> "roAssociativeArray" then return false
    if slug = "iconic_masterpieces"
        return HasAnyToken(art, ["hokusai", "vermeer", "rembrandt", "gogh", "monet", "seurat", "leonardo", "turner", "mondrian", "cezanne", "caillebotte", "bierstadt", "botticelli", "klimt", "degas", "renoir", "hiroshige"])
    else if slug = "edo_rain_mist"
        return HasAnyCategory(art, ["ukiyo_e", "east_asian_ink"])
    else if slug = "parks_golden_hour"
        return HasAnyCategory(art, ["national_parks", "skies_sunsets"])
    else if slug = "quiet_dutch_interiors"
        return HasAnyCategory(art, ["dutch_masters"]) or RokuText(art.institution_slug) = "rijksmuseum"
    else if slug = "great_seascapes"
        return HasAnyCategory(art, ["seascapes"])
    else if slug = "night_candlelight"
        return HasAnyCategory(art, ["night_nocturnes"])
    else if slug = "botanical_plates"
        return HasAnyCategory(art, ["botanical", "still_life"])
    else if slug = "modern_abstraction"
        if HasAnyCategory(art, ["abstract_modern"]) then return true
        return HasAnyCategory(art, ["impressionism"]) and HasAnyToken(art, ["abstract", "geometric", "modern", "mondrian", "kandinsky", "seurat", "pointillism"])
    else if slug = "sacred_architecture"
        return HasAnyCategory(art, ["architecture", "renaissance"])
    else if slug = "global_portraits"
        return HasAnyCategory(art, ["portraits"])
    else if slug = "winter_snow"
        return HasAnyToken(art, ["winter", "snow", "snowy", "ice", "skating", "frost", "glacier", "alpine", "blizzard", "frozen"])
    else if slug = "autumn_gold"
        if HasAnyToken(art, ["autumn", "fall", "sunset", "sunsets", "wheat", "harvest", "amber", "ochre", "foliage", "canyon", "cypresses"]) then return true
        return HasAnyCategory(art, ["skies_sunsets"]) and RokuText(art.mood) = "warm"
    end if
    return false
end function

function FilterByExhibition(rows as Object, slug as String) as Object
    result = []
    for each art in rows
        if ArtworkInExhibition(art, slug) then result.push(art)
    end for
    return result
end function

function RotationIntervals() as Object
    return [60, 90, 120, 300, 900, 0]
end function

function MatStyles() as Object
    return ["darkGallery", "warmLinen", "museumWhite", "charcoalMatte"]
end function

function NightDimModes() as Object
    return ["off", "dim70", "dim45"]
end function

function ClockModes() as Object
    return ["off", "minimal"]
end function

function NormalizeLocaleTag(tag as Dynamic) as String
    raw = RokuText(tag).trim()
    if raw = "" then return ""
    clean = ""
    for i = 1 to Len(raw)
        ch = Mid(raw, i, 1)
        if ch = "." or ch = "@" then exit for
        if ch = "-"
            clean = clean + "_"
        else
            clean = clean + ch
        end if
    end for
    return LCase(clean.trim())
end function

function SplitLocaleParts(normalized as String) as Object
    parts = []
    if normalized = "" then return parts
    current = ""
    for i = 1 to Len(normalized)
        ch = Mid(normalized, i, 1)
        if ch = "_"
            if current <> ""
                parts.push(current)
                current = ""
            end if
        else
            current = current + ch
        end if
    end for
    if current <> "" then parts.push(current)
    return parts
end function

function AvailableLocales(localesMeta as Dynamic) as Object
    result = []
    if type(localesMeta) = "roAssociativeArray" and type(localesMeta.locales) = "roArray"
        for each code in localesMeta.locales
            clean = RokuText(code).trim()
            if clean <> "" then result.push(clean)
        end for
    end if
    if result.count() = 0 then return ["en", "ko"]
    return result
end function

function BuildSupportedLocaleMap(localesMeta as Dynamic) as Object
    supported = {}
    for each code in AvailableLocales(localesMeta)
        supported[LCase(code)] = code
    end for
    return supported
end function

function BuildLocaleAliasMap(localesMeta as Dynamic) as Object
    aliases = {
        zh_tw: "zh_TW"
        zh_hk: "zh_TW"
        zh_mo: "zh_TW"
        zh_hant: "zh_TW"
        zh_cn: "zh"
        zh_sg: "zh"
        zh_hans: "zh"
        no: "nb"
        nn: "nb"
        tl: "fil"
        iw: "he"
        in: "id"
        mo: "ro"
        sh: "hr"
    }
    if type(localesMeta) = "roAssociativeArray" and type(localesMeta.aliases) = "roAssociativeArray"
        for each key in localesMeta.aliases
            normKey = NormalizeLocaleTag(key)
            target = RokuText(localesMeta.aliases[key]).trim()
            if normKey <> "" and target <> "" then aliases[normKey] = target
        end for
    end if
    return aliases
end function

function MatchSupportedLocale(tag as Dynamic, localesMeta as Dynamic) as String
    normalized = NormalizeLocaleTag(tag)
    if normalized = "" then return ""

    supported = BuildSupportedLocaleMap(localesMeta)
    aliases = BuildLocaleAliasMap(localesMeta)
    parts = SplitLocaleParts(normalized)
    if parts.count() = 0 then return ""

    candidates = [normalized]
    if parts.count() >= 2
        pair = parts[0] + "_" + parts[1]
        if pair <> normalized then candidates.push(pair)
    end if
    if parts.count() >= 3
        langRegion = parts[0] + "_" + parts[2]
        if langRegion <> normalized then candidates.push(langRegion)
    end if
    if parts[0] <> normalized then candidates.push(parts[0])

    for each candidate in candidates
        if aliases.doesExist(candidate)
            target = aliases[candidate]
            if supported.doesExist(LCase(target)) then return supported[LCase(target)]
        end if
        if supported.doesExist(candidate) then return supported[candidate]
    end for
    return ""
end function

function ResolveRokuLocale(tag as Dynamic, localesMeta = invalid as Dynamic) as String
    matched = MatchSupportedLocale(tag, localesMeta)
    if matched <> "" then return matched
    return "en"
end function

function LocaleDisplayName(code as String, localesMeta as Dynamic) as String
    clean = RokuText(code).trim()
    if clean = "" then return "English"
    if type(localesMeta) = "roAssociativeArray" and type(localesMeta.locale_names) = "roAssociativeArray"
        label = RokuText(localesMeta.locale_names[clean])
        if label <> "" then return label
    end if
    if clean = "en" then return "English"
    if clean = "ko" then return "한국어"
    return clean
end function

function IsRtlLocale(code as String, localesMeta as Dynamic) as Boolean
    clean = LCase(RokuText(code).trim())
    if clean = "" then return false
    if type(localesMeta) = "roAssociativeArray" and type(localesMeta.rtl_locales) = "roArray"
        for each rtl in localesMeta.rtl_locales
            if LCase(RokuText(rtl).trim()) = clean then return true
        end for
        return false
    end if
    return clean = "ar" or clean = "he" or clean = "fa" or clean = "ur" or clean = "ps"
end function

function LoadLocalePack(locale as String) as Dynamic
    clean = RokuText(locale).trim()
    if clean = "" then return invalid
    targetFile = clean + ".json"
    files = ListDir("pkg:/assets/l10n")
    if type(files) <> "roList" and type(files) <> "roArray" then return invalid
    foundFile = ""
    for each entry in files
        if LCase(RokuText(entry)) = LCase(targetFile)
            foundFile = entry
            exit for
        end if
    end for
    if foundFile = "" then return invalid
    raw = ReadAsciiFile("pkg:/assets/l10n/" + foundFile)
    if raw = "" then return invalid
    parsed = ParseJSON(raw)
    if type(parsed) <> "roAssociativeArray" then return invalid
    return parsed
end function

function TranslateUI(key as String, localePack as Dynamic, fallbackPack as Dynamic, localStrings = invalid as Dynamic, language = "en" as String) as String
    if type(localePack) = "roAssociativeArray" and type(localePack.ui) = "roAssociativeArray"
        value = RokuText(localePack.ui[key])
        if value <> "" then return value
    end if
    if type(localStrings) = "roAssociativeArray"
        localMap = localStrings[language]
        if type(localMap) = "roAssociativeArray"
            value = RokuText(localMap[key])
            if value <> "" then return value
        end if
    end if
    if type(fallbackPack) = "roAssociativeArray" and type(fallbackPack.ui) = "roAssociativeArray"
        value = RokuText(fallbackPack.ui[key])
        if value <> "" then return value
    end if
    if type(localStrings) = "roAssociativeArray"
        enMap = localStrings["en"]
        if type(enMap) = "roAssociativeArray"
            value = RokuText(enMap[key])
            if value <> "" then return value
        end if
    end if
    return key
end function

function TranslateCategory(slug as String, localePack as Dynamic, fallbackPack as Dynamic) as String
    if type(localePack) = "roAssociativeArray" and type(localePack.categories) = "roAssociativeArray"
        value = RokuText(localePack.categories[slug])
        if value <> "" then return value
    end if
    if type(fallbackPack) = "roAssociativeArray" and type(fallbackPack.categories) = "roAssociativeArray"
        value = RokuText(fallbackPack.categories[slug])
        if value <> "" then return value
    end if
    return slug
end function

function TranslateInstitution(slug as String, localePack as Dynamic, fallbackPack as Dynamic, fallbackName = "" as String) as String
    if slug <> ""
        if type(localePack) = "roAssociativeArray" and type(localePack.institutions) = "roAssociativeArray"
            value = RokuText(localePack.institutions[slug])
            if value <> "" then return value
        end if
        if type(fallbackPack) = "roAssociativeArray" and type(fallbackPack.institutions) = "roAssociativeArray"
            value = RokuText(fallbackPack.institutions[slug])
            if value <> "" then return value
        end if
    end if
    if fallbackName <> "" then return fallbackName
    return slug
end function

function GalleryPreferences(saved as Dynamic, systemLocale = "" as String, localesMeta = invalid as Dynamic) as Object
    detectedLocale = ResolveRokuLocale(systemLocale, localesMeta)
    preferences = {
        interval: 60
        language: detectedLocale
        localeOverride: invalid
        favorites: []
        pinnedArtworkId: ""
        matStyle: "darkGallery"
        nightDim: "off"
        clockMode: "off"
    }
    if type(saved) <> "roAssociativeArray" then return preferences
    kind = type(saved.interval)
    if kind = "Integer" or kind = "roInt"
        for each duration in RotationIntervals()
            if saved.interval = duration then preferences.interval = duration
        end for
    end if

    overrideTag = RokuText(saved.localeOverride)
    if overrideTag <> ""
        matchedOverride = MatchSupportedLocale(overrideTag, localesMeta)
        if matchedOverride <> ""
            preferences.localeOverride = matchedOverride
            preferences.language = matchedOverride
        end if
    else
        savedLanguage = RokuText(saved.language)
        if savedLanguage <> "" and (not saved.doesExist("localeOverride") or systemLocale = "")
            matchedLanguage = MatchSupportedLocale(savedLanguage, localesMeta)
            if matchedLanguage <> "" and matchedLanguage <> "en"
                preferences.localeOverride = matchedLanguage
                preferences.language = matchedLanguage
            end if
        end if
    end if

    preferences.favorites = ArtworkRows({artworks: saved.favorites}, 40)
    preferences.pinnedArtworkId = RokuText(saved.pinnedArtworkId)

    matStyle = RokuText(saved.matStyle)
    for each style in MatStyles()
        if style = matStyle then preferences.matStyle = style
    end for

    nightDim = RokuText(saved.nightDim)
    for each mode in NightDimModes()
        if mode = nightDim then preferences.nightDim = mode
    end for

    clockMode = RokuText(saved.clockMode)
    for each mode in ClockModes()
        if mode = clockMode then preferences.clockMode = mode
    end for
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

function TogglePin(preferences as Object, artworkId as String) as Boolean
    if type(preferences) <> "roAssociativeArray" then return false
    if artworkId = ""
        preferences.pinnedArtworkId = ""
        return false
    end if
    if RokuText(preferences.pinnedArtworkId) = artworkId
        preferences.pinnedArtworkId = ""
        return false
    end if
    preferences.pinnedArtworkId = artworkId
    return true
end function

function IsArtworkPinned(preferences as Object, artworkId as String) as Boolean
    if type(preferences) <> "roAssociativeArray" or artworkId = "" then return false
    return RokuText(preferences.pinnedArtworkId) = artworkId
end function

function ResolveInitialArtwork(queue as Object, preferences as Object) as Dynamic
    pinnedId = ""
    if type(preferences) = "roAssociativeArray" then pinnedId = RokuText(preferences.pinnedArtworkId)
    if pinnedId <> ""
        index = ArtworkIndex(queue, pinnedId)
        if index >= 0 then return queue[index]
        preferences.pinnedArtworkId = ""
    end if
    return NextArtwork(queue, "", 1)
end function

function ShouldAutoRotate(preferences as Object, overlay as String, hasArtwork as Boolean) as Boolean
    if overlay <> "" or not hasArtwork then return false
    if type(preferences) <> "roAssociativeArray" then return false
    if preferences.interval <= 0 then return false
    if RokuText(preferences.pinnedArtworkId) <> "" then return false
    return true
end function

function IsLightMat(matStyle as String) as Boolean
    return matStyle = "warmLinen" or matStyle = "museumWhite"
end function

function ByteToHex(value as Integer) as String
    n = value
    if n < 0 then n = 0
    if n > 255 then n = 255
    digits = "0123456789ABCDEF"
    hi = n \ 16
    lo = n mod 16
    return Mid(digits, hi + 1, 1) + Mid(digits, lo + 1, 1)
end function

function MatPaletteColors(matStyle as String, dominantHex as String) as Object
    if matStyle = "warmLinen"
        return {outer: "0xEAE2D3FF", bevel: "0xC9BEA9FF", inner: "0xE3DAC9FF"}
    else if matStyle = "museumWhite"
        return {outer: "0xF4F2ECFF", bevel: "0xD5D0C5FF", inner: "0xECE9E1FF"}
    else if matStyle = "charcoalMatte"
        return {outer: "0x1E1F22FF", bevel: "0x34363BFF", inner: "0x141518FF"}
    end if
    rgb = ParseHexColor(dominantHex)
    if rgb <> invalid
        orVal = Int(14 + rgb.r * 0.08)
        ogVal = Int(13 + rgb.g * 0.08)
        obVal = Int(12 + rgb.b * 0.08)
        brVal = orVal + 20
        bgVal = ogVal + 18
        bbVal = obVal + 16
        irVal = Int(10 + rgb.r * 0.04)
        igVal = Int(9 + rgb.g * 0.04)
        ibVal = Int(9 + rgb.b * 0.04)
        return {
            outer: "0x" + ByteToHex(orVal) + ByteToHex(ogVal) + ByteToHex(obVal) + "FF"
            bevel: "0x" + ByteToHex(brVal) + ByteToHex(bgVal) + ByteToHex(bbVal) + "FF"
            inner: "0x" + ByteToHex(irVal) + ByteToHex(igVal) + ByteToHex(ibVal) + "FF"
        }
    end if
    return {outer: "0x1C1814FF", bevel: "0x393027FF", inner: "0x121110FF"}
end function

function EffectiveDimOpacity(nightDim as String, screensaverMode as Boolean) as Float
    if nightDim = "dim45" then return 0.55
    if nightDim = "dim70" then return 0.30
    if screensaverMode then return 0.18
    return 0.0
end function

function ClockCornerPosition(stepIndex as Integer) as Object
    s = stepIndex
    if s < 0 then s = 0
    corner = s mod 4
    drift = ((s \ 4) mod 3) * 6
    if corner = 0
        return {x: 1660 - drift, y: 964 - drift, align: "right"}
    else if corner = 1
        return {x: 80 + drift, y: 964 - drift, align: "left"}
    else if corner = 2
        return {x: 80 + drift, y: 72 + drift, align: "left"}
    end if
    return {x: 1660 - drift, y: 72 + drift, align: "right"}
end function

function FormatClockTime(hours as Integer, minutes as Integer) as String
    h = hours mod 24
    if h < 0 then h = h + 24
    mn = minutes mod 60
    if mn < 0 then mn = mn + 60
    hStr = h.toStr().trim()
    if h < 10 then hStr = "0" + hStr
    mStr = mn.toStr().trim()
    if mn < 10 then mStr = "0" + mStr
    return hStr + ":" + mStr
end function

function BuildStartupState(data as Dynamic) as Object
    payload = {}
    if type(data) = "roAssociativeArray" then payload = data
    screensaverMode = false
    if payload.screensaverMode = true then screensaverMode = true
    disk = {}
    if type(payload.offline) = "roAssociativeArray" then disk = payload.offline
    localesMeta = invalid
    if type(payload.localesMeta) = "roAssociativeArray" then localesMeta = payload.localesMeta
    systemLocale = RokuText(payload.systemLocale)
    detectedLocale = ResolveRokuLocale(systemLocale, localesMeta)
    starter = ArtworkRows(payload.catalog, 250)
    preferences = GalleryPreferences(payload.saved, systemLocale, localesMeta)
    initialQueue = GalleryQueue(starter, [], preferences.favorites, "for_you", disk, true, {})
    hadPin = RokuText(preferences.pinnedArtworkId) <> ""
    initialArtwork = ResolveInitialArtwork(initialQueue, preferences)
    pinCleared = hadPin and RokuText(preferences.pinnedArtworkId) = ""
    return {
        screensaverMode: screensaverMode
        starter: starter
        disk: disk
        localesMeta: localesMeta
        systemLocale: systemLocale
        detectedLocale: detectedLocale
        preferences: preferences
        initialArtwork: initialArtwork
        pinCleared: pinCleared
        dimOpacity: EffectiveDimOpacity(preferences.nightDim, screensaverMode)
        showHintsOnLaunch: not screensaverMode
    }
end function

function GalleryKey(key as String, press as Boolean, overlay as String, hasArtwork as Boolean, screensaverMode = false as Boolean) as String
    if not press then return ""
    key = LCase(key)
    if overlay <> ""
        if key <> "back" then return ""
        if overlay = "placard" or overlay = "menu" then return "close"
        return "menu"
    end if
    if screensaverMode and key = "back" then return ""
    if key = "down" then return "menu"
    if not hasArtwork then return ""
    if key = "left" or key = "rewind" then return "previous"
    if key = "right" or key = "fastforward" then return "next"
    if key = "up" then return "favorite"
    if key = "ok" then return "placard"
    if key = "play" then return "pin"
    return ""
end function
