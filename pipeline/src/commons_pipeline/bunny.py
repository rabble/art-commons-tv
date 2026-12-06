"""Bunny Storage HTTP uploader, SHA-256 idempotency manifest, and CDN purge client."""

from __future__ import annotations

import hashlib
import json
import mimetypes
from pathlib import Path

import httpx
from pydantic import BaseModel, ConfigDict, Field

from commons_pipeline.curate import DEFAULT_USER_AGENT
from commons_pipeline.models import CatalogFile, CatalogManifest, utc_now_iso

BUNNY_ACCOUNT_API_BASE = "https://api.bunny.net"
DEFAULT_CORS_EXTENSIONS: tuple[str, ...] = ("json", "webp", "jpg", "jpeg", "png", "html")

_MIME_OVERRIDES = {
    ".webp": "image/webp",
    ".json": "application/json",
    ".html": "text/html; charset=utf-8",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
}


class BunnyProvisionResult(BaseModel):
    """Result from provisioning or reusing a Bunny Storage Zone and Pull Zone."""

    model_config = ConfigDict(extra="forbid")

    storage_zone_name: str = Field(min_length=1)
    storage_zone_id: int = Field(ge=1)
    storage_password: str = Field(min_length=1, repr=False)
    storage_region: str = Field(min_length=1)
    pull_zone_name: str = Field(min_length=1)
    pull_zone_id: int = Field(ge=1)
    cdn_base_url: str = Field(pattern=r"^https://")


def _extract_zone_list(payload: object) -> list[dict]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        items = payload.get("Items")
        if isinstance(items, list):
            return [item for item in items if isinstance(item, dict)]
    return []


def _extract_cdn_base_url(pull_data: dict, fallback_name: str) -> str:
    hostnames = pull_data.get("Hostnames") or []
    for entry in hostnames:
        if isinstance(entry, dict):
            value = str(entry.get("Value") or "").strip()
        elif isinstance(entry, str):
            value = entry.strip()
        else:
            value = ""
        if value:
            if value.startswith("https://"):
                return value.rstrip("/")
            if value.startswith("http://"):
                return ("https://" + value[len("http://"):]).rstrip("/")
            return f"https://{value.rstrip('/')}"
    return f"https://{fallback_name}.b-cdn.net"


def provision_bunny_cdn(
    api_key: str,
    zone_name: str,
    *,
    region: str = "NY",
    pull_zone_name: str = "",
    client: httpx.Client | None = None,
) -> BunnyProvisionResult:
    """Provision or reuse a Bunny Storage Zone and CORS-enabled Pull Zone via Account API."""
    cleaned_key = api_key.strip()
    if not cleaned_key:
        raise ValueError("Bunny account API key is required")

    cleaned_zone = zone_name.strip()
    if not cleaned_zone:
        raise ValueError("Bunny storage zone name is required")

    cleaned_region = region.strip().upper() or "NY"
    cleaned_pull = pull_zone_name.strip() or cleaned_zone

    headers = {
        "AccessKey": cleaned_key,
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": DEFAULT_USER_AGENT,
    }

    owns_client = client is None
    http = client or httpx.Client(
        headers={"User-Agent": DEFAULT_USER_AGENT},
        timeout=30.0,
    )
    try:
        sz_list_resp = http.get(f"{BUNNY_ACCOUNT_API_BASE}/storagezone", headers=headers)
        sz_list_resp.raise_for_status()
        sz_list = _extract_zone_list(sz_list_resp.json())

        storage_data = next(
            (
                item
                for item in sz_list
                if not item.get("Deleted", False)
                and str(item.get("Name") or "").strip().lower() == cleaned_zone.lower()
            ),
            None,
        )
        if storage_data is None:
            sz_create_resp = http.post(
                f"{BUNNY_ACCOUNT_API_BASE}/storagezone",
                headers=headers,
                json={"Name": cleaned_zone, "Region": cleaned_region},
            )
            sz_create_resp.raise_for_status()
            storage_data = sz_create_resp.json()
            if not isinstance(storage_data, dict):
                raise ValueError("Unexpected Bunny storagezone creation response")

        storage_zone_id = int(storage_data["Id"])
        storage_zone_actual_name = str(storage_data.get("Name") or cleaned_zone).strip()
        storage_password = str(storage_data.get("Password") or "").strip()
        storage_region = str(storage_data.get("Region") or cleaned_region).strip() or cleaned_region
        if not storage_password:
            raise ValueError(
                f"Bunny storage zone {storage_zone_actual_name!r} did not include a Password"
            )

        pz_list_resp = http.get(f"{BUNNY_ACCOUNT_API_BASE}/pullzone", headers=headers)
        pz_list_resp.raise_for_status()
        pz_list = _extract_zone_list(pz_list_resp.json())

        pull_data = next(
            (
                item
                for item in pz_list
                if str(item.get("Name") or "").strip().lower() == cleaned_pull.lower()
            ),
            None,
        )
        if pull_data is None:
            pz_create_resp = http.post(
                f"{BUNNY_ACCOUNT_API_BASE}/pullzone",
                headers=headers,
                json={
                    "Name": cleaned_pull,
                    "StorageZoneId": storage_zone_id,
                    "OriginType": 2,
                    "EnableAccessControlOriginHeader": True,
                    "AccessControlOriginHeaderExtensions": list(DEFAULT_CORS_EXTENSIONS),
                },
            )
            pz_create_resp.raise_for_status()
            pull_data = pz_create_resp.json()
            if not isinstance(pull_data, dict):
                raise ValueError("Unexpected Bunny pullzone creation response")

        pull_zone_id = int(pull_data["Id"])
        pull_zone_actual_name = str(pull_data.get("Name") or cleaned_pull).strip()
        cdn_base_url = _extract_cdn_base_url(pull_data, pull_zone_actual_name)

        return BunnyProvisionResult(
            storage_zone_name=storage_zone_actual_name,
            storage_zone_id=storage_zone_id,
            storage_password=storage_password,
            storage_region=storage_region,
            pull_zone_name=pull_zone_actual_name,
            pull_zone_id=pull_zone_id,
            cdn_base_url=cdn_base_url,
        )
    finally:
        if owns_client:
            http.close()


class BunnyStorageClient:
    """Client for uploading static WebP assets and catalog JSON to Bunny Storage + CDN."""

    def __init__(
        self,
        zone: str,
        access_key: str,
        region: str = "",
        cdn_base_url: str = "",
        *,
        client: httpx.Client | None = None,
        manifest_cache_path: Path | None = None,
        purge_api_key: str = "",
    ) -> None:
        if not zone.strip():
            raise ValueError("Bunny Storage zone is required")
        if not access_key.strip():
            raise ValueError("Bunny Storage access_key is required")

        self.zone = zone.strip()
        self.access_key = access_key.strip()
        self.region = region.strip().lower()
        self.cdn_base_url = (cdn_base_url.strip() or f"https://{self.zone}.b-cdn.net").rstrip("/")
        self.purge_api_key = purge_api_key.strip()
        self._owns_client = client is None
        self._client = client or httpx.Client(
            headers={"User-Agent": DEFAULT_USER_AGENT},
            timeout=60.0,
        )
        self._cache_path = manifest_cache_path
        self._uploaded_hashes: dict[str, str] = {}
        if self._cache_path is not None and self._cache_path.exists():
            self._load_hash_cache(self._cache_path)

    def close(self) -> None:
        """Close the underlying HTTP client when owned by this instance."""
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> BunnyStorageClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    @property
    def storage_host(self) -> str:
        """Return the regional or primary Bunny Storage hostname."""
        if self.region and self.region not in {"de", "fs"}:
            return f"{self.region}.storage.bunnycdn.com"
        return "storage.bunnycdn.com"

    def _load_hash_cache(self, path: Path) -> None:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                self._uploaded_hashes = {
                    str(k): str(v) for k, v in data.items() if isinstance(k, str) and isinstance(v, str)
                }
        except (OSError, ValueError):
            self._uploaded_hashes = {}

    def _save_hash_cache(self) -> None:
        if self._cache_path is None:
            return
        self._cache_path.parent.mkdir(parents=True, exist_ok=True)
        self._cache_path.write_text(
            json.dumps(self._uploaded_hashes, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

    def _content_type(self, local_path: Path) -> str:
        ext = local_path.suffix.lower()
        if ext in _MIME_OVERRIDES:
            return _MIME_OVERRIDES[ext]
        guessed, _ = mimetypes.guess_type(local_path.name)
        return guessed or "application/octet-stream"

    def upload_file(self, local_path: Path, remote_path: str, *, force: bool = False) -> bool:
        """Upload one local file to Bunny Storage unless its SHA-256 already matches."""
        remote_key = remote_path.lstrip("/")
        data = local_path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()

        if not force and self._uploaded_hashes.get(remote_key) == digest:
            return False

        url = f"https://{self.storage_host}/{self.zone}/{remote_key}"
        response = self._client.put(
            url,
            content=data,
            headers={
                "AccessKey": self.access_key,
                "Content-Type": self._content_type(local_path),
                "User-Agent": DEFAULT_USER_AGENT,
            },
        )
        response.raise_for_status()
        self._uploaded_hashes[remote_key] = digest
        self._save_hash_cache()
        return True

    def purge_url(self, url: str, *, api_key: str = "") -> None:
        """Request Bunny CDN cache purge for a published URL."""
        key = api_key.strip() or self.purge_api_key
        if not key:
            raise ValueError(
                "Bunny CDN purge requires an account-level purge API key "
                "(pass api_key or configure purge_api_key)."
            )
        response = self._client.post(
            "https://api.bunny.net/purge",
            params={"url": url},
            headers={
                "AccessKey": key,
                "User-Agent": DEFAULT_USER_AGENT,
            },
        )
        response.raise_for_status()

    def publish_catalog(self, build_dir: Path, version: int = 1, *, force: bool = False) -> str:
        """Upload artwork assets, catalog JSON, and manifest.json to Bunny Storage."""
        if self._cache_path is None:
            self._cache_path = build_dir / ".bunny-upload-manifest.json"
            if self._cache_path.exists():
                self._load_hash_cache(self._cache_path)

        catalog_dir = build_dir / "catalog"
        catalog_path = catalog_dir / f"artworks-v{version}.json"
        if not catalog_path.exists():
            alt_path = build_dir / f"artworks-v{version}.json"
            if not alt_path.exists():
                raise FileNotFoundError(f"Catalog file not found at {catalog_path}")
            catalog_path = alt_path

        catalog_bytes = catalog_path.read_bytes()
        catalog = CatalogFile.model_validate_json(catalog_bytes)
        catalog_sha256 = hashlib.sha256(catalog_bytes).hexdigest()

        art_root = build_dir / "art"
        if art_root.exists():
            for asset_path in sorted(p for p in art_root.rglob("*") if p.is_file()):
                rel = asset_path.relative_to(build_dir).as_posix()
                self.upload_file(asset_path, rel, force=force)

        catalog_remote = f"catalog/artworks-v{version}.json"
        catalog_uploaded = self.upload_file(catalog_path, catalog_remote, force=force)

        catalog_url = f"{self.cdn_base_url}/{catalog_remote}"
        manifest = CatalogManifest(
            version=version,
            catalog_url=catalog_url,
            generated_at=catalog.generated_at or utc_now_iso(),
            artwork_count=len(catalog.artworks),
            sha256=catalog_sha256,
        )
        catalog_dir.mkdir(parents=True, exist_ok=True)
        manifest_path = catalog_dir / "manifest.json"
        manifest_bytes = (
            json.dumps(
                manifest.model_dump(mode="json"),
                ensure_ascii=False,
                indent=2,
            )
            + "\n"
        ).encode("utf-8")
        manifest_path.write_bytes(manifest_bytes)

        manifest_remote = "catalog/manifest.json"
        manifest_uploaded = self.upload_file(manifest_path, manifest_remote, force=force)
        manifest_url = f"{self.cdn_base_url}/{manifest_remote}"

        if self.purge_api_key:
            if catalog_uploaded:
                self.purge_url(catalog_url)
            if manifest_uploaded:
                self.purge_url(manifest_url)

        return manifest_url
