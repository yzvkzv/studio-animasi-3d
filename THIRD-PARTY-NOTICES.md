# Third-Party Notices — Studio Animasi 3D

Studio Animasi 3D adalah karya Yusup Supyana (YZVKZV) & Muse.
Sejak v6.7, **vithree dipakai sebagai engine render** di GitHub Actions
(dependency `github:dogukanerguner/vithree#9ae233b` di package.json;
tidak divendor ke repo ini). Repo lain konsepnya dipelajari lalu
diimplementasikan sendiri (clean-room).

- **vithree** — dogukanerguner/vithree — lisensi MIT.
  Konsep: screenplay JSON sebagai sumber kebenaran, frame deterministik,
  lint sebelum render, render frame-accurate.
- **labs-studio** — thoriqalqi/labs-studio — lisensi MIT.
  Konsep: wajah canvas (ekspresi/kedip/lip-sync), pose blending,
  toon shading + rim light, contact sheet QA, sample(project, t).
- **auto-rig-web** — n1khy/auto-rig-web — lisensi Apache-2.0.
  Konsep: pipeline rigging GLB client-side di browser (Rp0, tanpa upload).
  Fitur auto-rig penuh belum terpasang; pola arsitekturnya jadi acuan.

Repo lain yang dipelajari tetapi kodenya TIDAK dipakai:
- Sheggyb/AnimStudio (AGPL-3.0) — hanya konsep umum rig/IK.
- codewithsiddique-04/3d-video-studio (tanpa LICENSE umum) — hanya workflow.

Three.js dipakai melalui CDN sesuai lisensi MIT-nya.

---

## Lisensi MIT — vithree

MIT License

Copyright (c) 2026 vithree contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
