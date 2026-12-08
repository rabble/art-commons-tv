sub Init()
    m.nodes = {}
    for each id in ["preview", "artwork", "emptyState", "emptyTitle", "emptyHint", "loading", "hints", "hintText", "notice", "noticeText", "overlay", "panelTitle", "panelSubtitle", "placard", "artTitle", "artByline", "artMedium", "artCollection", "artLocation", "artLicense", "artSource", "menu", "rotation", "loadTimeout", "retry", "hintTimeout", "noticeTimeout"]
        m.nodes[id] = m.top.findNode(id)
    end for
    m.fonts = {}
    for each id in ["panelTitle", "panelSubtitle", "emptyTitle", "emptyHint", "loading", "hintText", "noticeText", "artCollection", "artLocation", "artLicense"]
        m.fonts[id] = m.nodes[id].font
    end for
    m.menuFont = m.nodes.menu.font
    m.menuFocusedFont = m.nodes.menu.focusedFont
    m.nodes.preview.observeFieldScoped("loadStatus", "OnPreview", ["uri"])
    m.nodes.artwork.observeFieldScoped("loadStatus", "OnArtworkImage", ["uri"])
    m.nodes.rotation.observeFieldScoped("fire", "OnRotation")
    m.nodes.loadTimeout.observeFieldScoped("fire", "OnLoadTimeout")
    m.nodes.retry.observeFieldScoped("fire", "OnRetry")
    m.nodes.hintTimeout.observeFieldScoped("fire", "OnHintsTimeout")
    m.nodes.noticeTimeout.observeFieldScoped("fire", "OnNoticeTimeout")
    m.nodes.menu.observeFieldScoped("itemSelected", "OnMenuChoice")
end sub

sub OnStartup()
    if m.preferences <> invalid then return
    data = m.top.startup
    m.starter = ArtworkRows(data.catalog, 250)
    m.live = []
    m.disk = data.offline
    m.translations = data.translations
    m.localStrings = data.localStrings
    m.preferences = GalleryPreferences(data.saved)
    m.previousDuration = m.preferences.interval
    if m.previousDuration = 0 then m.previousDuration = 60
    m.feed = "for_you"
    m.cursor = ""
    m.feedDone = false
    m.epoch = 0
    m.online = false
    m.failed = {}
    m.imageFailures = 0
    m.direction = 1
    m.overlay = ""
    m.remoteUri = ""
    m.previewUri = ""

    ApplyLanguage()
    m.top.setFocus(true)
    ShowArtwork(NextArtwork(CurrentQueue(), "", 1))
    ShowHints()
    RequestFeed(true)
end sub

function Translate(key as String) as String
    language = m.preferences.language
    value = RokuText(m.translations.ui[language][key])
    if value <> "" then return value
    return RokuText(m.localStrings[language][key])
end function

sub ApplyLanguage()
    korean = m.preferences.language = "ko"
    body = m.top.findNode("koBody")
    heading = m.top.findNode("koHeading")
    for each id in m.fonts
        font = m.fonts[id]
        if korean
            font = body
            if id = "panelTitle" or id = "emptyTitle" then font = heading
        end if
        m.nodes[id].font = font
    end for
    m.nodes.loading.text = Translate("loading_artwork")
    m.nodes.hintText.text = "‹ " + Translate("hint_prev") + "    › " + Translate("hint_next") + "       " + Translate("hint_ok_info") + "       " + Translate("hint_down_menu")
end sub

function CurrentQueue() as Object
    return GalleryQueue(m.starter, m.live, m.preferences.favorites, m.feed, m.disk, not m.online, m.failed)
end function

function CurrentId() as String
    if m.current = invalid then return ""
    return m.current.id
end function

sub SelectFeed(feed as String)
    if feed <> m.feed
        m.feed = feed
        m.cursor = ""
        m.live = []
        m.epoch = m.epoch + 1
        m.failed = {}
        m.imageFailures = 0
        m.feedDone = false
        m.nodes.retry.control = "stop"
        m.direction = 1
        ShowArtwork(NextArtwork(CurrentQueue(), "", 1))
    end if
    CloseOverlay()
    RequestFeed(false)
end sub

sub MoveArtwork(direction as Integer)
    m.direction = direction
    nextArt = NextArtwork(CurrentQueue(), CurrentId(), direction)
    if nextArt = invalid
        ShowArtwork(invalid)
    else if nextArt.id <> CurrentId()
        ShowArtwork(nextArt)
    else
        ResetRotation()
    end if
    RequestFeed(false)
end sub

sub ShowArtwork(art as Dynamic)
    m.nodes.loadTimeout.control = "stop"
    m.remoteUri = ""
    m.previewUri = ""
    m.nodes.artwork.uri = ""
    m.nodes.preview.uri = ""
    m.current = art
    m.nodes.emptyState.visible = art = invalid
    m.nodes.loading.visible = art <> invalid
    if art = invalid
        if m.feed = "favorites" and m.preferences.favorites.count() = 0
            m.nodes.emptyTitle.text = Translate("empty_favorites_title")
            m.nodes.emptyHint.text = Translate("empty_favorites_body") + Chr(10) + Translate("hint_down_menu")
        else
            m.nodes.emptyTitle.text = Translate("empty_offline_title")
            m.nodes.emptyHint.text = Translate("hint_down_menu")
        end if
        MarkReady()
    else
        if m.disk.doesExist(art.id)
            m.previewUri = "pkg:/assets/offline/" + art.id + ".jpg"
            m.nodes.preview.uri = m.previewUri
        end if
        if m.online then BeginRemoteImage(art.image_url)
    end if
    ResetRotation()
end sub

sub BeginRemoteImage(uri as String)
    m.nodes.loadTimeout.control = "stop"
    m.remoteUri = uri
    m.nodes.loadTimeout.duration = 8
    m.nodes.loadTimeout.control = "start"
    m.nodes.artwork.uri = uri
end sub

sub OnPreview(event as Object)
    if m.previewUri = "" or event.getInfo().uri <> m.previewUri then return
    if event.getData() = "ready"
        m.nodes.loading.visible = false
        MarkReady()
    else if event.getData() = "failed"
        m.previewUri = ""
        m.disk.delete(CurrentId())
        if m.remoteUri = "" then FailArtwork()
    end if
end sub

sub OnArtworkImage(event as Object)
    if m.remoteUri = "" or event.getInfo().uri <> m.remoteUri then return
    if event.getData() = "ready"
        m.nodes.loadTimeout.control = "stop"
        m.nodes.loading.visible = false
        m.imageFailures = 0
        MarkReady()
    else if event.getData() = "failed"
        OnLoadTimeout()
    end if
end sub

sub OnLoadTimeout()
    if m.remoteUri = "" or m.current = invalid then return
    if m.previewUri = "" and m.current.thumb_url <> "" and m.remoteUri <> m.current.thumb_url
        BeginRemoteImage(m.current.thumb_url)
        return
    end if
    m.nodes.loadTimeout.control = "stop"
    m.remoteUri = ""
    m.nodes.artwork.uri = ""
    m.imageFailures = m.imageFailures + 1
    if m.imageFailures >= 3
        m.online = false
        m.nodes.retry.control = "start"
        ShowNotice("toast_offline_fallback")
    end if
    if m.previewUri = "" then FailArtwork()
end sub

sub FailArtwork()
    if m.failed.count() >= 300 then m.failed = {}
    m.failed[CurrentId()] = true
    if m.overlay = "" then MoveArtwork(m.direction)
end sub

sub ResetRotation()
    m.nodes.rotation.control = "stop"
    if m.overlay <> "" or m.current = invalid or m.preferences.interval = 0 then return
    m.nodes.rotation.duration = m.preferences.interval
    m.nodes.rotation.control = "start"
end sub

sub OnRotation()
    if m.overlay = "" and m.preferences.interval > 0 then MoveArtwork(1)
end sub

sub OnRetry()
    m.feedDone = false
    RequestFeed(true)
end sub

sub RequestFeed(force as Boolean)
    if m.feedTask <> invalid or m.feedDone then return
    if m.feed = "favorites" and (m.online or not force) then return
    if not force and m.nodes.retry.control = "start" then return
    if not force and m.live.count() > 0
        index = ArtworkIndex(m.live, CurrentId())
        if index < 0 or index < m.live.count() - 10 then return
    end if
    feed = m.feed
    cursor = m.cursor
    if feed = "favorites"
        feed = "for_you"
        cursor = ""
    end if
    m.feedTask = CreateObject("roSGNode", "FeedTask")
    m.feedTask.request = {feed: feed, cursor: cursor, generation: m.epoch}
    m.feedTask.observeFieldScoped("result", "OnFeedResult")
    m.feedTask.control = "run"
end sub

sub OnFeedResult(event as Object)
    result = event.getData()
    m.feedTask.unobserveFieldScoped("result")
    m.feedTask = invalid
    if result.generation <> m.epoch
        RequestFeed(true)
        return
    end if
    if not result.ok
        m.nodes.retry.control = "stop"
        m.nodes.retry.control = "start"
        if not m.online and m.current <> invalid then ShowNotice("toast_offline_fallback")
        return
    end if

    wasOffline = not m.online
    m.online = true
    m.nodes.retry.control = "stop"
    if wasOffline
        m.failed = {}
        m.imageFailures = 0
    end if
    if m.feed <> "favorites"
        m.cursor = result.cursor
        m.feedDone = m.cursor = ""
        m.live = MergeLiveRows(m.live, result.rows, 80)
    end if
    if m.overlay = ""
        if m.current = invalid
            ShowArtwork(NextArtwork(CurrentQueue(), "", 1))
        else if wasOffline and m.previewUri <> ""
            BeginRemoteImage(m.current.image_url)
        end if
    end if
end sub

sub RetryNow()
    m.failed = {}
    m.imageFailures = 0
    m.feedDone = false
    m.nodes.retry.control = "stop"
    RequestFeed(true)
    if m.online then ShowArtwork(NextArtwork(CurrentQueue(), "", 1))
end sub

sub MarkReady()
    if m.ready = true then return
    m.ready = true
    m.top.signalBeacon("AppLaunchComplete")
end sub

sub ShowHints()
    m.nodes.hintTimeout.control = "stop"
    m.nodes.hints.visible = m.current <> invalid
    if m.nodes.hints.visible then m.nodes.hintTimeout.control = "start"
end sub

sub OnHintsTimeout()
    m.nodes.hints.visible = false
end sub

sub ShowNotice(key as String)
    m.nodes.noticeTimeout.control = "stop"
    m.nodes.noticeText.text = Translate(key)
    m.nodes.notice.visible = true
    m.nodes.noticeTimeout.control = "start"
end sub

sub OnNoticeTimeout()
    m.nodes.notice.visible = false
end sub

sub OnSaveFailed()
    if m.top.saveFailed then ShowNotice("save_failed")
end sub

sub ChangeFavorite()
    if m.current = invalid then return
    candidate = ToggleFavorite(m.preferences.favorites, m.current)
    if candidate.count() > 40 or Len(FormatJSON(candidate)) > 20000
        ShowNotice("favorite_limit")
        return
    end if
    removed = candidate.count() < m.preferences.favorites.count()
    m.preferences.favorites = candidate
    SavePreferences()
    if removed
        ShowNotice("toast_unfavorited")
        if m.feed = "favorites" and m.overlay = "" then MoveArtwork(1)
    else
        ShowNotice("toast_favorited")
    end if
end sub

sub ChangeRotation(duration as Integer)
    if duration > 0 then m.previousDuration = duration
    m.preferences.interval = duration
    SavePreferences()
    ResetRotation()
end sub

sub SavePreferences()
    m.top.preferencesChanged = FormatJSON(m.preferences)
end sub

function onKeyEvent(key as String, press as Boolean) as Boolean
    if m.preferences = invalid then return false
    action = GalleryKey(key, press, m.overlay, m.current <> invalid)
    if action = "" then return false
    if action = "previous"
        MoveArtwork(-1)
        ShowHints()
    else if action = "next"
        MoveArtwork(1)
        ShowHints()
    else if action = "favorite"
        ChangeFavorite()
    else if action = "placard" or action = "menu"
        if m.overlay = "" then m.menuIndex = 0
        ShowOverlay(action)
    else if action = "close"
        CloseOverlay()
    else if action = "pause"
        if m.preferences.interval = 0
            ChangeRotation(m.previousDuration)
            ShowNotice("interval_" + m.previousDuration.toStr())
        else
            ChangeRotation(0)
            ShowNotice("interval_0")
        end if
    end if
    return true
end function
