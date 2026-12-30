#!/usr/bin/env python3
"""Film test Jembatan Buaya 30 detik — Mode 3 prosedural, aksi per shot.

Standar: Animation Continuity Director (single-shot, continuity anchor,
spatial lock, causal chain, explicit transition). Setiap shot MEMPERAGAKAN
aksi prompt, bukan animasi jalan generik:
 S01 Yusup mengangkat papan kayu di tepi sungai.
 S02 Buaya muncul dan menggigit tali jembatan.
 S03 Oyen melempar ikan mainan ke kiri, buaya berenang mengikuti.
 S04 Yusup + Warga memasang papan terakhir.
 S05 Anak-anak menyeberangi jembatan sambil melambai.
Lock 24 fps, 720x1280.
"""
import math, os, random, struct, subprocess, tempfile, wave
from PIL import Image, ImageDraw, ImageFont

W, H, SS = 720, 1280, 1.5
SHOT = 6.0
TOTAL = 30.0

def clamp(v, a=0.0, b=1.0): return max(a, min(b, v))
def ease(u): u = clamp(u); return u * u * (3 - 2 * u)
def lerp(a, b, u): return a + (b - a) * u
def seg(t, a, b): return ease((t - a) / max(.001, b - a))

def font(size, bold=True):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        if os.path.exists(p):
            return ImageFont.truetype(p, max(8, int(size * SS)))
    return ImageFont.load_default()

class D:
    """Draw wrapper: koordinat dunia 720x1280 + kamera (scale, ox, oy)."""
    def __init__(self, img, cam=(1.0, 0.0, 0.0)):
        self.d = ImageDraw.Draw(img, 'RGBA'); self.cam = cam
    def pt(self, x, y):
        s, ox, oy = self.cam
        return ((x * s + ox) * SS, (y * s + oy) * SS)
    def box(self, b):
        x0, y0 = self.pt(b[0], b[1]); x1, y1 = self.pt(b[2], b[3])
        return [x0, y0, x1, y1]
    def wdt(self, w): return max(1, int(w * self.cam[0] * SS))
    def ellipse(self, b, **kw): self.d.ellipse(self.box(b), **kw)
    def rect(self, b, **kw): self.d.rectangle(self.box(b), **kw)
    def rrect(self, b, r=10, **kw):
        self.d.rounded_rectangle(self.box(b), radius=r * self.cam[0] * SS, **kw)
    def line(self, pts, fill, width=3):
        self.d.line([self.pt(x, y) for x, y in pts], fill=fill,
                    width=self.wdt(width), joint='curve')
    def poly(self, pts, **kw):
        self.d.polygon([self.pt(x, y) for x, y in pts], **kw)
    def arc(self, b, a0, a1, **kw):
        kw['width'] = self.wdt(kw.get('width', 3)); self.d.arc(self.box(b), a0, a1, **kw)
    def pieslice(self, b, a0, a1, **kw): self.d.pieslice(self.box(b), a0, a1, **kw)
    def text(self, xy, s, size=24, fill=(255, 255, 255), anchor='mm', bold=True):
        self.d.text(self.pt(*xy), s, font=font(size * self.cam[0], bold),
                    fill=fill, anchor=anchor)

SKY_TOP, SKY_BOT = (96, 165, 250), (191, 231, 255)
GRASS, GRASS_D = (88, 164, 71), (62, 128, 52)
WATER, WATER_D = (56, 189, 248), (2, 132, 199)
WOOD, WOOD_D = (180, 83, 9), (146, 64, 14)
GOLD = (212, 175, 55)
SKIN = (255, 205, 160)

# ---------- karakter ----------
def person(d, x, feet, h, outfit, hair='none', arm_l=15, arm_r=-15,
           leg=0.0, lean=0.0, expr='happy', phase=0.0, t=0.0, suit=False):
    """arm angle: derajat dari arah bawah; 180 = tangan ke atas."""
    bob = math.sin(t * 2.2 + phase) * 2
    hip_y = feet - .46 * h + bob
    sh_y = feet - .76 * h + bob
    sh_x = x + lean * h
    head_c = (sh_x + lean * .3 * h, feet - .90 * h + bob)
    hr = .115 * h
    # bayangan kontak
    d.ellipse([x - .22*h, feet - 6, x + .22*h, feet + 8], fill=(0, 0, 0, 55))
    # kaki
    for sgn, ph in ((-1, leg), (1, -leg)):
        fx = x + sgn * .11 * h + ph * .16 * h
        fy = feet - abs(ph) * .05 * h
        d.line([(x + sgn*.07*h, hip_y), (fx, fy)], fill=(55, 65, 81), width=.085*h)
        d.ellipse([fx - .07*h, fy - .03*h, fx + .09*h, fy + .015*h], fill=(17, 24, 39))
    # lengan belakang (kiri)
    for ang, col in ((arm_l, outfit),):
        a = math.radians(ang)
        hx = sh_x - .16*h + math.sin(a) * .34*h * -1
        hy = sh_y + math.cos(a) * .34*h
        d.line([(sh_x - .15*h, sh_y + 4), (hx, hy)], fill=col, width=.075*h)
        d.ellipse([hx - .045*h, hy - .045*h, hx + .045*h, hy + .045*h], fill=SKIN)
    # badan
    d.poly([(x - .17*h, hip_y + 6), (x + .17*h, hip_y + 6),
            (sh_x + .19*h, sh_y), (sh_x - .19*h, sh_y)], fill=outfit)
    if suit:
        d.poly([(sh_x - .09*h, sh_y), (sh_x + .09*h, sh_y), (sh_x, hip_y - .12*h)],
               fill=(248, 250, 252))
        d.poly([(sh_x - .03*h, sh_y + 4), (sh_x + .03*h, sh_y + 4),
                (sh_x + .02*h, sh_y + .20*h), (sh_x - .02*h, sh_y + .20*h)],
               fill=(156, 163, 175))
    # lengan depan (kanan)
    a = math.radians(arm_r)
    hx = sh_x + .16*h + math.sin(a) * .34*h
    hy = sh_y + math.cos(a) * .34*h
    d.line([(sh_x + .15*h, sh_y + 4), (hx, hy)], fill=outfit, width=.075*h)
    d.ellipse([hx - .045*h, hy - .045*h, hx + .045*h, hy + .045*h], fill=SKIN)
    # kepala
    cx, cy = head_c
    d.ellipse([cx - hr, cy - hr, cx + hr, cy + hr], fill=SKIN)
    if hair == 'cap':
        d.pieslice([cx - hr, cy - hr - 4, cx + hr, cy + hr*.4], 180, 360, fill=GOLD)
        d.rect([cx + hr*.2, cy - hr*.55, cx + hr*1.5, cy - hr*.3], fill=GOLD)
    elif hair == 'bow':
        d.pieslice([cx - hr, cy - hr - 3, cx + hr, cy + hr*.2], 180, 360, fill=(60, 35, 15))
        for sgn in (-1, 1):
            d.poly([(cx, cy - hr*.95), (cx + sgn*hr*.85, cy - hr*1.35),
                    (cx + sgn*hr*.85, cy - hr*.55)], fill=(236, 72, 153))
    else:  # rambut hitam rapi (Yusup)
        d.pieslice([cx - hr, cy - hr - 3, cx + hr, cy + hr*.25], 180, 360, fill=(25, 20, 16))
    # wajah
    blink = ((t + phase) % 3.4) < .12
    for sgn in (-1, 1):
        ex = cx + sgn * hr * .38
        if blink:
            d.line([(ex - 4, cy), (ex + 4, cy)], fill=(20, 16, 12), width=3)
        else:
            r = hr * (.14 if expr == 'wow' else .11)
            d.ellipse([ex - r, cy - r, ex + r, cy + r], fill=(20, 16, 12))
    if expr == 'wow':
        d.ellipse([cx - hr*.2, cy + hr*.35, cx + hr*.2, cy + hr*.75], fill=(120, 40, 40))
    else:
        d.arc([cx - hr*.42, cy + hr*.1, cx + hr*.42, cy + hr*.75], 15, 165,
              fill=(120, 60, 20), width=4)
    for sgn in (-1, 1):
        d.ellipse([cx + sgn*hr*.62 - 7, cy + hr*.28, cx + sgn*hr*.62 + 7, cy + hr*.52],
                  fill=(244, 114, 182, 110))
    return (hx, hy)

def cat(d, x, feet, h, arm_r=-15, expr='happy', t=0.0, jump=0.0):
    feet -= jump
    bob = math.sin(t * 3) * 2
    d.ellipse([x - .26*h, feet + jump - 5, x + .26*h, feet + jump + 7], fill=(0, 0, 0, 55))
    # ekor
    sway = math.sin(t * 4) * .12 * h
    d.line([(x - .2*h, feet - .3*h), (x - .42*h, feet - .45*h + sway),
            (x - .38*h, feet - .72*h + sway)], fill=(245, 158, 11), width=.07*h)
    # kaki
    for sgn in (-1, 1):
        d.line([(x + sgn*.1*h, feet - .3*h), (x + sgn*.13*h, feet)],
               fill=(245, 158, 11), width=.09*h)
        d.ellipse([x + sgn*.13*h - .07*h, feet - .035*h, x + sgn*.13*h + .08*h, feet],
                  fill=(60, 40, 20))
    # badan baju merah
    d.ellipse([x - .24*h, feet - .68*h + bob, x + .24*h, feet - .18*h + bob],
              fill=(220, 38, 38))
    d.ellipse([x - .13*h, feet - .55*h + bob, x + .13*h, feet - .22*h + bob],
              fill=(255, 251, 235))
    # lengan kiri
    d.line([(x - .2*h, feet - .58*h + bob), (x - .34*h, feet - .3*h + bob)],
           fill=(245, 158, 11), width=.075*h)
    # lengan kanan (melempar)
    a = math.radians(arm_r)
    sx, sy = x + .2*h, feet - .58*h + bob
    hx, hy = sx + math.sin(a) * .34*h, sy + math.cos(a) * .34*h
    d.line([(sx, sy), (hx, hy)], fill=(245, 158, 11), width=.075*h)
    d.ellipse([hx - .05*h, hy - .05*h, hx + .05*h, hy + .05*h], fill=(255, 251, 235))
    # kepala
    cx, cy, hr = x, feet - .82*h + bob, .21*h
    for sgn in (-1, 1):
        d.poly([(cx + sgn*hr*.75, cy - hr*.55), (cx + sgn*hr*1.05, cy - hr*1.45),
                (cx + sgn*hr*.1, cy - hr*.9)], fill=(245, 158, 11))
        d.poly([(cx + sgn*hr*.62, cy - hr*.68), (cx + sgn*hr*.85, cy - hr*1.2),
                (cx + sgn*hr*.28, cy - hr*.88)], fill=(249, 168, 212))
    d.ellipse([cx - hr, cy - hr, cx + hr, cy + hr], fill=(245, 158, 11))
    d.ellipse([cx - hr*.55, cy + hr*.05, cx + hr*.55, cy + hr*.85], fill=(255, 251, 235))
    for sgn in (-1, 1):
        ex = cx + sgn * hr * .4
        r = hr * (.15 if expr == 'wow' else .12)
        d.ellipse([ex - r, cy - hr*.35 - r, ex + r, cy - hr*.35 + r], fill=(20, 16, 12))
        for i in range(3):
            wy = cy + hr * (.25 + i * .16)
            d.line([(cx + sgn*hr*.45, wy), (cx + sgn*hr*1.25, wy - 4 + i*4)],
                   fill=(255, 255, 255), width=2.5)
    d.poly([(cx - 6, cy + hr*.18), (cx + 6, cy + hr*.18), (cx, cy + hr*.38)],
           fill=(236, 72, 153))
    if expr == 'wow':
        d.ellipse([cx - 8, cy + hr*.45, cx + 8, cy + hr*.75], fill=(120, 40, 40))
    else:
        d.arc([cx - hr*.35, cy + hr*.25, cx + hr*.35, cy + hr*.8], 15, 165,
              fill=(120, 60, 20), width=3.5)
    return (hx, hy)

def crocodile(d, x, y, s=1.0, direction=1, jaw=0.0, t=0.0):
    """Buaya di permukaan air. x,y = tengah badan; jaw 0..1 terbuka."""
    bob = math.sin(t * 2.4) * 3
    y += bob
    L, Hh = 230 * s, 52 * s
    # riak
    for i, rr in enumerate((.62, .8)):
        d.arc([x - L*rr, y + 6 + i*10, x + L*rr, y + 34 + i*12], 15, 165,
              fill=(224, 242, 254, 170), width=3.5)
    # ekor bergelombang
    wag = math.sin(t * 5) * 10 * s
    tx = x - direction * L * .48
    d.poly([(tx, y - Hh*.25), (tx - direction*L*.42, y + wag),
            (tx, y + Hh*.35)], fill=(21, 128, 61))
    # badan
    d.ellipse([x - L/2, y - Hh/2, x + L/2, y + Hh/2], fill=(22, 163, 74))
    d.ellipse([x - L/2, y + Hh*.08, x + L/2, y + Hh/2], fill=(21, 128, 61))
    # sisik punggung
    for i in range(7):
        bx = x - L*.38 + i * L*.115
        d.poly([(bx - 11*s, y - Hh*.42), (bx + 11*s, y - Hh*.42),
                (bx, y - Hh*.78)], fill=(20, 83, 45))
    # kepala + moncong
    hx = x + direction * L * .5
    snout = 95 * s
    jaw_a = jaw * .5  # radian bukaan rahang bawah
    # rahang atas
    d.poly([(hx - direction*18*s, y - Hh*.55),
            (hx + direction*snout, y - Hh*.28 - jaw*16*s),
            (hx + direction*snout, y - Hh*.02 - jaw*10*s),
            (hx - direction*18*s, y + Hh*.05)], fill=(22, 163, 74))
    # rahang bawah berputar
    jx = hx + direction * snout * math.cos(jaw_a)
    jy = y + Hh*.18 + snout * math.sin(jaw_a) * .9
    d.poly([(hx - direction*14*s, y + Hh*.02), (jx, jy),
            (jx - direction*8*s, jy + 13*s), (hx - direction*14*s, y + Hh*.34)],
           fill=(21, 128, 61))
    if jaw > .05:  # mulut merah + gigi
        d.poly([(hx, y - Hh*.02 - jaw*8*s),
                (hx + direction*snout*.92, y - Hh*.05 - jaw*10*s),
                (jx - direction*6*s, jy - 2*s)], fill=(185, 28, 28))
    for i in range(5):  # gigi atas
        gx = hx + direction * (18 + i * 16) * s
        gy = y - Hh*.04 - jaw * (8 + i) * s
        d.poly([(gx, gy), (gx + direction*8*s, gy), (gx + direction*4*s, gy + 13*s)],
               fill=(255, 255, 255))
    # mata menonjol
    ex = hx - direction * 6 * s
    d.ellipse([ex - 13*s, y - Hh*.95, ex + 13*s, y - Hh*.45], fill=(22, 163, 74))
    d.ellipse([ex - 8*s, y - Hh*.88, ex + 8*s, y - Hh*.55], fill=(255, 255, 255))
    d.ellipse([ex - 3.5*s, y - Hh*.82, ex + 3.5*s, y - Hh*.6], fill=(17, 24, 39))
    # lubang hidung
    nx = hx + direction * snout * .88
    d.ellipse([nx - 5*s, y - Hh*.42 - jaw*14*s, nx + 5*s, y - Hh*.3 - jaw*14*s],
              fill=(20, 83, 45))
    mouth = (hx + direction * snout * .8, y + jaw * 18 * s)
    return mouth

def plank(d, cx, cy, length=200, angle=0.0, width=26):
    a = math.radians(angle)
    ux, uy = math.cos(a), math.sin(a)
    vx, vy = -uy, ux
    pts = [(cx + ux*length/2*sx + vx*width/2*sy,
            cy + uy*length/2*sx + vy*width/2*sy)
           for sx, sy in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
    d.poly(pts, fill=WOOD, outline=WOOD_D)
    for off in (-.25, .25):
        d.line([(cx - ux*length*.46 + vx*width*off, cy - uy*length*.46 + vy*width*off),
                (cx + ux*length*.46 + vx*width*off, cy + uy*length*.46 + vy*width*off)],
               fill=WOOD_D, width=3)
    for sx in (-.38, .38):
        nx, ny = cx + ux*length*sx, cy + uy*length*sx
        d.ellipse([nx - 4, ny - 4, nx + 4, ny + 4], fill=(75, 85, 99))

def fish_toy(d, x, y, s=1.0, angle=0.0):
    a = math.radians(angle)
    def rot(px, py):
        return (x + (px*math.cos(a) - py*math.sin(a)) * s,
                y + (px*math.sin(a) + py*math.cos(a)) * s)
    d.poly([rot(-34, 0), rot(-58, -20), rot(-58, 20)], fill=(249, 115, 22))
    body = [rot(42*math.cos(th), 22*math.sin(th)) for th in
            [i * math.pi / 10 for i in range(21)]]
    d.poly(body, fill=(251, 146, 60), outline=(194, 65, 12))
    ex, ey = rot(24, -6)
    d.ellipse([ex - 5*s, ey - 5*s, ex + 5*s, ey + 5*s], fill=(17, 24, 39))
    d.arc([x - 30*s, y - 18*s, x + 6*s, y + 18*s], 300, 60, fill=(194, 65, 12), width=3)

def splash(d, x, y, u, s=1.0):
    if u <= 0 or u >= 1: return
    for i in range(9):
        ang = math.radians(200 + i * 17)
        dist = (30 + (i % 3) * 22) * u * s
        px = x + math.cos(ang) * dist
        py = y + math.sin(ang) * dist * .8 + 55 * u * u * s
        r = (7 - u * 4) * s
        d.ellipse([px - r, py - r, px + r, py + r], fill=(224, 242, 254, 220))
    rr = 90 * u * s
    d.arc([x - rr, y - rr*.28, x + rr, y + rr*.28], 10, 170,
          fill=(224, 242, 254, 200), width=4)

# ---------- latar terkunci ----------
DECK_Y = 688
BANK_Y = 712
WATER_Y = 800

def background(d, t, bridge_stage=1, gap=True, wobble=0.0):
    # langit
    for i in range(32):
        u = i / 31
        col = tuple(int(SKY_TOP[j] + (SKY_BOT[j] - SKY_TOP[j]) * u) for j in range(3))
        d.rect([-80, -40 + i * 24, W + 80, -40 + (i + 1) * 24], fill=col)
    # matahari + awan
    d.ellipse([596, 56, 676, 136], fill=(253, 224, 71))
    d.ellipse([584, 44, 688, 148], outline=(253, 224, 71, 90), width=10)
    for cx, cy, s in ((120, 110, 1), (430, 80, .75), (620, 210, .6)):
        cx += math.sin(t * .25 + cx) * 14
        for dx, dy, r in ((-46, 8, 30), (0, -8, 40), (48, 8, 32)):
            d.ellipse([cx + dx*s - r*s, cy + dy*s - r*.62*s,
                       cx + dx*s + r*s, cy + dy*s + r*.62*s], fill=(255, 255, 255, 235))
    # bukit + pohon jauh
    d.ellipse([-220, 430, 300, 760], fill=(134, 199, 120))
    d.ellipse([420, 400, 940, 760], fill=(116, 188, 106))
    for tx, ts in ((52, 1), (668, 1.1), (150, .7), (585, .65)):
        d.rect([tx - 8*ts, 560, tx + 8*ts, 700], fill=(120, 72, 30))
        for dx, dy, r in ((0, 500, 62), (-42, 545, 44), (42, 545, 44)):
            d.ellipse([tx + dx*ts - r*ts, dy - r*ts, tx + dx*ts + r*ts, dy + r*ts],
                      fill=(47, 158, 68))
    # sungai
    d.rect([196, WATER_Y - 60, 524, H + 40], fill=WATER)
    for i in range(14):
        yy = WATER_Y + 26 + i * 34
        off = math.sin(t * 1.6 + i * 1.7) * 16
        d.arc([230 + off + (i % 3) * 70, yy, 330 + off + (i % 3) * 70, yy + 22],
              15, 165, fill=(186, 230, 253, 190), width=4)
    # tepi sungai (bank)
    for x0, x1 in ((-80, 214), (506, W + 80)):
        d.rect([x0, BANK_Y, x1, H + 40], fill=GRASS)
        d.rect([x0, BANK_Y, x1, BANK_Y + 26], fill=GRASS_D)
        d.poly([(x0 if x0 < 0 else x1, BANK_Y), (214 if x0 < 0 else 506, BANK_Y),
                (196 if x0 < 0 else 524, WATER_Y + 60),
                (196 if x0 < 0 else 524, H + 40),
                (x0 if x0 < 0 else x1, H + 40)], fill=(101, 163, 82))
    # rumput + bunga
    rnd = random.Random(7)
    for _ in range(46):
        gx = rnd.choice([rnd.uniform(6, 200), rnd.uniform(520, 714)])
        gy = rnd.uniform(BANK_Y + 40, 1180)
        d.line([(gx, gy), (gx - 5, gy - 16)], fill=GRASS_D, width=3)
        d.line([(gx, gy), (gx + 5, gy - 18)], fill=GRASS_D, width=3)
        if rnd.random() < .3:
            d.ellipse([gx - 5, gy - 26, gx + 5, gy - 16],
                      fill=rnd.choice([(249, 168, 212), (253, 224, 71), (255, 255, 255)]))
    # tiang jembatan ke air
    wob = math.sin(t * 14) * wobble
    for px in (238, 360, 482):
        d.rect([px - 13, DECK_Y, px + 13, 1010], fill=WOOD_D)
        d.arc([px - 44, 986, px + 44, 1022], 15, 165, fill=(186, 230, 253, 200), width=4)
    # dek jembatan (papan-papan), celah papan terakhir di tengah-kanan
    x = 168
    while x < 552:
        pw = 42
        if not (gap and 330 <= x < 414):
            plank(d, x + pw/2, DECK_Y + wob * (1 if 300 < x < 470 else .3),
                  length=pw - 4, angle=0, width=24)
        x += pw
    # balok memanjang + pagar
    d.rect([164, DECK_Y + 12, 556, DECK_Y + 26], fill=WOOD_D)
    if bridge_stage >= 2:
        for px in range(180, 556, 62):
            d.rect([px - 5, DECK_Y - 58, px + 5, DECK_Y - 10], fill=WOOD_D)
        d.line([(168, DECK_Y - 58), (552, DECK_Y - 58)], fill=GOLD, width=7)

def subtitle(img, title, text, shot_no):
    d = D(img)
    # badge emas kiri atas
    d.rrect([22, 22, 158, 66], r=22, fill=(10, 10, 10, 190), outline=GOLD)
    d.text((90, 45), "YZVKZV", size=24, fill=GOLD)
    d.rrect([560, 22, 698, 66], r=22, fill=(10, 10, 10, 165))
    d.text((629, 45), f"Shot {shot_no}/5", size=22, fill=(255, 255, 255))
    if title:
        d.text((363, 121), title, size=40, fill=(0, 0, 0, 90))
        d.text((360, 118), title, size=40, fill=(255, 255, 255))
    # subtitle kecil rendah
    d.rrect([46, 1128, 674, 1216], r=24, fill=(0, 0, 0, 185))
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        if len(cur) + len(w_) > 34 and cur:
            lines.append(cur); cur = w_
        else:
            cur = (cur + " " + w_).strip()
    if cur: lines.append(cur)
    for i, ln in enumerate(lines[:2]):
        d.text((360, 1160 + i * 36 - (len(lines[:2]) - 1) * 18), ln, size=29,
               fill=(255, 255, 255))

# ---------- shot ----------
def frame(t):
    shot = min(4, int(t // SHOT))
    lt = t - shot * SHOT
    img = Image.new('RGB', (int(W * SS), int(H * SS)), SKY_BOT)
    # kamera per shot (spatial lock: layout sama, fokus bergeser halus)
    cams = [(1.03, -11, -30), (1.05, -18, -44), (1.03, -11, -34),
            (1.08, -29, -58), (1.02, -7, -14)]
    cam = cams[shot]
    # push-in halus
    s = cam[0] * (1 + .025 * ease(lt / SHOT))
    d = D(img, (s, cam[1] - (s - cam[0]) * 360, cam[2] - (s - cam[0]) * 640))
    gap = shot < 4
    stage = 2 if shot == 4 else 1
    wobble = 5 * seg(lt, 2.6, 3.0) * (1 - seg(lt, 4.6, 5.6)) if shot == 1 else 0
    background(d, t, bridge_stage=stage, gap=gap, wobble=wobble)

    if shot == 0:
        # S01 Yusup mengangkat papan: jongkok -> angkat ke bahu
        lift = seg(lt, 1.2, 3.6)
        hold = math.sin(lt * 6) * 2 * lift
        plank_cx = lerp(150, 128, lift)
        plank_cy = lerp(BANK_Y - 14, BANK_Y - 292, lift) + hold
        plank_ang = lerp(0, -8, lift)
        # papan cadangan di tanah
        plank(d, 92, BANK_Y - 8, length=150, angle=2, width=20)
        person(d, 128, BANK_Y, 228, (107, 114, 128), suit=True,
               arm_l=lerp(38, 152, lift), arm_r=lerp(-38, -158, lift),
               leg=math.sin(lt * 2) * .06, lean=lerp(.10, -.02, lift),
               expr='happy' if lift > .7 else 'wow', t=t)
        plank(d, plank_cx, plank_cy, length=196, angle=plank_ang, width=27)
        cat(d, 196, BANK_Y, 128, arm_r=-30 - math.sin(lt * 3) * 14, t=t)
        # warga + anak menonton dari tepi kanan (anchor)
        person(d, 632, BANK_Y, 205, (37, 99, 235), hair='cap',
               arm_l=18, arm_r=-140 + math.sin(lt * 5) * 22, t=t, phase=1.3)
        person(d, 556, BANK_Y, 138, (220, 38, 38), hair='bow',
               arm_l=140 + math.sin(lt * 5.4) * 20, arm_r=-18, t=t, phase=2.1)
        crocodile(d, 392, WATER_Y + 46, s=.82, direction=-1, jaw=.08, t=t)
        subtitle(img, "Jembatan Buaya" if lt < 3 else "",
                 "Yusup mengangkat papan kayu untuk jembatan.", 1)

    elif shot == 1:
        # S02 buaya muncul menggigit tali
        rise = seg(lt, .4, 2.2)
        bite = seg(lt, 2.3, 2.75)
        jaw = (seg(lt, 1.7, 2.3) * (1 - bite)) + .12 * bite
        croc_x = lerp(300, 348, rise)
        croc_y = lerp(WATER_Y + 96, WATER_Y + 34, rise)
        # tali dari dek ke mulut buaya
        anchor = (498, DECK_Y + 18)
        mouth_est = (croc_x + 172, croc_y - 2)
        shake = math.sin(lt * 26) * 7 * bite * (1 - seg(lt, 4.8, 5.8))
        mid = ((anchor[0] + mouth_est[0]) / 2 + shake,
               (anchor[1] + mouth_est[1]) / 2 + 16)
        d.line([anchor, mid, mouth_est], fill=(217, 119, 6), width=9)
        for i in range(4):  # serat tali putus setelah gigitan
            fx = mouth_est[0] + math.sin(i * 2.1) * 16 * bite
            fy = mouth_est[1] - 6 + i * 7 * bite
            d.line([mouth_est, (fx + 18 * bite, fy)], fill=(217, 119, 6), width=3)
        crocodile(d, croc_x, croc_y, s=.95, direction=1, jaw=jaw, t=t)
        if bite > 0:
            splash(d, croc_x + 90, WATER_Y + 66, clamp((lt - 2.6) / 1.1), s=.9)
        # reaksi kaget dari tepi (tangan ke atas)
        shock = seg(lt, 2.5, 3.0)
        person(d, 118, BANK_Y, 228, (107, 114, 128), suit=True,
               arm_l=lerp(20, 150, shock), arm_r=lerp(-20, -150, shock),
               expr='wow' if shock > .3 else 'happy', t=t)
        cat(d, 196, BANK_Y, 128, arm_r=lerp(-24, -150, shock),
            expr='wow' if shock > .3 else 'happy', t=t,
            jump=26 * math.sin(clamp((lt - 2.55) / .8) * math.pi) if lt > 2.55 else 0)
        person(d, 632, BANK_Y, 205, (37, 99, 235), hair='cap',
               arm_l=lerp(18, 148, shock), arm_r=lerp(-18, -148, shock),
               expr='wow' if shock > .3 else 'happy', t=t, phase=1.3)
        person(d, 556, BANK_Y, 138, (220, 38, 38), hair='bow',
               arm_l=lerp(20, 145, shock), arm_r=-20,
               expr='wow' if shock > .3 else 'happy', t=t, phase=2.1)
        subtitle(img, "", "Buaya muncul dan menggigit tali jembatan!", 2)

    elif shot == 2:
        # S03 Oyen melempar ikan mainan ke kiri, buaya mengikuti
        throw = seg(lt, 1.0, 1.55)
        arm = lerp(120, -135, throw) if lt < 2.2 else lerp(-135, -30, seg(lt, 2.2, 3.2))
        cat(d, 326, DECK_Y - 12, 132, arm_r=arm, expr='excited' if throw > .5 else 'happy', t=t)
        # ikan: di tangan -> busur ke kiri -> jatuh ke air
        fu = seg(lt, 1.45, 3.1)
        if lt < 1.45:
            a = math.radians(arm)
            fx = 326 + 26 + math.sin(a) * 45
            fy = DECK_Y - 88 + math.cos(a) * 45
            fish_toy(d, fx, fy, s=.85, angle=-20)
        elif fu < 1:
            fx = lerp(300, 240, fu)
            fy = lerp(DECK_Y - 150, WATER_Y + 52, fu) - math.sin(fu * math.pi) * 170
            # lintasan putus-putus
            for i in range(9):
                uu = i / 8
                if uu < fu:
                    px = lerp(300, 240, uu)
                    py = lerp(DECK_Y - 150, WATER_Y + 52, uu) - math.sin(uu * math.pi) * 170
                    d.ellipse([px - 4, py - 4, px + 4, py + 4], fill=(255, 255, 255, 170))
            fish_toy(d, fx, fy, s=.9, angle=lerp(-30, 55, fu))
        else:
            fish_toy(d, 240, WATER_Y + 58 + math.sin(t * 3) * 4, s=.9, angle=8)
            splash(d, 240, WATER_Y + 66, clamp((lt - 3.1) / 1.2), s=1.0)
        # buaya berbalik berenang ke kiri mengikuti ikan
        swim = seg(lt, 2.4, 5.6)
        croc_x = lerp(430, 330, swim)
        crocodile(d, croc_x, WATER_Y + 44, s=.92, direction=-1,
                  jaw=.18 + .1 * math.sin(lt * 4), t=t)
        person(d, 112, BANK_Y, 228, (107, 114, 128), suit=True,
               arm_l=22, arm_r=-128 + math.sin(lt * 4) * 16, t=t)
        person(d, 632, BANK_Y, 205, (37, 99, 235), hair='cap',
               arm_l=18, arm_r=-140 + math.sin(lt * 5) * 22, t=t, phase=1.3)
        person(d, 556, BANK_Y, 138, (220, 38, 38), hair='bow',
               arm_l=140 + math.sin(lt * 5.4) * 20, arm_r=-18, t=t, phase=2.1)
        subtitle(img, "", "Oyen melempar ikan mainan, buaya mengikutinya.", 3)

    elif shot == 3:
        # S04 Yusup + Warga memasang papan terakhir ke celah dek
        place = seg(lt, 1.0, 3.8)
        settle = math.sin(clamp((lt - 3.8) / .9) * math.pi) * 5 if lt > 3.8 else 0
        plank_cx = 372
        plank_cy = lerp(DECK_Y - 128, DECK_Y, place) + settle
        # Yusup di dek kiri celah, Warga di dek kanan celah, sama-sama memegang
        person(d, 272, DECK_Y - 12, 212, (107, 114, 128), suit=True,
               arm_l=18, arm_r=lerp(-96, -52, place),
               lean=lerp(.16, .05, place), t=t)
        person(d, 472, DECK_Y - 12, 198, (37, 99, 235), hair='cap',
               arm_l=lerp(96, 52, place), arm_r=-18,
               lean=lerp(-.16, -.05, place), t=t, phase=1.3)
        plank(d, plank_cx, plank_cy, length=104, angle=lerp(-7, 0, place), width=25)
        if lt > 3.8:  # ketukan palu kecil + bintang selesai
            tap = abs(math.sin((lt - 3.8) * 7))
            d.line([(330, DECK_Y - 66 - tap * 22), (356, DECK_Y - 26)],
                   fill=(120, 72, 30), width=9)
            d.rrect([338, DECK_Y - 92 - tap * 22, 384, DECK_Y - 62 - tap * 22],
                    r=8, fill=(75, 85, 99))
            for i in range(6):
                ang = i * math.pi / 3 + lt
                sx = 372 + math.cos(ang) * 74
                sy = DECK_Y - 44 + math.sin(ang) * 30
                d.poly([(sx, sy - 11), (sx + 4, sy - 3), (sx + 11, sy),
                        (sx + 4, sy + 3), (sx, sy + 11), (sx - 4, sy + 3),
                        (sx - 11, sy), (sx - 4, sy - 3)], fill=(253, 224, 71))
        cat(d, 168, BANK_Y, 124, arm_r=-140 + math.sin(lt * 5) * 20, t=t)
        person(d, 592, BANK_Y, 138, (220, 38, 38), hair='bow',
               arm_l=140 + math.sin(lt * 5.4) * 20, arm_r=-18, t=t, phase=2.1)
        crocodile(d, 272, WATER_Y + 58, s=.8, direction=-1, jaw=.1, t=t)
        fish_toy(d, 214, WATER_Y + 66 + math.sin(t * 3) * 4, s=.8, angle=8)
        subtitle(img, "", "Yusup dan warga memasang papan terakhir.", 4)

    else:
        # S05 anak-anak menyeberang sambil melambai
        cross = seg(lt, .5, 5.2)
        for i, (off, col, hair) in enumerate(((0, (220, 38, 38), 'bow'),
                                              (-58, (22, 163, 74), 'cap'))):
            kx = lerp(196, 528, clamp(cross + off / 900)) + off * (1 - cross * .4)
            kx = max(178, min(548, kx))
            leg = math.sin(lt * 7 + i * 2) * .8
            person(d, kx, DECK_Y - 12, 142, col, hair=hair,
                   arm_l=142 + math.sin(lt * 6 + i) * 26,
                   arm_r=-142 + math.cos(lt * 6 + i) * 26,
                   leg=leg, t=t, phase=i * 1.7)
        person(d, 104, BANK_Y, 228, (107, 114, 128), suit=True,
               arm_l=20, arm_r=-145 + math.sin(lt * 5) * 24, t=t)
        cat(d, 176, BANK_Y, 128, arm_r=-145 + math.sin(lt * 5.6) * 24, t=t,
            jump=abs(math.sin(lt * 4)) * 16)
        person(d, 636, BANK_Y, 205, (37, 99, 235), hair='cap',
               arm_l=145 + math.sin(lt * 5) * 24, arm_r=-20, t=t, phase=1.3)
        crocodile(d, 258, WATER_Y + 62, s=.78, direction=-1, jaw=.08, t=t)
        # confetti perayaan
        rnd = random.Random(11)
        for i in range(36):
            cx = rnd.uniform(60, 660)
            cy = (rnd.uniform(0, 520) + lt * rnd.uniform(46, 84)) % 560 + 120
            col = rnd.choice([(220, 38, 38), (253, 224, 71), (56, 189, 248),
                              (34, 197, 94), (236, 72, 153)])
            d.rect([cx, cy, cx + 11, cy + 6], fill=col)
        subtitle(img, "", "Anak-anak menyeberang sambil melambai. Hore!", 5)
        dd = D(img)
        dd.text((360, 1096), "lynk.id/yzvkzv  •  hangoutwithme.fwh.is",
                size=21, fill=GOLD)
        if lt > 4.2:
            dd.text((360, 1246), "Yusup Supyana (YZVKZV) & Muse", size=20,
                    fill=(255, 255, 255))

    # transisi eksplisit: fade antar-shot 0,35 dtk
    fade = 0.0
    if lt < .35 and shot > 0: fade = 1 - lt / .35
    if lt > SHOT - .35 and shot < 4: fade = (lt - (SHOT - .35)) / .35
    if t < .4: fade = max(fade, 1 - t / .4)
    if t > TOTAL - .5: fade = max(fade, (t - (TOTAL - .5)) / .5)
    if fade > 0:
        black = Image.new('RGB', img.size, (0, 0, 0))
        img = Image.blend(img, black, clamp(fade) * .92)
    return img.resize((W, H), Image.LANCZOS).convert('RGB')

def synth_audio(path):
    sr = 44100
    n = int(TOTAL * sr)
    rnd = random.Random(3)
    chords = [(261.6, 329.6, 392.0), (196.0, 246.9, 392.0),
              (220.0, 261.6, 329.6), (174.6, 220.0, 349.2)]
    melody = [523.3, 587.3, 659.3, 784.0, 659.3, 587.3, 523.3, 440.0]
    frames = bytearray()
    noise = [rnd.uniform(-1, 1) for _ in range(sr)]
    for i in range(n):
        t = i / sr
        chord = chords[int(t // 2) % 4]
        v = sum(math.sin(2 * math.pi * f * t) for f in chord) * .045
        v += sum(math.sin(2 * math.pi * f * 2 * t) for f in chord) * .012
        mt = t % 1.0
        mf = melody[int(t) % len(melody)]
        v += math.sin(2 * math.pi * mf * t) * .05 * math.exp(-mt * 3.2)
        # SFX: gigitan (8,6 dtk), ceburan ikan (15,1), ketukan papan (21,9+), hore (27)
        for ev, dur, amp, kind in ((8.6, .28, .30, 'chomp'), (15.1, .7, .20, 'splash'),
                                   (21.9, .12, .26, 'knock'), (22.35, .12, .26, 'knock'),
                                   (22.8, .12, .26, 'knock'), (26.8, 1.6, .10, 'cheer')):
            u = t - ev
            if 0 <= u < dur:
                env = math.sin(math.pi * u / dur)
                if kind == 'knock':
                    v += math.sin(2 * math.pi * 140 * u) * amp * env
                elif kind == 'cheer':
                    v += math.sin(2 * math.pi * (660 + 220 * math.sin(u * 9)) * u) * amp * env
                else:
                    v += noise[i % sr] * amp * env * (1 - u / dur)
        v = max(-.92, min(.92, v))
        frames += struct.pack('<hh', int(v * 32767), int(v * 32767))
    with wave.open(path, 'wb') as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes(bytes(frames))

def render_film(proj, output, fps=24):
    if fps != 24:
        print(f'FPS {fps} ditolak: lock 24 fps.'); fps = 24
    with tempfile.TemporaryDirectory() as tmp:
        track = os.path.join(tmp, 'track.wav')
        synth_audio(track)
        ff = subprocess.Popen(
            ['ffmpeg', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
             '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-i', track,
             '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '19',
             '-preset', 'veryfast', '-c:a', 'aac', '-b:a', '128k',
             '-movflags', '+faststart', '-shortest', output],
            stdin=subprocess.PIPE)
        total = int(TOTAL * fps)
        for fi in range(total):
            img = frame(fi / fps)
            raw = img.tobytes()
            if img.size != (W, H) or len(raw) != W * H * 3:
                raise ValueError(f'Frame RGB24 tidak valid: {img.size} {len(raw)}')
            ff.stdin.write(raw)
            if (fi + 1) % 240 == 0:
                print(f'  progres {fi + 1}/{total} frame', flush=True)
        ff.stdin.close(); ff.wait()
        if ff.returncode:
            raise SystemExit('ffmpeg gagal')
    print('Selesai:', output)

if __name__ == '__main__':
    import argparse, json
    ap = argparse.ArgumentParser()
    ap.add_argument('--output', default='jembatan-buaya-test.mp4')
    ap.add_argument('--fps', type=int, default=24)
    ap.add_argument('--poster', default='')
    a = ap.parse_args()
    if a.poster:
        frame(3.0).save(a.poster)
    render_film({}, a.output, a.fps)
