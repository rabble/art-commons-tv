#!/usr/bin/env bash
# Verify every app-webos-classic/js/*.js file parses as ES2019 (LG webOS / Chromium 79).
# Usage: ./scripts/check-es2019.sh [file.js ...]   (defaults to app-webos-classic/js/*.js)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
ACORN_PKG="acorn@8"

if [[ $# -gt 0 ]]; then
  files=("$@")
else
  files=("${REPO_ROOT}"/app-webos-classic/js/*.js)
fi

if [[ ${#files[@]} -eq 0 || ! -f "${files[0]}" ]]; then
  echo "ERROR: no JavaScript files to check" >&2
  exit 1
fi

# Resolve the acorn CLI once (npx caches it) so npm/network errors are not reported as parse errors.
ACORN_BIN="$(npx --yes -p "${ACORN_PKG}" -c 'command -v acorn' | tail -n 1)"
if [[ -z "${ACORN_BIN}" || ! -x "${ACORN_BIN}" ]]; then
  echo "ERROR: could not resolve ${ACORN_PKG} via npx" >&2
  exit 2
fi

failed=0
for file in "${files[@]}"; do
  if "${ACORN_BIN}" --ecma2019 --silent "${file}"; then
    echo "ok   ${file#"${REPO_ROOT}"/}"
  else
    echo "FAIL ${file#"${REPO_ROOT}"/} is not valid ES2019" >&2
    failed=1
  fi
done

exit "${failed}"
