import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';

const html=readFileSync(new URL('../index.html',import.meta.url),'utf8');
const start=html.indexOf('function buildNarrativeBeatPlan(raw){');
const end=html.indexOf('const promptToProject_v73=promptToProject;',start);
assert.ok(start>=0&&end>start,'story beat planner must exist');
const source=html.slice(start,end);
const planner=new Function('smartSubjectsIn','detectActions',source+'\\nreturn buildNarrativeBeatPlan;')(
 text=>{
  const names=['Yusup','Oyen','Ibu','Cecep','Warga'];
  return names.filter(n=>new RegExp('\\\\b'+n+'\\\\b','i').test(text)).map(name=>({name,id:name.toLowerCase()}));
 },
 text=>{
  const verbs=['mengambil','memasang','berjalan','melambai','menyeberang','memasak'];
  return verbs.filter(v=>new RegExp('\\\\b'+v+'\\\\b','i').test(text)).map(verb=>({verb,code:verb}));
 }
);
const plan=planner('Yusup mengambil papan lalu memasangnya di jembatan.');
assert.equal(plan.beats.length,2,'sequential actions must become separate beats');
assert.match(plan.beats[0],/Yusup mengambil papan/i);
assert.match(plan.beats[1],/Yusup memasangnya/i,'implicit actor must carry forward');
assert.match(plan.normalized,/Adegan 2:/);
const explicit='Adegan 1: Yusup berjalan.\\nAdegan 2: Oyen melompat.';
const locked=planner(explicit);
assert.equal(locked.normalized,explicit,'explicit scene numbering must be preserved');
assert.equal(locked.preserved_explicit_scenes,true);
const multi='Ibu memasak. Cecep berjalan ke dapur.';
assert.equal(planner(multi).beats.length,2,'separate sentences should remain separate beats');
console.log('STORY BEAT TEST OK: sequential action splitting, actor carry-forward, explicit scene preservation.');
