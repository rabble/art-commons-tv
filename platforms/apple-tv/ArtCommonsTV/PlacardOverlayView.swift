import CoreImage.CIFilterBuiltins
import SwiftUI

struct PlacardOverlayView: View {
    @EnvironmentObject private var store: GalleryStore
    let artwork: Artwork

    private let qrContext = CIContext()
    private let qrFilter = CIFilter.qrCodeGenerator()

    var body: some View {
        ZStack {
            Color.black.opacity(0.62)
                .ignoresSafeArea()

            HStack(alignment: .top, spacing: 56) {
                VStack(alignment: .leading, spacing: 20) {
                    HStack(spacing: 14) {
                        Text("ARTWORK INFO")
                            .font(.system(size: 18, weight: .semibold))
                            .tracking(2)
                            .foregroundStyle(Color(red: 0.82, green: 0.70, blue: 0.45))

                        Text(artwork.prettyLicense)
                            .font(.system(size: 18, weight: .medium))
                            .foregroundStyle(Color(red: 0.90, green: 0.80, blue: 0.58))
                            .padding(.horizontal, 16)
                            .padding(.vertical, 6)
                            .background(Color(red: 0.82, green: 0.70, blue: 0.45).opacity(0.14), in: Capsule())
                            .overlay(Capsule().stroke(Color(red: 0.82, green: 0.70, blue: 0.45).opacity(0.45), lineWidth: 1))
                    }

                    Text(artwork.title)
                        .font(.system(size: 40, weight: .bold))
                        .foregroundStyle(.white)
                        .lineLimit(3)

                    VStack(alignment: .leading, spacing: 10) {
                        metaRow("Artist", artwork.artistName)
                        if let date = artwork.year, !date.isEmpty {
                            metaRow("Date", date)
                        }
                        if let medium = artwork.medium, !medium.isEmpty {
                            metaRow("Medium", medium)
                        }
                        if let place = artwork.depictedPlace, !place.isEmpty {
                            metaRow("Depicted Place", place)
                        }
                        metaRow("Collection", artwork.museumLabel)
                    }

                    if let attribution = artwork.attributionText, !attribution.isEmpty {
                        Text(attribution)
                            .font(.system(size: 20))
                            .foregroundStyle(Color.white.opacity(0.66))
                            .lineLimit(3)
                            .padding(.top, 4)
                    }

                    HStack(spacing: 18) {
                        Button {
                            store.toggleFavorite(artwork)
                        } label: {
                            Label(
                                store.isFavorite(artwork) ? "Favorited" : "Add to Favorites",
                                systemImage: store.isFavorite(artwork) ? "heart.fill" : "heart"
                            )
                        }

                        Button {
                            store.togglePin()
                        } label: {
                            Label(
                                store.isPinned ? "Release Hold" : "Hold on Wall",
                                systemImage: store.isPinned ? "pin.slash" : "pin"
                            )
                        }

                        if let artist = artwork.artist, !artist.isEmpty, artist.lowercased() != "unknown" {
                            Button {
                                store.openArtistSoloGallery()
                            } label: {
                                Label("More by This Artist", systemImage: "person.crop.rectangle.stack")
                            }
                        }
                    }
                    .padding(.top, 10)

                    HStack(spacing: 18) {
                        Button(role: .destructive) {
                            store.hideCurrentAndAdvance()
                        } label: {
                            Label("Less like this", systemImage: "eye.slash")
                        }

                        Button {
                            _ = store.dismissTopOverlay()
                        } label: {
                            Label("Close", systemImage: "xmark")
                        }
                    }
                }
                .frame(maxWidth: 880, alignment: .leading)

                if let sourceUrl = artwork.sourceUrl, !sourceUrl.isEmpty,
                   let qrImage = generateQRCode(from: sourceUrl) {
                    VStack(spacing: 16) {
                        Image(uiImage: qrImage)
                            .interpolation(.none)
                            .resizable()
                            .scaledToFit()
                            .frame(width: 240, height: 240)
                            .padding(18)
                            .background(Color.white, in: RoundedRectangle(cornerRadius: 20, style: .continuous))

                        Text("Scan for museum source & credit")
                            .font(.system(size: 18, weight: .medium))
                            .foregroundStyle(Color.white.opacity(0.75))
                            .multilineTextAlignment(.center)

                        if let host = URL(string: sourceUrl)?.host {
                            Text(host.replacingOccurrences(of: "www.", with: ""))
                                .font(.system(size: 16))
                                .foregroundStyle(Color(red: 0.85, green: 0.74, blue: 0.50))
                        }
                    }
                    .frame(width: 280)
                }
            }
            .padding(56)
            .background(Color(red: 0.085, green: 0.088, blue: 0.105).opacity(0.95), in: RoundedRectangle(cornerRadius: 28, style: .continuous))
            .overlay(RoundedRectangle(cornerRadius: 28, style: .continuous).stroke(Color.white.opacity(0.14), lineWidth: 1.5))
            .shadow(color: .black.opacity(0.65), radius: 40, x: 0, y: 20)
        }
        .onExitCommand {
            _ = store.dismissTopOverlay()
        }
    }

    private func metaRow(_ label: String, _ value: String) -> some View {
        HStack(alignment: .firstTextBaseline, spacing: 20) {
            Text(label)
                .font(.system(size: 22, weight: .medium))
                .foregroundStyle(Color.white.opacity(0.55))
                .frame(width: 180, alignment: .leading)
            Text(value)
                .font(.system(size: 22, weight: .regular))
                .foregroundStyle(Color.white.opacity(0.94))
                .lineLimit(2)
        }
    }

    private func generateQRCode(from string: String) -> UIImage? {
        qrFilter.message = Data(string.utf8)
        qrFilter.correctionLevel = "M"
        guard let output = qrFilter.outputImage else { return nil }
        let scaled = output.transformed(by: CGAffineTransform(scaleX: 10, y: 10))
        guard let cgImage = qrContext.createCGImage(scaled, from: scaled.extent) else { return nil }
        return UIImage(cgImage: cgImage)
    }
}
