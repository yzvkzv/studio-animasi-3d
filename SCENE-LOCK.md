# Scene Lock Architecture — Studio Animasi 3D

Diterapkan v4.8 atas permintaan Yusup (2026-12-30). Tujuan: menghilangkan
adegan berantakan, karakter berubah-ubah, dan memastikan kontinuitas antar-shot.
Berlaku untuk semua animasi/kartun yang dibuat di studio ini, bersama
`STANDAR-KONTINUITAS-ANIMASI.md` (Animation Continuity Director).

## 3 Pilar

1. **Project Bible** (sumber kebenaran tunggal)
   - `style_lock`: gaya visual 3D, pencahayaan, rasio layar.
   - Character Registry: `id`, nama, `visual_desc` baku, `ref_image_url`.
   - Location Registry: `id`, nama lokasi, suasana pencahayaan.
2. **Shot Sequencer** (urutan berantai)
   - Setiap shot: `id` (`shot_01`, …), `index`, `prev_shot_id`.
   - Satu beat aksi utama per shot (`action_only`), dialog/VO terpisah
     (`dialogue_vo`), kamera, transisi eksplisit, spatial lock
     kiri/tengah/kanan (180-degree rule), `negative_lock`.
3. **Workflow Lock** (validasi bertahap)
   - `draft -> keyframe_locked -> video_rendered -> approved`.
   - Tombol Generate Video menolak jalan sebelum keyframe digenerate dan
     dikunci: "Harap generate dan kunci Keyframe gambar terlebih dahulu agar
     posisi karakter tidak meleset!"

## UI 3 Panel

- **Panel A — Project Bible**: edit Style Lock, lihat/tambah Character
  Registry, lihat Location Registry.
- **Panel B — Shot Sequencer**: kartu shot berurutan dengan badge status,
  tombol Pilih/Naik/Turun, dan "+ Tambah Shot".
- **Panel C — Inspector & Preview**: edit aksi/dialog/lokasi/kamera/
  transisi/negative shot terpilih, preview keyframe, tombol Generate
  Keyframe, Kunci Keyframe, Generate Video, Approve, Rollback ke
  Referensi, Regenerate Keyframe.

## Auto Prompt Builder

`buildRenderPrompt(project, shot)` merakit prompt terstruktur dari data
terkunci (bukan teks mentah): style lock + deskripsi karakter aktif +
lokasi + kamera + konteks shot sebelumnya ("Continuing from previous
scene…") + aksi tunggal + spatial lock + transisi, plus negative lock.
Hasilnya tampil di panel dan bisa disalin.

## Autosave, Rollback, Re-order

- Setiap perubahan Scene Lock tersimpan otomatis ke `localStorage`
  (`studio_project`) dan ikut JSON proyek (`sceneLock`); membuka website
  lagi memulihkan proyek terakhir.
- Rollback: shot rusak dikembalikan mengikuti shot referensi sebelumnya
  (lokasi/kamera/karakter/negative disamakan, status kembali `draft`)
  tanpa mengubah shot lain.
- Re-order: Naik/Turun menggeser shot beserta adegannya; `index` dan
  `prev_shot_id` diperbarui otomatis.

## Batas jujur

- Generator Prompt Otomatis adalah aturan lokal di browser, bukan AI
  cloud; Scene Lock mengunci struktur/kontinuitasnya, tetapi presisi aksi
  per kata kerja masih terbatas pada katalog objek/animasi yang ada.
- Keyframe adalah tangkapan frame tengah shot dari canvas Three.js
  (thumbnail 180×320), bukan gambar AI terpisah.
- Status `video_rendered` menandai shot lulus validasi keyframe; file
  final tetap dirender di langkah 5 Render (Mode 1/2/3).
- Autosave hanya di browser perangkat itu; untuk pindah perangkat pakai
  Simpan/Muat JSON atau upload Drive.

## Kredit

Yusup Supyana (YZVKZV) & Muse

## Pipeline Produksi v4.9 (lanjutan, 2026-12-30)

Yang paling cocok dari panduan pipeline lanjutan, diterapkan:

1. **Prompt Compiler** — `compilePromptPayload()` menyatukan `style_lock`,
   `visual_desc` karakter aktif, `end_state` shot sebelumnya (`prev_shot_id`),
   `action_only`, kamera, spatial lock, transisi, dan `negative_lock` menjadi
   satu payload JSON (`studio-animasi-3d/prompt-payload@1`) siap kirim ke API
   generator. Tombol Salin Payload JSON + Unduh Payload Semua Shot di panel
   Scene Lock. Trek audio tidak masuk prompt visual.
2. **State Machine per Shot** — `draft -> keyframe_ready -> keyframe_locked
   -> clip_ready -> locked`. Lompat tahap ditolak. Status lama
   `video_rendered`/`approved` dimigrasi otomatis ke `clip_ready`/`locked`.
   Riwayat revisi per shot menyimpan `version`, `seed`, `prompt_hash`,
   status, alasan, dan waktu; regenerate/rollback menaikkan version+seed
   hanya pada shot itu. Edit visual setelah terkunci menurunkan status ke
   `draft` (edit dialog/VO tidak, karena trek terpisah).
3. **Metadata & media terpisah** — metadata JSON + riwayat di `sceneLock`
   (localStorage/JSON proyek; Supabase/Firebase tahap berikutnya), media di
   `shot.media.keyframe/clip` lengkap `aspect_ratio` & `duration_sec`.
4. **Pre-Stitch Validator** — `validateShots()` memblokir export film utuh
   (Rekam WebM/MP4 + Render Server) bila: index loncat/ganda, rantai
   `prev_shot_id` putus, ada shot belum `locked`, rasio tidak seragam dengan
   format proyek, durasi VO (estimasi kata/2,4 per detik, disesuaikan rate
   TTS) melebihi durasi klip, atau `action_only`/`negative_lock` kosong.
   SFX melewati akhir klip = peringatan. Ekspor PNG satu frame tidak diblokir.
5. **Trek audio terpisah** — `shot.audio_track.vo` (teks, aset, estimasi
   durasi) dan `shot.audio_track.sfx[]` (nama, mulai, durasi) diedit di
   panel Scene Lock; digabung ke visual pada tahap stitching/render akhir.
6. **Uji pilot 3–5 shot** — tombol "Uji Pilot 4 Shot" di website dan
   `node tools/test-pipeline.mjs` (menguji fungsi murni yang sama dari
   index.html): 4 shot × 4 detik jembatan buaya, validator memblokir saat
   draft, lolos setelah semua locked, payload membawa `end_state` shot
   sebelumnya. Konsistensi wajah/baju/pencahayaan tetap dicek visual dari
   keyframe sebelum film penuh.

Batas jujur v4.9: payload siap kirim, tetapi belum ada API generator
gambar/video cloud yang terhubung (tanpa budget/API key); estimasi durasi
VO adalah perkiraan dari jumlah kata, bukan pengukuran audio asli.

## Bagian 3 v5.0 (2026-12-30)

1. **Pacing & Beat Sheet Timer** — VO Bahasa Indonesia 2–2,5 kata/detik
   (`estimateVoRange`: min kata/2,5, max kata/2). Beat sheet per shot:
   durasi shot, kata VO, rentang detik VO. Shot >5 detik = peringatan
   "pecah jadi 2 shot", <3 detik = terlalu pendek, VO bisa melewati klip
   atau ruang kosong terlalu banyak. Peringatan ikut Pre-Stitch Validator.
2. **Continuity Checker** — tiap shot punya `facing` (kiri/kanan/depan) dan
   `eye_line` (kiri/kanan/tengah), bisa diedit di Inspector (editnya
   menurunkan status ke draft). Peringatan bila: eye_line berlawanan facing,
   facing berbalik antar-shot tanpa catatan sumbu 180° di transisi, atau
   lokasi berubah tanpa transisi eksplisit. Payload compiler membawa
   `facing`, `eye_line`, dan `continuity.prev_facing`.
3. **Render Queue** — antrean lokal per shot `pending -> processing ->
   done/failed`, retry item gagal (penghitung retries), error log tersimpan
   (`render_log`: waktu, shot_id, prompt_hash, pesan error). Shot belum
   `locked` yang diantrekan/diproses langsung `failed`. Jujur: antrean ini
   penjaga urutan + catatan; render file final tetap Mode 1/2/3 langkah 5.
4. **Master Audio** — `sceneLock.audio_tracks`: `vo[]` per shot, `bgm`
   (nama + volume, diedit di panel), `sfx[]` gabungan semua shot.
5. **Export Project JSON Bundle** — satu file
   `studio-animasi-3d/project-bundle@1`: proyek utuh + manifest (payload
   compiler, beat sheet, continuity warnings, validator, render queue/log,
   master audio, daftar file media keyframe/clip per shot lengkap
   aspect_ratio & duration_sec & status present).

Uji: `node tools/test-pipeline.mjs` mencakup pilot 4 shot + pacing +
continuity 180° + render queue retry.
