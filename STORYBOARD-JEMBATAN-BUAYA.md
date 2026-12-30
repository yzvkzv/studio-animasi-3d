# Storyboard Terkunci — Film Jembatan Buaya

Referensi terkunci untuk film 120 detik (3 shot x 40 detik). Generator
Prompt Otomatis menghasilkan storyboard yang sama dengan durasi mengikuti
prompt; layout, anchor, dan action lock tidak berubah. Standar umum:
[STANDAR-KONTINUITAS-ANIMASI.md](STANDAR-KONTINUITAS-ANIMASI.md).
Proyek uji: [projects/jembatan-buaya.json](projects/jembatan-buaya.json).

```text
STORYBOARD TERKUNCI — Jembatan Buaya
Standar permanen semua animasi/kartun: STANDAR-KONTINUITAS-ANIMASI.md
Director: Yusup Animation Continuity Director & Storyboard Supervisor

ATURAN WAJIB
1. Single-shot rule: satu adegan = satu shot utuh; tidak ada cut, lompat posisi, atau ganti sudut di dalam shot.
2. Continuity anchor: wajah/bentuk karakter, pakaian, prop, palet warna, waktu (siang/senja/malam), dan layout sama di semua shot kecuali perubahan yang dinyatakan sebagai beat.
3. Spatial lock: zona kiri, tengah, dan kanan terkunci; subjek antar-zona tidak boleh tumpang tindih atau menutupi subjek tengah.
4. Causal chain: hasil shot sebelumnya menjadi sebab shot berikutnya (tiang -> papan -> pagar/ramp -> menyeberang).
5. Explicit transition: fade-in/fade silang/fade-out dinyatakan per shot; perubahan tahap hanya terjadi lewat transisi itu.
6. Negative anti-tumpang-tindih wajib di setiap shot.
7. Rollback: bila kontinuitas pecah, kembali ke shot referensi terkunci (SB-01), jangan mengarang layout baru.

CONTINUITY ANCHOR
- Karakter/pakaian: Yusup (jas abu-abu, kemeja putih, dasi abu muda, tablet hitam) zona kiri; Oyen kucing oranye baju merah zona kiri-dekat; Warga biru topi emas zona kanan; Anak Desa oranye pita pink zona kanan-dekat, hanya menyeberang lewat tengah pada shot terakhir.
- Prop: Jembatan kayu coklat searah jalan (tiang berpasangan -> papan setengah -> papan penuh + pagar emas + ramp kedua tepi); sungai pita biru melintang; dua buaya hijau skala wajar terkunci di sungai di bawah dek.
- Palet: Langit #87ceeb, rumput #58a447, sungai #38bdf8, dek coklat #a16207/#b45309, aksen emas #d4af37.
- Waktu: Siang cerah konsisten di semua shot; tidak ada perubahan cuaca/waktu.
- Layout: Kiri: Yusup+Oyen kecil di tepi. Tengah: jalan -> dek jembatan -> sungai, selalu bebas. Kanan: Warga+Anak kecil di tepi. Tanpa gunung/rumah/desa pengganggu.

SB-01 | Durasi: 40 detik | Locked scene: Rencana Jembatan
Beat (causal chain): Sebab: anak desa tidak bisa menyeberangi sungai berbuaya. Yusup dan warga memasang tiang jembatan berpasangan; buaya berenang di sungai di bawah rencana dek.
Layout (spatial lock): Kiri: Yusup+Oyen kecil di tepi | Tengah: jalan-dek-sungai bebas, tanpa karakter di tengah | Kanan: Warga + Anak kecil di tepi
Action lock: Yusup idle zona kiri, Oyen idle kiri-dekat, Warga melambai zona kanan, Anak melambai kanan-dekat; buaya berenang menyamping di pita sungai; hanya tiang + 2 papan awal yang terlihat.
Camera: Kamera jembatan lebar, hampir tetap, gerakan zoom-soft; tanpa orbit/pan besar.
Transition: Fade-in eksplisit dari hitam di awal shot.
Visual prompt: Shot tunggal 9:16 siang cerah: jalan kuning foreground menuju dek jembatan kayu searah jalan menyeberangi pita sungai biru; karakter kartun kecil terkunci di tepi kiri/kanan; buaya hijau skala wajar berenang di sungai di bawah dek; tahap jembatan: tiang berpasangan; subtitle kecil di bawah: "Sungai ini ada buayanya, kita bangun jembatan yang aman!"
Negative: Jangan tumpang tindih; jangan karakter besar di foreground; jangan karakter menutupi dek/sungai; jangan jembatan melintang layar; jangan buaya keluar sungai/naik darat/menembus karakter; jangan buaya raksasa; jangan gunung/rumah/desa pengganggu; jangan orbit/pan kamera; jangan ganti pakaian/palet/waktu; jangan ring seleksi/helper editor ikut rekam; subtitle kecil di bawah wajib tampil.
Rollback: SB-01 adalah shot referensi terkunci utama.

SB-02 | Durasi: 40 detik | Locked scene: Buaya Mengganggu
Beat (causal chain): Akibat: tiang berdiri, papan dipasang setengah dari tepi dekat. Buaya berenang menyamping melewati bawah dek dan mengganggu, tetapi tetap terkunci di sungai; karakter bereaksi dari tepi.
Layout (spatial lock): Kiri: Yusup+Oyen kecil di tepi | Tengah: jalan-dek-sungai bebas, tanpa karakter di tengah | Kanan: Warga + Anak kecil di tepi
Action lock: karakter tetap di zona tepi (ekspresi kaget), tidak ada yang masuk tengah; buaya utama berenang melewati bawah dek setengah jadi; papan berhenti di tengah sungai.
Camera: Kamera jembatan lebar, hampir tetap, gerakan zoom-soft; tanpa orbit/pan besar.
Transition: Fade silang eksplisit 0,35 detik dari shot sebelumnya; perubahan tahap hanya lewat transisi ini.
Visual prompt: Shot tunggal 9:16 siang cerah: jalan kuning foreground menuju dek jembatan kayu searah jalan menyeberangi pita sungai biru; karakter kartun kecil terkunci di tepi kiri/kanan; buaya hijau skala wajar berenang di sungai di bawah dek; tahap jembatan: papan setengah; subtitle kecil di bawah: "Awas, buaya lewat di bawah jembatan!"
Negative: Jangan tumpang tindih; jangan karakter besar di foreground; jangan karakter menutupi dek/sungai; jangan jembatan melintang layar; jangan buaya keluar sungai/naik darat/menembus karakter; jangan buaya raksasa; jangan gunung/rumah/desa pengganggu; jangan orbit/pan kamera; jangan ganti pakaian/palet/waktu; jangan ring seleksi/helper editor ikut rekam; subtitle kecil di bawah wajib tampil.
Rollback: Rollback ke SB-01 bila anchor/layout/palet pecah; perbaiki shot ini mengikuti SB-01, jangan buat layout baru.

SB-03 | Durasi: 40 detik | Locked scene: Jembatan Selesai
Beat (causal chain): Akibat akhir: papan penuh, pagar dan ramp selesai. Anak Desa menyeberang di atas dek mengikuti sumbu jalan sampai tepi seberang; semua merayakan dari zona masing-masing.
Layout (spatial lock): Kiri: Yusup+Oyen kecil di tepi | Tengah: jalan-dek-sungai bebas, Anak menyeberang di dek | Kanan: Warga kecil di tepi
Action lock: Anak berjalan satu arah di tengah dek dari foreground ke tepi seberang tanpa berhenti/berbalik; Yusup melambai, Oyen melompat, Warga menari di zona tepi; buaya menjauh tetap di sungai.
Camera: Kamera jembatan lebar, hampir tetap, gerakan zoom-soft; tanpa orbit/pan besar.
Transition: Fade silang eksplisit dari shot sebelumnya, lalu fade-out di akhir film.
Visual prompt: Shot tunggal 9:16 siang cerah: jalan kuning foreground menuju dek jembatan kayu searah jalan menyeberangi pita sungai biru; karakter kartun kecil terkunci di tepi kiri/kanan; buaya hijau skala wajar berenang di sungai di bawah dek; tahap jembatan: selesai dengan pagar dan ramp; subtitle kecil di bawah: "Hore, aku bisa menyeberang dengan aman!"
Negative: Jangan tumpang tindih; jangan karakter besar di foreground; jangan karakter menutupi dek/sungai; jangan jembatan melintang layar; jangan buaya keluar sungai/naik darat/menembus karakter; jangan buaya raksasa; jangan gunung/rumah/desa pengganggu; jangan orbit/pan kamera; jangan ganti pakaian/palet/waktu; jangan ring seleksi/helper editor ikut rekam; subtitle kecil di bawah wajib tampil.
Rollback: Rollback ke SB-01 bila anchor/layout/palet pecah; perbaiki shot ini mengikuti SB-01, jangan buat layout baru.

```
