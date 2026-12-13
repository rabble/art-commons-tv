"""ESA/Webb & ESO (European Southern Observatory) connector (zero API key, CC-BY 4.0).

Harvests high-resolution deep-space nebulae, galaxies, and Atacama Desert Milky Way
night-sky outreach images from ``https://esawebb.org/images/archive/...`` and
``https://www.eso.org/public/images/archive/...`` with full ESA/Webb or ESO credit
and direct links back to each official outreach page.
"""

from __future__ import annotations

import html
import logging
import re
from collections.abc import Iterator
from dataclasses import dataclass

import httpx

from commons_pipeline.curate import classify_aspect
from commons_pipeline.models import INSTITUTION_NAMES, RawWork, slugify_id
from commons_pipeline.sources import build_http_client
from commons_pipeline.sources.bulk import (
    MIN_LONG_EDGE,
    MIN_SHORT_EDGE,
    Throttle,
    request_with_retry,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class _ArchiveSource:
    tag: str
    org_name: str
    base_url: str
    item_prefix: str
    cdn_base: str
    archive_paths: tuple[str, ...]


_ARCHIVE_SOURCES: tuple[_ArchiveSource, ...] = (
    _ArchiveSource(
        tag="webb",
        org_name="ESA/Webb",
        base_url="https://esawebb.org",
        item_prefix="/images/",
        cdn_base="https://cdn.esawebb.org/archives/images/",
        archive_paths=(
            "/images/archive/top100/",
            "/images/archive/category/nebulae/",
            "/images/archive/category/galaxies/",
            "/images/archive/category/stars/",
            "/images/archive/category/cosmology/",
        ),
    ),
    _ArchiveSource(
        tag="eso",
        org_name="European Southern Observatory (ESO)",
        base_url="https://www.eso.org",
        item_prefix="/public/images/",
        cdn_base="https://cdn.eso.org/images/",
        archive_paths=(
            "/public/images/archive/top100/",
            "/public/images/archive/category/nebulae/",
            "/public/images/archive/category/galaxies/",
            "/public/images/archive/category/observatories/",
            "/public/images/archive/category/stars/",
            "/public/images/archive/category/cosmology/",
        ),
    ),
)

_NON_ITEM_SLUGS = frozenset(
    {
        "archive",
        "search",
        "potm",
        "potw",
        "comparisons",
        "viewall",
        "list",
        "category",
        "zoomable",
        "feed",
        "top100",
        "page",
    }
)

_SKIP_TITLE_RE = re.compile(
    r"\b("
    r"infographic|chart|diagram|comparison|annotated|compass|scale\s+bar|"
    r"poster|press\s+conference|signing|ceremony|logo|illustration\s+of\s+spectrum|"
    r"spectrum|spectra|light\s+curve|plot|graph|map\s+of\s+sky|labelled|labeled|"
    r"finding\s+chart|finder\s+chart|portrait\s+of|group\s+photo"
    r")\b",
    re.IGNORECASE,
)

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")
_H1_RE = re.compile(r"<h1[^>]*>(.*?)</h1>", re.IGNORECASE | re.DOTALL)
_OG_TITLE_RE = re.compile(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', re.IGNORECASE)
_OG_DESC_RE = re.compile(r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\']([^"\']+)["\']', re.IGNORECASE)
_DIM_RE = re.compile(r"(\d{3,5})\s*[x×]\s*(\d{3,5})\s*px", re.IGNORECASE)
_CREDIT_RE = re.compile(
    r"(?:<th[^>]*>|<td[^>]*>|<div[^>]*class=[\"'][^\"']*credit[^\"']*[\"'][^>]*>)\s*Credit\s*:?\s*</(?:th|td|div)>\s*<td[^>]*>(.*?)</td>",
    re.IGNORECASE | re.DOTALL,
)
_CREDIT_INLINE_RE = re.compile(r"Credit\s*:\s*</[^>]+>\s*(?:<[^>]+>\s*)*([^<]{4,240})", re.IGNORECASE)
_RELEASE_YEAR_RE = re.compile(r"Release\s+date.*?(\b(?:19|20)\d{2}\b)", re.IGNORECASE | re.DOTALL)


def _strip_html(raw: str | None) -> str:
    if not raw:
        return ""
    return _WS_RE.sub(" ", html.unescape(_HTML_TAG_RE.sub(" ", raw))).strip()


def _extract_item_slugs(page_html: str, item_prefix: str) -> list[str]:
    pattern = re.compile(rf'href="{re.escape(item_prefix)}([a-zA-Z0-9_-]+)/"')
    out: list[str] = []
    seen: set[str] = set()
    for m in pattern.finditer(page_html):
        slug = m.group(1).strip()
        if not slug or slug.lower() in _NON_ITEM_SLUGS or slug in seen:
            continue
        # Require at least one digit so nav links like /images/news/ are ignored
        if not any(ch.isdigit() for ch in slug):
            continue
        seen.add(slug)
        out.append(slug)
    return out


def _pick_cdn_image(page_html: str, source: _ArchiveSource, item_slug: str) -> tuple[str, str]:
    """Extract best full/large JPEG/PNG URL and thumb URL from a Djangoplicity item page."""
    prefix = re.escape(source.cdn_base)
    slug_re = re.escape(item_slug)
    # Match any variant URL for this item on the official CDN
    matches = re.findall(
        rf"({prefix}(?:large|original|screen|thumb300y|thumb700x)/{slug_re}\.(?:jpg|jpeg|png))",
        page_html,
        re.IGNORECASE,
    )
    found = list(dict.fromkeys(matches))

    def _find_variant(variant: str) -> str:
        token = f"/{variant}/"
        for url in found:
            if token in url.lower():
                return url
        return ""

    # Djangoplicity `large` is up to ~4000px JPEG preserving full original aspect ratio.
    # Avoid `original` when it's a 500MB TIFF (regex above already restricts to jpg/jpeg/png).
    image_url = _find_variant("large") or _find_variant("original") or _find_variant("screen")
    thumb_url = _find_variant("screen") or _find_variant("thumb700x") or _find_variant("thumb300y") or image_url
    return image_url, thumb_url


def parse_item_page(
    page_html: str,
    source: _ArchiveSource,
    item_slug: str,
    *,
    aspect_only: str | None = None,
) -> RawWork | None:
    """Parse one ESA/Webb or ESO item HTML page into a schema-compliant RawWork."""
    h1_m = _H1_RE.search(page_html)
    title = _strip_html(h1_m.group(1)) if h1_m else ""
    if not title:
        og_m = _OG_TITLE_RE.search(page_html)
        title = _strip_html(og_m.group(1)) if og_m else ""
    if not title or len(title) < 3 or _SKIP_TITLE_RE.search(title):
        return None

    dim_m = _DIM_RE.search(page_html)
    if not dim_m:
        return None
    width = int(dim_m.group(1))
    height = int(dim_m.group(2))
    if max(width, height) < MIN_LONG_EDGE or min(width, height) < MIN_SHORT_EDGE:
        return None
    if aspect_only is not None and classify_aspect(width, height) != aspect_only:
        return None

    image_url, thumb_url = _pick_cdn_image(page_html, source, item_slug)
    if not image_url.startswith("https://"):
        return None

    cred_m = _CREDIT_RE.search(page_html) or _CREDIT_INLINE_RE.search(page_html)
    credit = _strip_html(cred_m.group(1)) if cred_m else source.org_name
    credit = credit[:160].strip(" .") or source.org_name

    year_m = _RELEASE_YEAR_RE.search(page_html)
    year = year_m.group(1) if year_m else "Unknown"

    desc_m = _OG_DESC_RE.search(page_html)
    description = _strip_html(desc_m.group(1))[:450] if desc_m else ""

    source_url = f"{source.base_url}{source.item_prefix}{item_slug}/"
    institution = INSTITUTION_NAMES["esa_eso"]
    attribution = f"{credit}, {title} ({year}). {source.org_name}, CC-BY 4.0."

    is_observatory = any(
        kw in (title + " " + description).lower()
        for kw in ("paranal", "atacama", "la silla", "alma", "vlt", "chajnantor", "observatory", "milky way")
    )
    subjects = ["space_cosmos", "astronomy", source.tag]
    if is_observatory:
        subjects.extend(["night_nocturnes", "photography", "atacama"])
    else:
        subjects.extend(["deep space", "nebula", "cosmos"])

    return RawWork(
        id=slugify_id(f"esaeso-{source.tag}", item_slug),
        title=title[:200],
        artist=credit[:120],
        year=year,
        medium="Astronomical Observatory Photography" if is_observatory else "Deep-Space Telescope Imaging",
        object_type="Photograph",
        department=source.org_name,
        description=description,
        source_institution=institution,
        institution_slug="esa_eso",
        license="CC-BY 4.0",
        attribution_text=attribution,
        source_url=source_url,
        image_url=image_url,
        thumb_url=thumb_url if thumb_url.startswith("https://") else image_url,
        width=width,
        height=height,
        raw_location="Atacama Desert, Chile" if is_observatory else None,
        subjects=subjects[:10],
        extra={"provider": source.tag, "item_slug": item_slug},
    )


def iter_esa_eso_bulk(
    client: httpx.Client,
    *,
    rate_per_sec: float = 2.5,
    max_pages_per_archive: int = 3,
    aspect_only: str | None = None,
) -> Iterator[RawWork]:
    """Stream CC-BY 4.0 deep-space & night-sky imagery from ESA/Webb and ESO."""
    throttle = Throttle(rate_per_sec)
    seen_keys: set[str] = set()

    # Interleave ESA/Webb and ESO archive lists so both observatories are represented early.
    archive_queue: list[tuple[_ArchiveSource, str]] = []
    max_len = max(len(s.archive_paths) for s in _ARCHIVE_SOURCES)
    for idx in range(max_len):
        for src in _ARCHIVE_SOURCES:
            if idx < len(src.archive_paths):
                archive_queue.append((src, src.archive_paths[idx]))

    for src, path in archive_queue:
        for page_num in range(1, max_pages_per_archive + 1):
            url = f"{src.base_url}{path}" if page_num == 1 else f"{src.base_url}{path}list/{page_num}/"
            throttle.wait()
            try:
                resp = request_with_retry(client, url, timeout=25.0)
            except Exception as exc:
                logger.warning("ESA/ESO archive %s failed: %s", url, exc)
                break
            if resp is None:
                break
            slugs = _extract_item_slugs(resp.text, src.item_prefix)
            if not slugs:
                break
            new_on_page = 0
            for item_slug in slugs:
                key = f"{src.tag}:{item_slug}"
                if key in seen_keys:
                    continue
                seen_keys.add(key)
                new_on_page += 1
                item_url = f"{src.base_url}{src.item_prefix}{item_slug}/"
                throttle.wait()
                try:
                    item_resp = request_with_retry(client, item_url, timeout=20.0)
                except Exception as exc:
                    logger.debug("ESA/ESO item %s failed: %s", item_url, exc)
                    continue
                if item_resp is None:
                    continue
                work = parse_item_page(item_resp.text, src, item_slug, aspect_only=aspect_only)
                if work is not None:
                    yield work
            # top100 is a single page; category pages paginate via /list/N/
            if "top100" in path or new_on_page == 0:
                break


def fetch_esa_eso(
    *,
    limit: int = 25,
    client: httpx.Client | None = None,
) -> list[RawWork]:
    """Fetch up to ``limit`` high-res CC-BY 4.0 images from ESA/Webb and ESO."""
    owns = client is None
    http = client or build_http_client()
    out: list[RawWork] = []
    try:
        for work in iter_esa_eso_bulk(http, max_pages_per_archive=1):
            out.append(work)
            if len(out) >= limit:
                break
    finally:
        if owns:
            http.close()
    return out
