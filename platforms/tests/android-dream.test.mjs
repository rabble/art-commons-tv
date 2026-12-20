import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { mkdtemp, readdir, readFile, rm, writeFile } from 'node:fs/promises';
import { homedir, tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = resolve(fileURLToPath(new URL('../..', import.meta.url)));
const ANDROID_MAIN = join(ROOT, 'platforms/android/src/main');
const JAVA_DIR = join(ANDROID_MAIN, 'java/org/artcommonstv/android');
const MANIFEST_PATH = join(ANDROID_MAIN, 'AndroidManifest.xml');
const DREAM_XML_PATH = join(ANDROID_MAIN, 'res/xml/gallery_dream.xml');
const ADAPTIVE_ICON_XML_PATH = join(ANDROID_MAIN, 'res/drawable-anydpi-v26/tv_icon.xml');
const COLORS_XML_PATH = join(ANDROID_MAIN, 'res/values/colors.xml');
const RELEASE_SCRIPT_PATH = join(ROOT, 'scripts/build-android-release.sh');
const HOST_JAVA_PATH = join(JAVA_DIR, 'GalleryWebViewHost.java');
const DREAM_JAVA_PATH = join(JAVA_DIR, 'GalleryDreamService.java');
const ACTIVITY_JAVA_PATH = join(JAVA_DIR, 'GalleryActivity.java');
const README_PATH = join(ROOT, 'platforms/android/README.md');

function findAndroidSdk() {
  const candidates = [
    process.env.ANDROID_HOME,
    process.env.ANDROID_SDK_ROOT,
    join(homedir(), 'Library/Android/sdk'),
    join(homedir(), 'Android/Sdk'),
  ].filter(Boolean);

  for (const sdk of candidates) {
    const platformsDir = join(sdk, 'platforms');
    const buildToolsDir = join(sdk, 'build-tools');
    if (!existsSync(platformsDir)) continue;

    let androidJar = join(platformsDir, 'android-36/android.jar');
    if (!existsSync(androidJar)) {
      androidJar = null;
      for (const api of [36, 35, 34, 33, 31]) {
        const candidate = join(platformsDir, `android-${api}/android.jar`);
        if (existsSync(candidate)) {
          androidJar = candidate;
          break;
        }
      }
    }
    if (!androidJar) continue;

    let aapt2 = null;
    if (existsSync(buildToolsDir)) {
      const preferred = join(buildToolsDir, process.env.ANDROID_TV_BUILD_TOOLS_VERSION || '36.1.0', 'aapt2');
      if (existsSync(preferred)) {
        aapt2 = preferred;
      } else {
        for (const ver of ['36.1.0', '36.0.0', '35.0.0']) {
          const candidate = join(buildToolsDir, ver, 'aapt2');
          if (existsSync(candidate)) {
            aapt2 = candidate;
            break;
          }
        }
      }
    }
    return { sdk, androidJar, aapt2 };
  }
  return null;
}

function hasWorkingJavac() {
  try {
    execFileSync('javac', ['-version'], { stdio: 'pipe' });
    return true;
  } catch {
    return false;
  }
}

test('AndroidManifest.xml declares GalleryDreamService with BIND_DREAM_SERVICE and dream metadata', async () => {
  const manifest = await readFile(MANIFEST_PATH, 'utf8');

  const serviceMatch = manifest.match(/<service\b[\s\S]*?<\/service>/);
  assert.ok(serviceMatch, 'AndroidManifest.xml must declare a <service> block');
  const serviceBlock = serviceMatch[0];

  assert.match(serviceBlock, /android:name="\.GalleryDreamService"/);
  assert.match(serviceBlock, /android:exported="true"/);
  assert.match(serviceBlock, /android:label="@string\/app_name"/);
  assert.match(serviceBlock, /android:permission="android\.permission\.BIND_DREAM_SERVICE"/);
  assert.match(serviceBlock, /<action\s+android:name="android\.service\.dreams\.DreamService"\s*\/>/);
  assert.match(serviceBlock, /<category\s+android:name="android\.intent\.category\.DEFAULT"\s*\/>/);
  assert.match(serviceBlock, /<meta-data[\s\S]*?android:name="android\.service\.dream"[\s\S]*?android:resource="@xml\/gallery_dream"[\s\S]*?\/>/);
});

test('gallery_dream.xml exists, is valid XML, and links settingsActivity to GalleryActivity', async () => {
  const xml = await readFile(DREAM_XML_PATH, 'utf8');
  assert.match(xml, /<dream\b/);
  assert.match(xml, /xmlns:android="http:\/\/schemas\.android\.com\/apk\/res\/android"/);
  assert.match(xml, /android:settingsActivity="org\.artcommonstv\.android\/\.GalleryActivity"/);

  // Validate well-formed XML via Python's stdlib ElementTree
  execFileSync('python3', [
    '-c',
    'import sys, xml.etree.ElementTree as ET; root = ET.parse(sys.argv[1]).getroot(); assert root.tag == "dream"',
    DREAM_XML_PATH,
  ], { stdio: 'pipe' });
});

test('GalleryWebViewHost enforces CSP, HTTPS asset host, screensaver allowlist, and audio focus safety', async () => {
  const src = await readFile(HOST_JAVA_PATH, 'utf8');

  // HTTPS-only asset host and allowed URLs
  assert.match(src, /ASSET_HOST\s*=\s*"appassets\.androidplatform\.net"/);
  assert.match(src, /"https:\/\/"\s*\+\s*ASSET_HOST\s*\+\s*"\/gallery\/"/);
  assert.match(src, /GALLERY_URL\s*=\s*ASSET_BASE\s*\+\s*"index\.html"/);
  assert.match(src, /SCREENSAVER_URL\s*=\s*GALLERY_URL\s*\+\s*"\?mode=screensaver"|SCREENSAVER_URL\s*=\s*ASSET_BASE\s*\+\s*"index\.html\?mode=screensaver"/);

  // Strict CSP allowing both catalog/media API and phone-remote pairing origin
  assert.match(src, /CONTENT_SECURITY_POLICY/);
  assert.match(src, /default-src 'none'/);
  assert.match(src, /script-src 'self'/);
  assert.match(src, /connect-src 'self' https:\/\/media\.artcommonstv\.rabblelabs\.com https:\/\/artcommonstv\.rabblelabs\.com/);
  assert.match(src, /frame-src 'none'/);
  assert.match(src, /frame-ancestors 'none'/);
  assert.match(src, /headers\.put\("Content-Security-Policy",\s*CONTENT_SECURITY_POLICY\)/);

  // Security WebSettings flags
  assert.match(src, /setAllowContentAccess\(false\)/);
  assert.match(src, /setAllowFileAccess\(false\)/);
  assert.match(src, /setAllowFileAccessFromFileURLs\(false\)/);
  assert.match(src, /setAllowUniversalAccessFromFileURLs\(false\)/);
  assert.match(src, /setMixedContentMode\(WebSettings\.MIXED_CONTENT_NEVER_ALLOW\)/);

  // Audio focus safety: require user gesture for media and never grab AudioManager focus
  assert.match(src, /setMediaPlaybackRequiresUserGesture\(true\)/);

  // Safe _native/exit callback
  assert.match(src, /EXIT_URL\s*=\s*ASSET_BASE\s*\+\s*"_native\/exit"/);
  assert.match(src, /Runnable\s+onExit/);

  // Path traversal defense
  assert.match(src, /contains\("\.\."\)|endsWith\("\/\.\."\)/);
});

test('no Android Java source requests AudioManager audio focus', async () => {
  const entries = await readdir(JAVA_DIR);
  const javaFiles = entries.filter((f) => f.endsWith('.java'));
  assert.ok(javaFiles.includes('GalleryWebViewHost.java'));
  assert.ok(javaFiles.includes('GalleryDreamService.java'));
  assert.ok(javaFiles.includes('GalleryActivity.java'));

  for (const file of javaFiles) {
    const src = await readFile(join(JAVA_DIR, file), 'utf8');
    assert.doesNotMatch(src, /AudioManager/, `${file} must not reference AudioManager`);
    assert.doesNotMatch(src, /requestAudioFocus/, `${file} must not request audio focus`);
    assert.doesNotMatch(src, /AudioFocusRequest/, `${file} must not build an AudioFocusRequest`);
  }
});

test('GalleryDreamService implements DreamService lifecycle, ambient settings, Back key, and teardown', async () => {
  const src = await readFile(DREAM_JAVA_PATH, 'utf8');

  assert.match(src, /extends\s+DreamService\b/);
  assert.match(src, /void\s+onAttachedToWindow\s*\(\s*\)/);
  assert.match(src, /setInteractive\(true\)/);
  assert.match(src, /setFullscreen\(true\)/);
  assert.match(src, /setScreenBright\(false\)/);
  assert.match(src, /GalleryWebViewHost\.createWebView\(/);
  assert.match(src, /GalleryWebViewHost\.SCREENSAVER_URL/);
  assert.match(src, /void\s+onDreamingStarted\s*\(\s*\)/);
  assert.match(src, /\.onResume\(\)/);
  assert.match(src, /void\s+onDreamingStopped\s*\(\s*\)/);
  assert.match(src, /\.onPause\(\)/);
  assert.match(src, /void\s+onDetachedFromWindow\s*\(\s*\)/);
  assert.match(src, /destroyWebView\(|\.destroy\(\)/);
  assert.match(src, /boolean\s+dispatchKeyEvent\s*\(\s*KeyEvent\b/);
  assert.match(src, /KeyEvent\.KEYCODE_BACK/);
  assert.match(src, /GalleryWebViewHost\.dispatchBack\(|CommonsTVPlatform\.dispatchBack\(/);
});

test('GalleryActivity delegates WebView construction and client to GalleryWebViewHost', async () => {
  const src = await readFile(ACTIVITY_JAVA_PATH, 'utf8');

  assert.match(src, /GalleryWebViewHost\.createWebView\(/);
  assert.match(src, /GalleryWebViewHost\.GALLERY_URL/);
  assert.doesNotMatch(src, /class\s+GalleryClient\b/, 'GalleryActivity should share GalleryWebViewHost instead of duplicating WebViewClient');
  assert.doesNotMatch(src, /CONTENT_SECURITY_POLICY/, 'CSP should live in GalleryWebViewHost');
});

test('AndroidManifest.xml declares adaptive TV launcher icon, roundIcon, and xhdpi banner', async () => {
  const manifest = await readFile(MANIFEST_PATH, 'utf8');
  assert.match(manifest, /android:banner="@drawable\/tv_banner"/);
  assert.match(manifest, /android:icon="@drawable\/tv_icon"/);
  assert.match(manifest, /android:roundIcon="@drawable\/tv_icon"/);

  const adaptiveXml = await readFile(ADAPTIVE_ICON_XML_PATH, 'utf8');
  assert.match(adaptiveXml, /<adaptive-icon\b/);
  assert.match(adaptiveXml, /<background\s+android:drawable="@color\/tv_icon_background"\s*\/>/);
  assert.match(adaptiveXml, /<foreground\s+android:drawable="@drawable\/tv_icon_foreground"\s*\/>/);

  const colorsXml = await readFile(COLORS_XML_PATH, 'utf8');
  assert.match(colorsXml, /<color\s+name="tv_icon_background">#121214<\/color>/);

  // Verify release script compiles all Java sources including GalleryDreamService
  const releaseScript = await readFile(RELEASE_SCRIPT_PATH, 'utf8');
  assert.match(releaseScript, /java\/org\/artcommonstv\/android\/"\*\.java/);
});

test('Android README documents DreamService screensaver setup and adb preview commands', async () => {
  const readme = await readFile(README_PATH, 'utf8');

  assert.match(readme, /DreamService/);
  assert.match(readme, /Screen saver/i);
  assert.match(readme, /adb[\s\S]*screensaver_components\s+org\.artcommonstv\.android\/\.GalleryDreamService/);
  assert.match(readme, /Somnambulator/);
  assert.match(readme, /cmd dreams start-dreaming/);
});

test('Java sources compile cleanly against Android SDK, URL/path allowlist passes runtime checks, and aapt2 links resources', async (t) => {
  const androidSdk = findAndroidSdk();
  if (!androidSdk || !hasWorkingJavac()) {
    t.skip('Android SDK or JDK javac not installed in this environment');
    return;
  }

  const tempDir = await mkdtemp(join(tmpdir(), 'art-tv-android-dream-'));
  try {
    const classesDir = join(tempDir, 'classes');
    const javaFiles = [HOST_JAVA_PATH, ACTIVITY_JAVA_PATH, DREAM_JAVA_PATH];

    execFileSync('javac', [
      '--release', '8',
      '-Xlint:all,-options',
      '-Werror',
      '-classpath', androidSdk.androidJar,
      '-d', classesDir,
      ...javaFiles,
    ], { stdio: 'pipe' });

    // Compile and run a small pure-Java check exercising GalleryWebViewHost static allowlist helpers
    const harnessPath = join(tempDir, 'HostSecurityCheck.java');
    await writeFile(harnessPath, `
package org.artcommonstv.android;

public final class HostSecurityCheck {
    private static void check(boolean cond, String msg) {
        if (!cond) {
            throw new AssertionError("FAILED: " + msg);
        }
    }

    public static void main(String[] args) {
        check(GalleryWebViewHost.isAllowedMainFrameUrl("https://appassets.androidplatform.net/gallery/index.html"),
                "gallery URL allowed");
        check(GalleryWebViewHost.isAllowedMainFrameUrl("https://appassets.androidplatform.net/gallery/index.html?mode=screensaver"),
                "screensaver URL allowed");
        check(!GalleryWebViewHost.isAllowedMainFrameUrl("https://appassets.androidplatform.net/gallery/index.html?mode=screensaver&extra=1"),
                "query injection rejected");
        check(!GalleryWebViewHost.isAllowedMainFrameUrl("https://appassets.androidplatform.net/gallery/index.html?mode=other"),
                "unknown query rejected");
        check(!GalleryWebViewHost.isAllowedMainFrameUrl("https://appassets.androidplatform.net/gallery/index.html#frag"),
                "fragment rejected");
        check(!GalleryWebViewHost.isAllowedMainFrameUrl("http://appassets.androidplatform.net/gallery/index.html"),
                "non-HTTPS rejected");
        check(!GalleryWebViewHost.isAllowedMainFrameUrl("https://evil.example/gallery/index.html"),
                "foreign host rejected");
        check(!GalleryWebViewHost.isAllowedMainFrameUrl("https://appassets.androidplatform.net/gallery/../index.html"),
                "main-frame traversal rejected");
        check(!GalleryWebViewHost.isAllowedMainFrameUrl(null),
                "null URL rejected");

        check(GalleryWebViewHost.isValidAssetPath("/gallery/index.html"),
                "index.html valid asset path");
        check(GalleryWebViewHost.isValidAssetPath("/gallery/js/app.js"),
                "nested js asset path valid");
        check(GalleryWebViewHost.isValidAssetPath("/gallery/css/styles.css"),
                "nested css asset path valid");
        check(!GalleryWebViewHost.isValidAssetPath("/gallery/../etc/passwd"),
                "dotdot traversal rejected");
        check(!GalleryWebViewHost.isValidAssetPath("/gallery/js/../../secret"),
                "nested dotdot traversal rejected");
        check(!GalleryWebViewHost.isValidAssetPath("/gallery/.."),
                "trailing dotdot rejected");
        check(!GalleryWebViewHost.isValidAssetPath("/gallery/."),
                "trailing single dot rejected");
        check(!GalleryWebViewHost.isValidAssetPath("/gallery/a..b.js"),
                "double-dot filename rejected");
        check(!GalleryWebViewHost.isValidAssetPath("/other/index.html"),
                "outside /gallery/ rejected");
        check(!GalleryWebViewHost.isValidAssetPath("/gallery/%2e%2e/secret"),
                "percent-encoded traversal rejected");
        check(!GalleryWebViewHost.isValidAssetPath(null),
                "null asset path rejected");
        check("[\\"zh-Hant-TW\\",\\"ko-KR\\"]".equals(
                GalleryWebViewHost.buildNativeLocalesJson(
                        java.util.Arrays.asList("zh-Hant-TW", "bad\\";alert(1)", "zh-Hant-TW", "ko-KR"))),
                "buildNativeLocalesJson deduplicates and strips unsafe tags");
    }
}
`);
    execFileSync('javac', [
      '--release', '8',
      '-Xlint:-options',
      '-classpath', `${classesDir}:${androidSdk.androidJar}`,
      '-d', classesDir,
      harnessPath,
    ], { stdio: 'pipe' });

    execFileSync('java', [
      '-classpath', `${classesDir}:${androidSdk.androidJar}`,
      'org.artcommonstv.android.HostSecurityCheck',
    ], { stdio: 'pipe' });

    // Validate AndroidManifest.xml + res/xml/gallery_dream.xml via real aapt2 compile & link
    if (androidSdk.aapt2) {
      const resZip = join(tempDir, 'resources.zip');
      const testApk = join(tempDir, 'test.apk');
      execFileSync(androidSdk.aapt2, [
        'compile', '--dir', join(ANDROID_MAIN, 'res'), '-o', resZip,
      ], { stdio: 'pipe' });
      execFileSync(androidSdk.aapt2, [
        'link',
        '-I', androidSdk.androidJar,
        '--manifest', MANIFEST_PATH,
        '--min-sdk-version', '24',
        '--target-sdk-version', '36',
        '--version-code', '1',
        '--version-name', '1.0.0',
        '-o', testApk,
        resZip,
      ], { stdio: 'pipe' });
    }
  } finally {
    await rm(tempDir, { recursive: true, force: true });
  }
});
