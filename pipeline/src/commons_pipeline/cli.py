"""Command-line interface for the Commons Frame curation and CDN pipeline."""

from __future__ import annotations

import argparse
import json
import logging
import os
import shlex
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

import httpx
from PIL import Image, UnidentifiedImageError

from commons_pipeline.bunny import BunnyStorageClient, provision_bunny_cdn
from commons_pipeline.curate import DEFAULT_USER_AGENT, classify_aspect, curate_work, is_wall_worthy
from commons_pipeline.models import CatalogFile, RawWork, utc_now_iso
from commons_pipeline.sources import build_http_client, fetch_all_sources
from commons_pipeline.state import StateDB
from commons_pipeline.transcode import generate_contact_sheet, transcode_artwork

logger = logging.getLogger(__name__)

PIPELINE_DIR = Path(__file__).resolve().parents[2]
DEFAULT_CACHE_DIR = PIPELINE_DIR / ".cache"
DEFAULT_STATE_DB = DEFAULT_CACHE_DIR / "pipeline.sqlite"
DEFAULT_BULK_BUILD_DIR = DEFAULT_CACHE_DIR / "bulk-build"
DEFAULT_HARVEST_CACHE_DIR = DEFAULT_CACHE_DIR / "bulk-sources"
DEFAULT_D1_SQL_DIR = DEFAULT_CACHE_DIR / "d1-sql"
DEFAULT_CDN_BASE_URL = "https://media.artcommonstv.rabblelabs.com"


def _default_cdn_base_url() -> str:
    return os.environ.get("COMMONS_CDN_BASE_URL", "").strip() or DEFAULT_CDN_BASE_URL


def _parse_utc_cutoff(value: str) -> str:
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Use an ISO timestamp with a timezone") from exc
    if parsed.tzinfo is None:
        raise argparse.ArgumentTypeError("The review cutoff must include a timezone")
    if parsed > datetime.now(timezone.utc):
        raise argparse.ArgumentTypeError("The review cutoff must not be in the future")
    return parsed.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _configure_logging() -> None:
    if not logging.getLogger().handlers:
        logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def _print_counts(state: StateDB) -> None:
    counts = state.counts()
    if not counts:
        print("State DB is empty.")
        return
    for status, by_inst in counts.items():
        detail = ", ".join(f"{inst}={n}" for inst, n in by_inst.items())
        print(f"  {status:<11} {sum(by_inst.values()):>7}  ({detail})")


def _find_repo_root() -> Path | None:
    cwd = Path.cwd().resolve()
    for parent in (cwd, *cwd.parents):
        if (parent / ".git").exists():
            return parent
    fallback = Path(__file__).resolve().parents[3]
    if (fallback / ".git").exists() and cwd.is_relative_to(fallback):
        return fallback
    return None


def _load_dotenv(env_path: Path | None = None) -> None:
    """Load .env files from cwd or repo root into os.environ without overwriting existing keys."""
    candidates: list[Path] = []
    if env_path is not None:
        candidates.append(env_path)
    else:
        cwd_env = Path.cwd() / ".env"
        candidates.append(cwd_env)
        repo_root = _find_repo_root()
        if repo_root is not None:
            root_env = repo_root / ".env"
            if root_env.resolve() != cwd_env.resolve():
                candidates.append(root_env)

    for path in candidates:
        if not path.is_file():
            continue
        for raw_line in path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[len("export "):].strip()
            key, sep, value = line.partition("=")
            if not sep:
                continue
            key = key.strip()
            if not key:
                continue
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
                value = value[1:-1]
            os.environ.setdefault(key, value)


def _format_env_value(value: str) -> str:
    cleaned = value.replace("\r", "").replace("\n", "")
    if any(ch in cleaned for ch in (" ", "\t", "#", '"', "'")):
        escaped = cleaned.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
    return cleaned


def _write_env_updates(env_path: Path, updates: dict[str, str]) -> None:
    """Update or append env keys in env_path and enforce 0600 permissions."""
    env_path.parent.mkdir(parents=True, exist_ok=True)
    existing_lines = env_path.read_text(encoding="utf-8").splitlines() if env_path.exists() else []
    remaining = dict(updates)
    new_lines: list[str] = []

    for raw_line in existing_lines:
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            new_lines.append(raw_line)
            continue
        prefix = ""
        body = stripped
        if body.startswith("export "):
            prefix = "export "
            body = body[len("export "):].strip()
        key, sep, _ = body.partition("=")
        key = key.strip()
        if sep and key in remaining:
            new_lines.append(f"{prefix}{key}={_format_env_value(remaining.pop(key))}")
        elif sep and key in updates:
            continue
        else:
            new_lines.append(raw_line)

    for key, val in remaining.items():
        new_lines.append(f"{key}={_format_env_value(val)}")

    payload = "\n".join(new_lines) + "\n"
    fd, tmp_name = tempfile.mkstemp(
        dir=env_path.parent,
        prefix=f".{env_path.name}.",
        suffix=".tmp",
    )
    tmp_path = Path(tmp_name)
    try:
        os.chmod(tmp_path, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(payload)
        os.chmod(tmp_path, 0o600)
        tmp_path.replace(env_path)
        os.chmod(env_path, 0o600)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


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


def _cmd_setup_bunny(args: argparse.Namespace) -> int:
    api_key = (args.api_key or os.environ.get("BUNNY_API_KEY", "")).strip()
    if not api_key:
        raise SystemExit("Bunny API key is required (pass --api-key or set BUNNY_API_KEY).")

    result = provision_bunny_cdn(
        api_key=api_key,
        zone_name=args.name,
        region=args.region,
        pull_zone_name=args.pull_zone_name,
    )

    if args.write_env:
        _write_env_updates(
            Path(args.write_env),
            {
                "BUNNY_STORAGE_ZONE": result.storage_zone_name,
                "BUNNY_STORAGE_ACCESS_KEY": result.storage_password,
                "BUNNY_STORAGE_REGION": result.storage_region,
                "BUNNY_CDN_BASE_URL": result.cdn_base_url,
                "BUNNY_PURGE_API_KEY": api_key,
                "COMMONS_CDN_BASE_URL": result.cdn_base_url,
            },
        )

    print(f"Storage Zone: {result.storage_zone_name}")
    print(f"Region: {result.storage_region}")
    print(f"CDN URL: {result.cdn_base_url}")
    if args.write_env:
        print(f"Updated env file -> {args.write_env}")
    return 0


def _cmd_publish(args: argparse.Namespace) -> int:
    zone = args.zone or os.environ.get("BUNNY_STORAGE_ZONE", "")
    access_key = args.access_key or os.environ.get("BUNNY_STORAGE_ACCESS_KEY", "")
    region = args.region or os.environ.get("BUNNY_STORAGE_REGION", "")
    cdn_base_url = args.cdn_base_url or os.environ.get("BUNNY_CDN_BASE_URL", "")
    purge_key = (
        args.purge_key
        or os.environ.get("BUNNY_PURGE_API_KEY", "")
        or os.environ.get("BUNNY_API_KEY", "")
    )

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


def _cmd_harvest(args: argparse.Namespace) -> int:
    from commons_pipeline.bulk_build import run_harvest
    from commons_pipeline.sources.bulk import BULK_HARVESTERS

    _configure_logging()
    sources = [s.strip() for s in args.sources.split(",") if s.strip()] or ["all"]
    with StateDB(args.state_db) as state:
        try:
            results = run_harvest(
                state,
                BULK_HARVESTERS,
                sources,
                max_per_source=args.max_per_source,
                cache_dir=Path(args.cache_dir),
                skip_known=not args.refresh,
                aspect_only=args.aspect_only,
            )
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc
        failed = False
        for slug, stats in results.items():
            suffix = f"  ERROR: {stats.error}" if stats.error else ""
            failed = failed or bool(stats.error)
            print(f"{slug:<12} seen={stats.seen:<7} new_or_refreshed={stats.upserted}{suffix}")
        print("State DB status counts:")
        _print_counts(state)
    return 1 if failed else 0


def _cmd_bulk_build(args: argparse.Namespace) -> int:
    from commons_pipeline.bulk_build import run_bulk_build

    _configure_logging()
    with StateDB(args.state_db) as state:
        if args.retry_failed:
            print(f"Reset {state.reset_failed()} failed works to discovered.")
        stats = run_bulk_build(
            state,
            Path(args.build_dir),
            args.cdn_base_url or _default_cdn_base_url(),
            workers=args.workers,
            per_host=args.per_host,
            prune_downloads=args.prune_downloads,
            max_per_source=args.max_per_source,
            target=args.target,
            wikidata=args.wikidata,
        )
        print(
            f"bulk-build: transcoded={stats.transcoded} rejected={stats.rejected} failed={stats.failed} "
            f"by_institution={stats.by_institution}"
        )
        print("State DB status counts:")
        _print_counts(state)
    return 0


def _load_catalog(source: str) -> CatalogFile:
    if source.startswith(("https://", "http://")):
        with build_http_client() as http:
            resp = http.get(source)
            resp.raise_for_status()
            return CatalogFile.model_validate_json(resp.content)
    return CatalogFile.model_validate_json(Path(source).read_text(encoding="utf-8"))


def _cmd_import_catalog(args: argparse.Namespace) -> int:
    catalog = _load_catalog(args.catalog)
    queued = 0
    with StateDB(args.state_db) as state:
        with state.transaction():
            for art in catalog.artworks:
                if state.import_uploaded(art):
                    queued += 1
        print(f"Imported {len(catalog.artworks)} published artworks ({queued} new or changed, queued for D1).")
        _print_counts(state)
    return 0


def _cmd_publish_r2(args: argparse.Namespace) -> int:
    from commons_pipeline.publish_r2 import make_uploader, publish_catalog_files, publish_pending

    _configure_logging()
    try:
        uploader = make_uploader(args.uploader, args.bucket, workers=args.workers)
    except RuntimeError as exc:
        raise SystemExit(str(exc)) from exc
    build_dir = Path(args.build_dir)
    with StateDB(args.state_db) as state:
        result = publish_pending(
            state,
            build_dir,
            bucket=args.bucket,
            workers=args.workers,
            prune_uploaded=args.prune_uploaded,
            uploader=uploader,
            require_llm_tags=not args.allow_untagged,
        )
        print(f"publish-r2: uploaded={result.uploaded} failed={len(result.failed)}")
        for artwork_id in result.failed[:20]:
            print(f"  not uploaded: {artwork_id}: {result.errors.get(artwork_id, '')}")
        if args.with_catalog:
            keys = publish_catalog_files(build_dir, uploader, version=args.catalog_version)
            print(f"Uploaded {', '.join(keys)}")
        _print_counts(state)
    return 1 if result.failed else 0


def _cmd_sync_d1(args: argparse.Namespace) -> int:
    from commons_pipeline.d1_sync import D1SyncError, sync_d1

    _configure_logging()
    version = args.version if args.version is not None else int(time.time())
    with StateDB(args.state_db) as state:
        try:
            result = sync_d1(
                state,
                Path(args.out_dir),
                database=args.database,
                mode=args.mode,
                chunk_size=args.chunk_size,
                version=version,
                full=args.full,
                include_unuploaded=args.include_unuploaded,
                require_llm_tags=not args.allow_untagged,
                wrangler=shlex.split(args.wrangler),
            )
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc
        except D1SyncError as exc:
            print(f"sync-d1 FAILED: {exc}")
            return 1
    print(
        f"sync-d1 ({args.mode}): {len(result.chunks)} chunk(s) written to {args.out_dir}, "
        f"{result.executed_chunks} executed, {result.synced} works synced, version={version}"
    )
    if result.skipped_unuploaded:
        print(
            f"  skipped {result.skipped_unuploaded} built works not yet on R2 "
            "(run publish-r2, or --include-unuploaded for a local smoke test)"
        )
    return 0


def _cmd_llm_tag(args: argparse.Namespace) -> int:
    from commons_pipeline.llm_tag import DEFAULT_GATEWAY_URL, LLMTagger, run_llm_tagging

    _configure_logging()
    api_key = os.environ.get("LUNAROUTE_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("LUNAROUTE_API_KEY is required (put it in the repo .env)")
    base_url = os.environ.get("LUNAROUTE_BASE_URL", "").strip() or DEFAULT_GATEWAY_URL
    tagger = LLMTagger(api_key=api_key, base_url=base_url, model=args.model)
    statuses = tuple(s.strip() for s in args.statuses.split(",") if s.strip())

    def fetch_thumb(url: str, dest: Path) -> bool:
        try:
            resp = httpx.get(url, headers={"User-Agent": DEFAULT_USER_AGENT}, timeout=30.0, follow_redirects=True)
            resp.raise_for_status()
            dest.write_bytes(resp.content)
            return True
        except httpx.HTTPError:
            return False

    with StateDB(args.state_db) as state:
        stats = run_llm_tagging(
            state,
            Path(args.build_dir),
            tagger,
            institution=args.institution,
            retag_before=args.retag_before,
            statuses=statuses,
            workers=args.workers,
            limit=args.limit,
            thumb_fetcher=fetch_thumb,
        )
    print(
        f"llm-tag ({args.model}): tagged={stats.tagged} rejected={stats.rejected} kept={stats.kept} "
        f"failed={stats.failed} missing_thumb={stats.missing_thumb} usage={tagger.usage}"
    )
    return 0 if not stats.failed else 2


def _cmd_select_balanced(args: argparse.Namespace) -> int:
    from commons_pipeline.balance import select_for_build, select_for_publish

    with StateDB(args.state_db) as state:
        fn = select_for_build if args.stage == "build" else select_for_publish
        result = fn(state, args.target)
    print(f"select-balanced ({args.stage}): selected={result.selected} deferred={result.deferred}")
    for cat, n in sorted((result.by_category or {}).items(), key=lambda kv: -kv[1]):
        print(f"  {cat:18} {n}")
    return 0


def _cmd_export_v1(args: argparse.Namespace) -> int:
    from commons_pipeline.publish_r2 import export_v1_catalog

    with StateDB(args.state_db) as state:
        try:
            catalog_path, manifest_path = export_v1_catalog(
                state,
                Path(args.out_dir),
                size=args.size,
                cdn_base_url=args.cdn_base_url or _default_cdn_base_url(),
                version=args.version,
            )
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc
    print(f"Exported v1 catalog -> {catalog_path} (manifest {manifest_path})")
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

    p_setup = sub.add_parser(
        "setup-bunny",
        help="Provision or reuse a Bunny Storage Zone and CORS-enabled Pull Zone",
    )
    p_setup.add_argument(
        "--name",
        default="art-commons-tv",
        help="Bunny Storage Zone name (default: art-commons-tv)",
    )
    p_setup.add_argument(
        "--region",
        default="NY",
        help="Bunny Storage region code, e.g. NY, DE, LA, SG, SYD (default: NY)",
    )
    p_setup.add_argument(
        "--pull-zone-name",
        default="",
        help="Optional Bunny Pull Zone name (defaults to --name)",
    )
    p_setup.add_argument(
        "--api-key",
        default="",
        help="Bunny Account API key (or BUNNY_API_KEY env var)",
    )
    p_setup.add_argument(
        "--write-env",
        default="",
        help="Optional .env path to update/append Bunny variables (mode 0600)",
    )
    p_setup.set_defaults(func=_cmd_setup_bunny)

    p_pub = sub.add_parser("publish", help="Upload build assets and catalog manifest to Bunny Storage")
    p_pub.add_argument("--build-dir", required=True, help="Build directory produced by 'build'")
    p_pub.add_argument("--version", type=int, default=1, help="Catalog version integer")
    p_pub.add_argument("--zone", default="", help="Bunny Storage zone (or BUNNY_STORAGE_ZONE)")
    p_pub.add_argument("--access-key", default="", help="Bunny Storage AccessKey (or BUNNY_STORAGE_ACCESS_KEY)")
    p_pub.add_argument("--region", default="", help="Bunny Storage region prefix (or BUNNY_STORAGE_REGION)")
    p_pub.add_argument("--cdn-base-url", default="", help="CDN base URL (or BUNNY_CDN_BASE_URL)")
    p_pub.add_argument(
        "--purge-key",
        default="",
        help="Bunny CDN purge API key (or BUNNY_PURGE_API_KEY / BUNNY_API_KEY)",
    )
    p_pub.add_argument("--force", action="store_true", help="Re-upload even if SHA-256 matches")
    p_pub.set_defaults(func=_cmd_publish)

    _add_bulk_parsers(sub)
    return parser


def _add_state_db_arg(p: argparse.ArgumentParser) -> None:
    p.add_argument("--state-db", default=str(DEFAULT_STATE_DB), help=f"Pipeline state SQLite (default {DEFAULT_STATE_DB})")


def _add_bulk_parsers(sub: argparse._SubParsersAction) -> None:
    p_harvest = sub.add_parser("harvest", help="Bulk-harvest source records into the state DB as 'discovered'")
    p_harvest.add_argument("--sources", default="all", help="Comma-separated bulk source slugs or 'all'")
    p_harvest.add_argument("--max-per-source", type=int, default=None, help="Max records yielded per source")
    p_harvest.add_argument(
        "--aspect-only",
        choices=("widescreen", "standard", "portrait"),
        default=None,
        help="Optional aspect-class filter during harvest (e.g. widescreen for 16:9 TV full-bleed)",
    )
    p_harvest.add_argument(
        "--cache-dir",
        default=str(DEFAULT_HARVEST_CACHE_DIR),
        help="Directory for downloaded bulk source dumps (CSV etc.)",
    )
    p_harvest.add_argument(
        "--refresh",
        action="store_true",
        help="Re-yield ids already in the state DB (refreshes 'discovered' rows) instead of skipping them",
    )
    _add_state_db_arg(p_harvest)
    p_harvest.set_defaults(func=_cmd_harvest)

    p_bb = sub.add_parser("bulk-build", help="Resumably download, curate, and transcode 'discovered' works")
    _add_state_db_arg(p_bb)
    p_bb.add_argument("--build-dir", default=str(DEFAULT_BULK_BUILD_DIR), help="Output dir for art/<id>/*.webp")
    p_bb.add_argument("--cdn-base-url", default="", help="Public CDN base URL (default COMMONS_CDN_BASE_URL)")
    p_bb.add_argument("--workers", type=int, default=8, help="Concurrent download/transcode workers")
    p_bb.add_argument("--per-host", type=int, default=3, help="Max concurrent downloads per image host")
    p_bb.add_argument(
        "--prune-downloads",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Delete source downloads after processing (default on)",
    )
    p_bb.add_argument("--max-per-source", type=int, default=20000, help="Max built works per institution")
    p_bb.add_argument("--target", type=int, default=None, help="Stop once this many works are built in total")
    p_bb.add_argument("--wikidata", action="store_true", help="Enable SQLite-cached Wikidata location labels")
    p_bb.add_argument("--retry-failed", action="store_true", help="Move 'failed' works back to 'discovered' first")
    p_bb.set_defaults(func=_cmd_bulk_build)

    p_imp = sub.add_parser("import-catalog", help="Import an already-published catalog JSON as 'uploaded' works")
    p_imp.add_argument("--catalog", required=True, help="Catalog JSON path or https:// URL (artworks-v1.json)")
    _add_state_db_arg(p_imp)
    p_imp.set_defaults(func=_cmd_import_catalog)

    p_r2 = sub.add_parser("publish-r2", help="Upload transcoded WebPs to R2 and mark them r2_uploaded")
    _add_state_db_arg(p_r2)
    p_r2.add_argument("--build-dir", default=str(DEFAULT_BULK_BUILD_DIR), help="Build dir containing art/<id>/")
    p_r2.add_argument("--bucket", default="art-commons-tv-media", help="R2 bucket name")
    p_r2.add_argument("--workers", type=int, default=16, help="Concurrent uploads")
    p_r2.add_argument(
        "--uploader",
        choices=("auto", "s3", "wrangler"),
        default="auto",
        help="auto = boto3/S3 when R2_ACCOUNT_ID/R2_ACCESS_KEY_ID/R2_SECRET_ACCESS_KEY are set, else wrangler",
    )
    p_r2.add_argument("--prune-uploaded", action="store_true", help="Delete local WebPs once marked uploaded")
    p_r2.add_argument(
        "--allow-untagged",
        action="store_true",
        help="Also upload bulk-built works that have not been through llm-tag",
    )
    p_r2.add_argument(
        "--with-catalog",
        action="store_true",
        help="Also upload catalog/artworks-v<N>.json and catalog/manifest.json from --build-dir (see export-v1)",
    )
    p_r2.add_argument("--catalog-version", type=int, default=1, help="Catalog version for --with-catalog")
    p_r2.set_defaults(func=_cmd_publish_r2)

    p_tag = sub.add_parser(
        "llm-tag",
        help="Assign categories with a vision LLM (LunaRoute) and reject non-wall-worthy works (resumable)",
    )
    _add_state_db_arg(p_tag)
    p_tag.add_argument("--build-dir", default=str(DEFAULT_BULK_BUILD_DIR), help="Build dir containing art/<id>/thumb.webp")
    p_tag.add_argument("--model", default="glm-5.3-vision", help="Gateway model id (default glm-5.3-vision)")
    p_tag.add_argument("--workers", type=int, default=4, help="Concurrent requests (429s back off all workers)")
    p_tag.add_argument("--limit", type=int, default=None, help="Tag at most N works this run")
    p_tag.add_argument("--institution", default=None, help="Review only this institution slug")
    p_tag.add_argument("--retag-before", type=_parse_utc_cutoff, default=None,
                       help="Also re-review tags older than this UTC/offset timestamp; reuse the cutoff to resume")
    p_tag.add_argument(
        "--statuses",
        default="transcoded",
        help="Comma-separated work statuses to tag (default transcoded; e.g. transcoded,uploaded)",
    )
    p_tag.set_defaults(func=_cmd_llm_tag)

    p_bal = sub.add_parser(
        "select-balanced",
        help="Pick a category-balanced subset to build (rule signal) or publish (LLM tags); defer the rest",
    )
    _add_state_db_arg(p_bal)
    p_bal.add_argument("--stage", choices=("build", "publish"), required=True)
    p_bal.add_argument("--target", type=int, required=True, help="Number of works to keep selected")
    p_bal.set_defaults(func=_cmd_select_balanced)

    p_d1 = sub.add_parser("sync-d1", help="Write D1 seed SQL chunks and apply them with wrangler (resumable)")
    _add_state_db_arg(p_d1)
    p_d1.add_argument("--out-dir", default=str(DEFAULT_D1_SQL_DIR), help="Directory for chunk-NNNNN.sql files")
    p_d1.add_argument("--database", default="art-commons-tv-catalog", help="D1 database name")
    p_d1.add_argument(
        "--mode",
        choices=("local", "remote", "emit-only"),
        required=True,
        help="local/remote run `wrangler d1 execute --local|--remote`; emit-only only writes SQL",
    )
    p_d1.add_argument("--chunk-size", type=int, default=500, help="Artworks per SQL chunk")
    p_d1.add_argument("--version", type=int, default=None, help="catalog_meta version (default: unix time)")
    p_d1.add_argument("--full", action="store_true", help="Re-render every uploaded work, ignoring sync flags")
    p_d1.add_argument(
        "--include-unuploaded",
        action="store_true",
        help="local/emit-only: also sync built works not yet uploaded to R2 (smoke tests only)",
    )
    p_d1.add_argument(
        "--allow-untagged",
        action="store_true",
        help="Also sync bulk-built works that have not been through llm-tag (not recommended)",
    )
    p_d1.add_argument(
        "--wrangler",
        default="wrangler",
        help="Wrangler command, e.g. 'npx --yes wrangler@latest' (wrangler 4.50 on Node 26 exits 1 on --file)",
    )
    p_d1.set_defaults(func=_cmd_sync_d1)

    p_v1 = sub.add_parser("export-v1", help="Export a balanced legacy v1 catalog + manifest from uploaded works")
    _add_state_db_arg(p_v1)
    p_v1.add_argument("--out-dir", default=str(DEFAULT_BULK_BUILD_DIR), help="Writes <out-dir>/catalog/*.json")
    p_v1.add_argument("--size", type=int, default=500, help="Number of artworks in the v1 sample")
    p_v1.add_argument("--cdn-base-url", default="", help="CDN base URL (default COMMONS_CDN_BASE_URL)")
    p_v1.add_argument("--version", type=int, default=1, help="v1 catalog version (file artworks-v<N>.json)")
    p_v1.set_defaults(func=_cmd_export_v1)


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint for commons-pipeline."""
    _load_dotenv()
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
