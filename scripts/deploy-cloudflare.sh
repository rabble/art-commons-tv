#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CF_DIR="${ROOT_DIR}/cloudflare"
PUBLIC_DIR="${CF_DIR}/public"
LOCAL_KIT=false
if [[ "${1:-}" == "--with-local-test-kit" ]]; then
  LOCAL_KIT=true
  shift
fi
KIT_STAGE="$(mktemp -d)"
trap 'rm -rf "${KIT_STAGE}"' EXIT

echo "==> Syncing landing page (/), web gallery (/app/), and privacy policy (/privacy-policy)..."
rm -rf "${PUBLIC_DIR}"
mkdir -p "${PUBLIC_DIR}/app"

# Main project website at /, visual catalog at /explore, phone remote at /remote, and artwork cards at /work/<id>
cp "${ROOT_DIR}/site/index.html" "${PUBLIC_DIR}/index.html"
cp "${ROOT_DIR}/site/explore.html" "${PUBLIC_DIR}/explore.html"
cp "${ROOT_DIR}/site/remote.html" "${PUBLIC_DIR}/remote.html"
cp "${ROOT_DIR}/site/work.html" "${PUBLIC_DIR}/work.html"
cp -R "${ROOT_DIR}/site/assets" "${PUBLIC_DIR}/assets"

# Live web gallery at /app/
cp "${ROOT_DIR}/app-webos-classic/index.html" "${PUBLIC_DIR}/app/index.html"
cp -R "${ROOT_DIR}/app-webos-classic/css" "${PUBLIC_DIR}/app/css"
cp -R "${ROOT_DIR}/app-webos-classic/js" "${PUBLIC_DIR}/app/js"
cp -R "${ROOT_DIR}/app-webos-classic/assets" "${PUBLIC_DIR}/app/assets"

# Permanent production hosted origins for partner OEM TVs (/tv/{titan,vizio,vidaa,whale,tivo}/)
node "${ROOT_DIR}/platforms/build-web.mjs" all >/dev/null
mkdir -p "${PUBLIC_DIR}/tv"
for tv_target in titan vizio vidaa whale tivo; do
  cp -R "${ROOT_DIR}/build/tv/${tv_target}" "${PUBLIC_DIR}/tv/${tv_target}"
done

# Bilingual LG Seller Lounge Privacy Policy at /privacy-policy(.html)
cp "${ROOT_DIR}/docs/lg-store/privacy-policy.html" "${PUBLIC_DIR}/privacy-policy.html"

# A kit release is explicit; website-only deployment always preserves the latest live kit.
if [[ "${LOCAL_KIT}" == true ]]; then
  KIT_DIR="${ROOT_DIR}/build/team-test-kit"
else
  KIT_DIR="${KIT_STAGE}/kit"
  python3 "${ROOT_DIR}/platforms/restore-kit.py" "${KIT_DIR}"
fi
python3 "${ROOT_DIR}/platforms/kit_integrity.py" "${KIT_DIR}"
cp -R "${KIT_DIR}" "${PUBLIC_DIR}/test-kit"
python3 "${ROOT_DIR}/platforms/kit_integrity.py" "${PUBLIC_DIR}/test-kit"

echo "==> Deploying Cloudflare Worker (artcommonstv.rabblelabs.com + media.artcommonstv.rabblelabs.com/api/*)..."
(cd "${CF_DIR}" && wrangler deploy "$@")
