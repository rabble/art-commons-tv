# Multi-TV test-kit implementation plan

**Goal:** Publish honest sideload/download and hosted-preview coverage matching the
owner's Divine TV platform list.

**Architecture:** Shared Classic gallery plus platform adapters and thin native
shells; separate Roku runtime; existing image/API backend unchanged.

**Spec:** docs/superpowers/specs/2026-12-08-multi-tv-test-kit-design.md

- [x] Shared web adapter, explicit target builder, Samsung widget and hosted variants.
- [x] Android TV/Google TV/Fire OS/Android Whale shell, real APK and setup evidence.
- [x] Amazon Vega WebView shell, supported SDK packages and build evidence.
- [x] Roku SceneGraph gallery, native package and catalog/remote test evidence.
- [x] Generate artifact/checksum manifest, complete kit, platform status and setup page.
- [x] Verify cross-platform behavior and packages; request independent full review.
- [x] Publish test-kit/downloads and verify live routes without making store or
  physical-device claims unsupported by actual testing.

Independent platform implementation can proceed in parallel in disjoint directories.
The coordinator owns common web sources, builder, kit generation, site and deployment.
Native implementers must not edit the core viewer or another platform's files.

Release evidence and platform limits: docs/evals/multi-tv-test-kit-2026-12-08.md.
