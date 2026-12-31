#!/usr/bin/env python3
"""Uji render PARALEL GitHub Actions: Raka jalan di pematang sawah, 10 detik.

Teknik cepat:
- Frame range dibagi 4 segmen, dirender bersamaan oleh 4 proses
  (multiprocessing) -> memanfaatkan vCPU runner.
- Tiap segmen langsung dipipe raw RGB ke ffmpeg sendiri
  (libx264 preset veryfast, crf 20), tanpa file PNG per frame.
- Segmen digabung concat demuxer stream-copy (tanpa re-encode).
- Audio suling/angin disintesis stdlib, dicampur sekali di akhir.
Hanya Pillow + stdlib (sesuai workflow render.yml yang ada).
"""
import math, multiprocessing as mp, os, random, subprocess, tempfile, time, wave
from array import array
from PIL import Image, ImageDraw, ImageFilter

W, H, FPS, DUR = 1280, 720, 24, 10
SEGMENTS = 4

def lerp(a, b, t): return a + (b - a) * t
def mix(c1, c2, t): return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))

_GRAD = None
def grad(top, bot):
    global _GRAD
    if _GRAD is None:
        small = Image.new("RGB", (1, H))
        for y in range(H):
            small.putpixel((0, y), mix(top, bot, y / H))
        _GRAD = small.resize((W, H))
    return _GRAD.copy()

def hills(d, base, amp, col, seed=0, shift=0):
    pts = [(0, H)]
    for x in range(0, W + 40, 40):
        pts.append((x, base + math.sin((x + shift) / 210 + seed) * amp
                    + math.sin((x + shift) / 73 + seed * 2) * amp * .3))
    pts.append((W, H)); d.polygon(pts, fill=col)

def terraces(d, y0, shift):
    for i in range(7):
        y = y0 + i * 52
        c = mix((110, 160, 78), (52, 96, 58), i / 7)
        pts = [(0, y + math.sin(i) * 8)]
        for x in range(0, W + 80, 80):
            pts.append((x, y + math.sin((x + shift) / 260 + i * 1.7) * 14))
        pts += [(W, H), (0, H)]; d.polygon(pts, fill=c)
        d.line(pts[:17], fill=mix(c, (225, 205, 135), .4), width=3)
        off = int(shift * (0.4 + i * 0.12)) % 70
        for x in range(-off, W, 70):
            d.line([(x, y + 20), (x - 6, y + 2)], fill=mix(c, (205, 230, 145), .55), width=2)
        # kilau air petak sawah
        if i in (1, 3, 5):
            for x in range(-int(shift * .5) % 260, W, 260):
                d.line([(x, y + 30), (x + 90, y + 26)], fill=(190, 220, 215), width=3)

def saung(d, x, y, s=1.0):
    d.rectangle([x, y, x + 230 * s, y + 130 * s], fill=(104, 74, 46))
    for i in range(6):
        d.line([(x + i * 46 * s, y), (x + i * 46 * s, y + 130 * s)], fill=(80, 56, 36), width=max(2, int(3 * s)))
    d.polygon([(x - 35 * s, y), (x + 115 * s, y - 82 * s), (x + 265 * s, y)], fill=(72, 52, 34))
    for i in range(9):
        d.line([(x - 20 * s + i * 30 * s, y - 4 * s), (x + 100 * s, y - 74 * s)], fill=(104, 78, 44), width=max(1, int(2 * s)))
    d.rectangle([x + 82 * s, y + 42 * s, x + 150 * s, y + 130 * s], fill=(44, 32, 22))
    d.rectangle([x + 18 * s, y + 38 * s, x + 62 * s, y + 82 * s], fill=(255, 205, 120))
    for dx in (20, 200):
        d.rectangle([x + dx * s, y + 130 * s, x + (dx + 14) * s, y + 185 * s], fill=(80, 56, 36))

def raka(d, x, y, s, t):
    """Raka jalan: iket batik biru, kaus cokelat, sarung di pinggang."""
    bob = abs(math.sin(t * 5.2)) * s * .02
    y -= bob
    hip, sh = y - s * .48, y - s * .78
    hr = s * .11; hy = sh - hr * 1.05
    skin, top, bot = (166, 116, 78), (96, 66, 40), (56, 78, 104)
    swing = math.sin(t * 5.2) * s * .14
    d.ellipse([x - s * .22, y - 6, x + s * .22, y + 8], fill=(40, 70, 40))
    for sgn, ph in ((-1, swing), (1, -swing)):
        kx, ky = x + sgn * s * .09 + ph * .5, (hip + y) / 2
        fx = x + sgn * s * .11 + ph
        d.line([(x + sgn * s * .07, hip), (kx, ky)], fill=bot, width=int(s * .09))
        d.line([(kx, ky), (fx, y)], fill=skin, width=int(s * .07))
        d.line([(fx - 8, y), (fx + 18, y)], fill=(70, 52, 36), width=int(s * .035))
    d.polygon([(x - s * .16, hip), (x + s * .16, hip), (x + s * .15, sh), (x - s * .15, sh)], fill=top)
    d.rectangle([x - s * .18, hip - s * .07, x + s * .18, hip + s * .06], fill=(58, 82, 112))
    for i in range(-3, 4):
        d.line([(x + i * s * .05, hip - s * .07), (x + i * s * .05, hip + s * .06)], fill=(150, 170, 190), width=2)
    for sgn, ph in ((-1, -swing), (1, swing)):
        sx, sy = x + sgn * s * .14, sh + s * .04
        ex, ey = x + sgn * s * .24 + ph * .7, y - s * .44
        mx, my = (sx + ex) / 2 + sgn * s * .05, (sy + ey) / 2 + s * .05
        d.line([(sx, sy), (mx, my)], fill=top, width=int(s * .085))
        d.line([(mx, my), (ex, ey)], fill=skin, width=int(s * .06))
        d.ellipse([ex - 7, ey - 7, ex + 7, ey + 7], fill=skin)
    d.ellipse([x - hr, hy - hr, x + hr, hy + hr], fill=skin)
    d.pieslice([x - hr * 1.05, hy - hr * 1.15, x + hr * 1.05, hy + hr * .45], 180, 360, fill=(34, 52, 96))
    d.polygon([(x + hr * .6, hy - hr * .8), (x + hr * 1.35, hy - hr * 1.25), (x + hr * .95, hy - hr * .25)], fill=(44, 66, 120))
    for i in range(4):
        d.ellipse([x - hr * .7 + i * hr * .45, hy - hr * .82, x - hr * .45 + i * hr * .45, hy - hr * .58], fill=(190, 170, 110))
    for sgn in (-1, 1):
        d.ellipse([x + sgn * hr * .38 - 3, hy - 2, x + sgn * hr * .38 + 3, hy + 4], fill=(30, 22, 18))
    d.arc([x - 11, hy + hr * .18, x + 11, hy + hr * .62], 15, 165, fill=(110, 62, 44), width=3)

def frame(t):
    u = t / DUR
    img = grad((168, 214, 240), (252, 226, 170)).convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    # matahari pagi + pendar
    sx, sy = 1050, 110
    for r, a in ((105, 36), (76, 55), (54, 85)):
        d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(255, 232, 160, a))
    d.ellipse([sx - 40, sy - 40, sx + 40, sy + 40], fill=(255, 240, 190, 255))
    # awan melayang
    for i in range(5):
        cx = ((i * 340 + t * (8 + i * 3)) % (W + 360)) - 180
        cy = 70 + i * 34
        for dx, dy, r in ((0, 0, 46), (52, 8, 36), (-52, 10, 34)):
            d.ellipse([cx + dx - r, cy + dy - r * .55, cx + dx + r, cy + dy + r * .55], fill=(255, 255, 255, 205))
    # burung
    for i in range(4):
        bx = ((i * 290 + t * 46) % (W + 200)) - 100
        by = 120 + i * 26 + math.sin(t * 2 + i) * 8
        flap = math.sin(t * 9 + i * 2) * 7
        d.line([(bx - 15, by + flap), (bx, by), (bx + 15, by + flap)], fill=(70, 80, 90), width=3)
    shift = t * 55  # kamera mengikuti: latar bergeser parallax
    hills(d, 300, 42, (120, 158, 104), 1, shift * .25)
    hills(d, 390, 36, (92, 138, 84), 4, shift * .5)
    terraces(d, 425, shift)
    saung(d, 120 - shift * .55 % 1500 + (1500 if 120 - shift * .55 % 1500 < -320 else 0), 320, .9)
    # pematang: jalur tanah melengkung di foreground
    pts_top, pts_bot = [], []
    for x in range(0, W + 40, 40):
        yy = 618 + math.sin((x + shift) / 300) * 16
        pts_top.append((x, yy)); pts_bot.append((x, yy + 46))
    d.polygon(pts_top + pts_bot[::-1], fill=(168, 132, 88))
    d.line(pts_top, fill=(196, 162, 110), width=5)
    for x in range(-int(shift) % 90, W, 90):
        yy = 618 + math.sin((x + shift) / 300) * 16
        d.line([(x, yy + 34), (x - 7, yy + 14)], fill=(120, 160, 84), width=3)
        d.ellipse([x - 11, yy + 6, x - 3, yy + 14], fill=(255, 170, 190))
    # Raka jalan menyusuri pematang, kamera tracking (posisi layar perlahan maju)
    rx = lerp(360, 820, u)
    ry = 618 + math.sin((rx + shift) / 300) * 16 + 38
    raka(d, rx, ry, 215, t)
    # kabut tipis pagi
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    for i in range(5):
        fx = ((i * 300 + t * 14) % (W + 500)) - 250
        od.ellipse([fx, 440 + i * 30, fx + 430, 492 + i * 30], fill=(255, 250, 238, 42))
    img.alpha_composite(ov.resize((W//4, H//4)).filter(ImageFilter.GaussianBlur(4)).resize((W, H)))
    # fade in/out halus
    fade = 0
    if t < .4: fade = 1 - t / .4
    elif DUR - t < .4: fade = 1 - (DUR - t) / .4
    if fade > 0:
        img = Image.alpha_composite(img, Image.new("RGBA", (W, H), (20, 16, 10, int(200 * fade))))
    return img.convert("RGB")

def render_segment(args):
    idx, f0, f1, path = args
    t0 = time.time()
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
           "-preset", "veryfast", path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fr in range(f0, f1):
        proc.stdin.write(frame(fr / FPS).tobytes())
    proc.stdin.close(); proc.wait()
    if proc.returncode:
        raise RuntimeError(f"ffmpeg segmen {idx} gagal")
    return idx, f1 - f0, round(time.time() - t0, 2)

def make_audio(path):
    sr, n = 44100, 44100 * DUR
    audio = array("f", [0.0]) * n
    rng = random.Random(3)
    wind, acc = [], 0.0
    for i in range(n):
        acc = acc * .998 + rng.uniform(-1, 1) * .02
        wind.append(acc)
    notes = [523.25, 587.33, 659.25, 783.99, 880, 783.99, 659.25, 587.33]
    for i in range(n):
        audio[i] += wind[i] * .5
    for k in range(6):
        st, f, ln = k * 1.7, notes[k % len(notes)], int(sr * 2.2)
        s = int(st * sr)
        for j in range(min(ln, n - s)):
            env = math.sin(math.pi * j / ln) ** 2
            audio[s + j] += (math.sin(2 * math.pi * f * j / sr)
                             + .25 * math.sin(4 * math.pi * f * j / sr)) * env * .07
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes(array("h", [max(-32767, min(32767, int(v * 30000))) for v in audio]).tobytes())

def render_film(proj, output, fps=FPS):
    t_start = time.time()
    total_frames = FPS * DUR
    per = total_frames // SEGMENTS
    print(f"RENDER PARALEL: {DUR} dtk {W}x{H} {FPS} fps, {total_frames} frame, "
          f"{SEGMENTS} segmen, CPU={os.cpu_count()}", flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        jobs = []
        for i in range(SEGMENTS):
            f0, f1 = i * per, (total_frames if i == SEGMENTS - 1 else (i + 1) * per)
            jobs.append((i, f0, f1, os.path.join(tmp, f"seg{i}.mp4")))
        with mp.Pool(SEGMENTS) as pool:
            for idx, frames, secs in pool.imap_unordered(render_segment, jobs):
                print(f"  segmen {idx}: {frames} frame dalam {secs} dtk", flush=True)
        t_render = time.time() - t_start
        lst = os.path.join(tmp, "list.txt")
        open(lst, "w").write("".join(f"file '{j[3]}'\n" for j in jobs))
        silent = os.path.join(tmp, "silent.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
                        "-i", lst, "-c", "copy", silent], check=True)
        aud = os.path.join(tmp, "audio.wav"); make_audio(aud)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", silent, "-i", aud,
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                        "-c:a", "aac", "-b:a", "128k", "-t", str(DUR),
                        "-movflags", "+faststart", output], check=True)
    print(f"TIMING render_paralel={t_render:.2f}dtk total={time.time()-t_start:.2f}dtk "
          f"output={output} ukuran={os.path.getsize(output)}", flush=True)

def merge_segments(seg_dir, output):
    """Gabung seg0..seg3.mp4 (hasil matrix jobs) + audio -> MP4 final."""
    t0 = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        lst = os.path.join(tmp, "list.txt")
        open(lst, "w").write("".join(
            f"file '{os.path.abspath(os.path.join(seg_dir, f'seg{i}.mp4'))}'\n"
            for i in range(SEGMENTS)))
        silent = os.path.join(tmp, "silent.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
                        "-i", lst, "-c", "copy", silent], check=True)
        aud = os.path.join(tmp, "audio.wav"); make_audio(aud)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", silent, "-i", aud,
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                        "-c:a", "aac", "-b:a", "128k", "-t", str(DUR),
                        "-movflags", "+faststart", output], check=True)
    print(f"TIMING merge={time.time()-t0:.2f}dtk output={output} "
          f"ukuran={os.path.getsize(output)}", flush=True)

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--segment", type=int, default=None)
    ap.add_argument("--merge", default=None, help="folder berisi seg0..seg3.mp4")
    ap.add_argument("--output", default="render.mp4")
    a = ap.parse_args()
    if a.segment is not None:
        per = FPS * DUR // SEGMENTS
        f0 = a.segment * per
        f1 = FPS * DUR if a.segment == SEGMENTS - 1 else f0 + per
        print(render_segment((a.segment, f0, f1, a.output)), flush=True)
    elif a.merge:
        merge_segments(a.merge, a.output)
    else:
        render_film({}, a.output)
