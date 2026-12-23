# Art Commons TV website identity

Art Commons TV is a free gallery for everyday life. The website leads with the
feeling of having beautiful art in a room, then gives visitors a direct route into
the real gallery. The primary message is **“The world’s art. Your favorite room.”**
The supporting line is **“A gallery for your everyday.”**

## Visual language

Paper cream #f6f3eb, forest green #244c3e, dark ink #253f34 and restrained
terracotta #a44c36. Instrument Serif supplies expressive headlines; DM Sans supplies
clear navigation and body copy. Font files are self-hosted, with their OFL licenses
in assets/fonts. The mark in assets/brand-mark.svg is Hokusai's Great Wave
(CC0) in a round gilded frame, rendered by scripts/render-logo-mark.py; it is also the favicon.

Use real collection artwork and preserve the full work in previews. Warm mats,
generous space, fine rules and restrained motion make the art the focus. Avoid
technology badges, stock lifestyle imagery, fabricated testimonials or partner logos.
Respect reduced motion and keep every gallery link usable without JavaScript.

## Voice and facts

Warm, direct, inviting. Talk about a favorite view, a quiet room, the artist and the
story. Explain benefits before mechanics. Main call to action: “Step into the gallery.”
No ads, subscription or account is needed. Personalization stays on the device.
Do not imply that image delivery uses no servers, or that an institution endorses
the app. Source labels must match the catalog record, including the photographer.

The browser gallery is available now. Dedicated LG editions are in development;
do not claim LG Content Store availability, certification or a partnership. Update
availability copy and FAQ together when an actual release is confirmed.

## Files and delivery

index.html is the landing page; assets/site.css and assets/site.js style it and
progressively enhance the three artwork previews. scripts/deploy-cloudflare.sh
copies index and assets alongside the existing gallery and privacy policy.

share-card.html is the source for the sharing image and is not deployed. Serve it
locally with /assets mapped to site/assets, render at 1200 × 630, wait for fonts and
artwork, and save a JPEG screenshot as assets/share-card.jpg. It uses the same
palette, fonts, Monet artwork and source credit as the website.
