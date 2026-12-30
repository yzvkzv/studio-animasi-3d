# Studio Animasi 3D Kartun v2

Website studio untuk membuat film pendek animasi 3D kartun langsung di browser dengan [Three.js](https://threejs.org/).

Live: https://yzvkzv.github.io/studio-animasi-3d/

## Fitur v2

- Film multi-adegan: tambah, duplikat, hapus, naik/turun urutan, durasi per adegan, transisi fade
- Keyframe per objek untuk posisi, rotasi, dan skala dengan interpolasi halus
- Dialog/subtitle per adegan
- Karakter dengan ekspresi wajah, warna pakaian, rambut/topi/pita
- Preset karakter kartun **Yusup**: rambut hitam belah samping, jas abu-abu, kemeja putih, dasi abu muda, tablet hitam dan stylus; tablet mengikuti badan saat animasi
- Properti: karakter, kucing, pohon, rumah, bola, kotak, bintang, awan, lampu, bunga, pagar, gunung
- Kamera per adegan: depan/samping/atas/close-up, gerakan diam/zoom/geser/orbit
- Format layar 9:16, 16:9, dan 1:1
- Animasi idle, jalan, lompat, melambai, berputar, dan menari
- Timeline global play/pause/scrub untuk seluruh film
- Ekspor frame PNG termasuk judul dan dialog
- Rekam seluruh film WebM bila browser mendukung
- Simpan/muat proyek JSON v2; proyek JSON v1 lama tetap bisa dimuat
- Contoh film pendek multi-adegan “Petualangan Oyen”

Catatan: rekaman WebM menangkap canvas 3D; judul/dialog HTML ikut pada ekspor PNG, tetapi belum terbakar ke WebM.

## Menjalankan lokal

Karena memakai ES module, jalankan lewat server lokal:

```bash
python3 -m http.server 8000
```

Lalu buka `http://localhost:8000`.

## Kredit

Yusup Supyana (YZVKZV) & Muse

## v3 — Panel Aset & Render Server

- **Panel Aset**: upload gambar/audio/model GLB-GLTF dari perangkat; gambar jadi latar/properti, audio per adegan, model jadi objek 3D. Aset ≤3 MB tertanam di JSON proyek.
- **Storage online opsional**: upload aset ke bucket Supabase Storage milik sendiri (anon key + policy; jangan service_role). GitHub Pages statis tidak bisa menerima upload.
- **Render server MP4**: workflow GitHub Actions `Render MP4` merender project JSON di `projects/` menjadi MP4 artifact memakai `tools/render.py` (Pillow + ffmpeg), termasuk judul/dialog terbakar dan audio per adegan.

Detail lengkap: [RENDER-SERVER.md](RENDER-SERVER.md)

## v4 — Tiga Mode Render (tanpa budget)

Pilihan **Mode render** di panel Render/Ekspor:

1. **Three.js Asli** — Chromium headless di GitHub Actions menangkap WebGL
   frame demi frame (deterministik) → MP4. `tools/render_threejs.py`.
2. **Rekam WebM dari browser** — realtime dari perangkat ini; MP4 langsung
   bila browser mendukung, atau konversi `tools/convert-webm-ke-mp4.sh`.
3. **Prosedural Cepat** — renderer 2.5D `tools/render.py` di GitHub Actions,
   tercepat untuk film panjang.

Detail: [RENDER-SERVER.md](RENDER-SERVER.md)

## v4.1 — Layout User Friendly

Alur kerja kini bernomor jelas: **1 Buat Adegan → 2 Karakter & Properti →
3 Animasi Objek → 4 Suara & Dialog → 5 Render Film**. Navigasi langkah di
atas melompat ke bagian terkait. Di HP viewport tampil pertama, tombol/input
minimal sekitar 48 px, panel mengalir ke bawah tanpa menutupi layar, dan
timeline Putar/scrub tetap menempel di bawah agar mudah dijangkau.


## Katalog benda Prompt Otomatis
Prompt mengikuti benda yang disebut: balon udara, kendaraan, tempat, hewan, makanan, alat, langit, dan planet. Benda yang belum tersedia tampil sebagai placeholder berlabel dan dicatat di `missingAssets`, tidak diganti benda lain diam-diam.

## v4.6 — Upload Hasil ke Google Drive

Di langkah 5 Render ada panel **Upload Hasil ke Google Drive**:

1. **Upload langsung** — login Google di browser pengguna sendiri (Google
   Identity Services, scope `drive.file` saja: hanya file yang dibuat
   aplikasi ini). Butuh OAuth **Client ID** Web application milik pengguna
   (gratis, dibuat sekali di Google Cloud Console, origin
   `https://yzvkzv.github.io`), diisi di kotak panel dan tersimpan hanya di
   `localStorage` browser itu. Client ID bersifat publik; **jangan** pernah
   memasukkan Client Secret, password, atau token ke website/repo.
2. **Bagikan ke Aplikasi Drive** — Web Share API; di HP Android pilih Drive.
   Tanpa setup apa pun, cara tercepat untuk Yusup.
3. **Unduh Lagi + Buka Drive** — cadangan manual.

Hasil render GitHub Actions (Mode 1/3) tetap berupa artifact di tab Actions;
upload Drive dari website berlaku untuk hasil rekam browser (Mode 2) dan PNG.

## v4.8 — Scene Lock Architecture

- **Project Bible**: Style Lock + Character Registry + Location Registry sebagai sumber kebenaran tunggal.
- **Shot Sequencer**: shot berantai `prev_shot_id`, satu aksi utama per shot, dialog terpisah dari aksi visual, negative lock.
- **Workflow Lock**: `draft -> keyframe_locked -> video_rendered -> approved`; Generate Video menolak sebelum keyframe dikunci.
- **3 Panel UI**: Project Bible / Shot Sequencer / Inspector & Preview, Auto Prompt Builder, rollback & re-order shot, autosave `localStorage` (`studio_project`).
- Detail dan batas jujur: [SCENE-LOCK.md](SCENE-LOCK.md).

## v4.9 — Pipeline Produksi (Prompt Compiler + Validator)

- Prompt Compiler: payload JSON per shot (style lock + karakter + end_state
  shot sebelumnya + aksi + kamera + negative lock), siap kirim ke API generator
- State machine per shot: draft → keyframe_ready → keyframe_locked →
  clip_ready → locked, riwayat version/seed/prompt_hash, rollback per shot
- Pre-Stitch Validator memeriksa urutan/status/rasio/durasi VO.
  Sejak v7.1 hasilnya hanya catatan opsional dan tidak memblokir
  play/rekam/export.
- Trek audio VO/SFX terpisah dari visual
- Uji pilot 4 shot di website + `node tools/test-pipeline.mjs`
- Detail: SCENE-LOCK.md

## v5.0 — Beat Sheet, Continuity Checker, Render Queue, Bundle

- Pacing VO Indonesia 2–2,5 kata/detik, batas shot 3–5 detik + peringatan pecah shot
- Continuity checker facing/eye_line + peringatan sumbu 180°
- Render queue pending/processing/failed/done + retry + error log prompt_hash
- Master audio VO/BGM/SFX, export bundle JSON + manifest
- Detail: SCENE-LOCK.md

## v6.0 — Pustaka Aksi per Kata Kerja

Prompt Otomatis kini memilih aksi dari kata kerja kalimat dan memperagakannya
di Three.js (website + Mode 1) dan Mode 3 prosedural (`tools/render.py`),
bukan jalan generik. 30 aksi wajib + jalan: mengangkat, menggigit, melempar,
memasang, menyeberang, berlari, melompat, menari, melambai, memegang,
menarik, mendorong, berenang, terbang, jatuh, membuka, menutup, makan,
minum, tidur, bangun, duduk, berdiri, menunjuk, bertepuk tangan, tertawa,
menangis, marah, takut, kaget. Semua bisa dipilih manual di langkah
3 Animasi Objek. Prop baru: papan kayu (`plank`) dan tali (`rope`).

Uji: `node tools/test-actions.mjs` (30 aksi + prompt jembatan buaya 5 shot:
Yusup lift, Buaya bite, Oyen throw, Yusup+Warga install, 2 anak cross).
Proyek uji: `projects/jembatan-buaya-aksi.json`. Render tetap lock 24 fps,
0 rupiah (lokal/GitHub Actions), tanpa API berbayar.

Batas jujur: aksi adalah pose prosedural kartun sederhana (lengan/kaki/
kepala/badan + prop), bukan motion capture; kata kerja di luar pustaka
belum diperagakan dan harus ditambah ke `ACTION_LIBRARY`.

## v6.1 — Aksi Besar Terlihat
- Parser bernomor `Adegan/Shot/Scene 1–N` mempertahankan semua shot; target durasi dibagi sama rata (30 detik + 5 adegan = 5×6 detik).
- Kamera jembatan lebih dekat; aktor/prop aksi besar di foreground: papan terangkat di atas kepala, buaya+tali di tengah, ikan besar meluncur, papan terakhir di depan, 2 anak besar menyeberang melambai.
- Mode 3: proyeksi tinggi objek jembatan diperbaiki agar prop terangkat benar-benar naik di frame.

## v6.2 — Anti-Cache + Aksi Tengah Frame

- Meta no-store + redirect `?v=6.2` sekali agar browser tidak memakai salinan lama (header v6.0 saat kode sudah v6.1).
- Staging Three.js: aktor utama di tengah foreground skala besar, prop di depan tangan (papan diangkat di atas kepala, papan terakhir di depan Yusup+Warga, ikan mulai di dekat kaki Oyen), buaya+tali besar di tengah, anak menyeberang di atas dek menghadap kamera sambil melambai. Tablet Yusup disembunyikan saat aksi tangan.
- Kamera jembatan lebih dekat dan diam; rahang buaya berengsel.

## v6.3 — Komposisi 9:16 + Smart Character & Action Control

- Komposisi diperbaiki dari uji browser v6.2 (karakter terpotong, prop lepas
  tangan, sungai/buaya keluar frame, karakter ganda menghalangi): kamera
  jembatan mundur ke z=11.2, aktor utama sedang (skala .82–.88) di tengah,
  pendukung kecil di tepi, sungai+jembatan+buaya terlihat di latar, prop
  menempel tangan/moncong/cakar, satu buaya saja.
- Karakter hidup: ekspresi mengikuti aksi (determined/angry/wow/excited/sad/
  sleepy), kedip mata, alis bergerak, napas, kepala menoleh halus.
- **Smart Character & Action Control** (prompt = sumber kebenaran):
  ekstrak karakter relevan saja ke registry identitas terkunci (warna/pakaian/
  rambut/deskripsi visual konsisten), karakter hanya muncul di shot yang
  menyebutnya, ekstrak subjek/kata kerja/objek target/urutan/durasi per shot,
  fase aksi awal–proses–akhir + kontak visual, validasi
  relevance/presence/compliance/target/spatial/sequence/continuity, koreksi
  otomatis (hapus tak relevan, tambah subjek/target hilang, kunci identitas,
  clamp posisi dalam frame), peringatan jujur untuk aksi tak didukung
  (idle, bukan aksi palsu). Hasil tersimpan di `smartControl` JSON proyek.

## v6.4 — Rig Karakter + Prop Attachment (fokus aksi terlihat)

- Rig dua ruas untuk semua karakter: bahu→lengan atas→siku→lengan bawah→
  tangan, pinggul→paha→lutut→betis→sepatu. Pose dibaca dari siku/lutut.
- Prop attachment: papan/tali/ikan mengikuti anchor tangan/moncong aktor
  (`attach.refs`), bukan posisi tebakan; ikan lepas pada `releaseAt` lalu
  meluncur busur ke tujuan.
- Pose awal–proses–akhir mengikuti progres shot: jongkok meraih→angkat→
  tahan di atas kepala; rahang membuka→mengatup menggigit; ayun→lepas
  melempar; pegang→turunkan→ketuk memasang; menyeberang sambil melambai.
- Kamera jembatan terkunci z=9.8, aktor utama sedang (skala .8) di tengah,
  sungai+jembatan terlihat di latar, hanya karakter relevan per shot.

## v6.6 — Open Source MIT/Apache (konsep, implementasi sendiri)

- Wajah canvas ekspresif (mata besar, alis, mulut lip-sync, kedip) — konsep labs-studio (MIT).
- Pose blending: pose aksi menyatu halus dari pose dasar di awal/akhir shot — konsep labs-studio (MIT).
- Screenplay JSON sumber kebenaran + lint + tombol unduh di langkah Render — konsep vithree (MIT).
- Frame deterministik: renderFrame dikuantisasi grid 24 fps, fase karakter dari seed nama — konsep vithree (MIT).
- Aset lalat/nyamuk/semut bersayap mengepak; prompt "lalat terbang" tidak lagi jadi bola/karakter lain.
- Atribusi lengkap: THIRD-PARTY-NOTICES.md. Pola auto-rig client-side (auto-rig-web, Apache-2.0) jadi acuan tahap berikutnya.

## v7.2 — UI Light + Rekam Episode 001 Diperbaiki

- UI diganti **light** (putih/krem, aksen emas) sesuai permintaan Yusup.
- Rekam diperbaiki: status/error rekam kini **terlihat** di dekat tombol
  Episode 001 (sebelumnya pesan hanya di panel langkah 5 dan error
  MediaRecorder diam saja, sehingga terasa "tidak bisa direkam").
- Rantai fallback format otomatis MP4 → WebM → bawaan browser; komposit
  tetap 720×1280 untuk 9:16 agar ringan di HP.
- Saat merekam, tap tombol rekam yang sama lagi = **Berhenti & Simpan**
  (tidak wajib menunggu 120 detik); selesai tetap Share ke Drive tanpa login.

## v7.1 — Rekam Langsung Anti Ribet (Tanpa Blokir Validator)

- Tombol besar **● Play + Rekam Episode 001 Sekarang (120 dtk)** di Prompt
  Otomatis: satu tap memuat Episode 001, play dari awal, dan merekam.
- Tombol besar **● Rekam Sekarang (Langsung)** di langkah 5 Render untuk
  film apa pun; format otomatis MP4 bila browser mendukung, selain itu WebM.
- Rekam WebM/MP4 dan render server **tidak lagi diblokir** Pre-Stitch
  Validator/Scene Lock dan tidak diarahkan ke panel Scene Lock. Validator
  tetap ada sebagai pemeriksaan opsional (catatan saja).
- Selesai rekam: file terunduh, halaman bergeser ke tombol
  **Share ke Drive** (Web Share API, tanpa login OAuth/Client ID);
  cadangan Unduh + Buka Drive tetap ada.

## v7.0 — Episode 001 Full di Web + HP Attach + Aksi Bersama

- Tombol **Episode 001 — Dengan Ikhlas Kita Bisa ke Atas** di Prompt Otomatis: 8 shot × 15 detik = 120 detik, karakter resmi Ibu+Cecep, dialog subtitle, **web tanpa suara (TTS mati), dubbing Jarvis terpisah**.
- HP/prop kecil posisi dasar sinkron ke tangan aktor (bukan tepi frame); kata kerja shot berlaku ke semua subjek (cewek+cowok mendorong = dua-duanya); target besar dorong/tarik kontak di belakang target, tidak ditempel tangan.
- Instruksi aksi tidak lagi jadi subtitle; orbit kamera mati secara bawaan (kamera terkunci).
- Proyek: `projects/dengan-ikhlas-episode-001.json`.
- Drive: tombol **Share ke Drive** (Web Share API) — tanpa login OAuth, tanpa Client ID; cadangan Unduh + Buka Drive.

## v6.8 — Staging Anti-Tumpang-Tindih

- Solver slot deterministik: karakter per shot hanya yang disebut prompt,
  tiap karakter slot x sendiri, skala mengecil seiring jumlah, duplikat dihapus.
- Tanpa karakter fallback: shot tanpa subjek tampil kosong.
- Prop target generik menempel anchor tangan/moncong (attach), bukan posisi tebakan.
- Kamera prompt otomatis terkunci (`move:'none'`, posisi view selalu diterapkan).
- Registry Cecep/Rinrin/Andra/Perempuan/Laki-laki; Ibu kerudung marun.

## v6.7 — Engine Render vithree (MIT)

Website tetap editor/prompt; render film memakai **vithree** (MIT,
dogukanerguner/vithree, dipin `9ae233b`) di GitHub Actions.
Tombol **Unduh Screenplay vithree JSON** di langkah 5 Render menghasilkan
`films/<nama>.json`; konverter CLI: `node tools/studio-to-vithree.mjs`.
Film uji: `films/jembatan-buaya.json`, `films/lalat-padi.json`.
Panduan: `RENDER-VITHREE.md`; lisensi: `THIRD-PARTY-NOTICES.md`.


## v7.3 — Prompt Quality Guard

- Prompt tetap menjadi sumber kebenaran untuk karakter, aksi utama, target objek, dan urutan adegan.
- Karakter yang tidak disebut pada adegan terkait disaring; karakter berulang memakai identitas visual dari registry proyek.
- Setiap adegan menyimpan `promptContract` berisi teks sumber, daftar karakter wajib, aksi, target, dan kebijakan kontinuitas.
- `qualityReport` disimpan bersama proyek/JSON, dan storyboard + scene lock diperbarui setelah validasi akhir.
- Status audit ditampilkan setelah generator selesai; kata kerja yang belum didukung animasi ditandai sebagai peringatan, bukan diklaim berhasil.
- Pemeriksaan regresi: `npm run test:prompt-quality` dan `npm run check:inline` (Node.js 20+).

**Batas kemampuan:** generator prompt otomatis di browser masih deterministik/berbasis aturan dan renderer Three.js prosedural. Ini bukan model AI generatif yang memahami semua bahasa secara semantik atau menghasilkan gerak manusia realistis dari video. Integrasi API eksternal untuk generasi gambar/video memerlukan provider, kredensial, dan biaya/kuota tersendiri; rahasia API tidak boleh ditanam di GitHub Pages.


## v8.0 — Narrative Story Beat Planner

- Cerita tanpa penomoran adegan dipecah mengikuti urutan kalimat dan penghubung waktu seperti “lalu”, “kemudian”, dan “setelah itu”.
- Subjek yang tidak disebut ulang pada aksi lanjutan dibawa dari klausa sebelumnya agar karakter tidak hilang saat prompt memakai kata ganti implisit.
- Penomoran adegan eksplisit dari pengguna dipertahankan tanpa ditulis ulang.
- Rencana beat sumber disimpan pada `smartControl.beat_plan` dan prompt asli disimpan pada `sourcePrompt`.
- Pengujian regresi baru: `npm run test:story-beats`.
