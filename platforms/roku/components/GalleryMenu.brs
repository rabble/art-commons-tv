sub ShowOverlay(view as String)
    m.overlay = view
    m.nodes.overlay.visible = true
    m.nodes.placard.visible = view = "placard"
    m.nodes.panelSubtitle.visible = view = "menu"
    m.nodes.rotation.control = "stop"
    m.nodes.hints.visible = false
    m.nodes.clockLabel.visible = false
    choices = []
    focus = 0
    if view = "placard"
        m.nodes.panelTitle.text = Translate("placard_title")
        FillPlacard()
        favoriteKey = "placard_like"
        if ArtworkIndex(m.preferences.favorites, CurrentId()) >= 0 then favoriteKey = "remove_favorite"
        choices.push({action: "favorite", label: Translate(favoriteKey)})
        pinStateKey = "pin_off"
        if IsArtworkPinned(m.preferences, CurrentId()) then pinStateKey = "pin_active"
        choices.push({action: "pin", label: Translate("settings_pin_artwork") + "  ·  " + Translate(pinStateKey)})
        choices.push({action: "close", label: Translate("placard_close")})
    else if view = "menu"
        m.nodes.panelTitle.text = Translate("app_title")
        m.nodes.panelSubtitle.text = FeedLabel(m.feed)
        choices.push({action: "feed", value: "for_you", label: FeedLabel("for_you")})
        choices.push({action: "exhibitions", label: Translate("shelf_exhibitions")})
        choices.push({action: "palettes", label: Translate("shelf_palettes")})
        choices.push({action: "feed", value: "favorites", label: FeedLabel("favorites")})
        choices.push({action: "categories", label: Translate("shelf_categories")})
        if m.current <> invalid
            pinStateKey = "pin_off"
            if IsArtworkPinned(m.preferences, CurrentId()) then pinStateKey = "pin_active"
            choices.push({action: "pin", label: Translate("settings_pin_artwork") + "  ·  " + Translate(pinStateKey)})
        end if
        choices.push({action: "mat", label: Translate("settings_mat_style") + "  ·  " + Translate(MatStyleKey(m.preferences.matStyle))})
        choices.push({action: "nightDim", label: Translate("settings_night_dim") + "  ·  " + Translate(NightDimKey(m.preferences.nightDim))})
        choices.push({action: "clock", label: Translate("settings_clock") + "  ·  " + Translate(ClockModeKey(m.preferences.clockMode))})
        choices.push({action: "rotation", label: Translate("settings_rotation") + "  ·  " + Translate("interval_" + m.preferences.interval.toStr())})
        choices.push({action: "language", label: Translate("settings_language") + "  ·  " + LanguageSummaryLabel()})
        if not m.online or m.current = invalid
            choices.push({action: "retry", label: Translate("empty_action_retry")})
        end if
        if m.menuIndex < choices.count() then focus = m.menuIndex
    else if view = "exhibitions"
        m.nodes.panelTitle.text = Translate("shelf_exhibitions")
        for each exhibition in CuratedExhibitions()
            value = "exh:" + exhibition.slug
            if value = m.feed then focus = choices.count()
            choices.push({action: "feed", value: value, label: Translate(exhibition.titleKey)})
        end for
    else if view = "palettes"
        m.nodes.panelTitle.text = Translate("shelf_palettes")
        for each slug in PaletteSlugs()
            value = "pal:" + slug
            if value = m.feed then focus = choices.count()
            choices.push({action: "feed", value: value, label: Translate("palette_" + slug)})
        end for
    else if view = "categories"
        m.nodes.panelTitle.text = Translate("shelf_categories")
        catSource = invalid
        if type(m.enLocalePack) = "roAssociativeArray" and type(m.enLocalePack.categories) = "roAssociativeArray"
            catSource = m.enLocalePack.categories
        else if type(m.localePack) = "roAssociativeArray" and type(m.localePack.categories) = "roAssociativeArray"
            catSource = m.localePack.categories
        end if
        if type(catSource) = "roAssociativeArray"
            for each key in catSource
                value = "cat:" + key
                if value = m.feed then focus = choices.count()
                choices.push({action: "feed", value: value, label: TranslateCategory(key, m.localePack, m.enLocalePack)})
            end for
        end if
    else if view = "mat"
        m.nodes.panelTitle.text = Translate("settings_mat_style")
        for each style in MatStyles()
            if style = m.preferences.matStyle then focus = choices.count()
            choices.push({action: "matStyle", value: style, label: Translate(MatStyleKey(style))})
        end for
    else if view = "nightDim"
        m.nodes.panelTitle.text = Translate("settings_night_dim")
        for each mode in NightDimModes()
            if mode = m.preferences.nightDim then focus = choices.count()
            choices.push({action: "nightDimMode", value: mode, label: Translate(NightDimKey(mode))})
        end for
    else if view = "clock"
        m.nodes.panelTitle.text = Translate("settings_clock")
        for each mode in ClockModes()
            if mode = m.preferences.clockMode then focus = choices.count()
            choices.push({action: "clockMode", value: mode, label: Translate(ClockModeKey(mode))})
        end for
    else if view = "rotation"
        m.nodes.panelTitle.text = Translate("settings_rotation")
        for each duration in RotationIntervals()
            if duration = m.preferences.interval then focus = choices.count()
            choices.push({action: "duration", value: duration, label: Translate("interval_" + duration.toStr())})
        end for
    else if view = "language"
        m.nodes.panelTitle.text = Translate("settings_language")
        autoLabel = Translate("language_auto") + " (" + LocaleDisplayName(m.detectedLocale, m.localesMeta) + ")"
        if m.preferences.localeOverride = invalid then focus = 0
        choices.push({action: "locale", value: "", label: autoLabel})
        for each code in AvailableLocales(m.localesMeta)
            if m.preferences.localeOverride = code then focus = choices.count()
            choices.push({action: "locale", value: code, label: LocaleDisplayName(code, m.localesMeta)})
        end for
    end if
    m.choices = choices
    if m.preferences.language = "ko" or view = "language"
        korean = m.top.findNode("koBody")
        m.nodes.menu.font = korean
        m.nodes.menu.focusedFont = korean
    else
        m.nodes.menu.font = m.menuFont
        m.nodes.menu.focusedFont = m.menuFocusedFont
    end if

    content = CreateObject("roSGNode", "ContentNode")
    for each choice in choices
        item = content.createChild("ContentNode")
        item.title = choice.label
    end for
    if view = "placard"
        m.nodes.menu.translation = [1138, 785]
        m.nodes.menu.numRows = 3
    else
        m.nodes.menu.translation = [1138, 228]
        m.nodes.menu.numRows = 10
    end if
    m.nodes.menu.content = content
    m.nodes.menu.setFocus(true)
    m.nodes.menu.jumpToItem = focus
end sub

function MatStyleKey(style as String) as String
    if style = "warmLinen" then return "mat_warm_linen"
    if style = "museumWhite" then return "mat_museum_white"
    if style = "charcoalMatte" then return "mat_charcoal_matte"
    return "mat_dark_gallery"
end function

function NightDimKey(mode as String) as String
    if mode = "dim70" then return "dim_70"
    if mode = "dim45" then return "dim_45"
    return "dim_off"
end function

function ClockModeKey(mode as String) as String
    if mode = "minimal" then return "clock_minimal"
    return "clock_off"
end function

function LanguageSummaryLabel() as String
    if m.preferences.localeOverride = invalid
        return Translate("language_auto") + " (" + LocaleDisplayName(m.detectedLocale, m.localesMeta) + ")"
    end if
    return LocaleDisplayName(m.preferences.language, m.localesMeta)
end function

function FeedLabel(feed as String) as String
    if Left(feed, 4) = "cat:"
        return TranslateCategory(Mid(feed, 5), m.localePack, m.enLocalePack)
    else if Left(feed, 4) = "exh:"
        return Translate("exh_" + Mid(feed, 5))
    else if Left(feed, 4) = "pal:"
        return Translate("palette_" + Mid(feed, 5))
    end if
    return Translate("feed_" + feed)
end function

sub FillPlacard()
    art = m.current
    m.nodes.artTitle.text = art.title
    byline = art.artist
    if art.year <> ""
        if byline <> "" then byline = byline + "  ·  "
        byline = byline + art.year
    end if
    m.nodes.artByline.text = byline
    m.nodes.artMedium.text = art.medium
    m.nodes.artCollection.text = TranslateInstitution(art.institution_slug, m.localePack, m.enLocalePack, art.source_institution)
    location = ""
    if art.depicted_location <> invalid
        location = RokuText(art.depicted_location[m.preferences.language])
        if location = "" then location = RokuText(art.depicted_location.en)
    end if
    m.nodes.artLocation.text = location
    licenseKey = "placard_pd_badge"
    if art.license = "CC0 1.0" then licenseKey = "placard_cc0_badge"
    m.nodes.artLicense.text = Translate(licenseKey)
    m.nodes.artSource.text = art.source_url
end sub

sub CloseOverlay()
    m.overlay = ""
    m.nodes.overlay.visible = false
    m.top.setFocus(true)
    queue = CurrentQueue()
    if ArtworkIndex(queue, CurrentId()) < 0
        ShowArtwork(ResolveInitialArtwork(queue, m.preferences))
    else
        ResetRotation()
    end if
    ApplyClock()
    if not m.screensaverMode then ShowHints()
end sub

sub OnMenuChoice(event as Object)
    if m.overlay = "" then return
    index = event.getData()
    if index < 0 or index >= m.choices.count() then return
    choice = m.choices[index]
    if m.overlay = "menu" then m.menuIndex = index
    if choice.action = "feed"
        SelectFeed(choice.value)
    else if choice.action = "exhibitions" or choice.action = "palettes" or choice.action = "categories" or choice.action = "mat" or choice.action = "nightDim" or choice.action = "clock" or choice.action = "rotation" or choice.action = "language"
        ShowOverlay(choice.action)
    else if choice.action = "favorite"
        ChangeFavorite()
        CloseOverlay()
    else if choice.action = "pin"
        ChangePin()
        CloseOverlay()
    else if choice.action = "close"
        CloseOverlay()
    else if choice.action = "matStyle"
        ChangeMatStyle(choice.value)
        ShowOverlay("menu")
    else if choice.action = "nightDimMode"
        ChangeNightDim(choice.value)
        ShowOverlay("menu")
    else if choice.action = "clockMode"
        ChangeClockMode(choice.value)
        ShowOverlay("menu")
    else if choice.action = "duration"
        ChangeRotation(choice.value)
        ShowOverlay("menu")
    else if choice.action = "locale"
        ChangeLanguage(choice.value)
        ShowOverlay("menu")
    else if choice.action = "retry"
        CloseOverlay()
        RetryNow()
    end if
end sub
