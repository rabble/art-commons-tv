sub Main()
    registry = CreateObject("roRegistrySection", "art-commons-tv-gallery-v1")
    saved = invalid
    if registry <> invalid
        value = registry.read("preferences")
        if value <> "" then saved = ParseJSON(value)
    end if

    catalog = ParseJSON(ReadAsciiFile("pkg:/assets/starter-catalog.json"))
    translations = ParseJSON(ReadAsciiFile("pkg:/assets/strings.json"))
    localStrings = ParseJSON(ReadAsciiFile("pkg:/assets/strings-roku.json"))
    offline = {}
    for each file in ListDir("pkg:/assets/offline")
        if Right(file, 4) = ".jpg" then offline[Left(file, Len(file) - 4)] = true
    end for

    port = CreateObject("roMessagePort")
    screen = CreateObject("roSGScreen")
    screen.setMessagePort(port)
    scene = screen.createScene("GalleryScene")
    if scene = invalid then return
    scene.observeField("preferencesChanged", port)
    screen.show()
    scene.startup = {catalog: catalog, translations: translations, localStrings: localStrings, offline: offline, saved: saved}

    while true
        event = wait(0, port)
        if type(event) = "roSGScreenEvent"
            if event.isScreenClosed() then exit while
        else if type(event) = "roSGNodeEvent"
            if event.getField() = "preferencesChanged" and registry <> invalid
                if registry.write("preferences", event.getData())
                    scene.saveFailed = not registry.flush()
                else
                    scene.saveFailed = true
                end if
            end if
        end if
    end while
end sub
