"""Command-line interface for the Commons Frame curation and CDN pipeline."""

from __future__ import annotations

import argparse
import json
import logging
import os
import tempfile
from pathlib import Path
from typing import Sequence

import httpx
from PIL import Image, UnidentifiedImageError

from commons_pipeline.bunny import BunnyStorageClient
from commons_pipeline.curate import DEFAULT_USER_AGENT, classify_aspect, curate_work, is_wall_worthy
from commons_pipeline.models import CatalogFile, RawWork, utc_now_iso
from commons_pipeline.sources import build_http_client, fetch_all_sources
from commons_pipeline.transcode import generate_contact_sheet, transcode_artwork

logger = logging.getLogger(__name__)


def _load_raw_works(path: Path) -> list[RawWork]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and "works" in data:
        data = data["works"]
    if not isinstance(data, list):
        raise ValueError(f"Expected list of raw works in {path}")
    return [RawWork.model_validate(item) for item in data]


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _cmd_fetch(args: argparse.Namespace) -> int:
    sources = ["all"] if args.source == "all" else [s.strip() for s in args.source.split(",") if s.strip()]
    api_key = args.rijksmuseum_api_key or os.environ.get("RIJKSMUSEUM_API_KEY", "")
    works = fetch_all_sources(
        sources=sources,
        query=args.query,
        limit_per_source=args.limit,
        rijksmuseum_api_key=api_key or None,
    )
    _write_json(Path(args.out), [w.model_dump(mode="json") for w in works])
    print(f"Fetched {len(works)} candidate works -> {args.out}")
    return 0


def _cmd_curate(args: argparse.Namespace) -> int:
    raw_works = _load_raw_works(Path(args.input))
    curated = []
    client = build_http_client() if args.wikidata else None
    try:
        for work in raw_works:
            item = curate_work(
                work,
                cdn_base_url=args.cdn_base_url,
                wikidata_lookup=args.wikidata,
                client=client,
            )
            if item is not None:
                curated.append(item)
    finally:
        if client is not None:
            client.close()

    if not curated:
        raise SystemExit("No wall-worthy works passed curation filters.")

    catalog = CatalogFile(
        version=args.version,
        generated_at=utc_now_iso(),
        artworks=curated,
    )
    _write_json(Path(args.out), catalog.model_dump(mode="json"))
    print(f"Curated {len(curated)}/{len(raw_works)} works -> {args.out}")
    return 0


def _cmd_build(args: argparse.Namespace) -> int:
    raw_works = _load_raw_works(Path(args.input))
    build_dir = Path(args.build_dir)
    cache_dir = Path(args.cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)

    curated = []
    with build_http_client() as http:
        for work in raw_works:
            # Skip obvious non-CC0, low-res (when known), or excluded artifacts before downloading.
            probe = (
                work.model_copy(update={"width": 1600, "height": 1600})
                if (work.width <= 0 or work.height <= 0)
                else work
            )
            if not is_wall_worthy(probe):
                continue

            cached_src = cache_dir / f"{work.id}.img"
            tmp_src: Path | None = None
            try:
                src_path = cached_src
                if not cached_src.exists():
                    fd, tmp_name = tempfile.mkstemp(
                        dir=cache_dir,
                        prefix=f".{work.id}.",
                        suffix=".tmp",
                    )
                    os.close(fd)
                    tmp_src = Path(tmp_name)
                    resp = http.get(
                        work.image_url,
                        headers={"User-Agent": DEFAULT_USER_AGENT},
                    )
                    resp.raise_for_status()
                    tmp_src.write_bytes(resp.content)
                    src_path = tmp_src

                item = curate_work(
                    work,
                    image_path=src_path,
                    cdn_base_url=args.cdn_base_url,
                    wikidata_lookup=args.wikidata,
                    client=http if args.wikidata else None,
                )
                if item is None:
                    if tmp_src is not None:
                        tmp_src.unlink(missing_ok=True)
                    continue

                display_path, _ = transcode_artwork(src_path, build_dir, item.id)
                with Image.open(display_path) as d_img:
                    item = item.model_copy(
                        update={
                            "width": d_img.width,
                            "height": d_img.height,
                            "aspect_class": classify_aspect(d_img.width, d_img.height),
                        }
                    )
                if tmp_src is not None:
                    tmp_src.replace(cached_src)
                curated.append(item)
            except (httpx.HTTPError, OSError, UnidentifiedImageError, ValueError) as exc:
                if tmp_src is not None:
                    tmp_src.unlink(missing_ok=True)
                logger.warning("Skipping artwork %s: %s", work.id, exc)
                continue

    if not curated:
        raise SystemExit("No wall-worthy works built.")

    catalog = CatalogFile(
        version=args.version,
        generated_at=utc_now_iso(),
        artworks=curated,
    )
    catalog_out = build_dir / "catalog" / f"artworks-v{args.version}.json"
    _write_json(catalog_out, catalog.model_dump(mode="json"))
    print(f"Built {len(curated)} artworks and catalog -> {catalog_out}")
    return 0


def _cmd_contact_sheet(args: argparse.Namespace) -> int:
    catalog = CatalogFile.model_validate_json(Path(args.catalog).read_text(encoding="utf-8"))
    out = generate_contact_sheet(catalog.artworks, Path(args.out))
    print(f"Generated contact sheet for {len(catalog.artworks)} works -> {out}")
    return 0


def _cmd_publish(args: argparse.Namespace) -> int:
    zone = args.zone or os.environ.get("BUNNY_STORAGE_ZONE", "")
    access_key = args.access_key or os.environ.get("BUNNY_STORAGE_ACCESS_KEY", "")
    region = args.region or os.environ.get("BUNNY_STORAGE_REGION", "")
    cdn_base_url = args.cdn_base_url or os.environ.get("BUNNY_CDN_BASE_URL", "")
    purge_key = args.purge_key or os.environ.get("BUNNY_PURGE_API_KEY", "")

    with BunnyStorageClient(
        zone=zone,
        access_key=access_key,
        region=region,
        cdn_base_url=cdn_base_url,
        purge_api_key=purge_key,
    ) as uploader:
        manifest_url = uploader.publish_catalog(
            Path(args.build_dir),
            version=args.version,
            force=args.force,
        )
    print(f"Published catalog manifest -> {manifest_url}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Construct the top-level ArgumentParser for commons-pipeline."""
    parser = argparse.ArgumentParser(
        prog="commons-pipeline",
        description="Curate CC0/Public Domain artworks, transcode WebP assets, and publish to Bunny CDN.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_fetch = sub.add_parser("fetch", help="Fetch raw artworks from museum and park APIs")
    p_fetch.add_argument("--source", default="all", help="Comma-separated source slugs or 'all'")
    p_fetch.add_argument("--query", default="landscape", help="Search query string")
    p_fetch.add_argument("--limit", type=int, default=25, help="Max results per source")
    p_fetch.add_argument(
        "--rijksmuseum-api-key",
        default="",
        help="Optional Rijksmuseum API key (or RIJKSMUSEUM_API_KEY env var)",
    )
    p_fetch.add_argument("--out", required=True, help="Output JSON path for raw works")
    p_fetch.set_defaults(func=_cmd_fetch)

    p_curate = sub.add_parser("curate", help="Filter wall-worthy works and enrich categories/locations")
    p_curate.add_argument("--in", dest="input", required=True, help="Input raw works JSON")
    p_curate.add_argument("--out", required=True, help="Output curated catalog JSON")
    p_curate.add_argument("--version", type=int, default=1, help="Catalog version integer")
    p_curate.add_argument("--cdn-base-url", default="", help="Optional CDN base URL for rewritten asset URLs")
    p_curate.add_argument("--wikidata", action="store_true", help="Enable online Wikidata label enrichment")
    p_curate.set_defaults(func=_cmd_curate)

    p_build = sub.add_parser("build", help="Download images, curate, transcode WebPs, and write catalog JSON")
    p_build.add_argument("--in", dest="input", required=True, help="Input raw works JSON")
    p_build.add_argument("--build-dir", required=True, help="Output build directory")
    p_build.add_argument("--cache-dir", default=".cache/downloads", help="Source image download cache dir")
    p_build.add_argument("--version", type=int, default=1, help="Catalog version integer")
    p_build.add_argument("--cdn-base-url", required=True, help="Public CDN base URL (https://...)")
    p_build.add_argument("--wikidata", action="store_true", help="Enable online Wikidata label enrichment")
    p_build.set_defaults(func=_cmd_build)

    p_sheet = sub.add_parser("contact-sheet", help="Generate static HTML contact sheet for curator QA")
    p_sheet.add_argument("--catalog", required=True, help="Input curated catalog JSON")
    p_sheet.add_argument("--out", required=True, help="Output HTML file path")
    p_sheet.set_defaults(func=_cmd_contact_sheet)

    p_pub = sub.add_parser("publish", help="Upload build assets and catalog manifest to Bunny Storage")
    p_pub.add_argument("--build-dir", required=True, help="Build directory produced by 'build'")
    p_pub.add_argument("--version", type=int, default=1, help="Catalog version integer")
    p_pub.add_argument("--zone", default="", help="Bunny Storage zone (or BUNNY_STORAGE_ZONE)")
    p_pub.add_argument("--access-key", default="", help="Bunny Storage AccessKey (or BUNNY_STORAGE_ACCESS_KEY)")
    p_pub.add_argument("--region", default="", help="Bunny Storage region prefix (or BUNNY_STORAGE_REGION)")
    p_pub.add_argument("--cdn-base-url", default="", help="CDN base URL (or BUNNY_CDN_BASE_URL)")
    p_pub.add_argument("--purge-key", default="", help="Bunny CDN purge API key (or BUNNY_PURGE_API_KEY)")
    p_pub.add_argument("--force", action="store_true", help="Re-upload even if SHA-256 matches")
    p_pub.set_defaults(func=_cmd_publish)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint for commons-pipeline."""
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
