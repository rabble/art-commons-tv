import SwiftUI

private struct MuseumFocusButtonStyle: ButtonStyle {
    @Environment(\.isFocused) private var isFocused

    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .scaleEffect(isFocused ? 1.05 : 1.0)
            .shadow(color: isFocused ? Color(red: 0.85, green: 0.72, blue: 0.45).opacity(0.45) : .clear, radius: 14, x: 0, y: 4)
            .animation(.easeOut(duration: 0.16), value: isFocused)
    }
}

struct ShelfOverlayView: View {
    @EnvironmentObject private var store: GalleryStore

    private let intervals: [(seconds: Int, label: String)] = [
        (60, "1 min"),
        (90, "90 sec"),
        (120, "2 min"),
        (300, "5 min"),
        (900, "15 min"),
        (0, "Paused"),
    ]

    var body: some View {
        ZStack(alignment: .bottom) {
            Color.black.opacity(0.38)
                .ignoresSafeArea()

            VStack(alignment: .leading, spacing: 0) {
                // Header
                HStack {
                    VStack(alignment: .leading, spacing: 4) {
                        Text("Art Commons TV")
                            .font(.system(size: 36, weight: .bold))
                            .foregroundStyle(.white)
                        Text("Free Public Domain Art for Your Wall · \(store.activeFeed.displayTitle)")
                            .font(.system(size: 20))
                            .foregroundStyle(Color.white.opacity(0.66))
                    }
                    Spacer()
                    Button {
                        _ = store.dismissTopOverlay()
                    } label: {
                        Label("Close", systemImage: "xmark")
                    }
                }
                .padding(.horizontal, 48)
                .padding(.top, 32)
                .padding(.bottom, 18)

                // Pinned Visual Filmstrip Preview Dock (stays visible while scrolling filters below)
                VStack(alignment: .leading, spacing: 12) {
                    Text("IN THIS GALLERY")
                        .font(.system(size: 16, weight: .semibold))
                        .tracking(1.6)
                        .foregroundStyle(Color(red: 0.84, green: 0.72, blue: 0.48))
                        .padding(.horizontal, 48)

                    ScrollView(.horizontal, showsIndicators: false) {
                        LazyHStack(spacing: 22) {
                            ForEach(store.previewStripArtworks) { art in
                                let isActive = art.id == store.currentArtwork?.id
                                Button {
                                    store.selectArtworkFromPreview(art)
                                } label: {
                                    VStack(alignment: .leading, spacing: 8) {
                                        AsyncImage(url: art.resolvedThumbURL) { phase in
                                            switch phase {
                                            case .success(let image):
                                                image
                                                    .resizable()
                                                    .scaledToFill()
                                            default:
                                                Color(white: 0.14)
                                            }
                                        }
                                        .frame(width: 240, height: 135)
                                        .clipped()
                                        .clipShape(RoundedRectangle(cornerRadius: 12, style: .continuous))

                                        Text(art.title)
                                            .font(.system(size: 18, weight: .semibold))
                                            .foregroundStyle(.white)
                                            .lineLimit(1)
                                            .frame(width: 232, alignment: .leading)

                                        Text(art.artistName)
                                            .font(.system(size: 15))
                                            .foregroundStyle(Color.white.opacity(0.65))
                                            .lineLimit(1)
                                            .frame(width: 232, alignment: .leading)
                                    }
                                    .padding(10)
                                    .background(
                                        RoundedRectangle(cornerRadius: 16, style: .continuous)
                                            .fill(Color.white.opacity(isActive ? 0.12 : 0.05))
                                    )
                                    .overlay(
                                        RoundedRectangle(cornerRadius: 16, style: .continuous)
                                            .stroke(isActive ? Color(red: 0.85, green: 0.72, blue: 0.45) : Color.white.opacity(0.10), lineWidth: isActive ? 2.5 : 1)
                                    )
                                }
                                .buttonStyle(MuseumFocusButtonStyle())
                                .focusEffectDisabled(true)
                            }
                        }
                        .padding(.horizontal, 48)
                        .padding(.vertical, 6)
                    }
                }
                .padding(.bottom, 14)

                Divider().overlay(Color.white.opacity(0.12))

                // Scrollable Curated Controls
                ScrollView(.vertical, showsIndicators: false) {
                    VStack(alignment: .leading, spacing: 30) {
                        // Feeds
                        shelfSection("Feeds") {
                            HStack(spacing: 18) {
                                feedChip(.forYou, icon: "sparkles")
                                feedChip(.favorites, icon: "heart")
                                feedChip(.newToYou, icon: "safari")
                            }
                        }

                        // Curated Exhibitions
                        shelfSection("Curated Exhibitions") {
                            ScrollView(.horizontal, showsIndicators: false) {
                                HStack(spacing: 16) {
                                    ForEach(store.exhibitions) { exh in
                                        let feed = GalleryFeed.exhibition(slug: exh.slug, title: exh.displayTitle)
                                        let isWeekly = exh.slug == store.weeklyFeaturedSlug || exh.featuredWeekly == true
                                        Button {
                                            store.selectFeed(feed)
                                        } label: {
                                            HStack(spacing: 10) {
                                                Image(systemName: isWeekly ? "star.fill" : "photo.on.rectangle.angled")
                                                Text(exh.displayTitle)
                                                if isWeekly {
                                                    Text("WEEKLY PICK")
                                                        .font(.system(size: 13, weight: .bold))
                                                        .padding(.horizontal, 8)
                                                        .padding(.vertical, 3)
                                                        .background(Color(red: 0.84, green: 0.71, blue: 0.45).opacity(0.22), in: Capsule())
                                                }
                                            }
                                            .padding(.horizontal, 22)
                                            .padding(.vertical, 12)
                                            .background(chipBackground(store.activeFeed == feed))
                                        }
                                        .buttonStyle(MuseumFocusButtonStyle())
                                .focusEffectDisabled(true)
                                    }
                                }
                            }
                        }

                        // Atmosphere & Mood
                        shelfSection("Atmosphere & Mood") {
                            HStack(spacing: 16) {
                                ForEach(MoodDirectory.all, id: \.slug) { mood in
                                    let feed = GalleryFeed.mood(slug: mood.slug, title: mood.title)
                                    feedChip(feed, icon: "paintpalette")
                                }
                            }
                        }

                        // Categories
                        shelfSection("Categories") {
                            ScrollView(.horizontal, showsIndicators: false) {
                                HStack(spacing: 14) {
                                    ForEach(CategoryDirectory.all, id: \.slug) { cat in
                                        let feed = GalleryFeed.category(slug: cat.slug, title: cat.title)
                                        feedChip(feed, icon: nil)
                                    }
                                }
                            }
                        }

                        // Museums & Archives
                        shelfSection("Museums & Archives") {
                            ScrollView(.horizontal, showsIndicators: false) {
                                HStack(spacing: 14) {
                                    ForEach(MuseumDirectory.all, id: \.slug) { museum in
                                        let feed = GalleryFeed.museum(slug: museum.slug, title: museum.title)
                                        feedChip(feed, icon: "building.columns")
                                    }
                                }
                            }
                        }

                        // Display & Framing Settings
                        shelfSection("Framing & Mat") {
                            HStack(spacing: 14) {
                                ForEach(FramingStyle.allCases) { style in
                                    Button {
                                        store.framingStyle = style
                                    } label: {
                                        Text(style.label)
                                            .padding(.horizontal, 22)
                                            .padding(.vertical, 12)
                                            .background(chipBackground(store.framingStyle == style))
                                    }
                                    .buttonStyle(MuseumFocusButtonStyle())
                                .focusEffectDisabled(true)
                                }
                            }
                        }

                        shelfSection("Rotation & Ambience") {
                            HStack(spacing: 14) {
                                ForEach(intervals, id: \.seconds) { item in
                                    Button {
                                        store.intervalSeconds = item.seconds
                                    } label: {
                                        Text(item.label)
                                            .padding(.horizontal, 20)
                                            .padding(.vertical, 12)
                                            .background(chipBackground(store.intervalSeconds == item.seconds))
                                    }
                                    .buttonStyle(MuseumFocusButtonStyle())
                                .focusEffectDisabled(true)
                                }

                                Divider().frame(height: 30)

                                ForEach(NightDimming.allCases) { dim in
                                    Button {
                                        store.nightDimming = dim
                                    } label: {
                                        Text(dim.label)
                                            .padding(.horizontal, 20)
                                            .padding(.vertical, 12)
                                            .background(chipBackground(store.nightDimming == dim))
                                    }
                                    .buttonStyle(MuseumFocusButtonStyle())
                                .focusEffectDisabled(true)
                                }
                            }
                        }
                    }
                    .padding(.horizontal, 48)
                    .padding(.vertical, 26)
                }
            }
            .frame(maxWidth: .infinity)
            .frame(height: 700)
            .background(Color(red: 0.075, green: 0.078, blue: 0.095).opacity(0.95), in: RoundedRectangle(cornerRadius: 28, style: .continuous))
            .overlay(RoundedRectangle(cornerRadius: 28, style: .continuous).stroke(Color.white.opacity(0.14), lineWidth: 1.5))
            .padding(.horizontal, 52)
            .padding(.bottom, 36)
        }
        .onExitCommand {
            _ = store.dismissTopOverlay()
        }
    }

    private func shelfSection<Content: View>(_ title: String, @ViewBuilder content: () -> Content) -> some View {
        VStack(alignment: .leading, spacing: 14) {
            Text(title)
                .font(.system(size: 20, weight: .semibold))
                .foregroundStyle(Color(red: 0.85, green: 0.74, blue: 0.50))
            content()
        }
    }

    private func feedChip(_ feed: GalleryFeed, icon: String?) -> some View {
        let active = store.activeFeed == feed
        return Button {
            store.selectFeed(feed)
        } label: {
            HStack(spacing: 10) {
                if let icon {
                    Image(systemName: icon)
                }
                Text(feed.displayTitle)
            }
            .padding(.horizontal, 22)
            .padding(.vertical, 12)
            .background(chipBackground(active))
        }
        .buttonStyle(MuseumFocusButtonStyle())
        .focusEffectDisabled(true)
    }

    private func chipBackground(_ active: Bool) -> some View {
        RoundedRectangle(cornerRadius: 14, style: .continuous)
            .fill(active ? Color(red: 0.84, green: 0.71, blue: 0.45).opacity(0.24) : Color.white.opacity(0.08))
            .overlay(
                RoundedRectangle(cornerRadius: 14, style: .continuous)
                    .stroke(active ? Color(red: 0.85, green: 0.72, blue: 0.45) : Color.white.opacity(0.14), lineWidth: active ? 2 : 1)
            )
    }
}
