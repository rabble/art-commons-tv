import httpx

from commons_pipeline.cli import main as cli_main
from commons_pipeline.curate import is_wall_worthy
from commons_pipeline.sources import DEFAULT_USER_AGENT, fetch_all_sources
from commons_pipeline.sources.artic import fetch_artic
from commons_pipeline.sources.cleveland import fetch_cleveland
from commons_pipeline.sources.loc_nps import fetch_loc, fetch_nps
from commons_pipeline.sources.met import fetch_met
from commons_pipeline.sources.nga import _is_open_access, fetch_nga, normalize_nga_record
from commons_pipeline.sources.rijksmuseum import fetch_rijksmuseum, normalize_rijksmuseum_item


def test_sources_normalize_api_payloads():
    captured_headers: list[str] = []

    # 1. Cleveland Museum of Art
    def cma_handler(request: httpx.Request) -> httpx.Response:
        captured_headers.append(request.headers.get("User-Agent", ""))
        return httpx.Response(
            200,
            json={
                "data": [
                    {
                        "id": 122351,
                        "share_license_status": "CC0",
                        "title": "The Burning of the Houses of Lords and Commons",
                        "creation_date": "1835",
                        "creators": [{"description": "Joseph Mallord William Turner (British, 1775–1851)"}],
                        "technique": "Oil on canvas",
                        "department": "European Painting and Sculpture",
                        "type": "Painting",
                        "url": "https://clevelandart.org/art/1942.647",
                        "creditline": "Bequest of John L. Severance",
                        "images": {
                            "print": {
                                "url": "https://openaccess-cdn.clevelandart.org/1942.647/1942.647_print.jpg",
                                "width": "3400",
                                "height": "2525",
                            },
                            "web": {
                                "url": "https://openaccess-cdn.clevelandart.org/1942.647/1942.647_web.jpg",
                                "width": "1200",
                                "height": "891",
                            },
                        },
                    },
                    {
                        "id": 999999,
                        "share_license_status": "Restricted",
                        "title": "Restricted Work",
                        "url": "https://clevelandart.org/art/999999",
                        "images": {
                            "print": {
                                "url": "https://openaccess-cdn.clevelandart.org/999999/print.jpg",
                                "width": "2400",
                                "height": "1800",
                            }
                        },
                    },
                ]
            },
        )

    cma_works = fetch_cleveland(limit=10, client=httpx.Client(transport=httpx.MockTransport(cma_handler)))
    assert len(cma_works) == 1
    assert cma_works[0].id == "cma-122351"
    assert cma_works[0].institution_slug == "cma"
    assert cma_works[0].license == "CC0 1.0"
    assert cma_works[0].width == 3400
    assert cma_works[0].height == 2525
    assert cma_works[0].artist == "Joseph Mallord William Turner"
    assert cma_works[0].raw_location is None

    # 2. Art Institute of Chicago (IIIF URL construction)
    def aic_handler(request: httpx.Request) -> httpx.Response:
        captured_headers.append(request.headers.get("User-Agent", ""))
        return httpx.Response(
            200,
            json={
                "config": {"iiif_url": "https://www.artic.edu/iiif/2"},
                "data": [
                    {
                        "id": 27992,
                        "title": "A Sunday on La Grande Jatte — 1884",
                        "artist_title": "Georges Seurat",
                        "date_display": "1884–1886",
                        "medium_display": "Oil on canvas",
                        "artwork_type_title": "Painting",
                        "department_title": "Painting and Sculpture of Europe",
                        "place_of_origin": "Paris, France",
                        "credit_line": "Helen Birch Bartlett Memorial Collection",
                        "is_public_domain": True,
                        "image_id": "2d484387-2509-5e8e-2c43-22f9981972eb",
                        "thumbnail": {"width": 3000, "height": 1997},
                        "subject_titles": ["parks", "Seine", "Paris"],
                    },
                    {
                        "id": 11111,
                        "title": "Protected Modern Work",
                        "is_public_domain": False,
                        "image_id": "abc-123",
                        "thumbnail": {"width": 3000, "height": 2000},
                    },
                ],
            },
        )

    aic_works = fetch_artic(limit=10, client=httpx.Client(transport=httpx.MockTransport(aic_handler)))
    assert len(aic_works) == 1
    assert aic_works[0].id == "aic-27992"
    assert aic_works[0].institution_slug == "aic"
    assert aic_works[0].license == "CC0 1.0"
    assert aic_works[0].image_url == "https://www.artic.edu/iiif/2/2d484387-2509-5e8e-2c43-22f9981972eb/full/1686,/0/default.jpg"
    assert aic_works[0].thumb_url == "https://www.artic.edu/iiif/2/2d484387-2509-5e8e-2c43-22f9981972eb/full/480,/0/default.jpg"
    assert aic_works[0].width == 3000
    assert aic_works[0].raw_location == "Paris, France"

    # 3. The Met
    def met_handler(request: httpx.Request) -> httpx.Response:
        captured_headers.append(request.headers.get("User-Agent", ""))
        path = request.url.path
        if path.endswith("/search"):
            return httpx.Response(200, json={"total": 2, "objectIDs": [436535, 999998]})
        if path.endswith("/objects/436535"):
            return httpx.Response(
                200,
                json={
                    "objectID": 436535,
                    "isPublicDomain": True,
                    "title": "Wheat Field with Cypresses",
                    "artistDisplayName": "Vincent van Gogh",
                    "objectDate": "1889",
                    "medium": "Oil on canvas",
                    "classification": "Paintings",
                    "department": "European Paintings",
                    "creditLine": "Purchase, The Annenberg Foundation Gift, 1993",
                    "objectURL": "https://www.metmuseum.org/art/collection/search/436535",
                    "primaryImage": "https://images.metmuseum.org/CRDImages/ep/original/DP-42549-001.jpg",
                    "primaryImageSmall": "https://images.metmuseum.org/CRDImages/ep/web-large/DP-42549-001.jpg",
                    "city": "Saint-Rémy-de-Provence",
                    "country": "France",
                    "tags": [{"term": "Landscapes"}, {"term": "Cypresses"}],
                },
            )
        return httpx.Response(
            200,
            json={
                "objectID": 999998,
                "isPublicDomain": False,
                "title": "Copyrighted Work",
                "primaryImage": "https://images.metmuseum.org/CRDImages/ma/original/test.jpg",
                "objectURL": "https://www.metmuseum.org/art/collection/search/999998",
            },
        )

    met_works = fetch_met(
        query="landscape",
        limit=10,
        rate_limit_delay=0.0,
        client=httpx.Client(transport=httpx.MockTransport(met_handler)),
    )
    assert len(met_works) == 1
    assert met_works[0].id == "met-436535"
    assert met_works[0].institution_slug == "met"
    assert met_works[0].license == "CC0 1.0"
    assert met_works[0].raw_location == "Saint-Rémy-de-Provence, France"

    # 4. National Gallery of Art
    def nga_handler(request: httpx.Request) -> httpx.Response:
        captured_headers.append(request.headers.get("User-Agent", ""))
        return httpx.Response(
            200,
            json={
                "records": [
                    {
                        "objectid": 166428,
                        "title": "Mount Corcoran",
                        "attribution": "Albert Bierstadt",
                        "displaydate": "c. 1876–1877",
                        "medium": "Oil on canvas",
                        "classification": "Painting",
                        "creditline": "Corcoran Collection",
                        "uuid": "b5657933-52bc-4bfa-9bb9-12ea235e7198",
                        "width": 3200,
                        "height": 2010,
                        "openaccess": 1,
                        "depicted_location": "Sierra Nevada, California",
                    },
                    {
                        "objectid": 166429,
                        "title": "Non Open Access Work",
                        "uuid": "00000000-0000-0000-0000-000000000000",
                        "openaccess": 0,
                    },
                ]
            },
        )

    nga_works = fetch_nga(limit=10, client=httpx.Client(transport=httpx.MockTransport(nga_handler)))
    assert len(nga_works) == 1
    assert nga_works[0].id == "nga-166428"
    assert nga_works[0].institution_slug == "nga"
    assert nga_works[0].image_url == "https://api.nga.gov/iiif/b5657933-52bc-4bfa-9bb9-12ea235e7198/full/!3840,3840/0/default.jpg"
    assert nga_works[0].thumb_url == "https://api.nga.gov/iiif/b5657933-52bc-4bfa-9bb9-12ea235e7198/full/!480,480/0/default.jpg"

    # 5. Rijksmuseum
    def rijks_handler(request: httpx.Request) -> httpx.Response:
        captured_headers.append(request.headers.get("User-Agent", ""))
        return httpx.Response(
            200,
            json={
                "artObjects": [
                    {
                        "objectNumber": "SK-A-2344",
                        "title": "The Milkmaid",
                        "principalOrFirstMaker": "Johannes Vermeer",
                        "dating": {"presentingDate": "c. 1660"},
                        "medium": "Oil on canvas",
                        "hasImage": True,
                        "permitDownload": True,
                        "iiifId": "QkOGy",
                        "webImage": {
                            "url": "https://iiif.micr.io/QkOGy/full/1920,/0/default.jpg",
                            "width": 2500,
                            "height": 2784,
                        },
                        "links": {"web": "https://www.rijksmuseum.nl/en/collection/SK-A-2344"},
                        "productionPlaces": ["Delft"],
                    },
                    {
                        "objectNumber": "SK-X-9999",
                        "title": "Loan Restricted Work",
                        "hasImage": True,
                        "permitDownload": False,
                        "webImage": {"url": "https://example.com/nope.jpg", "width": 2000, "height": 2000},
                    },
                    {
                        "objectNumber": "SK-X-8888",
                        "title": "Non-CC0 Licensed Work",
                        "rights": "CC BY-NC",
                        "hasImage": True,
                        "permitDownload": True,
                        "webImage": {"url": "https://iiif.micr.io/Nope/full/1920,/0/default.jpg", "width": 2000, "height": 2000},
                    },
                    {
                        "objectNumber": "SK-X-7777",
                        "title": "All Rights Reserved Work",
                        "rights": "All rights reserved",
                        "hasImage": True,
                        "permitDownload": True,
                        "webImage": {"url": "https://iiif.micr.io/Nope2/full/1920,/0/default.jpg", "width": 2000, "height": 2000},
                    },
                ]
            },
        )

    rijks_works = fetch_rijksmuseum(limit=10, client=httpx.Client(transport=httpx.MockTransport(rijks_handler)))
    assert len(rijks_works) == 1
    assert rijks_works[0].id == "rijks-sk-a-2344"
    assert rijks_works[0].institution_slug == "rijksmuseum"
    assert rijks_works[0].license == "CC0 1.0"
    assert rijks_works[0].image_url == "https://iiif.micr.io/QkOGy/full/3840,/0/default.jpg"

    # Missing objectTypes must NOT fabricate "Painting" / allow 3D artifacts past is_wall_worthy
    untyped_vase = normalize_rijksmuseum_item(
        {
            "objectNumber": "BK-1955-100",
            "title": "Delftware Porcelain Vase",
            "hasImage": True,
            "permitDownload": True,
            "webImage": {
                "url": "https://iiif.micr.io/Vase1/full/1920,/0/default.jpg",
                "width": 2400,
                "height": 2400,
            },
        }
    )
    assert untyped_vase is not None
    assert untyped_vase.object_type == ""
    assert untyped_vase.medium == ""
    assert is_wall_worthy(untyped_vase) is False

    # 6. Library of Congress & National Park Service (strictly skipping non-PD contributor items)
    def loc_handler(request: httpx.Request) -> httpx.Response:
        captured_headers.append(request.headers.get("User-Agent", ""))
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "id": "https://www.loc.gov/pictures/item/2010630909/",
                        "title": "Glacier National Park, Montana",
                        "contributor": ["Highsmith, Carol M., 1946-, photographer"],
                        "date": "2009",
                        "medium": ["1 photograph : digital, TIFF file, color."],
                        "rights": ["No known restrictions on publication."],
                        "image_url": [
                            "https://tile.loc.gov/storage-services/service/pnp/highsm/04900/04929r.jpg",
                            "https://tile.loc.gov/storage-services/service/pnp/highsm/04900/04929v.jpg",
                        ],
                        "subject": ["Glacier National Park (Mont.)", "National parks"],
                        "location": ["Montana"],
                    },
                    {
                        "id": "https://www.loc.gov/pictures/item/2020000001/",
                        "title": "Restricted Contributor Print",
                        "rights": ["Publication may be restricted. Copyright claimant asserts rights."],
                        "image_url": ["https://tile.loc.gov/storage-services/service/pnp/restricted/00001v.jpg"],
                    },
                    {
                        "id": "https://www.loc.gov/pictures/item/2020000002/",
                        "title": "Donor Restricted PD Print",
                        "rights": ["Public domain; donor restrictions apply."],
                        "image_url": ["https://tile.loc.gov/storage-services/service/pnp/restricted/00002v.jpg"],
                    },
                    {
                        "id": "https://www.loc.gov/pictures/item/2020000003/",
                        "title": "Mixed Restriction Statement Print",
                        "rights": ["No known restrictions; donor restrictions apply."],
                        "image_url": ["https://tile.loc.gov/storage-services/service/pnp/restricted/00003v.jpg"],
                    },
                ]
            },
        )

    loc_works = fetch_loc(limit=10, client=httpx.Client(transport=httpx.MockTransport(loc_handler)))
    assert len(loc_works) == 1
    assert loc_works[0].institution_slug == "loc"
    assert loc_works[0].license == "Public Domain"
    assert loc_works[0].image_url.endswith("04929v.jpg")

    def nps_handler(request: httpx.Request) -> httpx.Response:
        captured_headers.append(request.headers.get("User-Agent", ""))
        return httpx.Response(
            200,
            json={
                "items": [
                    {
                        "guid": "0d079688-1dd8-b71b-0bc1-d83277ca6793",
                        "title": "Milky Way over Crater Lake",
                        "creator": "Jeremy M. White",
                        "credit": "National Park Service, Natural Sounds and Night Skies Division",
                        "date": "2018",
                        "license": "Public Domain",
                        "rights": "Public Domain - U.S. Government Work",
                        "parkName": "Crater Lake National Park, Oregon",
                        "width": 5965,
                        "height": 2540,
                    },
                    {
                        "guid": "11111111-1111-1111-1111-111111111111",
                        "title": "Volunteer Photo Under CC BY-NC",
                        "creator": "External Contributor",
                        "license": "CC BY-NC 4.0",
                        "rights": "© External Contributor, All Rights Reserved unless licensed",
                        "parkName": "Yosemite National Park",
                        "width": 4000,
                        "height": 3000,
                    },
                    {
                        "guid": "22222222-2222-2222-2222-222222222222",
                        "title": "Ambiguous Unverified Asset",
                        "creator": "Unknown Volunteer",
                        "license": "",
                        "rights": "Permission required from photographer",
                        "parkName": "Zion National Park",
                        "width": 4000,
                        "height": 3000,
                    },
                ]
            },
        )

    nps_works = fetch_nps(limit=10, client=httpx.Client(transport=httpx.MockTransport(nps_handler)))
    assert len(nps_works) == 1
    assert nps_works[0].institution_slug == "nps"
    assert nps_works[0].license == "Public Domain"
    assert "0d079688-1dd8-b71b-0bc1-d83277ca6793" in nps_works[0].image_url

    assert captured_headers
    assert all(ua == DEFAULT_USER_AGENT for ua in captured_headers)


def test_rijksmuseum_api_key_wiring(monkeypatch, tmp_path):
    seen_keys: list[str | None] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_keys.append(request.url.params.get("key"))
        return httpx.Response(200, json={"artObjects": []})

    mock_client = httpx.Client(transport=httpx.MockTransport(handler))
    monkeypatch.setenv("RIJKSMUSEUM_API_KEY", "env-rijks-secret")

    fetch_all_sources(sources=["rijksmuseum"], client=mock_client)
    assert seen_keys == ["env-rijks-secret"]

    seen_keys.clear()
    monkeypatch.setattr("commons_pipeline.cli.fetch_all_sources", lambda **kwargs: seen_keys.append(kwargs.get("rijksmuseum_api_key")) or [])
    out_path = tmp_path / "raw.json"
    assert cli_main(["fetch", "--source", "rijksmuseum", "--out", str(out_path)]) == 0
    assert seen_keys == ["env-rijks-secret"]

    seen_keys.clear()
    assert cli_main(["fetch", "--source", "rijksmuseum", "--rijksmuseum-api-key", "cli-key", "--out", str(out_path)]) == 0
    assert seen_keys == ["cli-key"]


def test_nga_string_openaccess_false_overrides_license():
    for denied in ("0", "false", "no", " False ", "NO"):
        assert (
            _is_open_access({"openaccess": denied, "license": "CC0 1.0"}) is False
        )
        assert (
            normalize_nga_record(
                {
                    "objectid": 999001,
                    "uuid": "11111111-1111-1111-1111-111111111111",
                    "title": "Restricted Even With CC0 Tag",
                    "openaccess": denied,
                    "license": "CC0 1.0",
                }
            )
            is None
        )
    assert _is_open_access({"openaccess": "1", "license": ""}) is True
    assert _is_open_access({"openaccess": "true", "license": ""}) is True
    assert _is_open_access({"openaccess": "yes", "license": ""}) is True
    assert _is_open_access({"license": "CC0 1.0"}) is True


def test_met_handles_404_objects_and_nps_asset_wrapper():
    def met_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/v1.1/search"):
            return httpx.Response(200, json={"total": 2, "objectIDs": [404404, 436528]})
        if request.url.path.endswith("/objects/404404"):
            return httpx.Response(404, json={"message": "ObjectID not found"})
        if request.url.path.endswith("/objects/436528"):
            return httpx.Response(
                200,
                json={
                    "objectID": 436528,
                    "isPublicDomain": True,
                    "title": "Irises",
                    "artistDisplayName": "Vincent van Gogh",
                    "objectDate": "1890",
                    "medium": "Oil on canvas",
                    "classification": "Paintings",
                    "objectURL": "https://www.metmuseum.org/art/collection/search/436528",
                    "primaryImage": "https://images.metmuseum.org/CRDImages/ep/original/DP346474.jpg",
                },
            )
        return httpx.Response(404)

    met_works = fetch_met(
        query="irises",
        limit=5,
        rate_limit_delay=0.0,
        client=httpx.Client(transport=httpx.MockTransport(met_handler)),
    )
    assert [w.id for w in met_works] == ["met-436528"]

    def nps_asset_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "Results": [
                    {
                        "ItemNumber": 1,
                        "Asset": {
                            "AssetID": "3f023fa8-8fd5-4ccc-ad29-8bef9870cd15",
                            "Title": "Winter Evening in Yosemite Valley",
                            "PrimaryType": "image",
                            "PhotoCredit": "NPS Photographer",
                            "ImageCreateDate": {"Text": "2020/01/15"},
                            "ConstraintsInformation": {
                                "Constraint": "Public domain",
                                "Explanation": "however please use copyright statement.",
                            },
                            "Copyright": "This digital asset is in the public domain.",
                            "NPSUnits": [{"Name": "Yosemite National Park", "Type": "National Park"}],
                            "Keywords": ["winter", "yosemite"],
                        },
                    },
                    {
                        "ItemNumber": 2,
                        "Asset": {
                            "AssetID": "d35bfad0-be22-4619-b304-539f0ec9855f",
                            "Title": "Restricted Cabins",
                            "PrimaryType": "image",
                            "ConstraintsInformation": {
                                "Constraint": "Restrictions apply on use and/or reproduction (Copyrighted material)",
                            },
                        },
                    },
                ]
            },
        )

    nps_works = fetch_nps(
        query="Yosemite",
        limit=5,
        client=httpx.Client(transport=httpx.MockTransport(nps_asset_handler)),
    )
    assert len(nps_works) == 1
    assert nps_works[0].id == "nps-3f023fa8-8fd5-4ccc-ad29-8bef9870cd15"
    assert nps_works[0].raw_location == "Yosemite National Park"
    assert nps_works[0].year == "2020"


def test_rijksmuseum_410_falls_back_to_linked_art():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "www.rijksmuseum.nl":
            return httpx.Response(410, json={"message": "Retired"})
        if request.url.host == "data.rijksmuseum.nl" and request.url.path == "/search/collection":
            return httpx.Response(
                200,
                json={"orderedItems": [{"id": "https://id.rijksmuseum.nl/200100988"}]},
            )
        if str(request.url) == "https://id.rijksmuseum.nl/200100988":
            return httpx.Response(
                200,
                json={
                    "identified_by": [
                        {
                            "type": "Identifier",
                            "classified_as": [{"id": "https://id.rijksmuseum.nl/22015218"}],
                            "content": "SK-A-1935",
                        },
                        {
                            "type": "Name",
                            "content": "Landscape with a Stone Bridge",
                            "language": [{"id": "http://vocab.getty.edu/aat/300388277"}],
                        },
                    ],
                    "classified_as": [{"notation": [{"@language": "en", "@value": "painting"}]}],
                    "produced_by": {
                        "timespan": {"identified_by": [{"content": "c. 1638"}]},
                        "part": [
                            {
                                "carried_out_by": [
                                    {"notation": [{"@language": "en", "@value": "Rembrandt van Rijn"}]}
                                ]
                            }
                        ],
                    },
                    "shows": [{"id": "https://id.rijksmuseum.nl/202100988"}],
                },
            )
        if str(request.url) == "https://id.rijksmuseum.nl/202100988":
            return httpx.Response(
                200,
                json={
                    "subject_of": [
                        {
                            "subject_to": [
                                {
                                    "classified_as": [
                                        {"id": "https://creativecommons.org/publicdomain/zero/1.0/"}
                                    ]
                                }
                            ]
                        }
                    ],
                    "digitally_shown_by": [{"id": "https://id.rijksmuseum.nl/500"}],
                },
            )
        if str(request.url) == "https://id.rijksmuseum.nl/500":
            return httpx.Response(
                200,
                json={
                    "access_point": [{"id": "https://iiif.micr.io/hodeb/full/max/0/default.jpg"}]
                },
            )
        return httpx.Response(404)

    works = fetch_rijksmuseum(
        query="landscape",
        limit=5,
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    assert len(works) == 1
    assert works[0].id == "rijks-sk-a-1935"
    assert works[0].artist == "Rembrandt van Rijn"
    assert works[0].license == "CC0 1.0"
    assert works[0].image_url == "https://iiif.micr.io/hodeb/full/3840,/0/default.jpg"
    assert works[0].thumb_url == "https://iiif.micr.io/hodeb/full/480,/0/default.jpg"
