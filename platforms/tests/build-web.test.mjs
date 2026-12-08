import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, readFile, access, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { buildWeb } from '../build-web.mjs';

test('Samsung widget uses its adapter and carries no LG application manifest', async () => {
  const out = await mkdtemp(join(tmpdir(), 'art-tv-tizen-'));
  try {
    await buildWeb('tizen', out);
    const html = await readFile(join(out, 'index.html'), 'utf8');
    assert.match(html, /COMMONS_TV_PLATFORM="tizen"/);
    assert.ok(html.indexOf('tv-platform.js') < html.indexOf('js/app.js'));
    assert.match(await readFile(join(out, 'config.xml'), 'utf8'), /tv-samsung/);
    await assert.rejects(access(join(out, 'appinfo.json')));
  } finally { await rm(out, { recursive: true, force: true }); }
});
test('Vega HTML does not depend on sibling script or style files', async () => {
  const out = await mkdtemp(join(tmpdir(), 'art-tv-vega-'));
  try {
    await buildWeb('vega', out);
    const html = await readFile(join(out, 'index.html'), 'utf8');
    assert.doesNotMatch(html, /<script src=/);
    assert.doesNotMatch(html, /<link rel="stylesheet"/);
    assert.match(html, /COMMONS_TV_PLATFORM="vega"/);
    assert.match(html, /COMMONS_STARTER_CATALOG/);
    assert.match(html, /function handleBackPressed/);
  } finally { await rm(out, { recursive: true, force: true }); }
});
test('unknown target is rejected before creating a build', async () => {
  await assert.rejects(buildWeb('../../outside'), /Unknown TV target/);
});
