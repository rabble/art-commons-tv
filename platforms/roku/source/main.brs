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

    catalog = ReadBundledJson("pkg:/assets/starter-catalog.json")
    translations = ReadBundledJson("pkg:/assets/strings.json")
    localStrings = ReadBundledJson("pkg:/assets/strings-roku.json")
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
        translations: translations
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
