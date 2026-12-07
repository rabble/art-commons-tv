"""Fixture-driven tests for the bulk (whole-collection) source harvesters."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
import pytest

from commons_pipeline.models import RawWork
from commons_pipeline.sources.artic import ARTIC_LISTING_URL
from commons_pipeline.sources.bulk import (
    BULK_HARVESTERS,
    Throttle,
    download_to_cache,
    harvest,
    iter_csv_dicts,
    request_with_retry,
)
from commons_pipeline.sources.met import iter_met_candidate_ids
from commons_pipeline.sources.nga import NGA_IMAGES_CSV_URL, NGA_OBJECTS_CSV_URL

FIXTURES = Path(__file__).parent / "fixtures" / "bulk"
NO_SLEEP: Callable[[float], None] = lambda _seconds: None  # noqa: E731


class Recorder:
    """httpx.MockTransport handler wrapper that records every request."""

    def __init__(self, handler: Callable[[httpx.Request], httpx.Response]) -> None:
        self.handler = handler
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        return self.handler(request)

    def client(self) -> httpx.Client:
        # follow_redirects deliberately left False: downloads must follow on their own.
        return httpx.Client(transport=httpx.MockTransport(self))

    def urls(self) -> list[str]:
        return [str(r.url) for r in self.requests]


def _ids(works: list[RawWork]) -> list[str]:
    return [w.id for w in works]


def test_registry_has_every_institution_and_is_lazy(tmp_path: Path) -> None:
    assert set(BULK_HARVESTERS) == {"nga", "met", "cma", "aic", "rijksmuseum", "loc", "nps"}
    rec = Recorder(lambda request: httpx.Response(500))
    for slug, harvester in BULK_HARVESTERS.items():
        gen = harvester(rec.client(), limit=5, cache_dir=tmp_path)
        assert hasattr(gen, "__next__"), slug
        gen.close()
    assert rec.requests == []


# --------------------------------------------------------------------------- helpers


def test_request_with_retry_honours_retry_after_then_succeeds() -> None:
    responses = iter(
        [
            httpx.Response(429, headers={"Retry-After": "3"}),
            httpx.Response(503),
            httpx.Response(200, json={"ok": True}),
        ]
    )
    rec = Recorder(lambda request: next(responses))
    sleeps: list[float] = []
    resp = request_with_retry(rec.client(), "https://example.org/x", sleep=sleeps.append)
    assert resp is not None and resp.json() == {"ok": True}
    assert sleeps == [3.0, 2.0]


def test_request_with_retry_404_is_none_and_exhaustion_raises() -> None:
    assert request_with_retry(
        Recorder(lambda r: httpx.Response(404)).client(), "https://example.org/x", sleep=NO_SLEEP
    ) is None
    rec = Recorder(lambda r: httpx.Response(502))
    with pytest.raises(httpx.HTTPStatusError):
        request_with_retry(rec.client(), "https://example.org/x", max_attempts=3, sleep=NO_SLEEP)
    assert len(rec.requests) == 3
    rec403 = Recorder(lambda r: httpx.Response(403))
    with pytest.raises(httpx.HTTPStatusError):
        request_with_retry(rec403.client(), "https://example.org/x", sleep=NO_SLEEP)
    assert len(rec403.requests) == 1


def test_throttle_spaces_calls() -> None:
    now = [100.0]
    sleeps: list[float] = []

    def fake_sleep(seconds: float) -> None:
        sleeps.append(round(seconds, 6))
        now[0] += seconds

    throttle = Throttle(4.0, clock=lambda: now[0], sleep=fake_sleep)
    for _ in range(3):
        throttle.wait()
    assert sleeps == [0.25, 0.25]
    Throttle(0, sleep=fake_sleep).wait()
    assert len(sleeps) == 2


def test_download_to_cache_follows_redirect_and_reuses(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "github.com":
            return httpx.Response(302, headers={"Location": "https://raw.example.org/data.csv"})
        return httpx.Response(200, content=b"a,b\n1,2\n")

    rec = Recorder(handler)
    dest = tmp_path / "sub" / "data.csv"
    assert download_to_cache(rec.client(), "https://github.com/x/raw/data.csv", dest) == dest
    assert dest.read_bytes() == b"a,b\n1,2\n"
    assert len(rec.requests) == 2
    download_to_cache(rec.client(), "https://github.com/x/raw/data.csv", dest)
    assert len(rec.requests) == 2
    assert [p.name for p in dest.parent.iterdir()] == ["data.csv"]


def test_download_to_cache_failure_leaves_no_partial_file(tmp_path: Path) -> None:
    rec = Recorder(lambda r: httpx.Response(500))
    with pytest.raises(httpx.HTTPStatusError):
        download_to_cache(rec.client(), "https://example.org/data.csv", tmp_path / "data.csv")
    assert list(tmp_path.iterdir()) == []


def test_iter_csv_dicts_handles_bom_and_embedded_newlines() -> None:
    rows = list(iter_csv_dicts(FIXTURES / "MetObjects.csv"))
    assert "Object ID" in rows[0]  # BOM stripped from the first header
    assert rows[0]["Dimensions"] == "10 x 12 in.\n(25.4 x 30.5 cm)"
    assert len(rows) == 10


def _work(work_id: str, **overrides: Any) -> RawWork:
    fields: dict[str, Any] = {
        "id": work_id,
        "title": "A Landscape",
        "medium": "Oil on canvas",
        "object_type": "Painting",
        "institution_slug": "met",
        "license": "CC0 1.0",
        "source_url": "https://example.org/w",
        "image_url": "https://example.org/w.jpg",
    }
    fields.update(overrides)
    return RawWork(**fields)


def test_harvest_dedupes_gates_license_and_wall_worthiness_and_caps() -> None:
    pulled: list[str] = []

    def source():
        for work in [
            _work("met-1"),
            _work("met-1"),
            _work("met-2", license="CC BY 4.0"),
            _work("met-3", object_type="Coin", medium="Gold"),
            _work("met-4", license="Public Domain"),
            _work("met-5"),
            _work("met-6"),
        ]:
            pulled.append(work.id)
            yield work

    assert _ids(list(harvest(source(), limit=2))) == ["met-1", "met-4"]
    assert pulled[-1] == "met-4"  # nothing pulled after the limit was reached
    pulled.clear()
    unfiltered = list(harvest(source(), prefilter=False, skip_ids={"met-5"}))
    assert _ids(unfiltered) == ["met-1", "met-3", "met-4", "met-6"]
    pulled.clear()
    assert list(harvest(source(), limit=0)) == [] and pulled == []


# --------------------------------------------------------------------------- NGA


def _nga_handler(request: httpx.Request) -> httpx.Response:
    url = str(request.url)
    if url == NGA_IMAGES_CSV_URL:
        return httpx.Response(302, headers={"Location": "https://raw.example.org/published_images.csv"})
    if url == NGA_OBJECTS_CSV_URL:
        return httpx.Response(302, headers={"Location": "https://raw.example.org/objects.csv"})
    if url == "https://raw.example.org/published_images.csv":
        return httpx.Response(200, content=(FIXTURES / "nga_published_images.csv").read_bytes())
    if url == "https://raw.example.org/objects.csv":
        return httpx.Response(200, content=(FIXTURES / "nga_objects.csv").read_bytes())
    return httpx.Response(404)


def test_nga_bulk_joins_csvs_filters_and_orders_passes(tmp_path: Path) -> None:
    rec = Recorder(_nga_handler)
    works = list(BULK_HARVESTERS["nga"](rec.client(), cache_dir=tmp_path))
    # painting pass, then print pass (102 is below the resolution floor), then IAD last.
    # 103 sculpture, 104 not open access, 107 virtual, 108 no primary image: all dropped.
    assert _ids(works) == ["nga-101", "nga-106", "nga-105"]
    river = works[0]
    uuid = "aaaa0001-0000-0000-0000-000000000001"
    assert river.image_url == f"https://api.nga.gov/iiif/{uuid}/full/!1920,1920/0/default.jpg"
    assert river.thumb_url == f"https://api.nga.gov/iiif/{uuid}/full/!200,200/0/default.jpg"
    assert "0bj" not in river.image_url  # objects.csv uuid is not the IIIF image id
    assert (river.width, river.height) == (4000, 3000)
    assert river.license == "CC0 1.0"
    assert river.title == "River at Dusk"
    assert river.artist == "Test Artist"
    assert river.object_type == "Painting"
    assert (tmp_path / "nga" / "objects.csv").is_file()
    assert (tmp_path / "nga" / "published_images.csv").is_file()
    assert len(rec.requests) == 4

    rec2 = Recorder(_nga_handler)
    again = list(BULK_HARVESTERS["nga"](rec2.client(), limit=1, cache_dir=tmp_path))
    assert _ids(again) == ["nga-101"]
    assert rec2.requests == []  # cached CSVs reused


# --------------------------------------------------------------------------- Met


def _met_object(object_id: int, title: str, classification: str, medium: str) -> dict[str, Any]:
    return {
        "objectID": object_id,
        "isPublicDomain": True,
        "isHighlight": False,
        "title": title,
        "primaryImage": f"https://images.metmuseum.org/{object_id}.jpg",
        "primaryImageSmall": f"https://images.metmuseum.org/{object_id}_small.jpg",
        "objectURL": f"https://www.metmuseum.org/art/collection/search/{object_id}",
        "artistDisplayName": "Test Artist",
        "objectDate": "1889",
        "medium": medium,
        "classification": classification,
        "department": "Test",
        "tags": [{"term": "Landscapes"}],
    }


def _met_handler_factory() -> Callable[[httpx.Request], httpx.Response]:
    flaky_calls = {"n": 0}
    objects = {
        3: _met_object(3, "Harbor Etching", "Prints", "Etching"),
        4: _met_object(4, "Wheat Field with Cypresses", "Paintings", "Oil on canvas"),
        5: _met_object(5, "Baseball Card", "Prints|Ephemera", "Commercial color lithograph"),
        8: _met_object(8, "Flaky Server Photograph", "Photographs", "Albumen silver print"),
        10: _met_object(10, "Highlighted Drawing", "Drawings", "Chalk"),
    }

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "media.githubusercontent.com":
            return httpx.Response(200, content=(FIXTURES / "MetObjects.csv").read_bytes())
        if request.url.host == "collectionapi.metmuseum.org":
            object_id = int(request.url.path.rsplit("/", 1)[-1])
            if object_id == 8:
                flaky_calls["n"] += 1
                if flaky_calls["n"] == 1:
                    return httpx.Response(500)
            if object_id in objects:
                return httpx.Response(200, json=objects[object_id])
        return httpx.Response(404)

    return handler


def _met_requested_ids(rec: Recorder) -> list[int]:
    return [
        int(r.url.path.rsplit("/", 1)[-1])
        for r in rec.requests
        if r.url.host == "collectionapi.metmuseum.org"
    ]


def test_met_csv_prefilter_ranks_candidates_without_http() -> None:
    # tier 0: paintings 4 and 9 (empty CSV title; the API may have one) + highlight 10;
    # tier 1: 3, 7, 8; tier 2: ephemera 5. 1 coin, 2 not PD, 6 porcelain vase: never.
    assert list(iter_met_candidate_ids(FIXTURES / "MetObjects.csv")) == [
        "4", "9", "10", "3", "7", "8", "5"
    ]


def test_met_bulk_fetches_only_candidates_with_retry_and_404_skip(tmp_path: Path) -> None:
    rec = Recorder(_met_handler_factory())
    sleeps: list[float] = []
    works = list(
        BULK_HARVESTERS["met"](
            rec.client(), cache_dir=tmp_path, requests_per_second=0, sleep=sleeps.append
        )
    )
    assert _ids(works) == ["met-4", "met-10", "met-3", "met-8", "met-5"]
    assert _met_requested_ids(rec) == [4, 9, 10, 3, 7, 8, 8, 5]  # 9 -> 404
    assert sleeps == [1.0]  # one backoff for the 500 on object 8
    assert (tmp_path / "met" / "MetObjects.csv").is_file()
    assert all(w.license == "CC0 1.0" for w in works)


def test_met_bulk_limit_and_skip_ids_stop_requests(tmp_path: Path) -> None:
    rec = Recorder(_met_handler_factory())
    works = list(
        BULK_HARVESTERS["met"](
            rec.client(),
            limit=2,
            cache_dir=tmp_path,
            skip_ids={"met-4"},
            requests_per_second=0,
            sleep=NO_SLEEP,
        )
    )
    assert _ids(works) == ["met-10", "met-3"]
    assert _met_requested_ids(rec) == [9, 10, 3]  # 4 skipped pre-request, 9 is a 404


def test_met_bulk_waits_out_imperva_403_blocks_and_retries_same_object(tmp_path: Path) -> None:
    base = _met_handler_factory()
    blocked = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "collectionapi.metmuseum.org" and blocked["n"] < 2:
            blocked["n"] += 1
            return httpx.Response(403, text="Request unsuccessful. Incapsula incident ID")
        return base(request)

    rec = Recorder(handler)
    sleeps: list[float] = []
    works = list(
        BULK_HARVESTERS["met"](rec.client(), limit=1, cache_dir=tmp_path, requests_per_second=0, sleep=sleeps.append)
    )
    assert _ids(works) == ["met-4"]
    assert _met_requested_ids(rec)[:3] == [4, 4, 4]  # same object retried after each block
    assert sleeps[:2] == [120.0, 240.0]


def test_met_bulk_default_rate_is_polite() -> None:
    import inspect

    from commons_pipeline.sources.met import iter_met_bulk

    assert inspect.signature(iter_met_bulk).parameters["requests_per_second"].default <= 5


# --------------------------------------------------------------------------- CMA


def _cma_item(item_id: int, title: str, object_type: str, license_status: str = "CC0") -> dict[str, Any]:
    return {
        "id": item_id,
        "share_license_status": license_status,
        "title": title,
        "creation_date": "1890",
        "creators": [{"description": "Test Artist (American, 1850-1920)"}],
        "technique": "oil on canvas" if object_type == "Painting" else "etching",
        "department": "Test",
        "type": object_type,
        "url": f"https://clevelandart.org/art/{item_id}",
        "images": {
            "print": {
                "url": f"https://openaccess-cdn.clevelandart.org/{item_id}_print.jpg",
                "width": "3400",
                "height": "2500",
            },
            "web": {"url": f"https://openaccess-cdn.clevelandart.org/{item_id}_web.jpg"},
        },
    }


def test_cma_bulk_pages_each_type_with_skip_until_total(tmp_path: Path) -> None:
    data = {
        "Painting": [_cma_item(1, "One", "Painting"), _cma_item(2, "Two", "Painting"), _cma_item(3, "Three", "Painting")],
        "Print": [_cma_item(4, "Restricted", "Print", "Copyrighted"), _cma_item(5, "Five", "Print")],
    }

    def handler(request: httpx.Request) -> httpx.Response:
        params = request.url.params
        assert params["cc0"] == "1" and params["has_image"] == "1"
        assert "images" in params["fields"] and "depicted_location" not in params["fields"]
        rows = data.get(params["type"], [])
        skip, limit = int(params["skip"]), int(params["limit"])
        return httpx.Response(200, json={"info": {"total": len(rows)}, "data": rows[skip : skip + limit]})

    rec = Recorder(handler)
    works = list(
        BULK_HARVESTERS["cma"](
            rec.client(), cache_dir=tmp_path, page_size=2, requests_per_second=0, sleep=NO_SLEEP
        )
    )
    assert _ids(works) == ["cma-1", "cma-2", "cma-3", "cma-5"]
    calls = [(r.url.params["type"], r.url.params["skip"]) for r in rec.requests]
    assert calls == [
        ("Painting", "0"),
        ("Painting", "2"),
        ("Drawing", "0"),
        ("Photograph", "0"),
        ("Print", "0"),
    ]


# --------------------------------------------------------------------------- AIC


def _aic_item(item_id: int, *, public_domain: bool = True, image_id: str | None = "img") -> dict[str, Any]:
    return {
        "id": item_id,
        "title": f"Artwork {item_id}",
        "artist_title": "Test Artist",
        "date_display": "1880",
        "medium_display": "Oil on canvas",
        "artwork_type_title": "Painting",
        "is_public_domain": public_domain,
        "image_id": f"{image_id}-{item_id}" if image_id else None,
        "thumbnail": {"width": 4000, "height": 3000},
    }


def test_aic_bulk_pages_listing_filters_locally_and_stops_at_total_pages(tmp_path: Path) -> None:
    pages = {
        1: [_aic_item(1), _aic_item(2, public_domain=False), _aic_item(3, image_id=None)],
        2: [_aic_item(4), _aic_item(1)],
    }

    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url).startswith(ARTIC_LISTING_URL + "?")
        assert request.headers.get("AIC-User-Agent")
        page = int(request.url.params["page"])
        return httpx.Response(
            200,
            json={
                "pagination": {"total_pages": 2, "current_page": page},
                "config": {"iiif_url": "https://iiif.example.org/iiif/2"},
                "data": pages.get(page, []),
            },
        )

    rec = Recorder(handler)
    works = list(
        BULK_HARVESTERS["aic"](rec.client(), cache_dir=tmp_path, requests_per_second=0, sleep=NO_SLEEP)
    )
    assert _ids(works) == ["aic-1", "aic-4"]
    assert works[0].image_url == "https://iiif.example.org/iiif/2/img-1/full/1686,/0/default.jpg"
    assert [r.url.params["page"] for r in rec.requests] == ["1", "2"]


# --------------------------------------------------------------------------- Rijksmuseum


def _rijks_docs(number: int, *, cc0: bool = True) -> dict[str, dict[str, Any]]:
    obj, vis, dig = (f"https://id.rijksmuseum.nl/{p}{number}" for p in ("obj", "vis", "dig"))
    rights = (
        "https://creativecommons.org/publicdomain/zero/1.0/"
        if cc0
        else "http://rightsstatements.org/vocab/InC/1.0/"
    )
    return {
        obj: {
            "identified_by": [
                {
                    "type": "Identifier",
                    "classified_as": [{"id": "https://id.rijksmuseum.nl/22015218"}],
                    "content": f"SK-A-{number}",
                },
                {
                    "type": "Name",
                    "content": f"Landscape {number}",
                    "language": [{"id": "http://vocab.getty.edu/aat/300388277"}],
                },
            ],
            "classified_as": [{"notation": [{"@language": "en", "@value": "painting"}]}],
            "produced_by": {
                "timespan": {"identified_by": [{"content": "c. 1650"}]},
                "carried_out_by": [{"notation": [{"@language": "en", "@value": "Test Painter"}]}],
            },
            "shows": [{"id": vis}],
        },
        vis: {
            "subject_of": [{"subject_to": [{"classified_as": [{"id": rights}]}]}],
            "digitally_shown_by": [{"id": dig}],
        },
        dig: {"access_point": [{"id": f"https://iiif.micr.io/m{number}/full/max/0/default.jpg"}]},
    }


def test_rijksmuseum_bulk_follows_next_links_per_type_and_dedupes_hits(tmp_path: Path) -> None:
    docs: dict[str, dict[str, Any]] = {}
    for number, cc0 in ((1, True), (2, False), (3, True)):
        docs.update(_rijks_docs(number, cc0=cc0))
    search_base = "https://data.rijksmuseum.nl/search/collection"
    page2 = f"{search_base}?type=painting&imageAvailable=true&pageToken=abc"

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url.startswith(search_base):
            if request.url.params.get("type") == "print" and "pageToken" not in url:
                return httpx.Response(200, json={"orderedItems": [{"id": "https://id.rijksmuseum.nl/obj1"}]})
            if "pageToken" in url:
                return httpx.Response(
                    200,
                    json={
                        "orderedItems": [{"id": "https://id.rijksmuseum.nl/obj3"}],
                        "next": {"id": page2},  # self-loop must not repeat forever
                    },
                )
            return httpx.Response(
                200,
                json={
                    "orderedItems": [
                        {"id": "https://id.rijksmuseum.nl/obj1"},
                        {"id": "https://id.rijksmuseum.nl/obj2"},
                    ],
                    "next": {"id": page2},
                },
            )
        if url in docs:
            return httpx.Response(200, json=docs[url])
        return httpx.Response(404)

    rec = Recorder(handler)
    works = list(
        BULK_HARVESTERS["rijksmuseum"](
            rec.client(),
            cache_dir=tmp_path,
            types=("painting", "print"),
            entries_per_second=0,
            sleep=NO_SLEEP,
        )
    )
    assert _ids(works) == ["rijks-sk-a-1", "rijks-sk-a-3"]
    assert works[0].image_url == "https://iiif.micr.io/m1/full/1920,/0/default.jpg"
    assert works[0].artist == "Test Painter"
    assert rec.urls().count("https://id.rijksmuseum.nl/obj1") == 1
    search_calls = [r for r in rec.requests if str(r.url).startswith(search_base)]
    assert len(search_calls) == 3  # painting p1, p2 (its self-referencing next stops), print p1


def test_rijksmuseum_bulk_limit_stops_follow_up_requests(tmp_path: Path) -> None:
    docs = {**_rijks_docs(1), **_rijks_docs(3)}

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url.startswith("https://data.rijksmuseum.nl/search/collection"):
            return httpx.Response(
                200,
                json={"orderedItems": [{"id": "https://id.rijksmuseum.nl/obj1"}, {"id": "https://id.rijksmuseum.nl/obj3"}]},
            )
        return httpx.Response(200, json=docs[url]) if url in docs else httpx.Response(404)

    rec = Recorder(handler)
    works = list(
        BULK_HARVESTERS["rijksmuseum"](
            rec.client(), limit=1, cache_dir=tmp_path, entries_per_second=0, sleep=NO_SLEEP
        )
    )
    assert _ids(works) == ["rijks-sk-a-1"]
    assert "https://id.rijksmuseum.nl/obj3" not in rec.urls()


# --------------------------------------------------------------------------- NPS / LOC


def _nps_asset(asset_id: str, title: str, *, public_domain: bool = True) -> dict[str, Any]:
    return {
        "ItemNumber": 1,
        "Asset": {
            "AssetID": asset_id,
            "Title": title,
            "PrimaryType": "image",
            "ConstraintsInformation": {"Constraint": "Public domain" if public_domain else "Copyright John Doe"},
            "PhotoCredit": "NPS Photo",
            "NPSUnits": [{"Name": "Yosemite National Park", "Type": "National Park"}],
        },
    }


def test_nps_bulk_stops_at_page_count_and_dedupes_across_queries(tmp_path: Path) -> None:
    results = {
        ("landscape", 1): [_nps_asset("a1", "Yosemite Landscape"), _nps_asset("a2", "Private", public_domain=False)],
        ("landscape", 2): [_nps_asset("a3", "Valley Landscape")],
        ("river", 1): [_nps_asset("a1", "Yosemite Landscape"), _nps_asset("a4", "Merced River")],
    }
    page_counts = {"landscape": 2, "river": 1}

    def handler(request: httpx.Request) -> httpx.Response:
        params = request.url.params
        query, page = params["Title"], int(params["Page"])
        assert params["PrimaryType"] == "image"
        count = page_counts[query]
        clamped = min(page, count)  # NPGallery clamps out-of-range pages
        return httpx.Response(
            200, json={"Page": clamped, "PageCount": count, "Results": results[(query, clamped)]}
        )

    rec = Recorder(handler)
    works = list(
        BULK_HARVESTERS["nps"](
            rec.client(),
            cache_dir=tmp_path,
            queries=("landscape", "river"),
            requests_per_second=0,
            sleep=NO_SLEEP,
        )
    )
    assert _ids(works) == ["nps-a1", "nps-a3", "nps-a4"]
    assert all(w.license == "Public Domain" for w in works)
    assert [(r.url.params["Title"], r.url.params["Page"]) for r in rec.requests] == [
        ("landscape", "1"),
        ("landscape", "2"),
        ("river", "1"),
    ]


def _loc_item(slug: str, title: str, rights: str = "No known restrictions on publication.") -> dict[str, Any]:
    return {
        "id": f"https://www.loc.gov/pictures/item/{slug}/",
        "title": title,
        "rights": rights,
        "image_url": [
            f"https://tile.loc.gov/{slug}r.jpg",
            f"https://tile.loc.gov/{slug}v.jpg",
        ],
        "creator": ["Highsmith, Carol M., 1946-, photographer"],
        "date": ["2010"],
        "medium": ["1 photograph : digital, tiff file, color."],
        "subject": ["Yosemite National Park (Calif.)"],
    }


def test_loc_bulk_pages_with_sp_and_stops_on_repeat_or_next_null(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        params = request.url.params
        query, page = params["q"], int(params["sp"])
        assert params["fo"] == "json"
        if query == "landscape":
            # page 3 repeats page 2 (LOC-style clamping): must stop without yielding again.
            rows = {1: [_loc_item("1a", "Valley"), _loc_item("1b", "Copyrighted", rights="Copyright held")],
                    2: [_loc_item("2a", "Ridge")]}.get(min(page, 2))
            return httpx.Response(200, json={"results": rows})
        return httpx.Response(
            200, json={"results": [_loc_item("1a", "Valley"), _loc_item("3a", "Lake")], "pages": {"next": None}}
        )

    rec = Recorder(handler)
    works = list(
        BULK_HARVESTERS["loc"](
            rec.client(),
            cache_dir=tmp_path,
            queries=("landscape", "lake"),
            requests_per_second=0,
            sleep=NO_SLEEP,
        )
    )
    assert _ids(works) == ["loc-1a", "loc-2a", "loc-3a"]
    assert works[0].image_url == "https://tile.loc.gov/1av.jpg"
    assert [(r.url.params["q"], r.url.params["sp"]) for r in rec.requests] == [
        ("landscape", "1"),
        ("landscape", "2"),
        ("landscape", "3"),
        ("lake", "1"),
    ]


def test_loc_bulk_raises_on_cloudflare_challenge(tmp_path: Path) -> None:
    rec = Recorder(lambda r: httpx.Response(403, text="<html>Just a moment...</html>"))
    with pytest.raises(httpx.HTTPStatusError):
        list(BULK_HARVESTERS["loc"](rec.client(), cache_dir=tmp_path, sleep=NO_SLEEP))


def test_rijksmuseum_bulk_retries_rate_limited_follow_up_requests(tmp_path: Path) -> None:
    docs = _rijks_docs(1)
    throttled = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url.startswith("https://data.rijksmuseum.nl/search/collection"):
            return httpx.Response(200, json={"orderedItems": [{"id": "https://id.rijksmuseum.nl/obj1"}]})
        if url == "https://id.rijksmuseum.nl/vis1" and throttled["n"] == 0:
            throttled["n"] += 1
            return httpx.Response(429, headers={"Retry-After": "2"})
        return httpx.Response(200, json=docs[url]) if url in docs else httpx.Response(404)

    sleeps: list[float] = []
    works = list(
        BULK_HARVESTERS["rijksmuseum"](
            Recorder(handler).client(),
            cache_dir=tmp_path,
            types=("painting",),
            entries_per_second=0,
            sleep=sleeps.append,
        )
    )
    assert _ids(works) == ["rijks-sk-a-1"]
    assert sleeps == [2.0]
