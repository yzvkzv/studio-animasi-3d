#!/usr/bin/env node
/*
 * render-vithree.cjs — bootstrap render vithree (MIT, dogukanerguner/vithree)
 * untuk GitHub Actions Studio Animasi 3D.
 *
 * Workflow (.github/workflows/render-vithree.yml) memanggil:
 *   node render-vithree.cjs "films/<nama>.json" --scale "<skala>"
 * dan mengharapkan hasil "<nama>.mp4" di root repo.
 *
 * Workflow tidak punya langkah install, jadi script ini yang:
 *   1. memvalidasi file screenplay films/<nama>.json,
 *   2. menginstall dependensi (vithree dipin di package.json) bila belum ada,
 *   3. menjalankan lint vithree (peringatan, tidak memblokir render),
 *   4. merender MP4 lewat CLI vithree dengan GL perangkat lunak
 *      (VITHREE_GL=software, Chrome bawaan runner GitHub),
 *   5. memverifikasi file MP4 hasil benar-benar ada dan tidak kosong.
 *
 * Atribusi lisensi MIT vithree: THIRD-PARTY-NOTICES.md.
 */
'use strict';

const { spawnSync } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');

const root = __dirname;

function fail(message) {
  console.error(`[render-vithree] GAGAL: ${message}`);
  process.exit(1);
}

function run(label, command, args, options = {}) {
  console.log(`[render-vithree] ${label}: ${command} ${args.join(' ')}`);
  const result = spawnSync(command, args, {
    cwd: root,
    stdio: 'inherit',
    env: { ...process.env, ...(options.env || {}) },
  });
  if (result.error) fail(`${label} tidak bisa dijalankan: ${result.error.message}`);
  return result.status;
}

// --- Argumen: films/<nama>.json | <nama> [--scale <skala>] [--out <file.mp4>]
const argv = process.argv.slice(2);
let filmArg = null;
let scale = '1';
let outArg = null;
for (let i = 0; i < argv.length; i += 1) {
  const a = argv[i];
  if (a === '--scale') scale = argv[++i] || scale;
  else if (a.startsWith('--scale=')) scale = a.slice('--scale='.length);
  else if (a === '--out') outArg = argv[++i] || outArg;
  else if (a.startsWith('--out=')) outArg = a.slice('--out='.length);
  else if (!a.startsWith('--') && !filmArg) filmArg = a;
}
if (!filmArg) fail('nama film kosong. Contoh: node render-vithree.cjs "films/mobil-kencang.json" --scale 1');
if (!/^\d+(\.\d+)?$/.test(String(scale)) || Number(scale) <= 0) fail(`skala tidak valid: ${scale}`);

const filmName = path.basename(filmArg).replace(/\.json$/i, '');
const filmPath = path.join(root, 'films', `${filmName}.json`);
if (!fs.existsSync(filmPath)) fail(`screenplay tidak ditemukan: films/${filmName}.json`);

let screenplay;
try {
  screenplay = JSON.parse(fs.readFileSync(filmPath, 'utf8'));
} catch (error) {
  fail(`films/${filmName}.json bukan JSON valid: ${error.message}`);
}
const size = Array.isArray(screenplay.size) ? screenplay.size.join('x') : 'default vithree';
console.log(
  `[render-vithree] Film "${filmName}": ukuran ${size}, fps ${screenplay.fps || 'default'}, ` +
    `cast ${Object.keys(screenplay.cast || {}).length}, script ${(screenplay.script || []).length} shot, skala ${scale}.`
);

// --- Install vithree (dipin commit di package.json) bila belum terinstall.
const cliPath = path.join(root, 'node_modules', 'vithree', 'cli', 'vithree.js');
if (!fs.existsSync(cliPath)) {
  const npm = process.platform === 'win32' ? 'npm.cmd' : 'npm';
  const status = run('Install dependensi (vithree MIT)', npm, ['install', '--no-audit', '--no-fund']);
  if (status !== 0) fail(`npm install keluar dengan kode ${status}`);
}
if (!fs.existsSync(cliPath)) fail('CLI vithree tidak ditemukan setelah npm install (node_modules/vithree/cli/vithree.js).');

// --- Lingkungan render headless: GL perangkat lunak + Chrome runner bila ada.
const renderEnv = { VITHREE_GL: process.env.VITHREE_GL || 'software' };
if (!process.env.CHROME_PATH && fs.existsSync('/usr/bin/google-chrome')) {
  renderEnv.CHROME_PATH = '/usr/bin/google-chrome';
}

// --- Lint screenplay: dilaporkan, tetapi tidak memblokir render.
const lintStatus = run('Lint screenplay', process.execPath, [cliPath, 'lint', filmName], { env: renderEnv });
if (lintStatus !== 0) {
  console.warn(`[render-vithree] PERINGATAN: lint keluar dengan kode ${lintStatus}; render tetap dilanjutkan.`);
}

// --- Render MP4 ke root repo (<nama>.mp4) agar cocok dengan upload-artifact workflow.
const outName = outArg ? path.basename(outArg) : `${filmName}.mp4`;
const outPath = path.join(root, outName);
const renderStatus = run(
  'Render MP4 vithree',
  process.execPath,
  [cliPath, 'render', filmName, '--scale', String(scale), '--out', outName],
  { env: renderEnv }
);
if (renderStatus !== 0) fail(`render vithree keluar dengan kode ${renderStatus}`);

if (!fs.existsSync(outPath) || fs.statSync(outPath).size === 0) {
  fail(`render selesai tetapi ${outName} tidak ada / kosong.`);
}
console.log(`[render-vithree] OK: ${outName} (${fs.statSync(outPath).size} byte) siap diupload sebagai artifact.`);
