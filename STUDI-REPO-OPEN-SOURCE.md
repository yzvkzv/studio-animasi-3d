# Studi Repo Open Source Mirip Studio Animasi 3D

Tanggal: 30 Desember 2026. Semua repo dipelajari dari README/source; tidak ada kode/aset yang disalin. Konsep diterapkan clean-room.

## Ringkasan per repo

| Repo | Lisensi | Nilai utama | Batas |
|---|---|---|---|
| codewithsiddique-04/3d-video-studio | tidak ada LICENSE umum (hanya pihak ketiga MIT) | workflow 9 tahap, visual bible, look sheet, rig check per kalimat, QA | butuh Claude Pro + Cartesia berbayar; jangan salin |
| dogukanerguner/vithree | MIT (+ THIRD_PARTY) | screenplay JSON, deterministic frame, action DSL kaya, lint, render Actions | muda, render software lambat |
| Sheggyb/AnimStudio | AGPL-3.0 | auto skeleton siluet, skeleton standar+retarget, Moves slider, IK two-bone, plant feet | AGPL menular bila kode disalin; server lokal |
| thoriqalqi/labs-studio | MIT | wajah canvas, toon+outline+rim, pose blending, sample(doc,t), contact sheet, WebCodecs | server lokal+ffmpeg, ElevenLabs berbayar |
| n1khy/auto-rig-web | Apache-2.0 | pipeline GLB→worker→weights→ekspor client-side Rp0 | joint bbox rapuh, ONNX tanpa model |

## Diterapkan sekarang (v6.5)
- Toon shading (gradient 4 tingkat) + rim light emas agar karakter terbaca di HP.
- Contact Sheet QA: frame tengah tiap shot deterministik, label S01/waktu/nama, untuk cek aksi terbaca tanpa subtitle sebelum render.

## Berikutnya (prioritas)
1. Screenplay JSON sumber kebenaran + validator/rig-check (konsep vithree/3d-video-studio).
2. Wajah canvas ekspresi/kedip/lip-sync + pose blending (konsep labs-studio).
3. Skeleton standar + preset gerakan slider + IK two-bone drag joint (konsep AnimStudio, tulis sendiri).
4. Auto-rig GLB client-side worker (pola auto-rig-web, Apache-2.0 dengan atribusi bila kode dipakai).
5. Render WebGL Actions + still/sheet/lint/range; WebCodecs MP4 bila HP mendukung.

## Dihindari
API berbayar sebagai syarat, menyalin kode AGPL/tanpa lisensi, aset/karakter repo lain, server lokal wajib, ONNX tanpa model, graph editor berat di mobile.
