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
