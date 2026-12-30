# Render Engine vithree (MIT) — Studio Animasi 3D v6.7

Arsitektur terbaik menurut Jarvis: **website = editor/prompt, vithree = engine render**
di GitHub Actions (Rp0, berat di GitHub, lock 24 fps). vithree adalah engine kartun
Three.js frame-accurate berlisensi MIT (dogukanerguner/vithree, dipin commit `9ae233b`
di `package.json`); atribusi + teks lisensi lengkap di `THIRD-PARTY-NOTICES.md`.

## Alur
1. Buat adegan di website, klik **Unduh Screenplay vithree JSON** (langkah 5 Render),
   atau pakai project JSON yang sudah ada.
2. Konversi bila perlu: `node tools/studio-to-vithree.mjs projects/jembatan-buaya-aksi.json films/jembatan-buaya.json`
3. Simpan hasil sebagai `films/<nama>.json` di repo.
4. GitHub → Actions → **Render vithree** → Run workflow → isi nama film.
   Workflow: install vithree, `lint`, still QA, `render`, artifact MP4 (14 hari).

## Film uji siap render
- `films/jembatan-buaya.json` — 5 shot: Yusup carry papan, Buaya angry+hop+point tali,
  Oyen throw ikan ke Buaya, Yusup put papan + Warga point, 2 anak walk + wave.
  Hanya karakter relevan per shot (show/hide eksplisit), set lake, 720x1280, 24 fps.
- `films/lalat-padi.json` — hanya Lalat (bird kecil) hop/spin/walk di meadow; tidak ada
  karakter tambahan.

## Catatan jujur
- Konverter memetakan aksi Studio ke aksi nyata vithree; `bite` belum ada di vithree,
  dipetakan ke mood angry + hop + point tali (bukan klaim menggigit).
- Workflow hanya `workflow_dispatch` agar tidak render otomatis saat push.
- Bila tombol workflow tidak muncul, file workflow belum terpasang di repo
  (izin Workflows): pasang `render-vithree-workflow.txt` sebagai
  `.github/workflows/render-vithree.yml` lewat browser GitHub.
