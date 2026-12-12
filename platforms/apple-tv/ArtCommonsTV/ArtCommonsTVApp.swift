import SwiftUI

@main
struct ArtCommonsTVApp: App {
    @StateObject private var store: GalleryStore

    init() {
        URLCache.shared = URLCache(
            memoryCapacity: 64 * 1024 * 1024,
            diskCapacity: 256 * 1024 * 1024
        )
        _store = StateObject(wrappedValue: GalleryStore())
    }

    var body: some Scene {
        WindowGroup {
            ContentView()
                .environmentObject(store)
        }
    }
}
