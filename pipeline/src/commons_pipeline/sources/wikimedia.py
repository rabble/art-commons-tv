"""Wikimedia Commons + Wikidata GLAM connector for global & non-Western museums.

Harvests high-resolution, permissively licensed artworks (Public Domain, CC0 1.0,
CC-BY 4.0/3.0, CC-BY-SA 4.0/3.0, KOGL Type 1) from curated museum categories on
Wikimedia Commons and single-institution Wikidata GLAM records, preserving full
attribution and direct links back to the originating museum or Commons info page.
"""

from __future__ import annotations

import hashlib
import html
import logging
import re
import urllib.parse
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

import httpx

from commons_pipeline.curate import normalize_license
from commons_pipeline.models import INSTITUTION_NAMES, InstitutionSlug, RawWork
from commons_pipeline.sources import build_http_client, safe_int
from commons_pipeline.sources.bulk import (
    MIN_LONG_EDGE,
    MIN_SHORT_EDGE,
    Throttle,
    get_json_with_retry,
)

logger = logging.getLogger(__name__)

COMMONS_API_URL = "https://commons.wikimedia.org/w/api.php"
WIKIDATA_SPARQL_URL = "https://query.wikidata.org/sparql"

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_WHITESPACE_RE = re.compile(r"\s+")
_HREF_RE = re.compile(r'href=["\'](https://[^"\']+)["\']', re.IGNORECASE)
_YEAR_RE = re.compile(r"\b(?:circa\s+|c\.\s*)?(\d{3,4}(?:\s*[–-]\s*\d{2,4})?)\b", re.IGNORECASE)
_IMAGE_EXT_RE = re.compile(r"\.(?:jpe?g|png|tiff?|webp|gif|svg)$", re.IGNORECASE)
_GENID_OR_QID_RE = re.compile(r"^(?:https?://.*well-known/genid/|Q\d+$)", re.IGNORECASE)

_ALLOWED_MIMES = frozenset({"image/jpeg", "image/png", "image/webp", "image/tiff"})

_SKIP_SUBCAT_RE = re.compile(
    r"\b("
    r"exhibition|exhibitions|visitor|visitors|people|building|buildings|"
    r"exterior|interior|entrance|facade|gallery\s+view|views?\s+of|signs?|logos?|"
    r"maps?|stamps?|postage|coins?|medals?|sculptures?|statues?|ceramics?|"
    r"porcelain|pottery|vases?|bowls?|furniture|jewelry|jewellery|weapons?|"
    r"armor|armour|costumes?|clothing|textiles?|videos?|audio|pdfs?|books?|"
    r"details?|close-?ups?|frames?|backs?|signatures?|inscriptions?|"
    r"photographs?\s+of\s+the\s+museum|staff|curators?|events?"
    r")\b",
    re.IGNORECASE,
)

_SKIP_FILENAME_RE = re.compile(
    r"\b("
    r"detail|close[\s_-]?up|signature|stamp|seal\s+only|frame|back\s+of|"
    r"gallery\s+view|exhibition|museum\s+interior|plaque|label|diagram|map\s+of|"
    r"floor\s+plan|brochure|poster\s+for|flyer"
    r")\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class WikimediaCollectionSpec:
    """Configuration for one non-Western / global museum collection on Commons + Wikidata."""

    slug: InstitutionSlug
    culture: str
    default_subjects: tuple[str, ...]
    commons_categories: tuple[str, ...]
    wikidata_qids: tuple[str, ...] = ()
    subcat_depth: int = 1


WIKIMEDIA_COLLECTIONS: dict[str, WikimediaCollectionSpec] = {
    "npm_taipei": WikimediaCollectionSpec(
        slug="npm_taipei",
        culture="Chinese & Taiwanese",
        default_subjects=("chinese art", "east asian ink", "painting", "scroll"),
        commons_categories=(
            "Category:Paintings in the National Palace Museum",
            "Category:Shan shui",
            "Category:Landscape paintings of China",
        ),
        wikidata_qids=("Q540668",),
        subcat_depth=1,
    ),
    "palace_beijing": WikimediaCollectionSpec(
        slug="palace_beijing",
        culture="Chinese",
        default_subjects=("chinese art", "east asian ink", "painting", "scroll"),
        commons_categories=(
            "Category:Paintings in the Palace Museum",
            "Category:Chinese landscape paintings",
        ),
        wikidata_qids=("Q2047427",),
        subcat_depth=1,
    ),
    "tnm_japan": WikimediaCollectionSpec(
        slug="tnm_japan",
        culture="Japanese",
        default_subjects=("japanese art", "painting", "scroll", "byobu"),
        commons_categories=(
            "Category:Byōbu",
            "Category:Paintings in the Tokyo National Museum",
            "Category:Paintings in the Kyoto National Museum",
            "Category:Landscape paintings of Japan",
            "Category:Shin-hanga",
        ),
        wikidata_qids=("Q653433", "Q147286"),
        subcat_depth=1,
    ),
    "nmk_korea": WikimediaCollectionSpec(
        slug="nmk_korea",
        culture="Korean",
        default_subjects=("korean art", "joseon", "east asian ink", "painting"),
        commons_categories=(
            "Category:Paintings in the National Museum of Korea",
            "Category:Paintings of the Joseon Dynasty",
            "Category:Korean folding screens",
            "Category:Landscape paintings of Korea",
        ),
        wikidata_qids=("Q494407",),
        subcat_depth=1,
    ),
    "nm_delhi": WikimediaCollectionSpec(
        slug="nm_delhi",
        culture="Indian & South Asian",
        default_subjects=("indian miniature", "south asian", "mughal", "rajput", "painting"),
        commons_categories=(
            "Category:Paintings in the National Museum, New Delhi",
            "Category:Mughal miniatures",
            "Category:Paintings from India",
            "Category:Landscape paintings of India",
            "Category:Company paintings",
        ),
        wikidata_qids=("Q1356138",),
        subcat_depth=1,
    ),
    "mia_doha": WikimediaCollectionSpec(
        slug="mia_doha",
        culture="Islamic, Persian & Ottoman",
        default_subjects=("persian miniature", "islamic art", "ottoman miniature", "painting"),
        commons_categories=(
            "Category:Paintings in the Museum of Islamic Art, Doha",
            "Category:Persian miniatures",
            "Category:Ottoman miniatures",
            "Category:Paintings of Istanbul",
            "Category:Landscape paintings of Iran",
        ),
        wikidata_qids=("Q1148353",),
        subcat_depth=1,
    ),
    "munal_mexico": WikimediaCollectionSpec(
        slug="munal_mexico",
        culture="Mexican & Latin American",
        default_subjects=("mexican", "latin american", "painting"),
        commons_categories=(
            "Category:Paintings in the Museo Nacional de Arte",
            "Category:Paintings by José María Velasco",
            "Category:Landscape paintings of Mexico",
        ),
        wikidata_qids=("Q1138147",),
        subcat_depth=1,
    ),
    "pinacoteca_sp": WikimediaCollectionSpec(
        slug="pinacoteca_sp",
        culture="Brazilian & Latin American",
        default_subjects=("brazilian", "latin american", "painting"),
        commons_categories=(
            "Category:Paintings in the Pinacoteca do Estado de São Paulo",
            "Category:Paintings in the Museu Nacional de Belas Artes",
            "Category:Landscape paintings of Brazil",
        ),
        wikidata_qids=("Q2095209",),
        subcat_depth=1,
    ),
    "mnba_argentina": WikimediaCollectionSpec(
        slug="mnba_argentina",
        culture="Argentine & Latin American",
        default_subjects=("argentine", "latin american", "painting"),
        commons_categories=(
            "Category:Paintings in the Museo Nacional de Bellas Artes (Argentina)",
            "Category:Landscape paintings of Argentina",
            "Category:Paintings of Peru",
        ),
        wikidata_qids=("Q1848918",),
        subcat_depth=1,
    ),
    "auckland_art": WikimediaCollectionSpec(
        slug="auckland_art",
        culture="New Zealand, Māori & Oceanic",
        default_subjects=("new zealand", "oceanic", "aotearoa", "painting"),
        commons_categories=(
            "Category:Landscape paintings of New Zealand",
            "Category:Landscape paintings of Australia",
            "Category:Paintings in the Auckland Art Gallery",
            "Category:Paintings in the National Gallery of Australia",
            "Category:Paintings from New Zealand",
        ),
        wikidata_qids=("Q4819492", "Q915603"),
        subcat_depth=1,
    ),
    "african_commons": WikimediaCollectionSpec(
        slug="african_commons",
        culture="African",
        default_subjects=("african", "painting"),
        commons_categories=(
            "Category:Landscape paintings of Africa",
            "Category:Landscape paintings of Egypt",
            "Category:Landscape paintings of South Africa",
            "Category:Paintings from Africa",
            "Category:Ancient Egyptian paintings",
        ),
        wikidata_qids=("Q1419469",),
        subcat_depth=1,
    ),
    "wikimedia_featured": WikimediaCollectionSpec(
        slug="wikimedia_featured",
        culture="World Heritage & Fine Art",
        default_subjects=("featured", "world", "landscape"),
        commons_categories=(
            "Category:Featured pictures of landscapes",
            "Category:Featured pictures of Asia",
            "Category:Featured pictures of Africa",
            "Category:Featured pictures of South America",
            "Category:Featured pictures of Oceania",
            "Category:Featured pictures of architecture",
            "Category:Featured pictures of paintings",
        ),
        wikidata_qids=(),
        subcat_depth=1,
    ),
    "wiki_loves": WikimediaCollectionSpec(
        slug="wiki_loves",
        culture="World Photography",
        default_subjects=("photography", "wiki loves earth", "wiki loves monuments", "landscape"),
        commons_categories=(
            "Category:Winners of Wiki Loves Earth 2024",
            "Category:Winners of Wiki Loves Earth 2023",
            "Category:Winners of Wiki Loves Earth 2022",
            "Category:Winners of Wiki Loves Earth 2021",
            "Category:Winners of Wiki Loves Earth 2020",
            "Category:Winners of Wiki Loves Earth 2019",
            "Category:Winners of Wiki Loves Monuments 2024",
            "Category:Winners of Wiki Loves Monuments 2023",
            "Category:Winners of Wiki Loves Monuments 2022",
            "Category:Winners of Wiki Loves Monuments 2021",
            "Category:Winners of Wiki Loves Monuments 2020",
            "Category:Pictures of the Year (2024)",
            "Category:Pictures of the Year (2023)",
            "Category:Pictures of the Year (2022)",
            "Category:Pictures of the Year (2021)",
            "Category:Pictures of the Year (2020)",
        ),
        wikidata_qids=(),
        subcat_depth=1,
    ),
}


def _strip_html(raw: str | None) -> str:
    if not raw:
        return ""
    text = html.unescape(_HTML_TAG_RE.sub(" ", str(raw)))
    return _WHITESPACE_RE.sub(" ", text).strip()


def _clean_filename_title(file_title: str) -> str:
    name = file_title
    if name.lower().startswith("file:"):
        name = name[5:]
    name = _IMAGE_EXT_RE.sub("", name)
    name = name.replace("_", " ").strip(" -–—")
    # Strip trailing parentheticals like "(2)" or museum file noise only if tiny
    name = re.sub(r"\s*\(\d+\)\s*$", "", name).strip()
    return name


def _extract_meta_value(extmetadata: dict[str, Any], key: str) -> str:
    entry = extmetadata.get(key)
    if not isinstance(entry, dict):
        return ""
    return _strip_html(entry.get("value"))


def _extract_official_source_url(
    extmetadata: dict[str, Any],
    *,
    wikidata_described_at: str = "",
    commons_description_url: str = "",
) -> str:
    """Pick the best https:// info page URL: official museum record first, Commons page fallback."""
    candidates: list[str] = []
    if wikidata_described_at and wikidata_described_at.startswith("https://"):
        candidates.append(wikidata_described_at.strip())
    for key in ("Credit", "Source", "Attribution"):
        raw_val = (extmetadata.get(key) or {}).get("value")
        if isinstance(raw_val, str):
            for m in _HREF_RE.finditer(raw_val):
                candidates.append(m.group(1).strip())
    for url in candidates:
        lower = url.lower()
        if any(skip in lower for skip in ("upload.wikimedia.org", "commons.wikimedia.org/w/", "creativecommons.org/licenses", "wikidata.org")):
            continue
        if _IMAGE_EXT_RE.search(urllib.parse.urlparse(url).path):
            continue
        return url
    if commons_description_url and commons_description_url.startswith("https://"):
        return commons_description_url
    return ""


def _parse_year(raw_date: str) -> str:
    if not raw_date:
        return "Unknown"
    cleaned = _strip_html(raw_date)
    if not cleaned:
        return "Unknown"
    # ISO timestamp from Wikidata or EXIF: "1889-01-01T00:00:00Z"
    iso_m = re.match(r"^(\d{3,4})(?:-\d{2}-\d{2})?", cleaned)
    if iso_m:
        return iso_m.group(1)
    # Century wording: "18th century", "late 17th century"
    cent_m = re.search(r"\b(?:early|mid|late)?\s*\d{1,2}(?:st|nd|rd|th)\s+century\b", cleaned, re.IGNORECASE)
    if cent_m:
        return cent_m.group(0).strip()
    year_m = _YEAR_RE.search(cleaned)
    if year_m:
        return year_m.group(0).strip()
    return cleaned[:40]


def _make_commons_id(slug: str, file_title: str) -> str:
    digest = hashlib.sha1(file_title.encode("utf-8")).hexdigest()[:12]
    return f"{slug.replace('_', '-')}-wc-{digest}"


def _build_raw_work_from_page(
    page: dict[str, Any],
    spec: WikimediaCollectionSpec,
    *,
    wd_hints: dict[str, str] | None = None,
) -> RawWork | None:
    """Convert one Commons API `imageinfo` page entry into a validated RawWork, or None."""
    file_title = str(page.get("title") or "").strip()
    if not file_title or _SKIP_FILENAME_RE.search(file_title):
        return None
    infos = page.get("imageinfo") or []
    if not infos or not isinstance(infos[0], dict):
        return None
    ii = infos[0]

    mime = str(ii.get("mime") or "").lower()
    if mime not in _ALLOWED_MIMES:
        return None

    orig_w = safe_int(ii.get("width"))
    orig_h = safe_int(ii.get("height"))
    if max(orig_w, orig_h) < MIN_LONG_EDGE or min(orig_w, orig_h) < MIN_SHORT_EDGE:
        return None

    ext = ii.get("extmetadata") or {}
    raw_license = (
        _extract_meta_value(ext, "LicenseShortName")
        or _extract_meta_value(ext, "UsageTerms")
        or _extract_meta_value(ext, "License")
    )
    canonical_license = normalize_license(raw_license)
    if canonical_license is None:
        return None

    # Use 3840px 4K JPEG thumbnail for huge originals or TIFFs (fast & reliable, preserves 4K UHD detail)
    orig_url = str(ii.get("url") or "").strip()
    thumb_url = str(ii.get("thumburl") or "").strip()
    thumb_w = safe_int(ii.get("thumbwidth"))
    thumb_h = safe_int(ii.get("thumbheight"))

    use_thumb = (
        thumb_url.startswith("https://")
        and (mime == "image/tiff" or max(orig_w, orig_h) > 4200)
        and max(thumb_w, thumb_h) >= MIN_LONG_EDGE
        and min(thumb_w, thumb_h) >= MIN_SHORT_EDGE
    )
    image_url = thumb_url if use_thumb else orig_url
    width = thumb_w if use_thumb else orig_w
    height = thumb_h if use_thumb else orig_h
    if not image_url.startswith("https://"):
        return None

    hints = wd_hints or {}
    title = (
        hints.get("title")
        or _extract_meta_value(ext, "ObjectName")
        or _clean_filename_title(file_title)
    )
    title = title[:200].strip()
    if not title or len(title) < 2:
        return None

    artist = hints.get("artist") or _extract_meta_value(ext, "Artist") or "Unknown"
    if _GENID_OR_QID_RE.match(artist) or len(artist) > 120:
        artist = artist[:120] if not _GENID_OR_QID_RE.match(artist) else "Unknown"
    artist = re.sub(r"\s*\([^)]{30,}\)\s*", " ", artist).strip() or "Unknown"

    year = _parse_year(hints.get("year") or _extract_meta_value(ext, "DateTimeOriginal"))
    if spec.slug == "wiki_loves":
        default_medium = "Digital Photography"
    elif spec.slug == "wikimedia_featured":
        default_medium = "Photography & Fine Art"
    else:
        default_medium = "Painting"
    medium = hints.get("medium") or _extract_meta_value(ext, "Medium") or default_medium
    object_type = (
        "Photograph"
        if (spec.slug in ("wikimedia_featured", "wiki_loves") and "paint" not in medium.lower())
        else "Painting"
    )
    description = _extract_meta_value(ext, "ImageDescription")[:400]
    institution_name = INSTITUTION_NAMES[spec.slug]

    commons_desc_url = str(ii.get("descriptionurl") or "").strip()
    if not commons_desc_url:
        encoded = urllib.parse.quote(file_title.replace(" ", "_"), safe=":/")
        commons_desc_url = f"https://commons.wikimedia.org/wiki/{encoded}"
    source_url = _extract_official_source_url(
        ext,
        wikidata_described_at=hints.get("described_at", ""),
        commons_description_url=commons_desc_url,
    )
    if not source_url.startswith("https://"):
        return None

    raw_attr = _extract_meta_value(ext, "Attribution")
    if raw_attr and len(raw_attr) <= 260 and institution_name.lower() in raw_attr.lower():
        attribution_text = f"{raw_attr} ({canonical_license})"
    else:
        via = "Wikimedia Commons" if "commons.wikimedia.org" in source_url else institution_name
        if via == "Wikimedia Commons":
            attribution_text = (
                f"{artist}, {title}, {year}. {institution_name} "
                f"(via Wikimedia Commons), {canonical_license}."
            )
        else:
            attribution_text = f"{artist}, {title}, {year}. {institution_name}, {canonical_license}."

    subjects = list(spec.default_subjects)
    cats_raw = _extract_meta_value(ext, "Categories")
    if cats_raw:
        for c in cats_raw.split("|")[:6]:
            cleaned_c = c.strip()
            if cleaned_c and len(cleaned_c) <= 60 and not cleaned_c.lower().startswith(("cc-", "pd-", "files ", "pages ", "artworks ")):
                subjects.append(cleaned_c)

    return RawWork(
        id=_make_commons_id(spec.slug, file_title),
        title=title,
        artist=artist,
        year=year,
        medium=medium[:120],
        object_type=object_type,
        culture=spec.culture,
        description=description,
        source_institution=institution_name,
        institution_slug=spec.slug,
        license=canonical_license,
        attribution_text=attribution_text,
        source_url=source_url,
        image_url=image_url,
        thumb_url=thumb_url if thumb_url.startswith("https://") else image_url,
        width=width,
        height=height,
        subjects=subjects[:10],
        extra={"commons_file": file_title, "commons_url": commons_desc_url},
    )


def _iter_category_file_titles(
    client: httpx.Client,
    category: str,
    *,
    throttle: Throttle,
    subcat_depth: int = 1,
    max_titles: int = 800,
) -> Iterator[str]:
    """Yield `File:...` titles from a Wikimedia Commons category (and optional depth-1 subcats)."""
    visited_cats: set[str] = set()
    queue: list[tuple[str, int]] = [(category, 0)]
    seen_files: set[str] = set()

    while queue and len(seen_files) < max_titles:
        cat_title, depth = queue.pop(0)
        if cat_title in visited_cats:
            continue
        visited_cats.add(cat_title)

        cmcontinue: str | None = None
        while len(seen_files) < max_titles:
            params: dict[str, Any] = {
                "action": "query",
                "list": "categorymembers",
                "cmtitle": cat_title,
                "cmtype": "file|subcat" if depth < subcat_depth else "file",
                "cmlimit": "200",
                "format": "json",
            }
            if cmcontinue:
                params["cmcontinue"] = cmcontinue
            throttle.wait()
            payload = get_json_with_retry(client, COMMONS_API_URL, params=params)
            if not payload:
                break
            members = (payload.get("query") or {}).get("categorymembers") or []
            for member in members:
                title = str(member.get("title") or "").strip()
                ns = member.get("ns")
                if ns == 6 and title not in seen_files:
                    seen_files.add(title)
                    yield title
                    if len(seen_files) >= max_titles:
                        break
                elif ns == 14 and depth < subcat_depth and title not in visited_cats:
                    if not _SKIP_SUBCAT_RE.search(title):
                        queue.append((title, depth + 1))
            cmcontinue = (payload.get("continue") or {}).get("cmcontinue")
            if not cmcontinue:
                break


def _fetch_wikidata_hints(
    client: httpx.Client,
    qid: str,
    *,
    throttle: Throttle,
    limit: int = 250,
) -> dict[str, dict[str, str]]:
    """Query Wikidata for one museum QID's paintings/prints/scrolls and return file_title -> hints."""
    query = f"""
SELECT DISTINCT ?item ?itemLabel ?creatorLabel ?inception ?img ?describedAt WHERE {{
  ?item wdt:P195 wd:{qid} ;
        wdt:P18 ?img .
  VALUES ?type {{
    wd:Q3305213 wd:Q11060274 wd:Q93184 wd:Q18218093 wd:Q8362
    wd:Q18593264 wd:Q1968616 wd:Q18761202 wd:Q28801686
  }}
  ?item wdt:P31 ?type .
  OPTIONAL {{ ?item wdt:P170 ?creator. }}
  OPTIONAL {{ ?item wdt:P571 ?inception. }}
  OPTIONAL {{ ?item wdt:P973 ?describedAt. }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en,zh,ja,ko,es,pt". }}
}}
LIMIT {int(limit)}
"""
    throttle.wait()
    try:
        payload = get_json_with_retry(
            client,
            WIKIDATA_SPARQL_URL,
            params={"query": query, "format": "json"},
            headers={"Accept": "application/sparql-results+json"},
            timeout=25.0,
        )
    except Exception as exc:
        logger.warning("Wikidata SPARQL failed for %s: %s", qid, exc)
        return {}
    if not payload:
        return {}

    out: dict[str, dict[str, str]] = {}
    for b in (payload.get("results") or {}).get("bindings") or []:
        img_url = (b.get("img") or {}).get("value", "")
        if "/Special:FilePath/" not in img_url:
            continue
        fname = urllib.parse.unquote(img_url.split("/Special:FilePath/")[-1]).replace("_", " ")
        file_title = f"File:{fname}"
        if file_title in out:
            continue
        item_label = (b.get("itemLabel") or {}).get("value", "").strip()
        creator_label = (b.get("creatorLabel") or {}).get("value", "").strip()
        if _GENID_OR_QID_RE.match(item_label):
            item_label = ""
        if _GENID_OR_QID_RE.match(creator_label):
            creator_label = ""
        out[file_title] = {
            "title": item_label,
            "artist": creator_label,
            "year": (b.get("inception") or {}).get("value", "").strip(),
            "described_at": (b.get("describedAt") or {}).get("value", "").strip(),
        }
    return out


def _batch_imageinfo(
    client: httpx.Client,
    file_titles: list[str],
    *,
    throttle: Throttle,
) -> list[dict[str, Any]]:
    """Fetch `imageinfo` + `extmetadata` for up to 50 Commons files in one API call."""
    if not file_titles:
        return []
    throttle.wait()
    payload = get_json_with_retry(
        client,
        COMMONS_API_URL,
        params={
            "action": "query",
            "titles": "|".join(file_titles),
            "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata",
            "iiurlwidth": "3840",
            "format": "json",
        },
    )
    if not payload:
        return []
    pages = (payload.get("query") or {}).get("pages") or {}
    return [p for p in pages.values() if isinstance(p, dict) and "missing" not in p]


def iter_wikimedia_collection_bulk(
    slug: str,
    client: httpx.Client,
    *,
    rate_per_sec: float = 2.0,
    batch_size: int = 40,
    max_candidates: int = 800,
) -> Iterator[RawWork]:
    """Stream normalized, license-verified RawWork records for one Wikimedia GLAM collection."""
    if slug not in WIKIMEDIA_COLLECTIONS:
        raise ValueError(f"Unknown Wikimedia collection slug: {slug!r}")
    spec = WIKIMEDIA_COLLECTIONS[slug]
    throttle = Throttle(rate_per_sec)

    # 1. Gather Wikidata GLAM hints first (gives official museum URLs + clean English labels)
    wd_hints_by_file: dict[str, dict[str, str]] = {}
    ordered_titles: list[str] = []
    seen_titles: set[str] = set()

    for qid in spec.wikidata_qids:
        hints = _fetch_wikidata_hints(client, qid, throttle=throttle, limit=min(350, max_candidates))
        for ft, info in hints.items():
            if ft not in seen_titles:
                seen_titles.add(ft)
                ordered_titles.append(ft)
            wd_hints_by_file.setdefault(ft, info)

    # 2. Gather curated Wikimedia Commons painting categories (including depth-1 subcats)
    for cat in spec.commons_categories:
        if len(ordered_titles) >= max_candidates:
            break
        for ft in _iter_category_file_titles(
            client,
            cat,
            throttle=throttle,
            subcat_depth=spec.subcat_depth,
            max_titles=max_candidates - len(ordered_titles),
        ):
            if ft not in seen_titles:
                seen_titles.add(ft)
                ordered_titles.append(ft)

    # 3. Resolve imageinfo + extmetadata in batches of 40 and yield verified RawWorks
    for i in range(0, len(ordered_titles), batch_size):
        batch = ordered_titles[i : i + batch_size]
        pages = _batch_imageinfo(client, batch, throttle=throttle)
        for page in pages:
            title_key = str(page.get("title") or "")
            work = _build_raw_work_from_page(
                page,
                spec,
                wd_hints=wd_hints_by_file.get(title_key),
            )
            if work is not None:
                yield work


def fetch_wikimedia_collection(
    slug: str,
    *,
    limit: int = 25,
    client: httpx.Client | None = None,
) -> list[RawWork]:
    """Fetch up to `limit` RawWork items for a named Wikimedia GLAM collection."""
    owns = client is None
    http = client or build_http_client()
    out: list[RawWork] = []
    try:
        for work in iter_wikimedia_collection_bulk(slug, http, max_candidates=max(limit * 4, 120)):
            out.append(work)
            if len(out) >= limit:
                break
    finally:
        if owns:
            http.close()
    return out
