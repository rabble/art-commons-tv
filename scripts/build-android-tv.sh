#!/usr/bin/env bash
set -euo pipefail

root=$(cd -- "$(dirname -- "$0")/.." && pwd)
apk=${1:-"$root/dist/tv/art-commons-tv-android.apk"}
source_dir="$root/platforms/android/src/main"
android_sdk=${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}
if [[ -z "$android_sdk" ]]; then
    case $(uname -s) in
        Darwin) android_sdk="$HOME/Library/Android/sdk" ;;
        *) android_sdk="$HOME/Android/Sdk" ;;
    esac
fi
android_tools="$android_sdk/build-tools/${ANDROID_TV_BUILD_TOOLS_VERSION:-36.1.0}"
android_jar="$android_sdk/platforms/android-36/android.jar"
java_bin=${JAVA_HOME:+$JAVA_HOME/bin/}
legacy_keystore="$root/build/tv/android-signing/debug.keystore"
default_keystore="$legacy_keystore"
if git_dir=$(git -C "$root" rev-parse --path-format=absolute --git-common-dir 2>/dev/null); then
    default_keystore="$git_dir/art-commons-tv-test-signing/debug.keystore"
fi
keystore=${ANDROID_TV_DEBUG_KEYSTORE:-"$default_keystore"}

if [[ ! -x "$android_tools/aapt2" || ! -f "$android_jar" ]]; then
    printf 'Install Android SDK Platform 36 and Build Tools 36.1.0 or set ANDROID_HOME and ANDROID_TV_BUILD_TOOLS_VERSION.\n' >&2
    exit 1
fi

out_dir=$(dirname -- "$apk")
mkdir -p -- "$out_dir"
build_dir=$(mktemp -d "$out_dir/.android-tv-build.XXXXXX")
trap 'rm -rf -- "$build_dir"' EXIT

gallery="$build_dir/assets/gallery"
node "$root/platforms/build-web.mjs" android --out "$gallery"
node - "$gallery" "$root/platforms/android/src/android-bridge.js" <<'NODE'
const { readFileSync, writeFileSync } = require('node:fs');
const { join } = require('node:path');
const [gallery, bridgeSource] = process.argv.slice(2);
const index = join(gallery, 'index.html');
const html = readFileSync(index, 'utf8');
const config = /<script>(window\.COMMONS_TV_PLATFORM="android";)<\/script>/;
const match = html.match(config);
if (!match) throw new Error('Staged gallery is missing the Android platform selection');
// Keep the APK gallery compatible with its script-src 'self' policy.
writeFileSync(join(gallery, 'js/android-bridge.js'), `${match[1]}\n${readFileSync(bridgeSource, 'utf8')}`);
writeFileSync(index, html.replace(config, '<script src="js/android-bridge.js"></script>'));
NODE

mkdir -p -- "$build_dir/classes" "$build_dir/dex"
"${java_bin}javac" --release 8 -Xlint:-options -classpath "$android_jar" -d "$build_dir/classes" \
    "$source_dir/java/org/artcommonstv/android/GalleryActivity.java"
"${java_bin}jar" cf "$build_dir/classes.jar" -C "$build_dir/classes" .
"$android_tools/d8" --lib "$android_jar" --min-api 24 --output "$build_dir/dex" "$build_dir/classes.jar"

"$android_tools/aapt2" compile --dir "$source_dir/res" -o "$build_dir/resources.zip"
"$android_tools/aapt2" link -I "$android_jar" --manifest "$source_dir/AndroidManifest.xml" \
    --min-sdk-version 24 --target-sdk-version 36 --version-code 1 --version-name 1.0.0 \
    -A "$build_dir/assets" -o "$build_dir/unaligned.apk" "$build_dir/resources.zip"
apk_for_zip="$(cd -- "$build_dir" && pwd)/unaligned.apk"
(cd -- "$build_dir/dex" && zip -q "$apk_for_zip" classes.dex)
"$android_tools/zipalign" -f 4 "$build_dir/unaligned.apk" "$build_dir/aligned.apk"

if [[ ! -f "$keystore" ]]; then
    (umask 077 && mkdir -p -- "$(dirname -- "$keystore")")
    key_dir=$(mktemp -d "$(dirname -- "$keystore")/.android-debug-key.XXXXXX")
    trap 'rm -rf -- "$build_dir" "$key_dir"' EXIT
    if [[ -z ${ANDROID_TV_DEBUG_KEYSTORE:-} && -f "$legacy_keystore" ]]; then
        install -m 600 -- "$legacy_keystore" "$key_dir/debug.keystore"
    else
        (umask 077 && "${java_bin}keytool" -genkeypair -keystore "$key_dir/debug.keystore" \
            -storepass android -keypass android -alias androiddebugkey -keyalg RSA -keysize 2048 \
            -validity 10000 -dname 'CN=Android Debug,O=Art Commons TV')
    fi
    if ! ln -- "$key_dir/debug.keystore" "$keystore" && [[ ! -f "$keystore" ]]; then
        exit 1
    fi
fi

"$android_tools/apksigner" sign --ks "$keystore" --ks-key-alias androiddebugkey \
    --ks-pass pass:android --key-pass pass:android \
    --out "$build_dir/signed.apk" "$build_dir/aligned.apk"
"$android_tools/apksigner" verify "$build_dir/signed.apk"
"$android_tools/zipalign" -c 4 "$build_dir/signed.apk"
mv -f -- "$build_dir/signed.apk" "$apk"
python3 "$root/platforms/write-build-provenance.py" "$apk"
printf 'Built %s\n' "$apk"
