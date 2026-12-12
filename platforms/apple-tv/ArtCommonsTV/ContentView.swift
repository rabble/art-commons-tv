import SwiftUI

private struct InvisibleStageButtonStyle: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .background(Color.clear)
    }
}

struct ContentView: View {
    @EnvironmentObject private var store: GalleryStore
    @FocusState private var stageFocused: Bool
    @State private var pillInTopRight: Bool = false

    var body: some View {
        ZStack {
            store.framingStyle.wallColor
                .ignoresSafeArea()

            if let artwork = store.currentArtwork {
                artworkStage(artwork)
                    .id(artwork.id)
                    .transition(.opacity)
                    .animation(.easeInOut(duration: 1.0), value: artwork.id)
            }

            if store.nightDimming.overlayOpacity > 0 {
                Color.black
                    .opacity(store.nightDimming.overlayOpacity)
                    .ignoresSafeArea()
                    .allowsHitTesting(false)
            }

            // Invisible focusable stage target (zero tvOS focus card chrome) for Siri Remote controls
            if !store.showShelf && !store.showPlacard {
                Button {
                    store.openPlacard()
                } label: {
                    Color.clear
                        .frame(width: 2, height: 2)
                }
                .buttonStyle(InvisibleStageButtonStyle())
                .focusEffectDisabled(true)
                .focused($stageFocused)
                .onMoveCommand { direction in
                    switch direction {
                    case .right:
                        store.nextArtwork()
                    case .left:
                        store.previousArtwork()
                    case .up:
                        store.toggleFavorite()
                    case .down:
                        store.openShelf()
                    @unknown default:
                        break
                    }
                }
                .onPlayPauseCommand {
                    store.togglePin()
                }
            }

            // Subtle museum depicted-location pill (alternates corners to reduce static burn-in)
            if store.showLocationPill,
               !store.showShelf,
               !store.showPlacard,
               let place = store.currentArtwork?.depictedPlace,
               !place.isEmpty {
                VStack {
                    if !pillInTopRight { Spacer() }
                    HStack {
                        if pillInTopRight { Spacer() }
                        HStack(spacing: 10) {
                            Image(systemName: "mappin.and.ellipse")
                                .font(.system(size: 18, weight: .medium))
                                .foregroundStyle(Color(red: 0.85, green: 0.74, blue: 0.50))
                            Text(place)
                                .font(.system(size: 20, weight: .medium))
                                .foregroundStyle(Color(white: 0.92))
                        }
                        .padding(.horizontal, 22)
                        .padding(.vertical, 12)
                        .background(.ultraThinMaterial, in: Capsule())
                        .overlay(Capsule().stroke(Color.white.opacity(0.14), lineWidth: 1))
                        if !pillInTopRight { Spacer() }
                    }
                    if pillInTopRight { Spacer() }
                }
                .padding(54)
                .allowsHitTesting(false)
            }

            // Pinned indicator badge (top-left) when Hold on Wall is active
            if store.isPinned && !store.showShelf && !store.showPlacard {
                VStack {
                    HStack {
                        Label("Held on Wall", systemImage: "pin.fill")
                            .font(.system(size: 18, weight: .semibold))
                            .foregroundStyle(Color(red: 0.90, green: 0.78, blue: 0.52))
                            .padding(.horizontal, 20)
                            .padding(.vertical, 10)
                            .background(Color.black.opacity(0.55), in: Capsule())
                            .overlay(Capsule().stroke(Color(red: 0.85, green: 0.72, blue: 0.46).opacity(0.4), lineWidth: 1))
                        Spacer()
                    }
                    Spacer()
                }
                .padding(54)
                .allowsHitTesting(false)
            }

            // Toast notification
            if let toast = store.toastMessage {
                VStack {
                    Text(toast)
                        .font(.system(size: 24, weight: .medium))
                        .foregroundStyle(.white)
                        .padding(.horizontal, 32)
                        .padding(.vertical, 16)
                        .background(Color(red: 0.10, green: 0.10, blue: 0.12).opacity(0.92), in: Capsule())
                        .overlay(Capsule().stroke(Color(red: 0.80, green: 0.68, blue: 0.45).opacity(0.45), lineWidth: 1))
                    Spacer()
                }
                .padding(.top, 52)
                .transition(.opacity)
                .allowsHitTesting(false)
            }

            if store.showShelf {
                ShelfOverlayView()
                    .transition(.opacity)
            }

            if store.showPlacard, let artwork = store.currentArtwork {
                PlacardOverlayView(artwork: artwork)
                    .transition(.opacity)
            }
        }
        .onAppear {
            stageFocused = true
        }
        .onChange(of: store.currentArtwork?.id) { _, _ in
            pillInTopRight.toggle()
        }
        .onChange(of: store.showShelf) { _, isOpen in
            if !isOpen && !store.showPlacard {
                stageFocused = true
            }
        }
        .onChange(of: store.showPlacard) { _, isOpen in
            if !isOpen && !store.showShelf {
                stageFocused = true
            }
        }
        .onExitCommand {
            _ = store.dismissTopOverlay()
        }
    }

    @ViewBuilder
    private func artworkStage(_ artwork: Artwork) -> some View {
        let shouldFill = store.framingStyle == .fillScreen || artwork.isWidescreen
        AsyncImage(url: artwork.resolvedDisplayURL) { phase in
            switch phase {
            case .success(let image):
                if shouldFill {
                    image
                        .resizable()
                        .scaledToFill()
                        .frame(maxWidth: .infinity, maxHeight: .infinity)
                        .clipped()
                        .ignoresSafeArea()
                } else {
                    image
                        .resizable()
                        .scaledToFit()
                        .padding(36)
                        .background(store.framingStyle.matColor)
                        .shadow(color: .black.opacity(0.55), radius: 36, x: 0, y: 18)
                        .padding(.vertical, 54)
                        .padding(.horizontal, 90)
                }
            case .failure:
                VStack(spacing: 18) {
                    Image(systemName: "photo.artframe")
                        .font(.system(size: 56))
                        .foregroundStyle(Color(red: 0.80, green: 0.67, blue: 0.43))
                    Text(artwork.title)
                        .font(.title3)
                        .foregroundStyle(.white)
                    Text("Unable to load artwork image. Press Right for next work.")
                        .font(.callout)
                        .foregroundStyle(.secondary)
                }
            case .empty:
                ProgressView()
                    .tint(Color(red: 0.80, green: 0.67, blue: 0.43))
            @unknown default:
                EmptyView()
            }
        }
    }
}
