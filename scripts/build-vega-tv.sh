#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PROJECT_DIR="$ROOT_DIR/platforms/vega"
OUTPUT_DIR="$ROOT_DIR/dist/tv"
NATIVE_ARCHES=(aarch64 armv7 x86_64)

if ! command -v vega > /dev/null; then
  printf "%s\n" "Put the Vega SDK 2.0 CLI on PATH before building." >&2
  exit 1
fi

node "$ROOT_DIR/platforms/build-web.mjs" vega
mkdir -p "$PROJECT_DIR/assets/image"
cp "$ROOT_DIR/build/tv/vega/index.html" "$PROJECT_DIR/assets/index.html"
cp "$ROOT_DIR/app-webos-classic/assets/largeIcon.png" "$PROJECT_DIR/assets/image/launcher.png"

cd "$PROJECT_DIR"
npm ci --ignore-scripts --no-audit --no-fund
vega project doctor
npm run build:app -- --max-workers 2 --use-system-js-bundles true

CHECK_DIR="$(mktemp -d)"
trap 'rm -rf "$CHECK_DIR"' EXIT
for arch in "${NATIVE_ARCHES[@]}"; do
  package="build/${arch}-release/art-commons-tv-vega_${arch}.vpkg"
  vega exec vpt validate "$package"
  vega exec vpt dump "$package" assets/index.html -d "$CHECK_DIR/$arch.html"
  cmp "$CHECK_DIR/$arch.html" assets/index.html
done

mkdir -p "$OUTPUT_DIR"
for arch in "${NATIVE_ARCHES[@]}"; do
  cp "build/${arch}-release/art-commons-tv-vega_${arch}.vpkg" "$OUTPUT_DIR/art-commons-tv-vega-$arch.vpkg"
  python3 "$ROOT_DIR/platforms/write-build-provenance.py" "$OUTPUT_DIR/art-commons-tv-vega-$arch.vpkg"
  printf "%s\n" "$OUTPUT_DIR/art-commons-tv-vega-$arch.vpkg"
done
