#!/usr/bin/env python3
"""Film uji 30 detik: cewek + cowok naik mobil kencang, shot dari pengemudi (cowok).
Renderer prosedural POV (bukti visual screenplay films/mobil-kencang.json).
720x1280, 24 fps. Kredit: Yusup Supyana (YZVKZV) & Muse."""
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W,H,FPS,DUR=720,1280,24,30
OUT=sys.argv[1] if len(sys.argv)>1 else 'mobil-kencang-pov-30detik.mp4'
def font(sz,bold=True):
    for p in ['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf']:
        try: return ImageFont.truetype(p,sz)
        except Exception: pass
    return ImageFont.load_default()
F_TITLE,F_SUB,F_SMALL=font(44),font(27),font(22)
BEATS=[(0,'Mobil Kencang','Cowok menyetir, cewek di sampingnya.'),
(6,'Gas!','Jalan lurus, kecepatan naik.'),
(12,'Tikungan!','Pegangan ya, tikungan di depan!'),
(18,'Seru!','Rambut cewek tertiup angin.'),
(24,'Kencang tapi Aman','Sampai tujuan dengan selamat.')]

def lerp(a,b,t): return a+(b-a)*t
def speed(t): return 70+70*min(1,t/14) if t<24 else 140-45*(t-24)/6

def frame(t):
    img=Image.new('RGB',(W,H),(135,206,235)); d=ImageDraw.Draw(img,'RGBA')
    # langit gradien + matahari
    for y in range(0,560,4):
        c=(int(lerp(70,190,y/560)),int(lerp(150,225,y/560)),235); d.rectangle([0,y,W,y+4],fill=c)
    d.ellipse([560,60,670,170],fill=(255,215,64))
    # gunung + bukit bergeser (parallax)
    off=(t*18)%240
    for i in range(-1,5):
        x=i*240-off; d.polygon([(x,560),(x+130,330),(x+260,560)],fill=(74,140,90))
        d.polygon([(x+95,395),(x+130,330),(x+165,395)],fill=(240,248,255))
    d.rectangle([0,540,W,900],fill=(74,170,80))
    # jalan perspektif, belok halus di detik 12-18
    curve=90*math.sin(max(0,min(1,(t-12)/6))*math.pi) if 12<=t<=18 else 0
    vx=360+curve; vy=560
    d.polygon([(vx-28,vy),(vx+28,vy),(760,980),(-40,980)],fill=(55,60,68))
    d.line([(vx-28,vy),(-40,980)],fill=(255,255,255),width=7)
    d.line([(vx+28,vy),(760,980)],fill=(255,255,255),width=7)
    # marka jalan meluncur cepat
    phase=(t*speed(t)/9)%1
    for i in range(9):
        p=((i+phase)/9)**2.2; y=vy+p*420; w=3+p*22; h=6+p*54; x=vx+(360-vx)*p
        d.rectangle([x-w/2,y,x+w/2,y+h],fill=(255,220,80))
    # pohon/tiang melesat di sisi jalan
    for side in(-1,1):
        for i in range(7):
            p=((i+(t*speed(t)/55)%1)/7)**2
            y=vy+p*430; x=vx+side*(70+p*430); s=8+p*95
            d.rectangle([x-3,y-s,x+3,y],fill=(110,72,40))
            d.ellipse([x-s*.55,y-s*1.7,x+s*.55,y-s*.55],fill=(34,140,60))
    # garis kecepatan
    if speed(t)>105:
        for i in range(14):
            y=180+((i*83+t*900)%620); x=(i*197)%W; ln=50+speed(t)*.5
            d.line([(x,y),(x+ln,y)],fill=(255,255,255,110),width=4)
    # rangka kaca depan / pilar A
    d.polygon([(0,0),(42,0),(78,900),(0,980)],fill=(24,24,32))
    d.polygon([(W,0),(678,0),(642,900),(W,980)],fill=(24,24,32))
    d.rectangle([0,0,W,54],fill=(24,24,32))
    # spion tengah
    d.rounded_rectangle([275,66,445,132],18,fill=(20,20,28),outline=(212,175,55),width=4)
    d.rounded_rectangle([287,76,433,122],12,fill=(165,215,240))
    d.ellipse([330,84,360,114],fill=(255,205,170)); d.ellipse([368,84,398,114],fill=(255,190,160))
    # dashboard
    d.polygon([(0,900),(W,900),(W,H),(0,H)],fill=(28,28,38))
    d.rectangle([0,900,W,928],fill=(212,175,55))
    # speedometer
    cx,cy,r=438,1085,82
    d.ellipse([cx-r,cy-r,cx+r,cy+r],fill=(12,12,18),outline=(212,175,55),width=5)
    for v in range(0,181,30):
        a=math.radians(210-v/180*240)
        d.line([(cx+math.cos(a)*(r-18),cy-math.sin(a)*(r-18)),(cx+math.cos(a)*(r-6),cy-math.sin(a)*(r-6))],fill=(255,255,255),width=3)
    a=math.radians(210-speed(t)/180*240)
    d.line([(cx,cy),(cx+math.cos(a)*(r-24),cy-math.sin(a)*(r-24))],fill=(239,68,68),width=7)
    d.ellipse([cx-10,cy-10,cx+10,cy+10],fill=(212,175,55))
    txt=f'{int(speed(t))} km/j'; tw=d.textlength(txt,font=F_SMALL)
    d.text((cx-tw/2,cy+38),txt,font=F_SMALL,fill=(255,255,255))
    # setir (kiri, pengemudi cowok) berputar saat tikungan
    sx,sy,sr=205,1095,128; ang=math.radians(curve*.55)+math.sin(t*2)*.03
    d.ellipse([sx-sr,sy-sr,sx+sr,sy+sr],outline=(10,10,14),width=30)
    d.ellipse([sx-sr,sy-sr,sx+sr,sy+sr],outline=(70,70,85),width=6)
    for da in(0,120,240):
        aa=ang+math.radians(da)
        d.line([(sx,sy),(sx+math.cos(aa)*sr,sy+math.sin(aa)*sr)],fill=(35,35,48),width=22)
    d.ellipse([sx-38,sy-38,sx+38,sy+38],fill=(212,175,55))
    # tangan cowok memegang setir + lengan
    for da in(205,335):
        aa=ang+math.radians(da); hx,hy=sx+math.cos(aa)*sr,sy+math.sin(aa)*sr
        d.line([(hx,hy+150),(hx,hy)],fill=(37,99,235),width=44)
        d.ellipse([hx-30,hy-30,hx+30,hy+30],fill=(255,205,170),outline=(190,130,90),width=3)
    # bahu + kepala cowok (foreground kiri, shot dari pengemudi)
    bob=math.sin(t*7)*3
    d.ellipse([-190,1010+bob,120,1280],fill=(37,99,235))
    d.ellipse([-60,690+bob,150,900+bob],fill=(255,205,170))
    d.pieslice([-60,660+bob,150,850+bob],180,360,fill=(17,17,17))
    d.ellipse([105,775+bob,140,825+bob],fill=(255,190,150))  # telinga
    # kursi + cewek penumpang kanan, rambut tertiup angin
    d.rounded_rectangle([455,700,720,1080],45,fill=(55,55,72))
    gx,gy=575,760+math.sin(t*7+1)*4
    wind=math.sin(t*9)*10
    for i in range(6):  # rambut panjang melambai ke belakang
        yy=gy-70+i*34
        d.line([(gx+35,yy),(gx+120+wind,yy+18),(gx+150+wind*1.4,yy+55)],fill=(124,45,18),width=26)
    d.ellipse([gx-78,gy-95,gx+78,gy+85],fill=(255,205,180))
    d.pieslice([gx-82,gy-125,gx+82,gy+35],180,360,fill=(124,45,18))
    # wajah cewek: mata, senyum lebar / kaget di tikungan
    surprised=12<=t<15
    for ex in(gx-34,gx+34):
        d.ellipse([ex-13,gy-28,ex+13,gy+2],fill=(255,255,255))
        d.ellipse([ex-6,gy-20,ex+6,gy-6],fill=(20,20,20))
    d.ellipse([gx-62,gy+12,gx-30,gy+38],fill=(255,150,170,170))
    d.ellipse([gx+30,gy+12,gx+62,gy+38],fill=(255,150,170,170))
    if surprised: d.ellipse([gx-17,gy+28,gx+17,gy+66],fill=(150,40,50))
    else: d.arc([gx-38,gy+8,gx+38,gy+70],15,165,fill=(170,40,60),width=7)
    # badan cewek + sabuk pengaman + tangan melambai di akhir
    d.rounded_rectangle([gx-95,gy+80,gx+95,gy+330],55,fill=(236,72,153))
    d.line([(gx-80,gy+95),(gx+70,gy+300)],fill=(30,30,40),width=26)
    if t>=24:
        wav=math.sin(t*10)*28
        d.line([(gx+80,gy+150),(gx+135,gy+30+wav)],fill=(255,205,180),width=34)
        d.ellipse([gx+112,gy-2+wav,gx+160,gy+46+wav],fill=(255,205,180))
    else:
        d.line([(gx+80,gy+150),(gx+120,gy+270)],fill=(255,205,180),width=34)
    # judul + subtitle kecil di bawah (di atas dashboard)
    title,sub=[(a,b) for s,a,b in BEATS if t>=s][-1]
    tw=d.textlength(title,font=F_TITLE)
    d.rounded_rectangle([(W-tw)/2-18,142,(W+tw)/2+18,208],16,fill=(0,0,0,140))
    d.text(((W-tw)/2,152),title,font=F_TITLE,fill=(255,220,90))
    tw=d.textlength(sub,font=F_SUB)
    d.rounded_rectangle([(W-tw)/2-16,838,(W+tw)/2+16,888],14,fill=(0,0,0,165))
    d.text(((W-tw)/2,849),sub,font=F_SUB,fill=(255,255,255))
    if t>=27:
        cr='Yusup Supyana (YZVKZV) & Muse'; tw=d.textlength(cr,font=F_SMALL)
        d.text(((W-tw)/2,1218),cr,font=F_SMALL,fill=(212,175,55))
    return img

def audio(path):
    sr=44100; n=sr*DUR; tt=np.arange(n)/sr
    sp=np.array([speed(x) for x in tt[::4410]]); sp=np.repeat(sp,4410)[:n]
    eng=.10*np.sin(2*np.pi*(55+sp*.55)*tt)+.05*np.sin(2*np.pi*(110+sp*1.1)*tt)
    wind=.035*np.random.default_rng(7).normal(size=n)*(sp/140)
    music=sum(.045*np.sin(2*np.pi*f*tt)*((tt%2)<1) for f in(261.6,329.6,392))
    y=np.clip(eng+wind+music,-.9,.9)
    with wave.open(path,'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((y*32767).astype('<i2').tobytes())

audio('/tmp/mobil-audio.wav')
proc=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24',
 '-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i','/tmp/mobil-audio.wav',
 '-c:v','libx264','-pix_fmt','yuv420p','-r',str(FPS),'-c:a','aac','-shortest',OUT],
 stdin=subprocess.PIPE)
for i in range(FPS*DUR):
    proc.stdin.write(frame(i/FPS).tobytes())
proc.stdin.close(); proc.wait()
print('Selesai:',OUT)
