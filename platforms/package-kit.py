"""Assemble actual device artifacts and previews; never synthesize unavailable binaries."""
from __future__ import annotations
import argparse
import hashlib
import html
import json
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from kit_integrity import validate

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = 'Art-Commons-TV-Test-Kit.zip'
WEB = ['webos', 'tizen', 'vidaa', 'vizio', 'whale', 'titan', 'tivo']
NATIVE = ['art-commons-tv-android.apk', 'art-commons-tv-roku.zip', 'art-commons-tv-vega-aarch64.vpkg', 'art-commons-tv-vega-armv7.vpkg', 'art-commons-tv-vega-x86_64.vpkg']


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def zip_folder(source, target):
    with ZipFile(target, 'w', ZIP_DEFLATED, compresslevel=6) as archive:
        for path in sorted(source.rglob('*')):
            if path.is_file() and not path.is_symlink():
                archive.write(path, path.relative_to(source))


def provenance(record):
    base = record.get('base_revision', record.get('revision'))
    dirty = record.get('source_dirty')
    return {'base_revision': base, 'source_dirty': dirty, 'source_revision': base if dirty is False else None}


def build_info(folder):
    try: return provenance(json.loads((folder / 'build-info.json').read_text()))
    except (OSError, ValueError): return provenance({})


def assemble(output, web_dir=None, artifact_dir=None):
    if output.is_symlink(): raise ValueError('Unsafe output directory')
    output = output.resolve()
    if ROOT.is_relative_to(output) or output.is_symlink(): raise ValueError('Unsafe output directory')
    if output.exists() and any(output.iterdir()) and not (output / 'build-manifest.json').is_file():
        raise ValueError('Existing output is not a test-kit directory')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix='.tv-kit-') as temporary:
        stage = Path(temporary) / 'candidate'
        _assemble(stage, web_dir, artifact_dir)
        manifest = validate(stage)
        backup = Path(temporary) / 'previous'
        if output.exists(): output.rename(backup)
        try: stage.rename(output)
        except BaseException:
            if backup.exists(): backup.rename(output)
            raise
    print(output)
    print(f'Artifacts: {len(manifest["artifacts"])}; complete kit: {(output / ARCHIVE).stat().st_size:,} bytes')


def _assemble(output, web_dir=None, artifact_dir=None):
    web_dir = web_dir or ROOT / 'build/tv'
    artifact_dir = artifact_dir or ROOT / 'dist/tv'
    output.mkdir(parents=True, exist_ok=True)
    artifact_provenance = {}
    previews = []
    for folder in ['downloads', 'previews', 'setup', 'assets']:
        shutil.rmtree(output / folder, ignore_errors=True)
        (output / folder).mkdir()
    for target in WEB:
        source = web_dir / target
        if not (source / 'index.html').is_file():
            raise ValueError(f'Build the {target} web viewer before assembling the kit')
        shutil.copytree(source, output / 'previews' / target)
        filename = f'art-commons-tv-{target}' + ('.unsigned.wgt' if target == 'tizen' else '.zip')
        zip_folder(source, output / 'downloads' / filename)
        info = build_info(source)
        artifact_provenance[filename] = info
        previews.append({'id': target, **info})
    for filename in ['site.css', 'brand-mark.svg']:
        shutil.copy2(ROOT / 'site/assets' / filename, output / 'assets' / filename)
    shutil.copytree(ROOT / 'site/assets/fonts', output / 'assets/fonts')
    shutil.copy2(ROOT / 'site/assets/kit.css', output / 'kit.css')
    shutil.copy2(ROOT / 'platforms/README.md', output / 'setup/README.md')
    for platform in ['android', 'vega', 'roku']:
        readme = ROOT / 'platforms' / platform / 'README.md'
        if readme.is_file(): shutil.copy2(readme, output / 'setup' / (platform + '.md'))
    for name in NATIVE:
        artifact = artifact_dir / name
        if artifact.is_file() and not artifact.is_symlink():
            shutil.copy2(artifact, output / 'downloads' / artifact.name)
    # The LG package is built separately by the existing packaging workflow.
    ipk = artifact_dir / 'org.commonsframe.tv.classic_1.0.0_all.ipk'
    if ipk.is_file(): shutil.copy2(ipk, output / 'downloads' / ipk.name)

    available = {p.name: p for p in (output / 'downloads').iterdir() if p.is_file()}
    for name, path in available.items():
        sidecar = artifact_dir / (name + '.provenance.json')
        if sidecar.is_file():
            record = json.loads(sidecar.read_text())
            if record.get('sha256') != sha(path): raise ValueError('Stale artifact provenance: ' + name)
            artifact_provenance[name] = provenance(record)
    rows = [
        ('android', 'Google TV / Android TV', 'Android APK', 'APK built and tested in an Android TV API 33 ARM64 emulator with WebView 101: artwork, D-pad, placard and Back/exit. Physical-device testing is pending.', ['art-commons-tv-android.apk'], 'android'),
        ('fire', 'Amazon Fire OS', 'APK candidate · Hardware pending', 'Use the Android APK on compatible Android-based Fire OS devices. Android API level alone does not establish WebView compatibility. Fire OS hardware has not been verified; Vega is a different build.', ['art-commons-tv-android.apk'], 'android'),
        ('vega', 'Amazon Vega OS', 'Vega packages · Simulator evidence', 'Official SDK Release packages for ARM64, ARMv7 and x86-64. An ARM64 Release build installed/launched; a Debug build of the final shell rendered artwork and passed D-pad, Back, cancel and native Exit in the virtual device. Physical Fire TV testing is pending.', ['art-commons-tv-vega-aarch64.vpkg', 'art-commons-tv-vega-armv7.vpkg', 'art-commons-tv-vega-x86_64.vpkg'], 'vega'),
        ('webos', 'LG webOS', 'Web IPK · Native build separate', 'The Classic web viewer has prior LG physical-device QA. This cross-platform adapter build still needs a TV recheck. Native Flutter webOS packaging remains separate and awaits LG support.', ['org.commonsframe.tv.classic_1.0.0_all.ipk', 'art-commons-tv-webos.zip'], None),
        ('roku', 'Roku', 'SceneGraph ZIP · Roku OS pass pending', 'A separate native gallery with bundled starter art. Compile/interpreter checks and feature limitations are recorded in the Roku guide; Roku OS and physical remote tests are pending.', ['art-commons-tv-roku.zip'], 'roku'),
        ('vidaa', 'VIDAA / HomeOS', 'Hosted HTML candidate', 'Host the extracted viewer over HTTPS and use the VIDAA/Hisense partner route. Browser rendering is a preview; TV firmware, remote and lifecycle verification are pending.', ['art-commons-tv-vidaa.zip'], None),
        ('tizen', 'Samsung Tizen', 'Unsigned web widget · Signing required', 'This is a Tizen Web Application (.wgt). Create your own Samsung certificate profile and sign it before device installation. Samsung emulator and physical TV checks are pending.', ['art-commons-tv-tizen.unsigned.wgt'], None),
        ('vizio', 'VIZIO OS / SmartCast', 'Hosted browser candidate', 'Use the preview for browser checks. Device integration needs the VIZIO SDK, content-partner access and a provisioned test TV; those checks are pending.', ['art-commons-tv-vizio.zip'], None),
        ('whale', 'Whale OS', 'Choose the OS generation', 'Android-based Whale OS 10 candidates use the Android APK and need a compatible WebView. Earlier Whale devices use the hosted viewer. Both require their own Whale hardware/partner test pass.', ['art-commons-tv-android.apk', 'art-commons-tv-whale.zip'], 'android'),
        ('titan', 'Titan OS', 'Hosted candidate · Titan SDK included', 'Bundles the public Titan SDK for runtime Back key discovery and native accessibility. Test the SDK bridge, remote and lifecycle on a partner TV before submission.', ['art-commons-tv-titan.zip'], None),
        ('tivo', 'TiVo OS with Vewd Core', 'Hosted candidate · Runtime keys', 'Reads Vewd remote key constants. Confirm the target uses Vewd Core and use the vendor partner route for firmware testing and submission. Physical verification is pending.', ['art-commons-tv-tivo.zip'], None),
    ]
    rendered = []
    platforms = []
    for key, title, kind, note, files, guide in rows:
        downloads = [name for name in files if name in available]
        if key == 'vega' and downloads:
            labels = {'aarch64': 'ARM64', 'armv7': 'ARMv7', 'x86_64': 'x86-64'}
            arches = [labels[name.removeprefix('art-commons-tv-vega-').removesuffix('.vpkg')] for name in downloads]
            kind = 'Vega packages · ' + ', '.join(arches)
            note = 'Included architectures: ' + ', '.join(arches) + '. Recorded ARM64 simulator checks cover launch, artwork and remote/exit behavior; see the guide for Debug/Release details. Physical Fire TV testing is pending.'
        if key == 'webos' and not any(name.endswith('.ipk') for name in downloads):
            kind = 'Hosted web candidate'
            note = 'Only the hosted/web ZIP is included. Build the Classic IPK separately before installation. Native Flutter webOS remains a separate build awaiting LG support.'
        if key in {'android', 'fire', 'vega', 'roku'} and not downloads:
            kind = 'Source only · Package not built'
            note = 'No device package is available in this kit. Follow the setup guide to build it; device validation is still required.'
        actions = [f'<a href="downloads/{html.escape(name)}" download>{html.escape(name)}</a>' for name in downloads]
        if key in WEB: actions.append(f'<a href="previews/{key}/index.html">Browser preview</a>')
        if guide and (output / 'setup' / (guide + '.md')).is_file(): actions.append(f'<a href="setup/{guide}.md">Setup and test evidence</a>')
        else: actions.append('<a href="setup/README.md">Setup guide</a>')
        rendered.append(f'<article class="platform-row" id="{key}"><div><h3>{html.escape(title)}</h3><span class="build-kind">{html.escape(kind)}</span></div><div><p>{html.escape(note)}</p><div class="platform-actions">' + ''.join(actions) + '</div></div></article>')
        platforms.append({'id': key, 'name': title, 'status': kind, 'notes': note, 'artifacts': downloads, 'preview': f'previews/{key}/index.html' if key in WEB else None})
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    dirty = bool(subprocess.check_output(['git', 'status', '--porcelain'], cwd=ROOT, text=True).strip())
    artifacts = [{'file': 'downloads/' + name, 'bytes': path.stat().st_size, 'sha256': sha(path), **artifact_provenance.get(name, provenance({}))} for name, path in sorted(available.items())]
    manifest = {'product': 'Art Commons TV', 'purpose': 'team sideload testing; not store releases', 'assembly_revision': revision, 'assembly_dirty': dirty, 'generated_at': datetime.now(timezone.utc).isoformat(), 'platforms': platforms, 'artifacts': artifacts, 'previews': previews}
    (output / 'build-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    (output / 'SHA256SUMS.txt').write_text(''.join(f"{a['sha256']}  {a['file']}\n" for a in artifacts))
    template = (ROOT / 'site/test-kit.html').read_text().replace('<!-- PLATFORM_ROWS -->', '\n'.join(rendered))
    button = f'<a class="text-link" href="{ARCHIVE}" download>Download the complete test kit <span aria-hidden="true">↓</span></a>'
    (output / 'index.html').write_text(template.replace('<!-- KIT_DOWNLOAD -->', button))
    with ZipFile(output / ARCHIVE, 'w', ZIP_DEFLATED, compresslevel=6) as archive:
        for path in sorted(output.rglob('*')):
            if path.is_file() and path.name not in {ARCHIVE, 'release.json'}:
                name = Path('Art-Commons-TV-Test-Kit') / path.relative_to(output)
                if path == output / 'index.html': archive.writestr(str(name), template)
                else: archive.write(path, name)
    (output / 'release.json').write_text(json.dumps({'assembly_revision': revision, 'archive': ARCHIVE, 'bytes': (output / ARCHIVE).stat().st_size, 'sha256': sha(output / ARCHIVE)}, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, default=ROOT / 'build/team-test-kit')
    parser.add_argument('--web-dir', type=Path)
    parser.add_argument('--artifact-dir', type=Path)
    args = parser.parse_args()
    assemble(args.out, args.web_dir, args.artifact_dir)
