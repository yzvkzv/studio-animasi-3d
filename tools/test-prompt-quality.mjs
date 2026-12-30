import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';

const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
const start = html.indexOf('// ===== PROMPT QUALITY GUARD v7.3 =====');
const end = html.indexOf('// ===== END PROMPT QUALITY GUARD v7.3 =====');
assert.ok(start >= 0 && end > start, 'prompt quality guard markers must exist');
const guard = html.slice(start, end);
const makePromptToProject = new Function(
  'promptToProjectBase_v73', 'smartNameMatches', 'validateSmartControl',
  'buildSceneLockData', 'buildStoryboard', 'project',
  guard + '\nreturn promptToProject_v73;'
);
let lockCalls = 0, storyboardCalls = 0;
const base = () => ({
  title: 'Tes Adegan', format: '9:16',
  scenes: [{ name: 'Adegan 1', duration: 5, objects: [
    { type: 'character', name: 'Alice', color: '#000', outfit: '#000', hair: 'old', anim: 'wave' },
    { type: 'character', name: 'Bob', color: '#fff', outfit: '#fff', hair: 'cap', anim: 'idle' },
    { type: 'tree', name: 'Pohon', color: '#0f0' },
  ] }],
  smartControl: {
    registry: [{ id: 'alice', name: 'Alice', color: '#f00', outfit: '#00f', hair: 'bob' }],
    shots: [{ source_text: 'Alice melambai.', subjects: [{ id: 'alice', name: 'Alice' }],
      action: 'wave', verb: 'melambai', target: null, unsupported: [] }],
    corrections: [], validation: null,
  },
});
const match = (name, subject) => name === subject.name || name.startsWith(subject.name + ' ');
const validate = () => ({ ok: true, total_issues: 0, checks: {} });
const buildLock = () => { lockCalls++; return { rebuilt: true }; };
const buildBoard = () => { storyboardCalls++; return { refreshed: true }; };
const engine = makePromptToProject(base, match, validate, buildLock, buildBoard, { format: '9:16' });
const result = engine('Alice melambai.');
assert.deepEqual(result.scenes[0].objects.map(x => x.name), ['Alice', 'Pohon'],
  'unmentioned character must be removed while scenery stays');
assert.equal(result.scenes[0].objects[0].color, '#f00', 'canonical identity must be restored');
assert.equal(result.scenes[0].objects[0].outfit, '#00f');
assert.equal(result.scenes[0].promptContract.character_policy, 'only-explicit-subjects');
assert.equal(result.scenes[0].promptContract.primary_action, 'melambai');
assert.equal(result.qualityReport.ok, true);
assert.equal(result.storyboard.refreshed, true);
assert.equal(result.sceneLock.rebuilt, true);
assert.equal(lockCalls, 1);
assert.equal(storyboardCalls, 1);
const actionStart = html.indexOf('// ACTION-CORE-START');
const actionEnd = html.indexOf('// ACTION-CORE-END');
assert.ok(actionStart >= 0 && actionEnd > actionStart, 'action core markers must exist');
const actionCore = html.slice(actionStart, actionEnd);
const detectActions = new Function(actionCore + '\nreturn detectActions;')();
for (const [sentence, expected] of [
  ['Yusup sedang memasak.', 'cook'],
  ['Ibu membaca buku.', 'read'],
  ['Cecep menulis surat.', 'write'],
  ['Anak-anak bernyanyi.', 'sing'],
  ['Petani sedang berkebun.', 'garden'],
  ['Yusup berdoa.', 'pray'],
]) {
  assert.equal(detectActions(sentence)[0]?.code, expected, 'action detection: ' + sentence);
}
console.log('PROMPT QUALITY TEST OK: cast isolation, identity lock, action contract, storyboard + scene lock refresh.');
