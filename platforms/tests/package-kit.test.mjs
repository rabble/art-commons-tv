import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, mkdir, readFile, writeFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';

test('kit links/checksums match existing artifacts and missing binaries have no validation claim', async () => {
  const root = fileURLToPath(new URL('../', import.meta.url));
  const temp = await mkdtemp(join(tmpdir(), 'art-tv-kit-'));
  const web = join(temp, 'web'), artifacts = join(temp, 'artifacts'), out = join(temp, 'kit');
  try {
    await mkdir(artifacts);
    for (const target of ['webos', 'tizen', 'vidaa', 'vizio', 'whale', 'titan', 'tivo']) {
      await mkdir(join(web, target), { recursive: true });
      await writeFile(join(web, target, 'index.html'), '<h1>Candidate</h1>');
    }
    await writeFile(join(artifacts, 'art-commons-tv-android.apk'), 'known build fixture');
    await writeFile(join(artifacts, 'private-keys.zip'), 'must never be included');
    execFileSync('python3', [join(root, 'package-kit.py'), '--out', out, '--web-dir', web, '--artifact-dir', artifacts], { cwd: resolve(root, '..') });
    const manifest = JSON.parse(await readFile(join(out, 'build-manifest.json'), 'utf8'));
    for (const artifact of manifest.artifacts) {
      const data = await readFile(join(out, artifact.file));
      assert.equal(artifact.bytes, data.length);
      assert.equal(artifact.sha256, createHash('sha256').update(data).digest('hex'));
      assert.ok(!artifact.file.includes('private-keys'));
    }
    const roku = manifest.platforms.find(p => p.id === 'roku');
    assert.deepEqual(roku.artifacts, []);
    assert.match(roku.status, /Package not built/);
    assert.doesNotMatch(roku.notes, /tested|verified|passed/);
    const html = await readFile(join(out, 'index.html'), 'utf8');
    for (const match of html.matchAll(/href="([^"]+)"/g)) {
      if (/^(https?:|#)/.test(match[1])) continue;
      await readFile(join(out, match[1]));
    }
    execFileSync('unzip', ['-t', join(out, 'Art-Commons-TV-Test-Kit.zip')], { stdio: 'pipe' });
    const index = execFileSync('unzip', ['-p', join(out, 'Art-Commons-TV-Test-Kit.zip'), 'Art-Commons-TV-Test-Kit/index.html'], { encoding: 'utf8' });
    assert.doesNotMatch(index, /href="Art-Commons-TV-Test-Kit.zip"/);
  } finally { await rm(temp, { recursive: true, force: true }); }
});
