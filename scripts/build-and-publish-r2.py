#!/usr/bin/env python3
"""Build 1920px/480px WebP assets from curated catalog and upload to Cloudflare R2 via wrangler."""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import mimetypes
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline" / "src"))

import httpx
from PIL import Image

from commons_pipeline.curate import DEFAULT_USER_AGENT, classify_aspect
from commons_pipeline.models import CatalogFile, CatalogManifest, utc_now_iso
from commons_pipeline.transcode import transcode_artwork

MIME_OVERRIDES = {
    ".webp": "image/webp",
    ".json": "application/json; charset=utf-8",
    ".html": "text/html; charset=utf-8",
}


def _content_type(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in MIME_OVERRIDES:
        return MIME_OVERRIDES[ext]
    guessed, _ = mimetypes.guess_type(path.name)
    return guessed or "application/octet-stream"


def _download_missing(artworks, cache_dir: Path) -> dict[str, Path]:
    cache_dir.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}
    missing = []
    for art in artworks:
        p = cache_dir / f"{art.id}.img"
        if p.exists() and p.stat().st_size > 1000:
            paths[art.id] = p
        else:
            missing.append((art, p))

    if not missing:
        print(f"All {len(paths)} source images found in cache ({cache_dir}).")
        return paths

    print(f"Downloading {len(missing)} uncached source images...")
    headers = {"User-Agent": DEFAULT_USER_AGENT}
    with httpx.Client(headers=headers, timeout=45.0, follow_redirects=True) as client:
        for art, target in missing:
            try:
                resp = client.get(art.image_url)
                resp.raise_for_status()
                tmp = target.with_suffix(".tmp")
                tmp.write_bytes(resp.content)
                with Image.open(tmp) as img:
                    img.verify()
                tmp.replace(target)
                paths[art.id] = target
                print(f"  downloaded {art.id} ({len(resp.content) // 1024} KB)")
            except Exception as exc:
                print(f"  WARN: skipping {art.id} ({exc})", file=sys.stderr)
    return paths


def build_webp_bundle(
    catalog_path: Path,
    build_dir: Path,
    cache_dir: Path,
    cdn_base_url: str,
    version: int,
) -> Path:
    catalog = CatalogFile.model_validate_json(catalog_path.read_text(encoding="utf-8"))
    src_paths = _download_missing(catalog.artworks, cache_dir)
    cdn = cdn_base_url.rstrip("/")

    built_artworks = []
    def _transcode_one(art):
        src = src_paths.get(art.id)
        if src is None:
            return None
        display_out = build_dir / "art" / art.id / "display.webp"
        thumb_out = build_dir / "art" / art.id / "thumb.webp"
        if not (display_out.exists() and thumb_out.exists()):
            try:
                display_out, thumb_out = transcode_artwork(src, build_dir, art.id)
            except Exception as exc:
                print(f"  WARN: transcode failed for {art.id}: {exc}", file=sys.stderr, flush=True)
                return None
        with Image.open(display_out) as img:
            w, h = img.width, img.height
        return art.model_copy(
            update={
                "width": w,
                "height": h,
                "aspect_class": classify_aspect(w, h),
                "image_url": f"{cdn}/art/{art.id}/display.webp",
                "thumb_url": f"{cdn}/art/{art.id}/thumb.webp",
            }
        )

    done_count = 0
    results_by_id = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        futs = {pool.submit(_transcode_one, art): art.id for art in catalog.artworks}
        for fut in concurrent.futures.as_completed(futs):
            res = fut.result()
            done_count += 1
            if res is not None:
                results_by_id[res.id] = res
            if done_count % 25 == 0 or done_count == len(catalog.artworks):
                print(f"Transcoded {len(results_by_id)}/{len(catalog.artworks)} artworks...", flush=True)

    built_artworks = [results_by_id[art.id] for art in catalog.artworks if art.id in results_by_id]

    built_catalog = CatalogFile(
        version=version,
        generated_at=utc_now_iso(),
        artworks=built_artworks,
    )
    catalog_dir = build_dir / "catalog"
    catalog_dir.mkdir(parents=True, exist_ok=True)
    catalog_out = catalog_dir / f"artworks-v{version}.json"
    catalog_bytes = (
        json.dumps(built_catalog.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n"
    ).encode("utf-8")
    catalog_out.write_bytes(catalog_bytes)

    sha256 = hashlib.sha256(catalog_bytes).hexdigest()
    manifest = CatalogManifest(
        version=version,
        catalog_url=f"{cdn}/catalog/artworks-v{version}.json",
        generated_at=built_catalog.generated_at,
        artwork_count=len(built_artworks),
        sha256=sha256,
    )
    manifest_out = catalog_dir / "manifest.json"
    manifest_out.write_text(
        json.dumps(manifest.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Built {len(built_artworks)} WebP artworks + manifest -> {build_dir}")
    return manifest_out


def upload_to_r2(
    build_dir: Path,
    bucket: str,
    *,
    workers: int = 8,
    force: bool = False,
) -> None:
    hash_cache_path = build_dir / ".r2-upload-manifest.json"
    uploaded: dict[str, str] = {}
    if hash_cache_path.exists():
        try:
            uploaded = json.loads(hash_cache_path.read_text(encoding="utf-8"))
        except Exception:
            uploaded = {}

    files = sorted(
        p
        for p in build_dir.rglob("*")
        if p.is_file() and not p.name.startswith(".")
    )
    to_upload: list[tuple[Path, str, str]] = []
    for f in files:
        rel = f.relative_to(build_dir).as_posix()
        digest = hashlib.sha256(f.read_bytes()).hexdigest()
        if not force and uploaded.get(rel) == digest:
            continue
        to_upload.append((f, rel, digest))

    print(f"Uploading {len(to_upload)}/{len(files)} files to R2 bucket '{bucket}' ({workers} workers)...")
    if not to_upload:
        print("All files already up to date in R2.")
        return

    def _put_one(item: tuple[Path, str, str]) -> tuple[str, str]:
        local_path, rel, digest = item
        cache_ctl = (
            "public, max-age=31536000, immutable"
            if rel.startswith("art/")
            else "public, max-age=300"
        )
        cmd = [
            "wrangler",
            "r2",
            "object",
            "put",
            f"{bucket}/{rel}",
            "--file",
            str(local_path),
            "--content-type",
            _content_type(local_path),
            "--cache-control",
            cache_ctl,
            "--remote",
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if res.returncode != 0:
            raise RuntimeError(f"Failed uploading {rel}: {res.stderr.strip() or res.stdout.strip()}")
        return rel, digest

    done = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(_put_one, item) for item in to_upload]
        for fut in concurrent.futures.as_completed(futures):
            rel, digest = fut.result()
            uploaded[rel] = digest
            done += 1
            if done % 25 == 0 or done == len(to_upload):
                hash_cache_path.write_text(
                    json.dumps(uploaded, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8",
                )
                print(f"  uploaded {done}/{len(to_upload)}")

    hash_cache_path.write_text(
        json.dumps(uploaded, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"R2 publish complete: {done} files uploaded to '{bucket}'.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build WebP bundle and publish to Cloudflare R2")
    parser.add_argument(
        "--catalog",
        default=str(ROOT / "shared" / "catalog" / "starter-catalog.json"),
    )
    parser.add_argument(
        "--build-dir",
        default=str(ROOT / "pipeline" / ".cache" / "r2-build"),
    )
    parser.add_argument(
        "--cache-dir",
        default=str(ROOT / "pipeline" / ".cache" / "downloads"),
    )
    parser.add_argument(
        "--cdn-base-url",
        default="https://media.artcommonstv.rabblelabs.com",
    )
    parser.add_argument("--bucket", default="art-commons-tv-media")
    parser.add_argument("--version", type=int, default=1)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--skip-upload", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    build_webp_bundle(
        Path(args.catalog),
        Path(args.build_dir),
        Path(args.cache_dir),
        args.cdn_base_url,
        args.version,
    )
    if not args.skip_upload:
        upload_to_r2(
            Path(args.build_dir),
            args.bucket,
            workers=args.workers,
            force=args.force,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
