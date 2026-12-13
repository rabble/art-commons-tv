import { spawnSync } from 'node:child_process';
import { copyFileSync, mkdirSync, mkdtempSync, readdirSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const directory = fileURLToPath(new URL('../', import.meta.url));
const root = mkdtempSync(join(tmpdir(), 'art-commons-tv-roku-tests-'));
try {
  mkdirSync(join(root, 'assets', 'l10n'), { recursive: true });
  for (const [source, destination] of [
    ['shared/catalog/starter-catalog.json', 'starter-catalog.json'],
    ['shared/catalog/fixtures/api-feed-page.json', 'api-feed-page.json'],
    ['platforms/roku/assets/locales-meta.json', 'locales-meta.json'],
    ['platforms/roku/assets/strings-roku.json', 'strings-roku.json'],
  ]) {
    copyFileSync(join(directory, '../..', source), join(root, 'assets', destination));
  }
  const l10nSourceDir = join(directory, 'assets', 'l10n');
  for (const entry of readdirSync(l10nSourceDir)) {
    if (entry.endsWith('.json')) {
      copyFileSync(join(l10nSourceDir, entry), join(root, 'assets', 'l10n', entry));
    }
  }
  const result = spawnSync(process.execPath, [
    'node_modules/brs/bin/cli.js', '--root', root,
    'components/GalleryModel.brs', 'tests/gallery-tests.brs',
  ], { cwd: directory, encoding: 'utf8' });
  process.stdout.write(result.stdout ?? '');
  process.stderr.write(result.stderr ?? '');
  if (result.error) throw result.error;
  if (result.status !== 0 || result.stderr || !result.stdout?.includes('Roku gallery fixtures passed')) {
    process.exitCode = 1;
  }
} finally {
  rmSync(root, { recursive: true, force: true });
}
