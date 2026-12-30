// Uji pustaka aksi + Prompt Otomatis jembatan buaya (tanpa browser).
import { readFileSync } from 'node:fs';
import assert from 'node:assert';
const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
const seg = (a,b)=>html.split(a)[1].split(b)[0];
const core = seg('// ACTION-CORE-START','// ACTION-CORE-END') + seg('// SMART-CORE-START','// SMART-CORE-END');
const catalog = 'const CATALOG=' + seg('const CATALOG=','function textSprite');
const labels = 'const labels=' + seg('const labels=','const defaultColors=');
const colors = 'const defaultColors=' + seg('const defaultColors=','let objects=');
const prompt = seg('generator aturan lokal (bukan AI cloud) =====','function runPrompt');
const code = `
const $=id=>({value:id==='ttsRate'||id==='ttsPitch'?'1':'',checked:true});
const buildStoryboard=()=>({text:'uji'}); const buildSceneLockData=()=>({});
${catalog} ${labels} ${colors} ${core} ${prompt}
return {ACTION_LIBRARY,detectActions,promptToProject,parseSmartControl,validateSmartControl};`;
const {ACTION_LIBRARY,detectActions,promptToProject,parseSmartControl,validateSmartControl} = new Function(code)();
const required=['lift','bite','throw','install','cross','run','jump','dance','wave','hold','pull','push','swim','fly','fall','open','close','eat','drink','sleep','wake','sit','stand','point','clap','laugh','cry','angry','scared','surprised'];
for(const c of required) assert.ok(ACTION_LIBRARY.some(a=>a.code===c),'aksi hilang '+c);
const sentences={
 lift:'Yusup mengangkat papan',bite:'Buaya menggigit tali',throw:'Oyen melempar ikan',
 install:'Warga memasang papan',cross:'Anak menyeberangi jembatan',run:'Oyen berlari',
 jump:'Oyen melompat',dance:'Oyen menari',wave:'Anak melambai',hold:'Yusup memegang buku',
 pull:'Warga menarik tali',push:'Warga mendorong kotak',swim:'Buaya berenang',fly:'Burung terbang',
 fall:'Bola jatuh',open:'Yusup membuka pintu',close:'Yusup menutup pintu',eat:'Oyen makan ikan',
 drink:'Yusup minum kopi',sleep:'Oyen tidur',wake:'Oyen bangun',sit:'Yusup duduk',stand:'Yusup berdiri',
 point:'Yusup menunjuk jembatan',clap:'Warga bertepuk tangan',laugh:'Anak tertawa',cry:'Anak menangis',
 angry:'Warga marah',scared:'Anak takut',surprised:'Yusup kaget'};
for(const [code,text] of Object.entries(sentences))
  assert.equal(detectActions(text)[0]?.code,code,text);
const proj=promptToProject('Buat film kartun 30 detik. Adegan 1: Yusup mengangkat papan kayu di tepi sungai. Adegan 2: Buaya muncul dan menggigit tali jembatan. Adegan 3: Oyen melempar ikan mainan ke kiri, buaya berenang mengikuti ikan. Adegan 4: Yusup dan warga memasang papan terakhir. Adegan 5: Anak-anak menyeberangi jembatan sambil melambai.');
assert.equal(proj.scenes.length,5);
const anims=proj.scenes.map(sc=>Object.fromEntries(sc.objects.map(o=>[o.name,o.anim])));
assert.equal(anims[0]['Yusup'],'lift'); assert.equal(anims[0]['Papan Kayu Diangkat'],'lift');
assert.equal(anims[1]['Buaya'],'bite'); assert.ok(proj.scenes[1].objects.some(o=>o.type==='rope'));
assert.equal(anims[2]['Oyen'],'throw'); assert.equal(anims[2]['Buaya'],'swim');
assert.equal(anims[3]['Yusup'],'install'); assert.equal(anims[3]['Warga'],'install');
assert.equal(anims[4]['Anak Desa 1'],'cross'); assert.equal(anims[4]['Anak Desa 2'],'cross');
assert.deepEqual(proj.scenes.map(s=>s.name),['Yusup Mengangkat Papan','Buaya Menggigit Tali','Oyen Melempar Ikan','Memasang Papan Terakhir','Anak Menyeberang']);
console.log('ACTION LIBRARY OK:',required.length,'aksi wajib + walk; jembatan buaya 5 shot:',JSON.stringify(anims));
assert.deepEqual(proj.scenes.map(s=>s.duration),[6,6,6,6,6]);
const find=(i,n)=>proj.scenes[i].objects.find(o=>o.name===n);
// v6.4 komposisi 9:16: aktor utama sedang di tengah, pendukung kecil tepi,
// sungai/buaya di latar terlihat, prop menempel tangan, tanpa ganda penghalang
assert.ok(html.includes("v7.2") && html.includes("no-store") && html.includes("searchParams.set('v','7.2')"),'anti-cache v7.2 hilang');
assert.ok(html.includes("bridge:[0,2.75,9.8]"),'kamera jembatan terkunci z=9.8');
assert.ok(html.includes("function rigArm")&&html.includes("function rigLeg")&&html.includes("PROP ATTACHMENT"),'rig dua ruas + attachment hilang');
for(const [i,n] of [[0,'Yusup'],[2,'Oyen']]){const o=find(i,n);
  assert.ok(o.scale>=.75&&o.scale<=.85&&Math.abs(o.x)<=.6&&o.z<=1.3,n+' aktor utama sedang di tengah');}
for(let i=0;i<5;i++){const sc=proj.scenes[i];
  assert.ok(sc.objects.filter(o=>o.type==='crocodile').length<=1,'maks satu buaya shot '+(i+1));
  const croc=sc.objects.find(o=>o.type==='crocodile');
  if(croc)assert.ok(croc.scale<=.8&&croc.z>=-.8&&croc.z<=-.4,'buaya di sungai latar shot '+(i+1));
  for(const o of sc.objects.filter(o=>['character','cat','yusup','ibu','cecep'].includes(o.type)))
    assert.ok(o.scale<=.9&&Math.abs(o.x)<=1.8&&o.z<=1.9,'karakter tidak terpotong '+o.name+' shot '+(i+1));
  assert.ok(sc.objects.some(o=>o.type==='river')&&sc.objects.some(o=>o.type==='bridge'),'sungai+jembatan terlihat shot '+(i+1));}
const plank0=find(0,'Papan Kayu Diangkat');
assert.deepEqual(plank0.attach.refs.map(r=>r.anchor),['handL','handR'],'papan attach kedua tangan Yusup');
const rope=find(1,'Tali Jembatan Digigit Buaya'),croc1=find(1,'Buaya');
assert.equal(rope.attach.refs[0].anchor,'snout','tali attach moncong buaya');
const fish=find(2,'Ikan Mainan Dilempar');
assert.equal(fish.attach.refs[0].anchor,'handR');assert.ok(fish.attach.releaseAt>0&&fish.attach.to[2]<0,'ikan attach cakar lalu lepas ke sungai');
const plank3=find(3,'Papan Terakhir Dipasang');
assert.deepEqual(plank3.attach.refs.map(r=>r.to+':'+r.anchor),['Yusup:handR','Warga:handL'],'papan attach tangan dalam dua aktor');
assert.ok(find(4,'Anak Desa 1').keyframes.at(-1).z<=1.0&&find(4,'Anak Desa 1').scale<=.75,'anak di dek tidak terpotong');
assert.equal(find(0,'Yusup').expression,'determined'); assert.equal(find(1,'Buaya').expression,'angry');
assert.equal(find(4,'Anak Desa 1').expression,'excited');
console.log('V6.3 COMPOSITION OK: aktor sedang tengah, pendukung kecil tepi, prop menempel tangan, sungai/buaya terlihat, ekspresi per aksi');

// SMART CHARACTER & ACTION CONTROL
const sm=proj.smartControl;
assert.ok(sm && sm.source_of_truth==='prompt' && sm.source_prompt.includes('jembatan'));
assert.deepEqual(sm.registry.map(r=>r.name),['Yusup','Buaya','Oyen','Warga','Anak Desa']);
assert.deepEqual(sm.shots.map(x=>x.subjects.map(y=>y.name)),
 [['Yusup'],['Buaya'],['Oyen','Buaya'],['Yusup','Warga'],['Anak Desa']]);
assert.deepEqual(sm.shots.map(x=>x.action),['lift','bite','throw','install','cross']);
assert.deepEqual(sm.shots.map(x=>x.target?.type),['plank','rope','fish','plank','bridge']);
assert.ok(sm.shots.every(x=>x.phases?.length===3 && x.duration_sec===6 && x.order===x.index));
assert.equal(sm.validation.ok,true,JSON.stringify(sm.validation.checks));
// hanya karakter relevan per shot (tanpa pendukung ganda penghalang)
const cast=proj.scenes.map(sc=>sc.objects.filter(o=>['character','cat','yusup','ibu','cecep','crocodile'].includes(o.type)).map(o=>o.name));
assert.deepEqual(cast,[['Buaya','Yusup'].filter(n=>n==='Yusup'),['Buaya'],['Buaya','Oyen'],['Yusup','Warga'],['Anak Desa 1','Anak Desa 2']].map((a,i)=>i===2?['Buaya','Oyen']:a));
// identitas konsisten Yusup antar shot
const yusups=proj.scenes.flatMap(sc=>sc.objects.filter(o=>o.name==='Yusup'));
assert.ok(yusups.every(o=>o.color==='#6b7280'&&o.outfit==='#6b7280'));
// aksi tak didukung -> peringatan jujur
const uns=promptToProject('Adegan 1: Ibu memasak di dapur. Adegan 2: Ibu melambai.');
assert.ok(uns.smartControl.warnings.some(w=>w.includes('memasak')&&w.includes('belum didukung')));
assert.equal(uns.scenes[0].objects.find(o=>o.name==='Ibu').anim,'idle');
assert.equal(uns.scenes[1].objects.find(o=>o.name==='Ibu').anim,'wave');
console.log('SMART CONTROL OK: registry relevan, subjek/aksi/target/urutan/durasi, validasi lolos, koreksi',sm.corrections.length,'peringatan aksi tak didukung');

// v6.6 open-source MIT/Apache concepts: screenplay, deterministic, face, blend, fly
for(const needle of ['function buildScreenplay','function lintScreenplay','quantizeFrame','function drawFace','POSE BLENDING','screenplayBtn',"'lalat','fly'"])
  assert.ok(html.includes(needle),'v6.6 hilang: '+needle);
const flyProj=promptToProject('Buat film kartun 6 detik. Adegan 1: Seekor lalat terbang di atas padi.');
const flyObjs=flyProj.scenes.flatMap(s=>s.objects);
assert.ok(flyObjs.some(o=>o.type==='fly'),'lalat harus jadi aset fly, bukan missing/karakter pink');
assert.ok(!flyObjs.some(o=>o.type==='missing'),'lalat tidak boleh missing');
console.log('V6.6 OK: screenplay+lint, frame deterministik 24fps, wajah canvas, pose blending, lalat bersayap');

// v6.7 vithree engine: converter + films + workflow + attribution
import { studioToVithree } from './studio-to-vithree.mjs';
import { readFileSync as rf } from 'node:fs';
const vf = studioToVithree(JSON.parse(rf(new URL('../projects/jembatan-buaya-aksi.json', import.meta.url),'utf8')));
assert.equal(vf.fps,24); assert.deepEqual(vf.size,[720,1280]);
assert.ok(vf.cast.yusup.kind==='person' && vf.cast.buaya && vf.cast.oyen.kind==='cat');
assert.ok(!Object.keys(vf.cast).some(k=>k.includes('pohon')||k==='sungai'),'scenery tidak boleh jadi cast');
const flat=JSON.stringify(vf.script);
for(const needle of ['"carry","papan"','"throw"','"ikan"','"put"','"wave"','"hide"','"show"'])
  assert.ok(flat.includes(needle),'vithree script hilang: '+needle);
const fly=JSON.parse(rf(new URL('../films/lalat-padi.json',import.meta.url),'utf8'));
assert.deepEqual(Object.keys(fly.cast),['lalat'],'lalat: hanya karakter relevan');
assert.ok(html.includes('buildVithreeScreenplay')&&html.includes('vithreeBtn'),'tombol vithree website hilang');
assert.ok(rf(new URL('../THIRD-PARTY-NOTICES.md',import.meta.url),'utf8').includes('Copyright (c) 2026 vithree contributors'),'atribusi MIT vithree hilang');
console.log('V6.7 VITHREE OK: converter cast relevan, aksi carry/throw/put/wave, lalat solo, atribusi MIT');

// v6.8 STAGING anti-tumpang-tindih
const st=promptToProject('Buat film kartun 12 detik. Adegan 1: Cecep memegang hp di dapur. Adegan 2: Ibu melambai. Adegan 3: Cewek dan cowok mendorong mobil.');
const stCast=st.scenes.map(sc=>sc.objects.filter(o=>['character','cat','yusup','ibu','cecep','crocodile'].includes(o.type)).map(o=>o.name));
assert.deepEqual(stCast,[['Cecep'],['Ibu'],['Perempuan','Laki-laki']],'karakter hanya dari prompt per shot: '+JSON.stringify(stCast));
assert.ok(st.scenes.every(sc=>sc.camera.move==='none'),'kamera prompt terkunci');
for(const sc of st.scenes){const cs=sc.objects.filter(o=>['character','cat','yusup','ibu','cecep'].includes(o.type));
 for(let a=0;a<cs.length;a++)for(let b=a+1;b<cs.length;b++)
  assert.ok(Math.abs(cs[a].x-cs[b].x)>=(cs[a].scale+cs[b].scale)*.62,'tidak tumpang tindih '+cs[a].name+'/'+cs[b].name)}
const hp=st.scenes[0].objects.find(o=>o.type==='phone');
assert.ok(hp?.attach?.refs[0].to==='Cecep'&&hp.attach.refs[0].anchor==='handR','hp attach tangan Cecep');
assert.ok(!st.scenes.flatMap(s=>s.objects).some(o=>o.name==='Oyen'),'tanpa Oyen fallback');
const empty=promptToProject('Adegan 1: Langit pagi cerah. Adegan 2: Angin bertiup pelan.');
assert.ok(empty.scenes.every(sc=>!sc.objects.some(o=>['character','cat','yusup','ibu','cecep','crocodile'].includes(o.type))),'shot tanpa karakter = kosong');
assert.ok(html.includes('STAGING SOLVER v6.8')&&html.includes('KAMERA TERKUNCI v6.8'),'staging solver v6.8 hilang');
console.log('V6.8 STAGING OK: slot anti-overlap, karakter prompt saja, kosong tanpa fallback, prop attach, kamera terkunci');

// v7.0 HP attach posisi dasar + aksi bersama + kontak dorong + episode 001
const hp69=st.scenes[0].objects.find(o=>o.type==='phone');
const cecep69=st.scenes[0].objects.find(o=>o.name==='Cecep');
assert.ok(Math.abs(hp69.x-(cecep69.x+.38))<.01&&hp69.y>1,'HP posisi dasar di tangan Cecep, bukan tepi: '+hp69.x);
assert.equal(st.scenes[0].dialogue,'','instruksi aksi bukan subtitle');
assert.equal(st.scenes[0].tts.enabled,false,'web tanpa suara');
const pushSc=st.scenes[2];
assert.equal(pushSc.objects.find(o=>o.name==='Perempuan').anim,'push');
assert.equal(pushSc.objects.find(o=>o.name==='Laki-laki').anim,'push','aksi bersama: cowok ikut mendorong');
const car69=pushSc.objects.find(o=>o.type==='car');
assert.ok(!car69.attach,'mobil tidak ditempel ke tangan');
for(const n of ['Perempuan','Laki-laki']){const a=pushSc.objects.find(o=>o.name===n);
 assert.ok(a.x<car69.x-.6,'kontak dorong di belakang mobil: '+n+' x='+a.x+' mobil x='+car69.x)}
assert.equal(st.smartControl.validation.ok,true,JSON.stringify(st.smartControl.validation.checks));
for(const needle of ['episode001Btn','function episode001Project','function makeIbu','function makeCecep','traycucur','wajan','dingklik','sawah','rumahpanggung','dapur','jendelasawah',"Adegan persis prompt Episode 001. TANPA subtitle",'Web tanpa suara'])
 assert.ok(html.includes(needle),'episode 001 hilang: '+needle);
console.log('V6.9 OK: HP di tangan, aksi bersama push, kontak mobil, subtitle bersih, TTS mati, episode 001 full web');
assert.ok(html.includes('Share ke Drive')&&!html.includes('driveClientId')&&!html.includes('accounts.google.com'),'Drive harus Share tanpa OAuth Client ID');
console.log('DRIVE OK: tombol Share ke Drive, tanpa OAuth/Client ID');

// v7.1 rekam langsung anti ribet: tanpa blokir validator/Scene Lock
for(const needle of ['recordEpisode001Btn','recordNowBtn','Play + Rekam Episode 001 Sekarang','Rekam Sekarang (Langsung)',
  "$('recordNowBtn').onclick=e=>recordBrowser('auto',e.currentTarget)",
  "$('webmBtn').onclick=e=>recordBrowser('webm',e.currentTarget)",
  "$('mp4Btn').onclick=e=>recordBrowser('mp4',e.currentTarget)",
  'TIDAK PERNAH memblokir','tidak memblokir'])
 assert.ok(html.includes(needle),'v7.1 hilang: '+needle);
assert.ok(!html.includes('if(guardExportFinal())recordBrowser'),'rekam masih diblokir guard validator');
assert.ok(!html.includes('if(!guardExportFinal())return'),'export masih diblokir guard validator');
assert.ok(!html.includes('DIBLOKIR Pre-Stitch'),'validator masih menampilkan DIBLOKIR');
assert.ok(!html.includes("getElementById('stepSceneLock')?.scrollIntoView"),'masih diarahkan ke Scene Lock saat rekam');
console.log('V7.1 OK: Play+Rekam Episode 001 sekali tap, Rekam Sekarang format otomatis, validator opsional tanpa blokir, Share ke Drive siap');

// v7.2 UI light + rekam diperbaiki: status terlihat, fallback, stop&save
for(const needle of ['UI LIGHT','color-scheme:light','id="recordStatus"','function recNote',
  'Berhenti & Simpan','video/webm;codecs=vp9','comp.width=720;comp.height=1280',
  'Rekam gagal dimulai','Rekaman kosong'])
 assert.ok(html.includes(needle),'v7.2 hilang: '+needle);
assert.ok(!html.includes('--bg:#090909;--panel:#14120e')||html.includes('v7.2 UI LIGHT'),'UI light override hilang');
console.log('V7.2 OK: UI light, status rekam terlihat, fallback MP4->WebM, Berhenti & Simpan, 720x1280');
