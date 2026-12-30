import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';

const html=readFileSync(new URL('../index.html',import.meta.url),'utf8');
const start=html.indexOf('function buildNarrativeBeatPlan(raw){');
const end=html.indexOf('\nfunction promptToProject(raw){',start);
assert.ok(start>=0&&end>start,'story beat planner must exist');
const source=html.slice(start,end);
const planner=new Function('smartSubjectsIn','detectActions',source+String.fromCharCode(10)+'return buildNarrativeBeatPlan;')(
 text=>{
  const names=['Yusup','Oyen','Ibu','Cecep','Warga'];
  return names.filter(name=>text.toLowerCase().includes(name.toLowerCase())).map(name=>({name,id:name.toLowerCase()}));
 },
 text=>{
  const verbs=['mengambil','memasang','berjalan','melambai','menyeberang','memasak'];
  return verbs.filter(verb=>text.toLowerCase().includes(verb)).map(verb=>({verb,code:verb}));
 }
);
const plan=planner('Yusup mengambil papan lalu memasangnya di jembatan.');
assert.equal(plan.beats.length,2,'sequential actions must become separate beats');
assert.ok(plan.beats[0].includes('Yusup mengambil papan'));
assert.ok(plan.beats[1].includes('Yusup memasangnya'),'implicit actor must carry forward');
assert.ok(plan.normalized.includes('Adegan 2:'));
const acrossSentences=planner('Yusup mengambil papan. Kemudian memasangnya di jembatan.');
assert.equal(acrossSentences.beats.length,2,'sequential sentences must remain separate beats');
assert.ok(acrossSentences.beats[1].startsWith('Yusup '),'implicit actor must carry across sentence boundaries');
const explicit='Adegan 1: Yusup berjalan.'+String.fromCharCode(10)+'Adegan 2: Oyen melompat.';
const locked=planner(explicit);
assert.equal(locked.normalized,explicit,'explicit scene numbering must be preserved');
assert.equal(locked.preserved_explicit_scenes,true);
const multi='Ibu memasak. Cecep berjalan ke dapur.';
assert.equal(planner(multi).beats.length,2,'separate sentences should remain separate beats');
console.log('STORY BEAT TEST OK: sequential action splitting, actor carry-forward, explicit scene preservation.');
