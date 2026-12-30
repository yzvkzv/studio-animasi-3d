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
