#!/usr/bin/env python3
"""Render PARALEL GitHub Actions: Raka mancing di sungai kaki bukit dekat saung sawah, 10 detik.
4 segmen multiprocessing -> pipe raw RGB ke ffmpeg veryfast -> concat stream-copy + audio.
Interface sama dengan raka_pematang_parallel: --segment N / --merge DIR / render_film().
"""
import math, multiprocessing as mp, os, subprocess, tempfile, time
from PIL import Image, ImageDraw, ImageFilter
import raka_pematang_parallel as base

W, H, FPS, DUR, SEGMENTS = base.W, base.H, base.FPS, base.DUR, base.SEGMENTS
lerp, mix = base.lerp, base.mix

def raka_mancing(d, x, y, s, t):
    """Raka duduk di batu tepi sungai memegang joran; iket batik biru, kaus cokelat, sarung."""
    skin, top, bot = (166, 116, 78), (96, 66, 40), (58, 82, 112)
    sway = math.sin(t * 1.4) * s * .012
    hip, sh = y - s * .30, y - s * .62
    hr = s * .11; hy = sh - hr * 1.05
    d.ellipse([x - s * .30, y - 8, x + s * .34, y + 10], fill=(60, 74, 60))
    # kaki terjulur ke arah sungai (kanan), sandal
    for dy in (0, s * .07):
        d.line([(x, hip + dy), (x + s * .30, y - s * .10 + dy)], fill=bot, width=int(s * .085))
        d.line([(x + s * .30, y - s * .10 + dy), (x + s * .42, y - s * .02 + dy)], fill=skin, width=int(s * .06))
        d.line([(x + s * .38, y - s * .01 + dy), (x + s * .52, y - s * .01 + dy)], fill=(70, 52, 36), width=int(s * .032))
    # badan + sarung pinggang
    d.polygon([(x - s * .16, hip), (x + s * .16, hip), (x + s * .15 + sway, sh), (x - s * .15 + sway, sh)], fill=top)
    d.rectangle([x - s * .19, hip - s * .07, x + s * .19, hip + s * .07], fill=bot)
    for i in range(-3, 4):
        d.line([(x + i * s * .05, hip - s * .07), (x + i * s * .05, hip + s * .07)], fill=(150, 170, 190), width=2)
    # lengan memegang joran (naik-turun pelan; tarik saat ikan menyambar t=7)
    lift = 0.0
    if 6.8 < t < 8.2:
        lift = math.sin((t - 6.8) / 1.4 * math.pi) * s * .16
    hx, hyy = x + s * .30, sh + s * .16 - lift
    d.line([(x + s * .13 + sway, sh + s * .04), (x + s * .24, sh + s * .20 - lift * .5)], fill=top, width=int(s * .085))
    d.line([(x + s * .24, sh + s * .20 - lift * .5), (hx, hyy)], fill=skin, width=int(s * .06))
    d.ellipse([hx - 8, hyy - 8, hx + 8, hyy + 8], fill=skin)
    d.line([(x - s * .13 + sway, sh + s * .04), (x - s * .20, hip - s * .02)], fill=top, width=int(s * .08))
    # kepala + iket
    cx = x + sway
    d.ellipse([cx - hr, hy - hr, cx + hr, hy + hr], fill=skin)
    d.pieslice([cx - hr * 1.05, hy - hr * 1.15, cx + hr * 1.05, hy + hr * .45], 180, 360, fill=(34, 52, 96))
    d.polygon([(cx + hr * .6, hy - hr * .8), (cx + hr * 1.35, hy - hr * 1.25), (cx + hr * .95, hy - hr * .25)], fill=(44, 66, 120))
    for i in range(4):
        d.ellipse([cx - hr * .7 + i * hr * .45, hy - hr * .82, cx - hr * .45 + i * hr * .45, hy - hr * .58], fill=(190, 170, 110))
    for sgn in (-1, 1):
        d.ellipse([cx + sgn * hr * .38 - 3, hy - 2, cx + sgn * hr * .38 + 3, hy + 4], fill=(30, 22, 18))
    d.arc([cx - 11, hy + hr * .18, cx + 11, hy + hr * .62], 15, 165, fill=(110, 62, 44), width=3)
    return hx, hyy, lift

def frame(t):
    u = t / DUR
    img = base.grad((150, 205, 238), (250, 228, 178)).convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    sx, sy = 170, 105
    for r, a in ((100, 36), (72, 55), (50, 85)):
        d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(255, 232, 160, a))
    d.ellipse([sx - 38, sy - 38, sx + 38, sy + 38], fill=(255, 240, 190, 255))
    for i in range(5):
        cx = ((i * 330 + t * (7 + i * 3)) % (W + 360)) - 180
        cy = 66 + i * 32
        for dx, dy, r in ((0, 0, 44), (50, 8, 34), (-50, 10, 32)):
            d.ellipse([cx + dx - r, cy + dy - r * .55, cx + dx + r, cy + dy + r * .55], fill=(255, 255, 255, 200))
    for i in range(4):
        bx = ((i * 300 + t * 42) % (W + 200)) - 100
        by = 115 + i * 24 + math.sin(t * 2 + i) * 8
        flap = math.sin(t * 9 + i * 2) * 7
        d.line([(bx - 15, by + flap), (bx, by), (bx + 15, by + flap)], fill=(70, 80, 90), width=3)
    # bukit kaki gunung + sawah terasering kiri, saung dekat sungai
    base.hills(d, 285, 55, (104, 148, 98), 2, t * 4)
    base.hills(d, 375, 40, (78, 128, 80), 5, t * 7)
    base.terraces(d, 400, t * 10)
    base.saung(d, 90, 330, .95)
    # sungai melengkung foreground kanan-bawah
    river = [(430, H), (560, 560), (760, 520), (1010, 545), (W, 600), (W, H)]
    d.polygon(river, fill=(86, 160, 190))
    d.polygon([(470, H), (590, 580), (770, 545), (1000, 568), (W, 618), (W, H)], fill=(110, 185, 205))
    for i in range(26):  # arus + kilau air bergerak
        yy = 560 + (i * 37) % 145
        xx = 520 + ((i * 173 + t * (46 + i % 5 * 9)) % 720)
        d.line([(xx, yy), (xx + 44, yy - 3)], fill=(205, 238, 240, 190), width=3)
    for i in range(10):  # batu sungai
        bx, by = 560 + i * 72, 585 + (i * 53) % 105
        d.ellipse([bx, by, bx + 46, by + 20], fill=(128, 132, 128))
        d.ellipse([bx + 6, by + 3, bx + 34, by + 13], fill=(158, 162, 156))
    # tepi sungai berumput + bunga
    d.polygon([(0, H), (0, 640), (430, 620), (560, 560), (430, H)], fill=(96, 150, 82))
    for i in range(16):
        xx, yy = 30 + i * 30, 648 + (i * 29) % 48
        d.line([(xx, yy), (xx - 5, yy - 18)], fill=(70, 130, 70), width=3)
        d.ellipse([xx - 9, yy - 26, xx - 1, yy - 18], fill=(255, 175, 195))
    # Raka duduk mancing di batu tepi sungai
    rx, ry, s = 500, 628, 230
    d.ellipse([rx - 95, ry - 26, rx + 120, ry + 26], fill=(120, 124, 118))
    d.ellipse([rx - 80, ry - 34, rx + 95, ry + 8], fill=(150, 154, 146))
    hx, hyy, lift = raka_mancing(d, rx, ry - 18, s, t)
    # joran melengkung + senar + pelampung
    tipx, tipy = hx + 330, hyy - 205 - lift * .7
    pts = []
    for k in range(21):
        q = k / 20
        pts.append((lerp(hx, tipx, q), lerp(hyy, tipy, q) - math.sin(q * math.pi) * (26 + lift * .35)))
    d.line(pts, fill=(90, 62, 38), width=5)
    bobx, boby = 955, 612 + math.sin(t * 2.6) * 4
    if 6.8 < t < 8.2:  # ikan menyambar: pelampung tenggelam lalu ikan melompat
        q = (t - 6.8) / 1.4
        boby += math.sin(q * math.pi) * 16
        fx = bobx + 26; fy = 600 - math.sin(q * math.pi) * 95
        d.ellipse([fx - 34, fy - 13, fx + 34, fy + 13], fill=(240, 150, 70))
        d.polygon([(fx - 32, fy), (fx - 58, fy - 20), (fx - 58, fy + 20)], fill=(220, 110, 55))
        d.ellipse([fx + 16, fy - 5, fx + 24, fy + 3], fill=(30, 22, 18))
        for i in range(9):
            a = i / 9 * math.pi
            d.ellipse([bobx + math.cos(a) * 44 - 3, 612 - math.sin(a) * 30 - 3,
                       bobx + math.cos(a) * 44 + 3, 612 - math.sin(a) * 30 + 3], fill=(225, 245, 248))
    d.line([(tipx, tipy), (bobx, boby)], fill=(245, 245, 240, 210), width=2)
    for rr in (16, 30, 46):  # riak pelampung
        a = (t * 22 + rr) % 46
        d.ellipse([bobx - a, boby + 4 - a * .28, bobx + a, boby + 4 + a * .28], outline=(220, 242, 245, 170), width=2)
    d.ellipse([bobx - 8, boby - 12, bobx + 8, boby + 6], fill=(228, 64, 54))
    d.rectangle([bobx - 8, boby - 3, bobx + 8, boby + 3], fill=(250, 250, 245))
    # kabut tipis kaki bukit
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    for i in range(4):
        fx = ((i * 340 + t * 12) % (W + 500)) - 250
        od.ellipse([fx, 400 + i * 34, fx + 440, 448 + i * 34], fill=(255, 250, 238, 40))
    img.alpha_composite(ov.resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(4)).resize((W, H)))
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

def _finish(silent, output, tmp):
    aud = os.path.join(tmp, "audio.wav"); base.make_audio(aud)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", silent, "-i", aud,
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "128k", "-t", str(DUR),
                    "-movflags", "+faststart", output], check=True)

def render_film(proj, output, fps=FPS):
    t_start = time.time()
    total = FPS * DUR; per = total // SEGMENTS
    print(f"RENDER PARALEL MANCING: {DUR} dtk {W}x{H} {FPS} fps, {total} frame, "
          f"{SEGMENTS} segmen, CPU={os.cpu_count()}", flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        jobs = [(i, i * per, total if i == SEGMENTS - 1 else (i + 1) * per,
                 os.path.join(tmp, f"seg{i}.mp4")) for i in range(SEGMENTS)]
        with mp.Pool(SEGMENTS) as pool:
            for idx, frames, secs in pool.imap_unordered(render_segment, jobs):
                print(f"  segmen {idx}: {frames} frame dalam {secs} dtk", flush=True)
        t_render = time.time() - t_start
        lst = os.path.join(tmp, "list.txt")
        open(lst, "w").write("".join(f"file '{j[3]}'\n" for j in jobs))
        silent = os.path.join(tmp, "silent.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
                        "-i", lst, "-c", "copy", silent], check=True)
        _finish(silent, output, tmp)
    print(f"TIMING render_paralel={t_render:.2f}dtk total={time.time()-t_start:.2f}dtk "
          f"output={output} ukuran={os.path.getsize(output)}", flush=True)

def merge_segments(seg_dir, output):
    t0 = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        lst = os.path.join(tmp, "list.txt")
        open(lst, "w").write("".join(
            f"file '{os.path.abspath(os.path.join(seg_dir, f'seg{i}.mp4'))}'\n"
            for i in range(SEGMENTS)))
        silent = os.path.join(tmp, "silent.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
                        "-i", lst, "-c", "copy", silent], check=True)
        _finish(silent, output, tmp)
    print(f"TIMING merge={time.time()-t0:.2f}dtk output={output} "
          f"ukuran={os.path.getsize(output)}", flush=True)

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--segment", type=int, default=None)
    ap.add_argument("--merge", default=None)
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
