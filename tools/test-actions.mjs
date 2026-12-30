// Uji pustaka aksi + Prompt Otomatis jembatan buaya (tanpa browser).
import { readFileSync } from 'node:fs';
import assert from 'node:assert';
const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
const seg = (a,b)=>html.split(a)[1].split(b)[0];
const core = seg('// ACTION-CORE-START','// ACTION-CORE-END');
const catalog = 'const CATALOG=' + seg('const CATALOG=','function textSprite');
const labels = 'const labels=' + seg('const labels=','const defaultColors=');
const colors = 'const defaultColors=' + seg('const defaultColors=','let objects=');
const prompt = seg('generator aturan lokal (bukan AI cloud) =====','function runPrompt');
const code = `
const $=id=>({value:id==='ttsRate'||id==='ttsPitch'?'1':'',checked:true});
const buildStoryboard=()=>({text:'uji'}); const buildSceneLockData=()=>({});
${catalog} ${labels} ${colors} ${core} ${prompt}
return {ACTION_LIBRARY,detectActions,promptToProject};`;
const {ACTION_LIBRARY,detectActions,promptToProject} = new Function(code)();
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
assert.ok(find(0,'Yusup').scale>=1 && find(0,'Papan Kayu Diangkat').scale>=1);
assert.ok(find(1,'Buaya').scale>=1.2 && find(1,'Tali Jembatan Digigit Buaya').scale>=1.3);
assert.ok(find(2,'Oyen').scale>=1 && find(2,'Ikan Mainan Dilempar').scale>=.5);
assert.ok(find(3,'Papan Terakhir Dipasang').scale>=1.1);
assert.ok(find(4,'Anak Desa 1').scale>=.85 && find(4,'Anak Desa 2').scale>=.85);
console.log('BRIDGE COMPOSITION OK: 5x6s, aktor/prop besar foreground');
// v6.2: anti-cache + staging tengah frame
assert.ok(html.includes("v6.2") && html.includes("no-store") && html.includes("searchParams.set('v','6.2')"),'anti-cache v6.2 hilang');
assert.equal(find(0,'Yusup').x,0); assert.ok(find(0,'Papan Kayu Diangkat').z>3);
assert.ok(find(1,'Buaya').scale>=1.5 && find(1,'Tali Jembatan Digigit Buaya').scale>=1.5);
assert.ok(find(4,'Anak Desa 1').keyframes.at(-1).z>2 && find(4,'Anak Desa 1').rotY===0);
console.log('V6.2 STAGING OK: tengah frame, prop depan tangan, anak menghadap kamera di dek');
