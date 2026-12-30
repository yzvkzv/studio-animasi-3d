# Render Server & Storage Aset — Studio Animasi 3D v3

## 1. Panel Aset (storage)

Di studio ada **Panel Aset** untuk upload dari perangkat:

- **Gambar** → bisa jadi latar adegan atau properti gambar 3D.
- **Audio** → diputar saat adegan berjalan (tombol Putar), dan ikut render server.
- **Model GLB/GLTF** → dimuat sebagai objek 3D (GLTFLoader), diskala otomatis.
  Catatan: GLTF yang butuh file tekstur eksternal tidak ikut; pakai GLB satu file.

Aset ≤3 MB tertanam (dataUrl) di JSON proyek, jadi ikut tersimpan dan bisa
dirender server. Aset lebih besar hanya hidup di sesi browser sampai
diupload ke storage online.

### Storage online (Supabase)

GitHub Pages adalah hosting statis: tidak bisa menerima upload dan tidak
boleh menyimpan secret. Untuk aset permanen/online:

1. Buat project di Supabase, buat **Storage bucket** (mis. `studio-assets`),
   tandai public bila URL aset boleh diakses publik.
2. Buat policy Storage yang mengizinkan `INSERT`/`UPDATE` untuk role `anon`
   hanya pada bucket/folder itu (atau lebih aman: login user + policy per user).
   Tanpa policy, upload dari browser akan ditolak — itu memang pengamannya.
3. Di studio, isi URL Supabase, **anon/public key**, nama bucket, simpan,
   lalu **Upload Aset ke Supabase**. URL publik aset tersimpan di proyek.

Jangan pernah memasukkan `service_role` key ke website/browser.
Vercel Blob tidak dipakai langsung dari browser karena token-nya adalah
secret server; bila ingin Blob, perlu endpoint server kecil yang membuat
client token — belum termasuk di repo ini.

## 2. Render server MP4 (GitHub Actions)

Workflow `.github/workflows/render.yml` merender project JSON menjadi MP4
dengan `tools/render.py` (Pillow + ffmpeg), lalu mengupload hasilnya
sebagai **artifact** `studio-animasi-3d-render` (tersimpan 14 hari).

Cara pakai:

1. Di studio, klik **Siapkan Render Server MP4** → JSON proyek terunduh.
2. Simpan JSON itu ke folder `projects/` di repo ini (mis. `projects/filmku.json`),
   commit/push. Push JSON di `projects/` otomatis memicu render contoh,
   atau jalankan manual:
3. Buka tab **Actions → Render MP4 → Run workflow**, isi path project
   (mis. `projects/filmku.json`) dan FPS, lalu Run.
4. Setelah hijau, unduh artifact `studio-animasi-3d-render` berisi `render.mp4`.

Renderer server adalah renderer prosedural 2.5D bergaya studio (bukan
tangkapan WebGL Three.js): multi-adegan, keyframe, animasi preset, judul,
dialog/subtitle terbakar, fade, gambar latar/properti, dan audio per adegan
ikut. Model GLB tampil sebagai kotak placeholder bertanda GLB di render
server; model aslinya tampil penuh di studio browser.

Render lokal (opsional):

```bash
pip install Pillow   # + ffmpeg terpasang
python3 tools/render.py --project projects/contoh.json --output render.mp4 --fps 24
```

Batas: GitHub Actions gratis punya kuota menit dan timeout job 30 menit di
workflow ini; film 5–7 menit masih masuk akal, render per adegan bila perlu.

## 3. Tiga mode render (ditetapkan Yusup, semuanya tanpa budget)

Di panel **Render / Ekspor** studio ada pilihan **Mode render**:

### Mode 1 — Three.js Asli (GitHub Actions + Chromium headless)
Tampilan WebGL Three.js yang persis seperti di browser, ditangkap frame
demi frame secara deterministik (waktu diatur eksplisit per frame, bukan
realtime) oleh Chromium headless di runner GitHub Actions, lalu di-encode
MP4. Gratis, tanpa server berbayar; beban berat di GitHub.
- Cara: pilih Mode 1 → **Siapkan Render Server MP4** → JSON berisi
  `"renderMode":"threejs"` → simpan ke `projects/` → jalankan workflow
  **Render MP4** (atau workflow khusus **Render Three.js Asli** bila sudah
  dipasang dari `render-threejs-workflow.txt`).
- Mesinnya: `tools/render_threejs.py` (Playwright + Chrome bawaan runner,
  software rendering SwiftShader). Judul/dialog overlay ikut terekam.
  Audio per adegan dari aset dataUrl ikut dimux; tanpa audio, track senyap.
- Batas: lebih lambat dari Mode 3 (screenshot per frame); film panjang
  render per adegan/bagian. Timeout job workflow 30–60 menit.

### Mode 2 — Rekam WebM dari browser (+ konversi MP4)
Tombol **Rekam WebM** merekam canvas studio secara realtime dari browser
ini (termasuk audio adegan bila browser mengizinkan). Bila browser
mendukung, tombol **Rekam MP4 langsung** menghasilkan MP4 tanpa konversi.
Konversi WebM→MP4:
```bash
bash tools/convert-webm-ke-mp4.sh studio-animasi-3d.webm
# atau manual:
ffmpeg -i studio-animasi-3d.webm -c:v libx264 -pix_fmt yuv420p -c:a aac studio-animasi-3d.mp4
```
Batas: realtime (film 3 menit = rekam 3 menit), kualitas tergantung
perangkat, judul/dialog overlay HTML tidak ikut (hanya canvas 3D).

### Mode 3 — Prosedural Cepat (GitHub Actions)
Renderer prosedural 2.5D `tools/render.py` seperti sebelumnya: paling
cepat dan stabil untuk film panjang, subtitle/dialog terbakar, audio per
adegan. Visual bergaya studio, bukan tangkapan WebGL.
Pilih Mode 3 → JSON berisi `"renderMode":"procedural"` → workflow yang sama.


## Lock 24 fps (ditetapkan Yusup, 2026-12-30)

Semua render video studio dikunci di **24 fps**: default workflow
GitHub Actions `fps=24`, default `tools/render.py --fps 24`, dan
`tools/render_threejs.py --fps 24`. Jangan ubah tanpa izin Yusup.

## Mode 3 detail + TTS + Prompt Otomatis (v4.2)

Mode 3 sekarang detail: squash & stretch, antisipasi lompat, ayunan
lengan/kaki berlawanan, ekor/rambut/telinga secondary motion, ekspresi +
kedip + lip-sync mengikuti dialog, bayangan kontak menyusut saat objek
terangkat, permukaan air `surface:"water"` (riak + pantulan), parallax
berlapis (awan/gunung/bukit/rumput depan), kamera zoom/pan/orbit halus,
vignette, supersampling 1,5x, validasi frame, lock 24 fps.
Timing dialog mengikuti suara: `dialogues:[{speaker,text,start,duration}]`
atau dialog tunggal dibagi proporsional; durasi adegan mengikuti panjang
audio adegan (+0,4 dtk jeda) kecuali `durationLocked:true`.

TTS langsung di website memakai Web Speech API (suara bawaan browser/HP,
pilih suara/kecepatan/pitch, tombol Dengarkan). Batas jujur: browser tidak
mengizinkan suara TTS ditangkap MediaRecorder, jadi rekaman WebM/MP4
browser tidak berisi TTS. Render server memakai espeak-ng bila terpasang
di runner (suara server, berbeda dari suara browser); workflow saat ini
perlu ditambah `espeak-ng` pada langkah apt (isi terbaru ada di
render-workflow.txt, dipasang lewat browser karena integrasi tidak punya
izin Workflows). Fallback yang selalu ikut file final: upload audio
sendiri di Panel Aset.

Panel Prompt Otomatis adalah generator aturan lokal di browser (bukan AI
cloud, tanpa API berbayar): kata kunci ide diubah jadi adegan, karakter/
properti, dialog, animasi, kamera, dan TTS. Hasilnya bebas diedit.


## Katalog benda Prompt Otomatis
Prompt mengikuti benda yang disebut: balon udara, kendaraan, tempat, hewan, makanan, alat, langit, dan planet. Benda yang belum tersedia tampil sebagai placeholder berlabel dan dicatat di `missingAssets`, tidak diganti benda lain diam-diam.
