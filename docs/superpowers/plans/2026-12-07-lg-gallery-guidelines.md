# LG Gallery Guidelines Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans for this bounded alignment fix.

**Goal:** Apply LG gallery behavior and remove app screensaver bypasses and duplicate TV exit prompts.
**Architecture:** Manifest-configured gallery mode; Classic delegates TV root Back; Flutter uses standard locale/exit APIs. Existing rendering and rolling feeds stay intact.
**Tech Stack:** ES2019, Flutter/Dart, Python shared checks.
**Spec:** ../specs/2026-12-07-lg-gallery-guidelines-design.md

## Global Constraints
- No hidden-video/keep-awake behavior; ignore legacy keep_awake data without losing other settings.
- No production deployment or store submission.
- Keep native build/hardware results explicitly pending until verified.

## Review Focus
- Existing keep_awake=true settings must not restart video or produce unsupported UI.
- TV Back with an overlay must close it before invoking system behavior.
- TV root Back must delegate once with no extra app confirmation; desktop preview must retain usable exit UI.
- Flutter preferences must retain favorites and other settings after legacy-field removal.
- Docs must not turn unit-test results into physical TV verification.

### Task 1: Align gallery runtime and release documents
- [x] Add failing Classic integration tests for TV root Back, overlay handling, desktop fallback, and ignoring legacy keep-awake; run to confirm failures.
- [x] Add failing Flutter widget/settings tests proving legacy settings do not expose keep-awake UI and preserve other preferences; run to confirm failures.
- [x] Apply gallery manifests; remove Classic keepalive and both switches; use platform exits/locale interfaces as specified.
- [x] Run full Classic and Flutter tests, Flutter analyze, shared checks, ES2019 check, and Classic packaging. Inspect packed manifest.
- [x] Update release docs with sources, actual evidence, hardware/native build gaps, and publishing steps.
- [x] Review diff in a fresh agent context, fix verified blockers, rerun affected checks, commit locally. No Git remote is configured, so do not invent a push/PR destination.
