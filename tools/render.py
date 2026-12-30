#!/usr/bin/env python3
"""Render server Studio Animasi 3D: project JSON -> MP4 (PIL + ffmpeg).

Renderer prosedural 2.5D bergaya studio: langit, tanah, objek kartun
sederhana dengan keyframe + animasi preset, judul, dialog, fade,
gambar aset (dataUrl/URL), dan audio per adegan.
"""
import argparse, base64, io, json, math, os, subprocess, sys, tempfile, urllib.request
from PIL import Image, ImageDraw, ImageFont

def font(size, bold=True):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def hexrgb(c, default=(135,206,235)):
    try:
        c=c.lstrip('#'); return tuple(int(c[i:i+2],16) for i in (0,2,4))
    except Exception:
        return default

def load_asset_image(asset):
    src=asset.get('url') or asset.get('dataUrl')
    if not src: return None
    try:
        if src.startswith('data:'):
            raw=base64.b64decode(src.split(',',1)[1])
        else:
            raw=urllib.request.urlopen(src, timeout=20).read()
        return Image.open(io.BytesIO(raw)).convert('RGBA')
    except Exception as e:
        print('asset gambar gagal:', asset.get('name'), e, file=sys.stderr); return None

def pose(obj, t):
    base={k:obj.get(k, d) for k,d in [('x',0),('y',0),('z',0),('rotY',0),('scale',1)]}
    keys=sorted(obj.get('keyframes') or [], key=lambda k:k.get('t',0))
    if not keys: return base
    if t<=keys[0]['t']: return {**base, **{k:keys[0][k] for k in base if k in keys[0]}}
    if t>=keys[-1]['t']: return {**base, **{k:keys[-1][k] for k in base if k in keys[-1]}}
    for a,b in zip(keys, keys[1:]):
        if a['t']<=t<=b['t']:
            u=(t-a['t'])/max(.001,b['t']-a['t']); e=u*u*(3-2*u)
            return {k:a.get(k,base[k])+(b.get(k,base[k])-a.get(k,base[k]))*e for k in base}
    return base

def draw_obj(d, img, obj, t, W, H, assets):
    p=pose(obj,t); ph=obj.get('phase',0); anim=obj.get('anim','idle')
    x,y=p['x'],p['y']
    if anim=='walk': x+=math.sin(t*1.25+ph)*1.15; y+=abs(math.sin(t*6+ph))*.09
    if anim=='jump': y+=abs(math.sin(t*3.4+ph))*.85
    if anim=='dance': y+=abs(math.sin(t*5+ph))*.22
    if anim=='idle': y+=math.sin(t*2+ph)*.035
    # proyeksi sederhana: x dunia -> layar, z -> kedalaman/skala, y -> tinggi
    depth=1/(1+max(-2,p['z'])*0.08)
    cx=W/2 + x*(W/11)*depth
    ground=H*0.82 - p['z']*H*0.018
    s=p['scale']*depth*(W/720)
    base=ground - y*H*0.09
    col=hexrgb(obj.get('color','#f59e0b'))
    typ=obj.get('type','box')
    # bayangan kontak tanah
    d.ellipse([cx-55*s,ground-10*s,cx+55*s,ground+10*s], fill=(0,0,0,70))
    if typ=='image':
        a=assets.get(obj.get('assetId')); im=load_asset_image(a) if a else None
        w,h=int(260*s),int(175*s)
        if im:
            im=im.resize((w,h)); img.alpha_composite(im,(int(cx-w/2),int(base-h-40*s)))
        else:
            d.rectangle([cx-w/2,base-h-40*s,cx+w/2,base-40*s],fill=col,outline=(212,175,55),width=max(2,int(4*s)))
        return
    if typ in ('character','cat','yusup'):
        outfit=hexrgb(obj.get('outfit','#7c3aed'))
        if typ=='yusup': outfit=(107,114,128)
        # kaki, badan, kepala
        swing=math.sin(t*6+ph)*18*s if anim in ('walk','dance') else 0
        d.line([cx-16*s,base-70*s,cx-16*s+swing,base],fill=(40,40,50),width=max(3,int(13*s)))
        d.line([cx+16*s,base-70*s,cx+16*s-swing,base],fill=(40,40,50),width=max(3,int(13*s)))
        d.rounded_rectangle([cx-42*s,base-175*s,cx+42*s,base-65*s],radius=int(24*s),fill=outfit)
        if typ=='yusup':
            d.polygon([(cx-18*s,base-175*s),(cx+18*s,base-175*s),(cx,base-95*s)],fill=(255,255,255))
            d.rectangle([cx-7*s,base-172*s,cx+7*s,base-105*s],fill=(156,163,175))
            d.rectangle([cx+28*s,base-150*s,cx+92*s,base-80*s],fill=(17,17,17),outline=(212,175,55),width=max(2,int(3*s)))
        wave=math.sin(t*7+ph)*22*s if anim=='wave' else 0
        d.line([cx-40*s,base-160*s,cx-78*s,base-95*s],fill=outfit,width=max(3,int(15*s)))
        d.line([cx+40*s,base-160*s,cx+78*s,base-95*s-(55*s+wave if anim=='wave' else 0)],fill=outfit,width=max(3,int(15*s)))
        hy=base-225*s
        d.ellipse([cx-48*s,hy-48*s,cx+48*s,hy+48*s],fill=(242,194,155) if typ=='yusup' else col)
        if typ=='cat':
            d.polygon([(cx-42*s,hy-30*s),(cx-30*s,hy-78*s),(cx-8*s,hy-42*s)],fill=col)
            d.polygon([(cx+42*s,hy-30*s),(cx+30*s,hy-78*s),(cx+8*s,hy-42*s)],fill=col)
            d.arc([cx+35*s,base-80*s,cx+95*s,base-10*s],300,80,fill=col,width=max(3,int(10*s)))
        elif typ=='yusup' or obj.get('hair')=='hair':
            d.pieslice([cx-50*s,hy-56*s,cx+50*s,hy+30*s],180,360,fill=(20,16,12))
        elif obj.get('hair')=='cap':
            d.pieslice([cx-52*s,hy-58*s,cx+52*s,hy+22*s],180,360,fill=(212,175,55))
        elif obj.get('hair')=='bow':
            d.ellipse([cx+8*s,hy-66*s,cx+44*s,hy-38*s],fill=(236,72,153))
            d.ellipse([cx+40*s,hy-66*s,cx+76*s,hy-38*s],fill=(236,72,153))
        for ex in (-17,17):
            d.ellipse([cx+ex*s-6*s,hy-8*s,cx+ex*s+6*s,hy+8*s],fill=(20,16,12))
        d.arc([cx-18*s,hy+4*s,cx+18*s,hy+30*s],15,165,fill=(120,60,20),width=max(2,int(4*s)))
        return
    if typ=='tree':
        d.rectangle([cx-12*s,base-110*s,cx+12*s,base],fill=(122,74,33))
        for dx,dy,r in [(0,-190,78),(-55,-140,55),(55,-140,55)]:
            d.ellipse([cx+(dx-r)*s,base+(dy-r)*s,cx+(dx+r)*s,base+(dy+r)*s],fill=col)
    elif typ=='house':
        d.rectangle([cx-105*s,base-150*s,cx+105*s,base],fill=col)
        d.polygon([(cx-125*s,base-150*s),(cx+125*s,base-150*s),(cx,base-245*s)],fill=(185,28,28))
        d.rectangle([cx-28*s,base-95*s,cx+28*s,base],fill=(122,74,33))
        d.rectangle([cx-85*s,base-125*s,cx-45*s,base-85*s],fill=(186,230,253))
        d.rectangle([cx+45*s,base-125*s,cx+85*s,base-85*s],fill=(186,230,253))
    elif typ=='ball':
        d.ellipse([cx-52*s,base-104*s,cx+52*s,base],fill=col,outline=(255,255,255),width=max(2,int(4*s)))
    elif typ=='star':
        r=70*s; pts=[]
        rot=t*2.2 if anim=='spin' else 0
        for i in range(10):
            rr=r if i%2==0 else r*.45; a=i*math.pi/5-math.pi/2+rot
            pts.append((cx+math.cos(a)*rr, base-120*s+math.sin(a)*rr))
        d.polygon(pts,fill=col,outline=(180,130,0))
    elif typ=='cloud':
        cy=base-330*s
        for dx,r in [(-55,42),(0,58),(55,44)]:
            d.ellipse([cx+(dx-r)*s,cy-r*s,cx+(dx+r)*s,cy+r*s],fill=(255,255,255))
    elif typ=='mountain':
        d.polygon([(cx-150*s,base),(cx+150*s,base),(cx,base-300*s)],fill=col)
        d.polygon([(cx-42*s,base-218*s),(cx+42*s,base-218*s),(cx,base-300*s)],fill=(255,255,255))
    elif typ=='lamp':
        d.line([cx,base,cx,base-210*s],fill=(51,51,51),width=max(3,int(8*s)))
        d.ellipse([cx-32*s,base-265*s,cx+32*s,base-200*s],fill=col)
    elif typ=='flower':
        d.line([cx,base,cx,base-95*s],fill=(47,158,68),width=max(2,int(6*s)))
        for i in range(6):
            a=i*math.pi/3; px,py=cx+math.cos(a)*26*s,base-115*s+math.sin(a)*26*s
            d.ellipse([px-18*s,py-18*s,px+18*s,py+18*s],fill=col)
        d.ellipse([cx-17*s,base-132*s,cx+17*s,base-98*s],fill=(255,217,77))
    elif typ=='fence':
        for i in range(-2,3):
            d.rectangle([cx+i*52*s-8*s,base-95*s,cx+i*52*s+8*s,base],fill=col)
        d.rectangle([cx-125*s,base-78*s,cx+125*s,base-62*s],fill=col)
        d.rectangle([cx-125*s,base-38*s,cx+125*s,base-22*s],fill=col)
    else:  # box, model, lainnya
        d.rounded_rectangle([cx-58*s,base-116*s,cx+58*s,base],radius=int(12*s),fill=col,outline=(212,175,55),width=max(2,int(4*s)))
        if typ=='model':
            d.text((cx,base-58*s),'GLB',font=font(int(30*s)),fill=(255,255,255),anchor='mm')

def wrap(d,text,f,W):
    words,lines,cur=text.split(),[],''
    for w in words:
        if d.textlength((cur+' '+w).strip(),font=f)>W*.88 and cur:
            lines.append(cur);cur=w
        else: cur=(cur+' '+w).strip()
    if cur: lines.append(cur)
    return lines

def render_frame(proj, scene, lt, W, H, assets, bg_cache):
    sky=hexrgb(scene.get('sky','#87ceeb')); ground=hexrgb(scene.get('ground','#58a447'))
    img=Image.new('RGBA',(W,H),sky+(255,)); d=ImageDraw.Draw(img,'RGBA')
    bg=assets.get(scene.get('backgroundAssetId'))
    if bg:
        if bg['id'] not in bg_cache: bg_cache[bg['id']]=load_asset_image(bg)
        bim=bg_cache[bg['id']]
        if bim:
            bim=bim.convert('RGB').resize((W,H)); img=Image.alpha_composite(bim.convert('RGBA'),Image.new('RGBA',(W,H),(0,0,0,0)))
            d=ImageDraw.Draw(img,'RGBA')
    # matahari + bukit + tanah + jalan
    d.ellipse([W*.06,H*.05,W*.20,H*.05+W*.14],fill=(255,217,77,255))
    d.ellipse([-W*.25,H*.62,W*.45,H*1.02],fill=tuple(max(0,c-35) for c in ground)+(255,))
    d.ellipse([W*.55,H*.60,W*1.3,H*1.02],fill=tuple(max(0,c-20) for c in ground)+(255,))
    d.rectangle([0,H*.82,W,H],fill=ground+(255,))
    d.polygon([(W*.42,H),(W*.58,H),(W*.525,H*.82),(W*.475,H*.82)],fill=(231,200,115,255))
    for obj in sorted(scene.get('objects') or [], key=lambda o:o.get('z',0)):
        draw_obj(d,img,obj,lt,W,H,assets)
    title=(scene.get('title') or proj.get('title') or '').strip()
    if title:
        f=font(int(W*.052)); d.text((W/2,H*.075),title,font=f,fill=(255,255,255),anchor='mm',
                                     stroke_width=max(2,W//220),stroke_fill=(122,90,0))
    dlg=(scene.get('dialogue') or '').strip()
    if dlg:
        f=font(int(W*.034)); lines=wrap(d,dlg,f,W); lh=int(W*.045)
        box_h=lh*len(lines)+int(H*.025)
        d.rounded_rectangle([W*.06,H*.965-box_h,W*.94,H*.965],radius=int(W*.03),fill=(0,0,0,205),outline=(212,175,55),width=max(2,W//300))
        for i,ln in enumerate(lines):
            d.text((W/2,H*.965-box_h+lh*(i+.62)),ln,font=f,fill=(255,255,255),anchor='mm')
    dur=float(scene.get('duration') or 6)
    fade=0
    if lt<.35: fade=1-lt/.35
    elif dur-lt<.35: fade=1-(dur-lt)/.35
    if fade>0:
        img=Image.alpha_composite(img,Image.new('RGBA',(W,H),(0,0,0,int(255*min(1,fade)))))
    return img.convert('RGB')

def scene_audio_file(asset, tmp):
    src=asset.get('url') or asset.get('dataUrl')
    if not src: return None
    ext=os.path.splitext(asset.get('name','audio.mp3'))[1] or '.mp3'
    path=os.path.join(tmp,'audio-'+asset['id']+ext)
    try:
        raw=base64.b64decode(src.split(',',1)[1]) if src.startswith('data:') else urllib.request.urlopen(src,timeout=30).read()
        open(path,'wb').write(raw); return path
    except Exception as e:
        print('audio gagal:',asset.get('name'),e,file=sys.stderr); return None

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--project',required=True)
    ap.add_argument('--output',default='render.mp4'); ap.add_argument('--fps',type=int,default=24)
    a=ap.parse_args()
    proj=json.load(open(a.project,encoding='utf-8'))
    if proj.get('renderMode')=='threejs':
        # Mode 1: Three.js asli via Chromium headless (GitHub Actions)
        sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
        sys.argv=[sys.argv[0],'--project',a.project,'--output',a.output,'--fps',str(a.fps)]
        import render_threejs, traceback
        try: render_threejs.main()
        except Exception:
            tb=traceback.format_exc(); print(tb,flush=True)
            print('::error::'+tb.replace('%','%25').replace(chr(10),'%0A')[-1500:],flush=True); raise
        return
    # Mode 3: renderer prosedural cepat (di bawah ini)
    if proj.get('film')=='modal-goceng':
        sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
        import modal_goceng
        assets={x['id']:x for x in proj.get('assets') or []}
        with tempfile.TemporaryDirectory() as tmp:
            audio=scene_audio_file(assets['film-audio'],tmp)
            modal_goceng.render_film(proj,a.output,a.fps,audio)
        print('Selesai:',a.output); return
    scenes=proj.get('scenes') or []
    if not scenes: sys.exit('Project JSON tidak punya scenes.')
    fmt=proj.get('format','9:16')
    W,H={'9:16':(720,1280),'16:9':(1280,720),'1:1':(960,960)}.get(fmt,(720,1280))
    assets={x['id']:x for x in proj.get('assets') or []}
    total=sum(float(s.get('duration') or 6) for s in scenes)
    print(f'Render {proj.get("title")} {W}x{H} {total:.1f} dtk {len(scenes)} adegan')
    with tempfile.TemporaryDirectory() as tmp:
        # audio per adegan -> satu track
        segs=[]
        for i,sc in enumerate(scenes):
            dur=float(sc.get('duration') or 6); seg=os.path.join(tmp,f'seg{i}.wav')
            asset=assets.get(sc.get('audioAssetId'))
            src=scene_audio_file(asset,tmp) if asset else None
            if src:
                cmd=['ffmpeg','-y','-stream_loop','-1','-i',src,'-t',str(dur),'-ar','44100','-ac','2',seg]
            else:
                cmd=['ffmpeg','-y','-f','lavfi','-i','anullsrc=r=44100:cl=stereo','-t',str(dur),seg]
            subprocess.run(cmd,check=True,capture_output=True); segs.append(seg)
        lst=os.path.join(tmp,'list.txt')
        open(lst,'w').write(''.join(f"file '{s}'\n" for s in segs))
        track=os.path.join(tmp,'track.wav')
        subprocess.run(['ffmpeg','-y','-f','concat','-safe','0','-i',lst,'-c','copy',track],check=True,capture_output=True)
        ff=subprocess.Popen(['ffmpeg','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
            '-r',str(a.fps),'-i','-','-i',track,'-c:v','libx264','-pix_fmt','yuv420p',
            '-crf','20','-preset','medium','-c:a','aac','-b:a','128k','-shortest',a.output],
            stdin=subprocess.PIPE)
        bg_cache={}
        for sc in scenes:
            dur=float(sc.get('duration') or 6); frames=int(round(dur*a.fps))
            for fi in range(frames):
                frame=render_frame(proj,sc,fi/a.fps,W,H,assets,bg_cache).convert('RGB')
                raw=frame.tobytes()
                # ffmpeg input is declared rgb24: RGBA bytes here would shift
                # every row and create severe vertical stripes.
                if frame.size!=(W,H) or len(raw)!=W*H*3:
                    raise ValueError(f'Frame RGB24 tidak valid: size={frame.size} bytes={len(raw)} expected={W*H*3}')
                ff.stdin.write(raw)
        ff.stdin.close(); ff.wait()
        if ff.returncode: sys.exit('ffmpeg gagal')
    print('Selesai:',a.output)

if __name__=='__main__': main()
