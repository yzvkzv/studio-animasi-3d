# Studio Animasi Canvas v9.0

Studio film kartun web yang dibangun ulang dari nol pada 31 Desember 2026 atas arahan Yusup Supyana. Asset dan engine lama (Three.js, vithree, katalog asset) dibuang dari halaman utama.

Live: https://yzvkzv.github.io/studio-animasi-3d/?v=9.0

## Teknologi

- **GSAP** — gerakan, timeline, kamera pan/zoom, dan transisi antar adegan.
- **Canvas** — seluruh latar dan karakter digambar dengan kode, tanpa file gambar.
- **Sprite animation** — sprite sheet 8 frame per karakter dan gerakan, dibuat di offscreen canvas.
- **Frame interpolation** — lerp + easing keyframe posisi dan crossfade antar frame sprite agar gerakan halus; bisa dimatikan, plus onion skin.

## Fitur

- UI light krem-emas yang nyaman di mata.
- Canvas 720×1280 (9:16), dikunci 24 fps.
- Prompt Bahasa Indonesia: hanya karakter yang disebut yang muncul.
- Karakter Cecep, Ibu, Rinrin, Andra, Perempuan, Laki-laki, Oyen; gerakan jalan, lari, lompat, melambai, menari, duduk, mengetik, diam.
- Latar sawah, dapur, jembatan sungai, pantai, kota, gunung.
- Play, jeda, scrub, daftar adegan, subtitle opsional (default mati).
- Rekam langsung dari canvas (MP4 bila browser mendukung, selain itu WebM), ekspor PNG, simpan/buka proyek JSON. Tanpa login, tanpa validator, Rp0.

Kredit: Yusup Supyana (YZVKZV) & Muse — Yusup Enterprise.
