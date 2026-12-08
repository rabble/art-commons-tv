# Website branding implementation plan

**Goal:** Make Art Commons TV feel like a welcoming gallery and turn website visits
into real gallery previews.

**Architecture:** Existing static website and Cloudflare deployment; website assets
remain separate from the Classic application.

**Spec:** docs/superpowers/specs/2026-12-08-site-brand-design.md

## Work

- [ ] Rebuild site/index.html with warm art-led layout, accurate marketing,
  availability, source attribution, FAQ and accessible artwork selection.
- [ ] Add site/assets styles, script, framed-window identity, locally hosted fonts
  with licenses, and a designed social image.
- [ ] Update scripts/deploy-cloudflare.sh to include website assets.
- [ ] Verify real desktop/mobile browser rendering and behavior, reduced motion,
  no-JavaScript access, asset loading, links and overflow; run Cloudflare tests.
- [ ] Request whole-change review, fix confirmed defects, commit and deploy.
- [ ] Verify live site, gallery and privacy routes, then report the shipped result.

## Review focus

Broken art references or inaccurate captions: compare featured IDs to the live
starter catalog and check images load. Mobile overflow: test 320, 390 and 768px.
Unavailable TV downloads: describe development status explicitly. External font
requests: self-host with licenses. JavaScript failure: keep the first artwork,
complete marketing content and navigation usable in HTML.

## Execution notes

Implement inline in the isolated site-brand worktree. The owner's request authorizes
the existing-site refresh; avoid additional process-only approval stops. Preference
question remains optional and can steer the work while it is in progress.
