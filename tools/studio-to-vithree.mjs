// Konverter Studio Animasi 3D -> screenplay vithree (MIT, dogukanerguner/vithree).
// Input : project JSON Studio (scenes[]) atau screenplay studio-animasi-3d/screenplay@1
// Output: films/<id>.json yang dirender engine vithree di GitHub Actions.
// Hanya karakter yang relevan per shot yang ditampilkan (show/hide eksplisit).
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { basename, dirname } from 'node:path';

const slug = s => String(s||'film').toLowerCase().replace(/[^a-z0-9]+/g,'_').replace(/^_+|_+$/g,'') || 'film';
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const KIND={yusup:'person',character:'kid',cat:'cat',dog:'dog',bird:'bird',owl:'bird',fly:'bird',mosquito:'bird',bee:'bird',butterfly:'bird',crocodile:'creature',fish:'fish',plank:'sign',rope:'sign',bridge:'sign',ball:'ball',gift:'gift',balloon:'balloon',flower:'flower',book:'book',phone:'phone',cake:'cake',cup:'cup',apple:'apple',carrot:'carrot',bone:'bone',umbrella:'umbrella',lantern:'lantern',bag:'bag',key:'key',letter:'letter',plate:'plate',tray:'tray',toy:'toy',bowl:'bowl'};
const SPECIES={fox:'fox',bunny:'bunny',rabbit:'bunny',pig:'pig',sheep:'sheep',bear:'bear',cow:'cow',mouse:'mouse',deer:'deer',frog:'mouse',turtle:'mouse',snake:'fox',ant:'mouse'};
const SCENERY=new Set(['tree','river','sea','lake','mountain','cloud','sun','house','fence','lamp','grass','hill','rock','star','moon']);
const PROP_TYPES=new Set(['plank','rope','bridge','fish','ball','gift','balloon','flower','book','phone','cake','cup','apple','carrot','bone','umbrella','lantern','bag','key','letter','plate','tray','toy','bowl']);
const MOOD={happy:'happy',excited:'wow',wow:'wow',sad:'sad',angry:'angry',scared:'scared',sleepy:'sleepy',determined:'proud',normal:'normal'};

export function studioToVithree(proj){
  const scenes = proj.scenes || (proj.shots||[]).map(sh=>({name:sh.name,duration:sh.duration_sec,title:sh.title,dialogue:sh.dialogue,objects:sh.objects||[]}));
  if(!scenes.length) throw new Error('Tidak ada scenes/shots di input.');
  const cast={}; const idOf=o=>({bridge:'jembatan',plank:'papan',rope:'tali',fish:'ikan'}[o.type]||slug(o.name||o.type));
  const relevant=o=>!SCENERY.has(o.type);
  for(const sc of scenes) for(const o of (sc.objects||[]).filter(relevant)){
    const id=idOf(o); if(cast[id]) continue;
    const kind = SPECIES[o.type] ? 'animal' : (KIND[o.type]||'critter');
    const entry={kind, at:[+clamp(o.x??0,-4,4).toFixed(2), +clamp(o.z??0,-1.5,1.5).toFixed(2)],
      label:String(o.name||o.type).toUpperCase().slice(0,14)};
    if(SPECIES[o.type]) entry.species=SPECIES[o.type];
    if(o.color) entry.color=o.color;
    if(o.outfit) entry.accent=o.outfit;
    if(kind==='person'){entry.sex='male';entry.hair={style:'crop',color:'#111111'};entry.top={style:'shirt',color:'#6b7280'};entry.bottom={style:'trousers',color:'#374151'};}
    if(kind==='kid'){entry.hair=o.hair==='bow'?'pigtails':'short';entry.hairColor='#111111';}
    if(o.type==='crocodile'){entry.seed='buaya';entry.color='#15803d';entry.accent='#bbf7d0';entry.scale=1.35;}
    if(o.type==='fly'||o.type==='mosquito'){entry.color='#1f2937';entry.accent='#dc2626';entry.scale=0.55;}
    if(o.type==='plank'){entry.text='PAPAN\nKAYU';entry.color='#b45309';entry.ink='#ffffff';}
    if(o.type==='rope'){entry.text='TALI\nJEMBATAN';entry.color='#92400e';entry.ink='#ffffff';}
    if(o.type==='bridge'){entry.text='JEMBATAN';entry.color='#92400e';entry.ink='#ffffff';entry.scale=1.4;}
    if(o.scale && !entry.scale) entry.scale=+clamp(o.scale,0.4,1.6).toFixed(2);
    cast[id]=entry;
  }
  const script=[]; let prevVisible=new Set();
  const river = JSON.stringify(scenes).match(/buaya|jembatan|sungai|crocodile|bridge/i);
  scenes.forEach((sc,si)=>{
    const objs=(sc.objects||[]).filter(relevant);
    const actors=objs.filter(o=>!PROP_TYPES.has(o.type));
    const props=objs.filter(o=>PROP_TYPES.has(o.type));
    const visible=new Set(objs.map(idOf));
    const dur=+(sc.duration||6);
    // Sembunyikan yang tidak relevan, tampilkan yang relevan di shot ini.
    const toggle={};
    for(const id of Object.keys(cast)){
      if(visible.has(id)&&!prevVisible.has(id)&&si>0) toggle[id]='show';
      if(!visible.has(id)&&prevVisible.has(id)) toggle[id]='hide';
      if(si===0&&!visible.has(id)) toggle[id]='hide';
    }
    if(Object.keys(toggle).length) script.push({...toggle,for:0.1});
    prevVisible=visible;
    const title=(sc.title||sc.name||'').slice(0,60);
    const main={shot: actors.length>1?`two:${actors.slice(0,2).map(idOf).join(',')}`:(actors[0]?`medium:${idOf(actors[0])}`:'wide'),
      ...(title?{title,sub:(sc.dialogue||'').slice(0,90)}:{})};
    let used=false; const follow=[];
    for(const o of actors){
      const id=idOf(o), a=o.anim||'idle', propObj=props.find(x=>x.type!=='bridge')||props[0], prop=propObj?idOf(propObj):null;
      const other=actors.find(x=>x!==o);
      const mood=MOOD[o.expression]||'happy';
      const act = {
        lift: prop?['carry',prop]:'cheer', hold: prop?['hold',prop]:'pause',
        install: prop?(actors[0]===o?['put',{prop,at:[0,0.4]}]:['point',prop]):'point',
        bite: [['mood','angry'],'hop'], throw: (prop&&other)?['throw',{prop,to:idOf(other)}]:'wave',
        cross:['walk',{to:[2.6,0.3]}], walk:['walk',{to:[clamp((o.x||0)+2,-3,3),0.3]}],
        run:['run',{to:[clamp((o.x||0)+3,-3.5,3.5),0.3]}], swim:['walk',{to:[clamp((o.x||0)+2,-3,3),-0.4]}],
        fly:'hop', wave:'wave', clap:'clap', dance:['dance',{for:Math.max(2,dur-1)}],
        jump:'jump', spin:'spin', sit:'sit', stand:'stand', sleep:['sleep',{for:Math.max(2,dur-1)}],
        eat:'eat', drink:'drink', point: prop?['point',prop]:'point', laugh:'laugh',
        cry:[['mood','sad'],'sad'], angry:[['mood','angry'],'shake'], scared:[['mood','scared'],'shiver'],
        surprised:'surprise', pull:'point', push:'point', open:'point', close:'nod',
        fall:'fall', wake:'stretch', idle:['mood',mood],
      }[a] || ['mood',mood];
      main[id]=act; used=true;
      // Aksi lanjutan yang membuat beat terbaca: menyeberang lalu melambai, terbang lalu berputar.
      if(a==='cross') follow.push({[id]:'wave',for:1.6});
      if(a==='fly') follow.push({[id]:'spin',for:1.2},{[id]:['walk',{to:[clamp((o.x||0)+2.4,-3,3),0.2]}],for:Math.max(1.5,dur-2)});
      if(a==='bite'&&prop) follow.push({[id]:['point',prop],for:1.4});
    }
    main.for=Math.max(1.2, dur - (script.length&&si>0?0:0));
    if(!used) main.for=dur;
    script.push(main,...follow);
  });
  const size = proj.format==='16:9' ? [1280,720] : proj.format==='1:1' ? [960,960] : [720,1280];
  return {
    $schema:'../node_modules/vithree/docs/screenplay.schema.json',
    size, fps:24,
    set:{preset: river?'lake':'meadow', props:[{type:'tree',at:[-4.4,-2.4],scale:1.3},{type:'tree',at:[4.4,-2.6],scale:1.1},{type:'flower',at:[-2.6,1.2]},{type:'flower',at:[2.8,1.2]}]},
    music:'playful', subtitles:true, cast, script,
  };
}

if(import.meta.url===`file://${process.argv[1]}`){
  const [input,output]=process.argv.slice(2);
  if(!input||!output){console.error('Pakai: node tools/studio-to-vithree.mjs <project.json> <films/nama.json>');process.exit(2);}
  const film=studioToVithree(JSON.parse(readFileSync(input,'utf8')));
  mkdirSync(dirname(output),{recursive:true});
  writeFileSync(output,JSON.stringify(film,null,2)+'\n');
  console.log(`${basename(output)}: cast=${Object.keys(film.cast).length} steps=${film.script.length} size=${film.size.join('x')} fps=${film.fps}`);
}
