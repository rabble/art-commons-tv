import 'dart:math' as math;

import 'package:commons_frame/l10n/generated/app_localizations.dart';
import 'package:commons_frame/models/artwork.dart';
import 'package:commons_frame/models/frame_settings.dart';
import 'package:commons_frame/ui/theme.dart';
import 'package:flutter/material.dart';

/// Quiet 10-foot dark frosted drawer opened via `ArrowDown` for browsing
/// smart feeds, all 16 categories, all 7 commons institutions, Frame Settings,
/// and About the Commons.
class BottomShelf extends StatefulWidget {
  const BottomShelf({
    super.key,
    required this.settings,
    required this.onSelectFeed,
    required this.onUpdateSettings,
    required this.onResetTasteProfile,
    required this.onClose,
  });

  final FrameSettings settings;
  final ValueChanged<String> onSelectFeed;
  final ValueChanged<FrameSettings> onUpdateSettings;
  final VoidCallback onResetTasteProfile;
  final VoidCallback onClose;

  @override
  State<BottomShelf> createState() => _BottomShelfState();
}

class _BottomShelfState extends State<BottomShelf> {
  final FocusNode _forYouFocusNode =
      FocusNode(debugLabel: 'shelf_feed_for_you');
  final FocusNode _clearFocusNode =
      FocusNode(debugLabel: 'shelf_categories_clear');

  @override
  void dispose() {
    _forYouFocusNode.dispose();
    _clearFocusNode.dispose();
    super.dispose();
  }

  void _handleClearCategories() {
    final clearWasFocused = _clearFocusNode.hasFocus;
    widget.onSelectFeed(FrameSettings.defaultFeedId);
    if (clearWasFocused) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) {
          _forYouFocusNode.requestFocus();
        }
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final viewportHeight = MediaQuery.sizeOf(context).height;
    final drawerMaxHeight = math.min(viewportHeight * 0.74, 720.0);
    final selectedCategories =
        parseSelectedCategories(widget.settings.activeFeedId);

    return FocusScope(
      autofocus: true,
      child: Stack(
        fit: StackFit.expand,
        children: <Widget>[
          GestureDetector(
            onTap: widget.onClose,
            behavior: HitTestBehavior.opaque,
            child: ColoredBox(
              color: Colors.black.withValues(alpha: 0.48),
            ),
          ),
          Align(
            alignment: Alignment.bottomCenter,
            child: ConstrainedBox(
              constraints: BoxConstraints(
                maxWidth: 1680,
                maxHeight: drawerMaxHeight,
              ),
              child: Container(
                width: double.infinity,
                decoration: BoxDecoration(
                  color: CommonsTheme.surfaceDark,
                  borderRadius: const BorderRadius.vertical(
                    top: Radius.circular(24),
                  ),
                  border: Border.all(
                    color: Colors.white.withValues(alpha: 0.12),
                  ),
                  boxShadow: <BoxShadow>[
                    BoxShadow(
                      color: Colors.black.withValues(alpha: 0.55),
                      blurRadius: 32,
                      offset: const Offset(0, -8),
                    ),
                  ],
                ),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: <Widget>[
                    Padding(
                      padding: const EdgeInsets.fromLTRB(36, 22, 36, 14),
                      child: Row(
                        children: <Widget>[
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: <Widget>[
                                Text(
                                  l10n.appTitle,
                                  style: const TextStyle(
                                    fontSize: 24,
                                    fontWeight: FontWeight.w600,
                                    color: CommonsTheme.textPrimary,
                                  ),
                                ),
                                const SizedBox(height: 2),
                                Text(
                                  l10n.appTagline,
                                  style: const TextStyle(
                                    fontSize: 14,
                                    color: CommonsTheme.textMuted,
                                  ),
                                ),
                              ],
                            ),
                          ),
                          CommonsFocusChip(
                            label: l10n.placardClose,
                            icon: Icons.close,
                            onPressed: widget.onClose,
                          ),
                        ],
                      ),
                    ),
                    Divider(
                      height: 1,
                      color: Colors.white.withValues(alpha: 0.10),
                    ),
                    Flexible(
                      child: SingleChildScrollView(
                        padding: const EdgeInsets.fromLTRB(36, 22, 36, 36),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: <Widget>[
                            // 1. Smart Feeds
                            _SectionHeader(title: l10n.shelfFeeds),
                            const SizedBox(height: 12),
                            Wrap(
                              spacing: 12,
                              runSpacing: 12,
                              children: <Widget>[
                                CommonsFocusChip(
                                  focusNode: _forYouFocusNode,
                                  label: l10n.feedForYou,
                                  icon: Icons.auto_awesome_outlined,
                                  selected:
                                      widget.settings.activeFeedId == 'for_you',
                                  autofocus: true,
                                  onPressed: () =>
                                      widget.onSelectFeed('for_you'),
                                ),
                                CommonsFocusChip(
                                  label: l10n.feedFavorites,
                                  icon: Icons.favorite_border,
                                  selected: widget.settings.activeFeedId ==
                                      'favorites',
                                  onPressed: () =>
                                      widget.onSelectFeed('favorites'),
                                ),
                                CommonsFocusChip(
                                  label: l10n.feedNewToYou,
                                  icon: Icons.explore_outlined,
                                  selected: widget.settings.activeFeedId ==
                                      'new_to_you',
                                  onPressed: () =>
                                      widget.onSelectFeed('new_to_you'),
                                ),
                              ],
                            ),

                            const SizedBox(height: 26),
                            // 2. All 16 Categories (multi-select)
                            Wrap(
                              spacing: 12,
                              runSpacing: 8,
                              crossAxisAlignment: WrapCrossAlignment.center,
                              children: <Widget>[
                                _SectionHeader(title: l10n.shelfCategories),
                                Text(
                                  l10n.categoriesMixHint,
                                  style: const TextStyle(
                                    fontSize: 13,
                                    color: CommonsTheme.textMuted,
                                  ),
                                ),
                                if (selectedCategories.isNotEmpty)
                                  CommonsFocusChip(
                                    key: const ValueKey<String>(
                                      'categories-clear',
                                    ),
                                    focusNode: _clearFocusNode,
                                    label: l10n.categoriesClear,
                                    icon: Icons.close,
                                    onPressed: _handleClearCategories,
                                  ),
                              ],
                            ),
                            const SizedBox(height: 12),
                            Wrap(
                              spacing: 12,
                              runSpacing: 12,
                              children: Artwork.validCategorySlugs.map((slug) {
                                final isSelected =
                                    selectedCategories.contains(slug);
                                return CommonsFocusChip(
                                  key: ValueKey<String>('feed-cat:$slug'),
                                  label: categoryLabel(l10n, slug),
                                  icon: isSelected ? Icons.check : null,
                                  selected: isSelected,
                                  onPressed: () => widget.onSelectFeed(
                                    toggleCategoryFeedId(
                                      widget.settings.activeFeedId,
                                      slug,
                                    ),
                                  ),
                                );
                              }).toList(growable: false),
                            ),

                            const SizedBox(height: 26),
                            // 3. All 7 Institutions
                            _SectionHeader(title: l10n.shelfInstitutions),
                            const SizedBox(height: 12),
                            Wrap(
                              spacing: 12,
                              runSpacing: 12,
                              children: Artwork.validInstitutionSlugs
                                  .map(
                                    (slug) => CommonsFocusChip(
                                      label: institutionLabel(l10n, slug),
                                      icon: Icons.museum_outlined,
                                      selected: widget.settings.activeFeedId ==
                                          'inst:$slug',
                                      onPressed: () =>
                                          widget.onSelectFeed('inst:$slug'),
                                    ),
                                  )
                                  .toList(growable: false),
                            ),

                            const SizedBox(height: 28),
                            // 4. Frame Settings
                            _SectionHeader(title: l10n.shelfSettings),
                            const SizedBox(height: 16),

                            _SettingGroupLabel(label: l10n.settingsRotation),
                            const SizedBox(height: 10),
                            Wrap(
                              spacing: 12,
                              runSpacing: 12,
                              children: FrameSettings.validRotationChoices
                                  .map(
                                    (seconds) => CommonsFocusChip(
                                      label: intervalLabel(l10n, seconds),
                                      selected:
                                          widget.settings.rotationSeconds ==
                                              seconds,
                                      onPressed: () => widget.onUpdateSettings(
                                        widget.settings.copyWith(
                                          rotationSeconds: seconds,
                                        ),
                                      ),
                                    ),
                                  )
                                  .toList(growable: false),
                            ),

                            const SizedBox(height: 18),
                            _SettingGroupLabel(label: l10n.settingsMatStyle),
                            const SizedBox(height: 10),
                            Wrap(
                              spacing: 12,
                              runSpacing: 12,
                              children: MatStyle.values
                                  .map(
                                    (style) => CommonsFocusChip(
                                      label: matStyleLabel(l10n, style),
                                      selected:
                                          widget.settings.matStyle == style,
                                      onPressed: () => widget.onUpdateSettings(
                                        widget.settings.copyWith(
                                          matStyle: style,
                                        ),
                                      ),
                                    ),
                                  )
                                  .toList(growable: false),
                            ),

                            const SizedBox(height: 18),
                            _SettingGroupLabel(
                                label: l10n.settingsMediaFilter),
                            const SizedBox(height: 10),
                            Wrap(
                              spacing: 12,
                              runSpacing: 12,
                              children: MediaFilter.values
                                  .map(
                                    (mode) => CommonsFocusChip(
                                      label: mediaFilterLabel(l10n, mode),
                                      selected:
                                          widget.settings.mediaFilter == mode,
                                      onPressed: () => widget.onUpdateSettings(
                                        widget.settings.copyWith(
                                          mediaFilter: mode,
                                        ),
                                      ),
                                    ),
                                  )
                                  .toList(growable: false),
                            ),

                            const SizedBox(height: 18),
                            _SettingGroupLabel(
                                label: l10n.settingsAspectFilter),
                            const SizedBox(height: 10),
                            Wrap(
                              spacing: 12,
                              runSpacing: 12,
                              children: AspectFilter.values
                                  .map(
                                    (mode) => CommonsFocusChip(
                                      label: aspectFilterLabel(l10n, mode),
                                      selected:
                                          widget.settings.aspectFilter == mode,
                                      onPressed: () => widget.onUpdateSettings(
                                        widget.settings.copyWith(
                                          aspectFilter: mode,
                                        ),
                                      ),
                                    ),
                                  )
                                  .toList(growable: false),
                            ),

                            const SizedBox(height: 18),
                            _SettingGroupLabel(
                                label: l10n.settingsLocationPill),
                            const SizedBox(height: 10),
                            Wrap(
                              spacing: 12,
                              runSpacing: 12,
                              children: LocationPillMode.values
                                  .map(
                                    (mode) => CommonsFocusChip(
                                      label: locationPillModeLabel(l10n, mode),
                                      selected:
                                          widget.settings.locationPillMode ==
                                              mode,
                                      onPressed: () => widget.onUpdateSettings(
                                        widget.settings.copyWith(
                                          locationPillMode: mode,
                                        ),
                                      ),
                                    ),
                                  )
                                  .toList(growable: false),
                            ),

                            const SizedBox(height: 18),
                            _SettingGroupLabel(label: l10n.settingsLanguage),
                            const SizedBox(height: 10),
                            Wrap(
                              spacing: 12,
                              runSpacing: 12,
                              children: <Widget>[
                                CommonsFocusChip(
                                  label: l10n.languageAuto,
                                  selected:
                                      widget.settings.localeOverride == null,
                                  onPressed: () => widget.onUpdateSettings(
                                    widget.settings.copyWith(
                                      clearLocaleOverride: true,
                                    ),
                                  ),
                                ),
                                CommonsFocusChip(
                                  label: l10n.languageEn,
                                  selected:
                                      widget.settings.localeOverride == 'en',
                                  onPressed: () => widget.onUpdateSettings(
                                    widget.settings.copyWith(
                                      localeOverride: 'en',
                                    ),
                                  ),
                                ),
                                CommonsFocusChip(
                                  label: l10n.languageKo,
                                  selected:
                                      widget.settings.localeOverride == 'ko',
                                  onPressed: () => widget.onUpdateSettings(
                                    widget.settings.copyWith(
                                      localeOverride: 'ko',
                                    ),
                                  ),
                                ),
                              ],
                            ),

                            const SizedBox(height: 18),
                            Wrap(
                              spacing: 24,
                              runSpacing: 12,
                              crossAxisAlignment: WrapCrossAlignment.center,
                              children: <Widget>[
                                Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: <Widget>[
                                    Text(
                                      l10n.settingsResetTaste,
                                      style: const TextStyle(
                                        fontSize: 16,
                                        fontWeight: FontWeight.w500,
                                        color: CommonsTheme.textPrimary,
                                      ),
                                    ),
                                    const SizedBox(height: 2),
                                    Text(
                                      l10n.settingsResetTasteDesc,
                                      style: const TextStyle(
                                        fontSize: 13,
                                        color: CommonsTheme.textMuted,
                                      ),
                                    ),
                                  ],
                                ),
                                CommonsFocusChip(
                                  label: l10n.settingsResetConfirm,
                                  icon: Icons.refresh,
                                  destructive: true,
                                  onPressed: widget.onResetTasteProfile,
                                ),
                              ],
                            ),

                            const SizedBox(height: 28),
                            // 5. About the Commons
                            _SectionHeader(title: l10n.shelfAbout),
                            const SizedBox(height: 10),
                            Container(
                              width: double.infinity,
                              padding: const EdgeInsets.all(20),
                              decoration: BoxDecoration(
                                color: Colors.white.withValues(alpha: 0.03),
                                borderRadius: BorderRadius.circular(14),
                                border: Border.all(
                                  color: CommonsTheme.borderSubtle,
                                ),
                              ),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: <Widget>[
                                  Text(
                                    l10n.aboutTitle,
                                    style: const TextStyle(
                                      fontSize: 18,
                                      fontWeight: FontWeight.w600,
                                      color: CommonsTheme.textPrimary,
                                    ),
                                  ),
                                  const SizedBox(height: 8),
                                  Text(
                                    l10n.aboutBody,
                                    style: const TextStyle(
                                      fontSize: 15,
                                      height: 1.45,
                                      color: CommonsTheme.textSecondary,
                                    ),
                                  ),
                                  const SizedBox(height: 10),
                                  Text(
                                    l10n.aboutLicenseNote,
                                    style: const TextStyle(
                                      fontSize: 14,
                                      color: CommonsTheme.accentGold,
                                    ),
                                  ),
                                  const SizedBox(height: 6),
                                  Text(
                                    l10n.aboutPrivacyNote,
                                    style: const TextStyle(
                                      fontSize: 14,
                                      color: CommonsTheme.textMuted,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _SectionHeader extends StatelessWidget {
  const _SectionHeader({required this.title});

  final String title;

  @override
  Widget build(BuildContext context) {
    return Text(
      title,
      style: const TextStyle(
        fontSize: 15,
        fontWeight: FontWeight.w600,
        letterSpacing: 0.8,
        color: CommonsTheme.accentGold,
      ),
    );
  }
}

class _SettingGroupLabel extends StatelessWidget {
  const _SettingGroupLabel({required this.label});

  final String label;

  @override
  Widget build(BuildContext context) {
    return Text(
      label,
      style: const TextStyle(
        fontSize: 15,
        fontWeight: FontWeight.w500,
        color: CommonsTheme.textSecondary,
      ),
    );
  }
}
