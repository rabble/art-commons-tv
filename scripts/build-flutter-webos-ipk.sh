#!/usr/bin/env bash
# Build an unsigned release .ipk for Commons Frame using the shared
# app-flutter/.devcontainer/Dockerfile (Ubuntu 22.04 + lg-flutter-webos + webOS NDK + ares CLI).
#
# Usage:
#   ./scripts/build-flutter-webos-ipk.sh
#   ./scripts/build-flutter-webos-ipk.sh --build-image
#   LG_FLUTTER_WEBOS_IMAGE=my-lg-image ./scripts/build-flutter-webos-ipk.sh
#   ./scripts/build-flutter-webos-ipk.sh --inside-container

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
APP_DIR="${REPO_ROOT}/app-flutter"
DEVCONTAINER_DIR="${APP_DIR}/.devcontainer"
DOCKERFILE_PATH="${DEVCONTAINER_DIR}/Dockerfile"
WEBOS_DIR="${APP_DIR}/webos"
DIST_DIR="${REPO_ROOT}/dist"
IMAGE_NAME="${LG_FLUTTER_WEBOS_IMAGE:-lg-flutter-webos:latest}"
TMP_BACKUP_DIR=""

cleanup_backup() {
  if [[ -n "${TMP_BACKUP_DIR:-}" && -d "${TMP_BACKUP_DIR}" ]]; then
    rm -rf "${TMP_BACKUP_DIR}"
  fi
}

build_devcontainer_image() {
  if [[ ! -f "${DOCKERFILE_PATH}" ]]; then
    echo "ERROR: Missing DevContainer Dockerfile at ${DOCKERFILE_PATH}." >&2
    exit 1
  fi

  echo "==> Building ${IMAGE_NAME} from ${DOCKERFILE_PATH} (first run downloads flutter-webos, @webos-tools/cli, & webOS NDK)..."
  if ! docker build \
    --platform=linux/amd64 \
    --build-arg "WEBOS_NDK_VERSION=${WEBOS_NDK_VERSION:-11.2.0}" \
    --build-arg "WEBOS_NDK_ACCEPT_EULA=${WEBOS_NDK_ACCEPT_EULA:-1}" \
    -t "${IMAGE_NAME}" \
    -f "${DOCKERFILE_PATH}" \
    "${DEVCONTAINER_DIR}"; then
    cat >&2 <<EOF
ERROR: Failed to build Docker image '${IMAGE_NAME}' from ${DOCKERFILE_PATH}.
Verify Docker Desktop is running with internet access (to clone lg-flutter-webos/flutter-webos,
install @webos-tools/cli, and download the webOS NDK), or pass a pre-built image via
LG_FLUTTER_WEBOS_IMAGE=<image>.
EOF
    exit 1
  fi
}

build_inside_container() {
  for cmd in flutter-webos ares-package; do
    if ! command -v "${cmd}" >/dev/null 2>&1; then
      cat >&2 <<EOF
ERROR: '${cmd}' was not found on PATH inside this environment.
Make sure you are running inside the app-flutter/.devcontainer environment
(built from app-flutter/.devcontainer/Dockerfile).
EOF
      exit 1
    fi
  done

  local ndk_env="${WEBOS_FLUTTER_NDK_ENV:-/opt/webos-ndk/active/env-setup}"
  if [[ ! -f "${ndk_env}" ]]; then
    echo "ERROR: webOS NDK env-setup not found at ${ndk_env}." >&2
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
  TMP_BACKUP_DIR="$(mktemp -d)"
  trap cleanup_backup EXIT
  cp "${WEBOS_DIR}/appinfo.json" "${TMP_BACKUP_DIR}/appinfo.json"
  cp "${WEBOS_DIR}/icon.png" "${TMP_BACKUP_DIR}/icon.png"
  cp "${WEBOS_DIR}/largeIcon.png" "${TMP_BACKUP_DIR}/largeIcon.png"
  cp "${WEBOS_DIR}/splash.png" "${TMP_BACKUP_DIR}/splash.png"

  cd "${APP_DIR}"

  if [[ ! -f "${WEBOS_DIR}/CMakeLists.txt" ]]; then
    echo "==> Scaffolding native webOS runner files via flutter-webos create..."
    flutter-webos create --platforms=webos .
  fi

  # Ensure curated appinfo.json + icons are active in webos/
  cp "${TMP_BACKUP_DIR}/appinfo.json" "${WEBOS_DIR}/appinfo.json"
  cp "${TMP_BACKUP_DIR}/icon.png" "${WEBOS_DIR}/icon.png"
  cp "${TMP_BACKUP_DIR}/largeIcon.png" "${WEBOS_DIR}/largeIcon.png"
  cp "${TMP_BACKUP_DIR}/splash.png" "${WEBOS_DIR}/splash.png"

  echo "==> Fetching Flutter dependencies..."
  flutter-webos pub get

  local -a build_cmd=(flutter-webos build webos --release)
  if [[ -n "${COMMONS_CDN_BASE_URL:-}" ]]; then
    build_cmd+=("--dart-define=COMMONS_CDN_BASE_URL=${COMMONS_CDN_BASE_URL}")
  fi

  echo "==> Building release webOS native .ipk..."
  "${build_cmd[@]}"

  local ipk_path
  ipk_path="$(find "${APP_DIR}/build/webos" -type f -name '*.ipk' -exec ls -t -- {} + 2>/dev/null | head -n 1 || true)"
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
    echo "Install Docker Desktop (or open app-flutter/ in VS Code DevContainers) and try again." >&2
    exit 1
  fi

  if ! docker info >/dev/null 2>&1; then
    echo "ERROR: Docker daemon is not running. Start Docker Desktop and re-run." >&2
    exit 1
  fi

  mkdir -p "${DIST_DIR}"

  if [[ "${1:-}" == "--build-image" ]] || ! docker image inspect "${IMAGE_NAME}" >/dev/null 2>&1; then
    build_devcontainer_image
  fi

  echo "==> Launching LG flutter-webos container (${IMAGE_NAME})..."
  local -a docker_args=(
    run --rm
    --platform=linux/amd64
    -v "${REPO_ROOT}:/workspace"
    -w /workspace
  )
  if [[ "$(uname -s)" == "Linux" ]]; then
    docker_args+=(-u "$(id -u):$(id -g)")
  fi
  if [[ -n "${COMMONS_CDN_BASE_URL:-}" ]]; then
    docker_args+=(-e "COMMONS_CDN_BASE_URL=${COMMONS_CDN_BASE_URL}")
  fi

  docker "${docker_args[@]}" \
    "${IMAGE_NAME}" \
    bash /workspace/scripts/build-flutter-webos-ipk.sh --inside-container
}

main "$@"
