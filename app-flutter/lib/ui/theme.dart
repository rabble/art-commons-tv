import 'dart:math' as math;

import 'package:commons_frame/l10n/generated/app_localizations.dart';
import 'package:commons_frame/models/frame_settings.dart';
import 'package:flutter/material.dart';

final RegExp _hexColorPattern = RegExp(r'^#[0-9a-fA-F]{6}$');
final Map<String, Color> _darkMatColorCache = <String, Color>{};

/// Computes an OLED-safe low-luminance gallery mat tint derived from
/// [dominantHex], clamping HSL lightness to `<= 0.10` and muting excessive
/// saturation so non-widescreen artworks sit in a calm dark surround.
Color computeDarkGalleryMatColor(String dominantHex) {
  const fallback = Color(0xFF121318);
  final trimmed = dominantHex.trim();
  final cached = _darkMatColorCache[trimmed];
  if (cached != null) return cached;
  if (!_hexColorPattern.hasMatch(trimmed)) {
    return fallback;
  }
  final rgb = int.parse(trimmed.substring(1), radix: 16);
  final base = Color(0xFF000000 | rgb);
  final hsl = HSLColor.fromColor(base);
  // Clamp to 0.095 before 8-bit RGB quantization so resulting HSL lightness
  // remains strictly <= 0.10 on OLED panels.
  final clampedLightness = hsl.lightness.clamp(0.03, 0.095);
  final clampedSaturation = math.min(hsl.saturation, 0.35);
  final result = hsl
      .withLightness(clampedLightness)
      .withSaturation(clampedSaturation)
      .toColor();
  if (_darkMatColorCache.length >= 512) {
    _darkMatColorCache.clear();
  }
  _darkMatColorCache[trimmed] = result;
  return result;
}

/// Visual tokens and typography for Commons Frame's 10-foot OLED gallery UI.
abstract final class CommonsTheme {
  static const Color canvasBackground = Color(0xFF08080A);
  static const Color surfaceDark = Color(0xEC111318);
  static const Color surfacePill = Color(0xC20E1015);
  static const Color surfaceChip = Color(0xFF1A1D24);
  static const Color surfaceChipSelected = Color(0xFF2D2518);
  static const Color warmLinenMat = Color(0xFFDDD5C7);
  static const Color warmLinenBevel = Color(0xFF2B2722);
  static const Color accentGold = Color(0xFFD4AF6A);
  static const Color textPrimary = Color(0xFFF2EFE9);
  static const Color textSecondary = Color(0xFFB8B3A8);
  static const Color textMuted = Color(0xFF88837B);
  static const Color borderSubtle = Color(0x24FFFFFF);

  static ThemeData get darkTheme {
    final base = ThemeData.dark(useMaterial3: true);
    return base.copyWith(
      scaffoldBackgroundColor: canvasBackground,
      colorScheme: const ColorScheme.dark(
        primary: accentGold,
        onPrimary: Color(0xFF14110B),
        secondary: accentGold,
        surface: surfaceDark,
        onSurface: textPrimary,
      ),
      textTheme: base.textTheme.apply(
        bodyColor: textPrimary,
        displayColor: textPrimary,
      ),
    );
  }
}

/// Shared 10-foot TV focusable button/chip with unmistakable gold focus ring
/// and automatic `Scrollable.ensureVisible` behavior for D-pad navigation.
class CommonsFocusChip extends StatefulWidget {
  const CommonsFocusChip({
    super.key,
    required this.label,
    required this.onPressed,
    this.icon,
    this.selected = false,
    this.destructive = false,
    this.autofocus = false,
    this.focusNode,
  });

  final String label;
  final VoidCallback onPressed;
  final IconData? icon;
  final bool selected;
  final bool destructive;
  final bool autofocus;
  final FocusNode? focusNode;

  @override
  State<CommonsFocusChip> createState() => _CommonsFocusChipState();
}

class _CommonsFocusChipState extends State<CommonsFocusChip> {
  bool _focused = false;

  @override
  Widget build(BuildContext context) {
    final borderColor = _focused
        ? CommonsTheme.accentGold
        : (widget.selected
            ? CommonsTheme.accentGold.withValues(alpha: 0.72)
            : CommonsTheme.borderSubtle);

    final backgroundColor = _focused
        ? (widget.selected
            ? CommonsTheme.surfaceChipSelected
            : const Color(0xFF272B35))
        : (widget.selected
            ? CommonsTheme.surfaceChipSelected
            : CommonsTheme.surfaceChip);

    final foregroundColor = widget.destructive
        ? const Color(0xFFE5A49B)
        : (widget.selected || _focused
            ? CommonsTheme.textPrimary
            : CommonsTheme.textSecondary);

    return FocusableActionDetector(
      focusNode: widget.focusNode,
      autofocus: widget.autofocus,
      onFocusChange: (hasFocus) {
        if (mounted) {
          setState(() => _focused = hasFocus);
        }
        if (hasFocus) {
          Scrollable.ensureVisible(
            context,
            alignment: 0.35,
            duration: const Duration(milliseconds: 160),
          );
        }
      },
      actions: <Type, Action<Intent>>{
        ActivateIntent: CallbackAction<ActivateIntent>(
          onInvoke: (_) {
            widget.onPressed();
            return null;
          },
        ),
        ButtonActivateIntent: CallbackAction<ButtonActivateIntent>(
          onInvoke: (_) {
            widget.onPressed();
            return null;
          },
        ),
      },
      child: Material(
        color: backgroundColor,
        borderRadius: BorderRadius.circular(12),
        child: InkWell(
          borderRadius: BorderRadius.circular(12),
          canRequestFocus: false,
          onTap: widget.onPressed,
          child: AnimatedContainer(
            duration: const Duration(milliseconds: 140),
            padding: const EdgeInsets.symmetric(
              horizontal: 16,
              vertical: 11,
            ),
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(12),
              border: Border.all(
                color: borderColor,
                width: _focused ? 2.2 : 1.0,
              ),
            ),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: <Widget>[
                if (widget.icon != null) ...<Widget>[
                  Icon(
                    widget.icon,
                    size: 18,
                    color: widget.selected
                        ? CommonsTheme.accentGold
                        : foregroundColor,
                  ),
                  const SizedBox(width: 8),
                ],
                Flexible(
                  child: Text(
                    widget.label,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(
                      fontSize: 16,
                      fontWeight: widget.selected || _focused
                          ? FontWeight.w600
                          : FontWeight.w500,
                      color: foregroundColor,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// Returns the localized UI label for a canonical category slug.
String categoryLabel(AppLocalizations l10n, String slug) {
  return switch (slug) {
    'landscapes' => l10n.catLandscapes,
    'national_parks' => l10n.catNationalParks,
    'seascapes' => l10n.catSeascapes,
    'skies_sunsets' => l10n.catSkiesSunsets,
    'night_nocturnes' => l10n.catNightNocturnes,
    'impressionism' => l10n.catImpressionism,
    'ukiyo_e' => l10n.catUkiyoE,
    'east_asian_ink' => l10n.catEastAsianInk,
    'south_asian' => l10n.catSouthAsian,
    'islamic_persian' => l10n.catIslamicPersian,
    'latin_american' => l10n.catLatinAmerican,
    'african_oceanic' => l10n.catAfricanOceanic,
    'dutch_masters' => l10n.catDutchMasters,
    'renaissance' => l10n.catRenaissance,
    'architecture' => l10n.catArchitecture,
    'botanical' => l10n.catBotanical,
    'wildlife' => l10n.catWildlife,
    'still_life' => l10n.catStillLife,
    'abstract_modern' => l10n.catAbstractModern,
    'portraits' => l10n.catPortraits,
    'space_cosmos' => l10n.catSpaceCosmos,
    'photography' => l10n.catPhotography,
    _ => slug,
  };
}

/// Returns the localized institution name if [slug] is a canonical slug,
/// or `null` otherwise.
String? tryInstitutionLabel(AppLocalizations l10n, String slug) {
  return switch (slug) {
    'met' => l10n.instMet,
    'aic' => l10n.instAic,
    'cma' => l10n.instCma,
    'nga' => l10n.instNga,
    'rijksmuseum' => l10n.instRijksmuseum,
    'nps' => l10n.instNps,
    'loc' => l10n.instLoc,
    'npm_taipei' => l10n.instNpmTaipei,
    'palace_beijing' => l10n.instPalaceBeijing,
    'tnm_japan' => l10n.instTnmJapan,
    'nmk_korea' => l10n.instNmkKorea,
    'nm_delhi' => l10n.instNmDelhi,
    'mia_doha' => l10n.instMiaDoha,
    'munal_mexico' => l10n.instMunalMexico,
    'pinacoteca_sp' => l10n.instPinacotecaSp,
    'mnba_argentina' => l10n.instMnbaArgentina,
    'auckland_art' => l10n.instAucklandArt,
    'african_commons' => l10n.instAfricanCommons,
    'smk_denmark' => l10n.instSmkDenmark,
    'vam_london' => l10n.instVamLondon,
    'wikimedia_featured' => l10n.instWikimediaFeatured,
    'harvard_art' => l10n.instHarvardArt,
    'smithsonian' => l10n.instSmithsonian,
    'europeana' => l10n.instEuropeana,
    'tepapa_nz' => l10n.instTepapaNz,
    'nasa_images' => l10n.instNasaImages,
    'esa_eso' => l10n.instEsaEso,
    'usgs_earth' => l10n.instUsgsEarth,
    'wp_photos' => l10n.instWpPhotos,
    'wiki_loves' => l10n.instWikiLoves,
    'wellcome' => l10n.instWellcome,
    'japan_search' => l10n.instJapanSearch,
    _ => null,
  };
}

/// Returns the localized label for a canonical institution slug.
String institutionLabel(AppLocalizations l10n, String slug) {
  return tryInstitutionLabel(l10n, slug) ?? slug;
}

/// Returns the localized label for a rotation interval choice in seconds.
String intervalLabel(AppLocalizations l10n, int seconds) {
  return switch (seconds) {
    60 => l10n.interval60,
    90 => l10n.interval90,
    120 => l10n.interval120,
    300 => l10n.interval300,
    900 => l10n.interval900,
    0 => l10n.interval0,
    _ => l10n.interval90,
  };
}

/// Returns the localized label for a [MatStyle].
String matStyleLabel(AppLocalizations l10n, MatStyle style) {
  return switch (style) {
    MatStyle.darkGallery => l10n.matDarkGallery,
    MatStyle.warmLinen => l10n.matWarmLinen,
    MatStyle.fullBleed => l10n.matFullBleed,
  };
}

/// Returns the localized label for an [AspectFilter].
String aspectFilterLabel(AppLocalizations l10n, AspectFilter mode) {
  return switch (mode) {
    AspectFilter.all => l10n.aspectAll,
    AspectFilter.widescreen => l10n.aspectWidescreen,
  };
}

/// Returns the localized label for a [MediaFilter].
String mediaFilterLabel(AppLocalizations l10n, MediaFilter mode) {
  return switch (mode) {
    MediaFilter.all => l10n.mediaAll,
    MediaFilter.painting => l10n.mediaPainting,
    MediaFilter.photo => l10n.mediaPhoto,
  };
}

/// Returns the localized label for a [LocationPillMode].
String locationPillModeLabel(AppLocalizations l10n, LocationPillMode mode) {
  return switch (mode) {
    LocationPillMode.always => l10n.locationAlways,
    LocationPillMode.fade15s => l10n.locationFade15s,
    LocationPillMode.off => l10n.locationOff,
  };
}

/// Returns the localized display name for any active feed identifier.
String feedLabel(AppLocalizations l10n, String feedId) {
  if (feedId == 'for_you') return l10n.feedForYou;
  if (feedId == 'favorites') return l10n.feedFavorites;
  if (feedId == 'new_to_you') return l10n.feedNewToYou;
  if (feedId.startsWith('cat:') || feedId.startsWith('cats:')) {
    final selected = parseSelectedCategories(feedId);
    if (selected.isEmpty) return l10n.feedForYou;
    return selected.map((slug) => categoryLabel(l10n, slug)).join(', ');
  }
  if (feedId.startsWith('inst:')) {
    return institutionLabel(l10n, feedId.substring(5));
  }
  return l10n.feedForYou;
}
