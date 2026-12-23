import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, mkdir, readFile, writeFile, rm, chmod, cp, symlink } from 'node:fs/promises';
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
    assert.ok(manifest.assembly_revision);
    assert.equal(manifest.source_revision, undefined, 'assembly HEAD must not label cached artifact source');
    assert.ok(manifest.artifacts.every(a => Object.hasOwn(a, 'source_revision')));
    const oldManifest = await readFile(join(out, 'build-manifest.json'));
    await rm(join(web, 'vidaa'), { recursive: true });
    assert.throws(() => execFileSync('python3', [join(root, 'package-kit.py'), '--out', out, '--web-dir', web, '--artifact-dir', artifacts], { stdio: 'pipe' }));
    assert.deepEqual(await readFile(join(out, 'build-manifest.json')), oldManifest);
    for (const artifact of manifest.artifacts) await readFile(join(out, artifact.file));
  } finally { await rm(temp, { recursive: true, force: true }); }
});

test('partial package availability determines architecture and LG status', async () => {
  const root = fileURLToPath(new URL('../', import.meta.url));
  const temp = await mkdtemp(join(tmpdir(), 'art-tv-partial-'));
  try {
    const web = join(temp, 'web'), artifacts = join(temp, 'artifacts'), out = join(temp, 'kit');
    await mkdir(artifacts);
    for (const target of ['webos', 'tizen', 'vidaa', 'vizio', 'whale', 'titan', 'tivo']) {
      await mkdir(join(web, target), { recursive: true });
      await writeFile(join(web, target, 'index.html'), '<h1>Candidate</h1>');
      await writeFile(join(web, target, 'build-info.json'), JSON.stringify({revision:'older-base',source_dirty:true}));
    }
    await writeFile(join(artifacts, 'art-commons-tv-vega-armv7.vpkg'), 'package fixture');
    execFileSync('python3', [join(root,'package-kit.py'),'--out',out,'--web-dir',web,'--artifact-dir',artifacts],{stdio:'pipe'});
    const m=JSON.parse(await readFile(join(out,'build-manifest.json'),'utf8'));
    assert.doesNotMatch(m.platforms.find(p=>p.id==='webos').status,/IPK/);
    const v=m.platforms.find(p=>p.id==='vega');
    assert.match(v.notes,/ARMv7/);
    assert.doesNotMatch(v.notes,/packages for ARM64, ARMv7 and x86-64/);
    const preview=m.previews.find(p=>p.id==='webos');
    assert.equal(preview.base_revision,'older-base');
    assert.equal(preview.source_revision,null,'dirty build is not an exact source revision');
  } finally {await rm(temp,{recursive:true,force:true});}
});

test('website-only deploy preserves the current published kit rather than a cached local kit', async () => {
  const platformDir=fileURLToPath(new URL('../',import.meta.url));
  const repo=resolve(platformDir,'..');
  const realPublicIndex=join(repo,'cloudflare/public/index.html');
  const before=await readFile(realPublicIndex).catch(()=>null);
  const temp=await mkdtemp(join(tmpdir(),'art-tv-deploy-'));
  try {
    const web=join(temp,'web'), artifacts=join(temp,'artifacts'), live=join(temp,'current'), bin=join(temp,'bin'), checkout=join(temp,'checkout');
    await mkdir(artifacts);await mkdir(bin);
    for(const folder of ['scripts','platforms','docs/lg-store','cloudflare']) await mkdir(join(checkout,folder),{recursive:true});
    for(const folder of ['site','app-webos-classic']) await cp(join(repo,folder),join(checkout,folder),{recursive:true});
    for(const file of ['LICENSE','scripts/deploy-cloudflare.sh','platforms/build-web.mjs','platforms/titan-entry.mjs','platforms/tizen','platforms/restore-kit.py','platforms/kit_integrity.py','docs/lg-store/privacy-policy.html']) await cp(join(repo,file),join(checkout,file),{recursive:true});
    await symlink(join(repo,'platforms/node_modules'),join(checkout,'platforms/node_modules'));
    for(const target of ['webos','tizen','vidaa','vizio','whale','titan','tivo']){
      await mkdir(join(web,target),{recursive:true});
      await writeFile(join(web,target,'index.html'),'<h1>Published release B</h1>');
      await writeFile(join(web,target,'build-info.json'),JSON.stringify({revision:'published-B',source_dirty:false}));
    }
    execFileSync('python3',[join(platformDir,'package-kit.py'),'--out',live,'--web-dir',web,'--artifact-dir',artifacts],{stdio:'pipe'});
    const curl=join(bin,'curl'),wrangler=join(bin,'wrangler');
    await writeFile(curl,'#!/usr/bin/env node\nconst fs=require("node:fs"),path=require("node:path");const a=process.argv.slice(2);fs.copyFileSync(path.join(process.env.TEST_TV_KIT_LIVE,path.basename(new URL(a[a.length-1]).pathname)),a[a.indexOf("--output")+1]);\n');
    await writeFile(wrangler,'#!/bin/sh\nexit 0\n');
    await chmod(curl,0o755);await chmod(wrangler,0o755);
    execFileSync('bash',['scripts/deploy-cloudflare.sh','--dry-run'],{cwd:checkout,env:{...process.env,PATH:bin+':'+process.env.PATH,TEST_TV_KIT_LIVE:live},stdio:'pipe'});
    const deployed=JSON.parse(await readFile(join(checkout,'cloudflare/public/test-kit/build-manifest.json'),'utf8'));
    assert.equal(deployed.previews[0].source_revision,'published-B');
    execFileSync('python3',[join(platformDir,'kit_integrity.py'),join(checkout,'cloudflare/public/test-kit')],{stdio:'pipe'});
    assert.deepEqual(await readFile(realPublicIndex).catch(()=>null),before,'test must not alter the actual Wrangler public assets');
  } finally {await rm(temp,{recursive:true,force:true});}
});
