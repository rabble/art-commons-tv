#!/usr/bin/env python3
"""Automated Google Play release publisher for Art Commons TV (org.artcommonstv.android).

Can optionally auto-detect the next versionCode from Google Play, build the signed
release AAB via scripts/build-android-release.sh, upload the AAB + updated 512x512
store icon, replace the active track release (clearing any rejected/draft version),
validate the edit, and commit it for Google Play review.

Credentials resolution (never stored in git):
  1. --service-account PATH
  2. GOOGLE_PLAY_SERVICE_ACCOUNT_JSON env var (file path)
  3. ~/.config/art-commons-tv/google-play.json
  4. ~/.config/divine/codemagic-play.json

Usage:
  uv run --with google-api-python-client --with google-auth \
    python3 scripts/publish-google-play.py \
      --aab dist/store/android/art-commons-tv-1.0.1-release.aab \
      --release-name "2 (1.0.1)" \
      --update-icon docs/store-listings/assets/google-play/icon-512x512.png \
      --notes "Fix Android TV / Google TV circular adaptive launcher icon and DreamService screensaver packaging."

  # Full end-to-end automated build + publish (auto-bumps versionCode from Play):
  uv run --with google-api-python-client --with google-auth \
    python3 scripts/publish-google-play.py --build --version-name 1.0.2 --notes "..."
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Sequence

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PACKAGE = "org.artcommonstv.android"
DEFAULT_TRACK = "production"
DEFAULT_ICON = ROOT / "docs" / "store-listings" / "assets" / "google-play" / "icon-512x512.png"
SCOPES = ["https://www.googleapis.com/auth/androidpublisher"]


def resolve_service_account_path(explicit: str | None) -> Path:
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit).expanduser())
    env_path = os.environ.get("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON")
    if env_path:
        candidates.append(Path(env_path).expanduser())
    candidates.extend(
        [
            Path.home() / ".config" / "art-commons-tv" / "google-play.json",
            Path.home() / ".config" / "divine" / "codemagic-play.json",
        ]
    )
    for path in candidates:
        if path.is_file():
            return path
    searched = ", ".join(str(p) for p in candidates)
    raise FileNotFoundError(
        f"Google Play service account JSON not found. Checked: {searched}. "
        "Pass --service-account or set GOOGLE_PLAY_SERVICE_ACCOUNT_JSON."
    )


def build_publisher(service_account_path: Path):
    creds = service_account.Credentials.from_service_account_file(
        str(service_account_path),
        scopes=SCOPES,
    )
    return build("androidpublisher", "v3", credentials=creds, cache_discovery=False)


def get_next_version_code(service, package_name: str) -> int:
    edit = service.edits().insert(packageName=package_name, body={}).execute()
    edit_id = edit["id"]
    try:
        bundles = service.edits().bundles().list(packageName=package_name, editId=edit_id).execute()
        apks = service.edits().apks().list(packageName=package_name, editId=edit_id).execute()
        codes = [int(item["versionCode"]) for item in bundles.get("bundles", [])]
        codes.extend(int(item["versionCode"]) for item in apks.get("apks", []))
        return (max(codes) + 1) if codes else 1
    finally:
        service.edits().delete(packageName=package_name, editId=edit_id).execute()


def run_android_release_build(version_code: int, version_name: str) -> Path:
    script = ROOT / "scripts" / "build-android-release.sh"
    cmd = [
        str(script),
        "--version-code",
        str(version_code),
        "--version-name",
        version_name,
    ]
    print(f"==> Running {' '.join(cmd)}", flush=True)
    res = subprocess.run(cmd, cwd=str(ROOT), check=False)
    if res.returncode != 0:
        raise RuntimeError(f"build-android-release.sh exited with code {res.returncode}")
    aab_path = ROOT / "dist" / "store" / "android" / f"art-commons-tv-{version_name}-release.aab"
    if not aab_path.is_file():
        raise FileNotFoundError(f"Expected built AAB not found at {aab_path}")
    return aab_path


def _requires_changes_not_sent_for_review(exc: HttpError) -> bool:
    if getattr(exc.resp, "status", None) != 400:
        return False
    body = exc.content.decode("utf-8", "replace") if exc.content else ""
    return "changesNotSentForReview" in body


def publish_release(
    *,
    service,
    package_name: str,
    aab_path: Path,
    track: str,
    status: str,
    release_name: str | None,
    notes: str,
    language: str,
    update_icon_path: Path | None,
    changes_not_sent_for_review: bool,
    dry_run: bool,
) -> dict[str, object]:
    if not aab_path.is_file():
        raise FileNotFoundError(f"AAB not found: {aab_path}")
    if update_icon_path is not None and not update_icon_path.is_file():
        raise FileNotFoundError(f"Store icon PNG not found: {update_icon_path}")

    edit = service.edits().insert(packageName=package_name, body={}).execute()
    edit_id = edit["id"]
    print(f"==> Opened Google Play edit {edit_id} for {package_name}", flush=True)

    try:
        print(f"==> Uploading AAB {aab_path}...", flush=True)
        bundle_media = MediaFileUpload(
            str(aab_path),
            mimetype="application/octet-stream",
            resumable=False,
        )
        bundle_resp = (
            service.edits()
            .bundles()
            .upload(packageName=package_name, editId=edit_id, media_body=bundle_media)
            .execute()
        )
        version_code = int(bundle_resp["versionCode"])
        print(
            f"    Uploaded bundle versionCode={version_code} sha256={bundle_resp.get('sha256')}",
            flush=True,
        )

        icon_resp = None
        if update_icon_path is not None:
            print(f"==> Updating {language} store icon from {update_icon_path}...", flush=True)
            service.edits().images().deleteall(
                packageName=package_name,
                editId=edit_id,
                language=language,
                imageType="icon",
            ).execute()
            icon_media = MediaFileUpload(
                str(update_icon_path),
                mimetype="image/png",
                resumable=False,
            )
            icon_resp = (
                service.edits()
                .images()
                .upload(
                    packageName=package_name,
                    editId=edit_id,
                    language=language,
                    imageType="icon",
                    media_body=icon_media,
                )
                .execute()
            )
            print(
                f"    Uploaded icon id={icon_resp.get('image', {}).get('id')} "
                f"sha256={icon_resp.get('image', {}).get('sha256')}",
                flush=True,
            )

        effective_name = release_name or f"{version_code}"
        release_body: dict[str, object] = {
            "name": effective_name,
            "versionCodes": [str(version_code)],
            "status": status,
        }
        if notes.strip():
            release_body["releaseNotes"] = [
                {"language": language, "text": notes.strip()}
            ]

        print(f"==> Updating track '{track}' -> {effective_name} ({status})...", flush=True)
        track_resp = (
            service.edits()
            .tracks()
            .update(
                packageName=package_name,
                editId=edit_id,
                track=track,
                body={"track": track, "releases": [release_body]},
            )
            .execute()
        )

        print("==> Validating Google Play edit...", flush=True)
        needs_manual_review_trigger = changes_not_sent_for_review
        try:
            service.edits().validate(packageName=package_name, editId=edit_id).execute()
        except HttpError as exc:
            if _requires_changes_not_sent_for_review(exc):
                needs_manual_review_trigger = True
                print(
                    "    Note: Google Play requires changesNotSentForReview=true for this app state "
                    "(active review / policy hold / managed publishing); skipping auto-review check.",
                    flush=True,
                )
            else:
                raise

        result: dict[str, object] = {
            "packageName": package_name,
            "editId": edit_id,
            "track": track,
            "versionCode": version_code,
            "bundleSha256": bundle_resp.get("sha256"),
            "releaseName": effective_name,
            "status": status,
            "trackResponse": track_resp,
            "iconUpdated": icon_resp.get("image") if icon_resp else None,
            "committed": False,
            "sentForReview": not needs_manual_review_trigger,
            "dryRun": dry_run,
        }

        if dry_run:
            print("==> Dry-run validation succeeded; deleting temporary edit.", flush=True)
            service.edits().delete(packageName=package_name, editId=edit_id).execute()
            return result

        print("==> Committing edit to Google Play...", flush=True)
        commit_kwargs: dict[str, object] = {
            "packageName": package_name,
            "editId": edit_id,
        }
        if needs_manual_review_trigger:
            commit_kwargs["changesNotSentForReview"] = True
        try:
            commit_resp = service.edits().commit(**commit_kwargs).execute()
        except HttpError as exc:
            if not needs_manual_review_trigger and _requires_changes_not_sent_for_review(exc):
                needs_manual_review_trigger = True
                result["sentForReview"] = False
                commit_kwargs["changesNotSentForReview"] = True
                commit_resp = service.edits().commit(**commit_kwargs).execute()
            else:
                raise
        result["committed"] = True
        result["commitResponse"] = commit_resp
        return result
    except Exception:
        try:
            service.edits().delete(packageName=package_name, editId=edit_id).execute()
        except Exception:
            pass
        raise


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build (optional) and publish Art Commons TV to Google Play.",
    )
    parser.add_argument("--package", default=DEFAULT_PACKAGE)
    parser.add_argument("--service-account", default=None)
    parser.add_argument("--aab", type=Path, default=None, help="Path to signed release .aab")
    parser.add_argument(
        "--build",
        action="store_true",
        help="Run scripts/build-android-release.sh first (auto-bumping versionCode unless --version-code is set).",
    )
    parser.add_argument("--version-code", type=int, default=None)
    parser.add_argument("--version-name", default="1.0.1")
    parser.add_argument("--track", default=DEFAULT_TRACK)
    parser.add_argument(
        "--status",
        default="completed",
        choices=("completed", "draft", "halted", "inProgress"),
    )
    parser.add_argument("--release-name", default=None)
    parser.add_argument(
        "--notes",
        default=(
            "Updated Android TV / Google TV launcher icon with circular-safe adaptive icon layers "
            "and 512x512 xhdpi artwork, refreshed 320x180 TV banners, and included native "
            "DreamService screensaver support in release builds."
        ),
    )
    parser.add_argument("--language", default="en-US")
    parser.add_argument(
        "--update-icon",
        type=Path,
        default=None,
        help="Optional 512x512 PNG path to update the Play Store listing icon in the same edit.",
    )
    parser.add_argument("--changes-not-sent-for-review", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    sa_path = resolve_service_account_path(args.service_account)
    service = build_publisher(sa_path)

    aab_path = args.aab
    release_name = args.release_name
    if args.build:
        version_code = args.version_code or get_next_version_code(service, args.package)
        aab_path = run_android_release_build(version_code, args.version_name)
        if not release_name:
            release_name = f"{version_code} ({args.version_name})"
    elif aab_path is None:
        aab_path = ROOT / "dist" / "store" / "android" / f"art-commons-tv-{args.version_name}-release.aab"

    try:
        result = publish_release(
            service=service,
            package_name=args.package,
            aab_path=aab_path,
            track=args.track,
            status=args.status,
            release_name=release_name,
            notes=args.notes,
            language=args.language,
            update_icon_path=args.update_icon,
            changes_not_sent_for_review=args.changes_not_sent_for_review,
            dry_run=args.dry_run,
        )
    except HttpError as exc:
        print(f"Google Play API error ({exc.resp.status}): {exc.content.decode('utf-8', 'replace')}", file=sys.stderr)
        return 1

    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
