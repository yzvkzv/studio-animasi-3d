#!/usr/bin/env python3
"""Mode 1: render Three.js ASLI via Chromium headless (GitHub Actions).

Membuka index.html studio dalam mode ?render=1, memuat project JSON,
menangkap frame WebGL deterministik per waktu (setTime eksplisit, bukan
realtime), lalu encode MP4 dengan ffmpeg. Gratis: berjalan di runner
GitHub Actions memakai Chrome bawaan runner (channel=chrome) atau
Chromium Playwright sebagai cadangan. Tanpa server berbayar.
"""
import argparse, base64, functools, http.server, io, json, os, subprocess
import sys, tempfile, threading, time

SIZES = {"9:16": (720, 1280), "16:9": (1280, 720), "1:1": (960, 960)}


def ensure_playwright():
    try:
        import playwright  # noqa
        return
    except ImportError:
        print("Memasang playwright (sekali per runner)...", flush=True)
        subprocess.run([sys.executable, "-m", "pip", "install", "--quiet",
                        "playwright"], check=True)


def launch_browser(pw):
    args = ["--no-sandbox", "--disable-dev-shm-usage",
            "--use-gl=angle", "--use-angle=swiftshader",
            "--enable-unsafe-swiftshader", "--mute-audio"]
    for kwargs in ({"channel": "chrome"}, {"channel": "chromium"}, {}):
        try:
            return pw.chromium.launch(headless=True, args=args, **kwargs)
        except Exception as e:
            print("launch", kwargs, "gagal:", str(e)[:200], flush=True)
    print("Mengunduh Chromium Playwright sebagai cadangan...", flush=True)
    subprocess.run([sys.executable, "-m", "playwright", "install",
                    "--with-deps", "chromium"], check=False)
    return pw.chromium.launch(headless=True, args=args)


def scene_audio_tracks(proj, tmp):
    """Audio per adegan dari aset dataUrl -> [(path, start_detik)]."""
    assets = {a.get("id"): a for a in proj.get("assets") or []}
    tracks, acc = [], 0.0
    for i, sc in enumerate(proj.get("scenes") or []):
        dur = float(sc.get("duration") or 6)
        a = assets.get(sc.get("audioAssetId"))
        if a and (a.get("dataUrl") or "").startswith("data:"):
            try:
                raw = base64.b64decode(a["dataUrl"].split(",", 1)[1])
                ext = os.path.splitext(a.get("name") or "audio.mp3")[1] or ".mp3"
                path = os.path.join(tmp, f"audio{i}{ext}")
                open(path, "wb").write(raw)
                tracks.append((path, acc))
            except Exception as e:
                print("audio adegan gagal:", e, file=sys.stderr)
        acc += dur
    return tracks


KNOWN_TYPES={"character","yusup","cat","tree","house","ball","box","star","cloud",
 "lamp","flower","fence","mountain","balloon","image","model","saturn","earth","jupiter",
 "plane","ship","boat","train","car","motorcycle","bicycle","rocket","bus","truck","helicopter","submarine",
 "city","village","market","school","kitchen","office","forest","sea","river","lake","beach","bridge","castle",
 "mosque","church","hospital","station","airport","farm","garden","volcano","waterfall","island","dog","bird",
 "fish","elephant","lion","tiger","monkey","rabbit","chicken","duck","cow","horse","turtle","frog","butterfly",
 "bee","snake","bear","panda","owl","shark","whale","dinosaur","robot","apple","banana","cake","pizza","burger",
 "rice","coffee","tea","egg","bread","phone","computer","camera","book","pencil","chair","table","umbrella",
 "key","clock","guitar","piano","tv","fridge","fan","stove","microscope","telescope","sun","moon","rainbow",
 "fire","wind","missing"}

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

def validate_project(proj):
    """Validasi awal: gagal cepat dengan pesan jelas sebelum render berat."""
    errors, warnings = [], []
    if not isinstance(proj, dict):
        return ["project JSON harus berupa objek"], warnings
    if proj.get("format", "9:16") not in SIZES:
        errors.append(f"format tidak dikenal: {proj.get('format')!r} (pilih 9:16/16:9/1:1)")
    if proj.get("renderMode") not in (None, "threejs"):
        warnings.append(f"renderMode={proj.get('renderMode')!r}, Mode 1 tetap dipakai")
    scenes = proj.get("scenes") or []
    if not scenes:
        errors.append("project tidak punya scenes")
    total = 0.0
    assets = {a.get("id"): a for a in proj.get("assets") or []}
    for i, sc in enumerate(scenes):
        try:
            dur = float(sc.get("duration") or 0)
        except (TypeError, ValueError):
            dur = 0
        if dur <= 0:
            errors.append(f"adegan {i+1}: duration harus > 0")
        total += max(dur, 0)
        for o in sc.get("objects") or []:
            if o.get("type") not in KNOWN_TYPES:
                warnings.append(f"adegan {i+1}: tipe objek tidak dikenal {o.get('type')!r}")
            for k in ("x", "y", "z", "scale"):
                if k in o and not isinstance(o[k], (int, float)):
                    errors.append(f"adegan {i+1}: {k} objek harus angka")
        aid = sc.get("audioAssetId")
        if aid:
            a = assets.get(aid)
            if not a:
                errors.append(f"adegan {i+1}: audioAssetId {aid!r} tidak ada di assets")
            elif (a.get("dataUrl") or "").startswith("data:"):
                try:
                    base64.b64decode(a["dataUrl"].split(",", 1)[1], validate=True)
                except Exception:
                    errors.append(f"adegan {i+1}: dataUrl audio rusak/tidak valid base64")
    if total > 1800:
        errors.append(f"durasi total {total:.0f} dtk melebihi batas 1800 dtk")
    for w in warnings:
        log("PERINGATAN validasi: " + w)
    return errors, warnings

def retry(fn, label, attempts=3, delay=2.0):
    """Retry terbatas hanya untuk kegagalan transien (browser/network)."""
    last = None
    for i in range(1, attempts + 1):
        try:
            return fn()
        except Exception as e:
            last = e
            log(f"{label} gagal (percobaan {i}/{attempts}): {str(e)[:200]}")
            if i < attempts:
                time.sleep(delay * i)
    raise last

def verify_output(path, expected_duration):
    """Verifikasi akhir: file ada, ada stream video+audio, durasi masuk akal."""
    if not os.path.exists(path) or os.path.getsize(path) < 10000:
        raise SystemExit(f"Verifikasi gagal: output tidak ada/terlalu kecil: {path}")
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration,size:stream=codec_type,width,height",
         "-of", "json", path], check=True, capture_output=True, text=True)
    info = json.loads(out.stdout)
    kinds = {st.get("codec_type") for st in info.get("streams", [])}
    dur = float(info["format"]["duration"])
    if "video" not in kinds:
        raise SystemExit("Verifikasi gagal: tidak ada stream video")
    if "audio" not in kinds:
        raise SystemExit("Verifikasi gagal: tidak ada stream audio")
    if abs(dur - expected_duration) > 1.5:
        raise SystemExit(
            f"Verifikasi gagal: durasi {dur:.2f} dtk, diharapkan {expected_duration:.2f} dtk")
    log(f"Verifikasi output OK: {dur:.2f} dtk, "
        f"{info['format']['size']} byte, stream={sorted(kinds)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--output", default="render.mp4")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--root", default=os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))))
    a = ap.parse_args()
    try:
        proj = json.load(open(a.project, encoding="utf-8"))
    except Exception as e:
        raise SystemExit(f"Project JSON tidak bisa dibaca: {e}")
    errors, _ = validate_project(proj)
    if errors:
        raise SystemExit("Validasi project gagal:\n- " + "\n- ".join(errors))
    log("Validasi project OK")
    W, H = SIZES.get(proj.get("format") or "9:16", (720, 1280))
    ensure_playwright()
    from playwright.sync_api import sync_playwright
    from PIL import Image

    handler = functools.partial(http.server.SimpleHTTPRequestHandler,
                                directory=a.root)
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    with tempfile.TemporaryDirectory() as tmp:
        tracks = scene_audio_tracks(proj, tmp)
        silent = os.path.join(tmp, "silent.mp4")
        with sync_playwright() as pw:
            browser = launch_browser(pw)
            page = browser.new_page(viewport={"width": W, "height": H},
                                    device_scale_factor=1)
            page.on("console", lambda m: print("browser:", m.text[:200]))
            retry(lambda: page.goto(
                f"http://127.0.0.1:{port}/index.html?render=1",
                wait_until="networkidle", timeout=120000), "Buka studio")
            page.wait_for_function("window.__studio && window.__studio.ready",
                                   timeout=60000)
            total = retry(lambda: page.evaluate(
                "p => window.__studio.loadProject(p)", proj), "Muat project")
            page.evaluate("([w,h]) => window.__studio.setSize(w,h)", [W, H])
            page.wait_for_timeout(600)  # tekstur/aset GLB sempat termuat
            total = float(total)
            frames = max(1, int(round(total * a.fps)))
            print(f"Mode 1 Three.js asli: {W}x{H}, {total:.1f} dtk, "
                  f"{frames} frame @ {a.fps} fps", flush=True)
            ff = subprocess.Popen(
                ["ffmpeg", "-y", "-f", "image2pipe", "-framerate",
                 str(a.fps), "-i", "-", "-c:v", "libx264", "-pix_fmt",
                 "yuv420p", "-crf", "19", "-preset", "medium",
                 "-movflags", "+faststart", silent],
                stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
            checks = {}
            for i in range(frames):
                if i % 240 == 0:
                    log(f"Render frame {i}/{frames}")
                t = i / a.fps
                def grab(t=t):
                    page.evaluate("t => window.__studio.renderFrame(t)", t)
                    return page.screenshot(type="png")
                shot = retry(grab, f"Frame {i}", attempts=3, delay=1.0)
                ff.stdin.write(shot)
                # frame 0 memang hitam (fade-in adegan), jadi cek frame tengah/akhir
                if i in (frames // 4, frames // 2, frames - 1):
                    im = Image.open(io.BytesIO(shot)).convert("RGB")
                    px = list(im.resize((72, 128)).getdata())
                    mean = [sum(c[k] for c in px) / len(px) for k in range(3)]
                    var = sum(sum((c[k] - mean[k]) ** 2 for k in range(3))
                              for c in px) / len(px)
                    checks[i] = (im.size, round(var, 1))
                    assert im.size == (W, H), f"ukuran frame {im.size}"
                    assert var > 50, f"frame {i} tampak kosong/rusak var={var}"
            ff.stdin.close(); rc = ff.wait()
            browser.close()
            if rc != 0:
                raise SystemExit(f"ffmpeg encode video gagal (exit {rc})")
            print("Verifikasi frame bersih (ukuran, varians warna):", checks,
                  flush=True)
        if tracks:
            inputs, filt = ["-i", silent], []
            for j, (path, start) in enumerate(tracks):
                inputs += ["-i", path]
                filt.append(f"[{j+1}:a]adelay={int(start*1000)}:"
                            f"{int(start*1000)}[a{j}]")
            mix = "".join(f"[a{j}]" for j in range(len(tracks)))
            filt.append(f"{mix}amix=inputs={len(tracks)}:normalize=0[aout]")
            subprocess.run(["ffmpeg", "-y", *inputs, "-filter_complex",
                            ";".join(filt), "-map", "0:v", "-map", "[aout]",
                            "-c:v", "copy", "-c:a", "aac", "-shortest",
                            a.output], check=True,
                           stderr=subprocess.DEVNULL)
        else:
            subprocess.run(["ffmpeg", "-y", "-i", silent, "-f", "lavfi",
                            "-i", "anullsrc=channel_layout=stereo:"
                            "sample_rate=44100", "-map", "0:v", "-map", "1:a",
                            "-c:v", "copy", "-c:a", "aac", "-shortest",
                            a.output], check=True,
                           stderr=subprocess.DEVNULL)
    httpd.shutdown()
    verify_output(a.output, total)
    print("Selesai:", a.output, os.path.getsize(a.output), "byte")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        tb = traceback.format_exc()
        print(tb, flush=True)
        # annotation agar penyebab terbaca dari API publik Actions
        print("::error::" + tb.replace("%", "%25").replace("\n", "%0A")[-1500:],
              flush=True)
        raise
