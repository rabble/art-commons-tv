#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CF_DIR="${ROOT_DIR}/cloudflare"
PUBLIC_DIR="${CF_DIR}/public"

echo "==> Syncing landing page (/), web gallery (/app/), and privacy policy (/privacy-policy)..."
rm -rf "${PUBLIC_DIR}"
mkdir -p "${PUBLIC_DIR}/app"

# Main project website at /
cp "${ROOT_DIR}/site/index.html" "${PUBLIC_DIR}/index.html"
cp -R "${ROOT_DIR}/site/assets" "${PUBLIC_DIR}/assets"

# Live web gallery at /app/
cp "${ROOT_DIR}/app-webos-classic/index.html" "${PUBLIC_DIR}/app/index.html"
cp -R "${ROOT_DIR}/app-webos-classic/css" "${PUBLIC_DIR}/app/css"
cp -R "${ROOT_DIR}/app-webos-classic/js" "${PUBLIC_DIR}/app/js"
cp -R "${ROOT_DIR}/app-webos-classic/assets" "${PUBLIC_DIR}/app/assets"

# Bilingual LG Seller Lounge Privacy Policy at /privacy-policy(.html)
cp "${ROOT_DIR}/docs/lg-store/privacy-policy.html" "${PUBLIC_DIR}/privacy-policy.html"

# Never erase the published device downloads during an unrelated website deploy.
KIT_DIR="${ROOT_DIR}/build/team-test-kit"
if [[ ! -f "${KIT_DIR}/index.html" ]]; then
  python3 "${ROOT_DIR}/platforms/restore-kit.py" "${KIT_DIR}"
fi
cp -R "${KIT_DIR}" "${PUBLIC_DIR}/test-kit"

echo "==> Deploying Cloudflare Worker (artcommonstv.rabblelabs.com + media.artcommonstv.rabblelabs.com/api/*)..."
(cd "${CF_DIR}" && wrangler deploy "$@")
