import Foundation
import SwiftUI

struct DepictedLocation: Codable, Hashable {
    let en: String?
    let ko: String?

    var bestLabel: String? {
        if let en, !en.isEmpty { return en }
        if let ko, !ko.isEmpty { return ko }
        return nil
    }
}

struct Artwork: Identifiable, Codable, Hashable {
    let id: String
    let title: String
    let artist: String?
    let year: String?
    let medium: String?
    let sourceInstitution: String?
    let institutionSlug: String?
    let license: String?
    let attributionText: String?
    let sourceUrl: String?
    let imageUrl: String
    let thumbUrl: String?
    let aspectClass: String?
    let width: Int?
    let height: Int?
    let categories: [String]?
    let mood: String?
    let depictedLocation: DepictedLocation?

    enum CodingKeys: String, CodingKey {
        case id, title, artist, year, medium, license, width, height, categories, mood
        case sourceInstitution = "source_institution"
        case institutionSlug = "institution_slug"
        case attributionText = "attribution_text"
        case sourceUrl = "source_url"
        case imageUrl = "image_url"
        case thumbUrl = "thumb_url"
        case aspectClass = "aspect_class"
        case depictedLocation = "depicted_location"
    }

    var artistName: String {
        if let artist, !artist.isEmpty { return artist }
        return "Unidentified artist"
    }

    var depictedPlace: String? {
        depictedLocation?.bestLabel
    }

    var resolvedDisplayURL: URL? {
        let trimmed = imageUrl.trimmingCharacters(in: .whitespacesAndNewlines)
        if trimmed.hasPrefix("https://") || trimmed.hasPrefix("http://") {
            return URL(string: trimmed)
        }
        return URL(string: "https://media.artcommonstv.rabblelabs.com/\(trimmed.trimmingCharacters(in: CharacterSet(charactersIn: "/")))")
    }

    var resolvedThumbURL: URL? {
        if let thumb = thumbUrl, !thumb.isEmpty {
            if thumb.hasPrefix("https://") || thumb.hasPrefix("http://") {
                return URL(string: thumb)
            }
            return URL(string: "https://media.artcommonstv.rabblelabs.com/\(thumb.trimmingCharacters(in: CharacterSet(charactersIn: "/")))")
        }
        return resolvedDisplayURL
    }

    var prettyLicense: String {
        let raw = (license ?? "").trimmingCharacters(in: .whitespacesAndNewlines)
        switch raw.uppercased() {
        case "CC0", "CC0 1.0", "CC0-1.0": return "CC0 Public Domain"
        case "PD", "PDM", "PUBLIC DOMAIN", "PUBLIC_DOMAIN": return "Public Domain"
        case "CC-BY", "CC-BY 4.0", "CC-BY-4.0": return "CC BY 4.0"
        case "CC-BY-SA", "CC-BY-SA 4.0", "CC-BY-SA-4.0": return "CC BY-SA 4.0"
        case "CC-BY-NC", "CC-BY-NC 4.0", "CC-BY-NC-4.0": return "CC BY-NC"
        case "CC-BY-NC-SA", "CC-BY-NC-SA 4.0", "CC-BY-NC-SA-4.0": return "CC BY-NC-SA"
        default: return raw.isEmpty ? "Open Access" : raw
        }
    }

    var museumLabel: String {
        if let name = sourceInstitution, !name.isEmpty { return name }
        if let slug = institutionSlug, !slug.isEmpty { return MuseumDirectory.name(for: slug) }
        return "Public Collection"
    }

    var isWidescreen: Bool {
        if aspectClass == "widescreen" { return true }
        if let w = width, let h = height, h > 0 {
            return Double(w) / Double(h) >= 1.45
        }
        return false
    }
}

struct StarterCatalogPayload: Codable {
    let artworks: [Artwork]
}

struct FeedResponse: Codable {
    let artworks: [Artwork]?
    let items: [Artwork]?
    let totalCount: Int?
    let nextCursor: Int?

    enum CodingKeys: String, CodingKey {
        case artworks, items
        case totalCount = "total_count"
        case nextCursor = "next_cursor"
    }

    var resolvedArtworks: [Artwork] {
        artworks ?? items ?? []
    }
}

struct ExhibitionItem: Identifiable, Codable, Hashable {
    let slug: String
    let title: String?
    let titleKey: String?
    let subtitle: String?
    let featuredWeekly: Bool?

    var id: String { slug }

    enum CodingKeys: String, CodingKey {
        case slug, title, subtitle
        case titleKey = "title_key"
        case featuredWeekly = "featured_weekly"
    }

    var displayTitle: String {
        if let title, !title.isEmpty { return title }
        return ExhibitionDirectory.fallbackTitle(for: slug)
    }
}

struct ExhibitionsResponse: Codable {
    let exhibitions: [ExhibitionItem]
    let featuredWeekly: String?

    enum CodingKeys: String, CodingKey {
        case exhibitions
        case featuredWeekly = "featured_weekly"
    }
}

enum FramingStyle: String, CaseIterable, Identifiable, Codable {
    case darkMat = "dark_mat"
    case museumWhite = "museum_white"
    case warmLinen = "warm_linen"
    case charcoalMatte = "charcoal_matte"
    case fillScreen = "fill_screen"

    var id: String { rawValue }

    var label: String {
        switch self {
        case .darkMat: return "Dark Gallery Mat"
        case .museumWhite: return "Museum White"
        case .warmLinen: return "Warm Linen"
        case .charcoalMatte: return "Charcoal Matte"
        case .fillScreen: return "Fill Screen"
        }
    }

    var wallColor: Color {
        switch self {
        case .darkMat: return Color(red: 0.071, green: 0.071, blue: 0.078)
        case .museumWhite: return Color(red: 0.945, green: 0.937, blue: 0.918)
        case .warmLinen: return Color(red: 0.875, green: 0.847, blue: 0.792)
        case .charcoalMatte: return Color(red: 0.145, green: 0.145, blue: 0.157)
        case .fillScreen: return Color.black
        }
    }

    var matColor: Color {
        switch self {
        case .darkMat: return Color(red: 0.04, green: 0.04, blue: 0.045)
        case .museumWhite: return Color(red: 0.985, green: 0.980, blue: 0.968)
        case .warmLinen: return Color(red: 0.925, green: 0.902, blue: 0.855)
        case .charcoalMatte: return Color(red: 0.105, green: 0.105, blue: 0.115)
        case .fillScreen: return Color.clear
        }
    }
}

enum NightDimming: String, CaseIterable, Identifiable, Codable {
    case off
    case dim70
    case dim45

    var id: String { rawValue }

    var label: String {
        switch self {
        case .off: return "Normal"
        case .dim70: return "Evening (70%)"
        case .dim45: return "Night (45%)"
        }
    }

    var overlayOpacity: Double {
        switch self {
        case .off: return 0.0
        case .dim70: return 0.30
        case .dim45: return 0.55
        }
    }
}

enum GalleryFeed: Equatable, Hashable {
    case forYou
    case favorites
    case newToYou
    case exhibition(slug: String, title: String)
    case mood(slug: String, title: String)
    case category(slug: String, title: String)
    case museum(slug: String, title: String)
    case artist(name: String)

    var queryItems: [URLQueryItem]? {
        switch self {
        case .forYou:
            return [URLQueryItem(name: "feed", value: "for_you"), URLQueryItem(name: "limit", value: "60")]
        case .favorites:
            return nil
        case .newToYou:
            return [URLQueryItem(name: "feed", value: "for_you"), URLQueryItem(name: "limit", value: "60")]
        case .exhibition(let slug, _):
            return [
                URLQueryItem(name: "feed", value: "for_you"),
                URLQueryItem(name: "exhibition", value: slug),
                URLQueryItem(name: "limit", value: "60"),
            ]
        case .mood(let slug, _):
            return [
                URLQueryItem(name: "feed", value: "for_you"),
                URLQueryItem(name: "mood", value: slug),
                URLQueryItem(name: "limit", value: "60"),
            ]
        case .category(let slug, _):
            return [URLQueryItem(name: "feed", value: "cat:\(slug)"), URLQueryItem(name: "limit", value: "60")]
        case .museum(let slug, _):
            return [URLQueryItem(name: "feed", value: "inst:\(slug)"), URLQueryItem(name: "limit", value: "60")]
        case .artist(let name):
            return [URLQueryItem(name: "feed", value: "artist:\(name)"), URLQueryItem(name: "limit", value: "60")]
        }
    }

    var displayTitle: String {
        switch self {
        case .forYou: return "For You"
        case .favorites: return "Favorites"
        case .newToYou: return "New to You"
        case .exhibition(_, let title): return title
        case .mood(_, let title): return title
        case .category(_, let title): return title
        case .museum(_, let title): return title
        case .artist(let name): return name
        }
    }
}

enum ExhibitionDirectory {
    static let defaults: [ExhibitionItem] = [
        ExhibitionItem(slug: "iconic_masterpieces", title: "Iconic Masterpieces", titleKey: nil, subtitle: "Signature paintings from world museums", featuredWeekly: true),
        ExhibitionItem(slug: "edo_rain_mist", title: "Edo Rain & Mist", titleKey: nil, subtitle: "Japanese woodblock prints & East Asian ink", featuredWeekly: false),
        ExhibitionItem(slug: "parks_golden_hour", title: "National Parks at Golden Hour", titleKey: nil, subtitle: "Mountains, valleys, and sunlit skies", featuredWeekly: false),
        ExhibitionItem(slug: "quiet_dutch_interiors", title: "Quiet Dutch Interiors", titleKey: nil, subtitle: "Dutch & Flemish golden age studies", featuredWeekly: false),
        ExhibitionItem(slug: "great_seascapes", title: "Great Seascapes", titleKey: nil, subtitle: "Maritime drama and quiet harbors", featuredWeekly: false),
        ExhibitionItem(slug: "night_candlelight", title: "Night & Candlelight", titleKey: nil, subtitle: "Nocturnes, moonlight, and starlit skies", featuredWeekly: false),
        ExhibitionItem(slug: "botanical_plates", title: "Botanical Plates", titleKey: nil, subtitle: "Flowers, gardens, and natural history", featuredWeekly: false),
        ExhibitionItem(slug: "modern_abstraction", title: "Modern & Geometric Abstraction", titleKey: nil, subtitle: "Color fields and modernist form", featuredWeekly: false),
        ExhibitionItem(slug: "sacred_architecture", title: "Sacred & Historic Architecture", titleKey: nil, subtitle: "Cathedrals, bridges, and historic streets", featuredWeekly: false),
        ExhibitionItem(slug: "global_portraits", title: "Portraits Across Centuries", titleKey: nil, subtitle: "Human expression across cultures", featuredWeekly: false),
        ExhibitionItem(slug: "winter_snow", title: "Winter & Quiet Snow", titleKey: nil, subtitle: "Crisp winter landscapes", featuredWeekly: false),
        ExhibitionItem(slug: "autumn_gold", title: "Autumn Gold", titleKey: nil, subtitle: "Warm foliage and harvest light", featuredWeekly: false),
    ]

    static func fallbackTitle(for slug: String) -> String {
        if let item = defaults.first(where: { $0.slug == slug }), let title = item.title {
            return title
        }
        return slug.replacingOccurrences(of: "_", with: " ").capitalized
    }
}

enum MoodDirectory {
    static let all: [(slug: String, title: String)] = [
        ("warm", "Warm & Golden"),
        ("cool", "Cool & Serene"),
        ("moody", "Moody & Dramatic"),
        ("bright", "Bright & Airy"),
    ]
}

enum CategoryDirectory {
    static let all: [(slug: String, title: String)] = [
        ("landscapes", "Landscapes"),
        ("national_parks", "National Parks & Wild Nature"),
        ("seascapes", "Seascapes & Oceans"),
        ("skies_sunsets", "Skies, Clouds & Sunsets"),
        ("night_nocturnes", "Night & Nocturnes"),
        ("impressionism", "Impressionism"),
        ("ukiyo_e", "Japanese Woodblock Prints"),
        ("east_asian_ink", "East Asian Ink & Scrolls"),
        ("south_asian", "South Asian & Indian Art"),
        ("islamic_persian", "Islamic, Persian & Ottoman Art"),
        ("latin_american", "Latin American Art"),
        ("african_oceanic", "African & Oceanic Art"),
        ("dutch_masters", "Dutch & Flemish Masters"),
        ("renaissance", "Renaissance & Classical"),
        ("architecture", "Architecture & Historic Cities"),
        ("botanical", "Botanical & Floral"),
        ("wildlife", "Animals & Wildlife"),
        ("still_life", "Still Life"),
        ("abstract_modern", "Abstract & Modern"),
        ("portraits", "Portraits & Figures"),
    ]
}

enum MuseumDirectory {
    static let all: [(slug: String, title: String)] = [
        ("met", "The Metropolitan Museum of Art"),
        ("aic", "Art Institute of Chicago"),
        ("cma", "Cleveland Museum of Art"),
        ("nga", "National Gallery of Art"),
        ("rijksmuseum", "Rijksmuseum"),
        ("vam_london", "Victoria & Albert Museum"),
        ("smithsonian", "Smithsonian Open Access"),
        ("harvard_art", "Harvard Art Museums"),
        ("europeana", "Europeana Cultural Heritage"),
        ("tepapa_nz", "Te Papa Tongarewa (NZ)"),
        ("wikimedia_featured", "Wikimedia Commons Featured"),
        ("smk_denmark", "SMK National Gallery of Denmark"),
        ("npm_taipei", "National Palace Museum (Taipei)"),
        ("palace_beijing", "The Palace Museum (Beijing)"),
        ("tnm_japan", "Tokyo & Kyoto National Museums"),
        ("nmk_korea", "National Museum of Korea"),
        ("nm_delhi", "National Museum, New Delhi"),
        ("mia_doha", "Islamic & Persian Archives"),
        ("munal_mexico", "Museo Nacional de Arte (Mexico)"),
        ("pinacoteca_sp", "Pinacoteca de São Paulo"),
        ("mnba_argentina", "Museo Nacional de Bellas Artes"),
        ("auckland_art", "Auckland Art Gallery Toi o Tāmaki"),
        ("african_commons", "African Art Archives"),
        ("nps", "U.S. National Parks"),
        ("loc", "Library of Congress"),
    ]

    static func name(for slug: String) -> String {
        all.first(where: { $0.slug == slug })?.title ?? slug.replacingOccurrences(of: "_", with: " ").capitalized
    }
}
