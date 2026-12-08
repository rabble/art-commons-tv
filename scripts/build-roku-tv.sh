#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROKU="$ROOT/platforms/roku"

npm ci --prefix "$ROKU" --ignore-scripts --prefer-offline --no-audit --no-fund
npm test --prefix "$ROKU"
npm run build --prefix "$ROKU"
python3 "$ROKU/tests/check-package.py"
python3 "$ROOT/platforms/write-build-provenance.py" "$ROOT/dist/tv/art-commons-tv-roku.zip"
