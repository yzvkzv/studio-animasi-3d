#!/usr/bin/env python3
"""Render server Studio Animasi 3D: project JSON -> MP4 (PIL + ffmpeg).

Mode 3 — Prosedural Cepat, versi detail:
- Gerakan halus: easing keyframe, squash & stretch, antisipasi lompat,
  ayunan lengan/kaki berlawanan, ekor/rambut/telinga secondary motion.
- Wajah hidup: ekspresi (happy/wow/sleepy/excited/sad/angry), kedip mata,
  alis, pipi, lip-sync mulut mengikuti dialog yang sedang diucapkan.
- Kontak permukaan: bayangan menyusut/memudar saat objek terangkat,
  permukaan air (scene.surface="water") dengan riak + pantulan.
- Kedalaman: gradasi langit, matahari berpendar, awan melayang, gunung/
  bukit parallax, rumput depan bergerak lebih cepat, vignette sinematik.
- Kamera: zoom/pan/orbit halus (ease in-out) menggeser parallax berlapis.
- Timing dialog mengikuti suara: scene.dialogues [{speaker,text,start,
  duration}] atau dialogue tunggal dibagi proporsional; bila audio adegan
  ada dan scene.followAudio, durasi adegan mengikuti panjang audio + jeda.
- Supersampling (default 2x) lalu downscale: tepi jauh lebih halus.
- Lock 24 fps (ditetapkan Yusup): --fps selain 24 dipaksa kembali ke 24.
- Validasi frame RGB24 + varians warna; render gagal bila frame rusak.
"""
import argparse, base64, io, json, math, os, random, re, shutil, subprocess, sys, tempfile, urllib.request
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FPS_LOCK = 24

def font(size, bold=True):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        if os.path.exists(p):
            return ImageFont.truetype(p, max(8, int(size)))
    return ImageFont.load_default()

def rrect(d, box, radius=0, **kw):
    """rounded_rectangle aman: radius tidak pernah melebihi setengah sisi."""
    x0, y0, x1, y1 = box
    r = max(0, min(radius, (x1-x0)/2 - 2, (y1-y0)/2 - 2))
    d.rounded_rectangle(box, radius=r, **kw)


def hexrgb(c, default=(135, 206, 235)):
    try:
        c = c.lstrip('#'); return tuple(int(c[i:i+2], 16) for i in (0, 2, 4))
    except Exception:
        return default

def mix(a, b, u):
    return tuple(int(a[i] + (b[i] - a[i]) * u) for i in range(3))

def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))

def ease(u):
    u = clamp(u); return u * u * (3 - 2 * u)

def load_asset_image(asset):
    src = asset.get('url') or asset.get('dataUrl')
    if not src: return None
    try:
        raw = base64.b64decode(src.split(',', 1)[1]) if src.startswith('data:') \
            else urllib.request.urlopen(src, timeout=20).read()
        return Image.open(io.BytesIO(raw)).convert('RGBA')
    except Exception as e:
        print('asset gambar gagal:', asset.get('name'), e, file=sys.stderr); return None

# ---------- dialog & timing mengikuti suara ----------
def dialogue_lines(scene, dur, audio_dur=None):
    """Kembalikan [{speaker,text,start,end}] dalam detik lokal adegan."""
    raw = scene.get('dialogues')
    lines = []
    if isinstance(raw, list) and raw:
        for ln in raw:
            if not isinstance(ln, dict): continue
            text = str(ln.get('text') or '').strip()
            if not text: continue
            lines.append({'speaker': str(ln.get('speaker') or '').strip(),
                          'text': text,
                          'start': ln.get('start'), 'duration': ln.get('duration')})
    else:
        text = str(scene.get('dialogue') or '').strip()
        if text:
            speaker, body = '', text
            if ':' in text and len(text.split(':', 1)[0]) <= 24:
                speaker, body = [s.strip() for s in text.split(':', 1)]
            lines.append({'speaker': speaker, 'text': body, 'start': None, 'duration': None})
    if not lines: return []
    # Jendela bicara: mengikuti audio bila ada, selain itu hampir seluruh adegan.
    window = min(dur, audio_dur) if audio_dur else max(0.5, dur - 0.5)
    gap = 0.18  # jeda komedi singkat antar dialog, bukan ruang kosong panjang
    if all(ln['start'] is not None for ln in lines):
        for ln in lines:
            ln['start'] = float(ln['start'])
            ln['end'] = ln['start'] + float(ln['duration'] or max(0.8, len(ln['text']) / 14))
        return lines
    weights = [max(6, len(ln['text'])) for ln in lines]
    total_w = sum(weights)
    avail = max(0.4, window - gap * (len(lines) - 1))
    t = 0.15
    for ln, w in zip(lines, weights):
        span = avail * w / total_w
        ln['start'], ln['end'] = t, t + span
        t += span + gap
    return lines

def active_line(lines, lt):
    for ln in lines:
        if ln['start'] <= lt <= ln['end']:
            return ln
    return None

def speech_envelope(lt, seed=0):
    """Amplitudo mulut pseudo-ucapan: campuran gelombang tak beraturan 0..1."""
    v = (0.55 + 0.45 * math.sin(lt * 17 + seed)) * (0.6 + 0.4 * math.sin(lt * 7.3 + seed * 2))
    return clamp(v)

# ---------- pose & kamera ----------
def pose(obj, t):
    base = {k: obj.get(k, d) for k, d in [('x', 0), ('y', 0), ('z', 0), ('rotY', 0), ('scale', 1)]}
    keys = sorted(obj.get('keyframes') or [], key=lambda k: k.get('t', 0))
    if not keys: return base
    if t <= keys[0]['t']: return {**base, **{k: keys[0][k] for k in base if k in keys[0]}}
    if t >= keys[-1]['t']: return {**base, **{k: keys[-1][k] for k in base if k in keys[-1]}}
    for a, b in zip(keys, keys[1:]):
        if a['t'] <= t <= b['t']:
            e = ease((t - a['t']) / max(.001, b['t'] - a['t']))
            return {k: a.get(k, base[k]) + (b.get(k, base[k]) - a.get(k, base[k])) * e for k in base}
    return base

def camera_state(scene, lt, dur):
    """Kamera sinematik: zoom/pan/orbit dengan ease in-out. -> (scale, ox, oy)
    ox/oy dalam fraksi lebar/tinggi layar; parallax memakai faktor berbeda."""
    cam = scene.get('camera') or {}
    move = cam.get('move', 'none')
    u = ease(lt / dur) if dur else 0
    scale, ox, oy = 1.0, 0.0, 0.0
    if move == 'zoom':
        scale = 1.0 + 0.22 * u; oy = 0.03 * u
    elif move == 'zoom-soft':  # adegan jembatan: kamera hampir tetap
        scale = 1.0 + 0.04 * u
    elif move == 'pan':
        ox = -0.06 + 0.12 * u
    elif move == 'orbit':
        ox = math.sin(-0.5 + u) * 0.07; scale = 1.0 + 0.08 * math.sin(u * math.pi)
    elif move == 'dolly':
        scale = 1.12 - 0.12 * u
    return scale, ox, oy

# ---------- wajah: ekspresi, kedip, lip-sync ----------
def draw_face(d, cx, hy, s, obj, t, speaking):
    expr = obj.get('expression', 'happy')
    ph = obj.get('phase', 0)
    # kedip: tiap ~3,4 dtk selama 0,12 dtk (offset per karakter)
    blink = ((t + ph * 1.7) % 3.4) < 0.12
    eye_h = 2.2 if (blink or expr == 'sleepy') else (10 if expr == 'wow' else 8)
    eye_w = 7 if expr == 'wow' else 6
    look = math.sin(t * 0.7 + ph) * 2.2 * s
    for ex in (-17, 17):
        d.ellipse([cx + ex*s - eye_w*s, hy - eye_h*s, cx + ex*s + eye_w*s, hy + eye_h*s],
                  fill=(20, 16, 12))
        if not blink and expr != 'sleepy':
            d.ellipse([cx + ex*s + look - 2*s, hy - 5*s, cx + ex*s + look + 2.5*s, hy - .5*s],
                      fill=(255, 255, 255))
    # alis mengikuti ekspresi
    brow_y = hy - 20*s - (6*s if expr in ('wow', 'excited') else 0)
    tilt = 7*s if expr == 'angry' else (-4*s if expr == 'sad' else 0)
    d.line([cx - 26*s, brow_y + tilt, cx - 8*s, brow_y - tilt], fill=(60, 40, 20), width=max(2, int(4*s)))
    d.line([cx + 8*s, brow_y - tilt, cx + 26*s, brow_y + tilt], fill=(60, 40, 20), width=max(2, int(4*s)))
    # pipi
    for ex in (-30, 30):
        d.ellipse([cx + ex*s - 9*s, hy + 8*s, cx + ex*s + 9*s, hy + 20*s], fill=(244, 114, 182, 90))
    # hidung kecil
    d.arc([cx - 4*s, hy + 2*s, cx + 5*s, hy + 12*s], 300, 120, fill=(190, 130, 90), width=max(1, int(2.5*s)))
    # mulut: lip-sync saat bicara, selain itu bentuk ekspresi
    my = hy + 22*s
    if speaking:
        open_h = 3 + 13 * speech_envelope(t, ph)
        d.ellipse([cx - 11*s, my - open_h*s/2, cx + 11*s, my + open_h*s/2], fill=(120, 40, 40))
        d.ellipse([cx - 7*s, my + open_h*s/4, cx + 7*s, my + open_h*s/2], fill=(220, 110, 110))
    elif expr == 'wow':
        d.ellipse([cx - 8*s, my - 8*s, cx + 8*s, my + 10*s], fill=(120, 40, 40))
    elif expr == 'sad':
        d.arc([cx - 16*s, my + 2*s, cx + 16*s, my + 26*s], 200, 340, fill=(120, 60, 20), width=max(2, int(4*s)))
    elif expr == 'sleepy':
        d.ellipse([cx - 5*s, my - 3*s, cx + 5*s, my + 5*s], fill=(150, 80, 60))
    else:  # happy / excited / angry senyum
        d.arc([cx - 18*s, my - 12*s, cx + 18*s, my + 14*s], 15, 165,
              fill=(120, 60, 20), width=max(2, int(4.5*s)))
        if expr == 'excited':
            d.pieslice([cx - 14*s, my - 8*s, cx + 14*s, my + 16*s], 0, 180, fill=(150, 60, 60))


CATALOG_TYPES={'plane','ship','boat','train','car','motorcycle','bicycle','rocket','bus','truck','helicopter','submarine',
 'city','village','market','school','kitchen','office','forest','sea','river','lake','beach','bridge','castle','mosque',
 'church','hospital','station','airport','farm','garden','volcano','waterfall','island','dog','bird','fish','elephant',
 'crocodile','lion','tiger','monkey','rabbit','chicken','duck','cow','horse','turtle','frog','butterfly','bee','snake','bear','panda',
 'owl','shark','whale','dinosaur','robot','apple','banana','cake','pizza','burger','rice','coffee','tea','egg','bread',
 'phone','computer','camera','book','pencil','chair','table','umbrella','key','clock','guitar','piano','tv','fridge',
 'fan','stove','microscope','telescope','sun','moon','rainbow','fire','wind'}
def draw_catalog(d,cx,base,s,typ,col,t,ph,obj):
    # bentuk prosedural sederhana yang mengikuti benda prompt + label nama
    bob=math.sin(t*2+ph)*5*s
    if typ in ('car','bus','truck','train'):
        length=(250 if typ=='train' else 210)*s; h=(105 if typ!='car' else 72)*s
        rrect(d,[cx-length/2,base-h-38*s,cx+length/2,base-38*s],radius=int(18*s),fill=col)
        rrect(d,[cx-length*.28,base-h-92*s,cx+length*.28,base-h-30*s],radius=int(14*s),fill=(186,230,253))
        for x in (-length*.34,length*.34):
            d.ellipse([cx+x-30*s,base-62*s,cx+x+30*s,base-2*s],fill=(17,24,39))
            d.ellipse([cx+x-12*s,base-44*s,cx+x+12*s,base-20*s],fill=(203,213,225))
    elif typ in ('motorcycle','bicycle'):
        for x in (-78,78):
            d.ellipse([cx+(x-42)*s,base-86*s,cx+(x+42)*s,base-2*s],outline=(17,24,39),width=max(3,int(8*s)))
        d.line([cx-78*s,base-44*s,cx,base-105*s,cx+78*s,base-44*s],fill=col,width=max(3,int(9*s)),joint='curve')
        d.line([cx-28*s,base-118*s,cx+28*s,base-118*s],fill=(17,24,39),width=max(3,int(10*s)))
    elif typ in ('plane','helicopter','rocket'):
        cy=base-185*s+bob
        if typ=='rocket':
            rrect(d,[cx-48*s,cy-105*s,cx+48*s,cy+105*s],radius=int(42*s),fill=col)
            d.polygon([(cx-48*s,cy-88*s),(cx+48*s,cy-88*s),(cx,cy-178*s)],fill=(220,38,38))
            d.ellipse([cx-24*s,cy-58*s,cx+24*s,cy-10*s],fill=(56,189,248),outline=(51,65,85),width=max(2,int(4*s)))
            for sx in (-1,1):d.polygon([(cx+sx*42*s,cy+55*s),(cx+sx*92*s,cy+125*s),(cx+sx*38*s,cy+118*s)],fill=(220,38,38))
            d.polygon([(cx-28*s,cy+112*s),(cx+28*s,cy+112*s),(cx,cy+185*s+math.sin(t*10)*12*s)],fill=(249,115,22))
        else:
            d.ellipse([cx-145*s,cy-48*s,cx+145*s,cy+48*s],fill=col)
            d.polygon([(cx-20*s,cy),(cx+55*s,cy-95*s),(cx+95*s,cy)],fill=(37,99,235))
            d.polygon([(cx-125*s,cy-8*s),(cx-175*s,cy-82*s),(cx-95*s,cy-18*s)],fill=(220,38,38))
            for i in range(5):d.ellipse([cx+(-55+i*34)*s,cy-22*s,cx+(-35+i*34)*s,cy-2*s],fill=(186,230,253))
            if typ=='helicopter':
                d.line([cx-150*s,cy-72*s,cx+150*s,cy-72*s],fill=(17,24,39),width=max(3,int(7*s)))
    elif typ in ('ship','boat','submarine'):
        cy=base-55*s+bob
        d.polygon([(cx-150*s,cy),(cx+150*s,cy),(cx+105*s,cy+62*s),(cx-105*s,cy+62*s)],fill=col)
        if typ=='boat':
            d.line([cx,cy,cx,cy-175*s],fill=(124,74,33),width=max(3,int(7*s)))
            d.polygon([(cx+8*s,cy-168*s),(cx+8*s,cy-18*s),(cx+105*s,cy-18*s)],fill=(248,250,252))
        else:
            rrect(d,[cx-72*s,cy-82*s,cx+72*s,cy],radius=int(12*s),fill=(248,250,252))
            d.rectangle([cx+38*s,cy-132*s,cx+72*s,cy-72*s],fill=(17,24,39))
        for k in range(3):
            ru=((t*.5+k/3)%1);rw=(55+ru*130)*s
            d.arc([cx-rw,cy+48*s-rw*.14,cx+rw,cy+48*s+rw*.14],0,180,fill=(255,255,255,int(150*(1-ru))),width=max(2,int(4*s)))
    elif typ in ('city','office','hospital','airport','station','school','kitchen','castle','mosque','church','village','market','farm'):
        heights=[150,235,185,275] if typ=='city' else [165,205,165]
        for i,h in enumerate(heights):
            x=cx+(i-(len(heights)-1)/2)*92*s
            d.rectangle([x-42*s,base-h*s,x+42*s,base],fill=col if i%2==0 else mix(col,(255,255,255),.25))
            d.polygon([(x-52*s,base-h*s),(x+52*s,base-h*s),(x,base-(h+52)*s)],fill=(185,28,28) if typ in ('village','market','farm','school') else (71,85,105))
            for yy in range(35,int(h)-25,48):
                d.rectangle([x-24*s,base-(yy+24)*s,x+24*s,base-yy*s],fill=(186,230,253))
        if typ=='hospital':
            d.rectangle([cx-10*s,base-150*s,cx+10*s,base-82*s],fill=(220,38,38))
            d.rectangle([cx-34*s,base-126*s,cx+34*s,base-106*s],fill=(220,38,38))
        if typ in ('mosque','church'):
            d.rectangle([cx+128*s,base-255*s,cx+158*s,base],fill=col)
            d.polygon([(cx+118*s,base-255*s),(cx+168*s,base-255*s),(cx+143*s,base-315*s)],fill=(5,150,105))
    elif typ in ('forest','garden'):
        for i in range(7):
            x=cx+(-150+(i%4)*100)*s; y=base-(0 if i<4 else 18)*s
            d.rectangle([x-9*s,y-82*s,x+9*s,y],fill=(124,74,33))
            d.ellipse([x-55*s,y-185*s,x+55*s,y-72*s],fill=(22,163,74) if i%2 else (34,197,94))
    elif typ in ('sea','river','lake','beach','island','waterfall','volcano','bridge'):
        if typ=='bridge':
            stage=obj.get('stage',2) if isinstance(obj,dict) else 2
            for x in (-150,-50,50,150):d.rectangle([cx+(x-13)*s,base-150*s,cx+(x+13)*s,base],fill=(107,68,35))
            planks=2 if stage==0 else 7 if stage==1 else 13
            for i in range(planks):
                x=cx+(-168+i*28)*s
                d.rectangle([x,base-168*s,x+24*s,base-146*s],fill=(161,98,7) if i%2 else (180,83,9))
            if stage==2:
                d.line([cx-185*s,base-215*s,cx+185*s,base-215*s],fill=(124,74,33),width=max(3,int(7*s)))
                for i in range(-5,6):d.line([cx+i*34*s,base-160*s,cx+i*34*s,base-215*s],fill=(212,175,55),width=max(2,int(4*s)))
        elif typ=='volcano':
            d.polygon([(cx-165*s,base),(cx+165*s,base),(cx,base-285*s)],fill=col)
            d.ellipse([cx-42*s,base-300*s,cx+42*s,base-262*s],fill=(249,115,22))
            d.ellipse([cx+18*s,base-355*s,cx+82*s,base-300*s],fill=(120,113,108,180))
        elif typ=='river':
            d.rectangle([cx-430*s,base-58*s,cx+430*s,base+34*s],fill=col)
            for k in range(6):
                wx=cx+(-360+k*135+((t*28)%60))*s
                d.line([wx,base-24*s,wx+72*s,base-24*s],fill=(224,242,254),width=max(2,int(4*s)))
                d.line([wx+30*s,base+8*s,wx+105*s,base+8*s],fill=(186,230,253),width=max(2,int(4*s)))
        else:
            d.ellipse([cx-205*s,base-72*s,cx+205*s,base+28*s],fill=col)
            for k in range(4):
                ru=((t*.45+k/4)%1);rw=(45+ru*155)*s
                d.ellipse([cx-rw,base-28*s-rw*.13,cx+rw,base-28*s+rw*.13],outline=(255,255,255,int(150*(1-ru))),width=max(2,int(4*s)))
            if typ in ('beach','island'):
                d.ellipse([cx-150*s,base-58*s,cx+150*s,base+8*s],fill=(253,230,138))
                d.line([cx+55*s,base-35*s,cx+78*s,base-170*s],fill=(146,64,14),width=max(3,int(9*s)))
                for i in range(6):
                    a=i/6*math.pi*2;d.line([cx+78*s,base-170*s,cx+(78+math.cos(a)*82)*s,base-(170+abs(math.sin(a))*42)*s],fill=(22,163,74),width=max(3,int(8*s)))
            if typ=='waterfall':
                d.rectangle([cx-38*s,base-285*s,cx+38*s,base-35*s],fill=(125,211,252,210))
    elif typ=='crocodile':
        cy=base-52*s+bob*.4
        d.ellipse([cx-150*s,cy-42*s,cx+105*s,cy+42*s],fill=col)
        d.polygon([(cx-135*s,cy),(cx-225*s,cy-28*s),(cx-225*s,cy+30*s)],fill=mix(col,(0,0,0),.15))
        rrect(d,[cx+78*s,cy-30*s,cx+205*s,cy+22*s],radius=int(16*s),fill=col)
        jaw_open=(abs(math.sin(t*6.4+ph))*34*s if obj.get('anim')=='bite' else 8*s)
        rrect(d,[cx+82*s,cy+12*s+jaw_open,cx+198*s,cy+38*s+jaw_open],radius=int(12*s),fill=(134,239,172))
        for i in range(6):
            x=cx+(105+i*16)*s;d.polygon([(x,cy+12*s),(x+12*s,cy+12*s),(x+6*s,cy+30*s)],fill=(255,255,255))
        for sx in (-24,24):
            d.ellipse([cx+(48+sx-18)*s,cy-72*s,cx+(48+sx+18)*s,cy-36*s],fill=col)
            d.ellipse([cx+(48+sx-7)*s,cy-62*s,cx+(48+sx+7)*s,cy-48*s],fill=(17,24,39))
        for i in range(7):
            x=cx+(-105+i*30)*s;d.polygon([(x,cy-38*s),(x+22*s,cy-38*s),(x+11*s,cy-68*s)],fill=(22,101,52))
    elif typ in ('fish','shark','whale'):
        cy=base-105*s+bob
        d.ellipse([cx-125*s,cy-58*s,cx+125*s,cy+58*s],fill=col)
        d.polygon([(cx-112*s,cy),(cx-185*s,cy-68*s),(cx-185*s,cy+68*s)],fill=mix(col,(0,0,0),.18))
        d.ellipse([cx+72*s,cy-24*s,cx+92*s,cy-4*s],fill=(17,24,39))
        d.arc([cx+55*s,cy-8*s,cx+112*s,cy+38*s],15,120,fill=(17,24,39),width=max(2,int(4*s)))
    elif typ=='snake':
        pts=[(cx+(-145+i*34)*s,base-(42+math.sin(i*1.25+t*3)*28)*s) for i in range(9)]
        d.line(pts,fill=col,width=max(5,int(28*s)),joint='curve')
        d.ellipse([pts[-1][0]-28*s,pts[-1][1]-28*s,pts[-1][0]+34*s,pts[-1][1]+28*s],fill=col)
    elif typ in ('bird','owl','butterfly','bee'):
        cy=base-150*s+bob; flap=math.sin(t*8+ph)*28*s
        for sx in (-1,1):
            d.ellipse([cx+sx*18*s-(95*s if sx<0 else 0),cy-58*s-flap,cx+sx*18*s+(95*s if sx>0 else 0),cy+42*s-flap*.3],fill=col if typ!='bee' else (224,242,254,220))
        d.ellipse([cx-42*s,cy-58*s,cx+42*s,cy+68*s],fill=col)
        d.polygon([(cx-14*s,cy-18*s),(cx+14*s,cy-18*s),(cx,cy+18*s)],fill=(245,158,11))
        for sx in (-1,1):d.ellipse([cx+sx*20*s-7*s,cy-38*s,cx+sx*20*s+7*s,cy-24*s],fill=(17,24,39))
    elif typ in ('dog','elephant','crocodile','lion','tiger','monkey','rabbit','chicken','duck','cow','horse','turtle','frog','bear','panda','dinosaur','robot'):
        walk=math.sin(t*6+ph)*10*s if obj.get('anim')=='walk' else 0
        d.ellipse([cx-105*s,base-165*s,cx+82*s,base-58*s],fill=col)
        d.ellipse([cx+58*s,base-205*s,cx+142*s,base-112*s],fill=col)
        for x in (-72,48):
            d.line([cx+x*s,base-72*s,cx+(x+walk/s)*s,base],fill=mix(col,(0,0,0),.2),width=max(4,int(18*s)))
        d.line([cx-100*s,base-135*s,cx-155*s,base-190*s+math.sin(t*4+ph)*12*s],fill=col,width=max(3,int(12*s)))
        for sx in (-1,1):
            d.polygon([(cx+(82+sx*24)*s,base-190*s),(cx+(96+sx*24)*s,base-242*s),(cx+(112+sx*24)*s,base-190*s)],fill=col)
            d.ellipse([cx+(92+sx*24)*s,base-176*s,cx+(104+sx*24)*s,base-164*s],fill=(17,24,39))
        if typ=='elephant':
            d.line([cx+132*s,base-145*s,cx+165*s,base-58*s],fill=col,width=max(5,int(26*s)))
            d.ellipse([cx+42*s,base-205*s,cx+102*s,base-105*s],fill=(203,213,225))
        if typ=='lion':d.ellipse([cx+42*s,base-228*s,cx+158*s,base-92*s],outline=(146,64,14),width=max(6,int(28*s)))
        if typ=='rabbit':
            for sx in (-1,1):d.ellipse([cx+(78+sx*24)*s,base-300*s,cx+(104+sx*24)*s,base-188*s],fill=(248,250,252))
        if typ=='turtle':d.ellipse([cx-112*s,base-178*s,cx+92*s,base-52*s],fill=(22,101,52),outline=(20,83,45),width=max(3,int(6*s)))
        if typ=='dinosaur':
            for i in range(5):d.polygon([(cx+(-82+i*38)*s,base-158*s),(cx+(-62+i*38)*s,base-205*s),(cx+(-42+i*38)*s,base-158*s)],fill=(54,83,20))
        if typ=='robot':
            d.rectangle([cx+52*s,base-218*s,cx+148*s,base-118*s],fill=(203,213,225),outline=(71,85,105),width=max(2,int(5*s)))
            d.line([cx+100*s,base-218*s,cx+100*s,base-268*s],fill=(51,65,85),width=max(3,int(6*s)))
            d.ellipse([cx+88*s,base-292*s,cx+112*s,base-268*s],fill=(239,68,68))
    elif typ in ('apple','egg','banana','cake','pizza','burger','rice','coffee','tea','bread'):
        cy=base-92*s
        if typ in ('apple','egg'):
            d.ellipse([cx-68*s,cy-82*s,cx+68*s,cy+82*s],fill=col)
            d.ellipse([cx-42*s,cy-58*s,cx-12*s,cy-18*s],fill=(255,255,255,90))
            if typ=='apple':
                d.line([cx,cy-78*s,cx+10*s,cy-118*s],fill=(124,74,33),width=max(3,int(7*s)))
                d.ellipse([cx+8*s,cy-128*s,cx+62*s,cy-92*s],fill=(34,197,94))
        elif typ=='banana':
            d.arc([cx-105*s,cy-105*s,cx+105*s,cy+105*s],15,205,fill=col,width=max(8,int(34*s)))
        elif typ=='pizza':
            d.ellipse([cx-112*s,cy-58*s,cx+112*s,cy+58*s],fill=(245,158,11),outline=(180,83,9),width=max(3,int(8*s)))
            for i in range(8):d.ellipse([cx+math.cos(i*2.4)*62*s-17*s,cy+math.sin(i*2.4)*30*s-12*s,cx+math.cos(i*2.4)*62*s+17*s,cy+math.sin(i*2.4)*30*s+12*s],fill=(220,38,38))
        elif typ in ('coffee','tea'):
            rrect(d,[cx-62*s,cy-52*s,cx+62*s,cy+72*s],radius=int(14*s),fill=(248,250,252))
            d.ellipse([cx-56*s,cy-62*s,cx+56*s,cy-28*s],fill=col)
            d.arc([cx+42*s,cy-28*s,cx+112*s,cy+48*s],-75,75,fill=(248,250,252),width=max(4,int(12*s)))
            for sx in (-28,22):
                pts=[(cx+sx*s+math.sin(t*3+i)*8*s,cy-(82+i*24)*s) for i in range(4)]
                d.line(pts,fill=(255,255,255,150),width=max(2,int(5*s)))
        else:
            for i,c in enumerate([col,(248,250,252),col]):
                d.ellipse([cx-(96-i*12)*s,cy-(58-i*38)*s,cx+(96-i*12)*s,cy+(22-i*38)*s],fill=c)
            if typ=='cake':
                for i in range(5):d.ellipse([cx+math.cos(i*1.25)*52*s-14*s,cy-112*s,cx+math.cos(i*1.25)*52*s+14*s,cy-84*s],fill=(220,38,38))
    elif typ in ('sun','moon','rainbow','fire','wind'):
        cy=base-190*s+bob
        if typ=='sun':
            for i in range(12):
                a=i/12*math.pi*2
                d.line([cx+math.cos(a)*92*s,cy+math.sin(a)*92*s,cx+math.cos(a)*138*s,cy+math.sin(a)*138*s],fill=(245,158,11),width=max(4,int(12*s)))
            d.ellipse([cx-82*s,cy-82*s,cx+82*s,cy+82*s],fill=col)
        elif typ=='moon':
            d.ellipse([cx-82*s,cy-82*s,cx+82*s,cy+82*s],fill=col)
            d.ellipse([cx-28*s,cy-96*s,cx+118*s,cy+68*s],fill=(135,206,235))
        elif typ=='rainbow':
            for i,c in enumerate([(239,68,68),(249,115,22),(250,204,21),(34,197,94),(59,130,246),(139,92,246)]):
                r=(178-i*20)*s;d.arc([cx-r,base-r,cx+r,base+r],180,360,fill=c,width=max(5,int(17*s)))
        elif typ=='fire':
            for i in range(5):
                x=cx+(i-2)*34*s;h=(150-abs(i-2)*24+math.sin(t*9+i)*18)*s
                d.polygon([(x-34*s,base),(x+34*s,base),(x,base-h)],fill=(249,115,22) if i%2==0 else (250,204,21))
        else:
            for i in range(4):
                y=base-(90+i*48)*s;off=math.sin(t*3+i)*24*s
                d.arc([cx-130*s+off,y-42*s,cx+130*s+off,y+42*s],180,350,fill=(186,230,253,210),width=max(3,int(9*s)))
    else: # alat
        cy=base-105*s
        if typ in ('phone','book','tv','computer'):
            w=(72 if typ=='phone' else 105 if typ=='book' else 190)*s
            h=(150 if typ=='phone' else 135 if typ=='book' else 118)*s
            rrect(d,[cx-w/2,cy-h/2,cx+w/2,cy+h/2],radius=int(12*s),fill=col)
            d.rectangle([cx-w*.38,cy-h*.36,cx+w*.38,cy+h*.3],fill=(186,230,253))
            if typ=='computer':d.rectangle([cx-82*s,base-38*s,cx+82*s,base-18*s],fill=(71,85,105))
        elif typ=='camera':
            rrect(d,[cx-92*s,cy-58*s,cx+92*s,cy+58*s],radius=int(16*s),fill=col)
            d.ellipse([cx-42*s,cy-42*s,cx+42*s,cy+42*s],fill=(56,189,248),outline=(248,250,252),width=max(3,int(7*s)))
        elif typ=='pencil':
            d.line([cx-82*s,base-28*s,cx+62*s,base-178*s],fill=col,width=max(8,int(34*s)))
            d.polygon([(cx+48*s,base-164*s),(cx+96*s,base-205*s),(cx+78*s,base-142*s)],fill=(253,230,138))
        elif typ in ('chair','table'):
            y=base-(88 if typ=='chair' else 122)*s
            d.rectangle([cx-92*s,y,cx+92*s,y+20*s],fill=col)
            for x in (-72,72):d.line([cx+x*s,y+18*s,cx+x*s,base],fill=(124,74,33),width=max(4,int(13*s)))
            if typ=='chair':d.rectangle([cx-82*s,y-112*s,cx+82*s,y],fill=col)
        elif typ=='umbrella':
            d.pieslice([cx-135*s,cy-105*s,cx+135*s,cy+105*s],180,360,fill=col)
            d.line([cx,cy,cx,base],fill=(55,65,81),width=max(3,int(8*s)))
            d.arc([cx,base-48*s,cx+58*s,base+8*s],0,180,fill=(55,65,81),width=max(3,int(8*s)))
        elif typ=='key':
            d.ellipse([cx-118*s,cy-58*s,cx-18*s,cy+58*s],outline=col,width=max(6,int(18*s)))
            d.line([cx-22*s,cy,cx+128*s,cy],fill=col,width=max(6,int(18*s)))
            d.line([cx+92*s,cy,cx+92*s,cy+58*s],fill=col,width=max(5,int(15*s)))
        elif typ=='clock':
            d.ellipse([cx-88*s,cy-88*s,cx+88*s,cy+88*s],fill=col,outline=(51,65,85),width=max(4,int(10*s)))
            d.line([cx,cy,cx,cy-58*s],fill=(17,24,39),width=max(4,int(10*s)))
            d.line([cx,cy,cx+48*s,cy+18*s],fill=(17,24,39),width=max(4,int(10*s)))
        elif typ=='guitar':
            d.ellipse([cx-105*s,base-165*s,cx+25*s,base-18*s],fill=col)
            d.line([cx-18*s,base-128*s,cx+128*s,base-238*s],fill=(124,74,33),width=max(6,int(24*s)))
            d.ellipse([cx-68*s,base-122*s,cx-12*s,base-66*s],fill=(17,24,39))
        elif typ=='piano':
            d.rectangle([cx-125*s,base-145*s,cx+125*s,base-28*s],fill=col)
            d.rectangle([cx-112*s,base-112*s,cx+112*s,base-72*s],fill=(248,250,252))
            for i in range(10):d.rectangle([cx+(-92+i*20)*s,base-112*s,cx+(-80+i*20)*s,base-82*s],fill=(17,24,39))
        elif typ in ('fridge','stove'):
            rrect(d,[cx-68*s,base-238*s,cx+68*s,base],radius=int(14*s),fill=col,outline=(100,116,139),width=max(2,int(5*s)))
            d.line([cx+42*s,base-190*s,cx+42*s,base-105*s],fill=(100,116,139),width=max(3,int(8*s)))
            if typ=='stove':
                for x in (-34,34):d.ellipse([cx+(x-24)*s,base-262*s,cx+(x+24)*s,base-238*s],fill=(17,24,39))
        elif typ=='fan':
            d.line([cx,base,cx,base-118*s],fill=(100,116,139),width=max(4,int(13*s)))
            for i in range(3):
                a=t*7+i*2.1
                d.ellipse([cx+math.cos(a)*58*s-42*s,base-190*s+math.sin(a)*58*s-28*s,cx+math.cos(a)*58*s+42*s,base-190*s+math.sin(a)*58*s+28*s],fill=col)
            d.ellipse([cx-96*s,base-286*s,cx+96*s,base-94*s],outline=(148,163,184),width=max(2,int(5*s)))
        elif typ in ('microscope','telescope'):
            d.line([cx-62*s,base-42*s,cx+58*s,base-218*s],fill=col,width=max(8,int(34*s)))
            d.rectangle([cx-82*s,base-48*s,cx+82*s,base-24*s],fill=(51,65,85))
            for sx in (-1,1):d.line([cx,base-72*s,cx+sx*72*s,base],fill=(71,85,105),width=max(3,int(9*s)))
        else:
            rrect(d,[cx-72*s,base-144*s,cx+72*s,base],radius=int(14*s),fill=col)
    pass  # tanpa label nama: film bersih, label hanya untuk aset hilang

def draw_bridge_crossing(d, W, H, obj, t):
    """Dek jembatan searah jalan: trapezoid foreground -> latar menyeberangi
    pita sungai H*.670-.780. Tahapan: 0 tiang, 1 papan setengah, 2 selesai."""
    stage = obj.get('stage', 2)
    if stage is None: stage = 2
    def deck(u):  # u=0 ujung dekat (foreground), u=1 ujung seberang
        return (H * (0.795 - 0.140 * u), W * (0.082 - 0.040 * u))
    # tiang berpasangan turun ke sungai
    for u in (0.16, 0.42, 0.68, 0.90):
        y, half = deck(u)
        pw = W * 0.016 * (1 - 0.4 * u)
        for sgn in (-1, 1):
            x = W/2 + sgn * half * 0.82
            d.rectangle([x - pw/2, y, x + pw/2, min(H*0.783, y + H*0.075)],
                        fill=(107, 68, 35, 255))
        d.rectangle([W/2 - half, y + H*0.004, W/2 + half, y + H*0.014],
                    fill=(124, 74, 33, 255))
    if stage == 2:
        # ramp menyambung dek ke jalan kedua tepi
        y0, h0 = deck(0); y1, h1 = deck(1)
        d.polygon([(W/2-h0, y0), (W/2+h0, y0), (W/2+W*0.098, H*0.842),
                   (W/2-W*0.098, H*0.842)], fill=(180, 83, 9, 255))
        d.polygon([(W/2-h1, y1), (W/2+h1, y1), (W/2+W*0.052, H*0.628),
                   (W/2-W*0.052, H*0.628)], fill=(180, 83, 9, 255))
    # papan bertahap dari tepi dekat menuju seberang
    planks = 2 if stage == 0 else 7 if stage == 1 else 13
    for i in range(planks):
        u = i / 12
        y, half = deck(u)
        th = H * (0.017 - 0.008 * u)
        d.polygon([(W/2-half, y), (W/2+half, y), (W/2+half*0.985, y+th),
                   (W/2-half*0.985, y+th)],
                  fill=(161, 98, 7, 255) if i % 2 else (180, 83, 9, 255),
                  outline=(107, 68, 35, 255))
    if stage == 2:
        for sgn in (-1, 1):
            y0, h0 = deck(0); y1, h1 = deck(1)
            d.line([W/2 + sgn*h0, y0 - H*0.052, W/2 + sgn*h1, y1 - H*0.030],
                   fill=(124, 74, 33, 255), width=max(3, W//180))
            for i in range(7):
                u = i / 6; y, half = deck(u)
                top = y - H * (0.052 - 0.022 * u)
                d.line([W/2 + sgn*half, y, W/2 + sgn*half, top],
                       fill=(212, 175, 55, 255), width=max(2, W//260))
    else:
        y0, h0 = deck(0); y1, h1 = deck(1)
        d.line([W/2 + h0, y0 - H*0.04, W/2 + h1, y1 - H*0.024],
               fill=(253, 230, 138, 255), width=max(2, W//300))

# ---------- objek ----------
def draw_obj(d, img, obj, t, W, H, assets, cam, speaking=False, water=False, phase='body', comp=None):
    p = pose(obj, t); ph = obj.get('phase', 0); anim = obj.get('anim', 'idle')
    x, y = p['x'], p['y']
    squash_x = squash_y = 1.0
    if anim == 'walk':
        if not obj.get('keyframes'):
            x += math.sin(t * 1.25 + ph) * 0.55
        y += abs(math.sin(t * 6 + ph)) * .09
        squash_y = 1 + math.sin(t * 12 + ph) * .03; squash_x = 2 - squash_y
    elif anim == 'jump':
        cyc = (t * 0.9 + ph) % 1.0
        if cyc < 0.18:  # antisipasi: jongkok sebelum melompat
            squash_y = 1 - 0.22 * math.sin(cyc / 0.18 * math.pi); squash_x = 1 + (1 - squash_y) * .8
        else:
            u = (cyc - 0.18) / 0.82
            y += math.sin(u * math.pi) * .95
            stretch = math.cos(u * math.pi) * .12
            squash_y = 1 + stretch; squash_x = 1 - stretch * .7
    elif anim == 'dance':
        y += abs(math.sin(t * 5 + ph)) * .22
        squash_y = 1 + math.sin(t * 10 + ph) * .05; squash_x = 2 - squash_y
    elif anim == 'idle':
        y += math.sin(t * 2 + ph) * .035  # napas
        squash_y = 1 + math.sin(t * 2 + ph) * .012
    elif anim in ('run', 'cross'):
        if not obj.get('keyframes') and anim == 'run':
            x += math.sin(t * 2.2 + ph) * .9
        y += abs(math.sin(t * (11 if anim == 'run' else 6.5) + ph)) * (.16 if anim == 'run' else .09)
        squash_y = 1 + math.sin(t * 12 + ph) * .035; squash_x = 2 - squash_y
    elif anim in ('lift', 'install', 'hold', 'pull', 'push', 'throw', 'point', 'clap', 'eat', 'drink', 'open', 'close', 'stand'):
        y += math.sin(t * 2 + ph) * .03
        if anim == 'lift':
            k = .5 + .5 * math.sin(t * 2.2 + ph - math.pi/2); y += k * .12; squash_y = 1 - (1-k) * .07
        if anim == 'clap': y += abs(math.sin(t * 8 + ph)) * .07
    elif anim == 'bite':
        x += max(0, math.sin(t * 3.2 + ph)) * .38
        y += abs(math.sin(t * 6.4 + ph)) * .04
    elif anim == 'swim':
        y += math.sin(t * 3 + ph) * .13
    elif anim == 'fly':
        y += 1.15 + math.sin(t * 2.4 + ph) * .28
    elif anim == 'fall':
        k = (t * .55 + ph * .1) % 1; drop = k / .72 if k < .72 else 1
        y += (1 - drop) * 1.65; squash_y = .88 if k > .72 else 1.05
    elif anim in ('sleep', 'wake', 'sit'):
        y += math.sin(t * 2 + ph) * .025
        if anim == 'sit': squash_y = .88
    elif anim in ('laugh', 'cry', 'angry', 'scared', 'surprised'):
        y += abs(math.sin(t * (7 if anim == 'laugh' else 6) + ph)) * (.09 if anim != 'scared' else .02)
        if anim == 'surprised': y += abs(math.sin(t * 3.4 + ph)) * .55
        if anim == 'scared': squash_y = .9
    cam_s, cam_ox, cam_oy = cam
    if comp == 'bridge':
        # Proyeksi komposisi jembatan: z besar = foreground (bawah layar),
        # z kecil = tepi seberang (atas), sama seperti dunia Three.js.
        # Sungai pita di H*.670-.780, dek menyeberang di tengah searah jalan.
        u = clamp((3.4 - p['z']) / 6.6)
        k = 1 / (1 + max(0.0, 2.2 - p['z']) * 0.09)
        cx = W/2 + x * (W/7.2) * k * cam_s
        ground = (H * 0.875 - (u ** 0.85) * H * 0.24) * cam_s + H * (1 - cam_s) * 0.75
        s = p['scale'] * k * (W/720) * 1.18 * cam_s
        sx, sy = s * squash_x, s * squash_y
        base = ground - y * H * (0.082 - 0.030 * u) * cam_s
        if obj.get('type') in ('crocodile', 'boat'):
            base += H * 0.025  # terkunci rendah di pita sungai, di bawah dek
    else:
        depth = 1 / (1 + max(-2, p['z']) * 0.08)
        cx = W/2 + (x * (W/11) * depth - cam_ox * W * (0.55 + 0.45 * depth)) * cam_s
        ground = (H * 0.82 - p['z'] * H * 0.018 + cam_oy * H) * cam_s + H * (1 - cam_s) * 0.82
        s = p['scale'] * depth * (W/720) * cam_s
        sx, sy = s * squash_x, s * squash_y
        base = ground - y * H * 0.09 * cam_s
    col = hexrgb(obj.get('color', '#f59e0b'))
    typ = obj.get('type', 'box')
    # bayangan kontak: menyusut & memudar saat objek terangkat dari permukaan
    lift = clamp(y / 1.2)
    if phase != 'shadow':
        pass
    else:
        sh_w = 58 * s * (1 - 0.45 * lift); sh_a = int(52 * (1 - 0.6 * lift))
        d.ellipse([cx - sh_w, ground - 9*s, cx + sh_w, ground + 9*s], fill=(0, 0, 0, sh_a))
        if water:
            # riak menyebar dari titik kontak + pantulan samar
            for k in range(3):
                ru = ((t * 0.45 + k / 3 + ph * .1) % 1.0)
                rw = (30 + ru * 120) * s; ra = int(120 * (1 - ru) * (1 - lift * .7))
                d.ellipse([cx - rw, ground - rw * .16, cx + rw, ground + rw * .16],
                          outline=(255, 255, 255, ra), width=max(1, int(3*s)))
            d.ellipse([cx - 26*s, ground + 8*s, cx + 26*s, ground + 44*s],
                      fill=col + (26,))
    if phase == 'shadow':
        if comp == 'bridge' and typ in ('river', 'bridge'):
            return
        if typ == 'star':
            cy = base - 120*s + math.sin(t * 2 + ph) * 10 * s; r = 88 * s
            d.ellipse([cx-r*1.3, cy-r*1.3, cx+r*1.3, cy+r*1.3], fill=(255, 217, 77, 34))
        if typ == 'lamp':
            d.ellipse([cx-72*s, base-302*s, cx+72*s, base-163*s], fill=(255, 220, 120, 40))
        return
    if typ == 'image':
        a = assets.get(obj.get('assetId')); im = load_asset_image(a) if a else None
        w, h = int(260*s), int(175*s)
        if im:
            im = im.resize((max(1, w), max(1, h)))
            img.alpha_composite(im, (int(cx - w/2), int(base - h - 40*s)))
        else:
            d.rectangle([cx-w/2, base-h-40*s, cx+w/2, base-40*s], fill=col,
                        outline=(212, 175, 55), width=max(2, int(4*s)))
        return
    if typ in ('character', 'cat', 'yusup'):
        outfit = hexrgb(obj.get('outfit', '#7c3aed'))
        if typ == 'yusup': outfit = (107, 114, 128)
        skin = (242, 194, 155) if typ == 'yusup' else col
        swing = math.sin(t * (11 if anim=='run' else 6) + ph) * (30 if anim=='run' else 20) * s if anim in ('walk','cross','run','dance') else 0
        step_lift_l = max(0, math.sin(t * (11 if anim=='run' else 6) + ph)) * (24 if anim=='run' else 14) * s if anim in ('walk','cross','run') else 0
        step_lift_r = max(0, -math.sin(t * (11 if anim=='run' else 6) + ph)) * (24 if anim=='run' else 14) * s if anim in ('walk','cross','run') else 0
        hip_y = base - (42 if anim=='sit' else 70) * sy
        # ekor kucing bergoyang (secondary motion) di belakang badan
        if typ == 'cat':
            wag = math.sin(t * 3.2 + ph) * 26 * s
            pts = [(cx + 34*sx + math.sin(i/6 * 2.2 + t*3.2+ph) * 16*s,
                    base - 55*sy - i * 13*sy) for i in range(7)]
            d.line(pts, fill=col, width=max(3, int(11*s)), joint='curve')
            d.ellipse([pts[-1][0]-8*s, pts[-1][1]-8*s, pts[-1][0]+8*s, pts[-1][1]+8*s], fill=col)
        # kaki + sepatu
        for sgn, sw, lift_f in ((-1, swing, step_lift_l), (1, -swing, step_lift_r)):
            fx, fy = cx + sgn * 16*sx + sw, base - lift_f
            d.line([cx + sgn*16*sx, hip_y, fx, fy - 6*s], fill=(40, 40, 50), width=max(3, int(13*s)))
            rrect(d, [fx - 13*s, fy - 11*s, fx + 17*s, fy], radius=int(5*s), fill=(25, 25, 30))
        # badan dengan squash & stretch
        rrect(d, [cx - 42*sx, base - 175*sy, cx + 42*sx, base - 65*sy],
                            radius=int(24*s), fill=outfit)
        rrect(d, [cx - 42*sx, base - 92*sy, cx + 42*sx, base - 65*sy],
                            radius=max(1,int(min(12*s, 13*sy))), fill=mix(outfit, (0, 0, 0), .18))
        if typ == 'yusup':
            d.polygon([(cx-18*sx, base-175*sy), (cx+18*sx, base-175*sy), (cx, base-95*sy)], fill=(255, 255, 255))
            d.rectangle([cx-7*sx, base-172*sy, cx+7*sx, base-105*sy], fill=(156, 163, 175))
            bob = math.sin(t * 2 + ph) * 3 * s
            if anim not in ('lift','install','throw','hold','pull','push','clap','wave','cross','bite','point'):
                rrect(d, [cx+28*sx, base-150*sy+bob, cx+92*sx, base-80*sy+bob],
                                radius=int(6*s), fill=(17, 17, 17), outline=(212, 175, 55), width=max(2, int(3*s)))
                d.rectangle([cx+36*sx, base-142*sy+bob, cx+84*sx, base-88*sy+bob], fill=(30, 58, 95))
        # lengan berayun berlawanan dengan kaki; wave/dance lebih ekspresif
        arm_swing = -swing * .8
        wave = math.sin(t * 7 + ph) * 24 * s if anim == 'wave' else 0
        dance_l = math.sin(t * 5 + ph) * 30 * s if anim == 'dance' else 0
        dance_r = -dance_l
        hand_l = (cx - 78*sx + arm_swing, base - 95*sy - dance_l)
        hand_r = (cx + 78*sx - arm_swing, base - 95*sy - (58*s + wave if anim == 'wave' else dance_r))
        # Pustaka aksi: posisi tangan yang terbaca jelas di frame diam pun
        _k = .5 + .5 * math.sin(t * 2.2 + ph - math.pi/2)
        _sw = math.sin(t * 3.6 + ph); _ham = math.sin(t * 7 + ph)
        if anim == 'lift':
            hand_l = (cx - 62*sx, base - (150 + 105*_k)*sy); hand_r = (cx + 62*sx, base - (150 + 105*_k)*sy)
        elif anim == 'throw':
            hand_l = (cx - 72*sx, base - 105*sy); hand_r = (cx + (70 + 42*_sw)*sx, base - (205 + 55*_sw)*sy)
        elif anim == 'install':
            hand_l = (cx - 48*sx, base - 92*sy); hand_r = (cx + 58*sx, base - (118 + 42*_ham)*sy)
        elif anim == 'cross':
            hand_r = (cx + 82*sx, base - (185 + math.sin(t*7+ph)*22)*sy)
        elif anim in ('hold', 'pull', 'push'):
            _fwd = 28*s if anim == 'push' else -18*s if anim == 'pull' else 0
            hand_l = (cx - 42*sx + _fwd, base - 132*sy); hand_r = (cx + 42*sx + _fwd, base - 132*sy)
        elif anim == 'swim':
            hand_l = (cx - (82 + 34*math.sin(t*5+ph))*sx, base - (150 + 42*math.cos(t*5+ph))*sy)
            hand_r = (cx + (82 + 34*math.cos(t*5+ph))*sx, base - (150 + 42*math.sin(t*5+ph))*sy)
        elif anim == 'fly':
            _flap = math.sin(t*8+ph)*52*s
            hand_l = (cx - 105*sx, base - 165*sy - _flap); hand_r = (cx + 105*sx, base - 165*sy + _flap)
        elif anim in ('fall', 'surprised', 'wake'):
            hand_l = (cx - 92*sx, base - 235*sy); hand_r = (cx + 92*sx, base - 235*sy)
        elif anim == 'open':
            hand_l = (cx - (72 + 48*_k)*sx, base - (130 + 55*_k)*sy); hand_r = (cx + (72 + 48*_k)*sx, base - (130 + 55*_k)*sy)
        elif anim == 'close':
            hand_l = (cx - 24*sx, base - 150*sy); hand_r = (cx + 24*sx, base - 150*sy)
        elif anim in ('eat', 'drink'):
            hand_r = (cx + 24*sx, base - (198 if anim == 'eat' else 218)*sy)
        elif anim == 'point':
            hand_r = (cx + 128*sx, base - 175*sy)
        elif anim == 'clap':
            _gap = abs(math.sin(t*8+ph)) * 34*s
            hand_l = (cx - 12*sx - _gap, base - 168*sy); hand_r = (cx + 12*sx + _gap, base - 168*sy)
        elif anim in ('cry', 'scared'):
            hand_l = (cx - 30*sx, base - 218*sy); hand_r = (cx + 30*sx, base - 218*sy)
        elif anim == 'angry':
            hand_l = (cx - 88*sx, base - 82*sy); hand_r = (cx + 88*sx, base - 82*sy)
        elif anim == 'bite':
            hand_l = (cx - 82*sx, base - 150*sy); hand_r = (cx + 82*sx, base - 150*sy)
        elif anim == 'sit':
            hand_l = (cx - 66*sx, base - 58*sy); hand_r = (cx + 66*sx, base - 58*sy)
        for sgn, hand in ((-1, hand_l), (1, hand_r)):
            elbow = (cx + sgn * 62*sx, base - 128*sy + (hand[1] - (base - 95*sy)) * .35)
            d.line([cx + sgn*40*sx, base - 160*sy, elbow, hand], fill=outfit,
                   width=max(3, int(15*s)), joint='curve')
            d.ellipse([hand[0]-9*s, hand[1]-9*s, hand[0]+9*s, hand[1]+9*s], fill=skin)
        # kepala (ikut squash, sedikit miring saat jalan/menari)
        tilt = math.sin(t * 6 + ph) * 4 * s if anim in ('walk', 'dance') else math.sin(t * 1.4 + ph) * 2 * s
        hy = base - (185 if anim=='sit' else 225) * sy + (34*sy if anim=='cry' else -18*sy if anim=='laugh' else 0)
        hx = cx + tilt
        if typ == 'cat':
            flop = math.sin(t * 6 + ph) * 5 * s if anim in ('walk', 'jump') else 0
            d.polygon([(hx-42*sx, hy-28*sy), (hx-30*sx+flop, hy-80*sy), (hx-6*sx, hy-42*sy)], fill=col)
            d.polygon([(hx+42*sx, hy-28*sy), (hx+30*sx-flop, hy-80*sy), (hx+6*sx, hy-42*sy)], fill=col)
            d.polygon([(hx-34*sx, hy-36*sy), (hx-28*sx+flop, hy-64*sy), (hx-14*sx, hy-42*sy)], fill=(244, 160, 180))
            d.polygon([(hx+34*sx, hy-36*sy), (hx+28*sx-flop, hy-64*sy), (hx+14*sx, hy-42*sy)], fill=(244, 160, 180))
        d.ellipse([hx - 48*sx, hy - 48*sy, hx + 48*sx, hy + 48*sy], fill=skin)
        if typ == 'cat':  # belang + kumis
            for dx in (-22, 0, 22):
                d.line([hx+dx*sx, hy-46*sy, hx+dx*sx, hy-30*sy], fill=mix(col, (0,0,0), .25), width=max(2, int(5*s)))
            for sgn in (-1, 1):
                for k, dy in enumerate((-2, 6, 14)):
                    d.line([hx+sgn*24*sx, hy+dy*s, hx+sgn*58*sx, hy+(dy-6+k*6)*s],
                           fill=(90, 60, 30, 160), width=max(1, int(2*s)))
        elif typ == 'yusup' or obj.get('hair') == 'hair':
            bounce = abs(math.sin(t * 6 + ph)) * 4 * s if anim in ('walk', 'jump', 'dance') else 0
            d.pieslice([hx-50*sx, hy-58*sy-bounce, hx+50*sx, hy+28*sy], 180, 360, fill=(20, 16, 12))
            d.polygon([(hx-50*sx, hy-18*sy), (hx+50*sx, hy-30*sy), (hx+50*sx, hy-44*sy), (hx-50*sx, hy-34*sy)],
                      fill=(20, 16, 12))
        elif obj.get('hair') == 'cap':
            d.pieslice([hx-52*sx, hy-58*sy, hx+52*sx, hy+22*sy], 180, 360, fill=(212, 175, 55))
            rrect(d, [hx+18*sx, hy-26*sy, hx+78*sx, hy-14*sy], radius=int(6*s), fill=(180, 140, 40))
        elif obj.get('hair') == 'bow':
            wig = math.sin(t * 5 + ph) * 4 * s
            d.ellipse([hx+8*sx, hy-68*sy+wig, hx+44*sx, hy-38*sy+wig], fill=(236, 72, 153))
            d.ellipse([hx+40*sx, hy-68*sy-wig, hx+76*sx, hy-38*sy-wig], fill=(236, 72, 153))
            d.ellipse([hx+34*sx, hy-58*sy, hx+50*sx, hy-42*sy], fill=(190, 24, 93))
        draw_face(d, hx, hy, s, {**obj,'expression':{'laugh':'excited','cry':'sad','angry':'angry','scared':'wow','surprised':'wow','sleep':'sleepy'}.get(anim,obj.get('expression','happy'))}, t, speaking)
        return
    sway = math.sin(t * 1.6 + ph) * 6 * s
    if typ == 'tree':
        d.polygon([(cx-13*s, base), (cx+13*s, base), (cx+7*s+sway*.4, base-115*s), (cx-7*s+sway*.4, base-115*s)],
                  fill=(122, 74, 33))
        for dx, dy, r in [(0, -195, 80), (-58, -142, 56), (58, -142, 56), (0, -150, 62)]:
            d.ellipse([cx+(dx-r)*s+sway, base+(dy-r)*s, cx+(dx+r)*s+sway, base+(dy+r)*s], fill=col)
        d.ellipse([cx-40*s+sway, base-245*s, cx+5*s+sway, base-200*s], fill=mix(col, (255,255,255), .22))
        rng = random.Random(int(ph * 100) + 7)
        for _ in range(7):  # apel
            ax, ay = cx + rng.uniform(-62, 62)*s + sway, base + rng.uniform(-235, -120)*s
            d.ellipse([ax-7*s, ay-7*s, ax+7*s, ay+7*s], fill=(220, 38, 38))
    elif typ == 'house':
        d.rectangle([cx-105*s, base-150*s, cx+105*s, base], fill=col)
        d.rectangle([cx+55*s, base-150*s, cx+105*s, base], fill=mix(col, (0,0,0), .12))
        d.polygon([(cx-128*s, base-148*s), (cx+128*s, base-148*s), (cx, base-248*s)], fill=(185, 28, 28))
        d.polygon([(cx, base-248*s), (cx+128*s, base-148*s), (cx+40*s, base-148*s)], fill=(150, 20, 20))
        d.rectangle([cx+58*s, base-225*s, cx+82*s, base-175*s], fill=(140, 90, 60))
        for k in range(3):  # asap cerobong naik & memudar
            u = (t * .35 + k / 3) % 1
            r = (8 + u * 20) * s
            d.ellipse([cx+70*s+u*26*s-r, base-235*s-u*70*s-r, cx+70*s+u*26*s+r, base-235*s-u*70*s+r],
                      fill=(255, 255, 255, int(150 * (1-u))))
        rrect(d, [cx-28*s, base-98*s, cx+28*s, base], radius=int(10*s), fill=(122, 74, 33))
        d.ellipse([cx+14*s, base-52*s, cx+22*s, base-44*s], fill=(212, 175, 55))
        for wx in (-85, 45):
            glow = 0.75 + 0.25 * math.sin(t * 2 + wx)
            d.rectangle([cx+wx*s, base-128*s, cx+(wx+40)*s, base-86*s],
                        fill=mix((186, 230, 253), (255, 220, 120), glow * .55), outline=(122, 74, 33), width=max(2, int(3*s)))
            d.line([cx+(wx+20)*s, base-128*s, cx+(wx+20)*s, base-86*s], fill=(122, 74, 33), width=max(1, int(2*s)))
    elif typ == 'ball':
        bounce = abs(math.sin(t * 4 + ph)) * 46 * s if anim in ('jump', 'dance', 'idle') else 0
        by = base - bounce
        sq = 1 - 0.18 * (1 - bounce / (46*s)) if bounce < 46*s else 1
        d.ellipse([cx-52*s/sq, by-104*s*sq, cx+52*s/sq, by], fill=col, outline=(255,255,255), width=max(2, int(4*s)))
        d.arc([cx-52*s/sq, by-104*s*sq, cx+52*s/sq, by], 200, 340, fill=(255,255,255), width=max(2, int(4*s)))
        d.ellipse([cx-30*s, by-88*s*sq, cx-8*s, by-62*s*sq], fill=(255,255,255,110))
    elif typ == 'star':
        r = 70 * s * (1 + 0.07 * math.sin(t * 3 + ph)); pts = []
        rot = t * 2.2 if anim == 'spin' else math.sin(t * 1.5 + ph) * .25
        cy = base - 120*s + math.sin(t * 2 + ph) * 10 * s
        for i in range(10):
            rr = r if i % 2 == 0 else r * .45; a = i * math.pi/5 - math.pi/2 + rot
            pts.append((cx + math.cos(a)*rr, cy + math.sin(a)*rr))
        d.polygon(pts, fill=col, outline=(180, 130, 0))
        for ex in (-12, 12):
            d.ellipse([cx+ex*s-4*s, cy-8*s, cx+ex*s+4*s, cy+2*s], fill=(120, 80, 0))
        d.arc([cx-13*s, cy, cx+13*s, cy+18*s], 15, 165, fill=(120, 80, 0), width=max(2, int(3.5*s)))
    elif typ == 'cloud':
        cy = base - 330*s + math.sin(t * .8 + ph) * 8 * s
        drift = math.sin(t * .22 + ph) * 22 * s
        for dx, r in [(-58, 42), (0, 60), (58, 45)]:
            d.ellipse([cx+(dx-r)*s+drift, cy-r*s, cx+(dx+r)*s+drift, cy+r*s], fill=(255,255,255,235))
        d.ellipse([cx-70*s+drift, cy+18*s, cx+70*s+drift, cy+52*s], fill=(226, 238, 250, 200))
    elif typ == 'mountain':
        d.polygon([(cx-155*s, base), (cx+155*s, base), (cx, base-305*s)], fill=col)
        d.polygon([(cx, base-305*s), (cx+155*s, base), (cx+30*s, base)], fill=mix(col, (0,0,0), .16))
        d.polygon([(cx-44*s, base-220*s), (cx+44*s, base-220*s), (cx, base-305*s)], fill=(255,255,255))
    elif typ == 'lamp':
        flick = 0.85 + 0.15 * math.sin(t * 9 + ph) * math.sin(t * 2.3)
        d.line([cx, base, cx, base-212*s], fill=(51,51,51), width=max(3, int(8*s)))
        d.ellipse([cx-32*s, base-268*s, cx+32*s, base-202*s], fill=mix(col, (255,255,255), .35 * flick))
    elif typ == 'flower':
        bend = math.sin(t * 2.2 + ph) * 10 * s
        d.line([cx, base, cx+bend, base-95*s], fill=(47,158,68), width=max(2, int(6*s)))
        d.ellipse([cx-4*s, base-58*s, cx+30*s, base-38*s], fill=(47,158,68))
        for i in range(6):
            a = i * math.pi/3 + math.sin(t*2.2+ph)*.12
            px, py = cx+bend+math.cos(a)*27*s, base-118*s+math.sin(a)*27*s
            d.ellipse([px-18*s, py-18*s, px+18*s, py+18*s], fill=col)
        d.ellipse([cx+bend-17*s, base-135*s, cx+bend+17*s, base-101*s], fill=(255,217,77))
    elif typ == 'fence':
        for i in range(-2, 3):
            rrect(d, [cx+i*52*s-9*s, base-98*s, cx+i*52*s+9*s, base], radius=int(5*s), fill=col)
        d.rectangle([cx-128*s, base-80*s, cx+128*s, base-63*s], fill=mix(col,(0,0,0),.1))
        d.rectangle([cx-128*s, base-40*s, cx+128*s, base-23*s], fill=mix(col,(0,0,0),.1))
    elif typ in ('saturn', 'earth', 'jupiter', 'planet'):
        cy = base - 150*s + math.sin(t * .9 + ph) * 8 * s; r = 88 * s
        if typ == 'saturn':
            for rr, alpha in ((1.85, 90), (1.62, 150), (1.42, 200)):
                d.ellipse([cx-r*rr, cy-r*rr*.30, cx+r*rr, cy+r*rr*.30],
                          outline=(232, 213, 183, alpha), width=max(2, int(9*s)))
        d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=col)
        rng = random.Random(11)
        for i in range(6):  # pita awan planet bergeser pelan
            yy = cy - r + (i + .5) * (2*r/6)
            off = math.sin(t * .5 + i) * 8 * s
            d.chord([cx-r, yy-r/6, cx+r, yy+r/6], 0, 180,
                    fill=mix(col, (255,255,255) if i % 2 else (0,0,0), .14) + (120,))
        if typ == 'earth':
            for bx, by, br in ((-30,-20,34),(28,14,28),(-6,42,22)):
                d.ellipse([cx+(bx-br)*s, cy+(by-br*.7)*s, cx+(bx+br)*s, cy+(by+br*.7)*s], fill=(52, 168, 83))
        if typ == 'jupiter':
            d.ellipse([cx+8*s, cy+18*s, cx+58*s, cy+48*s], fill=(200, 90, 60))
        d.ellipse([cx-r*.72, cy-r*.78, cx-r*.18, cy-r*.30], fill=(255,255,255,70))
        if typ == 'saturn':  # cincin depan menimpa planet = kedalaman
            d.arc([cx-r*1.62, cy-r*1.62*.30, cx+r*1.62, cy+r*1.62*.30], 15, 165,
                  fill=(240, 222, 190), width=max(2, int(10*s)))

    elif typ == 'balloon':
        bob = math.sin(t*.9+ph)*12*s; cy = base-285*s+bob
        cols=[(230,57,70),(245,158,11),(248,250,252),(37,99,235),(248,250,252),(22,163,74)]
        bw,bh=max(2,int(210*s)),max(2,int(250*s))
        balloon_img=Image.new('RGBA',(bw,bh),(0,0,0,0));bd=ImageDraw.Draw(balloon_img)
        for i,c in enumerate(cols):
            bd.rectangle([i*bw/6,0,(i+1)*bw/6,bh],fill=c+(255,))
        mask=Image.new('L',(bw,bh),0);ImageDraw.Draw(mask).ellipse([0,0,bw-1,bh-1],fill=255)
        balloon_img.putalpha(mask);img.alpha_composite(balloon_img,(int(cx-bw/2),int(cy-bh/2)))
        d.ellipse([cx-105*s,cy-125*s,cx+105*s,cy+125*s],outline=(90,40,20),width=max(2,int(4*s)))
        d.ellipse([cx-58*s,cy-102*s,cx-18*s,cy-42*s],fill=(255,255,255,85))
        for sx in (-1,1):
            d.line([cx+sx*48*s,cy+104*s,cx+sx*34*s,base-92*s+bob],fill=(63,42,24),width=max(2,int(4*s)))
        burst=.72+.28*math.sin(t*2.4+ph)
        if burst>.58:
            fh=58*s*burst
            d.polygon([(cx-20*s,base-92*s+bob),(cx+20*s,base-92*s+bob),(cx,base-92*s-fh+bob)],fill=(249,115,22))
            d.polygon([(cx-10*s,base-92*s+bob),(cx+10*s,base-92*s+bob),(cx,base-92*s-fh*.65+bob)],fill=(250,204,21))
        rrect(d,[cx-42*s,base-92*s+bob,cx+42*s,base-28*s+bob],radius=int(8*s),fill=(154,90,46),outline=(107,63,29),width=max(2,int(4*s)))
        for yy in (-78,-58,-38):
            d.line([cx-42*s,base+yy*s+bob,cx+42*s,base+yy*s+bob],fill=(107,63,29),width=max(1,int(3*s)))
    elif typ == 'missing':
        # placeholder jujur: benda belum ada, jangan diganti benda lain
        pulse=1+.04*math.sin(t*3+ph); w,h=92*s*pulse,92*s*pulse; cy=base-105*s
        d.rectangle([cx-w,cy-h,cx+w,cy+h],fill=(245,158,11,52),outline=(251,191,36),width=max(3,int(6*s)))
        d.line([cx-w,cy-h,cx+w,cy+h],fill=(251,191,36,150),width=max(2,int(4*s)))
        d.line([cx+w,cy-h,cx-w,cy+h],fill=(251,191,36,150),width=max(2,int(4*s)))
        label=str(obj.get('name') or 'Aset belum ada')[:24]
        f=font(max(16,int(25*s))); tw=d.textlength(label,font=f)
        rrect(d,[cx-tw/2-14*s,cy-h-58*s,cx+tw/2+14*s,cy-h-8*s],radius=int(12*s),fill=(0,0,0,215),outline=(212,175,55),width=max(2,int(3*s)))
        d.text((cx,cy-h-33*s),label,font=f,fill=(255,247,223),anchor='mm')
    elif comp == 'bridge' and typ == 'river':
        # detail aliran di atas pita sungai latar (tanpa menutup buaya)
        for edge_y in (0.673, 0.777):
            d.line([0, H*edge_y, W, H*edge_y], fill=(186, 230, 253, 200),
                   width=max(2, W//300))
        for i in range(9):
            fx = ((i / 9 + t * 0.012) % 1.1 - 0.05) * W
            fy = H * (0.693 + 0.062 * ((i * 37) % 3) / 2)
            d.line([fx, fy, fx + W*0.07, fy], fill=(224, 242, 254, 170),
                   width=max(2, W//320))
    elif comp == 'bridge' and typ == 'bridge':
        draw_bridge_crossing(d, W, H, obj, t)
    elif typ in CATALOG_TYPES:
        draw_catalog(d,cx,base,s,typ,col,t,ph,obj)
    elif typ == 'plank':
        lift_k = .5 + .5 * math.sin(t * 2.2 + ph - math.pi/2) if anim == 'lift' else 0
        # sejajar tangan aktor: lift = tangan di atas kepala, install = dada
        py = base - ((75 + 45*lift_k) if anim == 'lift' else 108) * s  # y keyframe sudah mengangkat base
        rrect(d, [cx-112*s, py-15*s, cx+112*s, py+15*s], radius=int(8*s), fill=col,
              outline=(107,68,35), width=max(2,int(4*s)))
        for gx in (-78, -26, 26, 78):
            d.line([cx+gx*s, py-11*s, cx+gx*s, py+11*s], fill=(124,74,33), width=max(2,int(4*s)))
        d.line([cx-104*s, py, cx+104*s, py], fill=(146,64,14), width=max(2,int(3*s)))
    elif typ == 'rope':
        sag = (26 + 18*math.sin(t*3.2+ph)) * s
        pts = [(cx + (-110 + i*22)*s, base - 62*s + math.sin(i/10*math.pi)*sag) for i in range(11)]
        d.line(pts, fill=col, width=max(3,int(9*s)), joint='curve')
        for px, py in pts[::2]:
            d.ellipse([px-8*s, py-8*s, px+8*s, py+8*s], outline=(217,119,6), width=max(2,int(4*s)))
    else:  # box, model, lainnya
        rot = math.sin(t * 2 + ph) * .06 if anim == 'spin' else 0
        rrect(d, [cx-58*s, base-116*s, cx+58*s, base], radius=int(12*s), fill=col,
                            outline=(212,175,55), width=max(2, int(4*s)))
        d.rectangle([cx-58*s, base-116*s, cx+58*s, base-92*s], fill=mix(col,(255,255,255),.25))
        if typ == 'model':
            d.text((cx, base-58*s), 'GLB', font=font(int(30*s)), fill=(255,255,255), anchor='mm')

def wrap(d, text, f, W):
    words, lines, cur = text.split(), [], ''
    for w in words:
        if d.textlength((cur + ' ' + w).strip(), font=f) > W * .88 and cur:
            lines.append(cur); cur = w
        else:
            cur = (cur + ' ' + w).strip()
    if cur: lines.append(cur)
    return lines

# ---------- frame ----------
def render_frame(proj, scene, lt, W, H, assets, bg_cache, dur=None, audio_dur=None):
    dur = float(dur or scene.get('duration') or 6)
    sky = hexrgb(scene.get('sky', '#87ceeb')); ground = hexrgb(scene.get('ground', '#58a447'))
    water = scene.get('surface') == 'water'
    space = bool(scene.get('space'))
    cam = camera_state(scene, lt, dur)
    cam_s, cam_ox, cam_oy = cam
    top = mix(sky, (10, 10, 40), .55) if space else mix(sky, (255, 255, 255), .18)
    bot = (8, 8, 32) if space else mix(sky, (255, 244, 214), .45)
    gkey = ('grad', W, H, top, bot)
    if gkey not in bg_cache:
        strip = Image.new('RGB', (1, 64))
        for i in range(64): strip.putpixel((0, i), mix(top, bot, i / 63))
        bg_cache[gkey] = strip.resize((W, H))
    img = bg_cache[gkey].convert('RGBA')
    d = ImageDraw.Draw(img, 'RGBA')
    if space:
        rng = random.Random(42)
        for _ in range(140):
            sx_, sy_ = rng.uniform(0, W), rng.uniform(0, H * .92)
            tw = .45 + .55 * abs(math.sin(lt * 2 + sx_))
            r = rng.uniform(1, 3) * (W/720)
            d.ellipse([sx_-r, sy_-r, sx_+r, sy_+r], fill=(255, 255, 255, int(220 * tw)))
    bg = assets.get(scene.get('backgroundAssetId'))
    if bg:
        if bg['id'] not in bg_cache: bg_cache[bg['id']] = load_asset_image(bg)
        bim = bg_cache[bg['id']]
        if bim:
            img = bim.convert('RGB').resize((W, H)).convert('RGBA')
            d = ImageDraw.Draw(img, 'RGBA')
    if not space:
        # matahari berpendar (parallax paling jauh: hampir diam)
        sun_x, sun_y = W * .13 - cam_ox * W * .12, H * .10
        for r, a in ((W*.115, 30), (W*.085, 52), (W*.058, 255)):
            d.ellipse([sun_x-r, sun_y-r, sun_x+r, sun_y+r],
                      fill=(255, 217, 77, a) if a < 255 else (255, 224, 102, 255))
        # awan jauh melayang + parallax
        rng = random.Random(7)
        for i in range(5):
            bx = ((rng.uniform(0, 1.3) + lt * .006 * (i % 3 + 1)) % 1.35 - .18) * W - cam_ox * W * .25
            by = H * (0.07 + 0.055 * i); r = W * (0.045 + 0.012 * (i % 3))
            for dx, rr in ((-1.1, .75), (0, 1), (1.1, .8)):
                d.ellipse([bx+(dx-rr)*r, by-rr*r*.62, bx+(dx+rr)*r, by+rr*r*.62],
                          fill=(255, 255, 255, 205))
        bridge_comp = scene.get('composition') == 'bridge'
        if bridge_comp:
            # tepi seberang, pita sungai, tepi dekat, jalan searah dek.
            # Tanpa gunung/rumah pengganggu (hideDecor).
            d.rectangle([0, H*.600, W, H*.670], fill=mix(ground, (0,0,0), .18) + (255,))
            d.polygon([(W*.465, H*.600), (W*.535, H*.600), (W*.555, H*.670),
                       (W*.445, H*.670)], fill=(231, 200, 115, 255))
            d.rectangle([0, H*.670, W, H*.780], fill=(56, 160, 220, 255))
            d.rectangle([0, H*.670, W, H*.697], fill=(38, 132, 199, 255))
            d.rectangle([0, H*.780, W, H], fill=ground + (255,))
            d.polygon([(W*.425, H*.780), (W*.575, H*.780), (W*.71, H),
                       (W*.29, H)], fill=(231, 200, 115, 255))
        # gunung jauh + bukit (parallax bertingkat)
        mtn = mix(sky, (70, 90, 130), .55)
        off = -cam_ox * W * .35
        for mx, mh in (() if bridge_comp or scene.get('hideDecor') else ((.08, .30), (.42, .38), (.78, .27))):
            d.polygon([(W*(mx-.30)+off, H*.82), (W*(mx+.30)+off, H*.82), (W*mx+off, H*(.82-mh))],
                      fill=mtn + (170,))
            d.polygon([(W*(mx-.055)+off, H*(.82-mh+.075)), (W*(mx+.055)+off, H*(.82-mh+.075)),
                       (W*mx+off, H*(.82-mh))], fill=(255, 255, 255, 200))
        hill = mix(ground, (47, 140, 80), .65) if water else ground
        off2 = -cam_ox * W * .55
        if not bridge_comp:
            d.ellipse([-W*.30+off2, H*.60, W*.48+off2, H*1.04], fill=mix(hill, (0,0,0), .30) + (255,))
            d.ellipse([W*.52+off2, H*.58, W*1.34+off2, H*1.04], fill=mix(hill, (0,0,0), .18) + (255,))
        if bridge_comp:
            pass  # latar jembatan sudah digambar di atas
        elif water:
            d.rectangle([0, H*.82, W, H], fill=(38, 116, 186, 255))
            for i in range(26):  # kilau gelombang bergerak
                rng2 = random.Random(i * 31)
                wx = (rng2.uniform(0, 1) + lt * .015 * (1 + i % 3)) % 1.1 * W - W*.05
                wy = H * (0.835 + 0.15 * rng2.uniform(0, 1))
                wl = W * rng2.uniform(.03, .09)
                d.line([wx, wy, wx+wl, wy], fill=(190, 230, 255, 130), width=max(1, W//360))
            d.polygon([(W*.085, H*.82), (W*.165, H*.82), (W*.20, H), (W*.04, H)],
                      fill=mix((38,116,186),(255,224,102),.28)+(255,))  # pantulan matahari
        else:
            d.rectangle([0, H*.82, W, H], fill=ground + (255,))
            for i in range(7):  # garis tanah memberi kedalaman
                yy = H * (0.845 + i * 0.022)
                d.line([0, yy, W, yy], fill=mix(ground, (0,0,0), .10 + i*.02) + (120,),
                       width=max(1, W//480))
            d.polygon([(W*.42 - cam_ox*W*.8, H), (W*.58 - cam_ox*W*.8, H),
                       (W*.525 - cam_ox*W*.45, H*.82), (W*.475 - cam_ox*W*.45, H*.82)],
                      fill=(231, 200, 115, 255))
    lines = dialogue_lines(scene, dur, audio_dur)
    line = active_line(lines, lt)
    speaker = (line or {}).get('speaker', '').lower()
    ordered = sorted(scene.get('objects') or [], key=lambda o: o.get('z', 0))
    overlay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for obj in ordered:  # pass 1: bayangan kontak, riak, pantulan, pendar
        draw_obj(od, img, obj, lt, W, H, assets, cam, water=water, phase='shadow', comp=scene.get('composition'))
    img = Image.alpha_composite(img, overlay)
    d = ImageDraw.Draw(img, 'RGBA')
    for obj in ordered:  # pass 2: badan objek
        speaking = bool(line) and speaker and str(obj.get('name', '')).lower() == speaker
        draw_obj(d, img, obj, lt, W, H, assets, cam, speaking=speaking, water=water, comp=scene.get('composition'))
    if not space and not water and scene.get('composition') != 'bridge':
        # rumput depan (parallax tercepat) + bunga kecil
        rng = random.Random(99)
        for i in range(46):
            gx = (rng.uniform(-.05, 1.05) - cam_ox * 1.25) % 1.1 * W - W*.05
            gh = H * rng.uniform(.018, .045)
            bend = math.sin(lt * 2.4 + i) * W * .006
            d.line([gx, H, gx + bend, H - gh], fill=mix(ground, (0,0,0), .35) + (255,),
                   width=max(2, W//300))
            if i % 9 == 0:
                d.ellipse([gx+bend-5, H-gh-10, gx+bend+5, H-gh], fill=(255, 150, 190, 255))
    # vignette sinematik
    vkey = ('vig', W, H)
    if vkey not in bg_cache:
        vig = Image.new('L', (W, H), 0)
        ImageDraw.Draw(vig).ellipse([-W*.35, -H*.28, W*1.35, H*1.28], fill=255)
        bg_cache[vkey] = vig.filter(ImageFilter.GaussianBlur(W * .09))
    vig = bg_cache[vkey]
    black = Image.new('RGBA', (W, H), (0, 0, 0, 110))
    img = Image.composite(img, Image.alpha_composite(img, black), vig)
    d = ImageDraw.Draw(img, 'RGBA')
    title = (scene.get('title') or proj.get('title') or '').strip()
    if title:
        f = font(int(W * .052))
        d.text((W/2, H*.075), title, font=f, fill=(255, 255, 255), anchor='mm',
               stroke_width=max(2, W//220), stroke_fill=(122, 90, 0))
    if line:
        label = f"{line['speaker']}: {line['text']}" if line['speaker'] else line['text']
        # subtitle muncul halus (fade/slide kecil) mengikuti timing dialog
        appear = ease((lt - line['start']) / .22)
        f = font(int(W * .034)); wrapped = wrap(d, label, f, W); lh = int(W * .045)
        box_h = lh * len(wrapped) + int(H * .025)
        slide = (1 - appear) * H * .012
        rrect(d, [W*.06, H*.965-box_h+slide, W*.94, H*.965+slide],
                            radius=int(W*.03), fill=(0, 0, 0, int(205*appear)),
                            outline=(212, 175, 55, int(255*appear)), width=max(2, W//300))
        for i, ln in enumerate(wrapped):
            d.text((W/2, H*.965-box_h+lh*(i+.62)+slide), ln, font=f,
                   fill=(255, 255, 255, int(255*appear)), anchor='mm')
    fade = 0
    if lt < .35: fade = 1 - lt/.35
    elif dur - lt < .35: fade = 1 - (dur - lt)/.35
    if fade > 0:
        img = Image.alpha_composite(img, Image.new('RGBA', (W, H), (0, 0, 0, int(255*clamp(fade)))))
    return img.convert('RGB')

def frame_variance(frame):
    small = frame.resize((48, 48)).convert('L')
    px = list(small.getdata()); mean = sum(px) / len(px)
    return sum((v - mean) ** 2 for v in px) / len(px)

# ---------- audio ----------
def scene_audio_file(asset, tmp):
    src = asset.get('url') or asset.get('dataUrl')
    if not src: return None
    ext = os.path.splitext(asset.get('name', 'audio.mp3'))[1] or '.mp3'
    path = os.path.join(tmp, 'audio-' + asset['id'] + ext)
    try:
        raw = base64.b64decode(src.split(',', 1)[1]) if src.startswith('data:') \
            else urllib.request.urlopen(src, timeout=30).read()
        open(path, 'wb').write(raw); return path
    except Exception as e:
        print('audio gagal:', asset.get('name'), e, file=sys.stderr); return None

def audio_duration(path):
    try:
        out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                              '-of', 'csv=p=0', path], capture_output=True, text=True, timeout=30)
        return float(out.stdout.strip())
    except Exception:
        return None


def tts_audio_file(scene, tmp, idx):
    """TTS server (espeak-ng/espeak) bila tersedia di runner.

    Suara browser pengguna tidak bisa diekspor; ini suara server yang
    berbeda. Bila espeak tidak terpasang, kembalikan None + peringatan
    jujur, dan pengguna memakai fallback upload audio.
    """
    tts = scene.get('tts') or {}
    if not tts.get('enabled'):
        return None
    lines = dialogue_lines(scene, float(scene.get('duration') or 6))
    text = ' '.join(ln['text'] for ln in lines).strip()
    if not text:
        return None
    exe = shutil.which('espeak-ng') or shutil.which('espeak')
    if not exe:
        print('TTS server dilewati: espeak-ng tidak terpasang di runner. '
              'Tambahkan espeak-ng ke workflow, atau upload audio sendiri.',
              file=sys.stderr)
        return None
    rate = int(175 * float(tts.get('rate') or 1))
    pitch = int(50 * float(tts.get('pitch') or 1))
    path = os.path.join(tmp, f'tts{idx}.wav')
    r = subprocess.run([exe, '-v', 'id', '-s', str(rate), '-p', str(pitch),
                        '-w', path, text], capture_output=True)
    if r.returncode or not os.path.exists(path):
        print('TTS server gagal:', r.stderr.decode(errors='ignore')[:200], file=sys.stderr)
        return None
    print(f'TTS server adegan {idx+1}: {text[:60]}...', flush=True)
    return path

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--project', required=True)
    ap.add_argument('--output', default='render.mp4'); ap.add_argument('--fps', type=int, default=FPS_LOCK)
    a = ap.parse_args()
    if a.fps != FPS_LOCK:
        print(f'FPS {a.fps} ditolak: lock {FPS_LOCK} fps (ditetapkan Yusup).', flush=True)
        a.fps = FPS_LOCK
    proj = json.load(open(a.project, encoding='utf-8'))
    if proj.get('renderMode') == 'threejs':
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        sys.argv = [sys.argv[0], '--project', a.project, '--output', a.output, '--fps', str(a.fps)]
        import render_threejs, traceback
        try: render_threejs.main()
        except Exception:
            tb = traceback.format_exc(); print(tb, flush=True)
            print('::error::' + tb.replace('%', '%25').replace(chr(10), '%0A')[-1500:], flush=True); raise
        return
    if proj.get('film') == 'jembatan-buaya-test':
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import jembatan_buaya_test
        jembatan_buaya_test.render_film(proj, a.output, a.fps)
        print('Selesai:', a.output); return
    if proj.get('film') == 'raka-pematang-parallel':
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import raka_pematang_parallel
        raka_pematang_parallel.render_film(proj, a.output, a.fps)
        print('Selesai:', a.output); return
    if proj.get('film') == 'raka-mancing-parallel':
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import raka_mancing_parallel
        raka_mancing_parallel.render_film(proj, a.output, a.fps)
        print('Selesai:', a.output); return
    if proj.get('film') == 'modal-goceng':
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import modal_goceng
        assets = {x['id']: x for x in proj.get('assets') or []}
        with tempfile.TemporaryDirectory() as tmp:
            audio = scene_audio_file(assets['film-audio'], tmp)
            modal_goceng.render_film(proj, a.output, a.fps, audio)
        print('Selesai:', a.output); return
    scenes = proj.get('scenes') or []
    if not scenes: sys.exit('Project JSON tidak punya scenes.')
    fmt = proj.get('format', '9:16')
    W, H = {'9:16': (720, 1280), '16:9': (1280, 720), '1:1': (960, 960)}.get(fmt, (720, 1280))
    ss = float(proj.get('supersample', 1.5))
    ss = max(1.0, min(3.0, ss))
    RW, RH = int(W * ss), int(H * ss)
    assets = {x['id']: x for x in proj.get('assets') or []}
    with tempfile.TemporaryDirectory() as tmp:
        # durasi efektif per adegan mengikuti audio bila diminta
        plan = []
        for sc in scenes:
            dur = float(sc.get('duration') or 6)
            asset = assets.get(sc.get('audioAssetId'))
            src = scene_audio_file(asset, tmp) if asset else None
            if not src:
                src = tts_audio_file(sc, tmp, len(plan))
            adur = audio_duration(src) if src else None
            if src and sc.get('followAudio', True) and adur:
                dur = max(dur, adur + 0.4) if sc.get('durationLocked') else adur + 0.4
            plan.append((sc, dur, src, adur))
        total = sum(d for _, d, _, _ in plan)
        print(f'Render Mode 3 detail {proj.get("title")} {W}x{H} supersample {ss}x '
              f'{total:.1f} dtk {len(scenes)} adegan {a.fps} fps', flush=True)
        segs = []
        for i, (sc, dur, src, adur) in enumerate(plan):
            seg = os.path.join(tmp, f'seg{i}.wav')
            if src:  # audio sekali jalan (tidak di-loop), sisa diisi hening
                cmd = ['ffmpeg', '-y', '-i', src, '-af', 'apad', '-t', str(dur),
                       '-ar', '44100', '-ac', '2', seg]
            else:
                cmd = ['ffmpeg', '-y', '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo',
                       '-t', str(dur), seg]
            subprocess.run(cmd, check=True, capture_output=True); segs.append(seg)
        lst = os.path.join(tmp, 'list.txt')
        open(lst, 'w').write(''.join(f"file '{s}'\n" for s in segs))
        track = os.path.join(tmp, 'track.wav')
        subprocess.run(['ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', lst,
                        '-c', 'copy', track], check=True, capture_output=True)
        ff = subprocess.Popen(['ffmpeg', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                               '-s', f'{W}x{H}', '-r', str(a.fps), '-i', '-', '-i', track,
                               '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '19',
                               '-preset', 'veryfast', '-c:a', 'aac', '-b:a', '128k',
                               '-shortest', a.output], stdin=subprocess.PIPE)
        bg_cache = {}; done = 0; total_frames = int(round(total * a.fps))
        checked = 0
        for sc, dur, src, adur in plan:
            frames = int(round(dur * a.fps))
            for fi in range(frames):
                frame = render_frame(proj, sc, fi / a.fps, RW, RH, assets, bg_cache,
                                     dur=dur, audio_dur=adur)
                if ss != 1:
                    frame = frame.resize((W, H), Image.LANCZOS)
                frame = frame.convert('RGB')
                raw = frame.tobytes()
                if frame.size != (W, H) or len(raw) != W * H * 3:
                    raise ValueError(f'Frame RGB24 tidak valid: size={frame.size} '
                                     f'bytes={len(raw)} expected={W*H*3}')
                # validasi isi: frame tengah adegan tidak boleh hitam/rusak
                if fi == frames // 2:
                    var = frame_variance(frame); checked += 1
                    if var < 25:
                        raise ValueError(f'Frame adegan "{sc.get("name")}" tampak kosong/rusak var={var:.1f}')
                ff.stdin.write(raw); done += 1
                if done % 240 == 0:
                    print(f'  progres {done}/{total_frames} frame', flush=True)
        ff.stdin.close(); ff.wait()
        if ff.returncode: sys.exit('ffmpeg gagal')
        print(f'Validasi frame: {checked} adegan OK', flush=True)
    print('Selesai:', a.output)

if __name__ == '__main__': main()
