"""Unit tests for the standalone NASA Image and Video Library adapter."""

from __future__ import annotations

from typing import Any

import httpx
import pytest

from commons_pipeline.sources.nasa import (
    NASA_CURATED_QUERIES,
    NASA_INSTITUTION_SLUG,
    NASA_LICENSE,
    NASA_SEARCH_URL,
    NASA_SOURCE_INSTITUTION,
    RawArtwork,
    fetch_nasa_candidates,
    normalize_nasa_item,
)


def _sample_webb_item() -> dict[str, Any]:
    return {
        "href": "https://images-assets.nasa.gov/image/WEBB-CARINA-01/collection.json",
        "data": [
            {
                "nasa_id": "WEBB-CARINA-01",
                "title": "Cosmic Cliffs in the Carina Nebula",
                "media_type": "image",
                "center": "STScI",
                "date_created": "2022-07-12T14:30:00Z",
                "photographer": "NASA, ESA, CSA, and STScI",
                "keywords": ["James Webb", "Carina Nebula", "Infrared"],
                "description": "Star-forming region NGC 3324 captured by the James Webb Space Telescope.",
                "location": "Carina Constellation",
            }
        ],
        "links": [
            {
                "href": "https://images-assets.nasa.gov/image/WEBB-CARINA-01/WEBB-CARINA-01~thumb.jpg",
                "rel": "preview",
                "render": "image",
                "width": 640,
                "height": 370,
            },
            {
                "href": "https://images-assets.nasa.gov/image/WEBB-CARINA-01/WEBB-CARINA-01~large.jpg",
                "rel": "canonical",
                "render": "image",
                "width": 3840,
                "height": 2220,
            },
        ],
    }


def _sample_apollo_item() -> dict[str, Any]:
    return {
        "href": "https://images-assets.nasa.gov/image/AS08-14-2383/collection.json",
        "data": [
            {
                "nasa_id": "AS08-14-2383",
                "title": "Apollo 8 Earthrise over the Lunar Horizon",
                "media_type": "image",
                "center": "JSC",
                "date_created": "1968-12-24T00:00:00Z",
                "keywords": ["Apollo 8", "Earthrise", "Moon"],
                "description": "View of Earth rising above the Moon photographed from lunar orbit.",
            }
        ],
        "links": [
            {
                "href": "http://images-assets.nasa.gov/image/AS08-14-2383/AS08-14-2383~medium.jpg",
                "rel": "preview",
                "render": "image",
                "width": 1920,
                "height": 1920,
            }
        ],
    }


def test_normalize_nasa_item_extracts_high_res_public_domain_candidate():
    work = normalize_nasa_item(_sample_webb_item())
    assert isinstance(work, RawArtwork)
    assert work.id == "nasa-webb-carina-01"
    assert work.title == "Cosmic Cliffs in the Carina Nebula"
    assert work.artist == "NASA, ESA, CSA, and STScI"
    assert work.year == "2022"
    assert work.medium == "Space photography"
    assert work.license == NASA_LICENSE == "PD"
    assert work.institution_slug == NASA_INSTITUTION_SLUG == "nasa"
    assert work.source_institution == NASA_SOURCE_INSTITUTION == "NASA Image and Video Library"
    assert work.source_url == "https://images.nasa.gov/details/WEBB-CARINA-01"
    assert work.image_url.endswith("~large.jpg")
    assert work.thumb_url.endswith("~thumb.jpg")
    assert work.width == 3840
    assert work.height == 2220
    assert work.raw_location == "Carina Constellation"
    assert "James Webb" in work.subjects
    assert "space" in work.subjects
    assert "Public Domain" in work.attribution_text


def test_normalize_nasa_item_upgrades_nasa_http_and_detects_orbital_medium():
    work = normalize_nasa_item(_sample_apollo_item())
    assert work is not None
    assert work.id == "nasa-as08-14-2383"
    assert work.artist == "NASA / JSC"
    assert work.year == "1968"
    assert work.medium == "Orbital photography"
    assert work.image_url == "https://images-assets.nasa.gov/image/AS08-14-2383/AS08-14-2383~medium.jpg"
    assert work.thumb_url == work.image_url


def test_normalize_nasa_item_filters_non_image_copyright_and_non_wall_art():
    # Video item rejected
    video = _sample_webb_item()
    video["data"][0]["media_type"] = "video"
    assert normalize_nasa_item(video) is None

    # Copyright-restricted third-party photo rejected
    restricted = _sample_webb_item()
    restricted["data"][0]["secondary_creator"] = "John Doe © All Rights Reserved"
    assert normalize_nasa_item(restricted) is None

    # Benign "no copyright" statement is still allowed
    benign = _sample_webb_item()
    benign["data"][0]["description"] = "Public domain image with no known copyright restrictions."
    assert normalize_nasa_item(benign) is not None

    # Mission patch / diagram rejected
    logo = _sample_webb_item()
    logo["data"][0]["title"] = "Artemis II Official Mission Patch Logo"
    assert normalize_nasa_item(logo) is None

    # Missing image links rejected
    no_links = _sample_webb_item()
    no_links["links"] = []
    assert normalize_nasa_item(no_links) is None


def test_fetch_nasa_candidates_uses_curated_queries_and_deduplicates():
    seen_queries: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url).startswith(NASA_SEARCH_URL)
        assert request.url.params.get("media_type") == "image"
        q = request.url.params.get("q") or ""
        seen_queries.append(q)
        if "webb" in q:
            items = [_sample_webb_item(), _sample_apollo_item()]
        else:
            # Repeat _sample_apollo_item to verify cross-query deduplication
            items = [_sample_apollo_item()]
        return httpx.Response(200, json={"collection": {"items": items}})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    try:
        candidates = fetch_nasa_candidates(
            queries=("james webb nebula", "apollo earthrise moon"),
            limit_per_query=10,
            client=client,
        )
    finally:
        client.close()

    assert seen_queries == ["james webb nebula", "apollo earthrise moon"]
    assert [c.id for c in candidates] == ["nasa-webb-carina-01", "nasa-as08-14-2383"]
    assert all(c.license == "PD" and c.institution_slug == "nasa" for c in candidates)


def test_fetch_nasa_candidates_defaults_to_curated_queries_and_respects_max_total():
    seen_queries: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        q = request.url.params.get("q") or ""
        seen_queries.append(q)
        idx = len(seen_queries)
        item = _sample_webb_item()
        item["data"][0]["nasa_id"] = f"NASA-DEFAULT-{idx}"
        return httpx.Response(200, json={"collection": {"items": [item]}})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    try:
        candidates = fetch_nasa_candidates(max_total=3, client=client)
    finally:
        client.close()

    assert len(NASA_CURATED_QUERIES) >= 5
    assert seen_queries == list(NASA_CURATED_QUERIES[:3])
    assert len(candidates) == 3
    assert [c.id for c in candidates] == [
        "nasa-nasa-default-1",
        "nasa-nasa-default-2",
        "nasa-nasa-default-3",
    ]


def test_fetch_nasa_candidates_validates_arguments():
    with pytest.raises(ValueError):
        fetch_nasa_candidates(limit_per_query=0)
    with pytest.raises(ValueError):
        fetch_nasa_candidates(page=0)
    with pytest.raises(ValueError):
        fetch_nasa_candidates(max_total=0)
