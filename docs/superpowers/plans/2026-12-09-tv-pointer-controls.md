# TV pointer controls

Make the floating gallery toolbar readable from TV viewing distance and make the action under the pointer unmistakable. Keep the existing five actions and English/Korean labels. Use a bright fill, gold ring and immediate action label; grow 42px targets to 64px at 1080p, scale at larger viewports and retain compact targets on small windows.

Update the Classic web viewer shown in the screenshot, which is also the shared source for the web-based TV packages. Hold the toolbar open while the pointer is inside it; resume the four-second timeout after leaving. Preserve gallery remote shortcuts and allow an explicitly keyboard-focused toolbar button to activate its own action. Pointer movement must not rebuild the artwork or toolbar repeatedly.

- [x] Add behavior regressions for lingering over controls, leaving, and focused activation; verify the current failures.
- [x] Update Classic CSS/JS toolbar sizing, selection cues and timeout ownership.
- [x] Run the Classic suite, inspect disposable browser contexts at phone, desktop, 1080p and 4K widths, and review the change.
- [x] Commit and deploy the live web viewer, preserving the existing versioned test kit. Confirm the deployed controls and test-kit integrity. Physical TV and new native binary validation remain separate.

Validation and release evidence: [TV controls verification](../../evals/tv-pointer-controls-2026-12-09.md).
