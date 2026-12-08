sub Init()
    m.top.functionName = "LoadGalleryPage"
end sub

sub LoadGalleryPage()
    request = m.top.request
    result = {generation: request.generation, ok: false}
    port = CreateObject("roMessagePort")
    transfer = CreateObject("roUrlTransfer")
    transfer.setMessagePort(port)
    transfer.setCertificatesFile("common:/certs/ca-bundle.crt")
    transfer.enablePeerVerification(true)
    transfer.enableHostVerification(true)
    transfer.addHeader("Accept", "application/json")
    url = "https://media.artcommonstv.rabblelabs.com/api/feed?limit=30&feed=" + transfer.escape(request.feed)
    if request.cursor <> "" then url = url + "&cursor=" + transfer.escape(request.cursor)
    transfer.setUrl(url)

    if transfer.asyncGetToString()
        event = wait(8000, port)
        if type(event) = "roUrlEvent"
            if event.getResponseCode() = 200
                body = event.getString()
                if Len(body) <= 1048576
                    payload = ParseJSON(body)
                    if type(payload) = "roAssociativeArray"
                        if type(payload.artworks) = "roArray" and RokuText(payload.feed) = request.feed
                            result.ok = true
                            result.rows = ArtworkRows(payload, 30)
                            result.cursor = PageCursor(payload, request.cursor)
                        end if
                    end if
                end if
            end if
        else
            transfer.asyncCancel()
        end if
    end if
    m.top.result = result
end sub
