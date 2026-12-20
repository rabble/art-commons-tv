#!/usr/bin/env bash
# Build release-signed Android TV artifacts for Google Play (.aab) and Amazon Appstore / Fire TV (.apk).
#
# Keystore handling (NEVER stored inside git):
#   Default location: ~/.config/art-commons-tv/android-release.jks (+ android-release.env, chmod 600).
#   Override via env vars: ANDROID_KEYSTORE, ANDROID_KEY_ALIAS, ANDROID_STORE_PASS, ANDROID_KEY_PASS.
#
# Usage:
#   ./scripts/build-android-release.sh [--version-code 2] [--version-name 1.0.1]

set -euo pipefail

VERSION_CODE="2"
VERSION_NAME="1.0.1"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --version-code) VERSION_CODE="$2"; shift 2 ;;
    --version-name) VERSION_NAME="$2"; shift 2 ;;
    *) echo "Unknown argument: $1" >&2; exit 2 ;;
  esac
done

ROOT="$(cd -- "$(dirname -- "$0")/.." && pwd)"
SOURCE_DIR="$ROOT/platforms/android/src/main"
OUT_DIR="$ROOT/dist/store/android"
APK_OUT="$OUT_DIR/art-commons-tv-${VERSION_NAME}-release.apk"
AAB_OUT="$OUT_DIR/art-commons-tv-${VERSION_NAME}-release.aab"

ANDROID_SDK="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}"
if [[ -z "$ANDROID_SDK" ]]; then
  case "$(uname -s)" in
    Darwin) ANDROID_SDK="$HOME/Library/Android/sdk" ;;
    *) ANDROID_SDK="$HOME/Android/Sdk" ;;
  esac
fi

ANDROID_TOOLS="$ANDROID_SDK/build-tools/${ANDROID_TV_BUILD_TOOLS_VERSION:-36.1.0}"
ANDROID_JAR="$ANDROID_SDK/platforms/android-36/android.jar"
JAVA_BIN="${JAVA_HOME:+$JAVA_HOME/bin/}"

for req in "$ANDROID_TOOLS/aapt2" "$ANDROID_TOOLS/d8" "$ANDROID_TOOLS/zipalign" "$ANDROID_TOOLS/apksigner"; do
  if [[ ! -x "$req" ]]; then
    echo "ERROR: Missing Android Build Tools binary: $req" >&2
    exit 1
  fi
done
if [[ ! -f "$ANDROID_JAR" ]]; then
  echo "ERROR: Missing Android platform jar: $ANDROID_JAR" >&2
  exit 1
fi
if ! command -v bundletool >/dev/null 2>&1; then
  echo "ERROR: 'bundletool' is required to assemble Google Play .aab bundles (brew install bundletool)." >&2
  exit 1
fi

# Resolve or create the release upload keystore outside the git workspace.
# Prefer the enrolled Google Play upload keystore (~/.artcommonstv-signing/keystore.properties)
# if present and no explicit ANDROID_KEYSTORE override was supplied.
PLAY_SIGNING_PROPS="$HOME/.artcommonstv-signing/keystore.properties"
KEY_DIR="$HOME/.config/art-commons-tv"
KEY_ENV="$KEY_DIR/android-release.env"
KEYSTORE="${ANDROID_KEYSTORE:-}"
KEY_ALIAS="${ANDROID_KEY_ALIAS:-}"

if [[ -z "$KEYSTORE" && -f "$PLAY_SIGNING_PROPS" ]]; then
  while IFS='=' read -r prop_k prop_v; do
    prop_k="${prop_k//[[:space:]]/}"
    prop_v="${prop_v%$'\r'}"
    case "$prop_k" in
      storeFile) [[ -z "$KEYSTORE" ]] && KEYSTORE="$prop_v" ;;
      keyAlias) [[ -z "$KEY_ALIAS" ]] && KEY_ALIAS="$prop_v" ;;
      storePassword) [[ -z "${ANDROID_STORE_PASS:-}" ]] && ANDROID_STORE_PASS="$prop_v" ;;
      keyPassword) [[ -z "${ANDROID_KEY_PASS:-}" ]] && ANDROID_KEY_PASS="$prop_v" ;;
    esac
  done < "$PLAY_SIGNING_PROPS"
  if [[ -n "$KEYSTORE" && "$KEYSTORE" != /* ]]; then
    KEYSTORE="$HOME/.artcommonstv-signing/$KEYSTORE"
  fi
fi

KEYSTORE="${KEYSTORE:-$KEY_DIR/android-release.jks}"
KEY_ALIAS="${KEY_ALIAS:-artcommonstv-upload}"

if [[ -z "${ANDROID_STORE_PASS:-}" && -f "$KEY_ENV" ]]; then
  # shellcheck disable=SC1090
  source "$KEY_ENV"
fi

if [[ ! -f "$KEYSTORE" ]]; then
  echo "==> Generating new Android release upload keystore at $KEYSTORE (chmod 600)..."
  (umask 077 && mkdir -p "$KEY_DIR")
  STORE_PASS="${ANDROID_STORE_PASS:-$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')}"
  KEY_PASS="${ANDROID_KEY_PASS:-$STORE_PASS}"
  (umask 077 && "${JAVA_BIN}keytool" -genkeypair \
    -keystore "$KEYSTORE" \
    -storetype PKCS12 \
    -storepass "$STORE_PASS" \
    -keypass "$KEY_PASS" \
    -alias "$KEY_ALIAS" \
    -keyalg RSA -keysize 4096 \
    -validity 10000 \
    -dname "CN=Art Commons TV, OU=Release Engineering, O=Rabble Labs, L=Wellington, C=NZ")
  (umask 077 && cat > "$KEY_ENV" <<EOF
ANDROID_KEYSTORE="$KEYSTORE"
ANDROID_KEY_ALIAS="$KEY_ALIAS"
ANDROID_STORE_PASS="$STORE_PASS"
ANDROID_KEY_PASS="$KEY_PASS"
EOF
  )
  chmod 600 "$KEYSTORE" "$KEY_ENV"
  echo "IMPORTANT: Back up $KEYSTORE and $KEY_ENV to your password manager (1Password) before uploading to Google Play!"
else
  STORE_PASS="${ANDROID_STORE_PASS:-}"
  KEY_PASS="${ANDROID_KEY_PASS:-$STORE_PASS}"
  if [[ -z "$STORE_PASS" ]]; then
    echo "ERROR: Set ANDROID_STORE_PASS (or keep $KEY_ENV) to sign with $KEYSTORE." >&2
    exit 1
  fi
fi

mkdir -p "$OUT_DIR"
BUILD_DIR="$(mktemp -d "$OUT_DIR/.android-release-build.XXXXXX")"
trap 'rm -rf -- "$BUILD_DIR"' EXIT

# 1. Stage latest web gallery for Android
GALLERY="$BUILD_DIR/assets/gallery"
node "$ROOT/platforms/build-web.mjs" android --out "$GALLERY"
node - "$GALLERY" "$ROOT/platforms/android/src/android-bridge.js" <<'NODE'
const { readFileSync, writeFileSync } = require('node:fs');
const { join } = require('node:path');
const [gallery, bridgeSource] = process.argv.slice(2);
const index = join(gallery, 'index.html');
const html = readFileSync(index, 'utf8');
const config = /<script>(window\.COMMONS_TV_PLATFORM="android";)<\/script>/;
const match = html.match(config);
if (!match) throw new Error('Staged gallery is missing the Android platform selection');
writeFileSync(join(gallery, 'js/android-bridge.js'), `${match[1]}\n${readFileSync(bridgeSource, 'utf8')}`);
writeFileSync(index, html.replace(config, '<script src="js/android-bridge.js"></script>'));
NODE

# 2. Compile Java Activity, WebView host, and DreamService -> DEX (minSdk 24, targetSdk 36)
mkdir -p "$BUILD_DIR/classes" "$BUILD_DIR/dex"
"${JAVA_BIN}javac" --release 8 -Xlint:-options -classpath "$ANDROID_JAR" -d "$BUILD_DIR/classes" \
  "$SOURCE_DIR/java/org/artcommonstv/android/"*.java
"${JAVA_BIN}jar" cf "$BUILD_DIR/classes.jar" -C "$BUILD_DIR/classes" .
"$ANDROID_TOOLS/d8" --release --lib "$ANDROID_JAR" --min-api 24 --output "$BUILD_DIR/dex" "$BUILD_DIR/classes.jar"

# 3. Compile Android resources once
"$ANDROID_TOOLS/aapt2" compile --dir "$SOURCE_DIR/res" -o "$BUILD_DIR/resources.zip"

# 4. Build release-signed APK (Amazon Appstore / Fire TV & direct sideload)
"$ANDROID_TOOLS/aapt2" link -I "$ANDROID_JAR" --manifest "$SOURCE_DIR/AndroidManifest.xml" \
  --min-sdk-version 24 --target-sdk-version 36 \
  --version-code "$VERSION_CODE" --version-name "$VERSION_NAME" \
  -A "$BUILD_DIR/assets" -o "$BUILD_DIR/unaligned.apk" "$BUILD_DIR/resources.zip"
(cd "$BUILD_DIR/dex" && zip -q "$BUILD_DIR/unaligned.apk" classes.dex)
"$ANDROID_TOOLS/zipalign" -f 4 "$BUILD_DIR/unaligned.apk" "$BUILD_DIR/aligned.apk"
"$ANDROID_TOOLS/apksigner" sign \
  --ks "$KEYSTORE" \
  --ks-key-alias "$KEY_ALIAS" \
  --ks-pass "pass:$STORE_PASS" \
  --key-pass "pass:$KEY_PASS" \
  --out "$BUILD_DIR/release.apk" "$BUILD_DIR/aligned.apk"
"$ANDROID_TOOLS/apksigner" verify --verbose "$BUILD_DIR/release.apk" >/dev/null
"$ANDROID_TOOLS/zipalign" -c 4 "$BUILD_DIR/release.apk"
mv -f "$BUILD_DIR/release.apk" "$APK_OUT"

# 5. Build release-signed AAB (Google Play Android TV / Google TV)
"$ANDROID_TOOLS/aapt2" link --proto-format -I "$ANDROID_JAR" --manifest "$SOURCE_DIR/AndroidManifest.xml" \
  --min-sdk-version 24 --target-sdk-version 36 \
  --version-code "$VERSION_CODE" --version-name "$VERSION_NAME" \
  -A "$BUILD_DIR/assets" -o "$BUILD_DIR/base-proto.apk" "$BUILD_DIR/resources.zip"

BASE_STAGE="$BUILD_DIR/base_module"
mkdir -p "$BASE_STAGE/manifest" "$BASE_STAGE/dex"
unzip -q "$BUILD_DIR/base-proto.apk" -d "$BUILD_DIR/proto_unpacked"
mv "$BUILD_DIR/proto_unpacked/AndroidManifest.xml" "$BASE_STAGE/manifest/AndroidManifest.xml"
mv "$BUILD_DIR/proto_unpacked/resources.pb" "$BASE_STAGE/resources.pb"
[[ -d "$BUILD_DIR/proto_unpacked/res" ]] && mv "$BUILD_DIR/proto_unpacked/res" "$BASE_STAGE/res"
[[ -d "$BUILD_DIR/proto_unpacked/assets" ]] && mv "$BUILD_DIR/proto_unpacked/assets" "$BASE_STAGE/assets"
cp "$BUILD_DIR/dex/classes.dex" "$BASE_STAGE/dex/classes.dex"

(cd "$BASE_STAGE" && zip -qr "$BUILD_DIR/base.zip" .)
bundletool build-bundle --modules="$BUILD_DIR/base.zip" --output="$BUILD_DIR/unsigned.aab"

"${JAVA_BIN}jarsigner" -sigalg SHA256withRSA -digestalg SHA-256 \
  -keystore "$KEYSTORE" \
  -storepass "$STORE_PASS" \
  -keypass "$KEY_PASS" \
  -signedjar "$BUILD_DIR/release.aab" \
  "$BUILD_DIR/unsigned.aab" \
  "$KEY_ALIAS" >/dev/null

VERIFY_OUT="$("${JAVA_BIN}jarsigner" -verify "$BUILD_DIR/release.aab")"
if ! grep -q "jar verified." <<< "$VERIFY_OUT"; then
  echo "ERROR: jarsigner verification failed: $VERIFY_OUT" >&2
  exit 1
fi
bundletool validate --bundle="$BUILD_DIR/release.aab"
mv -f "$BUILD_DIR/release.aab" "$AAB_OUT"

# Print artifact checksums and public certificate SHA-256 fingerprint (safe to share)
echo ""
echo "==> Release Android TV artifacts built & verified:"
ls -lh "$APK_OUT" "$AAB_OUT"
shasum -a 256 "$APK_OUT" "$AAB_OUT"
echo "==> Signing certificate public SHA-256 fingerprint:"
"${JAVA_BIN}keytool" -list -v -keystore "$KEYSTORE" -storepass "$STORE_PASS" -alias "$KEY_ALIAS" 2>/dev/null | grep -E "SHA256:|SHA1:|Valid from:"
