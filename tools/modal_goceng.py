import json,math,os,subprocess,textwrap
from PIL import Image,ImageDraw,ImageFont,ImageFilter
W=os.path.expanduser('~/workspace/your_files/film-modal-goceng/work')
OUT=os.path.expanduser('~/workspace/your_files/film-modal-goceng')
lines=[]
scenes=[(0,32),(32,68),(68,126),(126,158),(158,180)]
# fonts
def F(sz,bold=True):
    p='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    return ImageFont.truetype(p,sz)
logo=Image.new('RGBA',(92,92),(0,0,0,0)); _ld=ImageDraw.Draw(logo); _ld.ellipse([4,4,88,88],fill=(20,16,10,235),outline=(232,190,80),width=4); _ld.text((46,46),'YZ',font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',30),fill=(255,220,120),anchor='mm')
def lerp(a,b,t): return a+(b-a)*t
def ease(t): return t*t*(3-2*t)
def rr(d,box,r,fill,outline=None,width=1): d.rounded_rectangle(box,radius=r,fill=fill,outline=outline,width=width)
_shadow_cache={}
def shadow(d,cx,cy,rx,ry,alpha=90):
    k=(cx,cy,rx,ry,alpha)
    if k in _shadow_cache: return _shadow_cache[k]
    ov=Image.new('RGBA',(720,1280),(0,0,0,0)); od=ImageDraw.Draw(ov)
    od.ellipse([cx-rx,cy-ry,cx+rx,cy+ry],fill=(20,10,5,alpha)); ov=ov.filter(ImageFilter.GaussianBlur(10)); _shadow_cache[k]=ov; return ov
def char(d,cx,base,s,skin,shirt,pants,kind,talk,t,arm=0):
    bob=math.sin(t*3.2+cx)*3*s; base+=bob
    # legs/shoes contact ground
    d.line([cx-24*s,base-92*s,cx-30*s,base-8*s],fill=pants,width=int(22*s)); d.line([cx+24*s,base-92*s,cx+34*s,base-8*s],fill=pants,width=int(22*s))
    d.ellipse([cx-52*s,base-16*s,cx-8*s,base],fill=(35,28,25)); d.ellipse([cx+12*s,base-16*s,cx+58*s,base],fill=(35,28,25))
    # body with shading
    rr(d,[cx-58*s,base-235*s,cx+58*s,base-82*s],28*s,shirt)
    d.polygon([(cx+18*s,base-235*s),(cx+58*s,base-235*s),(cx+58*s,base-82*s),(cx+18*s,base-82*s)],fill=tuple(max(0,c-28) for c in shirt))
    # arms animated
    sw=math.sin(t*4+cx)*14*s+arm
    d.line([cx-52*s,base-210*s,cx-92*s,base-125*s+sw],fill=shirt,width=int(24*s)); d.line([cx+52*s,base-210*s,cx+92*s,base-125*s-sw],fill=shirt,width=int(24*s))
    d.ellipse([cx-106*s,base-142*s+sw,cx-78*s,base-114*s+sw],fill=skin); d.ellipse([cx+78*s,base-142*s-sw,cx+106*s,base-114*s-sw],fill=skin)
    # head
    hy=base-320*s
    d.ellipse([cx-62*s,hy,cx+62*s,hy+124*s],fill=skin)
    d.ellipse([cx+28*s,hy+8*s,cx+62*s,hy+116*s],fill=tuple(max(0,c-18) for c in skin))
    # ears/nose/cheeks
    d.ellipse([cx-72*s,hy+52*s,cx-52*s,hy+82*s],fill=skin); d.ellipse([cx+52*s,hy+52*s,cx+72*s,hy+82*s],fill=skin)
    d.ellipse([cx-48*s,hy+76*s,cx-24*s,hy+94*s],fill=(238,150,130)); d.ellipse([cx+26*s,hy+76*s,cx+50*s,hy+94*s],fill=(238,150,130))
    blink=(t*0.7+cx/100)%3.7<0.09
    for ex in (-28,28):
        if blink: d.line([cx+(ex-13)*s,hy+56*s,cx+(ex+13)*s,hy+56*s],fill=(30,25,25),width=max(2,int(4*s)))
        else:
            d.ellipse([cx+(ex-14)*s,hy+40*s,cx+(ex+14)*s,hy+70*s],fill=(255,255,255))
            d.ellipse([cx+(ex-6)*s,hy+47*s,cx+(ex+7)*s,hy+65*s],fill=(30,25,25))
            d.ellipse([cx+(ex+1)*s,hy+49*s,cx+(ex+6)*s,hy+55*s],fill=(255,255,255))
    if kind=='realistis': # sunken eyes
        d.arc([cx-44*s,hy+58*s,cx-12*s,hy+82*s],0,180,fill=(120,85,70),width=max(2,int(3*s))); d.arc([cx+12*s,hy+58*s,cx+44*s,hy+82*s],0,180,fill=(120,85,70),width=max(2,int(3*s)))
    # brows/mouth expression + lip sync
    brow= -6*s if kind=='optimis' else (5*s if kind in('ujang','realistis') else 0)
    d.line([cx-42*s,hy+34*s+brow,cx-14*s,hy+30*s-brow],fill=(45,32,25),width=max(2,int(5*s))); d.line([cx+14*s,hy+30*s-brow,cx+42*s,hy+34*s+brow],fill=(45,32,25),width=max(2,int(5*s)))
    mo=(7+6*abs(math.sin(t*13)))*s if talk else 3*s
    if kind=='optimis': d.pieslice([cx-24*s,hy+78*s,cx+24*s,hy+78*s+mo*2.4],0,180,fill=(110,45,40))
    elif kind=='ujang': d.line([cx-20*s,hy+94*s,cx+20*s,hy+94*s+(mo if talk else 0)],fill=(90,45,40),width=max(2,int(5*s)))
    else: d.ellipse([cx-14*s,hy+86*s,cx+14*s,hy+86*s+mo*1.7],fill=(110,50,45))
    if kind=='ujang': # worn cap
        d.pieslice([cx-66*s,hy-28*s,cx+66*s,hy+52*s],180,360,fill=(92,96,88)); d.ellipse([cx-86*s,hy+18*s,cx+40*s,hy+42*s],fill=(70,74,66))
        d.line([cx-40*s,hy-8*s,cx-10*s,hy+16*s],fill=(130,132,120),width=max(2,int(4*s)))
    elif kind=='optimis': # crooked glasses + hair
        d.arc([cx-58*s,hy-18*s,cx+58*s,hy+48*s],180,350,fill=(45,30,22),width=int(18*s))
        for ex in (-28,28): d.ellipse([cx+(ex-22)*s,hy+(34+(6 if ex>0 else -4))*s,cx+(ex+22)*s,hy+(76+(6 if ex>0 else -4))*s],outline=(25,25,30),width=max(2,int(5*s)))
        d.line([cx-6*s,hy+50*s,cx+6*s,hy+58*s],fill=(25,25,30),width=max(2,int(4*s)))
    elif kind=='realistis':
        d.arc([cx-58*s,hy-16*s,cx+58*s,hy+44*s],190,340,fill=(35,30,30),width=int(14*s))
        # calculator in hand
        x,y=cx+72*s,base-170*s-sw; rr(d,[x,y,x+58*s,y+78*s],8*s,(45,50,58)); rr(d,[x+8*s,y+8*s,x+50*s,y+28*s],4*s,(170,220,190))
        for r in range(3):
            for c in range(3): d.ellipse([x+(12+c*15)*s,y+(38+r*13)*s,x+(20+c*15)*s,y+(46+r*13)*s],fill=(220,220,220))
    elif kind=='pembeli':
        d.pieslice([cx-64*s,hy-24*s,cx+64*s,hy+70*s],180,360,fill=(70,45,35)); d.rectangle([cx-64*s,hy+18*s,cx-46*s,hy+105*s],fill=(70,45,35)); d.rectangle([cx+46*s,hy+18*s,cx+64*s,hy+105*s],fill=(70,45,35))
def cart(d,x,y,s,t,flame=True):
    # shadow handled outside; wheels touch ground y
    d.ellipse([x-150*s,y-62*s,x-88*s,y],fill=(35,30,28)); d.ellipse([x+88*s,y-62*s,x+150*s,y],fill=(35,30,28))
    d.ellipse([x-132*s,y-44*s,x-106*s,y-18*s],fill=(180,180,180)); d.ellipse([x+106*s,y-44*s,x+132*s,y-18*s],fill=(180,180,180))
    rr(d,[x-190*s,y-300*s,x+190*s,y-55*s],18*s,(146,84,45),(90,50,28),max(2,int(4*s)))
    d.rectangle([x-190*s,y-300*s,x+190*s,y-255*s],fill=(196,120,58))
    for i in range(5): d.line([x+(-150+i*75)*s,y-245*s,x+(-150+i*75)*s,y-70*s],fill=(110,62,34),width=max(2,int(4*s)))
    # canopy poles + roof
    d.line([x-175*s,y-300*s,x-175*s,y-520*s],fill=(90,60,40),width=int(10*s)); d.line([x+175*s,y-300*s,x+175*s,y-520*s],fill=(90,60,40),width=int(10*s))
    for i in range(6): d.polygon([(x+(-210+i*70)*s,y-520*s),(x+(-140+i*70)*s,y-520*s),(x+(-115+i*70)*s,y-465*s),(x+(-185+i*70)*s,y-465*s)],fill=(212,175,55) if i%2 else (150,42,38))
    # stove, wok, steam, plate on counter (contact)
    d.ellipse([x-95*s,y-330*s,x+5*s,y-292*s],fill=(45,45,50)); d.ellipse([x-88*s,y-352*s,x-2*s,y-312*s],fill=(70,72,78)); d.ellipse([x-78*s,y-348*s,x-12*s,y-320*s],fill=(245,190,90))
    if flame:
        for i in range(5):
            fx=x+(-75+i*16)*s; fh=(24+10*math.sin(t*11+i))*s
            d.polygon([(fx,y-300*s),(fx+8*s,y-300*s-fh),(fx+16*s,y-300*s)],fill=(255,130,35) if i%2 else (255,205,70))
    for i in range(4):
        ph=(t*0.45+i*0.25)%1; sx=x-45*s+math.sin(t*2+i)*18*s; sy=y-(365+ph*95)*s; r=(12+ph*22)*s
        d.ellipse([sx-r,sy-r*0.6,sx+r,sy+r*0.6],fill=(245,245,245))
    d.ellipse([x+55*s,y-322*s,x+165*s,y-292*s],fill=(240,240,235)); d.ellipse([x+75*s,y-330*s,x+145*s,y-300*s],fill=(250,205,105))
    rr(d,[x-150*s,y-215*s,x+150*s,y-145*s],12*s,(255,248,225),(120,80,40),max(2,int(3*s)))
    d.text((x,y-180*s),'PAKET GOCENG',font=F(int(30*s)),fill=(120,55,25),anchor='mm')
def bg(d,scene,t):
    top=[(255,183,105),(255,205,140),(255,190,120),(92,78,110),(255,214,150)][scene]
    bot=[(255,238,200),(255,240,210),(255,232,190),(150,120,130),(255,244,214)][scene]
    for yy in range(0,1280,8):
        c=tuple(int(lerp(top[i],bot[i],yy/1280)) for i in range(3)); d.rectangle([0,yy,720,yy+8],fill=c)
    # sun/moon + buildings parallax
    sx=590-((t*4)%80); d.ellipse([sx-55,80,sx+55,190],fill=(255,225,130) if scene!=3 else (240,240,230))
    for i in range(6):
        bx=-60+i*145-((t*7)%40); bh=220+((i*67)%150)
        d.rectangle([bx,760-bh,bx+105,760],fill=(190,140,110) if scene!=3 else (80,70,95))
        for wy in range(760-bh+25,730,48):
            for wx in range(int(bx+16),int(bx+88),34): d.rectangle([wx,wy,wx+18,wy+24],fill=(255,230,150))
    d.rectangle([0,760,720,1280],fill=(112,82,62) if scene!=3 else (70,58,66))
    for i in range(9): d.line([0,790+i*58,720,770+i*58],fill=(90,64,48),width=3)
    # warm vignette light
    ov=Image.new('RGBA',(720,1280),(0,0,0,0)); od=ImageDraw.Draw(ov); od.ellipse([-220,-260,940,760],fill=(255,190,90,42)); return ov.filter(ImageFilter.GaussianBlur(90))
def subtitle(img,who,text):
    d=ImageDraw.Draw(img,'RGBA'); words=text.split(); ls=[]; cur=''
    for w in words:
        if len(cur+' '+w)>42: ls.append(cur); cur=w
        else: cur=(cur+' '+w).strip()
    if cur: ls.append(cur)
    h=34+len(ls)*31; rr(d,[36,1280-58-h,684,1222],18,(10,8,8,205))
    d.text((360,1280-48-h),who,font=F(19),fill=(232,190,80),anchor='ma')
    for i,l in enumerate(ls): d.text((360,1280-20-h+i*31),l,font=F(24),fill=(255,255,255),anchor='ma')
def speaking(t):
    for l in lines:
        if l['start']<=t<l['end']: return l
    return None
_bg_cache={}
def frame(t):
    scene=max(i for i,(a,b) in enumerate(scenes) if t>=a); a,b=scenes[scene]; p=(t-a)/(b-a)
    if scene not in _bg_cache:
        base=Image.new('RGBA',(720,1280)); bd=ImageDraw.Draw(base,'RGBA'); base.alpha_composite(bg(bd,scene,a+1)); _bg_cache[scene]=base
    img=_bg_cache[scene].copy(); d=ImageDraw.Draw(img,'RGBA')
    sp=speaking(t); who=sp['who'] if sp else ''
    # camera: slow push-in / pan per scene applied later via crop
    if scene==0:
        img.alpha_composite(shadow(d,360,1015,300,42,110)); img.alpha_composite(shadow(d,360,1010,120,26,100)); d=ImageDraw.Draw(img,'RGBA')
        cart(d,360,1010,1.05,t)
        char(d,360,1010,0.92,(238,183,140),(58,118,105),(70,62,58),'ujang',who=='UJANG',t)
        # floating money/house target
        for i,(txt,yy) in enumerate([('MODAL Rp5.000',205),('TARGET RATUSAN JUTA',145)]):
            yy+=math.sin(t*2.4+i)*9; rr(d,[360-225,yy-30,360+225,yy+30],20,(20,16,12,215),(232,190,80),3); d.text((360,yy),txt,font=F(27),fill=(255,220,120),anchor='mm')
        if t<3: d.text((360,70),'MODAL GOCENG',font=F(46),fill=(90,45,20),anchor='mm')
    elif scene==1:
        # split screen ledger left, heads right
        rr(d,[28,150,405,1010],24,(255,250,235,245),(150,105,60),4); d.text((216,190),'BUKU KAS',font=F(34),fill=(90,55,30),anchor='mm')
        rows=[('Bahan','-Rp3.500'),('Minyak','-Rp700'),('Bungkus','-Rp300'),('Jual','+Rp5.000'),('Untung','+Rp500')]
        for i,(k,v) in enumerate(rows):
            yy=270+i*105; reveal=ease(max(0,min(1,(p*5-i))))
            d.line([60,yy+42,60+310*reveal,yy+42],fill=(190,160,120),width=3)
            if reveal>0.2: d.text((65,yy),k,font=F(27,False),fill=(60,45,35)); d.text((370,yy),v,font=F(27),fill=(35,130,70) if v[0]=='+' else (180,55,45),anchor='ra')
        img.alpha_composite(shadow(d,555,1015,150,30,90)); d=ImageDraw.Draw(img,'RGBA')
        char(d,505,1010,0.72,(245,190,145),(245,170,45),(70,80,110),'optimis',who=='OPTIMIS',t)
        char(d,625,1010,0.72,(225,170,135),(85,95,125),(55,55,65),'realistis',who=='REALISTIS',t)
        rr(d,[430,150,692,245],20,(20,16,12,210)); d.text((561,197),'SUARA KEPALA',font=F(27),fill=(255,220,120),anchor='mm')
    elif scene==2:
        beat=0 if t<88 else (1 if t<107 else 2)
        img.alpha_composite(shadow(d,300,1015,285,40,110)); img.alpha_composite(shadow(d,565,1015,105,24,95)); d=ImageDraw.Draw(img,'RGBA')
        cart(d,285,1010,0.92,t); char(d,285,1010,0.82,(238,183,140),(58,118,105),(70,62,58),'ujang',who=='UJANG',t)
        cols=[(205,95,120),(120,90,180),(65,150,130)]
        char(d,565,1010,0.82,(242,188,150),cols[beat],(80,65,75),'pembeli',who=='PEMBELI',t,arm=math.sin(t*5)*10)
        labels=['NAWAR ECERAN','HARGA BAHAN NAIK','MINTA BONUS']
        rr(d,[150,120,570,190],20,(20,16,12,215),(232,190,80),3); d.text((360,155),labels[beat],font=F(31),fill=(255,220,120),anchor='mm')
        if beat==1:
            for i,txt in enumerate(['GAS ↑','PLASTIK ↑','ONGKOS ↑']):
                yy=245+i*72+math.sin(t*3+i)*6; rr(d,[455,yy-27,675,yy+27],16,(170,45,40,235)); d.text((565,yy),txt,font=F(27),fill=(255,255,255),anchor='mm')
        if who in('OPTIMIS','REALISTIS'):
            kind='optimis' if who=='OPTIMIS' else 'realistis'
            char(d,565,650,0.55,(245,190,145),(245,170,45) if kind=='optimis' else (85,95,125),(70,70,80),kind,True,t)
    elif scene==3:
        rr(d,[55,165,665,850],28,(255,250,235,248),(150,105,60),4); d.text((360,215),'HITUNG AKHIR HARI',font=F(36),fill=(90,55,30),anchor='mm')
        rows=[('Omzet','Rp250.000',(35,130,70)),('Modal + biaya','-Rp235.000',(180,55,45)),('Bon receh','-Rp22.000',(180,55,45)),('Saldo bersih','-Rp7.000',(200,30,30))]
        for i,(k,v,c) in enumerate(rows):
            yy=300+i*118; d.text((95,yy),k,font=F(30,False),fill=(60,45,35)); d.text((625,yy),v,font=F(31),fill=c,anchor='ra'); d.line([95,yy+55,625,yy+55],fill=(200,170,130),width=3)
            if i==3 and p>0.35: d.line([390,yy+42,625,yy-8],fill=(220,30,30),width=7)
        # empty wallet on table with contact shadow
        img.alpha_composite(shadow(d,360,1045,190,34,120)); d=ImageDraw.Draw(img,'RGBA'); d.rectangle([120,1015,600,1055],fill=(105,68,42))
        rr(d,[235,905,485,1020],28,(95,58,38),(60,35,22),4); d.polygon([(235,905),(485,905),(450,960),(270,960)],fill=(125,78,48)); d.ellipse([425,945,465,985],fill=(232,190,80))
        fx=360+math.sin(t*7)*90; fy=860+math.cos(t*9)*28; d.ellipse([fx-10,fy-7,fx+10,fy+7],fill=(40,35,35)); d.ellipse([fx-22,fy-18,fx-2,fy-4],fill=(255,255,255)); d.ellipse([fx+2,fy-18,fx+22,fy-4],fill=(255,255,255))
        if who in('OPTIMIS','REALISTIS'):
            kind='optimis' if who=='OPTIMIS' else 'realistis'; char(d,565,850,0.5,(245,190,145),(245,170,45) if kind=='optimis' else (85,95,125),(70,70,80),kind,True,t)
    else:
        img.alpha_composite(shadow(d,360,1015,300,42,110)); d=ImageDraw.Draw(img,'RGBA')
        cart(d,360,1010,1.02,t,flame=t>163)
        char(d,360,1010,0.9,(238,183,140),(58,118,105),(70,62,58),'ujang',who=='UJANG',t)
        rr(d,[455,300,675,455],18,(45,70,55,245),(230,220,190),4); d.text((565,340),'HARGA BESOK',font=F(27),fill=(255,255,255),anchor='mm'); d.text((565,395),'Rp5.000',font=F(42),fill=(255,220,120),anchor='mm')
        if t>174:
            ov=Image.new('RGBA',(720,1280),(8,6,5,int(235*ease(min(1,(t-174)/3))))); img.alpha_composite(ov); d=ImageDraw.Draw(img,'RGBA')
            if t>176:
                d.text((360,500),'MODAL GOCENG,\nTARGET RATUSAN JUTA',font=F(42),fill=(255,220,120),anchor='mm',align='center')
                d.text((360,650),'Yusup Supyana (YZVKZV) & Muse',font=F(27),fill=(255,255,255),anchor='mm')
                d.text((360,710),'lynk.id/yzvkzv  •  Join Lokava\nhangoutwithme.fwh.is',font=F(25),fill=(255,240,200),anchor='mm',align='center')
    # logo + subtitle
    img.paste(logo,(22,20),logo)
    if sp and t<174: subtitle(img,sp['who'],sp['text'])
    # cinematic camera crop: push-in + gentle pan, keep subtitle safe by mild scale
    zoom=1.0+0.045*ease(p); pan=math.sin(p*math.pi)*(10 if scene%2 else -10)
    nw,nh=int(720*zoom),int(1280*zoom); big=img.resize((nw,nh),Image.LANCZOS)
    x=int((nw-720)/2+pan); y=int((nh-1280)/2)
    return big.crop((x,y,x+720,y+1280))
def rgb_frame_bytes(img):
    """Return packed RGB24 bytes for ffmpeg rawvideo.

    frame() returns RGBA. Feeding RGBA bytes to an ffmpeg input declared as
    rgb24 shifts every row (4 bytes/pixel read as 3), producing severe
    vertical stripes. Convert explicitly and validate the exact stride/size.
    """
    rgb=img.convert('RGB')
    if rgb.size!=(720,1280):
        raise ValueError(f'Ukuran frame salah: {rgb.size}, harus (720, 1280)')
    raw=rgb.tobytes()
    expected=720*1280*3
    if len(raw)!=expected:
        raise ValueError(f'Panjang frame RGB24 salah: {len(raw)}, harus {expected}')
    return raw

def verify_encoded_frame(output):
    """Fail if the encoded MP4 does not resemble the source frame at t=5s."""
    import io
    proc=subprocess.run(['ffmpeg','-v','error','-ss','5','-i',output,
        '-frames:v','1','-f','image2pipe','-vcodec','png','-'],
        check=True,capture_output=True)
    encoded=Image.open(io.BytesIO(proc.stdout)).convert('RGB')
    source=frame(5).convert('RGB')
    if encoded.size!=source.size:
        raise SystemExit(f'Verifikasi frame gagal: ukuran {encoded.size} != {source.size}')
    # Downsample for a fast mean absolute difference. Normal H.264 loss is
    # small; stride corruption creates a very large difference.
    a=encoded.resize((90,160)); b=source.resize((90,160))
    diff=sum(abs(x-y) for x,y in zip(a.tobytes(),b.tobytes()))/len(a.tobytes())
    print(f'Verifikasi frame t=5s: mean abs diff {diff:.2f}',flush=True)
    if diff>25:
        raise SystemExit(f'Verifikasi frame gagal: gambar rusak/stride mismatch (diff {diff:.2f})')

def render_film(proj, output, fps, audio_path):
    global lines
    lines=proj.get('filmLines') or []
    proc=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','720x1280','-r',str(fps),'-i','-','-i',audio_path,'-c:v','libx264','-pix_fmt','yuv420p','-crf','23','-preset','fast','-maxrate','1800k','-bufsize','3600k','-c:a','aac','-b:a','128k','-t','180',output],stdin=subprocess.PIPE)
    for i in range(180*fps):
        proc.stdin.write(rgb_frame_bytes(frame(i/fps)))
        if i%480==0: print('frame',i,flush=True)
    proc.stdin.close(); proc.wait()
    if proc.returncode: raise SystemExit('ffmpeg gagal')
    verify_encoded_frame(output)
