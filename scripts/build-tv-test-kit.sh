#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
if [[ $# -gt 1 || ( $# -eq 1 && "$1" != "--web-only" ) ]]; then
  echo "Usage: scripts/build-tv-test-kit.sh [--web-only]" >&2
  exit 2
fi
npm ci --prefix platforms --no-audit --no-fund
node platforms/build-web.mjs all
bash scripts/build-classic-ipk.sh
mkdir -p dist/tv
cp dist/org.commonsframe.tv.classic_1.0.0_all.ipk dist/tv/
python3 platforms/write-build-provenance.py dist/tv/org.commonsframe.tv.classic_1.0.0_all.ipk
if [[ "${1:-}" != "--web-only" ]]; then
  bash scripts/build-android-tv.sh
  bash scripts/build-roku-tv.sh
  bash scripts/build-vega-tv.sh
fi
python3 platforms/package-kit.py
