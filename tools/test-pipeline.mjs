// Uji pilot pipeline produksi Studio Animasi 3D (tanpa browser).
// Mengambil fungsi murni PIPELINE-CORE dari index.html agar yang diuji
// persis kode yang live di website.
import { readFileSync } from 'node:fs';
import assert from 'node:assert';

const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
const core = html.split('// PIPELINE-CORE-START')[1].split('// PIPELINE-CORE-END')[0]
  .split('\n').slice(1).join('\n'); // buang sisa komentar penanda
const { hashPrompt, estimateVoDuration, canTransition, compilePromptPayload, validateShots } =
  new Function(core + ';return {hashPrompt,estimateVoDuration,canTransition,compilePromptPayload,validateShots}')();

const NEG = 'no morphing, no overlapping characters, no text watermark';
const mk = (i, action, vo) => ({
  id: 'shot_0' + i, index: i, prev_shot_id: i === 1 ? null : 'shot_0' + (i - 1),
  character_ids: ['char_yusup'], location: 'tepi sungai desa, pagi',
  camera: 'medium wide, slow push-in', action_only: action, dialogue_vo: vo,
  transition: 'CUT eksplisit', spatial_lock: 'Yusup kiri, jembatan tengah, buaya kanan bawah',
  negative_lock: NEG, status: 'draft', duration: 4, duration_sec: 4, aspect_ratio: '9:16',
  end_state: action + ' (pose akhir terkunci)', seed: 2000 + i, version: 1, history: [],
  audio_track: { vo: { text: vo, asset_id: null, start_sec: 0, est_duration_sec: estimateVoDuration(vo) }, sfx: [] },
  media: { keyframe: null, clip: null },
});
const pilot = {
  project_id: 'pilot_jembatan_buaya',
  style_lock: 'stylized 3D cartoon, pencahayaan pagi konsisten, rasio 9:16',
  characters: [{ id: 'char_yusup', name: 'Yusup', visual_desc: 'Yusup, jas abu-abu, tablet hitam', ref_image_url: null }],
  shots: [
    mk(1, 'Yusup mengangkat papan kayu di tepi sungai', 'Kita bangun jembatan.'),
    mk(2, 'Buaya menggigit tali jembatan', 'Awas, buaya!'),
    mk(3, 'Oyen melempar ikan mainan, buaya mengikuti', 'Pergi sana!'),
    mk(4, 'Anak desa menyeberangi jembatan sambil melambai', 'Berhasil!'),
  ],
};

// 1) Validator memblokir saat masih draft
const before = validateShots(pilot.shots, '9:16');
assert.equal(before.ok, false, 'draft harus diblokir');
assert.ok(before.errors.some(e => e.includes('locked')));

// 2) State machine: lompat tahap ditolak, urutan sah diterima
assert.equal(canTransition('draft', 'locked'), false);
assert.equal(canTransition('draft', 'keyframe_locked'), false);
for (const sh of pilot.shots)
  for (const to of ['keyframe_ready', 'keyframe_locked', 'clip_ready', 'locked']) {
    assert.ok(canTransition(sh.status, to), sh.status + '->' + to);
    sh.status = to;
  }

// 3) Validator lolos setelah semua locked
const after = validateShots(pilot.shots, '9:16');
assert.equal(after.ok, true, JSON.stringify(after.errors));
assert.equal(after.total_duration_sec, 16);

// 4) Prompt Compiler: payload JSON lengkap + end_state shot sebelumnya
const payload = compilePromptPayload(pilot, pilot.shots[1], '9:16');
assert.equal(payload.schema, 'studio-animasi-3d/prompt-payload@1');
assert.ok(payload.continuity.prev_end_state.includes('mengangkat papan'));
assert.ok(payload.prompt.positive.includes('jas abu-abu'));
assert.ok(payload.prompt.positive.includes('Buaya menggigit tali'));
assert.equal(payload.prompt.negative, NEG);
assert.ok(payload.prompt_hash.startsWith('ph_'));
assert.equal(payload.audio_track.vo.text, 'Awas, buaya!');
assert.ok(!payload.prompt.positive.includes('Awas, buaya'), 'VO tidak boleh masuk prompt visual');
JSON.parse(JSON.stringify(payload)); // payload harus JSON murni

// 5) VO kepanjangan + rasio tidak seragam + index loncat diblokir
const bad = structuredClone(pilot.shots);
bad[0].audio_track.vo.est_duration_sec = 9;
bad[1].aspect_ratio = '16:9';
bad[2].index = 7;
const badRes = validateShots(bad, '9:16');
assert.equal(badRes.ok, false);
assert.ok(badRes.errors.some(e => e.includes('VO')));
assert.ok(badRes.errors.some(e => e.includes('rasio')));
assert.ok(badRes.errors.some(e => e.includes('index')));

// 6) Hash deterministik, berubah bila seed berubah
assert.equal(hashPrompt('abc'), hashPrompt('abc'));
assert.notEqual(compilePromptPayload(pilot, { ...pilot.shots[0], seed: 9999 }, '9:16').prompt_hash,
                compilePromptPayload(pilot, pilot.shots[0], '9:16').prompt_hash);

console.log('PIPELINE PILOT OK: 4 shot x 4 dtk, validator blokir draft -> lolos locked, payload shot_02 prompt_hash=' + payload.prompt_hash);

// --- Bagian 3: pacing, continuity, render queue ---
const core3 = new Function(core + ';return {estimateVoRange,beatSheet,checkContinuity,makeQueueItem,transitionQueueItem}')();
const range = core3.estimateVoRange('satu dua tiga empat lima enam tujuh delapan sembilan sepuluh');
assert.equal(range.words, 10);
assert.equal(range.min_sec, 4);   // 10 kata / 2,5 kata per detik
assert.equal(range.max_sec, 5);   // 10 kata / 2 kata per detik
const longShot = [{ ...pilot.shots[0], duration_sec: 9, duration: 9 }];
assert.ok(core3.beatSheet(longShot)[0].notes.some(n => n.includes('pecah')));
assert.ok(core3.beatSheet(pilot.shots).every(r => r.shot_sec === 4));
const flip = structuredClone(pilot.shots);
flip.forEach(sh => { sh.facing = 'kanan'; sh.eye_line = 'kanan'; });
flip[1].facing = 'kiri'; flip[1].eye_line = 'kiri';
assert.ok(core3.checkContinuity(flip).some(w => w.includes('180')));
flip[2].facing = 'kiri'; flip[2].eye_line = 'kiri'; flip[3].facing = 'kiri'; flip[3].eye_line = 'kiri';
flip[1].transition = 'CUT eksplisit, kamera tetap di sisi sumbu 180 yang sama';
assert.ok(!core3.checkContinuity(flip).some(w => w.includes('berbalik')));
const item = core3.makeQueueItem(pilot.shots[0], payload);
assert.equal(item.status, 'pending');
assert.ok(core3.transitionQueueItem(item, 'processing'));
assert.ok(core3.transitionQueueItem(item, 'failed', 'uji gagal'));
assert.equal(item.error, 'uji gagal');
assert.ok(core3.transitionQueueItem(item, 'pending')); // retry
assert.equal(item.retries, 1);
assert.ok(core3.transitionQueueItem(item, 'processing'));
assert.ok(core3.transitionQueueItem(item, 'done'));
assert.equal(core3.transitionQueueItem(item, 'pending'), false);
console.log('BAGIAN 3 OK: pacing 2-2,5 kata/dtk, beat sheet pecah shot, continuity 180, render queue retry.');
