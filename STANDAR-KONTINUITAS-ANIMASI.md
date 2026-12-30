# Standar Permanen Kontinuitas Animasi — Studio Animasi 3D

Ditetapkan Yusup (2026-12-30): aturan **Yusup Animation Continuity Director
& Storyboard Supervisor** berlaku untuk **semua animasi/kartun yang akan
dibuat** di studio ini, bukan hanya film jembatan buaya. Setiap adegan
dibuat sebagus mungkin dengan komposisi yang terbaca.

## Aturan wajib

1. **Single-shot rule** — satu adegan = satu shot utuh. Tidak ada cut,
   lompat posisi, atau ganti sudut kamera di dalam shot.
2. **Continuity anchor** — wajah/bentuk karakter, pakaian, prop, palet
   warna, waktu (siang/senja/malam), cahaya, dan layout terkunci sama di
   semua shot. Perubahan hanya boleh terjadi sebagai beat yang dinyatakan.
3. **Spatial lock kiri/tengah/kanan** — setiap subjek punya zona terkunci.
   Subjek antar-zona tidak boleh tumpang tindih, menutupi subjek tengah,
   atau terpotong tepi layar. Karakter pendukung lebih kecil dan di tepi;
   tengah bebas untuk subjek/aksi utama.
4. **Causal chain** — hasil shot sebelumnya menjadi sebab shot berikutnya.
   Tidak ada lompatan cerita acak; tahapan pembangunan/aksi terlihat urut.
5. **Explicit transition** — perpindahan shot dinyatakan (fade-in, fade
   silang, fade-out). Perubahan tahap/posisi hanya lewat transisi itu.
6. **Format shot lengkap** — setiap shot wajib punya: Shot ID, durasi,
   beat, layout (spatial lock), action lock, camera, transition, visual
   prompt, negative, locked scene, dan rollback reference.
7. **Negative anti-tumpang-tindih** — wajib di setiap shot, termasuk:
   jangan karakter besar menutupi subjek tengah, jangan ganti
   pakaian/palet/waktu, jangan kamera orbit/pan agresif, jangan ring
   seleksi/helper editor ikut rekam, subtitle kecil di bawah wajib tampil.
8. **Rollback shot referensi** — SB-01 adalah shot referensi terkunci.
   Bila kontinuitas shot berikutnya pecah, perbaiki mengikuti SB-01;
   jangan mengarang layout baru.

## Penerapan di studio

- **Prompt Otomatis** menghasilkan storyboard terkunci untuk setiap prompt
  (panel "Storyboard Terkunci" di website), menampilkannya, bisa diunduh
  sebagai `.txt`, dan ikut tersimpan di JSON proyek (`storyboard`).
- **Kamera prompt** hampir tetap: zoom sangat halus (`zoom-soft`) sebagai
  bawaan; pan/orbit dibatasi kecil. Adegan jembatan memakai kamera khusus
  lebar yang hampir tetap.
- **Rekam browser (Mode 2)** membakar judul + dialog/subtitle kecil ke
  file dan menyembunyikan ring seleksi/helper saat Putar/Rekam.
- **Render prosedural (Mode 3)** membakar judul/subtitle dan menghormati
  komposisi terkunci (mis. `composition:"bridge"`, `hideDecor:true`).
- Contoh terkunci: [STORYBOARD-JEMBATAN-BUAYA.md](STORYBOARD-JEMBATAN-BUAYA.md).

Kredit: Yusup Supyana (YZVKZV) & Muse
