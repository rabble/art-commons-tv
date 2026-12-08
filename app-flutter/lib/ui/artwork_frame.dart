import 'dart:math' as math;

import 'package:commons_frame/models/artwork.dart';
import 'package:commons_frame/models/frame_settings.dart';
import 'package:commons_frame/ui/theme.dart';
import 'package:flutter/material.dart';

/// Builder function returning an [ImageProvider] for a given [Artwork].
/// Injectable for fast deterministic offline widget tests.
typedef ImageProviderBuilder = ImageProvider<Object> Function(Artwork artwork);

/// Default production image provider backed by [NetworkImage], wrapped with
/// [ResizeImage] capped to 4K UHD TV display bounds (3840x2160 full-bleed,
/// 3340x1880 matted) so 4K artworks keep crisp native detail while oversized
/// scans cannot exhaust TV GPU memory.
ImageProvider<Object> defaultImageProviderBuilder(Artwork artwork) {
  final base = NetworkImage(artwork.imageUrl);
  final maxW = artwork.canFillScreen ? 3840 : 3340;
  final maxH = artwork.canFillScreen ? 2160 : 1880;
  if (artwork.width <= maxW && artwork.height <= maxH) {
    return base;
  }
  final scaleW = maxW / artwork.width;
  final scaleH = maxH / artwork.height;
  if (scaleW <= scaleH) {
    return ResizeImage.resizeIfNeeded(
      math.max(1, maxW),
      null,
      base,
    );
  }
  return ResizeImage.resizeIfNeeded(
    null,
    math.max(1, maxH),
    base,
  );
}

/// Caps Flutter's global decoded image cache for multi-hour 4K OLED TV stability.
void configureImageCache() {
  final cache = PaintingBinding.instance.imageCache;
  cache.maximumSize = 20;
  cache.maximumSizeBytes = 128 << 20;
}

/// Renders the current [Artwork] inside an OLED-safe gallery mat (or
/// edge-to-edge full-bleed for widescreen works / `MatStyle.fullBleed`) with
/// smooth 1200ms crossfade transitions.
class ArtworkFrame extends StatelessWidget {
  const ArtworkFrame({
    super.key,
    required this.artwork,
    required this.matStyle,
    required this.transitionIndex,
    required this.imageProviderBuilder,
    this.onImageError,
    this.onImageLoaded,
  });

  final Artwork artwork;
  final MatStyle matStyle;
  final int transitionIndex;
  final ImageProviderBuilder imageProviderBuilder;
  final ValueChanged<Artwork>? onImageError;
  final ValueChanged<Artwork>? onImageLoaded;

  @override
  Widget build(BuildContext context) {
    return ColoredBox(
      color: CommonsTheme.canvasBackground,
      child: AnimatedSwitcher(
        duration: const Duration(milliseconds: 1200),
        switchInCurve: Curves.easeInOut,
        switchOutCurve: Curves.easeInOut,
        layoutBuilder: (currentChild, previousChildren) {
          return Stack(
            fit: StackFit.expand,
            alignment: Alignment.center,
            children: <Widget>[
              ...previousChildren,
              if (currentChild != null) currentChild,
            ],
          );
        },
        child: RepaintBoundary(
          key: ValueKey<String>(
            '${artwork.id}:${matStyle.name}:$transitionIndex',
          ),
          child: _FramedArtworkCanvas(
            artwork: artwork,
            matStyle: matStyle,
            imageProvider: imageProviderBuilder(artwork),
            onImageError: onImageError,
            onImageLoaded: onImageLoaded,
          ),
        ),
      ),
    );
  }
}

class _FramedArtworkCanvas extends StatefulWidget {
  const _FramedArtworkCanvas({
    required this.artwork,
    required this.matStyle,
    required this.imageProvider,
    this.onImageError,
    this.onImageLoaded,
  });

  final Artwork artwork;
  final MatStyle matStyle;
  final ImageProvider<Object> imageProvider;
  final ValueChanged<Artwork>? onImageError;
  final ValueChanged<Artwork>? onImageLoaded;

  @override
  State<_FramedArtworkCanvas> createState() => _FramedArtworkCanvasState();
}

class _FramedArtworkCanvasState extends State<_FramedArtworkCanvas> {
  bool _errorReported = false;
  bool _loadedReported = false;

  @override
  void didUpdateWidget(covariant _FramedArtworkCanvas oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.artwork.id != widget.artwork.id ||
        oldWidget.imageProvider != widget.imageProvider) {
      _errorReported = false;
      _loadedReported = false;
    }
  }

  Widget _buildImage(BoxFit fit) {
    return Image(
      image: widget.imageProvider,
      fit: fit,
      gaplessPlayback: true,
      filterQuality: FilterQuality.medium,
      frameBuilder: (context, child, frame, wasSynchronouslyLoaded) {
        if (frame != null && !_loadedReported) {
          _loadedReported = true;
          WidgetsBinding.instance.addPostFrameCallback((_) {
            if (mounted) {
              widget.onImageLoaded?.call(widget.artwork);
            }
          });
        }
        if (wasSynchronouslyLoaded) {
          return child;
        }
        return AnimatedOpacity(
          opacity: frame == null ? 0.0 : 1.0,
          duration: const Duration(milliseconds: 280),
          curve: Curves.easeOut,
          child: child,
        );
      },
      errorBuilder: (context, error, stackTrace) {
        if (!_errorReported) {
          _errorReported = true;
          WidgetsBinding.instance.addPostFrameCallback((_) {
            if (mounted) {
              widget.onImageError?.call(widget.artwork);
            }
          });
        }
        return const SizedBox.shrink();
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    final wantsFullBleed = widget.matStyle == MatStyle.fullBleed;
    final autoFullBleed = widget.artwork.canFillScreen;

    if (autoFullBleed || (wantsFullBleed && widget.artwork.canSafeCover)) {
      return SizedBox.expand(
        child: ColoredBox(
          color: CommonsTheme.canvasBackground,
          child: _buildImage(BoxFit.cover),
        ),
      );
    }

    if (wantsFullBleed) {
      return SizedBox.expand(
        child: ColoredBox(
          color: CommonsTheme.canvasBackground,
          child: _buildImage(BoxFit.contain),
        ),
      );
    }

    final isWarmLinen = widget.matStyle == MatStyle.warmLinen;
    final matColor = isWarmLinen
        ? CommonsTheme.warmLinenMat
        : computeDarkGalleryMatColor(widget.artwork.dominantHex);

    return SizedBox.expand(
      child: ColoredBox(
        color: matColor,
        child: LayoutBuilder(
          builder: (context, constraints) {
            final horizontalPad =
                (constraints.maxWidth * 0.065).clamp(16.0, 96.0);
            final verticalPad =
                (constraints.maxHeight * 0.065).clamp(16.0, 72.0);
            return Padding(
              padding: EdgeInsets.symmetric(
                horizontal: horizontalPad,
                vertical: verticalPad,
              ),
              child: Center(
                child: DecoratedBox(
                  decoration: BoxDecoration(
                    border: Border.all(
                      color: isWarmLinen
                          ? CommonsTheme.warmLinenBevel.withValues(alpha: 0.45)
                          : Colors.white.withValues(alpha: 0.08),
                      width: isWarmLinen ? 2.0 : 1.0,
                    ),
                    boxShadow: <BoxShadow>[
                      BoxShadow(
                        color: Colors.black.withValues(
                          alpha: isWarmLinen ? 0.28 : 0.48,
                        ),
                        blurRadius: 28,
                        spreadRadius: 2,
                        offset: const Offset(0, 10),
                      ),
                    ],
                  ),
                  child: _buildImage(BoxFit.contain),
                ),
              ),
            );
          },
        ),
      ),
    );
  }
}
