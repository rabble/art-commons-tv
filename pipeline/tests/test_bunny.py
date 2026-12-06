import hashlib
import json
import os
import stat
from pathlib import Path

import httpx
import pytest

from commons_pipeline.bunny import (
    DEFAULT_CORS_EXTENSIONS,
    BunnyProvisionResult,
    BunnyStorageClient,
    provision_bunny_cdn,
)
from commons_pipeline.cli import _load_dotenv, main as cli_main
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


def test_provision_bunny_cdn_creates_storage_and_cors_pull_zone():
    requests_seen: list[tuple[str, str, dict[str, str], object | None]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8")) if request.content else None
        requests_seen.append((request.method, str(request.url), dict(request.headers), body))

        if request.method == "GET" and request.url.path == "/storagezone":
            return httpx.Response(
                200,
                json=[
                    {
                        "Id": 999,
                        "Name": "art-commons-tv",
                        "Password": "deleted-zone-password",
                        "Region": "NY",
                        "Deleted": True,
                    }
                ],
            )
        if request.method == "POST" and request.url.path == "/storagezone":
            return httpx.Response(
                201,
                json={
                    "Id": 4242,
                    "Name": "art-commons-tv",
                    "Password": "super-secret-storage-password",
                    "Region": "NY",
                },
            )
        if request.method == "GET" and request.url.path == "/pullzone":
            return httpx.Response(200, json=[])
        if request.method == "POST" and request.url.path == "/pullzone":
            return httpx.Response(
                201,
                json={
                    "Id": 8484,
                    "Name": "art-commons-tv",
                    "Hostnames": [{"Value": "art-commons-tv.b-cdn.net"}],
                },
            )
        return httpx.Response(404)

    http_client = httpx.Client(transport=httpx.MockTransport(handler))
    result = provision_bunny_cdn(
        api_key="account-api-key-secret",
        zone_name="art-commons-tv",
        region="ny",
        client=http_client,
    )

    assert isinstance(result, BunnyProvisionResult)
    assert result.storage_zone_name == "art-commons-tv"
    assert result.storage_zone_id == 4242
    assert result.storage_password == "super-secret-storage-password"
    assert result.storage_region == "NY"
    assert result.pull_zone_name == "art-commons-tv"
    assert result.pull_zone_id == 8484
    assert result.cdn_base_url == "https://art-commons-tv.b-cdn.net"
    assert "super-secret-storage-password" not in repr(result)

    assert [(m, u.split("https://api.bunny.net")[1]) for m, u, _, _ in requests_seen] == [
        ("GET", "/storagezone"),
        ("POST", "/storagezone"),
        ("GET", "/pullzone"),
        ("POST", "/pullzone"),
    ]
    for _, _, headers, _ in requests_seen:
        assert headers.get("accesskey") == "account-api-key-secret"
        assert headers.get("content-type") == "application/json"

    assert requests_seen[1][3] == {"Name": "art-commons-tv", "Region": "NY"}
    assert requests_seen[3][3] == {
        "Name": "art-commons-tv",
        "StorageZoneId": 4242,
        "OriginType": 2,
        "EnableAccessControlOriginHeader": True,
        "AccessControlOriginHeaderExtensions": list(DEFAULT_CORS_EXTENSIONS),
    }


def test_provision_bunny_cdn_reuses_existing_zones_idempotently():
    requests_seen: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests_seen.append((request.method, request.url.path))
        if request.method == "GET" and request.url.path == "/storagezone":
            return httpx.Response(
                200,
                json=[
                    {
                        "Id": 7101,
                        "Name": "Art-Commons-TV",
                        "Password": "reused-storage-password",
                        "Region": "DE",
                        "Deleted": False,
                    }
                ],
            )
        if request.method == "GET" and request.url.path == "/pullzone":
            return httpx.Response(
                200,
                json=[
                    {
                        "Id": 9102,
                        "Name": "Art-Commons-CDN",
                        "Hostnames": [{"Value": "cdn.commonsframe.example"}],
                    }
                ],
            )
        pytest.fail(f"Unexpected mutation request: {request.method} {request.url}")

    http_client = httpx.Client(transport=httpx.MockTransport(handler))
    result = provision_bunny_cdn(
        api_key="account-api-key",
        zone_name="art-commons-tv",
        pull_zone_name="art-commons-cdn",
        client=http_client,
    )

    assert requests_seen == [("GET", "/storagezone"), ("GET", "/pullzone")]
    assert result.storage_zone_id == 7101
    assert result.storage_zone_name == "Art-Commons-TV"
    assert result.storage_password == "reused-storage-password"
    assert result.storage_region == "DE"
    assert result.pull_zone_id == 9102
    assert result.pull_zone_name == "Art-Commons-CDN"
    assert result.cdn_base_url == "https://cdn.commonsframe.example"


def test_cli_setup_bunny_write_env_permissions_dotenv_and_no_secret_leak(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("BUNNY_API_KEY", raising=False)
    monkeypatch.delenv("BUNNY_STORAGE_ZONE", raising=False)
    monkeypatch.delenv("BUNNY_STORAGE_ACCESS_KEY", raising=False)
    monkeypatch.delenv("BUNNY_STORAGE_REGION", raising=False)
    monkeypatch.delenv("BUNNY_CDN_BASE_URL", raising=False)
    monkeypatch.delenv("BUNNY_PURGE_API_KEY", raising=False)
    monkeypatch.delenv("COMMONS_CDN_BASE_URL", raising=False)
    monkeypatch.setenv("EXPLICIT_KEEP", "from-shell")

    env_path = tmp_path / ".env"
    env_path.write_text(
        "# Existing config\n"
        "EXPLICIT_KEEP=from-dotenv\n"
        "export RIJKSMUSEUM_API_KEY='rijks-key-123'\n"
        "BUNNY_API_KEY=dotenv-bunny-api-secret\n"
        "BUNNY_STORAGE_ZONE=stale-zone\n",
        encoding="utf-8",
    )

    def fake_provision(
        api_key: str,
        zone_name: str,
        *,
        region: str = "NY",
        pull_zone_name: str = "",
        client: httpx.Client | None = None,
    ) -> BunnyProvisionResult:
        assert api_key == "dotenv-bunny-api-secret"
        assert zone_name == "art-commons-tv"
        assert region == "LA"
        return BunnyProvisionResult(
            storage_zone_name="art-commons-tv",
            storage_zone_id=101,
            storage_password="storage-password-never-print",
            storage_region="LA",
            pull_zone_name="art-commons-tv",
            pull_zone_id=202,
            cdn_base_url="https://art-commons-tv.b-cdn.net",
        )

    monkeypatch.setattr("commons_pipeline.cli.provision_bunny_cdn", fake_provision)

    rc = cli_main(
        [
            "setup-bunny",
            "--name",
            "art-commons-tv",
            "--region",
            "LA",
            "--write-env",
            str(env_path),
        ]
    )
    assert rc == 0

    captured = capsys.readouterr()
    combined_output = captured.out + captured.err
    assert "art-commons-tv" in captured.out
    assert "LA" in captured.out
    assert "https://art-commons-tv.b-cdn.net" in captured.out
    assert "storage-password-never-print" not in combined_output
    assert "dotenv-bunny-api-secret" not in combined_output

    # Explicit shell var must not be overwritten by .env
    assert os.environ["EXPLICIT_KEEP"] == "from-shell"
    assert os.environ["RIJKSMUSEUM_API_KEY"] == "rijks-key-123"

    # File permissions must be strictly 0600
    assert stat.S_IMODE(env_path.stat().st_mode) == 0o600

    env_lines = env_path.read_text(encoding="utf-8").splitlines()
    assert "# Existing config" in env_lines
    assert "EXPLICIT_KEEP=from-dotenv" in env_lines
    assert "export RIJKSMUSEUM_API_KEY='rijks-key-123'" in env_lines
    assert "BUNNY_API_KEY=dotenv-bunny-api-secret" in env_lines
    assert "BUNNY_STORAGE_ZONE=art-commons-tv" in env_lines
    assert "BUNNY_STORAGE_ACCESS_KEY=storage-password-never-print" in env_lines
    assert "BUNNY_STORAGE_REGION=LA" in env_lines
    assert "BUNNY_CDN_BASE_URL=https://art-commons-tv.b-cdn.net" in env_lines
    assert "BUNNY_PURGE_API_KEY=dotenv-bunny-api-secret" in env_lines
    assert "COMMONS_CDN_BASE_URL=https://art-commons-tv.b-cdn.net" in env_lines
    assert "BUNNY_STORAGE_ZONE=stale-zone" not in env_lines


def test_cli_publish_uses_bunny_api_key_fallback_for_purge(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    build_dir = tmp_path / "build"
    build_dir.mkdir()

    seen_kwargs: dict[str, object] = {}

    class DummyUploader:
        def __init__(self, **kwargs):
            seen_kwargs.update(kwargs)

        def __enter__(self):
            return self

        def __exit__(self, *_: object) -> None:
            return None

        def publish_catalog(self, path: Path, version: int = 1, force: bool = False) -> str:
            return "https://art-commons-tv.b-cdn.net/catalog/manifest.json"

    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("BUNNY_PURGE_API_KEY", raising=False)
    monkeypatch.setenv("BUNNY_STORAGE_ZONE", "art-commons-tv")
    monkeypatch.setenv("BUNNY_STORAGE_ACCESS_KEY", "storage-pw")
    monkeypatch.setenv("BUNNY_STORAGE_REGION", "NY")
    monkeypatch.setenv("BUNNY_CDN_BASE_URL", "https://art-commons-tv.b-cdn.net")
    monkeypatch.setenv("BUNNY_API_KEY", "fallback-account-key")
    monkeypatch.setattr("commons_pipeline.cli.BunnyStorageClient", DummyUploader)

    assert cli_main(["publish", "--build-dir", str(build_dir)]) == 0
    assert seen_kwargs["purge_api_key"] == "fallback-account-key"


def test_load_dotenv_does_not_override_existing_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    env_file = tmp_path / ".env"
    env_file.write_text('FOO="from-file"\nBAR=bar-value\n', encoding="utf-8")
    monkeypatch.setenv("FOO", "from-shell")
    monkeypatch.delenv("BAR", raising=False)

    _load_dotenv(env_file)
    assert os.environ["FOO"] == "from-shell"
    assert os.environ["BAR"] == "bar-value"


def test_cli_setup_bunny_requires_api_key(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("BUNNY_API_KEY", raising=False)
    with pytest.raises(SystemExit, match="Bunny API key is required"):
        cli_main(["setup-bunny"])
