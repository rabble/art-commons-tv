import 'package:commons_frame/l10n/generated/app_localizations.dart';
import 'package:commons_frame/models/artwork.dart';
import 'package:commons_frame/ui/theme.dart';
import 'package:flutter/material.dart';
import 'package:qr_flutter/qr_flutter.dart';

/// Gallery museum placard overlay toggled via `OK`/`Enter`, showing full
/// attribution, Commons license badge, scannable QR code to the museum record,
/// Like toggle, and "Less like this" hide action.
class MuseumPlacard extends StatelessWidget {
  const MuseumPlacard({
    super.key,
    required this.artwork,
    required this.langCode,
    required this.isFavorite,
    required this.onToggleFavorite,
    required this.onHideArtwork,
    required this.onClose,
  });

  final Artwork artwork;
  final String langCode;
  final bool isFavorite;
  final VoidCallback onToggleFavorite;
  final VoidCallback onHideArtwork;
  final VoidCallback onClose;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final location = artwork.localizedLocation(langCode);
    final institutionDisplay = langCode == 'en'
        ? artwork.sourceInstitution
        : (tryInstitutionLabel(l10n, artwork.institutionSlug) ??
            artwork.sourceInstitution);
    final licenseLabel = artwork.isCc0
        ? l10n.placardCc0Badge
        : artwork.license == 'Public Domain'
            ? l10n.placardPdBadge
            : artwork.license;

    return FocusScope(
      autofocus: true,
      child: Stack(
        fit: StackFit.expand,
        children: <Widget>[
          GestureDetector(
            onTap: onClose,
            behavior: HitTestBehavior.opaque,
            child: ColoredBox(
              color: Colors.black.withValues(alpha: 0.62),
            ),
          ),
          Center(
            child: ConstrainedBox(
              constraints: BoxConstraints(
                maxWidth: 860,
                maxHeight: MediaQuery.sizeOf(context).height * 0.86,
              ),
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Material(
                  color: CommonsTheme.surfaceDark,
                  elevation: 20,
                  borderRadius: BorderRadius.circular(20),
                  child: Container(
                    decoration: BoxDecoration(
                      borderRadius: BorderRadius.circular(20),
                      border: Border.all(
                        color: CommonsTheme.borderSubtle,
                        width: 1,
                      ),
                    ),
                    padding: const EdgeInsets.all(32),
                    child: SingleChildScrollView(
                      child: LayoutBuilder(
                        builder: (context, constraints) {
                          final wide = constraints.maxWidth >= 560;
                          final metadataPane = _MetadataColumn(
                            l10n: l10n,
                            artwork: artwork,
                            location: location,
                            institutionDisplay: institutionDisplay,
                            licenseLabel: licenseLabel,
                            isFavorite: isFavorite,
                            onToggleFavorite: onToggleFavorite,
                            onHideArtwork: onHideArtwork,
                            onClose: onClose,
                          );
                          final qrPane = _QrRecordCard(
                            url: artwork.sourceUrl,
                            hint: l10n.placardQrHint,
                          );

                          if (wide) {
                            return Row(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: <Widget>[
                                Expanded(child: metadataPane),
                                const SizedBox(width: 32),
                                qrPane,
                              ],
                            );
                          }
                          return Column(
                            mainAxisSize: MainAxisSize.min,
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: <Widget>[
                              metadataPane,
                              const SizedBox(height: 24),
                              Center(child: qrPane),
                            ],
                          );
                        },
                      ),
                    ),
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _MetadataColumn extends StatelessWidget {
  const _MetadataColumn({
    required this.l10n,
    required this.artwork,
    required this.location,
    required this.institutionDisplay,
    required this.licenseLabel,
    required this.isFavorite,
    required this.onToggleFavorite,
    required this.onHideArtwork,
    required this.onClose,
  });

  final AppLocalizations l10n;
  final Artwork artwork;
  final String? location;
  final String institutionDisplay;
  final String licenseLabel;
  final bool isFavorite;
  final VoidCallback onToggleFavorite;
  final VoidCallback onHideArtwork;
  final VoidCallback onClose;

  @override
  Widget build(BuildContext context) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.start,
      children: <Widget>[
        Wrap(
          spacing: 12,
          runSpacing: 8,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: <Widget>[
            Text(
              l10n.placardTitle.toUpperCase(),
              style: const TextStyle(
                fontSize: 13,
                fontWeight: FontWeight.w600,
                letterSpacing: 1.4,
                color: CommonsTheme.accentGold,
              ),
            ),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
              decoration: BoxDecoration(
                color: CommonsTheme.accentGold.withValues(alpha: 0.14),
                borderRadius: BorderRadius.circular(999),
                border: Border.all(
                  color: CommonsTheme.accentGold.withValues(alpha: 0.45),
                ),
              ),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: <Widget>[
                  const Icon(
                    Icons.public,
                    size: 14,
                    color: CommonsTheme.accentGold,
                  ),
                  const SizedBox(width: 6),
                  Text(
                    licenseLabel,
                    style: const TextStyle(
                      fontSize: 13,
                      fontWeight: FontWeight.w600,
                      color: CommonsTheme.accentGold,
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
        const SizedBox(height: 14),
        Text(
          artwork.title,
          style: const TextStyle(
            fontSize: 28,
            fontWeight: FontWeight.w600,
            height: 1.2,
            color: CommonsTheme.textPrimary,
          ),
        ),
        const SizedBox(height: 18),
        _MetaRow(label: l10n.placardArtist, value: artwork.artist),
        _MetaRow(label: l10n.placardYear, value: artwork.year),
        _MetaRow(label: l10n.placardMedium, value: artwork.medium),
        if (location != null)
          _MetaRow(label: l10n.placardLocation, value: location!),
        _MetaRow(label: l10n.placardInstitution, value: institutionDisplay),
        const SizedBox(height: 10),
        Text(
          artwork.attributionText,
          style: const TextStyle(
            fontSize: 13,
            height: 1.4,
            color: CommonsTheme.textMuted,
          ),
        ),
        const SizedBox(height: 22),
        Wrap(
          spacing: 12,
          runSpacing: 12,
          children: <Widget>[
            CommonsFocusChip(
              label: isFavorite ? l10n.placardLiked : l10n.placardLike,
              icon: isFavorite ? Icons.favorite : Icons.favorite_border,
              selected: isFavorite,
              onPressed: onToggleFavorite,
            ),
            CommonsFocusChip(
              label: l10n.placardLessLikeThis,
              icon: Icons.visibility_off_outlined,
              destructive: true,
              onPressed: onHideArtwork,
            ),
            CommonsFocusChip(
              label: l10n.placardClose,
              icon: Icons.close,
              autofocus: true,
              onPressed: onClose,
            ),
          ],
        ),
      ],
    );
  }
}

class _MetaRow extends StatelessWidget {
  const _MetaRow({
    required this.label,
    required this.value,
  });

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          SizedBox(
            width: 136,
            child: Text(
              label,
              style: const TextStyle(
                fontSize: 15,
                fontWeight: FontWeight.w500,
                color: CommonsTheme.textMuted,
              ),
            ),
          ),
          Expanded(
            child: Text(
              value,
              style: const TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.w500,
                color: CommonsTheme.textPrimary,
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _QrRecordCard extends StatefulWidget {
  const _QrRecordCard({
    required this.url,
    required this.hint,
  });

  final String url;
  final String hint;

  @override
  State<_QrRecordCard> createState() => _QrRecordCardState();
}

class _QrRecordCardState extends State<_QrRecordCard> {
  late Widget _cachedQr;

  @override
  void initState() {
    super.initState();
    _cachedQr = _buildQr(widget.url);
  }

  @override
  void didUpdateWidget(covariant _QrRecordCard oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.url != widget.url) {
      _cachedQr = _buildQr(widget.url);
    }
  }

  Widget _buildQr(String url) {
    return RepaintBoundary(
      child: QrImageView(
        data: url,
        version: QrVersions.auto,
        size: 136,
        backgroundColor: const Color(0xFFF3EFE6),
        eyeStyle: const QrEyeStyle(
          eyeShape: QrEyeShape.square,
          color: Color(0xFF111216),
        ),
        dataModuleStyle: const QrDataModuleStyle(
          dataModuleShape: QrDataModuleShape.square,
          color: Color(0xFF111216),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: 184,
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: <Widget>[
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: const Color(0xFFF3EFE6),
              borderRadius: BorderRadius.circular(14),
            ),
            child: _cachedQr,
          ),
          const SizedBox(height: 12),
          Text(
            widget.hint,
            textAlign: TextAlign.center,
            style: const TextStyle(
              fontSize: 13,
              height: 1.35,
              color: CommonsTheme.textSecondary,
            ),
          ),
          if (_displayHost(widget.url).isNotEmpty) ...<Widget>[
            const SizedBox(height: 6),
            Text(
              _displayHost(widget.url),
              textAlign: TextAlign.center,
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(
                fontSize: 12,
                color: CommonsTheme.accentGold,
                fontWeight: FontWeight.w500,
              ),
            ),
          ],
        ],
      ),
    );
  }

  static final RegExp _wwwPrefix = RegExp(r'^www\.');

  static String _displayHost(String rawUrl) {
    final uri = Uri.tryParse(rawUrl);
    if (uri == null || uri.host.isEmpty) return '';
    return uri.host.replaceFirst(_wwwPrefix, '');
  }
}
