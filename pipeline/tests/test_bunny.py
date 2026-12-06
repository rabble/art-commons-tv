import hashlib
import json
from pathlib import Path

import httpx
import pytest

from commons_pipeline.bunny import BunnyStorageClient
from commons_pipeline.models import CatalogFile, CatalogManifest, CuratedArtwork, DepictedLocation


def test_bunny_uploader_sends_access_key_and_writes_manifest(tmp_path: Path):
    build_dir = tmp_path / "build"
    art_dir = build_dir / "art" / "aic-77333"
    catalog_dir = build_dir / "catalog"
    art_dir.mkdir(parents=True)
    catalog_dir.mkdir(parents=True)

    display_file = art_dir / "display.webp"
    thumb_file = art_dir / "thumb.webp"
    display_file.write_bytes(b"RIFF....WEBPDISPLAY")
    thumb_file.write_bytes(b"RIFF....WEBPTHUMB")

    catalog = CatalogFile(
        version=1,
        generated_at="2026-12-05T00:00:00Z",
        artworks=[
            CuratedArtwork(
                id="aic-77333",
                title="Under the Wave off Kanagawa",
                artist="Katsushika Hokusai",
                year="1830–1833",
                medium="Color woodblock print",
                source_institution="Art Institute of Chicago",
                institution_slug="aic",
                license="CC0 1.0",
                attribution_text="Hokusai, The Great Wave. Art Institute of Chicago, CC0.",
                source_url="https://www.artic.edu/artworks/77333",
                categories=["ukiyo_e", "seascapes"],
                tags=["ukiyo-e", "wave"],
                aspect_class="standard",
                width=1920,
                height=1327,
                dominant_hex="#989687",
                mood="warm",
                depicted_location=DepictedLocation(
                    en="Sagami Bay and Mount Fuji, Japan",
                    ko="일본 사가미만과 후지산",
                ),
                image_url="https://commons.b-cdn.net/art/aic-77333/display.webp",
                thumb_url="https://commons.b-cdn.net/art/aic-77333/thumb.webp",
            )
        ],
    )
    catalog_path = catalog_dir / "artworks-v1.json"
    catalog_bytes = json.dumps(
        catalog.model_dump(mode="json"),
        ensure_ascii=False,
        indent=2,
    ).encode("utf-8")
    catalog_path.write_bytes(catalog_bytes)
    expected_catalog_sha = hashlib.sha256(catalog_bytes).hexdigest()

    requests_seen: list[tuple[str, str, dict[str, str], bytes]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests_seen.append((request.method, str(request.url), dict(request.headers), request.content))
        return httpx.Response(201, text="Created")

    http_client = httpx.Client(transport=httpx.MockTransport(handler))
    uploader = BunnyStorageClient(
        zone="commons-frame",
        access_key="secret-bunny-key",
        region="ny",
        cdn_base_url="https://commons.b-cdn.net",
        client=http_client,
    )

    manifest_url = uploader.publish_catalog(build_dir, version=1)
    assert manifest_url == "https://commons.b-cdn.net/catalog/manifest.json"

    put_urls = [url for method, url, _, _ in requests_seen if method == "PUT"]
    assert put_urls == [
        "https://ny.storage.bunnycdn.com/commons-frame/art/aic-77333/display.webp",
        "https://ny.storage.bunnycdn.com/commons-frame/art/aic-77333/thumb.webp",
        "https://ny.storage.bunnycdn.com/commons-frame/catalog/artworks-v1.json",
        "https://ny.storage.bunnycdn.com/commons-frame/catalog/manifest.json",
    ]
    for _, _, headers, _ in requests_seen:
        assert headers.get("accesskey") == "secret-bunny-key"

    manifest_data = json.loads((catalog_dir / "manifest.json").read_text(encoding="utf-8"))
    manifest = CatalogManifest.model_validate(manifest_data)
    assert manifest.version == 1
    assert manifest.catalog_url == "https://commons.b-cdn.net/catalog/artworks-v1.json"
    assert manifest.artwork_count == 1
    assert manifest.sha256 == expected_catalog_sha

    no_sha_manifest = CatalogManifest(
        version=1,
        catalog_url="https://commons.b-cdn.net/catalog/artworks-v1.json",
        generated_at="2026-12-05T00:00:00Z",
        artwork_count=1,
    ).model_dump(mode="json")
    assert "sha256" not in no_sha_manifest

    # Second publish with identical build outputs must skip all uploads via SHA-256 manifest
    requests_seen.clear()
    uploader.publish_catalog(build_dir, version=1)
    assert requests_seen == []

    # Mutating one artwork image triggers upload ONLY for that changed file
    display_file.write_bytes(b"RIFF....WEBPDISPLAY_V2")
    uploader.publish_catalog(build_dir, version=1)
    assert [url for method, url, _, _ in requests_seen if method == "PUT"] == [
        "https://ny.storage.bunnycdn.com/commons-frame/art/aic-77333/display.webp",
    ]

    # Purge URL sends POST to Bunny CDN purge endpoint
    requests_seen.clear()
    uploader.purge_url("https://commons.b-cdn.net/catalog/manifest.json", api_key="purge-account-key")
    assert len(requests_seen) == 1
    method, url, headers, _ = requests_seen[0]
    assert method == "POST"
    assert url.startswith("https://api.bunny.net/purge")
    assert "commons.b-cdn.net" in url
    assert headers.get("accesskey") == "purge-account-key"

    # purge_url must raise ValueError instead of falling back to storage access_key
    with pytest.raises(ValueError, match="purge"):
        uploader.purge_url("https://commons.b-cdn.net/catalog/manifest.json")
