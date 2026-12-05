#!/usr/bin/env bash
# Build an unsigned release .ipk for Commons Frame using LG's official
# lg-flutter-webos Ubuntu 24.04 toolchain / DevContainer.
#
# Usage:
#   ./scripts/build-flutter-webos-ipk.sh
#   LG_FLUTTER_WEBOS_IMAGE=my-lg-image ./scripts/build-flutter-webos-ipk.sh
#   ./scripts/build-flutter-webos-ipk.sh --inside-container

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
APP_DIR="${REPO_ROOT}/app-flutter"
WEBOS_DIR="${APP_DIR}/webos"
DIST_DIR="${REPO_ROOT}/dist"
IMAGE_NAME="${LG_FLUTTER_WEBOS_IMAGE:-lg-flutter-webos:latest}"

print_image_help() {
  cat >&2 <<EOF
ERROR: Docker image '${IMAGE_NAME}' was not found locally.

LG's webOS Native Development Kit (NDK) requires an Ubuntu Linux container
built from LG's official DevContainer repository:
  https://github.com/lg-flutter-webos/devcontainer

First-time setup:
  1. Clone LG's official devcontainer repo:
       git clone https://github.com/lg-flutter-webos/devcontainer.git /tmp/lg-flutter-webos-devcontainer
  2. Accept the LG webOS NDK EULA and build the image:
       cd /tmp/lg-flutter-webos-devcontainer
       echo "WEBOS_NDK_ACCEPT_EULA=1" > .devcontainer/.env
       docker build --platform=linux/amd64 -t ${IMAGE_NAME} -f .devcontainer/Dockerfile .
  3. Re-run this build script from the repository root:
       ./scripts/build-flutter-webos-ipk.sh

Alternatively, open 'app-flutter/' in VS Code with the LG DevContainer
or pass an existing image name via LG_FLUTTER_WEBOS_IMAGE=<image>.
EOF
}

build_inside_container() {
  if ! command -v flutter-webos >/dev/null 2>&1; then
    cat >&2 <<EOF
ERROR: 'flutter-webos' CLI was not found on PATH inside this environment.
Make sure you are running inside the LG flutter-webos DevContainer
(https://github.com/lg-flutter-webos/devcontainer) or have added
flutter-webos/bin to PATH.
EOF
    exit 1
  fi

  for required in appinfo.json icon.png largeIcon.png splash.png; do
    if [[ ! -f "${WEBOS_DIR}/${required}" ]]; then
      echo "ERROR: Missing ${WEBOS_DIR}/${required}. Run 'uv run --with pillow python3 scripts/generate-icons.py' first." >&2
      exit 1
    fi
  done

  mkdir -p "${DIST_DIR}"

  # Preserve our curated webos/appinfo.json and icon/splash PNGs in case
  # flutter-webos create is needed to scaffold webos/ runner build files.
  local tmp_backup
  tmp_backup="$(mktemp -d)"
  trap 'rm -rf "${tmp_backup}"' RETURN
  cp "${WEBOS_DIR}/appinfo.json" "${tmp_backup}/appinfo.json"
  cp "${WEBOS_DIR}/icon.png" "${tmp_backup}/icon.png"
  cp "${WEBOS_DIR}/largeIcon.png" "${tmp_backup}/largeIcon.png"
  cp "${WEBOS_DIR}/splash.png" "${tmp_backup}/splash.png"

  cd "${APP_DIR}"

  if [[ ! -f "${WEBOS_DIR}/CMakeLists.txt" ]]; then
    echo "==> Scaffolding native webOS runner files via flutter-webos create..."
    flutter-webos create --platforms=webos .
  fi

  # Ensure curated appinfo.json + icons are active in webos/
  cp "${tmp_backup}/appinfo.json" "${WEBOS_DIR}/appinfo.json"
  cp "${tmp_backup}/icon.png" "${WEBOS_DIR}/icon.png"
  cp "${tmp_backup}/largeIcon.png" "${WEBOS_DIR}/largeIcon.png"
  cp "${tmp_backup}/splash.png" "${WEBOS_DIR}/splash.png"

  echo "==> Fetching Flutter dependencies..."
  flutter-webos pub get

  echo "==> Building release webOS native .ipk..."
  flutter-webos build webos --release

  local ipk_path
  ipk_path="$(find "${APP_DIR}/build/webos" -type f -name '*.ipk' | head -n 1 || true)"
  if [[ -z "${ipk_path}" ]]; then
    echo "ERROR: flutter-webos build completed, but no .ipk file was found under ${APP_DIR}/build/webos." >&2
    exit 1
  fi

  local dest_path="${DIST_DIR}/$(basename "${ipk_path}")"
  cp "${ipk_path}" "${dest_path}"
  echo "==> Packaged native flutter-webos IPK: ${dest_path}"
}

main() {
  if [[ "${1:-}" == "--inside-container" ]] || command -v flutter-webos >/dev/null 2>&1; then
    build_inside_container
    exit 0
  fi

  if ! command -v docker >/dev/null 2>&1; then
    echo "ERROR: Docker is required to build the native flutter-webos .ipk on macOS/non-SDK hosts." >&2
    echo "Install Docker Desktop (or run directly inside LG's Ubuntu DevContainer) and try again." >&2
    exit 1
  fi

  if ! docker info >/dev/null 2>&1; then
    echo "ERROR: Docker daemon is not running. Start Docker Desktop and re-run." >&2
    exit 1
  fi

  if ! docker image inspect "${IMAGE_NAME}" >/dev/null 2>&1; then
    print_image_help
    exit 1
  fi

  echo "==> Launching LG flutter-webos container (${IMAGE_NAME})..."
  docker run --rm \
    --platform=linux/amd64 \
    -v "${REPO_ROOT}:/workspace" \
    -w /workspace \
    "${IMAGE_NAME}" \
    bash /workspace/scripts/build-flutter-webos-ipk.sh --inside-container
}

main "$@"
