"""Pydantic models and canonical schema constants for Commons Frame."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SerializerFunctionWrapHandler,
    field_validator,
    model_serializer,
    model_validator,
)

CATEGORY_SLUGS: tuple[str, ...] = (
    "landscapes",
    "national_parks",
    "seascapes",
    "skies_sunsets",
    "night_nocturnes",
    "impressionism",
    "ukiyo_e",
    "east_asian_ink",
    "south_asian",
    "islamic_persian",
    "latin_american",
    "african_oceanic",
    "dutch_masters",
    "renaissance",
    "architecture",
    "botanical",
    "wildlife",
    "still_life",
    "abstract_modern",
    "portraits",
    "space_cosmos",
    "photography",
)

CATEGORY_LABELS_EN: dict[str, str] = {
    "landscapes": "Landscapes",
    "national_parks": "National Parks & Wild Nature",
    "seascapes": "Seascapes & Oceans",
    "skies_sunsets": "Skies, Clouds & Sunsets",
    "night_nocturnes": "Night & Nocturnes",
    "impressionism": "Impressionism",
    "ukiyo_e": "Japanese Woodblock Prints (Ukiyo-e)",
    "east_asian_ink": "East Asian Ink & Scrolls",
    "south_asian": "South Asian & Indian Art",
    "islamic_persian": "Islamic, Persian & Ottoman Art",
    "latin_american": "Latin American Art",
    "african_oceanic": "African & Oceanic Art",
    "dutch_masters": "Dutch & Flemish Masters",
    "renaissance": "Renaissance & Classical",
    "architecture": "Architecture & Historic Cities",
    "botanical": "Botanical & Floral",
    "wildlife": "Animals & Wildlife",
    "still_life": "Still Life",
    "abstract_modern": "Abstract, Modern & Geometric",
    "portraits": "Portraits & Figures",
    "space_cosmos": "Space & Cosmos",
    "photography": "Photography",
}

INSTITUTION_SLUGS: tuple[str, ...] = (
    "met",
    "aic",
    "cma",
    "nga",
    "rijksmuseum",
    "nps",
    "loc",
    "npm_taipei",
    "palace_beijing",
    "tnm_japan",
    "nmk_korea",
    "nm_delhi",
    "mia_doha",
    "munal_mexico",
    "pinacoteca_sp",
    "mnba_argentina",
    "auckland_art",
    "african_commons",
    "smk_denmark",
    "vam_london",
    "wikimedia_featured",
    "harvard_art",
    "smithsonian",
    "europeana",
    "tepapa_nz",
    "nasa_images",
    "esa_eso",
    "usgs_earth",
    "wp_photos",
    "wiki_loves",
    "wellcome",
    "japan_search",
)

INSTITUTION_NAMES: dict[str, str] = {
    "met": "The Metropolitan Museum of Art",
    "aic": "Art Institute of Chicago",
    "cma": "Cleveland Museum of Art",
    "nga": "National Gallery of Art",
    "rijksmuseum": "Rijksmuseum",
    "nps": "U.S. National Park Service",
    "loc": "Library of Congress",
    "npm_taipei": "National Palace Museum (Taipei)",
    "palace_beijing": "The Palace Museum (Beijing)",
    "tnm_japan": "Tokyo & Kyoto National Museums",
    "nmk_korea": "National Museum of Korea",
    "nm_delhi": "National Museum, New Delhi",
    "mia_doha": "Museum of Islamic Art & Persian Archives",
    "munal_mexico": "Museo Nacional de Arte (Mexico)",
    "pinacoteca_sp": "Pinacoteca de São Paulo",
    "mnba_argentina": "Museo Nacional de Bellas Artes (Argentina)",
    "auckland_art": "Auckland Art Gallery & Te Papa (NZ)",
    "african_commons": "African Art & Heritage Collections",
    "smk_denmark": "SMK — National Gallery of Denmark",
    "vam_london": "Victoria and Albert Museum (V&A)",
    "wikimedia_featured": "Wikimedia Commons Featured Gallery",
    "harvard_art": "Harvard Art Museums",
    "smithsonian": "Smithsonian Open Access",
    "europeana": "Europeana Cultural Heritage",
    "tepapa_nz": "Te Papa Tongarewa (New Zealand)",
    "nasa_images": "NASA Image & Video Library",
    "esa_eso": "ESA/Webb & ESO Observatory",
    "usgs_earth": "USGS Earth as Art",
    "wp_photos": "WordPress Photo Directory",
    "wiki_loves": "Wiki Loves Earth & Monuments",
    "wellcome": "Wellcome Collection",
    "japan_search": "Japan Search Cultural Archives",
}

CategorySlug = Literal[
    "landscapes",
    "national_parks",
    "seascapes",
    "skies_sunsets",
    "night_nocturnes",
    "impressionism",
    "ukiyo_e",
    "east_asian_ink",
    "south_asian",
    "islamic_persian",
    "latin_american",
    "african_oceanic",
    "dutch_masters",
    "renaissance",
    "architecture",
    "botanical",
    "wildlife",
    "still_life",
    "abstract_modern",
    "portraits",
    "space_cosmos",
    "photography",
]

InstitutionSlug = Literal[
    "met",
    "aic",
    "cma",
    "nga",
    "rijksmuseum",
    "nps",
    "loc",
    "npm_taipei",
    "palace_beijing",
    "tnm_japan",
    "nmk_korea",
    "nm_delhi",
    "mia_doha",
    "munal_mexico",
    "pinacoteca_sp",
    "mnba_argentina",
    "auckland_art",
    "african_commons",
    "smk_denmark",
    "vam_london",
    "wikimedia_featured",
    "harvard_art",
    "smithsonian",
    "europeana",
    "tepapa_nz",
    "nasa_images",
    "esa_eso",
    "usgs_earth",
    "wp_photos",
    "wiki_loves",
    "wellcome",
    "japan_search",
]
LicenseType = Literal[
    "CC0 1.0",
    "Public Domain",
    "CC-BY 4.0",
    "CC-BY 3.0",
    "CC-BY-SA 4.0",
    "CC-BY-SA 3.0",
    "CC-BY-NC 4.0",
    "CC-BY-NC 3.0",
    "CC-BY-NC-SA 4.0",
    "CC-BY-NC-SA 3.0",
    "KOGL Type 1",
    "KOGL Type 2",
    "Open Non-Commercial",
]
AspectClass = Literal["widescreen", "standard", "portrait"]
MoodType = Literal["warm", "cool", "moody", "bright"]

_ID_SANITIZE_RE = re.compile(r"[^a-z0-9-]+")
_MULTI_DASH_RE = re.compile(r"-{2,}")


def utc_now_iso() -> str:
    """Return an ISO-8601 UTC timestamp string ending in Z."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def slugify_id(prefix: str, raw_id: str) -> str:
    """Build a schema-compliant lowercase alphanumeric-hyphen artwork ID."""
    combined = f"{prefix}-{raw_id}".lower().strip()
    cleaned = _ID_SANITIZE_RE.sub("-", combined)
    cleaned = _MULTI_DASH_RE.sub("-", cleaned).strip("-")
    if not cleaned:
        raise ValueError(f"Cannot slugify empty identifier from {prefix!r}, {raw_id!r}")
    return cleaned


class DepictedLocation(BaseModel):
    """Localized geographic location depicted by an artwork."""

    model_config = ConfigDict(extra="forbid")

    en: str = Field(min_length=1)
    ko: str | None = None

    @field_validator("en", mode="before")
    @classmethod
    def _strip_en(cls, value: Any) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("depicted_location.en must be a non-empty string")
        return value.strip()

    @field_validator("ko", mode="before")
    @classmethod
    def _normalize_ko(cls, value: Any) -> str | None:
        if value is None:
            return None
        if not isinstance(value, str):
            raise ValueError("depicted_location.ko must be a string or None")
        stripped = value.strip()
        return stripped or None

    def to_dict(self) -> dict[str, str]:
        """Return schema-compliant dict omitting ko when absent."""
        out = {"en": self.en}
        if self.ko:
            out["ko"] = self.ko
        return out

    @model_serializer(mode="plain")
    def _serialize(self) -> dict[str, str]:
        """Omit ko when None to satisfy shared/catalog/schema.json."""
        return self.to_dict()


class RawWork(BaseModel):
    """Normalized source record prior to wall-worthiness curation and transcoding."""

    id: str = Field(pattern=r"^[a-z0-9-]+$")
    title: str = Field(min_length=1)
    artist: str = "Unknown"
    year: str = "Unknown"
    medium: str = ""
    object_type: str = ""
    department: str = ""
    culture: str = ""
    description: str = ""
    source_institution: str = ""
    institution_slug: InstitutionSlug
    license: str = ""
    attribution_text: str = ""
    source_url: str = ""
    image_url: str = ""
    thumb_url: str = ""
    width: int = 0
    height: int = 0
    raw_location: str | None = None
    subjects: list[str] = Field(default_factory=list)
    is_highlight: bool = False
    extra: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _fill_defaults(self) -> RawWork:
        if not self.source_institution.strip():
            self.source_institution = INSTITUTION_NAMES[self.institution_slug]
        if not self.artist.strip():
            self.artist = "Unknown"
        if not self.year.strip():
            self.year = "Unknown"
        return self


class CuratedArtwork(BaseModel):
    """Schema-validated curated artwork entry matching shared/catalog/schema.json."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[a-z0-9-]+$")
    title: str = Field(min_length=1)
    artist: str = Field(min_length=1)
    year: str = Field(min_length=1)
    medium: str = Field(min_length=1)
    source_institution: str = Field(min_length=1)
    institution_slug: InstitutionSlug
    license: LicenseType
    attribution_text: str = Field(min_length=1)
    source_url: str = Field(pattern=r"^https://")
    categories: list[CategorySlug] = Field(min_length=1)
    tags: list[str] = Field(min_length=1)
    aspect_class: AspectClass
    width: int = Field(ge=1)
    height: int = Field(ge=1)
    dominant_hex: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")
    mood: MoodType
    depicted_location: DepictedLocation | None = None
    image_url: str = Field(pattern=r"^https://")
    thumb_url: str = Field(pattern=r"^https://")

    @field_validator("categories")
    @classmethod
    def _unique_categories(cls, values: list[CategorySlug]) -> list[CategorySlug]:
        seen: list[CategorySlug] = []
        for item in values:
            if item not in seen:
                seen.append(item)
        if not seen:
            raise ValueError("categories must contain at least one entry")
        return seen

    @field_validator("tags")
    @classmethod
    def _unique_tags(cls, values: list[str]) -> list[str]:
        seen: list[str] = []
        for raw in values:
            tag = raw.strip().lower()
            if tag and tag not in seen:
                seen.append(tag)
        if not seen:
            raise ValueError("tags must contain at least one non-empty entry")
        return seen

    @field_validator("dominant_hex")
    @classmethod
    def _normalize_hex(cls, value: str) -> str:
        return value.lower()


class CatalogFile(BaseModel):
    """Static curated artwork catalog payload matching shared/catalog/schema.json."""

    model_config = ConfigDict(extra="forbid")

    version: int = Field(ge=1)
    generated_at: str = Field(default_factory=utc_now_iso, min_length=1)
    artworks: list[CuratedArtwork] = Field(min_length=1)


class CatalogManifest(BaseModel):
    """Remote catalog manifest pointing TV apps to the versioned catalog file."""

    model_config = ConfigDict(extra="forbid")

    version: int = Field(ge=1)
    catalog_url: str = Field(pattern=r"^https://")
    generated_at: str = Field(min_length=1)
    artwork_count: int = Field(ge=0)
    sha256: str | None = Field(default=None, pattern=r"^[0-9a-fA-F]{64}$")

    @model_serializer(mode="wrap")
    def _serialize(self, handler: SerializerFunctionWrapHandler) -> dict[str, Any]:
        """Omit sha256 when None to satisfy shared/catalog/schema.json."""
        data = handler(self)
        if data.get("sha256") is None:
            data.pop("sha256", None)
        return data
