sub Main()
    LaunchGallery(false)
end sub

sub RunScreenSaver(params = invalid as Object)
    if params <> invalid then m.screensaverParams = params
    LaunchGallery(true)
end sub

sub LaunchGallery(screensaverMode as Boolean)
    registry = CreateObject("roRegistrySection", "art-commons-tv-gallery-v1")
    saved = invalid
    if registry <> invalid
        value = registry.read("preferences")
        if value <> invalid and value <> "" then saved = ParseJSON(value)
    end if

    systemLocale = ""
    deviceInfo = CreateObject("roDeviceInfo")
    if deviceInfo <> invalid
        detected = deviceInfo.GetCurrentLocale()
        if type(detected) = "String" or type(detected) = "roString" then systemLocale = detected
    end if

    catalog = ReadBundledJson("pkg:/assets/starter-catalog.json")
    localesMeta = ReadBundledJson("pkg:/assets/locales-meta.json")
    localStrings = ReadBundledJson("pkg:/assets/strings-roku.json")
    enLocalePack = ReadBundledJson("pkg:/assets/l10n/en.json")

    activeLocale = ResolveStartupLocale(saved, systemLocale, localesMeta)
    localePack = enLocalePack
    if activeLocale <> "en"
        loadedPack = ReadBundledJson("pkg:/assets/l10n/" + activeLocale + ".json")
        if type(loadedPack) = "roAssociativeArray" then localePack = loadedPack
    end if
    offline = ListOfflineArtworkIds("pkg:/assets/offline")

    port = CreateObject("roMessagePort")
    screen = CreateObject("roSGScreen")
    screen.setMessagePort(port)
    scene = screen.createScene("GalleryScene")
    if scene = invalid then return
    scene.observeField("preferencesChanged", port)
    scene.observeField("exitRequested", port)
    screen.show()
    scene.startup = {
        catalog: catalog
        localesMeta: localesMeta
        systemLocale: systemLocale
        enLocalePack: enLocalePack
        localePack: localePack
        localePackCode: activeLocale
        localStrings: localStrings
        offline: offline
        saved: saved
        screensaverMode: screensaverMode
    }

    while true
        event = wait(0, port)
        if type(event) = "roSGScreenEvent"
            if event.isScreenClosed() then exit while
        else if type(event) = "roSGNodeEvent"
            field = event.getField()
            if field = "preferencesChanged" and registry <> invalid
                if registry.write("preferences", event.getData())
                    scene.saveFailed = not registry.flush()
                else
                    scene.saveFailed = true
                end if
            else if field = "exitRequested" and event.getData() = true
                screen.close()
            end if
        end if
    end while
end sub

function ResolveStartupLocale(saved as Dynamic, systemLocale as String, localesMeta as Dynamic) as String
    if type(saved) = "roAssociativeArray"
        overrideVal = saved.localeOverride
        if type(overrideVal) = "String" or type(overrideVal) = "roString"
            if overrideVal.trim() <> ""
                matched = MatchMainLocale(overrideVal, localesMeta)
                if matched <> "" then return matched
            end if
        else if not saved.doesExist("localeOverride")
            langVal = saved.language
            if type(langVal) = "String" or type(langVal) = "roString"
                if langVal.trim() <> "" and langVal.trim() <> "en"
                    matched = MatchMainLocale(langVal, localesMeta)
                    if matched <> "" then return matched
                end if
            end if
        end if
    end if
    return ResolveRokuLocale(systemLocale, localesMeta)
end function

function ResolveRokuLocale(tag as Dynamic, localesMeta as Dynamic) as String
    matched = MatchMainLocale(tag, localesMeta)
    if matched <> "" then return matched
    return "en"
end function

function MatchMainLocale(tag as Dynamic, localesMeta as Dynamic) as String
    if type(tag) <> "String" and type(tag) <> "roString" then return ""
    raw = tag.trim()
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
    normalized = LCase(clean.trim())
    if normalized = "" then return ""

    supported = {}
    if type(localesMeta) = "roAssociativeArray" and type(localesMeta.locales) = "roArray"
        for each code in localesMeta.locales
            if type(code) = "String" or type(code) = "roString"
                trimmed = code.trim()
                if trimmed <> "" then supported[LCase(trimmed)] = trimmed
            end if
        end for
    end if
    if supported.count() = 0
        supported["en"] = "en"
        supported["ko"] = "ko"
    end if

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
            target = localesMeta.aliases[key]
            if type(target) = "String" or type(target) = "roString"
                normKey = ""
                for j = 1 to Len(key)
                    kch = Mid(key, j, 1)
                    if kch = "-" then normKey = normKey + "_" else normKey = normKey + kch
                end for
                normKey = LCase(normKey.trim())
                if normKey <> "" and target.trim() <> "" then aliases[normKey] = target.trim()
            end if
        end for
    end if

    parts = []
    part = ""
    for i = 1 to Len(normalized)
        ch = Mid(normalized, i, 1)
        if ch = "_"
            if part <> ""
                parts.push(part)
                part = ""
            end if
        else
            part = part + ch
        end if
    end for
    if part <> "" then parts.push(part)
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

function ReadBundledJson(path as String) as Dynamic
    raw = ReadAsciiFile(path)
    if raw = "" then return invalid
    return ParseJSON(raw)
end function

function ListOfflineArtworkIds(dirPath as String) as Object
    offline = {}
    files = ListDir(dirPath)
    if type(files) <> "roList" and type(files) <> "roArray" then return offline
    for each file in files
        if Right(file, 4) = ".jpg" then offline[Left(file, Len(file) - 4)] = true
    end for
    return offline
end function
