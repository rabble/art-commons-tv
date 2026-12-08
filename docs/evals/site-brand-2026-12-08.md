# Website branding release — 2026-12-08

The owner requested a branding, design and marketing refresh and selected a warm,
museum-inspired direction. The live site now leads with “The world’s art. Your
favorite room.” It uses an original framed-window mark, cream/forest/terracotta
palette, self-hosted licensed typography, authentic collection images, a working
three-artwork preview, clearer gallery invitations and truthful LG availability.

Implementation reviewed and approved at d4fc8501cb07f8810ce04ccbfabbe4ee2209aa51.
The reviewer checked artwork credits against live catalog records, preview request
ordering/error recovery, asset routing, copy and accessibility. Review findings
were corrected before release. No public review was posted; no Git remote is
configured. Website identity and maintenance guidance are in site/README.md.

## Verification

- 21 existing Cloudflare tests passed; JavaScript syntax, shell syntax, full-range
  git whitespace checks and a real deployment dry run passed.
- Actual browser rendering inspected at desktop and phone sizes. No horizontal
  overflow at 320, 390, 768, 1024 or 1440px. Narrow-phone logo and CTA remain usable.
- All three preview images load with matching captions. Keyboard selection and
  native FAQ activation passed. A failed request preserves the previous image,
  displays status and recovers on retry. Independent sequencing checks passed.
- The complete page, gallery links and FAQ work with JavaScript disabled; optional
  preview controls remain hidden. Reduced motion removes scrolling/transitions.
- Automated axe WCAG 2A/AA and 2.1AA audits found no violations on desktop or mobile.
  The selected-state border was additionally corrected and manually calculated at
  8.69:1 against the page and 7.94:1 against its fill. These are scoped checks, not
  exhaustive assistive-technology or browser coverage.
- Fonts load locally; ordinary page requests use only the site and its image host.
  The 1200 × 630 social image was rendered and visually inspected. Canonical,
  Open Graph and sharing metadata are present.

## Applied release

Deployed Cloudflare Worker version 5ff63fac-7c4e-4600-982b-3675002a0af2. Previous
production version d2b245b6-efc0-4d90-a2c7-85bed3012186 is recorded for rollback.
No catalog or TV application source changes were part of this refresh.

The live homepage shows the new identity on desktop and mobile. Preview selection
works with the real published assets. Following the primary gallery CTA reaches
/app/ and loads artwork; the bilingual privacy route renders its policy. All ten
checked homepage/gallery/privacy/CSS/JS/SVG/JPEG/font routes return HTTP 200 with
the expected content types.

Local screenshots, route results, dry-run/deploy logs and the read-only review are
under pipeline/.cache/runs/site-brand-20261208. The local preview server was used
only for QA; the production site is the delivery target.
