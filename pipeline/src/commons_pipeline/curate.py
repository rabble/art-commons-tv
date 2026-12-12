"""Curation filters, category classifier, palette/mood extraction, and location validation."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable
from pathlib import Path

import httpx
from PIL import Image, ImageOps

from commons_pipeline.models import (
    CATEGORY_SLUGS,
    AspectClass,
    CategorySlug,
    CuratedArtwork,
    DepictedLocation,
    MoodType,
    RawWork,
)

DEFAULT_USER_AGENT = "CommonsFramePipeline/1.0 (+https://commonsframe.org; nonprofit open-access art)"

ALLOWED_LICENSES: frozenset[str] = frozenset(
    {
        "cc0 1.0",
        "cc0",
        "cc0-1.0",
        "public domain",
        "cc-by 4.0",
        "cc by 4.0",
        "cc-by-4.0",
        "cc-by 3.0",
        "cc by 3.0",
        "cc-by-3.0",
        "cc-by-sa 4.0",
        "cc by-sa 4.0",
        "cc-by-sa-4.0",
        "cc-by-sa 3.0",
        "cc by-sa 3.0",
        "cc-by-sa-3.0",
        "cc-by-nc 4.0",
        "cc by-nc 4.0",
        "cc-by-nc-4.0",
        "cc-by-nc 3.0",
        "cc by-nc 3.0",
        "cc-by-nc-3.0",
        "cc-by-nc-sa 4.0",
        "cc by-nc-sa 4.0",
        "cc-by-nc-sa-4.0",
        "cc-by-nc-sa 3.0",
        "cc by-nc-sa 3.0",
        "cc-by-nc-sa-3.0",
        "kogl type 1",
        "kogl type 2",
        "open non-commercial",
    }
)


def normalize_license(raw: str | None) -> str | None:
    """Map raw museum/Commons license strings to a canonical non-commercial/open license, or None.

    Allows Public Domain, CC0, CC-BY(-SA), CC-BY-NC(-SA), KOGL Types 1-2, and explicit
    museum Open Non-Commercial terms (for this free, ad-free nonprofit gallery with full credit).
    Still strictly rejects NoDerivatives (-ND), All Rights Reserved, In Copyright, and Fair Use.
    """
    if not raw or not isinstance(raw, str):
        return None
    s = re.sub(r"\s+", " ", raw).strip().lower()
    if not s:
        return None
    if re.search(
        r"(?:\bnd\b|by-nd|nc-nd|no[\s-]?deriv|"
        r"all\s+rights\s+reserved|in\s+copyright|copyrighted|fair\s+use|restricted|"
        r"rightsstatements\.org/(?:vocab|page)/(?:inc|cne|und)\b)",
        s,
    ):
        return None
    if (
        "cc0" in s
        or ("zero" in s and "creative commons" in s)
        or "creativecommons.org/publicdomain/zero/" in s
    ):
        return "CC0 1.0"
    if (
        "public domain" in s
        or "creativecommons.org/publicdomain/mark/" in s
        or re.search(r"rightsstatements\.org/(?:vocab|page)/noc-(?:oklr|us|cr)\b", s)
        or s in {"pd", "pdm", "pd-art", "pd-old", "pd-us", "pd-1923", "pd-old-100", "pd-old-70", "unrestricted"}
        or s.startswith("pd-")
        or "no known copyright" in s
    ):
        return "Public Domain"
    if (
        "open non-commercial" in s
        or "open noncommercial" in s
        or re.search(r"rightsstatements\.org/(?:vocab|page)/noc-nc\b", s)
    ):
        return "Open Non-Commercial"
    if "kogl" in s:
        if "type 2" in s or " 2" in s or "2유형" in s:
            return "KOGL Type 2"
        if "type 1" in s or " 1" in s or "1유형" in s:
            return "KOGL Type 1"
    if re.search(r"cc[\s-]?by[\s-]?nc[\s-]?sa|creativecommons\.org/licenses/by-nc-sa/", s):
        if "4.0" in s or "/4." in s or " 4" in s:
            return "CC-BY-NC-SA 4.0"
        if any(v in s for v in ("3.0", "2.5", "2.0", "1.0")):
            return "CC-BY-NC-SA 3.0"
        return "CC-BY-NC-SA 4.0"
    if re.search(r"cc[\s-]?by[\s-]?nc\b|creativecommons\.org/licenses/by-nc/", s):
        if "4.0" in s or "/4." in s or " 4" in s:
            return "CC-BY-NC 4.0"
        if any(v in s for v in ("3.0", "2.5", "2.0", "1.0")):
            return "CC-BY-NC 3.0"
        return "CC-BY-NC 4.0"
    if re.search(r"cc[\s-]?by[\s-]?sa|creativecommons\.org/licenses/by-sa/", s):
        if "4.0" in s or "/4." in s or " 4" in s:
            return "CC-BY-SA 4.0"
        if any(v in s for v in ("3.0", "2.5", "2.0", "1.0")):
            return "CC-BY-SA 3.0"
        return "CC-BY-SA 4.0"
    if re.search(r"cc[\s-]?by\b|creative\s+commons\s+attribution|creativecommons\.org/licenses/by/", s):
        if "4.0" in s or "/4." in s or " 4" in s:
            return "CC-BY 4.0"
        if any(v in s for v in ("3.0", "2.5", "2.0", "1.0")):
            return "CC-BY 3.0"
        return "CC-BY 4.0"
    if "open government data" in s and "taiwan" in s:
        return "CC-BY 4.0"
    return None

_EXCLUDED_OBJECT_RE = re.compile(
    r"\b("
    r"coins?|numismatics?|medals?|medallions?|tokens?|"
    r"ceramics?|pottery|porcelain|earthenware|stoneware|terracotta|majolica|faience|"
    r"armor|armour|arms\s+and\s+armor|helmets?|gauntlets?|breastplates?|cuirass|"
    r"swords?|daggers?|halberds?|shields?|firearms?|pistols?|rifles?|muskets?|weapons?|"
    r"furniture|chairs?|armchairs?|settees?|sofas?|cabinets?|commodes?|"
    r"cupboards?|wardrobes?|chests?|bedsteads?|stools?|benches?|"
    r"(?:dining|side|console|card|center|tea|dressing)\s+tables?|"
    r"tapestr(?:y|ies)|textiles?|garments?|costumes?|dresses?|robes?|shoes?|slippers?|"
    r"jewel(?:ry|lery)|necklaces?|bracelets?|brooches?|earrings?|rings?|amulets?|"
    r"silverware|cutlery|spoons?|forks?|chalices?|goblets?|ewers?|teapots?|urns?|amphorae?|"
    r"clocks?|watches|timepieces?|glassware|"
    r"vases?|bowls?|dishes?|jugs?|pitchers?|bottles?|"
    r"(?:dinner|silver|pewter|porcelain|ceramic|tin)\s+plates?|"
    r"fragments?|shards?|sherds?|"
    r"sculptures?|statues?|statuettes?|figurines?|busts?|reliefs?|"
    r"manuscripts?|codex|books?|ledgers?|receipts?|letters?|newspapers?|"
    r"printed\s+text|letterpress|text\s+scan|catalog\s+cards?|"
    r"musical\s+instruments?|violins?|lutes?|harpsichords?|drums?"
    r")\b",
    re.IGNORECASE,
)

_EXCLUDED_STRUCTURAL_OBJECT_RE = re.compile(
    r"\b(tables?|plates?)\b",
    re.IGNORECASE,
)

_EXCLUDED_ARCHIVAL_TITLE_RE = re.compile(
    r"\b("
    r"title\s+page|frontispiece|text\s+page|blank\s+page|catalog\s+card|"
    r"archival\s+letter|receipt|ledger|invoice|newspaper\s+clipping"
    r")\b",
    re.IGNORECASE,
)

_PICTURE_MEDIUM_OR_TYPE_RE = re.compile(
    r"\b("
    r"paintings?|oils?|acrylics?|tempera|fresco|gouache|watercolou?rs?|pastels?|"
    r"prints?|woodblocks?|woodcuts?|etchings?|engravings?|lithographs?|mezzotints?|"
    r"aquatints?|screenprints?|drawings?|sketches?|charcoal|ink|"
    r"photographs?|photography|daguerreotypes?|albumen|cyanotypes?|tintypes?|"
    r"scrolls?|hanging\s+scrolls?|handscrolls?|"
    r"miniatures?|illuminat(?:ed|ion)|folios?|screens?|byobu|thangkas?|calligraphy|icons?"
    r")\b",
    re.IGNORECASE,
)

_RESTRICTED_NOTICE_RE = re.compile(
    r"\b("
    r"in\s+copyright|all\s+rights\s+reserved|copyrighted|permission\s+required|"
    r"restricted|cc[\s-]+by-nd|by-nd|nc-nd"
    r")\b",
    re.IGNORECASE,
)

_LOCATION_NOISE_RE = re.compile(
    r"(^after\b|\b("
    r"galler(?:y|ies)|rooms?|floors?|wings?|vitrines?|cases?|shel(?:f|ves)|"
    r"drawers?|boxes?|crates?|vaults?|storage|aisles?|corridors?|rotundas?|"
    r"(?:hall|pavilion|level)\s*\d+|"
    r"on\s+view|off\s+view|not\s+on\s+view|study\s+room|"
    r"gifts?|bequests?|purchas(?:e|ed|es)|funds?|collections?|accessions?|"
    r"donations?|donated|donors?|acquired|anonymous|endowments?|memorials?|"
    r"in\s+honor\s+of|in\s+memory\s+of|ex[\s-]coll(?:ection)?|loans?|lent\s+by|credit(?:\s+line)?|"
    r"provenance|place\s+of\s+origin|location|unverified|not\s+applicable|no\s+data|"
    r"unknown|unidentified|unspecified|uncertain|undetermined|various|none|n/a|null|"
    r"untitled|attributed|possibly|probably|perhaps|workshops?|studios?|"
    r"school\s+of|circle\s+of|follower\s+of|manner\s+of|copy\s+after|"
    r"recto|verso|obverse|reverse|detail|"
    r"museums?|art\s+institutes?|academ(?:y|ies)|librar(?:y|ies)|archives?|"
    r"departments?|curatorial|conservation|divisions?|"
    r"oil\s+on|canvas|panel|woodblock|watercolou?r|photograph|silver\s+gelatin|"
    r"transparency|negative|lithograph|etching|"
    r"century|circa"
    r")\b)",
    re.IGNORECASE,
)

_NUMERIC_CODE_RE = re.compile(
    r"(^[\d\W_]+$|\d+\.\d+|\b(?:ca|c)\.\s*\d|\b\d{3,4}s?\b|[?=\[\]{}<>])",
    re.IGNORECASE,
)

# Ordered with more specific place keys first so e.g. "la grande jatte" matches before "paris".
PLACE_GAZETTEER: tuple[tuple[tuple[str, ...], dict[str, str]], ...] = (
    (
        ("yosemite valley", "yosemite national park", "yosemite"),
        {"en": "Yosemite Valley, California", "ko": "요세미티 밸리, 캘리포니아"},
    ),
    (
        ("grand canyon national park", "grand canyon"),
        {"en": "Grand Canyon National Park, Arizona", "ko": "애리조나 그랜드 캐니언 국립공원"},
    ),
    (
        ("arches national park", "delicate arch", "arches utah"),
        {"en": "Arches National Park, Utah", "ko": "유타 아치스 국립공원"},
    ),
    (
        ("crater lake national park", "crater lake"),
        {"en": "Crater Lake National Park, Oregon", "ko": "오리건 크레이터 레이크 국립공원"},
    ),
    (
        ("glacier national park",),
        {"en": "Glacier National Park, Montana", "ko": "몬태나 글레이셔 국립공원"},
    ),
    (
        ("yellowstone national park", "yellowstone"),
        {"en": "Yellowstone National Park, Wyoming", "ko": "와이오밍 옐로스톤 국립공원"},
    ),
    (
        ("zion national park", "zion canyon"),
        {"en": "Zion National Park, Utah", "ko": "유타 자이언 국립공원"},
    ),
    (
        ("acadia national park", "acadia"),
        {"en": "Acadia National Park, Maine", "ko": "메인 아카디아 국립공원"},
    ),
    (
        ("rocky mountain national park",),
        {"en": "Rocky Mountain National Park, Colorado", "ko": "콜로라도 로키 마운틴 국립공원"},
    ),
    (
        ("olympic national park",),
        {"en": "Olympic National Park, Washington", "ko": "워싱턴 올림픽 국립공원"},
    ),
    (
        ("joshua tree national park", "joshua tree"),
        {"en": "Joshua Tree National Park, California", "ko": "캘리포니아 조슈아 트리 국립공원"},
    ),
    (
        ("sierra nevada", "mount corcoran"),
        {"en": "Sierra Nevada, California", "ko": "캘리포니아 시에라네바다"},
    ),
    (
        ("sagami bay", "kanagawa"),
        {"en": "Sagami Bay and Mount Fuji, Japan", "ko": "일본 사가미만과 후지산"},
    ),
    (
        ("mount fuji", "mt fuji", "mt. fuji", "fuji"),
        {"en": "Mount Fuji, Japan", "ko": "일본 후지산"},
    ),
    (
        ("giverny",),
        {"en": "Giverny, Normandy, France", "ko": "프랑스 노르망디 지베르니"},
    ),
    (
        ("saint remy de provence", "saint-remy-de-provence", "saint remy", "saint-remy"),
        {"en": "Saint-Rémy-de-Provence, France", "ko": "프랑스 생레미드프로방스"},
    ),
    (
        ("arles",),
        {"en": "Arles, Provence, France", "ko": "프랑스 프로방스 아를"},
    ),
    (
        ("la grande jatte", "ile de la jatte"),
        {"en": "Île de la Jatte, Paris, France", "ko": "프랑스 파리 그랑드 자트 섬"},
    ),
    (
        ("place de dublin",),
        {"en": "Place de Dublin, Paris, France", "ko": "프랑스 파리 더블린 광장"},
    ),
    (
        ("paris",),
        {"en": "Paris, France", "ko": "프랑스 파리"},
    ),
    (
        ("etretat",),
        {"en": "Étretat, Normandy, France", "ko": "프랑스 노르망디 에트르타"},
    ),
    (
        ("rouen",),
        {"en": "Rouen, Normandy, France", "ko": "프랑스 노르망디 루앙"},
    ),
    (
        ("montagne sainte-victoire", "sainte-victoire", "aix-en-provence"),
        {"en": "Montagne Sainte-Victoire, Provence, France", "ko": "프랑스 프로방스 생트빅투아르 산"},
    ),
    (
        ("normandy", "normandie"),
        {"en": "Normandy, France", "ko": "프랑스 노르망디"},
    ),
    (
        ("venice", "venezia", "grand canal"),
        {"en": "Venice, Italy", "ko": "이탈리아 베네치아"},
    ),
    (
        ("florence", "firenze"),
        {"en": "Florence, Italy", "ko": "이탈리아 피렌체"},
    ),
    (
        ("rome", "roma"),
        {"en": "Rome, Italy", "ko": "이탈리아 로마"},
    ),
    (
        ("palace of westminster", "westminster"),
        {"en": "Palace of Westminster, London, England", "ko": "영국 런던 웨스트민스터 궁전"},
    ),
    (
        ("river thames", "thames"),
        {"en": "River Thames, London, England", "ko": "영국 런던 템스강"},
    ),
    (
        ("river tyne",),
        {"en": "River Tyne, Northumbria, England", "ko": "영국 노섬브리아 타인강"},
    ),
    (
        ("london",),
        {"en": "London, England", "ko": "영국 런던"},
    ),
    (
        ("amsterdam",),
        {"en": "Amsterdam, Netherlands", "ko": "네덜란드 암스테르담"},
    ),
    (
        ("delft",),
        {"en": "Delft, Netherlands", "ko": "네덜란드 델프트"},
    ),
    (
        ("haarlem",),
        {"en": "Haarlem, Netherlands", "ko": "네덜란드 하를럼"},
    ),
    (
        ("kampen",),
        {"en": "Kampen, Overijssel, Netherlands", "ko": "네덜란드 오버레이설 캄펀"},
    ),
    (
        ("swiss alps", "mont blanc", "matterhorn", "alps"),
        {"en": "The Alps, Europe", "ko": "유럽 알프스 산맥"},
    ),
    (
        ("hudson river valley", "hudson river", "catskills", "catskill"),
        {"en": "Hudson River Valley, New York", "ko": "뉴욕 허드슨강 계곡"},
    ),
    (
        ("niagara falls",),
        {"en": "Niagara Falls, New York", "ko": "뉴욕 나이아가라 폭포"},
    ),
    (
        ("new york city", "manhattan", "central park", "new york"),
        {"en": "New York City, New York", "ko": "미국 뉴욕"},
    ),
    (
        ("kyoto",),
        {"en": "Kyoto, Japan", "ko": "일본 교토"},
    ),
    (
        ("tokyo", "edo"),
        {"en": "Tokyo, Japan", "ko": "일본 도쿄"},
    ),
    (
        ("seoul",),
        {"en": "Seoul, South Korea", "ko": "대한민국 서울"},
    ),
    (
        ("taipei",),
        {"en": "Taipei, Taiwan", "ko": "대만 타이베이"},
    ),
    (
        ("beijing", "peking"),
        {"en": "Beijing, China", "ko": "중국 베이징"},
    ),
    (
        ("new delhi", "delhi"),
        {"en": "Delhi, India", "ko": "인도 델리"},
    ),
    (
        ("jaipur", "rajasthan"),
        {"en": "Rajasthan, India", "ko": "인도 라자스탄"},
    ),
    (
        ("istanbul", "constantinople"),
        {"en": "Istanbul, Turkey", "ko": "튀르키예 이스탄불"},
    ),
    (
        ("isfahan", "shiraz", "tehran", "persia"),
        {"en": "Iran", "ko": "이란"},
    ),
    (
        ("mexico city", "valley of mexico"),
        {"en": "Mexico City, Mexico", "ko": "멕시코 멕시코시티"},
    ),
    (
        ("rio de janeiro",),
        {"en": "Rio de Janeiro, Brazil", "ko": "브라질 리우데자네이루"},
    ),
    (
        ("sao paulo",),
        {"en": "São Paulo, Brazil", "ko": "브라질 상파울루"},
    ),
    (
        ("buenos aires",),
        {"en": "Buenos Aires, Argentina", "ko": "아르헨티나 부에노스아이레스"},
    ),
    (
        ("auckland", "milford sound", "aotearoa", "new zealand"),
        {"en": "Aotearoa New Zealand", "ko": "뉴질랜드"},
    ),
    (
        ("cairo", "nile", "thebes", "luxor"),
        {"en": "Egypt", "ko": "이집트"},
    ),
)


def _strip_accents(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def _normalize_match_key(text: str) -> str:
    ascii_text = _strip_accents(text).lower()
    ascii_text = re.sub(r"[^\w\s-]", " ", ascii_text)
    return re.sub(r"\s+", " ", ascii_text).strip()


def _lookup_wikidata_place(
    place_name: str,
    client: httpx.Client | None = None,
    *,
    raise_http_errors: bool = False,
) -> dict[str, str] | None:
    """Optionally enrich an unmapped place name with English and Korean labels via Wikidata.

    Returns None for "no usable match". With ``raise_http_errors`` set, transport/HTTP
    failures (429s, timeouts) propagate instead, so callers can avoid caching them as
    a permanent no-match.
    """
    owns_client = client is None
    http = client or httpx.Client(
        headers={"User-Agent": DEFAULT_USER_AGENT},
        timeout=5.0,
    )
    try:
        search_resp = http.get(
            "https://www.wikidata.org/w/api.php",
            params={
                "action": "wbsearchentities",
                "search": place_name,
                "language": "en",
                "format": "json",
                "limit": "1",
            },
        )
        search_resp.raise_for_status()
        results = search_resp.json().get("search") or []
        if not results:
            return None
        qid = results[0].get("id")
        if not qid:
            return None

        entity_resp = http.get(
            "https://www.wikidata.org/w/api.php",
            params={
                "action": "wbgetentities",
                "ids": qid,
                "props": "labels",
                "languages": "en|ko",
                "format": "json",
            },
        )
        entity_resp.raise_for_status()
        entity = (entity_resp.json().get("entities") or {}).get(qid) or {}
        labels = entity.get("labels") or {}
        en_label = (labels.get("en") or {}).get("value", "").strip()
        ko_label = (labels.get("ko") or {}).get("value", "").strip()
        if not en_label:
            return None
        out = {"en": en_label}
        if ko_label:
            out["ko"] = ko_label
        return out
    except httpx.HTTPError:
        if raise_http_errors:
            raise
        return None
    except (ValueError, KeyError, TypeError):
        return None
    finally:
        if owns_client:
            http.close()


def _matches_place_alias(alias_norm: str, normalized_space: str) -> bool:
    """Match a gazetteer alias while preventing ambiguous city false positives."""
    if alias_norm == "paris":
        return (
            normalized_space == "paris"
            or normalized_space.endswith(" paris")
            or bool(
                re.search(
                    r"\bparis\b.*\b(?:france|ile de france|seine)\b",
                    normalized_space,
                )
            )
        )
    if alias_norm == "london":
        if re.search(r"\b(?:new|east|little)\s+london\b", normalized_space):
            return False
        return (
            normalized_space == "london"
            or normalized_space.endswith(" london")
            or bool(
                re.search(
                    r"\blondon\b.*\b(?:england|uk|united kingdom|great britain|britain)\b",
                    normalized_space,
                )
            )
        )
    return bool(
        re.search(rf"(?:^|\b){re.escape(alias_norm)}(?:\b|$)", normalized_space)
    )


def validate_depicted_location(
    raw: str | None,
    *,
    wikidata_lookup: bool = False,
    client: httpx.Client | None = None,
    location_lookup: Callable[[str], dict[str, str] | None] | None = None,
) -> dict[str, str] | None:
    """Validate and localize a depicted place string, rejecting non-geographic museum noise.

    When ``wikidata_lookup`` is enabled, ``location_lookup`` (if given) replaces the direct
    Wikidata call, e.g. with a SQLite-cached lookup.
    """
    if not isinstance(raw, str):
        return None
    cleaned = re.sub(r"\s+", " ", raw).strip(" ,;:-")
    if len(cleaned) < 2 or len(cleaned) > 120:
        return None
    if not any(ch.isalpha() for ch in cleaned):
        return None
    if _NUMERIC_CODE_RE.search(cleaned):
        return None
    if _LOCATION_NOISE_RE.search(cleaned):
        return None

    normalized = _normalize_match_key(cleaned)
    normalized_space = normalized.replace("-", " ")
    if normalized_space == "arches":
        return {"en": "Arches National Park, Utah", "ko": "유타 아치스 국립공원"}
    for aliases, canonical in PLACE_GAZETTEER:
        for alias in aliases:
            alias_norm = alias.replace("-", " ")
            if _matches_place_alias(alias_norm, normalized_space):
                return dict(canonical)

    if wikidata_lookup:
        if location_lookup is not None:
            enriched = location_lookup(cleaned)
        else:
            enriched = _lookup_wikidata_place(cleaned, client=client)
        if enriched is not None:
            return enriched

    return {"en": cleaned}


def is_wall_worthy(work: RawWork) -> bool:
    """Return True only when the artwork has a permissive open license, high-res image, and wall-displayable form."""
    if normalize_license(work.license) is None:
        return False
    if _RESTRICTED_NOTICE_RE.search(work.attribution_text):
        return False

    if not work.image_url.startswith("https://") or not work.source_url.startswith("https://"):
        return False

    if work.width <= 0 or work.height <= 0:
        return False
    long_edge = max(work.width, work.height)
    short_edge = min(work.width, work.height)
    if long_edge < 1600 or short_edge < 500:
        return False
    # Reject extreme ribbon handscrolls or super-tall narrow banners that turn into
    # low-res smears or severe crops on a 16:9 TV.
    ratio = work.width / work.height
    if ratio > 2.60 or ratio < 0.38:
        return False
    # Post-transcode TV display short edge (long edge capped at 1920px) must stay crisp.
    scaled_short_edge = short_edge * min(1.0, 1920.0 / long_edge)
    if scaled_short_edge < 600.0:
        return False

    object_medium_text = " ".join(part for part in (work.object_type, work.medium) if part)
    is_known_picture = bool(_PICTURE_MEDIUM_OR_TYPE_RE.search(object_medium_text))
    if object_medium_text and _EXCLUDED_OBJECT_RE.search(object_medium_text):
        # Allow illuminated miniatures/paintings from manuscripts, while still blocking raw text/codex scans.
        if not (
            is_known_picture
            and re.search(r"\b(miniatures?|illuminat|paintings?|calligraphy|scrolls?|folios?)\b", object_medium_text, re.IGNORECASE)
            and not re.search(r"\b(coins?|ceramics?|pottery|porcelain|armor|swords?|furniture|jewel|vases?|bowls?|sculptures?|statues?|text\s+scan)\b", object_medium_text, re.IGNORECASE)
        ):
            return False
    if work.object_type and _EXCLUDED_STRUCTURAL_OBJECT_RE.search(work.object_type):
        return False

    if _EXCLUDED_ARCHIVAL_TITLE_RE.search(work.title):
        return False

    if not is_known_picture:
        combined = " ".join(part for part in [work.department, work.title, *work.subjects] if part)
        if _EXCLUDED_OBJECT_RE.search(combined):
            return False

    return True


_PHOTO_INSTITUTION_SLUGS: frozenset[str] = frozenset(
    {
        "nps",
        "loc",
        "nasa_images",
        "esa_eso",
        "usgs_earth",
        "wp_photos",
        "wiki_loves",
    }
)

_FINE_ART_STYLE_CATEGORIES: frozenset[str] = frozenset(
    {
        "impressionism",
        "dutch_masters",
        "renaissance",
        "ukiyo_e",
        "east_asian_ink",
        "south_asian",
        "islamic_persian",
        "latin_american",
        "african_oceanic",
    }
)

_PHOTO_MEDIUM_RE = re.compile(
    r"(?:photograph|daguerreotype|albumen|gelatin\s+silver|silver\s+gelatin|"
    r"cyanotype|tintype|ambrotype|chromogenic|waxed\s+paper\s+negative|"
    r"salted\s+paper\s+print|photogravure|satellite\s+earth\s+imagery|"
    r"telescope\s+imaging|space\s+imaging)",
    re.IGNORECASE,
)


def classify_media_type(art: CuratedArtwork) -> str:
    """Classify a CuratedArtwork into ``'photo'`` or ``'painting'`` (fine art, prints, drawings)."""
    if art.institution_slug in _PHOTO_INSTITUTION_SLUGS:
        return "photo"
    if "photography" in art.categories:
        return "photo"
    if art.institution_slug == "wikimedia_featured":
        if not (set(art.categories) & _FINE_ART_STYLE_CATEGORIES):
            title_tags = f"{art.title} {' '.join(art.tags)}".lower()
            if "painting" not in title_tags:
                return "photo"
        return "painting"
    med = art.medium.strip().lower()
    if med != "photography & fine art" and _PHOTO_MEDIUM_RE.search(med):
        return "photo"
    return "painting"


def classify_aspect(width: int, height: int) -> AspectClass:
    """Classify artwork dimensions into widescreen, standard, or portrait aspect classes.

    ``widescreen`` is reserved for true TV full-bleed ratios (1.46–2.20) that fill
    a 16:9 display cleanly without excessive edge cropping or zoom distortion.
    """
    if width <= 0 or height <= 0:
        raise ValueError(f"Dimensions must be positive integers, got {width}x{height}")
    ratio = width / height
    if 1.46 <= ratio <= 2.20:
        return "widescreen"
    if ratio < 1.0:
        return "portrait"
    return "standard"


_CATEGORY_RULES: tuple[tuple[CategorySlug, re.Pattern[str]], ...] = (
    (
        "ukiyo_e",
        re.compile(
            r"\b(ukiyo-?e|woodblock|woodcut|oban|edo\s+period|hokusai|hiroshige|"
            r"kuniyoshi|utamaro|shin-?hanga|nishiki-e)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "east_asian_ink",
        re.compile(
            r"\b(ink\s+wash|ink-wash|hanging\s+scroll|handscroll|haboku|sumi-?e|"
            r"literati|shan\s+shui|ink\s+on\s+paper|ink\s+on\s+silk|joseon|ming\s+dynasty|"
            r"qing\s+dynasty|song\s+dynasty|yuan\s+dynasty|tang\s+dynasty|byobu|folding\s+screen)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "south_asian",
        re.compile(
            r"\b(mughal|rajput|pahari|kangra|deccan|mewar|kishangarh|bundi|jaipur|"
            r"basohli|guler|indian\s+miniature|ragamala|krishna|radha|shiva|vishnu|"
            r"ramayana|mahabharata|hindustan|south\s+asian|bengal\s+school|tanjore|thangka)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "islamic_persian",
        re.compile(
            r"\b(persian\s+miniature|ottoman\s+miniature|safavid|qajar|timurid|il-?khanid|"
            r"shahnameh|khamsa|nizami|islamic\s+calligraphy|quran|qur'an|kufic|naskh|nastaliq|"
            r"arabesque|iznik|topkapi|golestan|isfahan|shiraz|tabriz|herat)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "latin_american",
        re.compile(
            r"\b(mexican|brazilian|argentine|argentinian|peruvian|colombian|chilean|"
            r"latin\s+american|andean|cusco\s+school|new\s+spain|novohispanic|"
            r"velasco|portinari|tarsila|berni|blanes|figari|pueyrred[oó]n|almeida\s+j[uú]nior|"
            r"victor\s+meirelles|pedro\s+am[eé]rico|pinacoteca|munal)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "african_oceanic",
        re.compile(
            r"\b(african|ethiopian|coptic|ancient\s+egyptian|nubian|benin|yoruba|asante|"
            r"south\s+african|maghreb|moroccan|m[aā]ori|polynesian|pacific\s+island|"
            r"oceania|oceanic|aboriginal|aotearoa|new\s+zealand|lindauer|goldie)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "national_parks",
        re.compile(
            r"\b(national\s+park|yosemite|yellowstone|grand\s+canyon|glacier\s+national|"
            r"crater\s+lake|arches|delicate\s+arch|zion|acadia|joshua\s+tree|"
            r"olympic\s+national|sequoia|sierra\s+nevada|wilderness)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "night_nocturnes",
        re.compile(
            r"\b(nocturnes?|night|moonlight|moonlit|starry|stars|milky\s+way|"
            r"midnight|candlelight|firelight)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "seascapes",
        re.compile(
            r"\b(seascapes?|oceans?|seas?|waves?|harbou?rs?|maritime|ships?|"
            r"sailing|sailboats?|coastal|coastline|shore|beach|sagami\s+bay|"
            r"fjord|lighthouse|gondola|canal)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "skies_sunsets",
        re.compile(
            r"\b(sunsets?|sunrises?|twilight|dawn|dusk|clouds?|skies|sky|rainbow|aurora)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "impressionism",
        re.compile(
            r"\b(impressionis[mt]|post-impressionis[mt]|pointillis[mt]|monet|renoir|"
            r"degas|pissarro|sisley|caillebotte|seurat|van\s+gogh|c[eé]zanne|morisot|cassatt)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "dutch_masters",
        re.compile(
            r"\b(dutch|flemish|netherlandish|vermeer|rembrandt|hals|avercamp|"
            r"ruisdael|ruysdael|hobbema|cuyp|de\s+hooch|fabritius|steen|bruegel|"
            r"rubens|van\s+eyck|van\s+dyck|van\s+goyen|saenredam|jordaens|bosch|"
            r"golden\s+age|delft|haarlem|amsterdam|antwerp|leiden|utrecht|"
            r"netherlands|holland)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "renaissance",
        re.compile(
            r"\b(renaissance|classical|baroque|leonardo|da\s+vinci|botticelli|"
            r"raphael|michelangelo|titian|bellini|giorgione|veronese|tintoretto|"
            r"mantegna|d[uü]rer|mytholog(?:y|ical))\b",
            re.IGNORECASE,
        ),
    ),
    (
        "architecture",
        re.compile(
            r"\b(architecture|cathedrals?|church(?:es)?|palaces?|temples?|bridges?|"
            r"streets?|cityscapes?|townscapes?|ruins|colonnades?|courtyards?|"
            r"plazas?|towers?|castles?|basilicas?|mosques?|pavilions?|houses\s+of)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "botanical",
        re.compile(
            r"\b(botanical|flowers?|floral|roses?|iris(?:es)?|lil(?:y|ies)|water\s+lilies|"
            r"sunflowers?|blossoms?|cherry\s+blossom|orchids?|tulips?|herbarium|"
            r"gardens?|bouquets?|foliage)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "wildlife",
        re.compile(
            r"\b(wildlife|animals?|birds?|ospreys?|eagles?|herons?|cranes?|tigers?|"
            r"lions?|horses?|deer|elk|bears?|bison|fox(?:es)?|wolves|owls?|fish|"
            r"butterfl(?:y|ies)|audubon)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "still_life",
        re.compile(
            r"\b(still[\s-]life|nature\s+morte|vanitas|fruit|apples|pears|tabletop)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "abstract_modern",
        re.compile(
            r"\b(abstract|geometric|modernis[mt]|cubis[mt]|constructivis[mt]|de\s+stijl|"
            r"suprematis[mt]|bauhaus|expressionis[mt]|color\s+field|mondrian|"
            r"kandinsky|klee|malevich|rothko|hilma\s+af\s+klint)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "portraits",
        re.compile(
            r"\b(portraits?|self-portraits?|figures?|woman|man|girl|boy|lady|"
            r"gentleman|milkmaid|madonna)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "space_cosmos",
        re.compile(
            r"\b(nebul(?:a|ae)|galax(?:y|ies)|cosmos|cosmic|jwst|james\s+webb|hubble|"
            r"supernova|milky\s+way|deep\s+space|exoplanet|mars\s+surface|martian|"
            r"lunar\s+surface|international\s+space\s+station|earth\s+from\s+space|"
            r"earth\s+as\s+art|landsat|satellite\s+imagery|atacama|paranal|observatory|"
            r"star\s+cluster|constellation|celestial|astronom(?:y|ical)|aurora\s+(?:borealis|australis))\b",
            re.IGNORECASE,
        ),
    ),
    (
        "photography",
        re.compile(
            r"\b(photograph(?:y|s|ic)?|digital\s+photo|fine\s+art\s+photography|"
            r"landscape\s+photography|street\s+photography|aerial\s+photography|"
            r"wiki\s+loves\s+(?:earth|monuments)|wordpress\s+photo|"
            r"daguerreotype|albumen\s+print|gelatin\s+silver|cyanotype|photogravure)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "landscapes",
        re.compile(
            r"\b(landscapes?|valleys?|mountains?|alpine|meadows?|pastoral|"
            r"countryside|rivers?|lakes?|waterfalls?|forests?|woods|canyons?|"
            r"deserts?|fields?|wheat|hills?|panoramas?|vistas?|scenic)\b",
            re.IGNORECASE,
        ),
    ),
)


def match_category_rules(work: RawWork) -> list[CategorySlug]:
    """Categories whose metadata rules match, with no fallback (may be empty)."""
    text = " ".join(
        [
            work.title,
            work.artist,
            work.medium,
            work.object_type,
            work.department,
            work.culture,
            work.description,
            work.raw_location or "",
            *work.subjects,
        ]
    )

    matched: list[CategorySlug] = []
    if work.institution_slug == "nps":
        matched.append("national_parks")
    elif work.institution_slug in ("nasa_images", "esa_eso"):
        matched.append("space_cosmos")
    elif work.institution_slug == "usgs_earth":
        matched.extend(["space_cosmos", "abstract_modern"])
    elif work.institution_slug in ("wp_photos", "wiki_loves"):
        matched.append("photography")
    elif work.institution_slug == "nm_delhi":
        matched.append("south_asian")
    elif work.institution_slug == "mia_doha":
        matched.append("islamic_persian")
    elif work.institution_slug in ("munal_mexico", "pinacoteca_sp", "mnba_argentina"):
        matched.append("latin_american")
    elif work.institution_slug in ("african_commons", "auckland_art"):
        matched.append("african_oceanic")

    for slug, pattern in _CATEGORY_RULES:
        if slug not in matched and pattern.search(text):
            matched.append(slug)
    valid_set = set(CATEGORY_SLUGS)
    return [slug for slug in matched if slug in valid_set]


def classify_categories(work: RawWork) -> list[CategorySlug]:
    """Map museum metadata onto one or more canonical Commons Frame category slugs."""
    matched = match_category_rules(work)
    if not matched:
        if work.institution_slug in ("nps", "loc"):
            matched.extend(["national_parks", "landscapes"])
        else:
            matched.append("landscapes")

    # Guarantee canonical slug ordering and membership
    valid_set = set(CATEGORY_SLUGS)
    return [slug for slug in matched if slug in valid_set]


def _load_rgb_image(image_path: Path) -> Image.Image:
    with Image.open(image_path) as raw_img:
        transposed = ImageOps.exif_transpose(raw_img)
        if transposed.mode in ("RGBA", "LA") or (
            transposed.mode == "P" and "transparency" in transposed.info
        ):
            rgba = transposed.convert("RGBA")
            background = Image.new("RGB", rgba.size, (18, 18, 20))
            background.paste(rgba, mask=rgba.split()[-1])
            return background
        return transposed.convert("RGB")


def extract_palette_and_mood(image_path: Path) -> tuple[str, MoodType]:
    """Extract dominant #rrggbb hex color and mood ('warm'|'cool'|'moody'|'bright')."""
    rgb = _load_rgb_image(image_path)
    sample = rgb.resize((64, 64), Image.Resampling.BILINEAR)

    quantized = sample.quantize(colors=8, method=Image.Quantize.MEDIANCUT).convert("RGB")
    color_counts = quantized.getcolors(maxcolors=64) or []
    if color_counts:
        _, (dom_r, dom_g, dom_b) = max(color_counts, key=lambda item: item[0])
    else:
        dom_r, dom_g, dom_b = sample.getpixel((0, 0))
    dominant_hex = f"#{dom_r:02x}{dom_g:02x}{dom_b:02x}"

    raw_bytes = sample.tobytes()
    count = (len(raw_bytes) // 3) or 1
    avg_r = sum(raw_bytes[0::3]) / count
    avg_g = sum(raw_bytes[1::3]) / count
    avg_b = sum(raw_bytes[2::3]) / count
    avg_luma = (0.2126 * avg_r + 0.7152 * avg_g + 0.0722 * avg_b) / 255.0
    warmth = avg_r - avg_b

    mood: MoodType
    if avg_luma < 0.28:
        mood = "moody"
    elif avg_luma > 0.72:
        mood = "bright"
    elif warmth >= 12.0:
        mood = "warm"
    elif warmth <= -12.0:
        mood = "cool"
    elif avg_luma >= 0.55:
        mood = "bright"
    else:
        mood = "cool" if avg_b >= avg_r else "warm"

    return dominant_hex, mood


def _build_tags(work: RawWork, categories: list[CategorySlug]) -> list[str]:
    tags: list[str] = []
    for candidate in [*work.subjects, *categories, work.institution_slug]:
        norm = re.sub(r"[^a-z0-9-]+", "-", candidate.lower()).strip("-")
        if norm and norm not in tags:
            tags.append(norm)
    if not tags:
        tags.append(work.institution_slug)
    return tags[:12]


def curate_work(
    work: RawWork,
    *,
    image_path: Path | None = None,
    cdn_base_url: str = "",
    wikidata_lookup: bool = False,
    client: httpx.Client | None = None,
    location_lookup: Callable[[str], dict[str, str] | None] | None = None,
) -> CuratedArtwork | None:
    """Filter and enrich a RawWork into a schema-validated CuratedArtwork."""
    if image_path is not None and (work.width <= 0 or work.height <= 0):
        with Image.open(image_path) as img:
            transposed = ImageOps.exif_transpose(img)
            w, h = transposed.size
        work = work.model_copy(update={"width": w, "height": h})

    if not is_wall_worthy(work):
        return None

    categories = classify_categories(work)
    aspect_class = classify_aspect(work.width, work.height)
    loc_dict = validate_depicted_location(
        work.raw_location,
        wikidata_lookup=wikidata_lookup,
        client=client,
        location_lookup=location_lookup,
    )
    depicted_location = DepictedLocation(**loc_dict) if loc_dict else None

    if image_path is not None:
        dominant_hex, mood = extract_palette_and_mood(image_path)
    else:
        dominant_hex, mood = "#4a4e54", "cool"

    license_value = normalize_license(work.license) or "Public Domain"
    medium = work.medium.strip() or work.object_type.strip() or "Mixed media"
    attribution = (
        work.attribution_text.strip()
        or f"{work.artist}, {work.title}, {work.year}. {work.source_institution}, {license_value}."
    )

    if cdn_base_url:
        base = cdn_base_url.rstrip("/")
        image_url = f"{base}/art/{work.id}/display.webp"
        thumb_url = f"{base}/art/{work.id}/thumb.webp"
    else:
        image_url = work.image_url
        thumb_url = work.thumb_url if work.thumb_url.startswith("https://") else work.image_url

    return CuratedArtwork(
        id=work.id,
        title=work.title.strip(),
        artist=work.artist.strip() or "Unknown",
        year=work.year.strip() or "Unknown",
        medium=medium,
        source_institution=work.source_institution.strip(),
        institution_slug=work.institution_slug,
        license=license_value,  # type: ignore[arg-type]
        attribution_text=attribution,
        source_url=work.source_url,
        categories=categories,
        tags=_build_tags(work, categories),
        aspect_class=aspect_class,
        width=work.width,
        height=work.height,
        dominant_hex=dominant_hex,
        mood=mood,
        depicted_location=depicted_location,
        image_url=image_url,
        thumb_url=thumb_url,
    )
