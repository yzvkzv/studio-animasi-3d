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
