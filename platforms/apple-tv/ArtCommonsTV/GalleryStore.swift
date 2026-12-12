import Foundation
import SwiftUI

@MainActor
final class GalleryStore: ObservableObject {
    static let apiBase = "https://media.artcommonstv.rabblelabs.com"

    @Published private(set) var pool: [Artwork] = []
    @Published private(set) var currentArtwork: Artwork?
    @Published private(set) var exhibitions: [ExhibitionItem] = ExhibitionDirectory.defaults
    @Published private(set) var weeklyFeaturedSlug: String? = "nocturnes"
    @Published private(set) var isLoadingFeed: Bool = false

    @Published var activeFeed: GalleryFeed = .forYou
    @Published var showShelf: Bool = false
    @Published var showPlacard: Bool = false
    @Published var isPinned: Bool = false
    @Published var toastMessage: String?

    @Published var framingStyle: FramingStyle {
        didSet { savePrefs() }
    }
    @Published var nightDimming: NightDimming {
        didSet { savePrefs() }
    }
    @Published var intervalSeconds: Int {
        didSet {
            savePrefs()
            restartRotationTimer()
        }
    }
    @Published var showLocationPill: Bool {
        didSet { savePrefs() }
    }

    @Published private(set) var favoriteIds: Set<String> = []
    private var favoriteRecords: [String: Artwork] = [:]
    private var hiddenIds: Set<String> = []
    private var seenIds: Set<String> = []
    private var history: [Artwork] = []
    private var historyIndex: Int = -1
    private var starterArtworks: [Artwork] = []

    private var rotationTask: Task<Void, Never>?
    private var toastTask: Task<Void, Never>?
    private var fetchTask: Task<Void, Never>?

    private let defaults = UserDefaults.standard
    private let favoritesKey = "artcommonstv.favorites.v1"
    private let hiddenKey = "artcommonstv.hidden.v1"
    private let framingKey = "artcommonstv.framing.v1"
    private let dimmingKey = "artcommonstv.dimming.v1"
    private let intervalKey = "artcommonstv.interval.v1"
    private let locationKey = "artcommonstv.location.v1"

    init() {
        framingStyle = FramingStyle(rawValue: defaults.string(forKey: framingKey) ?? "") ?? .darkMat
        nightDimming = NightDimming(rawValue: defaults.string(forKey: dimmingKey) ?? "") ?? .off
        let storedInterval = defaults.object(forKey: intervalKey) as? Int
        intervalSeconds = storedInterval ?? 90
        showLocationPill = defaults.object(forKey: locationKey) as? Bool ?? true

        loadPersistedLists()
        loadStarterCatalog()

        if let first = starterArtworks.first {
            pool = starterArtworks
            showArtwork(first, recordHistory: true)
        }

        Task {
            await refreshExhibitions()
            await loadFeed(.forYou, resetStage: false)
        }
        restartRotationTimer()
    }

    func isFavorite(_ artwork: Artwork?) -> Bool {
        guard let artwork else { return false }
        return favoriteIds.contains(artwork.id)
    }

    var previewStripArtworks: [Artwork] {
        var result: [Artwork] = []
        if let current = currentArtwork {
            result.append(current)
        }
        for art in pool where !hiddenIds.contains(art.id) && art.id != currentArtwork?.id {
            result.append(art)
            if result.count >= 14 { break }
        }
        return result
    }

    func selectFeed(_ feed: GalleryFeed) {
        activeFeed = feed
        isPinned = false
        showToast("Gallery: \(feed.displayTitle)")
        Task {
            await loadFeed(feed, resetStage: true)
        }
    }

    func selectArtworkFromPreview(_ artwork: Artwork) {
        showArtwork(artwork, recordHistory: true)
        showShelf = false
        restartRotationTimer()
    }

    func nextArtwork() {
        if historyIndex + 1 < history.count {
            historyIndex += 1
            currentArtwork = history[historyIndex]
            restartRotationTimer()
            return
        }
        let candidates = filteredPool()
        guard !candidates.isEmpty else { return }
        let unseen = candidates.filter { !seenIds.contains($0.id) && $0.id != currentArtwork?.id }
        let pickPool = unseen.isEmpty ? candidates.filter { $0.id != currentArtwork?.id } : unseen
        if let next = pickPool.randomElement() ?? candidates.first {
            showArtwork(next, recordHistory: true)
        }
        restartRotationTimer()
    }

    func previousArtwork() {
        guard historyIndex > 0 else { return }
        historyIndex -= 1
        currentArtwork = history[historyIndex]
        restartRotationTimer()
    }

    func toggleFavorite(_ artwork: Artwork? = nil) {
        guard let target = artwork ?? currentArtwork else { return }
        if favoriteIds.contains(target.id) {
            favoriteIds.remove(target.id)
            favoriteRecords.removeValue(forKey: target.id)
            showToast("Removed from Favorites")
        } else {
            favoriteIds.insert(target.id)
            favoriteRecords[target.id] = target
            showToast("Saved to Favorites")
        }
        persistFavorites()
    }

    func togglePin() {
        isPinned.toggle()
        showToast(isPinned ? "Holding on Wall" : "Resumed Rotation")
        restartRotationTimer()
    }

    func hideCurrentAndAdvance() {
        guard let current = currentArtwork else { return }
        hiddenIds.insert(current.id)
        defaults.set(Array(hiddenIds), forKey: hiddenKey)
        showPlacard = false
        showToast("Showing less like this")
        nextArtwork()
    }

    func openArtistSoloGallery() {
        guard let artist = currentArtwork?.artist, !artist.isEmpty, artist.lowercased() != "unknown" else { return }
        showPlacard = false
        selectFeed(.artist(name: artist))
    }

    func dismissTopOverlay() -> Bool {
        if showPlacard {
            showPlacard = false
            restartRotationTimer()
            return true
        }
        if showShelf {
            showShelf = false
            restartRotationTimer()
            return true
        }
        return false
    }

    func openPlacard() {
        showShelf = false
        showPlacard = true
        rotationTask?.cancel()
    }

    func openShelf() {
        showPlacard = false
        showShelf = true
        rotationTask?.cancel()
    }

    func showToast(_ message: String) {
        toastMessage = message
        toastTask?.cancel()
        toastTask = Task {
            try? await Task.sleep(nanoseconds: 2_800_000_000)
            if !Task.isCancelled {
                toastMessage = nil
            }
        }
    }

    private func showArtwork(_ artwork: Artwork, recordHistory: Bool) {
        currentArtwork = artwork
        seenIds.insert(artwork.id)
        if recordHistory {
            if historyIndex < history.count - 1 {
                history = Array(history.prefix(historyIndex + 1))
            }
            history.append(artwork)
            if history.count > 60 {
                history.removeFirst()
            }
            historyIndex = history.count - 1
        }
    }

    private func filteredPool() -> [Artwork] {
        if activeFeed == .favorites {
            return Array(favoriteRecords.values).filter { !hiddenIds.contains($0.id) }
        }
        return pool.filter { !hiddenIds.contains($0.id) }
    }

    private func restartRotationTimer() {
        rotationTask?.cancel()
        guard intervalSeconds > 0, !isPinned, !showPlacard, !showShelf else { return }
        let wait = UInt64(intervalSeconds) * 1_000_000_000
        rotationTask = Task {
            while !Task.isCancelled {
                try? await Task.sleep(nanoseconds: wait)
                if Task.isCancelled { break }
                if !isPinned && !showPlacard && !showShelf {
                    nextArtwork()
                }
            }
        }
    }

    private func loadStarterCatalog() {
        guard let url = Bundle.main.url(forResource: "starter-catalog", withExtension: "json"),
              let data = try? Data(contentsOf: url),
              let decoded = try? JSONDecoder().decode(StarterCatalogPayload.self, from: data) else {
            return
        }
        starterArtworks = decoded.artworks
    }

    private func refreshExhibitions() async {
        guard let url = URL(string: "\(Self.apiBase)/api/exhibitions") else { return }
        do {
            let (data, _) = try await URLSession.shared.data(from: url)
            let decoded = try JSONDecoder().decode(ExhibitionsResponse.self, from: data)
            if !decoded.exhibitions.isEmpty {
                exhibitions = decoded.exhibitions
                weeklyFeaturedSlug = decoded.featuredWeekly ?? decoded.exhibitions.first(where: { $0.featuredWeekly == true })?.slug
            }
        } catch {
            // Keep bundled default exhibitions silently on network error
        }
    }

    private func loadFeed(_ feed: GalleryFeed, resetStage: Bool) async {
        fetchTask?.cancel()
        if feed == .favorites {
            let favs = Array(favoriteRecords.values)
            pool = favs
            if resetStage {
                if let first = favs.first {
                    showArtwork(first, recordHistory: true)
                } else {
                    showToast("Press Up on any painting to save Favorites")
                }
            }
            return
        }

        guard let queryItems = feed.queryItems else { return }
        var components = URLComponents(string: "\(Self.apiBase)/api/feed")
        components?.queryItems = queryItems
        guard let url = components?.url else { return }

        isLoadingFeed = true
        defer { isLoadingFeed = false }

        do {
            var request = URLRequest(url: url, timeoutInterval: 8)
            request.setValue("ArtCommonsTV-tvOS/1.0", forHTTPHeaderField: "User-Agent")
            let (data, response) = try await URLSession.shared.data(for: request)
            if let http = response as? HTTPURLResponse, (200..<300).contains(http.statusCode) {
                let decoded = try JSONDecoder().decode(FeedResponse.self, from: data)
                let fetched = decoded.resolvedArtworks.filter { !hiddenIds.contains($0.id) }
                if !fetched.isEmpty {
                    pool = fetched
                    if resetStage, let first = fetched.first {
                        showArtwork(first, recordHistory: true)
                    }
                    return
                }
            }
            // Fallback for artist feed if backend endpoint does not support artist: directly
            if case .artist(let targetArtist) = feed {
                let needle = targetArtist.lowercased()
                let localMatches = (pool + starterArtworks).filter {
                    ($0.artist ?? "").lowercased().contains(needle) && !hiddenIds.contains($0.id)
                }
                if !localMatches.isEmpty {
                    pool = localMatches
                    if resetStage, let first = localMatches.first {
                        showArtwork(first, recordHistory: true)
                    }
                    return
                }
            }
            if resetStage {
                showToast("No artworks found in \(feed.displayTitle)")
            }
        } catch {
            if pool.isEmpty {
                pool = starterArtworks
            }
        }
    }

    private func savePrefs() {
        defaults.set(framingStyle.rawValue, forKey: framingKey)
        defaults.set(nightDimming.rawValue, forKey: dimmingKey)
        defaults.set(intervalSeconds, forKey: intervalKey)
        defaults.set(showLocationPill, forKey: locationKey)
    }

    private func loadPersistedLists() {
        if let hidden = defaults.stringArray(forKey: hiddenKey) {
            hiddenIds = Set(hidden)
        }
        if let data = defaults.data(forKey: favoritesKey),
           let records = try? JSONDecoder().decode([Artwork].self, from: data) {
            for art in records {
                favoriteIds.insert(art.id)
                favoriteRecords[art.id] = art
            }
        }
    }

    private func persistFavorites() {
        let list = Array(favoriteRecords.values)
        if let data = try? JSONEncoder().encode(list) {
            defaults.set(data, forKey: favoritesKey)
        }
    }
}
