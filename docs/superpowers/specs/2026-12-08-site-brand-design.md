# Art Commons TV website refresh

The owner requested improvements to the existing site's branding, design and
marketing. The website should make the beautiful gallery experience tangible and
help visitors open it. Existing product name, live gallery, privacy routes and
Cloudflare hosting stay in place.

## Direction

Recommended direction: a warm museum identity, with paper cream, forest green,
restrained terracotta, an expressive serif and a clean sans serif. Authentic
public-domain artwork supplies the color and visual impact. A simple framed-window
mark and a consistent wordmark give the website an identifiable brand.

Alternatives considered: a colorful discovery marketplace (more energetic, less
calm) and a minimal black technology site (familiar TV positioning, but repeats the
current site's technical emphasis). The owner was offered these directions; the
museum direction was selected by the owner during the work.

## Page and messaging

Lead with “The world's art. Your favorite room.” An interactive TV composition
shows three real works with correct artist/title/institution attribution. The main
action opens /app/. Explain curating a room, local favorites, and finding each
work's story. Introduce source institutions as collection sources, never partners
or endorsers. Include a small collection sampler, clear LG availability, answers to
practical questions, and a final gallery invitation.

The browser gallery is available now. Dedicated LG editions are in development;
do not imply Content Store availability, certification, universal compatibility,
an LG partnership or verified OLED behavior. Describe local personalization, not
“zero servers.” Avoid legal nonprofit status claims. Correct the old preview that
labels cma-148810 as Water Lilies: Monet's actual work is cma-136510.

## Implementation and constraints

Keep the existing static HTML/CSS/JS architecture. Put website-specific assets under
site/assets and copy them in the existing deployment script. Self-host font files
and their licenses; no new trackers, external JavaScript, account or dependency.
Use licensed museum images already served by the project; no generated artwork.
Add favicon, canonical URL, social metadata and a designed social image.

All important content and gallery links work without JavaScript. Optional artwork
switching uses real buttons and accessible selected states. Responsive layouts
support 320px through desktop. Respect reduced motion, keyboard access, contrast,
visible focus, meaningful image alternatives and semantic headings.

## Verification and delivery

Inspect desktop and mobile screenshots, image/font loading, horizontal overflow,
artwork switching, keyboard navigation, FAQ behavior and gallery/privacy links.
Run existing Cloudflare tests and check the deploy output includes new assets.
Request a read-only whole-change review, then deploy the verified page using the
existing site workflow and verify live routes. No artwork-catalog or TV-app changes.
