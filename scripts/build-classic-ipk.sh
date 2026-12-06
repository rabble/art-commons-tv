#!/usr/bin/env bash
# Package app-webos-classic/ into an unsigned installable LG webOS .ipk.
# Uses ares-package if installed; otherwise assembles a valid Debian ar/tar.gz
# .ipk natively on macOS or Linux with zero LG CLI dependency.
#
# Usage:
#   ./scripts/build-classic-ipk.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
APP_DIR="${REPO_ROOT}/app-webos-classic"
DIST_DIR="${REPO_ROOT}/dist"
APPINFO_PATH="${APP_DIR}/appinfo.json"

for required in "${APPINFO_PATH}" "${APP_DIR}/index.html" "${APP_DIR}/assets/icon.png" "${APP_DIR}/assets/largeIcon.png" "${APP_DIR}/assets/splash.png"; do
  if [[ ! -f "${required}" ]]; then
    echo "ERROR: Missing required file: ${required}" >&2
    exit 1
  fi
done

read_appinfo_field() {
  local key="$1"
  python3 - "$APPINFO_PATH" "$key" <<'PY'
import json, sys
with open(sys.argv[1], "r", encoding="utf-8") as fh:
    data = json.load(fh)
val = data.get(sys.argv[2], "")
print(val if isinstance(val, str) else "")
PY
}

APP_ID="$(read_appinfo_field id)"
APP_VERSION="$(read_appinfo_field version)"
APP_TYPE="$(read_appinfo_field type)"
APP_TITLE="$(read_appinfo_field title)"

if [[ -z "${APP_ID}" || -z "${APP_VERSION}" ]]; then
  echo "ERROR: appinfo.json must define non-empty 'id' and 'version'." >&2
  exit 1
fi

mkdir -p "${DIST_DIR}"
IPK_NAME="${APP_ID}_${APP_VERSION}_all.ipk"
OUT_IPK="${DIST_DIR}/${IPK_NAME}"

STAGING_DIR="$(mktemp -d)"
trap 'rm -rf "${STAGING_DIR}"' EXIT

APP_STAGE="${STAGING_DIR}/app"
mkdir -p "${APP_STAGE}"

# Stage app payload excluding tests and OS junk
tar -C "${APP_DIR}" \
  --exclude='tests' \
  --exclude='tests/*' \
  --exclude='.DS_Store' \
  --exclude='._*' \
  -cf - . | tar -C "${APP_STAGE}" -xf -

if command -v ares-package >/dev/null 2>&1; then
  echo "==> Packaging classic webOS app via ares-package..."
  ares-package --no-minify -o "${DIST_DIR}" "${APP_STAGE}"
  if [[ ! -f "${OUT_IPK}" ]]; then
    BUILT_IPK="$(find "${DIST_DIR}" -maxdepth 1 -type f -name "${APP_ID}_*.ipk" | head -n 1 || true)"
    if [[ -n "${BUILT_IPK}" && "${BUILT_IPK}" != "${OUT_IPK}" ]]; then
      mv "${BUILT_IPK}" "${OUT_IPK}"
    fi
  fi
else
  echo "==> ares-package not found; building standard Debian ar .ipk natively..."
  for tool in ar tar gzip; do
    if ! command -v "${tool}" >/dev/null 2>&1; then
      echo "ERROR: Required build tool '${tool}' not found." >&2
      exit 1
    fi
  done

  PKG_WORK="${STAGING_DIR}/pkg"
  DATA_ROOT="${PKG_WORK}/data_root"
  CONTROL_ROOT="${PKG_WORK}/control_root"
  INSTALL_REL="usr/palm/applications/${APP_ID}"
  mkdir -p "${DATA_ROOT}/${INSTALL_REL}" "${CONTROL_ROOT}"

  cp -R "${APP_STAGE}/." "${DATA_ROOT}/${INSTALL_REL}/"

  # Compute installed size in KiB cleanly across macOS and Linux
  INSTALLED_SIZE_KB="$(du -sk "${DATA_ROOT}" | awk '{print $1}')"

  printf '2.0\n' > "${PKG_WORK}/debian-binary"

  cat > "${CONTROL_ROOT}/control" <<EOF
Package: ${APP_ID}
Version: ${APP_VERSION}
Section: misc
Priority: optional
Architecture: all
Installed-Size: ${INSTALLED_SIZE_KB}
Maintainer: Art Commons TV Nonprofit <commons@commonsframe.org>
Description: ${APP_TITLE} - Free Public Domain Art Gallery for LG webOS TVs
webOS-Package-Format-Version: 2
webOS-Application-Type: ${APP_TYPE:-web}
EOF

  export COPYFILE_DISABLE=1
  TAR_FLAGS=()
  if tar --version 2>&1 | grep -qi "bsdtar"; then
    TAR_FLAGS+=(--no-xattrs --no-mac-metadata --format ustar --uid 0 --gid 0 --uname root --gname root)
  else
    TAR_FLAGS+=(--numeric-owner --owner=0 --group=0)
  fi

  tar "${TAR_FLAGS[@]}" -czf "${PKG_WORK}/control.tar.gz" -C "${CONTROL_ROOT}" ./control
  tar "${TAR_FLAGS[@]}" -czf "${PKG_WORK}/data.tar.gz" -C "${DATA_ROOT}" .

  rm -f "${OUT_IPK}"
  (
    cd "${PKG_WORK}"
    ar -rc "${OUT_IPK}" debian-binary control.tar.gz data.tar.gz
  )
fi

if [[ ! -f "${OUT_IPK}" ]]; then
  echo "ERROR: Expected .ipk was not created at ${OUT_IPK}." >&2
  exit 1
fi

echo "==> Built classic webOS IPK: ${OUT_IPK}"
ls -lh "${OUT_IPK}"
