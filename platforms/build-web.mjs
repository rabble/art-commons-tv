import { cp, mkdir, readFile, writeFile, rm } from 'node:fs/promises';
import { dirname, resolve, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';

export const targets = ['webos', 'tizen', 'vidaa', 'vizio', 'whale', 'titan', 'tivo', 'android', 'vega'];
const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const source = join(root, 'app-webos-classic');

export async function buildWeb(target, destination) {
  if (!targets.includes(target)) throw new Error('Unknown TV target: ' + target);
  const out = resolve(destination || join(root, 'build/tv', target));
  // Never clean arbitrary caller directories. Copy only the known app files.
  await mkdir(out, { recursive: true });
  for (const folder of ['css', 'js', 'assets']) await cp(join(source, folder), join(out, folder), { recursive: true });
  let html = await readFile(join(source, 'index.html'), 'utf8');
  html = html.replace('<script src="js/tv-platform.js">', '<script>window.COMMONS_TV_PLATFORM=' + JSON.stringify(target) + ';</script>\n  <script src="js/tv-platform.js">');
  if (target === 'webos') await cp(join(source, 'appinfo.json'), join(out, 'appinfo.json'));
  else await rm(join(out, 'appinfo.json'), { force: true });
  if (target === 'tizen') await cp(join(root, 'platforms/tizen/config.xml'), join(out, 'config.xml'));
  if (target === 'titan') {
    const { build } = await import('esbuild');
    await build({ entryPoints: [join(root, 'platforms/titan-entry.mjs')], bundle: true, target: 'es2019', format: 'iife', outfile: join(out, 'js/titan-sdk.js'), legalComments: 'eof' });
    html = html.replace('<script src="js/tv-platform.js">', '<script src="js/titan-sdk.js"></script>\n  <script src="js/tv-platform.js">');
    await cp(join(root, 'LICENSE'), join(out, 'APACHE-2.0.txt'));
    await writeFile(join(out, 'THIRD-PARTY-NOTICES.txt'), '@titan-os/sdk 1.14.0, author TitanOS. Package declares Apache-2.0.\nhttps://docs.titanos.tv/titan-sdk\nBundled without modification; see APACHE-2.0.txt.\n');
  }
  if (target === 'vega') {
    // Vega restricts file:// sibling loads; inline the complete trusted viewer.
    html = await replaceAsync(html, /<link rel="stylesheet" href="([^"]+)">/g, async (_, path) => '<style>' + await readFile(join(out, path), 'utf8') + '</style>');
    html = await replaceAsync(html, /<script src="([^"]+)"><\/script>/g, async (_, path) => '<script>' + (await readFile(join(out, path), 'utf8')).replace(/<\/script/gi, '<\\/script') + '</script>');
  }
  await writeFile(join(out, 'index.html'), html);
  let revision = 'unknown';
  let dirty = null;
  try { revision = execFileSync('git', ['rev-parse', 'HEAD'], { cwd: root, encoding: 'utf8' }).trim(); } catch (_) {}
  try { dirty = !!execFileSync('git', ['status', '--porcelain'], { cwd: root, encoding: 'utf8' }).trim(); } catch (_) {}
  await writeFile(join(out, 'build-info.json'), JSON.stringify({ product: 'Art Commons TV', platform: target, revision, source_dirty: dirty, generated_at: new Date().toISOString(), validation: 'candidate; physical-device verification required' }, null, 2) + '\n');
  return out;
}

async function replaceAsync(text, expression, replacement) {
  const matches = [...text.matchAll(expression)];
  const values = await Promise.all(matches.map(m => replacement(...m)));
  let i = 0;
  return text.replace(expression, () => values[i++]);
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const selected = process.argv[2] || 'all';
  const flag = process.argv.indexOf('--out');
  const destination = flag >= 0 ? process.argv[flag + 1] : undefined;
  if (flag >= 0 && !destination) throw new Error('--out needs a directory');
  if (selected === 'all' && destination) throw new Error('--out is for one target only');
  for (const target of selected === 'all' ? targets : [selected]) console.log(await buildWeb(target, destination));
}
