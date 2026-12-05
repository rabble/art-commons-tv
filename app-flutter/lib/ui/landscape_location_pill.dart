import 'dart:async';

import 'package:commons_frame/models/artwork.dart';
import 'package:commons_frame/models/frame_settings.dart';
import 'package:commons_frame/ui/theme.dart';
import 'package:flutter/material.dart';

/// Quiet translucent corner pill displaying a verified landscape's depicted
/// place name. Alternates bottom-left / bottom-right corners with micro pixel
/// offsets across transitions for OLED burn-in safety.
class LandscapeLocationPill extends StatefulWidget {
  const LandscapeLocationPill({
    super.key,
    required this.artwork,
    required this.langCode,
    required this.mode,
    required this.transitionIndex,
  });

  final Artwork artwork;
  final String langCode;
  final LocationPillMode mode;
  final int transitionIndex;

  @override
  State<LandscapeLocationPill> createState() => _LandscapeLocationPillState();
}

class _LandscapeLocationPillState extends State<LandscapeLocationPill> {
  Timer? _fadeTimer;
  bool _visible = true;

  @override
  void initState() {
    super.initState();
    _armFadeTimer();
  }

  @override
  void didUpdateWidget(covariant LandscapeLocationPill oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.artwork.id != widget.artwork.id ||
        oldWidget.transitionIndex != widget.transitionIndex ||
        oldWidget.mode != widget.mode) {
      _armFadeTimer();
    }
  }

  void _armFadeTimer() {
    _fadeTimer?.cancel();
    _fadeTimer = null;

    if (widget.mode == LocationPillMode.off) {
      _visible = false;
      return;
    }

    _visible = true;
    if (widget.mode == LocationPillMode.fade15s) {
      _fadeTimer = Timer(const Duration(seconds: 15), () {
        if (mounted) {
          setState(() => _visible = false);
        }
      });
    }
  }

  @override
  void dispose() {
    _fadeTimer?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final location = widget.artwork.localizedLocation(widget.langCode);
    if (location == null || widget.mode == LocationPillMode.off) {
      return const SizedBox.shrink();
    }

    final isBottomLeft = widget.transitionIndex.isEven;
    final dx = (widget.transitionIndex % 3) * 4.0;
    final dy = ((widget.transitionIndex ~/ 2) % 3) * 3.0;

    return IgnorePointer(
      child: SafeArea(
        child: Align(
          alignment:
              isBottomLeft ? Alignment.bottomLeft : Alignment.bottomRight,
          child: Padding(
            padding: EdgeInsets.only(
              left: isBottomLeft ? 38.0 + dx : 38.0,
              right: isBottomLeft ? 38.0 : 38.0 + dx,
              bottom: 32.0 + dy,
            ),
            child: AnimatedOpacity(
              opacity: _visible ? 1.0 : 0.0,
              duration: const Duration(milliseconds: 600),
              curve: Curves.easeInOut,
              child: Container(
                key: const Key('landscape_location_pill'),
                constraints: const BoxConstraints(maxWidth: 460),
                padding: const EdgeInsets.symmetric(
                  horizontal: 16,
                  vertical: 9,
                ),
                decoration: BoxDecoration(
                  color: CommonsTheme.surfacePill,
                  borderRadius: BorderRadius.circular(999),
                  border: Border.all(
                    color: CommonsTheme.borderSubtle,
                    width: 1,
                  ),
                  boxShadow: <BoxShadow>[
                    BoxShadow(
                      color: Colors.black.withValues(alpha: 0.36),
                      blurRadius: 16,
                      offset: const Offset(0, 4),
                    ),
                  ],
                ),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: <Widget>[
                    const Icon(
                      Icons.place_outlined,
                      size: 16,
                      color: CommonsTheme.accentGold,
                    ),
                    const SizedBox(width: 8),
                    Flexible(
                      child: Text(
                        location,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                          fontSize: 16,
                          fontWeight: FontWeight.w500,
                          letterSpacing: 0.2,
                          color: CommonsTheme.textPrimary,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
