import 'package:commons_frame/l10n/generated/app_localizations.dart';
import 'package:commons_frame/ui/theme.dart';
import 'package:flutter/material.dart';

/// LG Seller Lounge QA-compliant Exit Confirmation dialog shown when pressing
/// Back/Escape from the bare gallery canvas.
class ExitDialog extends StatelessWidget {
  const ExitDialog({
    super.key,
    required this.onConfirmExit,
    required this.onCancel,
  });

  final VoidCallback onConfirmExit;
  final VoidCallback onCancel;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;

    return Semantics(
      scopesRoute: true,
      namesRoute: true,
      explicitChildNodes: true,
      child: FocusScope(
        autofocus: true,
        child: Stack(
          fit: StackFit.expand,
          children: <Widget>[
            GestureDetector(
              onTap: onCancel,
              behavior: HitTestBehavior.opaque,
              child: ColoredBox(
                color: Colors.black.withValues(alpha: 0.68),
              ),
            ),
            Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 520),
                child: Padding(
                  padding: const EdgeInsets.all(24),
                  child: Material(
                    color: CommonsTheme.surfaceDark,
                    elevation: 24,
                    borderRadius: BorderRadius.circular(20),
                    child: Container(
                      padding: const EdgeInsets.all(32),
                      decoration: BoxDecoration(
                        borderRadius: BorderRadius.circular(20),
                        border: Border.all(
                          color: CommonsTheme.borderSubtle,
                        ),
                      ),
                      child: Column(
                        mainAxisSize: MainAxisSize.min,
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: <Widget>[
                          Text(
                            l10n.exitDialogTitle,
                            style: const TextStyle(
                              fontSize: 24,
                              fontWeight: FontWeight.w600,
                              color: CommonsTheme.textPrimary,
                            ),
                          ),
                          const SizedBox(height: 12),
                          Text(
                            l10n.exitDialogMessage,
                            style: const TextStyle(
                              fontSize: 16,
                              height: 1.4,
                              color: CommonsTheme.textSecondary,
                            ),
                          ),
                          const SizedBox(height: 28),
                          Wrap(
                            spacing: 14,
                            runSpacing: 12,
                            children: <Widget>[
                              CommonsFocusChip(
                                label: l10n.exitDialogCancel,
                                selected: true,
                                autofocus: true,
                                onPressed: onCancel,
                              ),
                              CommonsFocusChip(
                                label: l10n.exitDialogConfirm,
                                destructive: true,
                                onPressed: onConfirmExit,
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
